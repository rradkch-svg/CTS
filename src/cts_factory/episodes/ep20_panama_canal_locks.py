"""Episode 20 (A): How the Panama Canal LIFTS Ships With Zero Pumps — Cinema 4-Stop Rack Focus, 3D Cargo Container Ship, Concrete Lock Culverts, Self-Sealing Miter Arch & 85 FT Gauge."""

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

CONCRETE = (128, 138, 152)
CONCRETE_DARK = (76, 86, 102)
MITER_STEEL = (56, 70, 90)
HULL_RED = (192, 46, 52)
HULL_NAVY = (32, 48, 76)
BRIDGE_WHITE = (224, 232, 242)
WATER_TEAL = (24, 178, 226)
JUNGLE_GREEN = (44, 134, 78)
CONT_BLUE = (38, 122, 214)
CONT_ORANGE = (232, 118, 38)
CONT_GREEN = (46, 176, 112)
CONT_GOLD = (236, 182, 44)
STEEL_BRIGHT = (206, 222, 238)
CYAN = (0, 212, 255)
EMERALD = (46, 229, 139)
DANGER = (255, 46, 76)
AMBER = (255, 176, 32)


def _lerp(a: float, b: float, t: float) -> float:
    return a + (b - a) * t


def _add_container_ship_3d(
    sc: Scene3D,
    center: tuple[float, float, float],
    yaw: float = 0.0,
    scale: float = 1.0,
    show_bolt_on_bow: bool = False,
    t: float = 0.0,
) -> tuple[float, float, float]:
    """True 3D Neo-Panamax cargo container ship with red waterline, navy hull, white bridge & colorful stacked ISO containers."""
    c = np.array(center, dtype=np.float32)
    R = rot_matrix(0.0, yaw, 0.0)
    s = scale

    def _w(lx: float, ly: float, lz: float) -> tuple[float, float, float]:
        return tuple((c + R @ np.array([lx * s, ly * s, lz * s], dtype=np.float32)).tolist())

    # Lower crimson waterline hull + navy upper freeboard + tapered bow wedge
    sc.add_box(_w(0.0, -0.14, 0.0), (2.20 * s, 0.24 * s, 0.78 * s), HULL_RED, rot=(0.0, yaw, 0.0), metallic=0.32)
    sc.add_box(_w(0.0, 0.12, 0.0), (2.32 * s, 0.30 * s, 0.82 * s), HULL_NAVY, rot=(0.0, yaw, 0.0), metallic=0.45, texture="painted_metal")
    sc.add_box(_w(1.24, 0.14, 0.0), (0.48 * s, 0.34 * s, 0.56 * s), HULL_NAVY, rot=(0.0, yaw + 0.0, 0.0), metallic=0.45)
    sc.add_box(_w(1.48, 0.16, 0.0), (0.28 * s, 0.34 * s, 0.30 * s), HULL_NAVY, rot=(0.0, yaw, 0.0), metallic=0.45)

    # White aft bridge tower + dark bridge glass + yellow funnel
    sc.add_box(_w(-0.84, 0.62, 0.0), (0.42 * s, 0.72 * s, 0.72 * s), BRIDGE_WHITE, rot=(0.0, yaw, 0.0), metallic=0.42)
    sc.add_box(_w(-0.66, 0.84, 0.0), (0.10 * s, 0.14 * s, 0.66 * s), (22, 32, 48), rot=(0.0, yaw, 0.0), metallic=0.85)
    sc.add_cylinder(_w(-0.98, 0.82, 0.0), _w(-1.04, 1.15, 0.0), 0.10 * s, 0.08 * s, AMBER, segments=12, metallic=0.55)

    # Stacked colorful ISO shipping containers across main cargo deck
    cols = (CONT_BLUE, CONT_ORANGE, CONT_GREEN, CONT_GOLD)
    for row_i, lx in enumerate((-0.30, 0.18, 0.66)):
        for tier in range(2):
            for lane_i, lz in enumerate((-0.20, 0.20)):
                col = cols[(row_i + tier * 2 + lane_i) % 4]
                sc.add_box(_w(lx, 0.40 + tier * 0.24, lz), (0.42 * s, 0.22 * s, 0.32 * s), col, rot=(0.0, yaw, 0.0), metallic=0.36)

    bow_pt = _w(1.22, 0.44, 0.0)
    if show_bolt_on_bow:
        add_crash_test_dummy(sc, pos=_w(1.18, 0.56, 0.0), scale=0.38 * s, yaw=yaw + 0.55, pose="relief_wave", emotion="relief", t=t, show_legs=True, ground_shadow=False)
    return bow_pt


def _add_panama_lock_chamber_3d(
    sc: Scene3D,
    center: tuple[float, float, float],
    water_lvl: float = 0.5,
    gate_open: float = 0.0,
    show_culverts: bool = False,
    culvert_flow: float = 0.0,
    show_ship: bool = True,
    show_bolt: bool = False,
    t: float = 0.0,
    yaw: float = -0.32,
    scale: float = 1.0,
) -> dict[str, tuple[float, float, float]]:
    """Cutaway concrete Panama Canal lock chamber with translucent rising water (alpha<=0.48), V-shaped miter gates & floor gravity culverts."""
    c = np.array(center, dtype=np.float32)
    R = rot_matrix(0.0, yaw, 0.0)
    s = scale

    def _w(lx: float, ly: float, lz: float) -> tuple[float, float, float]:
        return tuple((c + R @ np.array([lx * s, ly * s, lz * s], dtype=np.float32)).tolist())

    sc.add_ground_shadow((center[0], center[1] - 1.38 * s, center[2]), 2.60 * s, 1.50 * s, opacity=0.55)

    # Massive concrete lock floor slab + rear retaining concrete wall + cutaway front wall
    sc.add_box(_w(0.0, -1.08, 0.0), (3.45 * s, 0.42 * s, 2.20 * s), CONCRETE_DARK, rot=(0.0, yaw, 0.0), metallic=0.14, texture="concrete")
    sc.add_box(_w(0.0, -0.05, -0.96), (3.45 * s, 1.85 * s, 0.34 * s), CONCRETE, rot=(0.0, yaw, 0.0), metallic=0.16, texture="concrete")
    sc.add_box(_w(0.0, -0.58, 0.96), (3.45 * s, 0.78 * s, 0.28 * s), CONCRETE, rot=(0.0, yaw, 0.0), metallic=0.16, alpha=0.35 if show_culverts else 0.88, texture="concrete")

    # Underground gravity culvert pipes inside concrete floor slab + rising water flow jets!
    if show_culverts:
        sc.add_cylinder(_w(-1.68, -1.06, 0.35), _w(1.68, -1.06, 0.35), 0.16 * s, 0.16 * s, CYAN, segments=14, metallic=0.20, emissive=0.45 * culvert_flow, alpha=0.80)
        for fx in (-0.85, 0.0, 0.85):
            sc.add_cylinder(_w(fx, -1.06, 0.35), _w(fx, -0.84, 0.0), 0.10 * s, 0.10 * s, CYAN, segments=10, emissive=0.55 * culvert_flow)
            if culvert_flow > 0.10:
                sc.add_arrow_3d(_w(fx, -0.84, 0.10), _w(fx, -0.15 + 0.35 * water_lvl, 0.10), CYAN, shaft_r=0.055 * s, head_r=0.14 * s)

    # Translucent water volume (alpha = 0.46 <= 0.55 per D-02!) rising smoothly with water_lvl
    wh = max(0.18, _lerp(0.28, 1.38, water_lvl))
    wy = -0.86 + wh * 0.5
    sc.add_box(_w(0.0, wy, 0.0), (3.12 * s, wh * s, 1.56 * s), WATER_TEAL, rot=(0.0, yaw, 0.0), metallic=0.35, alpha=0.46, texture=None)
    # Crisp thin water surface waterline rim (<= 0.03 per D-02!)
    surf_y = -0.86 + wh
    sc.add_box(_w(0.0, surf_y, 0.78), (3.12 * s, 0.028 * s, 0.04 * s), CYAN, rot=(0.0, yaw, 0.0), emissive=0.65)

    # Towering V-Shaped Miter Steel Gates at right end (local X = +1.48, pointing upstream toward +X!)
    ang_v = _lerp(0.42, 1.48, gate_open)
    for sgn in (-1.0, 1.0):
        # Hinge anchored at concrete wall z = sgn * 0.82
        hinge_z = sgn * 0.80
        leaf_len = 0.88
        mid_x = 1.44 + math.sin(ang_v) * (leaf_len * 0.5)
        mid_z = hinge_z - sgn * math.cos(ang_v) * (leaf_len * 0.5)
        sc.add_box(_w(mid_x, -0.02, mid_z), (0.14 * s, 1.72 * s, leaf_len * s), MITER_STEEL, rot=(0.0, yaw + sgn * (math.pi * 0.5 - ang_v), 0.0), metallic=0.72, texture="cast_iron")

    # Floating container ship rising directly on top of the water surface!
    ship_y = surf_y + 0.16
    if show_ship:
        _add_container_ship_3d(sc, _w(-0.18, ship_y, 0.0), yaw=yaw, scale=0.82 * s, show_bolt_on_bow=show_bolt, t=t)

    return {
        "ship": _w(-0.18, ship_y + 0.35, 0.0),
        "gate": _w(1.56, 0.35, 0.0),
        "culvert": _w(0.0, -1.02, 0.38),
        "water": _w(0.0, surf_y, 0.45),
    }


@register_scene("ep20_panama_canal_locks")
class PanamaCanalLocksScene(EpisodeScene):
    """10-beat Cinema 3D Panama Canal Gravity Locks episode with 4-stop Rack Focus, Container Ship, Miter Gate Arch & 85 FT Gauge."""

    slug = "ep20_panama_canal_locks"
    episode_id = "ep20"

    def __init__(self) -> None:
        self.brand: BrandConfig | None = None
        self.script: EpisodeScript | None = None
        self.palette: Palette | None = None
        self.bg_studio_bgr: np.ndarray | None = None
        self.bg_water_bgr: np.ndarray | None = None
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
        self.bg_water_bgr = cv2.cvtColor(np.array(build_stage_background(w, h, self.palette, spot_color=self.palette.amber)), cv2.COLOR_RGB2BGR)
        self.bg_safe_bgr = cv2.cvtColor(np.array(build_stage_background(w, h, self.palette, spot_color=self.palette.emerald)), cv2.COLOR_RGB2BGR)
        self.font_black = str(brand.visual_style.resolve_font_path("primary"))
        self.font_bold = str(brand.visual_style.resolve_font_path("secondary"))
        self.beat_map = {b.id: (b.camera_preset, b.scene_key) for b in script.beats}
        self.beat_index = {b.id: idx for idx, b in enumerate(script.beats)}

    def render_cover_hero(self, img: Image.Image, draw: ImageDraw.ImageDraw, is_cover: bool = True) -> None:
        assert self.palette is not None and self.bg_studio_bgr is not None
        cam = Camera3D(eye=(-0.35, 0.72, 7.85 if is_cover else 6.65), target=(0.05, -0.05, 0.0), fov_deg=41.0, cy_offset=20.0)
        sc = Scene3D(cam)
        sc.add_floor_grid(y_level=-1.75, span=10.0, step=1.0, rgb=(34, 72, 126), t=2.0, particles=True)
        _add_panama_lock_chamber_3d(sc, (0.05, -0.10, 0.0), water_lvl=0.78, gate_open=0.0, show_culverts=True, culvert_flow=0.95, show_ship=True, show_bolt=False, t=1.6, yaw=-0.42, scale=0.92)
        bgr = sc.render_to_bgr(self.bg_studio_bgr, focus_depth=cam.depth_of((0.05, 0.0, 0.0)), dof_strength=0.45, dof_range=1.9, vignette=0.22, depth_haze=0.12)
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
        assert self.bg_water_bgr is not None and self.bg_safe_bgr is not None
        p = self.palette
        _, scene_key = self.beat_map.get(beat_id, ("ISO_WIDE", "panama_ship_lock_hero"))
        b_idx = self.beat_index.get(beat_id, 0)
        overall_progress = (b_idx + beat_progress) / max(1.0, float(len(self.beat_index)))

        telemetry_cfg: dict[str, tuple[str, str, str, bool, str, str, int, str | None]] = {
            "panama_ship_lock_hero": ("LIVE", "LIFT", "85 FT UP", False, "info", "info", 0, None),
            "three_step_water_staircase": ("3 STEPS", "PUMPS", "0 WATTS", False, "info", "info", 1, "WATER STAIRCASE"),
            "canal_lock_exploded_3plane": ("CUTAWAY", "FLOW", "GRAVITY", False, "info", "info", 2, "WHAT'S INSIDE?"),
            "gatun_lake_gravity_reservoir": ("SUMMIT", "LAKE", "+85 FT", False, "info", "info", 2, "RAINWATER GRAVITY BATTERY"),
            "culvert_tunnels_gravity_fill": ("FILLING", "WATER", "52M GAL", False, "info", "info", 3, "FLOOR TUNNELS LIFT SHIP"),
            "miter_gate_self_sealing_arch": ("70 FT", "GATES", "V-ANGLE", True, "attn", "attn", 3, "WHY DO GATES HOLD?"),
            "miter_arch_wedge_climax": ("ARCH", "SEAL", "WEDGED!", True, "safe", "safe", 4, "WATER WEDGES GATES SHUT!"),
            "ship_glides_summit_lake": ("SUMMIT", "HEIGHT", "85 FT", False, "safe", "safe", 4, "3 STEPS TO THE SUMMIT"),
            "zero_pump_gravity_comparison": ("VERDICT", "PUMPS", "0 WATTS", False, "safe", "safe", 4, "100% GRAVITY POWERED"),
            "verdict_cta_card": ("VERDICT", "PUMPS", "0 WATTS", False, "safe", "safe", 4, None),
        }
        spd_lbl, m_lbl, m_val, is_slow, hud_status, plaque_status, step_num, plaque_txt = telemetry_cfg.get(
            scene_key, ("LIVE", "LIFT", "85 FT UP", False, "info", "info", 0, None)
        )

        bg = self.bg_studio_bgr
        if scene_key in ("miter_gate_self_sealing_arch",):
            bg = self.bg_water_bgr
        elif scene_key in ("miter_arch_wedge_climax", "ship_glides_summit_lake", "zero_pump_gravity_comparison", "verdict_cta_card"):
            bg = self.bg_safe_bgr

        focus_depth: float | None = None
        dof_strength = 0.0
        dof_range = 1.24
        dof_bokeh_boost = 0.42
        vignette = 0.22
        depth_haze = 0.14

        cam = Camera3D(eye=(0.0, 0.55, 7.6), target=(0.0, -0.10, 0.0), fov_deg=41.0, cy_offset=42.0)
        sc = Scene3D(cam)
        labels_to_draw: list[tuple[str, int, int, tuple[int, int, int], tuple[int, int] | None]] = []
        gauge_spec: tuple[int, int, int, float, str, str, bool] | None = None

        # BEAT 1: HERO — Fluid BOLT + Valve Wheel Bollard -> Dolly-Rack -> Rising 100,000-Ton Cargo Ship!
        if scene_key == "panama_ship_lock_hero":
            bp = beat_progress
            rise_f = smootherstep(0.18, 0.85, bp)
            pull_f = smootherstep(0.32, 0.68, bp)
            cam = Camera3D(
                eye=(_lerp(-0.96, 0.35, pull_f), _lerp(0.34, 0.72, pull_f), _lerp(6.85, 5.90, pull_f)),
                target=(_lerp(-0.36, 0.42, pull_f), -0.12, _lerp(1.45, -1.30, pull_f)),
                fov_deg=41.0,
                cy_offset=42.0,
            )
            sc = Scene3D(cam)
            sc.add_floor_grid(y_level=-1.68, span=10.0, step=1.0, rgb=(34, 72, 126), t=t, particles=True)

            # Foreground steel gravity-valve wheel pedestal (x >= -0.08, 1.2 units clear of BOLT on left!)
            valve_pt = (0.08, -0.62, 2.20)
            sc.add_cylinder((valve_pt[0], -1.68, valve_pt[2]), (valve_pt[0], -0.65, valve_pt[2]), 0.14, 0.12, CONCRETE_DARK, segments=14, metallic=0.45)
            sc.add_torus(valve_pt, 0.34, 0.055, AMBER, rot=(0.45, t * 2.5, 0.0), major_segments=18, minor_segments=8, metallic=0.84)

            # Background-Right: Concrete Lock Chamber with rising water & 100,000-ton container ship!
            pts = _add_panama_lock_chamber_3d(sc, (0.45, -0.25, -1.55), water_lvl=0.18 + 0.74 * rise_f, gate_open=0.0, show_culverts=True, culvert_flow=0.85, show_ship=True, show_bolt=False, t=t, yaw=-0.38, scale=0.88)

            add_crash_test_dummy(sc, pos=(-1.24, -0.88, 1.92), scale=0.66, yaw=0.64, pose="inspect_lean", pose_to="point_right", pose_blend=pull_f, emotion="curious" if pull_f < 0.5 else "relief", t=t, show_legs=True, look_yaw=_lerp(0.28, 0.48, pull_f))

            focus_depth = _lerp(cam.depth_of(valve_pt), cam.depth_of(pts["ship"]), pull_f)
            dof_strength = 0.96
            dof_range = 1.18

            if pull_f < 0.30 and bp > 0.12:
                u, v, _, _ = cam.project_point(valve_pt)
                labels_to_draw.append(("GRAVITY VALVE ONLY", int(u) + 95, int(v) - 185, AMBER, (int(u), int(v))))
            elif pull_f > 0.72:
                u, v, _, _ = cam.project_point(pts["ship"])
                labels_to_draw.append(("100,000-TON SHIP RISES!", int(u) - 120, int(v) - 185, CYAN, (int(u), int(v))))

        # BEAT 2: 3-STEP WATER STAIRCASE UP TO 85 FT (Container Ship + BOLT on Bow!)
        elif scene_key == "three_step_water_staircase":
            bp = beat_progress
            cam = Camera3D(eye=(-0.45 + 0.95 * bp, 1.35, 7.65), target=(0.05, 0.05, 0.0), fov_deg=41.0, cy_offset=42.0)
            sc = Scene3D(cam)
            sc.add_floor_grid(y_level=-1.95, span=12.0, step=1.0, rgb=(34, 72, 126), t=t, particles=True)
            # Three ascending concrete lock steps (Left = Sea Level 0 ft, Center = +42 ft, Right = Summit +85 ft!)
            for si, (sx, sy, wh) in enumerate(((-1.75, -1.25, 0.55), (0.0, -0.68, 0.85), (1.75, -0.10, 1.15))):
                sc.add_box((sx, sy - 0.55, 0.0), (1.68, 0.55 + si * 0.55, 1.85), CONCRETE, metallic=0.14, texture="concrete")
                sc.add_box((sx, sy + wh * 0.45, 0.0), (1.58, wh, 1.48), WATER_TEAL, alpha=0.46, metallic=0.35)
                sc.add_box((sx + 0.82, sy + wh * 0.42, 0.0), (0.12, wh + 0.35, 1.56), MITER_STEEL, metallic=0.72)
            # Ship sitting in step 2 climbing up with BOLT waving on bow (`show_legs=True`!)
            ship_x = _lerp(-1.45, 1.45, smootherstep(0.10, 0.90, bp))
            ship_y = _lerp(-0.62, 0.65, smootherstep(0.10, 0.90, bp))
            _add_container_ship_3d(sc, (ship_x, ship_y, 0.0), yaw=0.0, scale=0.62, show_bolt_on_bow=True, t=t)
            sc.add_arrow_3d((-1.45, 0.35, 0.55), (1.55, 1.38, 0.55), CYAN, shaft_r=0.055, head_r=0.15)
            focus_depth = cam.depth_of((ship_x, ship_y, 0.0))
            dof_strength = 0.72
            dof_range = 1.55
            u, v, _, _ = cam.project_point((0.15, 0.95, 0.55))
            labels_to_draw.append(("3-STEP WATER STAIRCASE (+85 FT)", 455, 520, CYAN, (int(u), int(v))))

        # BEAT 3: 3-PLANE EXPLODED LOCK MECHANISM (Wrap-Around Camera-Follows-Focus Orbit!)
        elif scene_key == "canal_lock_exploded_3plane":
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

            # Rear Station: Underground Concrete Gravity Culverts
            sc.add_ground_shadow((rear_pt[0], -1.94, rear_pt[2]), 0.96, 0.96, opacity=0.45)
            sc.add_box(_ax(rear_z, 0, -0.25, 0), (1.75, 0.65, 1.05), CONCRETE, rot=(0.0, ax_yaw, 0.0), metallic=0.14, texture="concrete")
            sc.add_cylinder(_ax(rear_z, -0.88, -0.25, 0.18), _ax(rear_z, 0.88, -0.25, 0.18), 0.22, 0.22, CYAN, segments=16, emissive=0.55)
            sc.add_cylinder(_ax(rear_z, 0, -0.15, 0.18), _ax(rear_z, 0, 0.35, 0.18), 0.16, 0.16, CYAN, segments=14, emissive=0.62)

            # Center Station: Sliding Steel Tainter Culvert Valve Gate
            sc.add_ground_shadow((mid_pt[0], -1.94, mid_pt[2]), 1.00, 1.00, opacity=0.52)
            lift_v = 0.25 * math.sin(t * 2.8)
            sc.add_box(_ax(mid_z, -0.62, 0, 0), (0.14, 1.55, 0.36), CONCRETE_DARK, rot=(0.0, ax_yaw, 0.0))
            sc.add_box(_ax(mid_z, 0.62, 0, 0), (0.14, 1.55, 0.36), CONCRETE_DARK, rot=(0.0, ax_yaw, 0.0))
            sc.add_box(_ax(mid_z, 0, lift_v, 0), (1.12, 0.86, 0.20), AMBER, rot=(0.0, ax_yaw, 0.0), metallic=0.80)
            sc.add_cylinder(_ax(mid_z, 0, lift_v + 0.42, 0), _ax(mid_z, 0, 1.15, 0), 0.08, 0.08, STEEL_BRIGHT, segments=12, metallic=0.92)

            # Front Station: Towering Twin V-Shaped Miter Steel Gates
            sc.add_ground_shadow((front_pt[0], -1.94, front_pt[2]), 0.94, 0.94, opacity=0.45)
            sc.add_box(_ax(front_z, -0.46, 0, 0.18), (0.95, 1.55, 0.16), MITER_STEEL, rot=(0.0, ax_yaw + 0.38, 0.0), metallic=0.76, texture="cast_iron")
            sc.add_box(_ax(front_z, 0.46, 0, 0.18), (0.95, 1.55, 0.16), MITER_STEEL, rot=(0.0, ax_yaw - 0.38, 0.0), metallic=0.76, texture="cast_iron")

            focus_depth = _lerp(_lerp(cam.depth_of(front_pt), cam.depth_of(mid_pt), p1), cam.depth_of(rear_pt), p2)
            dof_strength = 0.96
            dof_range = 1.12
            vignette = 0.24

            if p1 < 0.30:
                u, v, _, _ = cam.project_point((front_pt[0] + 0.30, front_pt[1] + 0.72, front_pt[2]))
                labels_to_draw.append(("V-SHAPED MITER GATES", int(u) - 90, int(v) - 185, STEEL_BRIGHT, (int(u), int(v))))
            elif p1 > 0.70 and p2 < 0.30:
                u, v, _, _ = cam.project_point((mid_pt[0], mid_pt[1] + 0.75, mid_pt[2]))
                labels_to_draw.append(("TAINTER CULVERT VALVES", int(u) - 100, int(v) - 205, AMBER, (int(u), int(v))))
            elif p2 > 0.70:
                u, v, _, _ = cam.project_point(_ax(rear_z, 0, 0.35, 0.18))
                labels_to_draw.append(("GRAVITY FLOOR CULVERTS", int(u) - 60, int(v) - 165, CYAN, (int(u), int(v))))

        # BEAT 4: GATUN LAKE GRAVITY BATTERY (+85 FT RAINFOREST RESERVOIR!)
        elif scene_key == "gatun_lake_gravity_reservoir":
            pull_f = smootherstep(0.28, 0.68, beat_progress)
            cam = Camera3D(
                eye=(_lerp(-0.95, 0.75, pull_f), _lerp(1.25, 0.68, pull_f), 7.25),
                target=(_lerp(-0.85, 0.75, pull_f), _lerp(0.45, -0.35, pull_f), 0.0),
                fov_deg=41.0,
                cy_offset=42.0,
            )
            sc = Scene3D(cam)
            sc.add_floor_grid(y_level=-1.95, span=12.0, step=1.0, rgb=(34, 72, 126), t=t, particles=True)
            # Elevated Gatun Lake basin on LEFT (+85 ft) flanked by lush green rainforest hills
            lake_pt = (-1.25, 0.78, 0.25)
            sc.add_box((-1.35, -0.25, -0.25), (2.25, 1.85, 2.20), JUNGLE_GREEN, metallic=0.10, texture="matte")
            sc.add_box(lake_pt, (1.85, 0.42, 1.58), WATER_TEAL, alpha=0.50, metallic=0.40)
            # Gravity drop conduit down into lower concrete lock chamber on RIGHT!
            lock_pt = (1.15, -0.78, -0.25)
            sc.add_tube_3d([(-0.42, 0.65, 0.25), (0.18, 0.05, 0.05), (0.65, -0.95, -0.15), (1.15, -0.95, -0.15)], radius=0.14, rgb=CYAN, segments=12, emissive=0.55)
            sc.add_arrow_3d((-0.25, 0.68, 0.48), (0.65, -0.58, 0.22), CYAN, shaft_r=0.06, head_r=0.15)
            sc.add_box((1.25, -1.15, -0.25), (1.85, 0.72, 1.75), CONCRETE, metallic=0.14, texture="concrete")
            sc.add_box((1.25, -0.62, -0.25), (1.65, 0.55, 1.40), WATER_TEAL, alpha=0.46)

            focus_depth = _lerp(cam.depth_of(lake_pt), cam.depth_of(lock_pt), pull_f)
            dof_strength = 0.88
            dof_range = 1.32
            if pull_f < 0.45:
                u, v, _, _ = cam.project_point(lake_pt)
                labels_to_draw.append(("GATUN LAKE (+85 FT BATTERY)", 415, 520, EMERALD, (int(u), int(v))))
            else:
                u, v, _, _ = cam.project_point((0.25, 0.05, 0.35))
                labels_to_draw.append(("PURE GRAVITY DOWNFLOW", 515, 520, CYAN, (int(u), int(v))))

        # BEAT 5: FLOOR CULVERTS FILLING 52M GALLONS -> SHIP RISES + BIG r=130 ELEVATION GAUGE!
        elif scene_key == "culvert_tunnels_gravity_fill":
            fill_f = smootherstep(0.10, 0.86, beat_progress)
            ft_val = int(round(_lerp(0.0, 85.0, fill_f)))
            m_val = f"+{ft_val} FT"
            cam = Camera3D(eye=(0.0, 0.55, 7.25), target=(0.0, -0.78, 0.0), fov_deg=41.0, cy_offset=10.0)
            sc = Scene3D(cam)
            sc.add_floor_grid(y_level=-1.75, span=10.0, step=1.0, rgb=(34, 72, 126), t=t, particles=True)
            pts = _add_panama_lock_chamber_3d(sc, (0.0, 0.22, 0.0), water_lvl=fill_f, gate_open=0.0, show_culverts=True, culvert_flow=1.0, show_ship=True, show_bolt=False, t=t, yaw=-0.22, scale=0.92)
            focus_depth = cam.depth_of(pts["ship"])
            dof_strength = 0.74
            dof_range = 1.48
            u, v, _, _ = cam.project_point(pts["culvert"])
            labels_to_draw.append(("GRAVITY FLOOR TUNNELS", 625, 1145, CYAN, (int(u), int(v))))
            gauge_spec = (205, 1215, 130, ft_val / 85.0, "ELEVATION", f"{ft_val} FT", True)

        # BEAT 6: MITER GATES V-ANGLE UNDER HUGE WATER PRESSURE (Escalation!)
        elif scene_key == "miter_gate_self_sealing_arch":
            cam = Camera3D(eye=(0.0, 2.35, 5.45), target=(0.0, -0.15, 0.0), fov_deg=41.0, cy_offset=42.0)
            sc = Scene3D(cam)
            sc.add_floor_grid(y_level=-1.95, span=10.0, step=1.0, rgb=(42, 74, 128), t=t, particles=True)
            # Massive side concrete lock walls + deep high water upstream (top) pushing V-shaped miter gates!
            sc.add_box((-1.65, 0.0, 0.0), (0.68, 1.85, 3.80), CONCRETE, metallic=0.14, texture="concrete")
            sc.add_box((1.65, 0.0, 0.0), (0.68, 1.85, 3.80), CONCRETE, metallic=0.14, texture="concrete")
            sc.add_box((0.0, -0.10, -1.15), (2.62, 1.42, 1.65), WATER_TEAL, alpha=0.48, metallic=0.35)
            # Twin V-shaped steel miter gates meeting at upstream apex (0.0, 0.0, -0.35)!
            sc.add_box((-0.68, 0.05, 0.02), (1.48, 1.72, 0.20), MITER_STEEL, rot=(0.0, -0.45, 0.0), metallic=0.78, texture="cast_iron")
            sc.add_box((0.68, 0.05, 0.02), (1.48, 1.72, 0.20), MITER_STEEL, rot=(0.0, 0.45, 0.0), metallic=0.78, texture="cast_iron")
            # Heavy upstream water force arrows pushing down onto the V-gates
            for ax in (-0.65, 0.0, 0.65):
                sc.add_arrow_3d((ax, 0.78, -1.55), (ax, 0.78, -0.45), AMBER, shaft_r=0.062, head_r=0.15)
            focus_depth = cam.depth_of((0.0, 0.25, -0.18))
            dof_strength = 0.84
            dof_range = 1.28
            u, v, _, _ = cam.project_point((0.0, 0.78, -0.35))
            labels_to_draw.append(("MILLIONS OF TONS PUSHING!", 455, 520, AMBER, (int(u), int(v))))

        # BEAT 7: CLIMAX — ROMAN ARCH WEDGE FORCE SEALS GATES TIGHTER -> EQUALIZE & OPEN!
        elif scene_key == "miter_arch_wedge_climax":
            bp = beat_progress
            eq_f = smootherstep(0.55, 0.88, bp)
            open_f = smootherstep(0.76, 0.98, bp)
            cam = Camera3D(eye=(0.0, 2.55, 5.25), target=(0.0, -0.10, 0.0), fov_deg=41.0, cy_offset=42.0)
            sc = Scene3D(cam)
            sc.add_floor_grid(y_level=-1.95, span=10.0, step=1.0, rgb=(34, 72, 126), t=t, particles=True)
            sc.add_box((-1.65, 0.0, 0.0), (0.68, 1.85, 3.80), CONCRETE, metallic=0.14, texture="concrete")
            sc.add_box((1.65, 0.0, 0.0), (0.68, 1.85, 3.80), CONCRETE, metallic=0.14, texture="concrete")
            sc.add_box((0.0, -0.10, -1.15), (2.62, 1.42, 1.65), WATER_TEAL, alpha=0.48)
            # Downstream water rising to equalize!
            if eq_f > 0.05:
                sc.add_box((0.0, -0.78 + 0.68 * eq_f, 1.05), (2.62, 0.25 + 1.15 * eq_f, 1.55), WATER_TEAL, alpha=0.46)

            # Twin V-gates wedged tight, then smoothly opening when levels equalize!
            ang_g = _lerp(0.45, 1.48, open_f)
            for sgn in (-1.0, 1.0):
                hx = sgn * 1.32
                mx = hx - sgn * math.cos(ang_g) * 0.74
                mz = 0.34 - math.sin(ang_g) * 0.74
                sc.add_box((mx, 0.05, mz), (1.48, 1.72, 0.20), EMERALD if open_f < 0.2 else MITER_STEEL, rot=(0.0, sgn * ang_g, 0.0), metallic=0.78, emissive=0.25 if open_f < 0.2 else 0.0)
            if open_f < 0.25:
                # Diagonal Roman-Arch wedge compression arrows driving gate into concrete walls!
                sc.add_arrow_3d((0.0, 0.85, -0.25), (-1.28, 0.85, 0.36), EMERALD, shaft_r=0.068, head_r=0.16)
                sc.add_arrow_3d((0.0, 0.85, -0.25), (1.28, 0.85, 0.36), EMERALD, shaft_r=0.068, head_r=0.16)
            focus_depth = cam.depth_of((0.0, 0.45, 0.0))
            dof_strength = 0.86
            dof_range = 1.24
            u, v, _, _ = cam.project_point((0.0, 0.85, -0.25))
            lbl = "EQUALIZED -> GATES OPEN!" if open_f > 0.35 else "ROMAN ARCH WEDGES TIGHTER!"
            labels_to_draw.append((lbl, 455, 520, EMERALD, (int(u), int(v))))

        # BEAT 8: SHIP GLIDES ACROSS 85 FT SUMMIT LAKE (BOLT on Bow + BIG r=130 Gauge!)
        elif scene_key == "ship_glides_summit_lake":
            glide_f = smootherstep(0.08, 0.92, beat_progress)
            cam = Camera3D(eye=(-0.45 + 0.90 * glide_f, 0.82, 7.25), target=(0.0, -0.68, 0.0), fov_deg=41.0, cy_offset=10.0)
            sc = Scene3D(cam)
            sc.add_floor_grid(y_level=-1.82, span=12.0, step=1.0, rgb=(34, 72, 126), t=t, particles=True)
            _add_panama_lock_chamber_3d(sc, (-0.15, 0.22, 0.0), water_lvl=1.0, gate_open=1.0, show_culverts=False, show_ship=False, t=t, yaw=-0.22, scale=0.90)
            _add_container_ship_3d(sc, (_lerp(-0.45, 1.05, glide_f), 0.90, _lerp(0.10, -0.25, glide_f)), yaw=-0.22, scale=0.80, show_bolt_on_bow=True, t=t)
            focus_depth = cam.depth_of((_lerp(-0.45, 1.05, glide_f), 0.90, 0.0))
            dof_strength = 0.74
            dof_range = 1.48
            gauge_spec = (205, 1215, 130, 1.0, "SUMMIT LEVEL", "85 FT", True)

        # BEAT 9: ZERO PUMPS GRAVITY COMPARISON BARS (H-10 & H-11!)
        elif scene_key == "zero_pump_gravity_comparison":
            cam = Camera3D(eye=(0.35 * math.sin(t * 0.7), 0.55, 8.8), target=(0.0, -1.25, 0.0), fov_deg=41.0, cy_offset=0.0)
            sc = Scene3D(cam)
            sc.add_floor_grid(y_level=-1.75, span=10.0, step=1.0, rgb=(34, 72, 126), t=t, particles=True)
            _add_container_ship_3d(sc, (0.55, -0.10, -0.35), yaw=-0.42, scale=0.82, show_bolt_on_bow=False, t=t)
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

        if scene_key == "zero_pump_gravity_comparison" and beat_progress >= 0.20:
            reveal_p = clamp((beat_progress - 0.20) / 0.45)
            draw_comparison_bars(
                draw,
                x0=68,
                y0=1025,
                width=784,
                height=315,
                items=[
                    ("WATER MOVED / SHIP", "52M GAL", 1.0, SEMANTIC_TOKENS["info"]),
                    ("GRAVITY LIFT HEIGHT", "85 FT UP", 1.0, SEMANTIC_TOKENS["safe"]),
                    ("ELECTRIC PUMPS USED", "0 WATTS", 0.0, SEMANTIC_TOKENS["safe"]),
                ],
                progress=reveal_p,
                palette=p,
                font_path=self.font_black,
            )

        elif scene_key == "verdict_cta_card":
            draw_diegetic_follow_sign(draw, t, p, self.font_black, self.font_bold, x0=380, y0=415, width=470, height=465)
            draw_comment_prompt_card(draw, question="CROSS ON THE SHIP'S BOW?", palette=p, font_black=self.font_black, font_bold=self.font_bold, y0=945, prompt="ANSWER IN THE COMMENTS", x0=365, x1=852)
