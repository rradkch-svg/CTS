"""Episode 24 (A): Why Steam CRUSHED This Steel Tank Car — Engine v4.2.1 + BOLT v5.2 Sculpted Torso, 2-Bone Hand IK Valve Closure, Dynamic Buckling 30-Ton Railcar & Vacuum Breaker Cutaway."""

from __future__ import annotations

import math

import cv2
import numpy as np
from PIL import Image, ImageDraw

from cts_factory.config import AudioTimeline, BrandConfig, EpisodeScript
from cts_factory.engine.dummy import add_crash_test_dummy
from cts_factory.engine.materials import Palette, build_stage_background
from cts_factory.engine.motion import impact_kick_3d, spring_step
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
from cts_factory.engine.projection import clamp
from cts_factory.engine.renderer3d import Camera3D, Scene3D, rot_matrix, smootherstep
from cts_factory.episodes.base import EpisodeScene, register_scene

TANK_SLATE = (66, 78, 96)
TANK_DARK = (38, 46, 58)
RAIL_STEEL = (176, 192, 210)
SLEEPER_WOOD = (102, 74, 52)
VALVE_RED = (224, 54, 66)
SPRING_GOLD = (244, 188, 48)
STEAM_WHITE = (210, 236, 255)
WATER_BLUE = (36, 156, 242)
CYAN = (0, 212, 255)
EMERALD = (46, 229, 139)
DANGER = (255, 46, 76)
AMBER = (255, 176, 32)


def _lerp(a: float, b: float, f: float) -> float:
    return a + (b - a) * f


def _add_railroad_tracks(sc: Scene3D, y_rail: float = -1.36, span: float = 9.0, yaw: float = -0.22) -> None:
    """Grounded steel railroad rails and timber cross-ties beneath the tank car (H-13 constitution)."""
    R = rot_matrix(0.0, yaw, 0.0)

    def _w(lx: float, ly: float, lz: float) -> tuple[float, float, float]:
        return tuple((R @ np.array([lx, ly, lz], dtype=np.float32)).tolist())

    for rz in (-0.48, 0.48):
        sc.add_box(_w(0.0, y_rail, rz), (span, 0.09, 0.09), RAIL_STEEL, rot=(0.0, yaw, 0.0), metallic=0.82)
    for i in range(-6, 7):
        sc.add_box(_w(i * 0.68, y_rail - 0.07, 0.0), (0.20, 0.08, 1.48), SLEEPER_WOOD, rot=(0.0, yaw, 0.0), metallic=0.14, texture="matte")


def _add_railroad_tank_car(
    sc: Scene3D,
    center: tuple[float, float, float],
    *,
    crush: float = 0.0,
    cutaway: bool = False,
    steam_fill: float = 0.0,
    water_puddle: float = 0.0,
    valve_ang: float = 0.0,
    rain_t: float = -1.0,
    yaw: float = -0.22,
    scale: float = 1.0,
) -> dict[str, tuple[float, float, float]]:
    """Constitution-compliant 30-ton railroad steel tank car with bogies, couplers, catwalk, manway valve & segmented inward-buckling cylinder."""
    c = np.array(center, dtype=np.float32)
    R = rot_matrix(0.0, yaw, 0.0)
    s = scale

    def _w(lx: float, ly: float, lz: float) -> tuple[float, float, float]:
        return tuple((c + R @ np.array([lx * s, ly * s, lz * s], dtype=np.float32)).tolist())

    sc.add_ground_shadow((center[0], center[1] - 1.18 * s, center[2]), 3.20 * s, 1.25 * s, opacity=0.58)

    # Heavy steel underframe sill & couplers
    sc.add_box(_w(0.0, -0.78, 0.0), (4.20 * s, 0.16 * s, 0.82 * s), TANK_DARK, rot=(0.0, yaw, 0.0), metallic=0.64, texture="cast_iron")
    for sx in (-2.24, 2.24):
        sc.add_box(_w(sx, -0.78, 0.0), (0.34 * s, 0.18 * s, 0.24 * s), RAIL_STEEL, rot=(0.0, yaw, 0.0), metallic=0.78)

    # Front & rear twin-axle railroad bogies (8 flanged steel wheels total!)
    for bx in (-1.38, 1.38):
        sc.add_box(_w(bx, -0.92, 0.0), (0.98 * s, 0.16 * s, 0.96 * s), TANK_DARK, rot=(0.0, yaw, 0.0), metallic=0.66)
        for ax in (-0.34, 0.34):
            sc.add_cylinder(_w(bx + ax, -1.02, -0.52), _w(bx + ax, -1.02, 0.52), 0.06 * s, 0.06 * s, RAIL_STEEL, segments=8, metallic=0.84)
            for wz in (-0.48, 0.48):
                sc.add_cylinder(_w(bx + ax, -1.02, wz - 0.07), _w(bx + ax, -1.02, wz + 0.07), 0.24 * s, 0.24 * s, RAIL_STEEL, segments=14, metallic=0.84)

    # Segmented 3D steel tank cylinder (9 rings so center buckles dramatically inward when crush > 0!)
    n_seg = 9
    seg_len = 3.60 / n_seg
    tank_r = 0.72
    for i in range(n_seg):
        x0 = -1.80 + i * seg_len
        x1 = x0 + seg_len
        xm = 0.5 * (x0 + x1)
        # Bell-shaped collapse strongest at center (xm = 0), rigid at reinforced hemispherical endcaps
        w0 = math.exp(-((x0 / 0.88) ** 2))
        w1 = math.exp(-((x1 / 0.88) ** 2))
        r0 = tank_r * (1.0 - 0.62 * crush * w0)
        r1 = tank_r * (1.0 - 0.62 * crush * w1)
        y0 = 0.02 - 0.28 * crush * w0
        y1 = 0.02 - 0.28 * crush * w1
        seg_col = TANK_SLATE if (i % 2 == 0) else (56, 68, 86)
        if crush > 0.25 and abs(xm) < 0.95:
            seg_col = (
                int(_lerp(seg_col[0], 118, crush * 0.5)),
                int(_lerp(seg_col[1], 72, crush * 0.5)),
                int(_lerp(seg_col[2], 78, crush * 0.5)),
            )
        if cutaway and (-1.15 < xm < 1.15):
            # Back-wall concave cutaway shell so internal steam/water/pressure arrows stay 100% visible!
            sc.add_box(_w(xm, 0.02, -0.52), (seg_len * 1.04 * s, tank_r * 1.85 * s, 0.14 * s), TANK_DARK, rot=(0.0, yaw, 0.0), metallic=0.58)
            sc.add_box(_w(xm, 0.02 + tank_r * 0.88, -0.10), (seg_len * 1.04 * s, 0.12 * s, 0.92 * s), TANK_SLATE, rot=(0.0, yaw, 0.0), metallic=0.64)
            sc.add_box(_w(xm, 0.02 - tank_r * 0.88, -0.10), (seg_len * 1.04 * s, 0.12 * s, 0.92 * s), TANK_SLATE, rot=(0.0, yaw, 0.0), metallic=0.64)
        else:
            sc.add_cylinder(_w(x0, y0, 0.0), _w(x1, y1, 0.0), r0 * s, r1 * s, seg_col, segments=20, metallic=0.72, caps=(i == 0 or i == n_seg - 1))

    # Hemispherical tank end domes
    sc.add_sphere(_w(-1.80, 0.02, 0.0), tank_r * 0.96 * s, TANK_SLATE, metallic=0.72)
    sc.add_sphere(_w(1.80, 0.02, 0.0), tank_r * 0.96 * s, TANK_SLATE, metallic=0.72)

    # Internal cutaway hot steam vapor OR condensed liquid water puddle!
    if cutaway:
        if steam_fill > 0.05:
            n_p = int(round(12 * steam_fill))
            for k in range(n_p):
                px = -0.88 + (k % 6) * 0.35
                py = -0.26 + (k // 6) * 0.44 + 0.06 * math.sin(k * 1.7)
                sc.add_sphere(_w(px, py, 0.02), (0.14 + 0.08 * steam_fill) * s, STEAM_WHITE, metallic=0.10, emissive=0.45 * steam_fill, bloom=True)
        if water_puddle > 0.05:
            sc.add_box(_w(0.0, -0.58 + 0.06 * water_puddle, 0.0), (2.10 * s, (0.12 * water_puddle) * s, 0.72 * s), WATER_BLUE, rot=(0.0, yaw, 0.0), metallic=0.35, emissive=0.32)

    # Top manway dome, steel catwalk platform & rotating crimson handwheel valve!
    dome_y = 0.78 - 0.36 * crush
    sc.add_cylinder(_w(0.0, dome_y - 0.10, 0.0), _w(0.0, dome_y + 0.24, 0.0), 0.34 * s, 0.34 * s, TANK_DARK, segments=16, metallic=0.74)
    sc.add_box(_w(-0.78, dome_y - 0.02, 0.0), (1.05 * s, 0.08 * s, 0.68 * s), RAIL_STEEL, rot=(0.0, yaw, 0.0), metallic=0.72)
    wheel_c = _w(0.0, dome_y + 0.36, 0.0)
    sc.add_cylinder(_w(0.0, dome_y + 0.22, 0.0), wheel_c, 0.045 * s, 0.045 * s, RAIL_STEEL, segments=10, metallic=0.88)
    sc.add_torus(wheel_c, 0.22 * s, 0.038 * s, VALVE_RED, rot=(math.pi * 0.5, yaw, valve_ang), major_segments=16, minor_segments=6, metallic=0.58)
    wheel_grip = _w(math.cos(valve_ang) * 0.22, dome_y + 0.36, math.sin(valve_ang) * 0.22)

    # Falling cool rain streaks when rain_t >= 0
    if rain_t >= 0.0:
        for k in range(18):
            rx = -1.65 + (k % 9) * 0.42
            phase = ((rain_t * 2.6 + k * 0.37) % 1.0)
            ry = 2.05 - phase * 1.45
            rz = -0.35 + (k // 9) * 0.70
            sc.add_line_3d(_w(rx, ry, rz), _w(rx - 0.06, ry - 0.28, rz), (110, 205, 255), width=3)

    return {
        "center": _w(0.0, 0.02 - 0.22 * crush, 0.0),
        "dome": _w(0.0, dome_y + 0.24, 0.0),
        "valve_wheel": wheel_grip,
        "catwalk_bolt": _w(-0.78, dome_y + 0.62, 0.08),
    }


def _add_vacuum_breaker_valve(
    sc: Scene3D,
    center: tuple[float, float, float],
    *,
    valve_open: float = 0.0,
    yaw: float = -0.14,
    scale: float = 1.0,
) -> dict[str, tuple[float, float, float]]:
    """Macro cutaway of spring-loaded vacuum breaker relief valve popping inward to equalize pressure."""
    c = np.array(center, dtype=np.float32)
    R = rot_matrix(0.0, yaw, 0.0)
    s = scale

    def _w(lx: float, ly: float, lz: float) -> tuple[float, float, float]:
        return tuple((c + R @ np.array([lx * s, ly * s, lz * s], dtype=np.float32)).tolist())

    # Heavy dome flange & cutaway housing walls
    sc.add_box(_w(-0.62, 0.0, 0.0), (0.28 * s, 1.08 * s, 0.62 * s), TANK_SLATE, rot=(0.0, yaw, 0.0), metallic=0.72)
    sc.add_box(_w(0.62, 0.0, 0.0), (0.28 * s, 1.08 * s, 0.62 * s), TANK_SLATE, rot=(0.0, yaw, 0.0), metallic=0.72)
    sc.add_box(_w(0.0, 0.56, 0.0), (1.68 * s, 0.16 * s, 0.72 * s), TANK_DARK, rot=(0.0, yaw, 0.0), metallic=0.76)

    # Moving spring-loaded relief poppet disc (drops downward as valve_open -> 1.0!)
    disc_y = _lerp(0.36, -0.06, valve_open)
    pop_col = EMERALD if valve_open > 0.35 else VALVE_RED
    sc.add_cylinder(_w(0.0, disc_y - 0.06, 0.0), _w(0.0, disc_y + 0.06, 0.0), 0.44 * s, 0.44 * s, pop_col, segments=20, metallic=0.78, emissive=0.35 * valve_open)
    sc.add_cylinder(_w(0.0, disc_y - 0.55, 0.0), _w(0.0, disc_y + 0.25, 0.0), 0.065 * s, 0.065 * s, RAIL_STEEL, segments=12, metallic=0.90)
    sc.add_coil_spring(_w(0.0, -0.58, 0.0), _w(0.0, disc_y - 0.08, 0.0), coil_radius=0.16 * s, wire_radius=0.036 * s, turns=5, rgb=SPRING_GOLD, steps_per_turn=12, metallic=0.88)

    if valve_open > 0.25:
        for sx in (-0.32, 0.32):
            sc.add_arrow_3d(_w(sx, 0.96, 0.22), _w(sx, -0.35, 0.22), CYAN, shaft_r=0.048 * s, head_r=0.12 * s)

    return {"poppet": _w(0.0, disc_y, 0.12)}


@register_scene("ep24_tank_car_vacuum_implosion")
class TankCarVacuumImplosionScene(EpisodeScene):
    """10-beat Engine v4.2.1 + BOLT v5.2 Railroad Tank Car Atmospheric Vacuum Implosion episode with 2-bone IK valve closure."""

    slug = "ep24_tank_car_vacuum_implosion"
    episode_id = "ep24"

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
        self.bg_alert_bgr = cv2.cvtColor(np.array(build_stage_background(w, h, self.palette, spot_color=self.palette.amber)), cv2.COLOR_RGB2BGR)
        self.bg_safe_bgr = cv2.cvtColor(np.array(build_stage_background(w, h, self.palette, spot_color=self.palette.emerald)), cv2.COLOR_RGB2BGR)
        self.font_black = str(brand.visual_style.resolve_font_path("primary"))
        self.font_bold = str(brand.visual_style.resolve_font_path("secondary"))
        self.beat_map = {b.id: (b.camera_preset, b.scene_key) for b in script.beats}
        self.beat_index = {b.id: idx for idx, b in enumerate(script.beats)}

    def render_cover_hero(self, img: Image.Image, draw: ImageDraw.ImageDraw, is_cover: bool = True) -> None:
        assert self.palette is not None and self.bg_alert_bgr is not None
        cam = Camera3D(eye=(-0.20, 0.55, 7.65 if is_cover else 6.65), target=(0.05, -0.15, 0.0), fov_deg=41.0, cy_offset=20.0)
        sc = Scene3D(cam)
        sc.add_floor_grid(y_level=-1.45, span=12.0, step=1.0, rgb=(42, 74, 128), t=1.8, particles=True)
        _add_railroad_tracks(sc, y_rail=-1.36, span=9.5, yaw=-0.20)
        pts = _add_railroad_tank_car(sc, (0.08, -0.10, 0.0), crush=0.88, rain_t=1.2, yaw=-0.20, scale=0.88)
        sc.add_arrow_3d((0.08, 1.38, 0.25), (0.08, 0.32, 0.25), DANGER, shaft_r=0.068, head_r=0.17)
        bgr = sc.render_to_bgr(self.bg_alert_bgr, focus_depth=cam.depth_of(pts["center"]), dof_strength=0.35, dof_range=1.9, vignette=0.22, depth_haze=0.12)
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
        _, scene_key = self.beat_map.get(beat_id, ("ISO_WIDE", "railcar_implosion_hero"))
        b_idx = self.beat_index.get(beat_id, 0)
        overall_progress = (b_idx + beat_progress) / max(1.0, float(len(self.beat_index)))

        telemetry_cfg: dict[str, tuple[str, str, str, bool, str, str, int, str | None]] = {
            "railcar_implosion_hero": ("30 TONS", "STEEL", "CRUSHED!", False, "danger", "danger", 0, None),
            "bolt_closes_top_steam_valve": ("212°F", "HATCH", "SEALED SHUT", False, "attn", "attn", 1, "STEAM CLEANED + SEALED!"),
            "tank_car_layers_exploded_3plane": ("CUTAWAY", "SHELL", "0.5 IN STEEL", False, "info", "info", 2, "WHAT'S INSIDE?"),
            "hot_steam_pressure_balance": ("212°F", "INSIDE", "14.7 PSI", False, "info", "info", 2, "STEAM BALANCES OUTSIDE AIR"),
            "rain_condenses_steam_to_water": ("RAIN", "VOLUME", "1,600X SHRINK", True, "attn", "attn", 3, "RAIN CONDENSES STEAM FAST"),
            "vacuum_pressure_gauge_drop": ("VACUUM", "INSIDE", "1.2 PSI", True, "danger", "danger", 3, "PRESSURE PLUNGES NEAR ZERO!"),
            "atmospheric_crush_buckling_macro": ("CRUSH", "AIR LOAD", "700 TONS!", True, "danger", "danger", 4, "OUTSIDE AIR CRUSHES STEEL!"),
            "vacuum_breaker_valve_climax": ("FAIL-SAFE", "VALVE", "EQUALIZED!", True, "safe", "safe", 4, "VACUUM BREAKER SAVES TANK"),
            "tank_implosion_comparison_bars": ("VERDICT", "VALVE", "0 TONS CRUSH", False, "safe", "safe", 4, "14.7 PSI = 700 TONS TOTAL"),
            "verdict_cta_card": ("VERDICT", "VALVE", "0 TONS CRUSH", False, "safe", "safe", 4, None),
        }
        spd_lbl, m_lbl, m_val, is_slow, hud_status, plaque_status, step_num, plaque_txt = telemetry_cfg.get(
            scene_key, ("30 TONS", "STEEL", "CRUSHED!", False, "info", "info", 0, None)
        )

        bg = self.bg_studio_bgr
        if scene_key in ("railcar_implosion_hero", "vacuum_pressure_gauge_drop", "atmospheric_crush_buckling_macro"):
            bg = self.bg_alert_bgr
        elif scene_key in ("vacuum_breaker_valve_climax", "tank_implosion_comparison_bars", "verdict_cta_card"):
            bg = self.bg_safe_bgr

        focus_depth: float | None = None
        dof_strength = 0.0
        dof_range = 1.24
        dof_bokeh_boost = 0.40
        vignette = 0.22
        depth_haze = 0.13

        cam = Camera3D(eye=(0.0, 0.50, 7.6), target=(0.0, -0.15, 0.0), fov_deg=41.0, cy_offset=42.0)
        sc = Scene3D(cam)
        labels_to_draw: list[tuple[str, int, int, tuple[int, int, int], tuple[int, int] | None]] = []
        gauge_spec: tuple[int, int, int, float, str, str, bool] | None = None

        # BEAT 1: SHARP FRAME 0 HERO (dof<=0.45 at t=0!) — 30-Ton Steel Tank Car Collapses in Cool Rain + BOLT Shock!
        if scene_key == "railcar_implosion_hero":
            bp = beat_progress
            hit_bp = 0.42
            crush_f = 0.0 if bp < hit_bp else clamp(spring_step(bp - hit_bp, 0.0, duration=0.22, stiffness=24.0, damping=0.62), 0.0, 1.0)
            t_after = max(0.0, (bp - hit_bp) * 5.0)
            sx, sy, _ = impact_kick_3d(t_after, [(0.0, 0.15, (0.0, -1.0, 0.4))]) if bp >= hit_bp else (0.0, 0.0, 0.0)
            cam = Camera3D(
                eye=(-0.15 + sx + 0.16 * math.sin(bp * 2.0), 0.62 + sy, 7.65),
                target=(0.15, -0.18, 0.0),
                fov_deg=41.0,
                cy_offset=42.0,
            )
            sc = Scene3D(cam)
            sc.add_floor_grid(y_level=-1.45, span=13.0, step=1.0, rgb=(34, 72, 126), t=t, particles=True)
            _add_railroad_tracks(sc, y_rail=-1.36, span=10.5, yaw=-0.20)
            pts = _add_railroad_tank_car(sc, (0.48, -0.12, -0.10), crush=0.14 + 0.82 * crush_f, rain_t=t, yaw=-0.20, scale=0.84)
            if hit_bp <= bp < hit_bp + 0.24:
                sc.add_spark_burst(pts["center"], (0.0, 0.8, 0.6), t_local=(bp - hit_bp) * 4.5, count=22, spread=0.95, speed=2.5, seed=24)
            add_crash_test_dummy(
                sc,
                pos=(-1.62, -0.58, 0.82),
                scale=0.68,
                yaw=0.52,
                pose="inspect_lean",
                pose_to="double_take",
                pose_blend=crush_f,
                emotion="curious" if bp < hit_bp else "shock",
                t=t,
                show_legs=True,
                look_yaw=0.28,
            )
            focus_depth = cam.depth_of(pts["center"])
            dof_strength = _lerp(0.24, 0.72, smootherstep(0.06, 0.24, bp))
            dof_range = 1.48
            u, v, _, _ = cam.project_point(pts["center"])
            labels_to_draw.append(("700 TONS CRUSHED STEEL!" if bp >= hit_bp else "30-TON STEEL TANK CAR", 465, 560, DANGER if bp >= hit_bp else AMBER, (int(u), int(v))))

        # BEAT 2: BOLT ON TOP CATWALK TURNS RED STEAM VALVE WHEEL CLOSED WITH 2-BONE IK!
        elif scene_key == "bolt_closes_top_steam_valve":
            bp = beat_progress
            turn_a = bp * math.tau * 1.4
            cam = Camera3D(eye=(0.05, 1.15, 5.95), target=(0.0, 0.35, 0.0), fov_deg=41.0, cy_offset=42.0)
            sc = Scene3D(cam)
            sc.add_floor_grid(y_level=-1.45, span=12.0, step=1.0, rgb=(34, 72, 126), t=t, particles=True)
            _add_railroad_tracks(sc, y_rail=-1.36, span=9.5, yaw=-0.16)
            pts = _add_railroad_tank_car(sc, (0.20, -0.20, 0.0), crush=0.0, valve_ang=turn_a, yaw=-0.16, scale=0.92)
            # Steam puff escaping before sealed
            if bp < 0.72:
                for k in range(5):
                    py = pts["dome"][1] + 0.20 + ((t * 1.1 + k * 0.22) % 0.85)
                    sc.add_sphere((pts["dome"][0] + 0.12 * math.sin(t * 3.0 + k), py, pts["dome"][2]), 0.14, STEAM_WHITE, emissive=0.45 * (1.0 - bp), bloom=True)
            add_crash_test_dummy(
                sc,
                pos=pts["catwalk_bolt"],
                scale=0.62,
                yaw=0.62,
                pose="push_operate",
                emotion="curious",
                t=t,
                show_legs=True,
                r_hand_target=pts["valve_wheel"],
                hand_ik_weight=1.0,
                look_yaw=0.24,
            )
            focus_depth = cam.depth_of(pts["dome"])
            dof_strength = 0.72
            dof_range = 1.40
            u, v, _, _ = cam.project_point(pts["dome"])
            labels_to_draw.append(("TOP HATCH SEALED AT 212°F", 455, 520, AMBER, (int(u), int(v))))

        # BEAT 3: 3-PLANE RACK FOCUS INSIDE TANK CAR (H-09: 'WHAT'S INSIDE?')
        elif scene_key == "tank_car_layers_exploded_3plane":
            bp = beat_progress
            sweep = smootherstep(0.05, 0.92, bp)
            cam = Camera3D(eye=(_lerp(-0.85, 0.85, sweep), 0.45, 6.25), target=(_lerp(-0.65, 0.75, sweep), -0.10, 0.0), fov_deg=41.0, cy_offset=42.0)
            sc = Scene3D(cam)
            sc.add_floor_grid(y_level=-1.65, span=12.0, step=1.0, rgb=(34, 72, 126), t=t, particles=True)
            for seg in range(12):
                x0 = -1.65 + seg * 0.28
                sc.add_line_3d((x0, -0.08, 0.0), (x0 + 0.14, -0.08, 0.0), CYAN, width=3)

            s1 = (-1.35, -0.08, 0.35)
            sc.add_cylinder((-1.65, -0.08, 0.35), (-1.05, -0.08, 0.35), 0.56, 0.56, TANK_SLATE, segments=20, metallic=0.74)
            s2 = (0.0, 0.02, 0.0)
            sc.add_cylinder((0.0, -0.22, 0.0), (0.0, 0.26, 0.0), 0.36, 0.36, TANK_DARK, segments=16, metallic=0.76)
            sc.add_torus((0.0, 0.40, 0.0), 0.24, 0.04, VALVE_RED, rot=(math.pi * 0.5, 0.0, t), major_segments=16, minor_segments=6, metallic=0.60)
            s3 = (1.35, -0.08, -0.35)
            for k in range(6):
                a = t * 1.6 + k * (math.tau / 6.0)
                sc.add_sphere((1.35 + math.cos(a) * 0.28, -0.08 + math.sin(a) * 0.28, -0.35), 0.16, STEAM_WHITE, emissive=0.62, bloom=True)

            if sweep < 0.34:
                focus_depth = cam.depth_of(s1)
                u, v, _, _ = cam.project_point(s1)
                labels_to_draw.append(("1. HALF-INCH STEEL SHELL", 455, 520, RAIL_STEEL, (int(u), int(v))))
            elif sweep < 0.67:
                focus_depth = cam.depth_of(s2)
                u, v, _, _ = cam.project_point(s2)
                labels_to_draw.append(("2. SEALED TOP MANWAY DOME", 455, 520, VALVE_RED, (int(u), int(v))))
            else:
                focus_depth = cam.depth_of(s3)
                u, v, _, _ = cam.project_point(s3)
                labels_to_draw.append(("3. HOT 212°F STEAM VAPOR", 455, 520, CYAN, (int(u), int(v))))
            dof_strength = 0.88
            dof_range = 1.18

        # BEAT 4: HOT STEAM BALANCES OUTSIDE AIR (14.7 PSI IN = 14.7 PSI OUT)
        elif scene_key == "hot_steam_pressure_balance":
            cam = Camera3D(eye=(0.0, 0.42, 6.20), target=(0.0, -0.10, 0.0), fov_deg=41.0, cy_offset=42.0)
            sc = Scene3D(cam)
            sc.add_floor_grid(y_level=-1.48, span=12.0, step=1.0, rgb=(34, 72, 126), t=t, particles=True)
            _add_railroad_tracks(sc, y_rail=-1.36, span=9.5, yaw=-0.10)
            pts = _add_railroad_tank_car(sc, (0.0, -0.10, 0.0), cutaway=True, steam_fill=1.0, yaw=-0.10, scale=0.92)
            sc.add_arrow_3d((0.0, 0.05, 0.45), (0.0, 0.72, 0.45), AMBER, shaft_r=0.055, head_r=0.14)
            sc.add_arrow_3d((0.0, 1.48, 0.45), (0.0, 0.88, 0.45), CYAN, shaft_r=0.055, head_r=0.14)
            focus_depth = cam.depth_of(pts["center"])
            dof_strength = 0.78
            dof_range = 1.32
            u, v, _, _ = cam.project_point(pts["center"])
            labels_to_draw.append(("14.7 PSI STEAM = 14.7 PSI AIR", 455, 520, CYAN, (int(u), int(v))))

        # BEAT 5: COOL RAIN CONDENSES STEAM 1,600X INTO TINY WATER PUDDLE!
        elif scene_key == "rain_condenses_steam_to_water":
            bp = beat_progress
            cond_f = smootherstep(0.12, 0.85, bp)
            cam = Camera3D(eye=(0.0, 0.45, 6.15), target=(0.0, -0.10, 0.0), fov_deg=41.0, cy_offset=42.0)
            sc = Scene3D(cam)
            sc.add_floor_grid(y_level=-1.48, span=12.0, step=1.0, rgb=(34, 72, 126), t=t, particles=True)
            _add_railroad_tracks(sc, y_rail=-1.36, span=9.5, yaw=-0.10)
            pts = _add_railroad_tank_car(sc, (0.0, -0.10, 0.0), cutaway=True, steam_fill=max(0.05, 1.0 - cond_f), water_puddle=cond_f, rain_t=t, yaw=-0.10, scale=0.92)
            sc.add_arrow_3d((0.0, 0.35, 0.45), (0.0, -0.45, 0.45), WATER_BLUE, shaft_r=0.055, head_r=0.14)
            focus_depth = cam.depth_of(pts["center"])
            dof_strength = 0.80
            dof_range = 1.28
            u, v, _, _ = cam.project_point(pts["center"])
            labels_to_draw.append(("STEAM SHRINKS 1,600X TO WATER!", 455, 520, WATER_BLUE, (int(u), int(v))))

        # BEAT 6: INTERNAL PRESSURE PLUNGES 14.7 -> 1.2 PSI + BIG r=130 VACUUM GAUGE!
        elif scene_key == "vacuum_pressure_gauge_drop":
            bp = beat_progress
            drop_f = smootherstep(0.10, 0.85, bp)
            psi_val = _lerp(14.7, 1.2, drop_f)
            m_val = f"{psi_val:.1f} PSI"
            cam = Camera3D(eye=(0.05, 0.45, 6.60), target=(0.0, -0.62, 0.0), fov_deg=41.0, cy_offset=10.0)
            sc = Scene3D(cam)
            sc.add_floor_grid(y_level=-1.45, span=12.0, step=1.0, rgb=(42, 74, 128), t=t, particles=True)
            _add_railroad_tracks(sc, y_rail=-1.36, span=9.5, yaw=-0.14)
            pts = _add_railroad_tank_car(sc, (0.18, 0.12, 0.0), crush=0.18 * drop_f, cutaway=True, steam_fill=0.06, water_puddle=1.0, rain_t=t, yaw=-0.14, scale=0.86)
            focus_depth = cam.depth_of(pts["center"])
            dof_strength = 0.78
            dof_range = 1.32
            u, v, _, _ = cam.project_point(pts["center"])
            labels_to_draw.append(("SEALED TANK DROPS TO VACUUM!", 455, 520, DANGER, (int(u), int(v))))
            gauge_spec = (205, 1215, 130, 1.0 - (psi_val / 14.7), "VACUUM DROP", f"{psi_val:.1f} PSI", False)

        # BEAT 7: ATMOSPHERIC PRESSURE (700 TONS) CRUSHES HALF-INCH STEEL SHELL INWARD!
        elif scene_key == "atmospheric_crush_buckling_macro":
            bp = beat_progress
            crush_f = clamp(spring_step(bp, 0.14, duration=0.45, stiffness=22.0, damping=0.58), 0.0, 1.0)
            sx, sy, _ = impact_kick_3d(max(0.0, (bp - 0.18) * 4.5), [(0.0, 0.14, (0.0, -1.0, 0.3))]) if bp >= 0.18 else (0.0, 0.0, 0.0)
            cam = Camera3D(eye=(sx, 0.50 + sy, 6.20), target=(0.0, -0.05, 0.0), fov_deg=41.0, cy_offset=42.0)
            sc = Scene3D(cam)
            sc.add_floor_grid(y_level=-1.48, span=12.0, step=1.0, rgb=(42, 74, 128), t=t, particles=True)
            _add_railroad_tracks(sc, y_rail=-1.36, span=9.5, yaw=-0.18)
            pts = _add_railroad_tank_car(sc, (0.0, -0.08, 0.0), crush=0.15 + 0.85 * crush_f, rain_t=t, yaw=-0.18, scale=0.94)
            # Inward crushing atmosphere arrows from top & sides!
            sc.add_arrow_3d((0.0, 1.48, 0.35), (0.0, 0.42, 0.35), DANGER, shaft_r=0.068, head_r=0.17)
            sc.add_arrow_3d((-0.95, 1.25, 0.45), (-0.42, 0.38, 0.45), DANGER, shaft_r=0.058, head_r=0.14)
            sc.add_arrow_3d((0.95, 1.25, 0.45), (0.42, 0.38, 0.45), DANGER, shaft_r=0.058, head_r=0.14)
            if 0.22 <= bp <= 0.65:
                sc.add_spark_burst(pts["center"], (0.0, 0.75, 0.65), t_local=(bp - 0.22) * 3.8, count=24, spread=0.95, speed=2.5, seed=27)
            focus_depth = cam.depth_of(pts["center"])
            dof_strength = 0.82
            dof_range = 1.24
            u, v, _, _ = cam.project_point(pts["center"])
            labels_to_draw.append(("OUTSIDE AIR: 700 TONS INWARD!", 455, 520, DANGER, (int(u), int(v))))

        # BEAT 8: CLIMAX — SPRING-LOADED VACUUM BREAKER VALVE POPS OPEN + GREEN EQUALIZED GAUGE!
        elif scene_key == "vacuum_breaker_valve_climax":
            bp = beat_progress
            open_f = clamp(spring_step(bp, 0.16, duration=0.45, stiffness=24.0, damping=0.60), 0.0, 1.0)
            cam = Camera3D(eye=(0.05, 0.32, 5.25), target=(0.05, -0.50, 0.0), fov_deg=41.0, cy_offset=10.0)
            sc = Scene3D(cam)
            sc.add_floor_grid(y_level=-1.75, span=10.0, step=1.0, rgb=(34, 72, 126), t=t, particles=True)
            v_pts = _add_vacuum_breaker_valve(sc, (0.28, 0.22, 0.0), valve_open=open_f, yaw=-0.14, scale=1.18)
            focus_depth = cam.depth_of(v_pts["poppet"])
            dof_strength = 0.82
            dof_range = 1.22
            u, v, _, _ = cam.project_point(v_pts["poppet"])
            labels_to_draw.append(("VALVE POPS IN -> AIR EQUALIZES!", 455, 520, EMERALD, (int(u), int(v))))
            gauge_spec = (205, 1215, 130, 1.0, "PRESSURE", "14.7 PSI!", True)

        # BEAT 9: COMPARISON BARS (H-10 & H-11: 0.0 empty track for 0 TONS!)
        elif scene_key == "tank_implosion_comparison_bars":
            cam = Camera3D(eye=(0.24 * math.sin(t * 0.7), 0.45, 8.20), target=(0.0, -1.15, 0.0), fov_deg=41.0, cy_offset=0.0)
            sc = Scene3D(cam)
            sc.add_floor_grid(y_level=-1.52, span=12.0, step=1.0, rgb=(34, 72, 126), t=t, particles=True)
            _add_railroad_tank_car(sc, (0.95, -0.05, -0.55), crush=0.0, yaw=-0.28, scale=0.68)
            bolt_pts = add_crash_test_dummy(sc, pos=(-1.35, -0.52, 0.62), scale=0.74, yaw=0.38, pose="celebrate_hop", emotion="excited", t=t, show_legs=True)
            focus_depth = cam.depth_of(bolt_pts["head"])
            dof_strength = 0.55
            dof_range = 1.65

        # BEAT 10: CLEAN END-CARD (H-06: ZERO telemetry bar!)
        elif scene_key == "verdict_cta_card":
            cam = Camera3D(eye=(0.0, 0.35, 7.8), target=(0.0, -0.50, 0.0), fov_deg=42.0)
            sc = Scene3D(cam)
            sc.add_floor_grid(y_level=-2.45, span=8.0, t=t, particles=True)
            add_crash_test_dummy(sc, pos=(-1.62, -1.40, 0.5), scale=0.88, yaw=0.40, pose="celebrate_hop", emotion="excited", t=t, show_legs=True)

        bgr = sc.render_to_bgr(
            bg,
            focus_depth=focus_depth,
            dof_strength=dof_strength,
            dof_range=dof_range,
            dof_bokeh_boost=dof_bokeh_boost,
            vignette=vignette,
            depth_haze=depth_haze,
        )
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

        if scene_key == "tank_implosion_comparison_bars" and beat_progress >= 0.20:
            reveal_p = clamp((beat_progress - 0.20) / 0.45)
            draw_comparison_bars(
                draw,
                x0=68,
                y0=1025,
                width=784,
                height=315,
                items=[
                    ("SEALED TANK AIR CRUSH", "700 TONS", 1.0, SEMANTIC_TOKENS["danger"]),
                    ("OUTSIDE AIR PRESSURE", "14.7 PSI", 0.35, SEMANTIC_TOKENS["info"]),
                    ("WITH VACUUM BREAKER", "0 TONS", 0.0, SEMANTIC_TOKENS["safe"]),
                ],
                progress=reveal_p,
                palette=p,
                font_path=self.font_black,
            )

        elif scene_key == "verdict_cta_card":
            draw_diegetic_follow_sign(draw, t, p, self.font_black, self.font_bold, x0=380, y0=415, width=470, height=465)
            draw_comment_prompt_card(draw, question="EXPECT AIR TO CRUSH STEEL?", palette=p, font_black=self.font_black, font_bold=self.font_bold, y0=945, prompt="ANSWER IN THE COMMENTS", x0=365, x1=852)
