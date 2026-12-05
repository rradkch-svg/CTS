"""Episode 28 (B): How a Helicopter LANDS With Zero Engine — Engine v4.2.1 + BOLT v5.2 Sculpted Torso, Open-Cockpit Collective Pitch IK, Freewheel Sprag Clutch & Autorotation Flare."""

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

HELI_NAVY = (44, 86, 146)
HELI_STRIPE = (242, 186, 48)
HELI_DARK = (34, 44, 58)
GLASS_TINT = (62, 182, 232)
STEEL_BRIGHT = (212, 226, 240)
STEEL_MID = (128, 144, 166)
LEVER_RED = (224, 54, 66)
BRASS_GOLD = (240, 186, 54)
CYAN = (0, 212, 255)
EMERALD = (46, 229, 139)
DANGER = (255, 46, 76)
AMBER = (255, 176, 32)


def _lerp(a: float, b: float, f: float) -> float:
    return a + (b - a) * f


def _add_helicopter_assembly(
    sc: Scene3D,
    center: tuple[float, float, float],
    *,
    rotor_ang: float,
    blade_pitch: float = 0.0,
    fuselage_pitch: float = 0.0,
    engine_dead: bool = False,
    upflow_arrows: bool = False,
    open_cockpit: bool = False,
    collective_pos: float = 0.5,
    yaw: float = -0.24,
    scale: float = 1.0,
) -> dict[str, tuple[float, float, float]]:
    """Constitution-compliant 3D helicopter (H-13): cabin fuselage, open glass cockpit + collective lever, landing skids, tail boom + tail rotor, mast & pitch-animated main rotor."""
    c = np.array(center, dtype=np.float32)
    R = rot_matrix(0.0, yaw, fuselage_pitch)
    s = scale

    def _w(lx: float, ly: float, lz: float) -> tuple[float, float, float]:
        return tuple((c + R @ np.array([lx * s, ly * s, lz * s], dtype=np.float32)).tolist())

    # Twin tubular aluminum landing skids & cross-struts
    for sz in (-0.46, 0.46):
        sc.add_cylinder(_w(-0.78, -0.78, sz), _w(0.86, -0.78, sz), 0.045 * s, 0.045 * s, STEEL_BRIGHT, segments=10, metallic=0.86)
        sc.add_cylinder(_w(-0.42, -0.34, sz * 0.72), _w(-0.42, -0.78, sz), 0.036 * s, 0.036 * s, STEEL_MID, segments=8, metallic=0.82)
        sc.add_cylinder(_w(0.42, -0.34, sz * 0.72), _w(0.42, -0.78, sz), 0.036 * s, 0.036 * s, STEEL_MID, segments=8, metallic=0.82)

    # Main fuselage floor, rear engine cowling & roof deck (front left side open when open_cockpit=True so seated BOLT + legs are 100% visible!)
    sc.add_box(_w(0.02, -0.36, 0.0), (1.72 * s, 0.16 * s, 0.96 * s), HELI_DARK, rot=(0.0, yaw, fuselage_pitch), metallic=0.58)
    sc.add_box(_w(-0.48, 0.08, 0.0), (0.86 * s, 0.76 * s, 0.92 * s), HELI_NAVY, rot=(0.0, yaw, fuselage_pitch), metallic=0.62, texture="painted_metal")
    sc.add_box(_w(0.18, 0.48, -0.22 if open_cockpit else 0.0), (1.28 * s, 0.12 * s, 0.56 * s if open_cockpit else 0.92 * s), HELI_NAVY, rot=(0.0, yaw, fuselage_pitch), metallic=0.62)
    if not open_cockpit:
        sc.add_capsule(_w(0.32, 0.04, 0.0), _w(0.98, -0.10, 0.0), 0.42 * s, 0.28 * s, GLASS_TINT, metallic=0.78, segments=14)
    else:
        # Open cockpit back seat, windshield frame & red collective pitch lever on left!
        sc.add_box(_w(-0.08, 0.02, -0.42), (0.95 * s, 0.72 * s, 0.08 * s), HELI_NAVY, rot=(0.0, yaw, fuselage_pitch), metallic=0.58)
        sc.add_cylinder(_w(0.92, -0.30, -0.38), _w(0.68, 0.46, -0.38), 0.045 * s, 0.045 * s, HELI_NAVY, segments=8, metallic=0.72)
        sc.add_box(_w(-0.05, -0.18, 0.0), (0.58 * s, 0.14 * s, 0.54 * s), HELI_DARK, rot=(0.0, yaw, fuselage_pitch), metallic=0.25)
    # Yellow fuselage stripe & dead engine status ring
    sc.add_box(_w(-0.48, -0.02, 0.47), (0.84 * s, 0.14 * s, 0.04 * s), DANGER if engine_dead else HELI_STRIPE, rot=(0.0, yaw, fuselage_pitch), emissive=0.55 if engine_dead else 0.12)

    # Articulated Red Collective Pitch Lever in cockpit (lowers DOWN for autorotation, pulls UP for landing flare!)
    col_ang = _lerp(-0.35, 0.48, collective_pos)
    col_tip = _w(0.28 + math.cos(col_ang) * 0.44, -0.24 + math.sin(col_ang) * 0.44, 0.28)
    sc.add_cylinder(_w(0.18, -0.28, 0.28), col_tip, 0.032 * s, 0.028 * s, STEEL_BRIGHT, segments=8, metallic=0.88)
    sc.add_sphere(col_tip, 0.072 * s, LEVER_RED, metallic=0.58)

    # Tapered tail boom, vertical stabilizer fin & spinning tail rotor!
    sc.add_cylinder(_w(-0.88, 0.14, 0.0), _w(-2.35, 0.24, 0.0), 0.22 * s, 0.09 * s, HELI_NAVY, segments=12, metallic=0.64)
    sc.add_box(_w(-2.32, 0.44, 0.0), (0.34 * s, 0.62 * s, 0.06 * s), HELI_STRIPE, rot=(0.0, yaw, fuselage_pitch - 0.18), metallic=0.55)
    for k in range(2):
        ta = rotor_ang * 2.6 + k * math.pi
        sc.add_box(_w(-2.34, 0.42 + math.sin(ta) * 0.22, 0.12), (0.06 * s, 0.42 * s, 0.04 * s), STEEL_BRIGHT, rot=(0.0, yaw, ta), metallic=0.84)

    # Main rotor mast + swashplate + 4 articulated pitch-animated main rotor blades!
    mast_top = _w(-0.08, 0.92, 0.0)
    sc.add_cylinder(_w(-0.08, 0.46, 0.0), mast_top, 0.085 * s, 0.085 * s, STEEL_BRIGHT, segments=14, metallic=0.90)
    sc.add_torus(_w(-0.08, 0.72, 0.0), 0.18 * s, 0.038 * s, BRASS_GOLD, rot=(math.pi * 0.5, yaw, fuselage_pitch), major_segments=16, minor_segments=6, metallic=0.86)
    sc.add_sphere(mast_top, 0.14 * s, HELI_DARK, metallic=0.74)
    for k in range(4):
        ba = rotor_ang + k * (math.pi * 0.5)
        bx = math.cos(ba) * 1.15
        bz = math.sin(ba) * 1.15
        sc.add_box(
            _w(-0.08 + bx, 0.94, bz),
            (2.15 * s, 0.042 * s, 0.16 * s),
            STEEL_MID if k % 2 == 0 else HELI_DARK,
            rot=(blade_pitch, yaw - ba, fuselage_pitch),
            metallic=0.72,
        )
    # Rotational rotor disc arc smear
    sc.add_motion_arc_3d(mast_top, 2.05 * s, rotor_ang, rotor_ang + 2.2, rot=(math.pi * 0.5, yaw, fuselage_pitch), rgb=CYAN, width=4, opacity=0.52, segments=14, bloom=True)

    # Optional bright cyan UPWARD autorotation airflow arrows piercing through the rotor disc!
    if upflow_arrows:
        for ax in (-1.15, 0.95):
            sc.add_arrow_3d(_w(ax, -0.35, 0.35), _w(ax, 1.38, 0.35), CYAN, shaft_r=0.052 * s, head_r=0.14 * s)

    return {
        "center": _w(0.0, 0.05, 0.0),
        "mast": mast_top,
        "cockpit_seat": _w(0.16, 0.12, 0.02),
        "collective": col_tip,
        "skids": _w(0.0, -0.78, 0.0),
    }


def _add_freewheel_sprag_clutch(
    sc: Scene3D,
    center: tuple[float, float, float],
    *,
    engine_ang: float,
    rotor_ang: float,
    disengaged: float = 0.0,
    yaw: float = -0.10,
    scale: float = 1.0,
) -> dict[str, tuple[float, float, float]]:
    """Macro 3D cutaway of helicopter one-way freewheel sprag clutch (inner dead engine shaft vs outer free-spinning rotor race!)."""
    c = np.array(center, dtype=np.float32)
    R = rot_matrix(0.0, yaw, 0.0)
    s = scale

    def _w(lx: float, ly: float, lz: float) -> tuple[float, float, float]:
        return tuple((c + R @ np.array([lx * s, ly * s, lz * s], dtype=np.float32)).tolist())

    # Outer spinning rotor drum ring
    out_col = EMERALD if disengaged > 0.45 else STEEL_BRIGHT
    sc.add_torus(_w(0.0, 0.0, 0.0), 0.76 * s, 0.11 * s, out_col, rot=(0.0, yaw, 0.0), major_segments=24, minor_segments=8, metallic=0.86, emissive=0.35 * disengaged)
    sc.add_gear_3d(_w(0.0, 0.0, -0.14), 0.88 * s, 0.14 * s, 16, rotor_ang, STEEL_MID, rot=(0.0, yaw, 0.0), metallic=0.84)

    # Inner engine drive hub (stops dead RED when engine_dead / disengaged!)
    in_col = DANGER if disengaged > 0.45 else CYAN
    sc.add_cylinder(_w(0.0, 0.0, -0.26), _w(0.0, 0.0, 0.26), 0.34 * s, 0.34 * s, in_col, segments=18, metallic=0.82, emissive=0.35 * disengaged)
    sc.add_box(_w(0.0, math.sin(engine_ang) * 0.20, 0.28), (0.08 * s, 0.26 * s, 0.05 * s), STEEL_BRIGHT, rot=(0.0, yaw, engine_ang), metallic=0.90)

    # 10 Asymmetric Golden Sprag Wedges tilting cleanly out of lock as disengaged -> 1.0!
    for k in range(10):
        a = rotor_ang * 0.5 + k * (math.tau / 10.0)
        tilt = a + 0.42 + 0.45 * disengaged
        sc.add_box(_w(math.cos(a) * 0.54, math.sin(a) * 0.54, 0.06), (0.16 * s, 0.09 * s, 0.14 * s), BRASS_GOLD, rot=(0.0, yaw, tilt), metallic=0.90, emissive=0.28 * disengaged)

    return {"hub": _w(0.0, 0.0, 0.0), "sprag": _w(0.54, 0.0, 0.06)}


@register_scene("ep28_helicopter_autorotation")
class HelicopterAutorotationScene(EpisodeScene):
    """10-beat Engine v4.2.1 + BOLT v5.2 Helicopter Zero-Engine Autorotation episode with open cockpit collective IK & freewheel clutch."""

    slug = "ep28_helicopter_autorotation"
    episode_id = "ep28"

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
        cam = Camera3D(eye=(-0.15, 0.45, 7.65 if is_cover else 6.65), target=(-0.15, 0.05, 0.0), fov_deg=41.0, cy_offset=20.0)
        sc = Scene3D(cam)
        sc.add_floor_grid(y_level=-1.68, span=12.0, step=1.0, rgb=(34, 72, 126), t=1.6, particles=True)
        pts = _add_helicopter_assembly(sc, (0.0, -0.02, 0.0), rotor_ang=0.8, blade_pitch=-0.12, fuselage_pitch=-0.06, engine_dead=True, upflow_arrows=True, yaw=-0.28, scale=0.92)
        bgr = sc.render_to_bgr(self.bg_studio_bgr, focus_depth=cam.depth_of(pts["mast"]), dof_strength=0.35, dof_range=1.9, vignette=0.22, depth_haze=0.12)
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
        _, scene_key = self.beat_map.get(beat_id, ("ISO_WIDE", "heli_engine_out_hero"))
        b_idx = self.beat_index.get(beat_id, 0)
        overall_progress = (b_idx + beat_progress) / max(1.0, float(len(self.beat_index)))

        telemetry_cfg: dict[str, tuple[str, str, str, bool, str, str, int, str | None]] = {
            "heli_engine_out_hero": ("3,000 FT", "ENGINE", "0% POWER", False, "danger", "danger", 0, None),
            "bolt_drops_collective_cockpit": ("ENGINE OUT", "LEVER", "COLLECTIVE DOWN", False, "attn", "attn", 1, "DROP COLLECTIVE IMMEDIATELY!"),
            "rotor_drive_exploded_3plane": ("CUTAWAY", "ROTOR", "3 PARTS", False, "info", "info", 2, "WHAT'S INSIDE?"),
            "freewheel_clutch_disengages": ("FREEWHEEL", "CLUTCH", "UNLOCKED!", False, "info", "info", 2, "SPRAG CLUTCH FREES ROTOR"),
            "upward_airflow_autorotation": ("GLIDING", "AIRFLOW", "UPWARD WIND", True, "info", "info", 3, "RISING AIR SPINS BLADES"),
            "rotor_rpm_energy_gauge": ("STORED", "ROTOR", "100% RPM!", True, "attn", "attn", 3, "BLADES STORE FLYING ENERGY"),
            "bolt_pulls_collective_flare": ("50 FT AGL", "FLARE", "COLLECTIVE UP!", True, "attn", "attn", 4, "FLARE NOSE + PULL COLLECTIVE!"),
            "soft_skid_touchdown_climax": ("LANDED", "ENGINE", "0% THRUST!", True, "safe", "safe", 4, "SOFT TOUCHDOWN — ZERO POWER!"),
            "autorotation_comparison_bars": ("VERDICT", "FUEL", "0% ENGINE", False, "safe", "safe", 4, "PURE AIRFLOW LANDS SAFELY"),
            "verdict_cta_card": ("VERDICT", "FUEL", "0% ENGINE", False, "safe", "safe", 4, None),
        }
        spd_lbl, m_lbl, m_val, is_slow, hud_status, plaque_status, step_num, plaque_txt = telemetry_cfg.get(
            scene_key, ("3,000 FT", "ENGINE", "0% POWER", False, "info", "info", 0, None)
        )

        bg = self.bg_studio_bgr
        if scene_key in ("heli_engine_out_hero", "bolt_drops_collective_cockpit", "bolt_pulls_collective_flare"):
            bg = self.bg_alert_bgr
        elif scene_key in ("soft_skid_touchdown_climax", "autorotation_comparison_bars", "verdict_cta_card"):
            bg = self.bg_safe_bgr

        focus_depth: float | None = None
        dof_strength = 0.0
        dof_range = 1.24
        dof_bokeh_boost = 0.40
        vignette = 0.22
        depth_haze = 0.13

        cam = Camera3D(eye=(0.0, 0.45, 7.6), target=(0.0, -0.05, 0.0), fov_deg=41.0, cy_offset=42.0)
        sc = Scene3D(cam)
        labels_to_draw: list[tuple[str, int, int, tuple[int, int, int], tuple[int, int] | None]] = []
        gauge_spec: tuple[int, int, int, float, str, str, bool] | None = None

        # BEAT 1: SHARP FRAME 0 HERO (dof<=0.45 at t=0!) — Engine Dead at 3,000 ft, Smooth Autorotation Glide!
        if scene_key == "heli_engine_out_hero":
            bp = beat_progress
            cam = Camera3D(eye=(0.22 * math.sin(bp * 2.0), 0.45, 7.55), target=(-0.15, 0.02, 0.0), fov_deg=41.0, cy_offset=42.0)
            sc = Scene3D(cam)
            sc.add_floor_grid(y_level=-1.75, span=12.0, step=1.0, rgb=(34, 72, 126), t=t, particles=True)
            pts = _add_helicopter_assembly(sc, (0.12, 0.35 - 0.55 * bp, 0.0), rotor_ang=t * 4.4, blade_pitch=-0.10, fuselage_pitch=-0.06, engine_dead=True, upflow_arrows=True, yaw=-0.26, scale=0.88)
            focus_depth = cam.depth_of(pts["mast"])
            dof_strength = _lerp(0.24, 0.72, smootherstep(0.06, 0.24, bp))
            dof_range = 1.48
            u, v, _, _ = cam.project_point(pts["mast"])
            labels_to_draw.append(("ENGINE DEAD — STILL GLIDES!", 465, 560, CYAN, (int(u), int(v))))

        # BEAT 2: BOLT SEATED IN OPEN COCKPIT (show_legs=True!) PULLS COLLECTIVE LEVER DOWN WITH 2-BONE IK!
        elif scene_key == "bolt_drops_collective_cockpit":
            bp = beat_progress
            drop_f = smootherstep(0.14, 0.72, bp)
            cam = Camera3D(eye=(0.12, 0.42, 5.45), target=(0.05, 0.02, 0.0), fov_deg=41.0, cy_offset=42.0)
            sc = Scene3D(cam)
            sc.add_floor_grid(y_level=-1.65, span=11.0, step=1.0, rgb=(34, 72, 126), t=t, particles=True)
            pts = _add_helicopter_assembly(sc, (0.05, -0.05, 0.0), rotor_ang=t * 4.2, blade_pitch=_lerp(0.25, -0.14, drop_f), engine_dead=True, open_cockpit=True, collective_pos=1.0 - drop_f, yaw=-0.18, scale=1.02)
            # H-12: seated inside open cockpit with show_legs=True!
            add_crash_test_dummy(sc, pos=pts["cockpit_seat"], scale=0.56, yaw=1.18, pose="drive_car", emotion="curious", t=t, show_legs=True, l_hand_target=pts["collective"], hand_ik_weight=1.0)
            sc.add_arrow_3d((0.68, 0.32, 0.48), (0.68, -0.45, 0.48), AMBER, shaft_r=0.055, head_r=0.14)
            focus_depth = cam.depth_of(pts["collective"])
            dof_strength = 0.76
            dof_range = 1.35
            u, v, _, _ = cam.project_point(pts["collective"])
            labels_to_draw.append(("PULL COLLECTIVE DOWN -> FLAT BLADES", 455, 520, AMBER, (int(u), int(v))))

        # BEAT 3: 3-PLANE RACK FOCUS INSIDE ROTOR MAST (H-09: 'WHAT'S INSIDE?')
        elif scene_key == "rotor_drive_exploded_3plane":
            bp = beat_progress
            sweep = smootherstep(0.05, 0.92, bp)
            cam = Camera3D(eye=(_lerp(-0.85, 0.85, sweep), 0.42, 6.20), target=(_lerp(-0.65, 0.75, sweep), -0.05, 0.0), fov_deg=41.0, cy_offset=42.0)
            sc = Scene3D(cam)
            sc.add_floor_grid(y_level=-1.65, span=12.0, step=1.0, rgb=(34, 72, 126), t=t, particles=True)
            for seg in range(12):
                x0 = -1.65 + seg * 0.28
                sc.add_line_3d((x0, -0.05, 0.0), (x0 + 0.14, -0.05, 0.0), CYAN, width=3)

            s1 = (-1.35, -0.05, 0.35)
            _add_freewheel_sprag_clutch(sc, s1, engine_ang=0.0, rotor_ang=t * 3.0, disengaged=1.0, yaw=0.10, scale=0.62)
            s2 = (0.0, -0.05, 0.0)
            sc.add_torus(s2, 0.48, 0.10, BRASS_GOLD, rot=(math.pi * 0.5, 0.0, t), major_segments=18, minor_segments=6, metallic=0.88)
            s3 = (1.35, -0.05, -0.35)
            sc.add_box((1.35, -0.05, -0.35), (1.15, 0.08, 0.28), STEEL_BRIGHT, rot=(0.25 * math.sin(t * 2.5), -0.15, 0.0), metallic=0.84)

            if sweep < 0.34:
                focus_depth = cam.depth_of(s1)
                u, v, _, _ = cam.project_point(s1)
                labels_to_draw.append(("1. ONE-WAY FREEWHEEL CLUTCH", 455, 520, EMERALD, (int(u), int(v))))
            elif sweep < 0.67:
                focus_depth = cam.depth_of(s2)
                u, v, _, _ = cam.project_point(s2)
                labels_to_draw.append(("2. TILT SWASHPLATE RING", 455, 520, BRASS_GOLD, (int(u), int(v))))
            else:
                focus_depth = cam.depth_of(s3)
                u, v, _, _ = cam.project_point(s3)
                labels_to_draw.append(("3. VARIABLE-PITCH BLADES", 455, 520, CYAN, (int(u), int(v))))
            dof_strength = 0.88
            dof_range = 1.18

        # BEAT 4: FREEWHEEL SPRAG CLUTCH DISENGAGES DEAD ENGINE LIKE A BICYCLE!
        elif scene_key == "freewheel_clutch_disengages":
            bp = beat_progress
            dis = smootherstep(0.14, 0.62, bp)
            cam = Camera3D(eye=(0.0, 0.18, 4.65), target=(0.0, 0.0, 0.0), fov_deg=41.0, cy_offset=42.0)
            sc = Scene3D(cam)
            sc.add_floor_grid(y_level=-1.65, span=10.0, step=1.0, rgb=(34, 72, 126), t=t, particles=True)
            pts = _add_freewheel_sprag_clutch(sc, (0.0, 0.02, 0.0), engine_ang=t * 3.0 * (1.0 - dis), rotor_ang=t * 4.2, disengaged=dis, yaw=-0.08, scale=1.22)
            sc.add_arrow_3d((-0.85, 0.92, 0.35), (0.55, 0.92, 0.35), EMERALD, shaft_r=0.055, head_r=0.14)
            focus_depth = cam.depth_of(pts["sprag"])
            dof_strength = 0.84
            dof_range = 1.20
            u, v, _, _ = cam.project_point(pts["sprag"])
            labels_to_draw.append(("CLUTCH FREES ROTOR FROM ENGINE!", 455, 520, EMERALD, (int(u), int(v))))

        # BEAT 5: UPWARD AIRFLOW SPINS FLAT BLADES LIKE A WINDMILL / MAPLE SEED!
        elif scene_key == "upward_airflow_autorotation":
            bp = beat_progress
            cam = Camera3D(eye=(0.0, 0.42, 6.85), target=(-0.10, 0.08, 0.0), fov_deg=41.0, cy_offset=42.0)
            sc = Scene3D(cam)
            sc.add_floor_grid(y_level=-1.75, span=12.0, step=1.0, rgb=(34, 72, 126), t=t, particles=True)
            pts = _add_helicopter_assembly(sc, (0.10, 0.25 - 0.35 * bp, 0.0), rotor_ang=t * 4.8, blade_pitch=-0.12, fuselage_pitch=-0.05, engine_dead=True, upflow_arrows=True, yaw=-0.22, scale=0.92)
            focus_depth = cam.depth_of(pts["mast"])
            dof_strength = 0.78
            dof_range = 1.32
            u, v, _, _ = cam.project_point(pts["mast"])
            labels_to_draw.append(("RISING AIR DRIVES ROTOR SPIN!", 455, 520, CYAN, (int(u), int(v))))

        # BEAT 6: ROTOR STORES KINETIC ENERGY AT 100% RPM + BIG r=130 ROTOR RPM GAUGE!
        elif scene_key == "rotor_rpm_energy_gauge":
            bp = beat_progress
            rpm_pct = int(round(_lerp(88.0, 102.0, smootherstep(0.10, 0.82, bp))))
            m_val = f"{rpm_pct}% RPM"
            cam = Camera3D(eye=(0.05, 0.45, 7.25), target=(-0.05, -0.52, 0.0), fov_deg=41.0, cy_offset=10.0)
            sc = Scene3D(cam)
            sc.add_floor_grid(y_level=-1.75, span=12.0, step=1.0, rgb=(34, 72, 126), t=t, particles=True)
            pts = _add_helicopter_assembly(sc, (0.28, 0.24, 0.0), rotor_ang=t * 5.2, blade_pitch=-0.10, fuselage_pitch=-0.04, engine_dead=True, upflow_arrows=True, yaw=-0.24, scale=0.86)
            focus_depth = cam.depth_of(pts["mast"])
            dof_strength = 0.78
            dof_range = 1.32
            u, v, _, _ = cam.project_point(pts["mast"])
            labels_to_draw.append(("ROTOR = FLYING ENERGY BATTERY!", 455, 520, AMBER, (int(u), int(v))))
            gauge_spec = (205, 1215, 130, rpm_pct / 105.0, "ROTOR RPM", f"{rpm_pct}%!", True)

        # BEAT 7: 50 FEET ABOVE GROUND — BOLT FLARES NOSE BACK & PULLS COLLECTIVE LEVER UP!
        elif scene_key == "bolt_pulls_collective_flare":
            bp = beat_progress
            flare_f = smootherstep(0.16, 0.78, bp)
            cam = Camera3D(eye=(0.10, 0.40, 5.65), target=(0.05, 0.0, 0.0), fov_deg=41.0, cy_offset=42.0)
            sc = Scene3D(cam)
            sc.add_floor_grid(y_level=-1.65, span=11.0, step=1.0, rgb=(42, 74, 128), t=t, particles=True)
            pts = _add_helicopter_assembly(sc, (0.05, 0.12 - 0.22 * flare_f, 0.0), rotor_ang=t * _lerp(5.0, 3.6, flare_f), blade_pitch=_lerp(-0.12, 0.36, flare_f), fuselage_pitch=0.22 * flare_f, engine_dead=True, open_cockpit=True, collective_pos=flare_f, yaw=-0.18, scale=0.98)
            add_crash_test_dummy(sc, pos=pts["cockpit_seat"], scale=0.56, yaw=1.18, pose="drive_car", emotion="excited", t=t, show_legs=True, l_hand_target=pts["collective"], hand_ik_weight=1.0)
            sc.add_arrow_3d((0.68, -0.42, 0.48), (0.68, 0.38, 0.48), EMERALD, shaft_r=0.058, head_r=0.15)
            focus_depth = cam.depth_of(pts["collective"])
            dof_strength = 0.76
            dof_range = 1.35
            u, v, _, _ = cam.project_point(pts["collective"])
            labels_to_draw.append(("PULL COLLECTIVE UP -> CUSHION!", 455, 520, EMERALD, (int(u), int(v))))

        # BEAT 8: CLIMAX — SOFT SKID TOUCHDOWN ON GROUND WITH ZERO ENGINE POWER + GREEN GAUGE!
        elif scene_key == "soft_skid_touchdown_climax":
            bp = beat_progress
            land_f = clamp(spring_step(bp, 0.10, duration=0.55, stiffness=18.0, damping=0.72), 0.0, 1.0)
            cam = Camera3D(eye=(0.05, 0.45, 7.20), target=(0.0, -0.58, 0.0), fov_deg=41.0, cy_offset=10.0)
            sc = Scene3D(cam)
            sc.add_floor_grid(y_level=-1.18, span=12.0, step=1.0, rgb=(34, 72, 126), t=t, particles=True)
            pts = _add_helicopter_assembly(sc, (0.28, _lerp(0.32, -0.40, land_f), 0.0), rotor_ang=t * _lerp(3.6, 1.2, land_f), blade_pitch=0.28 * (1.0 - 0.5 * land_f), fuselage_pitch=0.14 * (1.0 - land_f), engine_dead=True, yaw=-0.24, scale=0.88)
            focus_depth = cam.depth_of(pts["skids"])
            dof_strength = 0.74
            dof_range = 1.38
            u, v, _, _ = cam.project_point(pts["skids"])
            labels_to_draw.append(("GENTLE TOUCHDOWN — 0% ENGINE!", 455, 520, EMERALD, (int(u), int(v))))
            gauge_spec = (205, 1215, 130, 1.0, "LANDING", "SAFE!", True)

        # BEAT 9: COMPARISON BARS (H-10 & H-11: 0.0 empty track for 0% ENGINE POWER!)
        elif scene_key == "autorotation_comparison_bars":
            cam = Camera3D(eye=(0.24 * math.sin(t * 0.7), 0.45, 8.20), target=(0.0, -1.12, 0.0), fov_deg=41.0, cy_offset=0.0)
            sc = Scene3D(cam)
            sc.add_floor_grid(y_level=-1.45, span=12.0, step=1.0, rgb=(34, 72, 126), t=t, particles=True)
            _add_helicopter_assembly(sc, (0.98, -0.25, -0.45), rotor_ang=t * 1.4, engine_dead=True, yaw=-0.30, scale=0.68)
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

        if scene_key == "autorotation_comparison_bars" and beat_progress >= 0.20:
            reveal_p = clamp((beat_progress - 0.20) / 0.45)
            draw_comparison_bars(
                draw,
                x0=68,
                y0=1025,
                width=784,
                height=315,
                items=[
                    ("ROTOR ENERGY STORED", "100% RPM", 1.0, SEMANTIC_TOKENS["info"]),
                    ("FLARE TOUCHDOWN", "SOFT SKIDS", 0.92, SEMANTIC_TOKENS["safe"]),
                    ("ENGINE POWER USED", "0% THRUST", 0.0, SEMANTIC_TOKENS["safe"]),
                ],
                progress=reveal_p,
                palette=p,
                font_path=self.font_black,
            )

        elif scene_key == "verdict_cta_card":
            draw_diegetic_follow_sign(draw, t, p, self.font_black, self.font_bold, x0=380, y0=415, width=470, height=465)
            draw_comment_prompt_card(draw, question="TRUST ZERO-ENGINE LANDING?", palette=p, font_black=self.font_black, font_bold=self.font_bold, y0=945, prompt="ANSWER IN THE COMMENTS", x0=365, x1=852)
