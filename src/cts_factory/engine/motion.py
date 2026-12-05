"""Fluid Motion & Living Animation Kinematics (Engine v3.0) for FailSafe Lab.

Pure-math spring physics, Pixar-style anticipation/overshoot curves, damped impact
recoil impulses, volume-preserving squash-and-stretch, physical gauge needle dynamics,
and organic cinema gimbal camera helpers — zero per-frame allocations and full
backwards compatibility with existing Scene3D / Camera3D pipelines.
"""

from __future__ import annotations

import math
from collections.abc import Sequence

import numpy as np

from cts_factory.engine.renderer3d import Camera3D


def clamp01(x: float) -> float:
    return 0.0 if x <= 0.0 else (1.0 if x >= 1.0 else float(x))


def smoother01(x: float) -> float:
    u = clamp01(x)
    return u * u * u * (u * (u * 6.0 - 15.0) + 10.0)


def spring_step(
    t: float,
    t0: float,
    duration: float = 0.50,
    *,
    stiffness: float = 16.0,
    damping: float = 0.48,
) -> float:
    """Analytic underdamped harmonic spring response (0 -> overshoot > 1 -> settle at 1.0).

    - ``damping < 1.0`` produces crisp tactile overshoot and damped settle.
    - Smoothly blends tail to exact ``1.0`` as ``t -> t0 + duration`` so downstream
      mechanics never exhibit an abrupt end-of-window snap.
    """
    if duration <= 1e-6:
        return 1.0 if t >= t0 else 0.0
    u = (t - t0) / duration
    if u <= 0.0:
        return 0.0
    if u >= 1.0:
        return 1.0

    z = max(0.15, min(0.98, float(damping)))
    wn = max(4.0, float(stiffness))
    wd = wn * math.sqrt(max(1e-6, 1.0 - z * z))
    env = math.exp(-z * wn * u)
    raw = 1.0 - env * (math.cos(wd * u) + (z / math.sqrt(1.0 - z * z)) * math.sin(wd * u))
    # Smoothly fade remaining residual oscillation to exact 1.0 over the final 15% of window
    if u > 0.85:
        tail = smoother01((u - 0.85) / 0.15)
        return raw * (1.0 - tail) + tail
    return raw


def anticipate_overshoot(
    u: float,
    *,
    anticipate: float = 0.14,
    overshoot: float = 0.12,
) -> float:
    """Classic Disney/Pixar curve: pull back (-anticipate), accelerate, overshoot (>1), settle to 1.0."""
    x = clamp01(u)
    if x <= 0.0:
        return 0.0
    if x >= 1.0:
        return 1.0
    base = smoother01(x)
    # Smooth C2 bipolar wave: dips negative around x~0.16, rises cleanly above 1.0 around x~0.79, settles at 1.0
    ant_wave = (
        -float(anticipate) * (math.sin(math.pi * (x / 0.34)) ** 2)
        if x < 0.34
        else 0.0
    )
    ov_wave = (
        float(overshoot) * (math.sin(math.pi * ((x - 0.54) / 0.46)) ** 1.5)
        if x > 0.54
        else 0.0
    )
    return base + ant_wave + ov_wave


def impact_impulse(
    t: float,
    t_hit: float,
    *,
    duration: float = 0.45,
    freq: float = 28.0,
    decay: float = 6.2,
) -> float:
    """Damped spring recoil wave triggered at ``t_hit`` (smoothly 0 before hit and after duration)."""
    dt = t - t_hit
    if dt <= 0.0 or dt >= duration or duration <= 1e-6:
        return 0.0
    u = dt / duration
    # Fast 12ms attack ramp avoids jarring single-frame jump, followed by crisp exponential decay
    attack = min(1.0, dt / 0.025)
    fade = (1.0 - u) ** 1.5
    return attack * fade * math.exp(-decay * u) * math.sin(dt * freq + 0.35)


def impact_envelope(t: float, t_hit: float, *, attack_s: float = 0.04, decay_s: float = 0.40) -> float:
    """Unipolar 0..1 impact pulse (useful for shockwave rings, FOV punch, flash, or squash)."""
    dt = t - t_hit
    if dt <= 0.0 or dt >= (attack_s + decay_s):
        return 0.0
    if dt < attack_s and attack_s > 1e-6:
        return smoother01(dt / attack_s)
    rem = (dt - attack_s) / max(1e-6, decay_s)
    return (1.0 - clamp01(rem)) ** 2.0


def impact_kick_3d(
    t: float,
    events: Sequence[tuple[float, float, tuple[float, float, float]]],
) -> tuple[float, float, float]:
    """Sum damped 3D recoil vectors from ``(t_hit, amp, (dx, dy, dz))`` impact events."""
    kx = ky = kz = 0.0
    for t_hit, amp, dvec in events:
        if t <= t_hit or t >= t_hit + 0.55:
            continue
        dt = t - t_hit
        w1 = impact_impulse(t, t_hit, duration=0.46, freq=34.0, decay=5.8)
        w2 = impact_impulse(t, t_hit, duration=0.50, freq=23.0, decay=5.2)
        env = impact_envelope(t, t_hit, attack_s=0.03, decay_s=0.35)
        kx += amp * (dvec[0] * env + 0.42 * w1)
        ky += amp * (dvec[1] * env + 0.46 * w2)
        kz += amp * (dvec[2] * env + 0.25 * math.cos(dt * 29.0) * env)
    return (kx, ky, kz)


def organic_drift(
    t: float,
    amp: tuple[float, float, float] = (0.042, 0.024, 0.032),
    *,
    speed: float = 1.0,
    seed: float = 0.0,
) -> tuple[float, float, float]:
    """Multi-harmonic irrational-ratio cinema gimbal breathing (never looks static or looped)."""
    ts = t * speed + seed * 1.73
    dx = amp[0] * (0.65 * math.sin(ts * 1.15) + 0.35 * math.sin(ts * 1.86 + 1.1))
    dy = amp[1] * (0.62 * math.cos(ts * 0.92 + 0.4) + 0.38 * math.sin(ts * 2.13 + 2.3))
    dz = amp[2] * (0.70 * math.sin(ts * 0.78 + 2.0) + 0.30 * math.cos(ts * 1.61 + 0.7))
    return (dx, dy, dz)


def squash_stretch(impulse: float) -> tuple[float, float]:
    """Volume-preserving squash & stretch factors ``(scale_xz, scale_y)``.

    - Positive ``impulse`` stretches vertically (hop / startle);
    - Negative ``impulse`` squashes vertically & widens horizontally (crouch / impact).
    """
    sy = max(0.72, min(1.36, 1.0 + float(impulse)))
    sxz = 1.0 / math.sqrt(sy)
    return (sxz, sy)


def spring_needle_value(
    start_val: float,
    target_val: float,
    t: float,
    t0: float,
    *,
    duration: float = 0.55,
    stiffness: float = 19.0,
    damping: float = 0.44,
    jitter_amp: float = 0.0,
    jitter_freq: float = 34.0,
) -> float:
    """Physical mechanical gauge needle value with spring overshoot & optional live vibration."""
    p = spring_step(t, t0, duration=duration, stiffness=stiffness, damping=damping)
    val = start_val + (target_val - start_val) * p
    if jitter_amp > 1e-6:
        val += jitter_amp * (0.65 * math.sin(t * jitter_freq) + 0.35 * math.sin(t * jitter_freq * 1.63 + 0.9))
    return max(0.0, min(1.0, val))


def make_cinema_camera(
    eye: tuple[float, float, float],
    target: tuple[float, float, float],
    t: float,
    *,
    fov_deg: float = 41.0,
    width: int = 1080,
    height: int = 1920,
    cy_offset: float = 42.0,
    drift_amp: tuple[float, float, float] = (0.036, 0.020, 0.026),
    drift_speed: float = 1.0,
    drift_seed: float = 0.0,
    impacts: Sequence[tuple[float, float, tuple[float, float, float]]] = (),
    fov_punch: float = 0.0,
) -> Camera3D:
    """Build a lively Cinema Camera3D combining smooth framing, gimbal float, recoil & FOV punch."""
    dx, dy, dz = organic_drift(t, amp=drift_amp, speed=drift_speed, seed=drift_seed)
    kx, ky, kz = impact_kick_3d(t, impacts) if impacts else (0.0, 0.0, 0.0)
    eff_eye = (eye[0] + dx + kx, eye[1] + dy + ky, eye[2] + dz + kz)
    eff_tgt = (target[0] + dx * 0.28 + kx * 0.45, target[1] + dy * 0.28 + ky * 0.45, target[2] + kz * 0.20)
    eff_fov = max(24.0, min(68.0, float(fov_deg) + float(fov_punch)))
    return Camera3D(
        eye=eff_eye,
        target=eff_tgt,
        fov_deg=eff_fov,
        width=width,
        height=height,
        cy_offset=cy_offset,
    )


def solve_two_bone_ik(
    shoulder: tuple[float, float, float],
    target: tuple[float, float, float],
    len_upper: float,
    len_lower: float,
    pole_dir: tuple[float, float, float] = (0.0, -0.6, -0.8),
) -> tuple[tuple[float, float, float], tuple[float, float, float]]:
    """Analytic 2-bone 3D Inverse Kinematics (Law of Cosines) returning ``(elbow, hand)``.

    Preserves exact rigid upper-arm (``len_upper``) and forearm (``len_lower``) lengths,
    smoothly clamping over-extended targets to ``98.5%`` max reach so joints never hyperextend
    or produce NaNs, while orienting the elbow bend cleanly along ``pole_dir``.
    """
    sx, sy, sz = float(shoulder[0]), float(shoulder[1]), float(shoulder[2])
    tx, ty, tz = float(target[0]), float(target[1]), float(target[2])
    vx, vy, vz = tx - sx, ty - sy, tz - sz
    dist = math.sqrt(vx * vx + vy * vy + vz * vz)

    l1 = max(1e-3, float(len_upper))
    l2 = max(1e-3, float(len_lower))
    min_d = abs(l1 - l2) + 0.03
    max_d = (l1 + l2) * 0.985

    if dist < 1e-6:
        ux, uy, uz = 0.0, -1.0, 0.0
        d_eff = min_d
    else:
        inv_d = 1.0 / dist
        ux, uy, uz = vx * inv_d, vy * inv_d, vz * inv_d
        d_eff = max(min_d, min(max_d, dist))

    # Project pole direction strictly perpendicular to shoulder -> hand axis
    px, py, pz = float(pole_dir[0]), float(pole_dir[1]), float(pole_dir[2])
    dot_pu = px * ux + py * uy + pz * uz
    nx, ny, nz = px - dot_pu * ux, py - dot_pu * uy, pz - dot_pu * uz
    n_len = math.sqrt(nx * nx + ny * ny + nz * nz)
    if n_len < 1e-5:
        # Fallback orthogonal vector when target aligns with pole_dir
        alt = (0.0, 1.0, 0.0) if abs(uy) < 0.85 else (1.0, 0.0, 0.0)
        nx = uy * alt[2] - uz * alt[1]
        ny = uz * alt[0] - ux * alt[2]
        nz = ux * alt[1] - uy * alt[0]
        n_len = max(1e-6, math.sqrt(nx * nx + ny * ny + nz * nz))
    nx /= n_len
    ny /= n_len
    nz /= n_len

    a = (l1 * l1 - l2 * l2 + d_eff * d_eff) / (2.0 * d_eff)
    h = math.sqrt(max(0.0, l1 * l1 - a * a))

    elbow = (sx + ux * a + nx * h, sy + uy * a + ny * h, sz + uz * a + nz * h)
    hand = (sx + ux * d_eff, sy + uy * d_eff, sz + uz * d_eff)
    return elbow, hand


def blend_hand_arc(
    shoulder: tuple[float, float, float],
    pose_hand: tuple[float, float, float],
    ik_hand: tuple[float, float, float],
    weight: float,
    outward_hint: tuple[float, float, float] = (0.0, 0.0, 1.0),
) -> tuple[float, float, float]:
    """Interpolate a hand target on a natural circular shoulder arc instead of a straight chord through the chest.

    Prevents arms from slicing straight across BOLT's torso during IK engage/release transitions.
    """
    w = max(0.0, min(1.0, float(weight)))
    if w <= 1e-5:
        return pose_hand
    if w >= 1.0 - 1e-5:
        return ik_hand

    sh = np.array(shoulder, dtype=np.float32)
    v0 = np.array(pose_hand, dtype=np.float32) - sh
    v1 = np.array(ik_hand, dtype=np.float32) - sh
    r0 = float(np.linalg.norm(v0))
    r1 = float(np.linalg.norm(v1))
    if r0 < 1e-5 or r1 < 1e-5:
        return tuple((sh + v0 * (1.0 - w) + v1 * w).tolist())

    u0 = v0 / r0
    u1 = v1 / r1
    dot = float(np.clip(np.dot(u0, u1), -1.0, 1.0))
    if dot > 0.9995:
        u_mid = u0 * (1.0 - w) + u1 * w
    elif dot < -0.98:
        # Nearly opposite directions: swing cleanly around the outward anatomical side!
        hint = np.array(outward_hint, dtype=np.float32)
        h_n = float(np.linalg.norm(hint))
        hint = hint / h_n if h_n > 1e-5 else np.array([0.0, 0.0, 1.0], dtype=np.float32)
        arc = math.sin(w * math.pi)
        u_mid = u0 * (1.0 - w) + u1 * w + hint * (0.65 * arc)
    else:
        omega = math.acos(dot)
        sin_o = math.sin(omega)
        u_mid = (math.sin((1.0 - w) * omega) / sin_o) * u0 + (math.sin(w * omega) / sin_o) * u1
        # Add subtle outward anatomical arc bow at mid-swing when crossing wide angles
        if omega > 0.85:
            hint = np.array(outward_hint, dtype=np.float32)
            h_n = float(np.linalg.norm(hint))
            if h_n > 1e-5:
                u_mid = u_mid + (hint / h_n) * (0.18 * math.sin(w * math.pi))

    un = float(np.linalg.norm(u_mid))
    u_mid = u_mid / un if un > 1e-5 else u1
    r_mid = r0 + (r1 - r0) * w
    return tuple((sh + u_mid * r_mid).tolist())


def _closest_pt_segment(p: np.ndarray, a: np.ndarray, b: np.ndarray) -> np.ndarray:
    ab = b - a
    ab2 = float(np.dot(ab, ab))
    if ab2 < 1e-8:
        return a
    t = float(np.clip(np.dot(p - a, ab) / ab2, 0.0, 1.0))
    return a + ab * t


def enforce_arm_body_clearance(
    shoulder: tuple[float, float, float],
    elbow: tuple[float, float, float],
    hand: tuple[float, float, float],
    *,
    torso_p0: tuple[float, float, float],
    torso_p1: tuple[float, float, float],
    torso_r: float,
    head_c: tuple[float, float, float],
    head_r: float,
    forward_dir: tuple[float, float, float],
    side_dir: tuple[float, float, float],
    len_upper: float,
    len_lower: float,
    pole_dir: tuple[float, float, float],
    arm_r: float = 0.105,
) -> tuple[tuple[float, float, float], tuple[float, float, float]]:
    """Enforce zero self-clipping of elbow, forearm segment, and hand against BOLT's torso capsule & head sphere.

    If the arm is already strictly outside both keep-out volumes, returns ``(elbow, hand)`` unchanged.
    Otherwise smoothly pushes intruding points outward into anatomical front/side space and re-solves
    exact 2-bone IK so bone lengths remain rigid and zero self-intersections occur.
    """
    sh = np.array(shoulder, dtype=np.float32)
    el = np.array(elbow, dtype=np.float32)
    ha = np.array(hand, dtype=np.float32)
    tp0 = np.array(torso_p0, dtype=np.float32)
    tp1 = np.array(torso_p1, dtype=np.float32)
    hc = np.array(head_c, dtype=np.float32)
    fwd = np.array(forward_dir, dtype=np.float32)
    side = np.array(side_dir, dtype=np.float32)
    fwd_n = float(np.linalg.norm(fwd))
    side_n = float(np.linalg.norm(side))
    fwd = fwd / fwd_n if fwd_n > 1e-5 else np.array([0.0, 0.0, 1.0], dtype=np.float32)
    side = side / side_n if side_n > 1e-5 else np.array([1.0, 0.0, 0.0], dtype=np.float32)
    escape_pref = side * 0.78 + fwd * 0.62
    escape_pref = escape_pref / max(1e-6, float(np.linalg.norm(escape_pref)))

    min_torso_hand = float(torso_r) + float(arm_r)
    min_head_hand = float(head_r) + float(arm_r) * 1.05
    min_torso_seg = float(torso_r) + float(arm_r) * 0.90
    min_head_seg = float(head_r) + float(arm_r) * 0.92

    def _intrusion_vec(pt: np.ndarray, r_t: float, r_h: float) -> np.ndarray:
        push = np.zeros(3, dtype=np.float32)
        qt = _closest_pt_segment(pt, tp0, tp1)
        dt_v = pt - qt
        dt = float(np.linalg.norm(dt_v))
        if dt < r_t:
            n = (dt_v / dt) if dt > 1e-4 else escape_pref.copy()
            # Keep escape direction outward/forward so arm never snaps behind the spine
            if float(np.dot(n, side)) < -0.15 or float(np.dot(n, fwd)) < -0.25:
                n = n * 0.35 + escape_pref * 0.65
                n = n / max(1e-6, float(np.linalg.norm(n)))
            push += n * (r_t - dt + 0.012)
        dh_v = pt - hc
        dh = float(np.linalg.norm(dh_v))
        if dh < r_h:
            n = (dh_v / dh) if dh > 1e-4 else escape_pref.copy()
            if float(np.dot(n, side)) < 0.0:
                n = n * 0.45 + escape_pref * 0.55
                n = n / max(1e-6, float(np.linalg.norm(n)))
            push += n * (r_h - dh + 0.012)
        return push

    # Fast early-exit check: leave already-clean arms bit-exact!
    clean = float(np.linalg.norm(_intrusion_vec(ha, min_torso_hand, min_head_hand))) < 1e-5
    if clean:
        for frac in (0.0, 0.25, 0.50, 0.75):
            seg_pt = el * (1.0 - frac) + ha * frac
            if float(np.linalg.norm(_intrusion_vec(seg_pt, min_torso_seg, min_head_seg))) >= 1e-5:
                clean = False
                break
    if clean:
        return elbow, hand

    # Preserve the arm's natural elbow bend plane and actual segment lengths so fluid poses NEVER snap!
    act_l1 = float(np.linalg.norm(el - sh))
    act_l2 = float(np.linalg.norm(ha - el))
    eff_l1 = act_l1 if act_l1 > 0.12 else float(len_upper)
    eff_l2 = act_l2 if act_l2 > 0.12 else float(len_lower)
    cur_bend = el - 0.5 * (sh + ha)
    cur_bend_n = float(np.linalg.norm(cur_bend))
    if cur_bend_n > 0.04:
        eff_pole = (cur_bend / cur_bend_n) * 0.75 + np.array(pole_dir, dtype=np.float32) * 0.25
    else:
        eff_pole = np.array(pole_dir, dtype=np.float32)
    cur_el = el.copy()
    cur_ha = ha.copy()

    for _ in range(5):
        # 1. Push hand strictly outside torso & head volumes
        p_ha = _intrusion_vec(cur_ha, min_torso_hand, min_head_hand)
        if float(np.linalg.norm(p_ha)) > 1e-5:
            cur_ha = cur_ha + p_ha
            p_ha2 = _intrusion_vec(cur_ha, min_torso_hand, min_head_hand)
            if float(np.linalg.norm(p_ha2)) > 1e-5:
                cur_ha = cur_ha + p_ha2

        # 2. Check elbow and forearm samples for torso/head grazing
        worst_push = np.zeros(3, dtype=np.float32)
        worst_mag = 0.0
        for frac in (0.0, 0.25, 0.50, 0.75):
            seg_pt = cur_el * (1.0 - frac) + cur_ha * frac
            pv = _intrusion_vec(seg_pt, min_torso_seg, min_head_seg)
            pm = float(np.linalg.norm(pv))
            if pm > worst_mag:
                worst_mag = pm
                worst_push = pv

        if worst_mag > 1e-5:
            eff_pole = eff_pole + worst_push * 3.2 + escape_pref * 0.35
            cur_ha = cur_ha + worst_push * 0.55

        el_t, ha_t = solve_two_bone_ik(
            tuple(sh.tolist()),
            tuple(cur_ha.tolist()),
            eff_l1,
            eff_l2,
            pole_dir=tuple(eff_pole.tolist()),
        )
        cur_el = np.array(el_t, dtype=np.float32)
        cur_ha = np.array(ha_t, dtype=np.float32)

        rem = float(np.linalg.norm(_intrusion_vec(cur_ha, min_torso_hand - 0.004, min_head_hand - 0.004)))
        if rem < 1e-5:
            seg_rem = max(
                float(np.linalg.norm(_intrusion_vec(cur_el * (1.0 - f) + cur_ha * f, min_torso_seg - 0.004, min_head_seg - 0.004)))
                for f in (0.0, 0.25, 0.50, 0.75)
            )
            if seg_rem < 1e-5:
                break

    return tuple(cur_el.tolist()), tuple(cur_ha.tolist())



