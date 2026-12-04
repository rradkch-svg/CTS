"""Unit tests for Task 1 upgrades: YouTube Search SEO, anti-spam, title front-loading, Frame 0 QA, and Nov 2026 Direct API."""

from __future__ import annotations

import json
from pathlib import Path
from unittest import mock

from cts_factory.config import BrandConfig, EpisodeScript, PublishMeta, validate_brand, validate_script
from cts_factory.episodes import get_scene
from cts_factory.packaging.cover import build_episode_package
from cts_factory.publish.connectors import PublishPayload
from cts_factory.publish.direct import YOUTUBE_THUMBNAIL_MAX_BYTES, publish_youtube_direct
from cts_factory.qa.validator import _check_mp4_faststart, _inspect_video_frames
from cts_factory.seo import (
    build_default_seo_description,
    check_youtube_title_front_load,
    looks_like_keyword_stuffing,
    pack_youtube_tags,
    validate_youtube_description_seo,
    validate_youtube_tags,
    youtube_tag_budget_chars,
)

REPO_ROOT = Path(__file__).resolve().parents[1]


def test_youtube_tag_budget_accounts_for_space_quotes_and_commas() -> None:
    # Single-word tag: len = 6; multi-word tag: len = 10 + 2 virtual quotes = 12; comma = 1 -> 19
    assert youtube_tag_budget_chars(["brakes", "air brakes"]) == 6 + 1 + (10 + 2)

    # Exact 500-char enforcement with multi-word tags (+2 quotes each)
    long_tags = [f"engineering topic number {i:02d}" for i in range(40)]
    packed = pack_youtube_tags(long_tags, max_chars=500)
    assert len(packed) > 10
    assert youtube_tag_budget_chars(packed) <= 500
    # Adding the next tag would exceed 500 chars
    next_tag = long_tags[len(packed)]
    assert youtube_tag_budget_chars(packed + [next_tag]) > 500

    # Validation catches exceeding 500 chars, '#', '<', and duplicates
    assert any("exceeds limit 500" in e for e in validate_youtube_tags(long_tags, max_count=100))
    assert any("'#'" in e for e in validate_youtube_tags(["#engineering"]))
    assert any("duplicate" in e for e in validate_youtube_tags(["Air Brakes", "air brakes"]))


def test_anti_keyword_stuffing_rejects_comma_dumps_and_allows_natural_prose() -> None:
    spam_desc = (
        "In this video we show how semi-truck air brakes work!\n\n"
        "air brakes, semi truck, trucks, engineering, physics, failsafe,"
    )
    assert looks_like_keyword_stuffing(spam_desc) is True
    errs = validate_youtube_description_seo(spam_desc)
    assert any("keyword stuffing" in e for e in errs)

    clean_desc = (
        "Why do semi-truck air brakes slam locked automatically when a brake line snaps? "
        "This 3D mechanical cutaway explains spring-brake chambers, 120 PSI air pressure, "
        "and fail-safe heavy truck engineering on FailSafe Lab."
    )
    assert looks_like_keyword_stuffing(clean_desc) is False
    assert validate_youtube_description_seo(clean_desc, require_non_empty=True) == []
    assert any("blank" in e for e in validate_youtube_description_seo("", require_non_empty=True))
    assert any("'<'" in e for e in validate_youtube_description_seo("Force < 120 PSI explained."))


def test_title_front_loading_detects_weak_prefix_and_buried_emphasis() -> None:
    good = check_youtube_title_front_load("Why Manual Gears STOP Grinding When You Shift")
    assert good["front_loaded"] is True
    assert good["emphasis_word"] == "STOP"
    assert good["emphasis_word_index"] == 4
    assert good["emphasis_end_char"] <= 35

    weak = check_youtube_title_front_load("The Hidden Cone That Stops Gears GRINDING")
    assert weak["front_loaded"] is False
    assert any("filler prefix" in w for w in weak["warnings"])
    assert any("word #7" in w for w in weak["warnings"])
    assert any("> 35" in w for w in weak["warnings"])


def test_default_seo_description_strips_hashtags_and_cta_question() -> None:
    desc = build_default_seo_description(
        youtube_title="Why Semi-Trucks LOCK Up If Brake Lines Snap",
        ig_tiktok_caption=(
            "Cut a car's brake line and you lose braking. Snap a semi-truck air line and steel springs lock every wheel! "
            "Would you trust hydraulic brakes? Comment YES or NO. #trucks #engineering"
        ),
    )
    assert "#" not in desc
    assert "Comment YES or NO" not in desc
    assert "FailSafe Lab" in desc
    assert validate_youtube_description_seo(desc, require_non_empty=True) == []


def test_publish_payload_prefers_explicit_youtube_tags_override() -> None:
    payload = PublishPayload(
        episode_id="ep16",
        slug="ep16_semi_truck_air_brakes",
        platforms=["youtube"],
        youtube_title="Why Semi-Trucks LOCK Up If Brake Lines Snap",
        youtube_description="Natural prose description about air brakes on FailSafe Lab.",
        caption="Caption",
        hashtags=["#engineering", "#trucks"],
        pinned_comment="Comment?",
        mp4_path=Path("dummy.mp4"),
        cover_path=Path("dummy.png"),
        video_url="https://example.com/v.mp4",
        cover_url="https://example.com/c.jpg",
        youtube_tags_override=["how semi truck air brakes work", "air brake chamber explained", "FailSafe Lab"],
        youtube_category_id="28",
    )
    tags = payload.youtube_tags()
    assert tags == ["how semi truck air brakes work", "air brake chamber explained", "FailSafe Lab"]
    assert youtube_tag_budget_chars(tags) <= 500


def test_brand_and_pending_episodes_ep14_to_ep21_seo_ready(tmp_path: Path) -> None:
    brand = BrandConfig.load(REPO_ROOT / "brand.json")
    assert validate_brand(brand) == []
    assert brand.publishing.youtube_category_id == "28"
    assert brand.publishing.youtube_description_max_chars == 450
    assert brand.publishing.youtube_hd_warmup_minutes == 30

    # Verify ep09 title fix + ep14..ep21 populated SEO metadata
    ep09 = EpisodeScript.load(REPO_ROOT / "episodios/ep09_spacecraft_heat_shield/script.json")
    assert validate_script(ep09, brand) == []

    for slug in (
        "ep14_bullet_train_nose_boom",
        "ep15_skyscraper_mass_damper",
        "ep16_semi_truck_air_brakes",
        "ep17_impact_wrench_hammer",
        "ep18_jet_thrust_reverser",
        "ep19_comet_square_windows",
        "ep20_panama_canal_locks",
        "ep21_manual_gearbox_synchro",
    ):
        ep_dir = REPO_ROOT / "episodios" / slug
        meta = json.loads((ep_dir / "publish_meta.json").read_text(encoding="utf-8"))
        assert validate_youtube_description_seo(meta["youtube_description"], require_non_empty=True) == []
        assert len(meta["youtube_tags"]) >= 8
        assert validate_youtube_tags(meta["youtube_tags"]) == []
        assert meta["youtube_category_id"] == "28"
        checklist = (ep_dir / "PUBLISH_CHECKLIST.md").read_text(encoding="utf-8")
        assert "Leave minimal/blank" not in checklist
        assert "YouTube Studio Manual-Only Verification" in checklist
        assert meta["youtube_description"] in checklist

    # Verify PublishMeta round-trip with new optional fields + cover package export
    ep16 = EpisodeScript.load(REPO_ROOT / "episodios/ep16_semi_truck_air_brakes/script.json")
    reloaded_pm = PublishMeta.from_dict(ep16.publish_meta.to_dict())
    assert reloaded_pm == ep16.publish_meta
    out = build_episode_package(brand, ep16, get_scene(ep16.slug), tmp_path / "ep16", repo_root=REPO_ROOT)
    pkg_meta = json.loads(out["publish_meta"].read_text(encoding="utf-8"))
    assert pkg_meta["youtube_title_front_load"]["front_loaded"] is True
    assert pkg_meta["youtube_tags_budget_chars"] == youtube_tag_budget_chars(pkg_meta["youtube_tags"])


def test_mp4_faststart_and_frame0_inspection_on_ep16() -> None:
    mp4 = REPO_ROOT / "episodios/ep16_semi_truck_air_brakes/ep16_semi_truck_air_brakes.mp4"
    assert _check_mp4_faststart(mp4) is True
    f0 = _inspect_video_frames(mp4, sample_max_s=2.0, step_s=1.0)
    assert f0["available"] is True
    assert f0["frame0_luma_mean"] >= 15.0
    assert f0["frame0_std"] >= 15.0
    assert f0["frame0_hero_lap_var"] > 100.0
    assert 0.0 <= f0["best_thumbnail_frame_sec"] <= 2.0


def test_direct_youtube_api_nov_2026_processing_poll_and_paid_placement(tmp_path: Path) -> None:
    mp4 = tmp_path / "short.mp4"
    mp4.write_bytes(b"fake-mp4-binary")
    jpg = tmp_path / "cover.jpg"
    jpg.write_bytes(b"\xff\xd8\xff\xe0fake-jpeg")

    payload = PublishPayload(
        episode_id="ep16",
        slug="ep16_semi_truck_air_brakes",
        platforms=["youtube"],
        youtube_title="Why Semi-Trucks LOCK Up If Brake Lines Snap",
        youtube_description="Natural engineering cutaway description on FailSafe Lab.",
        caption="Caption",
        hashtags=["#engineering"],
        pinned_comment="Would you trust hydraulic brakes?",
        mp4_path=mp4,
        cover_path=jpg,
        cover_jpg_path=jpg,
        video_url="https://example.com/v.mp4",
        cover_url="https://example.com/c.jpg",
        scheduled_date="2026-12-03T17:17:00Z",
        youtube_tags_override=["how semi truck air brakes work", "FailSafe Lab"],
        youtube_category_id="28",
    )

    calls: list[tuple[str, str, bytes | None]] = []
    poll_count = {"n": 0}

    def fake_http_call(method: str, url: str, *, body=None, headers=None, timeout=120):
        calls.append((method, url, body))
        if "oauth2.googleapis.com/token" in url:
            return 200, {}, {"access_token": "tok_test"}
        if "uploadType=resumable" in url:
            return 200, {"location": "https://upload.example.test/session1"}, {}
        if url == "https://upload.example.test/session1":
            return 200, {}, {"id": "yt_vid_123"}
        if "part=processingDetails" in url:
            poll_count["n"] += 1
            status = "processing" if poll_count["n"] == 1 else "succeeded"
            return 200, {}, {"items": [{"processingDetails": {"processingStatus": status}}]}
        if "thumbnails/set" in url:
            return 200, {}, {"items": [{"default": {"url": "https://i.ytimg.com/thumb.jpg"}}]}
        raise AssertionError(f"Unexpected HTTP call: {method} {url}")

    env = {
        "YOUTUBE_CLIENT_ID": "cid",
        "YOUTUBE_CLIENT_SECRET": "csec",
        "YOUTUBE_REFRESH_TOKEN": "cref",
        "YOUTUBE_THUMB_POLL_INTERVAL_S": "0.0",
        "YOUTUBE_THUMB_POLL_TIMEOUT_S": "5.0",
    }
    with mock.patch.dict("os.environ", env, clear=False), mock.patch(
        "cts_factory.publish.direct._http_call", side_effect=fake_http_call
    ):
        res = publish_youtube_direct(payload)

    assert YOUTUBE_THUMBNAIL_MAX_BYTES == 50 * 1024 * 1024
    assert res["success"] is True
    assert res["video_id"] == "yt_vid_123"
    assert res["thumbnail_set"] is True
    assert poll_count["n"] == 2  # waited for 'processing' -> 'succeeded' before calling thumbnails.set!

    # Verify init call includes paidProductPlacementDetails=False and explicit tags
    init_calls = [c for c in calls if "uploadType=resumable" in c[1]]
    assert len(init_calls) == 1
    assert "paidProductPlacementDetails" in init_calls[0][1]
    init_body = json.loads(init_calls[0][2].decode("utf-8"))
    assert init_body["paidProductPlacementDetails"] == {"hasPaidProductPlacement": False}
    assert init_body["snippet"]["tags"] == ["how semi truck air brakes work", "FailSafe Lab"]
    assert init_body["snippet"]["categoryId"] == "28"
    assert init_body["status"]["privacyStatus"] == "private"
    assert init_body["status"]["publishAt"] == "2026-12-03T17:17:00Z"

    # Verify processingDetails polls occurred STRICTLY BEFORE thumbnails/set
    urls = [c[1] for c in calls]
    last_poll_idx = max(i for i, u in enumerate(urls) if "part=processingDetails" in u)
    thumb_idx = next(i for i, u in enumerate(urls) if "thumbnails/set" in u)
    assert last_poll_idx < thumb_idx
