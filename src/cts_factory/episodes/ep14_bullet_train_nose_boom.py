"""Episode 14 (v2): Why Bullet Trains COPY a Bird's Beak — Smooth 10-Segment Shinkansen Nose, Clear Kingfisher Dive (No Water Glare), Exploded 50-Ft Nose Assembly & Honest Proportional Bars."""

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
    draw_telemetry_speed_bar,
    load_font,
)
from cts_factory.engine.projection import clamp, ease_out_cubic
from cts_factory.engine.renderer3d import Camera3D, Scene3D
from cts_factory.episodes.base import EpisodeScene, register_scene

TRAIN_WHITE = (234, 240, 248)
SHINKANSEN_BLUE = (24, 118, 232)
STEEL_DARK = (44, 56, 76)
STEEL_LIGHT = (194, 210, 230)
CONCRETE = (112, 122, 138)
GLASS_COCKPIT = (20, 32, 50)
KINGFISHER_BLUE = (18, 148, 224)
KINGFISHER_ORANGE = (242, 134, 42)
WATER_DEEP = (14, 72, 134)
WATER_MID = (20, 112, 184)
CYAN = (0, 212, 255)
EMERALD = (46, 229, 139)
DANGER = (255, 46, 76)
AMBER = (255, 176, 32)


@register_scene("ep14_bullet_train_nose_boom")
class BulletTrainNoseBoomScene(EpisodeScene):
    """Articulated 12-beat True 3D Shinkansen Tunnel Sonic Boom, Clear Kingfisher Beak Geometry & Exploded 50-Ft Nose."""

    slug = "ep14_bullet_train_nose_boom"
    episode_id = "ep14"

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
        self.bg_studio_bgr = cv2.cvtColor(
            np.array(build_stage_background(w, h, self.palette, spot_color=self.palette.cyan)),
            cv2.COLOR_RGB2BGR,
        )
        self.bg_alert_bgr = cv2.cvtColor(
            np.array(build_stage_background(w, h, self.palette, spot_color=self.palette.danger)),
            cv2.COLOR_RGB2BGR,
        )
        self.bg_safe_bgr = cv2.cvtColor(
            np.array(build_stage_background(w, h, self.palette, spot_color=self.palette.emerald)),
            cv2.COLOR_RGB2BGR,
        )
        self.font_black = str(brand.visual_style.resolve_font_path("primary"))
        self.font_bold = str(brand.visual_style.resolve_font_path("secondary"))
        self.beat_map = {b.id: (b.camera_preset, b.scene_key) for b in script.beats}
        self.beat_index = {b.id: idx for idx, b in enumerate(script.beats)}

    def _add_tracks_and_tunnel(
        self,
        sc: Scene3D,
        tunnel_x0: float = -0.6,
        tunnel_x1: float = 2.6,
        cutaway: bool = True,
    ) -> None:
        """Steel dual rails, sleepers & clean cutaway concrete tunnel arch."""
        sc.add_box((0.0, -1.32, 0.0), (7.6, 0.22, 1.80), STEEL_DARK, metallic=0.28, texture=None)
        for rz in (-0.42, 0.42):
            sc.add_box((0.0, -1.16, rz), (7.6, 0.08, 0.08), STEEL_LIGHT, metallic=0.88, texture=None)
        for sx in np.linspace(-3.2, 3.2, 9):
            sc.add_box((float(sx), -1.21, 0.0), (0.16, 0.06, 1.32), (68, 78, 94), metallic=0.2, texture=None)

        n_ribs = 5
        for rx in np.linspace(tunnel_x0, tunnel_x1, n_ribs):
            sc.add_box((float(rx), -0.08, -1.00), (0.24, 2.26, 0.20), CONCRETE, metallic=0.10, texture=None)
            sc.add_box((float(rx), 1.04, 0.0), (0.24, 0.22, 2.18), CONCRETE, metallic=0.12, texture=None)
        t_len = tunnel_x1 - tunnel_x0
        t_mid = 0.5 * (tunnel_x0 + tunnel_x1)
        sc.add_box((t_mid, 1.04, 0.0), (t_len, 0.16, 2.08), CONCRETE, metallic=0.10, alpha=0.58 if cutaway else 0.96, texture=None)
        sc.add_box((t_mid, -0.05, -0.96), (t_len, 2.10, 0.14), CONCRETE, metallic=0.10, alpha=0.72, texture=None)
        if cutaway:
            sc.add_box((t_mid, -0.05, 0.96), (t_len, 2.00, 0.06), CYAN, metallic=0.15, alpha=0.10, texture=None)

    def _add_shinkansen_3d(
        self,
        sc: Scene3D,
        nose_x: float = 0.2,
        beak_morph: float = 0.0,
        explode_u: float = 0.0,
        t: float = 0.0,
    ) -> dict[str, tuple[float, float, float]]:
        """Polished 3D Shinkansen bullet train with smooth 10-segment nose taper and optional exploded assembly mode."""
        m = clamp(beak_morph)
        ex = clamp(explode_u)
        body_len = 2.40
        body_x = nose_x - body_len * 0.5 - 0.50 * m - 0.28 * ex

        # Fuselage cylinder + undercarriage chassis (chassis drops down slightly in exploded mode)
        sc.add_cylinder((body_x - body_len * 0.5, -0.25, 0.0), (body_x + body_len * 0.5, -0.25, 0.0), 0.65, 0.65, TRAIN_WHITE, segments=22, metallic=0.56)
        sc.add_box((body_x, -0.76 - 0.35 * ex, 0.0), (body_len, 0.34, 1.14), STEEL_DARK, metallic=0.68, texture=None)
        sc.add_box((body_x, -0.34, 0.63), (body_len * 0.98, 0.14, 0.07), SHINKANSEN_BLUE, metallic=0.45, texture=None)
        for wx in np.linspace(body_x - 0.92, body_x + 0.78, 5):
            sc.add_box((float(wx), -0.06, 0.63), (0.24, 0.18, 0.07), GLASS_COCKPIT, metallic=0.85, texture=None)

        # Bogie wheels (separate down slightly in exploded mode)
        wheel_y = -0.98 - 0.65 * ex
        for bx in (body_x - 0.78, body_x + 0.60):
            for wz in (-0.42, 0.42):
                sc.add_cylinder((bx, wheel_y, wz - 0.05), (bx, wheel_y, wz + 0.05), 0.18, 0.18, STEEL_LIGHT, segments=16, metallic=0.88)

        # Smooth 10-segment Shinkansen nose cone with continuous blue side livery stripe
        x_base = body_x + body_len * 0.5 + 0.50 * ex
        nose_len = 0.68 + 1.58 * m
        segs = 10
        for i in range(segs):
            u0 = i / segs
            u1 = (i + 1) / segs
            x0 = x_base + u0 * nose_len
            x1 = x_base + u1 * nose_len
            r0_blunt = 0.65 * math.sqrt(max(0.05, 1.0 - (u0 * 0.96) ** 2))
            r1_blunt = 0.65 * math.sqrt(max(0.04, 1.0 - (u1 * 0.96) ** 2))
            r0_beak = 0.65 * ((1.0 - u0) ** 1.38)
            r1_beak = 0.65 * ((1.0 - u1) ** 1.38)
            r0 = r0_blunt * (1.0 - m) + r0_beak * m
            r1 = r1_blunt * (1.0 - m) + r1_beak * m
            y0 = -0.25 - 0.24 * m * (u0 ** 1.2)
            y1 = -0.25 - 0.24 * m * (u1 ** 1.2)
            col = SHINKANSEN_BLUE if (m > 0.45 and i >= segs - 2) else TRAIN_WHITE
            sc.add_cylinder((x0, y0, 0.0), (x1, y1, 0.0), max(0.055, r0), max(0.038, r1), col, segments=18, metallic=0.62)
            # Continuous Shinkansen blue racing stripe along the tapered nose flanks
            if m > 0.35 and i < segs - 2:
                sc.add_cylinder((x0, y0 - 0.08, r0 * 0.88), (x1, y1 - 0.08, r1 * 0.88), 0.065, 0.055, SHINKANSEN_BLUE, segments=8, metallic=0.55)

        # Sleek elongated teardrop glass cockpit canopy (never a floating black ball!)
        canopy_x = x_base + 0.22 + 0.34 * m
        canopy_y = 0.15 - 0.08 * m + 0.56 * ex
        sc.add_capsule((canopy_x - 0.26, canopy_y + 0.06, 0.0), (canopy_x + 0.36, canopy_y - 0.08, 0.0), 0.21, 0.13, GLASS_COCKPIT, segments=14, metallic=0.88, rim_rgb=CYAN)
        sc.add_capsule((canopy_x - 0.28, canopy_y - 0.04, 0.0), (canopy_x + 0.38, canopy_y - 0.14, 0.0), 0.12, 0.08, SHINKANSEN_BLUE, segments=12, metallic=0.70)
        if ex > 0.15:
            # Vertical dashed guide tying canopy cleanly down to its nose recess
            for k in range(4):
                ya = canopy_y - 0.16 - k * 0.11 * ex
                sc.add_cylinder((canopy_x, ya, 0.0), (canopy_x, ya - 0.05, 0.0), 0.025, 0.025, CYAN, segments=8, emissive=0.5)
        tip_pt = (x_base + nose_len - 0.06, -0.34 - 0.16 * m, 0.0)
        sc.add_sphere(tip_pt, 0.085, CYAN if m > 0.5 else AMBER, emissive=0.75)

        if ex > 0.12:
            # Dashed cyan assembly axis connecting fuselage -> nose cone
            for k in range(6):
                xa = body_x + body_len * 0.5 + 0.05 + k * 0.08 * ex
                sc.add_cylinder((xa, -0.25, 0.0), (xa + 0.04, -0.25, 0.0), 0.03, 0.03, CYAN, segments=8, emissive=0.5)

        return {
            "nose": (x_base + nose_len * 0.55, -0.25, 0.25),
            "tip": tip_pt,
            "canopy": (canopy_x + 0.05, canopy_y + 0.20, 0.10),
            "chassis": (body_x, -0.76 - 0.35 * ex, 0.45),
            "bogies": (body_x + 0.60, wheel_y, 0.42),
        }

    def _add_kingfisher_3d(
        self,
        sc: Scene3D,
        pos: tuple[float, float, float],
        dive_pitch: float = -0.68,
        beak_scale: float = 1.0,
    ) -> dict[str, tuple[float, float, float]]:
        """Sculpted organic 3D Kingfisher diving bird with swept aerodynamic wings, cobalt plumage, orange belly & dual-mandible wedge beak."""
        cx, cy, cz = pos
        cp, sp = math.cos(dive_pitch), math.sin(dive_pitch)

        def _xf(dx: float, dy: float, dz: float = 0.0) -> tuple[float, float, float]:
            return (cx + dx * cp - dy * sp, cy + dx * sp + dy * cp, cz + dz)

        # Streamlined teardrop torso + tapered feathered tail fan
        sc.add_capsule(_xf(-0.88, 0.02), _xf(0.36, 0.04), 0.13, 0.38, KINGFISHER_BLUE, segments=18, metallic=0.35, rim_rgb=CYAN)
        sc.add_capsule(_xf(-1.26, 0.05), _xf(-0.78, 0.02), 0.05, 0.15, (20, 92, 178), segments=12, metallic=0.32)
        sc.add_capsule(_xf(-1.18, -0.02, 0.12), _xf(-0.76, 0.0, 0.06), 0.04, 0.11, (20, 92, 178), segments=10, metallic=0.32)
        # Warm orange sculpted breast belly
        sc.add_capsule(_xf(-0.22, -0.14), _xf(0.34, -0.12), 0.20, 0.30, KINGFISHER_ORANGE, segments=16, metallic=0.22)
        # Sleek head + white neck patch + bright eye highlight
        sc.add_sphere(_xf(0.62, 0.12), 0.29, KINGFISHER_BLUE, metallic=0.36, rim_rgb=CYAN)
        sc.add_sphere(_xf(0.50, -0.04, 0.18), 0.15, TRAIN_WHITE, metallic=0.10)
        sc.add_sphere(_xf(0.74, 0.19, 0.24), 0.072, (10, 14, 22), metallic=0.92)
        sc.add_sphere(_xf(0.76, 0.21, 0.28), 0.025, TRAIN_WHITE, emissive=0.8)
        # Swept aerodynamic dive wings tucked back in a V-profile (upper covert + primary tips)
        for wz in (-1.0, 1.0):
            sc.add_capsule(_xf(0.24, 0.18, wz * 0.22), _xf(-0.56, 0.42, wz * 0.56), 0.16, 0.10, KINGFISHER_BLUE, segments=12, metallic=0.40)
            sc.add_capsule(_xf(-0.48, 0.40, wz * 0.54), _xf(-1.12, 0.56, wz * 0.72), 0.10, 0.04, (24, 88, 168), segments=10, metallic=0.42)
        # Iconic long dark-slate tapered wedge beak (upper & lower mandibles with specular ridge)
        b_len = 1.26 * beak_scale
        sc.add_cylinder(_xf(0.84, 0.14), _xf(0.84 + b_len, 0.10), 0.135, 0.018, (30, 40, 58), segments=18, metallic=0.78)
        sc.add_cylinder(_xf(0.84, 0.06), _xf(0.84 + b_len * 0.94, 0.09), 0.085, 0.014, (58, 70, 92), segments=14, metallic=0.65)
        sc.add_cylinder(_xf(0.84, 0.18, 0.02), _xf(0.84 + b_len * 0.92, 0.11, 0.02), 0.045, 0.010, STEEL_LIGHT, segments=10, metallic=0.88)
        return {
            "beak": _xf(0.84 + b_len * 0.55, 0.12, 0.10),
            "tip": _xf(0.84 + b_len, 0.10, 0.0),
            "head": _xf(0.62, 0.38, 0.0),
        }

    def _add_clean_water_tank(self, sc: Scene3D, y_surf: float = -0.58) -> None:
        """Deep translucent water volume + crisp thin surface line (NO blinding cyan slab hiding the kingfisher!)."""
        sc.add_box((0.0, y_surf - 1.15, -0.65), (8.2, 2.25, 2.4), WATER_DEEP, metallic=0.10, alpha=0.52, texture=None)
        sc.add_cylinder((-4.0, y_surf, -0.35), (4.0, y_surf, -0.35), 0.026, 0.026, CYAN, segments=8, metallic=0.1, emissive=0.35, alpha=0.65)

    def render_cover_hero(self, img: Image.Image, draw: ImageDraw.ImageDraw, is_cover: bool = True) -> None:
        assert self.palette is not None and self.bg_studio_bgr is not None
        cam = Camera3D(eye=(0.1, 0.55, 8.6 if is_cover else 8.0), target=(0.15, 0.45 if is_cover else -0.15, 0.0), fov_deg=42.0)
        sc = Scene3D(cam)
        self._add_tracks_and_tunnel(sc, tunnel_x0=-0.4, tunnel_x1=2.7, cutaway=True)
        self._add_shinkansen_3d(sc, nose_x=0.35, beak_morph=1.0, t=1.0)
        for ay in (-0.42, 0.22, 0.65):
            sc.add_arrow_3d((2.2, ay, 0.45), (-0.25, ay + 0.20, 0.45), CYAN, shaft_r=0.038, head_r=0.10)
        img.paste(Image.fromarray(cv2.cvtColor(sc.render_to_bgr(self.bg_studio_bgr), cv2.COLOR_BGR2RGB)))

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
        _, scene_key = self.beat_map.get(beat_id, ("ISO_WIDE", "train_tunnel_boom_hero"))
        b_idx = self.beat_index.get(beat_id, 0)
        overall_progress = (b_idx + beat_progress) / max(1.0, float(len(self.beat_index)))

        # Sprint 1 telemetry cfg: (spd_lbl, m_lbl, m_val, is_slow, hud_status, plaque_status, step_num, plaque_txt)
        telemetry_cfg: dict[str, tuple[str, str, str, bool, str, str, int, str | None]] = {
            "train_tunnel_boom_hero": ("200 MPH", "NOISE", "92 dB", False, "info", "danger", 0, None),
            "bolt_tunnel_boom_shock": ("SHOCK!", "NOISE", "92 dB", False, "danger", "danger", 0, "TUNNEL SONIC BOOM"),
            "tunnel_piston_pressure": ("0.08X", "WAVE", "PISTON", True, "info", "info", 1, "AIR PISTON WAVE"),
            "tunnel_cannon_wave": ("0.05X", "NOISE", "90+ dB", True, "danger", "danger", 1, "PRESSURE CANNON"),
            "noise_law_gauge": ("ALERT!", "LIMIT", "70 dB", False, "danger", "danger", 1, "JAPAN NOISE CAP"),
            "kingfisher_dive_intro": ("0.10X", "SPEED", "25 MPH", True, "info", "info", 2, "KINGFISHER DIVE"),
            "kingfisher_beak_geometry": ("0.05X", "SPLASH", "0%", True, "info", "safe", 2, "TAPERED WEDGE BEAK"),
            "shinkansen_nose_morph": ("MORPH", "NOSE", "50 FT", True, "info", "info", 3, "500-SERIES BEAK NOSE"),
            "beak_nose_laminar_tunnel": ("200 MPH", "PRESSURE", "-30%", True, "info", "safe", 3, "SMOOTH AIRFLOW"),
            "aerodynamic_gains_bars": ("RESULT", "POWER", "-15%", False, "info", "safe", 3, "FASTER & GREENER"),
            "bolt_quiet_shinkansen": ("200 MPH", "NOISE", "68 dB", False, "info", "safe", 3, "WHISPER QUIET"),
            "verdict_cta_card": ("200 MPH", "NOISE", "68 dB", False, "safe", "safe", 3, None),
        }
        spd_lbl, m_lbl, m_val, is_slow, hud_status, plaque_status, step_num, plaque_txt = telemetry_cfg.get(
            scene_key, ("200 MPH", "NOISE", "68 dB", False, "info", "info", 0, None)
        )

        bg = self.bg_studio_bgr
        if scene_key in ("bolt_tunnel_boom_shock", "tunnel_cannon_wave", "noise_law_gauge"):
            bg = self.bg_alert_bgr
        elif scene_key in ("bolt_quiet_shinkansen", "beak_nose_laminar_tunnel", "verdict_cta_card"):
            bg = self.bg_safe_bgr

        cam = Camera3D(eye=(0.18 * math.sin(t * 0.55), 0.65, 8.2), target=(0.10, -0.15, 0.0), fov_deg=42.0)
        sc = Scene3D(cam)
        anchors: dict[str, tuple[float, float, float]] = {}

        if scene_key == "train_tunnel_boom_hero":
            nx = -1.45 + 1.55 * ease_out_cubic(beat_progress)
            self._add_tracks_and_tunnel(sc, tunnel_x0=-0.2, tunnel_x1=2.45, cutaway=True)
            anchors = self._add_shinkansen_3d(sc, nose_x=nx, beak_morph=0.0, t=t)
            for r_i in range(3):
                rad = 0.50 + 0.42 * ((beat_progress * 2.2 + r_i * 0.35) % 1.0)
                sc.add_cylinder((2.48 + r_i * 0.22, -0.15, 0.0), (2.58 + r_i * 0.22, -0.15, 0.0), rad, rad * 1.15, DANGER, segments=18, emissive=0.65, alpha=0.65)

        elif scene_key == "bolt_tunnel_boom_shock":
            self._add_tracks_and_tunnel(sc, tunnel_x0=-2.8, tunnel_x1=0.10, cutaway=False)
            anchors = self._add_shinkansen_3d(sc, nose_x=-0.55 + 0.45 * beat_progress, beak_morph=0.0, t=t)
            for r_i in range(3):
                rx = 0.25 + 1.45 * ((beat_progress * 1.8 + r_i * 0.33) % 1.0)
                sc.add_cylinder((rx, -0.15, 0.0), (rx + 0.12, -0.15, 0.0), 0.55, 0.78, DANGER, segments=18, emissive=0.72, alpha=0.62)
            add_crash_test_dummy(sc, pos=(1.75, -0.25, 0.55), scale=0.82, yaw=-0.65, pose="panic_freefall", emotion="shock", t=t)

        elif scene_key in ("tunnel_piston_pressure", "tunnel_cannon_wave"):
            nx = -1.25 + 1.25 * beat_progress
            self._add_tracks_and_tunnel(sc, tunnel_x0=-0.9, tunnel_x1=2.55, cutaway=True)
            anchors = self._add_shinkansen_3d(sc, nose_x=nx, beak_morph=0.0, t=t)
            for k in range(5):
                wx = nx + 0.78 + k * (0.42 - 0.10 * beat_progress)
                intensity = 0.38 + 0.52 * (k / 4.0)
                sc.add_box((wx, -0.12, 0.0), (0.20, 1.38, 1.18), DANGER if k >= 2 else AMBER, emissive=intensity, alpha=0.56, texture=None)
            sc.add_arrow_3d((nx + 0.68, -0.12, 0.65), (nx + 2.15, -0.12, 0.65), DANGER, shaft_r=0.065, head_r=0.17)
            anchors["wave"] = (nx + 1.55, 0.55, 0.65)

        elif scene_key == "noise_law_gauge":
            # Frame train + portal in upper half; BOLT stands cleanly OUTSIDE the portal on the right; noise meter card below!
            cam = Camera3D(eye=(0.0, 0.55, 8.6), target=(0.10, -0.95, 0.0), fov_deg=42.0)
            sc = Scene3D(cam)
            self._add_tracks_and_tunnel(sc, tunnel_x0=-2.6, tunnel_x1=0.65, cutaway=True)
            anchors = self._add_shinkansen_3d(sc, nose_x=-0.35, beak_morph=0.0, t=t)
            add_crash_test_dummy(sc, pos=(1.68, -0.30, 0.45), scale=0.80, yaw=-0.55, pose="point_left", emotion="shock", t=t)

        elif scene_key in ("kingfisher_dive_intro", "kingfisher_beak_geometry"):
            cam = Camera3D(eye=(0.0, 0.25, 6.8), target=(0.0, -0.18, 0.0), fov_deg=41.0)
            sc = Scene3D(cam)
            self._add_clean_water_tank(sc, y_surf=-0.52)
            dive_u = ease_out_cubic(beat_progress)
            if scene_key == "kingfisher_dive_intro":
                pos = (-1.45 + 1.85 * dive_u, 1.35 - 1.65 * dive_u, 0.20)
                anchors = self._add_kingfisher_3d(sc, pos=pos, dive_pitch=-0.72, beak_scale=1.0)
            else:
                pos = (-0.55 + 0.42 * dive_u, 0.35 - 0.52 * dive_u, 0.25)
                anchors = self._add_kingfisher_3d(sc, pos=pos, dive_pitch=-0.55, beak_scale=1.28)
                # Clean parted water streamlines around the wedge beak!
                sc.add_arrow_3d((0.65, -0.58, 0.35), (1.75, -0.92, 0.35), CYAN, shaft_r=0.048, head_r=0.12)
                sc.add_arrow_3d((0.42, -0.78, 0.35), (-0.55, -1.32, 0.35), CYAN, shaft_r=0.048, head_r=0.12)

        elif scene_key == "shinkansen_nose_morph":
            # Exploded aerodynamic breakdown + smooth morph into the 50-ft kingfisher beak nose!
            cam = Camera3D(eye=(0.15, 0.55, 8.2), target=(0.20, -0.20, 0.0), fov_deg=42.0)
            sc = Scene3D(cam)
            sc.add_floor_grid(y_level=-2.25, span=8.0, t=t)
            m = ease_out_cubic(clamp(beat_progress / 0.65))
            ex = ease_out_cubic(clamp((beat_progress - 0.10) / 0.45)) * (1.0 - 0.45 * clamp((beat_progress - 0.72) / 0.28))
            anchors = self._add_shinkansen_3d(sc, nose_x=0.15, beak_morph=m, explode_u=ex, t=t)
            sc.add_arrow_3d((0.25, 0.92, 0.45), (0.85 + 1.25 * m, 0.92, 0.45), CYAN, shaft_r=0.045, head_r=0.12)
            anchors["len_arrow"] = (0.95 + 0.45 * m, 0.98, 0.45)

        elif scene_key == "beak_nose_laminar_tunnel":
            nx = -1.20 + 1.35 * beat_progress
            self._add_tracks_and_tunnel(sc, tunnel_x0=-0.7, tunnel_x1=2.65, cutaway=True)
            anchors = self._add_shinkansen_3d(sc, nose_x=nx, beak_morph=1.0, t=t)
            for ay in (-0.42, 0.16, 0.62):
                sc.add_arrow_3d((nx + 2.15, ay, 0.45), (nx - 0.45, ay + 0.22, 0.45), EMERALD if ay > 0 else CYAN, shaft_r=0.042, head_r=0.11)

        elif scene_key == "aerodynamic_gains_bars":
            # Frame sleek 500-Series strictly in upper half so proportional comparison bars sit cleanly below!
            cam = Camera3D(eye=(0.15, 0.55, 8.6), target=(0.25, -1.15, 0.0), fov_deg=42.0)
            sc = Scene3D(cam)
            self._add_tracks_and_tunnel(sc, tunnel_x0=-2.4, tunnel_x1=2.6, cutaway=True)
            anchors = self._add_shinkansen_3d(sc, nose_x=0.30, beak_morph=1.0, t=t)

        elif scene_key == "bolt_quiet_shinkansen":
            cam = Camera3D(eye=(0.0, 0.55, 8.6), target=(0.10, -0.90, 0.0), fov_deg=42.0)
            sc = Scene3D(cam)
            nx = -1.95 + 1.45 * ease_out_cubic(beat_progress)
            self._add_tracks_and_tunnel(sc, tunnel_x0=-2.8, tunnel_x1=0.25, cutaway=False)
            anchors = self._add_shinkansen_3d(sc, nose_x=nx, beak_morph=1.0, t=t)
            add_crash_test_dummy(sc, pos=(1.88, -0.30, 0.72), scale=0.82, yaw=-0.52, pose="relief_wave", emotion="relief", t=t)

        elif scene_key == "verdict_cta_card":
            cam = Camera3D(eye=(0.0, 0.35, 7.8), target=(0.0, -0.50, 0.0), fov_deg=42.0)
            sc = Scene3D(cam)
            sc.add_floor_grid(y_level=-2.45, span=8.0, t=t)
            add_crash_test_dummy(sc, pos=(-1.62, -1.40, 0.5), scale=0.88, yaw=0.42, pose="relief_wave", emotion="relief", t=t)

        bgr = sc.render_to_bgr(bg)
        img.paste(Image.fromarray(cv2.cvtColor(bgr, cv2.COLOR_BGR2RGB)))

        # --- Anchored 2D labels (fixed non-overlapping Y lanes, strictly x <= 852) ---
        if scene_key == "bolt_tunnel_boom_shock":
            draw_anchored_label(draw, "SONIC BOOM: 92 dB", 455, 520, DANGER, self.font_black, size=34)

        elif scene_key == "tunnel_piston_pressure":
            wu, wv, _, _ = cam.project_point(anchors["wave"])
            draw_anchored_label(draw, "COMPRESSED AIR PISTON", 455, 515, DANGER, self.font_black, size=34, anchor_pt=(int(wu), int(wv)))
            nu, nv, _, _ = cam.project_point(anchors["nose"])
            draw_anchored_label(draw, "BLUNT NOSE = PLUNGER", 290, 1215, AMBER, self.font_black, size=32, anchor_pt=(int(nu), int(nv)))

        elif scene_key == "tunnel_cannon_wave":
            wu, wv, _, _ = cam.project_point(anchors["wave"])
            draw_anchored_label(draw, "SHOCKWAVE EXITS LIKE A CANNON", 455, 515, DANGER, self.font_black, size=30, anchor_pt=(int(wu), int(wv)))

        elif scene_key == "noise_law_gauge":
            # Clean lower keep-out decibel comparison card (ZERO overlap with BOLT!)
            x0, y0, x1, y1 = 68, 1085, 852, 1295
            draw.rounded_rectangle([x0 + 4, y0 + 5, x1 + 4, y1 + 5], radius=16, fill=(4, 7, 14))
            draw.rounded_rectangle([x0, y0, x1, y1], radius=16, fill=(14, 20, 34), outline=DANGER, width=3)
            f_m = load_font(self.font_black, 30)
            draw.text((x0 + 28, y0 + 20), "BLUNT TRAIN BOOM: 92 dB", font=f_m, fill=DANGER)
            # Track + 70 dB legal cap marker
            tx0, tx1, ty0, ty1 = x0 + 28, x1 - 28, y0 + 78, y0 + 122
            draw.rounded_rectangle([tx0, ty0, tx1, ty1], radius=10, fill=(28, 38, 56))
            fill_x = tx0 + int((tx1 - tx0) * 0.92 * ease_out_cubic(clamp(beat_progress * 1.4)))
            draw.rounded_rectangle([tx0, ty0, max(tx0 + 16, fill_x), ty1], radius=10, fill=DANGER)
            cap_x = tx0 + int((tx1 - tx0) * 0.70)
            draw.line([(cap_x, ty0 - 12), (cap_x, ty1 + 12)], fill=AMBER, width=4)
            draw.text((x0 + 28, y1 - 54), "JAPAN LEGAL NOISE CAP: 70 dB MAX", font=f_m, fill=AMBER)

        elif scene_key == "kingfisher_dive_intro":
            bu, bv, _, _ = cam.project_point(anchors["beak"])
            draw_anchored_label(draw, "25 MPH ZERO-SPLASH DIVE", 455, 515, CYAN, self.font_black, size=32, anchor_pt=(int(bu), int(bv)))

        elif scene_key == "kingfisher_beak_geometry":
            bu, bv, _, _ = cam.project_point(anchors["beak"])
            draw_anchored_label(draw, "TAPERED WEDGE BEAK", 455, 515, CYAN, self.font_black, size=34, anchor_pt=(int(bu), int(bv)))
            draw_anchored_label(draw, "PARTS WATER SMOOTHLY", 455, 1235, EMERALD, self.font_black, size=32)

        elif scene_key == "shinkansen_nose_morph":
            lu, lv, _, _ = cam.project_point(anchors["len_arrow"])
            draw_anchored_label(draw, "50-FT KINGFISHER NOSE", 480, 505, CYAN, self.font_black, size=34, anchor_pt=(int(lu), int(lv)))
            if beat_progress >= 0.25:
                cu, cv_, _, _ = cam.project_point(anchors["canopy"])
                bu, bv, _, _ = cam.project_point(anchors["bogies"])
                draw_anchored_label(draw, "AERODYNAMIC CANOPY", 265, 620, STEEL_LIGHT, self.font_black, size=28, anchor_pt=(int(cu), int(cv_)))
                draw_anchored_label(draw, "STEEL BOGIES", 255, 1240, STEEL_LIGHT, self.font_black, size=30, anchor_pt=(int(bu), int(bv)))

        elif scene_key == "beak_nose_laminar_tunnel":
            draw_anchored_label(draw, "LAMINAR AIRFLOW: -30% PRESSURE", 455, 515, EMERALD, self.font_black, size=32)

        elif scene_key == "bolt_quiet_shinkansen":
            # Clean lower keep-out decibel pass card (68 dB < 70 dB limit!)
            x0, y0, x1, y1 = 68, 1085, 852, 1295
            draw.rounded_rectangle([x0 + 4, y0 + 5, x1 + 4, y1 + 5], radius=16, fill=(4, 7, 14))
            draw.rounded_rectangle([x0, y0, x1, y1], radius=16, fill=(14, 20, 34), outline=EMERALD, width=3)
            f_m = load_font(self.font_black, 30)
            draw.text((x0 + 28, y0 + 20), "BEAK-NOSE EXIT NOISE: 68 dB", font=f_m, fill=EMERALD)
            tx0, tx1, ty0, ty1 = x0 + 28, x1 - 28, y0 + 78, y0 + 122
            draw.rounded_rectangle([tx0, ty0, tx1, ty1], radius=10, fill=(28, 38, 56))
            fill_x = tx0 + int((tx1 - tx0) * 0.68 * ease_out_cubic(clamp(beat_progress * 1.4)))
            draw.rounded_rectangle([tx0, ty0, max(tx0 + 16, fill_x), ty1], radius=10, fill=EMERALD)
            cap_x = tx0 + int((tx1 - tx0) * 0.70)
            draw.line([(cap_x, ty0 - 12), (cap_x, ty1 + 12)], fill=AMBER, width=4)
            draw.text((x0 + 28, y1 - 54), "UNDER 70 dB CAP AT 200 MPH!", font=f_m, fill=CYAN)

        # --- Sprint 1 Telemetry HUD (NEVER on end-card!) ---
        if b_idx >= 1 and scene_key != "verdict_cta_card":
            draw_telemetry_speed_bar(
                draw,
                spd_lbl,
                overall_progress,
                m_lbl,
                m_val,
                p,
                self.font_bold,
                self.font_black,
                is_slowmo=is_slow,
                status=hud_status,
                current_step=step_num,
                total_steps=3,
            )
        if plaque_txt:
            draw_chapter_plaque(
                draw,
                plaque_txt,
                p,
                self.font_black,
                step_num=step_num if step_num > 0 else None,
                accent=SEMANTIC_TOKENS[plaque_status],
            )

        # Delayed mathematically proportional bars strictly in lower keep-out zone (common 0..35% scale!)
        if scene_key == "aerodynamic_gains_bars" and beat_progress >= 0.20:
            reveal_p = clamp((beat_progress - 0.20) / 0.45)
            draw_comparison_bars(
                draw,
                x0=68,
                y0=1025,
                width=784,
                height=315,
                items=[
                    ("AIR PRESSURE", "-30% DROP", 30.0 / 35.0, SEMANTIC_TOKENS["info"]),
                    ("ELECTRICITY USED", "-15% SAVED", 15.0 / 35.0, SEMANTIC_TOKENS["info"]),
                    ("CRUISING SPEED", "+10% FASTER", 10.0 / 35.0, SEMANTIC_TOKENS["safe"]),
                ],
                progress=reveal_p,
                palette=p,
                font_path=self.font_black,
            )

        elif scene_key == "verdict_cta_card":
            draw_diegetic_follow_sign(draw, t, p, self.font_black, self.font_bold, x0=380, y0=415, width=470, height=465)
            draw_comment_prompt_card(
                draw,
                question="RIDE AT 200 MPH?",
                palette=p,
                font_black=self.font_black,
                font_bold=self.font_bold,
                y0=945,
                prompt="ANSWER IN THE COMMENTS",
                x0=365,
                x1=852,
            )
