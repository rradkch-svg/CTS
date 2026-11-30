"""Episode 14: Why Bullet Trains COPY a Bird's Beak — True 3D Shinkansen Tunnel Piston Wave, Kingfisher Biomimicry & 50-Ft Tapered Nose."""

from __future__ import annotations

import math

import cv2
import numpy as np
from PIL import Image, ImageDraw

from cts_factory.config import AudioTimeline, BrandConfig, EpisodeScript
from cts_factory.engine.dummy import add_crash_test_dummy
from cts_factory.engine.materials import Palette, build_stage_background
from cts_factory.engine.primitives import (
    draw_chapter_plaque,
    draw_comparison_bars,
    draw_cta_buttons,
    draw_diegetic_follow_sign,
    draw_pressure_gauge,
    draw_telemetry_speed_bar,
)
from cts_factory.engine.projection import clamp, ease_out_cubic
from cts_factory.engine.renderer3d import Camera3D, Scene3D
from cts_factory.episodes.base import EpisodeScene, register_scene

TRAIN_WHITE = (232, 240, 248)
SHINKANSEN_BLUE = (24, 114, 224)
STEEL_DARK = (46, 58, 76)
STEEL_LIGHT = (188, 204, 224)
CONCRETE = (106, 116, 132)
GLASS_COCKPIT = (22, 34, 52)
KINGFISHER_BLUE = (14, 168, 232)
KINGFISHER_ORANGE = (242, 132, 42)
WATER_BLUE = (22, 138, 224)
CYAN = (0, 212, 255)
EMERALD = (46, 229, 139)
DANGER = (255, 46, 76)
AMBER = (255, 176, 32)


@register_scene("ep14_bullet_train_nose_boom")
class BulletTrainNoseBoomScene(EpisodeScene):
    """Articulated 12-beat True 3D Shinkansen Tunnel Sonic Boom, Kingfisher Beak Geometry & Laminar Airflow."""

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
        tunnel_x1: float = 3.2,
        cutaway: bool = True,
    ) -> None:
        """Steel dual rails, sleepers & cutaway concrete tunnel arch."""
        # Concrete track bed & twin steel rails
        sc.add_box((0.2, -1.32, 0.0), (8.2, 0.22, 1.85), STEEL_DARK, metallic=0.25, texture=None)
        for rz in (-0.42, 0.42):
            sc.add_box((0.2, -1.16, rz), (8.2, 0.08, 0.08), STEEL_LIGHT, metallic=0.88, texture=None)
        for sx in np.linspace(-3.4, 3.6, 8):
            sc.add_box((float(sx), -1.21, 0.0), (0.16, 0.06, 1.35), (72, 82, 96), metallic=0.2, texture=None)

        # Concrete tunnel arch ribs (translucent cutaway front wall)
        n_ribs = 5
        for rx in np.linspace(tunnel_x0, tunnel_x1, n_ribs):
            sc.add_box((float(rx), -0.08, -1.02), (0.28, 2.30, 0.22), CONCRETE, metallic=0.12, texture=None)
            sc.add_box((float(rx), 1.05, 0.0), (0.28, 0.24, 2.25), CONCRETE, metallic=0.14, texture=None)
        # Translucent tunnel ceiling & side glass cutaway
        t_len = tunnel_x1 - tunnel_x0
        t_mid = 0.5 * (tunnel_x0 + tunnel_x1)
        sc.add_box((t_mid, 1.05, 0.0), (t_len, 0.16, 2.12), CONCRETE, metallic=0.12, alpha=0.58 if cutaway else 0.95, texture=None)
        sc.add_box((t_mid, -0.05, -0.98), (t_len, 2.15, 0.14), CONCRETE, metallic=0.12, alpha=0.72, texture=None)
        if cutaway:
            sc.add_box((t_mid, -0.05, 0.98), (t_len, 2.05, 0.08), CYAN, metallic=0.2, alpha=0.14, texture=None)

    def _add_shinkansen_3d(
        self,
        sc: Scene3D,
        nose_x: float = 0.2,
        beak_morph: float = 0.0,
        t: float = 0.0,
    ) -> None:
        """True 3D Shinkansen bullet train with smooth morph from blunt nose (0.0) to 50-ft kingfisher beak (1.0)."""
        m = clamp(beak_morph)
        body_len = 2.65
        body_x = nose_x - body_len * 0.5 - 0.55 * m
        # Main fuselage cylinder + floor chassis
        sc.add_cylinder((body_x - body_len * 0.5, -0.25, 0.0), (body_x + body_len * 0.5, -0.25, 0.0), 0.68, 0.68, TRAIN_WHITE, segments=16, metallic=0.58)
        sc.add_box((body_x, -0.78, 0.0), (body_len, 0.36, 1.18), STEEL_DARK, metallic=0.68, texture=None)
        # Signature Shinkansen blue racing stripe along fuselage
        sc.add_box((body_x, -0.34, 0.66), (body_len * 0.98, 0.14, 0.08), SHINKANSEN_BLUE, metallic=0.45, texture=None)
        # Passenger windows
        for wx in np.linspace(body_x - 1.05, body_x + 0.85, 6):
            sc.add_box((float(wx), -0.06, 0.66), (0.24, 0.18, 0.07), GLASS_COCKPIT, metallic=0.85, texture=None)
        # Smooth flanged steel bogie wheels
        for bx in (body_x - 0.85, body_x + 0.65):
            for wz in (-0.42, 0.42):
                sc.add_cylinder((bx, -0.98, wz - 0.05), (bx, -0.98, wz + 0.05), 0.18, 0.18, STEEL_LIGHT, segments=12, metallic=0.88)

        # Nose cone morph: blunt hemisphere (m=0) -> elongated 50-ft kingfisher duckbill taper (m=1)
        x_base = body_x + body_len * 0.5
        nose_len = 0.72 + 1.55 * m
        segs = 4
        for i in range(segs):
            u0 = i / segs
            u1 = (i + 1) / segs
            x0 = x_base + u0 * nose_len
            x1 = x_base + u1 * nose_len
            # Blunt curve vs kingfisher exponential taper
            r0_blunt = 0.68 * math.sqrt(max(0.05, 1.0 - (u0 * 0.95) ** 2))
            r1_blunt = 0.68 * math.sqrt(max(0.04, 1.0 - (u1 * 0.95) ** 2))
            r0_beak = 0.68 * ((1.0 - u0) ** 1.45)
            r1_beak = 0.68 * ((1.0 - u1) ** 1.45)
            r0 = r0_blunt * (1.0 - m) + r0_beak * m
            r1 = r1_blunt * (1.0 - m) + r1_beak * m
            y0 = -0.25 - 0.24 * m * (u0 ** 1.2)
            y1 = -0.25 - 0.24 * m * (u1 ** 1.2)
            col = SHINKANSEN_BLUE if (m > 0.4 and i == segs - 1) else TRAIN_WHITE
            sc.add_cylinder((x0, y0, 0.0), (x1, y1, 0.0), max(0.06, r0), max(0.04, r1), col, segments=14, metallic=0.62)

        # Canopy cockpit bubble
        canopy_x = x_base + 0.28 + 0.35 * m
        sc.add_sphere((canopy_x, 0.14 - 0.06 * m, 0.0), 0.34, GLASS_COCKPIT, metallic=0.90)
        # Headlight beam glow
        sc.add_sphere((x_base + nose_len - 0.08, -0.35 - 0.16 * m, 0.0), 0.10, CYAN if m > 0.5 else AMBER, emissive=0.85)

    def _add_kingfisher_3d(
        self,
        sc: Scene3D,
        pos: tuple[float, float, float],
        dive_pitch: float = -0.68,
        beak_scale: float = 1.0,
    ) -> None:
        """Sleek sculpted 3D Kingfisher diving bird with iconic long wedge beak."""
        cx, cy, cz = pos
        cp, sp = math.cos(dive_pitch), math.sin(dive_pitch)

        def _xf(dx: float, dy: float, dz: float) -> tuple[float, float, float]:
            return (cx + dx * cp - dy * sp, cy + dx * sp + dy * cp, cz + dz)

        # Streamlined cobalt blue torso + warm copper chest
        sc.add_cylinder(_xf(-0.75, 0.0, 0.0), _xf(0.35, 0.0, 0.0), 0.18, 0.42, KINGFISHER_BLUE, segments=16, metallic=0.35)
        sc.add_sphere(_xf(0.28, -0.10, 0.0), 0.38, KINGFISHER_ORANGE, metallic=0.25)
        # Head + bright eye
        sc.add_sphere(_xf(0.68, 0.12, 0.0), 0.30, KINGFISHER_BLUE, metallic=0.40)
        sc.add_sphere(_xf(0.78, 0.20, 0.22), 0.07, (12, 16, 24), metallic=0.90)
        # Swept folded diving wings
        for wz in (-0.36, 0.36):
            sc.add_box(_xf(-0.22, 0.18, wz), (0.95, 0.10, 0.28), KINGFISHER_BLUE, rot=(0.0, 0.0, dive_pitch + 0.15), metallic=0.45)
        # Iconic tapered dagger-wedge beak!
        b_len = 1.15 * beak_scale
        sc.add_cylinder(_xf(0.92, 0.12, 0.0), _xf(0.92 + b_len, 0.10, 0.0), 0.14, 0.02, STEEL_DARK, segments=14, metallic=0.75)

    def render_cover_hero(self, img: Image.Image, draw: ImageDraw.ImageDraw, is_cover: bool = True) -> None:
        assert self.palette is not None and self.bg_studio_bgr is not None
        target_y = 0.62 if is_cover else -0.1
        cam = Camera3D(eye=(0.3, 0.7, 7.8), target=(0.2, target_y, 0.0), fov_deg=42.0)
        sc = Scene3D(cam)
        self._add_tracks_and_tunnel(sc, tunnel_x0=-0.4, tunnel_x1=3.0, cutaway=True)
        self._add_shinkansen_3d(sc, nose_x=0.35, beak_morph=1.0, t=1.0)
        # Laminar cyan streamline arrows gliding cleanly over the beak nose
        for ay in (-0.55, 0.25, 0.72):
            sc.add_arrow_3d((2.2, ay, 0.45), (-0.4, ay + 0.25, 0.45), CYAN, shaft_r=0.04, head_r=0.11)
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

        telemetry_cfg: dict[str, tuple[str, str, str, bool, int | None, str | None]] = {
            "train_tunnel_boom_hero": ("200 MPH", "NOISE", "92 dB", False, None, None),
            "bolt_tunnel_boom_shock": ("SHOCK!", "NOISE", "92 dB", False, None, "TUNNEL SONIC BOOM"),
            "tunnel_piston_pressure": ("0.08x", "WAVE", "PISTON", True, 1, "AIR PISTON WAVE"),
            "tunnel_cannon_wave": ("0.05x", "NOISE", "90+ dB", True, 1, "PRESSURE CANNON"),
            "noise_law_gauge": ("ALERT!", "LIMIT", "70 dB", False, None, "JAPAN NOISE CAP"),
            "kingfisher_dive_intro": ("0.10x", "SPEED", "25 MPH", True, 2, "KINGFISHER DIVE"),
            "kingfisher_beak_geometry": ("0.05x", "SPLASH", "0%", True, 2, "TAPERED WEDGE BEAK"),
            "shinkansen_nose_morph": ("MORPH", "NOSE", "50 FT", True, 3, "500-SERIES BEAK NOSE"),
            "beak_nose_laminar_tunnel": ("200 MPH", "PRESSURE", "-30%", True, 3, "SMOOTH AIRFLOW"),
            "aerodynamic_gains_bars": ("RESULT", "POWER", "-15%", False, None, "FASTER & GREENER"),
            "bolt_quiet_shinkansen": ("200 MPH", "NOISE", "68 dB", False, None, "WHISPER QUIET"),
            "verdict_cta_card": ("200 MPH", "NOISE", "68 dB", False, None, None),
        }
        spd_lbl, m_lbl, m_val, is_slow, step_num, plaque_txt = telemetry_cfg.get(
            scene_key, ("200 MPH", "NOISE", "68 dB", False, None, None)
        )

        bg = self.bg_studio_bgr
        if scene_key in ("bolt_tunnel_boom_shock", "tunnel_cannon_wave", "noise_law_gauge"):
            bg = self.bg_alert_bgr
        elif scene_key in ("bolt_quiet_shinkansen", "beak_nose_laminar_tunnel"):
            bg = self.bg_safe_bgr

        cam = Camera3D(eye=(0.3 * math.sin(t * 0.6), 0.72, 7.8), target=(0.15, -0.15, 0.0), fov_deg=42.0)
        sc = Scene3D(cam)

        if scene_key == "train_tunnel_boom_hero":
            nx = -1.65 + 1.85 * ease_out_cubic(beat_progress)
            self._add_tracks_and_tunnel(sc, tunnel_x0=-0.2, tunnel_x1=3.0, cutaway=True)
            self._add_shinkansen_3d(sc, nose_x=nx, beak_morph=0.0, t=t)
            # Explosive red shock rings blasting out tunnel exit
            for r_i in range(3):
                rad = 0.55 + 0.45 * ((beat_progress * 2.2 + r_i * 0.35) % 1.0)
                sc.add_cylinder((2.95 + r_i * 0.25, -0.15, 0.0), (3.08 + r_i * 0.25, -0.15, 0.0), rad, rad * 1.15, DANGER, segments=16, emissive=0.65, alpha=0.65)
        elif scene_key == "bolt_tunnel_boom_shock":
            self._add_tracks_and_tunnel(sc, tunnel_x0=-3.0, tunnel_x1=0.35, cutaway=False)
            self._add_shinkansen_3d(sc, nose_x=-0.5 + 0.5 * beat_progress, beak_morph=0.0, t=t)
            # Shockwave blast rings hitting BOLT outside tunnel portal!
            for r_i in range(3):
                rx = 0.55 + 1.85 * ((beat_progress * 1.8 + r_i * 0.33) % 1.0)
                sc.add_cylinder((rx, -0.15, 0.0), (rx + 0.14, -0.15, 0.0), 0.62, 0.85, DANGER, segments=16, emissive=0.72, alpha=0.62)
            add_crash_test_dummy(sc, pos=(1.75, -0.22, 0.45), scale=0.86, yaw=-0.65, pose="brace_impact", emotion="shock", t=t)
        elif scene_key in ("tunnel_piston_pressure", "tunnel_cannon_wave"):
            nx = -1.35 + 1.45 * beat_progress
            self._add_tracks_and_tunnel(sc, tunnel_x0=-0.9, tunnel_x1=3.0, cutaway=True)
            self._add_shinkansen_3d(sc, nose_x=nx, beak_morph=0.0, t=t)
            # Glowing red compressed air piston blocks piling steeper ahead of blunt nose
            for k in range(5):
                wx = nx + 0.85 + k * (0.48 - 0.12 * beat_progress)
                intensity = 0.4 + 0.55 * (k / 4.0)
                sc.add_box((wx, -0.12, 0.0), (0.24, 1.45, 1.25), DANGER if k >= 2 else AMBER, emissive=intensity, alpha=0.58)
            sc.add_arrow_3d((nx + 0.75, -0.12, 0.65), (nx + 2.35, -0.12, 0.65), DANGER, shaft_r=0.07, head_r=0.18)
        elif scene_key == "noise_law_gauge":
            self._add_tracks_and_tunnel(sc, tunnel_x0=-0.5, tunnel_x1=2.6, cutaway=True)
            self._add_shinkansen_3d(sc, nose_x=-0.35, beak_morph=0.0, t=t)
            add_crash_test_dummy(sc, pos=(1.85, -0.26, 0.45), scale=0.82, yaw=-0.45, pose="point_left", emotion="shock", t=t)
        elif scene_key in ("kingfisher_dive_intro", "kingfisher_beak_geometry"):
            # Water plane surface
            sc.add_box((0.0, -1.45, 0.0), (8.0, 1.55, 4.5), WATER_BLUE, metallic=0.15, alpha=0.68)
            sc.add_box((0.0, -0.68, 0.0), (8.0, 0.06, 4.5), CYAN, emissive=0.45, alpha=0.72)
            dive_u = ease_out_cubic(beat_progress)
            if scene_key == "kingfisher_dive_intro":
                pos = (-1.6 + 2.1 * dive_u, 1.45 - 2.05 * dive_u, 0.0)
                self._add_kingfisher_3d(sc, pos=pos, dive_pitch=-0.78, beak_scale=1.0)
            else:
                # Macro cutaway close-up of wedge beak slicing water cleanly
                pos = (-0.35 + 0.55 * dive_u, 0.25 - 0.65 * dive_u, 0.0)
                self._add_kingfisher_3d(sc, pos=pos, dive_pitch=-0.62, beak_scale=1.35)
                # Smooth parted cyan water streamlines around the beak
                sc.add_arrow_3d((0.65, -0.65, 0.35), (1.75, -0.95, 0.35), CYAN, shaft_r=0.05, head_r=0.13)
                sc.add_arrow_3d((0.45, -0.82, 0.35), (-0.45, -1.45, 0.35), CYAN, shaft_r=0.05, head_r=0.13)
        elif scene_key == "shinkansen_nose_morph":
            m = ease_out_cubic(beat_progress)
            self._add_tracks_and_tunnel(sc, tunnel_x0=-2.8, tunnel_x1=2.8, cutaway=True)
            self._add_shinkansen_3d(sc, nose_x=0.05, beak_morph=m, t=t)
            # Blueprint measurement arrow showing 50-ft beak length
            sc.add_arrow_3d((0.0, 0.95, 0.45), (0.9 + 1.2 * m, 0.95, 0.45), CYAN, shaft_r=0.04, head_r=0.12)
        elif scene_key == "beak_nose_laminar_tunnel":
            nx = -1.45 + 1.55 * beat_progress
            self._add_tracks_and_tunnel(sc, tunnel_x0=-0.7, tunnel_x1=3.0, cutaway=True)
            self._add_shinkansen_3d(sc, nose_x=nx, beak_morph=1.0, t=t)
            # Smooth cyan laminar airflow ribbons sliding past the beak nose
            for ay in (-0.42, 0.18, 0.68):
                sc.add_arrow_3d((nx + 2.35, ay, 0.45), (nx - 0.55, ay + 0.24, 0.45), EMERALD if ay > 0 else CYAN, shaft_r=0.04, head_r=0.11)
        elif scene_key == "aerodynamic_gains_bars":
            self._add_tracks_and_tunnel(sc, tunnel_x0=-2.6, tunnel_x1=2.6, cutaway=True)
            self._add_shinkansen_3d(sc, nose_x=0.35, beak_morph=1.0, t=t)
        elif scene_key == "bolt_quiet_shinkansen":
            nx = -2.2 + 2.6 * ease_out_cubic(beat_progress)
            self._add_tracks_and_tunnel(sc, tunnel_x0=-3.2, tunnel_x1=0.2, cutaway=False)
            self._add_shinkansen_3d(sc, nose_x=nx, beak_morph=1.0, t=t)
            add_crash_test_dummy(sc, pos=(1.75, -0.20, 0.55), scale=0.88, yaw=-0.52, pose="relief_wave", emotion="relief", t=t)
        elif scene_key == "verdict_cta_card":
            cam = Camera3D(eye=(0.0, 0.4, 7.6), target=(0.0, -0.5, 0.0), fov_deg=42.0)
            sc = Scene3D(cam)
            sc.add_floor_grid(y_level=-2.45, span=8.0, t=t)
            add_crash_test_dummy(sc, pos=(-1.45, -1.35, 0.5), scale=0.95, yaw=0.38, pose="relief_wave", emotion="relief", t=t)

        bgr = sc.render_to_bgr(bg)
        img.paste(Image.fromarray(cv2.cvtColor(bgr, cv2.COLOR_BGR2RGB)))

        if b_idx >= 1:
            draw_telemetry_speed_bar(draw, spd_lbl, overall_progress, m_lbl, m_val, p, self.font_bold, self.font_black, is_slowmo=is_slow)
        if plaque_txt:
            draw_chapter_plaque(draw, plaque_txt, p, self.font_black, step_num=step_num)

        if scene_key == "noise_law_gauge":
            draw_pressure_gauge(draw, 735, 1080, 96, 0.92, "EXIT NOISE", "90 dB", p, self.font_black)
        elif scene_key == "bolt_quiet_shinkansen":
            draw_pressure_gauge(draw, 735, 1080, 96, 0.48, "EXIT NOISE", "68 dB", p, self.font_black)
        elif scene_key == "aerodynamic_gains_bars":
            draw_comparison_bars(
                draw,
                x0=84,
                y0=945,
                width=760,
                height=345,
                items=[
                    ("AIR PRESSURE", "-30% DROP", 0.30, EMERALD),
                    ("ELECTRICITY USED", "-15% SAVED", 0.15, CYAN),
                    ("CRUISING SPEED", "+10% FASTER", 0.88, AMBER),
                ],
                progress=beat_progress,
                palette=p,
                font_path=self.font_black,
            )
        elif scene_key == "verdict_cta_card":
            draw_diegetic_follow_sign(draw, t, p, self.font_black, self.font_bold, x0=415, y0=605, width=435, height=410)
            draw_cta_buttons(draw, t, p, self.font_black, by=1135)
