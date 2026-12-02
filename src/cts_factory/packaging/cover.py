"""Cohesive 1080x1920 episode covers, strict grid crop previews, and publish pack export."""

from __future__ import annotations

import json
from pathlib import Path

from PIL import Image, ImageDraw

from cts_factory.config import BrandConfig, EpisodeScript
from cts_factory.engine.materials import Palette
from cts_factory.engine.primitives import load_font
from cts_factory.episodes.base import EpisodeScene


def _draw_cover_text_centered(
    draw: ImageDraw.ImageDraw,
    lines: list[str],
    x_min: int,
    x_max: int,
    y_start: int,
    font_path: str,
    p: Palette,
) -> None:
    max_w = x_max - x_min - 28
    font_size = 66
    while font_size >= 38:
        f = load_font(font_path, font_size)
        sp_w = max(16, int(font_size * 0.34))
        widest = max(
            sum(draw.textbbox((0, 0), w, font=f, stroke_width=5)[2] for w in ln.upper().split())
            + sp_w * max(0, len(ln.upper().split()) - 1)
            for ln in lines
        )
        if widest <= max_w:
            break
        font_size -= 4
    f = load_font(font_path, font_size)
    sp_w = max(16, int(font_size * 0.34))
    lh = draw.textbbox((0, 0), "Ag", font=f, stroke_width=5)[3] + 10
    cx = (x_min + x_max) // 2
    y = y_start
    for idx, raw_ln in enumerate(lines):
        toks = raw_ln.upper().split()
        ws = [draw.textbbox((0, 0), w, font=f, stroke_width=5)[2] for w in toks]
        tw = sum(ws) + sp_w * max(0, len(toks) - 1)
        x = max(x_min, min(x_max - tw, cx - tw // 2))
        col = p.text_highlight if idx == len(lines) - 1 else p.text_primary
        for w, ww in zip(toks, ws):
            draw.text((x + 4, y + 5), w, font=f, fill=p.ink, stroke_width=6, stroke_fill=p.ink)
            draw.text((x, y), w, font=f, fill=col, stroke_width=5, stroke_fill=p.ink)
            x += ww + sp_w
        y += lh


def _apply_cover_scrims(cover: Image.Image, p: Palette) -> None:
    """Apply smooth top & bottom dark vignette scrims behind cover typography for effortless legibility."""
    import numpy as np

    arr = np.array(cover, dtype=np.float32)
    h, w = arr.shape[:2]
    ys = np.arange(h, dtype=np.float32)[:, None]
    # Top scrim strongest over y=380..620, gently feathering out by y=720
    top_a = np.clip(1.0 - np.maximum(0.0, ys - 560.0) / 160.0, 0.0, 1.0) * 0.62
    # Bottom scrim strongest below y=1400, gently feathering in from y=1320
    bot_a = np.clip((ys - 1320.0) / 130.0, 0.0, 1.0) * 0.60
    alpha = np.maximum(top_a, bot_a)[:, :, None]
    bg = np.array(p.bg_dark, dtype=np.float32)[None, None, :]
    blended = arr * (1.0 - alpha) + bg * alpha
    cover.paste(Image.fromarray(np.clip(blended, 0, 255).astype(np.uint8), mode="RGB"))


def build_episode_package(
    brand: BrandConfig,
    script: EpisodeScript,
    scene: EpisodeScene,
    episode_dir: Path,
    repo_root: Path | None = None,
) -> dict[str, Path]:
    """Generate 1080x1920 cover.png (1:1 & 3:4 grid safe), cover_grid_preview.png, publish_meta.json, and checklist."""
    episode_dir.mkdir(parents=True, exist_ok=True)
    w, h = brand.video_spec.width, brand.video_spec.height
    p = Palette.from_brand(brand)
    grid = brand.visual_style.safe_zones.cover_reels_grid  # x=90..990, y=330..1580
    r34 = brand.visual_style.safe_zones.cover_3x4          # x=90..990, y=260..1660

    scene.prepare(brand, script, None)
    cover = Image.new("RGB", (w, h), p.bg_dark)
    draw = ImageDraw.Draw(cover)
    scene.render_cover_hero(cover, draw)
    _apply_cover_scrims(cover, p)
    draw = ImageDraw.Draw(cover)

    font_black = str(brand.visual_style.resolve_font_path("primary", repo_root=repo_root))
    font_bold = str(brand.visual_style.resolve_font_path("secondary", repo_root=repo_root))

    # Top series badge strictly inside BOTH 1:1 center crop (y=420..1500) AND Reels grid (y=330..1580)
    f_series = load_font(font_bold, 26)
    badge = f"{brand.channel_name.upper()}  //  EP {script.episode_id[-2:]}"
    bb = draw.textbbox((0, 0), badge, font=f_series)
    bw = (bb[2] - bb[0]) + 52
    bx0 = (w - bw) // 2
    by0 = 432
    draw.rounded_rectangle([bx0, by0, bx0 + bw, by0 + 52], radius=14, fill=p.surface_panel, outline=p.cyan, width=3)
    draw.text((bx0 + 26, by0 + (52 - (bb[3] - bb[1])) // 2 - bb[1]), badge, font=f_series, fill=p.cyan)

    # Bold 2-line headline cleanly in y=496..640 (well clear of 3D hero center!)
    _draw_cover_text_centered(
        draw,
        lines=script.cover_headline or [script.hook_text],
        x_min=grid.x_min,
        x_max=grid.x_max,
        y_start=498,
        font_path=font_black,
        p=p,
    )

    # Bottom series bar strictly inside 1:1 center crop (y=1424..1484 <= 1500!)
    pill_text = f"3D ENGINEERING  •  {brand.handle.upper()}"
    f_bot = load_font(font_bold, 26)
    pb = draw.textbbox((0, 0), pill_text, font=f_bot)
    pw = (pb[2] - pb[0]) + 56
    px0 = (w - pw) // 2
    py0 = 1424
    draw.rounded_rectangle([px0, py0, px0 + pw, py0 + 58], radius=14, fill=p.surface_panel, outline=p.amber, width=3)
    draw.text((px0 + 28, py0 + (58 - (pb[3] - pb[1])) // 2 - pb[1]), pill_text, font=f_bot, fill=p.text_highlight)

    cover_path = episode_dir / "cover.png"
    cover.save(cover_path, format="PNG", optimize=True)
    # Instagram Reels Graph API / Upload-Post cover_image strictly requires JPEG (<= 8 MB)
    cover_jpg_path = episode_dir / "cover.jpg"
    cover.convert("RGB").save(cover_jpg_path, format="JPEG", quality=92, optimize=True, progressive=True)

    # --- Side-by-side grid crop verification sheet ---
    # Panel 1: full 9:16 with safe guides; Panel 2: 3:4 crop; Panel 3: Reels tight grid crop
    thumb_h = 960
    p1 = cover.copy()
    d1 = ImageDraw.Draw(p1)
    d1.rectangle([r34.x_min, r34.y_min, r34.x_max, r34.y_max], outline=p.cyan, width=6)
    d1.rectangle([grid.x_min, grid.y_min, grid.x_max, grid.y_max], outline=p.emerald, width=6)
    p1_s = p1.resize((540, thumb_h), Image.Resampling.LANCZOS)

    c34 = cover.crop((0, r34.y_min, w, r34.y_max))
    c34_s = c34.resize((int(540 * (w / (r34.y_max - r34.y_min)) * (r34.y_max - r34.y_min) / w), int(540 * (r34.y_max - r34.y_min) / w)), Image.Resampling.LANCZOS)

    creels = cover.crop((0, grid.y_min, w, grid.y_max))
    creels_s = creels.resize((540, int(540 * (grid.y_max - grid.y_min) / w)), Image.Resampling.LANCZOS)

    sheet = Image.new("RGB", (1740, 1080), p.bg_dark)
    sdraw = ImageDraw.Draw(sheet)
    f_hdr = load_font(font_bold, 26)
    sheet.paste(p1_s, (30, 80))
    sdraw.text((30, 32), "1. FULL 9:16 + SAFE GUIDES", font=f_hdr, fill=p.text_primary)
    sheet.paste(c34_s, (600, 80 + (thumb_h - c34_s.height) // 2))
    sdraw.text((600, 32), "2. YOUTUBE 3:4 CROP (y=260..1660)", font=f_hdr, fill=p.cyan)
    sheet.paste(creels_s, (1170, 80 + (thumb_h - creels_s.height) // 2))
    sdraw.text((1170, 32), "3. REELS GRID CROP (y=330..1580)", font=f_hdr, fill=p.emerald)

    preview_path = episode_dir / "cover_grid_preview.png"
    sheet.save(preview_path, format="PNG", optimize=True)

    # --- Export publish_meta.json & PUBLISH_CHECKLIST.md ---
    from cts_factory.seo import (
        check_youtube_title_front_load,
        pack_youtube_tags,
        youtube_tag_budget_chars,
    )

    pm = script.publish_meta
    yt_tags = pack_youtube_tags(pm.youtube_tags, max_chars=500) if pm.youtube_tags else []
    yt_tags_budget = youtube_tag_budget_chars(yt_tags)
    yt_cat_id = (pm.youtube_category_id or brand.publishing.youtube_category_id or "28").strip() or "28"
    front_load = check_youtube_title_front_load(pm.youtube_title)
    meta_payload = {
        "episode_id": script.episode_id,
        "slug": script.slug,
        "channel_name": brand.channel_name,
        "handle": brand.handle,
        "language": brand.language,
        "youtube_title": pm.youtube_title,
        "youtube_title_length": len(pm.youtube_title),
        "youtube_title_front_load": front_load,
        "youtube_description": pm.youtube_description,
        "youtube_tags": yt_tags,
        "youtube_tags_budget_chars": yt_tags_budget,
        "youtube_category_id": yt_cat_id,
        "thumbnail_frame_sec": pm.thumbnail_frame_sec,
        "ig_tiktok_caption": pm.ig_tiktok_caption,
        "hashtags": list(pm.hashtags),
        "pinned_comment": pm.pinned_comment,
        "related_video_slot": pm.related_video_slot,
        "schedule_hour": pm.schedule_hour,
        "ai_disclosure": pm.ai_disclosure,
        "youtube_hd_warmup_minutes": brand.publishing.youtube_hd_warmup_minutes,
        "youtube_hide_likes_early_channel": brand.publishing.youtube_hide_likes_early_channel,
        "youtube_allow_remix_default": brand.publishing.youtube_allow_remix_default,
        "never_delete_stalled_shorts": brand.publishing.never_delete_stalled_shorts,
        "review_metrics_after_hours": brand.publishing.review_metrics_after_hours,
        "stayed_to_watch_target_pct": brand.publishing.stayed_to_watch_target_pct,
    }
    meta_path = episode_dir / "publish_meta.json"
    meta_path.write_text(json.dumps(meta_payload, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")

    desc_display = (
        pm.youtube_description.strip()
        if pm.youtube_description.strip()
        else "*(MISSING — add 1–2 natural English SEO sentences, 120–320 chars, 0 `#`, zero comma-list stuffing!)*"
    )
    tags_display = ", ".join(yt_tags) if yt_tags else "*(none configured — add 8–10 focused multi-word en-US engineering tags)*"
    thumb_frame_line = (
        f"`t = {pm.thumbnail_frame_sec:.1f}s` (auto-detected high-contrast frame) or upload `cover.jpg` (`1080x1920`) in Desktop Studio"
        if pm.thumbnail_frame_sec is not None
        else "Upload `cover.jpg` (`1080x1920`, verified against `cover_grid_preview.png`) in Desktop Studio (Nov 2026 native Shorts thumbnail)"
    )
    front_load_badge = (
        f"PASS (`{front_load['shelf_preview_35']}`)"
        if front_load["front_loaded"]
        else f"CHECK (`{front_load['shelf_preview_35']}` — {'; '.join(front_load['warnings'])})"
    )
    hide_likes_note = (
        "Optional `<1k`-sub A/B test: uncheck **Show how many viewers liked this video** in Studio (re-enable once likes > 50). *(Note: NO API supports this — `publicStatsViewable` does NOT hide likes.)*"
        if brand.publishing.youtube_hide_likes_early_channel
        else "Keep public like count visible."
    )

    checklist_md = f"""# Publishing Checklist — `{script.slug}` ({brand.channel_name})

## YouTube Shorts (Automated Buffer / Direct API + Studio Polish)
- **Title ({len(pm.youtube_title)} / 50 chars, 1 ALL-CAPS, 0 `#`):** `{pm.youtube_title}`
- **Mobile Shelf Front-Load (35 chars):** {front_load_badge}
- **Category ID:** `{yt_cat_id}` (`Science & Technology`)
- **Description ({len(pm.youtube_description.strip())} chars, natural prose, 0 `#`, no keyword-stuffing lists):**
  > {desc_display}
- **YouTube Video Tags ({len(yt_tags)} tags, {yt_tags_budget} / 500 YouTube chars — copy-paste in Studio when using Buffer Free):**
  > `{tags_display}`
- **Thumbnail / Cover:** {thumb_frame_line}
- **AI Disclosure Checkbox:** `{"Checked" if pm.ai_disclosure else "Unchecked (stylized 3D/2.5D CAD vector animation)"}`
- **Automated Rolling Cadence:** **`14:17` & `19:17 America/Sao_Paulo`** (`12:17 PM` & `5:17 PM EST` / `09:17 AM` & `2:17 PM PST` — Buffer `customScheduled` 6-slot rolling horizon; legacy config slot `{pm.schedule_hour}`)
- **Direct API HD Warmup (when using `direct` provider):** Upload `private` with `publishAt >= {brand.publishing.youtube_hd_warmup_minutes} min` lead time so 1080p HD + `thumbnails.set` finish before public release.
- **First-Minute Pinned Comment:**
  > {pm.pinned_comment}

## YouTube Studio Manual-Only Verification (Not Exposed by Buffer or YouTube Data API v3)
- [ ] **Related Video:** Link to `{pm.related_video_slot}`
- [ ] **Custom Shorts Thumbnail (Buffer uploads only):** Upload `cover.jpg` in Desktop Studio (or scrub to peak frame in YouTube app)
- [ ] **Video Tags (Buffer uploads only):** Paste tags above under **Show more → Tags** (Buffer GraphQL API cannot send YouTube tags)
- [ ] **Shorts Remixing:** Confirm **Allow video and audio remixing** stays ON (YouTube default during early growth)
- [ ] **Comments & Paid Promo:** Confirm **Comments = On** and **Paid promotion = Unchecked**
- [ ] **Early-Channel Like Count:** {hide_likes_note}

## TikTok (>61s Creator Rewards) & Instagram Reels
- **Caption:**
  > {pm.ig_tiktok_caption}
- **Hashtags:** `{" ".join(pm.hashtags)}`

## 48-Hour Post-Publish Iteration Loop
- **Rule:** NEVER delete or re-upload a stalled Short.
- **Check at T+48h:**
  1. **Stayed to watch (%):** Target **`>= {brand.publishing.stayed_to_watch_target_pct:.0f}%`** (if lower, strengthen Frame 0 sharpness + first 2s on next episode).
  2. **Average view duration:** Target near **`100%`** of video length.
  3. **Retention curve drop-off second:** Identify the exact beat where viewers swipe away and tighten that beat structure on the next episode.
"""
    checklist_path = episode_dir / "PUBLISH_CHECKLIST.md"
    checklist_path.write_text(checklist_md, encoding="utf-8")

    return {
        "cover": cover_path,
        "cover_jpg": cover_jpg_path,
        "cover_grid_preview": preview_path,
        "publish_meta": meta_path,
        "publish_checklist": checklist_path,
    }
