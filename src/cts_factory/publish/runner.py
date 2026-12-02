"""Orchestrator for automated batch publishing from publish_queue.json."""

from __future__ import annotations

import os
import urllib.error
import urllib.request
from collections.abc import Sequence
from datetime import UTC, datetime
from pathlib import Path
from typing import Any
from zoneinfo import ZoneInfo

from cts_factory.publish.connectors import PublishPayload, dispatch_publish
from cts_factory.publish.queue import (
    PublishQueue,
    QueueItem,
    sync_publish_queue,
    validate_episode_ready_to_publish,
)
from cts_factory.publish.schedule import (
    DEFAULT_DAILY_SLOTS,
    DEFAULT_HORIZON_SLOTS,
    DEFAULT_MAX_BUFFER_QUEUE,
    DEFAULT_MAX_PER_DAY,
    DEFAULT_TIMEZONE,
    MIN_LEAD_MINUTES,
    PlannedSlot,
    compute_occupied_state,
    find_due_catchup_slot,
    format_utc_iso,
    parse_daily_slots,
    plan_upcoming_slots,
)

NATIVE_SCHEDULE_PROVIDERS = frozenset({"buffer", "upload_post"})
URL_BASED_PROVIDERS = frozenset({"buffer", "ayrshare", "webhook", "instagram_direct"})
LOW_QUEUE_WARNING_THRESHOLD = 4
MEDIA_CHECK_USER_AGENT = "FailSafeLab-CTS-MediaPreflight/1.0"


def _resolve_media_urls(slug: str) -> tuple[str, str]:
    """Compute public HTTPS URLs for video & cover (custom PUBLISH_MEDIA_BASE_URL or pinned main ref)."""
    custom_base = (os.environ.get("PUBLISH_MEDIA_BASE_URL") or "").strip().rstrip("/")
    if custom_base:
        return f"{custom_base}/{slug}/{slug}.mp4", f"{custom_base}/{slug}/cover.jpg"

    repo = (os.environ.get("GITHUB_REPOSITORY") or "rradkch-svg/CTS").strip()
    ref = (os.environ.get("PUBLISH_MEDIA_REF") or "main").strip() or "main"
    raw_base = f"https://raw.githubusercontent.com/{repo}/{ref}/episodios/{slug}"
    return f"{raw_base}/{slug}.mp4", f"{raw_base}/cover.jpg"


def _check_single_url_reachable(url: str, *, require_nonempty: bool = False, timeout: int = 15) -> tuple[bool, str]:
    headers = {"User-Agent": MEDIA_CHECK_USER_AGENT}
    req = urllib.request.Request(url, headers=headers, method="HEAD")
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            status = getattr(resp, "status", 200)
            if not (200 <= status < 300):
                return False, f"HTTP {status} for {url}"
            if require_nonempty:
                cl = resp.headers.get("Content-Length") if resp.headers else None
                if cl is not None:
                    try:
                        if int(cl) <= 0:
                            return False, f"Empty Content-Length ({cl}) for {url}"
                    except ValueError:
                        pass
            return True, "ok"
    except urllib.error.HTTPError as exc:
        if exc.code == 405:
            # Fallback to 1-byte ranged GET if host disallows HEAD
            get_req = urllib.request.Request(url, headers={**headers, "Range": "bytes=0-0"}, method="GET")
            try:
                with urllib.request.urlopen(get_req, timeout=timeout) as resp:
                    status = getattr(resp, "status", 200)
                    if 200 <= status < 300:
                        return True, "ok"
                    return False, f"HTTP {status} (Range GET) for {url}"
            except Exception as get_exc:
                return False, f"Media URL pre-flight failed for {url}: {get_exc}"
        return False, f"HTTP {exc.code} for {url}"
    except Exception as exc:
        return False, f"Network error checking {url}: {exc}"


def _verify_media_url_reachable(
    video_url: str,
    cover_url: str | None = None,
    *,
    timeout: int = 15,
) -> tuple[bool, str]:
    """Pre-flight HTTP HEAD verification ensuring public MP4 (and optional cover) URLs return 2xx."""
    ok, reason = _check_single_url_reachable(video_url, require_nonempty=True, timeout=timeout)
    if not ok:
        return False, f"Pre-flight media check failed (video): {reason}"
    if cover_url and cover_url.strip():
        c_ok, c_reason = _check_single_url_reachable(cover_url.strip(), require_nonempty=False, timeout=timeout)
        if not c_ok:
            return False, f"Pre-flight media check failed (cover): {c_reason}"
    return True, "ok"


def _provider_needs_public_media_urls(provider: str, platforms: list[str]) -> bool:
    if provider in URL_BASED_PROVIDERS:
        return True
    return provider == "direct" and "instagram" in {p.lower() for p in platforms}


def _resolve_provider(explicit: str | None, *, dry_run: bool = False) -> str:
    if explicit and explicit.strip().lower() != "auto":
        return explicit.strip().lower()
    env_prov = (os.environ.get("PUBLISH_PROVIDER") or "").strip().lower()
    if env_prov:
        return env_prov
    if (os.environ.get("BUFFER_API_KEY") or "").strip():
        return "buffer"
    from cts_factory.publish.direct import has_direct_credentials

    if has_direct_credentials():
        return "direct"
    if (os.environ.get("PUBLISH_WEBHOOK_URL") or "").strip():
        return "webhook"
    if dry_run:
        return "dry_run"
    raise RuntimeError(
        "No publishing provider or credentials configured (PUBLISH_PROVIDER, BUFFER_API_KEY, "
        "direct YouTube/Instagram secrets, and PUBLISH_WEBHOOK_URL are all unset). "
        "Configure repository secrets or pass --dry-run explicitly."
    )


def _select_targets(
    items: list[QueueItem],
    now_utc: datetime,
    count: int,
    episode: str | None,
    batch: str | None,
    retry_failed: bool = False,
    retry_partial: bool = False,
) -> list[QueueItem]:
    if episode:
        selected: list[QueueItem] = []
        for it in items:
            if it.slug != episode:
                continue
            if retry_partial and it.has_partial_failures() or it.status == "pending" or retry_failed and it.status == "failed":
                selected.append(it)
        return selected

    selected = []
    for it in items:
        if batch and it.batch != batch:
            continue
        if retry_partial and not retry_failed:
            match = it.has_partial_failures()
        elif retry_partial and retry_failed:
            match = it.has_partial_failures() or it.is_due(now_utc, include_failed=True, include_partial=True)
        else:
            match = it.is_due(now_utc, include_failed=retry_failed)
        if match:
            selected.append(it)
            if len(selected) >= count:
                break
    return selected


def _resolve_target_platforms(item: QueueItem, platforms_override: list[str] | None) -> list[str]:
    if platforms_override:
        return [p.strip().lower() for p in platforms_override if p.strip()]
    env_plats = [p.strip().lower() for p in (os.environ.get("PUBLISH_PLATFORMS") or "").split(",") if p.strip()]
    return env_plats if env_plats else [p.strip().lower() for p in item.platforms if p.strip()]


def _merge_external_ids(
    old_ext: dict[str, Any] | None,
    new_resp: Any,
    merged_succeeded: list[str],
    merged_failed: dict[str, str],
) -> dict[str, Any]:
    """Merge new provider response with existing external_ids so per-platform post IDs are never lost."""
    prev = dict(old_ext) if isinstance(old_ext, dict) else {}
    if not isinstance(new_resp, dict):
        merged = dict(prev)
        merged["raw"] = str(new_resp)
        merged["succeeded_platforms"] = list(merged_succeeded)
        if merged_failed:
            merged["partial_failures"] = dict(merged_failed)
        else:
            merged.pop("partial_failures", None)
        return merged

    merged = dict(new_resp)
    if isinstance(prev.get("results"), dict) and isinstance(new_resp.get("results"), dict):
        merged["results"] = {**prev["results"], **new_resp["results"]}
    elif isinstance(prev.get("results"), dict) and "results" not in new_resp:
        merged["results"] = dict(prev["results"])

    if isinstance(prev.get("platform_urls"), dict) and isinstance(new_resp.get("platform_urls"), dict):
        merged["platform_urls"] = {**prev["platform_urls"], **new_resp["platform_urls"]}
    elif isinstance(prev.get("platform_urls"), dict) and "platform_urls" not in new_resp:
        merged["platform_urls"] = dict(prev["platform_urls"])

    merged["succeeded_platforms"] = list(merged_succeeded)
    if merged_failed:
        merged["partial_failures"] = dict(merged_failed)
    else:
        merged.pop("partial_failures", None)
    return merged


def _dispatch_single_item(
    *,
    repo_root: Path,
    queue: PublishQueue,
    qpath: Path,
    item: QueueItem,
    resolved_provider: str,
    effective_dry_run: bool,
    platforms_override: list[str] | None,
    scheduled_date: str | None,
    tz_name: str | None,
    add_to_queue: bool,
    planned_slot: PlannedSlot | None,
    verify_media_urls: bool,
    dispatch_clock_utc: datetime | None = None,
) -> tuple[dict[str, Any], int]:
    """Validate, pre-flight check, dispatch, and persist outcome for one QueueItem. Returns (result_dict, failure_inc)."""
    ready, reason, info = validate_episode_ready_to_publish(repo_root, item.slug)
    if not ready:
        item.last_error = reason
        if not effective_dry_run:
            queue.save(qpath)
        return {"slug": item.slug, "status": "blocked_qa", "provider": resolved_provider, "error": reason}, 1

    target_platforms = _resolve_target_platforms(item, platforms_override)
    prev_succeeded = item.effective_succeeded_platforms()
    if item.has_partial_failures() or prev_succeeded:
        dispatch_platforms = item.missing_platforms(target_platforms)
        if not dispatch_platforms:
            # All target platforms already succeeded — clear stale error/partial markers cleanly
            if not effective_dry_run:
                item.succeeded_platforms = list(dict.fromkeys(prev_succeeded))
                item.failed_platforms = {}
                item.last_error = None
                if item.status == "partial":
                    item.status = "scheduled" if item.scheduled_for_utc else "published"
                queue.save(qpath)
            return {
                "slug": item.slug,
                "status": "already_complete",
                "provider": resolved_provider,
                "succeeded_platforms": prev_succeeded,
            }, 0
    else:
        dispatch_platforms = list(target_platforms)

    meta = info["meta"]
    video_url, cover_url = _resolve_media_urls(item.slug)

    skip_env = (os.environ.get("PUBLISH_SKIP_MEDIA_CHECK") or "").strip() == "1"
    if (
        not effective_dry_run
        and verify_media_urls
        and not skip_env
        and _provider_needs_public_media_urls(resolved_provider, dispatch_platforms)
    ):
        media_ok, media_err = _verify_media_url_reachable(video_url, cover_url)
        if not media_ok:
            item.last_error = media_err
            if not effective_dry_run:
                queue.save(qpath)
            return {
                "slug": item.slug,
                "status": "blocked_media",
                "provider": resolved_provider,
                "video_url": video_url,
                "error": media_err,
            }, 1

    eff_scheduled_date = (
        planned_slot.due_at_utc
        if (planned_slot is not None and scheduled_date is None and resolved_provider in (NATIVE_SCHEDULE_PROVIDERS | {"dry_run"}))
        else ((scheduled_date or "").strip() or None)
    )

    payload = PublishPayload(
        episode_id=item.episode_id,
        slug=item.slug,
        platforms=dispatch_platforms,
        youtube_title=str(meta["youtube_title"]),
        youtube_description=str(meta.get("youtube_description", "")),
        caption=str(meta.get("ig_tiktok_caption", "")),
        hashtags=list(meta.get("hashtags", [])),
        pinned_comment=str(meta.get("pinned_comment", "")),
        mp4_path=info["mp4_path"],
        cover_path=info["cover_path"],
        cover_jpg_path=info.get("cover_jpg_path"),
        video_url=video_url,
        cover_url=cover_url,
        ai_disclosure=bool(meta.get("ai_disclosure", False)),
        language=str(meta.get("language", "en-US")),
        scheduled_date=eff_scheduled_date,
        timezone=(tz_name or "").strip() or None,
        add_to_queue=bool(add_to_queue),
        youtube_playlist_id=(os.environ.get("YOUTUBE_PLAYLIST_ID") or "").strip() or None,
        youtube_tags_override=[str(t) for t in (meta.get("youtube_tags") or []) if str(t).strip()],
        youtube_category_id=str(meta.get("youtube_category_id") or "28").strip() or "28",
    )

    if not effective_dry_run:
        item.attempts = int(item.attempts or 0) + 1

    try:
        resp = dispatch_publish(resolved_provider, payload, dry_run=effective_dry_run)
        if effective_dry_run:
            entry: dict[str, Any] = {
                "slug": item.slug,
                "status": "dry_run",
                "provider": resolved_provider,
                "platforms": dispatch_platforms,
                "response": resp,
            }
            if planned_slot is not None:
                entry["scheduled_for_utc"] = planned_slot.due_at_utc
                entry["scheduled_for_local"] = planned_slot.due_at_local
                entry["slot_key"] = planned_slot.slot_key
            return entry, 0

        raw_partial = resp.get("partial_failures") if isinstance(resp, dict) else None
        new_failed = (
            {str(k).strip().lower(): str(v) for k, v in raw_partial.items()}
            if isinstance(raw_partial, dict)
            else {}
        )

        if isinstance(resp, dict) and isinstance(resp.get("succeeded_platforms"), list) and resp["succeeded_platforms"]:
            new_succeeded = [str(p).strip().lower() for p in resp["succeeded_platforms"] if str(p).strip()]
        elif isinstance(resp, dict) and isinstance(resp.get("effective_platforms"), list) and not new_failed:
            new_succeeded = [str(p).strip().lower() for p in resp["effective_platforms"] if str(p).strip()]
        elif not new_failed:
            new_succeeded = list(dispatch_platforms)
        else:
            new_succeeded = []

        merged_succeeded = list(dict.fromkeys(prev_succeeded + new_succeeded))
        merged_failed = dict(item.effective_failed_platforms())
        for p in merged_succeeded:
            merged_failed.pop(p, None)
        merged_failed.update(new_failed)

        dispatch_state = str(resp.get("dispatch_state") or "published") if isinstance(resp, dict) else "published"
        if merged_failed:
            final_status = "partial"
            failure_inc = 1
            item.last_error = "; ".join(f"{p}: {err}" for p, err in merged_failed.items())
        else:
            if dispatch_state == "scheduled":
                final_status = "scheduled"
            elif dispatch_state == "submitted_async":
                final_status = "submitted"
            else:
                final_status = "published"
            failure_inc = 0
            item.last_error = None

        stamp_dt = dispatch_clock_utc if dispatch_clock_utc is not None else datetime.now(UTC)
        item.status = final_status
        item.published_at_utc = format_utc_iso(stamp_dt)
        item.provider = resolved_provider
        item.succeeded_platforms = merged_succeeded
        item.failed_platforms = merged_failed
        item.external_ids = _merge_external_ids(item.external_ids, resp, merged_succeeded, merged_failed)
        if eff_scheduled_date:
            item.scheduled_for_utc = eff_scheduled_date
        if planned_slot is not None:
            item.slot_key = planned_slot.slot_key
        queue.save(qpath)

        out_entry: dict[str, Any] = {
            "slug": item.slug,
            "status": final_status,
            "provider": resolved_provider,
            "platforms": dispatch_platforms,
            "succeeded_platforms": merged_succeeded,
            "response": resp,
        }
        if merged_failed:
            out_entry["failed_platforms"] = merged_failed
            out_entry["error"] = item.last_error
        if planned_slot is not None:
            out_entry["scheduled_for_utc"] = planned_slot.due_at_utc
            out_entry["scheduled_for_local"] = planned_slot.due_at_local
            out_entry["slot_key"] = planned_slot.slot_key
        elif eff_scheduled_date:
            out_entry["scheduled_for_utc"] = eff_scheduled_date
        return out_entry, failure_inc
    except Exception as exc:
        err_msg = str(exc)
        if not effective_dry_run:
            item.provider = resolved_provider
            item.last_error = err_msg
            if prev_succeeded:
                # Preserve prior platform successes so subsequent --retry-partial never duplicates them
                item.status = "partial"
                item.succeeded_platforms = list(prev_succeeded)
                merged_failed = dict(item.effective_failed_platforms())
                for p in dispatch_platforms:
                    merged_failed[p] = err_msg
                item.failed_platforms = merged_failed
            else:
                item.status = "failed"
                item.failed_platforms = {p: err_msg for p in dispatch_platforms}
            queue.save(qpath)
        return {
            "slug": item.slug,
            "status": "partial" if prev_succeeded else "failed",
            "provider": resolved_provider,
            "platforms": dispatch_platforms,
            "error": err_msg,
        }, 1


def run_publish_batch(
    repo_root: Path,
    count: int = 1,
    episode: str | None = None,
    batch: str | None = None,
    provider: str | None = None,
    dry_run: bool = False,
    queue_path: Path | None = None,
    platforms_override: list[str] | None = None,
    scheduled_date: str | None = None,
    tz_name: str | None = None,
    add_to_queue: bool = False,
    retry_failed: bool = False,
    retry_partial: bool = False,
    verify_media_urls: bool = True,
    now_utc: datetime | None = None,
) -> dict[str, Any]:
    """Publish up to `count` pending/failed/partial QA-verified episodes and persist queue per episode."""
    if count < 1:
        raise ValueError("count must be >= 1")

    resolved_provider = _resolve_provider(provider, dry_run=dry_run)
    effective_dry_run = dry_run or (resolved_provider == "dry_run")
    qpath = queue_path or (repo_root / "publish_queue.json")
    queue = sync_publish_queue(repo_root, queue_path=qpath, save=not effective_dry_run)
    now = (now_utc or datetime.now(UTC)).astimezone(UTC)

    targets = _select_targets(
        queue.items,
        now,
        count=count,
        episode=episode,
        batch=batch,
        retry_failed=retry_failed,
        retry_partial=retry_partial,
    )
    results: list[dict[str, Any]] = []
    failures = 0

    for item in targets:
        res_entry, fail_inc = _dispatch_single_item(
            repo_root=repo_root,
            queue=queue,
            qpath=qpath,
            item=item,
            resolved_provider=resolved_provider,
            effective_dry_run=effective_dry_run,
            platforms_override=platforms_override,
            scheduled_date=scheduled_date,
            tz_name=tz_name,
            add_to_queue=add_to_queue,
            planned_slot=None,
            verify_media_urls=verify_media_urls,
            dispatch_clock_utc=now if now_utc is not None else None,
        )
        results.append(res_entry)
        failures += fail_inc

    return {
        "mode": "retry_partial" if retry_partial else "publish_now",
        "provider": resolved_provider,
        "dry_run": effective_dry_run,
        "now_utc": format_utc_iso(now),
        "selected": len(targets),
        "failures": failures,
        "pending_remaining": sum(1 for it in queue.items if it.status == "pending"),
        "warnings": [],
        "results": results,
    }


def run_refill_schedule(
    repo_root: Path,
    *,
    horizon_slots: int = DEFAULT_HORIZON_SLOTS,
    daily_slots: str | Sequence[str] = DEFAULT_DAILY_SLOTS,
    max_per_day: int = DEFAULT_MAX_PER_DAY,
    tz_name: str = DEFAULT_TIMEZONE,
    min_lead_minutes: int = MIN_LEAD_MINUTES,
    max_buffer_queue: int = DEFAULT_MAX_BUFFER_QUEUE,
    provider: str | None = None,
    dry_run: bool = False,
    queue_path: Path | None = None,
    platforms_override: list[str] | None = None,
    batch: str | None = None,
    now_utc: datetime | None = None,
    verify_media_urls: bool = True,
) -> dict[str, Any]:
    """Refill a rolling native schedule horizon (e.g. Buffer customScheduled) or catch up one due slot."""
    parsed_slots = parse_daily_slots(daily_slots)
    resolved_provider = _resolve_provider(provider, dry_run=dry_run)
    effective_dry_run = dry_run or (resolved_provider == "dry_run")
    qpath = queue_path or (repo_root / "publish_queue.json")
    queue = sync_publish_queue(repo_root, queue_path=qpath, save=not effective_dry_run)
    now = (now_utc or datetime.now(UTC)).astimezone(UTC)

    warnings: list[str] = []
    remote_due_at: list[str] | None = None
    remote_channel_max: int | None = None
    uses_native_schedule = (resolved_provider in NATIVE_SCHEDULE_PROVIDERS) or (resolved_provider == "dry_run")

    if uses_native_schedule:
        if resolved_provider == "buffer" and not effective_dry_run:
            from cts_factory.publish.buffer import get_buffer_remote_schedule_state

            remote_state, remote_warnings = get_buffer_remote_schedule_state()
            warnings.extend(remote_warnings)
            if remote_state is not None:
                remote_due_at = list(remote_state.get("scheduled_due_at_utc") or [])
                remote_channel_max = int(remote_state.get("max_channel_queue") or 0)

        occupied = compute_occupied_state(
            queue,
            now,
            tz_name=tz_name,
            remote_scheduled_utc=remote_due_at,
            remote_channel_max_queue=remote_channel_max,
        )
        planned_slots = plan_upcoming_slots(
            queue,
            now,
            horizon_slots=horizon_slots,
            max_per_day=max_per_day,
            tz_name=tz_name,
            daily_slots=parsed_slots,
            min_lead_minutes=min_lead_minutes,
            remote_scheduled_utc=remote_due_at,
            max_buffer_queue=max_buffer_queue,
            remote_channel_max_queue=remote_channel_max,
        )
        targets = (
            _select_targets(queue.items, now, count=len(planned_slots), episode=None, batch=batch, retry_failed=False)
            if planned_slots
            else []
        )
        pairs = list(zip(targets, planned_slots))
    else:
        occupied = compute_occupied_state(queue, now, tz_name=tz_name)
        catchup_slot = find_due_catchup_slot(
            queue,
            now,
            max_per_day=max_per_day,
            tz_name=tz_name,
            daily_slots=parsed_slots,
        )
        planned_slots = [catchup_slot] if catchup_slot is not None else []
        targets = (
            _select_targets(queue.items, now, count=1, episode=None, batch=batch, retry_failed=False)
            if catchup_slot is not None
            else []
        )
        pairs = list(zip(targets, planned_slots))

    results: list[dict[str, Any]] = []
    failures = 0

    for item, slot in pairs:
        res_entry, fail_inc = _dispatch_single_item(
            repo_root=repo_root,
            queue=queue,
            qpath=qpath,
            item=item,
            resolved_provider=resolved_provider,
            effective_dry_run=effective_dry_run,
            platforms_override=platforms_override,
            scheduled_date=slot.due_at_utc if uses_native_schedule else None,
            tz_name=tz_name,
            add_to_queue=False,
            planned_slot=slot,
            verify_media_urls=verify_media_urls,
            dispatch_clock_utc=now if now_utc is not None else None,
        )
        results.append(res_entry)
        failures += fail_inc

    return {
        "mode": "refill_schedule" if uses_native_schedule else "catchup_schedule",
        "provider": resolved_provider,
        "dry_run": effective_dry_run,
        "now_utc": format_utc_iso(now),
        "timezone": tz_name,
        "daily_slots": list(parsed_slots),
        "max_per_day": max_per_day,
        "horizon_slots": horizon_slots,
        "max_buffer_queue": max_buffer_queue,
        "active_future_before": occupied.active_future_count,
        "effective_remote_queue_before": occupied.effective_remote_queue_count,
        "planned_slots": [
            {
                "due_at_utc": s.due_at_utc,
                "due_at_local": s.due_at_local,
                "slot_key": s.slot_key,
            }
            for s in planned_slots
        ],
        "selected": len(pairs),
        "failures": failures,
        "pending_remaining": sum(1 for it in queue.items if it.status == "pending"),
        "warnings": warnings,
        "results": results,
    }


def format_step_summary(
    result: dict[str, Any],
    queue: PublishQueue,
    *,
    tz_name: str = DEFAULT_TIMEZONE,
    now_utc: datetime | None = None,
) -> str:
    """Format a rich Markdown summary for GitHub Actions $GITHUB_STEP_SUMMARY."""
    now = (now_utc or datetime.now(UTC)).astimezone(UTC)
    tz = ZoneInfo(tz_name)
    now_local = now.astimezone(tz)

    failures = int(result.get("failures") or 0)
    dry_run = bool(result.get("dry_run", False))
    mode = str(result.get("mode") or "publish")
    provider = str(result.get("provider") or "unknown")
    icon = "🧪" if dry_run else ("✅" if failures == 0 else "❌")

    counts = {
        "total": len(queue.items),
        "published": sum(1 for it in queue.items if it.status == "published"),
        "scheduled": sum(1 for it in queue.items if it.status == "scheduled"),
        "partial": sum(1 for it in queue.items if it.status == "partial"),
        "pending": sum(1 for it in queue.items if it.status == "pending"),
        "failed": sum(1 for it in queue.items if it.status == "failed"),
    }
    legacy_or_active_partials = [it for it in queue.items if it.has_partial_failures()]

    lines: list[str] = [
        f"## {icon} Auto-Publish Summary (`{mode}`)",
        "",
        f"- **Run time (UTC):** `{format_utc_iso(now)}`",
        f"- **Run time ({tz_name}):** `{now_local.strftime('%Y-%m-%d %H:%M:%S %Z')}`",
        f"- **Provider:** `{provider}` | **Dry run:** `{dry_run}` | **Selected:** `{result.get('selected', 0)}` | **Failures:** `{failures}`",
    ]
    if result.get("daily_slots"):
        lines.append(
            f"- **Schedule policy:** slots `{', '.join(result['daily_slots'])}` ({tz_name}), "
            f"max `{result.get('max_per_day', DEFAULT_MAX_PER_DAY)}/day` (UTC + local), "
            f"horizon `{result.get('horizon_slots', DEFAULT_HORIZON_SLOTS)}` slots"
        )
    lines.append("")

    # Queue health alerts
    pending = counts["pending"]
    if pending == 0:
        lines.append(
            "> 🚨 **QUEUE EMPTY:** `0` pending episodes left in `publish_queue.json`. "
            "Render and merge a new episode batch immediately!"
        )
        lines.append("")
    elif pending <= LOW_QUEUE_WARNING_THRESHOLD:
        days_left = pending / max(1, int(result.get("max_per_day") or DEFAULT_MAX_PER_DAY))
        lines.append(
            f"> ⚠️ **LOW QUEUE WARNING:** Only `{pending}` pending episode(s) left "
            f"(~{days_left:.1f} days of runway). Produce and merge a new batch soon."
        )
        lines.append("")

    if legacy_or_active_partials:
        lines.append("> ⚠️ **PARTIAL FAILURES DETECTED:** One or more episodes are missing platforms. Run `mode=retry_partial` to backfill without duplicating already-published platforms:")
        for it in legacy_or_active_partials:
            missing = it.missing_platforms()
            failed_map = it.effective_failed_platforms()
            err_preview = "; ".join(f"{p}: {e[:120]}" for p, e in failed_map.items())
            lines.append(f"> - `{it.slug}` (status=`{it.status}`, missing=`{', '.join(missing) or 'none'}`): {err_preview}")
        lines.append("")

    for warn in result.get("warnings") or []:
        lines.append(f"> ⚠️ {warn}")
    if result.get("warnings"):
        lines.append("")

    # Queue overview table
    lines.extend(
        [
            "### Queue Backlog",
            "| Total | Published | Scheduled | Partial | Pending | Failed |",
            "|---:|---:|---:|---:|---:|---:|",
            f"| {counts['total']} | {counts['published']} | {counts['scheduled']} | {counts['partial']} | {counts['pending']} | {counts['failed']} |",
            "",
        ]
    )

    # Dispatched / Planned episodes table
    entries = result.get("results") or []
    if entries:
        lines.extend(
            [
                "### Dispatched / Planned Slots",
                "| Episode | Status | Slot (Local) | Slot (UTC) | Platforms | Notes / Error |",
                "|---|---|---|---|---|---|",
            ]
        )
        for entry in entries:
            slug = str(entry.get("slug") or "")
            status = str(entry.get("status") or "")
            local_slot = str(entry.get("scheduled_for_local") or "—")
            utc_slot = str(entry.get("scheduled_for_utc") or "—")
            plats = ", ".join(entry.get("platforms") or entry.get("succeeded_platforms") or []) or "—"
            note = str(entry.get("error") or "")
            if not note and isinstance(entry.get("response"), dict):
                wlist = entry["response"].get("warnings") or []
                note = "; ".join(str(w) for w in wlist[:2])
            note = (note or "OK").replace("|", "/").replace("\n", " ")[:180]
            lines.append(f"| `{slug}` | `{status}` | `{local_slot}` | `{utc_slot}` | `{plats}` | {note} |")
        lines.append("")
    else:
        lines.append("_No episodes dispatched in this run (horizon already full, daily cap reached, or no eligible items)._")
        lines.append("")

    return "\n".join(lines)

