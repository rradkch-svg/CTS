"""Fluid Motion & Living Animation Kinematics (Engine v3.0) for FailSafe Lab.

Pure-math spring physics, Pixar-style anticipation/overshoot curves, damped impact
recoil impulses, volume-preserving squash-and-stretch, physical gauge needle dynamics,
and organic cinema gimbal camera helpers — zero per-frame allocations and full
backwards compatibility with existing Scene3D / Camera3D pipelines.
"""

from __future__ import annotations

import math
from collections.abc import Sequence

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

