"""Episode 22 (A): How a Table Saw STOPS Before Cutting Skin — Engine v4.2.1 + BOLT v5.2 Sculpted 3D Torso, Interactive 2-Bone Hand IK, 5ms Capacitive Brake Cutaway & Spring-Load Gauge."""

from __future__ import annotations

import math

import cv2
import numpy as np
from PIL import Image, ImageDraw

from cts_factory.config import AudioTimeline, BrandConfig, EpisodeScript
from cts_factory.engine.dummy import add_crash_test_dummy
from cts_factory.engine.materials import Palette, build_stage_background
from cts_factory.engine.motion import (
    anticipate_overshoot,
    impact_impulse,
    impact_kick_3d,
    spring_step,
)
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

CAST_IRON = (68, 82, 102)
CAST_IRON_DARK = (38, 48, 64)
CABINET_SLATE = (52, 66, 86)
CABINET_ACCENT = (224, 58, 66)
STEEL_BRIGHT = (212, 226, 240)
STEEL_MID = (138, 154, 176)
CARBIDE_TIP = (242, 206, 120)
ALUMINUM_PAWL = (188, 204, 220)
SPRING_GOLD = (246, 188, 44)
FUSE_COPPER = (238, 128, 62)
PROBE_ORANGE = (242, 134, 54)
PROBE_CAP = (218, 92, 42)
OAK_WOOD = (188, 136, 78)
PUSH_YELLOW = (248, 202, 48)
CYAN = (0, 212, 255)
EMERALD = (46, 229, 139)
DANGER = (255, 46, 76)
AMBER = (255, 176, 32)


def _lerp(a: float, b: float, f: float) -> float:
    return a + (b - a) * f


def _add_saw_blade(
    sc: Scene3D,
    center: tuple[float, float, float],
    radius: float,
    angle: float,
    yaw: float = 0.0,
    spin_intensity: float = 0.0,
    glow_3v: float = 0.0,
    bite_glow: float = 0.0,
    teeth: int = 24,
    extra_depth_bias: float = 0.0,
) -> None:
    """High-detail 3D circular carbide saw blade with turned-steel sheen, arbor nut, expansion slots & additive motion arcs."""
    c = np.array(center, dtype=np.float32)
    R = rot_matrix(0.0, yaw, 0.0)
    eb = float(extra_depth_bias)

    def _w(lx: float, ly: float, lz: float) -> tuple[float, float, float]:
        return tuple((c + R @ np.array([lx, ly, lz], dtype=np.float32)).tolist())

    blade_col = (
        int(_lerp(STEEL_BRIGHT[0], 110, glow_3v * 0.45)),
        int(_lerp(STEEL_BRIGHT[1], 235, glow_3v * 0.45)),
        int(_lerp(STEEL_BRIGHT[2], 255, glow_3v * 0.45)),
    )
    sc.add_cylinder(
        _w(0.0, 0.0, -0.024),
        _w(0.0, 0.0, 0.024),
        radius * 0.91,
        radius * 0.91,
        blade_col,
        segments=26,
        metallic=0.88,
        emissive=glow_3v * 0.45,
        caps=False,
        rim_rgb=CYAN if glow_3v > 0.2 else (130, 224, 255),
        bloom=(glow_3v > 0.35),
        depth_bias=0.14 + eb,
    )
    sc.add_disc_textured(
        _w(0.0, 0.0, 0.025),
        radius * 0.908,
        rot=(0.0, yaw, 0.0),
        rgb=blade_col,
        metallic=0.90,
        emissive=glow_3v * 0.38,
        rim_rgb=CYAN if glow_3v > 0.2 else (130, 224, 255),
        texture="turned_steel",
        segments=26,
        depth_bias=0.12 + eb,
    )
    sc.add_cylinder(_w(0.0, 0.0, 0.022), _w(0.0, 0.0, 0.070), radius * 0.24, radius * 0.24, CAST_IRON, segments=16, metallic=0.82, depth_bias=-0.01 + eb)
    sc.add_cylinder(_w(0.0, 0.0, 0.068), _w(0.0, 0.0, 0.086), radius * 0.16, radius * 0.16, STEEL_MID, segments=14, metallic=0.86, depth_bias=-0.02 + eb)
    sc.add_cylinder(_w(0.0, 0.0, 0.084), _w(0.0, 0.0, 0.106), radius * 0.105, radius * 0.105, STEEL_BRIGHT, segments=6, metallic=0.92, depth_bias=-0.03 + eb)

    for i in range(4):
        a = angle + i * (math.pi * 0.5)
        r0, r1 = radius * 0.36, radius * 0.68
        p0 = _w(math.cos(a) * r0, math.sin(a) * r0, 0.032)
        p1 = _w(math.cos(a) * r1, math.sin(a) * r1, 0.032)
        sc.add_line_3d(p0, p1, (22, 32, 46), width=4, depth_bias=0.0 + eb)
        sc.add_sphere(_w(math.cos(a) * r0, math.sin(a) * r0, 0.032), radius * 0.042, (20, 28, 40), metallic=0.4, depth_bias=0.0 + eb)

    tooth_col = (
        int(_lerp(CARBIDE_TIP[0], 255, bite_glow * 0.7)),
        int(_lerp(CARBIDE_TIP[1], 110, bite_glow * 0.7)),
        int(_lerp(CARBIDE_TIP[2], 62, bite_glow * 0.7)),
    )
    for i in range(teeth):
        a = angle + i * (2.0 * math.pi / teeth)
        r_mid = radius * 0.955
        sc.add_box(
            _w(math.cos(a) * r_mid, math.sin(a) * r_mid, 0.0),
            (radius * 0.10, radius * 0.052, 0.056),
            tooth_col,
            rot=(0.0, yaw, a + 0.38),
            metallic=0.86,
            emissive=glow_3v * 0.35 + bite_glow * 0.45,
            depth_bias=eb,
        )

    if spin_intensity > 0.08:
        op = clamp(spin_intensity, 0.0, 1.0)
        for k in range(3):
            base_a = angle * 1.15 + k * (2.0 * math.pi / 3.0)
            arc_len = 0.75 + 0.55 * op
            sc.add_motion_arc_3d(
                _w(0.0, 0.0, 0.038),
                radius * (1.03 + k * 0.025),
                base_a - arc_len,
                base_a,
                rot=(0.0, yaw, 0.0),
                rgb=(150, 232, 255) if glow_3v < 0.3 else CYAN,
                width=5,
                opacity=0.68 * op,
                segments=10,
                bloom=True,
                depth_bias=-0.02 + eb,
            )


def _add_table_saw_assembly(
    sc: Scene3D,
    origin: tuple[float, float, float],
    *,
    blade_angle: float,
    blade_drop: float = 0.0,
    spin_intensity: float = 1.0,
    glow_3v: float = 0.0,
    table_lift: float = 0.0,
    show_cabinet_shell: bool = True,
    show_table_top: bool = True,
    pawl_engage: float = 0.0,
    fuse_intact: bool = True,
    fuse_heat: float = 0.0,
    probe_x: float = -0.72,
    show_probe: bool = True,
    show_wood: bool = False,
    wood_x: float = -0.55,
    yaw: float = -0.34,
    scale: float = 1.0,
) -> dict[str, tuple[float, float, float]]:
    """Build industrial cabinet table saw + internal 5ms brake cartridge and return world-space anchor points."""
    c = np.array(origin, dtype=np.float32)
    R = rot_matrix(0.0, yaw, 0.0)
    s = scale

    def _w(lx: float, ly: float, lz: float) -> tuple[float, float, float]:
        return tuple((c + R @ np.array([lx * s, ly * s, lz * s], dtype=np.float32)).tolist())

    if show_cabinet_shell:
        sc.add_ground_shadow((origin[0], origin[1] - 1.32 * s, origin[2]), 1.65 * s, 1.30 * s, opacity=0.58)

    cab_alpha = max(0.18, 1.0 - table_lift * 0.85) if show_cabinet_shell else 0.0
    if show_cabinet_shell:
        sc.add_box(_w(0.08, -0.72, -0.58), (2.12 * s, 1.16 * s, 0.10 * s), CABINET_SLATE, rot=(0.0, yaw, 0.0), metallic=0.55)
        sc.add_box(_w(1.08, -0.72, 0.0), (0.10 * s, 1.16 * s, 1.22 * s), CABINET_SLATE, rot=(0.0, yaw, 0.0), metallic=0.55)
        sc.add_box(_w(0.08, -1.34, 0.0), (2.18 * s, 0.14 * s, 1.28 * s), CAST_IRON_DARK, rot=(0.0, yaw, 0.0), metallic=0.60, texture="cast_iron")
        if cab_alpha > 0.45:
            sc.add_box(_w(0.08, -0.74, 0.56), (2.10 * s, 1.22 * s, 0.09 * s), CABINET_SLATE, rot=(0.0, yaw, 0.0), metallic=0.52, alpha=cab_alpha)
            sc.add_box(_w(-0.56, -0.54, 0.625), (0.34 * s, 0.38 * s, 0.06 * s), CAST_IRON_DARK, rot=(0.0, yaw, 0.0), metallic=0.50, alpha=cab_alpha)
            sc.add_box(_w(-0.56, -0.54, 0.665), (0.24 * s, 0.28 * s, 0.06 * s), CABINET_ACCENT, rot=(0.0, yaw, 0.0), metallic=0.35, alpha=cab_alpha)
            sc.add_torus(_w(0.10, -0.68, 0.67), 0.20 * s, 0.032 * s, STEEL_BRIGHT, rot=(0.0, yaw, 0.0), major_segments=16, minor_segments=6, metallic=0.88, alpha=cab_alpha)
            sc.add_cylinder(_w(0.10, -0.68, 0.58), _w(0.10, -0.68, 0.72), 0.055 * s, 0.055 * s, CAST_IRON, segments=10, metallic=0.75)

    drop_ang = blade_drop * 0.62
    pivot_l = (0.72, -0.44, -0.14)
    arm_len = 0.74
    arbor_lx = pivot_l[0] - math.cos(drop_ang) * arm_len
    arbor_ly = pivot_l[1] + 0.31 - math.sin(drop_ang) * arm_len - blade_drop * 0.16
    arbor_world = _w(arbor_lx, arbor_ly, 0.0)

    sc.add_cylinder(_w(*pivot_l), _w(arbor_lx, arbor_ly, -0.14), 0.075 * s, 0.075 * s, STEEL_MID, segments=10, metallic=0.78, depth_bias=0.42)
    sc.add_sphere(_w(*pivot_l), 0.11 * s, STEEL_BRIGHT, metallic=0.88, depth_bias=0.42)

    blade_r = 0.67 * s
    closed_cab_drop = (0.38 * clamp(blade_drop, 0.0, 1.0)) if (show_cabinet_shell and cab_alpha > 0.75) else 0.0
    _add_saw_blade(
        sc,
        arbor_world,
        radius=blade_r,
        angle=blade_angle,
        yaw=yaw,
        spin_intensity=spin_intensity,
        glow_3v=glow_3v,
        bite_glow=clamp(pawl_engage * 1.2, 0.0, 1.0) if blade_drop < 0.7 else 0.0,
        extra_depth_bias=closed_cab_drop,
    )

    pawl_rest = (0.72, -0.50, 0.0)
    pawl_hit = (arbor_lx + 0.57, arbor_ly - 0.18, 0.0)
    pawl_lx = _lerp(pawl_rest[0], pawl_hit[0], pawl_engage)
    pawl_ly = _lerp(pawl_rest[1], pawl_hit[1], pawl_engage)
    pawl_world = _w(pawl_lx, pawl_ly, 0.0)
    spring_anchor = _w(0.96, -0.94, 0.0)
    fuse_p0 = _w(0.64, -0.94, 0.14)
    fuse_p1 = _w(0.78, -0.68, 0.14)

    if table_lift > 0.02 or not show_cabinet_shell:
        pawl_col = (
            int(_lerp(ALUMINUM_PAWL[0], 255, pawl_engage * 0.25)),
            int(_lerp(ALUMINUM_PAWL[1], 196, pawl_engage * 0.25)),
            int(_lerp(ALUMINUM_PAWL[2], 90, pawl_engage * 0.25)),
        )
        sc.add_box(pawl_world, (0.34 * s, 0.23 * s, 0.16 * s), pawl_col, rot=(0.0, yaw, -0.35 + pawl_engage * 0.42), metallic=0.82)
        sc.add_coil_spring(
            spring_anchor,
            _w(pawl_lx + 0.06, pawl_ly - 0.10, 0.0),
            coil_radius=0.115 * s,
            wire_radius=0.030 * s,
            turns=6,
            rgb=SPRING_GOLD,
            steps_per_turn=12,
            metallic=0.88,
        )
        if fuse_intact:
            fcol = (
                int(_lerp(FUSE_COPPER[0], 255, fuse_heat)),
                int(_lerp(FUSE_COPPER[1], 245, fuse_heat)),
                int(_lerp(FUSE_COPPER[2], 255, fuse_heat)),
            )
            sc.add_cylinder(fuse_p0, fuse_p1, 0.026 * s, 0.026 * s, fcol, segments=8, metallic=0.85, emissive=0.35 + 0.65 * fuse_heat, bloom=(fuse_heat > 0.25))
            sc.add_sphere(fuse_p0, 0.048 * s, CYAN, emissive=0.55, bloom=True)
            sc.add_sphere(fuse_p1, 0.048 * s, CYAN, emissive=0.55, bloom=True)

        sc.add_box(_w(-0.54, -0.78, 0.10), (0.44 * s, 0.26 * s, 0.18 * s), (22, 42, 68), rot=(0.0, yaw, 0.0), metallic=0.45, rim_rgb=CYAN)
        sc.add_sphere(_w(-0.36, -0.72, 0.20), 0.048 * s, CYAN, emissive=0.85, bloom=True)
        sc.add_tube_3d([_w(-0.32, -0.82, 0.14), _w(0.12, -1.04, 0.14), fuse_p0], radius=0.022 * s, rgb=(34, 152, 198), segments=8, metallic=0.45)

    ty = -0.10 + table_lift * 1.15
    tx_shift = table_lift * 0.28
    lid_lift_handle = _w(-1.20 + tx_shift, ty + 0.02, 0.24)
    table_left_corner = _w(-1.14 + tx_shift, ty + 0.07, 0.68)
    if show_table_top:
        sc.add_box(_w(0.08 + tx_shift, ty, 0.0), (2.42 * s, 0.13 * s, 1.56 * s), CAST_IRON, rot=(0.0, yaw, 0.0), metallic=0.64, texture="cast_iron")
        sc.add_box(_w(-0.46 + tx_shift, ty + 0.068, 0.0), (0.055 * s, 0.012 * s, 1.48 * s), (18, 24, 34), rot=(0.0, yaw, 0.0), metallic=0.25)
        sc.add_box(_w(0.46 + tx_shift, ty + 0.068, 0.0), (0.055 * s, 0.012 * s, 1.48 * s), (18, 24, 34), rot=(0.0, yaw, 0.0), metallic=0.25)
        sc.add_box(_w(0.08 + tx_shift, ty - 0.02, 0.82), (2.48 * s, 0.09 * s, 0.09 * s), STEEL_BRIGHT, rot=(0.0, yaw, 0.0), metallic=0.88)
        sc.add_box(_w(0.02 + tx_shift, ty + 0.068, 0.0), (0.34 * s, 0.022 * s, 1.08 * s), CABINET_ACCENT, rot=(0.0, yaw, 0.0), metallic=0.42)
        sc.add_box(_w(0.02 + tx_shift, ty + 0.080, 0.0), (0.055 * s, 0.012 * s, 0.92 * s), (12, 16, 24), rot=(0.0, yaw, 0.0), metallic=0.10)
        sc.add_box(_w(0.86 + tx_shift, ty + 0.16, 0.0), (0.14 * s, 0.20 * s, 1.48 * s), STEEL_MID, rot=(0.0, yaw, 0.0), metallic=0.78)
        sc.add_box(_w(0.86 + tx_shift, ty + 0.16, 0.78), (0.24 * s, 0.24 * s, 0.14 * s), PUSH_YELLOW, rot=(0.0, yaw, 0.0), metallic=0.35)
        sc.add_cylinder(_w(-1.12 + tx_shift, ty + 0.02, 0.10), _w(-1.22 + tx_shift, ty + 0.02, 0.10), 0.026 * s, 0.026 * s, STEEL_BRIGHT, segments=8, metallic=0.88)
        sc.add_cylinder(_w(-1.12 + tx_shift, ty + 0.02, 0.38), _w(-1.22 + tx_shift, ty + 0.02, 0.38), 0.026 * s, 0.026 * s, STEEL_BRIGHT, segments=8, metallic=0.88)
        sc.add_capsule(_w(-1.22 + tx_shift, ty + 0.02, 0.08), _w(-1.22 + tx_shift, ty + 0.02, 0.40), 0.036 * s, 0.036 * s, CABINET_ACCENT, metallic=0.42, segments=10)

    if show_wood:
        sc.add_box(_w(wood_x, ty + 0.18, 0.0), (0.86 * s, 0.20 * s, 0.56 * s), OAK_WOOD, rot=(0.0, yaw, 0.0), metallic=0.14, texture="matte")

    push_handle = _w(probe_x - 0.14, ty + 0.31, 0.0)
    probe_tip_world = _w(probe_x + 0.32, ty + 0.23, 0.0)
    if show_probe:
        sc.add_box(_w(probe_x - 0.12, ty + 0.14, 0.0), (0.28 * s, 0.14 * s, 0.28 * s), PUSH_YELLOW, rot=(0.0, yaw, 0.0), metallic=0.35)
        sc.add_box(_w(probe_x - 0.14, ty + 0.265, 0.0), (0.18 * s, 0.15 * s, 0.095 * s), CAST_IRON_DARK, rot=(0.0, yaw, 0.0), metallic=0.36)
        sc.add_capsule(_w(probe_x - 0.19, ty + 0.325, 0.0), _w(probe_x - 0.09, ty + 0.325, 0.0), 0.044 * s, 0.044 * s, CABINET_ACCENT, metallic=0.38, segments=10)
        sc.add_capsule(_w(probe_x - 0.01, ty + 0.23, 0.0), _w(probe_x + 0.30, ty + 0.23, 0.0), 0.092 * s, 0.092 * s, PROBE_ORANGE, metallic=0.25, segments=12)
        sc.add_sphere(probe_tip_world, 0.092 * s, PROBE_CAP, metallic=0.22)

    return {
        "blade_center": arbor_world,
        "blade_top": _w(arbor_lx - 0.10, arbor_ly + 0.68, 0.0),
        "pawl": pawl_world,
        "spring": _w(0.86, -0.74, 0.0),
        "fuse": _w(0.71, -0.81, 0.14),
        "sensor": _w(-0.50, -0.76, 0.16),
        "probe_tip": probe_tip_world,
        "push_handle": push_handle,
        "table_left_corner": table_left_corner,
        "lid_lift_handle": lid_lift_handle,
        "throat": _w(0.02, ty + 0.08, 0.0),
        "pivot": _w(*pivot_l),
    }


def _add_held_probe_in_hand(sc: Scene3D, hand_w: tuple[float, float, float], scale: float = 0.84) -> tuple[float, float, float]:
    """Attach the intact orange test probe directly into BOLT's raised right hand (prop parenting!)."""
    p0 = (hand_w[0] - 0.03 * scale, hand_w[1] - 0.10 * scale, hand_w[2] + 0.06 * scale)
    p1 = (hand_w[0] + 0.12 * scale, hand_w[1] + 0.36 * scale, hand_w[2] + 0.06 * scale)
    sc.add_capsule(p0, p1, 0.095 * scale, 0.095 * scale, PROBE_ORANGE, metallic=0.25, segments=12)
    sc.add_sphere(p1, 0.096 * scale, PROBE_CAP, metallic=0.22)
    sc.add_sphere(p1, 0.044 * scale, EMERALD, emissive=0.72, bloom=True)
    return p1


@register_scene("ep22_table_saw_5ms_brake")
class TableSaw5msBrakeScene(EpisodeScene):
    """10-beat Engine v4.2.1 + BOLT v5.2 SawStop 5ms Table Saw Brake episode with interactive 2-bone IK & Cinema Rack Focus."""

    slug = "ep22_table_saw_5ms_brake"
    episode_id = "ep22"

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
        cam = Camera3D(eye=(-0.22, 0.62, 6.85 if is_cover else 5.95), target=(0.15, -0.18, 0.0), fov_deg=41.0, cy_offset=20.0)
        sc = Scene3D(cam)
        sc.add_floor_grid(y_level=-1.68, span=10.0, step=1.0, rgb=(42, 74, 128), t=1.6, particles=True)
        pts = _add_table_saw_assembly(
            sc,
            (0.45, -0.05, 0.0),
            blade_angle=1.1,
            blade_drop=0.0,
            spin_intensity=1.0,
            glow_3v=0.85,
            table_lift=0.0,
            show_cabinet_shell=True,
            show_table_top=True,
            probe_x=-0.56,
            show_probe=True,
            yaw=-0.34,
            scale=0.92,
        )
        sc.add_spark_burst(pts["probe_tip"], (-0.4, 0.85, 0.5), t_local=0.12, count=18, spread=0.72, speed=2.2, seed=22)
        add_crash_test_dummy(
            sc,
            pos=(-1.32, -0.42, 0.55),
            scale=0.74,
            yaw=0.50,
            pose="push_operate",
            emotion="curious",
            t=0.8,
            show_legs=True,
            look_yaw=0.22,
            r_hand_target=pts["push_handle"],
            l_hand_target=pts["table_left_corner"],
            hand_ik_weight=1.0,
        )
        bgr = sc.render_to_bgr(self.bg_alert_bgr, focus_depth=cam.depth_of(pts["blade_top"]), dof_strength=0.35, dof_range=1.9, vignette=0.22, depth_haze=0.12)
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
        _, scene_key = self.beat_map.get(beat_id, ("ISO_WIDE", "saw_5ms_hero_stop"))
        b_idx = self.beat_index.get(beat_id, 0)
        overall_progress = (b_idx + beat_progress) / max(1.0, float(len(self.beat_index)))

        telemetry_cfg: dict[str, tuple[str, str, str, bool, str, str, int, str | None]] = {
            "saw_5ms_hero_stop": ("4,000 RPM", "STOP", "5.0 MS", False, "attn", "attn", 0, None),
            "bolt_heaves_tabletop_open": ("CUTAWAY", "SENSOR", "3V SIGNAL", False, "info", "info", 1, "NO CAMERAS OR LASERS!"),
            "sawstop_parts_exploded_3plane": ("CUTAWAY", "BRAKE", "3 PARTS", False, "info", "info", 2, "WHAT'S INSIDE?"),
            "wood_dry_vs_skin_signal": ("3.00 VOLT", "CHARGE", "SKIN DRAIN", False, "attn", "attn", 2, "DRY WOOD VS HUMAN SKIN"),
            "fuse_wire_burn_macro": ("0.05X", "FUSE", "0.2 MS BURN", True, "danger", "danger", 3, "FUSE WIRE VAPORIZES!"),
            "spring_fires_aluminum_pawl": ("0.05X", "SPRING", "198 LB", True, "danger", "danger", 3, "198-LB SPRING FIRES PAWL"),
            "teeth_bite_aluminum_macro": ("0.05X", "IMPACT", "3.0 MS", True, "attn", "attn", 4, "CARBIDE BITES ALUMINUM"),
            "momentum_drops_blade_climax": ("0.05X", "DROP", "5.0 MS SAFE", True, "safe", "safe", 4, "MOMENTUM YANKS BLADE DOWN!"),
            "sawstop_comparison_bars": ("VERDICT", "CUT", "0 MM SKIN", False, "safe", "safe", 4, "60X FASTER THAN A BLINK"),
            "verdict_cta_card": ("VERDICT", "CUT", "0 MM SKIN", False, "safe", "safe", 4, None),
        }
        spd_lbl, m_lbl, m_val, is_slow, hud_status, plaque_status, step_num, plaque_txt = telemetry_cfg.get(
            scene_key, ("4,000 RPM", "STOP", "5.0 MS", False, "info", "info", 0, None)
        )

        bg = self.bg_studio_bgr
        if scene_key in ("saw_5ms_hero_stop", "fuse_wire_burn_macro", "spring_fires_aluminum_pawl", "teeth_bite_aluminum_macro"):
            bg = self.bg_alert_bgr
        elif scene_key in ("momentum_drops_blade_climax", "sawstop_comparison_bars", "verdict_cta_card"):
            bg = self.bg_safe_bgr

        focus_depth: float | None = None
        dof_strength = 0.0
        dof_range = 1.24
        dof_bokeh_boost = 0.40
        vignette = 0.22
        depth_haze = 0.13

        cam = Camera3D(eye=(0.0, 0.55, 6.8), target=(0.0, -0.10, 0.0), fov_deg=41.0, cy_offset=42.0)
        sc = Scene3D(cam)
        labels_to_draw: list[tuple[str, int, int, tuple[int, int, int], tuple[int, int] | None]] = []
        gauge_spec: tuple[int, int, int, float, str, str, bool] | None = None

        # BEAT 1: SHARP FRAME 0 HERO (v2.4.0 dof<=0.45 at t=0!) -> BOLT pushes probe -> 5ms blade slam + shock hop!
        if scene_key == "saw_5ms_hero_stop":
            bp = beat_progress
            hit_bp = 0.44
            push_u = clamp(bp / hit_bp, 0.0, 1.0)
            probe_x = _lerp(-0.98, -0.50, smootherstep(0.0, 1.0, push_u))
            drop_p = 0.0 if bp < hit_bp else spring_step(bp - hit_bp, 0.0, duration=0.14, stiffness=34.0, damping=0.62)
            blade_drop = clamp(drop_p, 0.0, 1.0)
            blade_ang = (t * 2.85) if bp < hit_bp else (t * 2.85 * max(0.0, 1.0 - (bp - hit_bp) * 14.0))
            spin_int = 1.0 if bp < hit_bp else max(0.0, 1.0 - (bp - hit_bp) * 12.0)
            t_after = max(0.0, (bp - hit_bp) * 5.0)
            sx, sy, _ = impact_kick_3d(t_after, [(0.0, 0.14, (-1.0, 0.7, 0.0))]) if bp >= hit_bp else (0.0, 0.0, 0.0)
            cam = Camera3D(
                eye=(-0.22 + sx + 0.18 * math.sin(bp * 2.2), 0.72 + sy, 6.95),
                target=(0.14 + sx * 0.4, -0.24 + sy * 0.3, 0.0),
                fov_deg=41.0,
                cy_offset=42.0,
            )
            sc = Scene3D(cam)
            sc.add_floor_grid(y_level=-1.40, span=11.0, step=1.0, rgb=(34, 72, 126), t=t, particles=True)
            pts = _add_table_saw_assembly(
                sc,
                (0.60, -0.05, 0.0),
                blade_angle=blade_ang,
                blade_drop=blade_drop,
                spin_intensity=spin_int,
                glow_3v=0.85 if bp < hit_bp + 0.15 else 0.15,
                table_lift=0.0,
                show_cabinet_shell=True,
                show_table_top=True,
                probe_x=probe_x,
                show_probe=True,
                yaw=-0.34,
                scale=0.92,
            )
            if hit_bp <= bp < hit_bp + 0.18:
                sl = (bp - hit_bp) * 5.5
                sc.add_spark_burst(pts["probe_tip"], (-0.4, 0.9, 0.4), t_local=sl, count=22, spread=0.82, speed=2.6, seed=22)
                sc.add_motion_arc_3d(pts["throat"], 0.25 + sl * 1.15, 0.0, math.tau, rot=(0.0, -0.34, 0.0), rgb=CYAN, width=5, opacity=max(0.0, 1.0 - sl * 1.1), segments=18, bloom=True)

            if bp < hit_bp:
                add_crash_test_dummy(
                    sc,
                    pos=(-1.32, -0.40, 0.56),
                    scale=0.76,
                    yaw=0.50,
                    pose="push_operate",
                    emotion="curious",
                    t=t,
                    show_legs=True,
                    look_yaw=0.22,
                    lean_forward=0.08,
                    r_hand_target=pts["push_handle"],
                    l_hand_target=pts["table_left_corner"],
                    hand_ik_weight=1.0,
                    visor_gaze=(0.55, -0.15),
                )
            else:
                rb = clamp((bp - hit_bp) / 0.16, 0.0, 1.0)
                hop_u = clamp((bp - hit_bp) / 0.28, 0.0, 1.0)
                hop_h = math.sin(hop_u * math.pi) * 0.28 if hop_u < 1.0 else 0.0
                sq = 0.18 * impact_impulse(t_after, 0.0, duration=0.45, freq=16.0, decay=5.5)
                add_crash_test_dummy(
                    sc,
                    pos=(_lerp(-1.32, -1.48, smootherstep(0.0, 0.35, bp - hit_bp)), -0.40, _lerp(0.56, 0.42, smootherstep(0.0, 0.35, bp - hit_bp))),
                    scale=0.76,
                    yaw=0.44,
                    pose="push_operate",
                    pose_to="double_take",
                    pose_blend=rb,
                    emotion="shock" if bp < hit_bp + 0.32 else "curious",
                    t=t,
                    show_legs=True,
                    look_yaw=0.26,
                    squash=sq,
                    hop_y=hop_h,
                    r_hand_target=pts["push_handle"],
                    l_hand_target=pts["table_left_corner"],
                    hand_ik_weight=max(0.0, 1.0 - rb * 2.8),
                    visor_gaze=(0.75, -0.10),
                )

            focus_depth = cam.depth_of(pts["blade_top"] if bp < hit_bp else pts["throat"])
            # v2.4.0 Frame 0 CTR protection: sharp <= 0.45 at t=0.0s, smoothly deepening after t>=0.15s!
            dof_strength = _lerp(0.22, 0.72, smootherstep(0.05, 0.22, bp))
            dof_range = 1.40
            if bp < hit_bp - 0.06:
                u, v, _, _ = cam.project_point(pts["blade_top"])
                labels_to_draw.append(("4,000 RPM CARBIDE BLADE", 480, 560, AMBER, (int(u), int(v))))
            elif bp >= hit_bp + 0.04:
                u, v, _, _ = cam.project_point(pts["throat"])
                labels_to_draw.append(("DROPPED IN 0.005 SEC!", 480, 560, EMERALD, (int(u), int(v))))

        # BEAT 2: BOLT PHYSICALLY HEAVES OPEN CAST-IRON TABLETOP (2-Bone IK!)
        elif scene_key == "bolt_heaves_tabletop_open":
            bp = beat_progress
            lift_u = clamp((bp - 0.12) / 0.45, 0.0, 1.0)
            table_lift = anticipate_overshoot(lift_u, anticipate=0.05, overshoot=0.06)
            cam = Camera3D(
                eye=(_lerp(-0.22, 0.10, lift_u), _lerp(0.68, 0.46, lift_u), _lerp(6.95, 6.35, lift_u)),
                target=(0.08, -0.22, 0.0),
                fov_deg=41.0,
                cy_offset=42.0,
            )
            sc = Scene3D(cam)
            sc.add_floor_grid(y_level=-1.45, span=11.0, step=1.0, rgb=(34, 72, 126), t=t, particles=True)
            pts = _add_table_saw_assembly(
                sc,
                (0.76, -0.05, 0.0),
                blade_angle=t * 3.15,
                blade_drop=0.0,
                spin_intensity=0.85,
                glow_3v=0.45 + 0.50 * lift_u,
                table_lift=max(0.0, table_lift),
                show_cabinet_shell=True,
                show_table_top=True,
                pawl_engage=0.0,
                fuse_intact=True,
                show_probe=False,
                yaw=-0.20,
                scale=0.92,
            )
            ik_rel = smootherstep(0.58, 0.78, bp)
            crouch_sq = -0.12 * math.sin(clamp(bp / 0.20, 0.0, 1.0) * math.pi)
            add_crash_test_dummy(
                sc,
                pos=(-1.38, -0.44, 0.62),
                scale=0.74,
                yaw=0.48,
                pose="push_operate",
                pose_to="excited_point",
                pose_blend=ik_rel,
                emotion="curious" if bp < 0.65 else "excited",
                t=t,
                show_legs=True,
                look_yaw=0.28,
                squash=crouch_sq,
                r_hand_target=pts["lid_lift_handle"],
                hand_ik_weight=1.0 - ik_rel,
                visor_gaze=(0.72, 0.10 if lift_u < 0.8 else -0.10),
            )
            focus_depth = cam.depth_of(pts["sensor"] if bp > 0.55 else pts["blade_center"])
            dof_strength = 0.78
            dof_range = 1.32
            if bp > 0.45:
                u, v, _, _ = cam.project_point(pts["sensor"])
                labels_to_draw.append(("3V CAPACITIVE SENSOR", 455, 520, CYAN, (int(u), int(v))))

        # BEAT 3: 3-PLANE RACK FOCUS INSIDE MECHANISM (H-09: NEVER write 'EXPLODED VIEW'!)
        elif scene_key == "sawstop_parts_exploded_3plane":
            bp = beat_progress
            sweep = smootherstep(0.05, 0.92, bp)
            # Camera slides RIGHT WITH the focus from Sensor (left) -> Fuse/Spring (mid) -> Blade/Pawl (right)!
            cam = Camera3D(
                eye=(_lerp(-0.85, 0.85, sweep), 0.48, 6.20),
                target=(_lerp(-0.65, 0.75, sweep), -0.18, 0.0),
                fov_deg=41.0,
                cy_offset=42.0,
            )
            sc = Scene3D(cam)
            sc.add_floor_grid(y_level=-1.65, span=12.0, step=1.0, rgb=(34, 72, 126), t=t, particles=True)
            # Dashed assembly axis line
            for seg in range(12):
                x0 = -1.65 + seg * 0.28
                sc.add_line_3d((x0, -0.15, 0.0), (x0 + 0.14, -0.15, 0.0), CYAN, width=3)

            # Station 1 (Left): 3V Capacitive Sensor Board
            s1 = (-1.35, -0.15, 0.35)
            sc.add_box(s1, (0.62, 0.38, 0.22), (22, 42, 68), rot=(0.0, 0.15, 0.0), metallic=0.52, rim_rgb=CYAN)
            sc.add_sphere((-1.14, -0.05, 0.48), 0.072, CYAN, emissive=0.90, bloom=True)

            # Station 2 (Center): Hair-Thin Copper Fuse + 198-lb Coiled Spring
            s2 = (0.0, -0.15, 0.0)
            sc.add_coil_spring((0.0, -0.68, 0.0), (0.0, 0.12, 0.0), coil_radius=0.17, wire_radius=0.040, turns=6, rgb=SPRING_GOLD, steps_per_turn=12, metallic=0.88)
            sc.add_cylinder((-0.24, 0.18, 0.14), (0.24, 0.18, 0.14), 0.026, 0.026, FUSE_COPPER, segments=8, metallic=0.88, emissive=0.65, bloom=True)
            sc.add_sphere((-0.24, 0.18, 0.14), 0.052, CYAN, emissive=0.70, bloom=True)
            sc.add_sphere((0.24, 0.18, 0.14), 0.052, CYAN, emissive=0.70, bloom=True)

            # Station 3 (Right): Aluminum Brake Pawl + Carbide Blade
            s3 = (1.35, -0.05, -0.35)
            _add_saw_blade(sc, (1.35, 0.15, -0.35), radius=0.68, angle=t * 3.1, yaw=-0.12, spin_intensity=0.75, glow_3v=0.65)
            sc.add_box((1.35, -0.68, -0.25), (0.44, 0.28, 0.20), ALUMINUM_PAWL, rot=(0.0, -0.12, -0.15), metallic=0.84)

            if sweep < 0.34:
                focus_depth = cam.depth_of(s1)
                u, v, _, _ = cam.project_point(s1)
                labels_to_draw.append(("1. 3-VOLT CAPACITIVE SENSOR", 455, 520, CYAN, (int(u), int(v))))
            elif sweep < 0.67:
                focus_depth = cam.depth_of(s2)
                u, v, _, _ = cam.project_point(s2)
                labels_to_draw.append(("2. FUSE WIRE + 198-LB SPRING", 455, 520, SPRING_GOLD, (int(u), int(v))))
            else:
                focus_depth = cam.depth_of(s3)
                u, v, _, _ = cam.project_point(s3)
                labels_to_draw.append(("3. ALUMINUM BRAKE BLOCK", 455, 520, EMERALD, (int(u), int(v))))
            dof_strength = 0.88
            dof_range = 1.18

        # BEAT 4: DRY WOOD (3.00V STEADY) VS CONDUCTIVE SKIN (VOLTAGE DRAIN TRIGGER!)
        elif scene_key == "wood_dry_vs_skin_signal":
            bp = beat_progress
            is_skin = bp >= 0.48
            sub_u = clamp(bp / 0.46, 0.0, 1.0) if not is_skin else clamp((bp - 0.48) / 0.48, 0.0, 1.0)
            cam = Camera3D(eye=(-0.10, 0.56, 5.45), target=(0.05, -0.04, 0.0), fov_deg=41.0, cy_offset=42.0)
            sc = Scene3D(cam)
            sc.add_floor_grid(y_level=-1.60, span=10.0, step=1.0, rgb=(34, 72, 126), t=t, particles=True)
            v_val = 3.00 if not is_skin else _lerp(3.00, 2.05, smootherstep(0.28, 0.62, sub_u))
            m_val = f"{v_val:.2f} VOLTS"
            pts = _add_table_saw_assembly(
                sc,
                (0.15, -0.18, 0.0),
                blade_angle=t * 3.1,
                blade_drop=0.0,
                spin_intensity=0.90,
                glow_3v=0.95 if not is_skin else max(0.15, 0.95 - sub_u * 0.8),
                table_lift=0.0,
                show_cabinet_shell=True,
                show_table_top=True,
                show_probe=is_skin,
                probe_x=_lerp(-0.92, -0.48, smootherstep(0.0, 0.48, sub_u)),
                show_wood=not is_skin,
                wood_x=_lerp(-0.78, 0.12, sub_u),
                yaw=-0.26,
                scale=1.04,
            )
            if not is_skin:
                sc.add_arrow_3d((-0.65, 0.82, 0.35), (0.35, 0.82, 0.35), CYAN, shaft_r=0.055, head_r=0.14)
                u, v, _, _ = cam.project_point(pts["blade_top"])
                labels_to_draw.append(("DRY WOOD = 3.00V STEADY", 455, 520, CYAN, (int(u), int(v))))
            else:
                sc.add_arrow_3d((0.20, 0.88, 0.35), (-0.75, 0.52, 0.35), DANGER, shaft_r=0.055, head_r=0.14)
                if sub_u > 0.38:
                    sc.add_spark_burst(pts["probe_tip"], (-0.6, 0.7, 0.4), t_local=(sub_u - 0.38) * 3.5, count=16, spread=0.65, speed=2.2, seed=24)
                u, v, _, _ = cam.project_point(pts["probe_tip"])
                labels_to_draw.append(("SKIN DRAINS 3V SIGNAL!", 455, 520, DANGER, (int(u), int(v))))
            focus_depth = cam.depth_of(pts["blade_top"])
            dof_strength = 0.82
            dof_range = 1.24

        # BEAT 5: MACRO 0.05X — 0.2 MS COPPER FUSE WIRE BURNS & RELEASES LOCK!
        elif scene_key == "fuse_wire_burn_macro":
            bp = beat_progress
            heat = smootherstep(0.12, 0.56, bp)
            snapped = bp >= 0.58
            cam = Camera3D(eye=(_lerp(-0.35, 0.32, bp), 0.12, _lerp(4.45, 3.85, bp)), target=(0.24, -0.58, 0.10), fov_deg=40.0, cy_offset=42.0)
            sc = Scene3D(cam)
            sc.add_floor_grid(y_level=-1.75, span=10.0, step=1.0, rgb=(42, 74, 128), t=t, particles=True)
            pts = _add_table_saw_assembly(
                sc,
                (-0.18, 0.25, 0.0),
                blade_angle=t * 1.4,
                blade_drop=0.0,
                spin_intensity=0.40,
                glow_3v=0.70,
                table_lift=1.0,
                show_cabinet_shell=False,
                show_table_top=False,
                pawl_engage=0.0,
                fuse_intact=not snapped,
                fuse_heat=heat,
                show_probe=False,
                yaw=-0.10,
                scale=1.18,
            )
            sc.add_arrow_3d((-0.25, -0.78, 0.35), (0.55, -0.68, 0.35), AMBER, shaft_r=0.052, head_r=0.13)
            if snapped:
                sc.add_spark_burst(pts["fuse"], (0.0, 0.85, 0.55), t_local=(bp - 0.58) * 3.8, count=28, spread=0.90, speed=2.6, seed=25)
            focus_depth = cam.depth_of(pts["fuse"])
            dof_strength = 0.88
            dof_range = 1.14
            u, v, _, _ = cam.project_point(pts["fuse"])
            labels_to_draw.append(("0.2 MS FUSE WIRE SNAPS!", 455, 520, DANGER if snapped else AMBER, (int(u), int(v))))

        # BEAT 6: 198-LB SPRING LAUNCHES ALUMINUM PAWL + BIG r=130 SPRING GAUGE + BOLT EXCITED POINT!
        elif scene_key == "spring_fires_aluminum_pawl":
            bp = beat_progress
            fire_p = spring_step(bp, 0.18, duration=0.52, stiffness=24.0, damping=0.58)
            pawl_eng = clamp(fire_p, 0.0, 0.96)
            lb_val = int(round(_lerp(198.0, 28.0, clamp(pawl_eng, 0.0, 1.0))))
            m_val = f"{lb_val} LB"
            cam = Camera3D(eye=(0.08, 0.35, 6.75), target=(0.05, -0.82, 0.0), fov_deg=41.0, cy_offset=0.0)
            sc = Scene3D(cam)
            sc.add_floor_grid(y_level=-1.12, span=11.0, step=1.0, rgb=(42, 74, 128), t=t, particles=True)
            pts = _add_table_saw_assembly(
                sc,
                (0.80, 0.20, 0.0),
                blade_angle=t * 2.2,
                blade_drop=0.0,
                spin_intensity=0.70,
                glow_3v=0.40,
                table_lift=1.0,
                show_cabinet_shell=True,
                show_table_top=True,
                pawl_engage=pawl_eng,
                fuse_intact=False,
                show_probe=False,
                yaw=-0.18,
                scale=0.88,
            )
            sc.add_arrow_3d((1.65, -0.58, 0.35), (1.35, 0.06, 0.35), SPRING_GOLD, shaft_r=0.055, head_r=0.14)
            add_crash_test_dummy(
                sc,
                pos=(-1.38, -0.18, 0.56),
                scale=0.70,
                yaw=0.48,
                pose="excited_point",
                emotion="excited",
                t=t,
                show_legs=True,
                look_yaw=0.28,
                arm_energy=1.25,
                visor_gaze=(0.75, 0.05),
            )
            focus_depth = cam.depth_of(pts["pawl"])
            dof_strength = 0.80
            dof_range = 1.28
            u, v, _, _ = cam.project_point(pts["pawl"])
            labels_to_draw.append(("198-LB SPRING LAUNCHES PAWL", 455, 520, SPRING_GOLD, (int(u), int(v))))
            gauge_spec = (225, 1215, 130, lb_val / 198.0, "SPRING LOAD", f"{lb_val} LB", False)

        # BEAT 7: 0.05X MACRO — CARBIDE TEETH BITE DEEP INTO SOFT ALUMINUM (4,000 -> 0 RPM!)
        elif scene_key == "teeth_bite_aluminum_macro":
            bp = beat_progress
            bite_u = clamp((bp - 0.16) / 0.42, 0.0, 1.0)
            pawl_eng = _lerp(0.65, 1.0, smootherstep(0.0, 0.25, bp))
            blade_ang = 0.9 + (1.0 - smootherstep(0.18, 0.68, bp)) * 2.4
            spin_int = max(0.0, 1.0 - smootherstep(0.18, 0.65, bp))
            sx, sy, _ = impact_kick_3d(max(0.0, (bp - 0.22) * 4.5), [(0.0, 0.12, (-1.0, 0.6, 0.0))]) if bp >= 0.22 else (0.0, 0.0, 0.0)
            cam = Camera3D(eye=(0.08 + sx, 0.18 + sy, 4.35), target=(0.14, -0.05, 0.0), fov_deg=40.0, cy_offset=42.0)
            sc = Scene3D(cam)
            sc.add_floor_grid(y_level=-1.75, span=10.0, step=1.0, rgb=(42, 74, 128), t=t, particles=True)
            pts = _add_table_saw_assembly(
                sc,
                (0.0, 0.22, 0.0),
                blade_angle=blade_ang,
                blade_drop=0.0,
                spin_intensity=spin_int,
                glow_3v=0.25,
                table_lift=1.0,
                show_cabinet_shell=False,
                show_table_top=False,
                pawl_engage=pawl_eng,
                fuse_intact=False,
                show_probe=False,
                yaw=-0.06,
                scale=1.22,
            )
            if 0.20 <= bp <= 0.72:
                sl = (bp - 0.20) * 3.8
                sc.add_spark_burst(pts["pawl"], (-0.35, 0.85, 0.55), t_local=sl, count=30, spread=0.92, speed=2.7, seed=27)
                sc.add_motion_arc_3d(pts["pawl"], 0.22 + sl * 0.95, 0.0, math.tau, rot=(0.0, 0.0, 0.0), rgb=AMBER, width=5, opacity=max(0.0, 1.0 - sl * 0.95), segments=18, bloom=True)
            focus_depth = cam.depth_of(pts["pawl"])
            dof_strength = 0.86
            dof_range = 1.18
            u, v, _, _ = cam.project_point(pts["pawl"])
            labels_to_draw.append(("TEETH BITE SOFT ALUMINUM!", 455, 520, AMBER, (int(u), int(v))))

        # BEAT 8: CLIMAX — BLADE'S OWN ANGULAR MOMENTUM YANKS HINGED PIVOT DOWN IN 5 MS!
        elif scene_key == "momentum_drops_blade_climax":
            bp = beat_progress
            drop_f = clamp(spring_step(bp, 0.14, duration=0.45, stiffness=26.0, damping=0.60), 0.0, 1.0)
            ms_val = _lerp(3.0, 5.0, drop_f)
            m_val = f"{ms_val:.1f} MS"
            cam = Camera3D(eye=(0.05, 0.36, 5.65), target=(0.05, -0.58, 0.0), fov_deg=41.0, cy_offset=10.0)
            sc = Scene3D(cam)
            sc.add_floor_grid(y_level=-1.70, span=10.0, step=1.0, rgb=(34, 72, 126), t=t, particles=True)
            pts = _add_table_saw_assembly(
                sc,
                (0.28, 0.24, 0.0),
                blade_angle=1.25,
                blade_drop=drop_f,
                spin_intensity=0.0,
                glow_3v=0.0,
                table_lift=0.0,
                show_cabinet_shell=False,
                show_table_top=True,
                pawl_engage=1.0,
                fuse_intact=False,
                show_probe=True,
                probe_x=-0.52,
                yaw=-0.16,
                scale=1.02,
            )
            sc.add_arrow_3d((0.20, 0.32, 0.38), (0.35, -0.68, 0.38), EMERALD, shaft_r=0.062, head_r=0.16)
            focus_depth = cam.depth_of(pts["blade_center"])
            dof_strength = 0.80
            dof_range = 1.26
            u, v, _, _ = cam.project_point(pts["blade_center"])
            labels_to_draw.append(("BLADE TORQUE YANKS IT DOWN!", 455, 520, EMERALD, (int(u), int(v))))
            gauge_spec = (205, 1215, 130, 1.0, "STOP TIME", "5.0 MS!", True)

        # BEAT 9: COMPARISON BARS + BOLT HOLDING INTACT ORANGE PROBE (H-10 & H-11: 0.0 empty track for 0 MM!)
        elif scene_key == "sawstop_comparison_bars":
            cam = Camera3D(eye=(0.24 * math.sin(t * 0.7), 0.45, 7.80), target=(0.0, -1.10, 0.0), fov_deg=41.0, cy_offset=0.0)
            sc = Scene3D(cam)
            sc.add_floor_grid(y_level=-1.52, span=11.0, step=1.0, rgb=(34, 72, 126), t=t, particles=True)
            _add_table_saw_assembly(
                sc,
                (0.88, -0.02, -0.45),
                blade_angle=1.25,
                blade_drop=1.0,
                spin_intensity=0.0,
                glow_3v=0.0,
                table_lift=1.0,
                show_cabinet_shell=False,
                show_table_top=False,
                pawl_engage=1.0,
                fuse_intact=False,
                show_probe=False,
                yaw=-0.24,
                scale=0.82,
            )
            bolt_pts = add_crash_test_dummy(
                sc,
                pos=(-1.28, -0.52, 0.58),
                scale=0.76,
                yaw=0.22,
                pose="celebrate_hop",
                emotion="excited",
                t=t,
                show_legs=True,
                look_yaw=0.10,
                visor_gaze=(0.15, 0.15),
            )
            probe_top = _add_held_probe_in_hand(sc, bolt_pts["r_hand"], scale=0.76)
            u, v, _, _ = cam.project_point(probe_top)
            labels_to_draw.append(("INTACT PROBE — 0% CUT!", 455, 520, EMERALD, (int(u), int(v))))
            focus_depth = cam.depth_of(bolt_pts["head"])
            dof_strength = 0.55
            dof_range = 1.65

        # BEAT 10: CLEAN END-CARD (H-06: ZERO telemetry bar! BOLT holds intact probe!)
        elif scene_key == "verdict_cta_card":
            cam = Camera3D(eye=(0.0, 0.35, 7.8), target=(0.0, -0.50, 0.0), fov_deg=42.0)
            sc = Scene3D(cam)
            sc.add_floor_grid(y_level=-2.45, span=8.0, t=t, particles=True)
            bolt_pts = add_crash_test_dummy(
                sc,
                pos=(-1.62, -1.40, 0.5),
                scale=0.88,
                yaw=0.38,
                pose="celebrate_hop",
                emotion="excited",
                t=t,
                show_legs=True,
                visor_gaze=(0.20, 0.10),
            )
            _add_held_probe_in_hand(sc, bolt_pts["r_hand"], scale=0.82)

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

        if scene_key == "sawstop_comparison_bars" and beat_progress >= 0.20:
            reveal_p = clamp((beat_progress - 0.20) / 0.45)
            draw_comparison_bars(
                draw,
                x0=68,
                y0=1025,
                width=784,
                height=315,
                items=[
                    ("HUMAN BLINK REFLEX", "300 MS", 1.0, SEMANTIC_TOKENS["info"]),
                    ("SAWSTOP BRAKE TIME", "5 MS", 0.06, SEMANTIC_TOKENS["safe"]),
                    ("SKIN CUT DEPTH", "0 MM", 0.0, SEMANTIC_TOKENS["safe"]),
                ],
                progress=reveal_p,
                palette=p,
                font_path=self.font_black,
            )

        elif scene_key == "verdict_cta_card":
            draw_diegetic_follow_sign(draw, t, p, self.font_black, self.font_bold, x0=380, y0=415, width=470, height=465)
            draw_comment_prompt_card(draw, question="TRUST YOUR FINGER TO THIS?", palette=p, font_black=self.font_black, font_bold=self.font_bold, y0=945, prompt="ANSWER IN THE COMMENTS", x0=365, x1=852)
