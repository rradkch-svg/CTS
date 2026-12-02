#!/usr/bin/env python3
"""Fast pre-render visual audit sheet generator for any registered CTS episode (10 beats + cover)."""

from __future__ import annotations

import sys
from pathlib import Path

from PIL import Image, ImageDraw

REPO_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO_ROOT / "src"))

from cts_factory.config import BrandConfig, EpisodeScript
from cts_factory.engine.materials import Palette
from cts_factory.engine.primitives import draw_top_hook, load_font
from cts_factory.episodes import get_scene
from cts_factory.packaging.cover import _apply_cover_scrims, _draw_cover_text_centered


def build_episode_preview(slug: str, out_path: Path) -> None:
    brand = BrandConfig.load(REPO_ROOT / "brand.json")
    palette = Palette.from_brand(brand)
    ep_dir = REPO_ROOT / "episodios" / slug
    script = EpisodeScript.load(ep_dir / "script.json")
    scene = get_scene(slug)
    scene.prepare(brand, script, None)

    w, h = brand.video_spec.width, brand.video_spec.height
    font_black = str(brand.visual_style.resolve_font_path("primary", repo_root=REPO_ROOT))
    panels: list[tuple[str, Image.Image]] = []

    # 1. Cover 1:1 preview
    cov = Image.new("RGB", (w, h), palette.bg_dark)
    scene.render_cover_hero(cov, ImageDraw.Draw(cov))
    _apply_cover_scrims(cov, palette)
    cov_draw = ImageDraw.Draw(cov)
    grid = brand.visual_style.safe_zones.cover_reels_grid
    _draw_cover_text_centered(
        cov_draw,
        lines=script.cover_headline or [script.hook_text],
        x_min=grid.x_min,
        x_max=grid.x_max,
        y_start=498,
        font_path=font_black,
        p=palette,
    )
    cov_draw.rectangle([0, 420, w - 1, 1500], outline=(46, 229, 139), width=4)
    panels.append(("COVER (1:1 SAFE)", cov))

    # 2. Sample every beat (Frame 0 for beat 0, bp=0.72 for beats 1..N-1) + Beat 1 climax check as 12th panel
    total_beats = len(script.beats)
    for idx, beat in enumerate(script.beats):
        img = Image.new("RGB", (w, h), palette.bg_dark)
        draw = ImageDraw.Draw(img)
        bp = 0.02 if idx == 0 else 0.72
        t_s = idx * 6.8 + bp * 6.8
        scene.render_frame(idx * 204 + int(bp * 180), t_s, beat.id, bp, (idx + bp) / max(1, total_beats), img, draw)
        if idx == 0:
            draw_top_hook(draw, script.hook_text, brand, palette, repo_root=REPO_ROOT)
        # Faint audit-only line marking top of captions band (y=1380) & right dead zone (x=870)
        draw.line([(0, 1380), (w, 1380)], fill=(0, 190, 220), width=3)
        draw.line([(870, 0), (870, h)], fill=(255, 80, 100), width=3)
        panels.append((f"B{idx+1:02d} • {beat.scene_key[:20]}", img))

    # 12th slot: Beat 1 late Rack Focus frame (bp=0.82) to inspect the pull destination too!
    if len(panels) < 12 and total_beats >= 1:
        img = Image.new("RGB", (w, h), palette.bg_dark)
        draw = ImageDraw.Draw(img)
        scene.render_frame(165, 5.5, script.beats[0].id, 0.82, 0.08, img, draw)
        draw.line([(0, 1380), (w, 1380)], fill=(0, 190, 220), width=3)
        draw.line([(870, 0), (870, h)], fill=(255, 80, 100), width=3)
        panels.append(("B01 LATE • RACK PULL", img))

    # Grid layout: 4 columns x 3 rows + compact mobile Shorts-shelf (180x320) audit strip at bottom
    from cts_factory.seo import check_youtube_title_front_load

    cols, rows = 4, 3
    tw, th = 324, 576
    pad = 18
    hdr = 68
    shelf_h = 418
    sheet_w = cols * tw + (cols + 1) * pad
    sheet_h = hdr + rows * th + (rows + 1) * pad + shelf_h
    sheet = Image.new("RGB", (sheet_w, sheet_h), (9, 14, 24))
    draw = ImageDraw.Draw(sheet)
    fh = load_font(str(REPO_ROOT / "assets/fonts/Montserrat-Black.ttf"), 28)
    fs = load_font(str(REPO_ROOT / "assets/fonts/Montserrat-ExtraBold.ttf"), 16)
    ft = load_font(str(REPO_ROOT / "assets/fonts/Montserrat-ExtraBold.ttf"), 14)
    draw.text((pad, 18), f"PRE-RENDER AUDIT — {slug.upper()} ({script.title})", fill=(0, 212, 255), font=fh)

    for i, (lbl, im) in enumerate(panels[: cols * rows]):
        r, c = divmod(i, cols)
        x0 = pad + c * (tw + pad)
        y0 = hdr + pad + r * (th + pad)
        sheet.paste(im.resize((tw, th), Image.Resampling.LANCZOS), (x0, y0))
        draw.rectangle([x0, y0, x0 + tw, y0 + 30], fill=(10, 18, 32))
        draw.rectangle([x0, y0, x0 + tw, y0 + th], outline=(46, 130, 190), width=2)
        draw.text((x0 + 8, y0 + 6), lbl, fill=(240, 248, 255), font=fs)

    # Bottom strip: 180x320 mobile YouTube Shorts shelf simulation (Cover vs Frame 0 vs B01 Late)
    shelf_y0 = hdr + rows * th + (rows + 1) * pad + 6
    front_load = check_youtube_title_front_load(script.title)
    fl_tag = "FRONT-LOAD OK" if front_load["front_loaded"] else "FRONT-LOAD CHECK"
    fl_col = (46, 229, 139) if front_load["front_loaded"] else (255, 196, 61)
    draw.text(
        (pad, shelf_y0),
        f"MOBILE SHORTS SHELF (180x320) — {fl_tag}: \"{front_load['shelf_preview_35']}{'...' if len(script.title) > 35 else ''}\"",
        fill=fl_col,
        font=fs,
    )

    def _hero_lap(im: Image.Image) -> float:
        try:
            import cv2
            import numpy as np

            arr = np.asarray(im.convert("L"))
            h_px, w_px = arr.shape
            hero = arr[int(h_px * 0.27) : int(h_px * 0.71), int(w_px * 0.13) : int(w_px * 0.87)]
            return float(cv2.Laplacian(hero, cv2.CV_64F).var())
        except Exception:
            return 0.0

    shelf_candidates: list[tuple[str, Image.Image]] = []
    if panels:
        shelf_candidates.append(("COVER", panels[0][1]))
    if len(panels) > 1:
        shelf_candidates.append(("FRAME 0 (t=0.0s)", panels[1][1]))
    if len(panels) > 2:
        shelf_candidates.append((panels[-1][0][:18], panels[-1][1]))

    shelf_preview_txt = front_load["shelf_preview_35"] + ("..." if len(script.title) > 35 else "")
    for idx, (slbl, sim) in enumerate(shelf_candidates):
        sx = pad + idx * (220 + pad)
        sy = shelf_y0 + 30
        thumb = sim.resize((180, 320), Image.Resampling.LANCZOS)
        sheet.paste(thumb, (sx, sy))
        draw.rectangle([sx, sy, sx + 180, sy + 320], outline=(80, 140, 200), width=2)
        lap_val = _hero_lap(sim)
        draw.rectangle([sx, sy, sx + 180, sy + 24], fill=(10, 18, 32))
        draw.text((sx + 6, sy + 4), f"{slbl[:11]} L:{lap_val:.0f}", fill=(240, 248, 255), font=ft)
        draw.text((sx, sy + 326), shelf_preview_txt[:22], fill=(230, 238, 248), font=ft)
        if len(shelf_preview_txt) > 22:
            draw.text((sx, sy + 344), shelf_preview_txt[22:44], fill=(180, 198, 220), font=ft)

    out_path.parent.mkdir(parents=True, exist_ok=True)
    sheet.save(out_path, optimize=True)
    print(f"Saved preview sheet: {out_path} ({len(panels)} panels + {len(shelf_candidates)} mobile shelf tiles)")


if __name__ == "__main__":
    if len(sys.argv) < 2:
        print("Usage: preview_episode.py <slug> [out.png]")
        sys.exit(1)
    slug_arg = sys.argv[1]
    out_arg = Path(sys.argv[2]) if len(sys.argv) > 2 else (REPO_ROOT / "docs" / "reviews" / f"preview_{slug_arg}.png")
    build_episode_preview(slug_arg, out_arg)
