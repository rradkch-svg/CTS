"""Episode 23 (B): How a Seatbelt LOCKS Without Any Sensors — Engine v4.2.1 + BOLT v5.2 Sculpted Torso, 2-Bone Hand IK Strap Pull, Open Cutaway Car Cabin & Inertia Pendulum Retractor."""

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

CAR_BLUE = (46, 98, 162)
CAR_TRIM = (34, 44, 58)
SEAT_DARK = (42, 48, 60)
WEBBING_DARK = (32, 38, 48)
STEEL_BRIGHT = (210, 224, 238)
STEEL_MID = (128, 144, 166)
BRASS_GOLD = (240, 186, 54)
PAWL_RED = (224, 52, 66)
CYAN = (0, 212, 255)
EMERALD = (46, 229, 139)
DANGER = (255, 46, 76)
AMBER = (255, 176, 32)


def _lerp(a: float, b: float, f: float) -> float:
    return a + (b - a) * f


def _add_retractor_mechanism(
    sc: Scene3D,
    center: tuple[float, float, float],
    *,
    spool_ang: float,
    pendulum_tilt: float = 0.0,
    pawl_engage: float = 0.0,
    clutch_fling: float = 0.0,
    strap_pull: float = 0.0,
    lock_glow: float = 0.0,
    show_frame: bool = True,
    show_strap: bool = True,
    yaw: float = -0.22,
    scale: float = 1.0,
) -> dict[str, tuple[float, float, float]]:
    """Precision 3D seatbelt retractor: steel frame, webbing spool, toothed ratchet wheel, brass inertia pendulum & locking pawl."""
    c = np.array(center, dtype=np.float32)
    R = rot_matrix(0.0, yaw, 0.0)
    s = scale

    def _w(lx: float, ly: float, lz: float) -> tuple[float, float, float]:
        return tuple((c + R @ np.array([lx * s, ly * s, lz * s], dtype=np.float32)).tolist())

    # Open U-shaped steel retractor housing (backplate + top/bottom brackets so internal gear & pendulum stay 100% visible!)
    if show_frame:
        sc.add_box(_w(0.0, 0.0, -0.34), (1.36 * s, 1.54 * s, 0.10 * s), CAR_TRIM, rot=(0.0, yaw, 0.0), metallic=0.68, texture="cast_iron")
        sc.add_box(_w(0.0, 0.74, -0.02), (1.36 * s, 0.10 * s, 0.72 * s), STEEL_MID, rot=(0.0, yaw, 0.0), metallic=0.78)
        sc.add_box(_w(0.0, -0.74, -0.02), (1.36 * s, 0.10 * s, 0.72 * s), STEEL_MID, rot=(0.0, yaw, 0.0), metallic=0.78)
        sc.add_sphere(_w(0.0, 0.90, -0.02), 0.11 * s, STEEL_BRIGHT, metallic=0.90)

    # Central webbing spool + shaft
    spool_c = _w(0.0, 0.14, 0.0)
    sc.add_cylinder(_w(0.0, 0.14, -0.26), _w(0.0, 0.14, 0.24), 0.12 * s, 0.12 * s, STEEL_BRIGHT, segments=14, metallic=0.90)
    sc.add_cylinder(_w(0.0, 0.14, -0.22), _w(0.0, 0.14, 0.06), 0.44 * s, 0.44 * s, WEBBING_DARK, segments=20, metallic=0.22, texture="matte")
    # Clock-spring recoil stripe on spool rim
    sc.add_torus(_w(0.0, 0.14, -0.22), 0.34 * s, 0.032 * s, CYAN, rot=(0.0, yaw, 0.0), major_segments=16, minor_segments=6, emissive=0.40)

    # Front hardened 14-tooth steel ratchet wheel
    ratchet_col = EMERALD if lock_glow > 0.45 else STEEL_BRIGHT
    sc.add_gear_3d(
        _w(0.0, 0.14, 0.16),
        0.54 * s,
        0.13 * s,
        14,
        spool_ang,
        ratchet_col,
        rot=(0.0, yaw, 0.0),
        metallic=0.88,
    )

    # Optional internal centrifugal flyweight clutch levers (Beat 7 backup lock!)
    if clutch_fling > 0.02:
        for side in (-1.0, 1.0):
            a = spool_ang + (0.0 if side > 0 else math.pi)
            r_fly = (0.26 + 0.22 * clutch_fling) * s
            sc.add_box(
                _w(math.cos(a) * (r_fly / s), 0.14 + math.sin(a) * (r_fly / s), 0.28),
                (0.22 * s, 0.10 * s, 0.08 * s),
                AMBER if clutch_fling > 0.5 else BRASS_GOLD,
                rot=(0.0, yaw, a + clutch_fling * 0.45),
                metallic=0.86,
                emissive=0.45 * clutch_fling,
            )
        sc.add_torus(_w(0.0, 0.14, 0.28), 0.60 * s, 0.040 * s, STEEL_MID, rot=(0.0, yaw, 0.0), major_segments=20, minor_segments=6, metallic=0.84)

    # Weighted Brass Inertia Pendulum suspended cleanly below ratchet wheel!
    piv_l = (0.0, -0.28, 0.22)
    pend_len = 0.36
    bob_lx = piv_l[0] + math.sin(pendulum_tilt) * pend_len
    bob_ly = piv_l[1] - math.cos(pendulum_tilt) * pend_len
    pend_pivot = _w(*piv_l)
    pend_bob = _w(bob_lx, bob_ly, 0.22)
    sc.add_sphere(pend_pivot, 0.065 * s, STEEL_BRIGHT, metallic=0.90)
    sc.add_cylinder(pend_pivot, pend_bob, 0.035 * s, 0.035 * s, STEEL_MID, segments=10, metallic=0.84)
    sc.add_sphere(pend_bob, 0.155 * s, BRASS_GOLD, metallic=0.90, emissive=0.28 * abs(pendulum_tilt))

    # Hardened Crimson Steel Locking Pawl pushed up into ratchet teeth as pendulum tilts!
    pawl_ang = -0.32 + pawl_engage * 0.52
    pawl_lx = -0.44 + pawl_engage * 0.12
    pawl_ly = -0.26 + pawl_engage * 0.16
    pawl_pt = _w(pawl_lx, pawl_ly, 0.22)
    sc.add_sphere(_w(-0.56, -0.34, 0.22), 0.068 * s, STEEL_BRIGHT, metallic=0.90)
    sc.add_box(
        pawl_pt,
        (0.42 * s, 0.11 * s, 0.12 * s),
        EMERALD if lock_glow > 0.45 else PAWL_RED,
        rot=(0.0, yaw, pawl_ang),
        metallic=0.76,
        emissive=0.40 * max(pawl_engage, lock_glow),
    )

    # Woven dark seatbelt strap exiting upward/outward with ergonomic crimson-accent grab buckle for BOLT 2-bone IK!
    handle_lx = -0.52 - strap_pull * 0.52
    handle_ly = 0.54 - strap_pull * 0.42
    strap_handle = _w(handle_lx, handle_ly, 0.16)
    if show_strap:
        sc.add_tube_3d(
            [_w(-0.34, 0.36, -0.06), _w(-0.42, 0.68, 0.08), strap_handle],
            radius=0.055 * s,
            rgb=WEBBING_DARK,
            segments=10,
            metallic=0.18,
        )
        sc.add_box(strap_handle, (0.20 * s, 0.12 * s, 0.09 * s), STEEL_BRIGHT, rot=(0.0, yaw, 0.35), metallic=0.88)
        sc.add_capsule(
            _w(handle_lx - 0.08, handle_ly - 0.02, 0.18),
            _w(handle_lx + 0.08, handle_ly + 0.04, 0.18),
            0.042 * s,
            0.042 * s,
            PAWL_RED,
            metallic=0.40,
            segments=10,
        )

    return {
        "spool": spool_c,
        "ratchet": _w(0.0, 0.14, 0.18),
        "pendulum": pend_bob,
        "pawl": pawl_pt,
        "strap_handle": strap_handle,
    }


def _add_cutaway_car_cabin(
    sc: Scene3D,
    center: tuple[float, float, float],
    *,
    pitch_dive: float = 0.0,
    yaw: float = -0.28,
    scale: float = 1.0,
) -> dict[str, tuple[float, float, float]]:
    """Constitution-compliant cutaway sedan cabin (H-13): chassis floor, wheels, hood, windshield pillar, roof rail, steering wheel & bucket seat."""
    c = np.array(center, dtype=np.float32)
    R = rot_matrix(0.0, yaw, -pitch_dive)
    s = scale

    def _w(lx: float, ly: float, lz: float) -> tuple[float, float, float]:
        return tuple((c + R @ np.array([lx * s, ly * s, lz * s], dtype=np.float32)).tolist())

    sc.add_ground_shadow((center[0], center[1] - 1.15 * s, center[2]), 2.20 * s, 1.25 * s, opacity=0.55)
    # Lower chassis floor pan & rocker sill
    sc.add_box(_w(0.0, -0.78, 0.0), (3.10 * s, 0.18 * s, 1.35 * s), CAR_TRIM, rot=(0.0, yaw, -pitch_dive), metallic=0.55, texture="cast_iron")
    # Hood & trunk rear deck + painted blue body panels
    sc.add_box(_w(1.26, -0.34, 0.0), (0.86 * s, 0.56 * s, 1.36 * s), CAR_BLUE, rot=(0.0, yaw, -pitch_dive), metallic=0.62, texture="painted_metal")
    sc.add_box(_w(-1.32, -0.28, 0.0), (0.58 * s, 0.70 * s, 1.36 * s), CAR_BLUE, rot=(0.0, yaw, -pitch_dive), metallic=0.62, texture="painted_metal")
    # Roof rail + A-pillar windshield + B-pillar retractor column (open front side cutaway so BOLT + seat + legs are 100% visible!)
    sc.add_box(_w(-0.18, 0.88, -0.58), (2.05 * s, 0.12 * s, 0.18 * s), CAR_BLUE, rot=(0.0, yaw, -pitch_dive), metallic=0.64)
    sc.add_cylinder(_w(0.84, -0.06, -0.58), _w(0.32, 0.88, -0.58), 0.07 * s, 0.065 * s, CAR_BLUE, segments=10, metallic=0.68)
    sc.add_box(_w(-0.76, 0.10, -0.56), (0.18 * s, 1.62 * s, 0.18 * s), CAR_TRIM, rot=(0.0, yaw, -pitch_dive), metallic=0.60)
    # Iconic spinning wheels + alloy rims
    for wx in (-1.05, 1.08):
        for wz in (-0.64, 0.64):
            sc.add_cylinder(_w(wx, -0.82, wz - 0.12), _w(wx, -0.82, wz + 0.12), 0.36 * s, 0.36 * s, (26, 30, 38), segments=16, metallic=0.22, texture="rubber_tread")
            sc.add_cylinder(_w(wx, -0.82, wz - 0.13), _w(wx, -0.82, wz + 0.13), 0.21 * s, 0.21 * s, STEEL_BRIGHT, segments=12, metallic=0.86)
    # Bucket car seat + steering column + steering wheel
    sc.add_box(_w(-0.28, -0.50, 0.0), (0.76 * s, 0.18 * s, 0.72 * s), SEAT_DARK, rot=(0.0, yaw, -pitch_dive), metallic=0.24)
    sc.add_box(_w(-0.62, 0.04, 0.0), (0.18 * s, 1.02 * s, 0.70 * s), SEAT_DARK, rot=(0.0, yaw, -pitch_dive + 0.16), metallic=0.24)
    sc.add_cylinder(_w(0.84, -0.14, 0.0), _w(0.38, 0.14, 0.0), 0.055 * s, 0.055 * s, STEEL_MID, segments=10, metallic=0.80)
    sc.add_torus(_w(0.34, 0.16, 0.0), 0.24 * s, 0.036 * s, CAR_TRIM, rot=(0.0, yaw + math.pi * 0.5, 0.35), major_segments=16, minor_segments=6, metallic=0.45)

    # Diagonal seatbelt strap anchored across chest from B-pillar shoulder ring to floor buckle
    d_ring = _w(-0.72, 0.56, -0.44)
    buckle = _w(-0.14, -0.44, 0.36)
    sc.add_tube_3d([_w(-0.74, -0.54, -0.46), d_ring, _w(-0.28, 0.06, 0.18), buckle], radius=0.042 * s, rgb=PAWL_RED, segments=8, metallic=0.22)

    return {"seat_bolt": _w(-0.26, -0.02, 0.02), "b_pillar": _w(-0.74, -0.32, -0.44), "d_ring": d_ring}


@register_scene("ep23_seatbelt_inertia_lock")
class SeatbeltInertiaLockScene(EpisodeScene):
    """10-beat Engine v4.2.1 + BOLT v5.2 Seatbelt Inertia Pendulum episode with 2-bone IK strap pull & open cutaway car cabin."""

    slug = "ep23_seatbelt_inertia_lock"
    episode_id = "ep23"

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
        cam = Camera3D(eye=(-0.18, 0.38, 6.25 if is_cover else 5.50), target=(0.05, -0.08, 0.0), fov_deg=41.0, cy_offset=20.0)
        sc = Scene3D(cam)
        sc.add_floor_grid(y_level=-1.68, span=10.0, step=1.0, rgb=(42, 74, 128), t=1.5, particles=True)
        pts = _add_retractor_mechanism(sc, (0.05, -0.05, 0.0), spool_ang=0.8, pendulum_tilt=0.62, pawl_engage=0.95, lock_glow=0.85, yaw=-0.24, scale=1.22)
        sc.add_spark_burst(pts["pawl"], (-0.4, 0.7, 0.5), t_local=0.14, count=16, spread=0.72, speed=2.2, seed=23)
        bgr = sc.render_to_bgr(self.bg_alert_bgr, focus_depth=cam.depth_of(pts["pendulum"]), dof_strength=0.36, dof_range=1.8, vignette=0.22, depth_haze=0.12)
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
        _, scene_key = self.beat_map.get(beat_id, ("ISO_WIDE", "seatbelt_crash_lock_hero"))
        b_idx = self.beat_index.get(beat_id, 0)
        overall_progress = (b_idx + beat_progress) / max(1.0, float(len(self.beat_index)))

        telemetry_cfg: dict[str, tuple[str, str, str, bool, str, str, int, str | None]] = {
            "seatbelt_crash_lock_hero": ("60 MPH", "HOLD", "5,000 LB", False, "attn", "attn", 0, None),
            "bolt_pulls_strap_smoothly": ("NORMAL", "PULL", "SMOOTH GLIDE", False, "info", "info", 1, "SLOW PULL = UNLOCKED"),
            "retractor_parts_exploded_3plane": ("CUTAWAY", "LOCK", "3 PARTS", False, "info", "info", 2, "WHAT'S INSIDE?"),
            "pendulum_plumb_free_spin": ("CRUISE", "GRAVITY", "PLUMB DOWN", False, "info", "info", 2, "GRAVITY KEEPS WEIGHT LEVEL"),
            "inertia_pendulum_swings_forward": ("BRAKING", "DECEL", "1.5 G FORCE", True, "danger", "danger", 3, "INERTIA SWINGS WEIGHT >0.7G"),
            "pawl_jams_ratchet_gear": ("LOCKING", "PAWL", "TEETH JAM!", True, "danger", "danger", 3, "WEIGHT LIFTS STEEL PAWL"),
            "centrifugal_clutch_backup_lock": ("BACKUP", "CLUTCH", "YANK LOCK", True, "attn", "attn", 4, "SECOND CENTRIFUGAL LOCK"),
            "ratchet_lock_load_climax": ("0.02 SEC", "LOAD", "5,000 LB!", True, "safe", "safe", 4, "TIGHTER PULL = HARDER BITE!"),
            "seatbelt_comparison_bars": ("VERDICT", "POWER", "0 WATTS", False, "safe", "safe", 4, "PURE PHYSICS — ZERO WIRES"),
            "verdict_cta_card": ("VERDICT", "POWER", "0 WATTS", False, "safe", "safe", 4, None),
        }
        spd_lbl, m_lbl, m_val, is_slow, hud_status, plaque_status, step_num, plaque_txt = telemetry_cfg.get(
            scene_key, ("60 MPH", "HOLD", "5,000 LB", False, "info", "info", 0, None)
        )

        bg = self.bg_studio_bgr
        if scene_key in ("seatbelt_crash_lock_hero", "inertia_pendulum_swings_forward", "pawl_jams_ratchet_gear"):
            bg = self.bg_alert_bgr
        elif scene_key in ("ratchet_lock_load_climax", "seatbelt_comparison_bars", "verdict_cta_card"):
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

        # BEAT 1: SHARP FRAME 0 HERO (dof<=0.45 at t=0!) — Open Cutaway Car Cabin + Seated BOLT (show_legs=True!) + Retractor Lock!
        if scene_key == "seatbelt_crash_lock_hero":
            bp = beat_progress
            hit_bp = 0.46
            brake_f = smootherstep(hit_bp, hit_bp + 0.16, bp)
            t_after = max(0.0, (bp - hit_bp) * 5.0)
            sx, sy, _ = impact_kick_3d(t_after, [(0.0, 0.12, (1.0, -0.6, 0.0))]) if bp >= hit_bp else (0.0, 0.0, 0.0)
            cam = Camera3D(
                eye=(-0.18 + sx + 0.14 * math.sin(bp * 2.0), 0.52 + sy, 6.95),
                target=(0.10, -0.22, 0.0),
                fov_deg=41.0,
                cy_offset=42.0,
            )
            sc = Scene3D(cam)
            sc.add_floor_grid(y_level=-1.35, span=12.0, step=1.0, rgb=(34, 72, 126), t=t, particles=True)
            car_pts = _add_cutaway_car_cabin(sc, (-0.52, -0.15, -0.42), pitch_dive=0.09 * brake_f, yaw=-0.20, scale=0.86)
            # H-12: BOLT seated inside open car cabin with show_legs=True!
            add_crash_test_dummy(
                sc,
                pos=car_pts["seat_bolt"],
                scale=0.58,
                yaw=1.22,
                pose="drive_car",
                pose_to="drive_car_shock",
                pose_blend=brake_f,
                emotion="curious" if bp < hit_bp else "shock",
                t=t,
                show_legs=True,
                lean_forward=0.16 * brake_f,
            )
            # Foreground cutaway retractor inset on right showing instant pendulum lock!
            ret_pts = _add_retractor_mechanism(
                sc,
                (1.18, -0.24, 1.45),
                spool_ang=(t * 2.8) if bp < hit_bp else (hit_bp * 5.0 * 2.8),
                pendulum_tilt=0.68 * brake_f,
                pawl_engage=brake_f,
                lock_glow=brake_f,
                show_strap=False,
                yaw=-0.24,
                scale=0.62,
            )
            if hit_bp <= bp < hit_bp + 0.18:
                sc.add_spark_burst(ret_pts["pawl"], (-0.4, 0.8, 0.5), t_local=(bp - hit_bp) * 5.2, count=18, spread=0.75, speed=2.4, seed=23)
            focus_depth = cam.depth_of(ret_pts["pendulum"] if bp > 0.35 else car_pts["seat_bolt"])
            dof_strength = _lerp(0.24, 0.76, smootherstep(0.06, 0.24, bp))
            dof_range = 1.45
            u, v, _, _ = cam.project_point(ret_pts["pendulum"])
            lbl = "INERTIA WEIGHT LOCKS BELT!" if bp >= hit_bp else "ZERO SENSORS OR WIRES"
            labels_to_draw.append((lbl, 470, 560, EMERALD if bp >= hit_bp else AMBER, (int(u), int(v))))

        # BEAT 2: BOLT GRIPS SEATBELT HANDLE WITH 2-BONE IK & PULLS SMOOTHLY!
        elif scene_key == "bolt_pulls_strap_smoothly":
            bp = beat_progress
            pull_f = 0.5 - 0.5 * math.cos(bp * math.tau * 0.85)
            cam = Camera3D(eye=(0.0, 0.42, 6.45), target=(0.05, -0.18, 0.0), fov_deg=41.0, cy_offset=42.0)
            sc = Scene3D(cam)
            sc.add_floor_grid(y_level=-1.48, span=10.0, step=1.0, rgb=(34, 72, 126), t=t, particles=True)
            pts = _add_retractor_mechanism(
                sc,
                (0.76, -0.05, 0.0),
                spool_ang=-pull_f * 2.6,
                pendulum_tilt=0.02 * math.sin(t * 2.0),
                pawl_engage=0.0,
                strap_pull=pull_f,
                show_strap=True,
                yaw=-0.22,
                scale=0.96,
            )
            add_crash_test_dummy(
                sc,
                pos=(-1.28, -0.52, 0.58),
                scale=0.74,
                yaw=0.46,
                pose="push_operate",
                emotion="curious",
                t=t,
                show_legs=True,
                look_yaw=0.26,
                r_hand_target=pts["strap_handle"],
                hand_ik_weight=1.0,
                visor_gaze=(0.65, 0.05),
            )
            focus_depth = cam.depth_of(pts["spool"])
            dof_strength = 0.72
            dof_range = 1.40
            u, v, _, _ = cam.project_point(pts["spool"])
            labels_to_draw.append(("SLOW PULL -> SPOOL GLIDES FREE", 455, 520, CYAN, (int(u), int(v))))

        # BEAT 3: 3-PLANE RACK FOCUS EXPLODED RETRACTOR (H-09: 'WHAT'S INSIDE?')
        elif scene_key == "retractor_parts_exploded_3plane":
            bp = beat_progress
            sweep = smootherstep(0.05, 0.92, bp)
            cam = Camera3D(
                eye=(_lerp(-0.85, 0.85, sweep), 0.42, 6.15),
                target=(_lerp(-0.65, 0.75, sweep), -0.14, 0.0),
                fov_deg=41.0,
                cy_offset=42.0,
            )
            sc = Scene3D(cam)
            sc.add_floor_grid(y_level=-1.65, span=12.0, step=1.0, rgb=(34, 72, 126), t=t, particles=True)
            for seg in range(12):
                x0 = -1.65 + seg * 0.28
                sc.add_line_3d((x0, -0.05, 0.0), (x0 + 0.14, -0.05, 0.0), CYAN, width=3)

            # Station 1: Webbing Spool + Return Spring
            s1 = (-1.35, -0.05, 0.35)
            sc.add_cylinder((-1.35, -0.05, 0.15), (-1.35, -0.05, 0.55), 0.46, 0.46, WEBBING_DARK, segments=20, metallic=0.25)
            sc.add_torus(s1, 0.36, 0.04, CYAN, rot=(0.0, 0.2, 0.0), major_segments=16, minor_segments=6, emissive=0.45)

            # Station 2: 14-Tooth Steel Ratchet Gear
            s2 = (0.0, -0.05, 0.0)
            sc.add_gear_3d(s2, 0.56, 0.16, 14, t * 2.2, STEEL_BRIGHT, rot=(0.0, 0.0, 0.0), metallic=0.90)

            # Station 3: Brass Inertia Pendulum + Red Steel Pawl
            s3 = (1.35, -0.10, -0.35)
            sc.add_cylinder((1.35, 0.20, -0.35), (1.48, -0.34, -0.35), 0.045, 0.045, STEEL_MID, segments=10, metallic=0.84)
            sc.add_sphere((1.48, -0.34, -0.35), 0.22, BRASS_GOLD, metallic=0.90, emissive=0.25)
            sc.add_box((1.05, 0.22, -0.25), (0.48, 0.14, 0.14), PAWL_RED, rot=(0.0, -0.15, 0.25), metallic=0.76)

            if sweep < 0.34:
                focus_depth = cam.depth_of(s1)
                u, v, _, _ = cam.project_point(s1)
                labels_to_draw.append(("1. COILED WEBBING SPOOL", 455, 520, CYAN, (int(u), int(v))))
            elif sweep < 0.67:
                focus_depth = cam.depth_of(s2)
                u, v, _, _ = cam.project_point(s2)
                labels_to_draw.append(("2. HARDENED STEEL RATCHET", 455, 520, STEEL_BRIGHT, (int(u), int(v))))
            else:
                focus_depth = cam.depth_of(s3)
                u, v, _, _ = cam.project_point(s3)
                labels_to_draw.append(("3. BRASS INERTIA PENDULUM", 455, 520, BRASS_GOLD, (int(u), int(v))))
            dof_strength = 0.88
            dof_range = 1.18

        # BEAT 4: NORMAL DRIVING — GRAVITY HOLDS PENDULUM PLUMB STRAIGHT DOWN!
        elif scene_key == "pendulum_plumb_free_spin":
            cam = Camera3D(eye=(0.05, 0.26, 4.95), target=(0.0, -0.05, 0.0), fov_deg=41.0, cy_offset=42.0)
            sc = Scene3D(cam)
            sc.add_floor_grid(y_level=-1.65, span=10.0, step=1.0, rgb=(34, 72, 126), t=t, particles=True)
            pts = _add_retractor_mechanism(sc, (0.0, 0.05, 0.0), spool_ang=t * 3.0, pendulum_tilt=0.04 * math.sin(t * 2.5), pawl_engage=0.0, show_strap=False, yaw=-0.12, scale=1.22)
            sc.add_arrow_3d((0.68, -0.15, 0.38), (0.68, -0.92, 0.38), CYAN, shaft_r=0.055, head_r=0.14)
            focus_depth = cam.depth_of(pts["pendulum"])
            dof_strength = 0.82
            dof_range = 1.24
            u, v, _, _ = cam.project_point(pts["pendulum"])
            labels_to_draw.append(("GRAVITY HOLDS WEIGHT PLUMB", 455, 520, CYAN, (int(u), int(v))))

        # BEAT 5: HARD BRAKING — INERTIA SWINGS PENDULUM FORWARD PAST 0.7G!
        elif scene_key == "inertia_pendulum_swings_forward":
            bp = beat_progress
            tilt_f = smootherstep(0.14, 0.65, bp)
            g_val = _lerp(0.15, 1.50, tilt_f)
            m_val = f"{g_val:.1f} G"
            cam = Camera3D(eye=(_lerp(-0.20, 0.32, tilt_f), 0.22, 4.85), target=(0.08, -0.12, 0.0), fov_deg=41.0, cy_offset=42.0)
            sc = Scene3D(cam)
            sc.add_floor_grid(y_level=-1.65, span=10.0, step=1.0, rgb=(42, 74, 128), t=t, particles=True)
            pts = _add_retractor_mechanism(sc, (0.0, 0.05, 0.0), spool_ang=t * _lerp(3.0, 0.4, tilt_f), pendulum_tilt=0.74 * tilt_f, pawl_engage=0.45 * tilt_f, show_strap=False, yaw=-0.10, scale=1.22)
            sc.add_arrow_3d((-0.25, -0.82, 0.42), (0.85, -0.62, 0.42), DANGER, shaft_r=0.058, head_r=0.15)
            focus_depth = cam.depth_of(pts["pendulum"])
            dof_strength = 0.86
            dof_range = 1.18
            u, v, _, _ = cam.project_point(pts["pendulum"])
            labels_to_draw.append(("INERTIA SWINGS WEIGHT >0.7G!", 455, 520, DANGER, (int(u), int(v))))

        # BEAT 6: TILTED PENDULUM LIFTS STEEL PAWL INTO RATCHET TEETH + BIG r=130 G-FORCE GAUGE!
        elif scene_key == "pawl_jams_ratchet_gear":
            bp = beat_progress
            jam_f = clamp(spring_step(bp, 0.16, duration=0.45, stiffness=24.0, damping=0.58), 0.0, 1.0)
            g_val = _lerp(0.7, 1.5, jam_f)
            m_val = f"{g_val:.1f} G"
            cam = Camera3D(eye=(0.08, 0.32, 5.75), target=(0.05, -0.58, 0.0), fov_deg=41.0, cy_offset=10.0)
            sc = Scene3D(cam)
            sc.add_floor_grid(y_level=-1.75, span=10.0, step=1.0, rgb=(42, 74, 128), t=t, particles=True)
            pts = _add_retractor_mechanism(sc, (0.28, 0.25, 0.0), spool_ang=0.8 + (1.0 - jam_f) * 1.4, pendulum_tilt=0.74, pawl_engage=jam_f, show_strap=False, yaw=-0.12, scale=1.12)
            sc.add_arrow_3d((-0.42, -0.55, 0.42), (-0.18, 0.12, 0.42), PAWL_RED, shaft_r=0.055, head_r=0.14)
            if 0.30 <= bp <= 0.65:
                sc.add_spark_burst(pts["pawl"], (-0.3, 0.8, 0.5), t_local=(bp - 0.30) * 4.0, count=18, spread=0.75, speed=2.2, seed=26)
            focus_depth = cam.depth_of(pts["pawl"])
            dof_strength = 0.84
            dof_range = 1.22
            u, v, _, _ = cam.project_point(pts["pawl"])
            labels_to_draw.append(("STEEL PAWL JAMS RATCHET!", 455, 520, PAWL_RED, (int(u), int(v))))
            gauge_spec = (205, 1215, 130, g_val / 1.5, "BRAKE FORCE", f"{g_val:.1f} G", False)

        # BEAT 7: BACKUP CENTRIFUGAL CLUTCH FLINGS OUTWARD ON SUDDEN STRAP YANK!
        elif scene_key == "centrifugal_clutch_backup_lock":
            bp = beat_progress
            fling_f = clamp(spring_step(bp, 0.22, duration=0.42, stiffness=26.0, damping=0.56), 0.0, 1.0)
            cam = Camera3D(eye=(0.0, 0.25, 4.75), target=(0.0, 0.05, 0.0), fov_deg=41.0, cy_offset=42.0)
            sc = Scene3D(cam)
            sc.add_floor_grid(y_level=-1.68, span=10.0, step=1.0, rgb=(34, 72, 126), t=t, particles=True)
            pts = _add_retractor_mechanism(sc, (0.0, 0.08, 0.0), spool_ang=t * _lerp(5.5, 0.0, fling_f), pendulum_tilt=0.0, pawl_engage=0.0, clutch_fling=0.15 + 0.85 * fling_f, show_strap=False, yaw=-0.06, scale=1.24)
            sc.add_arrow_3d((0.0, 0.24, 0.48), (0.68, 0.56, 0.48), AMBER, shaft_r=0.052, head_r=0.14)
            focus_depth = cam.depth_of(pts["ratchet"])
            dof_strength = 0.86
            dof_range = 1.18
            u, v, _, _ = cam.project_point(pts["ratchet"])
            labels_to_draw.append(("CENTRIFUGAL CLUTCH FLINGS OUT!", 455, 520, AMBER, (int(u), int(v))))

        # BEAT 8: CLIMAX — 20 MS SOLID STEEL LOCK HOLDING 5,000 LB + GREEN GAUGE!
        elif scene_key == "ratchet_lock_load_climax":
            bp = beat_progress
            lock_f = smootherstep(0.12, 0.55, bp)
            cam = Camera3D(eye=(0.08, 0.30, 5.55), target=(0.08, -0.55, 0.0), fov_deg=41.0, cy_offset=10.0)
            sc = Scene3D(cam)
            sc.add_floor_grid(y_level=-1.75, span=10.0, step=1.0, rgb=(34, 72, 126), t=t, particles=True)
            pts = _add_retractor_mechanism(sc, (0.25, 0.24, 0.0), spool_ang=0.82, pendulum_tilt=0.72, pawl_engage=1.0, lock_glow=lock_f, show_strap=True, strap_pull=0.25, yaw=-0.14, scale=1.12)
            sc.add_arrow_3d((-0.25, 0.45, 0.42), (-0.85, 0.05, 0.42), EMERALD, shaft_r=0.058, head_r=0.15)
            focus_depth = cam.depth_of(pts["pawl"])
            dof_strength = 0.82
            dof_range = 1.24
            u, v, _, _ = cam.project_point(pts["pawl"])
            labels_to_draw.append(("5,000 LB HELD — ZERO SLIP!", 455, 520, EMERALD, (int(u), int(v))))
            gauge_spec = (205, 1215, 130, 1.0, "LOCK TIME", "20 MS!", True)

        # BEAT 9: COMPARISON BARS (H-10 & H-11: 0.0 empty track for 0 WATTS!)
        elif scene_key == "seatbelt_comparison_bars":
            cam = Camera3D(eye=(0.24 * math.sin(t * 0.7), 0.42, 7.80), target=(0.0, -1.12, 0.0), fov_deg=41.0, cy_offset=0.0)
            sc = Scene3D(cam)
            sc.add_floor_grid(y_level=-1.52, span=11.0, step=1.0, rgb=(34, 72, 126), t=t, particles=True)
            _add_retractor_mechanism(sc, (0.85, 0.05, -0.35), spool_ang=0.82, pendulum_tilt=0.72, pawl_engage=1.0, lock_glow=1.0, show_strap=False, yaw=-0.28, scale=0.88)
            bolt_pts = add_crash_test_dummy(sc, pos=(-1.28, -0.52, 0.56), scale=0.74, yaw=0.35, pose="celebrate_hop", emotion="excited", t=t, show_legs=True)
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

        if scene_key == "seatbelt_comparison_bars" and beat_progress >= 0.20:
            reveal_p = clamp((beat_progress - 0.20) / 0.45)
            draw_comparison_bars(
                draw,
                x0=68,
                y0=1025,
                width=784,
                height=315,
                items=[
                    ("CRASH LOAD HELD", "5,000 LB", 1.0, SEMANTIC_TOKENS["safe"]),
                    ("TRIGGER THRESHOLD", "0.7 G DECEL", 0.22, SEMANTIC_TOKENS["info"]),
                    ("ELECTRICITY NEEDED", "0 WATTS", 0.0, SEMANTIC_TOKENS["safe"]),
                ],
                progress=reveal_p,
                palette=p,
                font_path=self.font_black,
            )

        elif scene_key == "verdict_cta_card":
            draw_diegetic_follow_sign(draw, t, p, self.font_black, self.font_bold, x0=380, y0=415, width=470, height=465)
            draw_comment_prompt_card(draw, question="TRUST A SEATBELT PENDULUM?", palette=p, font_black=self.font_black, font_bold=self.font_bold, y0=945, prompt="ANSWER IN THE COMMENTS", x0=365, x1=852)
