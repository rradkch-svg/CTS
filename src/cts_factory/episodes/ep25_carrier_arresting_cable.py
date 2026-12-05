"""Episode 25 (A): How One Steel Cable STOPS a 30-Ton Jet — Engine v4.2.1 + BOLT v5.2 Sculpted Torso, Flight Deck Tailhook Catch, Dynamic V-Cable Stretch & Below-Deck Hydraulic Arresting Engine."""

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

DECK_GREY = (54, 62, 74)
DECK_STRIPE = (232, 206, 62)
JET_GREY = (138, 152, 168)
JET_DARK = (46, 56, 70)
CANOPY_GLASS = (44, 168, 224)
STEEL_BRIGHT = (212, 226, 240)
STEEL_MID = (128, 142, 162)
FLUID_BLUE = (34, 178, 255)
VALVE_RED = (224, 54, 66)
AFTERBURNER = (255, 148, 42)
CYAN = (0, 212, 255)
EMERALD = (46, 229, 139)
DANGER = (255, 46, 76)
AMBER = (255, 176, 32)


def _lerp(a: float, b: float, f: float) -> float:
    return a + (b - a) * f


def _add_carrier_fighter_jet(
    sc: Scene3D,
    center: tuple[float, float, float],
    *,
    pitch: float = 0.0,
    afterburner: float = 1.0,
    hook_down: float = 1.0,
    yaw: float = -0.22,
    scale: float = 1.0,
) -> dict[str, tuple[float, float, float]]:
    """Constitution-compliant 3D Navy twin-tail fighter jet (H-13): fuselage, swept delta wings, intakes, canopy, twin exhausts, gear & steel tailhook."""
    c = np.array(center, dtype=np.float32)
    R = rot_matrix(0.0, yaw, pitch)
    s = scale

    def _w(lx: float, ly: float, lz: float) -> tuple[float, float, float]:
        return tuple((c + R @ np.array([lx * s, ly * s, lz * s], dtype=np.float32)).tolist())

    # Sleek tapered main fuselage + nose radome
    sc.add_cylinder(_w(-1.35, 0.0, 0.0), _w(1.05, 0.0, 0.0), 0.25 * s, 0.22 * s, JET_GREY, segments=16, metallic=0.68)
    sc.add_cylinder(_w(1.02, 0.0, 0.0), _w(1.78, -0.04, 0.0), 0.22 * s, 0.03 * s, JET_DARK, segments=14, metallic=0.58)
    # Bubble glass cockpit canopy
    sc.add_capsule(_w(0.32, 0.22, 0.0), _w(0.92, 0.16, 0.0), 0.15 * s, 0.12 * s, CANOPY_GLASS, metallic=0.82, segments=12)
    # Twin side air intakes + wide swept delta wings
    for sz in (-1.0, 1.0):
        sc.add_box(_w(-0.10, -0.04, sz * 0.32), (1.15 * s, 0.22 * s, 0.22 * s), JET_DARK, rot=(0.0, yaw, pitch), metallic=0.62)
        sc.add_box(_w(-0.35, 0.0, sz * 0.88), (1.02 * s, 0.07 * s, 0.96 * s), JET_GREY, rot=(0.0, yaw + sz * 0.28, pitch), metallic=0.66, texture="painted_metal")
        # Cantilevered twin vertical tail fins
        sc.add_box(_w(-1.12, 0.42, sz * 0.34), (0.58 * s, 0.56 * s, 0.06 * s), JET_GREY, rot=(sz * 0.22, yaw, pitch), metallic=0.64)
        # Dual engine nozzles + glowing afterburner plumes!
        sc.add_cylinder(_w(-1.46, -0.02, sz * 0.14), _w(-1.26, -0.02, sz * 0.14), 0.12 * s, 0.14 * s, JET_DARK, segments=12, metallic=0.82)
        if afterburner > 0.1:
            pl_len = (0.35 + 0.58 * afterburner)
            sc.add_cylinder(_w(-1.46 - pl_len, -0.02, sz * 0.14), _w(-1.44, -0.02, sz * 0.14), 0.03 * s, 0.11 * s, AFTERBURNER, segments=10, emissive=0.92 * afterburner, bloom=True)
    # Tricycle landing gear struts + rubber tires
    for gx, gz in ((0.85, 0.0), (-0.42, -0.34), (-0.42, 0.34)):
        sc.add_cylinder(_w(gx, -0.14, gz), _w(gx, -0.52, gz), 0.035 * s, 0.035 * s, STEEL_BRIGHT, segments=8, metallic=0.88)
        sc.add_cylinder(_w(gx, -0.54, gz - 0.06), _w(gx, -0.54, gz + 0.06), 0.12 * s, 0.12 * s, (26, 30, 38), segments=12, metallic=0.20)

    # Articulated hardened steel Tailhook extending downward beneath tail!
    hook_ang = 0.65 * hook_down
    hook_tip = _w(-1.10 - math.cos(hook_ang) * 0.85, -0.12 - math.sin(hook_ang) * 0.72, 0.0)
    sc.add_cylinder(_w(-1.08, -0.12, 0.0), hook_tip, 0.042 * s, 0.035 * s, STEEL_BRIGHT, segments=10, metallic=0.90)
    sc.add_sphere(hook_tip, 0.075 * s, AMBER, metallic=0.82, emissive=0.35)

    return {"nose": _w(1.65, 0.0, 0.0), "tailhook": hook_tip, "center": _w(0.0, 0.0, 0.0)}


def _add_carrier_deck_and_wires(
    sc: Scene3D,
    *,
    y_deck: float = -1.18,
    wire_hook_pt: tuple[float, float, float] | None = None,
    yaw: float = -0.22,
) -> None:
    """Armored aircraft carrier flight deck with painted stripes, deck sheaves & 4 arresting wires (Wire #3 stretches dynamically!)."""
    R = rot_matrix(0.0, yaw, 0.0)

    def _w(lx: float, ly: float, lz: float) -> tuple[float, float, float]:
        return tuple((R @ np.array([lx, ly, lz], dtype=np.float32)).tolist())

    sc.add_box(_w(0.0, y_deck - 0.14, 0.0), (9.5, 0.26, 3.6), DECK_GREY, rot=(0.0, yaw, 0.0), metallic=0.36, texture="concrete")
    for sx in (-2.6, -1.2, 0.2, 1.6, 3.0):
        sc.add_box(_w(sx, y_deck + 0.01, 0.0), (0.72, 0.02, 0.14), DECK_STRIPE, rot=(0.0, yaw, 0.0), metallic=0.18)
    # 4 transverse steel arresting cables (#3 stretches into a V to wire_hook_pt!)
    wire_xs = (-1.85, -1.15, -0.45, 0.25)
    for idx, wx in enumerate(wire_xs):
        p_left = _w(wx, y_deck + 0.05, -1.62)
        p_right = _w(wx, y_deck + 0.05, 1.62)
        if idx == 2 and wire_hook_pt is not None:
            sc.add_tube_3d([p_left, wire_hook_pt, p_right], radius=0.036, rgb=AMBER, segments=8, metallic=0.86)
        else:
            sc.add_cylinder(p_left, p_right, 0.028, 0.028, STEEL_BRIGHT, segments=8, metallic=0.86)


def _add_hydraulic_arresting_engine(
    sc: Scene3D,
    center: tuple[float, float, float],
    *,
    ram_compress: float = 0.0,
    fluid_pressure: float = 0.0,
    sheave_ang: float = 0.0,
    yaw: float = -0.14,
    scale: float = 1.0,
) -> dict[str, tuple[float, float, float]]:
    """Below-deck hydraulic arresting cylinder: stacked steel sheaves, chrome ram piston, cutaway pressure tube, metering valve & calibration lever."""
    c = np.array(center, dtype=np.float32)
    R = rot_matrix(0.0, yaw, 0.0)
    s = scale

    def _w(lx: float, ly: float, lz: float) -> tuple[float, float, float]:
        return tuple((c + R @ np.array([lx * s, ly * s, lz * s], dtype=np.float32)).tolist())

    # Heavy cutaway steel cylinder casing (backplate + top/bottom walls showing internal pressurized hydraulic fluid!)
    sc.add_box(_w(0.35, 0.0, -0.32), (2.45 * s, 0.96 * s, 0.10 * s), JET_DARK, rot=(0.0, yaw, 0.0), metallic=0.68, texture="cast_iron")
    sc.add_box(_w(0.35, 0.48, 0.0), (2.45 * s, 0.12 * s, 0.72 * s), STEEL_MID, rot=(0.0, yaw, 0.0), metallic=0.78)
    sc.add_box(_w(0.35, -0.48, 0.0), (2.45 * s, 0.12 * s, 0.72 * s), STEEL_MID, rot=(0.0, yaw, 0.0), metallic=0.78)
    sc.add_box(_w(1.56, 0.0, 0.0), (0.14 * s, 1.08 * s, 0.72 * s), STEEL_MID, rot=(0.0, yaw, 0.0), metallic=0.78)

    # Pressurized glowing hydraulic fluid chamber (changes cyan -> hot amber as pressure rises!)
    pist_x = _lerp(-0.55, 0.78, ram_compress)
    f_col = (
        int(_lerp(FLUID_BLUE[0], 255, fluid_pressure * 0.55)),
        int(_lerp(FLUID_BLUE[1], 148, fluid_pressure * 0.55)),
        int(_lerp(FLUID_BLUE[2], 52, fluid_pressure * 0.55)),
    )
    fluid_len = max(0.25, 1.48 - pist_x)
    sc.add_box(_w(0.5 * (pist_x + 1.48), 0.0, -0.02), (fluid_len * s, 0.76 * s, 0.52 * s), f_col, rot=(0.0, yaw, 0.0), metallic=0.28, emissive=0.35 + 0.45 * fluid_pressure)

    # Moving chrome hydraulic ram piston + 6 stacked steel pulley sheaves on left carriage!
    sc.add_cylinder(_w(pist_x - 0.10, 0.0, 0.0), _w(pist_x + 0.10, 0.0, 0.0), 0.38 * s, 0.38 * s, STEEL_BRIGHT, segments=18, metallic=0.92)
    sc.add_cylinder(_w(-1.55 + ram_compress * 0.95, 0.0, 0.0), _w(pist_x, 0.0, 0.0), 0.14 * s, 0.14 * s, STEEL_BRIGHT, segments=14, metallic=0.94)
    # Moving & fixed pulley sheave blocks wrapped in braided steel cable!
    sh_x = -1.55 + ram_compress * 0.95
    for k in range(3):
        sz = -0.22 + k * 0.22
        sc.add_gear_3d(_w(sh_x, 0.0, sz), 0.34 * s, 0.08 * s, 12, sheave_ang, STEEL_BRIGHT, rot=(0.0, yaw, 0.0), metallic=0.88)
        sc.add_cylinder(_w(sh_x, 0.28, sz), _w(-0.78, 0.28, sz), 0.026 * s, 0.026 * s, AMBER, segments=6, metallic=0.85)
        sc.add_cylinder(_w(sh_x, -0.28, sz), _w(-0.78, -0.28, sz), 0.026 * s, 0.026 * s, AMBER, segments=6, metallic=0.85)

    # Tapered precision metering valve + red manual calibration lever on top!
    valve_pt = _w(1.56, 0.64, 0.0)
    sc.add_box(valve_pt, (0.48 * s, 0.36 * s, 0.38 * s), VALVE_RED, rot=(0.0, yaw, 0.0), metallic=0.65)
    lever_tip = _w(1.20, 0.98 - fluid_pressure * 0.16, 0.14)
    sc.add_cylinder(_w(1.42, 0.72, 0.12), lever_tip, 0.036 * s, 0.032 * s, STEEL_BRIGHT, segments=10, metallic=0.90)
    sc.add_sphere(lever_tip, 0.075 * s, AMBER, metallic=0.65)

    return {
        "ram": _w(pist_x, 0.0, 0.0),
        "sheaves": _w(sh_x, 0.0, 0.0),
        "valve": valve_pt,
        "valve_lever": lever_tip,
        "fluid": _w(0.5 * (pist_x + 1.48), 0.0, 0.15),
    }


@register_scene("ep25_carrier_arresting_cable")
class CarrierArrestingCableScene(EpisodeScene):
    """10-beat Engine v4.2.1 + BOLT v5.2 Aircraft Carrier Arresting Cable & Below-Deck Hydraulic Brake Engine."""

    slug = "ep25_carrier_arresting_cable"
    episode_id = "ep25"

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
        cam = Camera3D(eye=(-0.15, 0.72, 7.25 if is_cover else 6.25), target=(0.05, -0.25, 0.0), fov_deg=41.0, cy_offset=20.0)
        sc = Scene3D(cam)
        sc.add_floor_grid(y_level=-1.52, span=12.0, step=1.0, rgb=(42, 74, 128), t=1.6, particles=True)
        j_pts = _add_carrier_fighter_jet(sc, (0.45, -0.52, 0.0), pitch=0.06, afterburner=1.0, hook_down=1.0, yaw=-0.28, scale=1.02)
        _add_carrier_deck_and_wires(sc, y_deck=-1.18, wire_hook_pt=j_pts["tailhook"], yaw=-0.28)
        sc.add_spark_burst(j_pts["tailhook"], (-0.8, 0.65, 0.4), t_local=0.14, count=22, spread=0.82, speed=2.6, seed=25)
        bgr = sc.render_to_bgr(self.bg_alert_bgr, focus_depth=cam.depth_of(j_pts["tailhook"]), dof_strength=0.35, dof_range=1.9, vignette=0.22, depth_haze=0.12)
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
        _, scene_key = self.beat_map.get(beat_id, ("ISO_WIDE", "carrier_jet_cable_hero"))
        b_idx = self.beat_index.get(beat_id, 0)
        overall_progress = (b_idx + beat_progress) / max(1.0, float(len(self.beat_index)))

        telemetry_cfg: dict[str, tuple[str, str, str, bool, str, str, int, str | None]] = {
            "carrier_jet_cable_hero": ("150 MPH", "STOP", "2.0 SEC", False, "attn", "attn", 0, None),
            "bolt_marshals_full_throttle_jet": ("TOUCHDOWN", "THRUST", "100% FULL", False, "attn", "attn", 1, "WHY LAND AT FULL THROTTLE?"),
            "arresting_engine_exploded_3plane": ("BELOW DECK", "SYSTEM", "3 STAGES", False, "info", "info", 2, "WHAT'S INSIDE?"),
            "tailhook_snags_wire_three": ("BOLTER SAFE", "CATCH", "WIRE #3", False, "info", "info", 2, "TAILHOOK SNAGS WIRE #3"),
            "sheaves_compress_hydraulic_ram": ("300 FT", "SHEAVES", "12 PULLEYS", True, "info", "info", 3, "PULLEYS DRIVE 40-FT RAM"),
            "hydraulic_valve_metering_gauge": ("METERING", "FLUID", "4,500 PSI", True, "danger", "danger", 3, "VALVE CALIBRATED TO WEIGHT"),
            "steady_4g_hydraulic_drag": ("SMOOTH", "DECEL", "4.0 G DRAG", True, "attn", "attn", 4, "4G DRAG — ZERO CABLE SNAP"),
            "jet_arrested_complete_climax": ("2.0 SEC", "RUNWAY", "300 FT STOP!", True, "safe", "safe", 4, "30-TON JET STOPPED DEAD!"),
            "carrier_comparison_bars": ("VERDICT", "RUNWAY", "300 FT ONLY", False, "safe", "safe", 4, "20X SHORTER THAN LANDING STRIP"),
            "verdict_cta_card": ("VERDICT", "RUNWAY", "300 FT ONLY", False, "safe", "safe", 4, None),
        }
        spd_lbl, m_lbl, m_val, is_slow, hud_status, plaque_status, step_num, plaque_txt = telemetry_cfg.get(
            scene_key, ("150 MPH", "STOP", "2.0 SEC", False, "info", "info", 0, None)
        )

        bg = self.bg_studio_bgr
        if scene_key in ("carrier_jet_cable_hero", "hydraulic_valve_metering_gauge", "steady_4g_hydraulic_drag"):
            bg = self.bg_alert_bgr
        elif scene_key in ("jet_arrested_complete_climax", "carrier_comparison_bars", "verdict_cta_card"):
            bg = self.bg_safe_bgr

        focus_depth: float | None = None
        dof_strength = 0.0
        dof_range = 1.24
        dof_bokeh_boost = 0.40
        vignette = 0.22
        depth_haze = 0.13

        cam = Camera3D(eye=(0.0, 0.65, 7.2), target=(0.0, -0.20, 0.0), fov_deg=41.0, cy_offset=42.0)
        sc = Scene3D(cam)
        labels_to_draw: list[tuple[str, int, int, tuple[int, int, int], tuple[int, int] | None]] = []
        gauge_spec: tuple[int, int, int, float, str, str, bool] | None = None

        # BEAT 1: SHARP FRAME 0 HERO (dof<=0.45 at t=0!) — 30-Ton Jet Slams Deck & Snags Wire #3!
        if scene_key == "carrier_jet_cable_hero":
            bp = beat_progress
            hit_bp = 0.36
            jet_x = _lerp(-0.32, 0.92, smootherstep(0.0, 0.88, bp))
            t_after = max(0.0, (bp - hit_bp) * 5.0)
            sx, sy, _ = impact_kick_3d(t_after, [(0.0, 0.14, (1.0, -0.6, 0.0))]) if bp >= hit_bp else (0.0, 0.0, 0.0)
            cam = Camera3D(eye=(-0.15 + sx, 0.72 + sy, 7.25), target=(0.12, -0.32, 0.0), fov_deg=41.0, cy_offset=42.0)
            sc = Scene3D(cam)
            sc.add_floor_grid(y_level=-1.52, span=12.0, step=1.0, rgb=(34, 72, 126), t=t, particles=True)
            j_pts = _add_carrier_fighter_jet(sc, (jet_x, -0.52, 0.0), pitch=0.06 * (1.0 - bp), afterburner=1.0, hook_down=1.0, yaw=-0.26, scale=0.96)
            _add_carrier_deck_and_wires(sc, y_deck=-1.18, wire_hook_pt=j_pts["tailhook"] if bp >= hit_bp else None, yaw=-0.26)
            if hit_bp <= bp < hit_bp + 0.24:
                sc.add_spark_burst(j_pts["tailhook"], (-0.8, 0.75, 0.4), t_local=(bp - hit_bp) * 4.5, count=24, spread=0.85, speed=2.6, seed=25)
            focus_depth = cam.depth_of(j_pts["tailhook"])
            dof_strength = _lerp(0.24, 0.72, smootherstep(0.06, 0.24, bp))
            dof_range = 1.48
            u, v, _, _ = cam.project_point(j_pts["tailhook"])
            labels_to_draw.append(("WIRE #3 CATCHES 30-TON JET!" if bp >= hit_bp else "150 MPH CARRIER LANDING", 465, 560, EMERALD if bp >= hit_bp else AMBER, (int(u), int(v))))

        # BEAT 2: BOLT MARSHALS FULL-THROTTLE FIGHTER JET ON FLIGHT DECK!
        elif scene_key == "bolt_marshals_full_throttle_jet":
            bp = beat_progress
            cam = Camera3D(eye=(-0.15, 0.62, 7.15), target=(0.05, -0.24, 0.0), fov_deg=41.0, cy_offset=42.0)
            sc = Scene3D(cam)
            sc.add_floor_grid(y_level=-1.52, span=12.0, step=1.0, rgb=(34, 72, 126), t=t, particles=True)
            j_pts = _add_carrier_fighter_jet(sc, (_lerp(0.35, 0.85, bp), -0.50, -0.45), pitch=0.04, afterburner=1.0, hook_down=1.0, yaw=-0.28, scale=0.90)
            _add_carrier_deck_and_wires(sc, y_deck=-1.18, wire_hook_pt=j_pts["tailhook"], yaw=-0.28)
            add_crash_test_dummy(sc, pos=(-1.42, -0.40, 0.82), scale=0.72, yaw=0.52, pose="excited_point", emotion="curious", t=t, show_legs=True, look_yaw=0.28, arm_energy=1.25)
            sc.add_arrow_3d((-0.25, -0.35, 0.15), (1.05, -0.35, 0.15), AFTERBURNER, shaft_r=0.058, head_r=0.15)
            focus_depth = cam.depth_of(j_pts["center"])
            dof_strength = 0.72
            dof_range = 1.42
            u, v, _, _ = cam.project_point(j_pts["center"])
            labels_to_draw.append(("100% FULL THROTTLE AT TOUCHDOWN!", 455, 520, AFTERBURNER, (int(u), int(v))))

        # BEAT 3: 3-PLANE RACK FOCUS BELOW DECK (H-09: 'WHAT'S INSIDE?')
        elif scene_key == "arresting_engine_exploded_3plane":
            bp = beat_progress
            sweep = smootherstep(0.05, 0.92, bp)
            cam = Camera3D(eye=(_lerp(-0.85, 0.85, sweep), 0.42, 6.20), target=(_lerp(-0.65, 0.75, sweep), -0.10, 0.0), fov_deg=41.0, cy_offset=42.0)
            sc = Scene3D(cam)
            sc.add_floor_grid(y_level=-1.65, span=12.0, step=1.0, rgb=(34, 72, 126), t=t, particles=True)
            for seg in range(12):
                x0 = -1.65 + seg * 0.28
                sc.add_line_3d((x0, -0.05, 0.0), (x0 + 0.14, -0.05, 0.0), CYAN, width=3)

            s1 = (-1.35, -0.05, 0.35)
            sc.add_cylinder((-1.65, 0.22, 0.35), (-1.12, -0.25, 0.35), 0.055, 0.045, STEEL_BRIGHT, segments=10, metallic=0.90)
            sc.add_sphere((-1.12, -0.25, 0.35), 0.11, AMBER, metallic=0.82)
            s2 = (0.0, -0.05, 0.0)
            for kz in (-0.22, 0.0, 0.22):
                sc.add_gear_3d((0.0, -0.05, kz), 0.42, 0.09, 12, t * 2.4, STEEL_BRIGHT, rot=(0.0, 0.0, 0.0), metallic=0.88)
            s3 = (1.35, -0.05, -0.35)
            sc.add_cylinder((0.88, -0.05, -0.35), (1.82, -0.05, -0.35), 0.36, 0.36, FLUID_BLUE, segments=18, metallic=0.65, emissive=0.35)
            sc.add_box((1.65, 0.36, -0.35), (0.34, 0.26, 0.26), VALVE_RED, rot=(0.0, 0.0, 0.0), metallic=0.68)

            if sweep < 0.34:
                focus_depth = cam.depth_of(s1)
                u, v, _, _ = cam.project_point(s1)
                labels_to_draw.append(("1. STEEL TAILHOOK + WIRE #3", 455, 520, AMBER, (int(u), int(v))))
            elif sweep < 0.67:
                focus_depth = cam.depth_of(s2)
                u, v, _, _ = cam.project_point(s2)
                labels_to_draw.append(("2. 12 STACKED DECK SHEAVES", 455, 520, STEEL_BRIGHT, (int(u), int(v))))
            else:
                focus_depth = cam.depth_of(s3)
                u, v, _, _ = cam.project_point(s3)
                labels_to_draw.append(("3. 40-FT HYDRAULIC CYLINDER", 455, 520, CYAN, (int(u), int(v))))
            dof_strength = 0.88
            dof_range = 1.18

        # BEAT 4: TAILHOOK SNAGS WIRE #3 — BOLTER SAFETY VS WIRE CATCH!
        elif scene_key == "tailhook_snags_wire_three":
            bp = beat_progress
            catch_u = smootherstep(0.18, 0.85, bp)
            cam = Camera3D(eye=(_lerp(-0.35, 0.35, catch_u), 0.45, 5.45), target=(0.0, -0.45, 0.0), fov_deg=41.0, cy_offset=42.0)
            sc = Scene3D(cam)
            sc.add_floor_grid(y_level=-1.52, span=12.0, step=1.0, rgb=(34, 72, 126), t=t, particles=True)
            j_pts = _add_carrier_fighter_jet(sc, (_lerp(-0.45, 0.85, catch_u), -0.48, 0.0), pitch=0.05, afterburner=1.0, hook_down=1.0, yaw=-0.16, scale=1.05)
            _add_carrier_deck_and_wires(sc, y_deck=-1.18, wire_hook_pt=j_pts["tailhook"] if bp >= 0.32 else None, yaw=-0.16)
            sc.add_arrow_3d((-0.35, -0.15, 0.40), (0.65, -0.15, 0.40), CYAN, shaft_r=0.055, head_r=0.14)
            focus_depth = cam.depth_of(j_pts["tailhook"])
            dof_strength = 0.82
            dof_range = 1.24
            u, v, _, _ = cam.project_point(j_pts["tailhook"])
            labels_to_draw.append(("TAILHOOK CATCHES WIRE #3!", 455, 520, AMBER, (int(u), int(v))))

        # BEAT 5: 12 STACKED PULLEY SHEAVES COMPRESS 40-FT HYDRAULIC RAM BELOW DECK!
        elif scene_key == "sheaves_compress_hydraulic_ram":
            bp = beat_progress
            comp = smootherstep(0.10, 0.88, bp)
            cam = Camera3D(eye=(_lerp(-0.45, 0.45, comp), 0.38, 5.55), target=(0.0, -0.05, 0.0), fov_deg=41.0, cy_offset=42.0)
            sc = Scene3D(cam)
            sc.add_floor_grid(y_level=-1.55, span=11.0, step=1.0, rgb=(34, 72, 126), t=t, particles=True)
            pts = _add_hydraulic_arresting_engine(sc, (0.05, 0.0, 0.0), ram_compress=comp, fluid_pressure=comp * 0.7, sheave_ang=t * 4.5, yaw=-0.14, scale=1.05)
            sc.add_arrow_3d((-1.15, 0.82, 0.38), (0.35, 0.82, 0.38), CYAN, shaft_r=0.058, head_r=0.15)
            focus_depth = cam.depth_of(pts["ram"])
            dof_strength = 0.82
            dof_range = 1.24
            u, v, _, _ = cam.project_point(pts["sheaves"])
            labels_to_draw.append(("PULLEYS DRIVE CHROME RAM IN!", 455, 520, CYAN, (int(u), int(v))))

        # BEAT 6: WEIGHT-CALIBRATED VALVE METERS HIGH-PRESSURE FLUID + BOLT IK LEVER + BIG r=130 PSI GAUGE!
        elif scene_key == "hydraulic_valve_metering_gauge":
            bp = beat_progress
            pr_f = smootherstep(0.10, 0.85, bp)
            psi_val = int(round(_lerp(800.0, 4500.0, pr_f)))
            m_val = f"{psi_val:,} PSI"
            cam = Camera3D(eye=(0.08, 0.36, 6.75), target=(0.12, -0.82, 0.0), fov_deg=41.0, cy_offset=0.0)
            sc = Scene3D(cam)
            sc.add_floor_grid(y_level=-1.05, span=11.0, step=1.0, rgb=(42, 74, 128), t=t, particles=True)
            pts = _add_hydraulic_arresting_engine(sc, (0.55, 0.24, 0.0), ram_compress=0.35 + 0.55 * pr_f, fluid_pressure=pr_f, sheave_ang=t * 3.8, yaw=-0.16, scale=0.86)
            sc.add_arrow_3d((0.95, 0.28, 0.38), (1.72, 0.82, 0.38), AMBER, shaft_r=0.055, head_r=0.14)
            add_crash_test_dummy(sc, pos=(-1.38, -0.02, 0.56), scale=0.66, yaw=0.48, pose="excited_point", emotion="excited", t=t, show_legs=True, look_yaw=0.28)
            focus_depth = cam.depth_of(pts["valve"])
            dof_strength = 0.78
            dof_range = 1.32
            u, v, _, _ = cam.project_point(pts["valve"])
            labels_to_draw.append(("VALVE METERS FLUID BY WEIGHT!", 455, 520, AMBER, (int(u), int(v))))
            gauge_spec = (225, 1215, 130, psi_val / 4500.0, "FLUID PRESSURE", f"{psi_val:,} PSI", False)

        # BEAT 7: SMOOTH 4G HYDRAULIC DECELERATION — ZERO CABLE SNAP!
        elif scene_key == "steady_4g_hydraulic_drag":
            bp = beat_progress
            comp = 0.55 + 0.40 * smootherstep(0.0, 1.0, bp)
            cam = Camera3D(eye=(0.25, 0.30, 4.95), target=(0.35, 0.05, 0.0), fov_deg=41.0, cy_offset=42.0)
            sc = Scene3D(cam)
            sc.add_floor_grid(y_level=-1.55, span=10.0, step=1.0, rgb=(42, 74, 128), t=t, particles=True)
            pts = _add_hydraulic_arresting_engine(sc, (0.0, 0.05, 0.0), ram_compress=comp, fluid_pressure=0.88, sheave_ang=t * 2.2 * (1.0 - bp), yaw=-0.10, scale=1.10)
            sc.add_arrow_3d((0.65, 0.05, 0.45), (-0.45, 0.05, 0.45), AMBER, shaft_r=0.058, head_r=0.15)
            focus_depth = cam.depth_of(pts["fluid"])
            dof_strength = 0.84
            dof_range = 1.20
            u, v, _, _ = cam.project_point(pts["fluid"])
            labels_to_draw.append(("STEADY 4G HYDRAULIC CUSHION", 455, 520, AMBER, (int(u), int(v))))

        # BEAT 8: CLIMAX — 30-TON JET HALTS DEAD IN 300 FT & 2.0 SEC + GREEN GAUGE!
        elif scene_key == "jet_arrested_complete_climax":
            bp = beat_progress
            stop_f = clamp(spring_step(bp, 0.12, duration=0.52, stiffness=20.0, damping=0.68), 0.0, 1.0)
            cam = Camera3D(eye=(0.10, 0.65, 6.95), target=(0.10, -0.62, 0.0), fov_deg=41.0, cy_offset=10.0)
            sc = Scene3D(cam)
            sc.add_floor_grid(y_level=-1.35, span=12.0, step=1.0, rgb=(34, 72, 126), t=t, particles=True)
            j_pts = _add_carrier_fighter_jet(sc, (_lerp(0.15, 0.85, stop_f), -0.25, 0.0), pitch=0.0, afterburner=max(0.0, 1.0 - stop_f * 1.4), hook_down=1.0, yaw=-0.24, scale=0.92)
            _add_carrier_deck_and_wires(sc, y_deck=-0.92, wire_hook_pt=j_pts["tailhook"], yaw=-0.24)
            focus_depth = cam.depth_of(j_pts["center"])
            dof_strength = 0.78
            dof_range = 1.32
            u, v, _, _ = cam.project_point(j_pts["center"])
            labels_to_draw.append(("STOPPED DEAD IN 300 FEET!", 455, 520, EMERALD, (int(u), int(v))))
            gauge_spec = (205, 1215, 130, 1.0, "STOP TIME", "2.0 SEC!", True)

        # BEAT 9: COMPARISON BARS (H-10 & H-11: 0.0 empty track for 0% CABLE SNAP!)
        elif scene_key == "carrier_comparison_bars":
            cam = Camera3D(eye=(0.24 * math.sin(t * 0.7), 0.50, 8.20), target=(0.0, -1.15, 0.0), fov_deg=41.0, cy_offset=0.0)
            sc = Scene3D(cam)
            sc.add_floor_grid(y_level=-1.52, span=12.0, step=1.0, rgb=(34, 72, 126), t=t, particles=True)
            _add_carrier_fighter_jet(sc, (0.92, -0.15, -0.45), pitch=0.0, afterburner=0.0, hook_down=1.0, yaw=-0.34, scale=0.72)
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

        if scene_key == "carrier_comparison_bars" and beat_progress >= 0.20:
            reveal_p = clamp((beat_progress - 0.20) / 0.45)
            draw_comparison_bars(
                draw,
                x0=68,
                y0=1025,
                width=784,
                height=315,
                items=[
                    ("LAND RUNWAY NEEDED", "6,000 FT", 1.0, SEMANTIC_TOKENS["info"]),
                    ("CARRIER ARRESTING STOP", "300 FT", 0.08, SEMANTIC_TOKENS["safe"]),
                    ("HYDRAULIC SNAP RISK", "0% SNAP", 0.0, SEMANTIC_TOKENS["safe"]),
                ],
                progress=reveal_p,
                palette=p,
                font_path=self.font_black,
            )

        elif scene_key == "verdict_cta_card":
            draw_diegetic_follow_sign(draw, t, p, self.font_black, self.font_bold, x0=380, y0=415, width=470, height=465)
            draw_comment_prompt_card(draw, question="LAND A JET ON THAT DECK?", palette=p, font_black=self.font_black, font_bold=self.font_bold, y0=945, prompt="ANSWER IN THE COMMENTS", x0=365, x1=852)
