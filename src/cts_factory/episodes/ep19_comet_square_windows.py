"""Episode 19 (A): Why Square Plane Windows TORE Jets Apart — Cinema 4-Stop Rack Focus, Pressurized Comet Fuselage Cutaway, 3X Corner Stress Streamlines & 8.2 PSI Gauge."""

from __future__ import annotations

import math

import cv2
import numpy as np
from PIL import Image, ImageDraw

from cts_factory.config import AudioTimeline, BrandConfig, EpisodeScript
from cts_factory.engine.dummy import add_crash_test_dummy
from cts_factory.engine.materials import Palette, build_stage_background
from cts_factory.engine.primitives import (
    SEMANTIC_TOKENS,
    draw_anchored_label,
    draw_chapter_plaque,
    draw_comment_prompt_card,
    draw_comparison_bars,
    draw_diegetic_follow_sign,
    draw_pressure_gauge,
    draw_telemetry_speed_bar,
)
from cts_factory.engine.projection import clamp, ease_out_cubic
from cts_factory.engine.renderer3d import Camera3D, Scene3D, rot_matrix, smootherstep
from cts_factory.episodes.base import EpisodeScene, register_scene

FUSELAGE_SILVER = (204, 216, 232)
ALUMINUM_MID = (154, 170, 192)
COMET_BLUE = (34, 88, 168)
RIB_DARK = (62, 76, 98)
GLASS_TINT = (48, 122, 175)
SEAT_NAVY = (42, 64, 102)
FLOOR_DECK = (52, 62, 78)
CYAN = (0, 212, 255)
EMERALD = (46, 229, 139)
DANGER = (255, 46, 76)
AMBER = (255, 176, 32)


def _lerp(a: float, b: float, t: float) -> float:
    return a + (b - a) * t


def _add_fuselage_section_3d(
    sc: Scene3D,
    center: tuple[float, float, float],
    oval_window: bool = False,
    inflate: float = 0.0,
    crack_f: float = 0.0,
    unzip_f: float = 0.0,
    cutaway: bool = False,
    show_bolt_inside: bool = False,
    t: float = 0.0,
    yaw: float = -0.35,
    scale: float = 1.0,
) -> dict[str, tuple[float, float, float]]:
    """Polished 1950s pressurized aluminum jet fuselage cutaway with frame ribs, cheatline, window frame, stress hotspot & real cabin floor."""
    c = np.array(center, dtype=np.float32)
    R = rot_matrix(0.0, yaw, 0.0)
    s = scale
    r_hull = (1.12 + 0.06 * inflate) * s

    def _w(lx: float, ly: float, lz: float) -> tuple[float, float, float]:
        return tuple((c + R @ np.array([lx * s, ly * s, lz * s], dtype=np.float32)).tolist())

    sc.add_ground_shadow((center[0], center[1] - 1.55 * s, center[2]), 2.20 * s, 1.35 * s, opacity=0.55)

    # Aluminum fuselage barrel (translucent in cutaway mode so ribs, floor & seated BOLT are crisp!)
    sc.add_cylinder(_w(-1.55, 0.0, 0.0), _w(1.55, 0.0, 0.0), r_hull, r_hull, FUSELAGE_SILVER, segments=22, metallic=0.86, alpha=0.26 if cutaway else 0.96)
    # Classic retro airline cheatline stripes along fuselage flanks
    if not cutaway:
        sc.add_box(_w(0.0, -0.18, 1.12), (3.08 * s, 0.14 * s, 0.06 * s), COMET_BLUE, rot=(0.0, yaw, 0.0), metallic=0.55)

    # Structural riveted aluminum circular frame ribs inside hull
    for rx in (-1.25, -0.62, 0.0, 0.62, 1.25):
        sc.add_torus(_w(rx, 0.0, 0.0), r_hull * 0.96, 0.055 * s, RIB_DARK, rot=(0.0, yaw + math.pi * 0.5, 0.0), major_segments=20, minor_segments=8, metallic=0.80)

    # Real cabin floor deck + passenger seat + seated BOLT (show_legs=True with bent legs per H-12!)
    if cutaway or show_bolt_inside:
        sc.add_box(_w(0.0, -0.46, 0.0), (2.95 * s, 0.12 * s, 1.80 * s), FLOOR_DECK, rot=(0.0, yaw, 0.0), metallic=0.42)
        sc.add_box(_w(-0.42, -0.12, -0.15), (0.22 * s, 0.72 * s, 0.56 * s), SEAT_NAVY, rot=(0.0, yaw, 0.0), metallic=0.22)
        sc.add_box(_w(-0.18, -0.34, -0.15), (0.58 * s, 0.16 * s, 0.56 * s), SEAT_NAVY, rot=(0.0, yaw, 0.0), metallic=0.22)
        if show_bolt_inside:
            add_crash_test_dummy(
                sc,
                pos=_w(-0.15, -0.05, -0.10),
                scale=0.58 * s,
                yaw=yaw + 1.35,
                pose="drive_car_shock" if (crack_f > 0.3 or inflate > 0.6) else "drive_car",
                emotion="shock" if crack_f > 0.3 else "curious",
                t=t,
                show_legs=True,
                ground_shadow=False,
            )

    # Window assembly on front-facing fuselage wall (skipped when cutaway shows seated BOLT inside so BOLT stays 100% unobstructed!)
    wz = 1.15 + 0.06 * inflate
    win_c = _w(0.0, 0.22, wz)
    corner_pt = _w(0.36, 0.54, wz + 0.04)
    if cutaway and show_bolt_inside:
        pass
    elif oval_window:
        sc.add_torus(_w(0.0, 0.22, wz), 0.38 * s, 0.065 * s, EMERALD, rot=(0.0, yaw, 0.0), major_segments=22, minor_segments=8, metallic=0.78, emissive=0.35)
        sc.add_cylinder(_w(0.0, 0.22, wz - 0.04), _w(0.0, 0.22, wz + 0.02), 0.34 * s, 0.34 * s, GLASS_TINT, segments=20, metallic=0.88, alpha=0.68)
    else:
        # Sharp 90-degree SQUARE Comet window + riveted corners!
        sc.add_box(_w(0.0, 0.22, wz), (0.72 * s, 0.64 * s, 0.06 * s), GLASS_TINT, rot=(0.0, yaw, 0.0), metallic=0.88, alpha=0.72)
        frame_col = DANGER if inflate > 0.25 else ALUMINUM_MID
        sc.add_box(_w(0.0, 0.56, wz + 0.03), (0.82 * s, 0.09 * s, 0.08 * s), frame_col, rot=(0.0, yaw, 0.0), metallic=0.80, emissive=0.35 * inflate)
        sc.add_box(_w(0.0, -0.12, wz + 0.03), (0.82 * s, 0.09 * s, 0.08 * s), frame_col, rot=(0.0, yaw, 0.0), metallic=0.80, emissive=0.35 * inflate)
        sc.add_box(_w(-0.38, 0.22, wz + 0.03), (0.09 * s, 0.76 * s, 0.08 * s), frame_col, rot=(0.0, yaw, 0.0), metallic=0.80, emissive=0.35 * inflate)
        sc.add_box(_w(0.38, 0.22, wz + 0.03), (0.09 * s, 0.76 * s, 0.08 * s), frame_col, rot=(0.0, yaw, 0.0), metallic=0.80, emissive=0.35 * inflate)
        # Glowing thermal-red 3X stress hotspot right at the sharp 90° top-right corner!
        if inflate > 0.15 or crack_f > 0.05:
            sc.add_sphere(corner_pt, (0.14 + 0.06 * inflate) * s, DANGER, emissive=0.85, bloom=True)

    # Propagating jagged fatigue crack + unzipping aluminum skin roof petals!
    if crack_f > 0.02:
        pts_crack = [
            _w(0.36, 0.54, wz + 0.06),
            _w(0.36 + 0.30 * crack_f, 0.54 + 0.28 * crack_f, wz + 0.03),
            _w(0.36 + 0.58 * crack_f, 0.54 + 0.48 * crack_f, wz - 0.10 * crack_f),
            _w(0.36 + 0.92 * crack_f, 0.54 + 0.62 * crack_f, wz - 0.30 * crack_f),
        ]
        sc.add_tube_3d(pts_crack, radius=0.042 * s, rgb=DANGER, segments=8, emissive=0.92, bloom=True)

    if unzip_f > 0.04:
        # Peeling torn aluminum skin flaps + violent decompression cloud mist shooting out roof!
        for sgn in (-1.0, 1.0):
            sc.add_box(
                _w(0.35, 1.15 + 0.35 * unzip_f, sgn * (0.28 + 0.45 * unzip_f)),
                (1.45 * s, 0.08 * s, 0.72 * s),
                FUSELAGE_SILVER,
                rot=(sgn * 0.85 * unzip_f, yaw, 0.18),
                metallic=0.86,
                texture="brushed_steel",
            )
        for pi in range(8):
            pa = ((t * 2.5 + pi * 0.13) % 1.0)
            sc.add_volumetric_mist(
                _w(0.25 + math.sin(pi * 1.9) * 0.45 * pa, 1.10 + pa * 1.45 * unzip_f, math.cos(pi * 2.3) * 0.38 * pa),
                radius=(0.16 + pa * 0.38) * s,
                rgb=(198, 240, 255),
                opacity=0.44 * unzip_f * (1.0 - pa * 0.80),
                bloom=(pa < 0.35),
            )

    return {"window": win_c, "corner": corner_pt, "roof": _w(0.35, 1.15, 0.0)}


def _add_stress_plate_3d(
    sc: Scene3D,
    center: tuple[float, float, float],
    oval: bool = False,
    crack_f: float = 0.0,
    t: float = 0.0,
    scale: float = 1.0,
) -> dict[str, tuple[float, float, float]]:
    """Macro aluminum skin plate visualizing 3D glowing stress streamlines around a sharp 90° square vs smooth oval window."""
    cx, cy, cz = center
    s = scale
    # Solid brushed aluminum plate surround (4 slabs around central window hole so hole is truly open!)
    sc.add_box((cx, cy + 1.05 * s, cz), (2.95 * s, 0.85 * s, 0.16 * s), FUSELAGE_SILVER, metallic=0.82, texture="brushed_steel")
    sc.add_box((cx, cy - 1.05 * s, cz), (2.95 * s, 0.85 * s, 0.16 * s), FUSELAGE_SILVER, metallic=0.82, texture="brushed_steel")
    sc.add_box((cx - 1.08 * s, cy, cz), (0.80 * s, 1.28 * s, 0.16 * s), FUSELAGE_SILVER, metallic=0.82, texture="brushed_steel")
    sc.add_box((cx + 1.08 * s, cy, cz), (0.80 * s, 1.28 * s, 0.16 * s), FUSELAGE_SILVER, metallic=0.82, texture="brushed_steel")

    corner_pt = (cx + 0.68 * s, cy + 0.62 * s, cz + 0.14 * s)
    if oval:
        sc.add_torus((cx, cy, cz + 0.06 * s), 0.68 * s, 0.095 * s, EMERALD, major_segments=24, minor_segments=8, metallic=0.82, emissive=0.35)
        # Smooth evenly spaced emerald/cyan stress streamlines gliding cleanly around rounded oval!
        for k, y_off in enumerate((-0.92, -0.46, 0.46, 0.92)):
            sgn = 1.0 if y_off > 0 else -1.0
            pts = [
                (cx - 1.42 * s, cy + y_off * s, cz + 0.14 * s),
                (cx - 0.72 * s, cy + (y_off + sgn * 0.22) * s, cz + 0.14 * s),
                (cx, cy + (y_off + sgn * 0.42) * s, cz + 0.14 * s),
                (cx + 0.72 * s, cy + (y_off + sgn * 0.22) * s, cz + 0.14 * s),
                (cx + 1.42 * s, cy + y_off * s, cz + 0.14 * s),
            ]
            sc.add_tube_3d(pts, radius=0.042 * s, rgb=EMERALD if abs(y_off) < 0.6 else CYAN, segments=8, emissive=0.65, bloom=True)
        sc.add_arrow_3d((cx - 0.95 * s, cy + 0.98 * s, cz + 0.22 * s), (cx + 0.95 * s, cy + 0.98 * s, cz + 0.22 * s), EMERALD, shaft_r=0.05, head_r=0.13)
    else:
        # Sharp 90-degree square cutout frame + 4 corner rivets!
        for sx in (-0.68, 0.68):
            for sy in (-0.62, 0.62):
                sc.add_cylinder((cx + sx * s, cy + sy * s, cz + 0.04 * s), (cx + sx * s, cy + sy * s, cz + 0.15 * s), 0.075 * s, 0.070 * s, ALUMINUM_MID, segments=10, metallic=0.88)
        # Stress streamlines violently pinching & crowding into the sharp 90° corners -> burning RED!
        for y_off in (-0.95, -0.52, -0.20, 0.20, 0.52, 0.95):
            sgn = 1.0 if y_off > 0 else -1.0
            pinch = 0.68 if abs(y_off) < 0.65 else 0.98
            col = DANGER if abs(y_off) < 0.65 else AMBER
            pts = [
                (cx - 1.42 * s, cy + y_off * s, cz + 0.14 * s),
                (cx - 0.74 * s, cy + sgn * pinch * s, cz + 0.14 * s),
                (cx, cy + sgn * (pinch + 0.14) * s, cz + 0.14 * s),
                (cx + 0.74 * s, cy + sgn * pinch * s, cz + 0.14 * s),
                (cx + 1.42 * s, cy + y_off * s, cz + 0.14 * s),
            ]
            sc.add_tube_3d(pts, radius=0.044 * s, rgb=col, segments=8, emissive=0.78, bloom=True)
        # Burning red thermal hotspot sphere at top-right 90° corner
        pulse = 0.18 + 0.05 * math.sin(t * 7.5)
        sc.add_sphere(corner_pt, pulse * s, DANGER, emissive=0.92, bloom=True)
        sc.add_arrow_3d((cx + 0.15 * s, cy + 1.15 * s, cz + 0.24 * s), (cx + 0.62 * s, cy + 0.74 * s, cz + 0.24 * s), DANGER, shaft_r=0.055, head_r=0.14)

        if crack_f > 0.02:
            sc.add_tube_3d(
                [
                    corner_pt,
                    (corner_pt[0] + 0.28 * crack_f * s, corner_pt[1] + 0.24 * crack_f * s, cz + 0.18 * s),
                    (corner_pt[0] + 0.52 * crack_f * s, corner_pt[1] + 0.42 * crack_f * s, cz + 0.18 * s),
                    (corner_pt[0] + 0.74 * crack_f * s, corner_pt[1] + 0.68 * crack_f * s, cz + 0.18 * s),
                ],
                radius=0.046 * s,
                rgb=DANGER,
                segments=8,
                emissive=0.95,
                bloom=True,
            )
    return {"corner": corner_pt, "center": (cx, cy, cz)}


@register_scene("ep19_comet_square_windows")
class CometSquareWindowsScene(EpisodeScene):
    """10-beat Cinema 3D Comet Square Plane Windows episode with 4-stop Rack Focus, fluid BOLT v3 & 8.2 PSI cabin gauge."""

    slug = "ep19_comet_square_windows"
    episode_id = "ep19"

    def __init__(self) -> None:
        self.brand: BrandConfig | None = None
        self.script: EpisodeScript | None = None
        self.palette: Palette | None = None
        self.bg_studio_bgr: np.ndarray | None = None
        self.bg_alert_bgr: np.ndarray | None = None
        self.bg_safe_bgr: np.ndarray | None = None
        self.font_black: str = ""
        self.font_bold: str = ""
        self.beat_map: dict[str, tuple[str, str]] = {}
        self.beat_index: dict[str, int] = {}

    def prepare(self, brand: BrandConfig, script: EpisodeScript, timeline: AudioTimeline | None = None) -> None:
        self.brand = brand
        self.script = script
        self.palette = Palette.from_brand(brand)
        w, h = brand.video_spec.width, brand.video_spec.height
        self.bg_studio_bgr = cv2.cvtColor(np.array(build_stage_background(w, h, self.palette, spot_color=self.palette.cyan)), cv2.COLOR_RGB2BGR)
        self.bg_alert_bgr = cv2.cvtColor(np.array(build_stage_background(w, h, self.palette, spot_color=self.palette.danger)), cv2.COLOR_RGB2BGR)
        self.bg_safe_bgr = cv2.cvtColor(np.array(build_stage_background(w, h, self.palette, spot_color=self.palette.emerald)), cv2.COLOR_RGB2BGR)
        self.font_black = str(brand.visual_style.resolve_font_path("primary"))
        self.font_bold = str(brand.visual_style.resolve_font_path("secondary"))
        self.beat_map = {b.id: (b.camera_preset, b.scene_key) for b in script.beats}
        self.beat_index = {b.id: idx for idx, b in enumerate(script.beats)}

    def render_cover_hero(self, img: Image.Image, draw: ImageDraw.ImageDraw, is_cover: bool = True) -> None:
        assert self.palette is not None and self.bg_alert_bgr is not None
        cam = Camera3D(eye=(-0.20, 0.35, 7.65 if is_cover else 6.45), target=(0.05, 0.0, 0.0), fov_deg=41.0, cy_offset=20.0)
        sc = Scene3D(cam)
        sc.add_floor_grid(y_level=-1.75, span=10.0, step=1.0, rgb=(42, 74, 128), t=2.0, particles=True)
        _add_fuselage_section_3d(sc, (0.12, -0.05, 0.0), oval_window=False, inflate=0.85, crack_f=0.95, unzip_f=0.55, cutaway=False, t=1.6, yaw=-0.42, scale=0.96)
        sc.add_spark_burst((0.55, 0.52, 1.02), (0.35, 0.85, 0.65), t_local=0.14, count=20, spread=0.78, speed=2.6, seed=19)
        bgr = sc.render_to_bgr(self.bg_alert_bgr, focus_depth=cam.depth_of((0.35, 0.35, 0.85)), dof_strength=0.45, dof_range=1.9, vignette=0.22, depth_haze=0.12)
        img.paste(Image.fromarray(cv2.cvtColor(bgr, cv2.COLOR_BGR2RGB)))

    def render_frame(
        self,
        frame_idx: int,
        t: float,
        beat_id: str,
        beat_progress: float,
        rms: float,
        img: Image.Image,
        draw: ImageDraw.ImageDraw,
    ) -> None:
        assert self.palette is not None and self.bg_studio_bgr is not None
        assert self.bg_alert_bgr is not None and self.bg_safe_bgr is not None
        p = self.palette
        _, scene_key = self.beat_map.get(beat_id, ("ISO_WIDE", "square_window_rip_hero"))
        b_idx = self.beat_index.get(beat_id, 0)
        overall_progress = (b_idx + beat_progress) / max(1.0, float(len(self.beat_index)))

        telemetry_cfg: dict[str, tuple[str, str, str, bool, str, str, int, str | None]] = {
            "square_window_rip_hero": ("1954", "STRESS", "3X CORNER", False, "danger", "danger", 0, None),
            "cabin_balloon_pressurization": ("35,000 FT", "CABIN", "8.2 PSI", False, "info", "info", 1, "BALLOON IN THE SKY"),
            "fuselage_layers_exploded_3plane": ("CUTAWAY", "SKIN", "0.036 IN", False, "info", "info", 2, "WHAT'S INSIDE?"),
            "hoop_stress_8psi_inflation": ("PRESSURE", "LOAD", "8.2 PSI", False, "attn", "info", 2, "8.2 PSI HOOP STRESS"),
            "square_corner_3x_stress_flow": ("90 DEG", "PEAK", "3X STRESS", True, "danger", "danger", 3, "SHARP CORNER = 3X LOAD"),
            "fatigue_cycle_micro_crack": ("FATIGUE", "FLIGHTS", "1,200", True, "danger", "danger", 3, "MICRO-CRACK GROWS"),
            "fuselage_unzip_decompression": ("0.1X SLOW", "HULL", "UNZIPPED!", True, "danger", "danger", 4, "CRITICAL CRACK UNZIPS!"),
            "oval_window_smooth_streamlines": ("MODERN", "OVAL", "-67% LOAD", False, "safe", "safe", 4, "OVAL SMOOTHS STRESS FLOW"),
            "corner_stress_comparison_bars": ("VERDICT", "STRESS", "-67% PEAK", False, "safe", "safe", 4, "GEOMETRY SAVED AVIATION"),
            "verdict_cta_card": ("VERDICT", "STRESS", "-67% PEAK", False, "safe", "safe", 4, None),
        }
        spd_lbl, m_lbl, m_val, is_slow, hud_status, plaque_status, step_num, plaque_txt = telemetry_cfg.get(
            scene_key, ("1954", "STRESS", "3X CORNER", False, "info", "info", 0, None)
        )

        bg = self.bg_studio_bgr
        if scene_key in ("square_window_rip_hero", "square_corner_3x_stress_flow", "fatigue_cycle_micro_crack", "fuselage_unzip_decompression"):
            bg = self.bg_alert_bgr
        elif scene_key in ("oval_window_smooth_streamlines", "corner_stress_comparison_bars", "verdict_cta_card"):
            bg = self.bg_safe_bgr

        focus_depth: float | None = None
        dof_strength = 0.0
        dof_range = 1.24
        dof_bokeh_boost = 0.42
        vignette = 0.22
        depth_haze = 0.14

        cam = Camera3D(eye=(0.0, 0.35, 7.2), target=(0.0, -0.10, 0.0), fov_deg=41.0, cy_offset=42.0)
        sc = Scene3D(cam)
        labels_to_draw: list[tuple[str, int, int, tuple[int, int, int], tuple[int, int] | None]] = []
        gauge_spec: tuple[int, int, int, float, str, str, bool] | None = None

        # BEAT 1: HERO — Fluid BOLT + Foreground Oval vs Square Frame -> Dolly-Rack -> Ripping 1954 Jet Fuselage!
        if scene_key == "square_window_rip_hero":
            bp = beat_progress
            crack_f = smootherstep(0.36, 0.78, bp)
            unzip_f = smootherstep(0.62, 0.90, bp)
            pull_f = smootherstep(0.34, 0.68, bp)
            cam = Camera3D(
                eye=(_lerp(-0.96, 0.38, pull_f), _lerp(0.28, 0.46, pull_f), _lerp(6.80, 5.75, pull_f)),
                target=(_lerp(-0.32, 0.45, pull_f), -0.10, _lerp(1.55, -1.25, pull_f)),
                fov_deg=41.0,
                cy_offset=42.0,
            )
            sc = Scene3D(cam)
            sc.add_floor_grid(y_level=-1.68, span=10.0, step=1.0, rgb=(42, 74, 128), t=t, particles=True)

            # Foreground-center-right: Standalone sharp square aluminum window frame with glowing corner (clear of BOLT on left!)
            fg_win = (0.16, -0.35, 2.05)
            sc.add_box((fg_win[0], fg_win[1] + 0.36, fg_win[2]), (0.78, 0.08, 0.09), DANGER, metallic=0.82, emissive=0.45)
            sc.add_box((fg_win[0], fg_win[1] - 0.36, fg_win[2]), (0.78, 0.08, 0.09), ALUMINUM_MID, metallic=0.82)
            sc.add_box((fg_win[0] - 0.36, fg_win[1], fg_win[2]), (0.08, 0.78, 0.09), ALUMINUM_MID, metallic=0.82)
            sc.add_box((fg_win[0] + 0.36, fg_win[1], fg_win[2]), (0.08, 0.78, 0.09), DANGER, metallic=0.82, emissive=0.45)
            sc.add_box(fg_win, (0.64, 0.64, 0.04), GLASS_TINT, alpha=0.60, metallic=0.88)
            sc.add_sphere((fg_win[0] + 0.36, fg_win[1] + 0.36, fg_win[2] + 0.04), 0.13, DANGER, emissive=0.90, bloom=True)

            # Background-right: Full silver 1954 Comet fuselage cracking and unzipping!
            fus_pts = _add_fuselage_section_3d(sc, (0.58, -0.05, -1.55), oval_window=False, inflate=0.80, crack_f=crack_f, unzip_f=unzip_f, t=t, yaw=-0.42, scale=0.96)
            if bp >= 0.60:
                sc.add_spark_burst(fus_pts["corner"], (0.45, 0.75, 0.70), t_local=(bp - 0.60) * 5.0, count=20, spread=0.85, speed=2.8, seed=19)

            rec_b = clamp((bp - 0.44) / 0.22, 0.0, 1.0) if bp >= 0.44 else 0.0
            add_crash_test_dummy(sc, pos=(-1.24, -0.88, 1.88), scale=0.66, yaw=0.66 - 0.14 * rec_b, pose="inspect_lean", pose_to="startle_recoil", pose_blend=rec_b, emotion="curious" if bp < 0.48 else "shock", t=t, show_legs=True, look_yaw=_lerp(0.28, 0.48, pull_f))

            focus_depth = _lerp(cam.depth_of(fg_win), cam.depth_of(fus_pts["corner"]), pull_f)
            dof_strength = 0.96
            dof_range = 1.18

            if pull_f < 0.30 and bp > 0.12:
                u, v, _, _ = cam.project_point((fg_win[0] + 0.36, fg_win[1] + 0.36, fg_win[2]))
                labels_to_draw.append(("90° SHARP CORNER", int(u) + 90, int(v) - 185, DANGER, (int(u), int(v))))
            elif pull_f > 0.72:
                u, v, _, _ = cam.project_point(fus_pts["corner"])
                labels_to_draw.append(("SKIN RIPS OPEN!", int(u) - 120, int(v) - 190, DANGER, (int(u), int(v))))

        # BEAT 2: PRESSURIZED CABIN BALLOON (Open Cutaway + Seated BOLT with show_legs=True!)
        elif scene_key == "cabin_balloon_pressurization":
            inf = 0.5 + 0.5 * math.sin(beat_progress * math.pi * 2.0)
            cam = Camera3D(eye=(0.35 * math.sin(t * 0.7), 0.38, 6.55), target=(0.0, -0.05, 0.0), fov_deg=41.0, cy_offset=42.0)
            sc = Scene3D(cam)
            sc.add_floor_grid(y_level=-1.75, span=10.0, step=1.0, rgb=(34, 72, 126), t=t, particles=True)
            _add_fuselage_section_3d(sc, (0.0, -0.05, 0.0), oval_window=False, inflate=inf, cutaway=True, show_bolt_inside=True, t=t, yaw=-0.18, scale=1.06)
            # Outward radial cabin pressure arrows pushing aluminum skin like a balloon!
            for ang in (0.4, 1.35, 2.25, 4.1, 5.2):
                p0 = (math.cos(ang) * 0.65, math.sin(ang) * 0.65, 0.30)
                p1 = (math.cos(ang) * 1.48, math.sin(ang) * 1.48, 0.30)
                sc.add_arrow_3d(p0, p1, CYAN, shaft_r=0.050, head_r=0.13)
            focus_depth = cam.depth_of((0.0, 0.0, 0.0))
            dof_strength = 0.68
            dof_range = 1.50
            u, v, _, _ = cam.project_point((0.30, 1.45, 0.30))
            labels_to_draw.append(("CABIN INFLATES AT 35,000 FT", 455, 520, CYAN, (int(u), int(v))))

        # BEAT 3: 3-PLANE EXPLODED FUSELAGE LAYERS (Wrap-Around Camera-Follows-Focus Orbit!)
        elif scene_key == "fuselage_layers_exploded_3plane":
            bp = beat_progress
            ex = ease_out_cubic(clamp(bp / 0.22, 0.0, 1.0))
            ax_yaw = 0.46
            R_ax = rot_matrix(0.0, ax_yaw, 0.0)

            def _ax(z_off: float, lx: float = 0.0, ly: float = 0.0, lz: float = 0.0) -> tuple[float, float, float]:
                return tuple((R_ax @ np.array([lx, ly, z_off + lz], dtype=np.float32)).tolist())

            front_z, mid_z, rear_z = 1.85 * ex, 0.0, -1.85 * ex
            front_pt, mid_pt, rear_pt = _ax(front_z), _ax(mid_z), _ax(rear_z)

            p1 = smootherstep(0.24, 0.48, bp)
            p2 = smootherstep(0.60, 0.84, bp)
            orbit = _lerp(_lerp(0.14, -0.56, p1), -1.68, p2)
            cam_r = _lerp(_lerp(7.55, 8.20, p1), 7.55, p2)
            cam_y = _lerp(_lerp(0.95, 1.24, p1), 1.56, p2)
            tgt_x = _lerp(_lerp(front_pt[0] * 0.55, mid_pt[0], p1), rear_pt[0] * 0.78, p2)
            tgt_y = _lerp(_lerp(-0.04, 0.0, p1), 0.16, p2)
            tgt_z = _lerp(_lerp(front_pt[2] * 0.55, 0.0, p1), rear_pt[2] * 0.78, p2)

            cam = Camera3D(eye=(tgt_x + math.sin(orbit) * cam_r, cam_y, tgt_z + math.cos(orbit) * cam_r), target=(tgt_x, tgt_y, tgt_z), fov_deg=41.0, cy_offset=65.0)
            sc = Scene3D(cam)
            sc.add_floor_grid(y_level=-1.95, span=10.0, step=1.0, rgb=(34, 72, 126), t=t, particles=True)
            sc.add_line_3d(front_pt, rear_pt, (56, 148, 205), width=2, bloom=False)

            # Rear Station: Square Window Frame + Glass Pane + Corner Rivets
            sc.add_ground_shadow((rear_pt[0], -1.94, rear_pt[2]), 0.90, 0.90, opacity=0.45)
            sc.add_box(_ax(rear_z, 0, 0.55, 0), (1.18, 0.12, 0.12), DANGER, rot=(0.0, ax_yaw, 0.0), metallic=0.82, emissive=0.35)
            sc.add_box(_ax(rear_z, 0, -0.55, 0), (1.18, 0.12, 0.12), DANGER, rot=(0.0, ax_yaw, 0.0), metallic=0.82, emissive=0.35)
            sc.add_box(_ax(rear_z, -0.55, 0, 0), (0.12, 1.18, 0.12), DANGER, rot=(0.0, ax_yaw, 0.0), metallic=0.82, emissive=0.35)
            sc.add_box(_ax(rear_z, 0.55, 0, 0), (0.12, 1.18, 0.12), DANGER, rot=(0.0, ax_yaw, 0.0), metallic=0.82, emissive=0.35)
            sc.add_box(_ax(rear_z, 0, 0, 0), (0.98, 0.98, 0.06), GLASS_TINT, rot=(0.0, ax_yaw, 0.0), alpha=0.65, metallic=0.88)

            # Middle Station: Riveted Aluminum Frame Ribs & Stringers Grid
            sc.add_ground_shadow((mid_pt[0], -1.94, mid_pt[2]), 1.05, 1.05, opacity=0.52)
            for rx in (-0.65, 0.0, 0.65):
                sc.add_box(_ax(mid_z, rx, 0, 0), (0.12, 1.75, 0.22), RIB_DARK, rot=(0.0, ax_yaw, 0.0), metallic=0.82)
            for ry in (-0.65, 0.65):
                sc.add_box(_ax(mid_z, 0, ry, 0), (1.55, 0.12, 0.22), ALUMINUM_MID, rot=(0.0, ax_yaw, 0.0), metallic=0.84)

            # Front Station: Thin 0.036-inch Brushed Outer Aluminum Skin Sheet with Square Cutout
            sc.add_ground_shadow((front_pt[0], -1.94, front_pt[2]), 0.95, 0.95, opacity=0.45)
            sc.add_box(_ax(front_z, 0, 0.68, 0), (1.65, 0.44, 0.08), FUSELAGE_SILVER, rot=(0.0, ax_yaw, 0.0), metallic=0.88, texture="brushed_steel")
            sc.add_box(_ax(front_z, 0, -0.68, 0), (1.65, 0.44, 0.08), FUSELAGE_SILVER, rot=(0.0, ax_yaw, 0.0), metallic=0.88, texture="brushed_steel")
            sc.add_box(_ax(front_z, -0.65, 0, 0), (0.36, 0.92, 0.08), FUSELAGE_SILVER, rot=(0.0, ax_yaw, 0.0), metallic=0.88, texture="brushed_steel")
            sc.add_box(_ax(front_z, 0.65, 0, 0), (0.36, 0.92, 0.08), FUSELAGE_SILVER, rot=(0.0, ax_yaw, 0.0), metallic=0.88, texture="brushed_steel")

            focus_depth = _lerp(_lerp(cam.depth_of(front_pt), cam.depth_of(mid_pt), p1), cam.depth_of(rear_pt), p2)
            dof_strength = 0.96
            dof_range = 1.12
            vignette = 0.24

            if p1 < 0.30:
                u, v, _, _ = cam.project_point((front_pt[0] + 0.30, front_pt[1] + 0.68, front_pt[2]))
                labels_to_draw.append(("OUTER ALUMINUM SKIN", int(u) - 90, int(v) - 185, FUSELAGE_SILVER, (int(u), int(v))))
            elif p1 > 0.70 and p2 < 0.30:
                u, v, _, _ = cam.project_point((mid_pt[0], mid_pt[1] + 0.75, mid_pt[2]))
                labels_to_draw.append(("RIVETED FRAME RIBS", int(u) - 100, int(v) - 205, CYAN, (int(u), int(v))))
            elif p2 > 0.70:
                u, v, _, _ = cam.project_point(_ax(rear_z, 0, 0.65, 0))
                labels_to_draw.append(("90° SQUARE CUTOUT", int(u) - 60, int(v) - 165, DANGER, (int(u), int(v))))

        # BEAT 4: 8.2 PSI HOOP STRESS STRETCHING THE SKIN + BIG r=130 PSI GAUGE!
        elif scene_key == "hoop_stress_8psi_inflation":
            inf_f = smootherstep(0.12, 0.75, beat_progress)
            psi_val = _lerp(0.0, 8.2, inf_f)
            m_val = f"{psi_val:.1f} PSI"
            cam = Camera3D(eye=(0.0, 0.35, 6.85), target=(0.0, -0.72, 0.0), fov_deg=41.0, cy_offset=10.0)
            sc = Scene3D(cam)
            sc.add_floor_grid(y_level=-1.75, span=10.0, step=1.0, rgb=(34, 72, 126), t=t, particles=True)
            _add_fuselage_section_3d(sc, (0.0, 0.15, 0.0), oval_window=False, inflate=inf_f, cutaway=False, t=t, yaw=-0.26, scale=1.02)
            # Glowing tension hoop rings around expanding barrel
            for rx in (-0.85, 0.85):
                sc.add_torus((rx, 0.15, 0.0), 1.24 + 0.08 * inf_f, 0.042, AMBER if inf_f > 0.5 else CYAN, rot=(0.0, math.pi * 0.5 - 0.26, 0.0), major_segments=22, minor_segments=8, emissive=0.65, bloom=True)
            sc.add_arrow_3d((0.0, 1.38, 0.45), (0.0, 1.92, 0.45), AMBER, shaft_r=0.055, head_r=0.14)
            focus_depth = cam.depth_of((0.0, 0.15, 0.85))
            dof_strength = 0.72
            dof_range = 1.45
            u, v, _, _ = cam.project_point((0.0, 1.65, 0.45))
            labels_to_draw.append(("SKIN STRETCHES EVERY FLIGHT", 455, 520, AMBER, (int(u), int(v))))
            gauge_spec = (205, 1215, 130, psi_val / 10.0, "CABIN DIFF", f"{psi_val:.1f} PSI", False)

        # BEAT 5: 3X STRESS BOTTLENECK AT 90° SQUARE CORNER (Camera Tracks Into Corner!)
        elif scene_key == "square_corner_3x_stress_flow":
            zoom_f = smootherstep(0.18, 0.82, beat_progress)
            cam = Camera3D(eye=(_lerp(-0.40, 0.55, zoom_f), _lerp(0.18, 0.45, zoom_f), _lerp(5.85, 4.75, zoom_f)), target=(_lerp(0.0, 0.48, zoom_f), _lerp(0.0, 0.42, zoom_f), 0.0), fov_deg=41.0, cy_offset=42.0)
            sc = Scene3D(cam)
            sc.add_floor_grid(y_level=-2.05, span=10.0, step=1.0, rgb=(42, 74, 128), t=t, particles=True)
            pts = _add_stress_plate_3d(sc, (0.0, 0.0, 0.0), oval=False, crack_f=0.0, t=t, scale=1.06)
            focus_depth = cam.depth_of(pts["corner"])
            dof_strength = 0.88
            dof_range = 1.22
            u, v, _, _ = cam.project_point(pts["corner"])
            labels_to_draw.append(("3X STRESS AT 90° CORNER!", 465, 520, DANGER, (int(u), int(v))))

        # BEAT 6: FATIGUE CYCLES 0 -> 1,200 FLIGHTS + GROWING MICRO-CRACK + BIG GAUGE!
        elif scene_key == "fatigue_cycle_micro_crack":
            bp = beat_progress
            cyc_num = int(round(_lerp(100.0, 1200.0, bp)))
            m_val = f"{cyc_num:,}"
            pulse = 0.05 * math.sin(bp * 26.0)
            cam = Camera3D(eye=(0.45, 0.45, 5.75 - 0.30 * bp), target=(0.42, -0.58, 0.0), fov_deg=41.0, cy_offset=10.0)
            sc = Scene3D(cam)
            sc.add_floor_grid(y_level=-2.05, span=10.0, step=1.0, rgb=(42, 74, 128), t=t, particles=True)
            pts = _add_stress_plate_3d(sc, (0.0, 0.58 + pulse, 0.0), oval=False, crack_f=smootherstep(0.10, 0.90, bp), t=t, scale=0.96)
            focus_depth = cam.depth_of(pts["corner"])
            dof_strength = 0.86
            dof_range = 1.22
            u, v, _, _ = cam.project_point(pts["corner"])
            labels_to_draw.append(("CRACK CHEWS FROM RIVET!", 465, 520, DANGER, (int(u), int(v))))
            gauge_spec = (205, 1215, 130, cyc_num / 1200.0, "FLIGHTS", f"{cyc_num:,}", False)

        # BEAT 7: CLIMAX — CRITICAL CRACK UNZIPS ALUMINUM ROOF!
        elif scene_key == "fuselage_unzip_decompression":
            bp = beat_progress
            unzip_f = smootherstep(0.18, 0.78, bp)
            shk = (1.0 - clamp((bp - 0.18) / 0.25, 0.0, 1.0)) * 0.090 if bp >= 0.18 else 0.0
            cam = Camera3D(
                eye=(-0.35 + 0.65 * unzip_f + math.sin(t * 78.0) * shk, 0.62 + math.cos(t * 92.0) * shk, _lerp(6.25, 5.45, unzip_f)),
                target=(0.25, 0.25, 0.0),
                fov_deg=41.0,
                cy_offset=42.0,
            )
            sc = Scene3D(cam)
            sc.add_floor_grid(y_level=-1.82, span=10.0, step=1.0, rgb=(42, 74, 128), t=t, particles=True)
            pts = _add_fuselage_section_3d(sc, (0.0, -0.15, 0.0), oval_window=False, inflate=1.0, crack_f=1.0, unzip_f=unzip_f, t=t, yaw=-0.38, scale=1.06)
            if bp >= 0.20:
                sc.add_spark_burst(pts["roof"], (0.15, 1.0, 0.35), t_local=(bp - 0.20) * 5.0, count=26, spread=0.95, speed=3.4, seed=99)
            focus_depth = cam.depth_of(pts["roof"])
            dof_strength = 0.90
            dof_range = 1.24
            u, v, _, _ = cam.project_point(pts["roof"])
            labels_to_draw.append(("ROOF UNZIPS IN MILLISECONDS!", 455, 520, DANGER, (int(u), int(v))))

        # BEAT 8: OVAL WINDOW FIX — Smooth Streamlines Cut Peak Load by 67%!
        elif scene_key == "oval_window_smooth_streamlines":
            orbit_a = _lerp(-0.34, 0.32, smootherstep(0.0, 1.0, beat_progress))
            cam = Camera3D(eye=(math.sin(orbit_a) * 5.65, 0.28, math.cos(orbit_a) * 5.65), target=(0.0, 0.0, 0.0), fov_deg=41.0, cy_offset=42.0)
            sc = Scene3D(cam)
            sc.add_floor_grid(y_level=-2.05, span=10.0, step=1.0, rgb=(34, 72, 126), t=t, particles=True)
            pts = _add_stress_plate_3d(sc, (0.0, 0.0, 0.0), oval=True, crack_f=0.0, t=t, scale=1.06)
            focus_depth = cam.depth_of(pts["center"])
            dof_strength = 0.78
            dof_range = 1.38
            u, v, _, _ = cam.project_point((0.0, 0.92, 0.14))
            labels_to_draw.append(("ROUNDED OVAL: -67% STRESS", 455, 520, EMERALD, (int(u), int(v))))

        # BEAT 9: SQUARE VS OVAL COMPARISON BARS (H-10 & H-11!)
        elif scene_key == "corner_stress_comparison_bars":
            cam = Camera3D(eye=(0.35 * math.sin(t * 0.7), 0.35, 8.8), target=(0.0, -1.25, 0.0), fov_deg=41.0, cy_offset=0.0)
            sc = Scene3D(cam)
            sc.add_floor_grid(y_level=-1.75, span=10.0, step=1.0, rgb=(34, 72, 126), t=t, particles=True)
            _add_fuselage_section_3d(sc, (0.55, -0.10, -0.40), oval_window=True, inflate=0.25, t=t, yaw=-0.42, scale=0.84)
            add_crash_test_dummy(sc, pos=(-1.45, -0.88, 0.55), scale=0.72, yaw=0.45, pose="relief_wave", emotion="relief", t=t, show_legs=True)
            focus_depth = cam.depth_of((0.35, -0.10, -0.35))
            dof_strength = 0.55
            dof_range = 1.65

        # BEAT 10: CLEAN END-CARD (H-06: ZERO telemetry bar!)
        elif scene_key == "verdict_cta_card":
            cam = Camera3D(eye=(0.0, 0.35, 7.8), target=(0.0, -0.50, 0.0), fov_deg=42.0)
            sc = Scene3D(cam)
            sc.add_floor_grid(y_level=-2.45, span=8.0, t=t, particles=True)
            add_crash_test_dummy(sc, pos=(-1.62, -1.40, 0.5), scale=0.88, yaw=0.42, pose="relief_wave", emotion="relief", t=t, show_legs=True)

        bgr = sc.render_to_bgr(bg, focus_depth=focus_depth, dof_strength=dof_strength, dof_range=dof_range, dof_bokeh_boost=dof_bokeh_boost, vignette=vignette, depth_haze=depth_haze)
        img.paste(Image.fromarray(cv2.cvtColor(bgr, cv2.COLOR_BGR2RGB)))

        for lbl_txt, lx, ly, lcol, anchor in labels_to_draw:
            draw_anchored_label(draw, lbl_txt, lx, ly, lcol, self.font_black, size=32, anchor_pt=anchor)

        if gauge_spec is not None:
            gx, gy, gr, gval, glbl, gread, ginv = gauge_spec
            draw_pressure_gauge(draw, cx=gx, cy=gy, radius=gr, value_0_to_1=gval, label=glbl, reading=gread, palette=p, font_path=self.font_black, invert_scale=ginv)

        if b_idx >= 1 and scene_key != "verdict_cta_card":
            draw_telemetry_speed_bar(draw, spd_lbl, overall_progress, m_lbl, m_val, p, self.font_bold, self.font_black, is_slowmo=is_slow, status=hud_status, current_step=step_num, total_steps=4)
        if plaque_txt:
            draw_chapter_plaque(draw, plaque_txt, p, self.font_black, step_num=step_num if step_num > 0 else None, accent=SEMANTIC_TOKENS[plaque_status])

        if scene_key == "corner_stress_comparison_bars" and beat_progress >= 0.20:
            reveal_p = clamp((beat_progress - 0.20) / 0.45)
            draw_comparison_bars(
                draw,
                x0=68,
                y0=1025,
                width=784,
                height=315,
                items=[
                    ("90° SQUARE CORNER", "300% (3X)", 1.0, SEMANTIC_TOKENS["danger"]),
                    ("ROUNDED OVAL CORNER", "100% SAFE", 0.33, SEMANTIC_TOKENS["safe"]),
                    ("MODERN JETS W/ SQUARES", "0 PLANES", 0.0, SEMANTIC_TOKENS["info"]),
                ],
                progress=reveal_p,
                palette=p,
                font_path=self.font_black,
            )

        elif scene_key == "verdict_cta_card":
            draw_diegetic_follow_sign(draw, t, p, self.font_black, self.font_bold, x0=380, y0=415, width=470, height=465)
            draw_comment_prompt_card(draw, question="FLY WITH SQUARE WINDOWS?", palette=p, font_black=self.font_black, font_bold=self.font_bold, y0=945, prompt="ANSWER IN THE COMMENTS", x0=365, x1=852)
