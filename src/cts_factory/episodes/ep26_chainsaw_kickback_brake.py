"""Episode 26 (B): How a Chainsaw STOPS in 0.06 Seconds — Engine v4.2.1 + BOLT v5.2 Sculpted Torso, Dual 2-Bone Hand IK Chainsaw Grip, Kickback Nose Zone & Inertia Steel Brake Band."""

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

SAW_ORANGE = (238, 108, 32)
SAW_DARK = (36, 42, 52)
STEEL_BRIGHT = (212, 226, 240)
STEEL_MID = (128, 142, 162)
SPRING_GOLD = (246, 188, 44)
BAND_RED = (224, 54, 66)
LOG_BARK = (118, 82, 52)
LOG_CORE = (196, 148, 92)
CYAN = (0, 212, 255)
EMERALD = (46, 229, 139)
DANGER = (255, 46, 76)
AMBER = (255, 176, 32)


def _lerp(a: float, b: float, f: float) -> float:
    return a + (b - a) * f


def _add_chainsaw_assembly(
    sc: Scene3D,
    center: tuple[float, float, float],
    *,
    chain_phase: float = 0.0,
    kick_pitch: float = 0.0,
    guard_trip: float = 0.0,
    band_clamp: float = 0.0,
    open_clutch: bool = False,
    lock_glow: float = 0.0,
    yaw: float = -0.18,
    scale: float = 1.0,
) -> dict[str, tuple[float, float, float]]:
    """Constitution-compliant 3D industrial chainsaw (H-13): orange powerhead, dual IK handles, inertia handguard, steel guide bar, 20 orbiting teeth & cutaway clutch drum/brake band."""
    c = np.array(center, dtype=np.float32)
    R = rot_matrix(0.0, yaw, kick_pitch)
    s = scale

    def _w(lx: float, ly: float, lz: float) -> tuple[float, float, float]:
        return tuple((c + R @ np.array([lx * s, ly * s, lz * s], dtype=np.float32)).tolist())

    # Main orange motor body housing & dark chassis base
    sc.add_box(_w(-0.45, 0.06, 0.0), (1.02 * s, 0.62 * s, 0.56 * s), SAW_ORANGE, rot=(0.0, yaw, kick_pitch), metallic=0.45, texture="painted_metal")
    sc.add_box(_w(-0.48, -0.26, 0.0), (1.12 * s, 0.14 * s, 0.58 * s), SAW_DARK, rot=(0.0, yaw, kick_pitch), metallic=0.52)
    # Rear ergonomic throttle handle loop (BOLT right hand grip!)
    rear_h = _w(-1.18, 0.06, 0.0)
    sc.add_box(_w(-1.18, 0.16, 0.0), (0.50 * s, 0.11 * s, 0.14 * s), SAW_DARK, rot=(0.0, yaw, kick_pitch), metallic=0.38)
    sc.add_box(_w(-1.40, -0.04, 0.0), (0.11 * s, 0.42 * s, 0.14 * s), SAW_DARK, rot=(0.0, yaw, kick_pitch), metallic=0.38)
    sc.add_box(_w(-1.18, -0.22, 0.0), (0.52 * s, 0.10 * s, 0.14 * s), SAW_DARK, rot=(0.0, yaw, kick_pitch), metallic=0.38)
    # Tubular aluminum top wrap-around front handle (BOLT left hand grip!)
    front_h = _w(-0.42, 0.54, 0.16)
    sc.add_tube_3d([_w(-0.42, -0.20, 0.34), _w(-0.42, 0.54, 0.28), _w(-0.42, 0.54, -0.28), _w(-0.42, -0.20, -0.34)], radius=0.052 * s, rgb=STEEL_BRIGHT, segments=10, metallic=0.84)

    # Articulated Weighted Black Front Inertia Handguard (pivots forward as guard_trip -> 1.0!)
    g_ang = -0.18 - guard_trip * 0.58
    guard_top = _w(0.08 + math.sin(-g_ang) * 0.54, 0.22 + math.cos(-g_ang) * 0.48, 0.0)
    sc.add_box(
        _w(0.08 + math.sin(-g_ang) * 0.28, 0.22 + math.cos(-g_ang) * 0.24, 0.0),
        (0.11 * s, 0.52 * s, 0.54 * s),
        EMERALD if lock_glow > 0.45 else SAW_DARK,
        rot=(0.0, yaw, kick_pitch + g_ang),
        metallic=0.45,
        emissive=0.35 * lock_glow,
    )

    # Brushed-steel guide bar + rounded nose sprocket (local X: 0.05 .. +1.78)
    sc.add_box(_w(0.88, 0.0, 0.0), (1.72 * s, 0.36 * s, 0.075 * s), STEEL_BRIGHT, rot=(0.0, yaw, kick_pitch), metallic=0.86)
    sc.add_cylinder(_w(1.74, 0.0, -0.042), _w(1.74, 0.0, 0.042), 0.18 * s, 0.18 * s, STEEL_MID, segments=16, metallic=0.86)
    # 20 hardened cutter teeth orbiting continuously around bar perimeter!
    for i in range(20):
        u = ((i / 20.0) + chain_phase) % 1.0
        if u < 0.42:
            f = u / 0.42
            tx, ty, tang = _lerp(0.05, 1.74, f), 0.21, 0.0
        elif u < 0.50:
            a = _lerp(math.pi * 0.5, -math.pi * 0.5, (u - 0.42) / 0.08)
            tx, ty, tang = 1.74 + math.cos(a) * 0.21, math.sin(a) * 0.21, a - math.pi * 0.5
        elif u < 0.92:
            f = (u - 0.50) / 0.42
            tx, ty, tang = _lerp(1.74, 0.05, f), -0.21, math.pi
        else:
            a = _lerp(-math.pi * 0.5, math.pi * 0.5, (u - 0.92) / 0.08)
            tx, ty, tang = 0.05 - math.cos(a) * 0.21, math.sin(a) * 0.21, a + math.pi * 0.5
        sc.add_box(_w(tx, ty, 0.0), (0.095 * s, 0.065 * s, 0.085 * s), STEEL_BRIGHT, rot=(0.0, yaw, kick_pitch + tang), metallic=0.88)

    # Open side clutch drum + steel brake band + over-center toggle spring (visible when open_clutch=True!)
    drum_c = _w(-0.08, 0.0, 0.30)
    if open_clutch:
        sc.add_gear_3d(drum_c, 0.28 * s, 0.14 * s, 10, -chain_phase * 25.0, STEEL_BRIGHT, rot=(0.0, yaw, kick_pitch), metallic=0.90)
        band_r = _lerp(0.35, 0.295, band_clamp)
        band_col = EMERALD if lock_glow > 0.45 else (DANGER if band_clamp > 0.45 else BAND_RED)
        sc.add_torus(drum_c, band_r * s, 0.044 * s, band_col, rot=(0.0, yaw, kick_pitch), major_segments=22, minor_segments=6, metallic=0.82, emissive=0.45 * max(band_clamp, lock_glow))
        sc.add_coil_spring(_w(-0.56, -0.14, 0.32), _w(-0.26, 0.16 - band_clamp * 0.10, 0.32), coil_radius=0.075 * s, wire_radius=0.022 * s, turns=5, rgb=SPRING_GOLD, steps_per_turn=10, metallic=0.88)

    return {
        "rear_handle": rear_h,
        "front_handle": front_h,
        "guard": guard_top,
        "nose_tip": _w(1.88, 0.14, 0.0),
        "drum": drum_c,
    }


def _add_oak_log(sc: Scene3D, center: tuple[float, float, float], yaw: float = -0.18, scale: float = 1.0) -> None:
    """Textured cylindrical oak timber log for chainsaw kickback demonstration."""
    c = np.array(center, dtype=np.float32)
    R = rot_matrix(0.0, yaw, 0.0)
    s = scale

    def _w(lx: float, ly: float, lz: float) -> tuple[float, float, float]:
        return tuple((c + R @ np.array([lx * s, ly * s, lz * s], dtype=np.float32)).tolist())

    sc.add_cylinder(_w(0.0, 0.0, -0.78), _w(0.0, 0.0, 0.78), 0.46 * s, 0.46 * s, LOG_BARK, segments=18, metallic=0.14, texture="matte")
    sc.add_cylinder(_w(0.0, 0.0, 0.76), _w(0.0, 0.0, 0.80), 0.42 * s, 0.42 * s, LOG_CORE, segments=18, metallic=0.12)


@register_scene("ep26_chainsaw_kickback_brake")
class ChainsawKickbackBrakeScene(EpisodeScene):
    """10-beat Engine v4.2.1 + BOLT v5.2 Chainsaw Inertia Kickback Brake episode with dual 2-bone IK & 0.06s clutch-drum clamp."""

    slug = "ep26_chainsaw_kickback_brake"
    episode_id = "ep26"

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
        cam = Camera3D(eye=(-0.15, 0.42, 6.45 if is_cover else 5.55), target=(0.15, -0.05, 0.0), fov_deg=41.0, cy_offset=20.0)
        sc = Scene3D(cam)
        sc.add_floor_grid(y_level=-1.52, span=11.0, step=1.0, rgb=(42, 74, 128), t=1.6, particles=True)
        pts = _add_chainsaw_assembly(sc, (0.08, -0.05, 0.0), chain_phase=0.25, kick_pitch=0.32, guard_trip=1.0, band_clamp=1.0, open_clutch=True, yaw=-0.20, scale=1.08)
        _add_oak_log(sc, (1.85, -0.58, -0.15), yaw=-0.20, scale=0.88)
        sc.add_spark_burst(pts["nose_tip"], (-0.4, 0.85, 0.5), t_local=0.12, count=20, spread=0.78, speed=2.4, seed=26)
        bgr = sc.render_to_bgr(self.bg_alert_bgr, focus_depth=cam.depth_of(pts["drum"]), dof_strength=0.35, dof_range=1.9, vignette=0.22, depth_haze=0.12)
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
        _, scene_key = self.beat_map.get(beat_id, ("ISO_WIDE", "chainsaw_kickback_hero"))
        b_idx = self.beat_index.get(beat_id, 0)
        overall_progress = (b_idx + beat_progress) / max(1.0, float(len(self.beat_index)))

        telemetry_cfg: dict[str, tuple[str, str, str, bool, str, str, int, str | None]] = {
            "chainsaw_kickback_hero": ("50 MPH", "BRAKE", "0.06 SEC", False, "attn", "attn", 0, None),
            "bolt_holds_chainsaw_kickback_zone": ("DANGER", "ZONE", "UPPER NOSE", False, "danger", "danger", 1, "UPPER TIP TRIGGERS KICKBACK!"),
            "chain_brake_parts_exploded_3plane": ("CUTAWAY", "BRAKE", "3 PARTS", False, "info", "info", 2, "WHAT'S INSIDE?"),
            "brake_band_open_free_spin": ("NORMAL", "CHAIN", "50 MPH CUT", False, "info", "info", 2, "BAND STAYS OPEN TO CUT"),
            "inertia_guard_snaps_forward": ("KICKBACK", "GUARD", "INERTIA TRIP", True, "danger", "danger", 3, "INERTIA SNAPS GUARD FORWARD"),
            "toggle_spring_unleashes_band": ("0.02 SEC", "TOGGLE", "SPRING SNAP!", True, "danger", "danger", 3, "OVER-CENTER SPRING UNLEASHES"),
            "steel_band_clamps_clutch_macro": ("0.05X", "DRUM", "CLAMPED DEAD", True, "attn", "attn", 4, "STEEL BAND STRANGLES DRUM"),
            "chainsaw_stopped_60ms_climax": ("0.06 SEC", "CHAIN", "0 MPH SAFE!", True, "safe", "safe", 4, "5X FASTER THAN HUMAN REFLEX!"),
            "chainsaw_comparison_bars": ("VERDICT", "SENSORS", "0 WATTS", False, "safe", "safe", 4, "PURE INERTIA — ZERO BATTERY"),
            "verdict_cta_card": ("VERDICT", "SENSORS", "0 WATTS", False, "safe", "safe", 4, None),
        }
        spd_lbl, m_lbl, m_val, is_slow, hud_status, plaque_status, step_num, plaque_txt = telemetry_cfg.get(
            scene_key, ("50 MPH", "BRAKE", "0.06 SEC", False, "info", "info", 0, None)
        )

        bg = self.bg_studio_bgr
        if scene_key in ("chainsaw_kickback_hero", "bolt_holds_chainsaw_kickback_zone", "inertia_guard_snaps_forward", "toggle_spring_unleashes_band", "steel_band_clamps_clutch_macro"):
            bg = self.bg_alert_bgr
        elif scene_key in ("chainsaw_stopped_60ms_climax", "chainsaw_comparison_bars", "verdict_cta_card"):
            bg = self.bg_safe_bgr

        focus_depth: float | None = None
        dof_strength = 0.0
        dof_range = 1.24
        dof_bokeh_boost = 0.40
        vignette = 0.22
        depth_haze = 0.13

        cam = Camera3D(eye=(0.0, 0.45, 6.8), target=(0.0, -0.10, 0.0), fov_deg=41.0, cy_offset=42.0)
        sc = Scene3D(cam)
        labels_to_draw: list[tuple[str, int, int, tuple[int, int, int], tuple[int, int] | None]] = []
        gauge_spec: tuple[int, int, int, float, str, str, bool] | None = None

        # BEAT 1: SHARP FRAME 0 HERO (dof<=0.45 at t=0!) — BOLT dual-hand IK grips chainsaw -> nose kicks -> 0.06s brake!
        if scene_key == "chainsaw_kickback_hero":
            bp = beat_progress
            hit_bp = 0.42
            kick_f = 0.0 if bp < hit_bp else clamp(spring_step(bp - hit_bp, 0.0, duration=0.22, stiffness=28.0, damping=0.58), 0.0, 1.0)
            t_after = max(0.0, (bp - hit_bp) * 5.0)
            sx, sy, _ = impact_kick_3d(t_after, [(0.0, 0.14, (-0.7, 1.0, 0.0))]) if bp >= hit_bp else (0.0, 0.0, 0.0)
            cam = Camera3D(eye=(-0.15 + sx, 0.56 + sy, 6.95), target=(0.12, -0.18, 0.0), fov_deg=41.0, cy_offset=42.0)
            sc = Scene3D(cam)
            sc.add_floor_grid(y_level=-1.45, span=12.0, step=1.0, rgb=(34, 72, 126), t=t, particles=True)
            _add_oak_log(sc, (1.82, -0.68, -0.10), yaw=-0.20, scale=0.84)
            ch_phase = (t * 0.95) if bp < hit_bp else (hit_bp * 5.0 * 0.95)
            pts = _add_chainsaw_assembly(
                sc,
                (0.16, -0.18 + 0.18 * kick_f, 0.25),
                chain_phase=ch_phase,
                kick_pitch=0.42 * kick_f,
                guard_trip=kick_f,
                band_clamp=kick_f,
                open_clutch=True,
                lock_glow=kick_f,
                yaw=-0.18,
                scale=0.88,
            )
            if hit_bp <= bp < hit_bp + 0.22:
                sc.add_spark_burst(pts["nose_tip"], (-0.4, 0.9, 0.4), t_local=(bp - hit_bp) * 4.5, count=22, spread=0.82, speed=2.6, seed=26)
            add_crash_test_dummy(
                sc,
                pos=(-1.38, -0.42, 0.45),
                scale=0.74,
                yaw=0.52,
                pose="push_operate",
                emotion="curious" if bp < hit_bp else "shock",
                t=t,
                show_legs=True,
                r_hand_target=pts["rear_handle"],
                l_hand_target=pts["front_handle"],
                hand_ik_weight=1.0,
                look_yaw=0.28,
            )
            focus_depth = cam.depth_of(pts["drum"] if bp >= hit_bp else pts["nose_tip"])
            dof_strength = _lerp(0.24, 0.74, smootherstep(0.06, 0.24, bp))
            dof_range = 1.45
            u, v, _, _ = cam.project_point(pts["drum"] if bp >= hit_bp else pts["nose_tip"])
            labels_to_draw.append(("CHAIN STOPPED IN 0.06 SEC!" if bp >= hit_bp else "50 MPH CHAIN KICKBACK!", 465, 560, EMERALD if bp >= hit_bp else AMBER, (int(u), int(v))))

        # BEAT 2: BOLT DEMONSTRATES UPPER-NOSE KICKBACK ZONE!
        elif scene_key == "bolt_holds_chainsaw_kickback_zone":
            bp = beat_progress
            cam = Camera3D(eye=(0.05, 0.48, 6.55), target=(0.18, -0.15, 0.0), fov_deg=41.0, cy_offset=42.0)
            sc = Scene3D(cam)
            sc.add_floor_grid(y_level=-1.45, span=12.0, step=1.0, rgb=(34, 72, 126), t=t, particles=True)
            _add_oak_log(sc, (1.88, -0.62, -0.05), yaw=-0.18, scale=0.86)
            kick_w = 0.26 * smootherstep(0.45, 0.85, bp)
            pts = _add_chainsaw_assembly(sc, (0.20, -0.16, 0.22), chain_phase=t * 0.90, kick_pitch=kick_w, yaw=-0.16, scale=0.90)
            sc.add_sphere(pts["nose_tip"], 0.16, DANGER, emissive=0.78, bloom=True)
            sc.add_arrow_3d((1.88, 0.12, 0.35), (1.35, 0.96, 0.35), DANGER, shaft_r=0.058, head_r=0.15)
            add_crash_test_dummy(sc, pos=(-1.32, -0.42, 0.42), scale=0.74, yaw=0.52, pose="push_operate", emotion="curious", t=t, show_legs=True, r_hand_target=pts["rear_handle"], l_hand_target=pts["front_handle"], hand_ik_weight=1.0)
            focus_depth = cam.depth_of(pts["nose_tip"])
            dof_strength = 0.76
            dof_range = 1.35
            u, v, _, _ = cam.project_point(pts["nose_tip"])
            labels_to_draw.append(("UPPER NOSE = KICKBACK ZONE!", 455, 520, DANGER, (int(u), int(v))))

        # BEAT 3: 3-PLANE RACK FOCUS INSIDE CHAIN BRAKE (H-09: 'WHAT'S INSIDE?')
        elif scene_key == "chain_brake_parts_exploded_3plane":
            bp = beat_progress
            sweep = smootherstep(0.05, 0.92, bp)
            cam = Camera3D(eye=(_lerp(-0.85, 0.85, sweep), 0.42, 6.15), target=(_lerp(-0.65, 0.75, sweep), -0.08, 0.0), fov_deg=41.0, cy_offset=42.0)
            sc = Scene3D(cam)
            sc.add_floor_grid(y_level=-1.65, span=12.0, step=1.0, rgb=(34, 72, 126), t=t, particles=True)
            for seg in range(12):
                x0 = -1.65 + seg * 0.28
                sc.add_line_3d((x0, -0.05, 0.0), (x0 + 0.14, -0.05, 0.0), CYAN, width=3)

            s1 = (-1.35, 0.02, 0.35)
            sc.add_box(s1, (0.20, 0.82, 0.52), SAW_DARK, rot=(0.0, 0.12, -0.25), metallic=0.45)
            s2 = (0.0, -0.05, 0.0)
            sc.add_coil_spring((-0.38, -0.22, 0.0), (0.38, 0.18, 0.0), coil_radius=0.14, wire_radius=0.036, turns=6, rgb=SPRING_GOLD, steps_per_turn=12, metallic=0.88)
            s3 = (1.35, -0.05, -0.35)
            sc.add_gear_3d(s3, 0.44, 0.16, 10, t * 2.5, STEEL_BRIGHT, rot=(0.0, -0.10, 0.0), metallic=0.90)
            sc.add_torus(s3, 0.56, 0.055, BAND_RED, rot=(0.0, -0.10, 0.0), major_segments=20, minor_segments=6, metallic=0.84)

            if sweep < 0.34:
                focus_depth = cam.depth_of(s1)
                u, v, _, _ = cam.project_point(s1)
                labels_to_draw.append(("1. WEIGHTED INERTIA GUARD", 455, 520, AMBER, (int(u), int(v))))
            elif sweep < 0.67:
                focus_depth = cam.depth_of(s2)
                u, v, _, _ = cam.project_point(s2)
                labels_to_draw.append(("2. COCKED COIL BRAKE SPRING", 455, 520, SPRING_GOLD, (int(u), int(v))))
            else:
                focus_depth = cam.depth_of(s3)
                u, v, _, _ = cam.project_point(s3)
                labels_to_draw.append(("3. STEEL BRAKE BAND + DRUM", 455, 520, BAND_RED, (int(u), int(v))))
            dof_strength = 0.88
            dof_range = 1.18

        # BEAT 4: NORMAL CUT — OPEN STEEL BAND CLEARS SPINNING CLUTCH DRUM!
        elif scene_key == "brake_band_open_free_spin":
            cam = Camera3D(eye=(0.0, 0.25, 4.75), target=(-0.10, 0.0, 0.0), fov_deg=41.0, cy_offset=42.0)
            sc = Scene3D(cam)
            sc.add_floor_grid(y_level=-1.55, span=10.0, step=1.0, rgb=(34, 72, 126), t=t, particles=True)
            pts = _add_chainsaw_assembly(sc, (0.0, 0.0, 0.0), chain_phase=t * 0.95, open_clutch=True, band_clamp=0.0, yaw=-0.10, scale=1.35)
            sc.add_arrow_3d((-0.45, 0.72, 0.52), (0.35, 0.72, 0.52), CYAN, shaft_r=0.052, head_r=0.14)
            focus_depth = cam.depth_of(pts["drum"])
            dof_strength = 0.82
            dof_range = 1.22
            u, v, _, _ = cam.project_point(pts["drum"])
            labels_to_draw.append(("OPEN BAND -> 50 MPH FREE SPIN", 455, 520, CYAN, (int(u), int(v))))

        # BEAT 5: KICKBACK INERTIA SNAPS WEIGHTED FRONT GUARD FORWARD!
        elif scene_key == "inertia_guard_snaps_forward":
            bp = beat_progress
            trip = clamp(spring_step(bp, 0.16, duration=0.42, stiffness=26.0, damping=0.58), 0.0, 1.0)
            cam = Camera3D(eye=(0.05, 0.35, 5.25), target=(0.0, 0.10, 0.0), fov_deg=41.0, cy_offset=42.0)
            sc = Scene3D(cam)
            sc.add_floor_grid(y_level=-1.55, span=10.0, step=1.0, rgb=(42, 74, 128), t=t, particles=True)
            pts = _add_chainsaw_assembly(sc, (0.0, -0.05, 0.0), chain_phase=t * 0.7, kick_pitch=0.32 * trip, guard_trip=trip, band_clamp=0.25 * trip, open_clutch=True, yaw=-0.14, scale=1.22)
            sc.add_arrow_3d((-0.05, 0.95, 0.45), (0.68, 0.65, 0.45), DANGER, shaft_r=0.058, head_r=0.15)
            focus_depth = cam.depth_of(pts["guard"])
            dof_strength = 0.84
            dof_range = 1.20
            u, v, _, _ = cam.project_point(pts["guard"])
            labels_to_draw.append(("INERTIA TRIPS GUARD — NO HAND!", 455, 520, DANGER, (int(u), int(v))))

        # BEAT 6: OVER-CENTER KNEE TOGGLE UNLEASHES SPRING + BIG r=130 CHAIN SPEED GAUGE!
        elif scene_key == "toggle_spring_unleashes_band":
            bp = beat_progress
            snap = clamp(spring_step(bp, 0.16, duration=0.48, stiffness=26.0, damping=0.56), 0.0, 1.0)
            mph = int(round(_lerp(50.0, 4.0, snap)))
            m_val = f"{mph} MPH"
            cam = Camera3D(eye=(0.05, 0.30, 5.55), target=(0.0, -0.45, 0.0), fov_deg=41.0, cy_offset=10.0)
            sc = Scene3D(cam)
            sc.add_floor_grid(y_level=-1.65, span=10.0, step=1.0, rgb=(42, 74, 128), t=t, particles=True)
            pts = _add_chainsaw_assembly(sc, (0.25, 0.20, 0.0), chain_phase=t * 0.4 * (1.0 - snap), guard_trip=1.0, band_clamp=snap, open_clutch=True, yaw=-0.10, scale=1.24)
            sc.add_arrow_3d((-0.65, 0.10, 0.52), (-0.05, 0.25, 0.52), SPRING_GOLD, shaft_r=0.055, head_r=0.14)
            focus_depth = cam.depth_of(pts["drum"])
            dof_strength = 0.84
            dof_range = 1.20
            u, v, _, _ = cam.project_point(pts["drum"])
            labels_to_draw.append(("SPRING SNAPS STEEL BAND TIGHT!", 455, 520, SPRING_GOLD, (int(u), int(v))))
            gauge_spec = (205, 1215, 130, mph / 50.0, "CHAIN SPEED", f"{mph} MPH", False)

        # BEAT 7: STEEL BAND STRANGLES SPINNING CLUTCH DRUM WITH GOLDEN SPARKS!
        elif scene_key == "steel_band_clamps_clutch_macro":
            bp = beat_progress
            clamp_f = smootherstep(0.10, 0.55, bp)
            sx, sy, _ = impact_kick_3d(max(0.0, (bp - 0.18) * 4.5), [(0.0, 0.11, (-0.8, 0.6, 0.0))]) if bp >= 0.18 else (0.0, 0.0, 0.0)
            cam = Camera3D(eye=(0.05 + sx, 0.18 + sy, 4.15), target=(-0.05, 0.0, 0.0), fov_deg=40.0, cy_offset=42.0)
            sc = Scene3D(cam)
            sc.add_floor_grid(y_level=-1.65, span=10.0, step=1.0, rgb=(42, 74, 128), t=t, particles=True)
            pts = _add_chainsaw_assembly(sc, (0.0, 0.0, 0.0), chain_phase=0.18 * (1.0 - clamp_f), guard_trip=1.0, band_clamp=clamp_f, open_clutch=True, yaw=-0.06, scale=1.45)
            if 0.18 <= bp <= 0.68:
                sc.add_spark_burst(pts["drum"], (0.0, 0.75, 0.65), t_local=(bp - 0.18) * 3.8, count=28, spread=0.88, speed=2.6, seed=27)
            focus_depth = cam.depth_of(pts["drum"])
            dof_strength = 0.86
            dof_range = 1.15
            u, v, _, _ = cam.project_point(pts["drum"])
            labels_to_draw.append(("STEEL BAND LOCKS CLUTCH DRUM!", 455, 520, AMBER, (int(u), int(v))))

        # BEAT 8: CLIMAX — CHAIN DEAD AT 0 MPH IN 0.06 SECONDS + GREEN GAUGE!
        elif scene_key == "chainsaw_stopped_60ms_climax":
            bp = beat_progress
            glow = smootherstep(0.10, 0.55, bp)
            cam = Camera3D(eye=(0.05, 0.30, 5.55), target=(0.05, -0.45, 0.0), fov_deg=41.0, cy_offset=10.0)
            sc = Scene3D(cam)
            sc.add_floor_grid(y_level=-1.65, span=10.0, step=1.0, rgb=(34, 72, 126), t=t, particles=True)
            pts = _add_chainsaw_assembly(sc, (0.20, 0.20, 0.0), chain_phase=0.18, kick_pitch=0.18, guard_trip=1.0, band_clamp=1.0, open_clutch=True, lock_glow=glow, yaw=-0.14, scale=1.18)
            focus_depth = cam.depth_of(pts["drum"])
            dof_strength = 0.80
            dof_range = 1.24
            u, v, _, _ = cam.project_point(pts["drum"])
            labels_to_draw.append(("DEAD STOP IN 0.06 SECONDS!", 455, 520, EMERALD, (int(u), int(v))))
            gauge_spec = (205, 1215, 130, 1.0, "STOP TIME", "0.06 SEC!", True)

        # BEAT 9: COMPARISON BARS (H-10 & H-11: 0.0 empty track for 0 WATTS!)
        elif scene_key == "chainsaw_comparison_bars":
            cam = Camera3D(eye=(0.24 * math.sin(t * 0.7), 0.45, 7.80), target=(0.0, -1.12, 0.0), fov_deg=41.0, cy_offset=0.0)
            sc = Scene3D(cam)
            sc.add_floor_grid(y_level=-1.52, span=11.0, step=1.0, rgb=(34, 72, 126), t=t, particles=True)
            _add_chainsaw_assembly(sc, (0.78, -0.05, -0.35), chain_phase=0.18, guard_trip=1.0, band_clamp=1.0, open_clutch=True, lock_glow=1.0, yaw=-0.28, scale=0.84)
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

        if scene_key == "chainsaw_comparison_bars" and beat_progress >= 0.20:
            reveal_p = clamp((beat_progress - 0.20) / 0.45)
            draw_comparison_bars(
                draw,
                x0=68,
                y0=1025,
                width=784,
                height=315,
                items=[
                    ("HUMAN REACTION TIME", "300 MS", 1.0, SEMANTIC_TOKENS["info"]),
                    ("CHAIN BRAKE STOP", "60 MS", 0.20, SEMANTIC_TOKENS["safe"]),
                    ("BATTERY OR SENSORS", "0 WATTS", 0.0, SEMANTIC_TOKENS["safe"]),
                ],
                progress=reveal_p,
                palette=p,
                font_path=self.font_black,
            )

        elif scene_key == "verdict_cta_card":
            draw_diegetic_follow_sign(draw, t, p, self.font_black, self.font_bold, x0=380, y0=415, width=470, height=465)
            draw_comment_prompt_card(draw, question="EVER FELT SAW KICKBACK?", palette=p, font_black=self.font_black, font_bold=self.font_bold, y0=945, prompt="ANSWER IN THE COMMENTS", x0=365, x1=852)
