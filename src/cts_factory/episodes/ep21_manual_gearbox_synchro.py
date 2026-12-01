"""Episode 21 (B): The Hidden Cone That Stops Gears GRINDING — Cinema 4-Stop Rack Focus, Open Constant-Mesh Gearbox, Brass Synchronizer Blocker Ring & RPM Sync Gauge."""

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

ALUMINUM_CAST = (156, 170, 188)
CAST_DARK = (52, 62, 78)
STEEL_BRIGHT = (206, 222, 238)
STEEL_MID = (126, 144, 168)
BRASS_GOLD = (234, 182, 52)
BRASS_HOT = (255, 138, 42)
FORK_RED = (218, 46, 58)
CYAN = (0, 212, 255)
EMERALD = (46, 229, 139)
DANGER = (255, 46, 76)
AMBER = (255, 176, 32)


def _lerp(a: float, b: float, t: float) -> float:
    return a + (b - a) * t


def _add_synchro_gear_shaft_assembly(
    sc: Scene3D,
    center: tuple[float, float, float],
    gear_ang: float,
    shaft_ang: float,
    sleeve_slide: float = 0.0,
    brass_twist: float = 0.0,
    friction_glow: float = 0.0,
    lock_glow: float = 0.0,
    show_brass_ring: bool = True,
    show_shift_fork: bool = True,
    yaw: float = 0.0,
    scale: float = 1.0,
) -> dict[str, tuple[float, float, float]]:
    """Precision 3D manual-transmission synchronizer shaft: splined shaft, sliding collar, shift fork, brass blocker cone & free spur gear."""
    c = np.array(center, dtype=np.float32)
    R = rot_matrix(0.0, yaw, 0.0)
    s = scale

    def _w(lx: float, ly: float, lz: float) -> tuple[float, float, float]:
        return tuple((c + R @ np.array([lx * s, ly * s, lz * s], dtype=np.float32)).tolist())

    # Hardened splined steel mainshaft (local X: -1.85 .. +1.85)
    sc.add_cylinder(_w(-1.85, 0.0, 0.0), _w(1.85, 0.0, 0.0), 0.24 * s, 0.24 * s, STEEL_BRIGHT, segments=18, metallic=0.92)
    # Rotating shaft speed stripe so shaft RPM is unmistakably visible!
    sc.add_box(_w(-1.32, math.sin(shaft_ang) * 0.24, math.cos(shaft_ang) * 0.24), (0.68 * s, 0.06 * s, 0.06 * s), CYAN, rot=(shaft_ang, yaw, 0.0), emissive=0.60)

    # LEFT: Splined Hub + Sliding Dog-Tooth Locking Collar Sleeve (moves RIGHT along +X with sleeve_slide!)
    sl_x = -0.78 + sleeve_slide * 0.72
    collar_col = EMERALD if lock_glow > 0.45 else STEEL_MID
    sc.add_cylinder(_w(sl_x - 0.34, 0.0, 0.0), _w(sl_x + 0.34, 0.0, 0.0), 0.66 * s, 0.66 * s, collar_col, segments=22, metallic=0.84, emissive=0.35 * lock_glow)
    # Recessed shift-fork channel groove around collar
    sc.add_torus(_w(sl_x, 0.0, 0.0), 0.68 * s, 0.065 * s, CAST_DARK, rot=(0.0, yaw + math.pi * 0.5, 0.0), major_segments=20, minor_segments=8, metallic=0.72)
    # Collar internal/edge dog-teeth visual markers
    for k in range(10):
        ang = shaft_ang + k * (math.tau / 10.0)
        sc.add_box(_w(sl_x + 0.38, math.sin(ang) * 0.54, math.cos(ang) * 0.54), (0.14 * s, 0.11 * s, 0.11 * s), STEEL_BRIGHT, rot=(ang, yaw, 0.0), metallic=0.90)

    # Sculpted Crimson Shift Fork riding in the collar groove from above!
    if show_shift_fork:
        sc.add_box(_w(sl_x, 0.96, 0.0), (0.22 * s, 0.74 * s, 0.26 * s), FORK_RED, rot=(0.0, yaw, 0.0), metallic=0.62, texture="painted_metal")
        sc.add_torus(_w(sl_x, 0.0, 0.0), 0.74 * s, 0.075 * s, FORK_RED, rot=(0.0, yaw + math.pi * 0.5, 0.0), major_segments=18, minor_segments=8, metallic=0.66)

    # CENTER: Golden Brass Conical Synchronizer Blocker Ring!
    br_x = _lerp(-0.08, 0.14, clamp(sleeve_slide * 1.4, 0.0, 1.0))
    if show_brass_ring:
        br_col = (
            int(_lerp(BRASS_GOLD[0], BRASS_HOT[0], friction_glow)),
            int(_lerp(BRASS_GOLD[1], BRASS_HOT[1], friction_glow)),
            int(_lerp(BRASS_GOLD[2], BRASS_HOT[2], friction_glow)),
        )
        # Conical brass ring body (tapered outer cone matching gear shoulder!)
        sc.add_cylinder(_w(br_x - 0.14, 0.0, 0.0), _w(br_x + 0.22, 0.0, 0.0), 0.62 * s, 0.48 * s, br_col, segments=22, metallic=0.92, emissive=0.45 * friction_glow, bloom=(friction_glow > 0.35))
        # Chamfered perimeter blocker teeth around brass ring
        for k in range(10):
            ang = shaft_ang + brass_twist + k * (math.tau / 10.0)
            sc.add_box(_w(br_x - 0.12, math.sin(ang) * 0.64, math.cos(ang) * 0.64), (0.12 * s, 0.10 * s, 0.10 * s), br_col, rot=(ang, yaw, 0.0), metallic=0.92, emissive=0.35 * friction_glow)

    # RIGHT: Free-Spinning Steel Spur Gear + Tapered Friction Cone Shoulder + Dog Clutch Ring!
    gx = 0.92
    # Tapered steel friction cone shoulder extending left toward the brass ring!
    sc.add_cylinder(_w(gx - 0.52, 0.0, 0.0), _w(gx - 0.22, 0.0, 0.0), 0.44 * s, 0.58 * s, STEEL_BRIGHT, segments=20, metallic=0.92, emissive=0.35 * friction_glow)
    # Dog-clutch locking teeth ring on gear face
    for k in range(10):
        ang = gear_ang + k * (math.tau / 10.0)
        sc.add_box(_w(gx - 0.36, math.sin(ang) * 0.56, math.cos(ang) * 0.56), (0.14 * s, 0.11 * s, 0.11 * s), AMBER if lock_glow < 0.3 else EMERALD, rot=(ang, yaw, 0.0), metallic=0.88)
    # Precision machined 18-tooth steel spur gear
    sc.add_gear_3d(_w(gx, 0.0, 0.0), outer_r=0.98 * s, thickness=0.34 * s, teeth=16, angle=gear_ang, rgb=STEEL_MID, rot=(0.0, yaw + math.pi * 0.5, 0.0), metallic=0.84)
    # Rotating speed stripe on gear face so RPM convergence is visually crystal clear!
    sc.add_box(_w(gx + 0.20, math.sin(gear_ang) * 0.64, math.cos(gear_ang) * 0.64), (0.06 * s, 0.26 * s, 0.08 * s), AMBER, rot=(gear_ang, yaw, 0.0), emissive=0.65)

    return {
        "collar": _w(sl_x, 0.66, 0.0),
        "fork": _w(sl_x, 1.15, 0.0),
        "brass": _w(br_x, 0.62, 0.0),
        "cone": _w(gx - 0.36, 0.45, 0.28),
        "gear": _w(gx, 0.96, 0.0),
    }


def _add_open_gearbox_housing(
    sc: Scene3D,
    center: tuple[float, float, float],
    in_ang: float,
    out_ang: float,
    shift_tilt: float = 0.0,
    yaw: float = -0.36,
    scale: float = 1.0,
) -> dict[str, tuple[float, float, float]]:
    """Open cutaway cast-aluminum manual transmission casing with 3 always-meshed gear pairs & chrome stick-shift lever."""
    c = np.array(center, dtype=np.float32)
    R = rot_matrix(0.0, yaw, 0.0)
    s = scale

    def _w(lx: float, ly: float, lz: float) -> tuple[float, float, float]:
        return tuple((c + R @ np.array([lx * s, ly * s, lz * s], dtype=np.float32)).tolist())

    sc.add_ground_shadow((center[0], center[1] - 1.45 * s, center[2]), 2.25 * s, 1.40 * s, opacity=0.56)

    # Open cutaway cast-aluminum gearbox bellhousing & bottom sump pan
    sc.add_box(_w(0.0, -1.12, 0.0), (3.10 * s, 0.24 * s, 1.75 * s), ALUMINUM_CAST, rot=(0.0, yaw, 0.0), metallic=0.72, texture="cast_iron")
    sc.add_box(_w(0.0, 0.0, -0.82), (3.10 * s, 2.05 * s, 0.20 * s), CAST_DARK, rot=(0.0, yaw, 0.0), metallic=0.68, texture="cast_iron")
    sc.add_box(_w(-1.52, -0.05, 0.0), (0.22 * s, 2.05 * s, 1.65 * s), ALUMINUM_CAST, rot=(0.0, yaw, 0.0), metallic=0.76, texture="cast_iron")
    sc.add_box(_w(1.52, -0.05, 0.0), (0.22 * s, 2.05 * s, 1.65 * s), ALUMINUM_CAST, rot=(0.0, yaw, 0.0), metallic=0.76, texture="cast_iron")

    # Upper Mainshaft + Lower Countershaft (Layshaft)
    sc.add_cylinder(_w(-1.72, 0.36, 0.0), _w(1.72, 0.36, 0.0), 0.16 * s, 0.16 * s, STEEL_BRIGHT, segments=14, metallic=0.90)
    sc.add_cylinder(_w(-1.62, -0.58, 0.0), _w(1.62, -0.58, 0.0), 0.15 * s, 0.15 * s, STEEL_MID, segments=14, metallic=0.86)

    # 3 pairs of ALWAYS-MESHED steel spur gears + brass synchro ring between gear 2 & 3!
    specs = ((-0.88, 0.56, 0.38, 12), (0.0, 0.46, 0.48, 12), (0.88, 0.36, 0.58, 12))
    for gx, r_top, r_bot, nt in specs:
        sc.add_gear_3d(_w(gx, 0.36, 0.0), r_top * s, 0.26 * s, nt, out_ang * (0.48 / r_top), STEEL_MID, rot=(0.0, yaw + math.pi * 0.5, 0.0), metallic=0.84)
        sc.add_gear_3d(_w(gx, -0.58, 0.0), r_bot * s, 0.26 * s, nt, -in_ang, CAST_DARK, rot=(0.0, yaw + math.pi * 0.5, 0.0), metallic=0.78)
    # Visible gleaming Brass Synchronizer Rings flanking center hub!
    for bx in (-0.36, 0.36):
        sc.add_cylinder(_w(bx - 0.07, 0.36, 0.0), _w(bx + 0.07, 0.36, 0.0), 0.38 * s, 0.34 * s, BRASS_GOLD, segments=18, metallic=0.94, emissive=0.25)

    # Iconic Chrome Stick-Shift Lever + Red-Stitched Shift Knob rising from top turret!
    knob_pt = _w(0.0 + math.sin(shift_tilt) * 0.72, 1.85, 0.0)
    sc.add_cylinder(_w(0.0, 0.92, 0.0), knob_pt, 0.065 * s, 0.055 * s, STEEL_BRIGHT, segments=12, metallic=0.94)
    sc.add_sphere(knob_pt, 0.22 * s, FORK_RED, metallic=0.55)

    return {"synchro": _w(0.36, 0.36, 0.0), "shifter": knob_pt, "gears": _w(0.0, 0.0, 0.0)}


@register_scene("ep21_manual_gearbox_synchro")
class ManualGearboxSynchroScene(EpisodeScene):
    """10-beat Cinema 3D Manual Gearbox Synchronizer episode with 4-stop Rack Focus, fluid BOLT v3 & RPM Sync Gauge."""

    slug = "ep21_manual_gearbox_synchro"
    episode_id = "ep21"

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
        cam = Camera3D(eye=(-0.20, 0.42, 7.25 if is_cover else 6.15), target=(0.05, -0.05, 0.0), fov_deg=41.0, cy_offset=20.0)
        sc = Scene3D(cam)
        sc.add_floor_grid(y_level=-1.75, span=10.0, step=1.0, rgb=(42, 74, 128), t=2.0, particles=True)
        _add_synchro_gear_shaft_assembly(sc, (0.05, -0.05, 0.0), gear_ang=0.8, shaft_ang=0.3, sleeve_slide=0.55, friction_glow=0.85, show_brass_ring=True, show_shift_fork=True, yaw=-0.32, scale=0.98)
        sc.add_spark_burst((0.28, 0.35, 0.42), (0.25, 0.85, 0.72), t_local=0.14, count=20, spread=0.82, speed=2.6, seed=21)
        bgr = sc.render_to_bgr(self.bg_alert_bgr, focus_depth=cam.depth_of((0.15, 0.0, 0.25)), dof_strength=0.45, dof_range=1.9, vignette=0.22, depth_haze=0.12)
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
        _, scene_key = self.beat_map.get(beat_id, ("ISO_WIDE", "gearbox_grind_vs_synchro_hero"))
        b_idx = self.beat_index.get(beat_id, 0)
        overall_progress = (b_idx + beat_progress) / max(1.0, float(len(self.beat_index)))

        telemetry_cfg: dict[str, tuple[str, str, str, bool, str, str, int, str | None]] = {
            "gearbox_grind_vs_synchro_hero": ("3,000 RPM", "CONE", "BRASS RING", False, "attn", "attn", 0, None),
            "constant_mesh_gearbox_layout": ("MYTH", "GEARS", "ALL MESHED", False, "info", "info", 1, "GEARS NEVER SLIDE!"),
            "synchro_hub_exploded_3plane": ("CUTAWAY", "SYNCHRO", "BRASS CONE", False, "info", "info", 2, "WHAT'S INSIDE?"),
            "no_synchro_teeth_grinding": ("NO CONE", "CLASH", "GRINDING!", True, "danger", "danger", 2, "NO SYNCHRO = SHREDDED"),
            "brass_cone_friction_contact": ("SHIFT", "FORK", "PRESSING", False, "info", "info", 3, "BRASS CONE TOUCHES GEAR"),
            "blocker_ring_interlock_stop": ("BLOCKED", "TEETH", "INTERLOCK", True, "attn", "attn", 3, "BLOCKER TEETH HOLD COLLAR"),
            "cone_clutch_rpm_sync": ("0.1X SLOW", "SYNC", "MATCHING", True, "info", "info", 4, "MINI CLUTCH MATCHES RPM"),
            "synchro_silky_lock_climax": ("0 DIFF", "SHIFT", "SILKY LOCK!", True, "safe", "safe", 4, "ZERO MISMATCH = CLICK!"),
            "synchro_comparison_bars": ("VERDICT", "CLASH", "0 GRIND", False, "safe", "safe", 4, "SILKY SHIFT IN 0.10 SEC"),
            "verdict_cta_card": ("VERDICT", "CLASH", "0 GRIND", False, "safe", "safe", 4, None),
        }
        spd_lbl, m_lbl, m_val, is_slow, hud_status, plaque_status, step_num, plaque_txt = telemetry_cfg.get(
            scene_key, ("3,000 RPM", "CONE", "BRASS RING", False, "info", "info", 0, None)
        )

        bg = self.bg_studio_bgr
        if scene_key in ("gearbox_grind_vs_synchro_hero", "no_synchro_teeth_grinding", "blocker_ring_interlock_stop"):
            bg = self.bg_alert_bgr
        elif scene_key in ("synchro_silky_lock_climax", "synchro_comparison_bars", "verdict_cta_card"):
            bg = self.bg_safe_bgr

        focus_depth: float | None = None
        dof_strength = 0.0
        dof_range = 1.24
        dof_bokeh_boost = 0.42
        vignette = 0.22
        depth_haze = 0.14

        cam = Camera3D(eye=(0.0, 0.42, 7.0), target=(0.0, -0.08, 0.0), fov_deg=41.0, cy_offset=42.0)
        sc = Scene3D(cam)
        labels_to_draw: list[tuple[str, int, int, tuple[int, int, int], tuple[int, int] | None]] = []
        gauge_spec: tuple[int, int, int, float, str, str, bool] | None = None

        # BEAT 1: HERO — Fluid BOLT + Gleaming Foreground Brass Cone -> Dolly-Rack -> Open Spinning Gearbox!
        if scene_key == "gearbox_grind_vs_synchro_hero":
            bp = beat_progress
            pull_f = smootherstep(0.32, 0.68, bp)
            cam = Camera3D(
                eye=(_lerp(-0.96, 0.36, pull_f), _lerp(0.28, 0.46, pull_f), _lerp(6.80, 5.75, pull_f)),
                target=(_lerp(-0.34, 0.46, pull_f), -0.14, _lerp(1.50, -1.28, pull_f)),
                fov_deg=41.0,
                cy_offset=42.0,
            )
            sc = Scene3D(cam)
            sc.add_floor_grid(y_level=-1.68, span=10.0, step=1.0, rgb=(34, 72, 126), t=t, particles=True)

            # Foreground hero: Floating gleaming Brass Synchronizer Ring (x = +0.16, 1.4 units clear of BOLT on left!)
            ring_pt = (0.16, -0.34, 2.08)
            sc.add_torus(ring_pt, 0.42, 0.11, BRASS_GOLD, rot=(0.25, t * 1.4, 0.0), major_segments=22, minor_segments=8, metallic=0.94, emissive=0.28)
            sc.add_bolt_ring((ring_pt[0], ring_pt[1], ring_pt[2] + 0.06), 0.46, count=12, bolt_r=0.042, bolt_len=0.08, phase=t * 1.4, rgb=BRASS_GOLD, metallic=0.94)

            # Background-right: Full Open Cast-Aluminum Manual Gearbox spinning & shifting!
            gb_pts = _add_open_gearbox_housing(sc, (0.52, -0.10, -1.55), in_ang=t * 5.8, out_ang=t * 3.4, shift_tilt=0.35 * math.sin(bp * math.pi), yaw=-0.42, scale=0.92)
            if 0.30 < bp < 0.65:
                sc.add_spark_burst(gb_pts["synchro"], (0.35, 0.72, 0.80), t_local=(bp - 0.30) * 4.5, count=18, spread=0.82, speed=2.6, seed=21)

            add_crash_test_dummy(sc, pos=(-1.24, -0.88, 1.88), scale=0.66, yaw=0.64, pose="inspect_lean", pose_to="point_right", pose_blend=pull_f, emotion="curious" if pull_f < 0.5 else "relief", t=t, show_legs=True, look_yaw=_lerp(0.28, 0.48, pull_f))

            focus_depth = _lerp(cam.depth_of(ring_pt), cam.depth_of(gb_pts["synchro"]), pull_f)
            dof_strength = 0.96
            dof_range = 1.18

            if pull_f < 0.30 and bp > 0.12:
                u, v, _, _ = cam.project_point(ring_pt)
                labels_to_draw.append(("TINY BRASS CONE RING", int(u) + 95, int(v) - 185, BRASS_GOLD, (int(u), int(v))))
            elif pull_f > 0.72:
                u, v, _, _ = cam.project_point(gb_pts["synchro"])
                labels_to_draw.append(("3,000 RPM MANUAL GEARBOX", int(u) - 120, int(v) - 190, CYAN, (int(u), int(v))))

        # BEAT 2: CONSTANT-MESH GEARBOX MYTH BUSTER (All Gears Already Meshed!)
        elif scene_key == "constant_mesh_gearbox_layout":
            orbit_a = _lerp(-0.32, 0.28, smootherstep(0.0, 1.0, beat_progress))
            cam = Camera3D(eye=(math.sin(orbit_a) * 6.85, 0.65, math.cos(orbit_a) * 6.85), target=(0.0, 0.0, 0.0), fov_deg=41.0, cy_offset=42.0)
            sc = Scene3D(cam)
            sc.add_floor_grid(y_level=-1.75, span=10.0, step=1.0, rgb=(34, 72, 126), t=t, particles=True)
            gb_pts = _add_open_gearbox_housing(sc, (0.35, -0.15, -0.25), in_ang=t * 5.2, out_ang=t * 3.1, shift_tilt=0.40 * math.sin(t * 2.4), yaw=-0.34, scale=0.92)
            add_crash_test_dummy(sc, pos=(-1.55, -0.92, 0.68), scale=0.66, yaw=0.58, pose="inspect_lean", emotion="curious", t=t, show_legs=True, look_yaw=0.35)
            focus_depth = cam.depth_of(gb_pts["gears"])
            dof_strength = 0.72
            dof_range = 1.50
            u, v, _, _ = cam.project_point(gb_pts["shifter"])
            labels_to_draw.append(("EVERY GEAR ALREADY MESHED!", 475, 520, CYAN, (int(u), int(v))))

        # BEAT 3: 3-PLANE EXPLODED SYNCHRONIZER ASSEMBLY (Wrap-Around Camera-Follows-Focus Orbit!)
        elif scene_key == "synchro_hub_exploded_3plane":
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

            # Rear Station: Sliding Dog-Tooth Locking Collar + Red Shift Fork
            sc.add_ground_shadow((rear_pt[0], -1.94, rear_pt[2]), 0.92, 0.92, opacity=0.45)
            sc.add_cylinder(_ax(rear_z, 0, 0, -0.35), _ax(rear_z, 0, 0, 0.35), 0.74, 0.74, STEEL_MID, segments=22, metallic=0.84)
            sc.add_torus(_ax(rear_z, 0, 0, 0.0), 0.78, 0.08, FORK_RED, rot=(0.0, ax_yaw, 0.0), major_segments=20, minor_segments=8, metallic=0.68)
            sc.add_box(_ax(rear_z, 0, 1.02, 0.0), (0.24, 0.58, 0.24), FORK_RED, rot=(0.0, ax_yaw, 0.0), metallic=0.64)

            # Center Station: THE HERO — Grooved Golden Brass Conical Synchronizer Ring!
            sc.add_ground_shadow((mid_pt[0], -1.94, mid_pt[2]), 1.05, 1.05, opacity=0.54)
            sc.add_cylinder(_ax(mid_z, 0, 0, -0.24), _ax(mid_z, 0, 0, 0.26), 0.74, 0.56, BRASS_GOLD, segments=24, metallic=0.94, emissive=0.22)
            sc.add_bolt_ring(_ax(mid_z, 0, 0, -0.22), 0.78, count=14, bolt_r=0.055, bolt_len=0.12, rot=(0.0, ax_yaw, 0.0), phase=t * 1.2, rgb=BRASS_GOLD, metallic=0.94)

            # Front Station: Free-Spinning Steel Spur Gear + Tapered Friction Cone Shoulder
            sc.add_ground_shadow((front_pt[0], -1.94, front_pt[2]), 0.96, 0.96, opacity=0.45)
            sc.add_gear_3d(_ax(front_z, 0, 0, 0.16), outer_r=0.96, thickness=0.34, teeth=16, angle=t * 2.2, rgb=STEEL_MID, rot=(0.0, ax_yaw, 0.0), metallic=0.84)
            sc.add_cylinder(_ax(front_z, 0, 0, -0.36), _ax(front_z, 0, 0, -0.02), 0.46, 0.62, STEEL_BRIGHT, segments=20, metallic=0.92)

            focus_depth = _lerp(_lerp(cam.depth_of(front_pt), cam.depth_of(mid_pt), p1), cam.depth_of(rear_pt), p2)
            dof_strength = 0.96
            dof_range = 1.12
            vignette = 0.24

            if p1 < 0.30:
                u, v, _, _ = cam.project_point((front_pt[0] + 0.32, front_pt[1] + 0.72, front_pt[2]))
                labels_to_draw.append(("FREE-SPINNING GEAR", int(u) - 90, int(v) - 185, STEEL_BRIGHT, (int(u), int(v))))
            elif p1 > 0.70 and p2 < 0.30:
                u, v, _, _ = cam.project_point((mid_pt[0], mid_pt[1] + 0.72, mid_pt[2]))
                labels_to_draw.append(("BRASS SYNCHRO RING", int(u) - 100, int(v) - 205, BRASS_GOLD, (int(u), int(v))))
            elif p2 > 0.70:
                u, v, _, _ = cam.project_point(_ax(rear_z, 0, 1.02, 0.0))
                labels_to_draw.append(("SLIDING LOCK COLLAR", int(u) - 60, int(v) - 165, FORK_RED, (int(u), int(v))))

        # BEAT 4: WITHOUT SYNCHRO — Dog Teeth Clash in Sparks (1,200 vs 3,000 RPM)!
        elif scene_key == "no_synchro_teeth_grinding":
            bp = beat_progress
            clash = smootherstep(0.28, 0.56, bp)
            shk = (0.065 if bp >= 0.42 else 0.0)
            cam = Camera3D(eye=(0.15 + math.sin(t * 78.0) * shk, 0.42 + math.cos(t * 94.0) * shk, 5.45), target=(0.15, -0.05, 0.0), fov_deg=41.0, cy_offset=42.0)
            sc = Scene3D(cam)
            sc.add_floor_grid(y_level=-1.85, span=10.0, step=1.0, rgb=(42, 74, 128), t=t, particles=True)
            pts = _add_synchro_gear_shaft_assembly(sc, (0.0, 0.0, 0.0), gear_ang=t * 14.0, shaft_ang=t * 4.5, sleeve_slide=0.58 * clash + 0.06 * math.sin(t * 48.0) * clash, show_brass_ring=False, show_shift_fork=True, scale=1.08)
            if bp >= 0.40:
                sc.add_spark_burst(pts["cone"], (-0.25, 0.85, 0.85), t_local=((bp - 0.40) * 3.5) % 0.65, count=26, spread=0.95, speed=3.4, seed=44)
            focus_depth = cam.depth_of(pts["cone"])
            dof_strength = 0.88
            dof_range = 1.20
            u, v, _, _ = cam.project_point(pts["cone"])
            labels_to_draw.append(("NO CONE: TEETH GRIND!", 455, 520, DANGER, (int(u), int(v))))

        # BEAT 5: SHIFT FORK PUSHES BRASS CONE ONTO STEEL SHOULDER!
        elif scene_key == "brass_cone_friction_contact":
            push_f = smootherstep(0.14, 0.78, beat_progress)
            # Camera slides RIGHT WITH the advancing shift fork & brass cone!
            cam = Camera3D(eye=(_lerp(-0.55, 0.32, push_f), 0.46, 5.65), target=(_lerp(-0.35, 0.22, push_f), 0.0, 0.0), fov_deg=41.0, cy_offset=42.0)
            sc = Scene3D(cam)
            sc.add_floor_grid(y_level=-1.85, span=10.0, step=1.0, rgb=(34, 72, 126), t=t, particles=True)
            pts = _add_synchro_gear_shaft_assembly(sc, (0.0, 0.0, 0.0), gear_ang=t * 12.0, shaft_ang=t * 4.5, sleeve_slide=0.38 * push_f, friction_glow=0.45 * push_f, show_brass_ring=True, show_shift_fork=True, scale=1.08)
            sc.add_arrow_3d((-0.95, 1.18, 0.30), (0.15, 1.18, 0.30), CYAN, shaft_r=0.060, head_r=0.15)
            focus_depth = cam.depth_of(pts["brass"])
            dof_strength = 0.84
            dof_range = 1.24
            u, v, _, _ = cam.project_point(pts["brass"])
            labels_to_draw.append(("FORK PRESSES BRASS CONE", 455, 520, BRASS_GOLD, (int(u), int(v))))

        # BEAT 6: BLOCKER RING TWISTS SIDEWAYS, PHYSICALLY BLOCKING THE COLLAR!
        elif scene_key == "blocker_ring_interlock_stop":
            tw_f = smootherstep(0.16, 0.62, beat_progress)
            cam = Camera3D(eye=(0.05, 0.44, 4.95), target=(0.05, 0.12, 0.0), fov_deg=41.0, cy_offset=42.0)
            sc = Scene3D(cam)
            sc.add_floor_grid(y_level=-1.85, span=10.0, step=1.0, rgb=(42, 74, 128), t=t, particles=True)
            pts = _add_synchro_gear_shaft_assembly(sc, (0.0, 0.0, 0.0), gear_ang=t * 11.5, shaft_ang=t * 4.5, sleeve_slide=0.44, brass_twist=0.28 * tw_f, friction_glow=0.68, show_brass_ring=True, show_shift_fork=True, scale=1.12)
            sc.add_arrow_3d((-0.18, 0.92, 0.35), (0.32, 0.92, 0.35), AMBER, shaft_r=0.055, head_r=0.14)
            focus_depth = cam.depth_of(pts["brass"])
            dof_strength = 0.90
            dof_range = 1.16
            u, v, _, _ = cam.project_point(pts["brass"])
            labels_to_draw.append(("TWISTED RING BLOCKS COLLAR!", 455, 520, AMBER, (int(u), int(v))))

        # BEAT 7: CONE CLUTCH FRICTION DRAGS GEAR 3,000 -> 1,200 RPM + BIG r=130 RPM GAUGE!
        elif scene_key == "cone_clutch_rpm_sync":
            sync_f = smootherstep(0.10, 0.88, beat_progress)
            gear_rpm = int(round(_lerp(3000.0, 1200.0, sync_f)))
            m_val = f"{gear_rpm:,} RPM"
            # Smoothly decelerating gear angular rate to match shaft!
            gear_ang = t * _lerp(11.5, 4.5, sync_f)
            cam = Camera3D(eye=(0.15, 0.42, 5.75), target=(0.15, -0.58, 0.0), fov_deg=41.0, cy_offset=10.0)
            sc = Scene3D(cam)
            sc.add_floor_grid(y_level=-1.82, span=10.0, step=1.0, rgb=(34, 72, 126), t=t, particles=True)
            pts = _add_synchro_gear_shaft_assembly(sc, (0.0, 0.22, 0.0), gear_ang=gear_ang, shaft_ang=t * 4.5, sleeve_slide=0.46, brass_twist=0.28 * (1.0 - sync_f), friction_glow=0.90 * (1.0 - 0.5 * sync_f), show_brass_ring=True, show_shift_fork=True, scale=1.06)
            focus_depth = cam.depth_of(pts["cone"])
            dof_strength = 0.86
            dof_range = 1.24
            u, v, _, _ = cam.project_point(pts["cone"])
            labels_to_draw.append(("FRICTION MATCHES BOTH SHAFTS", 455, 520, CYAN, (int(u), int(v))))
            gauge_spec = (205, 1215, 130, (gear_rpm - 1200.0) / 1800.0, "GEAR RPM", f"{gear_rpm:,}", False)

        # BEAT 8: CLIMAX — ZERO MISMATCH -> TEETH ALIGN -> SILKY LOCK-IN + BIG GREEN GAUGE!
        elif scene_key == "synchro_silky_lock_climax":
            bp = beat_progress
            lock_f = smootherstep(0.18, 0.68, bp)
            # Camera slides RIGHT WITH the collar gliding smoothly home onto the gear!
            cam = Camera3D(eye=(_lerp(-0.18, 0.55, lock_f), 0.42, 5.65), target=(_lerp(0.05, 0.45, lock_f), -0.58, 0.0), fov_deg=41.0, cy_offset=10.0)
            sc = Scene3D(cam)
            sc.add_floor_grid(y_level=-1.82, span=10.0, step=1.0, rgb=(34, 72, 126), t=t, particles=True)
            ang_sync = t * 4.5
            pts = _add_synchro_gear_shaft_assembly(sc, (0.0, 0.22, 0.0), gear_ang=ang_sync, shaft_ang=ang_sync, sleeve_slide=_lerp(0.46, 1.08, lock_f), brass_twist=0.0, friction_glow=0.0, lock_glow=smootherstep(0.55, 0.80, bp), show_brass_ring=True, show_shift_fork=True, scale=1.06)
            sc.add_arrow_3d((-0.35, 1.38, 0.28), (0.65, 1.38, 0.28), EMERALD, shaft_r=0.062, head_r=0.16)
            focus_depth = cam.depth_of(pts["collar"])
            dof_strength = 0.88
            dof_range = 1.22
            u, v, _, _ = cam.project_point(pts["collar"])
            labels_to_draw.append(("0 RPM DIFF -> SILKY CLICK!", 455, 520, EMERALD, (int(u), int(v))))
            gauge_spec = (205, 1215, 130, 1.0, "RPM SYNC", "MATCHED!", True)

        # BEAT 9: SYNCHRO COMPARISON BARS (H-10 & H-11: 0.0 empty track for 0 RPM GRIND!)
        elif scene_key == "synchro_comparison_bars":
            cam = Camera3D(eye=(0.35 * math.sin(t * 0.7), 0.45, 8.8), target=(0.0, -1.25, 0.0), fov_deg=41.0, cy_offset=0.0)
            sc = Scene3D(cam)
            sc.add_floor_grid(y_level=-1.75, span=10.0, step=1.0, rgb=(34, 72, 126), t=t, particles=True)
            _add_open_gearbox_housing(sc, (0.55, -0.10, -0.40), in_ang=t * 4.5, out_ang=t * 4.5, shift_tilt=0.25, yaw=-0.40, scale=0.84)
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

        if scene_key == "synchro_comparison_bars" and beat_progress >= 0.20:
            reveal_p = clamp((beat_progress - 0.20) / 0.45)
            draw_comparison_bars(
                draw,
                x0=68,
                y0=1025,
                width=784,
                height=315,
                items=[
                    ("BEFORE CONE CONTACT", "1,800 RPM DIFF", 1.0, SEMANTIC_TOKENS["danger"]),
                    ("BRASS CONE SYNC TIME", "0.10 SEC", 0.15, SEMANTIC_TOKENS["info"]),
                    ("MISMATCH AT LOCK-IN", "0 RPM GRIND", 0.0, SEMANTIC_TOKENS["safe"]),
                ],
                progress=reveal_p,
                palette=p,
                font_path=self.font_black,
            )

        elif scene_key == "verdict_cta_card":
            draw_diegetic_follow_sign(draw, t, p, self.font_black, self.font_bold, x0=380, y0=415, width=470, height=465)
            draw_comment_prompt_card(draw, question="CAN YOU DRIVE STICK SHIFT?", palette=p, font_black=self.font_black, font_bold=self.font_bold, y0=945, prompt="ANSWER IN THE COMMENTS", x0=365, x1=852)
