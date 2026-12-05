#!/usr/bin/env python3
"""Engine v3.1 Fluid Motion & Interactive BOLT (2-Bone 3D Hand IK) Showcase Test Video (ep22A: SawStop 5ms Table Saw Brake).

Demonstrates the next-generation animation & physical interaction upgrade on top of Cinema Rack Focus:
  - Interactive 2-Bone 3D Hand IK (`solve_two_bone_ik` + `r_hand_target` / `l_hand_target`):
      * Shot 1: BOLT physically grips the push-block handle & drives the test probe into the spinning saw
      * Shot 2: BOLT physically grabs the cast-iron tabletop lift handle & heaves open the cutaway
      * Shot 3: BOLT triumphantly holds up the unscratched test probe parented to `bolt_pts["r_hand"]`
  - Spring-damper overshoot & Disney/Pixar anticipation curves (`motion.py`)
  - Living BOLT v4.1 mascot: volume-preserving squash & stretch, hop physics, animated
    eyebrows + live visor gaze tracking ("eyes lead the head"), and expressive poses
  - Dynamic Cinema Camera rig: organic gimbal float, multi-event damped recoil kick,
    and impact FOV punch synchronized with Rack Focus (`D-07`)
  - 3D kinetic VFX: rotational speed-smear arcs, expanding 3D shockwave rings, racing 3V
    electrical signal pulses, and surface-bouncing sparks (`bounce_y`)
  - Tack-sharp Frame 0 (`v2.4.0` CTR standard: `dof_strength <= 0.30` at t=0.0s)

Outputs (NOT registered in publish_queue.json):
  - docs/reviews/test_fluid_motion_ep22_demo.mp4
  - docs/reviews/contact_sheet_fluid_motion_test.png
"""

from __future__ import annotations

import argparse
import math
import subprocess
import sys
import tempfile
import time
import wave
from pathlib import Path

import cv2
import numpy as np
from PIL import Image, ImageDraw

REPO_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO_ROOT / "src"))

from cts_factory.audio.synth_bed import TARGET_SR, _bandpass_fft, _lowpass_simple, generate_ambient_bed
from cts_factory.config import BrandConfig
from cts_factory.engine.dummy import add_crash_test_dummy
from cts_factory.engine.materials import Palette, build_stage_background
from cts_factory.engine.motion import (
    anticipate_overshoot,
    impact_envelope,
    impact_impulse,
    make_cinema_camera,
    spring_needle_value,
    spring_step,
)
from cts_factory.engine.primitives import (
    draw_anchored_label,
    draw_chapter_plaque,
    draw_pressure_gauge,
    draw_telemetry_speed_bar,
    draw_top_hook,
    load_font,
)
from cts_factory.engine.projection import clamp
from cts_factory.engine.renderer3d import Camera3D, Scene3D, rot_matrix, smootherstep

# Industrial PBR Color Palette (SawStop 5ms Table Saw)
CAST_IRON = (64, 74, 90)
CAST_IRON_DARK = (38, 46, 58)
CABINET_SLATE = (46, 58, 76)
CABINET_ACCENT = (224, 52, 66)
STEEL_BRIGHT = (212, 224, 238)
STEEL_MID = (138, 154, 176)
CARBIDE_TIP = (242, 206, 120)
ALUMINUM_PAWL = (188, 204, 220)
SPRING_GOLD = (246, 188, 44)
FUSE_COPPER = (238, 128, 62)
PROBE_ORANGE = (242, 134, 54)
PROBE_CAP = (218, 92, 42)
PUSH_YELLOW = (248, 202, 48)
CYAN = (0, 212, 255)
EMERALD = (46, 229, 139)
DANGER = (255, 46, 76)
AMBER = (255, 176, 32)

W, H, FPS = 1080, 1920, 30
DURATION_S = 14.0
TOTAL_FRAMES = int(round(DURATION_S * FPS))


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
    """High-detail 3D circular carbide saw blade with arbor nut, expansion slots, teeth & rotational speed trails."""
    c = np.array(center, dtype=np.float32)
    R = rot_matrix(0.0, yaw, 0.0)
    eb = float(extra_depth_bias)

    def _w(lx: float, ly: float, lz: float) -> tuple[float, float, float]:
        return tuple((c + R @ np.array([lx, ly, lz], dtype=np.float32)).tolist())

    # Blade steel rim (caps=False so front turned_steel disc never Z-fights!) + anchored studio reflection face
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
        segments=28,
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
        segments=28,
        depth_bias=0.12 + eb,
    )
    # Machined 2-stage arbor flange + hex nut (strictly ahead of disc +0.12, strictly behind tabletop/cabinet!)
    sc.add_cylinder(_w(0.0, 0.0, 0.022), _w(0.0, 0.0, 0.070), radius * 0.24, radius * 0.24, CAST_IRON, segments=18, metallic=0.82, depth_bias=-0.01 + eb)
    sc.add_cylinder(_w(0.0, 0.0, 0.068), _w(0.0, 0.0, 0.086), radius * 0.16, radius * 0.16, STEEL_MID, segments=16, metallic=0.86, depth_bias=-0.02 + eb)
    sc.add_cylinder(_w(0.0, 0.0, 0.084), _w(0.0, 0.0, 0.106), radius * 0.105, radius * 0.105, STEEL_BRIGHT, segments=6, metallic=0.92, depth_bias=-0.03 + eb)

    # 4 laser-cut thermal expansion slots + stress-relief keyholes (0.00 beats yawed disc +0.12 at all 360 deg!)
    for i in range(4):
        a = angle + i * (math.pi * 0.5)
        r0, r1 = radius * 0.36, radius * 0.68
        p0 = _w(math.cos(a) * r0, math.sin(a) * r0, 0.032)
        p1 = _w(math.cos(a) * r1, math.sin(a) * r1, 0.032)
        sc.add_line_3d(p0, p1, (22, 32, 46), width=4, depth_bias=0.0 + eb)
        sc.add_sphere(_w(math.cos(a) * r0, math.sin(a) * r0, 0.032), radius * 0.042, (20, 28, 40), metallic=0.4, depth_bias=0.0 + eb)

    # Gleaming carbide saw teeth around perimeter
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

    # Kinetic rotational speed-smear arcs when blade is spinning fast!
    if spin_intensity > 0.08:
        op = clamp(spin_intensity, 0.0, 1.0)
        for k in range(3):
            base_a = angle * 1.15 + k * (2.0 * math.pi / 3.0)
            arc_len = (0.75 + 0.55 * op)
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
    yaw: float = -0.34,
    scale: float = 1.0,
) -> dict[str, tuple[float, float, float]]:
    """Build complete industrial cabinet table saw + internal 5ms brake cartridge and return key 3D anchor points."""
    c = np.array(origin, dtype=np.float32)
    R = rot_matrix(0.0, yaw, 0.0)
    s = scale

    def _w(lx: float, ly: float, lz: float) -> tuple[float, float, float]:
        return tuple((c + R @ np.array([lx * s, ly * s, lz * s], dtype=np.float32)).tolist())

    # Ground shadow under cabinet
    if show_cabinet_shell:
        sc.add_ground_shadow((origin[0], origin[1] - 1.32 * s, origin[2]), 1.65 * s, 1.30 * s, opacity=0.58)

    # --- CABINET BASE (widened cleanly so dropped 24-tooth blade retracts 100% INSIDE steel housing!) ---
    cab_alpha = max(0.18, 1.0 - table_lift * 0.85) if show_cabinet_shell else 0.0
    if show_cabinet_shell:
        sc.add_box(_w(0.08, -0.72, -0.58), (2.12 * s, 1.16 * s, 0.10 * s), CABINET_SLATE, rot=(0.0, yaw, 0.0), metallic=0.55)
        sc.add_box(_w(1.08, -0.72, 0.0), (0.10 * s, 1.16 * s, 1.22 * s), CABINET_SLATE, rot=(0.0, yaw, 0.0), metallic=0.55)
        sc.add_box(_w(0.08, -1.34, 0.0), (2.18 * s, 0.14 * s, 1.28 * s), CAST_IRON_DARK, rot=(0.0, yaw, 0.0), metallic=0.60, texture="cast_iron")
        if cab_alpha > 0.45:
            sc.add_box(_w(0.08, -0.74, 0.56), (2.10 * s, 1.22 * s, 0.09 * s), CABINET_SLATE, rot=(0.0, yaw, 0.0), metallic=0.52, alpha=cab_alpha)
            # Framed red emergency stop paddle switch housing + chrome status LED on cabinet front
            sc.add_box(_w(-0.56, -0.54, 0.625), (0.34 * s, 0.38 * s, 0.06 * s), CAST_IRON_DARK, rot=(0.0, yaw, 0.0), metallic=0.50, alpha=cab_alpha)
            sc.add_box(_w(-0.56, -0.54, 0.665), (0.24 * s, 0.28 * s, 0.06 * s), CABINET_ACCENT, rot=(0.0, yaw, 0.0), metallic=0.35, alpha=cab_alpha)
            sc.add_torus(_w(0.10, -0.68, 0.67), 0.20 * s, 0.032 * s, STEEL_BRIGHT, rot=(0.0, yaw, 0.0), major_segments=16, minor_segments=6, metallic=0.88, alpha=cab_alpha)
            sc.add_cylinder(_w(0.10, -0.68, 0.58), _w(0.10, -0.68, 0.72), 0.055 * s, 0.055 * s, CAST_IRON, segments=10, metallic=0.75)

    # --- INTERNAL DROP-PIVOT ARM + BLADE + 5ms BRAKE CARTRIDGE ---
    # Arbor drops cleanly inside the steel cabinet housing (0 teeth above tabletop AND 0 teeth below cabinet base!)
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
        sc.add_box(
            pawl_world,
            (0.34 * s, 0.23 * s, 0.16 * s),
            pawl_col,
            rot=(0.0, yaw, -0.35 + pawl_engage * 0.42),
            metallic=0.82,
        )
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
            sc.add_cylinder(fuse_p0, fuse_p1, 0.024 * s, 0.024 * s, fcol, segments=8, metallic=0.85, emissive=0.35 + 0.65 * fuse_heat, bloom=(fuse_heat > 0.25))
            sc.add_sphere(fuse_p0, 0.048 * s, CYAN, emissive=0.55, bloom=True)
            sc.add_sphere(fuse_p1, 0.048 * s, CYAN, emissive=0.55, bloom=True)

        # 3V capacitive controller box + braided sensor harness routed cleanly to the fuse cartridge
        sc.add_box(_w(-0.54, -0.78, 0.10), (0.44 * s, 0.26 * s, 0.18 * s), (22, 42, 68), rot=(0.0, yaw, 0.0), metallic=0.45, rim_rgb=CYAN)
        sc.add_sphere(_w(-0.36, -0.72, 0.20), 0.048 * s, CYAN, emissive=0.85, bloom=True)
        sc.add_tube_3d(
            [_w(-0.32, -0.82, 0.14), _w(0.12, -1.04, 0.14), fuse_p0],
            radius=0.022 * s,
            rgb=(34, 152, 198),
            segments=8,
            metallic=0.45,
        )

    # --- CAST-IRON TABLE TOP (optional: hidden in Shot 3 X-ray macro so nothing clips BOLT!) ---
    ty = -0.10 + table_lift * 1.15
    tx_shift = table_lift * 0.28
    lid_lift_handle = _w(-1.20 + tx_shift, ty + 0.02, 0.24)
    table_left_corner = _w(-1.14 + tx_shift, ty + 0.07, 0.68)
    if show_table_top:
        sc.add_box(_w(0.08 + tx_shift, ty, 0.0), (2.42 * s, 0.13 * s, 1.56 * s), CAST_IRON, rot=(0.0, yaw, 0.0), metallic=0.64, texture="cast_iron")
        # Precision-milled dual miter-gauge T-slots + front chrome rip-fence ruler rail
        sc.add_box(_w(-0.46 + tx_shift, ty + 0.068, 0.0), (0.055 * s, 0.012 * s, 1.48 * s), (18, 24, 34), rot=(0.0, yaw, 0.0), metallic=0.25)
        sc.add_box(_w(0.46 + tx_shift, ty + 0.068, 0.0), (0.055 * s, 0.012 * s, 1.48 * s), (18, 24, 34), rot=(0.0, yaw, 0.0), metallic=0.25)
        sc.add_box(_w(0.08 + tx_shift, ty - 0.02, 0.82), (2.48 * s, 0.09 * s, 0.09 * s), STEEL_BRIGHT, rot=(0.0, yaw, 0.0), metallic=0.88)
        sc.add_box(_w(0.02 + tx_shift, ty + 0.068, 0.0), (0.34 * s, 0.022 * s, 1.08 * s), CABINET_ACCENT, rot=(0.0, yaw, 0.0), metallic=0.42)
        sc.add_box(_w(0.02 + tx_shift, ty + 0.080, 0.0), (0.055 * s, 0.012 * s, 0.92 * s), (12, 16, 24), rot=(0.0, yaw, 0.0), metallic=0.10)
        sc.add_box(_w(0.86 + tx_shift, ty + 0.16, 0.0), (0.14 * s, 0.20 * s, 1.48 * s), STEEL_MID, rot=(0.0, yaw, 0.0), metallic=0.78)
        sc.add_box(_w(0.86 + tx_shift, ty + 0.16, 0.78), (0.24 * s, 0.24 * s, 0.14 * s), PUSH_YELLOW, rot=(0.0, yaw, 0.0), metallic=0.35)
        # Ergonomic chrome & crimson side-lift grab handle on left edge of tabletop (for BOLT cutaway heave!)
        sc.add_cylinder(_w(-1.12 + tx_shift, ty + 0.02, 0.10), _w(-1.22 + tx_shift, ty + 0.02, 0.10), 0.026 * s, 0.026 * s, STEEL_BRIGHT, segments=8, metallic=0.88)
        sc.add_cylinder(_w(-1.12 + tx_shift, ty + 0.02, 0.38), _w(-1.22 + tx_shift, ty + 0.02, 0.38), 0.026 * s, 0.026 * s, STEEL_BRIGHT, segments=8, metallic=0.88)
        sc.add_capsule(_w(-1.22 + tx_shift, ty + 0.02, 0.08), _w(-1.22 + tx_shift, ty + 0.02, 0.40), 0.036 * s, 0.036 * s, CABINET_ACCENT, metallic=0.42, segments=10)

    # --- CONDUCTIVE TEST PROBE (amber calibration dowel on yellow safety push-block sled) ---
    push_handle = _w(probe_x - 0.14, ty + 0.31, 0.0)
    probe_tip_world = _w(probe_x + 0.32, ty + 0.23, 0.0)
    if show_probe:
        # Flush yellow push-block base gliding on cast-iron table
        sc.add_box(_w(probe_x - 0.12, ty + 0.14, 0.0), (0.28 * s, 0.14 * s, 0.28 * s), PUSH_YELLOW, rot=(0.0, yaw, 0.0), metallic=0.35)
        # Raised ergonomic grip handle on push-block (BOLT physically locks his right fist around this!)
        sc.add_box(_w(probe_x - 0.14, ty + 0.265, 0.0), (0.18 * s, 0.15 * s, 0.095 * s), CAST_IRON_DARK, rot=(0.0, yaw, 0.0), metallic=0.36)
        sc.add_capsule(
            _w(probe_x - 0.19, ty + 0.325, 0.0),
            _w(probe_x - 0.09, ty + 0.325, 0.0),
            0.044 * s,
            0.044 * s,
            CABINET_ACCENT,
            metallic=0.38,
            segments=10,
        )
        # Conductive orange calibration dowel protruding clearly ahead toward spinning carbide blade
        sc.add_capsule(
            _w(probe_x - 0.01, ty + 0.23, 0.0),
            _w(probe_x + 0.30, ty + 0.23, 0.0),
            0.092 * s,
            0.092 * s,
            PROBE_ORANGE,
            metallic=0.25,
            segments=12,
        )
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
        "throat": _w(0.02, ty + 0.10, 0.0),
    }


def _render_shot1(
    t: float,
    bg_bgr: np.ndarray,
    brand: BrandConfig,
    palette: Palette,
    font_bold: str,
    font_black: str,
) -> Image.Image:
    """SHOT 1 (0.0-4.6s): Tack-Sharp Frame 0 -> Lively BOLT Push -> 5ms Explosive Stop & Drop -> Startle Hop."""
    t_hit = 1.65
    hit_started = t >= t_hit

    # Coordinated Cinema Camera: starts framed cleanly on BOLT + tall spinning saw (tack-sharp Frame 0!),
    # kicks on 5ms impact, then glides gently RIGHT & IN in sync with Rack Focus while keeping BOLT 100% uncropped!
    pull_f = smootherstep(2.15, 3.45, t)
    eye = (
        _lerp(-0.46, -0.26, pull_f),
        _lerp(0.68, 0.72, pull_f),
        _lerp(7.05, 6.55, pull_f),
    )
    tgt = (
        _lerp(-0.18, -0.06, pull_f),
        _lerp(-0.16, -0.14, pull_f),
        _lerp(0.18, 0.04, pull_f),
    )
    fov_punch = -2.4 * impact_envelope(t, t_hit, attack_s=0.03, decay_s=0.32)
    cam = make_cinema_camera(
        eye,
        tgt,
        t,
        fov_deg=41.5,
        width=W,
        height=H,
        cy_offset=-60.0,
        drift_amp=(0.038, 0.022, 0.028),
        impacts=[(t_hit, 0.088, (0.35, 0.85, 0.45)), (t_hit + 0.08, 0.055, (-0.30, -0.60, 0.30))],
        fov_punch=fov_punch,
    )
    sc = Scene3D(cam)
    sc.add_floor_grid(y_level=-1.68, span=10.0, step=1.0, rgb=(34, 72, 126), t=t, particles=True)

    if not hit_started:
        push_p = smootherstep(0.05, t_hit, t)
        probe_x = _lerp(-1.22, -1.00, push_p)
        blade_angle = t * 10.6
        spin_intensity = 1.0
        blade_drop = 0.0
    else:
        dt = t - t_hit
        pull_back = spring_step(t, t_hit + 0.04, duration=0.45, stiffness=18.0, damping=0.48)
        probe_x = _lerp(-1.00, -1.09, pull_back)
        blade_angle = t_hit * 10.6 + impact_impulse(t, t_hit, duration=0.22, freq=48.0, decay=9.0) * 0.14
        spin_intensity = max(0.0, 1.0 - dt / 0.07)
        blade_drop = spring_step(t, t_hit + 0.04, duration=0.38, stiffness=22.0, damping=0.62)

    glow_3v = impact_envelope(t, t_hit, attack_s=0.02, decay_s=0.55)
    saw_origin = (0.56, -0.36, -0.10)
    anchors = _add_table_saw_assembly(
        sc,
        saw_origin,
        blade_angle=blade_angle,
        blade_drop=blade_drop,
        spin_intensity=spin_intensity,
        glow_3v=glow_3v,
        table_lift=0.0,
        show_cabinet_shell=True,
        show_table_top=True,
        pawl_engage=clamp((t - t_hit) / 0.08, 0.0, 1.0) if hit_started else 0.0,
        fuse_intact=not hit_started,
        probe_x=probe_x,
        show_probe=True,
        yaw=-0.30,
        scale=1.0,
    )

    if hit_started:
        dt = t - t_hit
        if dt < 0.55:
            p_env = 1.0 - dt / 0.55
            sc.add_shockwave_ring_3d(
                anchors["probe_tip"],
                radius=0.14 + dt * 2.05,
                rot=(0.0, -0.30, 0.0),
                rgb=CYAN,
                width=6,
                opacity=0.92 * p_env,
                bloom=True,
            )
            sc.add_shockwave_ring_3d(
                anchors["throat"],
                radius=0.10 + dt * 1.50,
                rot=(math.pi * 0.5, 0.0, 0.0),
                rgb=AMBER,
                width=4,
                opacity=0.78 * p_env,
                bloom=True,
            )
            sc.add_energy_pulse_3d(
                [anchors["probe_tip"], anchors["blade_center"], (saw_origin[0] - 0.10, saw_origin[1] - 0.72, saw_origin[2])],
                t_phase=dt * 3.8,
                rgb=CYAN,
                width=7,
                count=3,
                bloom=True,
            )
        if dt < 0.72:
            sc.add_spark_burst(
                anchors["throat"],
                (-0.25, 0.85, 0.45),
                t_local=dt,
                count=24,
                spread=0.95,
                speed=2.6,
                rgb_core=(255, 250, 220),
                rgb_tail=CYAN if dt < 0.16 else AMBER,
                seed=51,
                bounce_y=saw_origin[1] - 0.03,
            )

    if not hit_started:
        push_p = smootherstep(0.05, t_hit, t)
        anticipation = smootherstep(1.25, t_hit, t)
        bolt_pos = (_lerp(-1.32, -1.20, push_p), -0.58, 0.18)
        add_crash_test_dummy(
            sc,
            pos=bolt_pos,
            scale=0.92,
            yaw=0.60,
            pose="push_operate",
            emotion="curious",
            t=t,
            look_yaw=0.22 + 0.10 * anticipation,
            look_pitch=-0.10,
            lean_forward=0.04 + 0.06 * anticipation,
            squash=-0.05 * anticipation,
            arm_energy=1.10,
            visor_gaze=(0.76, -0.18),
            r_hand_target=anchors["push_handle"],
            hand_ik_weight=1.0,
        )
    elif t < 2.45:
        # Beat 2 (1.65-2.45s): explosive 5ms startle recoil hop with elastic landing settle!
        dt = t - t_hit
        hop_f = max(0.0, math.sin(min(1.0, dt / 0.46) * math.pi)) ** 1.25 if dt < 0.46 else 0.0
        recoil_f = spring_step(t, t_hit, duration=0.55, stiffness=16.0, damping=0.48)
        if dt < 0.08:
            sq = -0.15 * (dt / 0.08)
        elif dt < 0.46:
            sq = 0.16 * hop_f - 0.11 * (1.0 - hop_f)
        else:
            sq = -0.09 * impact_envelope(t, t_hit + 0.46, attack_s=0.04, decay_s=0.28)
        blend_p = clamp(dt / 0.34, 0.0, 1.0)
        ik_release = max(0.0, 1.0 - dt / 0.12)
        bolt_pos = (-1.20 - recoil_f * 0.24, -0.58, 0.18 + recoil_f * 0.32)
        add_crash_test_dummy(
            sc,
            pos=bolt_pos,
            scale=_lerp(0.92, 0.90, blend_p),
            yaw=_lerp(0.60, 0.42, blend_p),
            pose="push_operate",
            pose_to="double_take",
            pose_blend=blend_p,
            emotion="shock",
            t=t,
            look_yaw=0.26,
            look_pitch=-0.03,
            squash=sq,
            hop_y=hop_f * 0.22,
            arm_energy=1.25,
            visor_gaze=(0.76, -0.10),
            r_hand_target=anchors["push_handle"],
            hand_ik_weight=ik_release,
        )
    else:
        # Beat 3 (2.45-4.60s): lively recovery — lowers hands, leans curiously & marvels at intact probe with clean clearance!
        rec_p = smootherstep(2.45, 3.30, t)
        t_insp = max(0.0, t - 3.20)
        curious_nod = math.sin(t_insp * 3.4) * 0.07
        curious_lean = 0.08 * rec_p + math.sin(t_insp * 2.4) * 0.045
        bolt_pos = (_lerp(-1.44, -1.42, rec_p), -0.58, _lerp(0.50, 0.44, rec_p))
        add_crash_test_dummy(
            sc,
            pos=bolt_pos,
            scale=0.90,
            yaw=_lerp(0.42, 0.48, rec_p),
            pose="double_take",
            pose_to="explain",
            pose_blend=rec_p,
            emotion="shock" if t < 2.85 else "curious",
            t=t,
            look_yaw=_lerp(0.26, 0.34, rec_p) + curious_nod,
            look_pitch=_lerp(-0.03, -0.18, rec_p) + math.sin(t_insp * 2.8) * 0.04,
            lean_forward=curious_lean,
            lean_side=math.sin(t_insp * 2.1) * 0.04 * rec_p,
            arm_energy=1.25,
            visor_gaze=(0.78, _lerp(-0.10, -0.26, rec_p) + math.sin(t_insp * 3.2) * 0.06),
        )

    z_bolt = cam.depth_of((bolt_pos[0], -0.10, bolt_pos[2]))
    z_saw = cam.depth_of(anchors["throat"])
    focus_z = z_saw if t < 1.90 else _lerp(z_bolt, z_saw, pull_f)
    dof_s = _lerp(0.22, 0.86, smootherstep(1.90, 2.75, t))

    bgr = sc.render_to_bgr(
        bg_bgr,
        focus_depth=focus_z,
        dof_strength=dof_s,
        dof_range=1.22,
        dof_bokeh_boost=0.40,
        vignette=0.20,
        depth_haze=0.12,
    )
    img = Image.fromarray(cv2.cvtColor(bgr, cv2.COLOR_BGR2RGB))
    draw = ImageDraw.Draw(img)

    draw_top_hook(draw, "4,000 RPM SAW — STOPS IN 5 MS!", brand, palette, repo_root=REPO_ROOT)

    if t < 1.55:
        p_lbl = spring_step(t, 0.20, duration=0.42, stiffness=18.0, damping=0.50)
        tu, tv, _, _ = cam.project_point(anchors["blade_top"])
        draw_anchored_label(draw, "4,000 RPM CARBIDE BLADE", 515, 535, AMBER, font_bold, size=30, anchor_pt=(int(tu), int(tv)), anim_p=p_lbl)
    elif t >= 1.72:
        p_lbl = spring_step(t, 1.72, duration=0.42, stiffness=20.0, damping=0.46)
        tu, tv, _, _ = cam.project_point(anchors["throat"])
        draw_anchored_label(draw, "DROPPED IN 0.005 SEC!", 515, 535, EMERALD, font_bold, size=32, anchor_pt=(int(tu), int(tv)), anim_p=p_lbl)
        if t >= 2.65:
            p2 = spring_step(t, 2.65, duration=0.42, stiffness=18.0, damping=0.50)
            pu, pv, _, _ = cam.project_point(anchors["probe_tip"])
            # Cleanly BELOW the cabinet base in open dark floor space!
            draw_anchored_label(draw, "PROBE UNSCRATCHED", 545, 1315, CYAN, font_bold, size=30, anchor_pt=(int(pu), int(pv)), anim_p=p2)

    return img


def _render_shot2(
    t_rel: float,
    bg_bgr: np.ndarray,
    brand: BrandConfig,
    palette: Palette,
    font_bold: str,
    font_black: str,
) -> Image.Image:
    """SHOT 2 (4.6-9.8s): BOLT Physically Heaves Open Cutaway Tabletop (2-Bone IK) + Synchronized Dolly-Rack + Spring-Needle Gauge."""
    # Give BOLT 0.24s anticipation crouch gripping the handle before heaving the cast-iron tabletop open!
    lift_u = clamp((t_rel - 0.24) / 1.02, 0.0, 1.0)
    table_lift = anticipate_overshoot(lift_u, anticipate=0.06, overshoot=0.11)

    # Raised vertical framing (cy_offset=-195) lifts BOLT & Saw into upper 2/3, leaving 80px+ open floor
    # strictly above the r=130 SPRING LOAD gauge (H-11 / D-03), while keeping BOLT 100% uncropped!
    rack_f = smootherstep(1.85, 3.35, t_rel)
    eye = (
        _lerp(-0.48, -0.12, rack_f),
        _lerp(0.14, 0.08, rack_f),
        _lerp(6.86, 6.36, rack_f),
    )
    tgt = (
        _lerp(-0.14, 0.04, rack_f),
        _lerp(-0.36, -0.44, rack_f),
        _lerp(0.08, 0.0, rack_f),
    )
    cam = make_cinema_camera(
        eye,
        tgt,
        t_rel + 4.6,
        fov_deg=41.0,
        width=W,
        height=H,
        cy_offset=-195.0,
        drift_amp=(0.032, 0.018, 0.022),
        drift_seed=2.1,
    )
    sc = Scene3D(cam)
    sc.add_floor_grid(y_level=-1.68, span=10.0, step=1.0, rgb=(30, 66, 118), t=t_rel + 4.6, particles=True)

    saw_origin = (0.48, -0.28, 0.0)
    blade_angle = t_rel * 2.85
    fuse_heat = smootherstep(1.30, 3.20, t_rel) * 0.72
    anchors = _add_table_saw_assembly(
        sc,
        saw_origin,
        blade_angle=blade_angle,
        blade_drop=0.0,
        spin_intensity=0.42,
        glow_3v=0.45 + 0.25 * math.sin(t_rel * 5.0),
        table_lift=table_lift,
        show_cabinet_shell=True,
        show_table_top=True,
        pawl_engage=0.04 * math.sin(t_rel * 8.0) ** 2,
        fuse_intact=True,
        fuse_heat=fuse_heat,
        show_probe=False,
        yaw=-0.20,
        scale=1.02,
    )

    sc.add_energy_pulse_3d(
        [anchors["sensor"], anchors["blade_center"], anchors["fuse"]],
        t_phase=t_rel * 1.15,
        rgb=CYAN,
        width=6,
        count=3,
        bloom=True,
    )

    # Interactive Cutaway Heave + Lively Multi-Beat Acting (ZERO blade clipping: >= 0.45u clearance left of carbide teeth!):
    # 0.00-1.25s: crouch & heave tabletop lid open via 2-bone IK
    # 1.25-2.30s: release lid cleanly, step clear & transition inspect_lean -> explain (gesturing to 3V sensor)
    # 2.30-5.20s: transition explain -> excited_point with lively gaze/body sweep tracking sensor -> fuse -> brake pawl!
    step_back = smootherstep(1.20, 1.85, t_rel)
    ik_w = 1.0 if t_rel < 1.18 else max(0.0, 1.0 - (t_rel - 1.18) / 0.36)
    if t_rel < 0.26:
        sq_lift = -0.13 * smootherstep(0.0, 0.22, t_rel)
        hop_lift = 0.0
    elif t_rel < 1.24:
        up_p = smootherstep(0.26, 0.88, t_rel)
        sq_lift = _lerp(-0.13, 0.13, up_p) * (1.0 - 0.55 * smootherstep(0.95, 1.24, t_rel))
        hop_lift = 0.06 * math.sin(clamp((t_rel - 0.35) / 0.85, 0.0, 1.0) * math.pi)
    else:
        sq_lift = -0.06 * impact_envelope(t_rel, 1.24, attack_s=0.05, decay_s=0.28)
        hop_lift = 0.0

    bolt_pos2 = (_lerp(-1.46, -1.50, step_back), -0.60, _lerp(0.26, 0.38, step_back))
    if t_rel < 2.25:
        pose_b = smootherstep(1.30, 2.20, t_rel)
        gaze_x = _lerp(0.62, 0.84, smootherstep(1.25, 2.15, t_rel))
        gaze_y = _lerp(-0.08, 0.30, smootherstep(0.25, 0.95, t_rel)) * (1.0 - step_back) + (-0.18) * step_back
        add_crash_test_dummy(
            sc,
            pos=bolt_pos2,
            scale=_lerp(0.84, 0.81, step_back),
            yaw=_lerp(0.56, 0.44, step_back),
            pose="inspect_lean",
            pose_to="explain",
            pose_blend=pose_b,
            emotion="brace" if t_rel < 0.95 else "curious",
            t=t_rel + 4.6,
            look_yaw=_lerp(0.22, 0.32, pose_b),
            look_pitch=_lerp(0.14 * smootherstep(0.35, 1.0, t_rel), -0.14, step_back),
            squash=sq_lift,
            hop_y=hop_lift,
            arm_energy=1.25,
            visor_gaze=(gaze_x, gaze_y),
            r_hand_target=anchors["lid_lift_handle"],
            hand_ik_weight=ik_w,
        )
    else:
        pt_b = smootherstep(2.25, 3.10, t_rel)
        t_pt = max(0.0, t_rel - 2.25)
        track_p = smootherstep(2.65, 4.45, t_rel)
        add_crash_test_dummy(
            sc,
            pos=(bolt_pos2[0] + math.sin(t_pt * 2.2) * 0.03, bolt_pos2[1], bolt_pos2[2]),
            scale=0.81,
            yaw=0.44 - 0.06 * track_p,
            pose="explain",
            pose_to="excited_point",
            pose_blend=pt_b,
            emotion="curious" if t_rel < 2.65 else "excited",
            t=t_rel + 4.6,
            look_yaw=0.32 + 0.14 * track_p + math.sin(t_pt * 3.2) * 0.05,
            look_pitch=-0.14 - 0.06 * track_p + math.sin(t_pt * 4.4) * 0.04,
            lean_forward=0.04 * math.sin(t_pt * 2.6),
            lean_side=-0.04 * track_p + math.sin(t_pt * 2.1) * 0.04,
            arm_energy=1.35,
            visor_gaze=(_lerp(0.84, 0.92, track_p), _lerp(-0.18, -0.28, track_p) + math.sin(t_pt * 3.8) * 0.05),
        )

    # Smooth 3-stage Cinema Rack Focus: sharp on BOLT lifting the tabletop -> glides to 3V sensor -> racks to brake pawl!
    z_lift = cam.depth_of((bolt_pos2[0] + 0.35, 0.15, bolt_pos2[2]))
    z_sensor = cam.depth_of(anchors["sensor"])
    z_pawl = cam.depth_of(anchors["pawl"])
    lift_to_sensor = smootherstep(0.95, 1.65, t_rel)
    focus_z = _lerp(_lerp(z_lift, z_sensor, lift_to_sensor), z_pawl, rack_f)
    dof_s2 = _lerp(0.42, 0.86, smootherstep(0.95, 1.85, t_rel))
    bgr = sc.render_to_bgr(
        bg_bgr,
        focus_depth=focus_z,
        dof_strength=dof_s2,
        dof_range=1.22,
        dof_bokeh_boost=0.40,
        vignette=0.22,
        depth_haze=0.13,
    )
    img = Image.fromarray(cv2.cvtColor(bgr, cv2.COLOR_BGR2RGB))
    draw = ImageDraw.Draw(img)

    draw_chapter_plaque(draw, "WHAT'S INSIDE?", palette, font_black, step_num=2)
    draw_telemetry_speed_bar(
        draw,
        "CUTAWAY",
        clamp((t_rel + 4.6) / DURATION_S, 0.0, 1.0),
        "TRIGGER",
        "3V SIGNAL",
        palette,
        font_bold,
        font_black,
        is_slowmo=False,
        status="info",
        current_step=2,
        total_steps=3,
    )

    # Reveal cutaway callouts strictly AFTER BOLT finishes lifting the tabletop open!
    if t_rel >= 1.30:
        p_s = spring_step(t_rel, 1.30, duration=0.45, stiffness=18.0, damping=0.48)
        su, sv, _, _ = cam.project_point(anchors["sensor"])
        draw_anchored_label(draw, "3V CAPACITIVE SENSOR", 495, 495, CYAN, font_bold, size=27, anchor_pt=(int(su), int(sv)), anim_p=p_s)

    if t_rel >= 1.85:
        p_f = spring_step(t_rel, 1.85, duration=0.45, stiffness=18.0, damping=0.46)
        fu, fv, _, _ = cam.project_point(anchors["fuse"])
        draw_anchored_label(draw, "0.2 MS FUSE WIRE", 745, 565, AMBER, font_bold, size=27, anchor_pt=(int(fu), int(fv)), anim_p=p_f)

    if t_rel >= 2.65:
        p_p = spring_step(t_rel, 2.65, duration=0.45, stiffness=20.0, damping=0.45)
        pu, pv, _, _ = cam.project_point(anchors["pawl"])
        draw_anchored_label(draw, "ALUMINUM BRAKE PAWL", 610, 1020, EMERALD, font_bold, size=28, anchor_pt=(int(pu), int(pv)), anim_p=p_p)

    # Large mobile-legible gauge (r=130, cy=1225 strictly above y=1380 & cleanly below BOLT/saw!)
    if t_rel >= 1.10:
        g_val = spring_needle_value(
            0.08,
            0.88,
            t_rel,
            t0=2.35,
            duration=0.85,
            stiffness=17.0,
            damping=0.42,
            jitter_amp=0.018 if t_rel > 2.4 else 0.008,
            jitter_freq=32.0,
        )
        load_lbs = int(round(_lerp(15, 220, g_val)))
        draw_pressure_gauge(
            draw,
            cx=250,
            cy=1225,
            radius=130,
            value_0_to_1=g_val,
            label="SPRING LOAD",
            reading=f"{load_lbs} LB",
            palette=palette,
            font_path=font_bold,
        )

    return img


def _render_shot3(
    t_rel: float,
    bg_bgr: np.ndarray,
    brand: BrandConfig,
    palette: Palette,
    font_bold: str,
    font_black: str,
) -> Image.Image:
    """SHOT 3 (9.8-14.0s): Clean X-Ray 0.05x Macro Fuse Snap -> Spring Brake Bite -> Uncluttered BOLT Celebrate Hop!"""
    t_fuse = 0.80
    t_slam = 1.25
    t_cel = 2.05

    cel_f = smootherstep(t_cel, t_cel + 1.15, t_rel)
    eye = (
        _lerp(0.68, -0.34, cel_f),
        _lerp(-0.14, 0.20, cel_f),
        _lerp(4.25, 6.35, cel_f),
    )
    tgt = (
        _lerp(0.56, -0.20, cel_f),
        _lerp(-0.40, -0.22, cel_f),
        _lerp(0.0, 0.16, cel_f),
    )
    fov_punch = (
        -1.6 * impact_envelope(t_rel, t_fuse, attack_s=0.03, decay_s=0.28)
        - 3.0 * impact_envelope(t_rel, t_slam, attack_s=0.03, decay_s=0.40)
    )
    cam = make_cinema_camera(
        eye,
        tgt,
        t_rel + 9.8,
        fov_deg=39.5,
        width=W,
        height=H,
        cy_offset=-110.0,
        drift_amp=(0.028, 0.018, 0.022),
        drift_seed=5.7,
        impacts=[
            (t_fuse, 0.052, (0.25, 0.45, 0.35)),
            (t_slam, 0.115, (-0.55, 0.90, 0.50)),
        ],
        fov_punch=fov_punch,
    )
    sc = Scene3D(cam)
    sc.add_floor_grid(y_level=-1.68, span=10.0, step=1.0, rgb=(30, 68, 122), t=t_rel + 9.8, particles=True)

    fuse_intact = t_rel < t_fuse
    fuse_heat = smootherstep(0.10, t_fuse, t_rel) if fuse_intact else 1.0
    pawl_u = clamp((t_rel - t_fuse) / (t_slam - t_fuse), 0.0, 1.0)
    pawl_engage = anticipate_overshoot(pawl_u, anticipate=0.08, overshoot=0.14) if t_rel >= t_fuse else 0.0
    if t_rel < t_slam:
        blade_angle = t_rel * 3.30
        spin_i = 0.62
        blade_drop = 0.0
    else:
        blade_angle = t_slam * 3.30 + impact_impulse(t_rel, t_slam, duration=0.32, freq=44.0, decay=7.5) * 0.18
        spin_i = max(0.0, 0.62 * (1.0 - (t_rel - t_slam) / 0.09))
        blade_drop = spring_step(t_rel, t_slam + 0.08, duration=0.65, stiffness=16.0, damping=0.52)

    saw_origin = (0.58, -0.22, -0.05)
    anchors = _add_table_saw_assembly(
        sc,
        saw_origin,
        blade_angle=blade_angle,
        blade_drop=blade_drop,
        spin_intensity=spin_i,
        glow_3v=impact_envelope(t_rel, t_fuse, attack_s=0.04, decay_s=0.75),
        table_lift=0.0,
        show_cabinet_shell=False,
        show_table_top=False,
        pawl_engage=clamp(pawl_engage, 0.0, 1.12),
        fuse_intact=fuse_intact,
        fuse_heat=fuse_heat,
        show_probe=False,
        yaw=-0.12,
        scale=1.06,
    )

    if t_rel < t_fuse:
        sc.add_energy_pulse_3d([anchors["sensor"], anchors["fuse"]], t_phase=t_rel * 2.8, rgb=CYAN, width=7, count=3, bloom=True)
    else:
        df = t_rel - t_fuse
        if df < 0.45:
            sc.add_shockwave_ring_3d(anchors["fuse"], radius=0.08 + df * 1.45, rot=(0.0, -0.12, 0.0), rgb=CYAN, width=6, opacity=0.90 * (1.0 - df / 0.45), bloom=True)
            sc.add_spark_burst(anchors["fuse"], (0.0, 0.45, 0.85), t_local=df, count=14, spread=0.85, speed=2.2, rgb_tail=CYAN, seed=81)

    if t_rel >= t_slam:
        ds = t_rel - t_slam
        if ds < 0.65:
            p_s = 1.0 - ds / 0.65
            sc.add_shockwave_ring_3d(anchors["pawl"], radius=0.14 + ds * 2.15, rot=(0.0, -0.12, 0.0), rgb=AMBER, width=7, opacity=0.95 * p_s, bloom=True)
            sc.add_shockwave_ring_3d(anchors["pawl"], radius=0.08 + ds * 1.50, rot=(0.35, -0.12, 0.0), rgb=EMERALD, width=4, opacity=0.75 * p_s, bloom=True)
        if ds < 1.15:
            sc.add_spark_burst(
                anchors["pawl"],
                (-0.45, 0.72, 0.65),
                t_local=ds,
                count=28,
                spread=0.98,
                speed=3.0,
                rgb_core=(255, 252, 225),
                rgb_tail=AMBER,
                seed=97,
                bounce_y=-1.65,
            )

    held_probe_tip: tuple[float, float, float] | None = None
    # Keep tight X-ray macro 100% uncluttered (ZERO off-screen arm poking into left edge at 00:10!);
    # bring BOLT smoothly into frame from left as the camera pulls back into the victory reveal!
    if t_rel >= t_cel - 0.18:
        cb = smootherstep(t_cel - 0.18, t_cel + 0.48, t_rel)
        phase = (t_rel + 9.8) * 5.8
        hop_s = math.sin(phase)
        sq_hop = (0.12 * hop_s) if hop_s > 0 else (0.09 * hop_s)
        bx = _lerp(-1.95, -1.08, smootherstep(t_cel - 0.18, t_cel + 0.60, t_rel))
        bolt_pts = add_crash_test_dummy(
            sc,
            pos=(bx, -0.58, 0.62),
            scale=0.90,
            yaw=_lerp(0.46, 0.22, cb),
            pose="inspect_lean",
            pose_to="celebrate_hop",
            pose_blend=cb,
            emotion="excited",
            t=t_rel + 9.8,
            look_yaw=_lerp(0.28, 0.02, cb),
            squash=sq_hop * cb,
            arm_energy=1.30,
            visor_gaze=(_lerp(0.55, 0.0, cb), 0.10),
        )
        # Attach the unscratched orange calibration probe directly to BOLT's raised right hand!
        rh = np.array(bolt_pts["r_hand"], dtype=np.float32)
        p_axis = np.array([0.28, 0.94, 0.18], dtype=np.float32)
        p_axis = p_axis / float(np.linalg.norm(p_axis))
        p_bot = tuple((rh - p_axis * 0.14).tolist())
        p_top = tuple((rh + p_axis * 0.34).tolist())
        p_tip = tuple((rh + p_axis * 0.36).tolist())
        p_collar = tuple((rh - p_axis * 0.11).tolist())
        held_probe_tip = p_tip
        sc.add_capsule(p_bot, p_top, 0.078, 0.078, PROBE_ORANGE, metallic=0.28, segments=12)
        sc.add_sphere(p_tip, 0.078, PROBE_CAP, metallic=0.25)
        sc.add_cylinder(p_bot, p_collar, 0.090, 0.090, PUSH_YELLOW, segments=10, metallic=0.38)
        if cb > 0.65:
            glint_r = 0.13 + 0.03 * math.sin((t_rel + 9.8) * 9.0)
            sc.add_shockwave_ring_3d(
                p_tip,
                radius=glint_r,
                rot=(0.18, 0.22, 0.0),
                rgb=EMERALD,
                width=5,
                opacity=0.80 * clamp((cb - 0.65) / 0.35, 0.0, 1.0),
                bloom=True,
            )

    z_pawl = cam.depth_of(anchors["pawl"])
    z_bolt = cam.depth_of((-1.08, -0.10, 0.62))
    focus_z = _lerp(z_pawl, z_bolt, cel_f)
    bgr = sc.render_to_bgr(
        bg_bgr,
        focus_depth=focus_z,
        dof_strength=0.90,
        dof_range=1.18,
        dof_bokeh_boost=0.42,
        vignette=0.22,
        depth_haze=0.12,
    )
    img = Image.fromarray(cv2.cvtColor(bgr, cv2.COLOR_BGR2RGB))
    draw = ImageDraw.Draw(img)

    draw_chapter_plaque(
        draw,
        "SPRING FIRES BRAKE" if t_rel < t_slam else "BLADE LOCKED DEAD!",
        palette,
        font_black,
        step_num=3,
    )
    draw_telemetry_speed_bar(
        draw,
        "0.05X",
        clamp((t_rel + 9.8) / DURATION_S, 0.0, 1.0),
        "STOP TIME",
        "5.0 MS" if t_rel >= t_slam else "0.2 MS",
        palette,
        font_bold,
        font_black,
        is_slowmo=True,
        status="danger" if t_rel < t_slam else "safe",
        current_step=3,
        total_steps=3,
    )

    if t_slam + 0.12 <= t_rel < t_cel + 0.15:
        p_ok = spring_step(t_rel, t_slam + 0.12, duration=0.48, stiffness=20.0, damping=0.44)
        pu, pv, _, _ = cam.project_point(anchors["pawl"])
        draw_anchored_label(draw, "TEETH BITE ALUMINUM", 575, 530, AMBER, font_bold, size=30, anchor_pt=(int(pu), int(pv)), anim_p=p_ok)

    if t_rel >= t_cel + 0.25:
        p_win = spring_step(t_rel, t_cel + 0.25, duration=0.48, stiffness=18.0, damping=0.46)
        if held_probe_tip is not None:
            tu, tv, _, _ = cam.project_point(held_probe_tip)
            draw_anchored_label(draw, "INTACT PROBE — 0% CUT!", 755, 535, EMERALD, font_bold, size=29, anchor_pt=(int(tu), int(tv)), anim_p=p_win)
        draw_anchored_label(draw, "0.005 SEC — ZERO CUT!", 450, 1295, EMERALD, font_bold, size=34, anim_p=p_win)

    return img


def _render_frame_at(
    t: float,
    bg_bgr: np.ndarray,
    brand: BrandConfig,
    palette: Palette,
    font_bold: str,
    font_black: str,
) -> Image.Image:
    if t < 4.6:
        return _render_shot1(t, bg_bgr, brand, palette, font_bold, font_black)
    if t < 9.8:
        return _render_shot2(t - 4.6, bg_bgr, brand, palette, font_bold, font_black)
    return _render_shot3(t - 9.8, bg_bgr, brand, palette, font_bold, font_black)


def _synthesize_showcase_audio(wav_path: Path) -> None:
    """Synthesize continuous documentary bed + synchronized table saw whine, zap, 5ms slam, lift & victory chime."""
    sr = TARGET_SR
    n = int(round(DURATION_S * sr))
    bed = generate_ambient_bed(DURATION_S, bpm=108, mood="mechanical")
    if len(bed) < n:
        bed = np.pad(bed, ((0, n - len(bed)), (0, 0)))
    mix = bed[:n].astype(np.float32) * 0.42
    rng = np.random.default_rng(2026)

    def _add_mono(clip: np.ndarray, t_start: float, gain: float = 0.7, pan: float = 0.0) -> None:
        i0 = int(round(t_start * sr))
        i1 = min(n, i0 + len(clip))
        if i1 <= i0 or i0 < 0:
            return
        seg = clip[: i1 - i0].astype(np.float32) * gain
        gl = math.sqrt(0.5 * (1.0 - pan))
        gr = math.sqrt(0.5 * (1.0 + pan))
        mix[i0:i1, 0] += seg * gl
        mix[i0:i1, 1] += seg * gr

    # 1. Table saw 4,000 RPM electric motor hum + carbide tooth whine (0.00..1.66s, cuts dead on impact!)
    t_saw = np.arange(int(1.68 * sr), dtype=np.float32) / sr
    saw_env = np.minimum(1.0, t_saw / 0.12) * np.where(t_saw < 1.65, 1.0, np.maximum(0.0, 1.0 - (t_saw - 1.65) / 0.025))
    saw_tone = (
        0.45 * np.sin(2.0 * np.pi * 240.0 * t_saw)
        + 0.30 * np.sin(2.0 * np.pi * 720.0 * t_saw)
        + 0.20 * np.sin(2.0 * np.pi * 1440.0 * t_saw)
    ) * saw_env
    _add_mono(_lowpass_simple(saw_tone, sr, 2400.0), 0.0, gain=0.22, pan=0.15)

    # 2. Capacitive 3V electrical zap + metallic 5ms brake SLAM (1.65s)
    t_zap = np.arange(int(0.28 * sr), dtype=np.float32) / sr
    zap = np.sin(2.0 * np.pi * (1600.0 - 1100.0 * t_zap) * t_zap) * np.exp(-t_zap * 18.0)
    _add_mono(zap, 1.65, gain=0.38, pan=0.10)

    t_slam = np.arange(int(0.55 * sr), dtype=np.float32) / sr
    slam_thud = np.sin(2.0 * np.pi * (135.0 * np.exp(-t_slam * 11.0) + 42.0) * t_slam) * np.exp(-t_slam * 8.5)
    slam_metal = _bandpass_fft(rng.normal(0.0, 1.0, len(t_slam)).astype(np.float32), sr, 950.0, 4600.0) * np.exp(-t_slam * 14.0)
    _add_mono(slam_thud + 0.55 * slam_metal, 1.67, gain=0.72, pan=0.05)

    # 3. Pneumatic cutaway tabletop lift whoosh synced to BOLT's heave (4.84s)
    t_whoosh = np.arange(int(0.85 * sr), dtype=np.float32) / sr
    whoosh = _bandpass_fft(rng.normal(0.0, 1.0, len(t_whoosh)).astype(np.float32), sr, 260.0, 1400.0) * np.sin(np.pi * t_whoosh / 0.85) ** 1.4
    _add_mono(whoosh, 4.84, gain=0.45, pan=0.0)

    # 4. Slow-mo fuse wire snap (10.60s) + dramatic heavy spring brake bite (11.05s)
    _add_mono(zap, 10.60, gain=0.44, pan=0.0)
    t_big = np.arange(int(0.85 * sr), dtype=np.float32) / sr
    big_sub = np.sin(2.0 * np.pi * (115.0 * np.exp(-t_big * 7.5) + 36.0) * t_big) * np.exp(-t_big * 5.2)
    big_crunch = _bandpass_fft(rng.normal(0.0, 1.0, len(t_big)).astype(np.float32), sr, 800.0, 4200.0) * np.exp(-t_big * 10.5)
    _add_mono(big_sub + 0.60 * big_crunch, 11.05, gain=0.80, pan=0.0)

    # 5. Bright celebratory chord chime as BOLT hops holding saved probe (12.05s)
    t_ch = np.arange(int(1.2 * sr), dtype=np.float32) / sr
    chime = (
        0.45 * np.sin(2.0 * np.pi * 523.25 * t_ch)
        + 0.35 * np.sin(2.0 * np.pi * 659.25 * t_ch)
        + 0.30 * np.sin(2.0 * np.pi * 783.99 * t_ch)
    ) * np.minimum(1.0, t_ch / 0.03) * np.exp(-t_ch * 3.2)
    _add_mono(chime, 12.05, gain=0.28, pan=-0.10)

    peak = float(np.max(np.abs(mix))) + 1e-9
    mix = np.clip(mix * (0.78 / peak), -0.95, 0.95)
    pcm = (mix * 32767.0).astype(np.int16)
    with wave.open(str(wav_path), "wb") as wf:
        wf.setnchannels(2)
        wf.setsampwidth(2)
        wf.setframerate(sr)
        wf.writeframes(pcm.tobytes())


def _save_contact_sheet(
    frames_with_labels: list[tuple[str, Image.Image]],
    out_path: Path,
    title: str = "ENGINE v4.2 SCULPTED TORSO BOLT v5.2 + FLUID MOTION — SAWSTOP (ep22A)",
) -> None:
    cols, rows = 3, 2
    tw, th = 360, 640
    pad = 18
    hdr = 72
    sheet = Image.new("RGB", (cols * tw + (cols + 1) * pad, hdr + rows * th + (rows + 1) * pad), (9, 14, 24))
    draw = ImageDraw.Draw(sheet)
    fh = load_font(str(REPO_ROOT / "assets/fonts/Montserrat-Black.ttf"), 24)
    fs = load_font(str(REPO_ROOT / "assets/fonts/Montserrat-ExtraBold.ttf"), 17)
    draw.text((pad, 22), title, fill=CYAN, font=fh)
    for idx, (lbl, im) in enumerate(frames_with_labels[: cols * rows]):
        r, c = divmod(idx, cols)
        x0 = pad + c * (tw + pad)
        y0 = hdr + pad + r * (th + pad)
        sheet.paste(im.resize((tw, th), Image.Resampling.LANCZOS), (x0, y0))
        draw.rectangle([x0, y0, x0 + tw, y0 + th], outline=(46, 130, 190), width=2)
        draw.rectangle([x0 + 6, y0 + 6, x0 + tw - 6, y0 + 36], fill=(10, 18, 32))
        draw.text((x0 + 12, y0 + 11), lbl, fill=(240, 248, 255), font=fs)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    sheet.save(out_path, optimize=True)


def _save_face_closeup_audit(palette: Palette, out_path: Path) -> None:
    """Render 2x4 studio close-up audit of BOLT's 3D curved smoked-glass visor & sculpted torso across emotions & 3D turns."""
    pw, ph = 340, 340
    bg_small = cv2.cvtColor(np.asarray(build_stage_background(pw, ph, palette, spot_cy=0.50)), cv2.COLOR_RGB2BGR)
    specs = [
        ("CURIOUS (+18°)", "curious", 0.30, 0.0, (0.20, 0.0)),
        ("SHOCK (+18°)", "shock", 0.30, 0.0, (0.0, 0.0)),
        ("BRACE (+18°)", "brace", 0.30, 0.0, (0.0, 0.0)),
        ("EXCITED (+18°)", "excited", 0.30, 0.0, (0.0, 0.0)),
        ("3D TURN LEFT (-34°)", "engineer", -0.60, 0.0, (-0.35, 0.0)),
        ("3D FRONT (0°)", "engineer", 0.0, 0.0, (0.0, 0.0)),
        ("3D TURN RIGHT (+34°)", "curious", 0.60, 0.0, (0.35, 0.0)),
        ("3D LOOK UP (+22°)", "excited", 0.28, 0.26, (0.15, 0.35)),
    ]
    cols, rows = 4, 2
    pad, hdr = 16, 64
    sheet = Image.new("RGB", (cols * pw + (cols + 1) * pad, hdr + rows * ph + (rows + 1) * pad), (9, 14, 24))
    draw = ImageDraw.Draw(sheet)
    fh = load_font(str(REPO_ROOT / "assets/fonts/Montserrat-Black.ttf"), 24)
    fs = load_font(str(REPO_ROOT / "assets/fonts/Montserrat-ExtraBold.ttf"), 16)
    draw.text((pad, 18), "BOLT v5.2 — SCULPTED 3D TORSO, CURVED VISOR & EAR-PODS AUDIT", fill=CYAN, font=fh)
    cam = Camera3D(eye=(0.0, 0.85, 2.55), target=(0.0, 0.80, 0.0), fov_deg=34.0, width=pw, height=ph, cy_offset=0.0)
    for idx, (lbl, emo, hy, hp, vg) in enumerate(specs):
        sc = Scene3D(cam)
        add_crash_test_dummy(
            sc,
            pos=(0.0, -0.42, 0.0),
            scale=1.0,
            yaw=hy * 0.55,
            pose="explain",
            emotion=emo,
            t=0.75,
            show_legs=False,
            ground_shadow=False,
            look_yaw=hy * 0.45,
            look_pitch=hp,
            visor_gaze=vg,
        )
        bgr = sc.render_to_bgr(bg_small, vignette=0.18)
        im = Image.fromarray(cv2.cvtColor(bgr, cv2.COLOR_BGR2RGB))
        r, c = divmod(idx, cols)
        x0 = pad + c * (pw + pad)
        y0 = hdr + pad + r * (ph + pad)
        sheet.paste(im, (x0, y0))
        draw.rectangle([x0, y0, x0 + pw, y0 + ph], outline=(46, 130, 190), width=2)
        draw.rectangle([x0 + 6, y0 + 6, x0 + pw - 6, y0 + 34], fill=(10, 18, 32))
        draw.text((x0 + 12, y0 + 10), lbl, fill=(240, 248, 255), font=fs)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    sheet.save(out_path, optimize=True)


def main() -> None:
    parser = argparse.ArgumentParser(description="Render Engine v4.2 Sculpted Torso BOLT v5.2 + Fluid Motion Test Video.")
    parser.add_argument("--preview-only", action="store_true", help="Render 6-panel contact sheet + face & transition audits (~8s).")
    args = parser.parse_args()

    brand = BrandConfig.load(REPO_ROOT / "brand.json")
    palette = Palette.from_brand(brand)
    font_bold = str(REPO_ROOT / "assets/fonts/Montserrat-ExtraBold.ttf")
    font_black = str(REPO_ROOT / "assets/fonts/Montserrat-Black.ttf")
    bg_rgb = np.asarray(build_stage_background(W, H, palette))
    bg_bgr = cv2.cvtColor(bg_rgb, cv2.COLOR_RGB2BGR)

    sheet_path = REPO_ROOT / "docs/reviews/contact_sheet_fluid_motion_test.png"
    sample_specs = [
        ("t=0.0s • FRAME 0: BOLT PUSHES", 0.0),
        ("t=1.82s • 5MS SLAM + HOP", 1.82),
        ("t=5.45s • BOLT LIFTS CUTAWAY", 5.45),
        ("t=8.60s • POINT CLEAR + GAUGE", 8.60),
        ("t=10.40s • CLEAN MACRO SPIN", 10.40),
        ("t=13.0s • HOLDS SAVED PROBE", 13.0),
    ]

    if args.preview_only:
        t0 = time.perf_counter()
        panels: list[tuple[str, Image.Image]] = []
        for lbl, ts in sample_specs:
            im = _render_frame_at(ts, bg_bgr, brand, palette, font_bold, font_black)
            if ts == 0.0:
                gray = cv2.cvtColor(np.asarray(im), cv2.COLOR_RGB2GRAY)
                hero = gray[int(H * 0.27) : int(H * 0.71), int(W * 0.13) : int(W * 0.87)]
                lap = float(cv2.Laplacian(hero, cv2.CV_64F).var())
                print(f"FRAME0_HERO_LAP_VAR={lap:.1f}")
            panels.append((lbl, im))
        _save_contact_sheet(panels, sheet_path)

        # Also render close-up face visor audit + rig/clearance/blade-drop audit strip!
        face_audit_path = REPO_ROOT / "docs/reviews/bolt_face_closeup_audit.png"
        _save_face_closeup_audit(palette, face_audit_path)

        trans_path = REPO_ROOT / "docs/reviews/bolt_arm_transitions_audit.png"
        trans_specs = [
            ("t=1.74s • RECOIL + IK REL", 1.74),
            ("t=3.00s • BEAT 3 + DROP", 3.00),
            ("t=5.45s • MID HEAVE", 5.45),
            ("t=8.85s • POINT CLEARANCE", 8.85),
            ("t=10.30s • CLEAN MACRO", 10.30),
            ("t=13.00s • WELDED HOP", 13.00),
        ]
        trans_panels = [(lbl, _render_frame_at(ts, bg_bgr, brand, palette, font_bold, font_black)) for lbl, ts in trans_specs]
        _save_contact_sheet(trans_panels, trans_path, title="BOLT v5.2 — SCULPTED TORSO, BLADE DROP & ZERO-CLIP AUDIT")

        print(f"Saved preview contact sheet + face/arm audits in {time.perf_counter() - t0:.2f}s")
        return

    mp4_path = REPO_ROOT / "docs/reviews/test_fluid_motion_ep22_demo.mp4"
    mp4_path.parent.mkdir(parents=True, exist_ok=True)
    import imageio_ffmpeg

    ffmpeg_exe = imageio_ffmpeg.get_ffmpeg_exe()
    t0 = time.perf_counter()

    with tempfile.TemporaryDirectory() as tmpdir:
        tmp = Path(tmpdir)
        raw_wav = tmp / "audio_raw.wav"
        raw_mp4 = tmp / "video_raw.mp4"
        _synthesize_showcase_audio(raw_wav)

        cmd = [
            ffmpeg_exe,
            "-y",
            "-f",
            "rawvideo",
            "-vcodec",
            "rawvideo",
            "-pix_fmt",
            "rgb24",
            "-s",
            f"{W}x{H}",
            "-r",
            str(FPS),
            "-i",
            "-",
            "-i",
            str(raw_wav),
            "-c:v",
            "libx264",
            "-preset",
            "medium",
            "-crf",
            "19",
            "-pix_fmt",
            "yuv420p",
            "-movflags",
            "+faststart",
            "-c:a",
            "aac",
            "-b:a",
            "192k",
            "-ar",
            "48000",
            "-ac",
            "2",
            "-af",
            "loudnorm=I=-14.5:LRA=4:TP=-1.6,alimiter=limit=-1.6dB:level=disabled:attack=5:release=50",
            "-shortest",
            str(raw_mp4),
        ]
        proc = subprocess.Popen(cmd, stdin=subprocess.PIPE, stderr=subprocess.PIPE)
        assert proc.stdin is not None
        sample_indices = {int(round(ts * FPS)): lbl for lbl, ts in sample_specs}
        captured: dict[int, tuple[str, Image.Image]] = {}

        for fidx in range(TOTAL_FRAMES):
            t_cur = fidx / float(FPS)
            im = _render_frame_at(t_cur, bg_bgr, brand, palette, font_bold, font_black)
            if fidx in sample_indices:
                captured[fidx] = (sample_indices[fidx], im.copy())
            proc.stdin.write(im.tobytes())
            if (fidx + 1) % 60 == 0 or fidx == TOTAL_FRAMES - 1:
                elapsed = time.perf_counter() - t0
                fps_rate = (fidx + 1) / max(1e-6, elapsed)
                print(f"[{fidx + 1:3d}/{TOTAL_FRAMES}] t={t_cur:5.2f}s | {fps_rate:.2f} fps | elapsed={elapsed:.1f}s", flush=True)

        proc.stdin.close()
        stderr = proc.stderr.read().decode("utf-8", errors="replace") if proc.stderr else ""
        rc = proc.wait()
        if rc != 0:
            raise RuntimeError(f"FFmpeg encode failed ({rc}): {stderr[-800:]}")
        mp4_path.write_bytes(raw_mp4.read_bytes())

        ordered = [captured[int(round(ts * FPS))] for _, ts in sample_specs if int(round(ts * FPS)) in captured]
        _save_contact_sheet(ordered, sheet_path)

    total_s = time.perf_counter() - t0
    size_mb = mp4_path.stat().st_size / (1024 * 1024)
    print(f"DONE: {mp4_path} ({size_mb:.2f} MB) + {sheet_path} in {total_s:.1f}s ({TOTAL_FRAMES / total_s:.2f} fps)")


if __name__ == "__main__":
    main()
