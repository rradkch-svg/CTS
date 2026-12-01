#!/usr/bin/env python3
"""Cinema Graphics + True Depth-Map Rack Focus Showcase Test Video (ep16A: Semi-Truck Air Brakes).

Renders a 14-second (420-frame, 1080x1920, 30 fps) visual quality & Rack Focus test reel
with synchronized procedural mechanical SFX + ambient documentary bed, plus a 6-panel
review contact sheet for approval BEFORE producing full episodes ep16-ep21.

Outputs (NOT registered in publish_queue.json):
  - docs/reviews/test_rack_focus_ep16_demo.mp4
  - docs/reviews/contact_sheet_rack_focus_test.png
"""

from __future__ import annotations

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
from cts_factory.engine.primitives import (
    draw_anchored_label,
    draw_chapter_plaque,
    draw_pressure_gauge,
    draw_telemetry_speed_bar,
    draw_top_hook,
    load_font,
)
from cts_factory.engine.projection import clamp, ease_out_cubic
from cts_factory.engine.renderer3d import Camera3D, Scene3D, rot_matrix

# Industrial PBR Color Palette (Semi-Truck Air Brakes)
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
CYAN = (0, 212, 255)
EMERALD = (46, 229, 139)
DANGER = (255, 46, 76)
AMBER = (255, 176, 32)

W, H, FPS = 1080, 1920, 30
DURATION_S = 14.0
TOTAL_FRAMES = int(round(DURATION_S * FPS))


def _smoothstep(edge0: float, edge1: float, x: float) -> float:
    t = clamp((x - edge0) / max(1e-6, edge1 - edge0), 0.0, 1.0)
    return t * t * (3.0 - 2.0 * t)


def _lerp(a: float, b: float, t: float) -> float:
    return a + (b - a) * t


def _draw_focus_lens_badge(
    draw: ImageDraw.ImageDraw,
    target_label: str,
    focus_m: float,
    is_pulling: bool,
    palette: Palette,
    font_bold: str,
    font_black: str,
    y0: int = 404,
) -> None:
    """Compact cinema camera focus-distance indicator strictly inside safe zone (x <= 852)."""
    bx0, by0 = 60, y0
    f_val = load_font(font_black, 24)
    accent = palette.amber if is_pulling else palette.cyan
    tag = "RACK FOCUS" if is_pulling else "FOCUS LOCK"
    txt = f"{tag}  •  {target_label}  ({focus_m:.1f}m)"
    tw = int(draw.textlength(txt, font=f_val))
    bw = min(760, tw + 58)
    bh = 46
    draw.rounded_rectangle([bx0, by0, bx0 + bw, by0 + bh], radius=12, fill=(10, 18, 32), outline=accent, width=2)
    cx, cy = bx0 + 24, by0 + bh // 2
    draw.ellipse([cx - 9, cy - 9, cx + 9, cy + 9], outline=accent, width=2)
    draw.ellipse([cx - 4, cy - 4, cx + 4, cy + 4], fill=accent)
    draw.text((bx0 + 44, by0 + 9), txt, fill=(238, 246, 255), font=f_val)


def _add_truck_wheel_axle_assembly(
    sc: Scene3D,
    center: tuple[float, float, float],
    wheel_angle: float,
    locked_heat: float = 0.0,
    scale: float = 1.0,
    yaw: float = -0.58,
) -> None:
    """High-detail 3D semi-truck wheel, deep-dish chrome rim, 10 lug nuts, cast-iron brake drum, air chamber & chassis rail."""
    c = np.array(center, dtype=np.float32)
    R = rot_matrix(0.0, yaw, 0.0)
    s = scale

    def _w(lx: float, ly: float, lz: float) -> tuple[float, float, float]:
        return tuple((c + R @ np.array([lx * s, ly * s, lz * s], dtype=np.float32)).tolist())

    # Ground shadow under heavy truck axle
    sc.add_ground_shadow((center[0], center[1] - 1.36 * s, center[2]), 1.75 * s, 1.45 * s, opacity=0.64)

    # Heavy semi-truck steel C-channel chassis frame rail + suspension leaf spring above axle (instant semi-truck identity!)
    sc.add_box(_w(0.82, 0.92, -0.15), (0.28 * s, 0.36 * s, 3.10 * s), (36, 46, 62), rot=(0.0, yaw, 0.0), metallic=0.62, texture="cast_iron")
    sc.add_box(_w(0.82, 0.56, -0.05), (0.22 * s, 0.14 * s, 2.25 * s), STEEL_MID, rot=(0.0, yaw, 0.0), metallic=0.74, texture="brushed_steel")
    # Heavy rubber mudflap with yellow hazard reflector strip behind tire
    sc.add_box(_w(-0.14, -0.18, -1.52), (0.86 * s, 1.65 * s, 0.08 * s), (26, 30, 38), rot=(0.0, yaw, 0.0), metallic=0.12, texture="matte")
    sc.add_box(_w(-0.14, 0.52, -1.46), (0.78 * s, 0.14 * s, 0.04 * s), SPRING_GOLD, rot=(0.0, yaw, 0.0), metallic=0.25, emissive=0.25, texture="hazard_plate")

    # Heavy steel rear axle tube extending right
    sc.add_cylinder(_w(-0.15, 0.0, 0.0), _w(2.25, 0.0, 0.0), 0.24 * s, 0.24 * s, CAST_IRON_DARK, segments=18, metallic=0.64, texture="cast_iron")
    # Differential pumpkin housing on right
    sc.add_sphere(_w(1.75, 0.0, 0.0), 0.48 * s, CAST_IRON, metallic=0.68)
    sc.add_bolt_ring(_w(1.75, 0.0, 0.42), 0.30 * s, count=8, bolt_r=0.032 * s, bolt_len=0.08 * s, rot=(0.0, yaw, 0.0))

    # Twin-chamber steel air brake canister mounted on bracket behind axle
    sc.add_cylinder(_w(0.76, 0.34, 0.02), _w(0.76, 0.34, 0.46), 0.36 * s, 0.36 * s, CAST_IRON, segments=20, metallic=0.70, texture="cast_iron")
    sc.add_cylinder(_w(0.76, 0.34, 0.46), _w(0.76, 0.34, 0.88), 0.34 * s, 0.34 * s, STEEL_MID, segments=20, metallic=0.76)
    # Chrome clamp-band ring between service & parking chambers
    sc.add_torus(_w(0.76, 0.34, 0.46), 0.37 * s, 0.042 * s, RIM_CHROME, rot=(0.0, yaw, 0.0), major_segments=20, minor_segments=8, metallic=0.90)
    # Brass supply fitting on top of brake chamber
    sc.add_cylinder(_w(0.76, 0.66, 0.68), _w(0.76, 0.88, 0.68), 0.068 * s, 0.056 * s, BRASS, segments=8, metallic=0.88)

    # Ribbed cast-iron brake drum inboard of the tire (glows hot orange-amber when locked!)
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
        segments=22,
        metallic=0.68,
        emissive=locked_heat * 0.50,
        texture="cast_iron",
        bloom=(locked_heat > 0.30),
    )

    # Massive heavy-duty semi-truck tire (aligned along local X axis -> rotated ry = yaw + pi/2!)
    sc.add_torus(
        _w(-0.18, 0.0, 0.0),
        major_r=0.96 * s,
        minor_r=0.38 * s,
        rgb=TIRE_RUBBER,
        rot=(0.0, yaw + math.pi * 0.5, 0.0),
        major_segments=22,
        minor_segments=9,
        metallic=0.14,
        texture=None,
    )
    # Molded rubber tread lugs rotating around outer tire perimeter so wheel spin/lock is unmistakable!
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

    # Deep-dish polished steel semi-truck rim + hub + 10 chrome hex lug nuts facing camera 3/4!
    sc.add_cylinder(_w(-0.48, 0.0, 0.0), _w(-0.02, 0.0, 0.0), 0.64 * s, 0.66 * s, RIM_CHROME, segments=24, metallic=0.90)
    sc.add_cylinder(_w(-0.51, 0.0, 0.0), _w(-0.44, 0.0, 0.0), 0.54 * s, 0.58 * s, RIM_INNER, segments=22, metallic=0.72)
    sc.add_cylinder(_w(-0.66, 0.0, 0.0), _w(-0.44, 0.0, 0.0), 0.22 * s, 0.25 * s, CAST_IRON, segments=18, metallic=0.80)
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
    # 5 dark steel ventilation hand-holes on rim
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


def _render_shot1(t: float, bg_bgr: np.ndarray, brand: BrandConfig, palette: Palette, font_bold: str, font_black: str) -> Image.Image:
    """SHOT 1 (0.0-4.6s): Foreground BOLT + Snapping Red Air Line <-> Background Semi-Truck Dual Axle & Brake Drum."""
    # Gentle cinema handheld drift + impact micro-shake when hose snaps (1.6s) and wheel locks (3.25s)
    snap_t = max(0.0, t - 1.60)
    lock_t = max(0.0, t - 3.25)
    shake_x = 0.0
    shake_y = 0.0
    if 0.0 < snap_t < 0.35:
        amp = (1.0 - snap_t / 0.35) * 0.055
        shake_x += math.sin(t * 72.0) * amp
        shake_y += math.cos(t * 88.0) * amp
    if 0.0 < lock_t < 0.45:
        amp = (1.0 - lock_t / 0.45) * 0.075
        shake_x += math.sin(t * 64.0) * amp
        shake_y += math.cos(t * 78.0) * amp

    cam_x = _lerp(-1.25, -0.78, _smoothstep(0.0, 4.6, t)) + shake_x
    cam_y = _lerp(0.32, 0.55, _smoothstep(0.0, 4.6, t)) + shake_y
    cam_z = _lerp(6.9, 6.55, _smoothstep(0.0, 4.6, t))
    cam = Camera3D(eye=(cam_x, cam_y, cam_z), target=(-0.08, -0.22, -0.15), fov_deg=41.0, width=W, height=H, cy_offset=40.0)
    sc = Scene3D(cam)
    sc.add_floor_grid(y_level=-1.68, span=10.0, step=1.0, rgb=(34, 72, 126), t=t, particles=True)

    # --- BACKGROUND HERO (z = -1.95): Semi-Truck Rear Wheel, Brake Drum & Dual Air Chamber ---
    # Wheel spins rapidly until t=3.25s, then slams hard to a dead lock!
    if t < 3.25:
        wheel_angle = t * 5.2
    else:
        decel = ease_out_cubic(clamp((t - 3.25) / 0.28, 0.0, 1.0))
        wheel_angle = 3.25 * 5.2 + decel * 0.55
    locked_heat = _smoothstep(3.20, 3.65, t)
    wheel_center = (0.42, -0.28, -1.95)
    _add_truck_wheel_axle_assembly(sc, wheel_center, wheel_angle=wheel_angle, locked_heat=locked_heat, scale=1.02)

    # Metallic friction spark shower erupting from the locked brake drum at t >= 3.22s!
    if t >= 3.22:
        sc.add_spark_burst((0.88, -0.72, -1.55), (0.35, -0.15, 0.85), t_local=t - 3.22, count=22, spread=0.75, speed=2.8, seed=41)
        sc.add_spark_burst((0.88, 0.15, -1.50), (0.20, 0.65, 0.65), t_local=t - 3.22, count=14, spread=0.65, speed=2.3, seed=73)

    # --- FOREGROUND HERO (z = +2.25): Full Articulated BOLT + Bright Red High-Pressure Air Hose ---
    hose_snapped = t >= 1.60
    sep = ease_out_cubic(clamp((t - 1.60) / 0.35, 0.0, 1.0)) if hose_snapped else 0.0
    hose_coupler_pt = (-0.52, -0.26, 2.38)

    # Red air hose leading from left foreground to brass coupler, then back toward the truck's air chamber
    left_end = (-0.52 - 0.12 * sep, -0.26 - 0.10 * sep + math.sin(t * 36.0) * 0.05 * (1.0 - sep * 0.5) * (1.0 if hose_snapped else 0.0), 2.38 + 0.14 * sep)
    right_start = (-0.52 + 0.14 * sep, -0.26 + 0.06 * sep, 2.38 - 0.16 * sep)

    sc.add_tube_3d(
        [(-2.35, -1.30, 2.65), (-1.45, -0.68, 2.52), (-0.88, -0.34, 2.42), left_end],
        radius=0.068,
        rgb=HOSE_RED,
        segments=14,
        metallic=0.32,
    )
    # Brass quick-disconnect fitting on left half
    sc.add_cylinder(
        (left_end[0] - 0.16, left_end[1] - 0.02, left_end[2] + 0.02),
        left_end,
        0.095,
        0.088,
        BRASS,
        segments=8,
        metallic=0.88,
    )
    # Right half of air hose running cleanly down-right into the truck's brake chamber (never crossing over wheel hub!)
    sc.add_tube_3d(
        [right_start, (0.05, -0.58, 1.10), (0.82, -0.35, -0.35), (1.32, 0.28, -1.65)],
        radius=0.064,
        rgb=HOSE_RED,
        segments=12,
        metallic=0.32,
    )
    sc.add_cylinder(
        right_start,
        (right_start[0] + 0.16, right_start[1] - 0.04, right_start[2] - 0.08),
        0.095,
        0.088,
        BRASS,
        segments=8,
        metallic=0.88,
    )

    # Volumetric high-pressure compressed air blast + snap sparks from severed coupler!
    if hose_snapped:
        blast_age = t - 1.60
        fade_blast = clamp(1.0 - max(0.0, blast_age - 1.2) / 1.4, 0.0, 1.0)
        if fade_blast > 0.02:
            for pi in range(9):
                p_age = ((blast_age * 2.2 + pi * 0.13) % 1.0)
                mx = left_end[0] + 0.14 + p_age * (0.85 + (pi % 3) * 0.22)
                my = left_end[1] + math.sin(pi * 2.3 + t * 5.0) * 0.28 * p_age + 0.10 * p_age
                mz = left_end[2] - p_age * 0.18 + math.cos(pi * 1.9) * 0.14 * p_age
                sc.add_volumetric_mist(
                    (mx, my, mz),
                    radius=0.14 + p_age * 0.34,
                    rgb=(188, 240, 255),
                    opacity=0.36 * (1.0 - p_age * 0.82) * fade_blast,
                    bloom=(p_age < 0.35),
                )
        if blast_age < 0.65:
            sc.add_spark_burst(hose_coupler_pt, (0.6, 0.45, 0.3), t_local=blast_age, count=16, spread=0.95, speed=2.6, seed=11)

    # Full articulated BOLT standing on shop floor in foreground left (H-12 compliant: full legs!)
    bolt_pose = "brace_impact" if hose_snapped else "explain"
    bolt_emotion = "shock" if hose_snapped else "curious"
    bolt_recoil = -0.14 * ease_out_cubic(clamp(snap_t / 0.28, 0.0, 1.0)) if hose_snapped else 0.0
    bolt_pos = (-1.08 + bolt_recoil, -0.88, 2.22)
    add_crash_test_dummy(
        sc,
        pos=bolt_pos,
        scale=0.68,
        yaw=0.58,
        pose=bolt_pose,
        emotion=bolt_emotion,
        t=t,
        show_legs=True,
        ground_shadow=True,
    )

    # --- TRUE DEPTH-MAP RACK FOCUS CHOREOGRAPHY ---
    z_near = cam.depth_of(hose_coupler_pt)
    z_far = cam.depth_of((wheel_center[0], wheel_center[1], wheel_center[2] + 0.35))
    pull_f = _smoothstep(2.15, 3.05, t)
    focus_z = _lerp(z_near, z_far, pull_f)
    is_pulling = 0.04 < pull_f < 0.96

    bgr = sc.render_to_bgr(
        bg_bgr,
        focus_depth=focus_z,
        dof_strength=0.94,
        dof_range=1.35,
        dof_bokeh_boost=0.38,
        vignette=0.22,
        depth_haze=0.14,
    )
    img = Image.fromarray(cv2.cvtColor(bgr, cv2.COLOR_BGR2RGB))
    draw = ImageDraw.Draw(img)

    # Top Hook (frames 0..72 -> 0.0..2.4s)
    if t < 2.45:
        draw_top_hook(draw, "SNAP THIS HOSE — IT BRAKES", brand, palette, repo_root=REPO_ROOT)

    # Telemetry bar + Focus indicator
    psi = int(round(_lerp(120.0, 0.0, _smoothstep(1.60, 2.45, t))))
    status = "danger" if psi < 35 else "info"
    draw_telemetry_speed_bar(
        draw,
        "LIVE" if t < 3.2 else "LOCKED",
        clamp(t / DURATION_S, 0.0, 1.0),
        "AIR LINE",
        f"{psi} PSI",
        palette,
        font_bold,
        font_black,
        is_slowmo=(t >= 3.2),
        status=status,
        current_step=1,
        total_steps=3,
    )
    focus_lbl = "SNAPPED AIR LINE" if pull_f < 0.5 else "REAR BRAKE DRUM"
    _draw_focus_lens_badge(draw, focus_lbl, focus_z * 0.35, is_pulling, palette, font_bold, font_black, y0=(474 if t < 2.45 else 318))

    # Anchored 3D callout tracking whichever plane is IN FOCUS!
    if pull_f < 0.35:
        u, v, _, _ = cam.project_point(hose_coupler_pt)
        lbl = "LINE SNAPPED!" if hose_snapped else "120 PSI AIR LINE"
        col = DANGER if hose_snapped else CYAN
        draw_anchored_label(draw, lbl, int(u) + 190, int(v) - 175, col, font_black, size=32, anchor_pt=(int(u), int(v)))
    elif pull_f > 0.72:
        u, v, _, _ = cam.project_point((wheel_center[0] + 0.15, wheel_center[1] + 0.15, wheel_center[2] + 0.45))
        lbl = "DRUM LOCKED!" if t >= 3.25 else "BRAKE DRUM"
        col = EMERALD if t >= 3.25 else AMBER
        draw_anchored_label(draw, lbl, int(u) - 180, int(v) - 220, col, font_black, size=32, anchor_pt=(int(u), int(v)))

    return img


def _render_shot2(t: float, bg_bgr: np.ndarray, palette: Palette, font_bold: str, font_black: str) -> Image.Image:
    """SHOT 2 (4.6-9.2s): Oblique 3/4 3D Exploded Air-Brake Chamber ('WHAT'S INSIDE?') with Unobstructed 3-Plane Rack Focus."""
    lt = t - 4.6
    # Dramatic 3/4 oblique camera angle looking across an angled diagonal axis -> ZERO occlusion, 100% inside frame!
    orbit = _lerp(-0.56, -0.32, _smoothstep(0.0, 4.6, lt))
    cam_r = 8.45
    cam = Camera3D(
        eye=(math.sin(orbit) * cam_r, 1.30, math.cos(orbit) * cam_r),
        target=(0.10, -0.05, 0.0),
        fov_deg=41.0,
        width=W,
        height=H,
        cy_offset=65.0,
    )
    sc = Scene3D(cam)
    sc.add_floor_grid(y_level=-1.95, span=10.0, step=1.0, rgb=(34, 72, 126), t=t, particles=True)

    # Smooth exploded separation along angled 3/4 axis (Front-Right-Near -> Center-Mid -> Back-Left-Far!)
    ex = ease_out_cubic(clamp(lt / 1.05, 0.0, 1.0))
    # Assembly axis aligned at yaw = +0.46 rad so camera sees full side profile of coils AND strong depth stagger!
    ax_yaw = 0.46
    R_ax = rot_matrix(0.0, ax_yaw, 0.0)

    def _ax(z_off: float, lx: float = 0.0, ly: float = 0.0, lz: float = 0.0) -> tuple[float, float, float]:
        local = np.array([lx, ly, z_off + lz], dtype=np.float32)
        return tuple((R_ax @ local).tolist())

    front_z = 1.78 * ex
    mid_z = 0.0
    rear_z = -1.78 * ex
    front_pt = _ax(front_z)
    mid_pt = _ax(mid_z)
    rear_pt = _ax(rear_z)

    # Guide centerline laser rod connecting exploded stations
    sc.add_line_3d(front_pt, rear_pt, (56, 148, 205), width=2, bloom=False)

    # --- REAR STATION (far back-right): Rear Cast-Iron Chamber Cap + 8 Chrome Flange Bolts + Brass 120 PSI Air Port ---
    sc.add_ground_shadow((rear_pt[0], -1.94, rear_pt[2]), 0.95, 0.95, opacity=0.45)
    sc.add_cylinder(_ax(rear_z, 0, 0, -0.68), _ax(rear_z, 0, 0, 0.18), 0.86, 0.90, CAST_IRON, segments=22, metallic=0.68, texture="cast_iron")
    sc.add_torus(_ax(rear_z, 0, 0, 0.18), 0.91, 0.068, RIM_CHROME, rot=(0.0, ax_yaw, 0.0), major_segments=22, minor_segments=8, metallic=0.90)
    sc.add_bolt_ring(_ax(rear_z, 0, 0, 0.18), 0.78, count=8, bolt_r=0.052, bolt_len=0.14, rot=(0.0, ax_yaw, 0.0), rgb=RIM_CHROME, metallic=0.92)
    # Brass 120 PSI air inlet port + glowing cyan ring
    sc.add_cylinder(_ax(rear_z, 0, 0.80, -0.25), _ax(rear_z, 0, 1.24, -0.25), 0.13, 0.11, BRASS, segments=10, metallic=0.88)
    sc.add_torus(_ax(rear_z, 0, 1.24, -0.25), 0.13, 0.036, CYAN, rot=(math.pi * 0.5, ax_yaw, 0.0), major_segments=16, minor_segments=8, emissive=0.75, bloom=True)
    if lt > 2.5:
        for pi in range(4):
            ph = ((lt * 1.4 + pi * 0.25) % 1.0)
            sc.add_volumetric_mist(_ax(rear_z, 0, 1.58 - ph * 0.44, -0.25), 0.17 + 0.08 * (1.0 - ph), CYAN, opacity=0.38 * (1.0 - ph), bloom=True)

    # --- MIDDLE STATION (center HERO): GIANT 2,500-LB GOLDEN STEEL COIL SPRING (100% UNOBSTRUCTED!) ---
    sc.add_ground_shadow((mid_pt[0], -1.94, mid_pt[2]), 1.10, 1.10, opacity=0.54)
    # Rear spring retainer plate
    sc.add_cylinder(_ax(mid_z, 0, 0, -0.78), _ax(mid_z, 0, 0, -0.62), 0.76, 0.76, STEEL_MID, segments=22, metallic=0.82)
    # GIANT HEAVY-DUTY COIL SPRING (5 thick sculpted metallic gold-amber coils gleaming in 3/4 profile!)
    pulse = 0.05 * math.sin(lt * 5.0)
    sc.add_coil_spring(
        _ax(mid_z, 0, 0, -0.60),
        _ax(mid_z, 0, 0, 0.62 + pulse),
        coil_radius=0.56,
        wire_radius=0.115,
        turns=5,
        rgb=SPRING_GOLD,
        metallic=0.90,
    )
    # Polished central steel guide rod inside spring
    sc.add_cylinder(_ax(mid_z, 0, 0, -0.64), _ax(mid_z, 0, 0, 0.72), 0.11, 0.11, STEEL_BRIGHT, segments=14, metallic=0.92)
    # Slim machined diaphragm seal ring (placed at front end WITHOUT obscuring the coils from 3/4 side view!)
    sc.add_cylinder(_ax(mid_z, 0, 0, 0.62 + pulse), _ax(mid_z, 0, 0, 0.76 + pulse), 0.74, 0.70, CAST_IRON_DARK, segments=22, metallic=0.52)
    sc.add_torus(_ax(mid_z, 0, 0, 0.69 + pulse), 0.74, 0.055, HOSE_CYAN, rot=(0.0, ax_yaw, 0.0), major_segments=22, minor_segments=8, metallic=0.35, emissive=0.52, bloom=True)

    # --- FRONT STATION (near front-left): Pushrod + Brass S-Cam + Dual Curved Cast-Iron Brake Shoes ---
    sc.add_ground_shadow((front_pt[0], -1.94, front_pt[2]), 0.90, 0.90, opacity=0.45)
    sc.add_cylinder(_ax(front_z, 0, 0, -0.58), _ax(front_z, 0, 0, 0.14), 0.105, 0.105, STEEL_BRIGHT, segments=14, metallic=0.90)
    sc.add_cylinder(_ax(front_z, 0, 0, 0.04), _ax(front_z, 0, 0, 0.34), 0.23, 0.23, BRASS, segments=16, metallic=0.90)
    for side in (-1.0, 1.0):
        for seg_i in range(5):
            ang = -0.82 + seg_i * 0.41
            sx = side * math.cos(ang) * 0.64
            sy = math.sin(ang) * 0.64
            sc.add_box(_ax(front_z, sx, sy, 0.16), (0.14, 0.27, 0.34), STEEL_MID, rot=(0.0, ax_yaw, side * ang), metallic=0.78, texture="brushed_steel")
            lx = side * math.cos(ang) * 0.76
            ly = math.sin(ang) * 0.76
            sc.add_box(_ax(front_z, lx, ly, 0.16), (0.09, 0.26, 0.36), SHOE_LINING, rot=(0.0, ax_yaw, side * ang), metallic=0.18, texture="cast_iron")

    # --- 3-PLANE RACK FOCUS SWEEP: Front Shoes (0..1.5s) -> Hero Spring (1.5..3.0s) -> Rear Air Port (3.0..4.6s) ---
    z_front = cam.depth_of(front_pt)
    z_mid = cam.depth_of(mid_pt)
    z_rear = cam.depth_of(rear_pt)
    p1 = _smoothstep(1.30, 2.05, lt)
    p2 = _smoothstep(2.95, 3.65, lt)
    focus_z = _lerp(_lerp(z_front, z_mid, p1), z_rear, p2)
    is_pulling = (0.04 < p1 < 0.96) or (0.04 < p2 < 0.96)

    bgr = sc.render_to_bgr(
        bg_bgr,
        focus_depth=focus_z,
        dof_strength=0.95,
        dof_range=1.18,
        dof_bokeh_boost=0.38,
        vignette=0.24,
        depth_haze=0.14,
    )
    img = Image.fromarray(cv2.cvtColor(bgr, cv2.COLOR_BGR2RGB))
    draw = ImageDraw.Draw(img)

    # Chapter plaque ("WHAT'S INSIDE?" — strictly NO "EXPLODED VIEW"!)
    draw_chapter_plaque(draw, "WHAT'S INSIDE?", palette, font_black, step_num=2)
    draw_telemetry_speed_bar(
        draw,
        "CUTAWAY",
        clamp(t / DURATION_S, 0.0, 1.0),
        "SPRING FORCE",
        "2,500 LB",
        palette,
        font_bold,
        font_black,
        is_slowmo=False,
        status="attn",
        current_step=2,
        total_steps=3,
    )
    if p1 < 0.5:
        flbl = "BRAKE SHOES (NEAR)"
    elif p2 < 0.5:
        flbl = "2,500 LB SPRING (MID)"
    else:
        flbl = "120 PSI PORT (FAR)"
    _draw_focus_lens_badge(draw, flbl, focus_z * 0.35, is_pulling, palette, font_bold, font_black, y0=402)

    # Anchored label follows the exact plane currently in razor focus!
    if p1 < 0.35:
        u, v, _, _ = cam.project_point((front_pt[0] + 0.55, front_pt[1] + 0.45, front_pt[2]))
        draw_anchored_label(draw, "BRAKE SHOES", int(u) + 120, int(v) - 180, STEEL_BRIGHT, font_black, size=32, anchor_pt=(int(u), int(v)))
    elif p1 > 0.65 and p2 < 0.35:
        u, v, _, _ = cam.project_point((mid_pt[0], mid_pt[1] + 0.56, mid_pt[2]))
        draw_anchored_label(draw, "2,500 LB SPRING", int(u) - 140, int(v) - 210, AMBER, font_black, size=32, anchor_pt=(int(u), int(v)))
    elif p2 > 0.65:
        u, v, _, _ = cam.project_point((rear_pt[0], rear_pt[1] + 1.15, rear_pt[2] - 0.25))
        draw_anchored_label(draw, "120 PSI AIR PORT", int(u) - 180, int(v) - 140, CYAN, font_black, size=32, anchor_pt=(int(u), int(v)))

    return img


def _render_shot3(t: float, bg_bgr: np.ndarray, palette: Palette, font_bold: str, font_black: str) -> Image.Image:
    """SHOT 3 (9.2-14.0s): Animated 3D Cutaway Climax — 120 PSI Drops to 0 -> Giant Spring Fires -> Drum Locks with Sparks!"""
    lt = t - 9.2
    # Action timeline within Shot 3 (0.0..4.8s):
    # 0.0..1.35s: 120 PSI air holds giant spring compressed; drum spins fast in soft background bokeh.
    # 1.35s: Air line dumps -> 0 PSI mist blasts out, giant spring violently expands (1.35..2.45s)!
    # 1.85..2.65s: FAST ACTION RACK FOCUS sweeps from Chamber (near) -> Cutaway Brake Drum (far)!
    # 2.55s..4.8s: Brake shoes SLAM into drum wall -> camera shake + blooming sparks + FAIL-SAFE LOCKED!
    drop_f = _smoothstep(1.35, 2.05, lt)
    fire_f = ease_out_cubic(clamp((lt - 1.42) / 1.15, 0.0, 1.0))
    lock_t = max(0.0, lt - 2.52)

    shake_x, shake_y = 0.0, 0.0
    if 0.0 < lock_t < 0.52:
        amp = (1.0 - lock_t / 0.52) * 0.085
        shake_x = math.sin(lt * 76.0) * amp
        shake_y = math.cos(lt * 92.0) * amp

    cam = Camera3D(
        eye=(-2.25 + _lerp(0.0, 0.48, _smoothstep(1.6, 3.6, lt)) + shake_x, 0.72 + shake_y, 6.25),
        target=(0.15, -0.08, -0.35),
        fov_deg=41.0,
        width=W,
        height=H,
        cy_offset=65.0,
    )
    sc = Scene3D(cam)
    sc.add_floor_grid(y_level=-1.82, span=10.0, step=1.0, rgb=(34, 72, 126), t=t, particles=True)

    # --- NEAR-LEFT STATION (z ≈ +1.45): Cutaway Air-Brake Chamber + Compressed Air vs Giant Spring ---
    ch_x, ch_y, ch_z = -0.92, -0.08, 1.48
    sc.add_ground_shadow((ch_x, -1.80, ch_z), 1.15, 1.05, opacity=0.55)

    # Half-shell cutaway cast-iron chamber casing (back & bottom wall open toward camera so interior is crystal clear!)
    sc.add_box((ch_x, ch_y, ch_z - 0.62), (1.92, 1.38, 0.16), CAST_IRON, metallic=0.68, texture="cast_iron")
    sc.add_box((ch_x, ch_y - 0.68, ch_z - 0.12), (1.92, 0.14, 1.08), CAST_IRON_DARK, metallic=0.64, texture="cast_iron")
    sc.add_box((ch_x, ch_y + 0.68, ch_z - 0.12), (1.92, 0.14, 1.08), CAST_IRON_DARK, metallic=0.64, texture="cast_iron")
    # Left end cap (spring backstop) + brass vent port on right side
    sc.add_box((ch_x - 0.96, ch_y, ch_z - 0.12), (0.14, 1.48, 1.12), STEEL_MID, metallic=0.78, texture="brushed_steel")
    sc.add_cylinder((ch_x + 0.78, ch_y + 0.68, ch_z - 0.12), (ch_x + 0.78, ch_y + 1.06, ch_z - 0.12), 0.11, 0.095, BRASS, segments=10, metallic=0.88)

    # Moving steel piston inside chamber:
    # At 120 PSI (fire_f=0): piston pushed LEFT (ch_x - 0.18), keeping spring compressed tight!
    # At 0 PSI (fire_f=1): giant spring fires piston RIGHT (ch_x + 0.56)!
    piston_x = ch_x + _lerp(-0.18, 0.56, fire_f)

    # Glowing cyan pressurized air cavity on RIGHT side of piston (fades out as pressure dumps to 0 PSI!)
    air_alpha = (1.0 - drop_f) * 0.52
    if air_alpha > 0.03:
        cavity_w = max(0.08, (ch_x + 0.88) - (piston_x + 0.08))
        cavity_cx = (piston_x + 0.08 + ch_x + 0.88) * 0.5
        sc.add_box((cavity_cx, ch_y, ch_z - 0.10), (cavity_w, 1.12, 0.84), CYAN, metallic=0.1, emissive=0.58 * (1.0 - drop_f), alpha=air_alpha, texture=None, bloom=True)
        # Visual physics clarity: glowing cyan 120 PSI arrows pushing LEFT to hold the giant spring compressed!
        if drop_f < 0.45:
            for ay in (-0.28, 0.28):
                sc.add_arrow_3d((ch_x + 0.82, ch_y + ay, ch_z + 0.12), (piston_x + 0.16, ch_y + ay, ch_z + 0.12), CYAN, shaft_r=0.042, head_r=0.105)

    # Volumetric cyan air blast dumping out of the top brass vent port when pressure drops!
    if lt >= 1.32:
        dump_age = lt - 1.32
        dump_fade = clamp(1.0 - max(0.0, dump_age - 0.85) / 1.1, 0.0, 1.0)
        if dump_fade > 0.02:
            for pi in range(8):
                pa = ((dump_age * 2.4 + pi * 0.15) % 1.0)
                sc.add_volumetric_mist(
                    (ch_x + 0.78 + math.sin(pi * 2.1) * 0.18 * pa, ch_y + 1.12 + pa * 1.15, ch_z - 0.12 + math.cos(pi * 1.7) * 0.14 * pa),
                    radius=0.14 + pa * 0.30,
                    rgb=(182, 240, 255),
                    opacity=0.40 * (1.0 - pa * 0.85) * dump_fade,
                    bloom=(pa < 0.4),
                )

    # GIANT COIL SPRING inside cutaway chamber (visibly uncoils & fires forward!)
    sc.add_coil_spring(
        (ch_x - 0.86, ch_y, ch_z - 0.10),
        (piston_x - 0.06, ch_y, ch_z - 0.10),
        coil_radius=0.42,
        wire_radius=0.088,
        turns=5,
        rgb=SPRING_GOLD,
        metallic=0.88,
    )
    # Piston plate + cyan seal ring
    sc.add_box((piston_x, ch_y, ch_z - 0.10), (0.14, 1.18, 0.90), STEEL_BRIGHT, metallic=0.86, texture="brushed_steel")

    # Articulated steel pushrod connecting piston straight into the background brake drum S-cam!
    drum_center = (1.28, -0.05, -1.52)
    rod_start = (piston_x + 0.07, ch_y, ch_z - 0.10)
    rod_end = (drum_center[0] - 0.15, drum_center[1], drum_center[2] + 0.15)
    sc.add_cylinder(rod_start, rod_end, 0.095, 0.095, STEEL_BRIGHT, segments=14, metallic=0.90)
    # Glowing force arrow along pushrod as spring fires!
    if fire_f > 0.12 and lock_t < 1.2:
        a_p0 = (ch_x + 0.10, ch_y + 0.32, ch_z + 0.25)
        a_p1 = (ch_x + 0.95, ch_y + 0.32, ch_z - 0.45)
        sc.add_arrow_3d(a_p0, a_p1, AMBER, shaft_r=0.065, head_r=0.16)

    # --- MID-FAR RIGHT STATION (z ≈ -1.52): Cutaway Rotating Brake Drum + Expanding Brake Shoes ---
    dx, dy, dz = drum_center
    sc.add_ground_shadow((dx, -1.80, dz), 1.45, 1.45, opacity=0.58)
    if lt < 2.52:
        drum_ang = lt * 6.8
    else:
        drum_ang = 2.52 * 6.8 + ease_out_cubic(clamp((lt - 2.52) / 0.22, 0.0, 1.0)) * 0.45
    heat = _smoothstep(2.48, 3.10, lt)
    drum_col = (
        int(_lerp(CAST_IRON[0], 245, heat * 0.65)),
        int(_lerp(CAST_IRON[1], 112, heat * 0.65)),
        int(_lerp(CAST_IRON[2], 48, heat * 0.65)),
    )
    # Heavy outer brake drum torus ring + rotating outer cooling fins
    sc.add_torus((dx, dy, dz), major_r=1.18, minor_r=0.18, rgb=drum_col, major_segments=22, minor_segments=9, metallic=0.74, emissive=heat * 0.48, texture=None, bloom=(heat > 0.3))
    sc.add_bolt_ring((dx, dy, dz - 0.16), ring_radius=1.18, count=12, bolt_r=0.055, bolt_len=0.32, phase=drum_ang, rgb=STEEL_MID, metallic=0.76)

    # Expanding curved brake shoes inside the cutaway drum!
    shoe_expand = ease_out_cubic(clamp((lt - 2.10) / 0.48, 0.0, 1.0))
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

    # Central brass S-Cam twisting as pushrod hits!
    sc.add_cylinder((dx, dy, dz - 0.18), (dx, dy, dz + 0.28), 0.24, 0.24, BRASS, segments=16, metallic=0.90)

    # Blooming metallic spark bursts at top & bottom shoe-to-drum contact points on lock impact!
    if lt >= 2.50:
        sc.add_spark_burst((dx - 0.95, dy + 0.48, dz + 0.24), (-0.75, 0.65, 0.65), t_local=lt - 2.50, count=24, spread=0.76, speed=3.1, seed=91)
        sc.add_spark_burst((dx + 0.95, dy - 0.48, dz + 0.24), (0.75, -0.45, 0.65), t_local=lt - 2.50, count=24, spread=0.76, speed=3.1, seed=103)

    # --- ACTION RACK FOCUS: Near Cutaway Chamber (0..1.85s) -> Far Locking Drum (1.85..2.65s -> Locked) ---
    z_chamber = cam.depth_of((ch_x, ch_y, ch_z))
    z_drum = cam.depth_of((dx, dy, dz))
    pull_f = _smoothstep(1.85, 2.65, lt)
    focus_z = _lerp(z_chamber, z_drum, pull_f)
    is_pulling = 0.04 < pull_f < 0.96

    bgr = sc.render_to_bgr(
        bg_bgr,
        focus_depth=focus_z,
        dof_strength=0.94,
        dof_range=1.22,
        dof_bokeh_boost=0.40,
        vignette=0.24,
        depth_haze=0.14,
    )
    img = Image.fromarray(cv2.cvtColor(bgr, cv2.COLOR_BGR2RGB))
    draw = ImageDraw.Draw(img)

    psi = int(round(_lerp(120.0, 0.0, drop_f)))
    if lt >= 2.55:
        draw_chapter_plaque(draw, "0 PSI = FAIL-SAFE LOCKED!", palette, font_black, step_num=3)
    else:
        draw_chapter_plaque(draw, "AIR LOSS FIRES THE SPRING", palette, font_black, step_num=3)

    draw_telemetry_speed_bar(
        draw,
        "0 MPH" if lt >= 2.58 else "65 MPH",
        clamp(t / DURATION_S, 0.0, 1.0),
        "AIR CHAMBER",
        f"{psi} PSI",
        palette,
        font_bold,
        font_black,
        is_slowmo=(lt >= 1.35),
        status=("safe" if lt >= 2.58 else ("danger" if psi < 35 else "info")),
        current_step=3,
        total_steps=3,
    )
    flbl = "CUTAWAY SPRING (NEAR)" if pull_f < 0.5 else "LOCKING DRUM (FAR)"
    _draw_focus_lens_badge(draw, flbl, focus_z * 0.35, is_pulling, palette, font_bold, font_black, y0=402)

    # Compact live pressure dial cleanly below cutaway chamber in lower-left safe zone
    draw_pressure_gauge(
        draw,
        cx=168,
        cy=1545,
        radius=84,
        value_0_to_1=psi / 120.0,
        label="AIR LINE",
        reading=f"{psi} PSI",
        palette=palette,
        font_path=font_black,
        invert_scale=True,
    )

    if pull_f < 0.35:
        u, v, _, _ = cam.project_point((ch_x - 0.35, ch_y + 0.20, ch_z))
        lbl = "SPRING FIRES!" if fire_f > 0.15 else "HELD BY 120 PSI"
        col = AMBER if fire_f > 0.15 else CYAN
        draw_anchored_label(draw, lbl, int(u) + 170, int(v) - 210, col, font_black, size=32, anchor_pt=(int(u), int(v)))
    elif pull_f > 0.72:
        u, v, _, _ = cam.project_point((dx, dy + 0.65, dz + 0.20))
        lbl = "FAIL-SAFE LOCKED!" if lt >= 2.55 else "SHOES EXPAND"
        col = EMERALD if lt >= 2.55 else AMBER
        draw_anchored_label(draw, lbl, int(u) - 180, int(v) - 210, col, font_black, size=32, anchor_pt=(int(u), int(v)))

    return img


def _synthesize_showcase_audio(wav_path: Path) -> None:
    """Generate 48 kHz stereo ambient documentary bed + synced air-brake snap, hiss, rack-focus whoosh & lock SFX."""
    sr = TARGET_SR
    n = int(round(DURATION_S * sr))
    bed = generate_ambient_bed(DURATION_S, bpm=108, mood="mechanical", sr=sr) * 0.42
    sfx = np.zeros((n, 2), dtype=np.float32)
    rng = np.random.default_rng(2026)

    def _add_mono(t0: float, sig: np.ndarray, gain: float = 1.0, pan: float = 0.0) -> None:
        i0 = int(round(t0 * sr))
        i1 = min(n, i0 + len(sig))
        if i1 <= i0 or i0 < 0:
            return
        seg = sig[: i1 - i0] * gain
        gl = math.sqrt(0.5 * (1.0 - clamp(pan, -1.0, 1.0)))
        gr = math.sqrt(0.5 * (1.0 + clamp(pan, -1.0, 1.0)))
        sfx[i0:i1, 0] += seg * gl
        sfx[i0:i1, 1] += seg * gr

    def _air_hiss(dur: float, fc_lo: float = 1400.0, fc_hi: float = 6800.0) -> np.ndarray:
        m = int(round(dur * sr))
        tt = np.arange(m, dtype=np.float32) / sr
        env = np.minimum(tt / 0.035, 1.0) * np.exp(-tt * (2.6 / max(0.3, dur)))
        raw = rng.standard_normal(m).astype(np.float32)
        return _bandpass_fft(raw, fc_lo, fc_hi, sr) * env

    def _metal_impact(dur: float = 0.55, f_base: float = 145.0) -> np.ndarray:
        m = int(round(dur * sr))
        tt = np.arange(m, dtype=np.float32) / sr
        sub = np.sin(2.0 * np.pi * (f_base * np.exp(-tt * 3.5)) * tt) * np.exp(-tt * 9.0)
        clang = (
            0.55 * np.sin(2.0 * np.pi * 640.0 * tt) * np.exp(-tt * 14.0)
            + 0.38 * np.sin(2.0 * np.pi * 1190.0 * tt) * np.exp(-tt * 19.0)
            + 0.25 * np.sin(2.0 * np.pi * 2340.0 * tt) * np.exp(-tt * 28.0)
        )
        transient = _bandpass_fft(rng.standard_normal(m).astype(np.float32), 600.0, 4500.0, sr) * np.exp(-tt * 45.0)
        return (sub * 0.95 + clang * 0.45 + transient * 0.55).astype(np.float32)

    def _focus_whoosh(dur: float = 0.65) -> np.ndarray:
        m = int(round(dur * sr))
        tt = np.arange(m, dtype=np.float32) / sr
        env = np.sin(np.pi * tt / dur) ** 1.6
        raw = _bandpass_fft(rng.standard_normal(m).astype(np.float32), 260.0, 1450.0, sr)
        tone = np.sin(2.0 * np.pi * (180.0 + 160.0 * (tt / dur)) * tt) * 0.16
        return (raw * 0.35 + tone) * env

    # Shot 1: Hose snap (1.60s) + high-pressure air blast + Rack Focus whoosh (2.15s) + Brake lock slam (3.25s)
    _add_mono(1.58, _metal_impact(0.32, f_base=210.0), gain=0.65, pan=-0.25)
    _add_mono(1.60, _air_hiss(1.65, 1600.0, 7400.0), gain=0.58, pan=-0.20)
    _add_mono(2.15, _focus_whoosh(0.75), gain=0.28, pan=0.10)
    _add_mono(3.24, _metal_impact(0.60, f_base=98.0), gain=0.82, pan=0.25)
    _add_mono(3.26, _air_hiss(0.65, 2800.0, 8200.0), gain=0.22, pan=0.25)  # spark sizzle

    # Shot 2: Mechanical exploded glide (4.65s) + 2 Rack Focus pulls (5.90s, 7.55s)
    _add_mono(4.65, _focus_whoosh(0.95), gain=0.32, pan=0.0)
    _add_mono(5.90, _focus_whoosh(0.68), gain=0.26, pan=0.05)
    _add_mono(7.55, _focus_whoosh(0.68), gain=0.26, pan=0.15)

    # Shot 3: 120->0 PSI air dump (10.55s) + Giant Spring Fire + Action Rack Focus (11.05s) + Drum Lock Impact (11.72s)
    _add_mono(10.55, _air_hiss(1.45, 1350.0, 6600.0), gain=0.62, pan=-0.25)
    _add_mono(10.65, _metal_impact(0.45, f_base=175.0), gain=0.58, pan=-0.15)
    _add_mono(11.05, _focus_whoosh(0.70), gain=0.30, pan=0.15)
    _add_mono(11.72, _metal_impact(0.80, f_base=82.0), gain=0.95, pan=0.25)
    _add_mono(11.74, _air_hiss(1.10, 3100.0, 8800.0), gain=0.28, pan=0.25)

    mix = np.clip(bed + sfx, -0.95, 0.95)
    # Soft fade-out last 0.35s
    fo = int(round(0.35 * sr))
    mix[-fo:] *= np.linspace(1.0, 0.0, fo, dtype=np.float32)[:, None]

    pcm = np.round(mix * 32767.0).astype(np.int16)
    with wave.open(str(wav_path), "wb") as wf:
        wf.setnchannels(2)
        wf.setsampwidth(2)
        wf.setframerate(sr)
        wf.writeframes(pcm.tobytes())


def _build_contact_sheet(frames_rgb: list[tuple[str, Image.Image]], out_path: Path) -> None:
    """Build a crisp 3x2 labeled review contact sheet showcasing Rack Focus pairs across all 3 shots."""
    tw, th = 420, 746
    pad = 26
    header_h = 84
    cols, rows = 3, 2
    sheet = Image.new("RGB", (cols * tw + (cols + 1) * pad, header_h + rows * th + (rows + 1) * pad), (9, 14, 24))
    draw = ImageDraw.Draw(sheet)
    font_h = load_font(str(REPO_ROOT / "assets/fonts/Montserrat-Black.ttf"), 27)
    font_s = load_font(str(REPO_ROOT / "assets/fonts/Montserrat-ExtraBold.ttf"), 19)
    draw.text((pad, 26), "CINEMA GRAPHICS + RACK FOCUS TEST — EP16A (SEMI-TRUCK AIR BRAKES)", fill=(0, 212, 255), font=font_h)

    for idx, (caption, im) in enumerate(frames_rgb[:6]):
        r, c = divmod(idx, cols)
        x0 = pad + c * (tw + pad)
        y0 = header_h + pad + r * (th + pad)
        thumb = im.resize((tw, th), Image.Resampling.LANCZOS)
        sheet.paste(thumb, (x0, y0))
        draw.rectangle([x0, y0, x0 + tw, y0 + 38], fill=(10, 18, 32))
        draw.rectangle([x0, y0, x0 + tw, y0 + th], outline=(46, 130, 190), width=2)
        draw.text((x0 + 12, y0 + 8), caption, fill=(240, 248, 255), font=font_s)

    out_path.parent.mkdir(parents=True, exist_ok=True)
    sheet.save(out_path, optimize=True)


def main() -> None:
    brand = BrandConfig.load(REPO_ROOT / "brand.json")
    palette = Palette.from_brand(brand)
    font_black = str(brand.visual_style.resolve_font_path("primary", repo_root=REPO_ROOT))
    font_bold = str(brand.visual_style.resolve_font_path("secondary", repo_root=REPO_ROOT))

    bg_studio = cv2.cvtColor(np.array(build_stage_background(W, H, palette, spot_color=palette.cyan)), cv2.COLOR_RGB2BGR)
    bg_alert = cv2.cvtColor(np.array(build_stage_background(W, H, palette, spot_color=palette.danger)), cv2.COLOR_RGB2BGR)
    bg_safe = cv2.cvtColor(np.array(build_stage_background(W, H, palette, spot_color=palette.emerald)), cv2.COLOR_RGB2BGR)

    out_dir = REPO_ROOT / "docs" / "reviews"
    out_dir.mkdir(parents=True, exist_ok=True)
    mp4_out = out_dir / "test_rack_focus_ep16_demo.mp4"
    sheet_out = out_dir / "contact_sheet_rack_focus_test.png"

    # Key frames for 6-panel before/after Rack Focus comparison contact sheet
    key_targets = {
        54: "1A • t=1.8s • FOCUS NEAR (AIR LINE)",
        108: "1B • t=3.6s • FOCUS FAR (WHEEL DRUM)",
        168: "2A • t=5.6s • FOCUS NEAR (SHOES)",
        216: "2B • t=7.2s • FOCUS MID (SPRING)",
        306: "3A • t=10.2s • FOCUS NEAR (CHAMBER)",
        375: "3B • t=12.5s • FOCUS FAR (LOCKED!)",
    }
    captured: list[tuple[str, Image.Image]] = []

    with tempfile.TemporaryDirectory() as tmpdir:
        tmp = Path(tmpdir)
        raw_mp4 = tmp / "video_only.mp4"
        raw_wav = tmp / "audio_raw.wav"

        print(f"Synthesizing synchronized mechanical audio ({DURATION_S:.1f}s, 48kHz stereo)...", flush=True)
        _synthesize_showcase_audio(raw_wav)

        ffmpeg_enc = [
            "ffmpeg", "-y", "-hide_banner", "-loglevel", "error",
            "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS),
            "-i", "-",
            "-c:v", "libx264", "-preset", "medium", "-crf", "17", "-pix_fmt", "yuv420p",
            str(raw_mp4),
        ]
        proc = subprocess.Popen(ffmpeg_enc, stdin=subprocess.PIPE)
        assert proc.stdin is not None

        t_start = time.perf_counter()
        for fidx in range(TOTAL_FRAMES):
            t = fidx / float(FPS)
            if t < 4.6:
                bg = bg_alert if (1.60 <= t < 3.25) else (bg_safe if t >= 3.25 else bg_studio)
                img = _render_shot1(t, bg, brand, palette, font_bold, font_black)
            elif t < 9.2:
                img = _render_shot2(t, bg_studio, palette, font_bold, font_black)
            else:
                bg = bg_safe if t >= 11.75 else (bg_alert if t >= 10.55 else bg_studio)
                img = _render_shot3(t, bg, palette, font_bold, font_black)

            if fidx in key_targets:
                captured.append((key_targets[fidx], img.copy()))
            proc.stdin.write(img.tobytes())
            if (fidx + 1) % 60 == 0 or fidx == TOTAL_FRAMES - 1:
                elapsed = time.perf_counter() - t_start
                fps_actual = (fidx + 1) / max(1e-6, elapsed)
                print(f"  Rendered {fidx + 1}/{TOTAL_FRAMES} frames ({fps_actual:.2f} fps)", flush=True)

        proc.stdin.close()
        ret = proc.wait()
        if ret != 0:
            raise RuntimeError(f"ffmpeg video encode failed with exit code {ret}")

        elapsed_total = time.perf_counter() - t_start
        print(f"Video rendered in {elapsed_total:.1f}s ({TOTAL_FRAMES / elapsed_total:.2f} fps).", flush=True)

        # Mux with broadcast-safe loudness & true-peak limiter (ALWAYS level=disabled!)
        mux_cmd = [
            "ffmpeg", "-y", "-hide_banner", "-loglevel", "error",
            "-i", str(raw_mp4),
            "-i", str(raw_wav),
            "-c:v", "copy",
            "-af", "loudnorm=I=-14.5:TP=-1.6:LRA=9,alimiter=limit=-1.6dB:level=disabled:attack=5:release=50",
            "-c:a", "aac", "-b:a", "192k", "-ar", "48000", "-ac", "2",
            "-movflags", "+faststart",
            "-shortest",
            str(mp4_out),
        ]
        subprocess.run(mux_cmd, check=True)

    _build_contact_sheet(captured, sheet_out)
    size_mb = mp4_out.stat().st_size / (1024 * 1024)
    print(f"DONE: {mp4_out} ({size_mb:.2f} MB) + {sheet_out}", flush=True)


if __name__ == "__main__":
    main()
