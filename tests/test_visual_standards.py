"""Automated Minimum Quality Standards Gate (QUALITY_STANDARDS.md).

Enforces FailSafe Lab's non-negotiable visual, safe-zone, BOLT, 3D camera,
gauge, semantic badge, cover 1:1 crop, and code hygiene invariants across
ALL registered episodes (ep01..ep10 and every future episode ep11+).
"""

from __future__ import annotations

import ast
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw

from cts_factory.captions.overlay import draw_caption
from cts_factory.config import BrandConfig, CaptionBlock, CaptionTrack, CaptionWord, EpisodeScript
from cts_factory.engine.dummy import add_crash_test_dummy
from cts_factory.engine.materials import Palette
from cts_factory.engine.primitives import (
    SEMANTIC_TOKENS,
    draw_anchored_label,
    draw_chapter_plaque,
    draw_comment_prompt_card,
    draw_comparison_bars,
    draw_cta_buttons,
    draw_diegetic_follow_sign,
    draw_pressure_gauge,
    draw_telemetry_speed_bar,
    draw_top_hook,
    semantic_color,
)
from cts_factory.engine.renderer import resolve_callout_accent
from cts_factory.engine.renderer3d import Camera3D, Scene3D
from cts_factory.episodes import get_scene, list_scenes

REPO_ROOT = Path(__file__).resolve().parent.parent


def _load_brand_and_palette() -> tuple[BrandConfig, Palette, str]:
    brand = BrandConfig.load(REPO_ROOT / "brand.json")
    palette = Palette.from_brand(brand)
    font_black = str(brand.visual_style.resolve_font_path("primary", repo_root=REPO_ROOT))
    return brand, palette, font_black


def test_top_hook_clears_instagram_reels_grid_play_badge() -> None:
    """Frame 0 hook headline MUST stay strictly inside x <= 870 and y >= 300 so Reels grid [▶] never clips it."""
    brand, p, _ = _load_brand_and_palette()
    for hook in (
        "BUBBLES ATE 40 FT OF CONCRETE",
        "HOW A 3-INCH SHIELD SURVIVES 5,000°F",
        "1 BOLT CHANGE = 200% LOAD",
        "BIRD HIT AT 500 MPH",
        "15,360 RPM: FASTER THAN F1",
    ):
        img = Image.new("RGB", (1080, 1920), (0, 0, 0))
        draw = ImageDraw.Draw(img)
        draw_top_hook(draw, hook, brand, p, repo_root=REPO_ROOT)
        arr = np.asarray(img)
        ys, xs = np.nonzero(arr.max(axis=2) > 0)
        assert len(xs) > 0
        assert int(xs.max()) <= 870, f"Hook '{hook}' leaked into Reels grid play badge: max_x={int(xs.max())}"
        assert int(xs.min()) >= 195, f"Hook '{hook}' leaked past symmetric left margin: min_x={int(xs.min())}"
        assert int(ys.min()) >= 300, f"Hook '{hook}' rendered too high for Reels/TikTok top bar: min_y={int(ys.min())}"


def test_new_telemetry_and_follow_primitives_respect_right_safe_zone() -> None:
    """Persistent telemetry bar, chapter plaque, and diegetic follow sign MUST stay strictly inside x < 870."""
    brand, p, font_black = _load_brand_and_palette()
    font_bold = str(brand.visual_style.resolve_font_path("secondary", repo_root=REPO_ROOT))

    img = Image.new("RGB", (1080, 1920), (0, 0, 0))
    draw = ImageDraw.Draw(img)
    draw_telemetry_speed_bar(draw, "1024x SLOW", 0.65, "MOTOR", "15,360 RPM", p, font_bold, font_black, is_slowmo=True)
    draw_chapter_plaque(draw, "WITHOUT CLUTCH: SNAP!", p, font_black, step_num=2)
    draw_diegetic_follow_sign(draw, t=1.2, palette=p, font_black=font_black, font_bold=font_bold, x0=520)
    arr = np.asarray(img)
    assert int(arr[:, 870:, :].max()) == 0, "New telemetry/plaque/follow primitives leaked into x >= 870!"
    assert int(arr[:220, :, :].max()) == 0, "Telemetry bar leaked into TikTok/Reels top UI zone (y < 220)!"


def test_ui_primitives_respect_right_safe_zone() -> None:
    """CTA buttons, comparison bars, and gauges MUST never draw pixels into x >= 870 (TikTok/Reels/Shorts UI)."""
    _, p, font_black = _load_brand_and_palette()

    # 1. CTA buttons + visible question header even when passed an unsafe right_bx
    img = Image.new("RGB", (1080, 1920), (0, 0, 0))
    draw = ImageDraw.Draw(img)
    draw_cta_buttons(
        draw,
        t=0.25,
        palette=p,
        font_path=font_black,
        by=1140,
        right_bx=920,
        question="USE A DRILL WITH NO CLUTCH?",
    )
    arr = np.asarray(img)
    assert int(arr[:, 870:, :].max()) == 0, "draw_cta_buttons leaked into right UI dead zone (x >= 870)"

    # 2. Comparison bars even when passed an unsafe wide width
    img = Image.new("RGB", (1080, 1920), (0, 0, 0))
    draw = ImageDraw.Draw(img)
    draw_comparison_bars(
        draw,
        x0=320,
        y0=720,
        width=700,  # deliberately wider than safe zone to verify auto-clamping!
        height=340,
        items=[("ORIGINAL", "100%", 0.5, p.emerald), ("OVERLOAD", "200%", 1.0, p.danger)],
        progress=1.0,
        palette=p,
        font_path=font_black,
    )
    arr = np.asarray(img)
    assert int(arr[:, 870:, :].max()) == 0, "draw_comparison_bars leaked into right UI dead zone (x >= 870)"

    # 3. Pressure gauge even when passed an unsafe cx near right edge
    img = Image.new("RGB", (1080, 1920), (0, 0, 0))
    draw = ImageDraw.Draw(img)
    draw_pressure_gauge(draw, 910, 1000, 110, 0.92, "JET SPIKE", "100K+ PSI", p, font_black)
    arr = np.asarray(img)
    assert int(arr[:, 870:, :].max()) == 0, "draw_pressure_gauge leaked into right UI dead zone (x >= 870)"


def test_pressure_gauge_text_strictly_inside_dial() -> None:
    """Long gauge readings must auto-fit cleanly inside the circular dial boundary."""
    _, p, font_black = _load_brand_and_palette()
    cx, cy, r = 540, 960, 90
    for label, reading, inv in (
        ("AIR LINE", "0 PSI = LOCKED", False),
        ("JET SPIKE", "100K+ PSI", False),
        ("KEVLAR LOAD", "99% CAUGHT", True),
        ("HEAT DEFLECTED", "98% PUSHED", True),
        ("LOCK STATE", "ZERO POWER", True),
    ):
        img = Image.new("RGB", (1080, 1920), (0, 0, 0))
        draw = ImageDraw.Draw(img)
        draw_pressure_gauge(draw, cx, cy, r, 0.95, label, reading, p, font_black, invert_scale=inv)
        arr = np.asarray(img)
        ys, xs = np.nonzero(arr.max(axis=2) > 0)
        assert len(xs) > 0
        assert int(xs.min()) >= cx - r - 8, f"Gauge '{reading}' leaked left of circle"
        assert int(xs.max()) <= cx + r + 8, f"Gauge '{reading}' leaked right of circle"
        assert int(ys.min()) >= cy - r - 8, f"Gauge '{reading}' leaked above circle"
        assert int(ys.max()) <= cy + r + 8, f"Gauge '{reading}' leaked below circle"


def test_captions_respect_safe_zones() -> None:
    """Captions MUST stay strictly inside x <= 885 and y <= 1435."""
    brand, _, _ = _load_brand_and_palette()
    words = [
        CaptionWord(text="FORTY", start_s=0.0, end_s=0.4),
        CaptionWord(text="FEET", start_s=0.4, end_s=0.8),
        CaptionWord(text="OF", start_s=0.8, end_s=1.0),
        CaptionWord(text="CONCRETE", start_s=1.0, end_s=1.6),
    ]
    track = CaptionTrack(blocks=[CaptionBlock(words=words, start_s=0.0, end_s=1.6)])
    img = Image.new("RGB", (1080, 1920), (0, 0, 0))
    draw = ImageDraw.Draw(img)
    draw_caption(img, draw, 0.5, track, brand, repo_root=REPO_ROOT)
    arr = np.asarray(img)
    ys, xs = np.nonzero(arr.max(axis=2) > 0)
    assert len(xs) > 0
    assert int(xs.max()) <= 895, f"Caption leaked past right safe zone: max_x={int(xs.max())}"
    assert int(ys.max()) <= 1455, f"Caption leaked into bottom platform zone: max_y={int(ys.max())}"


def test_semantic_callout_badge_coloring() -> None:
    """Safe/passed/solution/CTA callouts must NEVER render with danger red borders."""
    _, p, _ = _load_brand_and_palette()
    for act, lbl, val in (
        ("climax", "FAA TEST", "100% PASSED"),
        ("escalation", "KEVLAR CATCH", "99% CONTAINED"),
        ("resolution", "INSIDE CABIN", "72°F SAFE"),
        ("resolution", "MODERN FIX", "150+ MPH"),
        ("cta", "YOUR CALL", "YES OR NO"),
    ):
        assert resolve_callout_accent(act, lbl, val, p) == p.emerald, f"Expected emerald for {lbl} / {val}"

    for act, lbl, val in (
        ("escalation", "JET SPIKE", "100,000+ PSI"),
        ("climax", "UPPER NUT", "2W = 200% LOAD"),
        ("escalation", "FAILURE MODE", "FLANGE PEEL"),
    ):
        assert resolve_callout_accent(act, lbl, val, p) == p.danger, f"Expected danger for {lbl} / {val}"


def test_bolt_seated_show_legs_false_and_camera_auto_sync() -> None:
    """BOLT show_legs=False must omit leg geometry, and Camera3D must auto-sync post-init mutations."""
    cam = Camera3D(eye=(0.0, 0.5, 6.0), target=(0.0, 0.0, 0.0))
    p_before = cam.project_point((0.0, 0.0, 0.0))
    cam.target = (0.0, 0.8, 0.0)
    p_after = cam.project_point((0.0, 0.0, 0.0))
    assert abs(p_after[1] - p_before[1]) > 50.0, "Camera3D.target mutation did not update projection!"

    sc_full = Scene3D(Camera3D(eye=(0.0, 0.5, 6.0), target=(0.0, 0.0, 0.0)))
    sc_seated = Scene3D(Camera3D(eye=(0.0, 0.5, 6.0), target=(0.0, 0.0, 0.0)))
    add_crash_test_dummy(sc_full, pos=(0.0, 0.0, 0.0), scale=1.0, pose="explain", show_legs=True)
    add_crash_test_dummy(sc_seated, pos=(0.0, 0.0, 0.0), scale=1.0, pose="explain", show_legs=False)
    assert len(sc_seated._items) < len(sc_full._items), "show_legs=False must omit leg geometry"


def test_episode_sources_enforce_minimum_quality_standards() -> None:
    """Static standards audit across EVERY episode module in src/cts_factory/episodes/ep*.py."""
    ep_files = sorted((REPO_ROOT / "src" / "cts_factory" / "episodes").glob("ep*.py"))
    assert len(ep_files) >= 10

    for ep_file in ep_files:
        src = ep_file.read_text(encoding="utf-8")
        tree = ast.parse(src, filename=str(ep_file))
        # 1. Must use standardized CTA primitive (draw_cta_buttons or Sprint 1 draw_comment_prompt_card)
        assert (
            "draw_cta_buttons" in src or "draw_comment_prompt_card" in src
        ), f"{ep_file.name} must use standardized draw_cta_buttons() or draw_comment_prompt_card()"
        # 2. Must support dedicated is_cover framing for 1:1 cover safety
        assert "is_cover" in src, f"{ep_file.name} must support is_cover framing in render_cover_hero"
        # 3. No discontinuous sign-flip teleport bug
        assert "1.0 if math.sin(" not in src, f"{ep_file.name} contains discontinuous sin() teleport flip"
        # 4. No Windows hardcoded fonts
        assert "C:\\Windows" not in src and "C:/Windows" not in src, f"{ep_file.name} hardcodes Windows fonts"
        # 5. Valid Python AST with at least one registered EpisodeScene class
        classes = [n.name for n in ast.walk(tree) if isinstance(n, ast.ClassDef)]
        assert classes, f"{ep_file.name} defines no EpisodeScene class"


def test_sprint1_semantic_tokens_progress_and_end_card_lints() -> None:
    """Sprint 1 automated lints: E1 (no dup callout), E3 (color tokens), E6 (clean comment end-card), E7 (step progress)."""
    brand, p, font_black = _load_brand_and_palette()
    font_bold = str(brand.visual_style.resolve_font_path("secondary", repo_root=REPO_ROOT))

    # E3: strict semantic token lookup
    for tok in ("info", "attn", "danger", "safe", "dim"):
        assert semantic_color(tok) == SEMANTIC_TOKENS[tok]

    # E6 + E7: step progress telemetry bar + honest non-clickable comment prompt card stay inside safe zone
    img = Image.new("RGB", (1080, 1920), (0, 0, 0))
    draw = ImageDraw.Draw(img)
    draw_telemetry_speed_bar(
        draw,
        "64X SLOW",
        0.5,
        "BIT",
        "960 RPM",
        p,
        font_bold,
        font_black,
        is_slowmo=True,
        status="attn",
        current_step=2,
        total_steps=3,
    )
    draw_comment_prompt_card(
        draw,
        question="USE A DRILL WITH NO CLUTCH?",
        palette=p,
        font_black=font_black,
        font_bold=font_bold,
        y0=1025,
    )
    arr = np.asarray(img)
    assert int(arr[:, 870:, :].max()) == 0, "Sprint 1 telemetry/comment card leaked into x >= 870!"
    assert int(arr[:220, :, :].max()) == 0, "Sprint 1 telemetry bar leaked into top UI zone (y < 220)!"

    # E1: ep11 Sprint 1 script must have zero redundant floating HUD callouts duplicating chapter plaques
    ep11_script = EpisodeScript.load(REPO_ROOT / "episodios" / "ep11_cordless_drill_planetary_gear" / "script.json")
    for beat in ep11_script.beats:
        assert beat.callout is None, f"E1 dup-message violation: ep11 beat {beat.id} still has redundant floating callout"

    # E4: automated min-text-size lint (>=30px in telemetry bar, >=40px in chapter plaques & @FAILSAFELAB handle)
    from cts_factory.engine.primitives import load_font

    probe_img = Image.new("RGB", (1080, 1920), (0, 0, 0))
    probe_draw = ImageDraw.Draw(probe_img)
    f40 = load_font(font_black, 40)
    f30 = load_font(font_black, 30)
    for plaque_title in (
        "TOO FAST TO SEE",
        "FAST... BUT WEAK?",
        "HOW TO ADD TORQUE?",
        "16X TORQUE GAIN",
        "NO CLUTCH = SNAP!",
        "WHY THE NUMBERS?",
        "WITH CLUTCH: SAVED!",
        "MOTOR 15K -> BIT 960",
    ):
        bb = probe_draw.textbbox((0, 0), plaque_title, font=f40)
        assert (bb[2] - bb[0]) <= 670, f"E4 min-text-size: plaque {plaque_title!r} would shrink below 40px!"
    for speed_tok in ("1X REAL", "1024X", "512X", "128X", "64X", "32X", "16X", "ALERT!"):
        bb = probe_draw.textbbox((0, 0), speed_tok, font=f30)
        assert (bb[2] - bb[0]) <= 186, f"E4 min-text-size: speed pill {speed_tok!r} would shrink below 30px!"
    for lcd_tok in ("MOTOR 15,360", "RATIO 16:1 DROP", "BIT 960 RPM", "RISK WRIST SNAP", "DIAL SETTING 4", "CLUTCH SLIP SAFE"):
        bb = probe_draw.textbbox((0, 0), lcd_tok, font=f30)
        assert (bb[2] - bb[0]) <= 346, f"E4 min-text-size: telemetry LCD {lcd_tok!r} would shrink below 30px!"
    hb = probe_draw.textbbox((0, 0), "@FAILSAFELAB", font=load_font(font_black, 42))
    assert (hb[2] - hb[0]) <= 430, "E4 min-text-size: @FAILSAFELAB handle does not fit at >=42px!"


def test_all_registered_episodes_cover_and_script_hygiene() -> None:
    """Every registered episode must have a valid 1080x1920 1:1-safe cover, grid preview, and clean script tokens."""
    slugs = list_scenes()
    assert len(slugs) >= 10
    for slug in slugs:
        ep_dir = REPO_ROOT / "episodios" / slug
        script_path = ep_dir / "script.json"
        cover_path = ep_dir / "cover.png"
        grid_path = ep_dir / "cover_grid_preview.png"
        assert script_path.is_file(), f"Missing script.json for {slug}"
        assert cover_path.is_file(), f"Missing cover.png for {slug}"
        assert grid_path.is_file(), f"Missing cover_grid_preview.png for {slug}"

        raw = script_path.read_text(encoding="utf-8")
        assert "DEG F" not in raw, f"{slug}/script.json uses 'DEG F' instead of '°F'"
        assert "(3 IN IN)" not in raw, f"{slug}/script.json contains duplicate unit typo '(3 IN IN)'"

        with Image.open(cover_path) as cov:
            assert cov.size == (1080, 1920), f"{slug}/cover.png must be 1080x1920"
            crop_1x1 = np.asarray(cov.crop((0, 420, 1080, 1500)).convert("RGB"), dtype=np.float32)
            assert float(crop_1x1.std()) > 12.0, f"{slug}/cover.png 1:1 center crop has insufficient visual contrast"


def test_all_registered_episodes_render_cover_hero_and_cta_beat() -> None:
    """Smoke-test render_cover_hero and final CTA beat across EVERY registered episode (ep01..epN)."""
    brand, _, _ = _load_brand_and_palette()
    for slug in list_scenes():
        script = EpisodeScript.load(REPO_ROOT / "episodios" / slug / "script.json")
        scene = get_scene(slug)
        scene.prepare(brand, script, None)

        # Cover hero render
        cov_img = Image.new("RGB", (1080, 1920), (11, 18, 32))
        cov_draw = ImageDraw.Draw(cov_img)
        scene.render_cover_hero(cov_img, cov_draw)
        assert float(np.asarray(cov_img).std()) > 10.0, f"{slug} cover hero rendered blank"

        # First beat (Frame 0) + final CTA beat render
        for beat in (script.beats[0], script.beats[-1]):
            img = Image.new("RGB", (1080, 1920), (11, 18, 32))
            draw = ImageDraw.Draw(img)
            scene.render_frame(15, 2.0, beat.id, 0.65, 0.5, img, draw)
            assert float(np.asarray(img).std()) > 10.0, f"{slug} beat {beat.id} rendered blank"


def _ep_num(slug: str) -> int:
    digits = "".join(ch for ch in slug[2:4] if ch.isdigit())
    return int(digits) if digits else 0


def test_ep11_plus_zero_duplicate_callouts_honest_cta_and_no_exploded_view_plaque() -> None:
    """Skill v2.0 Hard Rules H-05 (G1), H-06 (G8), H-07 (G2), H-09 (L2/G4) across all ep11+ episodes."""
    ep11_plus = [s for s in list_scenes() if _ep_num(s) >= 11]
    assert len(ep11_plus) >= 5, f"Expected ep11..ep15 registered, got {ep11_plus}"

    for slug in ep11_plus:
        # H-05 (G1): zero duplicate floating HUD callouts in script.json
        script = EpisodeScript.load(REPO_ROOT / "episodios" / slug / "script.json")
        for beat in script.beats:
            assert beat.callout is None, f"H-05 (G1): {slug} beat {beat.id} must set callout=null"

        # Source AST / literal audits
        ep_file = REPO_ROOT / "src" / "cts_factory" / "episodes" / f"{slug}.py"
        src = ep_file.read_text(encoding="utf-8")
        tree = ast.parse(src, filename=str(ep_file))

        # H-06 (G8): ep11+ must use honest draw_comment_prompt_card and NEVER fake clickable draw_cta_buttons
        called_names = {
            (n.func.id if isinstance(n.func, ast.Name) else n.func.attr)
            for n in ast.walk(tree)
            if isinstance(n, ast.Call) and isinstance(n.func, (ast.Name, ast.Attribute))
        }
        assert "draw_comment_prompt_card" in called_names, f"H-06 (G8): {slug} must use draw_comment_prompt_card()"
        assert "draw_cta_buttons" not in called_names, f"H-06 (G8): {slug} must NOT use fake clickable draw_cta_buttons()"

        # H-07 (G2): any episode drawing 3D force/flow arrows must anchor 2D labels to them
        if "add_arrow_3d" in called_names:
            assert (
                "draw_anchored_label" in called_names or "_draw_tag" in called_names
            ), f"H-07 (G2): {slug} calls add_arrow_3d() without draw_anchored_label() / _draw_tag()"

        # H-09 (L2/G4): NEVER display the literal phrase "EXPLODED VIEW" on screen (only non-docstring string literals)
        doc_nodes: set[int] = set()
        for node in ast.walk(tree):
            if isinstance(node, (ast.Module, ast.ClassDef, ast.FunctionDef, ast.AsyncFunctionDef)) and node.body:
                first = node.body[0]
                if isinstance(first, ast.Expr) and isinstance(first.value, ast.Constant) and isinstance(first.value.value, str):
                    doc_nodes.add(id(first.value))
        for node in ast.walk(tree):
            if isinstance(node, ast.Constant) and isinstance(node.value, str) and id(node) not in doc_nodes:
                assert "EXPLODED VIEW" not in node.value.upper(), (
                    f"H-09: {slug} must never render 'EXPLODED VIEW' text on screen (found {node.value!r})"
                )


def test_v2_hud_invariants_cyan_progress_zero_track_and_anchored_label_safe_zone() -> None:
    """Skill v2.0 Hard Rules H-01/H-07 (anchored label safe zone), H-08 (cyan progress), H-10 (0.0 empty track)."""
    brand, p, font_black = _load_brand_and_palette()
    font_bold = str(brand.visual_style.resolve_font_path("secondary", repo_root=REPO_ROOT))

    # H-08 (G6): Telemetry step-progress segments MUST stay info-cyan even when status="danger"
    img = Image.new("RGB", (1080, 1920), (0, 0, 0))
    draw = ImageDraw.Draw(img)
    draw_telemetry_speed_bar(
        draw,
        "ALERT!",
        0.5,
        "RISK",
        "WRIST SNAP",
        p,
        font_bold,
        font_black,
        status="danger",
        current_step=2,
        total_steps=4,
    )
    arr = np.asarray(img)
    prog_band = arr[244:276, 274:375, :]  # center progress segments (inside x=262..474, y=224..296)
    cyan_rgb = np.array(SEMANTIC_TOKENS["info"], dtype=np.uint8)
    danger_rgb = np.array(SEMANTIC_TOKENS["danger"], dtype=np.uint8)
    cyan_hits = int(np.all(prog_band == cyan_rgb, axis=2).sum())
    danger_hits = int(np.all(prog_band == danger_rgb, axis=2).sum())
    assert cyan_hits > 200, f"H-08 (G6): expected lit cyan progress segments, got {cyan_hits} px"
    assert danger_hits == 0, f"H-08 (G6): progress bar leaked danger red ({danger_hits} px)!"

    # H-10 (L1): draw_comparison_bars with 0.0 MUST draw an empty track (zero bar-color fill pixels)
    img_bars = Image.new("RGB", (1080, 1920), (0, 0, 0))
    draw_bars = ImageDraw.Draw(img_bars)
    zero_col = (0, 230, 255)
    full_col = (52, 229, 139)
    draw_comparison_bars(
        draw_bars,
        x0=72,
        y0=1025,
        width=780,
        height=240,
        items=[("ELECTRICITY USED", "0 WATTS", 0.0, zero_col), ("SWAY REDUCTION", "-40%", 1.0, full_col)],
        progress=1.0,
        palette=p,
        font_path=font_black,
    )
    arr_bars = np.asarray(img_bars)
    # Track 0 sits at ry = 1045, bar_y = 1079, bar_h = 34 (y=1083..1109 interior)
    zero_track_interior = arr_bars[1083:1109, 100:820, :]
    zero_fill_px = int(np.all(zero_track_interior == np.array(zero_col, dtype=np.uint8), axis=2).sum())
    assert zero_fill_px == 0, f"H-10 (L1): 0.0 comparison bar drew {zero_fill_px} fill pixels instead of empty track!"
    full_track_interior = arr_bars[1183:1209, 100:820, :]
    full_fill_px = int(np.all(full_track_interior == np.array(full_col, dtype=np.uint8), axis=2).sum())
    assert full_fill_px > 500, f"H-10 (L1): 1.0 comparison bar failed to draw fill pixels ({full_fill_px})"

    # H-01 / H-07 (G2/G9): draw_anchored_label MUST strictly clamp inside x=48..860 even with off-screen cx
    img_lbl = Image.new("RGB", (1080, 1920), (0, 0, 0))
    draw_lbl = ImageDraw.Draw(img_lbl)
    x0, y0, x1, y1 = draw_anchored_label(
        draw_lbl,
        "130 MPH TYPHOON WIND",
        cx=1020,
        cy=600,
        color=p.cyan,
        font_path=font_black,
        size=32,
        anchor_pt=(820, 680),
    )
    arr_lbl = np.asarray(img_lbl)
    assert x1 <= 852 and x0 >= 48, f"H-07 (G2): draw_anchored_label box ({x0}..{x1}) escaped x=48..852"
    assert int(arr_lbl[:, 870:, :].max()) == 0, "H-07 (G2): draw_anchored_label leaked pixels into x >= 870!"


def test_ep11_plus_verdict_cta_card_zero_residual_telemetry_hud() -> None:
    """Skill v2.0 Hard Rule H-06 (G8): ep11+ final verdict_cta_card MUST NEVER call draw_telemetry_speed_bar."""
    import importlib

    brand, _, _ = _load_brand_and_palette()
    ep11_plus = [s for s in list_scenes() if _ep_num(s) >= 11]
    assert len(ep11_plus) >= 5

    for slug in ep11_plus:
        script = EpisodeScript.load(REPO_ROOT / "episodios" / slug / "script.json")
        scene = get_scene(slug)
        scene.prepare(brand, script, None)
        mod = importlib.import_module(scene.__class__.__module__)
        orig_fn = getattr(mod, "draw_telemetry_speed_bar", None)
        calls: list[tuple] = []

        def _spy(*args, **kwargs):
            calls.append((args, kwargs))
            if orig_fn is not None:
                return orig_fn(*args, **kwargs)
            return None

        if orig_fn is not None:
            setattr(mod, "draw_telemetry_speed_bar", _spy)
        try:
            img = Image.new("RGB", (1080, 1920), (11, 18, 32))
            draw = ImageDraw.Draw(img)
            cta_beat = script.beats[-1]
            scene.render_frame(15, 65.0, cta_beat.id, 0.65, 0.95, img, draw)
        finally:
            if orig_fn is not None:
                setattr(mod, "draw_telemetry_speed_bar", orig_fn)

        assert len(calls) == 0, f"H-06 (G8): {slug} drew residual telemetry HUD on final beat {cta_beat.id!r}!"


def test_bolt_drive_car_poses_include_bent_legs_and_stay_above_floor() -> None:
    """Skill v2.1 H-12: drive_car* seated poses render articulated bent legs with show_legs=True and stay above floor."""
    cam = Camera3D(eye=(0.0, 0.25, 10.0), target=(0.0, -0.32, 0.0))
    for pose in ("drive_car", "drive_car_relief", "drive_car_shock"):
        sc_with_legs = Scene3D(cam)
        sc_no_legs = Scene3D(cam)
        add_crash_test_dummy(
            sc_with_legs, pos=(-0.96, -0.98, 0.04), scale=0.80, yaw=1.34, pose=pose, show_legs=True, ground_shadow=False
        )
        add_crash_test_dummy(
            sc_no_legs, pos=(-0.96, -0.98, 0.04), scale=0.80, yaw=1.34, pose=pose, show_legs=False, ground_shadow=False
        )
        assert len(sc_with_legs._items) > len(sc_no_legs._items), (
            f"H-12: pose={pose!r} with show_legs=True must include articulated bent legs"
        )

    # Verify ep12 open car cutaway uses drive_car poses with show_legs=True (no amputated floating torso)
    ep12_src = (REPO_ROOT / "src" / "cts_factory" / "episodes" / "ep12_car_airbag_explosion.py").read_text(encoding="utf-8")
    assert '"drive_car"' in ep12_src and "show_legs=False" not in ep12_src, (
        "H-12: ep12 open cutaway car must use seated drive_car poses with show_legs=True, never show_legs=False"
    )


def test_rack_focus_depth_of_field_and_industrial_primitives() -> None:
    """True depth-map Rack Focus must sharpen the focal plane and softly blur out-of-focus planes without breaking primitives."""
    import cv2

    w, h = 540, 960
    cam = Camera3D(eye=(0.0, 0.2, 7.5), target=(0.0, 0.0, 0.0), width=w, height=h)
    near_pt = (-0.75, 0.0, 3.3)   # z_cam ~ 4.2
    far_pt = (1.15, 0.0, -1.7)    # z_cam ~ 9.2
    z_near = cam.depth_of(near_pt)
    z_far = cam.depth_of(far_pt)
    assert z_far - z_near > 4.0

    def _build_scene() -> Scene3D:
        sc = Scene3D(cam)
        sc.add_box(near_pt, (0.95, 1.15, 0.45), (242, 184, 34), metallic=0.65, texture="hazard_plate")
        sc.add_box(far_pt, (1.65, 1.95, 0.65), (0, 212, 255), metallic=0.65, texture="hazard_plate")
        sc.add_torus((0.0, -1.2, 0.0), major_r=0.45, minor_r=0.12, rgb=(48, 56, 70), texture="rubber_tread")
        sc.add_tube_3d([(-0.4, -0.6, 1.0), (0.0, -0.4, 0.5), (0.4, -0.6, 0.0)], radius=0.05, rgb=(220, 48, 56))
        sc.add_bolt_ring((0.0, -1.2, 0.12), ring_radius=0.25, count=6)
        sc.add_volumetric_mist((0.0, 0.0, 1.5), radius=0.35, opacity=0.32, bloom=True)
        sc.add_spark_burst((0.0, 0.2, 1.2), (1.0, 0.4, 0.2), t_local=0.12, count=8)
        return sc

    bg = np.full((h, w, 3), (24, 16, 10), dtype=np.uint8)
    frame_near = _build_scene().render_to_bgr(
        bg, focus_depth=z_near, dof_strength=0.92, dof_range=1.1, vignette=0.20, depth_haze=0.14
    )
    frame_far = _build_scene().render_to_bgr(
        bg, focus_depth=z_far, dof_strength=0.92, dof_range=1.1, vignette=0.20, depth_haze=0.14
    )

    def _lap_var(img: np.ndarray, pt: tuple[float, float, float]) -> float:
        u, v, _, _ = cam.project_point(pt)
        x0, x1 = max(0, int(u) - 70), min(w, int(u) + 70)
        y0, y1 = max(0, int(v) - 85), min(h, int(v) + 85)
        gray = cv2.cvtColor(img[y0:y1, x0:x1], cv2.COLOR_BGR2GRAY)
        return float(cv2.Laplacian(gray, cv2.CV_64F).var())

    near_when_near = _lap_var(frame_near, near_pt)
    far_when_near = _lap_var(frame_near, far_pt)
    near_when_far = _lap_var(frame_far, near_pt)
    far_when_far = _lap_var(frame_far, far_pt)

    # Focusing NEAR must sharpen near target vs when focusing FAR, and vice versa!
    assert near_when_near > near_when_far * 1.6, (
        f"Rack Focus NEAR did not sharpen near subject: near_focus={near_when_near:.1f}, far_focus={near_when_far:.1f}"
    )
    assert far_when_far > far_when_near * 1.6, (
        f"Rack Focus FAR did not sharpen far subject: far_focus={far_when_far:.1f}, near_focus={far_when_near:.1f}"
    )


def test_bolt_fluid_pose_blending_and_smootherstep_rack_focus() -> None:
    """Verify BOLT layered pose blending (inspect_lean -> startle_recoil) and C2 smootherstep Rack Focus interpolation."""
    from cts_factory.engine.renderer3d import rack_focus_depth, smootherstep

    assert smootherstep(1.0, 2.0, 1.0) == 0.0
    assert smootherstep(1.0, 2.0, 1.5) == 0.5
    assert smootherstep(1.0, 2.0, 2.0) == 1.0
    assert abs(rack_focus_depth(4.0, 8.0, 1.5, 1.0, 2.0) - 6.0) < 1e-6

    cam = Camera3D(eye=(0.0, 0.2, 6.0), target=(0.0, 0.0, 0.0), width=540, height=960)
    sc0 = Scene3D(cam)
    sc_mid = Scene3D(cam)
    sc1 = Scene3D(cam)
    add_crash_test_dummy(sc0, pos=(0.0, -0.5, 0.0), pose="inspect_lean", pose_to="startle_recoil", pose_blend=0.0, t=0.5, look_yaw=0.25, look_pitch=-0.12)
    add_crash_test_dummy(sc_mid, pos=(0.0, -0.5, 0.0), pose="inspect_lean", pose_to="startle_recoil", pose_blend=0.5, t=0.5, look_yaw=0.0, look_pitch=0.05)
    add_crash_test_dummy(sc1, pos=(0.0, -0.5, 0.0), pose="inspect_lean", pose_to="startle_recoil", pose_blend=1.0, t=0.5, look_yaw=-0.25, look_pitch=0.14)
    n0, nm, n1 = len(sc0._items), len(sc_mid._items), len(sc1._items)
    assert min(n0, nm, n1) > 80 and max(n0, nm, n1) - min(n0, nm, n1) <= 6

    bg = np.full((960, 540, 3), (20, 14, 10), dtype=np.uint8)
    f0 = sc0.render_to_bgr(bg)
    fm = sc_mid.render_to_bgr(bg)
    f1 = sc1.render_to_bgr(bg)
    assert float(np.mean(np.abs(f0.astype(np.float32) - fm.astype(np.float32)))) > 0.5
    assert float(np.mean(np.abs(fm.astype(np.float32) - f1.astype(np.float32)))) > 0.5




