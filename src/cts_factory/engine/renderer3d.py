"""Studio-Grade 3D Perspective + PBR-Textured + Optical Bloom Renderer (NumPy + OpenCV AA).

Upgrades raw polygon rendering to modern CGI explainer quality:
- True pinhole 3D perspective camera with smooth orbit, dolly & impact shake
- Perspective-correct PBR material textures (brushed steel, carbon weave, machined brass)
- Silky smooth 28-segment Phong cylinders & per-pixel clearcoat Phong+Fresnel 3D spheres
- Dedicated optical bloom buffer (multi-scale Gaussian additive glow on lasers/arrows/LEDs/sparks)
- Soft contact AO shadows, reflective perspective floor with horizon fog & floating 3D dust/bubbles
"""

from __future__ import annotations

import math
from dataclasses import dataclass
from functools import lru_cache
from typing import Callable

import cv2
import numpy as np

from cts_factory.engine.textures import get_material_texture


def _normalize(v: np.ndarray) -> np.ndarray:
    n = float(np.linalg.norm(v))
    return v / n if n > 1e-8 else v


def rot_matrix(rx: float = 0.0, ry: float = 0.0, rz: float = 0.0) -> np.ndarray:
    cx, sx = math.cos(rx), math.sin(rx)
    cy, sy = math.cos(ry), math.sin(ry)
    cz, sz = math.cos(rz), math.sin(rz)
    Rx = np.array([[1, 0, 0], [0, cx, -sx], [0, sx, cx]], dtype=np.float32)
    Ry = np.array([[cy, 0, sy], [0, 1, 0], [-sy, 0, cy]], dtype=np.float32)
    Rz = np.array([[cz, -sz, 0], [sz, cz, 0], [0, 0, 1]], dtype=np.float32)
    return (Rz @ Ry @ Rx).astype(np.float32)


@dataclass
class Camera3D:
    """True pinhole 3D perspective camera (right-handed: X right, Y up, Z toward viewer)."""

    eye: tuple[float, float, float]
    target: tuple[float, float, float] = (0.0, 0.0, 0.0)
    up: tuple[float, float, float] = (0.0, 1.0, 0.0)
    fov_deg: float = 42.0
    width: int = 1080
    height: int = 1920
    cy_offset: float = 0.0

    def __post_init__(self) -> None:
        self._cached_eye: tuple[float, float, float] | None = None
        self._cached_target: tuple[float, float, float] | None = None
        self._cached_fov: float | None = None
        self._sync_camera()

    def _sync_camera(self) -> None:
        if (
            self._cached_eye == self.eye
            and self._cached_target == self.target
            and self._cached_fov == self.fov_deg
        ):
            return
        self._cached_eye = self.eye
        self._cached_target = self.target
        self._cached_fov = self.fov_deg
        self._eye = np.array(self.eye, dtype=np.float32)
        self._target = np.array(self.target, dtype=np.float32)
        forward = _normalize(self._target - self._eye)
        right = _normalize(np.cross(forward, np.array(self.up, dtype=np.float32)))
        true_up = _normalize(np.cross(right, forward))
        self._R = np.stack([right, true_up, forward], axis=0).astype(np.float32)
        self._focal = (self.width * 0.5) / math.tan(math.radians(self.fov_deg * 0.5))

    def world_to_cam(self, pts: np.ndarray) -> np.ndarray:
        self._sync_camera()
        return (pts - self._eye[None, :]) @ self._R.T

    def project(self, cam_pts: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
        z = np.maximum(cam_pts[:, 2], 0.08)
        u = self.width * 0.5 + (cam_pts[:, 0] * self._focal) / z
        v = self.height * 0.5 + self.cy_offset - (cam_pts[:, 1] * self._focal) / z
        return np.stack([u, v], axis=1), z

    def project_point(self, pt: tuple[float, float, float]) -> tuple[float, float, float, float]:
        c = self.world_to_cam(np.array([pt], dtype=np.float32))[0]
        z = max(float(c[2]), 0.08)
        scale = float(self._focal / z)
        u = self.width * 0.5 + float(c[0]) * scale
        v = self.height * 0.5 + self.cy_offset - float(c[1]) * scale
        return (u, v, z, scale)

    def depth_of(self, pt: tuple[float, float, float]) -> float:
        """Return exact camera-space Z depth of a 3D world point (for Rack Focus targeting)."""
        c = self.world_to_cam(np.array([pt], dtype=np.float32))[0]
        return max(float(c[2]), 0.08)


_SPHERE_L1 = _normalize(np.array([-0.44, 0.64, 0.63], dtype=np.float32))
_SPHERE_L2 = _normalize(np.array([0.74, -0.22, 0.42], dtype=np.float32))
_SPHERE_L3 = _normalize(np.array([0.10, -0.85, 0.35], dtype=np.float32))
_SPHERE_H1 = _normalize(_SPHERE_L1 + np.array([0.0, 0.0, 1.0], dtype=np.float32))


def _shade_normals_hdri_bgr(
    nx: np.ndarray,
    ny: np.ndarray,
    nz: np.ndarray,
    r2: np.ndarray,
    rgb: tuple[int, int, int],
    metallic: float = 0.35,
    rim_rgb: tuple[int, int, int] = (80, 220, 255),
    emissive: float = 0.0,
) -> np.ndarray:
    """Vectorized per-pixel Studio Dual-Softbox HDRI + Clearcoat Phong + Fresnel shader (returns float32 BGR)."""
    mt = float(np.clip(metallic, 0.0, 1.0))
    em = float(np.clip(emissive, 0.0, 1.0))

    # Half-Lambert studio wrap shading for silky Pixar-grade tonal rolloff
    ndotl1 = np.clip((nx * _SPHERE_L1[0] + ny * _SPHERE_L1[1] + nz * _SPHERE_L1[2]) * 0.60 + 0.40, 0.0, 1.0) ** 1.38
    ndotl2 = np.clip(nx * _SPHERE_L2[0] + ny * _SPHERE_L2[1] + nz * _SPHERE_L2[2], 0.0, 1.0)
    ndotl3 = np.clip(nx * _SPHERE_L3[0] + ny * _SPHERE_L3[1] + nz * _SPHERE_L3[2], 0.0, 1.0)

    # True studio reflection vector R = 2*(N.V)*N - V (V = (0, 0, 1) in sprite space)
    rx = 2.0 * nz * nx
    ry = 2.0 * nz * ny

    # Dual studio HDRI softboxes + metallic horizon contrast band
    softbox_key = np.exp(-(((rx + 0.36) ** 2) / 0.17 + ((ry - 0.64) ** 2) / 0.085))
    softbox_rim = np.exp(-(((rx - 0.70) ** 2) / 0.16 + ((ry - 0.22) ** 2) / 0.26))
    horizon_dark = np.exp(-((ry + 0.06) ** 2) / 0.055) * (0.28 * mt)

    ndoth = np.clip(nx * _SPHERE_H1[0] + ny * _SPHERE_H1[1] + nz * _SPHERE_H1[2], 0.0, 1.0)
    spec_broad = (ndoth ** (9.0 + 14.0 * mt)) * (0.18 + 0.34 * mt)
    spec_coat = (ndoth ** 68.0) * (0.42 + 0.38 * mt) + softbox_key * (0.22 + 0.24 * mt)
    fresnel = (np.clip(1.0 - nz, 0.0, 1.0) ** 2.55) * (0.42 + 0.28 * mt)

    base = np.array([rgb[2], rgb[1], rgb[0]], dtype=np.float32)  # BGR
    rim = np.array([rim_rgb[2], rim_rgb[1], rim_rgb[0]], dtype=np.float32)
    cool_fill = np.array([178.0, 132.0, 66.0], dtype=np.float32)
    floor_bounce = np.array([98.0, 74.0, 48.0], dtype=np.float32)
    soft_cyan = np.array([235.0, 212.0, 165.0], dtype=np.float32)

    amb = 0.15 + 0.72 * em
    lit = amb + (0.96 - 0.30 * em) * ndotl1
    # Metallic albedo tint on broad specular; crisp neutral white on clearcoat softbox
    spec_tint = base * mt + 190.0 * (1.0 - mt)
    col = (
        base[None, None, :] * (lit * (1.0 - horizon_dark))[:, :, None]
        + cool_fill[None, None, :] * (0.20 * ndotl2[:, :, None])
        + floor_bounce[None, None, :] * (0.15 * ndotl3[:, :, None])
        + spec_tint[None, None, :] * spec_broad[:, :, None]
        + 255.0 * spec_coat[:, :, None]
        + soft_cyan[None, None, :] * (softbox_rim * (0.16 + 0.20 * mt))[:, :, None]
        + rim[None, None, :] * fresnel[:, :, None]
    )
    edge_ao = np.clip((r2 - 0.87) / 0.13, 0.0, 1.0)
    col *= (1.0 - 0.26 * edge_ao[:, :, None])
    return np.clip(col, 0.0, 255.0)


@lru_cache(maxsize=128)
def _shaded_sphere_sprite(
    rgb: tuple[int, int, int],
    radius_bin: int,
    metallic: float = 0.35,
    rim_rgb: tuple[int, int, int] = (80, 220, 255),
    emissive: float = 0.0,
) -> tuple[np.ndarray, np.ndarray]:
    """Per-pixel studio HDRI Dual-Softbox clearcoat Phong + Fresnel rim 3D sphere sprite (BGR + float alpha)."""
    r = max(8, radius_bin)
    size = r * 2 + 2
    yy, xx = np.mgrid[0:size, 0:size].astype(np.float32)
    nx = (xx - (r + 0.5)) / r
    ny = -((yy - (r + 0.5)) / r)
    r2 = nx * nx + ny * ny
    inside = r2 <= 1.0
    nz = np.sqrt(np.maximum(0.0, 1.0 - r2))

    col = _shade_normals_hdri_bgr(nx, ny, nz, r2, rgb, metallic=metallic, rim_rgb=rim_rgb, emissive=emissive)
    dist = np.sqrt(r2)
    alpha = np.clip((1.0 - dist) * r * 1.15 + 0.5, 0.0, 1.0) * inside.astype(np.float32)
    return col.astype(np.uint8), alpha.astype(np.float32)


def _render_capsule_pixel(
    canvas_bgr: np.ndarray,
    fg_mask: np.ndarray,
    z_buf_q: np.ndarray | None,
    u0: float,
    v0: float,
    pr0: float,
    z0: float,
    u1: float,
    v1: float,
    pr1: float,
    z1: float,
    rgb: tuple[int, int, int],
    metallic: float = 0.38,
    rim_rgb: tuple[int, int, int] = (80, 220, 255),
    emissive: float = 0.0,
) -> None:
    """True per-pixel analytical 3D tapered capsule shader (seamless clearcoat shading matching spheres!)."""
    H, W = canvas_bgr.shape[:2]
    max_r = max(pr0, pr1)
    if max_r < 1.5:
        return
    pad = int(math.ceil(max_r)) + 3
    x0 = max(0, int(math.floor(min(u0, u1))) - pad)
    y0 = max(0, int(math.floor(min(v0, v1))) - pad)
    x1 = min(W, int(math.ceil(max(u0, u1))) + pad + 1)
    y1 = min(H, int(math.ceil(max(v0, v1))) + pad + 1)
    if x1 <= x0 + 1 or y1 <= y0 + 1:
        return

    yy, xx = np.mgrid[y0:y1, x0:x1].astype(np.float32)
    dx = float(u1 - u0)
    dy = float(v1 - v0)
    seg_len2 = dx * dx + dy * dy
    if seg_len2 < 1e-3:
        t_param = np.zeros_like(xx)
    else:
        t_param = np.clip(((xx - u0) * dx + (yy - v0) * dy) / seg_len2, 0.0, 1.0)

    cx = u0 + t_param * dx
    cy = v0 + t_param * dy
    rad = np.maximum(1.2, pr0 + t_param * (pr1 - pr0))
    nx = (xx - cx) / rad
    ny = -((yy - cy) / rad)
    r2 = nx * nx + ny * ny
    inside = r2 <= 1.0
    if not bool(np.any(inside)):
        return
    nz = np.sqrt(np.maximum(0.0, 1.0 - r2))

    # Subtle 3D axial tilt shading so capsules receding into depth show natural longitudinal light falloff
    dz_cam = float(z1 - z0)
    seg_len = math.sqrt(seg_len2)
    if seg_len > 2.0 and abs(dz_cam) > 0.02:
        # Blend slight axial depth cue along the capsule spine without flattening cylindrical curvature
        tilt_z = float(np.clip(-dz_cam / max(0.35, abs(dz_cam) + 0.85), -0.35, 0.35))
        ax_u = dx / seg_len
        ax_v = -dy / seg_len
        body_mask = ((t_param > 0.02) & (t_param < 0.98)).astype(np.float32)
        nx_s = nx + ax_u * tilt_z * 0.28 * body_mask
        ny_s = ny + ax_v * tilt_z * 0.28 * body_mask
        inv_m = 1.0 / np.maximum(1e-5, np.sqrt(nx_s * nx_s + ny_s * ny_s + nz * nz))
        nx_s *= inv_m
        ny_s *= inv_m
        nz_s = nz * inv_m
    else:
        nx_s, ny_s, nz_s = nx, ny, nz

    col = _shade_normals_hdri_bgr(nx_s, ny_s, nz_s, r2, rgb, metallic=metallic, rim_rgb=rim_rgb, emissive=emissive)
    dist = np.sqrt(r2)
    alpha = np.clip((1.0 - dist) * rad * 1.15 + 0.5, 0.0, 1.0) * inside.astype(np.float32)
    a3 = alpha[:, :, None]
    roi = canvas_bgr[y0:y1, x0:x1].astype(np.float32)
    canvas_bgr[y0:y1, x0:x1] = (col * a3 + roi * (1.0 - a3)).astype(np.uint8)

    fg_roi = fg_mask[y0:y1, x0:x1]
    fg_roi[alpha > 0.45] = 255

    if z_buf_q is not None and min(z0, z1) < 45.0:
        qh, qw = z_buf_q.shape[:2]
        qx0, qy0 = max(0, x0 // 4), max(0, y0 // 4)
        qx1, qy1 = min(qw, (x1 + 3) // 4), min(qh, (y1 + 3) // 4)
        if qx1 > qx0 and qy1 > qy0:
            qyy, qxx = np.mgrid[qy0:qy1, qx0:qx1].astype(np.float32) * 4.0 + 1.5
            qt = np.clip(((qxx - u0) * dx + (qyy - v0) * dy) / max(seg_len2, 1e-3), 0.0, 1.0)
            qrad = np.maximum(2.0, pr0 + qt * (pr1 - pr0))
            qd2 = ((qxx - (u0 + qt * dx)) ** 2 + (qyy - (v0 + qt * dy)) ** 2) / (qrad * qrad)
            q_hit = qd2 <= 1.05
            if bool(np.any(q_hit)):
                qz = (z0 + qt * (z1 - z0)).astype(np.float32)
                z_roi = z_buf_q[qy0:qy1, qx0:qx1]
                z_roi[q_hit] = qz[q_hit]


def _smin_poly(a: np.ndarray, b: np.ndarray, k: float) -> np.ndarray:
    """C1-smooth polynomial minimum for seamless organic/robotic SDF blending."""
    h = np.maximum(k - np.abs(a - b), 0.0) / k
    return np.minimum(a, b) - h * h * (k * 0.25)


def _smax_smooth(a: np.ndarray, b: np.ndarray, eps: float = 0.06) -> np.ndarray:
    """C-infinity smooth maximum (zero derivative kinks for liquid-smooth HDRI clearcoat reflections)."""
    diff = a - b
    return 0.5 * (a + b + np.sqrt(diff * diff + eps))


def _sdf_sculpted_torso_parts(
    x: np.ndarray,
    y: np.ndarray,
    z: np.ndarray,
) -> tuple[np.ndarray, np.ndarray, np.ndarray, np.ndarray]:
    """Fast C-infinity algebraic 3D SDF for BOLT's unified lean-sturdy chest, sleek titanium waist & compact pelvis."""
    # Smooth abs eliminates any derivative kink across x=0 or z=0 symmetry planes!
    ax = np.sqrt(x * x + 2.5e-4)
    az = np.sqrt(z * z + 2.5e-4)

    # 1. Unified lean-sturdy rounded-rectangular / soft-ellipsoidal upper chest (y in [0.20, 0.77])
    # Slightly fuller smooth rounded upper chest mass, gently tapering to a slim agile waist (ZERO muscle lines, ZERO V-wings!)
    t_c = np.clip((y - 0.20) / 0.57, 0.0, 1.0)
    t_curve = np.sqrt(t_c + 1e-4) * (0.55 + 0.45 * t_c)
    rx_c = 0.200 + 0.118 * t_curve  # 0.200 at waist -> 0.318 sleek sturdy upper chest
    rz_c = 0.172 + 0.064 * t_curve  # 0.172 at waist -> 0.236 sleek front-to-back depth
    ux_c = ax / rx_c
    uz_c = az / rz_c
    # C-infinity smooth super-ellipse (zero diagonal normal kinks -> liquid-smooth softbox reflection!)
    q_xz_c = 0.78 * np.sqrt(ux_c * ux_c + uz_c * uz_c + 1e-6) + 0.22 * _smax_smooth(ux_c, uz_c, 0.08)
    q_y_c = np.sqrt(((y - 0.485) / 0.285) ** 2 + 2.5e-4)
    q_c = 0.70 * np.sqrt(q_xz_c * q_xz_c + q_y_c * q_y_c + 1e-6) + 0.30 * _smax_smooth(q_xz_c, q_y_c, 0.10)
    d_chest = (q_c - 1.0) * np.minimum(rz_c, 0.26) * 0.78

    # 2. Sleek recessed dark anodized titanium articulated waist band (y in [0.065, 0.235])
    ux_w = ax / 0.176
    uz_w = az / 0.154
    q_xz_w = 0.85 * np.sqrt(ux_w * ux_w + uz_w * uz_w + 1e-6) + 0.15 * _smax_smooth(ux_w, uz_w, 0.08)
    q_y_w = np.sqrt(((y - 0.150) / 0.088) ** 2 + 2.5e-4)
    q_w = 0.66 * np.sqrt(q_xz_w * q_xz_w + q_y_w * q_y_w + 1e-6) + 0.34 * _smax_smooth(q_xz_w, q_y_w, 0.08)
    d_waist = (q_w - 1.0) * 0.115

    # 3. Compact rounded yellow pelvic / hip cradle (y in [-0.175, +0.095])
    t_p = np.clip((y + 0.175) / 0.27, 0.0, 1.0)
    tp_curve = np.sqrt(t_p + 1e-4) * (0.65 + 0.35 * t_p)
    rx_p = 0.116 + 0.106 * tp_curve  # 0.222 compact hip rim -> smooth rounded U-cradle bottom
    rz_p = 0.118 + 0.072 * tp_curve
    ux_p = ax / rx_p
    uz_p = az / rz_p
    q_xz_p = 0.84 * np.sqrt(ux_p * ux_p + uz_p * uz_p + 1e-6) + 0.16 * _smax_smooth(ux_p, uz_p, 0.08)
    q_y_p = np.sqrt(((y + 0.040) / 0.135) ** 2 + 2.5e-4)
    q_p = 0.82 * np.sqrt(q_xz_p * q_xz_p + q_y_p * q_y_p + 1e-6) + 0.18 * _smax_smooth(q_xz_p, q_y_p, 0.08)
    d_pelvis = (q_p - 1.0) * np.minimum(rx_p, 0.13) * 0.80

    d_cw = _smin_poly(d_chest, d_waist, 0.013)
    d_all = _smin_poly(d_cw, d_pelvis, 0.013)
    return d_all, d_chest, d_waist, d_pelvis


def _render_sculpted_torso_3d(
    canvas_bgr: np.ndarray,
    fg_mask: np.ndarray,
    z_buf_q: np.ndarray | None,
    cam: Camera3D,
    pelvis_w: tuple[float, float, float],
    m_local_to_world: np.ndarray,
    shell_rgb: tuple[int, int, int],
    waist_rgb: tuple[int, int, int],
    trim_rgb: tuple[int, int, int],
    rim_rgb: tuple[int, int, int],
    metallic_shell: float = 0.44,
    show_emblem: bool = True,
) -> None:
    """True per-pixel 3D ray-marched sculpted torso with unbroken HDRI clearcoat & flush under-clearcoat emblem."""
    H, W = canvas_bgr.shape[:2]
    cam._sync_camera()
    p0 = np.array(pelvis_w, dtype=np.float32)
    M = np.asarray(m_local_to_world, dtype=np.float32)
    try:
        M_inv = np.linalg.inv(M).astype(np.float32)
    except np.linalg.LinAlgError:
        return

    # Local AABB enclosing chest + waist + pelvis tightly
    bmin = np.array([-0.34, -0.20, -0.26], dtype=np.float32)
    bmax = np.array([0.34, 0.80, 0.26], dtype=np.float32)
    corners_l = np.array(
        [
            [bmin[0], bmin[1], bmin[2]], [bmax[0], bmin[1], bmin[2]],
            [bmin[0], bmax[1], bmin[2]], [bmax[0], bmax[1], bmin[2]],
            [bmin[0], bmin[1], bmax[2]], [bmax[0], bmin[1], bmax[2]],
            [bmin[0], bmax[1], bmax[2]], [bmax[0], bmax[1], bmax[2]],
        ],
        dtype=np.float32,
    )
    corners_w = corners_l @ M.T + p0[None, :]
    corners_cam = cam.world_to_cam(corners_w)
    if np.all(corners_cam[:, 2] <= 0.14):
        return
    uv_c, z_c = cam.project(corners_cam)
    x0 = max(0, int(math.floor(float(np.min(uv_c[:, 0])))) - 2)
    y0 = max(0, int(math.floor(float(np.min(uv_c[:, 1])))) - 2)
    x1 = min(W, int(math.ceil(float(np.max(uv_c[:, 0])))) + 3)
    y1 = min(H, int(math.ceil(float(np.max(uv_c[:, 1])))) + 3)
    rw, rh = x1 - x0, y1 - y0
    if rw < 4 or rh < 4:
        return

    yy, xx = np.mgrid[y0:y1, x0:x1].astype(np.float32)
    inv_f = 1.0 / float(cam._focal)
    dx_c = (xx - float(cam.width) * 0.5) * inv_f
    dy_c = -((yy - (float(cam.height) * 0.5 + float(cam.cy_offset))) * inv_f)
    # Camera-space ray dirs -> world-space -> local torso space (unit local directions)
    R_cam = cam._R  # rows: right, up, forward
    d_wx = dx_c * R_cam[0, 0] + dy_c * R_cam[1, 0] + R_cam[2, 0]
    d_wy = dx_c * R_cam[0, 1] + dy_c * R_cam[1, 1] + R_cam[2, 1]
    d_wz = dx_c * R_cam[0, 2] + dy_c * R_cam[1, 2] + R_cam[2, 2]

    o_rel = cam._eye - p0
    o_l = M_inv @ o_rel
    d_lx = d_wx * M_inv[0, 0] + d_wy * M_inv[0, 1] + d_wz * M_inv[0, 2]
    d_ly = d_wx * M_inv[1, 0] + d_wy * M_inv[1, 1] + d_wz * M_inv[1, 2]
    d_lz = d_wx * M_inv[2, 0] + d_wy * M_inv[2, 1] + d_wz * M_inv[2, 2]
    dl_norm = np.sqrt(d_lx * d_lx + d_ly * d_ly + d_lz * d_lz) + 1e-8
    d_lx /= dl_norm
    d_ly /= dl_norm
    d_lz /= dl_norm

    # Fast ray-AABB slab intersection to cull empty ROI corners immediately
    inv_dx = 1.0 / np.where(np.abs(d_lx) > 1e-6, d_lx, np.where(d_lx >= 0, 1e-6, -1e-6))
    inv_dy = 1.0 / np.where(np.abs(d_ly) > 1e-6, d_ly, np.where(d_ly >= 0, 1e-6, -1e-6))
    inv_dz = 1.0 / np.where(np.abs(d_lz) > 1e-6, d_lz, np.where(d_lz >= 0, 1e-6, -1e-6))
    tx1, tx2 = (bmin[0] - o_l[0]) * inv_dx, (bmax[0] - o_l[0]) * inv_dx
    ty1, ty2 = (bmin[1] - o_l[1]) * inv_dy, (bmax[1] - o_l[1]) * inv_dy
    tz1, tz2 = (bmin[2] - o_l[2]) * inv_dz, (bmax[2] - o_l[2]) * inv_dz
    t_near = np.maximum(np.maximum(np.minimum(tx1, tx2), np.minimum(ty1, ty2)), np.minimum(tz1, tz2))
    t_far = np.minimum(np.minimum(np.maximum(tx1, tx2), np.maximum(ty1, ty2)), np.maximum(tz1, tz2))
    aabb_hit = (t_far > np.maximum(t_near, 0.0))
    if not bool(np.any(aabb_hit)):
        return

    iy, ix = np.nonzero(aabb_hit)
    rdx = d_lx[iy, ix]
    rdy = d_ly[iy, ix]
    rdz = d_lz[iy, ix]
    t_cur = np.maximum(t_near[iy, ix], 0.0)
    t_max = t_far[iy, ix]
    min_d = np.full_like(t_cur, 1e3)
    best_t = t_cur.copy()

    # Compact active-only sphere-tracing (16 steps + exact 2-step Newton polish = zero step-ring banding!)
    ox, oy, oz = float(o_l[0]), float(o_l[1]), float(o_l[2])
    act_idx = np.arange(len(t_cur), dtype=np.int32)
    for _ in range(16):
        ta = t_cur[act_idx]
        px = ox + rdx[act_idx] * ta
        py = oy + rdy[act_idx] * ta
        pz = oz + rdz[act_idx] * ta
        d_val, _, _, _ = _sdf_sculpted_torso_parts(px, py, pz)
        better = d_val < min_d[act_idx]
        if bool(np.any(better)):
            b_idx = act_idx[better]
            min_d[b_idx] = d_val[better]
            best_t[b_idx] = ta[better]
        t_next = ta + np.maximum(d_val, 0.0)
        t_cur[act_idx] = t_next
        still = (d_val > 0.0004) & (t_next < t_max[act_idx])
        if not bool(np.any(still)):
            break
        act_idx = act_idx[still]

    # Approximate pixel width in local torso units for silky 1.3px anti-aliased edge feathering
    z_mid = max(0.5, float(np.mean(z_c)))
    local_scale = max(0.15, float(np.linalg.norm(M[:, 0])))
    px_local = (z_mid * inv_f) / local_scale
    aa_band = max(0.004, px_local * 1.45)

    vis = min_d < aa_band
    if not bool(np.any(vis)):
        return

    iy_v = iy[vis]
    ix_v = ix[vis]
    rdx_v = rdx[vis]
    rdy_v = rdy[vis]
    rdz_v = rdz[vis]
    t_v = best_t[vis]
    md_v = min_d[vis]
    # Exact 2-step root polish on interior hit pixels eliminates 100% of concentric sphere-trace banding!
    interior = md_v < 0.003
    for _ in range(2):
        xh = ox + rdx_v * t_v
        yh = oy + rdy_v * t_v
        zh = oz + rdz_v * t_v
        d_pol, _, _, _ = _sdf_sculpted_torso_parts(xh, yh, zh)
        t_v = np.where(interior, t_v + np.clip(d_pol, -0.01, 0.01), t_v)
    xh = ox + rdx_v * t_v
    yh = oy + rdy_v * t_v
    zh = oz + rdz_v * t_v

    # Compute exact smooth 3D surface normals via 4-tap tetrahedron finite difference in local space
    eps = 0.006
    d_000, d_ch, d_wa, d_pe = _sdf_sculpted_torso_parts(xh, yh, zh)
    d1, _, _, _ = _sdf_sculpted_torso_parts(xh + eps, yh - eps, zh - eps)
    d2, _, _, _ = _sdf_sculpted_torso_parts(xh - eps, yh - eps, zh + eps)
    d3, _, _, _ = _sdf_sculpted_torso_parts(xh - eps, yh + eps, zh - eps)
    d4, _, _, _ = _sdf_sculpted_torso_parts(xh + eps, yh + eps, zh + eps)
    nlx = d1 - d2 - d3 + d4
    nly = -d1 - d2 + d3 + d4
    nlz = -d1 + d2 - d3 + d4
    # Inverse-transpose transform of normal to world space, then to camera shading space (+X right, +Y up, +Z toward viewer)
    N_invT = M_inv.T
    nwx = nlx * N_invT[0, 0] + nly * N_invT[0, 1] + nlz * N_invT[0, 2]
    nwy = nlx * N_invT[1, 0] + nly * N_invT[1, 1] + nlz * N_invT[1, 2]
    nwz = nlx * N_invT[2, 0] + nly * N_invT[2, 1] + nlz * N_invT[2, 2]
    nx = nwx * R_cam[0, 0] + nwy * R_cam[0, 1] + nwz * R_cam[0, 2]
    ny = nwx * R_cam[1, 0] + nwy * R_cam[1, 1] + nwz * R_cam[1, 2]
    nz = -(nwx * R_cam[2, 0] + nwy * R_cam[2, 1] + nwz * R_cam[2, 2])
    n_len = np.sqrt(nx * nx + ny * ny + nz * nz) + 1e-8
    nx /= n_len
    ny /= n_len
    nz = np.maximum(0.02, nz / n_len)

    # Per-pixel material assignment: yellow clearcoat shell + dark titanium waist + subtle brushed trim lips + flush emblem
    # Waist band cleanly occupies the recessed segment where d_waist wins
    d_shell = np.minimum(d_ch, d_pe)
    waist_w = np.clip((d_shell - d_wa) / 0.010 + 0.5, 0.0, 1.0)
    # Fine metallic bevel glint right on the waist lip transitions
    seam_dist = np.abs(d_shell - d_wa)
    trim_w = np.clip(1.0 - seam_dist / 0.0085, 0.0, 1.0) * 0.55
    # Subtle crevice AO inside the recessed waist joint
    crease_ao = 1.0 - 0.24 * np.exp(-((seam_dist / 0.016) ** 2))

    shell_bgr = np.array([shell_rgb[2], shell_rgb[1], shell_rgb[0]], dtype=np.float32)
    waist_bgr = np.array([waist_rgb[2], waist_rgb[1], waist_rgb[0]], dtype=np.float32)
    trim_bgr = np.array([trim_rgb[2], trim_rgb[1], trim_rgb[0]], dtype=np.float32)
    base = shell_bgr[None, :] * (1.0 - waist_w[:, None]) + waist_bgr[None, :] * waist_w[:, None]
    base = base * (1.0 - trim_w[:, None]) + trim_bgr[None, :] * trim_w[:, None]
    mt = float(metallic_shell) * (1.0 - waist_w) + 0.78 * waist_w + 0.12 * trim_w

    # Flush under-clearcoat circular crash-test calibration target right on sculpted upper chest!
    if show_emblem:
        emb_dx = xh
        emb_dy = yh - 0.525
        emb_r = np.sqrt(emb_dx * emb_dx + emb_dy * emb_dy)
        emb_rad = 0.118
        on_front = zh > 0.06
        emb_mask = np.clip((emb_rad - emb_r) / 0.007 + 0.5, 0.0, 1.0) * on_front.astype(np.float32)
        if bool(np.any(emb_mask > 0.01)):
            ring_mask = np.clip((emb_r - emb_rad * 0.83) / 0.006 + 0.5, 0.0, 1.0)
            q_black = (((emb_dx >= 0.0) & (emb_dy >= 0.0)) | ((emb_dx < 0.0) & (emb_dy < 0.0))).astype(np.float32)
            # Soft anti-aliased quadrant cross border
            ax_e = np.clip(np.abs(emb_dx) / 0.004, 0.0, 1.0)
            ay_e = np.clip(np.abs(emb_dy) / 0.004, 0.0, 1.0)
            cross_aa = np.minimum(ax_e, ay_e)
            dark_quad = np.maximum(ring_mask, q_black * cross_aa + (1.0 - cross_aa) * 0.55)
            blk_bgr = np.array([28.0, 22.0, 18.0], dtype=np.float32)
            gld_bgr = np.array([28.0, 208.0, 255.0], dtype=np.float32)
            emb_bgr = gld_bgr[None, :] * (1.0 - dark_quad[:, None]) + blk_bgr[None, :] * dark_quad[:, None]
            base = base * (1.0 - emb_mask[:, None]) + emb_bgr * emb_mask[:, None]
            # Glossy clearcoat stays smooth over the emblem!
            mt = mt * (1.0 - emb_mask * 0.35)

    # Identical Studio Dual-Softbox HDRI + Clearcoat Phong + Fresnel shader as spheres & capsules!
    ndotl1 = np.clip((nx * _SPHERE_L1[0] + ny * _SPHERE_L1[1] + nz * _SPHERE_L1[2]) * 0.60 + 0.40, 0.0, 1.0) ** 1.38
    ndotl2 = np.clip(nx * _SPHERE_L2[0] + ny * _SPHERE_L2[1] + nz * _SPHERE_L2[2], 0.0, 1.0)
    ndotl3 = np.clip(nx * _SPHERE_L3[0] + ny * _SPHERE_L3[1] + nz * _SPHERE_L3[2], 0.0, 1.0)
    ref_x = 2.0 * nz * nx
    ref_y = 2.0 * nz * ny
    softbox_key = np.exp(-(((ref_x + 0.36) ** 2) / 0.17 + ((ref_y - 0.64) ** 2) / 0.085))
    softbox_rim = np.exp(-(((ref_x - 0.70) ** 2) / 0.16 + ((ref_y - 0.22) ** 2) / 0.26))
    horizon_dark = np.exp(-((ref_y + 0.06) ** 2) / 0.055) * (0.28 * mt)
    ndoth = np.clip(nx * _SPHERE_H1[0] + ny * _SPHERE_H1[1] + nz * _SPHERE_H1[2], 0.0, 1.0)
    spec_broad = np.power(ndoth + 1e-6, 9.0 + 14.0 * mt) * (0.18 + 0.34 * mt)
    spec_coat = np.power(ndoth + 1e-6, 68.0) * (0.42 + 0.38 * mt) + softbox_key * (0.22 + 0.24 * mt)
    fresnel = np.power(np.clip(1.0 - nz, 0.0, 1.0), 2.55) * (0.42 + 0.28 * mt)

    rim = np.array([rim_rgb[2], rim_rgb[1], rim_rgb[0]], dtype=np.float32)
    cool_fill = np.array([178.0, 132.0, 66.0], dtype=np.float32)
    floor_bounce = np.array([98.0, 74.0, 48.0], dtype=np.float32)
    soft_cyan = np.array([235.0, 212.0, 165.0], dtype=np.float32)

    lit = (0.15 + 0.96 * ndotl1) * crease_ao
    spec_tint = base * mt[:, None] + 190.0 * (1.0 - mt[:, None])
    col = (
        base * (lit * (1.0 - horizon_dark))[:, None]
        + cool_fill[None, :] * (0.20 * ndotl2[:, None])
        + floor_bounce[None, :] * (0.15 * ndotl3[:, None])
        + spec_tint * spec_broad[:, None]
        + 255.0 * spec_coat[:, None]
        + soft_cyan[None, :] * (softbox_rim * (0.16 + 0.20 * mt))[:, None]
        + rim[None, :] * fresnel[:, None]
    )
    edge_ao = np.clip((1.0 - nz - 0.72) / 0.28, 0.0, 1.0)
    col *= (1.0 - 0.24 * edge_ao[:, None])
    col = np.clip(col, 0.0, 255.0)

    # Silky sub-pixel anti-aliased edge composite
    alpha = np.clip((aa_band - np.maximum(md_v, 0.0)) / aa_band, 0.0, 1.0)
    roi = canvas_bgr[y0:y1, x0:x1]
    bg_pix = roi[iy_v, ix_v].astype(np.float32)
    roi[iy_v, ix_v] = (col * alpha[:, None] + bg_pix * (1.0 - alpha[:, None])).astype(np.uint8)

    fg_roi = fg_mask[y0:y1, x0:x1]
    fg_roi[iy_v[alpha > 0.45], ix_v[alpha > 0.45]] = 255

    if z_buf_q is not None and z_mid < 45.0:
        # Write exact true per-pixel hit camera Z into quarter-res depth buffer for crisp Cinema Rack Focus!
        hit_m = alpha > 0.45
        if bool(np.any(hit_m)):
            pwx = p0[0] + xh[hit_m] * M[0, 0] + yh[hit_m] * M[0, 1] + zh[hit_m] * M[0, 2]
            pwy = p0[1] + xh[hit_m] * M[1, 0] + yh[hit_m] * M[1, 1] + zh[hit_m] * M[1, 2]
            pwz = p0[2] + xh[hit_m] * M[2, 0] + yh[hit_m] * M[2, 1] + zh[hit_m] * M[2, 2]
            z_hit = (
                (pwx - float(cam._eye[0])) * R_cam[2, 0]
                + (pwy - float(cam._eye[1])) * R_cam[2, 1]
                + (pwz - float(cam._eye[2])) * R_cam[2, 2]
            ).astype(np.float32)
            qh, qw = z_buf_q.shape[:2]
            qy = np.clip((y0 + iy_v[hit_m]) // 4, 0, qh - 1)
            qx = np.clip((x0 + ix_v[hit_m]) // 4, 0, qw - 1)
            z_buf_q[qy, qx] = z_hit


def _blend_sprite(
    canvas_bgr: np.ndarray,
    sprite_bgr: np.ndarray,
    alpha: np.ndarray,
    cx: float,
    cy: float,
    target_w: int,
    target_h: int,
) -> None:
    if target_w < 3 or target_h < 3:
        return
    if sprite_bgr.shape[1] != target_w or sprite_bgr.shape[0] != target_h:
        spr = cv2.resize(sprite_bgr, (target_w, target_h), interpolation=cv2.INTER_LINEAR)
        alp = cv2.resize(alpha, (target_w, target_h), interpolation=cv2.INTER_LINEAR)
    else:
        spr, alp = sprite_bgr, alpha

    H, W = canvas_bgr.shape[:2]
    x0 = int(round(cx - target_w * 0.5))
    y0 = int(round(cy - target_h * 0.5))
    x1, y1 = x0 + target_w, y0 + target_h
    cx0, cy0 = max(0, x0), max(0, y0)
    cx1, cy1 = min(W, x1), min(H, y1)
    if cx1 <= cx0 or cy1 <= cy0:
        return

    sx0, sy0 = cx0 - x0, cy0 - y0
    sx1, sy1 = sx0 + (cx1 - cx0), sy0 + (cy1 - cy0)
    a = alp[sy0:sy1, sx0:sx1, None]
    roi = canvas_bgr[cy0:cy1, cx0:cx1].astype(np.float32)
    out = spr[sy0:sy1, sx0:sx1].astype(np.float32) * a + roi * (1.0 - a)
    canvas_bgr[cy0:cy1, cx0:cx1] = out.astype(np.uint8)


# Precomputed unit studio lighting vectors (camera space: +Z forward, -Z toward viewer)
def _unit3(x: float, y: float, z: float) -> tuple[float, float, float]:
    inv = 1.0 / max(1e-8, math.sqrt(x * x + y * y + z * z))
    return (x * inv, y * inv, z * inv)


_L1X, _L1Y, _L1Z = _unit3(-0.44, 0.66, -0.60)
_L2X, _L2Y, _L2Z = _unit3(0.76, -0.18, -0.42)
_L3X, _L3Y, _L3Z = _unit3(0.08, -0.86, -0.40)
_H1X, _H1Y, _H1Z = _unit3(_L1X, _L1Y, _L1Z - 1.0)


def _shade_color_bgr_xyz(
    nx: float,
    ny: float,
    nz: float,
    base_rgb: tuple[int, int, int],
    metallic: float = 0.35,
    emissive: float = 0.0,
    rim_rgb: tuple[int, int, int] = (80, 220, 255),
) -> tuple[int, int, int]:
    """Fast scalar Studio Half-Lambert + 3-point bounce + metallic-tinted dual-specular Phong + Fresnel rim (BGR)."""
    mag = math.sqrt(nx * nx + ny * ny + nz * nz)
    if mag > 1e-8:
        inv = 1.0 / mag
        nx *= inv
        ny *= inv
        nz *= inv
    if nz > 0.0:
        nx, ny, nz = -nx, -ny, -nz

    d1 = (nx * _L1X + ny * _L1Y + nz * _L1Z) * 0.68 + 0.32
    ndotl1 = (d1 ** 1.25) if d1 > 0.0 else 0.0
    d2 = nx * _L2X + ny * _L2Y + nz * _L2Z
    ndotl2 = d2 if d2 > 0.0 else 0.0
    d3 = nx * _L3X + ny * _L3Y + nz * _L3Z
    ndotl3 = d3 if d3 > 0.0 else 0.0
    ndotv = -nz if nz < 0.0 else 0.0
    dh = nx * _H1X + ny * _H1Y + nz * _H1Z
    ndoth = dh if dh > 0.0 else 0.0

    spec_broad = (ndoth ** (8.0 + 12.0 * metallic)) * (0.14 + 0.34 * metallic) if ndoth > 0.0 else 0.0
    spec_sharp = (ndoth ** (24.0 + 44.0 * metallic)) * (0.24 + 0.56 * metallic) if ndoth > 0.0 else 0.0
    one_m_v = 1.0 - ndotv
    rim = (one_m_v ** 2.3) * (0.28 + 0.24 * metallic) if one_m_v > 0.0 else 0.0

    r, g, b = float(base_rgb[0]), float(base_rgb[1]), float(base_rgb[2])
    lit = (0.17 + 0.68 * emissive) + (0.92 - 0.30 * emissive) * ndotl1
    mt = 1.0 if metallic > 1.0 else (0.0 if metallic < 0.0 else metallic)
    inv_mt = 255.0 * (1.0 - mt)
    spec_w = 255.0 * spec_sharp
    fill2 = 0.18 * ndotl2
    fill3 = 0.12 * ndotl3

    cr = r * lit + 58.0 * fill2 + 46.0 * fill3 + (r * mt + inv_mt) * spec_broad + spec_w + rim_rgb[0] * rim
    cg = g * lit + 128.0 * fill2 + 72.0 * fill3 + (g * mt + inv_mt) * spec_broad + spec_w + rim_rgb[1] * rim
    cb = b * lit + 188.0 * fill2 + 98.0 * fill3 + (b * mt + inv_mt) * spec_broad + spec_w + rim_rgb[2] * rim
    return (
        0 if cb < 0.0 else (255 if cb > 255.0 else int(cb + 0.5)),
        0 if cg < 0.0 else (255 if cg > 255.0 else int(cg + 0.5)),
        0 if cr < 0.0 else (255 if cr > 255.0 else int(cr + 0.5)),
    )


def _shade_color_bgr(
    normal_cam: np.ndarray,
    base_rgb: tuple[int, int, int],
    metallic: float = 0.35,
    emissive: float = 0.0,
    rim_rgb: tuple[int, int, int] = (80, 220, 255),
) -> tuple[int, int, int]:
    """Studio Half-Lambert + 3-point bounce + metallic-tinted dual-specular Phong + Fresnel rim (BGR)."""
    return _shade_color_bgr_xyz(
        float(normal_cam[0]),
        float(normal_cam[1]),
        float(normal_cam[2]),
        base_rgb,
        metallic=metallic,
        emissive=emissive,
        rim_rgb=rim_rgb,
    )


def _draw_textured_quad(
    canvas: np.ndarray,
    poly: np.ndarray,
    base_bgr: tuple[int, int, int],
    texture_kind: str,
    alpha: float = 1.0,
) -> None:
    """Fast ROI-cropped perspective-correct PBR texture warp onto a 3D quad."""
    H, W = canvas.shape[:2]
    x0 = max(0, int(np.min(poly[:, 0])) - 1)
    y0 = max(0, int(np.min(poly[:, 1])) - 1)
    x1 = min(W, int(np.max(poly[:, 0])) + 2)
    y1 = min(H, int(np.max(poly[:, 1])) + 2)
    rw, rh = x1 - x0, y1 - y0
    if rw < 32 or rh < 32:
        cv2.fillConvexPoly(canvas, poly, base_bgr, lineType=cv2.LINE_AA)
        return

    dst = (poly - np.array([[x0, y0]], dtype=np.int32)).astype(np.float32)
    area = abs(cv2.contourArea(dst))
    if area < 600.0:
        cv2.fillConvexPoly(canvas, poly, base_bgr, lineType=cv2.LINE_AA)
        return

    tex_sz = 64 if max(rw, rh) < 180 else 128
    tex = get_material_texture(texture_kind, tex_sz)
    th, tw = tex.shape[:2]
    src = np.array([[0, 0], [tw - 1, 0], [tw - 1, th - 1], [0, th - 1]], dtype=np.float32)

    # Pre-tint texture by lit face BGR color + subtle studio directional key-light gradient (top-left bright -> bottom-right shade)
    tinted = np.clip(tex * np.array(base_bgr, dtype=np.float32)[None, None, :], 0, 255).astype(np.uint8)
    M = cv2.getPerspectiveTransform(src, dst)
    warped = cv2.warpPerspective(tinted, M, (rw, rh), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)
    if rw >= 48 and rh >= 48:
        gy = np.linspace(1.06, 0.92, rh, dtype=np.float32)[:, None]
        gx = np.linspace(1.04, 0.94, rw, dtype=np.float32)[None, :]
        warped = np.clip(warped.astype(np.float32) * (gy * gx)[:, :, None], 0.0, 255.0).astype(np.uint8)

    mask = np.zeros((rh, rw), dtype=np.uint8)
    cv2.fillConvexPoly(mask, np.round(dst).astype(np.int32), 255, lineType=cv2.LINE_AA)
    if alpha >= 0.99:
        cv2.copyTo(warped, mask, canvas[y0:y1, x0:x1])
    else:
        a = (mask.astype(np.float32) / 255.0) * alpha
        roi = canvas[y0:y1, x0:x1].astype(np.float32)
        out = warped.astype(np.float32) * a[:, :, None] + roi * (1.0 - a[:, :, None])
        canvas[y0:y1, x0:x1] = out.astype(np.uint8)


_GRAIN_CACHE: dict[tuple[int, int], tuple[np.ndarray, np.ndarray]] = {}
_VIGNETTE_CACHE: dict[tuple[int, int, float], np.ndarray] = {}


def _build_aces_filmic_lut() -> np.ndarray:
    """Calibrated display-referred ACES Filmic LUT (deep clean shadows, punchy mids, silky highlight rolloff)."""
    u = np.linspace(0.0, 1.0, 256, dtype=np.float32)
    exp_s = 0.78
    x_lin = np.power(u, 2.2) * exp_s
    y_lin = (x_lin * (2.51 * x_lin + 0.03)) / (x_lin * (2.43 * x_lin + 0.59) + 0.14)
    y_max = (exp_s * (2.51 * exp_s + 0.03)) / (exp_s * (2.43 * exp_s + 0.59) + 0.14)
    aces_srgb = np.power(np.clip(y_lin / max(1e-5, y_max), 0.0, 1.0), 1.0 / 2.2)
    # Blend 60% ACES filmic with 40% identity + gentle toe contrast to preserve studio slate depth
    out = np.clip(0.60 * aces_srgb + 0.40 * u, 0.0, 1.0)
    return np.clip(np.round(out * 255.0), 0, 255).astype(np.uint8)


_SCURVE_LUT: np.ndarray = _build_aces_filmic_lut()
_SAT_MAT: np.ndarray = np.array(
    [
        [1.0 + 0.12 * (2.0 / 3.0), -0.12 / 3.0, -0.12 / 3.0],
        [-0.12 / 3.0, 1.0 + 0.12 * (2.0 / 3.0), -0.12 / 3.0],
        [-0.12 / 3.0, -0.12 / 3.0, 1.0 + 0.12 * (2.0 / 3.0)],
    ],
    dtype=np.float32,
)


def _get_vignette_u8(h: int, w: int, strength: float) -> np.ndarray:
    """Cached smooth cinema lens radial vignette mask (H x W x 3, uint8)."""
    key = (h, w, round(float(strength), 2))
    cached = _VIGNETTE_CACHE.get(key)
    if cached is not None:
        return cached
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    nx = (xx - w * 0.46) / (w * 0.62)
    ny = (yy - h * 0.48) / (h * 0.58)
    r2 = nx * nx + ny * ny
    vig = np.clip(1.0 - float(strength) * np.clip((r2 - 0.28) / 1.15, 0.0, 1.0) ** 1.6, 0.48, 1.0)
    v_u8 = np.round(vig * 255.0).astype(np.uint8)
    mask3 = cv2.merge([v_u8, v_u8, v_u8])
    _VIGNETTE_CACHE[key] = mask3
    return mask3


def smootherstep(edge0: float, edge1: float, x: float) -> float:
    """Quintic Perlin smootherstep (C2-continuous: zero velocity & zero acceleration snap at endpoints)."""
    t = max(0.0, min(1.0, (x - edge0) / max(1e-6, edge1 - edge0)))
    return t * t * t * (t * (t * 6.0 - 15.0) + 10.0)


def rack_focus_depth(z_from: float, z_to: float, t: float, t_start: float, t_end: float) -> float:
    """Silky C2-continuous cinema follow-focus depth pull from z_from to z_to."""
    f = smootherstep(t_start, t_end, t)
    return z_from + (z_to - z_from) * f


def _blend_u8_mask(a_bgr: np.ndarray, b_bgr: np.ndarray, w_u8: np.ndarray) -> np.ndarray:
    """Fast C++ OpenCV SIMD alpha blend of two BGR frames by a single-channel uint8 weight mask."""
    if int(w_u8.max()) == 0:
        return a_bgr
    inv = 255 - w_u8
    w3 = cv2.merge([w_u8, w_u8, w_u8])
    iw3 = cv2.merge([inv, inv, inv])
    return cv2.add(
        cv2.multiply(a_bgr, iw3, scale=1.0 / 255.0, dtype=cv2.CV_8U),
        cv2.multiply(b_bgr, w3, scale=1.0 / 255.0, dtype=cv2.CV_8U),
    )


def _apply_rack_focus_dof(
    img_bgr: np.ndarray,
    z_buf_q: np.ndarray,
    focus_depth: float,
    dof_strength: float,
    dof_range: float = 1.6,
    dof_bokeh_boost: float = 0.30,
) -> np.ndarray:
    """True depth-map cinematic Rack Focus (Depth of Field) with 4-stop smooth optical pyramid & anti-halo near/far CoC."""
    H, W = img_bgr.shape[:2]
    strength = float(np.clip(dof_strength, 0.0, 1.0))
    if strength <= 1e-3:
        return img_bgr

    band = max(0.08, float(dof_range) * 0.20)
    denom = max(0.18, float(dof_range))
    delta = np.abs(z_buf_q - float(focus_depth))
    coc_lin = np.clip((delta - band) / denom, 0.0, 1.0)
    # Smooth C1 Hermite depth falloff (eliminates abrupt focus-edge snapping!)
    coc_base = (coc_lin * coc_lin * (3.0 - 2.0 * coc_lin)) * strength

    # Separate near-plane (foreground) vs far-plane (background) CoC to avoid ugly halo artifacts:
    # - Out-of-focus foreground softly bleeds over the sharp background (dilate + feather).
    # - Sharp foreground stays razor-crisp against a creamy blurred background.
    near_mask = z_buf_q < (float(focus_depth) - band * 0.45)
    coc_near = np.where(near_mask, coc_base, 0.0).astype(np.float32)
    coc_far = np.where(~near_mask, coc_base, 0.0).astype(np.float32)

    if float(np.max(coc_near)) > 0.015:
        k_dil = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (5, 5))
        coc_near = cv2.dilate(coc_near, k_dil, iterations=1)
        coc_near = cv2.GaussianBlur(coc_near, (11, 11), 2.9)
    if float(np.max(coc_far)) > 0.015:
        coc_far_blur = cv2.GaussianBlur(coc_far, (7, 7), 1.5)
        sharp_fg = (delta <= band * 1.15) & (z_buf_q < 18.0)
        coc_far = np.where(sharp_fg, coc_far * 0.14, coc_far_blur)

    coc_q = np.clip(np.maximum(coc_near, coc_far), 0.0, 1.0)
    if float(np.max(coc_q)) <= 0.01:
        return img_bgr

    # Multi-scale 4-stop optical bokeh pyramid:
    # - blur_soft (sigma=2.0) & blur_mid (sigma=5.2) at half-res
    # - blur_far (sigma=5.7 at quarter-res == sigma=11.4 at half-res, 8x faster, optically identical!)
    hw, hh = max(1, W // 2), max(1, H // 2)
    qw, qh = max(1, W // 4), max(1, H // 4)
    half = cv2.resize(img_bgr, (hw, hh), interpolation=cv2.INTER_AREA)
    if dof_bokeh_boost > 0.01:
        # Fast uint8 highlight boost for creamy bokeh discs
        hl = cv2.subtract(half, 180)
        hl_boost = cv2.multiply(hl, float(dof_bokeh_boost) * 2.25)
        half_bokeh = cv2.add(half, hl_boost)
    else:
        half_bokeh = half

    blur_soft_h = cv2.GaussianBlur(half_bokeh, (0, 0), sigmaX=2.0)
    blur_mid_h = cv2.GaussianBlur(half_bokeh, (0, 0), sigmaX=5.2)
    qtr_bokeh = cv2.resize(half_bokeh, (qw, qh), interpolation=cv2.INTER_AREA)
    blur_far_h = cv2.resize(cv2.GaussianBlur(qtr_bokeh, (0, 0), sigmaX=5.7), (hw, hh), interpolation=cv2.INTER_LINEAR)

    # Blend the 3 bokeh tiers at half-res first (4x fewer pixels!) then upscale ONCE to full-res!
    t2_q = np.clip((coc_q - 0.34) / 0.34, 0.0, 1.0)
    w2_q = np.round((t2_q * t2_q * (3.0 - 2.0 * t2_q)) * 255.0).astype(np.uint8)
    w2_h = cv2.resize(w2_q, (hw, hh), interpolation=cv2.INTER_LINEAR)
    bokeh_h = _blend_u8_mask(blur_soft_h, blur_mid_h, w2_h)

    t3_q = np.clip((coc_q - 0.68) / 0.32, 0.0, 1.0)
    w3_q = np.round((t3_q * t3_q * (3.0 - 2.0 * t3_q)) * 255.0).astype(np.uint8)
    w3_h = cv2.resize(w3_q, (hw, hh), interpolation=cv2.INTER_LINEAR)
    bokeh_h = _blend_u8_mask(bokeh_h, blur_far_h, w3_h)

    bokeh_full = cv2.resize(bokeh_h, (W, H), interpolation=cv2.INTER_LINEAR)
    t1_q = np.clip(coc_q / 0.34, 0.0, 1.0)
    w1_q = np.round((t1_q * t1_q * (3.0 - 2.0 * t1_q)) * 255.0).astype(np.uint8)
    w1_u8 = cv2.resize(w1_q, (W, H), interpolation=cv2.INTER_LINEAR)
    return _blend_u8_mask(img_bgr, bokeh_full, w1_u8)


def _polish_frame(
    canvas: np.ndarray,
    fg_mask: np.ndarray,
    *,
    z_buf_q: np.ndarray | None = None,
    focus_depth: float | None = None,
    dof_strength: float = 0.0,
    dof_range: float = 1.6,
    dof_bokeh_boost: float = 0.30,
    vignette: float = 0.0,
) -> np.ndarray:
    """Fast cinema finish: drop-shadow/AO halo, crisp unsharp, optional Rack Focus DoF, S-curve LUT, sat lift, lens vignette & grain."""
    H, W = canvas.shape[:2]
    qh, qw = max(1, H // 4), max(1, W // 4)
    m_small = cv2.resize(fg_mask, (qw, qh), interpolation=cv2.INTER_AREA).astype(np.float32) * (1.0 / 255.0)
    # Soft drop shadow: shifted down/right + tight AO halo hugging the silhouette (all at 1/4 res)
    M = np.float32([[1, 0, 5], [0, 1, 9]])
    shifted = cv2.warpAffine(m_small, M, (qw, qh))
    drop = cv2.GaussianBlur(shifted, (0, 0), 7.0)
    halo = cv2.GaussianBlur(m_small, (0, 0), 3.0)
    sh_q = np.clip(drop * 0.50 + halo * 0.22, 0.0, 0.62)
    # Apply silhouette exclusion in quarter-res then refine crisp foreground with uint8 mask
    shade_q = np.clip((1.0 - sh_q * (1.0 - m_small)) * 255.0, 0, 255).astype(np.uint8)
    shade_u8 = cv2.resize(shade_q, (W, H), interpolation=cv2.INTER_LINEAR)
    # Keep opaque foreground strictly unshaded by its own drop shadow
    cv2.bitwise_or(shade_u8, fg_mask, dst=shade_u8)
    out = cv2.multiply(canvas, cv2.merge([shade_u8, shade_u8, shade_u8]), scale=1.0 / 255.0, dtype=cv2.CV_8U)

    # Gentle unsharp mask in uint8 SIMD BEFORE optical DoF (keeps focal plane razor-crisp & bokeh creamy!)
    blur = cv2.GaussianBlur(out, (7, 7), 1.6)
    out = cv2.addWeighted(out, 1.38, blur, -0.38, 0.0)

    # Optional cinematic Depth-of-Field / Rack Focus
    if z_buf_q is not None and focus_depth is not None and dof_strength > 1e-3:
        out = _apply_rack_focus_dof(
            out,
            z_buf_q,
            focus_depth=focus_depth,
            dof_strength=dof_strength,
            dof_range=dof_range,
            dof_bokeh_boost=dof_bokeh_boost,
        )

    # Soft S-curve contrast via 256-entry LUT + 1.10x saturation lift via 3x3 matrix
    out = cv2.LUT(out, _SCURVE_LUT)
    out = cv2.transform(out, _SAT_MAT)

    # Optional smooth radial cinema lens vignette
    if vignette > 1e-3:
        vig_mask = _get_vignette_u8(H, W, vignette)
        out = cv2.multiply(out, vig_mask, scale=1.0 / 255.0, dtype=cv2.CV_8U)

    # Static grain (same every frame: hides banding without temporal noise)
    pair = _GRAIN_CACHE.get((H, W))
    if pair is None:
        rng = np.random.default_rng(7)
        g = np.round(rng.normal(0.0, 1.5, (H, W))).astype(np.int16)
        gp = np.repeat(np.clip(g, 0, 12).astype(np.uint8)[:, :, None], 3, axis=2)
        gn = np.repeat(np.clip(-g, 0, 12).astype(np.uint8)[:, :, None], 3, axis=2)
        pair = (gp, gn)
        _GRAIN_CACHE[(H, W)] = pair
    gp, gn = pair
    out = cv2.add(out, gp)
    out = cv2.subtract(out, gn)
    return out


@dataclass
class _RenderItem:
    depth: float
    kind: str
    payload: tuple


class Scene3D:
    """Studio 3D scene builder with PBR textures, smooth Phong shading, shadows, and optical bloom."""

    def __init__(self, camera: Camera3D) -> None:
        self.cam = camera
        self._items: list[_RenderItem] = []
        self._bloom_items: list[tuple[str, tuple]] = []

    def add_quad(
        self,
        pts_world: np.ndarray,
        rgb: tuple[int, int, int],
        metallic: float = 0.45,
        emissive: float = 0.0,
        outline_bgr: tuple[int, int, int] | None = None,
        outline_w: int = 0,
        double_sided: bool = True,
        rim_rgb: tuple[int, int, int] = (80, 220, 255),
        alpha: float = 1.0,
        texture: str | None = None,
        bevel_edge: bool = False,
        bloom: bool = False,
        depth_bias: float = 0.0,
    ) -> None:
        cam_pts = self.cam.world_to_cam(pts_world)
        if np.any(cam_pts[:, 2] <= 0.12):
            return
        p0x, p0y, p0z = float(cam_pts[0, 0]), float(cam_pts[0, 1]), float(cam_pts[0, 2])
        e1x, e1y, e1z = float(cam_pts[1, 0]) - p0x, float(cam_pts[1, 1]) - p0y, float(cam_pts[1, 2]) - p0z
        e2x, e2y, e2z = float(cam_pts[2, 0]) - p0x, float(cam_pts[2, 1]) - p0y, float(cam_pts[2, 2]) - p0z
        nx = e1y * e2z - e1z * e2y
        ny = e1z * e2x - e1x * e2z
        nz = e1x * e2y - e1y * e2x
        if not double_sided and nz > 0.0:
            return
        uv, z = self.cam.project(cam_pts)
        depth = float(np.mean(z)) + float(depth_bias)
        bgr = _shade_color_bgr_xyz(nx, ny, nz, rgb, metallic=metallic, emissive=emissive, rim_rgb=rim_rgb)
        poly = np.round(uv).astype(np.int32)
        edge_col = None
        if bevel_edge:
            # Soft metallic specular edge highlight instead of harsh cartoon black ink
            edge_col = (min(255, bgr[0] + 38), min(255, bgr[1] + 38), min(255, bgr[2] + 38))
        elif outline_bgr is not None and outline_w > 0:
            edge_col = outline_bgr
        self._items.append(_RenderItem(depth, "poly", (poly, bgr, edge_col, max(1, outline_w) if bevel_edge else outline_w, alpha, texture)))
        if bloom or emissive >= 0.42:
            self._bloom_items.append(("poly", (poly, (rgb[2], rgb[1], rgb[0]), max(0.35, emissive))))

    def add_line_3d(
        self,
        p0: tuple[float, float, float],
        p1: tuple[float, float, float],
        rgb: tuple[int, int, int],
        width: int = 2,
        bloom: bool = False,
        depth_bias: float = 0.0,
        additive: bool = False,
    ) -> None:
        pts = np.array([p0, p1], dtype=np.float32)
        cam_pts = self.cam.world_to_cam(pts)
        if np.any(cam_pts[:, 2] <= 0.12):
            return
        uv, z = self.cam.project(cam_pts)
        bgr = (rgb[2], rgb[1], rgb[0])
        pt0 = (int(round(uv[0, 0])), int(round(uv[0, 1])))
        pt1 = (int(round(uv[1, 0])), int(round(uv[1, 1])))
        kind = "add_line" if additive else "line"
        self._items.append(_RenderItem(float(np.mean(z)) + depth_bias, kind, (pt0, pt1, bgr, width)))
        if bloom:
            self._bloom_items.append(("line", (pt0, pt1, bgr, width + 3)))

    def add_ground_shadow(
        self,
        center: tuple[float, float, float],
        rx: float,
        rz: float,
        opacity: float = 0.55,
    ) -> None:
        """Project a soft blurred dark contact shadow ellipse on a horizontal 3D plane."""
        u, v, z, scale = self.cam.project_point(center)
        if z <= 0.15:
            return
        pw = max(6, int(round(rx * scale)))
        ph = max(4, int(round(rz * scale * 0.42)))
        self._items.append(_RenderItem(z + 0.08, "shadow", (int(round(u)), int(round(v)), pw, ph, opacity)))

    def add_sphere(
        self,
        center: tuple[float, float, float],
        radius: float,
        rgb: tuple[int, int, int],
        metallic: float = 0.40,
        emissive: float = 0.0,
        rim_rgb: tuple[int, int, int] = (80, 220, 255),
        squash_y: float = 1.0,
        depth_bias: float = 0.0,
        bloom: bool = False,
    ) -> tuple[float, float, float]:
        u, v, z, scale = self.cam.project_point(center)
        if z <= 0.12:
            return (u, v, 0.0)
        pr = radius * scale
        self._items.append(
            _RenderItem(z + depth_bias, "sphere", (u, v, pr, pr * squash_y, rgb, metallic, rim_rgb, emissive))
        )
        if bloom or emissive >= 0.45:
            self._bloom_items.append(("circle", (int(round(u)), int(round(v)), max(4, int(round(pr * 0.92))), (rgb[2], rgb[1], rgb[0]), max(0.35, emissive * 0.85))))
        return (u, v, pr)

    def add_capsule(
        self,
        p0: tuple[float, float, float],
        p1: tuple[float, float, float],
        r0: float,
        r1: float,
        rgb: tuple[int, int, int],
        metallic: float = 0.38,
        rim_rgb: tuple[int, int, int] = (80, 220, 255),
        segments: int = 16,
        emissive: float = 0.0,
        depth_bias: float = 0.0,
    ) -> None:
        """Silky-smooth per-pixel analytical HDRI clearcoat 3D tapered capsule (zero cylinder-to-sphere seams)."""
        u0, v0, z0, s0 = self.cam.project_point(p0)
        u1, v1, z1, s1 = self.cam.project_point(p1)
        if z0 <= 0.12 or z1 <= 0.12:
            return
        pr0 = float(r0) * s0
        pr1 = float(r1) * s1
        depth = 0.5 * (z0 + z1) + float(depth_bias)
        self._items.append(
            _RenderItem(depth, "capsule", (u0, v0, pr0, z0, u1, v1, pr1, z1, rgb, metallic, rim_rgb, emissive))
        )

    def add_sculpted_torso(
        self,
        pelvis_w: tuple[float, float, float],
        m_local_to_world: np.ndarray,
        shell_rgb: tuple[int, int, int],
        waist_rgb: tuple[int, int, int],
        trim_rgb: tuple[int, int, int],
        rim_rgb: tuple[int, int, int] = (80, 220, 255),
        metallic_shell: float = 0.44,
        show_emblem: bool = True,
        depth_bias: float = 0.0,
    ) -> None:
        """Add unified per-pixel ray-marched sculpted 3D robotic torso (chest + recessed waist + pelvis + flush emblem)."""
        center_w = tuple((np.array(pelvis_w, dtype=np.float32) + np.asarray(m_local_to_world, dtype=np.float32) @ np.array([0.0, 0.34, 0.0], dtype=np.float32)).tolist())
        _, _, z_mid, _ = self.cam.project_point(center_w)
        if z_mid <= 0.14:
            return
        self._items.append(
            _RenderItem(
                z_mid + float(depth_bias),
                "torso",
                (
                    pelvis_w,
                    np.asarray(m_local_to_world, dtype=np.float32).copy(),
                    shell_rgb,
                    waist_rgb,
                    trim_rgb,
                    rim_rgb,
                    metallic_shell,
                    show_emblem,
                ),
            )
        )

    def add_box(
        self,
        center: tuple[float, float, float],
        size: tuple[float, float, float],
        rgb: tuple[int, int, int],
        rot: tuple[float, float, float] = (0.0, 0.0, 0.0),
        metallic: float = 0.55,
        emissive: float = 0.0,
        outline_w: int = 0,
        rim_rgb: tuple[int, int, int] = (80, 220, 255),
        alpha: float = 1.0,
        texture: str | None = "brushed_steel",
        bloom: bool = False,
        depth_bias: float = 0.0,
    ) -> None:
        """Oriented 3D machined block with perspective-correct PBR texture & subtle specular bevel edges."""
        hx, hy, hz = size[0] * 0.5, size[1] * 0.5, size[2] * 0.5
        verts = np.array(
            [
                [-hx, -hy, -hz], [hx, -hy, -hz], [hx, hy, -hz], [-hx, hy, -hz],
                [-hx, -hy, hz], [hx, -hy, hz], [hx, hy, hz], [-hx, hy, hz],
            ],
            dtype=np.float32,
        )
        R = rot_matrix(*rot)
        w_verts = verts @ R.T + np.array(center, dtype=np.float32)[None, :]
        faces = (
            (0, 3, 2, 1),  # -Z
            (4, 5, 6, 7),  # +Z
            (0, 1, 5, 4),  # -Y
            (2, 3, 7, 6),  # +Y
            (0, 4, 7, 3),  # -X
            (1, 2, 6, 5),  # +X
        )
        eff_tex = texture
        if eff_tex == "brushed_steel" and metallic < 0.25:
            eff_tex = "concrete"
        use_tex = None if emissive >= 0.45 else eff_tex
        c_cam = self.cam.world_to_cam(np.array([center], dtype=np.float32))[0]
        w_cam = self.cam.world_to_cam(w_verts)
        for f in faces:
            if alpha >= 0.99:
                f_cam = w_cam[list(f)]
                fc = np.mean(f_cam, axis=0)
                n_out = np.cross(f_cam[1] - f_cam[0], f_cam[2] - f_cam[0])
                if float(np.dot(n_out, fc - c_cam)) < 0.0:
                    n_out = -n_out
                # Camera is at origin; front face has outward normal pointing back toward camera (dot(n_out, fc) < 0)
                if float(np.dot(n_out, fc)) >= 0.0:
                    continue
            self.add_quad(
                w_verts[list(f)],
                rgb=rgb,
                metallic=metallic,
                emissive=emissive,
                outline_w=outline_w,
                double_sided=True,
                rim_rgb=rim_rgb,
                alpha=alpha,
                texture=use_tex,
                bevel_edge=(emissive < 0.45 and alpha >= 0.9),
                bloom=bloom,
                depth_bias=depth_bias,
            )

    def add_cylinder(
        self,
        p0: tuple[float, float, float],
        p1: tuple[float, float, float],
        r0: float,
        r1: float | None = None,
        rgb: tuple[int, int, int] = (150, 170, 195),
        segments: int = 24,
        metallic: float = 0.60,
        emissive: float = 0.0,
        caps: bool = True,
        outline_w: int = 0,
        rim_rgb: tuple[int, int, int] = (80, 220, 255),
        alpha: float = 1.0,
        texture: str | None = None,
        bloom: bool = False,
        depth_bias: float = 0.0,
    ) -> None:
        """Silky smooth multi-segment Phong-lit 3D cylinder / cone (batch-projected & backface-culled)."""
        rad1 = r0 if r1 is None else r1
        ax, ay, az = float(p1[0] - p0[0]), float(p1[1] - p0[1]), float(p1[2] - p0[2])
        length = math.sqrt(ax * ax + ay * ay + az * az)
        if length < 1e-5:
            return
        inv_l = 1.0 / length
        wx, wy, wz = ax * inv_l, ay * inv_l, az * inv_l
        if abs(wy) < 0.9:
            ux, uy, uz = _unit3(wz, 0.0, -wx)
        else:
            ux, uy, uz = _unit3(0.0, -wz, wy)
        vx = wy * uz - wz * uy
        vy = wz * ux - wx * uz
        vz = wx * uy - wy * ux

        angles = np.linspace(0.0, 2.0 * math.pi, segments, endpoint=False, dtype=np.float32)
        cs = np.cos(angles)
        sn = np.sin(angles)
        u_arr = np.array([ux, uy, uz], dtype=np.float32)
        v_arr = np.array([vx, vy, vz], dtype=np.float32)
        dir_r = cs[:, None] * u_arr[None, :] + sn[:, None] * v_arr[None, :]
        a_arr = np.array(p0, dtype=np.float32)
        b_arr = np.array(p1, dtype=np.float32)
        ring0 = a_arr[None, :] + float(r0) * dir_r
        ring1 = b_arr[None, :] + float(rad1) * dir_r

        # Batch project both rings + spine endpoints in ONE matrix multiply!
        all_pts = np.vstack([ring0, ring1, a_arr[None, :], b_arr[None, :]])
        cam_all = self.cam.world_to_cam(all_pts)
        cam_r0 = cam_all[:segments]
        cam_r1 = cam_all[segments : 2 * segments]
        if np.any(cam_r0[:, 2] <= 0.12) or np.any(cam_r1[:, 2] <= 0.12):
            return
        uv_all, z_all = self.cam.project(cam_all[: 2 * segments])
        uv_i = np.round(uv_all).astype(np.int32)
        uv0 = uv_i[:segments]
        uv1 = uv_i[segments : 2 * segments]
        z0 = z_all[:segments]
        z1 = z_all[segments : 2 * segments]
        c_mid = 0.5 * (cam_all[2 * segments] + cam_all[2 * segments + 1])
        cmx, cmy, cmz = float(c_mid[0]), float(c_mid[1]), float(c_mid[2])
        cull_back = alpha >= 0.99
        do_bloom = bloom or emissive >= 0.42
        b_col = (rgb[2], rgb[1], rgb[0])
        b_str = max(0.35, emissive)
        items = self._items
        bloom_items = self._bloom_items
        db = float(depth_bias)

        for i in range(segments):
            j = (i + 1) % segments
            q0 = cam_r0[i]
            q1 = cam_r0[j]
            q2 = cam_r1[j]
            q3 = cam_r1[i]
            if cull_back:
                fx = 0.25 * (float(q0[0]) + float(q1[0]) + float(q2[0]) + float(q3[0]))
                fy = 0.25 * (float(q0[1]) + float(q1[1]) + float(q2[1]) + float(q3[1]))
                fz = 0.25 * (float(q0[2]) + float(q1[2]) + float(q2[2]) + float(q3[2]))
                # Outward radial vector from cylinder centerline; skip far back faces safely
                if (fx - cmx) * fx + (fy - cmy) * fy + (fz - cmz) * fz > 0.08 * (r0 + rad1) * fz:
                    continue
            e1x, e1y, e1z = float(q1[0] - q0[0]), float(q1[1] - q0[1]), float(q1[2] - q0[2])
            e2x, e2y, e2z = float(q2[0] - q0[0]), float(q2[1] - q0[1]), float(q2[2] - q0[2])
            nx = e1y * e2z - e1z * e2y
            ny = e1z * e2x - e1x * e2z
            nz = e1x * e2y - e1y * e2x
            bgr = _shade_color_bgr_xyz(nx, ny, nz, rgb, metallic=metallic, emissive=emissive, rim_rgb=rim_rgb)
            poly = np.array([uv0[i], uv0[j], uv1[j], uv1[i]], dtype=np.int32)
            depth = 0.25 * (float(z0[i]) + float(z0[j]) + float(z1[j]) + float(z1[i])) + db
            items.append(_RenderItem(depth, "poly", (poly, bgr, None, outline_w, alpha, texture)))
            if do_bloom:
                bloom_items.append(("poly", (poly, b_col, b_str)))

        if caps and segments >= 6:
            if r0 > 1e-4:
                self.add_quad(ring0[::-1], rgb=rgb, metallic=metallic, emissive=emissive, rim_rgb=rim_rgb, alpha=alpha, bevel_edge=(emissive < 0.4), depth_bias=db)
            if rad1 > 1e-4:
                self.add_quad(ring1, rgb=rgb, metallic=metallic, emissive=emissive, rim_rgb=rim_rgb, alpha=alpha, bevel_edge=(emissive < 0.4), depth_bias=db)

    def add_gear_3d(
        self,
        center: tuple[float, float, float],
        outer_r: float,
        thickness: float,
        teeth: int,
        angle: float,
        rgb: tuple[int, int, int],
        rot: tuple[float, float, float] = (0.0, 0.0, 0.0),
        metallic: float = 0.72,
    ) -> None:
        """Machined 3D metallic spur gear with turned brass/steel rim, recessed web & beveled teeth."""
        R = rot_matrix(*rot)
        c = np.array(center, dtype=np.float32)
        p_back = tuple((c + R @ np.array([0.0, 0.0, -thickness * 0.5], dtype=np.float32)).tolist())
        p_front = tuple((c + R @ np.array([0.0, 0.0, thickness * 0.5], dtype=np.float32)).tolist())
        self.add_cylinder(p_back, p_front, outer_r * 0.82, outer_r * 0.82, rgb, segments=26, metallic=metallic)
        # Inner darker recessed flange ring for depth detail
        p_fb = tuple((c + R @ np.array([0.0, 0.0, thickness * 0.51], dtype=np.float32)).tolist())
        p_ff = tuple((c + R @ np.array([0.0, 0.0, thickness * 0.58], dtype=np.float32)).tolist())
        dark_rgb = (max(0, int(rgb[0] * 0.65)), max(0, int(rgb[1] * 0.65)), max(0, int(rgb[2] * 0.65)))
        self.add_cylinder(p_fb, p_ff, outer_r * 0.60, outer_r * 0.60, dark_rgb, segments=24, metallic=metallic)
        # Polished steel axle hub + bolt cap
        p_hb = tuple((c + R @ np.array([0.0, 0.0, -thickness * 0.72], dtype=np.float32)).tolist())
        p_hf = tuple((c + R @ np.array([0.0, 0.0, thickness * 0.76], dtype=np.float32)).tolist())
        self.add_cylinder(p_hb, p_hf, outer_r * 0.27, outer_r * 0.25, (205, 220, 238), segments=18, metallic=0.88)

        tooth_w = (2.0 * math.pi * outer_r * 0.82) / (teeth * 2.05)
        tooth_h = outer_r * 0.25
        for i in range(teeth):
            a = angle + i * (2.0 * math.pi / teeth)
            local_pos = np.array([math.cos(a) * (outer_r * 0.88), math.sin(a) * (outer_r * 0.88), 0.0], dtype=np.float32)
            tx, ty, tz = tooth_h * 0.5, tooth_w * 0.5, thickness * 0.45
            c_a, s_a = math.cos(a), math.sin(a)
            Rt = np.array([[c_a, -s_a, 0], [s_a, c_a, 0], [0, 0, 1]], dtype=np.float32)
            verts = np.array(
                [
                    [-tx, -ty, -tz], [tx, -ty * 0.72, -tz], [tx, ty * 0.72, -tz], [-tx, ty, -tz],
                    [-tx, -ty, tz], [tx, -ty * 0.72, tz], [tx, ty * 0.72, tz], [-tx, ty, tz],
                ],
                dtype=np.float32,
            )
            w_verts = (verts @ Rt.T + local_pos[None, :]) @ R.T + c[None, :]
            for f in ((4, 5, 6, 7), (0, 3, 2, 1), (1, 2, 6, 5), (0, 1, 5, 4), (2, 3, 7, 6)):
                self.add_quad(w_verts[list(f)], rgb=rgb, metallic=metallic, bevel_edge=True)

    def add_arrow_3d(
        self,
        p0: tuple[float, float, float],
        p1: tuple[float, float, float],
        rgb: tuple[int, int, int],
        shaft_r: float = 0.075,
        head_r: float = 0.19,
        head_len_frac: float = 0.30,
    ) -> None:
        """Glowing cinema-grade 3D cylindrical + conical force arrow with optical bloom!"""
        a = np.array(p0, dtype=np.float32)
        b = np.array(p1, dtype=np.float32)
        vec = b - a
        if float(np.linalg.norm(vec)) < 1e-4:
            return
        mid = a + vec * (1.0 - head_len_frac)
        self.add_cylinder(tuple(a.tolist()), tuple(mid.tolist()), shaft_r, shaft_r, rgb, segments=16, metallic=0.25, emissive=0.52, caps=True, bloom=True)
        self.add_cylinder(tuple(mid.tolist()), tuple(b.tolist()), head_r, 0.004, rgb, segments=18, metallic=0.25, emissive=0.62, caps=True, bloom=True)

    def add_coil_spring(
        self,
        p0: tuple[float, float, float],
        p1: tuple[float, float, float],
        coil_radius: float = 0.16,
        wire_radius: float = 0.032,
        turns: int = 5,
        rgb: tuple[int, int, int] = (176, 194, 216),
        metallic: float = 0.78,
        steps_per_turn: int = 14,
    ) -> None:
        """True 3D smooth helical steel coil spring connecting p0 to p1."""
        a = np.array(p0, dtype=np.float32)
        b = np.array(p1, dtype=np.float32)
        axis = b - a
        length = float(np.linalg.norm(axis))
        if length < 1e-4:
            return
        w_ax = axis / length
        ref = np.array([0.0, 1.0, 0.0], dtype=np.float32) if abs(w_ax[1]) < 0.9 else np.array([1.0, 0.0, 0.0], dtype=np.float32)
        u_ax = _normalize(np.cross(ref, w_ax))
        v_ax = _normalize(np.cross(w_ax, u_ax))
        steps = max(16, turns * max(8, steps_per_turn))
        pts = []
        for s in range(steps + 1):
            frac = s / float(steps)
            ang = frac * turns * 2.0 * math.pi
            pt = a + axis * frac + coil_radius * (math.cos(ang) * u_ax + math.sin(ang) * v_ax)
            pts.append(tuple(pt.tolist()))
        for q0, q1 in zip(pts[:-1], pts[1:]):
            self.add_cylinder(q0, q1, wire_radius, wire_radius, rgb, segments=8, metallic=metallic, caps=False)

    def add_disc_textured(
        self,
        center: tuple[float, float, float],
        radius: float,
        rot: tuple[float, float, float] = (0.0, 0.0, 0.0),
        rgb: tuple[int, int, int] = (212, 224, 238),
        metallic: float = 0.88,
        emissive: float = 0.0,
        rim_rgb: tuple[int, int, int] = (130, 224, 255),
        texture: str = "turned_steel",
        segments: int = 28,
        depth_bias: float = 0.0,
    ) -> None:
        """Perspective-warped circular metallic disc with concentric lathe-turned anisotropic PBR texture."""
        R = rot_matrix(*rot)
        c = np.array(center, dtype=np.float32)
        r = float(radius)
        corners_local = np.array([[-r, r, 0.0], [r, r, 0.0], [r, -r, 0.0], [-r, -r, 0.0]], dtype=np.float32)
        corners_w = corners_local @ R.T + c[None, :]
        cam_c = self.cam.world_to_cam(corners_w)
        if np.any(cam_c[:, 2] <= 0.14):
            return
        uv_q, z_q = self.cam.project(cam_c)
        angles = np.linspace(0.0, 2.0 * math.pi, segments, endpoint=False, dtype=np.float32)
        ring_l = np.stack([np.cos(angles) * r, np.sin(angles) * r, np.zeros_like(angles)], axis=1)
        ring_cam = self.cam.world_to_cam(ring_l @ R.T + c[None, :])
        if np.any(ring_cam[:, 2] <= 0.14):
            return
        uv_ring, z_ring = self.cam.project(ring_cam)
        poly_ring = np.round(uv_ring).astype(np.int32)
        # Surface normal in camera space
        e1 = cam_c[1] - cam_c[0]
        e2 = cam_c[3] - cam_c[0]
        n_cam = np.cross(e1, e2)
        base_bgr = _shade_color_bgr(n_cam, rgb, metallic=metallic, emissive=emissive, rim_rgb=rim_rgb)
        z_true = float(np.mean(z_ring))
        depth = z_true + float(depth_bias)
        dst_quad = uv_q.astype(np.float32)

        def _draw_disc(canvas: np.ndarray, _dst: np.ndarray = dst_quad, _ring: np.ndarray = poly_ring, _bgr: tuple[int, int, int] = base_bgr, _tex: str = texture) -> None:
            Hh, Ww = canvas.shape[:2]
            x0 = max(0, int(np.min(_ring[:, 0])) - 2)
            y0 = max(0, int(np.min(_ring[:, 1])) - 2)
            x1 = min(Ww, int(np.max(_ring[:, 0])) + 3)
            y1 = min(Hh, int(np.max(_ring[:, 1])) + 3)
            rw, rh = x1 - x0, y1 - y0
            if rw < 16 or rh < 16:
                cv2.fillConvexPoly(canvas, _ring, _bgr, lineType=cv2.LINE_AA)
                return
            tex_sz = 128 if max(rw, rh) < 260 else 256
            tex = get_material_texture(_tex, tex_sz)
            th, tw = tex.shape[:2]
            src = np.array([[0, 0], [tw - 1, 0], [tw - 1, th - 1], [0, th - 1]], dtype=np.float32)
            dst_roi = _dst - np.array([[x0, y0]], dtype=np.float32)
            tinted = np.clip(tex * np.array(_bgr, dtype=np.float32)[None, None, :], 0, 255).astype(np.uint8)
            M = cv2.getPerspectiveTransform(src, dst_roi)
            warped = cv2.warpPerspective(tinted, M, (rw, rh), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)
            mask = np.zeros((rh, rw), dtype=np.uint8)
            cv2.fillConvexPoly(mask, _ring - np.array([[x0, y0]], dtype=np.int32), 255, lineType=cv2.LINE_AA)
            cv2.copyTo(warped, mask, canvas[y0:y1, x0:x1])

        self._items.append(_RenderItem(depth, "disc", (_draw_disc, poly_ring, z_true)))

    def add_floor_grid(
        self,
        y_level: float = -2.0,
        span: float = 8.0,
        step: float = 1.0,
        rgb: tuple[int, int, int] = (36, 72, 120),
        t: float = 0.0,
        particles: bool = True,
        underwater: bool = False,
    ) -> None:
        """Atmospheric 3D reflective epoxy studio lab floor + receding CAD grid + subtle bokeh."""
        pu, pv, pz, psc = self.cam.project_point((0.0, y_level, 0.0))
        if pz > 0.3:
            prx = int(max(60, min(740, 3.25 * psc)))
            pry = int(prx * 0.32)

            def _pool(c: np.ndarray, _u: int = int(pu), _v: int = int(pv), _rx: int = prx, _ry: int = pry) -> None:
                Hh, Ww = c.shape[:2]
                # Soft glossy studio epoxy floor sheen pool + subtle specular reflection halo under hero
                sig = max(8.0, _ry * 0.44)
                mg = int(3.4 * sig) + 8
                x0, x1 = max(0, _u - _rx - mg), min(Ww, _u + _rx + mg)
                y0, y1 = max(0, _v - _ry - mg), min(Hh, _v + _ry + mg)
                rw, rh = x1 - x0, y1 - y0
                if rw < 8 or rh < 8:
                    return
                ds = 8
                sw, sh = max(4, rw // ds), max(4, rh // ds)
                sx, sy = sw / float(rw), sh / float(rh)
                buf = np.zeros((sh, sw), dtype=np.float32)
                cx_s = int(round((_u - x0) * sx))
                cy_s = int(round((_v - y0) * sy))
                cv2.ellipse(buf, (cx_s, cy_s), (max(1, int(round(_rx * sx))), max(1, int(round(_ry * sy)))), 0, 0, 360, 0.85, -1, lineType=cv2.LINE_AA)
                # Tighter brighter central epoxy reflection core directly under subject
                cv2.ellipse(buf, (cx_s, cy_s), (max(1, int(round(_rx * 0.48 * sx))), max(1, int(round(_ry * 0.44 * sy)))), 0, 0, 360, 1.35, -1, lineType=cv2.LINE_AA)
                buf = cv2.GaussianBlur(buf, (0, 0), max(1.0, sig * sy))
                tint = np.array([46.0, 34.0, 18.0], dtype=np.float32)
                add_small = np.clip(buf[:, :, None] * tint[None, None, :], 0, 255).astype(np.uint8)
                add_full = cv2.resize(add_small, (rw, rh), interpolation=cv2.INTER_LINEAR)
                cv2.add(c[y0:y1, x0:x1], add_full, dst=c[y0:y1, x0:x1])

            self._items.append(_RenderItem(pz + 60.0, "custom", (_pool,)))

        n = int(span / step)
        z_segs = 4
        for i in range(-n, n + 1):
            coord = i * step
            lat_fade = max(0.08, (1.0 - abs(coord) / (span + 0.5)) ** 1.55)
            is_major = (i % 2 == 0)
            mult = 0.86 if is_major else 0.46
            lw = 2 if is_major else 1
            # Depth-running lines segmented so they melt smoothly into far studio horizon fog
            for k in range(z_segs):
                za = -span + (2.0 * span) * (k / float(z_segs))
                zb = -span + (2.0 * span) * ((k + 1) / float(z_segs))
                z_mid = 0.5 * (za + zb)
                z_fade = max(0.0, min(1.0, (z_mid + span) / (2.0 * span))) ** 1.35
                f = lat_fade * mult * (0.12 + 0.88 * z_fade)
                if f > 0.04:
                    col = (int(rgb[0] * f), int(rgb[1] * f), int(rgb[2] * f))
                    self.add_line_3d((coord, y_level, za), (coord, y_level, zb), col, width=lw, depth_bias=50.0)
            # Cross-running lines attenuated smoothly by Z depth (near bright -> far dissolves into backdrop)
            z_cross_fade = max(0.0, min(1.0, (coord + span) / (2.0 * span))) ** 1.45
            fc = mult * (0.08 + 0.82 * z_cross_fade) * 0.78
            if fc > 0.04:
                col_c = (int(rgb[0] * fc), int(rgb[1] * fc), int(rgb[2] * fc))
                self.add_line_3d((-span, y_level, coord), (span, y_level, coord), col_c, width=lw, depth_bias=50.0)

        if particles:
            pcol_bgr = (210, 195, 115) if underwater else (188, 170, 148)
            for i in range(10):
                px = math.sin(i * 4.17 + 0.5) * 2.35
                py_base = -1.6 + ((i * 0.47 + t * (0.38 if underwater else 0.12)) % 4.2)
                pz = -2.6 + ((i * 1.11) % 2.4)
                u, v, z, sc = self.cam.project_point((px, py_base, pz))
                if z > 1.2 and 80 < u < self.cam.width - 140:
                    pr = max(2, min(6, int(round((0.014 + (i % 2) * 0.006) * sc))))
                    iu, iv = int(round(u)), int(round(v))
                    self.add_custom_2d(
                        z + 20.0,
                        lambda c, _u=iu, _v=iv, _r=pr, _col=pcol_bgr: cv2.circle(c, (_u, _v), _r, _col, -1, lineType=cv2.LINE_AA),
                    )

    def add_torus(
        self,
        center: tuple[float, float, float],
        major_r: float,
        minor_r: float,
        rgb: tuple[int, int, int] = (46, 52, 62),
        rot: tuple[float, float, float] = (0.0, 0.0, 0.0),
        major_segments: int = 24,
        minor_segments: int = 10,
        metallic: float = 0.25,
        emissive: float = 0.0,
        rim_rgb: tuple[int, int, int] = (80, 220, 255),
        alpha: float = 1.0,
        texture: str | None = None,
        bloom: bool = False,
    ) -> None:
        """True 3D Phong-shaded torus ring (tires, brake drum rims, gaskets, flanges, intakes)."""
        R = rot_matrix(*rot)
        c = np.array(center, dtype=np.float32)
        u_angles = np.linspace(0.0, 2.0 * math.pi, major_segments, endpoint=False)
        v_angles = np.linspace(0.0, 2.0 * math.pi, minor_segments, endpoint=False)
        grid = np.zeros((major_segments, minor_segments, 3), dtype=np.float32)
        spine = np.zeros((major_segments, 3), dtype=np.float32)
        for i, ua in enumerate(u_angles):
            cu, su = math.cos(ua), math.sin(ua)
            spine[i] = R @ np.array([major_r * cu, major_r * su, 0.0], dtype=np.float32) + c
            for j, va in enumerate(v_angles):
                cv_, sv_ = math.cos(va), math.sin(va)
                rad = major_r + minor_r * cv_
                local = np.array([rad * cu, rad * su, minor_r * sv_], dtype=np.float32)
                grid[i, j] = R @ local + c
        cam_grid = self.cam.world_to_cam(grid.reshape(-1, 3)).reshape(major_segments, minor_segments, 3)
        cam_spine = self.cam.world_to_cam(spine)
        cull_back = alpha >= 0.99
        for i in range(major_segments):
            ni = (i + 1) % major_segments
            sp_mid = (cam_spine[i] + cam_spine[ni]) * 0.5
            for j in range(minor_segments):
                nj = (j + 1) % minor_segments
                if cull_back:
                    fc = (cam_grid[i, j] + cam_grid[ni, j] + cam_grid[ni, nj] + cam_grid[i, nj]) * 0.25
                    # Outward radial normal from torus spine toward quad center; front-facing has dot(n_out, fc) < 0
                    if float(np.dot(fc - sp_mid, fc)) >= 0.04 * float(minor_r * np.linalg.norm(fc)):
                        continue
                quad = np.stack([grid[i, j], grid[ni, j], grid[ni, nj], grid[i, nj]], axis=0)
                self.add_quad(
                    quad,
                    rgb=rgb,
                    metallic=metallic,
                    emissive=emissive,
                    double_sided=True,
                    rim_rgb=rim_rgb,
                    alpha=alpha,
                    texture=texture,
                    bloom=bloom,
                )

    def add_tube_3d(
        self,
        points: list[tuple[float, float, float]],
        radius: float,
        rgb: tuple[int, int, int] = (210, 48, 56),
        segments: int = 12,
        metallic: float = 0.35,
        emissive: float = 0.0,
        rim_rgb: tuple[int, int, int] = (80, 220, 255),
        bloom: bool = False,
    ) -> None:
        """Smooth articulated 3D hose/pipe/cable along a polyline with spherical elbow joints."""
        if len(points) < 2:
            return
        for idx in range(len(points) - 1):
            self.add_cylinder(
                points[idx],
                points[idx + 1],
                radius,
                radius,
                rgb=rgb,
                segments=segments,
                metallic=metallic,
                emissive=emissive,
                caps=(idx == 0 or idx == len(points) - 2),
                rim_rgb=rim_rgb,
                bloom=bloom,
            )
            if idx < len(points) - 2:
                self.add_sphere(points[idx + 1], radius * 1.02, rgb, metallic=metallic, emissive=emissive, rim_rgb=rim_rgb, bloom=bloom)

    def add_bolt_ring(
        self,
        center: tuple[float, float, float],
        ring_radius: float,
        count: int,
        bolt_r: float = 0.055,
        bolt_len: float = 0.12,
        rot: tuple[float, float, float] = (0.0, 0.0, 0.0),
        phase: float = 0.0,
        rgb: tuple[int, int, int] = (205, 220, 236),
        metallic: float = 0.86,
    ) -> None:
        """Ring of machined hex lug-nuts / flange bolts in local XY plane extruded along +Z."""
        R = rot_matrix(*rot)
        c = np.array(center, dtype=np.float32)
        for i in range(count):
            ang = phase + i * (2.0 * math.pi / max(1, count))
            p0 = c + R @ np.array([math.cos(ang) * ring_radius, math.sin(ang) * ring_radius, 0.0], dtype=np.float32)
            p1 = c + R @ np.array([math.cos(ang) * ring_radius, math.sin(ang) * ring_radius, bolt_len], dtype=np.float32)
            self.add_cylinder(tuple(p0.tolist()), tuple(p1.tolist()), bolt_r, bolt_r * 0.92, rgb, segments=6, metallic=metallic, caps=True)

    def add_volumetric_mist(
        self,
        center: tuple[float, float, float],
        radius: float,
        rgb: tuple[int, int, int] = (175, 232, 255),
        opacity: float = 0.42,
        bloom: bool = False,
    ) -> None:
        """Soft radial volumetric air-blast / steam puff in 3D space (zero hard circle edges)."""
        u, v, z, sc = self.cam.project_point(center)
        if z <= 0.15:
            return
        pr = max(6, min(260, int(round(radius * sc))))
        iu, iv = int(round(u)), int(round(v))
        bgr = (float(rgb[2]), float(rgb[1]), float(rgb[0]))
        op = float(np.clip(opacity, 0.0, 0.85))

        def _mist(c: np.ndarray, _u: int = iu, _v: int = iv, _r: int = pr, _bgr: tuple[float, float, float] = bgr, _op: float = op) -> None:
            Hh, Ww = c.shape[:2]
            x0, x1 = max(0, _u - _r), min(Ww, _u + _r + 1)
            y0, y1 = max(0, _v - _r), min(Hh, _v + _r + 1)
            if x1 <= x0 + 2 or y1 <= y0 + 2:
                return
            yy, xx = np.mgrid[y0:y1, x0:x1].astype(np.float32)
            d2 = ((xx - _u) ** 2 + (yy - _v) ** 2) / max(1.0, float(_r * _r))
            # Smooth Gaussian-like radial puff falloff (hits 0 smoothly at r)
            a = np.clip(1.0 - d2, 0.0, 1.0) ** 2.2 * _op
            roi = c[y0:y1, x0:x1].astype(np.float32)
            col_arr = np.array(_bgr, dtype=np.float32)[None, None, :]
            out = roi * (1.0 - a[:, :, None]) + col_arr * a[:, :, None]
            c[y0:y1, x0:x1] = np.clip(out, 0, 255).astype(np.uint8)

        bloom_fn = None
        if bloom:
            def _mist_bloom(b: np.ndarray, _u: int = iu // 4, _v: int = iv // 4, _r: int = max(2, pr // 4), _bgr: tuple[int, int, int] = (int(bgr[0] * op * 0.65), int(bgr[1] * op * 0.65), int(bgr[2] * op * 0.65))) -> None:
                cv2.circle(b, (_u, _v), _r, _bgr, -1, lineType=cv2.LINE_AA)
            bloom_fn = _mist_bloom

        self.add_custom_2d(z, _mist, bloom_fn=bloom_fn)

    def add_spark_burst(
        self,
        origin: tuple[float, float, float],
        direction: tuple[float, float, float],
        t_local: float,
        count: int = 16,
        spread: float = 0.85,
        speed: float = 2.6,
        rgb_core: tuple[int, int, int] = (255, 245, 210),
        rgb_tail: tuple[int, int, int] = (255, 138, 32),
        seed: int = 17,
        bounce_y: float | None = None,
    ) -> None:
        """3D ballistic glowing metallic friction sparks with optical bloom trails and optional surface bounce."""
        if t_local <= 0.0:
            return
        o = np.array(origin, dtype=np.float32)
        d = _normalize(np.array(direction, dtype=np.float32))
        ref = np.array([0.0, 1.0, 0.0], dtype=np.float32) if abs(d[1]) < 0.9 else np.array([1.0, 0.0, 0.0], dtype=np.float32)
        u_ax = _normalize(np.cross(ref, d))
        v_ax = _normalize(np.cross(d, u_ax))
        rng = np.random.default_rng(seed)
        grav = np.array([0.0, -3.6, 0.0], dtype=np.float32)

        def _pos_at(vel: np.ndarray, age_s: float) -> np.ndarray:
            p = o + vel * age_s + 0.5 * grav * (age_s * age_s)
            if bounce_y is not None and p[1] < bounce_y:
                # Reflect vertical penetration above bounce plane with 0.52 restitution
                p = p.copy()
                p[1] = float(bounce_y) + abs(float(bounce_y) - float(p[1])) * 0.52
            return p

        for i in range(count):
            age = (t_local + float(rng.uniform(0.0, 0.22))) % 0.52
            if age > 0.44:
                continue
            ang = float(rng.uniform(0.0, 2.0 * math.pi))
            rad = float(rng.uniform(0.12, spread))
            spd = speed * float(rng.uniform(0.55, 1.35))
            vel = (d + u_ax * (math.cos(ang) * rad) + v_ax * (math.sin(ang) * rad)) * spd
            p_head = _pos_at(vel, age)
            dt_tail = min(age, 0.048)
            p_tail = _pos_at(vel, age - dt_tail)
            fade = max(0.15, 1.0 - age / 0.44)
            col_tail = (int(rgb_tail[0] * fade), int(rgb_tail[1] * fade), int(rgb_tail[2] * fade))
            col_core = (int(rgb_core[0] * fade), int(rgb_core[1] * fade), int(rgb_core[2] * fade))
            self.add_line_3d(tuple(p_tail.tolist()), tuple(p_head.tolist()), col_tail, width=4, bloom=True)
            self.add_line_3d(tuple(((p_tail + p_head) * 0.5).tolist()), tuple(p_head.tolist()), col_core, width=2, bloom=True)

    def add_shockwave_ring_3d(
        self,
        center: tuple[float, float, float],
        radius: float,
        rot: tuple[float, float, float] = (0.0, 0.0, 0.0),
        rgb: tuple[int, int, int] = (0, 224, 255),
        width: int = 5,
        opacity: float = 0.80,
        segments: int = 28,
        bloom: bool = True,
    ) -> None:
        """Expanding 3D perspective impact shockwave / energy ring with tapered optical bloom."""
        if radius <= 1e-4 or opacity <= 1e-3:
            return
        R = rot_matrix(*rot)
        c = np.array(center, dtype=np.float32)
        op = float(np.clip(opacity, 0.0, 1.0))
        col = (int(rgb[0] * op), int(rgb[1] * op), int(rgb[2] * op))
        pts: list[tuple[float, float, float]] = []
        for i in range(segments):
            a = i * (2.0 * math.pi / segments)
            local = np.array([math.cos(a) * radius, math.sin(a) * radius, 0.0], dtype=np.float32)
            pts.append(tuple((c + R @ local).tolist()))
        w = max(1, int(round(width * max(0.45, op))))
        for i in range(segments):
            self.add_line_3d(pts[i], pts[(i + 1) % segments], col, width=w, bloom=bloom, additive=True)

    def add_motion_arc_3d(
        self,
        center: tuple[float, float, float],
        radius: float,
        angle_start: float,
        angle_end: float,
        rot: tuple[float, float, float] = (0.0, 0.0, 0.0),
        rgb: tuple[int, int, int] = (140, 232, 255),
        width: int = 5,
        opacity: float = 0.65,
        segments: int = 12,
        bloom: bool = True,
        depth_bias: float = 0.0,
    ) -> None:
        """Tapered 3D rotational speed-trail / smear arc for fast-spinning blades, gears & levers."""
        if radius <= 1e-4 or opacity <= 1e-3 or abs(angle_end - angle_start) < 1e-4:
            return
        R = rot_matrix(*rot)
        c = np.array(center, dtype=np.float32)
        op = float(np.clip(opacity, 0.0, 1.0))
        n = max(4, segments)
        prev_pt: tuple[float, float, float] | None = None
        for i in range(n + 1):
            frac = i / float(n)
            a = angle_start + (angle_end - angle_start) * frac
            pt = tuple((c + R @ np.array([math.cos(a) * radius, math.sin(a) * radius, 0.0], dtype=np.float32)).tolist())
            if prev_pt is not None:
                # Taper brightness and thickness from tail (frac~0) to leading edge (frac~1)
                f = (frac ** 1.4) * op
                col = (int(rgb[0] * f), int(rgb[1] * f), int(rgb[2] * f))
                seg_w = max(1, int(round(width * (0.35 + 0.65 * frac))))
                self.add_line_3d(prev_pt, pt, col, width=seg_w, bloom=(bloom and frac > 0.35), depth_bias=depth_bias, additive=True)
            prev_pt = pt

    def add_energy_pulse_3d(
        self,
        points: list[tuple[float, float, float]],
        t_phase: float,
        rgb: tuple[int, int, int] = (0, 235, 255),
        width: int = 6,
        count: int = 3,
        tail_frac: float = 0.16,
        bloom: bool = True,
    ) -> None:
        """Animated glowing electrical/force signal pulses racing smoothly along a 3D polyline."""
        if len(points) < 2 or count < 1:
            return
        arr = [np.array(p, dtype=np.float32) for p in points]
        seg_lens = [float(np.linalg.norm(arr[i + 1] - arr[i])) for i in range(len(arr) - 1)]
        total_len = sum(seg_lens)
        if total_len <= 1e-6:
            return

        def _sample(s_frac: float) -> tuple[float, float, float]:
            dist = max(0.0, min(1.0, s_frac)) * total_len
            acc = 0.0
            for idx, sl in enumerate(seg_lens):
                if acc + sl >= dist or idx == len(seg_lens) - 1:
                    u = (dist - acc) / max(1e-6, sl)
                    return tuple((arr[idx] + (arr[idx + 1] - arr[idx]) * u).tolist())
                acc += sl
            return points[-1]

        for k in range(count):
            head_f = (t_phase + k / float(count)) % 1.0
            tail_f = max(0.0, head_f - tail_frac)
            if head_f - tail_f < 0.015:
                continue
            p_tail = _sample(tail_f)
            p_mid = _sample((tail_f + head_f) * 0.5)
            p_head = _sample(head_f)
            self.add_line_3d(p_tail, p_head, rgb, width=width, bloom=bloom, additive=True)
            self.add_line_3d(p_mid, p_head, (235, 252, 255), width=max(2, width // 2), bloom=bloom, additive=True)

    def add_custom_2d(self, depth_z: float, fn: Callable[[np.ndarray], None], bloom_fn: Callable[[np.ndarray], None] | None = None) -> None:
        self._items.append(_RenderItem(depth_z, "custom", (fn,)))
        if bloom_fn is not None:
            self._bloom_items.append(("custom", (bloom_fn,)))

    def render_to_bgr(
        self,
        bg_bgr: np.ndarray,
        *,
        focus_depth: float | None = None,
        dof_strength: float = 0.0,
        dof_range: float = 1.6,
        dof_bokeh_boost: float = 0.30,
        vignette: float = 0.0,
        depth_haze: float = 0.0,
    ) -> np.ndarray:
        """Depth-sort 3D primitives, rasterize PBR textures/spheres/shadows, optical bloom, and optional Rack Focus DoF."""
        canvas = bg_bgr.copy()
        H, W = canvas.shape[:2]
        self._items.sort(key=lambda item: item.depth, reverse=True)
        fg_mask = np.zeros((H, W), dtype=np.uint8)  # opaque foreground coverage (drives soft drop shadow / AO halo)

        use_dof = focus_depth is not None and dof_strength > 1e-3
        use_zbuf = use_dof or depth_haze > 1e-3
        z_buf_q: np.ndarray | None = None
        if use_zbuf:
            qh, qw = max(1, H // 4), max(1, W // 4)
            bg_z = max(16.0, (float(focus_depth) if focus_depth is not None else 6.0) + float(dof_range) * 2.8)
            z_buf_q = np.full((qh, qw), bg_z, dtype=np.float32)

        for item in self._items:
            if item.kind == "shadow":
                cx, cy, pw, ph, opacity = item.payload
                pad = max(12, pw // 2)
                x0, y0 = max(0, cx - pw - pad), max(0, cy - ph - pad)
                x1, y1 = min(W, cx + pw + pad), min(H, cy + ph + pad)
                if x1 > x0 + 4 and y1 > y0 + 4:
                    sh = np.zeros((y1 - y0, x1 - x0), dtype=np.float32)
                    cv2.ellipse(sh, (cx - x0, cy - y0), (pw, ph), 0, 0, 360, opacity, -1, lineType=cv2.LINE_AA)
                    k = max(5, (pw // 3) | 1)
                    sh = cv2.GaussianBlur(sh, (k, k), 0)
                    roi = canvas[y0:y1, x0:x1].astype(np.float32)
                    canvas[y0:y1, x0:x1] = (roi * (1.0 - sh[:, :, None])).astype(np.uint8)

            elif item.kind == "poly":
                poly, bgr, edge_col, edge_w, alpha, texture = item.payload
                if alpha >= 0.99 and item.depth < 45.0:
                    cv2.fillConvexPoly(fg_mask, poly, 255)
                if z_buf_q is not None and alpha >= 0.35 and item.depth < 45.0:
                    cv2.fillConvexPoly(z_buf_q, np.round(poly * 0.25).astype(np.int32), float(item.depth))
                if texture is not None:
                    _draw_textured_quad(canvas, poly, bgr, texture, alpha=alpha)
                elif alpha >= 0.99:
                    cv2.fillConvexPoly(canvas, poly, bgr, lineType=cv2.LINE_AA)
                else:
                    x0 = max(0, int(np.min(poly[:, 0])) - 2)
                    y0 = max(0, int(np.min(poly[:, 1])) - 2)
                    x1 = min(W, int(np.max(poly[:, 0])) + 3)
                    y1 = min(H, int(np.max(poly[:, 1])) + 3)
                    if x1 > x0 and y1 > y0:
                        roi = canvas[y0:y1, x0:x1].copy()
                        shifted = poly - np.array([[x0, y0]], dtype=np.int32)
                        cv2.fillConvexPoly(roi, shifted, bgr, lineType=cv2.LINE_AA)
                        cv2.addWeighted(roi, alpha, canvas[y0:y1, x0:x1], 1.0 - alpha, 0.0, dst=canvas[y0:y1, x0:x1])
                if edge_col is not None and edge_w > 0:
                    cv2.polylines(canvas, [poly], True, edge_col, edge_w, lineType=cv2.LINE_AA)

            elif item.kind == "line":
                p0, p1, bgr, w = item.payload
                cv2.line(canvas, p0, p1, bgr, w, lineType=cv2.LINE_AA)
                if z_buf_q is not None and item.depth < 45.0 and w >= 2:
                    cv2.line(z_buf_q, (p0[0] // 4, p0[1] // 4), (p1[0] // 4, p1[1] // 4), float(item.depth), max(1, (w + 2) // 4))

            elif item.kind == "add_line":
                p0, p1, bgr, w = item.payload
                pad = max(3, w + 2)
                x0 = max(0, min(p0[0], p1[0]) - pad)
                y0 = max(0, min(p0[1], p1[1]) - pad)
                x1 = min(W, max(p0[0], p1[0]) + pad + 1)
                y1 = min(H, max(p0[1], p1[1]) + pad + 1)
                if x1 > x0 and y1 > y0:
                    tmp = np.zeros((y1 - y0, x1 - x0, 3), dtype=np.uint8)
                    cv2.line(tmp, (p0[0] - x0, p0[1] - y0), (p1[0] - x0, p1[1] - y0), bgr, w, lineType=cv2.LINE_AA)
                    cv2.add(canvas[y0:y1, x0:x1], tmp, dst=canvas[y0:y1, x0:x1])

            elif item.kind == "sphere":
                u, v, pr_x, pr_y, rgb, metallic, rim_rgb, emissive = item.payload
                tw = int(round(pr_x * 2.0))
                th = int(round(pr_y * 2.0))
                if tw >= 4 and th >= 4:
                    r_bin = min(240, max(16, int(round(max(pr_x, pr_y) / 16.0)) * 16))
                    spr, alp = _shaded_sphere_sprite(rgb, r_bin, round(metallic, 2), rim_rgb, round(emissive, 2))
                    _blend_sprite(canvas, spr, alp, u, v, tw, th)
                    cv2.ellipse(fg_mask, (int(round(u)), int(round(v))), (max(1, tw // 2), max(1, th // 2)), 0, 0, 360, 255, -1)
                    if z_buf_q is not None and item.depth < 45.0:
                        cv2.ellipse(
                            z_buf_q,
                            (int(round(u * 0.25)), int(round(v * 0.25))),
                            (max(1, int(round(pr_x * 0.25))), max(1, int(round(pr_y * 0.25)))),
                            0,
                            0,
                            360,
                            float(item.depth),
                            -1,
                        )

            elif item.kind == "capsule":
                u0, v0, pr0, z0, u1, v1, pr1, z1, rgb, metallic, rim_rgb, emissive = item.payload
                _render_capsule_pixel(
                    canvas,
                    fg_mask,
                    z_buf_q,
                    u0,
                    v0,
                    pr0,
                    z0,
                    u1,
                    v1,
                    pr1,
                    z1,
                    rgb,
                    metallic=metallic,
                    rim_rgb=rim_rgb,
                    emissive=emissive,
                )

            elif item.kind == "torso":
                pel_w, m_l2w, sh_rgb, wa_rgb, tr_rgb, rm_rgb, mt_sh, sh_emb = item.payload
                _render_sculpted_torso_3d(
                    canvas,
                    fg_mask,
                    z_buf_q,
                    self.cam,
                    pel_w,
                    m_l2w,
                    sh_rgb,
                    wa_rgb,
                    tr_rgb,
                    rm_rgb,
                    metallic_shell=mt_sh,
                    show_emblem=sh_emb,
                )

            elif item.kind == "disc":
                draw_fn, poly_ring, z_true = item.payload
                draw_fn(canvas)
                if z_true < 45.0:
                    cv2.fillConvexPoly(fg_mask, poly_ring, 255)
                    if z_buf_q is not None:
                        cv2.fillConvexPoly(z_buf_q, np.round(poly_ring * 0.25).astype(np.int32), float(z_true))

            elif item.kind == "custom":
                item.payload[0](canvas)

        # --- Optional subtle atmospheric depth haze (separates far mechanical layers cleanly) ---
        if z_buf_q is not None and depth_haze > 1e-3:
            z_ref = float(focus_depth) if focus_depth is not None else 6.0
            haze_q = np.clip((z_buf_q - (z_ref + 1.2)) / 8.0, 0.0, 1.0) * float(np.clip(depth_haze, 0.0, 0.45))
            # Only tint actual 3D geometry (leave empty backdrop untouched)
            haze_q = np.where(z_buf_q < 15.5, haze_q, 0.0).astype(np.float32)
            if float(np.max(haze_q)) > 0.01:
                haze_full = cv2.resize(haze_q, (W, H), interpolation=cv2.INTER_LINEAR)[:, :, None]
                haze_col = np.array([62.0, 36.0, 18.0], dtype=np.float32)[None, None, :]  # cool cinema slate-blue BGR
                canvas = np.clip(canvas.astype(np.float32) * (1.0 - haze_full) + haze_col * haze_full, 0, 255).astype(np.uint8)

        # --- Studio Post-Processing: Controlled Quarter-Res Optical Bloom (crisp, zero whiteout!) ---
        if self._bloom_items:
            bw, bh = max(1, W // 4), max(1, H // 4)
            bloom_buf = np.zeros((bh, bw, 3), dtype=np.uint8)
            for bkind, bpay in self._bloom_items:
                if bkind == "poly":
                    poly, bgr, strength = bpay
                    sp = np.round(poly * 0.25).astype(np.int32)
                    col = (int(bgr[0] * strength), int(bgr[1] * strength), int(bgr[2] * strength))
                    cv2.fillConvexPoly(bloom_buf, sp, col, lineType=cv2.LINE_AA)
                elif bkind == "circle":
                    cx, cy, r, bgr, strength = bpay
                    col = (int(bgr[0] * strength), int(bgr[1] * strength), int(bgr[2] * strength))
                    cv2.circle(bloom_buf, (cx // 4, cy // 4), max(2, r // 4), col, -1, lineType=cv2.LINE_AA)
                elif bkind == "line":
                    p0, p1, bgr, w = bpay
                    cv2.line(bloom_buf, (p0[0] // 4, p0[1] // 4), (p1[0] // 4, p1[1] // 4), bgr, max(1, w // 3), lineType=cv2.LINE_AA)
                elif bkind == "custom":
                    bpay[0](bloom_buf)

            glow_tight = cv2.GaussianBlur(bloom_buf, (13, 13), 0)
            glow_wide = cv2.GaussianBlur(bloom_buf, (31, 31), 0)
            glow_mix = cv2.addWeighted(glow_tight, 0.36, glow_wide, 0.32, 0.0)
            glow_full = cv2.resize(glow_mix, (W, H), interpolation=cv2.INTER_LINEAR)
            canvas = cv2.add(canvas, glow_full)

        return _polish_frame(
            canvas,
            fg_mask,
            z_buf_q=z_buf_q if use_dof else None,
            focus_depth=focus_depth,
            dof_strength=dof_strength if use_dof else 0.0,
            dof_range=dof_range,
            dof_bokeh_boost=dof_bokeh_boost,
            vignette=vignette,
        )
