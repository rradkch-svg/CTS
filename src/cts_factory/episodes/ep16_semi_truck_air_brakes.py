"""Episode 16 (A): Why Semi-Trucks LOCK Up If Brake Lines Snap — Cinema 4-Stop Rack Focus, Fluid BOLT v3, Dual-Chamber Air Brake Cutaway & Mobile PSI Gauge."""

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

TIRE_RUBBER = (34, 40, 48)
RIM_CHROME = (206, 218, 232)
RIM_INNER = (74, 88, 108)
CAST_IRON = (68, 78, 94)
CAST_IRON_DARK = (44, 52, 64)
STEEL_BRIGHT = (198, 214, 232)
STEEL_MID = (128, 146, 170)
SPRING_GOLD = (242, 184, 46)
BRASS = (226, 174, 64)
HOSE_RED = (230, 54, 68)
HOSE_CYAN = (0, 212, 255)
SHOE_LINING = (94, 66, 52)
CAR_BLUE = (46, 118, 212)
CYAN = (0, 212, 255)
EMERALD = (46, 229, 139)
DANGER = (255, 46, 76)
AMBER = (255, 176, 32)


def _lerp(a: float, b: float, t: float) -> float:
    return a + (b - a) * t


def _add_truck_wheel_axle_assembly(
    sc: Scene3D,
    center: tuple[float, float, float],
    wheel_angle: float,
    locked_heat: float = 0.0,
    scale: float = 1.0,
    yaw: float = -0.58,
) -> None:
    """High-detail 3D semi-truck wheel, deep-dish chrome rim, 10 lug nuts, cast-iron drum, dual air chamber & chassis rail."""
    c = np.array(center, dtype=np.float32)
    R = rot_matrix(0.0, yaw, 0.0)
    s = scale

    def _w(lx: float, ly: float, lz: float) -> tuple[float, float, float]:
        return tuple((c + R @ np.array([lx * s, ly * s, lz * s], dtype=np.float32)).tolist())

    sc.add_ground_shadow((center[0], center[1] - 1.36 * s, center[2]), 1.75 * s, 1.45 * s, opacity=0.62)

    # Heavy C-channel chassis frame rail + suspension leaf spring + mudflap w/ hazard reflector
    sc.add_box(_w(0.82, 0.92, -0.15), (0.28 * s, 0.36 * s, 3.00 * s), (36, 46, 62), rot=(0.0, yaw, 0.0), metallic=0.62, texture="cast_iron")
    sc.add_box(_w(0.82, 0.56, -0.05), (0.22 * s, 0.14 * s, 2.20 * s), STEEL_MID, rot=(0.0, yaw, 0.0), metallic=0.74, texture="brushed_steel")
    sc.add_box(_w(-0.14, -0.18, -1.52), (0.86 * s, 1.65 * s, 0.08 * s), (26, 30, 38), rot=(0.0, yaw, 0.0), metallic=0.12, texture="matte")
    sc.add_box(_w(-0.14, 0.52, -1.46), (0.78 * s, 0.14 * s, 0.04 * s), SPRING_GOLD, rot=(0.0, yaw, 0.0), metallic=0.25, emissive=0.25, texture="hazard_plate")

    # Heavy steel axle tube + differential housing
    sc.add_cylinder(_w(-0.15, 0.0, 0.0), _w(2.15, 0.0, 0.0), 0.24 * s, 0.24 * s, CAST_IRON_DARK, segments=18, metallic=0.64, texture="cast_iron")
    sc.add_sphere(_w(1.72, 0.0, 0.0), 0.46 * s, CAST_IRON, metallic=0.68)
    sc.add_bolt_ring(_w(1.72, 0.0, 0.40), 0.29 * s, count=8, bolt_r=0.032 * s, bolt_len=0.08 * s, rot=(0.0, yaw, 0.0))

    # Twin-chamber steel air brake canister mounted on axle bracket
    sc.add_cylinder(_w(0.76, 0.34, 0.02), _w(0.76, 0.34, 0.46), 0.36 * s, 0.36 * s, CAST_IRON, segments=18, metallic=0.70, texture="cast_iron")
    sc.add_cylinder(_w(0.76, 0.34, 0.46), _w(0.76, 0.34, 0.88), 0.34 * s, 0.34 * s, STEEL_MID, segments=18, metallic=0.76)
    sc.add_torus(_w(0.76, 0.34, 0.46), 0.37 * s, 0.042 * s, RIM_CHROME, rot=(0.0, yaw, 0.0), major_segments=18, minor_segments=8, metallic=0.90)
    sc.add_cylinder(_w(0.76, 0.66, 0.68), _w(0.76, 0.88, 0.68), 0.068 * s, 0.056 * s, BRASS, segments=8, metallic=0.88)

    # Ribbed cast-iron brake drum (heats glowing orange-amber on slam lock)
    drum_rgb = (
        int(_lerp(CAST_IRON[0], 245, locked_heat * 0.65)),
        int(_lerp(CAST_IRON[1], 112, locked_heat * 0.65)),
        int(_lerp(CAST_IRON[2], 46, locked_heat * 0.65)),
    )
    sc.add_cylinder(
        _w(0.16, 0.0, 0.0),
        _w(0.68, 0.0, 0.0),
        0.74 * s,
        0.72 * s,
        drum_rgb,
        segments=20,
        metallic=0.68,
        emissive=locked_heat * 0.50,
        texture="cast_iron",
        bloom=(locked_heat > 0.30),
    )

    # Heavy semi-truck rubber tire + 16 rotating tread lugs
    sc.add_torus(
        _w(-0.18, 0.0, 0.0),
        major_r=0.96 * s,
        minor_r=0.38 * s,
        rgb=TIRE_RUBBER,
        rot=(0.0, yaw + math.pi * 0.5, 0.0),
        major_segments=20,
        minor_segments=8,
        metallic=0.14,
        texture=None,
    )
    for i in range(16):
        ang = wheel_angle + i * (2.0 * math.pi / 16.0)
        sc.add_box(
            _w(-0.18, math.sin(ang) * 1.32, math.cos(ang) * 1.32),
            (0.46 * s, 0.11 * s, 0.16 * s),
            (48, 56, 68),
            rot=(-ang, yaw, 0.0),
            metallic=0.18,
            texture=None,
        )

    # Deep-dish polished steel semi-truck rim + 10 chrome hex lug nuts + 5 hand holes
    sc.add_cylinder(_w(-0.48, 0.0, 0.0), _w(-0.02, 0.0, 0.0), 0.64 * s, 0.66 * s, RIM_CHROME, segments=22, metallic=0.90)
    sc.add_cylinder(_w(-0.51, 0.0, 0.0), _w(-0.44, 0.0, 0.0), 0.54 * s, 0.58 * s, RIM_INNER, segments=20, metallic=0.72)
    sc.add_cylinder(_w(-0.66, 0.0, 0.0), _w(-0.44, 0.0, 0.0), 0.22 * s, 0.25 * s, CAST_IRON, segments=16, metallic=0.80)
    sc.add_bolt_ring(
        _w(-0.49, 0.0, 0.0),
        ring_radius=0.39 * s,
        count=10,
        bolt_r=0.050 * s,
        bolt_len=0.13 * s,
        rot=(0.0, yaw - math.pi * 0.5, 0.0),
        phase=wheel_angle,
        rgb=RIM_CHROME,
        metallic=0.94,
    )
    for hi in range(5):
        ang = wheel_angle + hi * (2.0 * math.pi / 5.0)
        sc.add_cylinder(
            _w(-0.52, math.sin(ang) * 0.50, math.cos(ang) * 0.50),
            _w(-0.47, math.sin(ang) * 0.50, math.cos(ang) * 0.50),
            0.075 * s,
            0.075 * s,
            (18, 24, 34),
            segments=10,
            metallic=0.20,
        )


def _add_car_hydraulic_brake_corner(
    sc: Scene3D,
    center: tuple[float, float, float],
    wheel_angle: float,
    leak_t: float,
    scale: float = 0.80,
) -> tuple[float, float, float]:
    """Passenger car wheel hub + vented disc rotor + red caliper with dripping hydraulic brake-line leak."""
    cx, cy, cz = center
    s = scale
    sc.add_ground_shadow((cx, cy - 1.15 * s, cz), 1.15 * s, 0.95 * s, opacity=0.52)
    # Compact tire ring + painted fender arch hint
    sc.add_torus((cx - 0.14 * s, cy, cz), 0.80 * s, 0.24 * s, TIRE_RUBBER, rot=(0.0, math.pi * 0.5 - 0.35, 0.0), major_segments=18, minor_segments=8, metallic=0.14)
    sc.add_box((cx - 0.05 * s, cy + 1.08 * s, cz - 0.12 * s), (1.35 * s, 0.22 * s, 0.72 * s), CAR_BLUE, rot=(0.0, -0.35, 0.0), metallic=0.68, texture="painted_metal")
    # Vented steel brake disc rotor + lug hub
    sc.add_cylinder((cx + 0.05 * s, cy, cz), (cx + 0.22 * s, cy, cz), 0.58 * s, 0.58 * s, STEEL_BRIGHT, segments=22, metallic=0.88)
    sc.add_bolt_ring((cx + 0.20 * s, cy, cz), 0.24 * s, count=5, bolt_r=0.04 * s, bolt_len=0.09 * s, rot=(0.0, math.pi * 0.5, 0.0), phase=wheel_angle)
    # Red hydraulic brake caliper mounted at top-right of rotor
    cal_pt = (cx + 0.22 * s, cy + 0.44 * s, cz + 0.26 * s)
    sc.add_box(cal_pt, (0.34 * s, 0.42 * s, 0.30 * s), HOSE_RED, metallic=0.62, texture="painted_metal")
    # Cut rubber brake hose dripping red hydraulic fluid onto floor puddle
    hose_end = (cal_pt[0] + 0.34 * s, cal_pt[1] + 0.12 * s, cal_pt[2] + 0.14 * s)
    sc.add_tube_3d([cal_pt, (cal_pt[0] + 0.18 * s, cal_pt[1] + 0.22 * s, cal_pt[2] + 0.10 * s), hose_end], radius=0.040 * s, rgb=(38, 42, 50), segments=8)
    for di in range(4):
        ph = ((leak_t * 2.2 + di * 0.25) % 1.0)
        dy = hose_end[1] - ph * (hose_end[1] - (cy - 1.12 * s))
        sc.add_sphere((hose_end[0] + 0.04 * math.sin(di * 2.0), dy, hose_end[2]), 0.052 * s, DANGER, metallic=0.25, emissive=0.55)
    # Glowing red brake fluid puddle on floor
    sc.add_cylinder((hose_end[0], cy - 1.14 * s, hose_end[2]), (hose_end[0], cy - 1.10 * s, hose_end[2]), 0.38 * s, 0.38 * s, DANGER, segments=18, metallic=0.30, emissive=0.45, alpha=0.72)
    return hose_end


@register_scene("ep16_semi_truck_air_brakes")
class SemiTruckAirBrakesScene(EpisodeScene):
    """10-beat Cinema 3D Semi-Truck Air Brakes episode with 4-stop Rack Focus, fluid BOLT v3 & mobile-readable PSI gauges."""

    slug = "ep16_semi_truck_air_brakes"
    episode_id = "ep16"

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

    def prepare(
        self,
        brand: BrandConfig,
        script: EpisodeScript,
        timeline: AudioTimeline | None = None,
    ) -> None:
        self.brand = brand
        self.script = script
        self.palette = Palette.from_brand(brand)
        w, h = brand.video_spec.width, brand.video_spec.height
        self.bg_studio_bgr = cv2.cvtColor(
            np.array(build_stage_background(w, h, self.palette, spot_color=self.palette.cyan)),
            cv2.COLOR_RGB2BGR,
        )
        self.bg_alert_bgr = cv2.cvtColor(
            np.array(build_stage_background(w, h, self.palette, spot_color=self.palette.danger)),
            cv2.COLOR_RGB2BGR,
        )
        self.bg_safe_bgr = cv2.cvtColor(
            np.array(build_stage_background(w, h, self.palette, spot_color=self.palette.emerald)),
            cv2.COLOR_RGB2BGR,
        )
        self.font_black = str(brand.visual_style.resolve_font_path("primary"))
        self.font_bold = str(brand.visual_style.resolve_font_path("secondary"))
        self.beat_map = {b.id: (b.camera_preset, b.scene_key) for b in script.beats}
        self.beat_index = {b.id: idx for idx, b in enumerate(script.beats)}

    def render_cover_hero(self, img: Image.Image, draw: ImageDraw.ImageDraw, is_cover: bool = True) -> None:
        assert self.palette is not None and self.bg_alert_bgr is not None
        # Dedicated 1:1 safe-crop framing centered comfortably between headline (y<=636) and bottom pill (y>=1424)
        cam = Camera3D(
            eye=(-0.38, 0.36, 7.65 if is_cover else 6.45),
            target=(0.10, -0.02 if is_cover else -0.18, -0.25),
            fov_deg=41.0,
            cy_offset=20.0 if is_cover else 40.0,
        )
        sc = Scene3D(cam)
        sc.add_floor_grid(y_level=-1.68, span=10.0, step=1.0, rgb=(42, 74, 128), t=2.0, particles=True)

        # Hero rear semi-truck wheel + glowing cast-iron brake drum on right
        _add_truck_wheel_axle_assembly(sc, (0.42, -0.15, -1.05), wheel_angle=0.8, locked_heat=0.88, scale=0.96, yaw=-0.54)
        sc.add_spark_burst((0.88, -0.58, -0.68), (0.35, -0.15, 0.85), t_local=0.14, count=22, spread=0.72, speed=2.6, seed=41)

        # Exposed giant 2,500-lb gold coil spring in cutaway foreground-left + severed red air line bursting cyan mist
        sc.add_coil_spring((-1.42, 0.08, 1.38), (-0.42, 0.08, 1.38), coil_radius=0.38, wire_radius=0.078, turns=5, rgb=SPRING_GOLD, metallic=0.90)
        sc.add_tube_3d([(-1.45, -1.45, 2.25), (-1.15, -0.82, 1.96), (-0.76, -0.45, 1.75)], radius=0.064, rgb=HOSE_RED, segments=12, metallic=0.32)
        sc.add_cylinder((-0.82, -0.54, 1.80), (-0.76, -0.45, 1.75), 0.092, 0.086, BRASS, segments=8, metallic=0.88)
        for pi in range(6):
            p_age = pi * 0.16
            sc.add_volumetric_mist(
                (-0.62 + p_age * 0.72, -0.40 + p_age * 0.25, 1.65 - p_age * 0.15),
                radius=0.14 + p_age * 0.24,
                rgb=(188, 240, 255),
                opacity=0.38 * (1.0 - p_age * 0.75),
                bloom=(pi < 3),
            )

        focus_z = cam.depth_of((0.25, -0.10, -0.55))
        bgr = sc.render_to_bgr(
            self.bg_alert_bgr,
            focus_depth=focus_z,
            dof_strength=0.45,
            dof_range=1.85,
            dof_bokeh_boost=0.32,
            vignette=0.22,
            depth_haze=0.12,
        )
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
        _, scene_key = self.beat_map.get(beat_id, ("ISO_WIDE", "hose_snap_truck_lock_hero"))
        b_idx = self.beat_index.get(beat_id, 0)
        overall_progress = (b_idx + beat_progress) / max(1.0, float(len(self.beat_index)))

        # Telemetry HUD table (spd_lbl, m_lbl, m_val, is_slow, hud_status, plaque_status, step_num, plaque_txt)
        telemetry_cfg: dict[str, tuple[str, str, str, bool, str, str, int, str | None]] = {
            "hose_snap_truck_lock_hero": ("LIVE", "AIR LINE", "120 PSI", False, "info", "danger", 0, None),
            "car_vs_truck_hydraulic_fail": ("COMPARE", "RISK", "ZERO BRAKES", False, "danger", "danger", 1, "HYDRAULIC VS AIR"),
            "air_chamber_exploded_3plane": ("CUTAWAY", "SPRING", "2,500 LB", False, "attn", "info", 2, "WHAT'S INSIDE?"),
            "giant_spring_force_closeup": ("FORCE", "SPRING", "2,500 LB", True, "attn", "attn", 2, "2,500 LB SPRING WEAPON"),
            "air_120psi_compresses_spring": ("DRIVE", "AIR LINE", "120 PSI", False, "info", "info", 3, "120 PSI HOLDS IT OPEN"),
            "service_brake_scam_action": ("BRAKE", "S-CAM", "NORMAL", False, "info", "info", 3, "SEPARATE SERVICE BRAKE"),
            "line_snap_pressure_dump": ("ALERT!", "AIR LINE", "0 PSI", True, "danger", "danger", 4, "HOSE SNAP = 0 PSI"),
            "spring_fires_drum_lock_climax": ("0.25X", "DRUM", "LOCKED!", True, "safe", "safe", 4, "0 PSI = FAIL-SAFE LOCK!"),
            "zero_power_failsafe_comparison": ("VERDICT", "POWER", "0 WATTS", False, "safe", "safe", 4, "100% PASSIVE FAIL-SAFE"),
            "verdict_cta_card": ("VERDICT", "POWER", "0 WATTS", False, "safe", "safe", 4, None),
        }
        spd_lbl, m_lbl, m_val, is_slow, hud_status, plaque_status, step_num, plaque_txt = telemetry_cfg.get(
            scene_key, ("LIVE", "AIR LINE", "120 PSI", False, "info", "info", 0, None)
        )

        bg = self.bg_studio_bgr
        if scene_key in ("hose_snap_truck_lock_hero", "car_vs_truck_hydraulic_fail", "line_snap_pressure_dump"):
            bg = self.bg_alert_bgr
        elif scene_key in ("zero_power_failsafe_comparison", "verdict_cta_card"):
            bg = self.bg_safe_bgr

        focus_depth: float | None = None
        dof_strength = 0.0
        dof_range = 1.25
        dof_bokeh_boost = 0.40
        vignette = 0.22
        depth_haze = 0.14

        cam = Camera3D(eye=(0.0, 0.35, 7.6), target=(0.0, -0.10, 0.0), fov_deg=41.0, cy_offset=42.0)
        sc = Scene3D(cam)
        labels_to_draw: list[tuple[str, int, int, tuple[int, int, int], tuple[int, int] | None]] = []
        gauge_spec: tuple[int, int, int, float, str, str, bool] | None = None

        # =====================================================================
        # BEAT 1: FRAME 0 HERO — User-Approved v3 Shot 1 (Fluid BOLT + Hose Snap -> Rack Focus -> Locking Drum)
        # =====================================================================
        if scene_key == "hose_snap_truck_lock_hero":
            bp = beat_progress
            snap_u = max(0.0, bp - 0.34)
            lock_u = max(0.0, bp - 0.68)
            shake_x = 0.0
            shake_y = 0.0
            if 0.0 < snap_u < 0.10:
                amp = (1.0 - snap_u / 0.10) ** 1.4 * 0.050
                shake_x += math.sin(t * 72.0) * amp
                shake_y += math.cos(t * 88.0) * amp
            if 0.0 < lock_u < 0.14:
                amp = (1.0 - lock_u / 0.14) ** 1.4 * 0.072
                shake_x += math.sin(t * 64.0) * amp
                shake_y += math.cos(t * 78.0) * amp

            pull_f = smootherstep(0.42, 0.68, bp)
            drift = smootherstep(0.0, 1.0, bp)
            cam_x = _lerp(-0.92, 0.24, pull_f) + _lerp(-0.06, 0.10, drift) + shake_x
            cam_y = _lerp(0.24, 0.50, pull_f) + math.sin(t * 1.6) * 0.018 + shake_y
            cam_z = _lerp(6.85, 5.75, pull_f) - drift * 0.14
            tgt_x = _lerp(-0.56, 0.58, pull_f)
            tgt_y = _lerp(-0.36, -0.22, pull_f)
            tgt_z = _lerp(1.45, -1.75, pull_f)

            cam = Camera3D(eye=(cam_x, cam_y, cam_z), target=(tgt_x, tgt_y, tgt_z), fov_deg=41.0, cy_offset=42.0)
            sc = Scene3D(cam)
            sc.add_floor_grid(y_level=-1.68, span=10.0, step=1.0, rgb=(34, 72, 126), t=t, particles=True)

            # Background semi-truck wheel & brake drum
            if bp < 0.68:
                wheel_angle = t * 5.2
            else:
                decel = ease_out_cubic(clamp((bp - 0.68) / 0.10, 0.0, 1.0))
                wheel_angle = 3.2 * 5.2 + decel * 0.55
            locked_heat = smootherstep(0.66, 0.80, bp)
            wheel_center = (0.48, -0.28, -1.95)
            _add_truck_wheel_axle_assembly(sc, wheel_center, wheel_angle=wheel_angle, locked_heat=locked_heat, scale=1.02)
            if bp >= 0.67:
                t_loc = (bp - 0.67) * 5.2
                sc.add_spark_burst((0.94, -0.72, -1.55), (0.35, -0.15, 0.85), t_local=t_loc, count=20, spread=0.75, speed=2.8, seed=41)
                sc.add_spark_burst((0.94, 0.15, -1.50), (0.20, 0.65, 0.65), t_local=t_loc, count=14, spread=0.65, speed=2.3, seed=73)

            # Foreground red air hose (bottom-front entry x >= -0.42 — 100% clear of BOLT on left!)
            hose_snapped = bp >= 0.34
            sep = ease_out_cubic(clamp((bp - 0.34) / 0.12, 0.0, 1.0)) if hose_snapped else 0.0
            hose_coupler_pt = (-0.16, -0.44, 2.40)
            whip = math.sin(t * 36.0) * 0.05 * (1.0 - sep * 0.5) * (1.0 if hose_snapped else 0.0)
            left_end = (hose_coupler_pt[0] - 0.10 * sep, hose_coupler_pt[1] - 0.10 * sep + whip, hose_coupler_pt[2] + 0.14 * sep)
            right_start = (hose_coupler_pt[0] + 0.16 * sep, hose_coupler_pt[1] + 0.05 * sep, hose_coupler_pt[2] - 0.16 * sep)

            sc.add_tube_3d([(-0.42, -1.68, 3.22), (-0.36, -1.16, 2.92), (-0.28, -0.74, 2.64), left_end], radius=0.068, rgb=HOSE_RED, segments=12, metallic=0.32)
            sc.add_cylinder((left_end[0] - 0.06, left_end[1] - 0.14, left_end[2] + 0.08), left_end, 0.095, 0.088, BRASS, segments=8, metallic=0.88)
            sc.add_tube_3d([right_start, (0.38, -0.62, 1.32), (0.98, -0.34, -0.18), (1.38, 0.28, -1.65)], radius=0.064, rgb=HOSE_RED, segments=12, metallic=0.32)
            sc.add_cylinder(right_start, (right_start[0] + 0.16, right_start[1] - 0.04, right_start[2] - 0.10), 0.095, 0.088, BRASS, segments=8, metallic=0.88)

            if hose_snapped:
                blast_age = (bp - 0.34) * 5.2
                fade_blast = clamp(1.0 - max(0.0, blast_age - 1.2) / 1.4, 0.0, 1.0)
                if fade_blast > 0.02:
                    for pi in range(8):
                        p_age = ((blast_age * 2.2 + pi * 0.13) % 1.0)
                        mx = left_end[0] + 0.14 + p_age * (0.85 + (pi % 3) * 0.22)
                        my = left_end[1] + 0.18 * p_age + math.sin(pi * 2.3 + t * 5.0) * 0.26 * p_age
                        mz = left_end[2] - p_age * 0.18 + math.cos(pi * 1.9) * 0.14 * p_age
                        sc.add_volumetric_mist((mx, my, mz), radius=0.14 + p_age * 0.34, rgb=(188, 240, 255), opacity=0.36 * (1.0 - p_age * 0.82) * fade_blast, bloom=(p_age < 0.35))
                if blast_age < 0.65:
                    sc.add_spark_burst(hose_coupler_pt, (0.55, 0.50, 0.30), t_local=blast_age, count=14, spread=0.95, speed=2.6, seed=11)

            # Fluid BOLT v3 cleanly left of hose
            recoil_blend = clamp((bp - 0.33) / 0.14, 0.0, 1.0) if bp >= 0.33 else 0.0
            recoil_slide = -0.24 * smootherstep(0.33, 0.48, bp)
            look_back_f = smootherstep(0.46, 0.68, bp)
            bolt_yaw = _lerp(0.68, 0.50, recoil_blend) + 0.18 * look_back_f
            bolt_look_yaw = _lerp(0.28, -0.05, smootherstep(0.33, 0.44, bp)) + 0.52 * look_back_f
            bolt_look_pitch = _lerp(-0.14, 0.15, smootherstep(0.33, 0.44, bp)) - 0.10 * look_back_f
            bolt_emotion = "curious" if bp < 0.34 else ("shock" if bp < 0.58 else ("brace" if bp < 0.72 else "relief"))
            add_crash_test_dummy(
                sc,
                pos=(-1.30 + recoil_slide, -0.88, 2.08 + 0.08 * smootherstep(0.33, 0.48, bp)),
                scale=0.68,
                yaw=bolt_yaw,
                pose="inspect_lean",
                pose_to="startle_recoil",
                pose_blend=recoil_blend,
                emotion=bolt_emotion,
                t=t,
                show_legs=True,
                ground_shadow=True,
                look_yaw=bolt_look_yaw,
                look_pitch=bolt_look_pitch,
            )

            z_near = cam.depth_of(hose_coupler_pt)
            z_far = cam.depth_of((wheel_center[0], wheel_center[1], wheel_center[2] + 0.35))
            focus_depth = _lerp(z_near, z_far, pull_f)
            dof_strength = 0.96
            dof_range = 1.18
            dof_bokeh_boost = 0.42

            if pull_f < 0.30 and bp > 0.12:
                u, v, _, _ = cam.project_point(hose_coupler_pt)
                lbl = "LINE SNAPPED!" if hose_snapped else "120 PSI AIR LINE"
                col = DANGER if hose_snapped else CYAN
                labels_to_draw.append((lbl, int(u) + 120, int(v) - 185, col, (int(u), int(v))))
            elif pull_f > 0.72:
                u, v, _, _ = cam.project_point((wheel_center[0] + 0.15, wheel_center[1] + 0.15, wheel_center[2] + 0.45))
                lbl = "DRUM LOCKED!" if bp >= 0.68 else "BRAKE DRUM"
                col = EMERALD if bp >= 0.68 else AMBER
                labels_to_draw.append((lbl, int(u) - 180, int(v) - 210, col, (int(u), int(v))))

        # =====================================================================
        # BEAT 2: CAR HYDRAULIC LEAK VS SEMI-TRUCK AIR BRAKE (Coordinated Rack Focus!)
        # =====================================================================
        elif scene_key == "car_vs_truck_hydraulic_fail":
            pull_f = smootherstep(0.36, 0.68, beat_progress)
            # Camera moves WITH focus from Front-Left car brake leak -> Mid-Right semi-truck axle!
            cam = Camera3D(
                eye=(_lerp(-1.15, 0.72, pull_f), _lerp(0.38, 0.54, pull_f), _lerp(6.80, 6.20, pull_f)),
                target=(_lerp(-0.92, 0.96, pull_f), -0.22, _lerp(0.92, -0.78, pull_f)),
                fov_deg=41.0,
                cy_offset=42.0,
            )
            sc = Scene3D(cam)
            sc.add_floor_grid(y_level=-1.65, span=10.0, step=1.0, rgb=(34, 72, 126), t=t, particles=True)

            # Front-LEFT: Passenger car disc rotor + leaking red hydraulic fluid
            car_pt = (-1.18, -0.58, 1.15)
            leak_pt = _add_car_hydraulic_brake_corner(sc, car_pt, wheel_angle=t * 4.2, leak_t=t, scale=0.86)
            # Back-RIGHT: Massive locked semi-truck wheel & dual air brake canister
            truck_pt = (1.36, -0.32, -1.08)
            _add_truck_wheel_axle_assembly(sc, truck_pt, wheel_angle=0.5, locked_heat=0.55, scale=0.90, yaw=-0.52)

            # Fluid BOLT standing safely clear between car leak & truck brake
            add_crash_test_dummy(
                sc,
                pos=(-0.34, -0.84, 0.42),
                scale=0.64,
                yaw=_lerp(-0.55, 0.58, pull_f),
                pose="inspect_lean",
                pose_to="point_right",
                pose_blend=pull_f,
                emotion="shock" if pull_f < 0.5 else "curious",
                t=t,
                show_legs=True,
                look_yaw=_lerp(-0.28, 0.32, pull_f),
                look_pitch=-0.08,
            )

            focus_depth = _lerp(cam.depth_of(car_pt), cam.depth_of(truck_pt), pull_f)
            dof_strength = 0.92
            dof_range = 1.24

            if pull_f < 0.42:
                u, v, _, _ = cam.project_point(leak_pt)
                labels_to_draw.append(("CAR LINE CUT = NO BRAKES", 345, 535, DANGER, (int(u), int(v))))
            elif pull_f > 0.58:
                u, v, _, _ = cam.project_point((truck_pt[0], truck_pt[1] + 0.35, truck_pt[2] + 0.35))
                labels_to_draw.append(("SEMI AIR CUT = INSTANT LOCK", 470, 535, EMERALD, (int(u), int(v))))

        # =====================================================================
        # BEAT 3: 3-PLANE EXPLODED AIR CHAMBER — User-Approved v3 Shot 2 (Wrap-Around Orbit!)
        # =====================================================================
        elif scene_key == "air_chamber_exploded_3plane":
            bp = beat_progress
            ex = ease_out_cubic(clamp(bp / 0.22, 0.0, 1.0))
            ax_yaw = 0.46
            R_ax = rot_matrix(0.0, ax_yaw, 0.0)

            def _ax(z_off: float, lx: float = 0.0, ly: float = 0.0, lz: float = 0.0) -> tuple[float, float, float]:
                local = np.array([lx, ly, z_off + lz], dtype=np.float32)
                return tuple((R_ax @ local).tolist())

            front_z = 1.85 * ex
            mid_z = 0.0
            rear_z = -1.85 * ex
            front_pt = _ax(front_z)
            mid_pt = _ax(mid_z)
            rear_pt = _ax(rear_z)

            p1 = smootherstep(0.24, 0.48, bp)
            p2 = smootherstep(0.60, 0.84, bp)
            orbit = _lerp(_lerp(0.14, -0.56, p1), -1.68, p2)
            cam_r = _lerp(_lerp(7.55, 8.20, p1), 7.55, p2)
            cam_y = _lerp(_lerp(0.95, 1.24, p1), 1.56, p2)
            tgt_x = _lerp(_lerp(front_pt[0] * 0.55, mid_pt[0], p1), rear_pt[0] * 0.78, p2)
            tgt_y = _lerp(_lerp(-0.04, 0.0, p1), 0.24, p2)
            tgt_z = _lerp(_lerp(front_pt[2] * 0.55, 0.0, p1), rear_pt[2] * 0.78, p2)

            cam = Camera3D(
                eye=(tgt_x + math.sin(orbit) * cam_r, cam_y, tgt_z + math.cos(orbit) * cam_r),
                target=(tgt_x, tgt_y, tgt_z),
                fov_deg=41.0,
                cy_offset=65.0,
            )
            sc = Scene3D(cam)
            sc.add_floor_grid(y_level=-1.95, span=10.0, step=1.0, rgb=(34, 72, 126), t=t, particles=True)
            sc.add_line_3d(front_pt, rear_pt, (56, 148, 205), width=2, bloom=False)

            # Rear station: cast-iron cap + caging bolt + flange bolts + brass 120 PSI air port
            sc.add_ground_shadow((rear_pt[0], -1.94, rear_pt[2]), 0.95, 0.95, opacity=0.45)
            sc.add_cylinder(_ax(rear_z, 0, 0, -0.68), _ax(rear_z, 0, 0, 0.18), 0.86, 0.90, CAST_IRON, segments=20, metallic=0.68, texture="cast_iron")
            sc.add_torus(_ax(rear_z, 0, 0, -0.66), 0.78, 0.055, CAST_IRON_DARK, rot=(0.0, ax_yaw, 0.0), major_segments=18, minor_segments=8, metallic=0.72)
            sc.add_cylinder(_ax(rear_z, 0, 0, -0.82), _ax(rear_z, 0, 0, -0.66), 0.22, 0.25, STEEL_MID, segments=6, metallic=0.88)
            sc.add_bolt_ring(_ax(rear_z, 0, 0, -0.68), 0.56, count=6, bolt_r=0.046, bolt_len=-0.10, rot=(0.0, ax_yaw, 0.0), rgb=RIM_CHROME, metallic=0.90)
            sc.add_torus(_ax(rear_z, 0, 0, 0.18), 0.91, 0.068, RIM_CHROME, rot=(0.0, ax_yaw, 0.0), major_segments=20, minor_segments=8, metallic=0.90)
            sc.add_bolt_ring(_ax(rear_z, 0, 0, 0.18), 0.78, count=8, bolt_r=0.052, bolt_len=0.14, rot=(0.0, ax_yaw, 0.0), rgb=RIM_CHROME, metallic=0.92)
            sc.add_cylinder(_ax(rear_z, 0, 0.80, -0.25), _ax(rear_z, 0, 1.26, -0.25), 0.14, 0.12, BRASS, segments=10, metallic=0.88)
            sc.add_torus(_ax(rear_z, 0, 1.26, -0.25), 0.14, 0.038, CYAN, rot=(math.pi * 0.5, ax_yaw, 0.0), major_segments=16, minor_segments=8, emissive=0.78, bloom=True)
            if p2 > 0.25:
                for pi in range(4):
                    ph = ((t * 1.4 + pi * 0.25) % 1.0)
                    sc.add_volumetric_mist(_ax(rear_z, 0, 1.60 - ph * 0.44, -0.25), 0.17 + 0.08 * (1.0 - ph), CYAN, opacity=0.38 * (1.0 - ph), bloom=True)

            # Mid station: smooth circular 2,500-lb gold coil spring + diaphragm plate
            sc.add_ground_shadow((mid_pt[0], -1.94, mid_pt[2]), 1.10, 1.10, opacity=0.54)
            sc.add_cylinder(_ax(mid_z, 0, 0, -0.78), _ax(mid_z, 0, 0, -0.62), 0.76, 0.76, STEEL_MID, segments=20, metallic=0.82)
            pulse = 0.05 * math.sin(t * 5.0)
            sc.add_coil_spring(_ax(mid_z, 0, 0, -0.60), _ax(mid_z, 0, 0, 0.62 + pulse), coil_radius=0.56, wire_radius=0.115, turns=5, rgb=SPRING_GOLD, metallic=0.90)
            sc.add_cylinder(_ax(mid_z, 0, 0, -0.64), _ax(mid_z, 0, 0, 0.72), 0.11, 0.11, STEEL_BRIGHT, segments=12, metallic=0.92)
            sc.add_cylinder(_ax(mid_z, 0, 0, 0.62 + pulse), _ax(mid_z, 0, 0, 0.76 + pulse), 0.74, 0.70, CAST_IRON_DARK, segments=20, metallic=0.52)
            sc.add_torus(_ax(mid_z, 0, 0, 0.69 + pulse), 0.74, 0.055, HOSE_CYAN, rot=(0.0, ax_yaw, 0.0), major_segments=20, minor_segments=8, metallic=0.35, emissive=0.52, bloom=True)

            # Front station: pushrod + brass S-cam + dual curved brake shoes
            sc.add_ground_shadow((front_pt[0], -1.94, front_pt[2]), 0.90, 0.90, opacity=0.45)
            sc.add_cylinder(_ax(front_z, 0, 0, -0.58), _ax(front_z, 0, 0, 0.14), 0.105, 0.105, STEEL_BRIGHT, segments=12, metallic=0.90)
            sc.add_cylinder(_ax(front_z, 0, 0, 0.04), _ax(front_z, 0, 0, 0.34), 0.23, 0.23, BRASS, segments=14, metallic=0.90)
            for side in (-1.0, 1.0):
                for seg_i in range(5):
                    ang = -0.82 + seg_i * 0.41
                    sx = side * math.cos(ang) * 0.64
                    sy = math.sin(ang) * 0.64
                    sc.add_box(_ax(front_z, sx, sy, 0.16), (0.14, 0.27, 0.34), STEEL_MID, rot=(0.0, ax_yaw, side * ang), metallic=0.78, texture="brushed_steel")
                    lx = side * math.cos(ang) * 0.76
                    ly = math.sin(ang) * 0.76
                    sc.add_box(_ax(front_z, lx, ly, 0.16), (0.09, 0.26, 0.36), SHOE_LINING, rot=(0.0, ax_yaw, side * ang), metallic=0.18, texture="cast_iron")

            focus_depth = _lerp(_lerp(cam.depth_of(front_pt), cam.depth_of(mid_pt), p1), cam.depth_of(rear_pt), p2)
            dof_strength = 0.96
            dof_range = 1.12
            dof_bokeh_boost = 0.42
            vignette = 0.24

            if p1 < 0.30:
                u, v, _, _ = cam.project_point((front_pt[0] + 0.35, front_pt[1] + 0.55, front_pt[2]))
                labels_to_draw.append(("BRAKE SHOES", int(u) - 90, int(v) - 185, STEEL_BRIGHT, (int(u), int(v))))
            elif p1 > 0.70 and p2 < 0.30:
                u, v, _, _ = cam.project_point((mid_pt[0], mid_pt[1] + 0.56, mid_pt[2]))
                labels_to_draw.append(("2,500 LB SPRING", int(u) - 120, int(v) - 210, AMBER, (int(u), int(v))))
            elif p2 > 0.70:
                u, v, _, _ = cam.project_point(_ax(rear_z, 0, 1.24, -0.25))
                labels_to_draw.append(("120 PSI AIR PORT", int(u) - 60, int(v) - 155, CYAN, (int(u), int(v))))

        # =====================================================================
        # BEAT 4: GIANT 2,500-LB SPRING FORCE MACRO CLOSE-UP
        # =====================================================================
        elif scene_key == "giant_spring_force_closeup":
            comp = 0.24 * math.sin(beat_progress * math.pi)
            orbit_a = _lerp(-0.34, 0.26, smootherstep(0.0, 1.0, beat_progress))
            cam = Camera3D(
                eye=(math.sin(orbit_a) * 5.85, 0.45, math.cos(orbit_a) * 5.85),
                target=(0.0, -0.05, 0.0),
                fov_deg=41.0,
                cy_offset=42.0,
            )
            sc = Scene3D(cam)
            sc.add_floor_grid(y_level=-1.85, span=10.0, step=1.0, rgb=(34, 72, 126), t=t, particles=True)
            sc.add_ground_shadow((0.0, -1.83, 0.0), 1.85, 1.25, opacity=0.58)

            # Heavy steel compression cage housing + thick steel end retainers
            half_len = 1.08 - comp * 0.45
            sc.add_box((-half_len - 0.16, 0.0, 0.0), (0.28, 1.95, 1.55), CAST_IRON, metallic=0.72, texture="cast_iron")
            sc.add_box((half_len + 0.16, 0.0, 0.0), (0.28, 1.95, 1.55), CAST_IRON, metallic=0.72, texture="cast_iron")
            for ty in (-0.84, 0.84):
                sc.add_cylinder((-half_len - 0.25, ty, -0.58), (half_len + 0.25, ty, -0.58), 0.075, 0.075, STEEL_MID, segments=12, metallic=0.84)
            # Massive 2,500-lb gold coil spring flexing with glowing amber outward force arrows
            sc.add_coil_spring((-half_len, 0.0, 0.0), (half_len, 0.0, 0.0), coil_radius=0.68, wire_radius=0.145, turns=5, rgb=SPRING_GOLD, metallic=0.92)
            sc.add_cylinder((-half_len, 0.0, 0.0), (half_len, 0.0, 0.0), 0.14, 0.14, STEEL_BRIGHT, segments=14, metallic=0.90)
            sc.add_arrow_3d((-0.30, 0.96, 0.45), (-1.28, 0.96, 0.45), AMBER, shaft_r=0.068, head_r=0.17)
            sc.add_arrow_3d((0.30, 0.96, 0.45), (1.28, 0.96, 0.45), AMBER, shaft_r=0.068, head_r=0.17)

            focus_depth = cam.depth_of((0.0, 0.0, 0.35))
            dof_strength = 0.76
            dof_range = 1.35

            u, v, _, _ = cam.project_point((0.75, 0.96, 0.45))
            labels_to_draw.append(("2,500 LB OUTWARD FORCE", 445, 520, AMBER, (int(u), int(v))))
            u2, v2, _, _ = cam.project_point((0.0, -0.68, 0.30))
            labels_to_draw.append(("TEMPERED STEEL COIL", 445, 1235, SPRING_GOLD, (int(u2), int(v2))))

        # =====================================================================
        # BEAT 5: 120 PSI AIR COMPRESSES SPRING (Cutaway upper half + BIG r=130 PSI gauge!)
        # =====================================================================
        elif scene_key == "air_120psi_compresses_spring":
            fill_f = smootherstep(0.14, 0.72, beat_progress)
            psi_val = int(round(_lerp(0.0, 120.0, fill_f)))
            m_val = f"{psi_val} PSI"
            # Camera framed slightly higher so cutaway chamber sits cleanly above y=1080 (zero gauge overlap!)
            cam = Camera3D(eye=(-0.25 + 0.55 * fill_f, 0.35, 6.95), target=(0.05, -0.78, 0.0), fov_deg=41.0, cy_offset=10.0)
            sc = Scene3D(cam)
            sc.add_floor_grid(y_level=-1.65, span=10.0, step=1.0, rgb=(34, 72, 126), t=t, particles=True)

            # Onboard steel air tank on right feeding cyan air tube into top brass port
            sc.add_cylinder((1.88, 0.78, -0.72), (1.88, -0.25, -0.72), 0.42, 0.42, STEEL_MID, segments=18, metallic=0.82)
            sc.add_sphere((1.88, 0.78, -0.72), 0.42, STEEL_MID, metallic=0.82)
            sc.add_tube_3d([(1.52, 0.72, -0.58), (1.28, 1.12, -0.18), (0.82, 1.05, 0.0)], radius=0.058, rgb=HOSE_CYAN, segments=10, metallic=0.45)

            # Open 180-deg cutaway chamber centered at (0.0, 0.18, 0.0)
            ch_y = 0.18
            sc.add_box((0.0, ch_y, -0.62), (2.45, 1.48, 0.16), CAST_IRON, metallic=0.68, texture="cast_iron")
            sc.add_box((0.0, ch_y - 0.72, -0.10), (2.45, 0.14, 1.12), CAST_IRON_DARK, metallic=0.64, texture="cast_iron")
            sc.add_box((0.0, ch_y + 0.72, -0.10), (2.45, 0.14, 1.12), CAST_IRON_DARK, metallic=0.64, texture="cast_iron")
            sc.add_box((-1.22, ch_y, -0.10), (0.16, 1.56, 1.14), STEEL_MID, metallic=0.78, texture="brushed_steel")
            sc.add_cylinder((0.82, ch_y + 0.72, 0.0), (0.82, ch_y + 1.08, 0.0), 0.12, 0.10, BRASS, segments=10, metallic=0.88)

            # Diaphragm piston pushed LEFT as 120 PSI cyan air fills right chamber and compresses gold spring!
            piston_x = _lerp(0.68, -0.28, fill_f)
            if fill_f > 0.04:
                cav_w = max(0.08, 1.14 - (piston_x + 0.09))
                cav_cx = (piston_x + 0.09 + 1.14) * 0.5
                sc.add_box((cav_cx, ch_y, -0.08), (cav_w, 1.18, 0.86), CYAN, metallic=0.1, emissive=0.55 * fill_f, alpha=0.48 * fill_f, texture=None, bloom=True)
                for ay in (-0.28, 0.28):
                    sc.add_arrow_3d((1.05, ch_y + ay, 0.22), (piston_x + 0.16, ch_y + ay, 0.22), CYAN, shaft_r=0.045, head_r=0.11)

            sc.add_coil_spring((-1.12, ch_y, -0.08), (piston_x - 0.08, ch_y, -0.08), coil_radius=0.46, wire_radius=0.095, turns=5, rgb=SPRING_GOLD, metallic=0.90)
            sc.add_box((piston_x, ch_y, -0.08), (0.16, 1.24, 0.92), STEEL_BRIGHT, metallic=0.88, texture="brushed_steel")
            sc.add_cylinder((piston_x + 0.08, ch_y, -0.08), (1.72, ch_y, -0.08), 0.095, 0.095, STEEL_BRIGHT, segments=12, metallic=0.90)

            focus_depth = cam.depth_of((0.0, ch_y, 0.0))
            dof_strength = 0.72
            dof_range = 1.45

            u, v, _, _ = cam.project_point((0.68, ch_y + 0.28, 0.22))
            labels_to_draw.append(("120 PSI COMPRESSES SPRING", 455, 520, CYAN, (int(u), int(v))))
            if beat_progress >= 0.18:
                gauge_spec = (205, 1215, 130, psi_val / 120.0, "AIR LINE", f"{psi_val} PSI", False)

        # =====================================================================
        # BEAT 6: NORMAL SERVICE BRAKING (Front Service Chamber + Brass S-Cam)
        # =====================================================================
        elif scene_key == "service_brake_scam_action":
            bp = beat_progress
            pedal_f = math.sin(clamp(bp / 0.85, 0.0, 1.0) * math.pi)
            pull_f = smootherstep(0.32, 0.68, bp)
            # Coordinated camera tracking WITH focus from left service chamber -> right brass S-cam & shoes!
            cam = Camera3D(
                eye=(_lerp(-1.25, 0.65, pull_f), 0.42, _lerp(6.40, 5.25, pull_f)),
                target=(_lerp(-0.55, 0.88, pull_f), -0.06, _lerp(0.85, -1.10, pull_f)),
                fov_deg=41.0,
                cy_offset=48.0,
            )
            sc = Scene3D(cam)
            sc.add_floor_grid(y_level=-1.82, span=10.0, step=1.0, rgb=(34, 72, 126), t=t, particles=True)

            # Near-Left: Front Service Chamber (green/cyan diaphragm pushed smoothly by pedal air)
            sv_pt = (-0.98, 0.0, 1.25)
            sc.add_cylinder((sv_pt[0] - 0.65, 0.0, sv_pt[2]), (sv_pt[0] + 0.25, 0.0, sv_pt[2]), 0.68, 0.68, CAST_IRON, segments=20, metallic=0.68, alpha=0.50, texture="cast_iron")
            sc.add_torus((sv_pt[0] + 0.25, 0.0, sv_pt[2]), 0.70, 0.055, RIM_CHROME, rot=(0.0, math.pi * 0.5, 0.0), major_segments=20, minor_segments=8, metallic=0.90)
            diaph_x = sv_pt[0] - 0.20 + 0.32 * pedal_f
            sc.add_cylinder((diaph_x - 0.06, 0.0, sv_pt[2]), (diaph_x + 0.06, 0.0, sv_pt[2]), 0.60, 0.60, EMERALD, segments=20, metallic=0.35, emissive=0.35 * pedal_f)
            if pedal_f > 0.15:
                sc.add_arrow_3d((sv_pt[0] - 0.58, 0.22, sv_pt[2] + 0.25), (diaph_x - 0.08, 0.22, sv_pt[2] + 0.25), CYAN, shaft_r=0.05, head_r=0.13)

            # Connecting slack-adjuster pushrod to Mid-Right Brass S-Cam + Smoothly Opening Shoes
            cam_pt = (1.12, -0.05, -1.25)
            sc.add_cylinder((diaph_x + 0.06, 0.0, sv_pt[2]), (cam_pt[0] - 0.10, cam_pt[1], cam_pt[2] + 0.10), 0.085, 0.085, STEEL_BRIGHT, segments=12, metallic=0.90)

            scam_twist = pedal_f * 0.68
            sc.add_cylinder((cam_pt[0], cam_pt[1], cam_pt[2] - 0.22), (cam_pt[0], cam_pt[1], cam_pt[2] + 0.34), 0.28, 0.28, BRASS, segments=16, metallic=0.92)
            # S-cam twin lobes rotating smoothly
            for sgn in (-1.0, 1.0):
                lx = cam_pt[0] + math.cos(scam_twist) * sgn * 0.28
                ly = cam_pt[1] + math.sin(scam_twist) * sgn * 0.28
                sc.add_cylinder((lx, ly, cam_pt[2] - 0.16), (lx, ly, cam_pt[2] + 0.26), 0.16, 0.16, BRASS, segments=12, metallic=0.92)

            shoe_r = _lerp(0.68, 0.88, pedal_f)
            sc.add_torus(cam_pt, 1.12, 0.15, CAST_IRON, major_segments=22, minor_segments=8, metallic=0.72)
            for side in (-1.0, 1.0):
                for seg_i in range(5):
                    ang = -0.82 + seg_i * 0.41
                    sx = cam_pt[0] + side * math.cos(ang) * shoe_r
                    sy = cam_pt[1] + math.sin(ang) * shoe_r
                    sc.add_box((sx, sy, cam_pt[2] + 0.05), (0.14, 0.27, 0.34), STEEL_BRIGHT, rot=(0.0, 0.0, side * ang), metallic=0.80, texture="brushed_steel")
                    sc.add_box((cam_pt[0] + side * math.cos(ang) * (shoe_r + 0.11), cam_pt[1] + math.sin(ang) * (shoe_r + 0.11), cam_pt[2] + 0.05), (0.08, 0.26, 0.35), SHOE_LINING, rot=(0.0, 0.0, side * ang), metallic=0.22)

            focus_depth = _lerp(cam.depth_of(sv_pt), cam.depth_of(cam_pt), pull_f)
            dof_strength = 0.94
            dof_range = 1.16

            if pull_f < 0.40:
                u, v, _, _ = cam.project_point((sv_pt[0], 0.55, sv_pt[2]))
                labels_to_draw.append(("FRONT SERVICE CHAMBER", 355, 520, CYAN, (int(u), int(v))))
            elif pull_f > 0.60:
                u, v, _, _ = cam.project_point((cam_pt[0], cam_pt[1] + 0.35, cam_pt[2] + 0.25))
                labels_to_draw.append(("BRASS S-CAM TWISTS", 510, 520, AMBER, (int(u), int(v))))

        # =====================================================================
        # BEAT 7: HOSE SNAP & VIOLENT 120 -> 0 PSI PRESSURE DUMP (BOLT v3 + BIG GAUGE!)
        # =====================================================================
        elif scene_key == "line_snap_pressure_dump":
            bp = beat_progress
            snap_f = smootherstep(0.22, 0.62, bp)
            psi_val = int(round(_lerp(120.0, 0.0, snap_f)))
            m_val = f"{psi_val} PSI"
            snapped = bp >= 0.22
            sep = ease_out_cubic(clamp((bp - 0.22) / 0.18, 0.0, 1.0)) if snapped else 0.0
            shk = (1.0 - clamp((bp - 0.22) / 0.16, 0.0, 1.0)) * 0.06 if snapped else 0.0

            cam = Camera3D(
                eye=(-0.55 + math.sin(t * 70.0) * shk, 0.30 + math.cos(t * 82.0) * shk, _lerp(6.40, 5.75, snap_f)),
                target=(0.10, -0.58, 0.90),
                fov_deg=41.0,
                cy_offset=12.0,
            )
            sc = Scene3D(cam)
            sc.add_floor_grid(y_level=-1.68, span=10.0, step=1.0, rgb=(42, 74, 128), t=t, particles=True)

            # Background semi-truck axle
            _add_truck_wheel_axle_assembly(sc, (0.92, -0.18, -1.95), wheel_angle=t * 4.0, locked_heat=0.15, scale=0.94)

            # Foreground coupler ripping violently apart (x >= -0.10 — wide clearance from BOLT at x = -1.35!)
            c_pt = (0.18, 0.08, 2.05)
            l_end = (c_pt[0] - 0.24 * sep, c_pt[1] - 0.10 * sep + math.sin(t * 40.0) * 0.05 * sep, c_pt[2] + 0.18 * sep)
            r_start = (c_pt[0] + 0.28 * sep, c_pt[1] + 0.08 * sep, c_pt[2] - 0.18 * sep)
            sc.add_tube_3d([(-0.18, -1.68, 2.95), (-0.08, -0.82, 2.55), l_end], radius=0.072, rgb=HOSE_RED, segments=12, metallic=0.32)
            sc.add_cylinder((l_end[0] - 0.05, l_end[1] - 0.16, l_end[2] + 0.08), l_end, 0.10, 0.092, BRASS, segments=8, metallic=0.88)
            sc.add_tube_3d([r_start, (0.85, -0.15, 0.72), (1.42, 0.35, -1.55)], radius=0.068, rgb=HOSE_RED, segments=12, metallic=0.32)
            sc.add_cylinder(r_start, (r_start[0] + 0.18, r_start[1] - 0.04, r_start[2] - 0.10), 0.10, 0.092, BRASS, segments=8, metallic=0.88)

            if snapped:
                b_age = (bp - 0.22) * 5.0
                for pi in range(10):
                    pa = ((b_age * 2.4 + pi * 0.11) % 1.0)
                    sc.add_volumetric_mist(
                        (l_end[0] + 0.12 + pa * 1.15, l_end[1] + 0.30 * pa + math.sin(pi * 2.1 + t * 6.0) * 0.25 * pa, l_end[2] - 0.12 * pa),
                        radius=0.16 + pa * 0.38,
                        rgb=(188, 240, 255),
                        opacity=0.44 * (1.0 - pa * 0.80),
                        bloom=(pa < 0.4),
                    )
                if b_age < 0.75:
                    sc.add_spark_burst(c_pt, (0.60, 0.55, 0.35), t_local=b_age, count=18, spread=0.92, speed=2.8, seed=29)

            rec_b = clamp((bp - 0.20) / 0.22, 0.0, 1.0) if bp >= 0.20 else 0.0
            add_crash_test_dummy(
                sc,
                pos=(-0.76 - 0.12 * smootherstep(0.20, 0.44, bp), -0.44, 1.72),
                scale=0.64,
                yaw=0.62 - 0.14 * rec_b,
                pose="inspect_lean",
                pose_to="startle_recoil",
                pose_blend=rec_b,
                emotion="curious" if bp < 0.22 else "shock",
                t=t,
                show_legs=True,
                look_yaw=_lerp(0.32, 0.12, rec_b),
                look_pitch=_lerp(-0.08, 0.14, rec_b),
            )

            focus_depth = cam.depth_of(c_pt)
            dof_strength = 0.94
            dof_range = 1.18

            u, v, _, _ = cam.project_point(c_pt)
            labels_to_draw.append(("PRESSURE DUMP: 120 -> 0 PSI", 475, 520, DANGER, (int(u), int(v))))
            gauge_spec = (710, 1215, 130, psi_val / 120.0, "AIR LINE", f"{psi_val} PSI", True)

        # =====================================================================
        # BEAT 8: CLIMAX — User-Approved v3 Shot 3 (Spring Fires -> Dolly-Track RIGHT -> Drum Slams Locked!)
        # =====================================================================
        elif scene_key == "spring_fires_drum_lock_climax":
            bp = beat_progress
            drop_f = smootherstep(0.10, 0.32, bp)
            fire_f = ease_out_cubic(clamp((bp - 0.14) / 0.34, 0.0, 1.0))
            lock_u = max(0.0, bp - 0.48)

            shake_x, shake_y = 0.0, 0.0
            if 0.0 < lock_u < 0.14:
                amp = (1.0 - lock_u / 0.14) ** 1.4 * 0.085
                shake_x = math.sin(t * 76.0) * amp
                shake_y = math.cos(t * 92.0) * amp

            # Coordinated Dolly-Track WITH Action (framed in upper 2/3 so BIG r=130 gauge sits cleanly below!)
            pull_f = smootherstep(0.24, 0.56, bp)
            cam = Camera3D(
                eye=(_lerp(-1.68, 0.42, pull_f) + shake_x, _lerp(0.55, 0.40, pull_f) + shake_y, _lerp(6.48, 5.15, pull_f)),
                target=(_lerp(-0.46, 1.08, pull_f), _lerp(-0.56, -0.52, pull_f), _lerp(0.68, -1.42, pull_f)),
                fov_deg=41.0,
                cy_offset=10.0,
            )
            sc = Scene3D(cam)
            sc.add_floor_grid(y_level=-1.82, span=10.0, step=1.0, rgb=(34, 72, 126), t=t, particles=True)

            # Near-Left Cutaway Chamber
            ch_x, ch_y, ch_z = -0.92, 0.12, 1.48
            sc.add_ground_shadow((ch_x, -1.80, ch_z), 1.15, 1.05, opacity=0.52)
            sc.add_box((ch_x, ch_y, ch_z - 0.62), (1.92, 1.38, 0.16), CAST_IRON, metallic=0.68, texture="cast_iron")
            sc.add_box((ch_x, ch_y - 0.68, ch_z - 0.12), (1.92, 0.14, 1.08), CAST_IRON_DARK, metallic=0.64, texture="cast_iron")
            sc.add_box((ch_x, ch_y + 0.68, ch_z - 0.12), (1.92, 0.14, 1.08), CAST_IRON_DARK, metallic=0.64, texture="cast_iron")
            sc.add_box((ch_x - 0.96, ch_y, ch_z - 0.12), (0.14, 1.48, 1.12), STEEL_MID, metallic=0.78, texture="brushed_steel")
            sc.add_cylinder((ch_x + 0.78, ch_y + 0.68, ch_z - 0.12), (ch_x + 0.78, ch_y + 1.06, ch_z - 0.12), 0.11, 0.095, BRASS, segments=10, metallic=0.88)

            piston_x = ch_x + _lerp(-0.18, 0.56, fire_f)
            air_alpha = (1.0 - drop_f) * 0.52
            if air_alpha > 0.03:
                cav_w = max(0.08, (ch_x + 0.88) - (piston_x + 0.08))
                cav_cx = (piston_x + 0.08 + ch_x + 0.88) * 0.5
                sc.add_box((cav_cx, ch_y, ch_z - 0.10), (cav_w, 1.12, 0.84), CYAN, metallic=0.1, emissive=0.58 * (1.0 - drop_f), alpha=air_alpha, texture=None, bloom=True)

            if bp >= 0.10:
                dump_age = (bp - 0.10) * 5.0
                dump_fade = clamp(1.0 - max(0.0, dump_age - 0.85) / 1.1, 0.0, 1.0)
                if dump_fade > 0.02:
                    for pi in range(7):
                        pa = ((dump_age * 2.4 + pi * 0.15) % 1.0)
                        sc.add_volumetric_mist(
                            (ch_x + 0.78 + math.sin(pi * 2.1) * 0.18 * pa, ch_y + 1.12 + pa * 1.15, ch_z - 0.12 + math.cos(pi * 1.7) * 0.14 * pa),
                            radius=0.14 + pa * 0.30,
                            rgb=(182, 240, 255),
                            opacity=0.40 * (1.0 - pa * 0.85) * dump_fade,
                            bloom=(pa < 0.4),
                        )

            sc.add_coil_spring((ch_x - 0.86, ch_y, ch_z - 0.10), (piston_x - 0.06, ch_y, ch_z - 0.10), coil_radius=0.42, wire_radius=0.088, turns=5, rgb=SPRING_GOLD, metallic=0.88)
            sc.add_box((piston_x, ch_y, ch_z - 0.10), (0.14, 1.18, 0.90), STEEL_BRIGHT, metallic=0.86, texture="brushed_steel")

            drum_center = (1.28, 0.15, -1.52)
            sc.add_cylinder((piston_x + 0.07, ch_y, ch_z - 0.10), (drum_center[0] - 0.15, drum_center[1], drum_center[2] + 0.15), 0.095, 0.095, STEEL_BRIGHT, segments=12, metallic=0.90)
            if fire_f > 0.12 and lock_u < 0.25:
                sc.add_arrow_3d((ch_x + 0.10, ch_y + 0.32, ch_z + 0.25), (ch_x + 0.95, ch_y + 0.32, ch_z - 0.45), AMBER, shaft_r=0.065, head_r=0.16)

            # Mid-Far Right: Cutaway Rotating Brake Drum + Expanding Shoes Slamming Locked!
            dx, dy, dz = drum_center
            sc.add_ground_shadow((dx, -1.80, dz), 1.45, 1.45, opacity=0.56)
            drum_ang = t * 6.8 if bp < 0.48 else (2.5 * 6.8 + ease_out_cubic(clamp((bp - 0.48) / 0.08, 0.0, 1.0)) * 0.45)
            heat = smootherstep(0.46, 0.64, bp)
            drum_col = (
                int(_lerp(CAST_IRON[0], 245, heat * 0.65)),
                int(_lerp(CAST_IRON[1], 112, heat * 0.65)),
                int(_lerp(CAST_IRON[2], 48, heat * 0.65)),
            )
            sc.add_torus((dx, dy, dz), major_r=1.18, minor_r=0.18, rgb=drum_col, major_segments=20, minor_segments=8, metallic=0.74, emissive=heat * 0.48, texture=None, bloom=(heat > 0.3))
            sc.add_bolt_ring((dx, dy, dz - 0.16), ring_radius=1.18, count=12, bolt_r=0.055, bolt_len=0.32, phase=drum_ang, rgb=STEEL_MID, metallic=0.76)

            shoe_expand = ease_out_cubic(clamp((bp - 0.36) / 0.14, 0.0, 1.0))
            shoe_r = _lerp(0.68, 0.94, shoe_expand)
            for side in (-1.0, 1.0):
                for seg_i in range(6):
                    ang = -0.92 + seg_i * 0.368
                    sx = dx + side * math.cos(ang) * shoe_r
                    sy = dy + math.sin(ang) * shoe_r
                    sc.add_box((sx, sy, dz + 0.05), (0.14, 0.28, 0.34), STEEL_BRIGHT, rot=(0.0, 0.0, side * ang), metallic=0.80, texture="brushed_steel")
                    lx = dx + side * math.cos(ang) * (shoe_r + 0.11)
                    ly = dy + math.sin(ang) * (shoe_r + 0.11)
                    shoe_col = (240, 118, 52) if heat > 0.4 else SHOE_LINING
                    sc.add_box((lx, ly, dz + 0.05), (0.08, 0.27, 0.36), shoe_col, rot=(0.0, 0.0, side * ang), metallic=0.22, emissive=heat * 0.45, texture="cast_iron", bloom=(heat > 0.45))

            sc.add_cylinder((dx, dy, dz - 0.18), (dx, dy, dz + 0.28), 0.24, 0.24, BRASS, segments=14, metallic=0.90)
            if bp >= 0.47:
                t_loc = (bp - 0.47) * 5.2
                sc.add_spark_burst((dx - 0.95, dy + 0.48, dz + 0.24), (-0.75, 0.65, 0.65), t_local=t_loc, count=20, spread=0.76, speed=3.1, seed=91)
                sc.add_spark_burst((dx + 0.95, dy - 0.48, dz + 0.24), (0.75, -0.45, 0.65), t_local=t_loc, count=20, spread=0.76, speed=3.1, seed=103)

            focus_depth = _lerp(cam.depth_of((ch_x, ch_y, ch_z)), cam.depth_of((dx, dy, dz)), pull_f)
            dof_strength = 0.96
            dof_range = 1.14
            dof_bokeh_boost = 0.44
            vignette = 0.24

            psi_val = int(round(_lerp(120.0, 0.0, drop_f)))
            m_val = f"{psi_val} PSI"
            hud_status = "safe" if bp >= 0.50 else ("danger" if psi_val < 35 else "info")
            gauge_spec = (205, 1215, 130, psi_val / 120.0, "AIR LINE", f"{psi_val} PSI", True)

            if pull_f < 0.30:
                u, v, _, _ = cam.project_point((ch_x - 0.35, ch_y + 0.20, ch_z))
                labels_to_draw.append(("SPRING FIRES!", int(u) + 170, int(v) - 180, AMBER, (int(u), int(v))))
            elif pull_f > 0.72:
                u, v, _, _ = cam.project_point((dx, dy + 0.65, dz + 0.20))
                labels_to_draw.append(("FAIL-SAFE LOCKED!", int(u) - 180, int(v) - 180, EMERALD, (int(u), int(v))))

        # =====================================================================
        # BEAT 9: ZERO POWER FAIL-SAFE PAYOFF + COMPARISON BARS (H-10 & H-11!)
        # =====================================================================
        elif scene_key == "zero_power_failsafe_comparison":
            # Frame semi-truck axle + relieved BOLT strictly in upper half so comparison bars sit cleanly at y=1025..1340!
            cam = Camera3D(eye=(0.35 * math.sin(t * 0.7), 0.35, 8.6), target=(0.0, -1.25, 0.0), fov_deg=41.0, cy_offset=0.0)
            sc = Scene3D(cam)
            sc.add_floor_grid(y_level=-1.68, span=10.0, step=1.0, rgb=(34, 72, 126), t=t, particles=True)
            _add_truck_wheel_axle_assembly(sc, (0.45, -0.32, -0.55), wheel_angle=0.8, locked_heat=0.25, scale=0.92, yaw=-0.55)
            add_crash_test_dummy(sc, pos=(-1.45, -0.88, 0.55), scale=0.72, yaw=0.45, pose="relief_wave", emotion="relief", t=t, show_legs=True)

            focus_depth = cam.depth_of((0.25, -0.32, -0.35))
            dof_strength = 0.55
            dof_range = 1.65

        # =====================================================================
        # BEAT 10: CLEAN END-CARD (H-06: ZERO draw_telemetry_speed_bar!)
        # =====================================================================
        elif scene_key == "verdict_cta_card":
            cam = Camera3D(eye=(0.0, 0.35, 7.8), target=(0.0, -0.50, 0.0), fov_deg=42.0)
            sc = Scene3D(cam)
            sc.add_floor_grid(y_level=-2.45, span=8.0, t=t, particles=True)
            add_crash_test_dummy(sc, pos=(-1.62, -1.40, 0.5), scale=0.88, yaw=0.42, pose="relief_wave", emotion="relief", t=t, show_legs=True)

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

        # Anchored labels (strictly inside x=48..852)
        for lbl_txt, lx, ly, lcol, anchor in labels_to_draw:
            draw_anchored_label(draw, lbl_txt, lx, ly, lcol, self.font_black, size=32, anchor_pt=anchor)

        # Mobile-readable circular gauge (D-03: radius=130 >= 124, cy=1215 -> y=1085..1345 strictly clear of captions!)
        if gauge_spec is not None:
            gx, gy, gr, gval, glbl, gread, ginv = gauge_spec
            draw_pressure_gauge(
                draw,
                cx=gx,
                cy=gy,
                radius=gr,
                value_0_to_1=gval,
                label=glbl,
                reading=gread,
                palette=p,
                font_path=self.font_black,
                invert_scale=ginv,
            )

        # Telemetry HUD + Chapter Plaque (NEVER on final verdict_cta_card — H-06!)
        if b_idx >= 1 and scene_key != "verdict_cta_card":
            draw_telemetry_speed_bar(
                draw,
                spd_lbl,
                overall_progress,
                m_lbl,
                m_val,
                p,
                self.font_bold,
                self.font_black,
                is_slowmo=is_slow,
                status=hud_status,
                current_step=step_num,
                total_steps=4,
            )
        if plaque_txt:
            draw_chapter_plaque(
                draw,
                plaque_txt,
                p,
                self.font_black,
                step_num=step_num if step_num > 0 else None,
                accent=SEMANTIC_TOKENS[plaque_status],
            )

        # Delayed Comparison Bars (H-10 & H-11: strictly below 3D hero at y=1025..1340, 0.0 empty track!)
        if scene_key == "zero_power_failsafe_comparison" and beat_progress >= 0.20:
            reveal_p = clamp((beat_progress - 0.20) / 0.45)
            draw_comparison_bars(
                draw,
                x0=68,
                y0=1025,
                width=784,
                height=315,
                items=[
                    ("CAR HYDRAULIC CUT", "0% BRAKES", 0.0, SEMANTIC_TOKENS["danger"]),
                    ("SEMI SPRING LOCK", "100% LOCKED", 1.0, SEMANTIC_TOKENS["safe"]),
                    ("ELECTRICITY USED", "0 WATTS", 0.0, SEMANTIC_TOKENS["info"]),
                ],
                progress=reveal_p,
                palette=p,
                font_path=self.font_black,
            )

        elif scene_key == "verdict_cta_card":
            draw_diegetic_follow_sign(draw, t, p, self.font_black, self.font_bold, x0=380, y0=415, width=470, height=465)
            draw_comment_prompt_card(
                draw,
                question="TRUST CAR BRAKES ON A SEMI?",
                palette=p,
                font_black=self.font_black,
                font_bold=self.font_bold,
                y0=945,
                prompt="ANSWER IN THE COMMENTS",
                x0=365,
                x1=852,
            )
