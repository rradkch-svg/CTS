"""Unit tests for cloud multi-platform automated publishing (Upload-Post official spec, queue, QA gate, connectors)."""

from __future__ import annotations

import json
from datetime import UTC
from pathlib import Path
from unittest.mock import patch

import pytest

from cts_factory.publish.connectors import (
    PublishPayload,
    dispatch_publish,
    inspect_upload_post_account,
    resolve_upload_post_profile,
)
from cts_factory.publish.queue import (
    PublishQueue,
    sync_publish_queue,
    validate_episode_ready_to_publish,
)
from cts_factory.publish.runner import run_publish_batch

REPO_ROOT = Path(__file__).resolve().parent.parent


def _fake_profiles_response(
    profiles: list[dict] | None = None,
    plan: str = "default",
) -> dict:
    if profiles is None:
        profiles = [
            {
                "username": "default",
                "display_name": "FailSafe Lab",
                "social_accounts": {
                    "youtube": {"display_name": "FailSafe Lab", "handle": "@FailSafeLab", "reauth_required": False},
                    "instagram": {"display_name": "FailSafe Lab", "handle": "failsafelab", "reauth_required": False},
                    "tiktok": {
                        "display_name": "FailSafe Lab",
                        "handle": "failsafelab",
                        "reauth_required": False,
                        "capabilities": ["cover_image", "comments", "profile_analytics"],
                    },
                },
            }
        ]
    return {"success": True, "plan": plan, "limit": 10, "profiles": profiles}


def _sample_payload(tmp_path: Path, **overrides) -> PublishPayload:
    mp4 = tmp_path / "ep01.mp4"
    cov = tmp_path / "cover.png"
    cov_jpg = tmp_path / "cover.jpg"
    mp4.write_bytes(b"MP4DATA")
    cov.write_bytes(b"PNGDATA")
    cov_jpg.write_bytes(b"\xff\xd8\xffJPGDATA")
    kwargs = dict(
        episode_id="ep01",
        slug="ep01_elevator_safety_brake",
        platforms=["youtube", "tiktok", "instagram"],
        youtube_title="How Elevators STOP When Every Cable Snaps",
        youtube_description="",
        caption="Gravity vs 1853 mechanical trap.",
        hashtags=["#engineering", "#failsafelab"],
        pinned_comment="Comment YES or NO",
        mp4_path=mp4,
        cover_path=cov,
        cover_jpg_path=cov_jpg,
        video_url="https://raw.githubusercontent.com/rradkch-svg/CTS/main/episodios/ep01/ep01.mp4",
        cover_url="https://raw.githubusercontent.com/rradkch-svg/CTS/main/episodios/ep01/cover.jpg",
        ai_disclosure=False,
        language="en-US",
    )
    kwargs.update(overrides)
    return PublishPayload(**kwargs)


def test_sync_publish_queue_discovers_all_10_qa_passed_episodes_with_cover_jpg(tmp_path: Path) -> None:
    qpath = tmp_path / "publish_queue.json"
    queue = sync_publish_queue(REPO_ROOT, queue_path=qpath)
    assert len(queue.items) >= 10
    assert [it.batch for it in queue.items[:3]] == ["launch-3", "launch-3", "launch-3"]
    assert all(it.status == "pending" for it in queue.items)
    assert qpath.is_file()
    # Every episode has a native RGB JPEG cover.jpg <= 8 MB for Instagram Reels cover_image
    for it in queue.items:
        ready, _, info = validate_episode_ready_to_publish(REPO_ROOT, it.slug)
        assert ready is True
        cjpg = info["cover_jpg_path"]
        assert cjpg is not None and cjpg.is_file()
        assert cjpg.read_bytes()[:2] == b"\xff\xd8"
        assert cjpg.stat().st_size < 8 * 1024 * 1024


def test_qa_gate_blocks_unpublished_or_failed_episode(tmp_path: Path) -> None:
    ep_dir = tmp_path / "episodios" / "ep99_broken"
    ep_dir.mkdir(parents=True)
    (ep_dir / "ep99_broken.mp4").write_bytes(b"fake")
    (ep_dir / "cover.png").write_bytes(b"fake")
    (ep_dir / "publish_meta.json").write_text(json.dumps({"youtube_title": "Test"}), encoding="utf-8")
    (ep_dir / "qa_report.json").write_text(json.dumps({"passed": False, "violations": ["bad audio"]}), encoding="utf-8")

    ready, reason, _ = validate_episode_ready_to_publish(tmp_path, "ep99_broken")
    assert ready is False
    assert "QA gate failed" in reason


def test_dry_run_launch_3_batch_never_mutates_queue_status(tmp_path: Path) -> None:
    qpath = tmp_path / "publish_queue.json"
    res = run_publish_batch(
        repo_root=REPO_ROOT,
        count=3,
        batch="launch-3",
        provider="dry_run",
        dry_run=True,
        queue_path=qpath,
    )
    assert res["dry_run"] is True
    assert res["selected"] == 3
    assert res["failures"] == 0
    assert [r["slug"] for r in res["results"]] == [
        "ep01_elevator_safety_brake",
        "ep02_submersible_implosion_physics",
        "ep03_bank_vault_lock",
    ]
    assert res["results"][0]["response"]["has_cover_jpg"] is True
    assert "Shorts" in res["results"][0]["response"]["youtube_tags"]
    # Queue remains pending after dry run
    reloaded = PublishQueue.load(qpath)
    assert all(it.status == "pending" for it in reloaded.items[:3])


def test_upload_post_profile_auto_discovery_handles_wrong_handle_and_blank_user() -> None:
    single = _fake_profiles_response(
        profiles=[
            {
                "username": "default",
                "display_name": None,
                "social_accounts": {
                    "youtube": {"display_name": "My Channel", "handle": "@MyChannel"},
                    "instagram": {"display_name": "My IG", "handle": "myig"},
                    "tiktok": "",
                },
            }
        ]
    )
    with patch("cts_factory.publish.connectors._http_get", return_value=single):
        # Exact Run #2 scenario: user configured a social handle instead of 'default'
        uname, prof, notes = resolve_upload_post_profile("k_test", "@WrongSocialHandle")
        assert uname == "default"
        assert prof is not None
        assert any("Auto-selected sole Upload-Post profile 'default'" in n for n in notes)

        # Blank UPLOAD_POST_USER also resolves cleanly to 'default'
        uname2, _, notes2 = resolve_upload_post_profile("k_test", "")
        assert uname2 == "default"
        assert notes2

    # Multi-profile account: resolves via connected social handle or fails clearly listing available profiles
    multi = _fake_profiles_response(
        profiles=[
            {
                "username": "brand_a",
                "display_name": "Brand A",
                "social_accounts": {"youtube": {"handle": "@BrandA"}},
            },
            {
                "username": "brand_b",
                "display_name": "FailSafe Lab",
                "social_accounts": {"instagram": {"handle": "failsafelab"}},
            },
        ]
    )
    with patch("cts_factory.publish.connectors._http_get", return_value=multi):
        uname3, _, _ = resolve_upload_post_profile("k_test", "@failsafelab")
        assert uname3 == "brand_b"

        with pytest.raises(RuntimeError, match="Available profile usernames: \\['brand_a', 'brand_b'\\]"):
            resolve_upload_post_profile("k_test", "nonexistent_user")


def test_upload_post_full_official_spec_multipart_and_async_polling(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    payload = _sample_payload(tmp_path)
    post_calls: list[tuple[str, bytes, dict[str, str]]] = []
    get_calls: list[str] = []
    status_poll_count = {"n": 0}

    def _fake_get(url: str, headers: dict[str, str], timeout: int = 60) -> dict:
        get_calls.append(url)
        if url.endswith("/api/uploadposts/users"):
            return _fake_profiles_response()
        if "/api/uploadposts/status?" in url:
            status_poll_count["n"] += 1
            if status_poll_count["n"] == 1:
                return {"request_id": "req_abc", "status": "in_progress", "completed": 1, "total": 3, "results": []}
            return {
                "request_id": "req_abc",
                "external_id": payload.slug,
                "status": "completed",
                "completed": 3,
                "total": 3,
                "results": [
                    {
                        "platform": "youtube",
                        "success": True,
                        "url": "https://youtube.com/shorts/abc123",
                        "thumbnail_pending": True,
                        "thumbnail_note": "Will apply after Shorts processing",
                    },
                    {"platform": "instagram", "success": True, "url": "https://instagram.com/reel/xyz"},
                    {"platform": "tiktok", "success": True, "post_url": "https://tiktok.com/@failsafelab/video/999"},
                ],
            }
        raise AssertionError(f"Unexpected GET {url}")

    def _fake_post(url: str, body: bytes, headers: dict[str, str], timeout: int = 180) -> dict:
        post_calls.append((url, body, headers))
        return {"success": True, "message": "Upload initiated successfully in background.", "request_id": "req_abc"}

    monkeypatch.setenv("PUBLISH_API_KEY", "k_test")
    monkeypatch.setenv("UPLOAD_POST_USER", "@FailSafeLab")
    monkeypatch.setenv("UPLOAD_POST_BASE_URL", "")
    monkeypatch.setenv("YOUTUBE_PLAYLIST_ID", "PLfailsafe123")
    monkeypatch.setenv("UPLOAD_POST_POLL_INTERVAL_S", "0.01")

    with (
        patch("cts_factory.publish.connectors._http_get", side_effect=_fake_get),
        patch("cts_factory.publish.connectors._http_request", side_effect=_fake_post),
    ):
        out = dispatch_publish("upload_post", payload)

    assert out["ok"] is True
    assert out["dispatch_state"] == "published"
    assert out["resolved_user"] == "default"
    assert out["request_id"] == "req_abc"
    assert out["platform_urls"]["youtube"] == "https://youtube.com/shorts/abc123"
    assert out["platform_urls"]["instagram"] == "https://instagram.com/reel/xyz"
    assert out["platform_urls"]["tiktok"] == "https://tiktok.com/@failsafelab/video/999"
    assert any("thumbnail_pending" in w for w in out["warnings"])
    assert status_poll_count["n"] == 2

    url, body, headers = post_calls[0]
    assert url == "https://api.upload-post.com/api/upload"
    assert headers["Authorization"] == "Apikey k_test"
    assert headers["Idempotency-Key"] == "cts-ep01_elevator_safety_brake-instagram-tiktok-youtube"

    # Verify every official Upload-Post parameter & cover attachment on the wire
    for expected in (
        b'name="user"\r\n\r\ndefault\r\n',
        b'name="external_id"\r\n\r\nep01_elevator_safety_brake\r\n',
        b'name="async_upload"\r\n\r\ntrue\r\n',
        b'name="first_comment"\r\n\r\nComment YES or NO\r\n',
        b'name="youtube_title"\r\n\r\nHow Elevators STOP When Every Cable Snaps\r\n',
        b'name="categoryId"\r\n\r\n28\r\n',
        b'name="selfDeclaredMadeForKids"\r\n\r\nfalse\r\n',
        b'name="containsSyntheticMedia"\r\n\r\nfalse\r\n',
        b'name="defaultLanguage"\r\n\r\nen\r\n',
        b'name="defaultAudioLanguage"\r\n\r\nen-US\r\n',
        b'name="youtube_playlist_id"\r\n\r\nPLfailsafe123\r\n',
        b'name="tags[]"\r\n\r\nShorts\r\n',
        b'name="instagram_title"\r\n\r\nGravity vs 1853 mechanical trap.\n\n#engineering #failsafelab\r\n',
        b'name="media_type"\r\n\r\nREELS\r\n',
        b'name="share_to_feed"\r\n\r\ntrue\r\n',
        b'name="tiktok_title"\r\n\r\nGravity vs 1853 mechanical trap.\n\n#engineering #failsafelab\r\n',
        b'name="post_mode"\r\n\r\nDIRECT_POST\r\n',
        b'name="thumbnail"; filename="cover.jpg"',
        b'name="cover_image"; filename="cover.jpg"',
        b'name="tiktok_cover_image"; filename="cover.jpg"',
        b"MP4DATA",
    ):
        assert expected in body, f"Missing expected multipart chunk: {expected!r}"
    # Official spec: omit privacy_level on TikTok & do not send global description
    assert b'name="privacy_level"' not in body
    assert b'name="description"' not in body


def test_upload_post_filters_unconnected_platforms_and_handles_scheduled_202(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    payload = _sample_payload(
        tmp_path,
        scheduled_date="2026-12-01T15:00:00Z",
        timezone="America/Sao_Paulo",
    )
    only_yt_ig = _fake_profiles_response(
        profiles=[
            {
                "username": "default",
                "display_name": "FailSafe Lab",
                "social_accounts": {
                    "youtube": {"handle": "@FailSafeLab", "reauth_required": False},
                    "instagram": {"handle": "failsafelab", "reauth_required": False},
                    "tiktok": "",  # unconnected!
                },
            }
        ]
    )
    captured_body: list[bytes] = []

    def _fake_post(url: str, body: bytes, headers: dict[str, str], timeout: int = 180) -> dict:
        captured_body.append(body)
        return {"success": True, "job_id": "job_sched_42", "scheduled_date": "2026-12-01T15:00:00Z"}

    monkeypatch.setenv("PUBLISH_API_KEY", "k_test")
    monkeypatch.setenv("UPLOAD_POST_USER", "default")
    with (
        patch("cts_factory.publish.connectors._http_get", return_value=only_yt_ig),
        patch("cts_factory.publish.connectors._http_request", side_effect=_fake_post),
    ):
        out = dispatch_publish("upload_post", payload)

    assert out["dispatch_state"] == "scheduled"
    assert out["job_id"] == "job_sched_42"
    assert out["effective_platforms"] == ["youtube", "instagram"]
    assert b'name="platform[]"\r\n\r\ntiktok\r\n' not in captured_body[0]
    assert b'name="scheduled_date"\r\n\r\n2026-12-01T15:00:00Z\r\n' in captured_body[0]
    assert b'name="timezone"\r\n\r\nAmerica/Sao_Paulo\r\n' in captured_body[0]
    assert b'name="async_upload"' not in captured_body[0]


def test_inspect_upload_post_account_is_read_only_and_redacted(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("PUBLISH_API_KEY", "SUPER_SECRET_KEY_12345")
    monkeypatch.setenv("UPLOAD_POST_USER", "@FailSafeLab")
    with patch("cts_factory.publish.connectors._http_get", return_value=_fake_profiles_response()):
        info = inspect_upload_post_account()
    serialized = json.dumps(info)
    assert "SUPER_SECRET_KEY_12345" not in serialized
    assert info["resolved_user"] == "default"
    assert info["profiles"][0]["social_accounts"]["youtube"]["connected"] is True


def test_other_connectors_build_valid_http_requests(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    payload = _sample_payload(tmp_path)
    calls: list[tuple[str, bytes, dict[str, str]]] = []

    def _fake_http(url: str, body: bytes, headers: dict[str, str], timeout: int = 180) -> dict:
        calls.append((url, body, headers))
        if "postiz" in url and url.endswith("/upload"):
            return {"id": "media_123", "path": "https://cdn.postiz.local/video.mp4"}
        return {"ok": True, "id": "post_999"}

    with patch("cts_factory.publish.connectors._http_request", side_effect=_fake_http):
        monkeypatch.setenv("PUBLISH_API_KEY", "k_test")
        # 1. postiz (2-step binary upload + empty POSTIZ_BASE_URL fallback!)
        monkeypatch.setenv("POSTIZ_BASE_URL", "")
        monkeypatch.setenv("POSTIZ_INTEGRATION_IDS", "yt_1,tt_2,ig_3")
        out = dispatch_publish("postiz", payload)
        assert out["ok"] is True
        assert calls[-2][0] == "https://api.postiz.com/public/v1/upload"
        post_json = json.loads(calls[-1][1].decode("utf-8"))
        assert len(post_json["posts"]) == 3

        # 2. ayrshare
        out = dispatch_publish("ayrshare", payload)
        assert out["ok"] is True
        ayr_json = json.loads(calls[-1][1].decode("utf-8"))
        assert ayr_json["platforms"] == ["youtube", "tiktok", "instagram"]
        assert ayr_json["youTubeOptions"]["shorts"] is True

        # 3. webhook (Make.com / n8n / Zapier)
        monkeypatch.setenv("PUBLISH_WEBHOOK_URL", "https://hooks.example.test/cts")
        out = dispatch_publish("webhook", payload)
        assert out["ok"] is True
        wh_json = json.loads(calls[-1][1].decode("utf-8"))
        assert wh_json["episode_id"] == "ep01"
        assert wh_json["publish_youtube"] is True
        assert wh_json["publish_instagram"] is True
        assert wh_json["youtube"]["privacy_status"] == "public"
        assert "Shorts" in wh_json["youtube"]["tags_csv"]
        assert wh_json["media"]["video_size_bytes"] == 7
        assert wh_json["media"]["has_cover_jpg"] is True
        assert wh_json["media"]["cover_jpg_url"].endswith("cover.jpg")
        assert wh_json["media"]["cover_png_url"].endswith("cover.png")

    # Verify Make.com blueprint JSON parses cleanly and references expected webhook fields
    bp_path = REPO_ROOT / "automation" / "make_com_blueprint.json"
    bp = json.loads(bp_path.read_text(encoding="utf-8"))
    assert bp["flow"][0]["module"] == "gateway:CustomWebHook"
    bp_text = bp_path.read_text(encoding="utf-8")
    assert "{{1.media.video_url}}" in bp_text
    assert "{{1.instagram_tiktok.full_caption}}" in bp_text
    assert "{{1.youtube.title}}" in bp_text


def test_partial_batch_failure_persists_success_and_retry_failed_resumes_cleanly(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    qpath = tmp_path / "publish_queue.json"
    monkeypatch.setenv("PUBLISH_WEBHOOK_URL", "https://hooks.example.test/cts")
    attempt = {"n": 0}

    def _flaky_http(url: str, body: bytes, headers: dict[str, str], timeout: int = 180) -> dict:
        attempt["n"] += 1
        if attempt["n"] == 2:
            raise RuntimeError("HTTP 429 rate limit")
        return {"id": f"wh_{attempt['n']}"}

    with (
        patch("cts_factory.publish.connectors._http_request", side_effect=_flaky_http),
        patch("cts_factory.publish.runner._verify_media_url_reachable", return_value=(True, "ok")),
    ):
        res1 = run_publish_batch(REPO_ROOT, count=2, provider="webhook", queue_path=qpath)
        assert res1["selected"] == 2
        assert res1["failures"] == 1
        assert res1["results"][0]["status"] == "published"
        assert res1["results"][1]["status"] == "failed"

        # Persisted queue MUST already have ep01=published and ep02=failed
        q_mid = PublishQueue.load(qpath)
        assert q_mid.get_by_slug("ep01_elevator_safety_brake").status == "published"
        assert q_mid.get_by_slug("ep02_submersible_implosion_physics").status == "failed"

        # Retry with retry_failed=True MUST pick ep02 (NEVER re-post ep01!)
        res2 = run_publish_batch(REPO_ROOT, count=1, provider="webhook", queue_path=qpath, retry_failed=True)
        assert res2["selected"] == 1
        assert res2["failures"] == 0
        assert res2["results"][0]["slug"] == "ep02_submersible_implosion_physics"
        assert PublishQueue.load(qpath).get_by_slug("ep02_submersible_implosion_physics").status == "published"


def test_scheduled_run_marks_queue_item_scheduled_and_never_reuploads(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    qpath = tmp_path / "publish_queue.json"
    monkeypatch.setenv("PUBLISH_API_KEY", "k_test")
    monkeypatch.setenv("UPLOAD_POST_USER", "default")
    with (
        patch("cts_factory.publish.connectors._http_get", return_value=_fake_profiles_response()),
        patch(
            "cts_factory.publish.connectors._http_request",
            return_value={"success": True, "job_id": "job_999", "scheduled_date": "2026-12-01T15:00:00Z"},
        ),
    ):
        res = run_publish_batch(
            REPO_ROOT,
            count=1,
            provider="upload_post",
            queue_path=qpath,
            scheduled_date="2026-12-01T15:00:00Z",
            tz_name="America/Sao_Paulo",
        )
    assert res["failures"] == 0
    assert res["results"][0]["status"] == "scheduled"
    q_after = PublishQueue.load(qpath)
    ep01 = q_after.get_by_slug("ep01_elevator_safety_brake")
    assert ep01 is not None and ep01.status == "scheduled"
    assert ep01.external_ids["job_id"] == "job_999"


def test_direct_publisher_youtube_and_instagram_full_flow(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    payload = _sample_payload(tmp_path)
    monkeypatch.setenv("YOUTUBE_CLIENT_ID", "yt_cid")
    monkeypatch.setenv("YOUTUBE_CLIENT_SECRET", "yt_csec")
    monkeypatch.setenv("YOUTUBE_REFRESH_TOKEN", "yt_ref")
    monkeypatch.setenv("YOUTUBE_PLAYLIST_ID", "PLdirect1")
    monkeypatch.setenv("IG_USER_ID", "17841400001")
    monkeypatch.setenv("IG_ACCESS_TOKEN", "IG_SECRET_TOKEN")
    monkeypatch.setenv("IG_POLL_INTERVAL_S", "0.01")

    http_log: list[tuple[str, str]] = []
    ig_poll = {"n": 0}

    def _fake_http_call(method: str, url: str, *, body=None, headers=None, timeout=120):
        http_log.append((method, url))
        if "oauth2.googleapis.com/token" in url:
            return 200, {}, {"access_token": "yt_access_tok"}
        if "upload/youtube/v3/videos" in url and method == "POST":
            meta = json.loads(body.decode("utf-8"))
            assert meta["snippet"]["categoryId"] == "28"
            assert meta["status"]["privacyStatus"] == "public"
            assert meta["status"]["selfDeclaredMadeForKids"] is False
            assert "Shorts" in meta["snippet"]["tags"]
            return 200, {"location": "https://upload.youtube.local/session/1"}, {}
        if url == "https://upload.youtube.local/session/1" and method == "PUT":
            assert body == b"MP4DATA"
            return 200, {}, {"id": "YT_VID_001"}
        if "part=processingDetails" in url and method == "GET":
            return 200, {}, {"items": [{"processingDetails": {"processingStatus": "succeeded"}}]}
        if "thumbnails/set" in url:
            assert body == b"\xff\xd8\xffJPGDATA"
            return 200, {}, {"items": [{}]}
        if "youtube/v3/commentThreads" in url:
            return 200, {}, {"id": "yt_cmt_1"}
        if "youtube/v3/playlistItems" in url:
            return 200, {}, {"id": "yt_pl_item_1"}
        if "/17841400001/media" in url and not url.endswith("/media_publish"):
            form_text = body.decode("utf-8")
            assert "media_type=REELS" in form_text
            assert "share_to_feed=true" in form_text
            return 200, {}, {"id": "ig_container_1"}
        if "/ig_container_1?" in url:
            ig_poll["n"] += 1
            return 200, {}, {"status_code": "IN_PROGRESS" if ig_poll["n"] == 1 else "FINISHED"}
        if "/17841400001/media_publish" in url:
            return 200, {}, {"id": "ig_media_99"}
        if "/ig_media_99?" in url:
            return 200, {}, {"permalink": "https://www.instagram.com/reel/DIRECT99/"}
        if "/ig_media_99/comments" in url:
            return 200, {}, {"id": "ig_cmt_99"}
        raise AssertionError(f"Unexpected call: {method} {url}")

    with patch("cts_factory.publish.direct._http_call", side_effect=_fake_http_call):
        out = dispatch_publish("direct", payload)

    assert out["ok"] is True
    assert out["provider"] == "direct"
    assert out["dispatch_state"] == "published"
    assert out["succeeded_platforms"] == ["youtube", "instagram"]
    assert out["platform_urls"]["youtube"] == "https://www.youtube.com/shorts/YT_VID_001"
    assert out["platform_urls"]["instagram"] == "https://www.instagram.com/reel/DIRECT99/"
    assert out["results"]["youtube"]["thumbnail_set"] is True
    assert out["results"]["youtube"]["first_comment_id"] == "yt_cmt_1"
    assert out["results"]["youtube"]["playlists_added"] == ["PLdirect1"]
    assert out["results"]["instagram"]["first_comment_id"] == "ig_cmt_99"
    assert any("tiktok" in n.lower() for n in out["notes"])


def test_direct_publisher_youtube_only_scheduled_and_partial_failure_safety(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    # Only YouTube configured + scheduled_date -> publishes/schedules YouTube cleanly without requiring IG secrets
    payload = _sample_payload(tmp_path, scheduled_date="2026-12-05T15:00:00Z")
    monkeypatch.setenv("YOUTUBE_CLIENT_ID", "yt_cid")
    monkeypatch.setenv("YOUTUBE_CLIENT_SECRET", "yt_csec")
    monkeypatch.setenv("YOUTUBE_REFRESH_TOKEN", "yt_ref")
    monkeypatch.delenv("IG_USER_ID", raising=False)
    monkeypatch.delenv("IG_ACCESS_TOKEN", raising=False)

    def _fake_yt_only(method: str, url: str, *, body=None, headers=None, timeout=120):
        if "oauth2.googleapis.com/token" in url:
            return 200, {}, {"access_token": "yt_tok"}
        if "upload/youtube/v3/videos" in url:
            meta = json.loads(body.decode("utf-8"))
            assert meta["status"]["privacyStatus"] == "private"
            assert meta["status"]["publishAt"] == "2026-12-05T15:00:00Z"
            return 200, {"location": "https://upload.youtube.local/sched"}, {}
        if url == "https://upload.youtube.local/sched":
            return 200, {}, {"id": "YT_SCHED_77"}
        if "part=processingDetails" in url and method == "GET":
            return 200, {}, {"items": [{"processingDetails": {"processingStatus": "succeeded"}}]}
        if "thumbnails/set" in url:
            return 200, {}, {}
        raise AssertionError(f"Unexpected call: {method} {url}")

    with patch("cts_factory.publish.direct._http_call", side_effect=_fake_yt_only):
        out = dispatch_publish("direct", payload)

    assert out["dispatch_state"] == "scheduled"
    assert out["succeeded_platforms"] == ["youtube"]
    assert any("instagram" in n.lower() for n in out["notes"])


def test_direct_check_account_verifies_channels_without_leaking_secrets(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    from cts_factory.publish.connectors import inspect_publish_account

    monkeypatch.setenv("PUBLISH_PROVIDER", "direct")
    monkeypatch.setenv("YOUTUBE_CLIENT_ID", "cid_123")
    monkeypatch.setenv("YOUTUBE_CLIENT_SECRET", "ULTRA_SECRET_YT_KEY")
    monkeypatch.setenv("YOUTUBE_REFRESH_TOKEN", "ULTRA_SECRET_REFRESH")
    monkeypatch.setenv("IG_USER_ID", "17841400001")
    monkeypatch.setenv("IG_ACCESS_TOKEN", "ULTRA_SECRET_IG_TOKEN")

    def _fake_check(method: str, url: str, *, body=None, headers=None, timeout=120):
        if "oauth2.googleapis.com/token" in url:
            return 200, {}, {"access_token": "temp_tok"}
        if "youtube/v3/channels" in url:
            return 200, {}, {"items": [{"id": "UCfailsafe", "snippet": {"title": "FailSafe Lab", "customUrl": "@FailSafeLab"}}]}
        if "graph.facebook.com" in url:
            return 200, {}, {"id": "17841400001", "username": "failsafelab", "name": "FailSafe Lab"}
        raise AssertionError(f"Unexpected {url}")

    with patch("cts_factory.publish.direct._http_call", side_effect=_fake_check):
        info = inspect_publish_account()

    serialized = json.dumps(info)
    for secret in ("ULTRA_SECRET_YT_KEY", "ULTRA_SECRET_REFRESH", "ULTRA_SECRET_IG_TOKEN"):
        assert secret not in serialized
    assert info["provider"] == "direct"
    assert info["resolution_error"] is None
    assert info["youtube"]["channel_title"] == "FailSafe Lab"
    assert info["instagram"]["username"] == "failsafelab"


def test_buffer_graphql_publishes_youtube_tiktok_and_instagram_free(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    payload = _sample_payload(tmp_path)
    monkeypatch.setenv("PUBLISH_API_KEY", "BUFFER_SUPER_SECRET_KEY")
    created_inputs: list[dict] = []

    def _fake_gql(api_key: str, query: str, variables=None, timeout=90):
        assert api_key == "BUFFER_SUPER_SECRET_KEY"
        if "GetOrganizations" in query:
            return {"account": {"organizations": [{"id": "org_1", "name": "FailSafe Lab"}]}}
        if "GetChannels" in query:
            return {
                "channels": [
                    {"id": "ch_yt", "name": "FailSafe Lab", "displayName": "FailSafe Lab YT", "service": "youtube"},
                    {"id": "ch_tt", "name": "failsafelab", "displayName": "FailSafe Lab TT", "service": "tiktok"},
                    {"id": "ch_ig", "name": "failsafelab", "displayName": "FailSafe Lab IG", "service": "instagram"},
                ]
            }
        if "CreatePost" in query:
            inp = variables["input"]
            created_inputs.append(inp)
            return {"createPost": {"post": {"id": f"post_{inp['channelId']}", "status": "buffer", "dueAt": None}}}
        raise AssertionError(f"Unexpected GraphQL query: {query}")

    with patch("cts_factory.publish.buffer._buffer_graphql", side_effect=_fake_gql):
        out = dispatch_publish("buffer", payload)

    assert out["ok"] is True
    assert out["provider"] == "buffer"
    assert out["dispatch_state"] == "published"
    assert out["succeeded_platforms"] == ["youtube", "tiktok", "instagram"]
    assert len(created_inputs) == 3

    yt_inp = next(i for i in created_inputs if i["channelId"] == "ch_yt")
    assert yt_inp["mode"] == "shareNow"
    assert yt_inp["schedulingType"] == "automatic"
    assert yt_inp["assets"][0]["video"]["url"] == payload.video_url
    assert yt_inp["metadata"]["youtube"]["categoryId"] == "28"
    assert yt_inp["metadata"]["youtube"]["title"] == payload.youtube_title
    assert yt_inp["metadata"]["youtube"]["privacy"] == "public"
    assert yt_inp["metadata"]["youtube"]["madeForKids"] is False

    tt_inp = next(i for i in created_inputs if i["channelId"] == "ch_tt")
    assert tt_inp["text"] == payload.full_caption
    assert tt_inp["metadata"]["tiktok"]["isAiGenerated"] is False

    ig_inp = next(i for i in created_inputs if i["channelId"] == "ch_ig")
    assert ig_inp["metadata"]["instagram"]["type"] == "reel"
    assert ig_inp["metadata"]["instagram"]["shouldShareToFeed"] is True
    assert "firstComment" not in ig_inp["metadata"]["instagram"]


def test_buffer_instagram_retries_without_first_comment_when_paid_feature_rejected(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    payload = _sample_payload(tmp_path, platforms=["instagram"])
    monkeypatch.setenv("PUBLISH_API_KEY", "k_free")
    monkeypatch.setenv("BUFFER_ENABLE_FIRST_COMMENT", "1")
    calls = {"create": 0}

    def _fake_gql(api_key: str, query: str, variables=None, timeout=90):
        if "GetOrganizations" in query:
            return {"account": {"organizations": [{"id": "org_1", "name": "FailSafe Lab"}]}}
        if "GetChannels" in query:
            return {"channels": [{"id": "ch_ig", "displayName": "FailSafe Lab IG", "service": "instagram"}]}
        calls["create"] += 1
        ig_meta = variables["input"]["metadata"]["instagram"]
        if "firstComment" in ig_meta:
            return {"createPost": {"message": "Invalid post: First comment requires a paid plan."}}
        return {"createPost": {"post": {"id": "post_ig_ok", "status": "sending", "dueAt": None}}}

    with patch("cts_factory.publish.buffer._buffer_graphql", side_effect=_fake_gql):
        out = dispatch_publish("buffer", payload)

    assert out["ok"] is True
    assert out["succeeded_platforms"] == ["instagram"]
    assert calls["create"] == 2
    assert any("firstComment omitted" in w for w in out["warnings"])


def test_buffer_check_account_redacts_api_key(monkeypatch: pytest.MonkeyPatch) -> None:
    from cts_factory.publish.connectors import inspect_publish_account

    monkeypatch.setenv("PUBLISH_PROVIDER", "buffer")
    monkeypatch.setenv("PUBLISH_API_KEY", "BUFFER_KEY_DO_NOT_LEAK")

    def _fake_gql(api_key: str, query: str, variables=None, timeout=90):
        if "GetOrganizations" in query:
            return {"account": {"organizations": [{"id": "org_1", "name": "FailSafe Lab"}]}}
        return {
            "channels": [
                {"id": "ch_yt", "displayName": "FailSafe Lab", "service": "youtube", "isQueuePaused": False},
                {"id": "ch_tt", "displayName": "@failsafelab", "service": "tiktok", "isQueuePaused": False},
                {"id": "ch_ig", "displayName": "@failsafelab", "service": "instagram", "isQueuePaused": False},
            ]
        }

    with patch("cts_factory.publish.buffer._buffer_graphql", side_effect=_fake_gql):
        info = inspect_publish_account()

    assert "BUFFER_KEY_DO_NOT_LEAK" not in json.dumps(info)
    assert info["provider"] == "buffer"
    assert info["connected_services"] == ["instagram", "tiktok", "youtube"]
    assert info["resolution_error"] is None


# ---------------------------------------------------------------------------
# Task 2 Remediation Tests: Schedule Planner, Caps, Resilience, Partial Retry,
# Conflict-Safe Merge, Pre-flight Media Check, Step Summary & Workflow Hygiene
# ---------------------------------------------------------------------------


def _make_fake_episode(repo_root: Path, slug: str, ep_id: str, title: str = "How Steel Survives Extreme Load") -> None:
    ep_dir = repo_root / "episodios" / slug
    ep_dir.mkdir(parents=True, exist_ok=True)
    (ep_dir / f"{slug}.mp4").write_bytes(b"FAKE_MP4_BYTES")
    (ep_dir / "cover.png").write_bytes(b"\x89PNGFAKE")
    (ep_dir / "cover.jpg").write_bytes(b"\xff\xd8\xffFAKEJPG")
    (ep_dir / "qa_report.json").write_text(json.dumps({"passed": True, "violations": []}), encoding="utf-8")
    (ep_dir / "publish_meta.json").write_text(
        json.dumps(
            {
                "episode_id": ep_id,
                "youtube_title": title,
                "youtube_description": "Engineering breakdown <demo>.",
                "ig_tiktok_caption": "Physics wins.",
                "hashtags": ["#engineering", "#failsafelab"],
                "pinned_comment": "Comment YES or NO",
                "ai_disclosure": False,
                "language": "en-US",
            }
        ),
        encoding="utf-8",
    )


def test_parse_daily_slots_normalizes_dedupes_sorts_and_validates() -> None:
    from cts_factory.publish.schedule import parse_daily_slots

    assert parse_daily_slots("19:17, 14:17, 14:17") == ("14:17", "19:17")
    assert parse_daily_slots(["9:05", "19:17"]) == ("09:05", "19:17")

    for bad in ("", "   ", "25:00", "14:60", "not-a-time", "14:7"):
        with pytest.raises(ValueError):
            parse_daily_slots(bad)


def test_plan_upcoming_slots_dec1_spillover_enforces_daily_cap_and_starts_dec2() -> None:
    """Exact production regression test: ep12 & ep13 consumed 2/2 on 2026-12-01 -> must skip Dec 1 19:17 BRT."""
    from datetime import datetime

    from cts_factory.publish.queue import QueueItem
    from cts_factory.publish.schedule import plan_upcoming_slots

    queue = PublishQueue(
        items=[
            QueueItem(
                episode_id="ep01",
                slug="ep01_old",
                status="scheduled",  # legacy Upload-Post item from past must NOT count as active future
                published_at_utc="2026-11-25T16:24:39Z",
            ),
            QueueItem(
                episode_id="ep12",
                slug="ep12_car_airbag_explosion",
                status="published",
                published_at_utc="2026-12-01T07:46:12Z",
            ),
            QueueItem(
                episode_id="ep13",
                slug="ep13_nuclear_submarine_ballast",
                status="published",
                published_at_utc="2026-12-01T10:55:48Z",
            ),
        ]
    )

    now = datetime(2026, 12, 1, 20, 55, 0, tzinfo=UTC)  # 17:55 BRT, before 19:17 BRT!
    slots = plan_upcoming_slots(queue, now, horizon_slots=6, max_per_day=2)

    assert len(slots) == 6
    # Dec 1 19:17 BRT (22:17Z) MUST be skipped because Dec 1 already has 2/2 published!
    assert [s.due_at_utc for s in slots] == [
        "2026-12-02T17:17:00Z",
        "2026-12-02T22:17:00Z",
        "2026-12-03T17:17:00Z",
        "2026-12-03T22:17:00Z",
        "2026-12-04T17:17:00Z",
        "2026-12-04T22:17:00Z",
    ]
    assert slots[0].due_at_local == "2026-12-02T14:17:00-03:00"
    assert slots[0].slot_key == "2026-12-02@14:17@America/Sao_Paulo"
    assert slots[1].due_at_local == "2026-12-02T19:17:00-03:00"


def test_plan_upcoming_slots_dual_date_midnight_cap_lead_time_and_buffer_ceiling() -> None:
    from datetime import datetime

    from cts_factory.publish.queue import QueueItem
    from cts_factory.publish.schedule import compute_occupied_state, plan_upcoming_slots

    # 1. Min lead time: 14:12 BRT is only 5 min before 14:17 BRT -> skips 14:17, picks 19:17 BRT
    empty_q = PublishQueue()
    now_close = datetime(2026, 12, 2, 17, 12, 0, tzinfo=UTC)  # 14:12 BRT
    slots_lead = plan_upcoming_slots(empty_q, now_close, horizon_slots=2, min_lead_minutes=10)
    assert [s.due_at_utc for s in slots_lead] == [
        "2026-12-02T22:17:00Z",
        "2026-12-03T17:17:00Z",
    ]

    # 2. Dual-date midnight spillover: 2 posts at 22:30 & 23:00 BRT on Dec 1 land on UTC 2026-12-02!
    # Therefore UTC 2026-12-02 already has 2/2 -> Dec 2 14:17 BRT (17:17Z) must be blocked by UTC cap!
    midnight_q = PublishQueue(
        items=[
            QueueItem(episode_id="ep10", slug="ep10", status="published", published_at_utc="2026-12-02T01:30:00Z"),
            QueueItem(episode_id="ep11", slug="ep11", status="published", published_at_utc="2026-12-02T02:00:00Z"),
        ]
    )
    now_morning = datetime(2026, 12, 2, 12, 0, 0, tzinfo=UTC)  # 09:00 BRT
    slots_dual = plan_upcoming_slots(midnight_q, now_morning, horizon_slots=2, max_per_day=2)
    assert slots_dual[0].utc_date == "2026-12-03"
    assert slots_dual[0].due_at_utc == "2026-12-03T17:17:00Z"

    # 3. Remote deduplication (+/-5 min & 3 channels per episode) + Buffer Free ceiling (max_buffer_queue=8)
    sched_q = PublishQueue(
        items=[
            QueueItem(
                episode_id="ep14",
                slug="ep14",
                status="scheduled",
                scheduled_for_utc="2026-12-02T17:17:00Z",
                slot_key="2026-12-02@14:17@America/Sao_Paulo",
            )
        ]
    )
    # 3 channels for ep14 (within 2 min of local) + 1 externally scheduled post on Dec 2 19:17 BRT
    remote_ts = [
        "2026-12-02T17:17:00Z",
        "2026-12-02T17:17:02Z",
        "2026-12-02T17:19:00Z",
        "2026-12-02T22:17:00Z",
    ]
    state = compute_occupied_state(sched_q, now_morning, remote_scheduled_utc=remote_ts)
    assert state.local_future_count == 1
    assert state.active_future_count == 2  # NOT 4 or 5!
    assert state.utc_day_counts["2026-12-02"] == 2
    assert state.local_day_counts["2026-12-02"] == 2

    # Buffer ceiling: if remote channel already has 7 queued posts and max_buffer_queue=8, plan at most 1!
    capped = plan_upcoming_slots(
        sched_q,
        now_morning,
        horizon_slots=6,
        max_buffer_queue=8,
        remote_scheduled_utc=remote_ts,
        remote_channel_max_queue=7,
    )
    assert len(capped) == 1
    assert capped[0].due_at_utc == "2026-12-03T17:17:00Z"


def test_find_due_catchup_slot_for_non_scheduling_providers() -> None:
    from datetime import datetime

    from cts_factory.publish.queue import QueueItem
    from cts_factory.publish.schedule import find_due_catchup_slot

    q = PublishQueue()
    # 10:00 BRT -> before first slot (14:17 BRT) -> None
    assert find_due_catchup_slot(q, datetime(2026, 12, 2, 13, 0, 0, tzinfo=UTC)) is None

    # 15:00 BRT -> first slot (14:17 BRT) due!
    slot1 = find_due_catchup_slot(q, datetime(2026, 12, 2, 18, 0, 0, tzinfo=UTC))
    assert slot1 is not None and slot1.slot_time_local == "14:17"

    # After publishing 1 episode at 15:00 BRT -> 15:30 BRT returns None (no double post!)
    q.items.append(
        QueueItem(episode_id="ep14", slug="ep14", status="published", published_at_utc="2026-12-02T18:01:00Z", slot_key=slot1.slot_key)
    )
    assert find_due_catchup_slot(q, datetime(2026, 12, 2, 18, 30, 0, tzinfo=UTC)) is None

    # 20:00 BRT -> second slot (19:17 BRT) due!
    slot2 = find_due_catchup_slot(q, datetime(2026, 12, 2, 23, 0, 0, tzinfo=UTC))
    assert slot2 is not None and slot2.slot_time_local == "19:17"

    # After 2nd publish -> cap reached -> None
    q.items.append(
        QueueItem(episode_id="ep15", slug="ep15", status="published", published_at_utc="2026-12-02T23:01:00Z", slot_key=slot2.slot_key)
    )
    assert find_due_catchup_slot(q, datetime(2026, 12, 2, 23, 30, 0, tzinfo=UTC)) is None


def test_partial_failure_marks_partial_exits_nonzero_persists_and_retry_partial_only_missing(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    from cts_factory.publish.__main__ import main as publish_cli_main

    _make_fake_episode(tmp_path, "ep01_test_brake", "ep01")
    qpath = tmp_path / "publish_queue.json"
    monkeypatch.setenv("PUBLISH_PROVIDER", "buffer")
    monkeypatch.setenv("PUBLISH_API_KEY", "k_buffer")
    monkeypatch.chdir(tmp_path)

    dispatched_batches: list[list[str]] = []

    def _fake_dispatch(provider: str, payload: PublishPayload, dry_run: bool = False) -> dict:
        dispatched_batches.append(list(payload.platforms))
        if len(dispatched_batches) == 1:
            return {
                "ok": True,
                "provider": "buffer",
                "dispatch_state": "published",
                "effective_platforms": ["youtube", "tiktok", "instagram"],
                "succeeded_platforms": ["tiktok", "instagram"],
                "results": {
                    "tiktok": {"success": True, "post_id": "tt_1"},
                    "instagram": {"success": True, "post_id": "ig_1"},
                },
                "partial_failures": {"youtube": "YouTube daily cap reached"},
            }
        # Second call MUST only receive ["youtube"]!
        assert payload.platforms == ["youtube"]
        return {
            "ok": True,
            "provider": "buffer",
            "dispatch_state": "published",
            "effective_platforms": ["youtube"],
            "succeeded_platforms": ["youtube"],
            "results": {"youtube": {"success": True, "post_id": "yt_1"}},
        }

    with (
        patch("cts_factory.publish.runner.dispatch_publish", side_effect=_fake_dispatch),
        patch("cts_factory.publish.runner._verify_media_url_reachable", return_value=(True, "ok")),
    ):
        # 1. Initial publish hits partial failure -> CLI MUST exit 2 AND persist partial state!
        rc1 = publish_cli_main(["--count", "1"])
        assert rc1 == 2
        q1 = PublishQueue.load(qpath)
        it1 = q1.get_by_slug("ep01_test_brake")
        assert it1 is not None
        assert it1.status == "partial"
        assert it1.succeeded_platforms == ["tiktok", "instagram"]
        assert "youtube" in it1.failed_platforms
        assert it1.last_error and "youtube" in it1.last_error
        assert it1.attempts == 1

        # 2. --retry-partial MUST dispatch ONLY ["youtube"] and promote to "published" keeping all 3 results!
        rc2 = publish_cli_main(["--retry-partial", "--count", "5"])
        assert rc2 == 0
        q2 = PublishQueue.load(qpath)
        it2 = q2.get_by_slug("ep01_test_brake")
        assert it2 is not None
        assert it2.status == "published"
        assert set(it2.succeeded_platforms) == {"tiktok", "instagram", "youtube"}
        assert it2.failed_platforms == {}
        assert it2.last_error is None
        assert set(it2.external_ids["results"].keys()) == {"tiktok", "instagram", "youtube"}
        assert "partial_failures" not in it2.external_ids
        assert it2.attempts == 2

    assert dispatched_batches == [["youtube", "tiktok", "instagram"], ["youtube"]]


def test_legacy_ep06_ep08_partial_detection_and_retry_partial_preserves_partial_on_error(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    from cts_factory.publish.queue import QueueItem

    _make_fake_episode(tmp_path, "ep06_skywalk_bolt_load", "ep06")
    _make_fake_episode(tmp_path, "ep08_dam_spillway_cavitation", "ep08")
    qpath = tmp_path / "publish_queue.json"

    legacy_queue = PublishQueue(
        items=[
            QueueItem(
                episode_id="ep06",
                slug="ep06_skywalk_bolt_load",
                status="published",
                external_ids={
                    "succeeded_platforms": ["youtube", "tiktok"],
                    "results": {"youtube": {"success": True, "post_id": "yt6"}, "tiktok": {"success": True, "post_id": "tt6"}},
                    "partial_failures": {"instagram": "First comment requires a paid plan"},
                },
            ),
            QueueItem(
                episode_id="ep08",
                slug="ep08_dam_spillway_cavitation",
                status="published",
                external_ids={
                    "succeeded_platforms": ["tiktok", "instagram"],
                    "results": {"tiktok": {"success": True, "post_id": "tt8"}, "instagram": {"success": True, "post_id": "ig8"}},
                    "partial_failures": {"youtube": "Max 2 posts per day"},
                },
            ),
        ]
    )
    legacy_queue.save(qpath)

    loaded = PublishQueue.load(qpath)
    ep06 = loaded.get_by_slug("ep06_skywalk_bolt_load")
    ep08 = loaded.get_by_slug("ep08_dam_spillway_cavitation")
    assert ep06 is not None and ep08 is not None
    assert ep06.has_partial_failures() is True
    assert ep06.missing_platforms() == ["instagram"]
    assert ep08.has_partial_failures() is True
    assert ep08.missing_platforms() == ["youtube"]

    seen_calls: list[tuple[str, list[str]]] = []

    def _retry_dispatch(provider: str, payload: PublishPayload, dry_run: bool = False) -> dict:
        seen_calls.append((payload.slug, list(payload.platforms)))
        if payload.slug == "ep08_dam_spillway_cavitation":
            raise RuntimeError("Transient YouTube error")
        return {
            "ok": True,
            "provider": "buffer",
            "dispatch_state": "published",
            "succeeded_platforms": ["instagram"],
            "results": {"instagram": {"success": True, "post_id": "ig6"}},
        }

    monkeypatch.setenv("PUBLISH_PROVIDER", "buffer")
    monkeypatch.setenv("PUBLISH_API_KEY", "k_test")
    with (
        patch("cts_factory.publish.runner.dispatch_publish", side_effect=_retry_dispatch),
        patch("cts_factory.publish.runner._verify_media_url_reachable", return_value=(True, "ok")),
    ):
        res = run_publish_batch(tmp_path, count=5, provider="buffer", queue_path=qpath, retry_partial=True)

    assert seen_calls == [
        ("ep06_skywalk_bolt_load", ["instagram"]),
        ("ep08_dam_spillway_cavitation", ["youtube"]),
    ]
    assert res["failures"] == 1
    after = PublishQueue.load(qpath)
    ep06_after = after.get_by_slug("ep06_skywalk_bolt_load")
    ep08_after = after.get_by_slug("ep08_dam_spillway_cavitation")
    assert ep06_after is not None and ep06_after.status == "published" and not ep06_after.has_partial_failures()
    # ep08 MUST stay "partial" (NOT "failed") and keep tiktok+instagram recorded!
    assert ep08_after is not None and ep08_after.status == "partial"
    assert ep08_after.effective_succeeded_platforms() == ["tiktok", "instagram"]
    assert ep08_after.missing_platforms() == ["youtube"]


def test_dry_run_never_writes_queue_missing_creds_fail_loudly_and_count_guard(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    from cts_factory.publish.runner import run_refill_schedule

    _make_fake_episode(tmp_path, "ep01_sample", "ep01")
    qpath = tmp_path / "publish_queue.json"

    for env_key in (
        "PUBLISH_PROVIDER",
        "BUFFER_API_KEY",
        "PUBLISH_API_KEY",
        "YOUTUBE_CLIENT_ID",
        "YOUTUBE_CLIENT_SECRET",
        "YOUTUBE_REFRESH_TOKEN",
        "IG_USER_ID",
        "IG_ACCESS_TOKEN",
        "PUBLISH_WEBHOOK_URL",
    ):
        monkeypatch.delenv(env_key, raising=False)

    # 1. Missing credentials with dry_run=False MUST fail loudly (never silently downgrade to dry_run!)
    with pytest.raises(RuntimeError, match="No publishing provider or credentials configured"):
        run_publish_batch(tmp_path, count=1, provider="auto", dry_run=False, queue_path=qpath)

    with pytest.raises(RuntimeError, match="No publishing provider or credentials configured"):
        run_refill_schedule(tmp_path, provider="auto", dry_run=False, queue_path=qpath)

    # 2. count < 1 raises ValueError
    with pytest.raises(ValueError, match="count must be >= 1"):
        run_publish_batch(tmp_path, count=0, provider="dry_run", dry_run=True, queue_path=qpath)

    # 3. dry_run=True NEVER creates or modifies publish_queue.json on disk!
    res_batch = run_publish_batch(tmp_path, count=1, provider="auto", dry_run=True, queue_path=qpath)
    assert res_batch["dry_run"] is True
    assert not qpath.exists()

    res_refill = run_refill_schedule(tmp_path, provider="auto", dry_run=True, queue_path=qpath)
    assert res_refill["dry_run"] is True
    assert res_refill["selected"] == 1
    assert not qpath.exists()


def test_buffer_graphql_retries_429_and_503_but_never_retries_create_post_on_timeout(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    import io
    import urllib.error

    from cts_factory.publish.buffer import (
        _CREATE_POST_MUTATION,
        _GET_ORGS_QUERY,
        _buffer_graphql,
    )

    sleeps: list[float] = []
    monkeypatch.setattr("cts_factory.publish.buffer.time.sleep", lambda s: sleeps.append(s))

    class _FakeResp:
        def __init__(self, body: dict):
            self._raw = json.dumps(body).encode("utf-8")

        def read(self) -> bytes:
            return self._raw

        def __enter__(self):
            return self

        def __exit__(self, *args):
            return False

    # 1. HTTP 429 with Retry-After + HTTP 503 -> retries and succeeds on 3rd attempt
    attempt = {"n": 0}

    def _flaky_429_503(req, timeout=90):
        attempt["n"] += 1
        if attempt["n"] == 1:
            raise urllib.error.HTTPError(
                req.full_url, 429, "Too Many Requests", {"Retry-After": "2"}, io.BytesIO(b"rate limit")
            )
        if attempt["n"] == 2:
            raise urllib.error.HTTPError(
                req.full_url, 503, "Service Unavailable", {}, io.BytesIO(b"upstream busy")
            )
        return _FakeResp({"data": {"createPost": {"post": {"id": "p_ok", "status": "scheduled", "dueAt": "2026-12-02T17:17:00Z"}}}})

    with patch("cts_factory.publish.buffer.urllib.request.urlopen", side_effect=_flaky_429_503):
        data = _buffer_graphql("k_test", _CREATE_POST_MUTATION, variables={"input": {"channelId": "c1"}})
    assert data["createPost"]["post"]["id"] == "p_ok"
    assert attempt["n"] == 3
    assert sleeps[0] == 2.0  # Retry-After honored!

    # 2. CRITICAL: createPost mutation MUST NOT retry on TimeoutError (prevents duplicate posts!)
    mut_calls = {"n": 0}

    def _timeout_always(req, timeout=90):
        mut_calls["n"] += 1
        raise TimeoutError("read timed out")

    with (
        patch("cts_factory.publish.buffer.urllib.request.urlopen", side_effect=_timeout_always),
        pytest.raises(TimeoutError),
    ):
        _buffer_graphql("k_test", _CREATE_POST_MUTATION, variables={"input": {"channelId": "c1"}})
    assert mut_calls["n"] == 1

    # 3. Read query DOES retry on TimeoutError and succeeds
    read_calls = {"n": 0}

    def _timeout_once(req, timeout=90):
        read_calls["n"] += 1
        if read_calls["n"] == 1:
            raise TimeoutError("temporary timeout")
        return _FakeResp({"data": {"account": {"organizations": [{"id": "org_1", "name": "Lab"}]}}})

    with patch("cts_factory.publish.buffer.urllib.request.urlopen", side_effect=_timeout_once):
        rdata = _buffer_graphql("k_test", _GET_ORGS_QUERY)
    assert read_calls["n"] == 2
    assert rdata["account"]["organizations"][0]["id"] == "org_1"


def test_buffer_dispatch_state_mode_paused_warnings_and_queue_state_fallback(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    from cts_factory.publish.buffer import (
        fetch_buffer_queue_state,
        inspect_buffer_account,
    )

    payload = _sample_payload(tmp_path)
    monkeypatch.setenv("PUBLISH_API_KEY", "k_buf")
    monkeypatch.setenv("BUFFER_SHARE_MODE", "addToQueue")

    def _fake_gql_paused(api_key: str, query: str, variables=None, timeout=90):
        if "GetOrganizations" in query:
            return {"account": {"organizations": [{"id": "org_1", "name": "FailSafe Lab"}]}}
        if "GetChannels" in query:
            return {
                "channels": [
                    {"id": "ch_yt", "displayName": "YT Main", "service": "youtube", "isQueuePaused": True},
                    {"id": "ch_tt", "displayName": "TT Main", "service": "tiktok", "isQueuePaused": False},
                    {"id": "ch_ig", "displayName": "IG Main", "service": "instagram", "isQueuePaused": False},
                ]
            }
        if "GetScheduledPosts" in query:
            return {
                "posts": {
                    "edges": [
                        {"node": {"id": "p1", "status": "scheduled", "dueAt": "2026-12-02T17:17:00Z", "channelId": "ch_yt"}},
                        {"node": {"id": "p2", "status": "scheduled", "dueAt": "2026-12-02T17:17:00Z", "channelId": "ch_tt"}},
                    ]
                }
            }
        if "CreatePost" in query:
            inp = variables["input"]
            assert inp["mode"] == "addToQueue"
            return {"createPost": {"post": {"id": f"post_{inp['channelId']}", "status": "buffer", "dueAt": None}}}
        raise AssertionError(f"Unexpected query: {query}")

    with patch("cts_factory.publish.buffer._buffer_graphql", side_effect=_fake_gql_paused):
        out = dispatch_publish("buffer", payload)
        assert out["dispatch_state"] == "scheduled"  # derived from resolved mode != shareNow!
        assert any("isQueuePaused=True" in w for w in out["warnings"])

        acct = inspect_buffer_account()
        assert len(acct["paused_channels"]) == 1
        assert any("isQueuePaused=True" in w for w in acct["warnings"])
        assert acct["scheduled_queue"]["available"] is True
        assert acct["scheduled_queue"]["total_scheduled_posts"] == 2
        assert acct["scheduled_queue"]["max_channel_queue"] == 1

    # Fallback when posts query errors -> returns (None, diagnostic_note) cleanly without raising!
    with patch("cts_factory.publish.buffer._buffer_graphql", side_effect=RuntimeError("schema mismatch")):
        state, note = fetch_buffer_queue_state("k_buf", "org_1", ["ch_yt"])
    assert state is None
    assert note and "falling back" in note.lower()


def test_preflight_media_url_check_and_pinned_main_ref(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    from cts_factory.publish.runner import (
        _resolve_media_urls,
        _verify_media_url_reachable,
    )

    # 1. _resolve_media_urls pins 'main' even when GITHUB_REF_NAME is a feature branch
    monkeypatch.delenv("PUBLISH_MEDIA_BASE_URL", raising=False)
    monkeypatch.delenv("PUBLISH_MEDIA_REF", raising=False)
    monkeypatch.setenv("GITHUB_REPOSITORY", "rradkch-svg/CTS")
    monkeypatch.setenv("GITHUB_REF_NAME", "feat/ephemeral-branch")
    v_url, c_url = _resolve_media_urls("ep14_bullet_train_nose_boom")
    assert "/CTS/main/episodios/ep14_bullet_train_nose_boom/" in v_url
    assert "/CTS/main/episodios/ep14_bullet_train_nose_boom/cover.jpg" in c_url

    monkeypatch.setenv("PUBLISH_MEDIA_REF", "release-v2")
    v_url2, _ = _resolve_media_urls("ep14_bullet_train_nose_boom")
    assert "/CTS/release-v2/episodios/" in v_url2

    # 2. Pre-flight HTTP 404 blocks dispatch before calling Buffer!
    _make_fake_episode(tmp_path, "ep01_missing_remote", "ep01")
    qpath = tmp_path / "publish_queue.json"
    monkeypatch.setenv("PUBLISH_PROVIDER", "buffer")
    monkeypatch.setenv("PUBLISH_API_KEY", "k_buf")

    with (
        patch("cts_factory.publish.runner._verify_media_url_reachable", return_value=(False, "HTTP 404 for video")),
        patch("cts_factory.publish.runner.dispatch_publish") as mock_dispatch,
    ):
        res = run_publish_batch(tmp_path, count=1, provider="buffer", queue_path=qpath)

    assert res["failures"] == 1
    assert res["results"][0]["status"] == "blocked_media"
    mock_dispatch.assert_not_called()

    # 3. Direct unit check of _verify_media_url_reachable handling HTTP 404 vs HTTP 405 -> Range GET 206
    import io
    import urllib.error

    def _err_404(req, timeout=15):
        raise urllib.error.HTTPError(req.full_url, 404, "Not Found", {}, io.BytesIO(b""))

    with patch("cts_factory.publish.runner.urllib.request.urlopen", side_effect=_err_404):
        ok, err = _verify_media_url_reachable("https://example.test/v.mp4")
    assert ok is False and "404" in err

    class _FakeHeadResp:
        def __init__(self) -> None:
            self.status = 206
            self.headers = {"Content-Length": "1024"}

        def __enter__(self):
            return self

        def __exit__(self, *args):
            return False

    def _head_405_then_range_ok(req, timeout=15):
        if req.get_method() == "HEAD":
            raise urllib.error.HTTPError(req.full_url, 405, "Method Not Allowed", {}, io.BytesIO(b""))
        assert req.headers.get("Range") == "bytes=0-0"
        return _FakeHeadResp()

    with patch("cts_factory.publish.runner.urllib.request.urlopen", side_effect=_head_405_then_range_ok):
        ok2, _ = _verify_media_url_reachable("https://example.test/v.mp4", "https://example.test/c.jpg")
    assert ok2 is True


def test_run_refill_schedule_native_buffer_idempotent_and_webhook_catchup(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    from datetime import datetime

    from cts_factory.publish.runner import run_refill_schedule

    for i in range(1, 5):
        _make_fake_episode(tmp_path, f"ep{i:02d}_topic_{i}", f"ep{i:02d}")
    qpath = tmp_path / "publish_queue.json"
    monkeypatch.setenv("PUBLISH_API_KEY", "k_buf")

    now = datetime(2026, 12, 2, 12, 0, 0, tzinfo=UTC)  # 09:00 BRT
    scheduled_calls: list[tuple[str, str | None]] = []

    def _fake_buffer_dispatch(provider: str, payload: PublishPayload, dry_run: bool = False) -> dict:
        scheduled_calls.append((payload.slug, payload.scheduled_date))
        return {
            "ok": True,
            "provider": "buffer",
            "dispatch_state": "scheduled",
            "succeeded_platforms": list(payload.platforms),
            "results": {p: {"success": True, "post_id": f"{payload.slug}_{p}", "due_at": payload.scheduled_date} for p in payload.platforms},
        }

    with (
        patch("cts_factory.publish.buffer.get_buffer_remote_schedule_state", return_value=(None, ["fallback note"])),
        patch("cts_factory.publish.runner._verify_media_url_reachable", return_value=(True, "ok")),
        patch("cts_factory.publish.runner.dispatch_publish", side_effect=_fake_buffer_dispatch),
    ):
        res1 = run_refill_schedule(tmp_path, horizon_slots=3, provider="buffer", queue_path=qpath, now_utc=now)
        assert res1["mode"] == "refill_schedule"
        assert res1["selected"] == 3
        assert res1["failures"] == 0
        assert scheduled_calls == [
            ("ep01_topic_1", "2026-12-02T17:17:00Z"),
            ("ep02_topic_2", "2026-12-02T22:17:00Z"),
            ("ep03_topic_3", "2026-12-03T17:17:00Z"),
        ]
        # 2nd run at the same time MUST be a complete no-op (horizon already full!)
        res2 = run_refill_schedule(tmp_path, horizon_slots=3, provider="buffer", queue_path=qpath, now_utc=now)
        assert res2["selected"] == 0
        assert len(scheduled_calls) == 3

    # Non-scheduling provider (webhook) uses catch-up mode at most 1 due slot per run
    qpath_wh = tmp_path / "publish_queue_wh.json"
    monkeypatch.setenv("PUBLISH_WEBHOOK_URL", "https://hooks.example.test/cts")
    now_after_slot1 = datetime(2026, 12, 2, 18, 0, 0, tzinfo=UTC)  # 15:00 BRT
    with (
        patch("cts_factory.publish.runner._verify_media_url_reachable", return_value=(True, "ok")),
        patch("cts_factory.publish.runner.dispatch_publish", return_value={"ok": True, "id": "wh_1"}),
    ):
        wh1 = run_refill_schedule(tmp_path, provider="webhook", queue_path=qpath_wh, now_utc=now_after_slot1)
        assert wh1["mode"] == "catchup_schedule"
        assert wh1["selected"] == 1
        wh2 = run_refill_schedule(tmp_path, provider="webhook", queue_path=qpath_wh, now_utc=now_after_slot1)
        assert wh2["selected"] == 0


def test_numeric_episode_sorting_unknown_keys_and_conflict_safe_merge(tmp_path: Path) -> None:
    from cts_factory.publish.queue import QueueItem, merge_queue_states

    for ep_num in (100, 10, 2, 9):
        _make_fake_episode(tmp_path, f"ep{ep_num}_topic", f"ep{ep_num}")

    qpath = tmp_path / "publish_queue.json"
    q = sync_publish_queue(tmp_path, queue_path=qpath)
    assert [it.slug for it in q.items] == ["ep2_topic", "ep9_topic", "ep10_topic", "ep100_topic"]

    # Unknown forward-compatible keys in JSON must not crash load()
    raw = json.loads(qpath.read_text(encoding="utf-8"))
    raw["items"][0]["future_v2_field"] = "hello"
    qpath.write_text(json.dumps(raw), encoding="utf-8")
    reloaded = PublishQueue.load(qpath)
    assert len(reloaded.items) == 4

    # Conflict-safe merge: base_queue has newly merged ep22 + concurrent published ep9;
    # updated_queue has newly scheduled ep10 + stale pending ep9 -> NEVER regress ep9 AND preserve ep22!
    base = PublishQueue(
        items=[
            QueueItem(episode_id="ep9", slug="ep9_topic", status="published", published_at_utc="2026-12-01T12:00:00Z"),
            QueueItem(episode_id="ep10", slug="ep10_topic", status="pending"),
            QueueItem(episode_id="ep22", slug="ep22_new_pr", status="pending"),
        ]
    )
    updated = PublishQueue(
        items=[
            QueueItem(episode_id="ep9", slug="ep9_topic", status="pending"),  # stale!
            QueueItem(
                episode_id="ep10",
                slug="ep10_topic",
                status="scheduled",
                scheduled_for_utc="2026-12-02T17:17:00Z",
                succeeded_platforms=["youtube", "tiktok", "instagram"],
                attempts=1,
            ),
        ]
    )
    merged = merge_queue_states(base, updated)
    assert [it.slug for it in merged.items] == ["ep9_topic", "ep10_topic", "ep22_new_pr"]
    assert merged.get_by_slug("ep9_topic").status == "published"  # never regressed!
    assert merged.get_by_slug("ep10_topic").status == "scheduled"
    assert merged.get_by_slug("ep10_topic").scheduled_for_utc == "2026-12-02T17:17:00Z"
    assert merged.get_by_slug("ep22_new_pr").status == "pending"  # preserved from concurrent PR!


def test_direct_youtube_sanitizes_angle_brackets(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    payload = _sample_payload(
        tmp_path,
        youtube_title="Why <Steel> Beams Snap > 500 PSI",
        youtube_description="Check <force> arrows > limit.",
    )
    monkeypatch.setenv("YOUTUBE_CLIENT_ID", "cid")
    monkeypatch.setenv("YOUTUBE_CLIENT_SECRET", "csec")
    monkeypatch.setenv("YOUTUBE_REFRESH_TOKEN", "cref")

    captured_meta: list[dict] = []

    def _fake_http(method: str, url: str, *, body=None, headers=None, timeout=120):
        if "oauth2.googleapis.com/token" in url:
            return 200, {}, {"access_token": "tok"}
        if "upload/youtube/v3/videos" in url:
            captured_meta.append(json.loads(body.decode("utf-8")))
            return 200, {"location": "https://upload.youtube.local/s1"}, {}
        if url == "https://upload.youtube.local/s1":
            return 200, {}, {"id": "YT_SAN_1"}
        if "part=processingDetails" in url and method == "GET":
            return 200, {}, {"items": [{"processingDetails": {"processingStatus": "succeeded"}}]}
        return 200, {}, {}

    with patch("cts_factory.publish.direct._http_call", side_effect=_fake_http):
        out = dispatch_publish("youtube_direct", payload)

    assert out["success"] is True
    assert captured_meta[0]["snippet"]["title"] == "Why (Steel) Beams Snap ) 500 PSI"
    assert captured_meta[0]["snippet"]["description"] == "Check (force) arrows ) limit."


def test_format_step_summary_alerts_and_cli_merge_queue(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    from datetime import datetime

    from cts_factory.publish.__main__ import main as publish_cli_main
    from cts_factory.publish.queue import QueueItem
    from cts_factory.publish.runner import format_step_summary

    now = datetime(2026, 12, 1, 21, 0, 0, tzinfo=UTC)
    low_q = PublishQueue(
        items=[
            QueueItem(episode_id="ep1", slug="ep01_a", status="published"),
            QueueItem(
                episode_id="ep2",
                slug="ep02_b",
                status="partial",
                succeeded_platforms=["tiktok", "instagram"],
                failed_platforms={"youtube": "cap reached"},
            ),
            QueueItem(episode_id="ep3", slug="ep03_c", status="pending"),
        ]
    )
    md = format_step_summary(
        {
            "mode": "refill_schedule",
            "provider": "buffer",
            "dry_run": False,
            "selected": 1,
            "failures": 0,
            "daily_slots": ["14:17", "19:17"],
            "max_per_day": 2,
            "horizon_slots": 6,
            "warnings": ["Buffer channel paused"],
            "results": [
                {
                    "slug": "ep03_c",
                    "status": "scheduled",
                    "scheduled_for_local": "2026-12-02T14:17:00-03:00",
                    "scheduled_for_utc": "2026-12-02T17:17:00Z",
                    "platforms": ["youtube", "tiktok", "instagram"],
                }
            ],
        },
        low_q,
        now_utc=now,
    )
    assert "LOW QUEUE WARNING" in md
    assert "PARTIAL FAILURES DETECTED" in md
    assert "2026-12-01T21:00:00Z" in md
    assert "18:00:00" in md  # BRT (UTC-3)
    assert "ep03_c" in md

    empty_q = PublishQueue(items=[QueueItem(episode_id="ep1", slug="ep01_a", status="published")])
    md_empty = format_step_summary({"mode": "refill_schedule", "provider": "buffer", "failures": 0, "results": []}, empty_q, now_utc=now)
    assert "QUEUE EMPTY" in md_empty

    # End-to-end CLI --merge-queue test
    base_path = tmp_path / "publish_queue.json"
    snap_path = tmp_path / "updated_snap.json"
    PublishQueue(items=[QueueItem(episode_id="ep1", slug="ep01_a", status="pending"), QueueItem(episode_id="ep2", slug="ep02_b", status="pending")]).save(base_path)
    PublishQueue(items=[QueueItem(episode_id="ep1", slug="ep01_a", status="scheduled", scheduled_for_utc="2026-12-02T17:17:00Z")]).save(snap_path)
    monkeypatch.chdir(tmp_path)
    assert publish_cli_main(["--merge-queue", str(snap_path)]) == 0
    merged = PublishQueue.load(base_path)
    assert merged.get_by_slug("ep01_a").status == "scheduled"
    assert merged.get_by_slug("ep02_b").status == "pending"


def test_auto_publish_workflow_yaml_structure_and_guards() -> None:
    wf_path = REPO_ROOT / ".github" / "workflows" / "auto-publish.yml"
    text = wf_path.read_text(encoding="utf-8")

    # Structural & guard invariants verified regardless of whether PyYAML is installed
    assert 'cron: "23 1,7,13,19 * * *"' in text
    assert "actions/checkout@v7" in text
    assert "fetch-depth: 1" in text
    assert "actions/setup-python@v7" in text
    assert "BUFFER_API_URL:" in text
    assert "BUFFER_ENABLE_FIRST_COMMENT:" in text
    assert "PUBLISH_MEDIA_REF: main" in text
    assert "--summary-file \"$GITHUB_STEP_SUMMARY\"" in text
    assert "--merge-queue" in text
    assert "env.EFFECTIVE_DRY_RUN != 'true' && env.EFFECTIVE_MODE != 'check_account'" in text

    try:
        import yaml  # type: ignore[import-not-found]
    except ImportError:
        yaml = None

    if yaml is not None:
        parsed = yaml.safe_load(text)
        triggers = parsed.get("on") or parsed.get(True)
        assert triggers["schedule"] == [{"cron": "23 1,7,13,19 * * *"}]
        inputs = triggers["workflow_dispatch"]["inputs"]
        assert len(inputs) <= 10
        assert set(inputs["mode"]["options"]) == {
            "refill_schedule",
            "publish_now",
            "retry_partial",
            "check_account",
            "sync_only",
        }
        assert inputs["dry_run"]["default"] is True



