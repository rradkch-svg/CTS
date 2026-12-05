"""Episode 27 (A): How Cars Idle in Gear WITHOUT Stalling — Engine v4.2.1 + BOLT v5.2 Sculpted Torso, 2-Bone Hand IK Turbine Hold, Coaxial Impeller-Stator-Turbine Cutaway & 2X Torque Gauge."""

from __future__ import annotations

import math

import cv2
import numpy as np
from PIL import Image, ImageDraw

from cts_factory.config import AudioTimeline, BrandConfig, EpisodeScript
from cts_factory.engine.dummy import add_crash_test_dummy
from cts_factory.engine.materials import Palette, build_stage_background
from cts_factory.engine.motion import spring_step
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

HOUSING_DARK = (46, 56, 70)
STEEL_BRIGHT = (212, 226, 240)
STEEL_MID = (128, 144, 166)
IMPELLER_RED = (224, 62, 68)
STATOR_GOLD = (242, 188, 52)
TURBINE_CYAN = (46, 186, 232)
ATF_FLUID = (255, 118, 54)
CYAN = (0, 212, 255)
EMERALD = (46, 229, 139)
DANGER = (255, 46, 76)
AMBER = (255, 176, 32)


def _lerp(a: float, b: float, f: float) -> float:
    return a + (b - a) * f


def _add_torque_converter_assembly(
    sc: Scene3D,
    center: tuple[float, float, float],
    *,
    imp_ang: float,
    turb_ang: float,
    stator_ang: float = 0.0,
    explode: float = 0.0,
    fluid_intensity: float = 0.7,
    stator_glow: float = 0.0,
    lockup: float = 0.0,
    show_housing: bool = True,
    yaw: float = -0.26,
    scale: float = 1.0,
) -> dict[str, tuple[float, float, float]]:
    """Precision 3D cutaway automatic transmission torque converter: engine impeller, center stator, gearbox turbine, toroidal ATF droplets & lockup clutch."""
    c = np.array(center, dtype=np.float32)
    R = rot_matrix(0.0, yaw, 0.0)
    s = scale

    def _w(lx: float, ly: float, lz: float) -> tuple[float, float, float]:
        return tuple((c + R @ np.array([lx * s, ly * s, lz * s], dtype=np.float32)).tolist())

    # Outer donut bellhousing shell (open front 180 deg cutaway!)
    if show_housing and explode < 0.2:
        sc.add_torus(_w(0.0, 0.0, 0.0), 1.05 * s, 0.14 * s, HOUSING_DARK, rot=(0.0, yaw + math.pi * 0.5, 0.0), major_segments=24, minor_segments=8, metallic=0.68)

    # Engine input shaft (left) & Gearbox output shaft (right)
    ix = -0.56 - explode * 0.85
    tx = 0.56 + explode * 0.85
    sc.add_cylinder(_w(ix - 0.88, 0.0, 0.0), _w(ix + 0.12, 0.0, 0.0), 0.16 * s, 0.16 * s, STEEL_BRIGHT, segments=14, metallic=0.90)
    sc.add_cylinder(_w(tx - 0.12, 0.0, 0.0), _w(tx + 0.88, 0.0, 0.0), 0.16 * s, 0.16 * s, STEEL_BRIGHT, segments=14, metallic=0.90)

    # 1. ENGINE IMPELLER PUMP (Left — 12 radial crimson/steel vanes)
    imp_col = EMERALD if lockup > 0.65 else IMPELLER_RED
    sc.add_cylinder(_w(ix - 0.14, 0.0, 0.0), _w(ix + 0.08, 0.0, 0.0), 0.84 * s, 0.84 * s, HOUSING_DARK, segments=22, metallic=0.72)
    for k in range(12):
        a = imp_ang + k * (math.tau / 12.0)
        sc.add_box(_w(ix + 0.16, math.sin(a) * 0.56, math.cos(a) * 0.56), (0.24 * s, 0.08 * s, 0.42 * s), imp_col, rot=(a + 0.25, yaw, 0.0), metallic=0.76, emissive=0.25 * lockup)

    # 2. CENTER STATOR REACTOR (Middle — 10 angled golden-brass vanes on one-way sprag hub!)
    st_col = AMBER if stator_glow > 0.4 else STATOR_GOLD
    sc.add_cylinder(_w(-0.14, 0.0, 0.0), _w(0.14, 0.0, 0.0), 0.24 * s, 0.24 * s, STEEL_MID, segments=16, metallic=0.86)
    for k in range(10):
        a = stator_ang + k * (math.tau / 10.0)
        sc.add_box(_w(0.0, math.sin(a) * 0.44, math.cos(a) * 0.44), (0.22 * s, 0.08 * s, 0.28 * s), st_col, rot=(a - 0.45, yaw, 0.0), metallic=0.88, emissive=0.45 * stator_glow)

    # 3. GEARBOX TURBINE WHEEL (Right — 12 opposing cyan/steel blades!)
    turb_col = EMERALD if lockup > 0.65 else TURBINE_CYAN
    sc.add_cylinder(_w(tx - 0.08, 0.0, 0.0), _w(tx + 0.14, 0.0, 0.0), 0.84 * s, 0.84 * s, HOUSING_DARK, segments=22, metallic=0.72)
    for k in range(12):
        a = turb_ang + k * (math.tau / 12.0)
        sc.add_box(_w(tx - 0.16, math.sin(a) * 0.56, math.cos(a) * 0.56), (0.24 * s, 0.08 * s, 0.42 * s), turb_col, rot=(a - 0.25, yaw, 0.0), metallic=0.78, emissive=0.25 * lockup)

    # Internal Friction Lockup Clutch Ring (slides into mechanical engagement when lockup > 0.05!)
    if lockup > 0.05:
        cl_x = _lerp(tx - 0.24, ix + 0.28, lockup)
        sc.add_torus(_w(cl_x, 0.0, 0.0), 0.72 * s, 0.068 * s, EMERALD if lockup > 0.55 else AMBER, rot=(0.0, yaw + math.pi * 0.5, 0.0), major_segments=20, minor_segments=6, metallic=0.84, emissive=0.55 * lockup, bloom=True)

    # Orbiting Toroidal ATF Hydraulic Fluid Vortex Droplets bridging Impeller -> Turbine -> Stator!
    if fluid_intensity > 0.08 and explode < 0.25:
        for k in range(14):
            ph = (imp_ang * 0.45 + k * (math.tau / 14.0)) % math.tau
            ring_a = k * (math.tau / 7.0) + imp_ang * 0.35
            fx = math.cos(ph) * 0.38
            fr = 0.62 + math.sin(ph) * 0.22
            sc.add_sphere(_w(fx, math.sin(ring_a) * fr, math.cos(ring_a) * fr), (0.062 + 0.025 * fluid_intensity) * s, ATF_FLUID if stator_glow < 0.4 else AMBER, emissive=0.68 * fluid_intensity, bloom=True)

    # Ergonomic brake grip tab on turbine rim (for BOLT Beat 2 2-bone IK hold!)
    turb_grip = _w(tx + 0.24, 0.42, 0.62)
    sc.add_sphere(turb_grip, 0.085 * s, AMBER, metallic=0.72)

    return {
        "impeller": _w(ix, 0.0, 0.0),
        "stator": _w(0.0, 0.0, 0.0),
        "turbine": _w(tx, 0.0, 0.0),
        "turbine_grip": turb_grip,
    }


@register_scene("ep27_torque_converter_idle")
class TorqueConverterIdleScene(EpisodeScene):
    """10-beat Engine v4.2.1 + BOLT v5.2 Automotive Torque Converter episode with 2-bone IK turbine hold & 2X torque boost gauge."""

    slug = "ep27_torque_converter_idle"
    episode_id = "ep27"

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
        assert self.palette is not None and self.bg_studio_bgr is not None
        cam = Camera3D(eye=(-0.15, 0.42, 6.25 if is_cover else 5.45), target=(0.0, -0.05, 0.0), fov_deg=41.0, cy_offset=20.0)
        sc = Scene3D(cam)
        sc.add_floor_grid(y_level=-1.68, span=11.0, step=1.0, rgb=(34, 72, 126), t=1.6, particles=True)
        pts = _add_torque_converter_assembly(sc, (0.0, -0.04, 0.0), imp_ang=1.4, turb_ang=0.2, fluid_intensity=1.0, stator_glow=0.85, yaw=-0.30, scale=1.12)
        bgr = sc.render_to_bgr(self.bg_studio_bgr, focus_depth=cam.depth_of(pts["stator"]), dof_strength=0.35, dof_range=1.9, vignette=0.22, depth_haze=0.12)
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
        _, scene_key = self.beat_map.get(beat_id, ("ISO_WIDE", "torque_converter_fluid_hero"))
        b_idx = self.beat_index.get(beat_id, 0)
        overall_progress = (b_idx + beat_progress) / max(1.0, float(len(self.beat_index)))

        telemetry_cfg: dict[str, tuple[str, str, str, bool, str, str, int, str | None]] = {
            "torque_converter_fluid_hero": ("IN DRIVE", "WHEELS", "0 RPM IDLE", False, "info", "info", 0, None),
            "bolt_holds_turbine_at_idle": ("TWO FANS", "LINK", "FLUID ONLY", False, "info", "info", 1, "NOTHING SOLID CONNECTS THEM"),
            "converter_parts_exploded_3plane": ("CUTAWAY", "WHEELS", "3 STAGES", False, "info", "info", 2, "WHAT'S INSIDE?"),
            "idle_fluid_slip_zero_stall": ("RED LIGHT", "ENGINE", "700 RPM", False, "info", "info", 2, "GENTLE OIL SLIPS PAST TURBINE"),
            "fluid_vortex_drives_turbine": ("LAUNCH", "VORTEX", "OIL DRIVES!", True, "attn", "attn", 3, "CENTRIFUGAL VORTEX SPINS WHEELS"),
            "stator_multiplies_launch_torque": ("STATOR", "TORQUE", "2.1X BOOST!", True, "attn", "attn", 3, "STATOR DOUBLES LAUNCH TORQUE!"),
            "lockup_clutch_engages_macro": ("HIGHWAY", "CLUTCH", "LOCKING UP", True, "info", "info", 4, "LOCKUP CLUTCH STOPS SLIP"),
            "converter_direct_lock_climax": ("100% LOCK", "DRIVE", "ZERO WASTE!", True, "safe", "safe", 4, "SOLID DIRECT DRIVE AT CRUISE!"),
            "converter_comparison_bars": ("VERDICT", "STALL", "0% STALL", False, "safe", "safe", 4, "ZERO CLUTCH PEDAL NEEDED"),
            "verdict_cta_card": ("VERDICT", "STALL", "0% STALL", False, "safe", "safe", 4, None),
        }
        spd_lbl, m_lbl, m_val, is_slow, hud_status, plaque_status, step_num, plaque_txt = telemetry_cfg.get(
            scene_key, ("IN DRIVE", "WHEELS", "0 RPM IDLE", False, "info", "info", 0, None)
        )

        bg = self.bg_studio_bgr
        if scene_key in ("fluid_vortex_drives_turbine", "stator_multiplies_launch_torque"):
            bg = self.bg_alert_bgr
        elif scene_key in ("converter_direct_lock_climax", "converter_comparison_bars", "verdict_cta_card"):
            bg = self.bg_safe_bgr

        focus_depth: float | None = None
        dof_strength = 0.0
        dof_range = 1.24
        dof_bokeh_boost = 0.40
        vignette = 0.22
        depth_haze = 0.13

        cam = Camera3D(eye=(0.0, 0.45, 6.4), target=(0.0, -0.05, 0.0), fov_deg=41.0, cy_offset=42.0)
        sc = Scene3D(cam)
        labels_to_draw: list[tuple[str, int, int, tuple[int, int, int], tuple[int, int] | None]] = []
        gauge_spec: tuple[int, int, int, float, str, str, bool] | None = None

        # BEAT 1: SHARP FRAME 0 HERO (dof<=0.45 at t=0!) — Spinning Engine Impeller + Stopped Turbine + Glowing Oil Coupling!
        if scene_key == "torque_converter_fluid_hero":
            bp = beat_progress
            cam = Camera3D(eye=(0.25 * math.sin(bp * 2.0), 0.42, 6.25), target=(0.0, -0.08, 0.0), fov_deg=41.0, cy_offset=42.0)
            sc = Scene3D(cam)
            sc.add_floor_grid(y_level=-1.60, span=11.0, step=1.0, rgb=(34, 72, 126), t=t, particles=True)
            pts = _add_torque_converter_assembly(sc, (0.0, -0.05, 0.0), imp_ang=t * 3.4, turb_ang=0.0, fluid_intensity=0.90, yaw=-0.30, scale=1.06)
            focus_depth = cam.depth_of(pts["stator"])
            dof_strength = _lerp(0.24, 0.72, smootherstep(0.06, 0.24, bp))
            dof_range = 1.45
            u, v, _, _ = cam.project_point(pts["stator"])
            labels_to_draw.append(("ONLY SPINNING OIL CONNECTS THEM!", 465, 560, AMBER, (int(u), int(v))))

        # BEAT 2: BOLT HOLDS TURBINE STILL WITH 2-BONE IK WHILE ENGINE IMPELLER SPINS!
        elif scene_key == "bolt_holds_turbine_at_idle":
            cam = Camera3D(eye=(0.0, 0.42, 6.85), target=(0.0, -0.18, 0.0), fov_deg=41.0, cy_offset=42.0)
            sc = Scene3D(cam)
            sc.add_floor_grid(y_level=-1.48, span=11.0, step=1.0, rgb=(34, 72, 126), t=t, particles=True)
            pts = _add_torque_converter_assembly(sc, (0.72, -0.05, 0.0), imp_ang=t * 3.6, turb_ang=0.0, fluid_intensity=0.80, yaw=-0.26, scale=0.86)
            add_crash_test_dummy(sc, pos=(-1.28, -0.50, 0.62), scale=0.74, yaw=0.48, pose="push_operate", emotion="curious", t=t, show_legs=True, r_hand_target=pts["turbine_grip"], hand_ik_weight=1.0, look_yaw=0.25)
            focus_depth = cam.depth_of(pts["turbine"])
            dof_strength = 0.72
            dof_range = 1.40
            u, v, _, _ = cam.project_point(pts["turbine"])
            labels_to_draw.append(("TURBINE STOPPED — ENGINE IDLES!", 455, 520, CYAN, (int(u), int(v))))

        # BEAT 3: 3-PLANE RACK FOCUS EXPLODED TORQUE CONVERTER (H-09: 'WHAT'S INSIDE?')
        elif scene_key == "converter_parts_exploded_3plane":
            bp = beat_progress
            sweep = smootherstep(0.05, 0.92, bp)
            cam = Camera3D(eye=(_lerp(-0.95, 0.95, sweep), 0.45, 6.45), target=(_lerp(-0.75, 0.75, sweep), -0.08, 0.0), fov_deg=41.0, cy_offset=42.0)
            sc = Scene3D(cam)
            sc.add_floor_grid(y_level=-1.65, span=12.0, step=1.0, rgb=(34, 72, 126), t=t, particles=True)
            for seg in range(12):
                x0 = -1.65 + seg * 0.28
                sc.add_line_3d((x0, -0.05, 0.0), (x0 + 0.14, -0.05, 0.0), CYAN, width=3)
            pts = _add_torque_converter_assembly(sc, (0.0, -0.05, 0.0), imp_ang=t * 2.4, turb_ang=t * 1.4, explode=0.95, fluid_intensity=0.0, show_housing=False, yaw=-0.18, scale=0.92)
            if sweep < 0.34:
                focus_depth = cam.depth_of(pts["impeller"])
                u, v, _, _ = cam.project_point(pts["impeller"])
                labels_to_draw.append(("1. ENGINE IMPELLER PUMP", 455, 520, IMPELLER_RED, (int(u), int(v))))
            elif sweep < 0.67:
                focus_depth = cam.depth_of(pts["stator"])
                u, v, _, _ = cam.project_point(pts["stator"])
                labels_to_draw.append(("2. CENTER REDIRECTING STATOR", 455, 520, STATOR_GOLD, (int(u), int(v))))
            else:
                focus_depth = cam.depth_of(pts["turbine"])
                u, v, _, _ = cam.project_point(pts["turbine"])
                labels_to_draw.append(("3. GEARBOX TURBINE WHEEL", 455, 520, TURBINE_CYAN, (int(u), int(v))))
            dof_strength = 0.88
            dof_range = 1.18

        # BEAT 4: RED-LIGHT IDLE — 700 RPM OIL SLIPS GENTLY PAST BRAKED TURBINE!
        elif scene_key == "idle_fluid_slip_zero_stall":
            cam = Camera3D(eye=(0.0, 0.35, 5.45), target=(0.0, -0.02, 0.0), fov_deg=41.0, cy_offset=42.0)
            sc = Scene3D(cam)
            sc.add_floor_grid(y_level=-1.60, span=10.0, step=1.0, rgb=(34, 72, 126), t=t, particles=True)
            pts = _add_torque_converter_assembly(sc, (0.0, 0.0, 0.0), imp_ang=t * 2.8, turb_ang=0.0, fluid_intensity=0.65, yaw=-0.24, scale=1.10)
            sc.add_arrow_3d((-0.55, 0.85, 0.42), (0.55, 0.85, 0.42), CYAN, shaft_r=0.055, head_r=0.14)
            focus_depth = cam.depth_of(pts["turbine"])
            dof_strength = 0.80
            dof_range = 1.26
            u, v, _, _ = cam.project_point(pts["turbine"])
            labels_to_draw.append(("700 RPM OIL SLIPS — ZERO STALL!", 455, 520, CYAN, (int(u), int(v))))

        # BEAT 5: HIT THE GAS — HIGH-SPEED CENTRIFUGAL OIL VORTEX LAUNCHES TURBINE!
        elif scene_key == "fluid_vortex_drives_turbine":
            bp = beat_progress
            spin_up = smootherstep(0.10, 0.90, bp)
            cam = Camera3D(eye=(_lerp(-0.25, 0.35, spin_up), 0.35, 5.35), target=(0.05, 0.0, 0.0), fov_deg=41.0, cy_offset=42.0)
            sc = Scene3D(cam)
            sc.add_floor_grid(y_level=-1.60, span=10.0, step=1.0, rgb=(42, 74, 128), t=t, particles=True)
            pts = _add_torque_converter_assembly(sc, (0.0, 0.0, 0.0), imp_ang=t * 5.2, turb_ang=t * (0.6 + 3.6 * spin_up), fluid_intensity=1.0, yaw=-0.22, scale=1.10)
            sc.add_arrow_3d((-0.65, 0.88, 0.45), (0.68, 0.88, 0.45), ATF_FLUID, shaft_r=0.062, head_r=0.16)
            focus_depth = cam.depth_of(pts["turbine"])
            dof_strength = 0.82
            dof_range = 1.24
            u, v, _, _ = cam.project_point(pts["turbine"])
            labels_to_draw.append(("OIL VORTEX LAUNCHES TURBINE!", 455, 520, ATF_FLUID, (int(u), int(v))))

        # BEAT 6: CENTER STATOR REDIRECTS RETURNING OIL — DOUBLES LAUNCH TORQUE + BIG r=130 GAUGE!
        elif scene_key == "stator_multiplies_launch_torque":
            bp = beat_progress
            boost_f = smootherstep(0.12, 0.85, bp)
            mult = _lerp(1.0, 2.1, boost_f)
            m_val = f"{mult:.1f}X TORQUE"
            cam = Camera3D(eye=(0.05, 0.32, 5.75), target=(0.05, -0.52, 0.0), fov_deg=41.0, cy_offset=10.0)
            sc = Scene3D(cam)
            sc.add_floor_grid(y_level=-1.70, span=10.0, step=1.0, rgb=(42, 74, 128), t=t, particles=True)
            pts = _add_torque_converter_assembly(sc, (0.20, 0.22, 0.0), imp_ang=t * 5.2, turb_ang=t * 3.8, fluid_intensity=1.0, stator_glow=0.35 + 0.65 * boost_f, yaw=-0.24, scale=1.04)
            sc.add_arrow_3d((0.20, -0.52, 0.45), (-0.42, 0.48, 0.45), STATOR_GOLD, shaft_r=0.058, head_r=0.15)
            focus_depth = cam.depth_of(pts["stator"])
            dof_strength = 0.84
            dof_range = 1.20
            u, v, _, _ = cam.project_point(pts["stator"])
            labels_to_draw.append(("STATOR DOUBLES LAUNCH TORQUE!", 455, 520, STATOR_GOLD, (int(u), int(v))))
            gauge_spec = (205, 1215, 130, (mult - 1.0) / 1.1, "TORQUE BOOST", f"{mult:.1f}X!", False)

        # BEAT 7: HIGHWAY SPEED — INTERNAL LOCKUP CLUTCH CLAMPS MECHANICALLY SOLID!
        elif scene_key == "lockup_clutch_engages_macro":
            bp = beat_progress
            lk = clamp(spring_step(bp, 0.18, duration=0.48, stiffness=22.0, damping=0.62), 0.0, 1.0)
            cam = Camera3D(eye=(0.0, 0.30, 5.05), target=(0.0, 0.02, 0.0), fov_deg=41.0, cy_offset=42.0)
            sc = Scene3D(cam)
            sc.add_floor_grid(y_level=-1.60, span=10.0, step=1.0, rgb=(34, 72, 126), t=t, particles=True)
            pts = _add_torque_converter_assembly(sc, (0.0, 0.02, 0.0), imp_ang=t * 4.4, turb_ang=t * _lerp(3.8, 4.4, lk), stator_ang=t * 3.2, fluid_intensity=0.4, lockup=lk, yaw=-0.22, scale=1.12)
            sc.add_arrow_3d((0.55, 0.92, 0.42), (-0.45, 0.92, 0.42), EMERALD, shaft_r=0.058, head_r=0.15)
            focus_depth = cam.depth_of(pts["stator"])
            dof_strength = 0.84
            dof_range = 1.20
            u, v, _, _ = cam.project_point(pts["stator"])
            labels_to_draw.append(("LOCKUP CLUTCH CLAMPS SOLID!", 455, 520, EMERALD, (int(u), int(v))))

        # BEAT 8: CLIMAX — 100% DIRECT MECHANICAL DRIVE AT HIGHWAY CRUISE + GREEN GAUGE!
        elif scene_key == "converter_direct_lock_climax":
            cam = Camera3D(eye=(0.08, 0.32, 5.65), target=(0.05, -0.52, 0.0), fov_deg=41.0, cy_offset=10.0)
            sc = Scene3D(cam)
            sc.add_floor_grid(y_level=-1.70, span=10.0, step=1.0, rgb=(34, 72, 126), t=t, particles=True)
            ang = t * 4.2
            pts = _add_torque_converter_assembly(sc, (0.22, 0.22, 0.0), imp_ang=ang, turb_ang=ang, stator_ang=ang, fluid_intensity=0.35, lockup=1.0, yaw=-0.24, scale=1.06)
            focus_depth = cam.depth_of(pts["stator"])
            dof_strength = 0.80
            dof_range = 1.24
            u, v, _, _ = cam.project_point(pts["stator"])
            labels_to_draw.append(("100% LOCKED — ZERO SLIP WASTE!", 455, 520, EMERALD, (int(u), int(v))))
            gauge_spec = (205, 1215, 130, 1.0, "LOCKUP SYNC", "100%!", True)

        # BEAT 9: COMPARISON BARS (H-10 & H-11: 0.0 empty track for 0% STALL RISK!)
        elif scene_key == "converter_comparison_bars":
            cam = Camera3D(eye=(0.24 * math.sin(t * 0.7), 0.45, 7.80), target=(0.0, -1.12, 0.0), fov_deg=41.0, cy_offset=0.0)
            sc = Scene3D(cam)
            sc.add_floor_grid(y_level=-1.52, span=11.0, step=1.0, rgb=(34, 72, 126), t=t, particles=True)
            _add_torque_converter_assembly(sc, (0.85, -0.02, -0.35), imp_ang=t * 3.8, turb_ang=t * 3.8, lockup=1.0, fluid_intensity=0.5, yaw=-0.28, scale=0.80)
            bolt_pts = add_crash_test_dummy(sc, pos=(-1.28, -0.52, 0.58), scale=0.74, yaw=0.38, pose="celebrate_hop", emotion="excited", t=t, show_legs=True)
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

        if scene_key == "converter_comparison_bars" and beat_progress >= 0.20:
            reveal_p = clamp((beat_progress - 0.20) / 0.45)
            draw_comparison_bars(
                draw,
                x0=68,
                y0=1025,
                width=784,
                height=315,
                items=[
                    ("STATOR LAUNCH BOOST", "2.1X TORQUE", 1.0, SEMANTIC_TOKENS["safe"]),
                    ("HIGHWAY LOCKUP SYNC", "100% DIRECT", 0.96, SEMANTIC_TOKENS["info"]),
                    ("RED-LIGHT STALL RISK", "0% STALL", 0.0, SEMANTIC_TOKENS["safe"]),
                ],
                progress=reveal_p,
                palette=p,
                font_path=self.font_black,
            )

        elif scene_key == "verdict_cta_card":
            draw_diegetic_follow_sign(draw, t, p, self.font_black, self.font_bold, x0=380, y0=415, width=470, height=465)
            draw_comment_prompt_card(draw, question="KNEW FLUID DRIVES AUTOS?", palette=p, font_black=self.font_black, font_bold=self.font_bold, y0=945, prompt="ANSWER IN THE COMMENTS", x0=365, x1=852)
