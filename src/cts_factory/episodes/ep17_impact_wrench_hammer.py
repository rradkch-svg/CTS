"""Episode 17 (B): How an Impact Wrench BREAKS Rusted Bolts — Cinema 4-Stop Rack Focus, Fluid BOLT v3, V-Groove Cam Rotary Hammer Cutaway & 1,200 FT-LB Gauge."""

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

WRENCH_RED = (218, 42, 52)
GRIP_DARK = (32, 38, 48)
ALUMINUM = (182, 198, 218)
CAST_IRON = (64, 74, 90)
CAST_IRON_DARK = (40, 48, 60)
STEEL_BRIGHT = (206, 222, 238)
STEEL_MID = (128, 146, 170)
RUST_BROWN = (158, 72, 34)
RUST_DARK = (106, 46, 22)
SPRING_GOLD = (242, 184, 46)
SOCKET_DARK = (46, 54, 68)
CYAN = (0, 212, 255)
EMERALD = (46, 229, 139)
DANGER = (255, 46, 76)
AMBER = (255, 176, 32)


def _lerp(a: float, b: float, t: float) -> float:
    return a + (b - a) * t


def _add_rusted_bolt_beam(
    sc: Scene3D,
    center: tuple[float, float, float],
    bolt_angle: float = 0.0,
    bolt_pullout: float = 0.0,
    rust_glow: float = 0.0,
    scale: float = 1.0,
    yaw: float = -0.35,
) -> tuple[float, float, float]:
    """Heavy dark steel I-beam flange with a chunky rusted hex lug bolt that breaks free and spins out."""
    c = np.array(center, dtype=np.float32)
    R = rot_matrix(0.0, yaw, 0.0)
    s = scale

    def _w(lx: float, ly: float, lz: float) -> tuple[float, float, float]:
        return tuple((c + R @ np.array([lx * s, ly * s, lz * s], dtype=np.float32)).tolist())

    sc.add_ground_shadow((center[0], center[1] - 1.38 * s, center[2]), 1.65 * s, 1.15 * s, opacity=0.58)
    # Heavy structural steel I-beam (web + top/bottom flanges)
    sc.add_box(_w(0.0, 0.0, -0.34), (0.34 * s, 2.35 * s, 0.96 * s), CAST_IRON, rot=(0.0, yaw, 0.0), metallic=0.66, texture="cast_iron")
    sc.add_box(_w(0.0, 1.18, -0.34), (1.35 * s, 0.22 * s, 1.10 * s), CAST_IRON_DARK, rot=(0.0, yaw, 0.0), metallic=0.62, texture="cast_iron")
    sc.add_box(_w(0.0, -1.18, -0.34), (1.35 * s, 0.22 * s, 1.10 * s), CAST_IRON_DARK, rot=(0.0, yaw, 0.0), metallic=0.62, texture="cast_iron")
    # Mounting plate + heavy washer
    sc.add_box(_w(0.0, 0.0, 0.20), (1.18 * s, 1.38 * s, 0.14 * s), STEEL_MID, rot=(0.0, yaw, 0.0), metallic=0.72, texture="cast_iron")
    sc.add_cylinder(_w(0.0, 0.0, 0.27), _w(0.0, 0.0, 0.34), 0.46 * s, 0.46 * s, RUST_DARK, segments=18, metallic=0.50)

    # Threaded bolt shank emerging as it unscrews + massive 6-sided rusted hex head!
    z_head = 0.34 + bolt_pullout
    if bolt_pullout > 0.02:
        sc.add_cylinder(_w(0.0, 0.0, 0.28), _w(0.0, 0.0, z_head), 0.22 * s, 0.22 * s, STEEL_MID, segments=14, metallic=0.80)
    bolt_col = (
        int(_lerp(RUST_BROWN[0], 255, rust_glow * 0.55)),
        int(_lerp(RUST_BROWN[1], 110, rust_glow * 0.55)),
        int(_lerp(RUST_BROWN[2], 42, rust_glow * 0.55)),
    )
    # Build chunky 6-sided rotated hex head using 6 face boxes around local Z
    head_c = _w(0.0, 0.0, z_head + 0.19)
    sc.add_cylinder(_w(0.0, 0.0, z_head), _w(0.0, 0.0, z_head + 0.38), 0.36 * s, 0.35 * s, bolt_col, segments=6, metallic=0.48, emissive=rust_glow * 0.35, texture="cast_iron")
    for k in range(6):
        ang = bolt_angle + k * (math.tau / 6.0)
        sc.add_box(
            _w(math.cos(ang) * 0.29, math.sin(ang) * 0.29, z_head + 0.19),
            (0.14 * s, 0.32 * s, 0.36 * s),
            bolt_col,
            rot=(0.0, yaw, ang),
            metallic=0.45,
            emissive=rust_glow * 0.30,
        )
    # Four corner structural rivets on plate
    for rx in (-0.42, 0.42):
        for ry in (-0.50, 0.50):
            sc.add_cylinder(_w(rx, ry, 0.26), _w(rx, ry, 0.33), 0.075 * s, 0.070 * s, STEEL_MID, segments=8, metallic=0.78)
    return head_c


def _add_cordless_impact_wrench(
    sc: Scene3D,
    center: tuple[float, float, float],
    yaw: float = 0.42,
    roll: float = 0.0,
    anvil_angle: float = 0.0,
    cutaway: bool = False,
    hammer_retract: float = 0.0,
    hammer_angle: float = 0.0,
    impact_glow: float = 0.0,
    scale: float = 1.0,
) -> dict[str, tuple[float, float, float]]:
    """True 3D cordless impact wrench: lithium battery, rubber grip, crimson motor body, cast-aluminum nose cone & 1/2-inch anvil."""
    c = np.array(center, dtype=np.float32)
    R = rot_matrix(0.0, yaw, roll)
    s = scale

    def _w(lx: float, ly: float, lz: float) -> tuple[float, float, float]:
        return tuple((c + R @ np.array([lx * s, ly * s, lz * s], dtype=np.float32)).tolist())

    # Crimson brushless motor barrel (local X: rear=-1.15 -> front=+0.35)
    sc.add_cylinder(_w(-1.12, 0.34, 0.0), _w(0.30, 0.34, 0.0), 0.42 * s, 0.44 * s, WRENCH_RED, segments=20, metallic=0.60, texture="painted_metal")
    sc.add_cylinder(_w(-1.22, 0.34, 0.0), _w(-1.10, 0.34, 0.0), 0.36 * s, 0.41 * s, GRIP_DARK, segments=18, metallic=0.35)
    # Dark cooling vent slats on motor side
    for vx in (-0.86, -0.66, -0.46):
        sc.add_box(_w(vx, 0.34, 0.42), (0.10 * s, 0.32 * s, 0.06 * s), GRIP_DARK, rot=(0.0, yaw, roll), metallic=0.25)

    # Ergonomic angled pistol grip + red trigger + chunky 20V lithium battery pack
    sc.add_box(_w(-0.34, -0.46, 0.0), (0.42 * s, 1.08 * s, 0.36 * s), GRIP_DARK, rot=(0.0, yaw, roll - 0.16), metallic=0.18, texture="matte")
    sc.add_box(_w(-0.34, -0.46, 0.16), (0.28 * s, 0.88 * s, 0.08 * s), WRENCH_RED, rot=(0.0, yaw, roll - 0.16), metallic=0.45)
    sc.add_box(_w(0.02, -0.10, 0.0), (0.22 * s, 0.24 * s, 0.16 * s), AMBER, rot=(0.0, yaw, roll), metallic=0.40, emissive=0.25)
    # Battery pack base with glowing cyan charge LEDs
    sc.add_box(_w(-0.28, -1.10, 0.0), (1.08 * s, 0.42 * s, 0.68 * s), GRIP_DARK, rot=(0.0, yaw, roll), metallic=0.34, texture="matte")
    sc.add_box(_w(-0.28, -0.94, 0.0), (1.02 * s, 0.10 * s, 0.70 * s), WRENCH_RED, rot=(0.0, yaw, roll), metallic=0.58)
    for bi in range(3):
        sc.add_box(_w(0.28, -1.10, -0.14 + bi * 0.14), (0.04 * s, 0.10 * s, 0.07 * s), CYAN, rot=(0.0, yaw, roll), emissive=0.85, bloom=True)

    # Cast-aluminum front hammer housing / nose cone (translucent cutaway when cutaway=True!)
    sc.add_cylinder(
        _w(0.30, 0.34, 0.0),
        _w(1.24, 0.34, 0.0),
        0.44 * s,
        0.30 * s,
        ALUMINUM,
        segments=20,
        metallic=0.82,
        alpha=0.24 if cutaway else 0.96,
    )
    sc.add_torus(_w(0.30, 0.34, 0.0), 0.45 * s, 0.045 * s, STEEL_BRIGHT, rot=(0.0, yaw + math.pi * 0.5, 0.0), major_segments=20, minor_segments=8, metallic=0.90)

    if cutaway:
        # Internal coil spring + sliding twin-lug steel rotary hammer + anvil ears visible right inside nose!
        hx = 0.74 - hammer_retract * 0.34
        sc.add_coil_spring(_w(0.26, 0.34, 0.0), _w(hx - 0.14, 0.34, 0.0), coil_radius=0.22 * s, wire_radius=0.048 * s, turns=4, rgb=SPRING_GOLD, metallic=0.90)
        sc.add_cylinder(_w(hx - 0.14, 0.34, 0.0), _w(hx + 0.16, 0.34, 0.0), 0.32 * s, 0.32 * s, CAST_IRON, segments=16, metallic=0.82)
        for sgn in (0.0, math.pi):
            ha = hammer_angle + sgn
            sc.add_box(_w(hx + 0.22, 0.34 + math.sin(ha) * 0.20, math.cos(ha) * 0.20), (0.18 * s, 0.14 * s, 0.14 * s), AMBER if impact_glow > 0.3 else STEEL_BRIGHT, rot=(ha, yaw, roll), metallic=0.88, emissive=impact_glow * 0.65)

    # Chromoly 1/2" square output anvil + deep impact socket spinning with anvil_angle!
    sc.add_cylinder(_w(1.24, 0.34, 0.0), _w(1.56, 0.34, 0.0), 0.14 * s, 0.14 * s, STEEL_BRIGHT, segments=12, metallic=0.92)
    sc.add_cylinder(_w(1.48, 0.34, 0.0), _w(2.02, 0.34, 0.0), 0.28 * s, 0.28 * s, SOCKET_DARK, segments=18, metallic=0.80)
    sc.add_torus(_w(1.62, 0.34, 0.0), 0.29 * s, 0.032 * s, AMBER, rot=(0.0, yaw + math.pi * 0.5, 0.0), major_segments=18, minor_segments=8, emissive=0.30)
    # Visible rotation tick stripe on socket
    sc.add_box(_w(1.78, 0.34 + math.sin(anvil_angle) * 0.27, math.cos(anvil_angle) * 0.27), (0.36 * s, 0.06 * s, 0.06 * s), CYAN, rot=(anvil_angle, yaw, roll), emissive=0.55)

    return {
        "anvil": _w(1.78, 0.34, 0.0),
        "nose": _w(0.78, 0.34, 0.0),
        "handle": _w(-0.34, -0.46, 0.0),
        "motor": _w(-0.45, 0.34, 0.0),
    }


def _add_internal_hammer_cutaway(
    sc: Scene3D,
    center: tuple[float, float, float],
    hammer_ang: float,
    anvil_ang: float,
    retract: float = 0.0,
    impact_glow: float = 0.0,
    show_v_balls: bool = True,
    scale: float = 1.0,
) -> dict[str, tuple[float, float, float]]:
    """Macro 3D cutaway of the rotary impact hammer mechanism: V-groove cam shaft, steel balls, gold spring, twin-lug hammer & twin-ear anvil."""
    cx, cy, cz = center
    s = scale

    # Outer cutaway translucent aluminum barrel shell (back half + open front!)
    sc.add_cylinder((cx - 1.65 * s, cy, cz), (cx + 1.50 * s, cy, cz), 0.96 * s, 0.92 * s, ALUMINUM, segments=22, metallic=0.78, alpha=0.18)

    # Rear V-Groove Cam Drive Spindle (left side)
    sc.add_cylinder((cx - 1.78 * s, cy, cz), (cx + 0.55 * s, cy, cz), 0.24 * s, 0.24 * s, STEEL_MID, segments=18, metallic=0.86)
    # Glowing cyan V-shaped cam track bands carved onto drive spindle
    for k in (-1.0, 1.0):
        sc.add_tube_3d(
            [
                (cx - 0.92 * s, cy + k * 0.25 * s, cz + 0.04 * s),
                (cx - 0.42 * s, cy, cz + 0.26 * s),
                (cx - 0.92 * s, cy - k * 0.25 * s, cz + 0.04 * s),
            ],
            radius=0.042 * s,
            rgb=CYAN,
            segments=8,
            emissive=0.68,
            bloom=True,
        )

    # Heavy gold compression coil spring pushing the rotary hammer RIGHT toward the anvil!
    hx = cx + (0.04 - retract * 0.62) * s
    sc.add_cylinder((cx - 1.62 * s, cy, cz), (cx - 1.48 * s, cy, cz), 0.72 * s, 0.72 * s, CAST_IRON_DARK, segments=20, metallic=0.76)
    sc.add_coil_spring((cx - 1.46 * s, cy, cz), (hx - 0.30 * s, cy, cz), coil_radius=0.52 * s, wire_radius=0.095 * s, turns=5, rgb=SPRING_GOLD, metallic=0.92)

    # Twin Chrome Cam Balls riding the V-groove ramp as hammer retracts!
    if show_v_balls:
        bx = cx - (0.48 + retract * 0.40) * s
        for sgn in (-1.0, 1.0):
            sc.add_sphere((bx, cy + sgn * (0.14 + retract * 0.14) * s, cz + 0.26 * s), 0.115 * s, STEEL_BRIGHT, metallic=0.96, emissive=0.25)

    # Massive Cast-Iron Twin-Lug Rotary Hammer Body
    sc.add_cylinder((hx - 0.28 * s, cy, cz), (hx + 0.26 * s, cy, cz), 0.74 * s, 0.74 * s, CAST_IRON, segments=20, metallic=0.82, texture="cast_iron")
    sc.add_torus((hx, cy, cz), 0.75 * s, 0.055 * s, STEEL_MID, rot=(0.0, math.pi * 0.5, 0.0), major_segments=20, minor_segments=8, metallic=0.88)
    lug_col = (
        int(_lerp(STEEL_BRIGHT[0], 255, impact_glow)),
        int(_lerp(STEEL_BRIGHT[1], 160, impact_glow)),
        int(_lerp(STEEL_BRIGHT[2], 42, impact_glow)),
    )
    for k in range(2):
        ang = hammer_ang + k * math.pi
        ly = cy + math.sin(ang) * 0.50 * s
        lz = cz + math.cos(ang) * 0.50 * s
        sc.add_box((hx + 0.44 * s, ly, lz), (0.38 * s, 0.28 * s, 0.28 * s), lug_col, rot=(ang, 0.0, 0.0), metallic=0.90, emissive=impact_glow * 0.65, bloom=(impact_glow > 0.45))

    # Front Twin-Ear Chromoly Output Anvil + 1/2" Square Drive Tip
    ax = cx + 0.92 * s
    sc.add_cylinder((ax - 0.14 * s, cy, cz), (ax + 0.36 * s, cy, cz), 0.44 * s, 0.38 * s, STEEL_BRIGHT, segments=18, metallic=0.92)
    sc.add_box((ax + 0.72 * s, cy, cz), (0.64 * s, 0.30 * s, 0.30 * s), STEEL_BRIGHT, rot=(anvil_ang, 0.0, 0.0), metallic=0.94)
    ear_col = (
        int(_lerp(ALUMINUM[0], 255, impact_glow)),
        int(_lerp(ALUMINUM[1], 124, impact_glow)),
        int(_lerp(ALUMINUM[2], 38, impact_glow)),
    )
    for k in range(2):
        ang = anvil_ang + k * math.pi + 0.42
        ey = cy + math.sin(ang) * 0.50 * s
        ez = cz + math.cos(ang) * 0.50 * s
        sc.add_box((ax - 0.26 * s, ey, ez), (0.36 * s, 0.28 * s, 0.28 * s), ear_col, rot=(ang, 0.0, 0.0), metallic=0.90, emissive=impact_glow * 0.60, bloom=(impact_glow > 0.45))

    return {
        "vcam": (cx - 0.66 * s, cy + 0.25 * s, cz + 0.26 * s),
        "spring": (cx - 0.92 * s, cy + 0.52 * s, cz),
        "hammer": (hx, cy + 0.74 * s, cz),
        "anvil": (ax, cy + 0.55 * s, cz),
        "strike": (ax - 0.28 * s, cy + 0.45 * s, cz + 0.32 * s),
    }


@register_scene("ep17_impact_wrench_hammer")
class ImpactWrenchHammerScene(EpisodeScene):
    """10-beat Cinema 3D Impact Wrench Rotary Hammer episode with 4-stop Rack Focus, fluid BOLT v3 & 1,200 FT-LB mobile torque gauge."""

    slug = "ep17_impact_wrench_hammer"
    episode_id = "ep17"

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
        self.bg_studio_bgr = cv2.cvtColor(np.array(build_stage_background(w, h, self.palette, spot_color=self.palette.cyan)), cv2.COLOR_RGB2BGR)
        self.bg_alert_bgr = cv2.cvtColor(np.array(build_stage_background(w, h, self.palette, spot_color=self.palette.amber)), cv2.COLOR_RGB2BGR)
        self.bg_safe_bgr = cv2.cvtColor(np.array(build_stage_background(w, h, self.palette, spot_color=self.palette.emerald)), cv2.COLOR_RGB2BGR)
        self.font_black = str(brand.visual_style.resolve_font_path("primary"))
        self.font_bold = str(brand.visual_style.resolve_font_path("secondary"))
        self.beat_map = {b.id: (b.camera_preset, b.scene_key) for b in script.beats}
        self.beat_index = {b.id: idx for idx, b in enumerate(script.beats)}

    def render_cover_hero(self, img: Image.Image, draw: ImageDraw.ImageDraw, is_cover: bool = True) -> None:
        assert self.palette is not None and self.bg_alert_bgr is not None
        cam = Camera3D(eye=(-0.25, 0.35, 7.60 if is_cover else 6.40), target=(0.05, -0.05, 0.0), fov_deg=41.0, cy_offset=20.0)
        sc = Scene3D(cam)
        sc.add_floor_grid(y_level=-1.75, span=10.0, step=1.0, rgb=(42, 74, 128), t=2.0, particles=True)
        _add_cordless_impact_wrench(sc, (-0.78, -0.15, 0.25), yaw=-0.12, cutaway=True, hammer_retract=0.25, hammer_angle=0.8, impact_glow=0.90, scale=0.84)
        _add_rusted_bolt_beam(sc, (1.28, 0.14, 0.05), bolt_angle=0.4, bolt_pullout=0.14, rust_glow=0.65, scale=0.86, yaw=-1.42)
        sc.add_spark_burst((0.88, 0.18, 0.36), (-0.40, 0.72, 0.85), t_local=0.14, count=24, spread=0.85, speed=2.8, seed=17)
        bgr = sc.render_to_bgr(self.bg_alert_bgr, focus_depth=cam.depth_of((0.25, 0.0, 0.15)), dof_strength=0.45, dof_range=1.9, vignette=0.22, depth_haze=0.12)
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
        _, scene_key = self.beat_map.get(beat_id, ("ISO_WIDE", "impact_wrench_bolt_hero"))
        b_idx = self.beat_index.get(beat_id, 0)
        overall_progress = (b_idx + beat_progress) / max(1.0, float(len(self.beat_index)))

        telemetry_cfg: dict[str, tuple[str, str, str, bool, str, str, int, str | None]] = {
            "impact_wrench_bolt_hero": ("LIVE", "TORQUE", "1,200 FT-LB", False, "attn", "attn", 0, None),
            "manual_wrist_kickback_compare": ("COMPARE", "WRIST", "SNAP RISK", False, "danger", "danger", 1, "DRILL VS IMPACT"),
            "impact_hammer_exploded_3plane": ("CUTAWAY", "HAMMER", "ROTARY", False, "info", "info", 2, "WHAT'S INSIDE?"),
            "hammer_anvil_coupled_spin": ("FREE SPIN", "LUGS", "LOCKED", False, "info", "info", 2, "NORMAL COUPLED SPIN"),
            "vgroove_cam_compresses_spring": ("JAMMED", "V-CAM", "RETRACTS", True, "attn", "attn", 3, "V-CAM PULLS HAMMER BACK"),
            "spring_launches_rotary_hammer": ("0.1X SLOW", "SPRING", "FIRES!", True, "attn", "attn", 3, "SPRING LAUNCHES HAMMER"),
            "hammer_anvil_impact_sparks": ("0.05X", "STRIKE", "1,200 FT-LB", True, "danger", "attn", 4, "3,000 HITS PER MINUTE"),
            "airborne_hammer_zero_kickback": ("0.1X SLOW", "HANDLE", "0 TWIST", True, "safe", "safe", 4, "AIRBORNE = ZERO KICKBACK"),
            "impact_torque_comparison_bars": ("VERDICT", "RECOIL", "0 FT-LB", False, "safe", "safe", 4, "1,200 FT-LB, SAFE WRIST"),
            "verdict_cta_card": ("VERDICT", "RECOIL", "0 FT-LB", False, "safe", "safe", 4, None),
        }
        spd_lbl, m_lbl, m_val, is_slow, hud_status, plaque_status, step_num, plaque_txt = telemetry_cfg.get(
            scene_key, ("LIVE", "TORQUE", "1,200 FT-LB", False, "info", "info", 0, None)
        )

        bg = self.bg_studio_bgr
        if scene_key in ("impact_wrench_bolt_hero", "hammer_anvil_impact_sparks"):
            bg = self.bg_alert_bgr
        elif scene_key in ("airborne_hammer_zero_kickback", "impact_torque_comparison_bars", "verdict_cta_card"):
            bg = self.bg_safe_bgr

        focus_depth: float | None = None
        dof_strength = 0.0
        dof_range = 1.25
        dof_bokeh_boost = 0.42
        vignette = 0.22
        depth_haze = 0.14

        cam = Camera3D(eye=(0.0, 0.35, 7.2), target=(0.0, -0.10, 0.0), fov_deg=41.0, cy_offset=42.0)
        sc = Scene3D(cam)
        labels_to_draw: list[tuple[str, int, int, tuple[int, int, int], tuple[int, int] | None]] = []
        gauge_spec: tuple[int, int, int, float, str, str, bool] | None = None

        # BEAT 1: HERO — Fluid BOLT + Rusted Bolt on I-Beam -> Dolly-Rack -> Impact Wrench Breaks It Free!
        if scene_key == "impact_wrench_bolt_hero":
            bp = beat_progress
            break_u = max(0.0, bp - 0.56)
            shk = (1.0 - clamp(break_u / 0.14, 0.0, 1.0)) * 0.068 if 0.0 < break_u < 0.14 else 0.0
            pull_f = smootherstep(0.32, 0.66, bp)
            cam = Camera3D(
                eye=(_lerp(-0.98, 0.46, pull_f) + math.sin(t * 72.0) * shk, _lerp(0.28, 0.44, pull_f) + math.cos(t * 84.0) * shk, _lerp(6.85, 5.70, pull_f)),
                target=(_lerp(-0.36, 0.55, pull_f), -0.18, _lerp(1.45, -1.25, pull_f)),
                fov_deg=41.0,
                cy_offset=42.0,
            )
            sc = Scene3D(cam)
            sc.add_floor_grid(y_level=-1.68, span=10.0, step=1.0, rgb=(34, 72, 126), t=t, particles=True)

            # Foreground-center-right: Chunky Rusted Hex Bolt on Steel I-Beam (z=+1.75)
            bolt_spin = ease_out_cubic(clamp((bp - 0.56) / 0.32, 0.0, 1.0)) * 4.5
            bolt_out = ease_out_cubic(clamp((bp - 0.56) / 0.32, 0.0, 1.0)) * 0.22
            bolt_pt = _add_rusted_bolt_beam(sc, (0.34, -0.34, 1.65), bolt_angle=bolt_spin, bolt_pullout=bolt_out, rust_glow=smootherstep(0.45, 0.62, bp), scale=0.72, yaw=-0.32)

            # Background-right: Cordless Impact Wrench spinning & glowing cutaway nose!
            wrench_c = (0.48, -0.10, -1.35)
            _add_cordless_impact_wrench(
                sc,
                wrench_c,
                yaw=-0.38,
                anvil_angle=t * 9.5,
                cutaway=True,
                hammer_retract=0.5 * (1.0 + math.sin(t * 16.0)),
                hammer_angle=t * 12.0,
                impact_glow=0.9 if bp > 0.52 else 0.25,
                scale=0.96,
            )
            if bp >= 0.55:
                sc.add_spark_burst((wrench_c[0] + 0.92, wrench_c[1] + 0.22, wrench_c[2] + 0.35), (0.55, 0.60, 0.72), t_local=(bp - 0.55) * 5.0, count=22, spread=0.82, speed=2.9, seed=17)

            # Fluid BOLT on left (x=-1.18, clean 1.5-unit separation from steel beam!)
            rec_b = clamp((bp - 0.52) / 0.20, 0.0, 1.0) if bp >= 0.52 else 0.0
            add_crash_test_dummy(
                sc,
                pos=(-1.18, -0.88, 1.78),
                scale=0.66,
                yaw=_lerp(0.64, 0.52, rec_b),
                pose="inspect_lean",
                pose_to="relief_wave",
                pose_blend=rec_b,
                emotion="curious" if bp < 0.55 else "relief",
                t=t,
                show_legs=True,
                look_yaw=_lerp(0.28, 0.44, pull_f),
                look_pitch=-0.08,
            )

            focus_depth = _lerp(cam.depth_of(bolt_pt), cam.depth_of((wrench_c[0] + 0.35, wrench_c[1] + 0.2, wrench_c[2])), pull_f)
            dof_strength = 0.96
            dof_range = 1.18

            if pull_f < 0.30 and bp > 0.12:
                u, v, _, _ = cam.project_point(bolt_pt)
                labels_to_draw.append(("FUSED RUSTED BOLT", int(u) + 80, int(v) - 185, AMBER, (int(u), int(v))))
            elif pull_f > 0.72:
                u, v, _, _ = cam.project_point((wrench_c[0] + 0.65, wrench_c[1] + 0.45, wrench_c[2] + 0.2))
                labels_to_draw.append(("1,200 FT-LB IMPACT!", int(u) - 130, int(v) - 190, EMERALD, (int(u), int(v))))

        # BEAT 2: NORMAL DRILL WRIST TWIST VS IMPACT WRENCH ZERO TWIST
        elif scene_key == "manual_wrist_kickback_compare":
            pull_f = smootherstep(0.35, 0.68, beat_progress)
            cam = Camera3D(
                eye=(_lerp(-1.18, 0.85, pull_f), 0.36, _lerp(6.85, 6.15, pull_f)),
                target=(_lerp(-0.92, 0.95, pull_f), -0.18, _lerp(0.85, -0.82, pull_f)),
                fov_deg=41.0,
                cy_offset=42.0,
            )
            sc = Scene3D(cam)
            sc.add_floor_grid(y_level=-1.68, span=10.0, step=1.0, rgb=(34, 72, 126), t=t, particles=True)

            # Front-Left: Long steel breaker bar / direct-drive drill kicking violently!
            kick = math.sin(t * 7.5) * 0.42
            l_pt = (-1.15, -0.25, 1.05)
            sc.add_cylinder((l_pt[0], l_pt[1], l_pt[2] - 0.12), (l_pt[0], l_pt[1], l_pt[2] + 0.25), 0.30, 0.30, RUST_BROWN, segments=6, metallic=0.52)
            sc.add_cylinder(l_pt, (l_pt[0] - 0.25 + math.sin(kick) * 1.15, l_pt[1] + math.cos(kick) * 1.15, l_pt[2] + 0.12), 0.085, 0.085, STEEL_BRIGHT, segments=12, metallic=0.88)
            sc.add_arrow_3d((l_pt[0] - 0.35, l_pt[1] + 0.95, l_pt[2] + 0.25), (l_pt[0] + 0.55, l_pt[1] + 1.18, l_pt[2] + 0.25), DANGER, shaft_r=0.055, head_r=0.14)

            # Back-Right: Cordless impact wrench running steadily with calm handle
            r_pt = (1.36, -0.18, -0.95)
            _add_cordless_impact_wrench(sc, r_pt, yaw=-0.42, anvil_angle=t * 9.0, cutaway=True, hammer_retract=0.45 * (1.0 + math.sin(t * 14.0)), hammer_angle=t * 11.0, scale=0.86)

            add_crash_test_dummy(
                sc,
                pos=(-0.34, -0.84, 0.42),
                scale=0.62,
                yaw=_lerp(-0.55, 0.55, pull_f),
                pose="startle_recoil",
                pose_to="point_right",
                pose_blend=pull_f,
                emotion="shock" if pull_f < 0.5 else "curious",
                t=t,
                show_legs=True,
                look_yaw=_lerp(-0.30, 0.30, pull_f),
            )

            focus_depth = _lerp(cam.depth_of(l_pt), cam.depth_of(r_pt), pull_f)
            dof_strength = 0.92
            dof_range = 1.24

            if pull_f < 0.42:
                u, v, _, _ = cam.project_point((l_pt[0], l_pt[1] + 0.95, l_pt[2]))
                labels_to_draw.append(("DIRECT DRIVE = WRIST SNAP", 365, 530, DANGER, (int(u), int(v))))
            elif pull_f > 0.58:
                u, v, _, _ = cam.project_point((r_pt[0], r_pt[1] + 0.45, r_pt[2]))
                labels_to_draw.append(("IMPACT = ZERO KICKBACK", 500, 530, EMERALD, (int(u), int(v))))

        # BEAT 3: 3-PLANE EXPLODED IMPACT MECHANISM (Camera-Follows-Focus Wrap-Around Orbit!)
        elif scene_key == "impact_hammer_exploded_3plane":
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

            # Rear Station: V-Groove Cam Drive Spindle + Chrome Cam Balls
            sc.add_ground_shadow((rear_pt[0], -1.94, rear_pt[2]), 0.92, 0.92, opacity=0.45)
            sc.add_cylinder(_ax(rear_z, 0, 0, -0.78), _ax(rear_z, 0, 0, 0.65), 0.34, 0.34, STEEL_MID, segments=20, metallic=0.86)
            sc.add_gear_3d(_ax(rear_z, 0, 0, -0.68), outer_r=0.72, thickness=0.26, teeth=14, angle=t * 2.0, rgb=CAST_IRON, rot=(0.0, ax_yaw, 0.0), metallic=0.80)
            sc.add_tube_3d([_ax(rear_z, -0.34, 0.0, -0.15), _ax(rear_z, 0.0, 0.36, 0.25), _ax(rear_z, 0.34, 0.0, -0.15)], radius=0.055, rgb=CYAN, segments=8, emissive=0.75, bloom=True)
            sc.add_sphere(_ax(rear_z, 0.0, 0.36, 0.25), 0.14, STEEL_BRIGHT, metallic=0.96, emissive=0.25)

            # Center Station: Gold Coil Spring + Massive Cast-Iron Twin-Lug Rotary Hammer
            sc.add_ground_shadow((mid_pt[0], -1.94, mid_pt[2]), 1.08, 1.08, opacity=0.54)
            sc.add_coil_spring(_ax(mid_z, 0, 0, -0.74), _ax(mid_z, 0, 0, -0.05), coil_radius=0.52, wire_radius=0.095, turns=4, rgb=SPRING_GOLD, metallic=0.92)
            sc.add_cylinder(_ax(mid_z, 0, 0, -0.02), _ax(mid_z, 0, 0, 0.48), 0.78, 0.78, CAST_IRON, segments=20, metallic=0.82, texture="cast_iron")
            for k in range(2):
                ang = t * 1.4 + k * math.pi
                sc.add_box(_ax(mid_z, math.cos(ang) * 0.52, math.sin(ang) * 0.52, 0.64), (0.30, 0.30, 0.34), AMBER, rot=(0.0, ax_yaw, ang), metallic=0.88)

            # Front Station: Twin-Ear Output Anvil + 1/2" Square Drive Tip
            sc.add_ground_shadow((front_pt[0], -1.94, front_pt[2]), 0.90, 0.90, opacity=0.45)
            sc.add_cylinder(_ax(front_z, 0, 0, -0.22), _ax(front_z, 0, 0, 0.22), 0.46, 0.42, STEEL_BRIGHT, segments=20, metallic=0.92)
            sc.add_box(_ax(front_z, 0, 0, 0.54), (0.32, 0.32, 0.58), STEEL_BRIGHT, rot=(0.0, ax_yaw, t * 1.2), metallic=0.94)
            for k in range(2):
                ang = t * 1.2 + k * math.pi + 0.5
                sc.add_box(_ax(front_z, math.cos(ang) * 0.52, math.sin(ang) * 0.52, -0.34), (0.30, 0.30, 0.32), STEEL_MID, rot=(0.0, ax_yaw, ang), metallic=0.90)

            focus_depth = _lerp(_lerp(cam.depth_of(front_pt), cam.depth_of(mid_pt), p1), cam.depth_of(rear_pt), p2)
            dof_strength = 0.96
            dof_range = 1.12
            vignette = 0.24

            if p1 < 0.30:
                u, v, _, _ = cam.project_point((front_pt[0] + 0.25, front_pt[1] + 0.55, front_pt[2]))
                labels_to_draw.append(("OUTPUT ANVIL", int(u) - 90, int(v) - 185, STEEL_BRIGHT, (int(u), int(v))))
            elif p1 > 0.70 and p2 < 0.30:
                u, v, _, _ = cam.project_point((mid_pt[0], mid_pt[1] + 0.65, mid_pt[2]))
                labels_to_draw.append(("ROTARY HAMMER + SPRING", int(u) - 100, int(v) - 205, AMBER, (int(u), int(v))))
            elif p2 > 0.70:
                u, v, _, _ = cam.project_point(_ax(rear_z, 0, 0.42, 0.15))
                labels_to_draw.append(("V-GROOVE CAM SHAFT", int(u) - 60, int(v) - 165, CYAN, (int(u), int(v))))

        # BEAT 4: FREE SPIN — Hammer Lugs Coupled Flush Against Anvil Ears
        elif scene_key == "hammer_anvil_coupled_spin":
            ang = t * 5.2
            cam = Camera3D(eye=(0.25 * math.sin(t * 0.8), 0.55, 6.25), target=(0.0, -0.05, 0.0), fov_deg=41.0, cy_offset=42.0)
            sc = Scene3D(cam)
            sc.add_floor_grid(y_level=-1.85, span=10.0, step=1.0, rgb=(34, 72, 126), t=t, particles=True)
            anchors = _add_internal_hammer_cutaway(sc, (0.0, 0.0, 0.0), hammer_ang=ang, anvil_ang=ang - 0.18, retract=0.0, scale=1.08)
            sc.add_arrow_3d((0.20, 1.02, 0.35), (1.05, 0.82, 0.35), CYAN, shaft_r=0.055, head_r=0.14)
            focus_depth = cam.depth_of(anchors["hammer"])
            dof_strength = 0.74
            dof_range = 1.40
            u, v, _, _ = cam.project_point(anchors["hammer"])
            labels_to_draw.append(("HAMMER + ANVIL SPIN TOGETHER", 455, 520, CYAN, (int(u), int(v))))

        # BEAT 5: BOLT JAMS — Steel Cam Balls Climb V-Groove, Pulling Hammer Back!
        elif scene_key == "vgroove_cam_compresses_spring":
            ret = smootherstep(0.14, 0.82, beat_progress)
            # Camera slides LEFT WITH retracting hammer!
            cam = Camera3D(eye=(_lerp(0.55, -0.65, ret), 0.52, _lerp(6.05, 5.45, ret)), target=(_lerp(0.25, -0.45, ret), 0.0, 0.0), fov_deg=41.0, cy_offset=42.0)
            sc = Scene3D(cam)
            sc.add_floor_grid(y_level=-1.85, span=10.0, step=1.0, rgb=(34, 72, 126), t=t, particles=True)
            anchors = _add_internal_hammer_cutaway(sc, (0.0, 0.0, 0.0), hammer_ang=ret * 1.45, anvil_ang=0.0, retract=ret, scale=1.10)
            sc.add_arrow_3d((0.40, 1.05, 0.35), (-0.75, 1.05, 0.35), AMBER, shaft_r=0.062, head_r=0.15)
            focus_depth = cam.depth_of(anchors["vcam"])
            dof_strength = 0.84
            dof_range = 1.28
            u, v, _, _ = cam.project_point(anchors["vcam"])
            labels_to_draw.append(("CAM BALLS PULL HAMMER BACK", 455, 520, AMBER, (int(u), int(v))))
            u2, v2, _, _ = cam.project_point(anchors["anvil"])
            labels_to_draw.append(("ANVIL JAMMED", 685, 1210, DANGER, (int(u2), int(v2))))

        # BEAT 6: SPRING LAUNCHES SPINNING ROTARY HAMMER FORWARD!
        elif scene_key == "spring_launches_rotary_hammer":
            launch = smootherstep(0.18, 0.86, beat_progress)
            # Camera glides RIGHT WITH the launching hammer!
            cam = Camera3D(eye=(_lerp(-0.65, 0.65, launch), 0.48, _lerp(5.55, 5.25, launch)), target=(_lerp(-0.42, 0.55, launch), 0.0, 0.0), fov_deg=41.0, cy_offset=42.0)
            sc = Scene3D(cam)
            sc.add_floor_grid(y_level=-1.85, span=10.0, step=1.0, rgb=(34, 72, 126), t=t, particles=True)
            anchors = _add_internal_hammer_cutaway(sc, (0.0, 0.0, 0.0), hammer_ang=1.45 + launch * 2.1, anvil_ang=0.0, retract=1.0 - launch, impact_glow=smootherstep(0.75, 0.95, launch), scale=1.10)
            sc.add_arrow_3d((-0.95, 1.05, 0.35), (0.45, 1.05, 0.35), SPRING_GOLD, shaft_r=0.065, head_r=0.16)
            focus_depth = cam.depth_of(anchors["hammer"])
            dof_strength = 0.84
            dof_range = 1.28
            u, v, _, _ = cam.project_point(anchors["spring"])
            labels_to_draw.append(("SPRING LAUNCHES HAMMER!", 455, 520, SPRING_GOLD, (int(u), int(v))))

        # BEAT 7: WHAM! MICRO-IMPACT SPIKE TO 1,200 FT-LB + BIG r=130 TORQUE GAUGE!
        elif scene_key == "hammer_anvil_impact_sparks":
            # Periodic repeating micro-impacts synced to beat_progress!
            cyc = (beat_progress * 2.6) % 1.0
            hit = cyc >= 0.42
            retract_c = clamp(cyc / 0.38, 0.0, 1.0) if cyc < 0.38 else clamp(1.0 - (cyc - 0.38) / 0.08, 0.0, 1.0)
            hit_age = max(0.0, cyc - 0.42)
            glow = clamp(1.0 - hit_age / 0.35, 0.0, 1.0) if hit else 0.0
            shk = glow * 0.075
            cam = Camera3D(eye=(0.45 + math.sin(t * 78.0) * shk, 0.48 + math.cos(t * 92.0) * shk, 5.75), target=(0.35, -0.58, 0.0), fov_deg=41.0, cy_offset=10.0)
            sc = Scene3D(cam)
            sc.add_floor_grid(y_level=-1.82, span=10.0, step=1.0, rgb=(42, 74, 128), t=t, particles=True)
            anchors = _add_internal_hammer_cutaway(sc, (0.0, 0.25, 0.0), hammer_ang=beat_progress * 8.0, anvil_ang=beat_progress * 1.8, retract=retract_c, impact_glow=glow, scale=1.08)
            if hit and hit_age < 0.40:
                sc.add_spark_burst(anchors["strike"], (0.35, 0.72, 0.85), t_local=hit_age * 1.8, count=24, spread=0.92, speed=3.2, seed=int(beat_progress * 3) * 19 + 7)
            focus_depth = cam.depth_of(anchors["strike"])
            dof_strength = 0.88
            dof_range = 1.20
            torque_ftlb = int(round(120.0 + 1080.0 * glow))
            m_val = f"{torque_ftlb:,} FT-LB"
            u, v, _, _ = cam.project_point(anchors["strike"])
            labels_to_draw.append(("WHAM! 1,200 FT-LB SPIKE", 465, 520, AMBER, (int(u), int(v))))
            gauge_spec = (205, 1215, 130, torque_ftlb / 1200.0, "PEAK TORQUE", f"{torque_ftlb:,}", False)

        # BEAT 8: CLIMAX — Airborne Hammer -> Dolly-Rack RIGHT -> Calm Grip Handle & Zero Wrist Kickback!
        elif scene_key == "airborne_hammer_zero_kickback":
            bp = beat_progress
            pull_f = smootherstep(0.26, 0.62, bp)
            # Camera moves WITH focus from Left-front cutaway nose -> Right-rear calm handle & BOLT!
            cam = Camera3D(
                eye=(_lerp(-1.25, 0.55, pull_f), 0.36, _lerp(6.15, 5.55, pull_f)),
                target=(_lerp(-0.48, 0.42, pull_f), -0.52, _lerp(0.65, -0.55, pull_f)),
                fov_deg=41.0,
                cy_offset=10.0,
            )
            sc = Scene3D(cam)
            sc.add_floor_grid(y_level=-1.75, span=10.0, step=1.0, rgb=(34, 72, 126), t=t, particles=True)

            # Diagonal impact wrench: nose on front-left, calm handle on center-right!
            pts = _add_cordless_impact_wrench(
                sc,
                (-0.24, 0.14, 0.18),
                yaw=2.55,  # points front-left so nose is near-left & handle is center-right!
                anvil_angle=t * 9.0,
                cutaway=True,
                hammer_retract=0.5 * (1.0 + math.sin(t * 14.0)),
                hammer_angle=t * 12.0,
                impact_glow=0.85,
                scale=0.98,
            )
            sc.add_spark_burst(pts["nose"], (-0.45, 0.65, 0.72), t_local=(t % 0.45), count=16, spread=0.80, speed=2.6, seed=53)
            add_crash_test_dummy(sc, pos=(1.22, -0.62, 0.48), scale=0.64, yaw=-0.56, pose="relief_wave", emotion="relief", t=t, show_legs=True)

            focus_depth = _lerp(cam.depth_of(pts["nose"]), cam.depth_of(pts["handle"]), pull_f)
            dof_strength = 0.94
            dof_range = 1.18
            gauge_spec = (205, 1215, 130, 0.04, "WRIST TWIST", "0 FT-LB", True)

            if pull_f < 0.36:
                u, v, _, _ = cam.project_point(pts["nose"])
                labels_to_draw.append(("AIRBORNE HAMMER STRIKE", 385, 520, AMBER, (int(u), int(v))))
            elif pull_f > 0.64:
                u, v, _, _ = cam.project_point(pts["handle"])
                labels_to_draw.append(("CALM HANDLE: ZERO TWIST", 495, 520, EMERALD, (int(u), int(v))))

        # BEAT 9: COMPARISON BARS (H-10 & H-11: 0.0 empty track for 0 FT-LB wrist twist!)
        elif scene_key == "impact_torque_comparison_bars":
            cam = Camera3D(eye=(0.35 * math.sin(t * 0.7), 0.35, 8.6), target=(0.0, -1.25, 0.0), fov_deg=41.0, cy_offset=0.0)
            sc = Scene3D(cam)
            sc.add_floor_grid(y_level=-1.68, span=10.0, step=1.0, rgb=(34, 72, 126), t=t, particles=True)
            _add_cordless_impact_wrench(sc, (0.55, -0.10, -0.35), yaw=-0.35, anvil_angle=t * 7.5, cutaway=True, hammer_angle=t * 9.0, scale=0.88)
            add_crash_test_dummy(sc, pos=(-1.42, -0.88, 0.50), scale=0.72, yaw=0.45, pose="relief_wave", emotion="relief", t=t, show_legs=True)
            focus_depth = cam.depth_of((0.35, -0.15, -0.25))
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

        if scene_key == "impact_torque_comparison_bars" and beat_progress >= 0.20:
            reveal_p = clamp((beat_progress - 0.20) / 0.45)
            draw_comparison_bars(
                draw,
                x0=68,
                y0=1025,
                width=784,
                height=315,
                items=[
                    ("IMPACT PEAK TORQUE", "1,200 FT-LB", 1.0, SEMANTIC_TOKENS["safe"]),
                    ("REGULAR DRILL MAX", "120 FT-LB", 0.10, SEMANTIC_TOKENS["info"]),
                    ("CONTINUOUS WRIST TWIST", "0 FT-LB", 0.0, SEMANTIC_TOKENS["safe"]),
                ],
                progress=reveal_p,
                palette=p,
                font_path=self.font_black,
            )

        elif scene_key == "verdict_cta_card":
            draw_diegetic_follow_sign(draw, t, p, self.font_black, self.font_bold, x0=380, y0=415, width=470, height=465)
            draw_comment_prompt_card(draw, question="USE ONLY A MANUAL WRENCH?", palette=p, font_black=self.font_black, font_bold=self.font_bold, y0=945, prompt="ANSWER IN THE COMMENTS", x0=365, x1=852)
