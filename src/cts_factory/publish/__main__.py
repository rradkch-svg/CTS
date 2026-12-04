"""Zero-dependency stdlib CLI entrypoint for cloud GitHub Actions: `python -m cts_factory.publish`."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from cts_factory.publish.connectors import inspect_publish_account
from cts_factory.publish.queue import (
    PublishQueue,
    merge_queue_states,
    sync_publish_queue,
)
from cts_factory.publish.runner import (
    format_step_summary,
    run_publish_batch,
    run_refill_schedule,
)
from cts_factory.publish.schedule import (
    DEFAULT_DAILY_SLOTS,
    DEFAULT_HORIZON_SLOTS,
    DEFAULT_MAX_BUFFER_QUEUE,
    DEFAULT_MAX_PER_DAY,
    DEFAULT_TIMEZONE,
)


def _write_summary(summary_file: str | None, text: str) -> None:
    if not summary_file:
        return
    path = Path(summary_file)
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("a", encoding="utf-8") as fh:
        fh.write(text.rstrip() + "\n\n")


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        prog="cts_factory.publish",
        description="FailSafe Lab zero-dependency multi-platform auto-publisher (YouTube + TikTok + Reels)",
    )
    parser.add_argument("--sync-only", action="store_true", help="Only sync publish_queue.json without publishing")
    parser.add_argument(
        "--check-account",
        action="store_true",
        help="Read-only diagnostic: inspect configured Buffer, direct (YouTube/Instagram), or Upload-Post accounts",
    )
    parser.add_argument(
        "--refill-schedule",
        action="store_true",
        help="Refill rolling native schedule horizon (e.g. Buffer customScheduled at 14:17 & 19:17 BRT)",
    )
    parser.add_argument(
        "--horizon-slots",
        type=int,
        default=DEFAULT_HORIZON_SLOTS,
        help=f"Target future scheduled slots to keep queued in --refill-schedule (default: {DEFAULT_HORIZON_SLOTS})",
    )
    parser.add_argument(
        "--daily-slots",
        default=",".join(DEFAULT_DAILY_SLOTS),
        help=f"Comma-separated local HH:MM publish slots (default: {','.join(DEFAULT_DAILY_SLOTS)})",
    )
    parser.add_argument(
        "--max-per-day",
        type=int,
        default=DEFAULT_MAX_PER_DAY,
        help=f"Maximum posts per UTC and local calendar day (default: {DEFAULT_MAX_PER_DAY})",
    )
    parser.add_argument(
        "--max-buffer-queue",
        type=int,
        default=DEFAULT_MAX_BUFFER_QUEUE,
        help=f"Safety ceiling for Buffer queued posts per channel (default: {DEFAULT_MAX_BUFFER_QUEUE})",
    )
    parser.add_argument("--count", type=int, default=1, help="Max episodes to publish in this run (default: 1)")
    parser.add_argument("--episode", default=None, help="Optional single episode slug to publish")
    parser.add_argument("--batch", default=None, help="Optional batch filter (e.g. launch-3, daily)")
    parser.add_argument(
        "--platforms",
        default=None,
        help="Optional comma-separated platform override (e.g. youtube,instagram or youtube,tiktok,instagram)",
    )
    parser.add_argument(
        "--scheduled-date",
        default=None,
        help="Optional ISO-8601 future timestamp for native scheduling (e.g. 2026-12-02T17:17:00Z)",
    )
    parser.add_argument(
        "--timezone",
        default=None,
        help=f"Optional IANA timezone for scheduling (default in --refill-schedule: {DEFAULT_TIMEZONE})",
    )
    parser.add_argument(
        "--add-to-queue",
        action="store_true",
        help="Add post to Buffer/Upload-Post's next available queue slot (cannot be combined with --scheduled-date)",
    )
    parser.add_argument(
        "--retry-failed",
        action="store_true",
        help="Include previously failed queue items when selecting episodes to publish",
    )
    parser.add_argument(
        "--retry-partial",
        action="store_true",
        help="Retry ONLY missing platforms on partially published episodes without duplicating succeeded ones",
    )
    parser.add_argument(
        "--merge-queue",
        default=None,
        help="Conflict-safe merge: apply updated queue snapshot JSON onto local publish_queue.json",
    )
    parser.add_argument(
        "--summary-file",
        default=None,
        help="Optional Markdown file path (e.g. $GITHUB_STEP_SUMMARY) to append a run summary",
    )
    parser.add_argument(
        "--provider",
        default="auto",
        help="Connector: auto | buffer | direct | upload_post | postiz | ayrshare | webhook | dry_run",
    )
    parser.add_argument("--dry-run", action="store_true", help="Validate & preview payload without calling external API")
    args = parser.parse_args(argv)
    root = Path.cwd()
    qpath = root / "publish_queue.json"
    summary_tz = args.timezone or DEFAULT_TIMEZONE

    if args.merge_queue:
        source_path = Path(args.merge_queue)
        if not source_path.is_file():
            raise FileNotFoundError(f"--merge-queue source file not found: {source_path}")
        base_queue = PublishQueue.load(qpath)
        updated_queue = PublishQueue.load(source_path)
        merged = merge_queue_states(base_queue, updated_queue)
        merged.save(qpath)
        print(
            json.dumps(
                {
                    "merged": True,
                    "total": len(merged.items),
                    "pending": sum(1 for i in merged.items if i.status == "pending"),
                    "scheduled": sum(1 for i in merged.items if i.status == "scheduled"),
                    "published": sum(1 for i in merged.items if i.status == "published"),
                    "partial": sum(1 for i in merged.items if i.status == "partial"),
                    "failed": sum(1 for i in merged.items if i.status == "failed"),
                    "queue_file": str(qpath),
                },
                indent=2,
            )
        )
        return 0

    if args.check_account:
        info = inspect_publish_account(provider=args.provider)
        print(json.dumps(info, indent=2, ensure_ascii=False))
        if args.summary_file:
            status_icon = "✅" if not info.get("resolution_error") else "❌"
            lines = [
                f"## {status_icon} Account Check (`{info.get('provider', args.provider)}`)",
                "",
                "```json",
                json.dumps(info, indent=2, ensure_ascii=False),
                "```",
            ]
            _write_summary(args.summary_file, "\n".join(lines))
        return 0 if not info.get("resolution_error") else 2

    if args.sync_only:
        queue = sync_publish_queue(root, save=not bool(args.dry_run))
        summary_data = {
            "mode": "sync_only",
            "dry_run": bool(args.dry_run),
            "total": len(queue.items),
            "pending": sum(1 for i in queue.items if i.status == "pending"),
            "published": sum(1 for i in queue.items if i.status == "published"),
            "scheduled": sum(1 for i in queue.items if i.status == "scheduled"),
            "partial": sum(1 for i in queue.items if i.status == "partial"),
            "failed": sum(1 for i in queue.items if i.status == "failed"),
            "queue_file": str(qpath),
        }
        print(json.dumps(summary_data, indent=2))
        if args.summary_file:
            _write_summary(
                args.summary_file,
                format_step_summary(
                    {"mode": "sync_only", "provider": "none", "dry_run": bool(args.dry_run), "selected": 0, "failures": 0, "results": []},
                    queue,
                    tz_name=summary_tz,
                ),
            )
        return 0

    platforms_override = [p.strip().lower() for p in (args.platforms or "").split(",") if p.strip()] or None

    if args.refill_schedule:
        res = run_refill_schedule(
            repo_root=root,
            horizon_slots=args.horizon_slots,
            daily_slots=args.daily_slots,
            max_per_day=args.max_per_day,
            tz_name=summary_tz,
            max_buffer_queue=args.max_buffer_queue,
            provider=args.provider,
            dry_run=bool(args.dry_run),
            platforms_override=platforms_override,
            batch=args.batch or None,
        )
        print(json.dumps(res, indent=2, ensure_ascii=False))
        if args.summary_file:
            queue_for_summary = sync_publish_queue(root, queue_path=qpath, save=False)
            _write_summary(args.summary_file, format_step_summary(res, queue_for_summary, tz_name=summary_tz))
        return 0 if res["failures"] == 0 else 2

    res = run_publish_batch(
        repo_root=root,
        count=args.count,
        episode=args.episode or None,
        batch=args.batch or None,
        provider=args.provider,
        dry_run=bool(args.dry_run),
        platforms_override=platforms_override,
        scheduled_date=args.scheduled_date or None,
        tz_name=args.timezone or None,
        add_to_queue=bool(args.add_to_queue),
        retry_failed=bool(args.retry_failed),
        retry_partial=bool(args.retry_partial),
    )
    print(json.dumps(res, indent=2, ensure_ascii=False))
    if args.summary_file:
        queue_for_summary = sync_publish_queue(root, queue_path=qpath, save=False)
        _write_summary(args.summary_file, format_step_summary(res, queue_for_summary, tz_name=summary_tz))
    return 0 if res["failures"] == 0 else 2


if __name__ == "__main__":
    sys.exit(main())
