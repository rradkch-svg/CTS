"""Buffer Public GraphQL API connector (100% FREE tier supports 3 channels: YouTube Shorts + TikTok + Instagram Reels).

Official docs: https://developers.buffer.com
- Endpoint: POST https://api.buffer.com (Authorization: Bearer <BUFFER_API_KEY>)
- Free plan includes 3 channels (YouTube + TikTok + Instagram), 1 API key, 3,000 requests/month,
  and 10 queued posts per channel at a time (refillable — unlimited total monthly posts with shareNow!).
- Zero third-party pip dependencies (pure Python 3.12 stdlib).
- Auto-discovers connected channel IDs via account.organizations -> channels(input: { organizationId }).
"""

from __future__ import annotations

import email.utils
import json
import os
import socket
import time
import urllib.error
import urllib.request
from datetime import UTC, datetime
from typing import TYPE_CHECKING, Any

if TYPE_CHECKING:
    from cts_factory.publish.connectors import PublishPayload

BUFFER_GRAPHQL_URL = "https://api.buffer.com"
USER_AGENT = "FailSafeLab-CTS-BufferPublisher/1.0"
YOUTUBE_SCIENCE_TECH_CATEGORY_ID = "28"
BUFFER_MAX_RETRIES = 3
BUFFER_RETRY_BASE_SECONDS = 1.5
_RETRYABLE_HTTP_CODES = frozenset({429, 502, 503, 504})

_GET_ORGS_QUERY = """
query GetOrganizations {
  account {
    organizations {
      id
      name
    }
  }
}
"""

_GET_CHANNELS_QUERY = """
query GetChannels($orgId: OrganizationId!) {
  channels(input: { organizationId: $orgId }) {
    id
    name
    displayName
    service
    isQueuePaused
  }
}
"""

_GET_SCHEDULED_POSTS_QUERY = """
query GetScheduledPosts($input: PostsInput!) {
  posts(first: 100, input: $input) {
    edges {
      node {
        id
        status
        dueAt
        channelId
      }
    }
  }
}
"""

_CREATE_POST_MUTATION = """
mutation CreatePost($input: CreatePostInput!) {
  createPost(input: $input) {
    ... on PostActionSuccess {
      post {
        id
        status
        dueAt
      }
    }
    ... on MutationError {
      message
    }
  }
}
"""


def _buffer_api_key() -> str:
    return (os.environ.get("BUFFER_API_KEY") or os.environ.get("PUBLISH_API_KEY") or "").strip()


def _is_graphql_mutation(query: str) -> bool:
    header = query.lstrip().split("{", 1)[0].lower()
    return "mutation" in header


def _compute_retry_delay(retry_after_header: str | None, attempt: int) -> float:
    """Compute bounded retry delay honoring Retry-After header (seconds or HTTP-date) when present."""
    if retry_after_header:
        val = retry_after_header.strip()
        try:
            seconds = float(val)
            return max(0.0, min(seconds, 60.0))
        except ValueError:
            pass
        try:
            target = email.utils.parsedate_to_datetime(val)
            if target.tzinfo is None:
                target = target.replace(tzinfo=UTC)
            delta = (target - datetime.now(UTC)).total_seconds()
            return max(0.5, min(delta, 60.0))
        except (TypeError, ValueError):
            pass
    return min(BUFFER_RETRY_BASE_SECONDS * (2 ** (attempt - 1)), 30.0)


def _buffer_graphql(api_key: str, query: str, variables: dict[str, Any] | None = None, timeout: int = 90) -> dict[str, Any]:
    """Execute a GraphQL request against https://api.buffer.com using stdlib urllib with safe retries.

    Retry safety rule:
    - Explicit HTTP 429/502/503/504 responses and pre-send connection-refused/DNS errors are retried
      up to BUFFER_MAX_RETRIES times honoring Retry-After / exponential backoff.
    - Mutations (e.g. createPost) are NEVER retried on post-send socket/read timeouts or ambiguous
      connection resets so we never create duplicate posts.
    """
    endpoint = (os.environ.get("BUFFER_API_URL") or "").strip() or BUFFER_GRAPHQL_URL
    body_obj: dict[str, Any] = {"query": query}
    if variables:
        body_obj["variables"] = variables
    payload_bytes = json.dumps(body_obj).encode("utf-8")
    is_mutation = _is_graphql_mutation(query)
    max_attempts = max(1, int(BUFFER_MAX_RETRIES))

    parsed: dict[str, Any] = {}
    for attempt in range(1, max_attempts + 1):
        req = urllib.request.Request(
            endpoint,
            data=payload_bytes,
            headers={
                "Authorization": f"Bearer {api_key}",
                "Content-Type": "application/json",
                "User-Agent": USER_AGENT,
            },
            method="POST",
        )
        try:
            with urllib.request.urlopen(req, timeout=timeout) as resp:
                raw = resp.read().decode("utf-8", errors="replace")
                parsed = json.loads(raw) if raw.strip() else {}
            break
        except urllib.error.HTTPError as exc:
            err_body = exc.read().decode("utf-8", errors="replace")[:800]
            if exc.code in _RETRYABLE_HTTP_CODES and attempt < max_attempts:
                retry_after = exc.headers.get("Retry-After") if exc.headers else None
                time.sleep(_compute_retry_delay(retry_after, attempt))
                continue
            raise RuntimeError(f"HTTP {exc.code} from Buffer GraphQL API: {err_body}") from exc
        except TimeoutError:
            if is_mutation or attempt >= max_attempts:
                raise
            time.sleep(_compute_retry_delay(None, attempt))
        except urllib.error.URLError as exc:
            reason = exc.reason
            is_timeout = isinstance(reason, (TimeoutError, socket.timeout)) or "timed out" in str(reason).lower()
            is_pre_send = isinstance(reason, (ConnectionRefusedError, socket.gaierror))
            if is_mutation and (is_timeout or not is_pre_send):
                raise
            if attempt >= max_attempts:
                raise
            time.sleep(_compute_retry_delay(None, attempt))

    if isinstance(parsed, dict) and parsed.get("errors"):
        raise RuntimeError(f"Buffer GraphQL errors: {parsed['errors']}")
    return parsed.get("data") or {}


def _discover_buffer_channels(api_key: str) -> tuple[list[dict[str, Any]], list[dict[str, Any]]]:
    """Discover all organizations and connected channels on the Buffer account."""
    org_data = _buffer_graphql(api_key, _GET_ORGS_QUERY)
    orgs = ((org_data.get("account") or {}).get("organizations")) or []
    if not orgs:
        raise RuntimeError("No organizations found for this Buffer API key.")

    all_channels: list[dict[str, Any]] = []
    for org in orgs:
        org_id = str(org.get("id") or "").strip()
        if not org_id:
            continue
        ch_data = _buffer_graphql(api_key, _GET_CHANNELS_QUERY, variables={"orgId": org_id})
        for ch in ch_data.get("channels") or []:
            if isinstance(ch, dict):
                all_channels.append({**ch, "organizationId": org_id})
    return orgs, all_channels


def fetch_buffer_queue_state(
    api_key: str,
    organization_id: str,
    channel_ids: list[str] | None = None,
) -> tuple[dict[str, Any] | None, str | None]:
    """Best-effort lookup of currently scheduled Buffer posts and per-channel queue counts.

    Returns (state_dict, None) on success or (None, diagnostic_note) on any API/schema error so
    a read-side query issue can never block publishing.
    """
    try:
        filter_obj: dict[str, Any] = {"status": ["scheduled"]}
        clean_cids = [str(cid).strip() for cid in (channel_ids or []) if str(cid).strip()]
        if clean_cids:
            filter_obj["channelIds"] = clean_cids
        variables = {
            "input": {
                "organizationId": str(organization_id).strip(),
                "filter": filter_obj,
            }
        }
        data = _buffer_graphql(api_key, _GET_SCHEDULED_POSTS_QUERY, variables=variables)
        if not isinstance(data, dict) or "posts" not in data or data.get("posts") is None:
            return None, "Buffer scheduled posts query returned no 'posts' field; using local publish_queue.json state."

        posts_obj = data["posts"]
        nodes: list[dict[str, Any]] = []
        if isinstance(posts_obj, dict):
            if isinstance(posts_obj.get("edges"), list):
                for edge in posts_obj["edges"]:
                    if isinstance(edge, dict) and isinstance(edge.get("node"), dict):
                        nodes.append(edge["node"])
            elif isinstance(posts_obj.get("nodes"), list):
                nodes.extend(n for n in posts_obj["nodes"] if isinstance(n, dict))
        elif isinstance(posts_obj, list):
            nodes.extend(n for n in posts_obj if isinstance(n, dict))

        per_channel: dict[str, int] = {cid: 0 for cid in clean_cids}
        due_at_list: list[str] = []
        for node in nodes:
            due_at = str(node.get("dueAt") or "").strip()
            if due_at:
                due_at_list.append(due_at)
            cid = str(node.get("channelId") or ((node.get("channel") or {}).get("id")) or "").strip()
            if cid:
                per_channel[cid] = per_channel.get(cid, 0) + 1

        max_channel_queue = max(per_channel.values(), default=0)
        if not per_channel and nodes:
            max_channel_queue = len(nodes)

        return (
            {
                "organization_id": organization_id,
                "total_scheduled_posts": len(nodes),
                "per_channel_counts": per_channel,
                "max_channel_queue": max_channel_queue,
                "scheduled_due_at_utc": sorted(due_at_list),
            },
            None,
        )
    except Exception as exc:
        return None, f"Buffer scheduled queue lookup unavailable (falling back to local publish_queue.json): {exc}"


def get_buffer_remote_schedule_state() -> tuple[dict[str, Any] | None, list[str]]:
    """Best-effort aggregate of live Buffer scheduled posts & paused-channel warnings across orgs."""
    api_key = _buffer_api_key()
    if not api_key:
        return None, ["Buffer API key not set; skipped remote scheduled queue lookup."]

    warnings: list[str] = []
    try:
        orgs, channels = _discover_buffer_channels(api_key)
    except Exception as exc:
        return None, [f"Buffer channel discovery unavailable during pre-schedule check: {exc}"]

    for ch in channels:
        if bool(ch.get("isQueuePaused", False)):
            svc = str(ch.get("service") or "unknown").lower()
            name = ch.get("displayName") or ch.get("name") or ch.get("id")
            warnings.append(
                f"Buffer channel '{name}' ({svc}) has isQueuePaused=True; queued/scheduled posts may pause until resumed."
            )

    all_due: list[str] = []
    per_channel_counts: dict[str, int] = {}
    total_posts = 0
    any_ok = False

    for org in orgs:
        org_id = str(org.get("id") or "").strip()
        if not org_id:
            continue
        org_cids = [str(ch["id"]) for ch in channels if ch.get("organizationId") == org_id and ch.get("id")]
        state, note = fetch_buffer_queue_state(api_key, org_id, org_cids)
        if note:
            warnings.append(note)
        if state is not None:
            any_ok = True
            all_due.extend(state.get("scheduled_due_at_utc") or [])
            total_posts += int(state.get("total_scheduled_posts") or 0)
            for cid, cnt in (state.get("per_channel_counts") or {}).items():
                per_channel_counts[cid] = per_channel_counts.get(cid, 0) + int(cnt)

    if not any_ok:
        return None, warnings

    return (
        {
            "total_scheduled_posts": total_posts,
            "per_channel_counts": per_channel_counts,
            "max_channel_queue": max(per_channel_counts.values(), default=0),
            "scheduled_due_at_utc": sorted(all_due),
        },
        warnings,
    )


def _sanitize_youtube_text(text: str) -> str:
    """Buffer/YouTube rejects '<' and '>' characters in descriptions/titles."""
    return text.replace("<", "(").replace(">", ")").strip()


def _build_channel_input(service: str, channel_id: str, payload: PublishPayload) -> dict[str, Any]:
    """Build Buffer CreatePostInput tailored to YouTube Shorts, TikTok, or Instagram Reels."""
    is_scheduled = bool(payload.scheduled_date)
    is_queued = bool(payload.add_to_queue) and not is_scheduled

    if is_scheduled:
        mode = "customScheduled"
    elif is_queued:
        mode = "addToQueue"
    else:
        mode = (os.environ.get("BUFFER_SHARE_MODE") or "").strip() or "shareNow"

    video_asset: dict[str, Any] = {"url": payload.video_url}
    if service in ("instagram", "tiktok"):
        video_asset["metadata"] = {"thumbnailOffset": 0}

    post_input: dict[str, Any] = {
        "channelId": channel_id,
        "schedulingType": "automatic",
        "mode": mode,
        "assets": [{"video": video_asset}],
    }
    if is_scheduled:
        post_input["dueAt"] = str(payload.scheduled_date).strip()

    if service == "youtube":
        # On YouTube, `text` becomes snippet.description and `metadata.youtube.title` is the video title.
        post_input["text"] = _sanitize_youtube_text(payload.youtube_description)
        post_input["metadata"] = {
            "youtube": {
                "title": _sanitize_youtube_text(payload.youtube_title)[:100],
                "categoryId": (payload.youtube_category_id or YOUTUBE_SCIENCE_TECH_CATEGORY_ID).strip()
                or YOUTUBE_SCIENCE_TECH_CATEGORY_ID,
                "privacy": "public",
                "madeForKids": False,
                "embeddable": True,
                "notifySubscribers": True,
                "isAiGenerated": bool(payload.ai_disclosure),
            }
        }
    elif service == "tiktok":
        post_input["text"] = payload.full_caption[:2200]
        post_input["metadata"] = {
            "tiktok": {
                "isAiGenerated": bool(payload.ai_disclosure),
            }
        }
    elif service == "instagram":
        post_input["text"] = payload.full_caption[:2200]
        ig_meta: dict[str, Any] = {
            "type": "reel",
            "shouldShareToFeed": True,
            "isAiGenerated": bool(payload.ai_disclosure),
        }
        # Buffer Free plan rejects Instagram firstComment ("First comment requires a paid plan").
        # Only attach firstComment when explicitly enabled on a paid Buffer plan.
        if (os.environ.get("BUFFER_ENABLE_FIRST_COMMENT") or "").strip() == "1" and payload.pinned_comment.strip():
            ig_meta["firstComment"] = payload.pinned_comment.strip()
        post_input["metadata"] = {"instagram": ig_meta}
    else:
        post_input["text"] = payload.full_caption[:2200]

    return post_input


def publish_via_buffer(payload: PublishPayload) -> dict[str, Any]:
    """Publish a Short/Reel/TikTok via Buffer Public GraphQL API (free on all plans, 3 channels included)."""
    api_key = _buffer_api_key()
    if not api_key:
        raise RuntimeError(
            "buffer requires PUBLISH_API_KEY (or BUFFER_API_KEY) secret. "
            "Generate one free at https://publish.buffer.com/settings/api"
        )

    _, channels = _discover_buffer_channels(api_key)
    by_service: dict[str, dict[str, Any]] = {}
    for ch in channels:
        svc = str(ch.get("service") or "").strip().lower()
        if svc and svc not in by_service:
            by_service[svc] = ch

    requested = [p.strip().lower() for p in payload.platforms if p.strip()]
    notes: list[str] = []
    warnings: list[str] = []
    results: dict[str, Any] = {}
    succeeded: list[str] = []
    failed: dict[str, str] = {}
    used_modes: set[str] = set()

    runnable: list[tuple[str, dict[str, Any]]] = []
    for plat in requested:
        ch = by_service.get(plat)
        if ch:
            runnable.append((plat, ch))
        else:
            notes.append(f"Skipped {plat!r}: not connected in Buffer (connected services: {sorted(by_service)}).")

    if not runnable:
        raise RuntimeError(
            f"None of requested platforms {requested} are connected in your Buffer account. "
            f"Connected services: {sorted(by_service)}. Connect YouTube/TikTok/Instagram in https://publish.buffer.com."
        )

    for plat, ch in runnable:
        ch_id = str(ch["id"])
        if bool(ch.get("isQueuePaused", False)):
            ch_label = ch.get("displayName") or ch.get("name") or ch_id
            warnings.append(
                f"Buffer channel '{ch_label}' ({plat}) has isQueuePaused=True; scheduled/queued posts may not auto-publish until resumed."
            )
        post_input = _build_channel_input(plat, ch_id, payload)
        resolved_mode = str(post_input.get("mode") or "shareNow")
        try:
            data = _buffer_graphql(api_key, _CREATE_POST_MUTATION, variables={"input": post_input})
            res = data.get("createPost") or {}
            if res.get("message") and not res.get("post"):
                msg = str(res["message"])
                ig_meta = (post_input.get("metadata") or {}).get("instagram")
                if (
                    plat == "instagram"
                    and isinstance(ig_meta, dict)
                    and "firstComment" in ig_meta
                    and "first comment" in msg.lower()
                ):
                    ig_meta.pop("firstComment", None)
                    warnings.append(f"instagram firstComment omitted (requires paid Buffer plan): {msg}")
                    data = _buffer_graphql(api_key, _CREATE_POST_MUTATION, variables={"input": post_input})
                    res = data.get("createPost") or {}
                if res.get("message") and not res.get("post"):
                    raise RuntimeError(f"Buffer rejected {plat} post: {res['message']}")
            post = res.get("post") or {}
            if not post.get("id"):
                raise RuntimeError(f"Buffer returned unexpected createPost response for {plat}: {res}")
            results[plat] = {
                "success": True,
                "channel_id": ch_id,
                "channel_name": ch.get("displayName") or ch.get("name"),
                "post_id": post.get("id"),
                "status": post.get("status"),
                "due_at": post.get("dueAt"),
                "mode": resolved_mode,
            }
            succeeded.append(plat)
            used_modes.add(resolved_mode)
        except Exception as exc:
            failed[plat] = str(exc)

    if not succeeded:
        raise RuntimeError(f"Buffer publish failed on all attempted platforms for {payload.slug}: {failed}")

    is_scheduled = any(m != "shareNow" for m in used_modes)
    out: dict[str, Any] = {
        "ok": True,
        "provider": "buffer",
        "dispatch_state": "scheduled" if is_scheduled else "published",
        "share_modes": sorted(used_modes),
        "effective_platforms": [p for p, _ in runnable],
        "succeeded_platforms": succeeded,
        "results": results,
        "notes": notes,
        "warnings": warnings,
    }
    if failed:
        out["partial_failures"] = failed
        out["warnings"] = list(warnings) + [f"Partial failure on {p}: {e}" for p, e in failed.items()]
    return out


def inspect_buffer_account() -> dict[str, Any]:
    """Read-only verification of Buffer organizations, channels, paused queues & scheduled queue depth."""
    api_key = _buffer_api_key()
    if not api_key:
        raise RuntimeError("check-account for buffer requires PUBLISH_API_KEY (or BUFFER_API_KEY) secret")

    orgs, channels = _discover_buffer_channels(api_key)
    summarized = [
        {
            "service": str(ch.get("service") or "").lower(),
            "id": ch.get("id"),
            "name": ch.get("displayName") or ch.get("name"),
            "is_queue_paused": bool(ch.get("isQueuePaused", False)),
        }
        for ch in channels
    ]
    paused_channels = [c for c in summarized if c["is_queue_paused"]]
    warnings = [
        f"Buffer channel '{c['name']}' ({c['service']}) has isQueuePaused=True; resume queue in Buffer dashboard."
        for c in paused_channels
    ]

    all_due: list[str] = []
    per_channel_counts: dict[str, int] = {}
    total_scheduled = 0
    lookup_notes: list[str] = []
    any_queue_ok = False

    for org in orgs:
        org_id = str(org.get("id") or "").strip()
        if not org_id:
            continue
        org_cids = [str(ch["id"]) for ch in channels if ch.get("organizationId") == org_id and ch.get("id")]
        qstate, note = fetch_buffer_queue_state(api_key, org_id, org_cids)
        if note:
            lookup_notes.append(note)
        if qstate is not None:
            any_queue_ok = True
            all_due.extend(qstate.get("scheduled_due_at_utc") or [])
            total_scheduled += int(qstate.get("total_scheduled_posts") or 0)
            for cid, cnt in (qstate.get("per_channel_counts") or {}).items():
                per_channel_counts[cid] = per_channel_counts.get(cid, 0) + int(cnt)

    return {
        "provider": "buffer",
        "organizations": [{"id": o.get("id"), "name": o.get("name")} for o in orgs],
        "channels": summarized,
        "connected_services": sorted({c["service"] for c in summarized if c["service"]}),
        "paused_channels": paused_channels,
        "scheduled_queue": {
            "available": any_queue_ok,
            "total_scheduled_posts": total_scheduled if any_queue_ok else None,
            "max_channel_queue": max(per_channel_counts.values(), default=0) if any_queue_ok else None,
            "per_channel_counts": per_channel_counts if any_queue_ok else {},
            "scheduled_due_at_utc": sorted(all_due) if any_queue_ok else [],
            "lookup_notes": lookup_notes,
        },
        "warnings": warnings,
        "resolution_error": None if summarized else "No social channels connected in Buffer yet.",
    }
