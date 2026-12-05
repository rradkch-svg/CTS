"""Sculpted Studio 3D Crash-Test Dummy Mascot ('BOLT' v5) for FailSafe Lab.

Features clearcoat HDRI-shaded amber-gold polymer shell, machined titanium ear-pods with
cyan LED temple rings, sculpted shoulder pauldrons & wrist cuffs, under-clearcoat curved
chest calibration emblem, zero-self-clipping 2-bone 3D Hand IK, and a deeply recessed
curved smoked-glass 3D visor with soft volumetric OLED eyes behind glossy studio glass.
"""

from __future__ import annotations

import math

import cv2
import numpy as np

from cts_factory.engine.motion import (
    anticipate_overshoot,
    blend_hand_arc,
    enforce_arm_body_clearance,
    solve_two_bone_ik,
    squash_stretch,
)
from cts_factory.engine.renderer3d import Scene3D, rot_matrix

DUMMY_SHELL = (246, 188, 48)       # Satin clearcoat crash-test gold-amber
DUMMY_SHELL_ALT = (218, 154, 34)   # Sculpted lower torso polymer
DUMMY_JOINT = (44, 56, 74)         # Machined dark titanium ball joints & ear-pods
DUMMY_TRIM = (182, 198, 218)       # Brushed chrome accent rings & visor bezel
DUMMY_SOLE = (26, 32, 42)          # Vulcanized dark rubber boot sole
DUMMY_RIM = (90, 225, 255)         # Studio cyan Fresnel rim light
DUMMY_LED_CYAN = (40, 232, 255)    # Ear-pod temple micro-LED ring


def _sdf_rounded_box(px: np.ndarray, py: np.ndarray, bx: float, by: float, r: float) -> np.ndarray:
    """Exact 2D signed distance field of a smoothly rounded rectangle / pill centered at (0, 0)."""
    qx = np.abs(px) - max(1e-4, bx - r)
    qy = np.abs(py) - max(1e-4, by - r)
    out_d = np.sqrt(np.maximum(qx, 0.0) ** 2 + np.maximum(qy, 0.0) ** 2)
    in_d = np.minimum(np.maximum(qx, qy), 0.0)
    return out_d + in_d - r


def _sdf_arc(
    px: np.ndarray,
    py: np.ndarray,
    cx: float,
    cy: float,
    radius: float,
    center_angle: float,
    half_span: float,
    thickness: float,
) -> np.ndarray:
    """Exact 2D signed distance field of a thick curved crescent arc with smoothly rounded endcaps."""
    dx = px - cx
    dy = py - cy
    # Rotate coordinates so the arc is symmetric around +Y (angle = pi/2)
    ca = math.cos(center_angle - math.pi * 0.5)
    sa = math.sin(center_angle - math.pi * 0.5)
    rx = dx * ca + dy * sa
    ry = -dx * sa + dy * ca
    rx_abs = np.abs(rx)

    sc_x = math.sin(half_span)
    sc_y = math.cos(half_span)
    # Inside angular span -> radial distance to ring; outside -> distance to rounded endcap!
    in_span = (sc_y * rx_abs) < (sc_x * ry)
    d_ring = np.abs(np.sqrt(rx_abs * rx_abs + ry * ry) - radius)
    d_cap = np.sqrt((rx_abs - sc_x * radius) ** 2 + (ry - sc_y * radius) ** 2)
    return np.where(in_span, d_ring, d_cap) - thickness


def _render_curved_chest_emblem_3d(
    canvas: np.ndarray,
    u: float,
    v: float,
    pr_x: float,
    pr_y: float,
    yaw_rad: float,
    pitch_rad: float = 0.0,
) -> None:
    """Sphere-projected, studio-lit crash-test calibration emblem baked UNDER the clearcoat lacquer."""
    if pr_x < 10.0 or pr_y < 10.0:
        return
    H, W = canvas.shape[:2]
    x0 = max(0, int(math.floor(u - pr_x * 0.85)))
    y0 = max(0, int(math.floor(v - pr_y * 0.85)))
    x1 = min(W, int(math.ceil(u + pr_x * 0.85)) + 1)
    y1 = min(H, int(math.ceil(v + pr_y * 0.85)) + 1)
    if x1 <= x0 + 3 or y1 <= y0 + 3:
        return

    yy, xx = np.mgrid[y0:y1, x0:x1].astype(np.float32)
    sx = (xx - u) / max(1.0, pr_x)
    sy = -((yy - v) / max(1.0, pr_y))
    r2 = sx * sx + sy * sy
    inside = r2 <= 0.96
    if not bool(np.any(inside)):
        return
    sz = np.sqrt(np.maximum(0.0, 1.0 - np.minimum(r2, 1.0)))

    # Rotate camera-space sphere point into chest-local coordinates so decal foreshortens accurately in 3D!
    cy, sy_r = math.cos(-yaw_rad), math.sin(-yaw_rad)
    lx = cy * sx + sy_r * sz
    lz_y = -sy_r * sx + cy * sz
    cp, sp = math.cos(pitch_rad), math.sin(pitch_rad)
    ly = cp * sy - sp * lz_y
    lz = sp * sy + cp * lz_y

    emblem_r = 0.30
    d2 = lx * lx + (ly + 0.04) ** 2
    rad = np.sqrt(d2)
    front = inside & (lz > 0.12) & (rad <= emblem_r * 1.14)
    if not bool(np.any(front)):
        return

    # Crisp enameled metallic badge under clearcoat (dark gunmetal + warm champagne-gold quadrants + chrome rim)
    q_mask = ((lx >= 0.0) & ((ly + 0.04) >= 0.0)) | ((lx < 0.0) & ((ly + 0.04) < 0.0))
    c_dark = np.array([22.0, 24.0, 30.0], dtype=np.float32)
    c_gold = np.array([128.0, 214.0, 250.0], dtype=np.float32)
    c_ring = np.array([205.0, 218.0, 232.0], dtype=np.float32)

    albedo = np.where(q_mask[:, :, None], c_gold[None, None, :], c_dark[None, None, :])
    outer_dark = (rad > emblem_r * 0.88) & (rad <= emblem_r * 0.99)
    ring_band = (rad > emblem_r * 0.99) & (rad <= emblem_r * 1.11)
    albedo = np.where(outer_dark[:, :, None], c_dark[None, None, :] * 0.75, albedo)
    albedo = np.where(ring_band[:, :, None], c_ring[None, None, :], albedo)
    cross = (np.abs(lx) < 0.020) | (np.abs(ly + 0.04) < 0.020)
    albedo = np.where((cross & (rad <= emblem_r * 0.92))[:, :, None], c_dark[None, None, :] * 0.60, albedo)

    # Apply the EXACT same 3-point clearcoat lighting & specular sheen OVER the painted emblem!
    ndotl = np.clip((sx * -0.44 + sy * 0.64 + sz * 0.63) * 0.60 + 0.40, 0.0, 1.0) ** 1.35
    ndoth = np.clip(sx * -0.256 + sy * 0.372 + sz * 0.892, 0.0, 1.0)
    coat = (ndoth ** 62.0) * 0.45
    lit = albedo * (0.24 + 0.86 * ndotl)[:, :, None] + 255.0 * coat[:, :, None]

    # Soft anti-aliased outer edge blending smoothly into chest lacquer
    edge_px = max(0.018, 1.4 / max(12.0, pr_x))
    alpha = np.clip((emblem_r * 1.11 - rad) / edge_px, 0.0, 1.0) * front.astype(np.float32) * 0.95
    roi = canvas[y0:y1, x0:x1].astype(np.float32)
    canvas[y0:y1, x0:x1] = np.clip(lit * alpha[:, :, None] + roi * (1.0 - alpha[:, :, None]), 0, 255).astype(np.uint8)


def _render_curved_glass_visor_3d(
    canvas: np.ndarray,
    u: float,
    v: float,
    pr_x: float,
    pr_y: float,
    emotion: str,
    t: float,
    head_yaw: float = 0.0,
    head_pitch: float = 0.0,
    visor_gaze: tuple[float, float] = (0.0, 0.0),
    scale_factor: float = 1.0,
    bloom_only: bool = False,
) -> None:
    """Per-pixel true 3D spherical recessed smoked-glass visor + soft volumetric OLED eyes behind glossy curved glass.

    Matches the EVE (WALL-E) / Astro Bot studio aesthetic:
    - Visor aperture, beveled brushed-titanium bezel rim, and recessed cavity shadow wrap authentically
      around the 3D helmet sphere as BOLT turns or tilts his head.
    - Expressive OLED eyes are computed via analytical SDFs in visor-curved UV space with smooth vertical
      luminous gradients and subtle micro-OLED texture (zero flat stick eyebrows or cartoon mouths).
    - Curved studio dual-softbox & Fresnel glass reflections composite OVER the eyes so they visibly glow
      from INSIDE the dark curved helmet visor.
    """
    sf = float(scale_factor)
    rx_s = pr_x * sf
    ry_s = pr_y * sf
    if rx_s < 4.5 or ry_s < 4.5:
        return

    H, W = canvas.shape[:2]
    cu = u * sf
    cv_y = v * sf
    x0 = max(0, int(math.floor(cu - rx_s - 2)))
    y0 = max(0, int(math.floor(cv_y - ry_s - 2)))
    x1 = min(W, int(math.ceil(cu + rx_s + 2)) + 1)
    y1 = min(H, int(math.ceil(cv_y + ry_s + 2)) + 1)
    if x1 <= x0 + 3 or y1 <= y0 + 3:
        return

    yy, xx = np.mgrid[y0:y1, x0:x1].astype(np.float32)
    sx = (xx - cu) / max(1.0, rx_s)
    sy = -((yy - cv_y) / max(1.0, ry_s))
    r2 = sx * sx + sy * sy
    on_sphere = r2 <= 0.985
    if not bool(np.any(on_sphere)):
        return
    sz = np.sqrt(np.maximum(0.0, 1.0 - np.minimum(r2, 1.0)))

    # Transform camera-space normal (sx, sy, sz) into head-local (lx, ly, lz) via inverse yaw & pitch!
    yaw_c = max(-1.18, min(1.18, float(head_yaw)))
    pitch_c = max(-0.48, min(0.48, float(head_pitch)))
    cy_r, sy_r = math.cos(-yaw_c), math.sin(-yaw_c)
    lx = cy_r * sx + sy_r * sz
    lz_y = -sy_r * sx + cy_r * sz
    cp_r, sp_r = math.cos(pitch_c), math.sin(pitch_c)
    ly = cp_r * sy - sp_r * lz_y
    lz = sp_r * sy + cp_r * lz_y

    # Sleek rounded-shield visor aperture on the front of the helmet (wider across brows, gently tapered toward chin)
    ly_c = ly + 0.075
    w_ap = 0.67 + 0.08 * np.clip(ly_c, -0.55, 0.55)
    h_ap = 0.54
    d_vis = (np.power(np.abs(lx) / w_ap, 3.2) + np.power(np.abs(ly_c) / h_ap, 3.2)) ** (1.0 / 3.2)

    front_mask = on_sphere & (lz > 0.06)
    in_outer = front_mask & (d_vis <= 1.13)
    if not bool(np.any(in_outer)):
        return

    # --- SOFT VOLUMETRIC OLED EYES (curved head-local UV coordinates + live gaze tracking!) ---
    gx = max(-1.0, min(1.0, float(visor_gaze[0]))) * 0.11
    gy = max(-1.0, min(1.0, float(visor_gaze[1]))) * 0.085
    ex_sep = 0.235
    ey_base = -0.015 + gy

    # Organic double-blink cycle
    cyc = (t * 0.92) % 4.6
    blink = 0.16 if (cyc < 0.10 or (2.16 < cyc < 2.25)) else 1.0

    lx_l = lx - (-ex_sep + gx)
    lx_r = lx - (+ex_sep + gx)
    ly_e = ly_c - ey_base

    if emotion in ("panic", "shock"):
        # Concept #2: Tall radiant wide-eyed cyan-to-warm-amber glowing ovals with micro-tremor
        jit = math.sin(t * 42.0) * 0.012
        sdf_l = _sdf_rounded_box(lx_l - jit, ly_e, 0.158, 0.240, 0.142)
        sdf_r = _sdf_rounded_box(lx_r - jit, ly_e, 0.158, 0.240, 0.142)
        sdf = np.minimum(sdf_l, sdf_r)
        # Vivid sky-cyan top -> warm golden-amber bottom (BGR), calibrated so bloom preserves rich color gradient!
        col_top = np.array([255.0, 224.0, 72.0], dtype=np.float32)
        col_bot = np.array([112.0, 204.0, 255.0], dtype=np.float32)
        glow_boost = 1.04
    elif emotion == "brace":
        # Concept #3: Smooth thick glowing warm honey-amber strained crescents (zero jagged lines!)
        sdf_l = _sdf_arc(lx_l, ly_e + 0.02, 0.0, -0.14, 0.165, math.pi * 0.5 - 0.14, 0.78, 0.044)
        sdf_r = _sdf_arc(lx_r, ly_e + 0.02, 0.0, -0.14, 0.165, math.pi * 0.5 + 0.14, 0.78, 0.044)
        sdf = np.minimum(sdf_l, sdf_r)
        col_top = np.array([105.0, 222.0, 255.0], dtype=np.float32)
        col_bot = np.array([42.0, 160.0, 255.0], dtype=np.float32)
        glow_boost = 1.04
    elif emotion in ("excited", "relief"):
        # Concept #4: Joyful thick emerald-mint upward happy crescents (Astro Bot / EVE smile eyes!)
        bounce_e = abs(math.sin(t * 8.5)) * 0.024 if emotion == "excited" else 0.0
        sdf_l = _sdf_arc(lx_l, ly_e - bounce_e, 0.0, -0.095, 0.142, math.pi * 0.5, 1.16, 0.045)
        sdf_r = _sdf_arc(lx_r, ly_e - bounce_e, 0.0, -0.095, 0.142, math.pi * 0.5, 1.16, 0.045)
        sdf = np.minimum(sdf_l, sdf_r)
        col_top = np.array([185.0, 255.0, 118.0], dtype=np.float32)
        col_bot = np.array([135.0, 238.0, 205.0], dtype=np.float32)
        glow_boost = 1.05
    elif emotion == "curious":
        # Concept #1: Expressive asymmetric curiosity — sleek narrowed left pill + taller bright right pill!
        sdf_l = _sdf_rounded_box(lx_l, ly_e + 0.01, 0.142, max(0.032, 0.068 * blink), max(0.026, 0.052 * blink))
        sdf_r = _sdf_rounded_box(lx_r, ly_e - 0.01, 0.118, max(0.036, 0.168 * blink), max(0.030, 0.098 * blink))
        sdf = np.minimum(sdf_l, sdf_r)
        col_top = np.array([255.0, 228.0, 82.0], dtype=np.float32)
        col_bot = np.array([128.0, 214.0, 255.0], dtype=np.float32)
        glow_boost = 1.03
    else:
        # Friendly engineer / CTA upright luminous rounded-pill OLED eyes
        sdf_l = _sdf_rounded_box(lx_l, ly_e, 0.125, max(0.034, 0.182 * blink), max(0.028, 0.105 * blink))
        sdf_r = _sdf_rounded_box(lx_r, ly_e, 0.125, max(0.034, 0.182 * blink), max(0.028, 0.105 * blink))
        sdf = np.minimum(sdf_l, sdf_r)
        if emotion == "cta":
            cheek = np.sqrt(lx_l * lx_l + (ly_e + 0.24) ** 2) - 0.155
            cheek_r = np.sqrt(lx_r * lx_r + (ly_e + 0.24) ** 2) - 0.155
            sdf = np.maximum(sdf, -np.minimum(cheek, cheek_r))
        col_top = np.array([255.0, 228.0, 78.0], dtype=np.float32)
        col_bot = np.array([130.0, 214.0, 255.0], dtype=np.float32)
        glow_boost = 1.02

    # Smooth anti-aliased OLED core + soft volumetric cavity scatter halo
    aa_w = max(0.018, 1.5 / max(18.0, rx_s))
    eye_core = np.clip(0.5 - sdf / aa_w, 0.0, 1.0)
    eye_hot = np.clip(0.5 - (sdf + 0.032) / (aa_w * 2.0), 0.0, 1.0)
    eye_halo = np.exp(-np.maximum(0.0, sdf) * 14.5) * 0.34
    # Subtle OLED micro-scanline modulation (4%) so close-ups feel like a real recessed micro-display
    scan = 0.96 + 0.04 * np.sin(yy * (2.6 / max(0.25, sf)))

    grad_t = np.clip((ly_e + 0.19) / 0.38, 0.0, 1.0)[:, :, None]
    eye_col = col_bot[None, None, :] * (1.0 - grad_t) + col_top[None, None, :] * grad_t
    # Rich saturated luminous center without clipping to solid white!
    eye_emission = (
        eye_col * (eye_core * 0.94 + eye_halo)[:, :, None]
        + 255.0 * (eye_hot * 0.10)[:, :, None]
    ) * (scan[:, :, None] * glow_boost)

    in_glass = front_mask & (d_vis <= 0.935)

    if bloom_only:
        # Emit soft eye glow only inside glass aperture into quarter-res optical bloom buffer
        bloom_add = np.clip(eye_emission * (in_glass.astype(np.float32)[:, :, None] * 0.56), 0.0, 255.0).astype(np.uint8)
        canvas[y0:y1, x0:x1] = cv2.add(canvas[y0:y1, x0:x1], bloom_add)
        return

    roi = canvas[y0:y1, x0:x1].astype(np.float32)
    out = roi.copy()

    # 1. Outer helmet recess groove (1.045 < d <= 1.125): darkens yellow helmet edge where bezel seats in!
    groove = front_mask & (d_vis > 1.035) & (d_vis <= 1.125)
    if bool(np.any(groove)):
        g_t = 1.0 - np.abs((d_vis - 1.075) / 0.048)
        g_shade = np.clip(g_t, 0.0, 1.0) * 0.46
        out = np.where(groove[:, :, None], out * (1.0 - g_shade[:, :, None]), out)

    # 2. Brushed Metallic Bezel Rim (0.925 < d <= 1.045) with real 3D chamfered bevel lighting!
    bezel_edge = max(0.022, 1.6 / max(18.0, rx_s))
    bezel_alpha = np.clip((1.045 - d_vis) / bezel_edge, 0.0, 1.0) * np.clip((d_vis - 0.915) / bezel_edge, 0.0, 1.0) * front_mask.astype(np.float32)
    if float(np.max(bezel_alpha)) > 1e-3:
        # Outward bevel normal tilted radially along aperture gradient so upper/lower lips catch real studio light
        bx = lx / np.maximum(0.15, w_ap)
        by = ly_c / np.maximum(0.15, h_ap)
        bm = np.sqrt(bx * bx + by * by + 1e-5)
        bnx = sx * 0.70 + (bx / bm) * 0.30
        bny = sy * 0.70 + (by / bm) * 0.30
        bnz = np.maximum(0.10, sz * 0.85)
        bn_inv = 1.0 / np.sqrt(bnx * bnx + bny * bny + bnz * bnz)
        bnx *= bn_inv
        bny *= bn_inv
        bnz *= bn_inv
        b_ndotl = np.clip((bnx * -0.44 + bny * 0.64 + bnz * 0.63) * 0.62 + 0.38, 0.0, 1.0) ** 1.3
        b_ndoth = np.clip(bnx * -0.256 + bny * 0.372 + bnz * 0.892, 0.0, 1.0)
        # Inner recess lip (d < 0.965) is darker gunmetal, outer chamfer is bright brushed silver
        outer_lip = np.clip((d_vis - 0.955) / 0.045, 0.0, 1.0)[:, :, None]
        bezel_base = np.array([186.0, 198.0, 212.0], dtype=np.float32) * outer_lip + np.array([34.0, 40.0, 48.0], dtype=np.float32) * (1.0 - outer_lip)
        bezel_col = bezel_base * (0.28 + 0.85 * b_ndotl)[:, :, None] + 255.0 * ((b_ndoth ** 42.0) * 0.55)[:, :, None]
        # Subtle cyan Fresnel edge catch on metallic bezel
        b_fres = ((1.0 - sz) ** 2.6) * 0.30
        bezel_col += np.array([245.0, 215.0, 115.0], dtype=np.float32)[None, None, :] * b_fres[:, :, None]
        ba = bezel_alpha[:, :, None]
        out = bezel_col * ba + out * (1.0 - ba)

    # 3. Deep Curved Smoked-Glass Cavity + Recessed OLED Eyes + Glossy Studio Glass Reflections OVER the Eyes!
    glass_alpha = np.clip((0.935 - d_vis) / bezel_edge, 0.0, 1.0) * front_mask.astype(np.float32)
    if float(np.max(glass_alpha)) > 1e-3:
        # Deep obsidian cavity with radial edge recess AO + helmet upper-brow overhang shadow
        cavity_ao = 1.0 - 0.58 * np.clip((d_vis - 0.62) / 0.32, 0.0, 1.0) ** 1.6
        brow_shadow = 1.0 - 0.38 * np.clip((ly_c - 0.16) / 0.38, 0.0, 1.0)
        cavity_col = np.array([18.0, 14.0, 12.0], dtype=np.float32)[None, None, :] * (cavity_ao * brow_shadow)[:, :, None]

        # Camera-space curved glass dome reflection vector R = 2*(N.V)*N - V
        ref_x = 2.0 * sz * sx
        ref_y = 2.0 * sz * sy
        # Dual curved studio softbox window reflections sweeping smoothly across the upper smoked glass dome!
        pane_left = np.exp(-(((ref_x + 0.44) ** 2) / 0.11 + ((ref_y - 0.56) ** 2) / 0.085)) * 0.42
        pane_right = np.exp(-(((ref_x - 0.46) ** 2) / 0.10 + ((ref_y - 0.54) ** 2) / 0.075)) * 0.25
        # Tight specular highlight glint on upper-left curvature of the smoked glass
        glint = np.exp(-(((ref_x + 0.52) ** 2) / 0.028 + ((ref_y - 0.64) ** 2) / 0.022)) * 0.38
        # Curved glass Fresnel rim reflection + subtle lower chin rim catchlight
        glass_fresnel = (np.clip(1.0 - sz, 0.0, 1.0) ** 2.65) * 0.34
        chin_bounce = np.exp(-(((ref_y + 0.68) ** 2) / 0.045 + (ref_x ** 2) / 0.45)) * 0.16

        # Mask studio reflections subtly under the recessed top rim overhang
        ref_mask = (0.35 + 0.65 * cavity_ao)
        glass_spec = (
            np.array([228.0, 218.0, 206.0], dtype=np.float32)[None, None, :] * ((pane_left + pane_right + glint) * ref_mask)[:, :, None]
            + np.array([215.0, 192.0, 138.0], dtype=np.float32)[None, None, :] * (glass_fresnel * ref_mask)[:, :, None]
            + np.array([150.0, 138.0, 124.0], dtype=np.float32)[None, None, :] * (chin_bounce * ref_mask)[:, :, None]
        )

        # Composite curved glass reflection OVER the recessed glowing OLED eyes (eliminates "pasted PNG" look!)
        glass_col = cavity_col + eye_emission + glass_spec * (1.0 - 0.24 * eye_core[:, :, None])
        ga = glass_alpha[:, :, None]
        out = glass_col * ga + out * (1.0 - ga)

    canvas[y0:y1, x0:x1] = np.clip(out, 0.0, 255.0).astype(np.uint8)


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
    """Backward-compatible wrapper routing legacy callers to the 3D curved smoked-glass visor shader."""
    head_yaw = math.asin(max(-0.95, min(0.95, float(yaw_bias))))
    _render_curved_glass_visor_3d(
        canvas,
        u=u,
        v=v,
        pr_x=pr,
        pr_y=pr * 1.10,
        emotion=emotion,
        t=t,
        head_yaw=head_yaw,
        head_pitch=pitch_bias,
        visor_gaze=visor_gaze,
        scale_factor=scale_factor,
        bloom_only=bloom_only,
    )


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
        l_el = (-0.64 + chest[0], 0.48 + bob + drv * 0.5, 0.12)
        l_ha = (-0.58 + chest[0], 0.24 + bob + drv_lag * 0.5, 0.36)
        r_el = (0.56 + chest[0], 0.48 + bob + drv, 0.40)
        r_ha = (0.48 + chest[0], 0.44 + bob + drv_lag, 0.82)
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
        r_el = (0.62 + chest[0] + beat_w * 0.04, 0.78 + bounce + beat_w * 0.06, 0.24)
        r_ha = (0.90 + chest[0] + beat_lag * 0.07, 0.96 + bounce + beat_lag * 0.09, 0.40)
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

    # Guarantee solid anatomical socket attachment matching BOLT's sleek lean-sturdy sculpted torso:
    l_hip = (pelvis[0] - 0.162, pelvis[1] - 0.072, pelvis[2])
    r_hip = (pelvis[0] + 0.162, pelvis[1] - 0.072, pelvis[2])
    l_sh = (
        chest[0] - 0.325,
        max(chest[1] + 0.110, min(chest[1] + 0.170, l_sh[1] - 0.065)),
        max(chest[2] - 0.040, min(chest[2] + 0.040, l_sh[2])),
    )
    r_sh = (
        chest[0] + 0.325,
        max(chest[1] + 0.110, min(chest[1] + 0.170, r_sh[1] - 0.065)),
        max(chest[2] - 0.040, min(chest[2] + 0.040, r_sh[2])),
    )
    head = (
        max(chest[0] - 0.08, min(chest[0] + 0.08, head[0])),
        min(chest[1] + 0.635, max(chest[1] + 0.585, head[1] - 0.055)),
        max(chest[2] - 0.08, min(chest[2] + 0.10, head[2])),
    )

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
    """Add sculpted studio 3D Crash-Test Dummy ('BOLT' v5.2) with unified sculpted torso, 3D curved visor & 2-bone IK.

    Returns exact world-space anchor positions (``l_hand``, ``r_hand``, ``head``, ``chest``)
    so scenes can attach held props directly to BOLT's hands or drive props via world-space IK.
    """
    j = _compute_pose_joints(pose, t)
    if pose_to is not None and pose_blend > 1e-4:
        j2 = _compute_pose_joints(pose_to, t)
        b = max(0.0, min(1.0, float(pose_blend)))
        # Hierarchical Pixar overlapping action: blend parent-to-child offset vectors at layered phases
        # so neck, shoulders, hips, elbows & hands NEVER stretch apart or detach mid-transition!
        b_core = _smoother(min(1.0, b * 1.15))
        b_torso = anticipate_overshoot(max(0.0, min(1.0, (b - 0.03) / 0.90)), anticipate=0.05, overshoot=0.08)
        b_elbow = anticipate_overshoot(max(0.0, min(1.0, (b - 0.06) / 0.89)), anticipate=0.06, overshoot=0.09)
        b_hand = anticipate_overshoot(max(0.0, min(1.0, (b - 0.10) / 0.90)), anticipate=0.07, overshoot=0.11)
        b_head = anticipate_overshoot(max(0.0, min(1.0, (b - 0.08) / 0.90)), anticipate=0.04, overshoot=0.08)

        def _vsub(a: tuple[float, float, float], c: tuple[float, float, float]) -> tuple[float, float, float]:
            return (a[0] - c[0], a[1] - c[1], a[2] - c[2])

        def _vadd(a: tuple[float, float, float], c: tuple[float, float, float]) -> tuple[float, float, float]:
            return (a[0] + c[0], a[1] + c[1], a[2] + c[2])

        p1, p2 = j["pelvis"], j2["pelvis"]  # type: ignore[assignment]
        pel_b = _v_lerp(p1, p2, b_core)  # type: ignore[arg-type]
        ch_b = _vadd(pel_b, _v_lerp(_vsub(j["chest"], p1), _vsub(j2["chest"], p2), b_torso))  # type: ignore[arg-type]
        hd_b = _vadd(ch_b, _v_lerp(_vsub(j["head"], j["chest"]), _vsub(j2["head"], j2["chest"]), b_head))  # type: ignore[arg-type]
        lsh_b = _vadd(ch_b, _v_lerp(_vsub(j["l_sh"], j["chest"]), _vsub(j2["l_sh"], j2["chest"]), b_torso))  # type: ignore[arg-type]
        rsh_b = _vadd(ch_b, _v_lerp(_vsub(j["r_sh"], j["chest"]), _vsub(j2["r_sh"], j2["chest"]), b_torso))  # type: ignore[arg-type]
        lel_b = _vadd(lsh_b, _v_lerp(_vsub(j["l_el"], j["l_sh"]), _vsub(j2["l_el"], j2["l_sh"]), b_elbow))  # type: ignore[arg-type]
        rel_b = _vadd(rsh_b, _v_lerp(_vsub(j["r_el"], j["r_sh"]), _vsub(j2["r_el"], j2["r_sh"]), b_elbow))  # type: ignore[arg-type]
        lha_b = _vadd(lel_b, _v_lerp(_vsub(j["l_ha"], j["l_el"]), _vsub(j2["l_ha"], j2["l_el"]), b_hand))  # type: ignore[arg-type]
        rha_b = _vadd(rel_b, _v_lerp(_vsub(j["r_ha"], j["r_el"]), _vsub(j2["r_ha"], j2["r_el"]), b_hand))  # type: ignore[arg-type]

        j["pelvis"] = pel_b
        j["l_hip"] = (pel_b[0] - 0.162, pel_b[1] - 0.072, pel_b[2])
        j["r_hip"] = (pel_b[0] + 0.162, pel_b[1] - 0.072, pel_b[2])
        j["chest"] = ch_b
        j["head"] = hd_b
        j["l_sh"] = lsh_b
        j["r_sh"] = rsh_b
        j["l_el"] = lel_b
        j["r_el"] = rel_b
        j["l_ha"] = lha_b
        j["r_ha"] = rha_b
        for k in ("l_kn", "r_kn", "l_ft", "r_ft"):
            j[k] = _v_lerp(j[k], j2[k], b_core)  # type: ignore[arg-type]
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
        scene.add_ground_shadow(tuple((origin + R @ shadow_v).tolist()), 0.62 * scale * sh_scale, 0.54 * scale * sh_scale, opacity=sh_op)

    # Unified Sculpted 3D Robotic Torso (lean-sturdy rounded-rectangular chest + recessed titanium waist + compact pelvis + flush emblem!)
    pelvis_w = _pt(*pelvis)
    chest_spine_w = _pt(*chest)
    head_w = _pt(*head)
    l_sh_w, l_el_w, l_ha_w = _pt(*l_sh), _pt(*l_el), _pt(*l_ha)
    r_sh_w, r_el_w, r_ha_w = _pt(*r_sh), _pt(*r_el), _pt(*r_ha)

    # Exact orthonormal spine transform locking the sculpted torso 100% to pelvis_w -> chest_spine_w in every pose!
    v_sp = np.array(chest_spine_w, dtype=np.float32) - np.array(pelvis_w, dtype=np.float32)
    sp_len = float(np.linalg.norm(v_sp))
    y_ax = v_sp / max(1e-5, sp_len)
    right_ref = (R @ R_waist @ np.array([1.0, 0.0, 0.0], dtype=np.float32)).astype(np.float32)
    z_ax = np.cross(right_ref, y_ax)
    zn = float(np.linalg.norm(z_ax))
    z_ax = (z_ax / zn) if zn > 1e-5 else (R @ np.array([0.0, 0.0, 1.0], dtype=np.float32))
    x_ax = np.cross(y_ax, z_ax)
    x_ax = x_ax / max(1e-5, float(np.linalg.norm(x_ax)))
    m_torso = np.stack([x_ax * (scale * sxz), y_ax * (sp_len / 0.56), z_ax * (scale * sxz)], axis=1).astype(np.float32)

    scene.add_sculpted_torso(
        pelvis_w,
        m_torso,
        shell_rgb=DUMMY_SHELL,
        waist_rgb=DUMMY_JOINT,
        trim_rgb=DUMMY_TRIM,
        rim_rgb=DUMMY_RIM,
        metallic_shell=0.45,
        show_emblem=True,
    )
    torso_center_w = tuple((np.array(pelvis_w, dtype=np.float32) + m_torso @ np.array([0.0, 0.34, 0.0], dtype=np.float32)).tolist())
    torso_z = scene.cam.depth_of(torso_center_w)

    # Hydraulic neck starts strictly at collarbone (0.34..0.78) with recessed depth_bias so it NEVER pops onto chest!
    neck_b = _v_lerp(chest, head, 0.34)
    neck_t = _v_lerp(chest, head, 0.78)
    scene.add_capsule(_pt(*neck_b), _pt(*neck_t), 0.125 * scale, 0.116 * scale, DUMMY_JOINT, metallic=0.74, segments=12, depth_bias=0.36)
    collar_b = _v_lerp(chest, head, 0.38)
    collar_t = _v_lerp(chest, head, 0.50)
    scene.add_cylinder(_pt(*collar_b), _pt(*collar_t), 0.132 * scale, 0.124 * scale, DUMMY_TRIM, segments=20, metallic=0.84, caps=True, depth_bias=0.38)

    chest_front = (chest[0], chest[1] + 0.02, chest[2] + 0.04)
    chest_w = _pt(*chest_front)

    # Glossy 3D Sculpted Helmet + Machined Titanium Ear-Pods (with Cyan LED Rings) + True Curved Glass OLED Visor!
    head_sq_y = 1.10 * min(1.12, max(0.90, sy))
    hu, hv, hr = scene.add_sphere(head_w, 0.382 * scale, DUMMY_SHELL, metallic=0.45, squash_y=head_sq_y, rim_rgb=DUMMY_RIM)
    eff_head_yaw = float(yaw) + float(j["head_yaw"]) + float(look_yaw)  # type: ignore[arg-type]
    pitch_bias = float(j["head_pitch"]) + float(look_pitch) - waist_rx * 0.55  # type: ignore[arg-type]
    vg = (float(visor_gaze[0]), float(visor_gaze[1]))

    # 3D Sculpted Titanium Ear-Pods with Cyan Temple LED Rings rotated in true 3D with the helmet!
    R_head_w = rot_matrix(-pitch_bias, eff_head_yaw, tilt_z)
    head_arr = np.array(head_w, dtype=np.float32)

    def _hpt(lx: float, ly: float, lz: float) -> tuple[float, float, float]:
        return tuple((head_arr + R_head_w @ np.array([lx * scale, ly * scale, lz * scale], dtype=np.float32)).tolist())

    for side_s in (-1.0, 1.0):
        # Sleek 24-segment dark anodized titanium ear-pod + brushed inner collar + razor-thin cyan LED ring
        scene.add_cylinder(_hpt(side_s * 0.34, -0.02, -0.02), _hpt(side_s * 0.388, -0.02, -0.02), 0.136 * scale, 0.130 * scale, DUMMY_JOINT, segments=24, metallic=0.80, caps=True)
        scene.add_cylinder(_hpt(side_s * 0.386, -0.02, -0.02), _hpt(side_s * 0.402, -0.02, -0.02), 0.122 * scale, 0.120 * scale, DUMMY_LED_CYAN, segments=24, metallic=0.25, emissive=0.78, caps=False, bloom=True)
        scene.add_cylinder(_hpt(side_s * 0.400, -0.02, -0.02), _hpt(side_s * 0.430, -0.02, -0.02), 0.112 * scale, 0.102 * scale, DUMMY_JOINT, segments=24, metallic=0.82, caps=True)
        scene.add_cylinder(_hpt(side_s * 0.428, -0.02, -0.02), _hpt(side_s * 0.436, -0.02, -0.02), 0.088 * scale, 0.082 * scale, DUMMY_TRIM, segments=20, metallic=0.88, caps=True)

    head_z = scene.cam.depth_of(head_w)
    scene.add_custom_2d(
        head_z - 0.08,
        lambda c, _u=hu, _v=hv, _rx=hr, _ry=hr * head_sq_y, _em=emotion, _t=t, _hy=eff_head_yaw, _hp=pitch_bias, _vg=vg: _render_curved_glass_visor_3d(
            c, _u, _v, _rx, _ry, _em, _t, _hy, _hp, _vg, 1.0, False
        ),
        bloom_fn=lambda b, _u=hu, _v=hv, _rx=hr, _ry=hr * head_sq_y, _em=emotion, _t=t, _hy=eff_head_yaw, _hp=pitch_bias, _vg=vg: _render_curved_glass_visor_3d(
            b, _u, _v, _rx, _ry, _em, _t, _hy, _hp, _vg, 0.25, True
        ),
    )

    # Articulated 3D Arms with Spherical-Arc 2-Bone IK + Mandatory Zero-Self-Clipping Clearance!
    upper_len = 0.48 * scale
    lower_len = 0.48 * scale
    fwd_w = tuple((R @ np.array([0.0, 0.0, 1.0], dtype=np.float32)).tolist())
    l_side_w = tuple((R @ np.array([-1.0, 0.0, 0.0], dtype=np.float32)).tolist())
    r_side_w = tuple((R @ np.array([1.0, 0.0, 0.0], dtype=np.float32)).tolist())
    l_pole = tuple((R @ np.array([-0.82, -0.52, -0.24], dtype=np.float32)).tolist())
    r_pole = tuple((R @ np.array([0.82, -0.52, -0.24], dtype=np.float32)).tolist())
    l_arc_hint = tuple((R @ np.array([-0.75, 0.15, 0.65], dtype=np.float32)).tolist())
    r_arc_hint = tuple((R @ np.array([0.75, 0.15, 0.65], dtype=np.float32)).tolist())

    w_ik = _smoother(max(0.0, min(1.0, float(hand_ik_weight))))
    if w_ik > 1e-4:
        if l_hand_target is not None:
            l_tgt_arc = blend_hand_arc(l_sh_w, l_ha_w, l_hand_target, w_ik, outward_hint=l_arc_hint)
            l_el_w, l_ha_w = solve_two_bone_ik(l_sh_w, l_tgt_arc, upper_len, lower_len, pole_dir=l_pole)
        if r_hand_target is not None:
            r_tgt_arc = blend_hand_arc(r_sh_w, r_ha_w, r_hand_target, w_ik, outward_hint=r_arc_hint)
            r_el_w, r_ha_w = solve_two_bone_ik(r_sh_w, r_tgt_arc, upper_len, lower_len, pole_dir=r_pole)

    # Guarantee ZERO self-penetration of elbow, forearm, or hand into BOLT's own torso or head!
    torso_clear_r = 0.305 * scale * sxz
    head_clear_r = 0.39 * scale
    arm_clear_r = 0.098 * scale
    l_el_w, l_ha_w = enforce_arm_body_clearance(
        l_sh_w,
        l_el_w,
        l_ha_w,
        torso_p0=pelvis_w,
        torso_p1=chest_spine_w,
        torso_r=torso_clear_r,
        head_c=head_w,
        head_r=head_clear_r,
        forward_dir=fwd_w,
        side_dir=l_side_w,
        len_upper=upper_len,
        len_lower=lower_len,
        pole_dir=l_pole,
        arm_r=arm_clear_r,
    )
    r_el_w, r_ha_w = enforce_arm_body_clearance(
        r_sh_w,
        r_el_w,
        r_ha_w,
        torso_p0=pelvis_w,
        torso_p1=chest_spine_w,
        torso_r=torso_clear_r,
        head_c=head_w,
        head_r=head_clear_r,
        forward_dir=fwd_w,
        side_dir=r_side_w,
        len_upper=upper_len,
        len_lower=lower_len,
        pole_dir=r_pole,
        arm_r=arm_clear_r,
    )

    upper_chest_w = tuple((np.array(pelvis_w, dtype=np.float32) + m_torso @ np.array([0.0, 0.68, 0.0], dtype=np.float32)).tolist())
    upper_chest_z = scene.cam.depth_of(upper_chest_w)

    for sh_w, el_w, ha_w in ((l_sh_w, l_el_w, l_ha_w), (r_sh_w, r_el_w, r_ha_w)):
        # Deterministic, zero-popping ball-joint layering: yellow sleeves stop cleanly at ball rims,
        # far-side shoulder stays stably behind the sculpted chest (pitch-invariant via upper_chest_z),
        # and near shoulder / elbow / hand stay stably locked in front of their own sleeve seams!
        u0, u1 = _v_lerp(sh_w, el_w, 0.25), _v_lerp(sh_w, el_w, 0.80)
        f0, f1 = _v_lerp(el_w, ha_w, 0.20), _v_lerp(el_w, ha_w, 0.80)
        z_sh = scene.cam.depth_of(sh_w)
        z_el = scene.cam.depth_of(el_w)
        z_ha = scene.cam.depth_of(ha_w)
        z_up = 0.5 * (scene.cam.depth_of(u0) + scene.cam.depth_of(u1))
        z_fo = 0.5 * (scene.cam.depth_of(f0) + scene.cam.depth_of(f1))
        is_far_shoulder = (z_sh - upper_chest_z) > 0.025
        if is_far_shoulder:
            # Far shoulder stays stably recessed behind BOTH yellow chest AND its upper-arm rim (0 flips!)
            sh_target = max(z_sh, torso_z + 0.025, z_up + 0.015)
        else:
            # Near or front-facing shoulder stays cleanly visible in its lateral socket in front of its own sleeve
            sh_target = min(z_sh, z_up - 0.020) if z_up >= z_sh - 0.28 else z_sh
            if abs(z_sh - upper_chest_z) <= 0.025:
                # Front-facing symmetric view: tuck both shoulders gently behind front chest & upper-arm contour
                sh_target = max(torso_z + 0.020, z_up + 0.015)
        sh_bias = sh_target - z_sh
        el_bias = (min(z_el, z_up, z_fo) - 0.022) - z_el
        ha_bias = (min(z_ha, z_fo) - 0.022) - z_ha
        scene.add_sphere(sh_w, 0.126 * scale, DUMMY_JOINT, metallic=0.76, depth_bias=sh_bias)
        scene.add_capsule(u0, u1, 0.096 * scale, 0.084 * scale, DUMMY_SHELL, metallic=0.44, segments=12)
        scene.add_sphere(el_w, 0.096 * scale, DUMMY_JOINT, metallic=0.76, depth_bias=el_bias)
        scene.add_capsule(f0, f1, 0.084 * scale, 0.074 * scale, DUMMY_SHELL, metallic=0.44, segments=12)
        scene.add_sphere(ha_w, 0.106 * scale, DUMMY_JOINT, metallic=0.72, depth_bias=ha_bias)

    # Articulated 3D Legs, Rock-Solid Non-Popping Knee/Hip/Ankle Ball Joints & Industrial Boots
    if show_legs:
        for hip, kn, ft in ((l_hip, l_kn, l_ft), (r_hip, r_kn, r_ft)):
            hip_w, kn_w, ft_w = _pt(*hip), _pt(*kn), _pt(*ft)
            boot_w = _pt(ft[0], ft[1] - 0.025, ft[2] + 0.075)
            th0, th1 = _v_lerp(hip_w, kn_w, 0.27), _v_lerp(hip_w, kn_w, 0.80)
            sn0, sn1 = _v_lerp(kn_w, ft_w, 0.20), _v_lerp(kn_w, ft_w, 0.82)
            z_hip = scene.cam.depth_of(hip_w)
            z_kn = scene.cam.depth_of(kn_w)
            z_boot = scene.cam.depth_of(boot_w)
            z_th = 0.5 * (scene.cam.depth_of(th0) + scene.cam.depth_of(th1))
            z_sn = 0.5 * (scene.cam.depth_of(sn0) + scene.cam.depth_of(sn1))
            # Hip ball stays recessed cleanly behind pelvis & thigh rim (zero sudden pop across torso_z!);
            # Knee ball & ankle boot stay 100% locked in front of their own thigh/shin seams at every frame!
            hip_bias = max(z_hip, torso_z + 0.025, z_th + 0.015) - z_hip
            kn_bias = (min(z_kn, z_th, z_sn) - 0.025) - z_kn
            boot_bias = (min(z_boot, z_sn) - 0.020) - z_boot
            scene.add_sphere(hip_w, 0.128 * scale, DUMMY_JOINT, metallic=0.74, depth_bias=hip_bias)
            scene.add_capsule(th0, th1, 0.118 * scale, 0.098 * scale, DUMMY_SHELL, metallic=0.44, segments=12)
            scene.add_sphere(kn_w, 0.110 * scale, DUMMY_JOINT, metallic=0.74, depth_bias=kn_bias)
            scene.add_capsule(sn0, sn1, 0.094 * scale, 0.080 * scale, DUMMY_SHELL, metallic=0.44, segments=12)
            scene.add_sphere(boot_w, 0.124 * scale, DUMMY_JOINT, metallic=0.68, squash_y=0.74, depth_bias=boot_bias)
            scene.add_box(
                _pt(ft[0], ft[1] - 0.09, ft[2] + 0.09),
                (0.20 * scale, 0.055 * scale, 0.29 * scale),
                DUMMY_SOLE,
                rot=(0.0, yaw, tilt_z),
                metallic=0.18,
                texture="rubber_tread",
            )

    return {
        "l_hand": l_ha_w,
        "r_hand": r_ha_w,
        "l_elbow": l_el_w,
        "r_elbow": r_el_w,
        "head": head_w,
        "chest": chest_w,
    }
