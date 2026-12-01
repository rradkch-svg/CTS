"""Episode 18 (B): How a 400-Ton Jet STOPS on a Wet Runway — Cinema 4-Stop Rack Focus, Fluid BOLT v3, Translating Cowl Cascade Reverser & Blocker Doors Cutaway."""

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

AIRLINE_WHITE = (214, 224, 236)
JET_NAVY = (32, 62, 112)
TITANIUM = (158, 174, 196)
ALUMINUM = (192, 206, 224)
CORE_DARK = (46, 54, 68)
HOT_ORANGE = (255, 114, 38)
TIRE_RUBBER = (34, 40, 48)
STEEL_BRIGHT = (206, 222, 238)
WATER_BLUE = (42, 168, 245)
CYAN = (0, 212, 255)
EMERALD = (46, 229, 139)
DANGER = (255, 46, 76)
AMBER = (255, 176, 32)


def _lerp(a: float, b: float, t: float) -> float:
    return a + (b - a) * t


def _add_turbofan_reverser_nacelle(
    sc: Scene3D,
    center: tuple[float, float, float],
    fan_angle: float,
    cowl_slide: float = 0.0,
    blocker_fold: float = 0.0,
    reverse_blast: float = 0.0,
    cutaway: bool = False,
    show_wing: bool = True,
    yaw: float = -0.45,
    scale: float = 1.0,
    t: float = 0.0,
) -> dict[str, tuple[float, float, float]]:
    """High-bypass jumbo-jet turbofan nacelle with swept wing pylon, spinning titanium fan, sliding cowl, cascade vanes & blocker doors."""
    c = np.array(center, dtype=np.float32)
    R = rot_matrix(0.0, yaw, 0.0)
    s = scale

    def _w(lx: float, ly: float, lz: float) -> tuple[float, float, float]:
        return tuple((c + R @ np.array([lx * s, ly * s, lz * s], dtype=np.float32)).tolist())

    # Swept aluminum aircraft wing + under-wing engine pylon (instant jumbo-jet constitution!)
    if show_wing:
        sc.add_box(_w(0.35, 1.38, -0.35), (2.85 * s, 0.22 * s, 2.40 * s), ALUMINUM, rot=(0.0, yaw + 0.28, -0.06), metallic=0.78, texture="brushed_steel")
        sc.add_box(_w(0.10, 1.02, 0.0), (1.35 * s, 0.56 * s, 0.24 * s), TITANIUM, rot=(0.0, yaw, 0.0), metallic=0.72)

    # Front intake cowl ring (local X: front=-1.35 -> rear=+1.55)
    sc.add_torus(_w(-1.32, 0.0, 0.0), 0.94 * s, 0.11 * s, STEEL_BRIGHT, rot=(0.0, yaw + math.pi * 0.5, 0.0), major_segments=20, minor_segments=8, metallic=0.92)
    sc.add_cylinder(_w(-1.32, 0.0, 0.0), _w(-0.42, 0.0, 0.0), 0.96 * s, 0.98 * s, AIRLINE_WHITE, segments=20, metallic=0.66, alpha=0.22 if cutaway else 0.96)
    sc.add_torus(_w(-0.88, 0.0, 0.0), 0.98 * s, 0.04 * s, JET_NAVY, rot=(0.0, yaw + math.pi * 0.5, 0.0), major_segments=20, minor_segments=8, metallic=0.50)

    # Spinning conical spinner + 12 wide-chord titanium fan blades
    sc.add_cylinder(_w(-1.12, 0.0, 0.0), _w(-0.76, 0.0, 0.0), 0.04 * s, 0.26 * s, CORE_DARK, segments=14, metallic=0.72)
    for k in range(12):
        ang = fan_angle + k * (math.tau / 12.0)
        sc.add_box(
            _w(-0.82, math.sin(ang) * 0.56, math.cos(ang) * 0.56),
            (0.14 * s, 0.62 * s, 0.10 * s),
            TITANIUM,
            rot=(ang, yaw, 0.25),
            metallic=0.88,
        )

    # Inner burning turbine core barrel + glowing hot exhaust nozzle (rear)
    sc.add_cylinder(_w(-0.68, 0.0, 0.0), _w(1.25, 0.0, 0.0), 0.44 * s, 0.36 * s, CORE_DARK, segments=18, metallic=0.74)
    sc.add_cylinder(_w(1.25, 0.0, 0.0), _w(1.72, 0.0, 0.0), 0.36 * s, 0.18 * s, HOT_ORANGE, segments=16, metallic=0.52, emissive=0.48, bloom=True)

    # Exposed angled aluminum CASCADE VANE GRIDS sitting underneath the sliding cowl (local X = -0.35 .. +0.42)
    if cowl_slide > 0.05 or cutaway:
        for k in range(12):
            ang = k * (math.tau / 12.0)
            vy = math.sin(ang) * 0.86
            vz = math.cos(ang) * 0.86
            # Diagonal forward-deflecting louver bars
            sc.add_box(_w(0.02, vy, vz), (0.68 * s, 0.09 * s, 0.24 * s), ALUMINUM, rot=(ang, yaw, 0.42), metallic=0.86)
            sc.add_box(_w(-0.18, vy, vz), (0.06 * s, 0.14 * s, 0.26 * s), CYAN if reverse_blast > 0.2 else STEEL_BRIGHT, rot=(ang, yaw, 0.42), metallic=0.82, emissive=reverse_blast * 0.55)

    # 10 Hinged BLOCKER DOORS folding inward across the annular bypass duct (local X ≈ +0.48)
    for k in range(10):
        ang = k * (math.tau / 10.0)
        # When blocker_fold=0: flat flush against outer wall (r=0.88); when 1: pivoted down bridging r=0.45..0.88!
        r_mid = _lerp(0.86, 0.65, blocker_fold)
        dx_off = _lerp(0.55, 0.44, blocker_fold)
        door_col = AMBER if blocker_fold > 0.35 else TITANIUM
        sc.add_box(
            _w(dx_off, math.sin(ang) * r_mid, math.cos(ang) * r_mid),
            ((0.46 * (1.0 - 0.72 * blocker_fold)) * s, (0.12 + 0.36 * blocker_fold) * s, 0.22 * s),
            door_col,
            rot=(ang, yaw, 0.0),
            metallic=0.84,
            emissive=0.35 * blocker_fold,
        )

    # Outer TRANSLATING COWL SLEEVE sliding backward (+X) on hydraulic tracks!
    sl = cowl_slide * 0.72
    sc.add_cylinder(_w(-0.42 + sl, 0.0, 0.0), _w(0.68 + sl, 0.0, 0.0), 0.98 * s, 0.88 * s, AIRLINE_WHITE, segments=20, metallic=0.66, alpha=0.26 if cutaway else 0.96)
    sc.add_torus(_w(-0.42 + sl, 0.0, 0.0), 0.98 * s, 0.042 * s, AMBER if cowl_slide > 0.1 else STEEL_BRIGHT, rot=(0.0, yaw + math.pi * 0.5, 0.0), major_segments=20, minor_segments=8, metallic=0.88, emissive=0.35 if cowl_slide > 0.1 else 0.0)
    # Visible hydraulic actuator shafts pushing translating cowl open
    if cowl_slide > 0.05:
        for ay in (-0.82, 0.82):
            sc.add_cylinder(_w(-0.44, ay, 0.0), _w(-0.40 + sl, ay, 0.0), 0.055 * s, 0.055 * s, STEEL_BRIGHT, segments=10, metallic=0.94)

    # Diagonal FORWARD cold bypass air blast arrows + volumetric rain/mist spray!
    if reverse_blast > 0.08:
        for k in (0, 2, 4, 6, 8, 10):
            ang = k * (math.tau / 12.0)
            p0 = _w(0.10, math.sin(ang) * 0.88, math.cos(ang) * 0.88)
            p1 = _w(0.10 - 1.15 * reverse_blast, math.sin(ang) * (0.88 + 0.65 * reverse_blast), math.cos(ang) * (0.88 + 0.65 * reverse_blast))
            sc.add_arrow_3d(p0, p1, CYAN, shaft_r=0.048 * s, head_r=0.125 * s)
        for pi in range(7):
            pa = ((t * 2.4 + pi * 0.14) % 1.0)
            ang = pi * 1.15
            mp = _w(0.05 - pa * 1.65 * reverse_blast, math.sin(ang) * (0.95 + pa * 0.82), math.cos(ang) * (0.95 + pa * 0.82))
            sc.add_volumetric_mist(mp, radius=(0.16 + pa * 0.36) * s, rgb=(188, 240, 255), opacity=0.38 * reverse_blast * (1.0 - pa * 0.82), bloom=(pa < 0.35))

    return {
        "fan": _w(-0.85, 0.0, 0.0),
        "cascades": _w(0.02, 0.88, 0.0),
        "blockers": _w(0.45, 0.65, 0.0),
        "cowl": _w(0.25 + sl, 0.88, 0.0),
        "core": _w(1.35, 0.0, 0.0),
    }


@register_scene("ep18_jet_thrust_reverser")
class JetThrustReverserScene(EpisodeScene):
    """10-beat Cinema 3D Jet Thrust Reverser episode with 4-stop Rack Focus, fluid BOLT v3 & mobile Reverse-Thrust gauge."""

    slug = "ep18_jet_thrust_reverser"
    episode_id = "ep18"

    def __init__(self) -> None:
        self.brand: BrandConfig | None = None
        self.script: EpisodeScript | None = None
        self.palette: Palette | None = None
        self.bg_studio_bgr: np.ndarray | None = None
        self.bg_storm_bgr: np.ndarray | None = None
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
        self.bg_storm_bgr = cv2.cvtColor(np.array(build_stage_background(w, h, self.palette, spot_color=self.palette.amber)), cv2.COLOR_RGB2BGR)
        self.bg_safe_bgr = cv2.cvtColor(np.array(build_stage_background(w, h, self.palette, spot_color=self.palette.emerald)), cv2.COLOR_RGB2BGR)
        self.font_black = str(brand.visual_style.resolve_font_path("primary"))
        self.font_bold = str(brand.visual_style.resolve_font_path("secondary"))
        self.beat_map = {b.id: (b.camera_preset, b.scene_key) for b in script.beats}
        self.beat_index = {b.id: idx for idx, b in enumerate(script.beats)}

    def render_cover_hero(self, img: Image.Image, draw: ImageDraw.ImageDraw, is_cover: bool = True) -> None:
        assert self.palette is not None and self.bg_studio_bgr is not None
        cam = Camera3D(eye=(-0.35, 0.35, 7.65 if is_cover else 6.45), target=(0.05, -0.05, 0.0), fov_deg=41.0, cy_offset=20.0)
        sc = Scene3D(cam)
        sc.add_floor_grid(y_level=-1.75, span=10.0, step=1.0, rgb=(34, 72, 126), t=2.0, particles=True)
        _add_turbofan_reverser_nacelle(sc, (0.15, -0.05, 0.0), fan_angle=0.7, cowl_slide=1.0, blocker_fold=1.0, reverse_blast=0.95, cutaway=False, show_wing=True, yaw=-0.52, scale=0.94, t=1.6)
        bgr = sc.render_to_bgr(self.bg_studio_bgr, focus_depth=cam.depth_of((0.15, -0.05, 0.0)), dof_strength=0.45, dof_range=1.9, vignette=0.22, depth_haze=0.12)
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
        assert self.bg_storm_bgr is not None and self.bg_safe_bgr is not None
        p = self.palette
        _, scene_key = self.beat_map.get(beat_id, ("ISO_WIDE", "jet_cowl_split_wet_hero"))
        b_idx = self.beat_index.get(beat_id, 0)
        overall_progress = (b_idx + beat_progress) / max(1.0, float(len(self.beat_index)))

        telemetry_cfg: dict[str, tuple[str, str, str, bool, str, str, int, str | None]] = {
            "jet_cowl_split_wet_hero": ("170 MPH", "MASS", "400 TONS", False, "info", "info", 0, None),
            "wet_tire_hydroplane_problem": ("WET ICE", "GRIP", "HYDROPLANE", False, "danger", "danger", 1, "WHY WHEEL BRAKES SLIP"),
            "reverser_nacelle_exploded_3plane": ("CUTAWAY", "BYPASS", "CASCADE", False, "info", "info", 2, "WHAT'S INSIDE?"),
            "bypass_fan_forward_myth": ("MYTH", "FAN", "FORWARD!", False, "attn", "attn", 2, "TURBINE NEVER REVERSES"),
            "cold_bypass_duct_airflow": ("AIRFLOW", "BYPASS", "85% COLD", False, "info", "info", 3, "85% COLD BYPASS AIR"),
            "translating_cowl_cascade_reveal": ("DEPLOY", "COWL", "SLIDING", True, "attn", "info", 3, "COWL SLIDES BACK"),
            "blocker_doors_fold_shut": ("0.25X", "DOORS", "12 LOCKED", True, "danger", "attn", 4, "BLOCKER DOORS SLAM SHUT"),
            "forward_cascade_blast_climax": ("REVERSE", "THRUST", "FORWARD!", True, "safe", "safe", 4, "AIR BLASTS FORWARD!"),
            "wet_runway_stopping_comparison": ("VERDICT", "RUNWAY", "-3,600 FT", False, "safe", "safe", 4, "STOPS 3,600 FT SHORTER"),
            "verdict_cta_card": ("VERDICT", "RUNWAY", "-3,600 FT", False, "safe", "safe", 4, None),
        }
        spd_lbl, m_lbl, m_val, is_slow, hud_status, plaque_status, step_num, plaque_txt = telemetry_cfg.get(
            scene_key, ("170 MPH", "MASS", "400 TONS", False, "info", "info", 0, None)
        )

        bg = self.bg_studio_bgr
        if scene_key in ("wet_tire_hydroplane_problem", "blocker_doors_fold_shut"):
            bg = self.bg_storm_bgr
        elif scene_key in ("forward_cascade_blast_climax", "wet_runway_stopping_comparison", "verdict_cta_card"):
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

        # BEAT 1: HERO — Fluid BOLT + Wet Runway Beacon -> Dolly-Rack -> Splitting Jet Cowl + Forward Mist Blast!
        if scene_key == "jet_cowl_split_wet_hero":
            bp = beat_progress
            open_f = smootherstep(0.32, 0.72, bp)
            blast_f = smootherstep(0.48, 0.82, bp)
            pull_f = smootherstep(0.34, 0.68, bp)
            cam = Camera3D(
                eye=(_lerp(-0.96, 0.36, pull_f), _lerp(0.26, 0.42, pull_f), _lerp(6.85, 5.80, pull_f)),
                target=(_lerp(-0.38, 0.42, pull_f), -0.12, _lerp(1.45, -1.25, pull_f)),
                fov_deg=41.0,
                cy_offset=42.0,
            )
            sc = Scene3D(cam)
            sc.add_floor_grid(y_level=-1.68, span=10.0, step=1.0, rgb=(34, 72, 126), t=t, particles=True)

            # Foreground wet runway taxiway light marker + water film (x >= -0.15, wide clearance from BOLT on left!)
            beacon_pt = (0.14, -1.18, 2.15)
            sc.add_cylinder((beacon_pt[0], -1.68, beacon_pt[2]), (beacon_pt[0], -1.25, beacon_pt[2]), 0.10, 0.09, AMBER, segments=12, metallic=0.45)
            sc.add_sphere(beacon_pt, 0.14, CYAN, emissive=0.85, bloom=True)
            sc.add_box((0.20, -1.66, 1.85), (2.20, 0.04, 1.45), WATER_BLUE, alpha=0.42, metallic=0.85)

            # Background-Right: Swept Wing + Jumbo Turbofan splitting open & blasting air forward!
            eng_c = (0.48, -0.04, -1.45)
            pts = _add_turbofan_reverser_nacelle(sc, eng_c, fan_angle=t * 9.5, cowl_slide=open_f, blocker_fold=open_f, reverse_blast=blast_f, cutaway=False, show_wing=True, yaw=-0.50, scale=0.98, t=t)

            # Fluid BOLT standing safely left (`x = -1.24`, zero clipping!)
            brace_b = clamp((bp - 0.46) / 0.22, 0.0, 1.0) if bp >= 0.46 else 0.0
            add_crash_test_dummy(
                sc,
                pos=(-1.24, -0.88, 1.88),
                scale=0.66,
                yaw=_lerp(0.68, 0.56, brace_b),
                pose="inspect_lean",
                pose_to="startle_recoil",
                pose_blend=brace_b,
                emotion="curious" if bp < 0.48 else "shock",
                t=t,
                show_legs=True,
                look_yaw=_lerp(0.28, 0.48, pull_f),
                look_pitch=0.05,
            )

            focus_depth = _lerp(cam.depth_of(beacon_pt), cam.depth_of(pts["cascades"]), pull_f)
            dof_strength = 0.96
            dof_range = 1.18

            if pull_f < 0.30 and bp > 0.12:
                u, v, _, _ = cam.project_point(beacon_pt)
                labels_to_draw.append(("RAIN-SLICK RUNWAY", int(u) + 95, int(v) - 175, CYAN, (int(u), int(v))))
            elif pull_f > 0.72:
                u, v, _, _ = cam.project_point(pts["cascades"])
                labels_to_draw.append(("COWL SPLITS OPEN!", int(u) - 120, int(v) - 185, AMBER, (int(u), int(v))))

        # BEAT 2: WET TIRE HYDROPLANING VS JET REVERSE THRUST
        elif scene_key == "wet_tire_hydroplane_problem":
            pull_f = smootherstep(0.36, 0.68, beat_progress)
            cam = Camera3D(
                eye=(_lerp(-1.15, 0.78, pull_f), 0.36, _lerp(6.80, 6.20, pull_f)),
                target=(_lerp(-0.92, 0.96, pull_f), -0.18, _lerp(0.88, -0.82, pull_f)),
                fov_deg=41.0,
                cy_offset=42.0,
            )
            sc = Scene3D(cam)
            sc.add_floor_grid(y_level=-1.68, span=10.0, step=1.0, rgb=(34, 72, 126), t=t, particles=True)

            # Front-Left: Landing gear tire hydroplaning on translucent blue standing water wedge (alpha <= 0.50 per D-02!)
            gear_pt = (-1.15, -0.52, 1.05)
            sc.add_cylinder((gear_pt[0], gear_pt[1] + 1.15, gear_pt[2]), (gear_pt[0], gear_pt[1], gear_pt[2]), 0.14, 0.14, STEEL_BRIGHT, segments=14, metallic=0.90)
            sc.add_torus(gear_pt, 0.62, 0.24, TIRE_RUBBER, rot=(0.0, math.pi * 0.5 - 0.35, 0.0), major_segments=18, minor_segments=8, metallic=0.14)
            sc.add_box((gear_pt[0], -1.52, gear_pt[2]), (1.65, 0.12, 1.10), WATER_BLUE, alpha=0.48, metallic=0.65)
            sc.add_arrow_3d((gear_pt[0] - 0.55, -1.30, gear_pt[2] + 0.30), (gear_pt[0] + 0.65, -1.30, gear_pt[2] + 0.30), DANGER, shaft_r=0.052, head_r=0.13)
            for wi in range(5):
                pa = ((t * 2.5 + wi * 0.2) % 1.0)
                sc.add_volumetric_mist((gear_pt[0] - 0.45 - pa * 0.65, -1.28 + pa * 0.52, gear_pt[2] + 0.15), 0.14 + pa * 0.22, (188, 240, 255), opacity=0.35 * (1.0 - pa))

            # Back-Right: Turbofan nacelle blasting reverse air
            eng_pt = (1.38, -0.10, -1.05)
            _add_turbofan_reverser_nacelle(sc, eng_pt, fan_angle=t * 9.0, cowl_slide=1.0, blocker_fold=1.0, reverse_blast=0.85, show_wing=True, yaw=-0.48, scale=0.84, t=t)

            add_crash_test_dummy(sc, pos=(-0.42, -0.84, 0.42), scale=0.62, yaw=_lerp(-0.52, 0.55, pull_f), pose="inspect_lean", pose_to="point_right", pose_blend=pull_f, emotion="shock" if pull_f < 0.5 else "curious", t=t, show_legs=True, look_yaw=_lerp(-0.30, 0.30, pull_f))

            focus_depth = _lerp(cam.depth_of(gear_pt), cam.depth_of(eng_pt), pull_f)
            dof_strength = 0.92
            dof_range = 1.24

            if pull_f < 0.42:
                u, v, _, _ = cam.project_point((gear_pt[0], gear_pt[1] + 0.35, gear_pt[2]))
                labels_to_draw.append(("TIRES HYDROPLANE ON WATER", 365, 530, DANGER, (int(u), int(v))))
            elif pull_f > 0.58:
                u, v, _, _ = cam.project_point((eng_pt[0], eng_pt[1] + 0.55, eng_pt[2]))
                labels_to_draw.append(("ENGINE REVERSES AIRFLOW!", 495, 530, CYAN, (int(u), int(v))))

        # BEAT 3: 3-PLANE EXPLODED NACELLE (Wrap-Around Camera-Follows-Focus Orbit!)
        elif scene_key == "reverser_nacelle_exploded_3plane":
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

            # Rear Station: Sliding Outer Cowl Sleeve + Hydraulic Tracks
            sc.add_ground_shadow((rear_pt[0], -1.94, rear_pt[2]), 0.96, 0.96, opacity=0.45)
            sc.add_cylinder(_ax(rear_z, 0, 0, -0.55), _ax(rear_z, 0, 0, 0.48), 0.92, 0.84, AIRLINE_WHITE, segments=22, metallic=0.68, texture="painted_metal")
            sc.add_torus(_ax(rear_z, 0, 0, 0.48), 0.86, 0.05, AMBER, rot=(0.0, ax_yaw, 0.0), major_segments=20, minor_segments=8, metallic=0.88)
            sc.add_torus(_ax(rear_z, 0, 0, -0.55), 0.92, 0.05, JET_NAVY, rot=(0.0, ax_yaw, 0.0), major_segments=20, minor_segments=8, metallic=0.60)

            # Middle Station: Angled Cascade Vane Ring + 10 Hinged Blocker Doors
            sc.add_ground_shadow((mid_pt[0], -1.94, mid_pt[2]), 1.05, 1.05, opacity=0.52)
            sc.add_torus(_ax(mid_z, 0, 0, 0.30), 0.86, 0.05, ALUMINUM, rot=(0.0, ax_yaw, 0.0), major_segments=20, minor_segments=8, metallic=0.88)
            sc.add_torus(_ax(mid_z, 0, 0, -0.30), 0.86, 0.05, ALUMINUM, rot=(0.0, ax_yaw, 0.0), major_segments=20, minor_segments=8, metallic=0.88)
            for k in range(10):
                ang = k * (math.tau / 10.0)
                sc.add_box(_ax(mid_z, math.cos(ang) * 0.84, math.sin(ang) * 0.84, 0.0), (0.12, 0.24, 0.62), CYAN, rot=(0.0, ax_yaw, ang), metallic=0.78, emissive=0.25)
                sc.add_box(_ax(mid_z, math.cos(ang) * 0.56, math.sin(ang) * 0.56, -0.36), (0.34, 0.16, 0.12), AMBER, rot=(0.0, ax_yaw, ang), metallic=0.84)

            # Front Station: Giant Titanium Fan Blades + Spinner Cone
            sc.add_ground_shadow((front_pt[0], -1.94, front_pt[2]), 0.94, 0.94, opacity=0.45)
            sc.add_torus(_ax(front_z, 0, 0, 0.0), 0.90, 0.075, STEEL_BRIGHT, rot=(0.0, ax_yaw, 0.0), major_segments=22, minor_segments=8, metallic=0.92)
            sc.add_cylinder(_ax(front_z, 0, 0, 0.0), _ax(front_z, 0, 0, 0.36), 0.24, 0.04, CORE_DARK, segments=16, metallic=0.76)
            for k in range(12):
                ang = t * 2.8 + k * (math.tau / 12.0)
                sc.add_box(_ax(front_z, math.cos(ang) * 0.54, math.sin(ang) * 0.54, 0.04), (0.58, 0.14, 0.10), TITANIUM, rot=(0.0, ax_yaw, ang), metallic=0.88)

            focus_depth = _lerp(_lerp(cam.depth_of(front_pt), cam.depth_of(mid_pt), p1), cam.depth_of(rear_pt), p2)
            dof_strength = 0.96
            dof_range = 1.12
            vignette = 0.24

            if p1 < 0.30:
                u, v, _, _ = cam.project_point((front_pt[0] + 0.30, front_pt[1] + 0.65, front_pt[2]))
                labels_to_draw.append(("TITANIUM FRONT FAN", int(u) - 90, int(v) - 185, STEEL_BRIGHT, (int(u), int(v))))
            elif p1 > 0.70 and p2 < 0.30:
                u, v, _, _ = cam.project_point((mid_pt[0], mid_pt[1] + 0.72, mid_pt[2]))
                labels_to_draw.append(("CASCADE VANES + DOORS", int(u) - 100, int(v) - 205, CYAN, (int(u), int(v))))
            elif p2 > 0.70:
                u, v, _, _ = cam.project_point(_ax(rear_z, 0, 0.85, 0.0))
                labels_to_draw.append(("SLIDING COWL SLEEVE", int(u) - 60, int(v) - 165, AMBER, (int(u), int(v))))

        # BEAT 4: MYTH BUSTER — Spinning Front Fan NEVER Reverses!
        elif scene_key == "bypass_fan_forward_myth":
            orbit_a = _lerp(-0.42, 0.22, smootherstep(0.0, 1.0, beat_progress))
            cam = Camera3D(eye=(math.sin(orbit_a) * 5.8, 0.38, math.cos(orbit_a) * 5.8), target=(0.0, -0.05, 0.0), fov_deg=41.0, cy_offset=42.0)
            sc = Scene3D(cam)
            sc.add_floor_grid(y_level=-1.85, span=10.0, step=1.0, rgb=(34, 72, 126), t=t, particles=True)
            pts = _add_turbofan_reverser_nacelle(sc, (0.25, 0.0, 0.0), fan_angle=t * 10.5, cowl_slide=0.0, blocker_fold=0.0, reverse_blast=0.0, cutaway=False, show_wing=True, yaw=0.72, scale=1.08, t=t)
            sc.add_arrow_3d((-1.45, 0.55, 1.05), (-0.45, 0.92, 0.85), CYAN, shaft_r=0.062, head_r=0.16)
            focus_depth = cam.depth_of(pts["fan"])
            dof_strength = 0.82
            dof_range = 1.32
            u, v, _, _ = cam.project_point(pts["fan"])
            labels_to_draw.append(("FAN ALWAYS SPINS FORWARD", 455, 520, AMBER, (int(u), int(v))))

        # BEAT 5: 85% COLD BYPASS AIR DUCT CUTAWAY
        elif scene_key == "cold_bypass_duct_airflow":
            cam = Camera3D(eye=(0.0, 0.32, 6.25), target=(0.05, -0.05, 0.0), fov_deg=41.0, cy_offset=42.0)
            sc = Scene3D(cam)
            sc.add_floor_grid(y_level=-1.85, span=10.0, step=1.0, rgb=(34, 72, 126), t=t, particles=True)
            pts = _add_turbofan_reverser_nacelle(sc, (0.0, 0.0, 0.0), fan_angle=t * 9.5, cowl_slide=0.0, blocker_fold=0.0, reverse_blast=0.0, cutaway=True, show_wing=True, yaw=0.0, scale=1.12, t=t)
            # Glowing cold bypass air arrows streaming around top & bottom of inner hot core!
            for ay in (-0.68, 0.68):
                sc.add_arrow_3d((-0.85, ay, 0.35), (1.15, ay, 0.35), CYAN, shaft_r=0.060, head_r=0.15)
            sc.add_arrow_3d((0.65, 0.0, 0.35), (1.78, 0.0, 0.35), HOT_ORANGE, shaft_r=0.048, head_r=0.12)
            focus_depth = cam.depth_of((0.0, 0.0, 0.0))
            dof_strength = 0.72
            dof_range = 1.45
            u1, v1, _, _ = cam.project_point((0.15, 0.68, 0.35))
            u2, v2, _, _ = cam.project_point(pts["core"])
            labels_to_draw.append(("85% COLD BYPASS AIR", 435, 520, CYAN, (int(u1), int(v1))))
            labels_to_draw.append(("15% HOT CORE", 675, 1210, HOT_ORANGE, (int(u2), int(v2))))

        # BEAT 6: HYDRAULIC TRANSLATING COWL SLIDES BACKWARD EXPOSING CASCADE VANES!
        elif scene_key == "translating_cowl_cascade_reveal":
            slide_f = smootherstep(0.14, 0.80, beat_progress)
            # Camera slides RIGHT WITH the backward-translating cowl!
            cam = Camera3D(eye=(_lerp(-0.45, 0.62, slide_f), 0.42, _lerp(5.85, 5.35, slide_f)), target=(_lerp(-0.12, 0.48, slide_f), 0.0, 0.0), fov_deg=41.0, cy_offset=42.0)
            sc = Scene3D(cam)
            sc.add_floor_grid(y_level=-1.85, span=10.0, step=1.0, rgb=(34, 72, 126), t=t, particles=True)
            pts = _add_turbofan_reverser_nacelle(sc, (0.0, 0.0, 0.0), fan_angle=t * 9.5, cowl_slide=slide_f, blocker_fold=0.0, reverse_blast=0.0, cutaway=False, show_wing=True, yaw=-0.18, scale=1.12, t=t)
            sc.add_arrow_3d((-0.20, 1.16, 0.25), (0.85, 1.16, 0.25), AMBER, shaft_r=0.060, head_r=0.15)
            focus_depth = cam.depth_of(pts["cascades"])
            dof_strength = 0.84
            dof_range = 1.28
            u, v, _, _ = cam.project_point(pts["cascades"])
            labels_to_draw.append(("CURVED CASCADE VANES EXPOSED", 455, 520, CYAN, (int(u), int(v))))

        # BEAT 7: 12 HINGED BLOCKER DOORS SLAM SHUT ACROSS BYPASS DUCT!
        elif scene_key == "blocker_doors_fold_shut":
            fold_f = smootherstep(0.16, 0.68, beat_progress)
            slam_u = max(0.0, beat_progress - 0.66)
            shk = (1.0 - clamp(slam_u / 0.14, 0.0, 1.0)) * 0.065 if 0.0 < slam_u < 0.14 else 0.0
            cam = Camera3D(eye=(0.35 + math.sin(t * 76.0) * shk, 0.36 + math.cos(t * 88.0) * shk, 5.45), target=(0.32, 0.0, 0.0), fov_deg=41.0, cy_offset=42.0)
            sc = Scene3D(cam)
            sc.add_floor_grid(y_level=-1.85, span=10.0, step=1.0, rgb=(42, 74, 128), t=t, particles=True)
            pts = _add_turbofan_reverser_nacelle(sc, (0.0, 0.0, 0.0), fan_angle=t * 9.5, cowl_slide=1.0, blocker_fold=fold_f, reverse_blast=0.25 * fold_f, cutaway=True, show_wing=False, yaw=-0.16, scale=1.15, t=t)
            sc.add_arrow_3d((0.50, 1.12, 0.28), (0.50, 0.52, 0.28), DANGER, shaft_r=0.060, head_r=0.15)
            focus_depth = cam.depth_of(pts["blockers"])
            dof_strength = 0.88
            dof_range = 1.22
            u, v, _, _ = cam.project_point(pts["blockers"])
            labels_to_draw.append(("12 BLOCKER DOORS SLAM SHUT", 455, 520, DANGER, (int(u), int(v))))

        # BEAT 8: CLIMAX — Tons of Cold Air Deflected FORWARD + BIG r=130 Reverse-Thrust Gauge!
        elif scene_key == "forward_cascade_blast_climax":
            bp = beat_progress
            blast_f = smootherstep(0.08, 0.45, bp)
            pull_f = smootherstep(0.24, 0.60, bp)
            # Camera glides LEFT WITH the forward-shooting reverse blast!
            cam = Camera3D(
                eye=(_lerp(0.65, -0.78, pull_f), 0.38, _lerp(5.95, 5.75, pull_f)),
                target=(_lerp(0.32, -0.35, pull_f), -0.58, 0.0),
                fov_deg=41.0,
                cy_offset=10.0,
            )
            sc = Scene3D(cam)
            sc.add_floor_grid(y_level=-1.82, span=10.0, step=1.0, rgb=(34, 72, 126), t=t, particles=True)
            pts = _add_turbofan_reverser_nacelle(sc, (0.28, 0.22, 0.0), fan_angle=t * 10.0, cowl_slide=1.0, blocker_fold=1.0, reverse_blast=blast_f, cutaway=True, show_wing=True, yaw=-0.22, scale=1.06, t=t)

            focus_depth = _lerp(cam.depth_of(pts["blockers"]), cam.depth_of(pts["cascades"]), pull_f)
            dof_strength = 0.92
            dof_range = 1.18
            rev_pct = int(round(_lerp(0.0, 45.0, blast_f)))
            spd_mph = int(round(_lerp(170.0, 58.0, bp)))
            spd_lbl = f"{spd_mph} MPH"
            m_val = f"{rev_pct}% REV"
            gauge_spec = (205, 1215, 130, rev_pct / 50.0, "REVERSE BLAST", f"{rev_pct}%", True)
            u, v, _, _ = cam.project_point(pts["cascades"])
            labels_to_draw.append(("AIR BLASTS DIAGONALLY FORWARD!", 455, 520, CYAN, (int(u), int(v))))

        # BEAT 9: WET RUNWAY STOPPING DISTANCE COMPARISON BARS (H-10 & H-11!)
        elif scene_key == "wet_runway_stopping_comparison":
            cam = Camera3D(eye=(0.35 * math.sin(t * 0.7), 0.35, 8.8), target=(0.0, -1.25, 0.0), fov_deg=41.0, cy_offset=0.0)
            sc = Scene3D(cam)
            sc.add_floor_grid(y_level=-1.68, span=10.0, step=1.0, rgb=(34, 72, 126), t=t, particles=True)
            _add_turbofan_reverser_nacelle(sc, (0.55, 0.05, -0.45), fan_angle=t * 8.0, cowl_slide=1.0, blocker_fold=1.0, reverse_blast=0.75, show_wing=True, yaw=-0.45, scale=0.82, t=t)
            add_crash_test_dummy(sc, pos=(-1.45, -0.88, 0.55), scale=0.72, yaw=0.45, pose="relief_wave", emotion="relief", t=t, show_legs=True)
            focus_depth = cam.depth_of((0.35, 0.0, -0.35))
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

        if scene_key == "wet_runway_stopping_comparison" and beat_progress >= 0.20:
            reveal_p = clamp((beat_progress - 0.20) / 0.45)
            draw_comparison_bars(
                draw,
                x0=68,
                y0=1025,
                width=784,
                height=315,
                items=[
                    ("WET BRAKES ONLY", "9,800 FT", 1.0, SEMANTIC_TOKENS["danger"]),
                    ("+ THRUST REVERSER", "6,200 FT", 0.63, SEMANTIC_TOKENS["safe"]),
                    ("TURBINE REVERSED", "0% NEVER", 0.0, SEMANTIC_TOKENS["info"]),
                ],
                progress=reveal_p,
                palette=p,
                font_path=self.font_black,
            )

        elif scene_key == "verdict_cta_card":
            draw_diegetic_follow_sign(draw, t, p, self.font_black, self.font_bold, x0=380, y0=415, width=470, height=465)
            draw_comment_prompt_card(draw, question="CALM ON AN ICY RUNWAY?", palette=p, font_black=self.font_black, font_bold=self.font_bold, y0=945, prompt="ANSWER IN THE COMMENTS", x0=365, x1=852)
