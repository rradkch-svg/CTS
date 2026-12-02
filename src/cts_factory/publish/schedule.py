"""Pure-stdlib rolling schedule planner & dual-date daily cap enforcer.

Computes canonical local publication slots (default: 14:17 & 19:17 America/Sao_Paulo = 17:17Z & 22:17Z)
while enforcing daily caps across BOTH UTC and local calendar dates and respecting Buffer Free's
per-channel queued-post ceiling. Zero third-party dependencies (Python 3.12 stdlib only).
"""

from __future__ import annotations

import re
from collections.abc import Sequence
from dataclasses import dataclass, field
from datetime import UTC, datetime, time, timedelta
from typing import TYPE_CHECKING
from zoneinfo import ZoneInfo

if TYPE_CHECKING:
    from cts_factory.publish.queue import PublishQueue, QueueItem

DEFAULT_TIMEZONE = "America/Sao_Paulo"
DEFAULT_DAILY_SLOTS: tuple[str, ...] = ("14:17", "19:17")
DEFAULT_MAX_PER_DAY = 2
DEFAULT_HORIZON_SLOTS = 6
MIN_LEAD_MINUTES = 10
DEFAULT_MAX_BUFFER_QUEUE = 8
REMOTE_DEDUP_TOLERANCE_SECONDS = 300

_SLOT_RE = re.compile(r"^(\d{1,2}):(\d{2})$")
_COUNTED_STATUSES = frozenset({"published", "scheduled", "partial", "submitted"})


@dataclass(frozen=True)
class PlannedSlot:
    due_at_utc: str
    due_at_local: str
    slot_key: str
    utc_date: str
    local_date: str
    slot_time_local: str


@dataclass
class OccupiedState:
    utc_day_counts: dict[str, int] = field(default_factory=dict)
    local_day_counts: dict[str, int] = field(default_factory=dict)
    occupied_slot_keys: set[str] = field(default_factory=set)
    occupied_utc_timestamps: list[datetime] = field(default_factory=list)
    active_future_count: int = 0
    local_future_count: int = 0
    remote_future_count: int = 0
    effective_remote_queue_count: int = 0


def _ensure_utc(dt: datetime) -> datetime:
    if dt.tzinfo is None:
        return dt.replace(tzinfo=UTC)
    return dt.astimezone(UTC)


def parse_utc_timestamp(raw: str | datetime | None) -> datetime | None:
    """Parse an ISO-8601 timestamp string (or datetime) into timezone-aware UTC."""
    if raw is None:
        return None
    if isinstance(raw, datetime):
        return _ensure_utc(raw)
    text = str(raw).strip()
    if not text:
        return None
    try:
        dt = datetime.fromisoformat(text)
    except ValueError:
        return None
    return _ensure_utc(dt)


def format_utc_iso(dt: datetime) -> str:
    """Format a datetime as canonical UTC ISO-8601 with trailing Z (second precision)."""
    return _ensure_utc(dt).replace(microsecond=0).strftime("%Y-%m-%dT%H:%M:%SZ")


def make_slot_key(local_dt: datetime, tz_name: str) -> str:
    """Build deterministic slot key '<YYYY-MM-DD>@<HH:MM>@<tz_name>'."""
    return f"{local_dt.strftime('%Y-%m-%d')}@{local_dt.strftime('%H:%M')}@{tz_name}"


def parse_daily_slots(raw: str | Sequence[str]) -> tuple[str, ...]:
    """Validate, normalize (HH:MM), deduplicate, and chronologically sort daily local slots."""
    if isinstance(raw, str):
        tokens = [part.strip() for part in raw.split(",") if part.strip()]
    else:
        tokens = [str(part).strip() for part in raw if str(part).strip()]

    if not tokens:
        raise ValueError("At least one daily slot in HH:MM format is required.")

    parsed: set[tuple[int, int]] = set()
    for token in tokens:
        match = _SLOT_RE.match(token)
        if not match:
            raise ValueError(f"Invalid daily slot {token!r}; expected HH:MM (00:00-23:59).")
        hour, minute = int(match.group(1)), int(match.group(2))
        if not (0 <= hour <= 23 and 0 <= minute <= 59):
            raise ValueError(f"Invalid daily slot {token!r}; hour must be 00-23 and minute 00-59.")
        parsed.add((hour, minute))

    return tuple(f"{h:02d}:{m:02d}" for h, m in sorted(parsed))


def _item_effective_utc(item: QueueItem) -> tuple[datetime | None, bool]:
    """Return (effective_utc_dt, is_explicitly_scheduled_timestamp) for a QueueItem."""
    sched_dt = parse_utc_timestamp(getattr(item, "scheduled_for_utc", None))
    if sched_dt is not None:
        return sched_dt, True

    ext = getattr(item, "external_ids", None)
    if isinstance(ext, dict):
        ext_sched = parse_utc_timestamp(ext.get("scheduled_date"))
        if ext_sched is not None:
            return ext_sched, True

    pub_dt = parse_utc_timestamp(getattr(item, "published_at_utc", None))
    if pub_dt is not None:
        return pub_dt, False

    return None, False


def _cluster_unique_timestamps(
    timestamps: Sequence[str | datetime],
    tolerance_seconds: int = REMOTE_DEDUP_TOLERANCE_SECONDS,
) -> list[datetime]:
    """Collapse near-identical timestamps (e.g., 3 Buffer channels for 1 episode) into distinct slots."""
    parsed = sorted(dt for raw in timestamps if (dt := parse_utc_timestamp(raw)) is not None)
    clustered: list[datetime] = []
    for dt in parsed:
        if clustered and abs((dt - clustered[-1]).total_seconds()) <= tolerance_seconds:
            continue
        clustered.append(dt)
    return clustered


def compute_occupied_state(
    queue: PublishQueue,
    now_utc: datetime,
    tz_name: str = DEFAULT_TIMEZONE,
    remote_scheduled_utc: Sequence[str | datetime] | None = None,
    *,
    remote_channel_max_queue: int | None = None,
    dedup_tolerance_seconds: int = REMOTE_DEDUP_TOLERANCE_SECONDS,
) -> OccupiedState:
    """Compute per-UTC-day & per-local-day post counts, occupied slots, and future queue depth.

    Remote scheduled timestamps from Buffer are deduplicated both across channels and against
    local queue timestamps within +/-5 minutes so the same episode is never double-counted.
    """
    now = _ensure_utc(now_utc)
    tz = ZoneInfo(tz_name)

    utc_day_counts: dict[str, int] = {}
    local_day_counts: dict[str, int] = {}
    occupied_slot_keys: set[str] = set()
    local_timestamps: list[datetime] = []
    occupied_utc_timestamps: list[datetime] = []
    local_future_count = 0

    for item in queue.items:
        if item.status not in _COUNTED_STATUSES:
            continue
        item_dt, has_explicit_sched = _item_effective_utc(item)
        if item_dt is None:
            continue

        local_dt = item_dt.astimezone(tz)
        utc_date = item_dt.strftime("%Y-%m-%d")
        local_date = local_dt.strftime("%Y-%m-%d")
        utc_day_counts[utc_date] = utc_day_counts.get(utc_date, 0) + 1
        local_day_counts[local_date] = local_day_counts.get(local_date, 0) + 1

        if getattr(item, "slot_key", None):
            occupied_slot_keys.add(str(item.slot_key))
        occupied_slot_keys.add(make_slot_key(local_dt, tz_name))

        local_timestamps.append(item_dt)
        occupied_utc_timestamps.append(item_dt)

        if item_dt > now and (item.status == "scheduled" or (item.status == "partial" and has_explicit_sched)):
            local_future_count += 1

    extra_remote_future_count = 0
    remote_future_count = 0
    if remote_scheduled_utc:
        unique_remote = _cluster_unique_timestamps(remote_scheduled_utc, tolerance_seconds=dedup_tolerance_seconds)
        for rdt in unique_remote:
            if rdt > now:
                remote_future_count += 1
            matches_local = any(
                abs((rdt - ldt).total_seconds()) <= dedup_tolerance_seconds for ldt in local_timestamps
            )
            if matches_local:
                continue

            rlocal = rdt.astimezone(tz)
            rutc_date = rdt.strftime("%Y-%m-%d")
            rlocal_date = rlocal.strftime("%Y-%m-%d")
            utc_day_counts[rutc_date] = utc_day_counts.get(rutc_date, 0) + 1
            local_day_counts[rlocal_date] = local_day_counts.get(rlocal_date, 0) + 1
            occupied_slot_keys.add(make_slot_key(rlocal, tz_name))
            occupied_utc_timestamps.append(rdt)
            if rdt > now:
                extra_remote_future_count += 1

    active_future_count = local_future_count + extra_remote_future_count
    effective_remote_queue_count = max(
        active_future_count,
        remote_future_count,
        int(remote_channel_max_queue or 0),
    )

    return OccupiedState(
        utc_day_counts=utc_day_counts,
        local_day_counts=local_day_counts,
        occupied_slot_keys=occupied_slot_keys,
        occupied_utc_timestamps=occupied_utc_timestamps,
        active_future_count=active_future_count,
        local_future_count=local_future_count,
        remote_future_count=remote_future_count,
        effective_remote_queue_count=effective_remote_queue_count,
    )


def plan_upcoming_slots(
    queue: PublishQueue,
    now_utc: datetime,
    *,
    horizon_slots: int = DEFAULT_HORIZON_SLOTS,
    max_per_day: int = DEFAULT_MAX_PER_DAY,
    tz_name: str = DEFAULT_TIMEZONE,
    daily_slots: str | Sequence[str] = DEFAULT_DAILY_SLOTS,
    min_lead_minutes: int = MIN_LEAD_MINUTES,
    remote_scheduled_utc: Sequence[str | datetime] | None = None,
    max_buffer_queue: int = DEFAULT_MAX_BUFFER_QUEUE,
    remote_channel_max_queue: int | None = None,
    max_search_days: int = 45,
) -> list[PlannedSlot]:
    """Plan upcoming future publication slots obeying horizon, Buffer cap, lead time, and dual-date caps."""
    if horizon_slots < 0:
        raise ValueError("horizon_slots must be >= 0")
    if max_per_day < 1:
        raise ValueError("max_per_day must be >= 1")
    if min_lead_minutes < 0:
        raise ValueError("min_lead_minutes must be >= 0")
    if max_buffer_queue < 0:
        raise ValueError("max_buffer_queue must be >= 0")

    parsed_slots = parse_daily_slots(daily_slots)
    now = _ensure_utc(now_utc)
    tz = ZoneInfo(tz_name)

    state = compute_occupied_state(
        queue,
        now,
        tz_name=tz_name,
        remote_scheduled_utc=remote_scheduled_utc,
        remote_channel_max_queue=remote_channel_max_queue,
    )

    needed = min(
        max(0, horizon_slots - state.active_future_count),
        max(0, max_buffer_queue - state.effective_remote_queue_count),
    )
    if needed == 0:
        return []

    earliest_utc = now + timedelta(minutes=min_lead_minutes)
    utc_counts = dict(state.utc_day_counts)
    local_counts = dict(state.local_day_counts)
    occupied_keys = set(state.occupied_slot_keys)
    occupied_dts = list(state.occupied_utc_timestamps)

    start_local_date = now.astimezone(tz).date()
    planned: list[PlannedSlot] = []

    for day_offset in range(max_search_days + 1):
        cand_local_date = start_local_date + timedelta(days=day_offset)
        local_date_str = cand_local_date.isoformat()

        for slot_str in parsed_slots:
            hour, minute = (int(part) for part in slot_str.split(":"))
            cand_local_dt = datetime.combine(cand_local_date, time(hour, minute), tzinfo=tz)
            cand_utc_dt = cand_local_dt.astimezone(UTC)

            if cand_utc_dt < earliest_utc:
                continue

            slot_key = make_slot_key(cand_local_dt, tz_name)
            if slot_key in occupied_keys:
                continue
            if any(abs((cand_utc_dt - odt).total_seconds()) <= REMOTE_DEDUP_TOLERANCE_SECONDS for odt in occupied_dts):
                continue

            utc_date_str = cand_utc_dt.strftime("%Y-%m-%d")
            if utc_counts.get(utc_date_str, 0) >= max_per_day:
                continue
            if local_counts.get(local_date_str, 0) >= max_per_day:
                continue

            planned.append(
                PlannedSlot(
                    due_at_utc=format_utc_iso(cand_utc_dt),
                    due_at_local=cand_local_dt.isoformat(),
                    slot_key=slot_key,
                    utc_date=utc_date_str,
                    local_date=local_date_str,
                    slot_time_local=slot_str,
                )
            )
            utc_counts[utc_date_str] = utc_counts.get(utc_date_str, 0) + 1
            local_counts[local_date_str] = local_counts.get(local_date_str, 0) + 1
            occupied_keys.add(slot_key)
            occupied_dts.append(cand_utc_dt)

            if len(planned) >= needed:
                return planned

    return planned


def find_due_catchup_slot(
    queue: PublishQueue,
    now_utc: datetime,
    *,
    max_per_day: int = DEFAULT_MAX_PER_DAY,
    tz_name: str = DEFAULT_TIMEZONE,
    daily_slots: str | Sequence[str] = DEFAULT_DAILY_SLOTS,
) -> PlannedSlot | None:
    """For providers without native scheduling, return at most one due slot for today respecting daily caps."""
    if max_per_day < 1:
        raise ValueError("max_per_day must be >= 1")

    parsed_slots = parse_daily_slots(daily_slots)
    now = _ensure_utc(now_utc)
    tz = ZoneInfo(tz_name)

    state = compute_occupied_state(queue, now, tz_name=tz_name)
    now_local = now.astimezone(tz)
    local_date = now_local.date()
    local_date_str = local_date.isoformat()
    utc_date_str = now.strftime("%Y-%m-%d")

    if state.utc_day_counts.get(utc_date_str, 0) >= max_per_day:
        return None
    if state.local_day_counts.get(local_date_str, 0) >= max_per_day:
        return None

    due_today: list[PlannedSlot] = []
    for slot_str in parsed_slots:
        hour, minute = (int(part) for part in slot_str.split(":"))
        cand_local_dt = datetime.combine(local_date, time(hour, minute), tzinfo=tz)
        cand_utc_dt = cand_local_dt.astimezone(UTC)
        if cand_utc_dt <= now:
            due_today.append(
                PlannedSlot(
                    due_at_utc=format_utc_iso(cand_utc_dt),
                    due_at_local=cand_local_dt.isoformat(),
                    slot_key=make_slot_key(cand_local_dt, tz_name),
                    utc_date=cand_utc_dt.strftime("%Y-%m-%d"),
                    local_date=local_date_str,
                    slot_time_local=slot_str,
                )
            )

    if not due_today:
        return None

    published_today = state.local_day_counts.get(local_date_str, 0)
    if published_today >= len(due_today):
        return None

    # Prefer the first unoccupied due slot starting from index published_today, falling back to any unoccupied due slot
    for slot in due_today[published_today:]:
        if slot.slot_key not in state.occupied_slot_keys:
            return slot
    for slot in due_today:
        if slot.slot_key not in state.occupied_slot_keys:
            return slot
    return None
