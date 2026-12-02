"""Persistent idempotent publishing queue (publish_queue.json) with strict QA gate enforcement."""

from __future__ import annotations

import copy
import json
import re
from dataclasses import asdict, dataclass, field, fields
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

DEFAULT_PLATFORMS = ["youtube", "tiktok", "instagram"]
_KNOWN_PLATFORMS = frozenset(
    {"youtube", "tiktok", "instagram", "facebook", "linkedin", "x", "threads", "pinterest", "bluesky"}
)
_EPISODE_NUM_RE = re.compile(r"^ep(\d+)", re.IGNORECASE)
_STATUS_RANK = {
    "pending": 0,
    "failed": 1,
    "partial": 2,
    "submitted": 3,
    "scheduled": 4,
    "published": 5,
    "skipped": 5,
}


def _episode_sort_key(path: Path) -> tuple[int, int, str]:
    match = _EPISODE_NUM_RE.match(path.name)
    if match:
        return (0, int(match.group(1)), path.name.lower())
    return (1, 0, path.name.lower())


@dataclass
class QueueItem:
    episode_id: str
    slug: str
    status: str = "pending"  # pending | published | scheduled | submitted | partial | failed | skipped
    platforms: list[str] = field(default_factory=lambda: list(DEFAULT_PLATFORMS))
    batch: str = "daily"
    publish_after_utc: str | None = None
    published_at_utc: str | None = None
    scheduled_for_utc: str | None = None
    slot_key: str | None = None
    provider: str | None = None
    external_ids: dict[str, Any] = field(default_factory=dict)
    succeeded_platforms: list[str] = field(default_factory=list)
    failed_platforms: dict[str, str] = field(default_factory=dict)
    attempts: int = 0
    last_error: str | None = None

    def effective_failed_platforms(self) -> dict[str, str]:
        """Return merged failed platform errors (explicit field + legacy external_ids.partial_failures)."""
        merged: dict[str, str] = {}
        ext = self.external_ids if isinstance(self.external_ids, dict) else {}
        legacy_partial = ext.get("partial_failures")
        if isinstance(legacy_partial, dict):
            for plat, err in legacy_partial.items():
                key = str(plat).strip().lower()
                if key:
                    merged[key] = str(err)
        if isinstance(self.failed_platforms, dict):
            for plat, err in self.failed_platforms.items():
                key = str(plat).strip().lower()
                if key:
                    merged[key] = str(err)
        # Never report a platform as failed if it was recorded as explicitly succeeded
        explicit_ok = {str(p).strip().lower() for p in (self.succeeded_platforms or []) if str(p).strip()}
        for plat in explicit_ok:
            if plat not in (self.failed_platforms or {}):
                merged.pop(plat, None)
        return merged

    def effective_succeeded_platforms(self) -> list[str]:
        """Return deduplicated succeeded platforms (explicit field + legacy external_ids results/keys)."""
        ordered: list[str] = []
        seen: set[str] = set()

        def _add(plat: Any) -> None:
            key = str(plat).strip().lower()
            if key and key not in seen:
                seen.add(key)
                ordered.append(key)

        for plat in self.succeeded_platforms or []:
            _add(plat)

        ext = self.external_ids if isinstance(self.external_ids, dict) else {}
        ext_failed = set(self.effective_failed_platforms().keys())

        ext_succ = ext.get("succeeded_platforms")
        if isinstance(ext_succ, list):
            for plat in ext_succ:
                if str(plat).strip().lower() not in ext_failed:
                    _add(plat)

        ext_results = ext.get("results")
        if isinstance(ext_results, dict):
            for plat, info in ext_results.items():
                key = str(plat).strip().lower()
                if key in ext_failed:
                    continue
                if isinstance(info, dict):
                    if info.get("success") is not False and not info.get("error"):
                        _add(key)
                elif info:
                    _add(key)

        ext_urls = ext.get("platform_urls")
        if isinstance(ext_urls, dict):
            for plat, url in ext_urls.items():
                key = str(plat).strip().lower()
                if url and key not in ext_failed:
                    _add(key)

        for key, val in ext.items():
            norm = str(key).strip().lower()
            if norm not in _KNOWN_PLATFORMS or norm in ext_failed or not val:
                continue
            if isinstance(val, dict):
                if val.get("success") is not False and not val.get("error"):
                    _add(norm)
            else:
                _add(norm)

        return ordered

    def missing_platforms(self, target_platforms: list[str] | None = None) -> list[str]:
        """Return requested target platforms that have not yet succeeded for this item."""
        targets = target_platforms if target_platforms is not None else self.platforms
        succeeded = set(self.effective_succeeded_platforms())
        missing: list[str] = []
        seen: set[str] = set()
        for plat in targets:
            key = str(plat).strip().lower()
            if key and key not in seen and key not in succeeded:
                seen.add(key)
                missing.append(key)
        return missing

    def has_partial_failures(self) -> bool:
        """True if item is marked partial or has legacy/explicit per-platform failures."""
        return self.status == "partial" or bool(self.effective_failed_platforms())

    def is_due(self, now_utc: datetime, include_failed: bool = False, include_partial: bool = False) -> bool:
        allowed = {"pending"}
        if include_failed:
            allowed.add("failed")
        if include_partial:
            allowed.add("partial")
        if self.status not in allowed and not (include_partial and self.has_partial_failures()):
            return False
        if not self.publish_after_utc:
            return True
        target = datetime.fromisoformat(self.publish_after_utc)
        if target.tzinfo is None:
            target = target.replace(tzinfo=UTC)
        return now_utc >= target


_QUEUE_ITEM_FIELDS = frozenset(f.name for f in fields(QueueItem))


@dataclass
class PublishQueue:
    version: int = 1
    channel_name: str = "FailSafe Lab"
    default_platforms: list[str] = field(default_factory=lambda: list(DEFAULT_PLATFORMS))
    items: list[QueueItem] = field(default_factory=list)

    @classmethod
    def load(cls, path: Path) -> PublishQueue:
        if not path.is_file():
            return cls()
        raw = json.loads(path.read_text(encoding="utf-8"))
        items: list[QueueItem] = []
        for raw_item in raw.get("items", []):
            if not isinstance(raw_item, dict):
                continue
            filtered = {k: v for k, v in raw_item.items() if k in _QUEUE_ITEM_FIELDS}
            if filtered.get("platforms") is None:
                filtered["platforms"] = list(raw.get("default_platforms", DEFAULT_PLATFORMS))
            if filtered.get("external_ids") is None:
                filtered["external_ids"] = {}
            if filtered.get("succeeded_platforms") is None:
                filtered["succeeded_platforms"] = []
            if filtered.get("failed_platforms") is None:
                filtered["failed_platforms"] = {}
            if filtered.get("attempts") is None:
                filtered["attempts"] = 0
            else:
                filtered["attempts"] = int(filtered["attempts"])
            items.append(QueueItem(**filtered))
        return cls(
            version=int(raw.get("version", 1)),
            channel_name=str(raw.get("channel_name", "FailSafe Lab")),
            default_platforms=list(raw.get("default_platforms", DEFAULT_PLATFORMS)),
            items=items,
        )

    def save(self, path: Path) -> None:
        payload = {
            "version": self.version,
            "channel_name": self.channel_name,
            "default_platforms": self.default_platforms,
            "items": [asdict(item) for item in self.items],
        }
        path.write_text(json.dumps(payload, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")

    def get_by_slug(self, slug: str) -> QueueItem | None:
        for item in self.items:
            if item.slug == slug:
                return item
        return None


def validate_episode_ready_to_publish(repo_root: Path, slug: str) -> tuple[bool, str, dict[str, Any]]:
    """Enforce mandatory QA & packaging gate before allowing automated publication."""
    ep_dir = repo_root / "episodios" / slug
    mp4_path = ep_dir / f"{slug}.mp4"
    cover_path = ep_dir / "cover.png"
    cover_jpg_path = ep_dir / "cover.jpg"
    meta_path = ep_dir / "publish_meta.json"
    qa_path = ep_dir / "qa_report.json"

    for label, p in (
        ("MP4", mp4_path),
        ("cover.png", cover_path),
        ("publish_meta.json", meta_path),
        ("qa_report.json", qa_path),
    ):
        if not p.is_file():
            return False, f"Missing required artifact {label} at {p}", {}

    qa = json.loads(qa_path.read_text(encoding="utf-8"))
    if not qa.get("passed", False):
        return False, f"QA gate failed for {slug}: {qa.get('violations', [])}", {}

    meta = json.loads(meta_path.read_text(encoding="utf-8"))
    return True, "ok", {
        "mp4_path": mp4_path,
        "cover_path": cover_path,
        "cover_jpg_path": cover_jpg_path if cover_jpg_path.is_file() else None,
        "meta": meta,
        "qa": qa,
    }


def sync_publish_queue(
    repo_root: Path,
    queue_path: Path | None = None,
    *,
    save: bool = True,
) -> PublishQueue:
    """Discover all QA-passed episodes under episodios/ and append missing entries without clobbering state."""
    qpath = queue_path or (repo_root / "publish_queue.json")
    existed_before = qpath.is_file()
    queue = PublishQueue.load(qpath)
    existing = {item.slug for item in queue.items}
    changed = False

    ep_root = repo_root / "episodios"
    ep_dirs = sorted(ep_root.glob("ep*"), key=_episode_sort_key) if ep_root.is_dir() else []
    for idx, ep_dir in enumerate(ep_dirs):
        if not ep_dir.is_dir():
            continue
        slug = ep_dir.name
        if slug in existing:
            continue
        ready, _, info = validate_episode_ready_to_publish(repo_root, slug)
        if not ready:
            continue
        ep_id = str(info["meta"].get("episode_id", slug[:4]))
        batch = "launch-3" if idx < 3 else "daily"
        queue.items.append(
            QueueItem(
                episode_id=ep_id,
                slug=slug,
                status="pending",
                platforms=list(queue.default_platforms),
                batch=batch,
            )
        )
        existing.add(slug)
        changed = True

    if save and (changed or not existed_before):
        queue.save(qpath)
    return queue


def _should_prefer_updated(base_item: QueueItem, upd_item: QueueItem) -> bool:
    """Determine if `upd_item` carries strictly newer/more authoritative state than `base_item`."""
    base_rank = _STATUS_RANK.get(base_item.status, 0)
    upd_rank = _STATUS_RANK.get(upd_item.status, 0)

    # Never regress an already-dispatched state back to pending (or lower status rank)
    if upd_rank < base_rank:
        return False
    if upd_rank > base_rank:
        return True

    # Equal status rank: prefer strictly more succeeded platforms or fewer failed platforms
    base_ok = set(base_item.effective_succeeded_platforms())
    upd_ok = set(upd_item.effective_succeeded_platforms())
    base_fail = base_item.effective_failed_platforms()
    upd_fail = upd_item.effective_failed_platforms()
    if len(upd_ok) > len(base_ok):
        return True
    if len(upd_ok) < len(base_ok):
        return False
    if len(upd_fail) < len(base_fail):
        return True

    # Prefer explicit schedule metadata or higher attempt count / newer timestamp
    if upd_item.attempts > base_item.attempts:
        return True
    if upd_item.scheduled_for_utc and not base_item.scheduled_for_utc:
        return True
    if (upd_item.published_at_utc or "") > (base_item.published_at_utc or ""):
        return True
    return bool(upd_item.last_error and not base_item.last_error and upd_item.status in ("failed", "partial"))


def merge_queue_states(base_queue: PublishQueue, updated_queue: PublishQueue) -> PublishQueue:
    """Conflict-safe merge of a freshly pulled `base_queue` and a locally mutated `updated_queue`.

    Preserves newly-added episodes from `base_queue` (e.g. PRs merged to main while publishing)
    while applying authoritative publish/schedule/platform updates from `updated_queue` without
    ever regressing a published/scheduled/partial item back to pending.
    """
    upd_by_slug = {item.slug: item for item in updated_queue.items}
    merged_items: list[QueueItem] = []
    seen_slugs: set[str] = set()

    for base_item in base_queue.items:
        seen_slugs.add(base_item.slug)
        upd_item = upd_by_slug.get(base_item.slug)
        if upd_item is None:
            merged_items.append(copy.deepcopy(base_item))
            continue

        if _should_prefer_updated(base_item, upd_item):
            chosen = copy.deepcopy(upd_item)
            # Preserve any succeeded platforms already recorded on base_item as a safety union
            base_ok = base_item.effective_succeeded_platforms()
            if base_ok:
                merged_ok = list(dict.fromkeys(base_ok + chosen.effective_succeeded_platforms()))
                chosen.succeeded_platforms = merged_ok
                for p in merged_ok:
                    chosen.failed_platforms.pop(p, None)
            merged_items.append(chosen)
        else:
            merged_items.append(copy.deepcopy(base_item))

    for upd_item in updated_queue.items:
        if upd_item.slug not in seen_slugs:
            merged_items.append(copy.deepcopy(upd_item))
            seen_slugs.add(upd_item.slug)

    return PublishQueue(
        version=max(base_queue.version, updated_queue.version),
        channel_name=base_queue.channel_name or updated_queue.channel_name,
        default_platforms=list(base_queue.default_platforms or updated_queue.default_platforms or DEFAULT_PLATFORMS),
        items=merged_items,
    )

