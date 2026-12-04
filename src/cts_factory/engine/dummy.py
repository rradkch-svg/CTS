"""Sculpted Studio 3D Crash-Test Dummy Mascot ('UNIT-01' v2) for FailSafe Lab.

Features clearcoat Phong-shaded amber-gold polymer shell, machined titanium shoulder
pauldrons & collar ring, high-res quadrant crash-test decals, grounded soft contact
shadow, and a glossy curved dark-glass visor with bloom-lit expressive LED eyes.
"""

from __future__ import annotations

import math

import cv2
import numpy as np

from cts_factory.engine.motion import anticipate_overshoot, solve_two_bone_ik, squash_stretch
from cts_factory.engine.renderer3d import Scene3D, rot_matrix

DUMMY_SHELL = (246, 188, 48)       # Satin clearcoat crash-test gold-amber
DUMMY_SHELL_ALT = (218, 154, 34)   # Sculpted lower torso polymer
DUMMY_JOINT = (48, 62, 82)         # Machined dark titanium ball joints
DUMMY_TRIM = (176, 194, 216)       # Brushed chrome accent rings
DUMMY_RIM = (90, 225, 255)         # Studio cyan Fresnel rim light


def _draw_quadrant_target(canvas: np.ndarray, cx: int, cy: int, r: int) -> None:
    """Crisp high-contrast crash-test dummy calibration target decal."""
    if r < 4:
        return
    cv2.circle(canvas, (cx, cy), r + 1, (220, 232, 245), max(1, r // 10), lineType=cv2.LINE_AA)
    cv2.circle(canvas, (cx, cy), r, (22, 24, 30), -1, lineType=cv2.LINE_AA)
    cv2.ellipse(canvas, (cx, cy), (r - 1, r - 1), 0, 0, 90, (48, 206, 252), -1, lineType=cv2.LINE_AA)
    cv2.ellipse(canvas, (cx, cy), (r - 1, r - 1), 0, 180, 270, (48, 206, 252), -1, lineType=cv2.LINE_AA)
    cv2.circle(canvas, (cx, cy), r, (14, 16, 22), max(1, r // 8), lineType=cv2.LINE_AA)
    cv2.line(canvas, (cx - r, cy), (cx + r, cy), (14, 16, 22), max(1, r // 10), lineType=cv2.LINE_AA)
    cv2.line(canvas, (cx, cy - r), (cx, cy + r), (14, 16, 22), max(1, r // 10), lineType=cv2.LINE_AA)


def _draw_dummy_face_visor(
    canvas: np.ndarray,
    u: float,
    v: float,
    pr: float,
    emotion: str,
    t: float,
    yaw_bias: float = 0.0,
    scale_factor: float = 1.0,
    bloom_only: bool = False,
    pitch_bias: float = 0.0,
    visor_gaze: tuple[float, float] = (0.0, 0.0),
) -> None:
    """Render glossy curved obsidian glass visor + bloom-lit animated LED eyes, brows & gaze tracking."""
    if pr * scale_factor < 4:
        return
    sf = scale_factor
    pb = max(-0.45, min(0.45, float(pitch_bias)))
    gx = max(-1.0, min(1.0, float(visor_gaze[0])))
    gy = max(-1.0, min(1.0, float(visor_gaze[1])))
    cx = int(round((u + yaw_bias * pr * 0.28) * sf))
    cy = int(round((v + (0.04 - pb * 0.30) * pr) * sf))
    vw = max(4, int(round(pr * 0.74 * sf)))
    vh = max(3, int(round(pr * 0.45 * sf)))

    if not bloom_only:
        # Metallic bezel + glossy obsidian curved glass visor
        cv2.ellipse(canvas, (cx, cy), (vw + max(2, int(pr * 0.04 * sf)), vh + max(2, int(pr * 0.04 * sf))), 0, 0, 360, (165, 182, 204), -1, lineType=cv2.LINE_AA)
        cv2.ellipse(canvas, (cx, cy), (vw, vh), 0, 0, 360, (24, 16, 11), -1, lineType=cv2.LINE_AA)
        # Dual glossy studio reflection arcs on curved visor glass
        cv2.ellipse(
            canvas,
            (cx - int(vw * 0.24), cy - int(vh * 0.42)),
            (max(3, int(vw * 0.42)), max(2, int(vh * 0.14))),
            -14,
            0,
            360,
            (115, 98, 80),
            -1,
            lineType=cv2.LINE_AA,
        )
        # Forehead calibration target decal
        _draw_quadrant_target(
            canvas,
            int(round((u + yaw_bias * pr * 0.14) * sf)),
            int(round((v - (0.58 + pb * 0.18) * pr) * sf)),
            max(5, int(round(pr * 0.21 * sf))),
        )

    eye_dx = int(round(vw * 0.40))
    gaze_px = int(round(gx * vw * 0.16))
    gaze_py = int(round(-gy * vh * 0.16))
    eye_y = cy - int(round(vh * 0.05)) + gaze_py
    # Natural organic blink with occasional lively double-blink
    cyc = (t * 0.92) % 4.6
    blink = 0.14 if (cyc < 0.11 or (2.15 < cyc < 2.25)) else 1.0
    brow_th = max(1, int(round(pr * 0.052 * sf)))
    brow_w = max(2, int(round(pr * 0.16 * sf)))

    if emotion in ("panic", "shock"):
        eye_bgr = (65, 222, 255)
        er = max(2, int(round(pr * 0.22 * sf)))
        jitter = int(round(math.sin(t * 44.0) * max(1.0, pr * 0.024 * sf)))
        for sx in (-1, 1):
            ex = cx + sx * eye_dx + gaze_px + jitter
            cv2.circle(canvas, (ex, eye_y), er, eye_bgr, -1, lineType=cv2.LINE_AA)
            if not bloom_only:
                cv2.circle(canvas, (ex + int(gaze_px * 0.25), eye_y + int(gaze_py * 0.25)), max(2, int(er * 0.28)), (16, 12, 10), -1, lineType=cv2.LINE_AA)
                cv2.circle(canvas, (ex - max(1, er // 3), eye_y - max(1, er // 3)), max(1, er // 5), (255, 255, 255), -1, lineType=cv2.LINE_AA)
            # High startled brows arched above eyes
            by = eye_y - int(round(er * 1.28))
            cv2.line(canvas, (ex - brow_w, by + sx * max(1, brow_w // 4)), (ex + brow_w, by - sx * max(1, brow_w // 4)), (135, 240, 255), brow_th, lineType=cv2.LINE_AA)
        mw = max(2, int(round(pr * 0.15 * sf)))
        mh = max(3, int(round(pr * 0.17 * sf)))
        cv2.ellipse(canvas, (cx + gaze_px // 2, cy + int(vh * 0.46)), (mw, mh), 0, 0, 360, (60, 150, 255), max(1, int(pr * 0.055 * sf)), lineType=cv2.LINE_AA)
    elif emotion == "brace":
        eye_bgr = (60, 185, 255)
        s = max(2, int(round(pr * 0.16 * sf)))
        th = max(1, int(round(pr * 0.065 * sf)))
        cv2.line(canvas, (cx - eye_dx - s + gaze_px, eye_y - s // 2), (cx - eye_dx + s // 2 + gaze_px, eye_y), eye_bgr, th, lineType=cv2.LINE_AA)
        cv2.line(canvas, (cx - eye_dx - s + gaze_px, eye_y + s // 2), (cx - eye_dx + s // 2 + gaze_px, eye_y), eye_bgr, th, lineType=cv2.LINE_AA)
        cv2.line(canvas, (cx + eye_dx + s + gaze_px, eye_y - s // 2), (cx + eye_dx - s // 2 + gaze_px, eye_y), eye_bgr, th, lineType=cv2.LINE_AA)
        cv2.line(canvas, (cx + eye_dx + s + gaze_px, eye_y + s // 2), (cx + eye_dx - s // 2 + gaze_px, eye_y), eye_bgr, th, lineType=cv2.LINE_AA)
        cv2.line(canvas, (cx - s + gaze_px // 2, cy + int(vh * 0.45)), (cx + s + gaze_px // 2, cy + int(vh * 0.45)), eye_bgr, th, lineType=cv2.LINE_AA)
    elif emotion == "relief":
        eye_bgr = (145, 242, 70)
        r_arc = max(2, int(round(pr * 0.17 * sf)))
        th = max(1, int(round(pr * 0.07 * sf)))
        for sx in (-1, 1):
            cv2.ellipse(canvas, (cx + sx * eye_dx + gaze_px, eye_y + r_arc // 2), (r_arc, r_arc), 0, 200, 340, eye_bgr, th, lineType=cv2.LINE_AA)
        cv2.ellipse(canvas, (cx + gaze_px // 2, cy + int(vh * 0.34)), (r_arc, max(1, int(r_arc * 0.6))), 0, 15, 165, eye_bgr, th, lineType=cv2.LINE_AA)
    elif emotion == "excited":
        # Sparkling energized cyan-lime visor expression (celebrations, breakthroughs, discoveries!)
        eye_bgr = (120, 250, 95)
        r_arc = max(2, int(round(pr * 0.19 * sf)))
        th = max(1, int(round(pr * 0.075 * sf)))
        bounce_e = int(round(abs(math.sin(t * 9.0)) * max(1.0, pr * 0.04 * sf)))
        for sx in (-1, 1):
            ex = cx + sx * eye_dx + gaze_px
            cv2.ellipse(canvas, (ex, eye_y + r_arc // 2 - bounce_e), (r_arc, r_arc), 0, 195, 345, eye_bgr, th, lineType=cv2.LINE_AA)
            by = eye_y - int(round(r_arc * 0.95)) - bounce_e
            cv2.line(canvas, (ex - brow_w, by), (ex + brow_w, by), (210, 255, 140), brow_th, lineType=cv2.LINE_AA)
        cv2.ellipse(canvas, (cx + gaze_px // 2, cy + int(vh * 0.28)), (int(r_arc * 1.15), max(2, int(r_arc * 0.72))), 0, 10, 170, eye_bgr, th, lineType=cv2.LINE_AA)
    elif emotion == "curious":
        eye_bgr = (255, 224, 45)
        er = max(2, int(round(pr * 0.17 * sf)))
        ex_l = cx - eye_dx + gaze_px
        ex_r = cx + eye_dx + gaze_px
        cv2.ellipse(canvas, (ex_l, eye_y), (er, max(1, int(er * blink))), 0, 0, 360, eye_bgr, -1, lineType=cv2.LINE_AA)
        cv2.ellipse(canvas, (ex_r, eye_y - max(1, int(2 * sf))), (int(er * 1.15), max(1, int(er * 0.68 * blink))), 0, 0, 360, eye_bgr, -1, lineType=cv2.LINE_AA)
        # Asymmetric inquisitive raised brow + focused brow
        cv2.line(canvas, (ex_l - brow_w, eye_y - int(er * 1.45)), (ex_l + brow_w, eye_y - int(er * 1.25)), (255, 240, 120), brow_th, lineType=cv2.LINE_AA)
        cv2.line(canvas, (ex_r - brow_w, eye_y - int(er * 1.05)), (ex_r + brow_w, eye_y - int(er * 1.25)), (255, 240, 120), brow_th, lineType=cv2.LINE_AA)
    else:
        eye_bgr = (255, 222, 42)
        er_x = max(2, int(round(pr * 0.165 * sf)))
        er_y = max(1, int(round(pr * 0.185 * blink * sf)))
        for sx in (-1, 1):
            ex = cx + sx * eye_dx + gaze_px
            cv2.ellipse(canvas, (ex, eye_y), (er_x, er_y), 0, 0, 360, eye_bgr, -1, lineType=cv2.LINE_AA)
            if not bloom_only:
                cv2.circle(canvas, (ex - max(1, er_x // 3) + int(gaze_px * 0.15), eye_y - max(1, er_y // 3)), max(1, er_x // 4), (255, 255, 255), -1, lineType=cv2.LINE_AA)
        if emotion == "cta":
            cv2.ellipse(canvas, (cx + gaze_px // 2, cy + int(vh * 0.38)), (max(2, int(pr * 0.18 * sf)), max(1, int(pr * 0.10 * sf))), 0, 10, 170, (70, 215, 255), max(1, int(pr * 0.055 * sf)), lineType=cv2.LINE_AA)


def _v_lerp(a: tuple[float, float, float], b: tuple[float, float, float], f: float) -> tuple[float, float, float]:
    return (a[0] + (b[0] - a[0]) * f, a[1] + (b[1] - a[1]) * f, a[2] + (b[2] - a[2]) * f)


def _smoother(x: float) -> float:
    t = max(0.0, min(1.0, x))
    return t * t * t * (t * (t * 6.0 - 15.0) + 10.0)


def _compute_pose_joints(pose: str, t: float) -> dict[str, tuple[float, float, float] | float]:
    """Compute fluid, expressive 3D joint positions with breathing, spinal sway, grounded knees & phase-lagged arcs."""
    # Organic multi-harmonic breathing & gentle weight shift (prevents rigid mannequin look!)
    breath = math.sin(t * 2.55)
    breath_lag = math.sin(t * 2.55 - 0.45)
    sway = math.sin(t * 1.45) * 0.048
    sway_lag = math.sin(t * 1.45 - 0.50) * 0.036
    bob = breath * 0.026
    sh_lift = breath_lag * 0.024
    head_lag = math.sin(t * 2.55 - 0.85) * 0.022

    # Base organic skeleton (feet stay solidly planted on ground at y=-1.16 while hips/knees absorb sway & breath!)
    pelvis = (sway, bob * 0.65, 0.0)
    chest = (sway * 0.55 + sway_lag * 0.45, 0.56 + bob * 1.15, 0.03)
    head = (sway_lag * 0.95, 1.24 + bob + head_lag, 0.05)

    l_sh = (-0.43 + chest[0], 0.78 + bob + sh_lift, 0.01)
    r_sh = (0.43 + chest[0], 0.78 + bob + sh_lift, 0.01)
    l_hip = (-0.21 + pelvis[0], -0.10 + pelvis[1], 0.0)
    r_hip = (0.21 + pelvis[0], -0.10 + pelvis[1], 0.0)

    # Default grounded knees with soft athletic bend (never locked straight poles!)
    knee_flex = 0.075 + 0.018 * (1.0 - breath)
    l_kn = (-0.23 + sway * 0.50, -0.60 + bob * 0.25, knee_flex)
    l_ft = (-0.24, -1.16, 0.02)
    r_kn = (0.23 + sway * 0.50, -0.60 + bob * 0.25, knee_flex)
    r_ft = (0.24, -1.16, 0.02)

    torso_pitch = 0.0
    torso_roll = -sway * 0.42
    head_yaw = math.sin(t * 1.1) * 0.06
    head_pitch = math.sin(t * 1.7 - 0.5) * 0.04

    if pose == "panic_freefall":
        bob = math.sin(t * 22.0) * 0.05
        wave = math.sin(t * 16.0) * 0.16
        wave_lag = math.sin(t * 16.0 - 0.65) * 0.18
        pelvis = (0.0, bob, 0.0)
        chest = (math.sin(t * 12.0) * 0.04, 0.56 + bob, 0.02)
        head = (-math.sin(t * 12.0) * 0.04, 1.24 + bob, 0.04)
        l_sh = (-0.43 + chest[0], 0.78 + bob, 0.0)
        r_sh = (0.43 + chest[0], 0.78 + bob, 0.0)
        l_el = (-0.68, 1.08 + bob + wave, 0.22)
        l_ha = (-0.54, 1.48 + bob - wave_lag, 0.34)
        r_el = (0.68, 1.12 + bob - wave, 0.22)
        r_ha = (0.56, 1.50 + bob + wave_lag, 0.34)
        l_kn = (-0.32, -0.44 + bob, 0.36)
        l_ft = (-0.30, -0.92 + bob + wave * 0.6, 0.12)
        r_kn = (0.32, -0.40 + bob, 0.38)
        r_ft = (0.30, -0.88 + bob - wave * 0.6, 0.14)
    elif pose == "inspect_lean":
        # Curious athletic lean forward examining a mechanism: smooth breathing + expressive studying gesture!
        c_arm = math.sin(t * 3.1)
        c_hand = math.sin(t * 3.1 - 0.65)
        torso_pitch = 0.20 + 0.03 * breath
        torso_roll = -0.05 - sway * 0.55
        head_pitch = -0.10 + 0.03 * breath_lag
        pelvis = (sway * 0.9 - 0.04, -0.08 + bob * 0.6, -0.06)
        chest = (sway * 0.5 + 0.02, 0.48 + bob * 1.1, 0.14)
        head = (sway_lag * 0.6 + 0.06, 1.14 + bob + head_lag, 0.24)
        l_sh = (-0.42 + chest[0], 0.70 + bob + sh_lift, 0.10)
        r_sh = (0.42 + chest[0], 0.72 + bob + sh_lift, 0.16)
        # Left hand braced naturally near left hip/thigh; right arm reaches curiously in gentle fluid arc
        l_el = (-0.60 + sway * 0.4, 0.34 + bob, -0.04)
        l_ha = (-0.42 + sway * 0.3, 0.02 + bob * 0.5, 0.16)
        r_el = (0.62 + c_arm * 0.05, 0.56 + bob + c_arm * 0.045, 0.34 + c_arm * 0.03)
        r_ha = (0.86 + c_hand * 0.07, 0.72 + bob + c_hand * 0.065, 0.52 + c_hand * 0.04)
        # Athletic slightly staggered grounded stance
        l_kn = (-0.25 + sway * 0.4, -0.60, 0.18)
        l_ft = (-0.28, -1.16, -0.08)
        r_kn = (0.24 + sway * 0.4, -0.58, 0.26)
        r_ft = (0.26, -1.16, 0.16)
    elif pose == "startle_recoil":
        # Dynamic recoil backward with crouched balance, asymmetric defensive guard & subtle settle vibration!
        jit = math.sin(t * 20.0) * 0.018
        jit_lag = math.sin(t * 20.0 - 0.65) * 0.026
        torso_pitch = -0.22 + 0.025 * breath
        torso_roll = 0.08
        head_pitch = 0.14
        pelvis = (-0.10 + sway * 0.4, -0.18 + bob * 0.5, -0.14)
        chest = (-0.14 + sway * 0.3, 0.36 + bob, -0.24)
        head = (-0.18 + sway_lag * 0.3, 1.02 + bob + head_lag, -0.32)
        l_sh = (-0.54, 0.62 + bob + sh_lift, -0.22)
        r_sh = (0.28, 0.64 + bob + sh_lift, -0.18)
        # Asymmetric defensive guard arms (framing shocked face clearly without covering visor!)
        l_el = (-0.78, 0.78 + bob + jit, 0.14)
        l_ha = (-0.62, 1.12 + bob + jit_lag, 0.36)
        r_el = (0.64, 0.74 + bob - jit, 0.20)
        r_ha = (0.54, 1.14 + bob - jit_lag, 0.44)
        # Deep weight-absorbing knee bend with back foot stepped back
        l_kn = (-0.30, -0.62, 0.18)
        l_ft = (-0.34, -1.16, -0.22)
        r_kn = (0.20, -0.58, 0.32)
        r_ft = (0.24, -1.16, 0.18)
    elif pose == "brace_impact":
        jit = math.sin(t * 18.0) * 0.02
        jit_lag = math.sin(t * 18.0 - 0.6) * 0.028
        torso_pitch = -0.14
        pelvis = (sway * 0.5, -0.12 + bob * 0.6, -0.06)
        chest = (sway * 0.3, 0.44 + bob, -0.10)
        head = (sway_lag * 0.3, 1.10 + bob + head_lag, -0.14)
        l_sh = (-0.44 + chest[0], 0.68 + bob + sh_lift, -0.08)
        r_sh = (0.44 + chest[0], 0.68 + bob + sh_lift, -0.08)
        l_el = (-0.64, 0.76 + bob + jit, 0.24)
        l_ha = (-0.46, 1.08 + bob + jit_lag, 0.36)
        r_el = (0.64, 0.76 + bob - jit, 0.24)
        r_ha = (0.46, 1.08 + bob - jit_lag, 0.36)
        l_kn = (-0.28, -0.56 + bob * 0.3, 0.30)
        l_ft = (-0.28, -1.16, 0.02)
        r_kn = (0.28, -0.56 + bob * 0.3, 0.30)
        r_ft = (0.28, -1.16, 0.02)
    elif pose == "point_right":
        g_el = math.sin(t * 3.8) * 0.045
        g_ha = math.sin(t * 3.8 - 0.55) * 0.075
        torso_roll = -0.05 - sway * 0.35
        l_el = (-0.54 + sway * 0.5, 0.38 + bob, 0.08)
        l_ha = (-0.42 + sway * 0.3, 0.06 + bob * 0.6, 0.18)
        r_el = (0.76 + chest[0], 0.80 + bob + g_el, 0.18)
        r_ha = (1.14 + chest[0], 0.96 + bob + g_ha, 0.26 + math.cos(t * 3.8 - 0.55) * 0.03)
    elif pose == "point_left":
        g_el = math.sin(t * 3.8) * 0.045
        g_ha = math.sin(t * 3.8 - 0.55) * 0.075
        torso_roll = 0.05 - sway * 0.35
        l_el = (-0.76 + chest[0], 0.80 + bob + g_el, 0.18)
        l_ha = (-1.14 + chest[0], 0.96 + bob + g_ha, 0.26 + math.cos(t * 3.8 - 0.55) * 0.03)
        r_el = (0.54 + sway * 0.5, 0.38 + bob, 0.08)
        r_ha = (0.42 + sway * 0.3, 0.06 + bob * 0.6, 0.18)
    elif pose == "cta_shrug":
        sw_el = math.sin(t * 4.2) * 0.035
        sw_ha = math.sin(t * 4.2 - 0.55) * 0.065
        l_el = (-0.64 + chest[0], 0.56 + bob + sw_el, 0.16)
        l_ha = (-0.86 + chest[0], 0.86 + bob + sw_ha, 0.34)
        r_el = (0.64 + chest[0], 0.56 + bob - sw_el, 0.16)
        r_ha = (0.86 + chest[0], 0.86 + bob - sw_ha, 0.34)
    elif pose == "relief_wave":
        w_el = math.sin(t * 6.2) * 0.045
        w_ha = math.sin(t * 6.2 - 0.55) * 0.12
        l_el = (-0.52 + sway * 0.5, 0.40 + bob, 0.10)
        l_ha = (-0.36 + sway * 0.3, 0.12 + bob * 0.6, 0.18)
        r_el = (0.66 + chest[0], 0.96 + bob + w_el, 0.24)
        r_ha = (0.46 + chest[0] + w_ha, 1.38 + bob + abs(w_ha) * 0.25, 0.32)
    elif pose == "pilot_sub":
        steer = math.sin(t * 7.5) * 0.08
        pelvis = (0.0, bob * 0.4, 0.0)
        chest = (0.0, 0.56 + bob * 0.8, 0.02)
        head = (0.0, 1.24 + bob + head_lag, 0.04)
        l_sh = (-0.43, 0.78 + bob, 0.0)
        r_sh = (0.43, 0.78 + bob, 0.0)
        l_el = (-0.42, 0.44 + bob, 0.24)
        l_ha = (-0.24, 0.50 + bob + steer, 0.56)
        r_el = (0.42, 0.44 + bob, 0.24)
        r_ha = (0.24, 0.50 + bob - steer, 0.56)
        l_kn = (-0.24, -0.32 + bob * 0.3, 0.44)
        l_ft = (-0.24, -0.78 + bob * 0.2, 0.36)
        r_kn = (0.24, -0.32 + bob * 0.3, 0.44)
        r_ft = (0.24, -0.78 + bob * 0.2, 0.36)
    elif pose in ("drive_car", "drive_car_relief", "drive_car_shock"):
        # Seated driver pose with bent thighs over cushion & shins reaching the pedals (use with show_legs=True!)
        steer = math.sin(t * 6.5) * 0.05
        pelvis = (0.0, bob * 0.35, 0.0)
        chest = (0.0, 0.56 + bob * 0.8, 0.02)
        head = (0.0, 1.24 + bob + head_lag, 0.04)
        l_sh = (-0.43, 0.78 + bob, 0.0)
        r_sh = (0.43, 0.78 + bob, 0.0)
        if pose == "drive_car_relief":
            w = math.sin(t * 7.0 - 0.45) * 0.10
            l_el = (-0.42, 0.48 + bob, 0.32)
            l_ha = (-0.22, 0.54 + bob, 0.68)
            r_el = (0.60, 0.92 + bob, 0.24)
            r_ha = (0.40 + w, 1.32 + bob, 0.34)
        elif pose == "drive_car_shock":
            wave = math.sin(t * 16.0) * 0.10
            wave_lag = math.sin(t * 16.0 - 0.55) * 0.12
            l_el = (-0.62, 0.96 + bob + wave, 0.28)
            l_ha = (-0.46, 1.32 + bob - wave_lag, 0.44)
            r_el = (0.62, 0.96 + bob - wave, 0.28)
            r_ha = (0.46, 1.32 + bob + wave_lag, 0.44)
        else:
            l_el = (-0.44, 0.46 + bob, 0.32)
            l_ha = (-0.24, 0.54 + bob + steer, 0.72)
            r_el = (0.44, 0.46 + bob, 0.32)
            r_ha = (0.24, 0.54 + bob - steer, 0.72)
        l_kn = (-0.22, -0.04 + bob * 0.2, 0.64)
        l_ft = (-0.22, -0.56 + bob * 0.1, 0.96)
        r_kn = (0.22, -0.04 + bob * 0.2, 0.64)
        r_ft = (0.22, -0.56 + bob * 0.1, 0.96)
    elif pose == "sprint_escape":
        run = math.sin(t * 20.0)
        run_lag = math.sin(t * 20.0 - 0.45)
        run_b = abs(math.cos(t * 20.0)) * 0.14
        bob = run_b
        torso_pitch = 0.24
        pelvis = (0.0, bob, 0.0)
        chest = (0.0, 0.56 + bob, 0.08)
        head = (0.0, 1.24 + bob, 0.14)
        l_sh = (-0.43, 0.78 + bob, 0.06)
        r_sh = (0.43, 0.78 + bob, 0.06)
        l_el = (-0.56, 0.52 + bob + run * 0.24, 0.16 - run * 0.22)
        l_ha = (-0.48, 0.82 + bob + run_lag * 0.30, 0.34 - run_lag * 0.28)
        r_el = (0.56, 0.52 + bob - run * 0.24, 0.16 + run * 0.22)
        r_ha = (0.48, 0.82 + bob - run_lag * 0.30, 0.34 + run_lag * 0.28)
        l_kn = (-0.26, -0.44 + bob - run * 0.22, 0.28 + run * 0.30)
        l_ft = (-0.26, -0.96 + bob - run * 0.28, -0.05 + run * 0.42)
        r_kn = (0.26, -0.44 + bob + run * 0.22, 0.28 - run * 0.30)
        r_ft = (0.26, -0.96 + bob + run * 0.28, -0.05 - run * 0.42)
    elif pose == "push_operate":
        # Active operating stance leaning forward pushing a lever/workpiece with subtle weight transfer
        drv = math.sin(t * 4.2) * 0.045
        drv_lag = math.sin(t * 4.2 - 0.50) * 0.055
        torso_pitch = 0.24 + 0.025 * breath
        torso_roll = -0.04 - sway * 0.45
        head_pitch = -0.14 + 0.03 * breath_lag
        pelvis = (sway * 0.7 - 0.04, -0.10 + bob * 0.6, -0.08)
        chest = (sway * 0.4 + 0.04, 0.46 + bob * 1.1, 0.16)
        head = (sway_lag * 0.5 + 0.08, 1.12 + bob + head_lag, 0.28)
        l_sh = (-0.42 + chest[0], 0.68 + bob + sh_lift, 0.12)
        r_sh = (0.42 + chest[0], 0.70 + bob + sh_lift, 0.18)
        l_el = (-0.50 + chest[0], 0.44 + bob + drv * 0.5, 0.36)
        l_ha = (-0.18 + chest[0], 0.42 + bob + drv_lag * 0.5, 0.74)
        r_el = (0.52 + chest[0], 0.48 + bob + drv, 0.42)
        r_ha = (0.44 + chest[0], 0.44 + bob + drv_lag, 0.84)
        l_kn = (-0.26 + sway * 0.4, -0.60, 0.16)
        l_ft = (-0.30, -1.16, -0.14)
        r_kn = (0.24 + sway * 0.4, -0.58, 0.30)
        r_ft = (0.26, -1.16, 0.20)
    elif pose == "excited_point":
        # Energetic rhythmic double-beat emphasis pointing with bouncy knees & lively head nod!
        beat_w = math.sin(t * 7.2)
        beat_lag = math.sin(t * 7.2 - 0.55)
        bounce = abs(math.sin(t * 3.6)) * 0.055
        torso_pitch = 0.12 + 0.04 * beat_w
        torso_roll = -0.08 - sway * 0.55
        head_pitch = -0.05 + 0.06 * beat_lag
        pelvis = (sway * 0.9 + 0.04, -0.05 + bounce * 0.7, 0.02)
        chest = (sway * 0.6 + 0.08, 0.52 + bounce, 0.10)
        head = (sway_lag * 0.8 + 0.10, 1.20 + bounce + head_lag, 0.15)
        l_sh = (-0.42 + chest[0], 0.74 + bounce + sh_lift, 0.06)
        r_sh = (0.44 + chest[0], 0.78 + bounce + sh_lift, 0.12)
        l_el = (-0.64 + sway * 0.4, 0.54 + bounce - beat_w * 0.05, 0.14)
        l_ha = (-0.54 + sway * 0.3, 0.82 + bounce - beat_lag * 0.08, 0.26)
        r_el = (0.80 + chest[0] + beat_w * 0.05, 0.84 + bounce + beat_w * 0.07, 0.22)
        r_ha = (1.18 + chest[0] + beat_lag * 0.09, 1.02 + bounce + beat_lag * 0.11, 0.36)
        l_kn = (-0.26 + sway * 0.5, -0.58 + bounce * 0.3, 0.18)
        l_ft = (-0.28, -1.16, -0.04)
        r_kn = (0.26 + sway * 0.5, -0.56 + bounce * 0.3, 0.24)
        r_ft = (0.28, -1.16, 0.14)
    elif pose == "double_take":
        # Crisp animated disbelief recoil: lifted shoulders, asymmetric hands up, sharp tilted head!
        shiver = math.sin(t * 14.0) * 0.022
        shiver_lag = math.sin(t * 14.0 - 0.60) * 0.032
        torso_pitch = -0.16 + 0.03 * breath
        torso_roll = 0.12 + sway * 0.4
        head_yaw = -0.14 + math.sin(t * 5.2) * 0.08
        head_pitch = 0.12
        pelvis = (-0.08 + sway * 0.5, -0.12 + bob * 0.6, -0.10)
        chest = (-0.12 + sway * 0.3, 0.46 + bob, -0.18)
        head = (-0.16 + sway_lag * 0.4, 1.16 + bob + head_lag, -0.22)
        l_sh = (-0.50, 0.72 + bob + sh_lift, -0.14)
        r_sh = (0.34, 0.74 + bob + sh_lift, -0.12)
        l_el = (-0.82, 0.84 + bob + shiver, 0.14)
        l_ha = (-0.72, 1.20 + bob + shiver_lag, 0.32)
        r_el = (0.68, 0.78 + bob - shiver, 0.22)
        r_ha = (0.64, 1.18 + bob - shiver_lag, 0.42)
        l_kn = (-0.30, -0.60, 0.20)
        l_ft = (-0.32, -1.16, -0.16)
        r_kn = (0.22, -0.58, 0.28)
        r_ft = (0.26, -1.16, 0.14)
    elif pose == "celebrate_hop":
        # Joyful rhythmic fist-pump victory hop with knee tuck & elastic hand follow-through!
        phase = t * 5.8
        hop = max(0.0, math.sin(phase)) ** 1.35
        arm_p = math.sin(phase - 0.45)
        arm_lag = math.sin(phase - 0.85)
        y_off = hop * 0.26
        torso_pitch = -0.06 - hop * 0.08
        torso_roll = math.sin(phase * 0.5) * 0.08
        head_pitch = 0.06 + hop * 0.08
        pelvis = (sway * 0.6, y_off, 0.0)
        chest = (sway * 0.4, 0.58 + y_off + hop * 0.04, 0.03)
        head = (sway_lag * 0.5, 1.28 + y_off + hop * 0.06, 0.05)
        l_sh = (-0.44 + chest[0], 0.82 + y_off + hop * 0.05, 0.02)
        r_sh = (0.44 + chest[0], 0.82 + y_off + hop * 0.05, 0.02)
        l_el = (-0.76 + chest[0], 1.06 + y_off + arm_p * 0.12, 0.18)
        l_ha = (-0.64 + chest[0], 1.50 + y_off + arm_lag * 0.16, 0.28)
        r_el = (0.76 + chest[0], 1.06 + y_off - arm_p * 0.08, 0.18)
        r_ha = (0.64 + chest[0], 1.50 + y_off - arm_lag * 0.12, 0.28)
        # Knees bend nicely on landing and tuck gracefully at peak hop!
        l_kn = (-0.28, -0.52 + y_off + hop * 0.16, 0.16 + hop * 0.24)
        l_ft = (-0.28, -1.16 + y_off * 0.92 + hop * 0.10, -0.02 - hop * 0.10)
        r_kn = (0.28, -0.52 + y_off + hop * 0.16, 0.16 + hop * 0.24)
        r_ft = (0.28, -1.16 + y_off * 0.92 + hop * 0.10, -0.02 - hop * 0.10)
    else:
        # Expressive "explain" pose: natural 3D gesturing arc with elbow->wrist follow-through!
        g_el = math.sin(t * 3.4) * 0.045
        g_ha = math.sin(t * 3.4 - 0.60) * 0.080
        g_z = math.cos(t * 3.4 - 0.60) * 0.045
        l_el = (-0.54 + sway * 0.5, 0.42 + bob - g_el * 0.4, 0.10)
        l_ha = (-0.44 + sway * 0.3, 0.14 + bob * 0.7 - g_ha * 0.35, 0.24)
        r_el = (0.60 + chest[0], 0.58 + bob + g_el, 0.20)
        r_ha = (0.84 + chest[0] + g_z, 0.82 + bob + g_ha, 0.34 + g_z)

    return {
        "pelvis": pelvis,
        "chest": chest,
        "head": head,
        "l_sh": l_sh,
        "r_sh": r_sh,
        "l_hip": l_hip,
        "r_hip": r_hip,
        "l_el": l_el,
        "l_ha": l_ha,
        "r_el": r_el,
        "r_ha": r_ha,
        "l_kn": l_kn,
        "l_ft": l_ft,
        "r_kn": r_kn,
        "r_ft": r_ft,
        "torso_pitch": torso_pitch,
        "torso_roll": torso_roll,
        "head_yaw": head_yaw,
        "head_pitch": head_pitch,
    }


def add_crash_test_dummy(
    scene: Scene3D,
    pos: tuple[float, float, float] = (0.0, 0.0, 0.0),
    scale: float = 1.0,
    yaw: float = 0.0,
    pose: str = "explain",
    emotion: str = "engineer",
    t: float = 0.0,
    tilt_z: float = 0.0,
    ground_shadow: bool = True,
    show_legs: bool = True,
    pose_to: str | None = None,
    pose_blend: float = 0.0,
    look_yaw: float = 0.0,
    look_pitch: float = 0.0,
    lean_forward: float = 0.0,
    lean_side: float = 0.0,
    squash: float = 0.0,
    hop_y: float = 0.0,
    arm_energy: float = 1.0,
    visor_gaze: tuple[float, float] = (0.0, 0.0),
    l_hand_target: tuple[float, float, float] | None = None,
    r_hand_target: tuple[float, float, float] | None = None,
    hand_ik_weight: float = 1.0,
) -> dict[str, tuple[float, float, float]]:
    """Add sculpted studio 3D Crash-Test Dummy ('UNIT-01' v4.1) with 2-bone Hand IK, squash-stretch & gaze tracking.

    Returns exact world-space anchor positions (``l_hand``, ``r_hand``, ``head``, ``chest``)
    so scenes can attach held props directly to BOLT's hands or drive props via world-space IK.
    """
    j = _compute_pose_joints(pose, t)
    if pose_to is not None and pose_blend > 1e-4:
        j2 = _compute_pose_joints(pose_to, t)
        b = max(0.0, min(1.0, float(pose_blend)))
        # Pixar layered overlapping action with subtle anticipation & spring overshoot settle!
        b_core = _smoother(min(1.0, b * 1.18))
        b_torso = anticipate_overshoot(max(0.0, min(1.0, (b - 0.03) / 0.89)), anticipate=0.07, overshoot=0.10)
        b_elbow = anticipate_overshoot(max(0.0, min(1.0, (b - 0.07) / 0.88)), anticipate=0.09, overshoot=0.12)
        b_hand = anticipate_overshoot(max(0.0, min(1.0, (b - 0.12) / 0.88)), anticipate=0.10, overshoot=0.15)
        b_head = anticipate_overshoot(max(0.0, min(1.0, (b - 0.09) / 0.89)), anticipate=0.06, overshoot=0.11)

        for k in ("pelvis", "l_hip", "r_hip", "l_kn", "r_kn", "l_ft", "r_ft"):
            j[k] = _v_lerp(j[k], j2[k], b_core)  # type: ignore[arg-type]
        for k in ("chest", "l_sh", "r_sh"):
            j[k] = _v_lerp(j[k], j2[k], b_torso)  # type: ignore[arg-type]
        for k in ("l_el", "r_el"):
            j[k] = _v_lerp(j[k], j2[k], b_elbow)  # type: ignore[arg-type]
        for k in ("l_ha", "r_ha"):
            j[k] = _v_lerp(j[k], j2[k], b_hand)  # type: ignore[arg-type]
        j["head"] = _v_lerp(j["head"], j2["head"], b_head)  # type: ignore[arg-type]
        for k in ("torso_pitch", "torso_roll", "head_yaw", "head_pitch"):
            j[k] = float(j[k]) + (float(j2[k]) - float(j[k])) * b_torso  # type: ignore[arg-type]

    # Optional expressive arm/head energy boost (keeps default arm_energy=1.0 bit-identical for baseline poses!)
    if abs(float(arm_energy) - 1.0) > 1e-3:
        extra = (float(arm_energy) - 1.0)
        e_wave = math.sin(t * 5.2) * 0.055 * extra
        e_lag = math.sin(t * 5.2 - 0.55) * 0.085 * extra
        for k, dy in (("l_el", -e_wave * 0.6), ("l_ha", -e_lag * 0.7), ("r_el", e_wave), ("r_ha", e_lag)):
            px, py, pz = j[k]  # type: ignore[misc]
            j[k] = (px, py + dy, pz + e_wave * 0.35)

    # Dynamic upper-body waist articulation (lean forward/back + subtle organic side roll!)
    pelvis = j["pelvis"]  # type: ignore[assignment]
    waist_rx = float(j["torso_pitch"]) + float(lean_forward)  # type: ignore[arg-type]
    waist_rz = float(j["torso_roll"]) + float(lean_side)  # type: ignore[arg-type]
    R_waist = rot_matrix(waist_rx, 0.0, waist_rz)
    p_arr = np.array(pelvis, dtype=np.float32)

    def _upper(pt: tuple[float, float, float]) -> tuple[float, float, float]:
        rel = np.array(pt, dtype=np.float32) - p_arr
        return tuple((p_arr + R_waist @ rel).tolist())

    chest = _upper(j["chest"])  # type: ignore[arg-type]
    head = _upper(j["head"])  # type: ignore[arg-type]
    l_sh = _upper(j["l_sh"])  # type: ignore[arg-type]
    r_sh = _upper(j["r_sh"])  # type: ignore[arg-type]
    l_el = _upper(j["l_el"])  # type: ignore[arg-type]
    r_el = _upper(j["r_el"])  # type: ignore[arg-type]
    l_ha = _upper(j["l_ha"])  # type: ignore[arg-type]
    r_ha = _upper(j["r_ha"])  # type: ignore[arg-type]

    l_hip = j["l_hip"]  # type: ignore[assignment]
    r_hip = j["r_hip"]  # type: ignore[assignment]
    l_kn = j["l_kn"]  # type: ignore[assignment]
    r_kn = j["r_kn"]  # type: ignore[assignment]
    l_ft = j["l_ft"]  # type: ignore[assignment]
    r_ft = j["r_ft"]  # type: ignore[assignment]

    # Volume-preserving squash & stretch anchored cleanly at floor boot plane (y = -1.16) + optional hop_y lift!
    sxz, sy = squash_stretch(squash) if abs(float(squash)) > 1e-4 else (1.0, 1.0)
    eff_hop = max(0.0, float(hop_y))
    floor_y = -1.16

    R = rot_matrix(0.0, yaw, tilt_z)
    origin = np.array(pos, dtype=np.float32)

    def _pt(x: float, y: float, z: float) -> tuple[float, float, float]:
        sx = x * sxz
        sy_pos = floor_y + (y - floor_y) * sy + eff_hop
        sz = z * sxz
        v = np.array([sx * scale, sy_pos * scale, sz * scale], dtype=np.float32)
        return tuple((origin + R @ v).tolist())

    # Grounded soft ambient-occlusion contact shadow beneath boots (shrinks & softens organically when hopping!)
    if ground_shadow and show_legs and pose not in ("panic_freefall", "pilot_sub", "drive_car", "drive_car_relief", "drive_car_shock"):
        air_h = eff_hop + max(0.0, float(pelvis[1]))
        sh_scale = max(0.55, 1.0 - air_h * 0.45)
        sh_op = max(0.22, 0.52 * (1.0 - air_h * 0.55))
        shadow_v = np.array([pelvis[0] * 0.5 * scale, -1.24 * scale, 0.0], dtype=np.float32)
        scene.add_ground_shadow(tuple((origin + R @ shadow_v).tolist()), 0.64 * scale * sh_scale, 0.56 * scale * sh_scale, opacity=sh_op)

    # Sculpted 3D Torso, Chrome Belt Ring & Pelvis (follows articulated spine!)
    torso_top = _v_lerp(pelvis, chest, 0.90)
    belt_b = _v_lerp(pelvis, chest, 0.24)
    belt_t = _v_lerp(pelvis, chest, 0.38)
    scene.add_capsule(_pt(*pelvis), _pt(*torso_top), 0.23 * scale * sxz, 0.31 * scale * sxz, DUMMY_SHELL_ALT, metallic=0.42, rim_rgb=DUMMY_RIM, segments=14)
    scene.add_sphere(_pt(*pelvis), 0.25 * scale * sxz, DUMMY_JOINT, metallic=0.65)
    scene.add_cylinder(_pt(*belt_b), _pt(*belt_t), 0.26 * scale * sxz, 0.26 * scale * sxz, DUMMY_TRIM, segments=14, metallic=0.82, caps=False)

    # Chrome neck collar + recessed neck hydraulic piston following articulated chest -> head line
    collar = _v_lerp(chest, head, 0.42)
    neck_p = _v_lerp(chest, head, 0.56)
    scene.add_sphere(_pt(*collar), 0.15 * scale, DUMMY_TRIM, metallic=0.82, squash_y=0.55, depth_bias=0.06)
    scene.add_sphere(_pt(*neck_p), 0.11 * scale, DUMMY_JOINT, metallic=0.70, depth_bias=0.05)

    # Sculpted clearcoat chest shell + calibration target decal
    chest_front = (chest[0], chest[1] + 0.02, chest[2] + 0.04)
    chest_w = _pt(*chest_front)
    cu, cv, cr = scene.add_sphere(chest_w, 0.34 * scale * sxz, DUMMY_SHELL, metallic=0.45, squash_y=1.06 * (sy / max(0.7, sxz)))
    chest_z = scene.cam.project_point(_pt(chest_front[0], chest_front[1], chest_front[2] + 0.37))[2]
    scene.add_custom_2d(
        chest_z - 0.03,
        lambda c, _u=cu, _v=cv, _r=cr: _draw_quadrant_target(c, int(round(_u)), int(round(_v + _r * 0.05)), max(5, int(round(_r * 0.31)))),
    )

    # Glossy 3D Head + Bloom-lit Expressive Curved Glass Visor with independent look-tracking & visor gaze!
    head_w = _pt(*head)
    hu, hv, hr = scene.add_sphere(head_w, 0.38 * scale, DUMMY_SHELL, metallic=0.42, squash_y=1.06 * min(1.12, max(0.90, sy)), rim_rgb=DUMMY_RIM)
    head_front_z = scene.cam.project_point(_pt(head[0], head[1], head[2] + 0.42))[2]
    eff_head_yaw = yaw + float(j["head_yaw"]) + float(look_yaw)  # type: ignore[arg-type]
    yaw_bias = max(-0.88, min(0.88, math.sin(eff_head_yaw)))
    pitch_bias = float(j["head_pitch"]) + float(look_pitch) - waist_rx * 0.55  # type: ignore[arg-type]
    vg = (float(visor_gaze[0]), float(visor_gaze[1]))
    scene.add_custom_2d(
        head_front_z - 0.04,
        lambda c, _u=hu, _v=hv, _r=hr, _em=emotion, _t=t, _yb=yaw_bias, _pb=pitch_bias, _vg=vg: _draw_dummy_face_visor(c, _u, _v, _r, _em, _t, _yb, 1.0, False, _pb, _vg),
        bloom_fn=lambda b, _u=hu, _v=hv, _r=hr, _em=emotion, _t=t, _yb=yaw_bias, _pb=pitch_bias, _vg=vg: _draw_dummy_face_visor(b, _u, _v, _r, _em, _t, _yb, 0.25, True, _pb, _vg),
    )

    # Articulated 3D Arms with machined titanium joints + optional analytic 2-bone World-Space Hand IK!
    l_sh_w, l_el_w, l_ha_w = _pt(*l_sh), _pt(*l_el), _pt(*l_ha)
    r_sh_w, r_el_w, r_ha_w = _pt(*r_sh), _pt(*r_el), _pt(*r_ha)

    w_ik = _smoother(max(0.0, min(1.0, float(hand_ik_weight))))
    if w_ik > 1e-4:
        upper_len = 0.48 * scale
        lower_len = 0.48 * scale
        if l_hand_target is not None:
            l_pole = tuple((R @ np.array([-0.72, -0.56, -0.40], dtype=np.float32)).tolist())
            ik_el, ik_ha = solve_two_bone_ik(l_sh_w, l_hand_target, upper_len, lower_len, pole_dir=l_pole)
            l_el_w = _v_lerp(l_el_w, ik_el, w_ik)
            l_ha_w = _v_lerp(l_ha_w, ik_ha, w_ik)
        if r_hand_target is not None:
            r_pole = tuple((R @ np.array([0.72, -0.56, -0.40], dtype=np.float32)).tolist())
            ik_el, ik_ha = solve_two_bone_ik(r_sh_w, r_hand_target, upper_len, lower_len, pole_dir=r_pole)
            r_el_w = _v_lerp(r_el_w, ik_el, w_ik)
            r_ha_w = _v_lerp(r_ha_w, ik_ha, w_ik)

    for sh_w, el_w, ha_w in ((l_sh_w, l_el_w, l_ha_w), (r_sh_w, r_el_w, r_ha_w)):
        scene.add_sphere(sh_w, 0.145 * scale, DUMMY_JOINT, metallic=0.68)
        scene.add_capsule(sh_w, el_w, 0.11 * scale, 0.095 * scale, DUMMY_SHELL, metallic=0.42, segments=12)
        scene.add_sphere(el_w, 0.108 * scale, DUMMY_JOINT, metallic=0.68)
        scene.add_capsule(el_w, ha_w, 0.095 * scale, 0.082 * scale, DUMMY_SHELL, metallic=0.42, segments=12)
        scene.add_sphere(ha_w, 0.115 * scale, DUMMY_JOINT, metallic=0.62)

    # Articulated 3D Legs & Industrial Boots
    if show_legs:
        for hip, kn, ft in ((l_hip, l_kn, l_ft), (r_hip, r_kn, r_ft)):
            scene.add_sphere(_pt(*hip), 0.135 * scale, DUMMY_JOINT, metallic=0.68)
            scene.add_capsule(_pt(*hip), _pt(*kn), 0.135 * scale, 0.112 * scale, DUMMY_SHELL, metallic=0.42, segments=12)
            scene.add_sphere(_pt(*kn), 0.118 * scale, DUMMY_JOINT, metallic=0.68)
            scene.add_capsule(_pt(*kn), _pt(*ft), 0.105 * scale, 0.092 * scale, DUMMY_SHELL, metallic=0.42, segments=12)
            scene.add_sphere(_pt(ft[0], ft[1] - 0.04, ft[2] + 0.09), 0.13 * scale, DUMMY_JOINT, metallic=0.65, squash_y=0.70)

    return {
        "l_hand": l_ha_w,
        "r_hand": r_ha_w,
        "l_elbow": l_el_w,
        "r_elbow": r_el_w,
        "head": head_w,
        "chest": chest_w,
    }
