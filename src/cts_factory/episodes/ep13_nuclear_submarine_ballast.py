"""Episode 13: How a 20,000-Ton Sub SINKS On Command — True 3D Double-Hull Ballast Tanks, Top Vent Valves & 4,500 PSI Emergency Blow."""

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
    draw_cta_buttons,
    draw_diegetic_follow_sign,
    draw_pressure_gauge,
    draw_telemetry_speed_bar,
)
from cts_factory.engine.projection import clamp, ease_out_cubic
from cts_factory.engine.renderer3d import Camera3D, Scene3D
from cts_factory.episodes.base import EpisodeScene, register_scene

SUB_DARK = (32, 44, 62)
SUB_INNER = (118, 138, 166)
STEEL_LIGHT = (198, 214, 232)
BRASS = (226, 174, 66)
WATER_BLUE = (24, 152, 235)
AIR_GOLD = (255, 206, 62)
CYAN = (0, 212, 255)
EMERALD = (46, 229, 139)
DANGER = (255, 46, 76)


def _build_ocean_gradient_bgr(w: int, h: int, deep: bool = False) -> np.ndarray:
    """Clean ocean underwater/surface gradient (zero black floor grid in open water!)."""
    ys = np.linspace(0.0, 1.0, h, dtype=np.float32)[:, None]
    img = np.zeros((h, w, 3), dtype=np.float32)
    if deep:
        img[:, :, 0] = 68.0 - 42.0 * ys
        img[:, :, 1] = 36.0 - 24.0 * ys
        img[:, :, 2] = 14.0 - 8.0 * ys
    else:
        surface = (ys < 0.34).astype(np.float32)
        img[:, :, 0] = surface * (88.0 + 40.0 * ys) + (1.0 - surface) * (102.0 - 60.0 * ys)
        img[:, :, 1] = surface * (52.0 + 30.0 * ys) + (1.0 - surface) * (62.0 - 42.0 * ys)
        img[:, :, 2] = surface * (26.0 + 20.0 * ys) + (1.0 - surface) * (18.0 - 10.0 * ys)
    return np.clip(img, 0, 255).astype(np.uint8)


@register_scene("ep13_nuclear_submarine_ballast")
class NuclearSubmarineBallastScene(EpisodeScene):
    """Articulated 12-beat True 3D Submarine Double-Hull Ballast Tanks, Hydroplanes & 4,500 PSI Emergency Blow."""

    slug = "ep13_nuclear_submarine_ballast"
    episode_id = "ep13"

    def __init__(self) -> None:
        self.brand: BrandConfig | None = None
        self.script: EpisodeScript | None = None
        self.palette: Palette | None = None
        self.bg_ocean_bgr: np.ndarray | None = None
        self.bg_deep_bgr: np.ndarray | None = None
        self.bg_studio_bgr: np.ndarray | None = None
        self.bg_alert_bgr: np.ndarray | None = None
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
        self.bg_ocean_bgr = _build_ocean_gradient_bgr(w, h, deep=False)
        self.bg_deep_bgr = _build_ocean_gradient_bgr(w, h, deep=True)
        self.bg_studio_bgr = cv2.cvtColor(
            np.array(build_stage_background(w, h, self.palette, spot_color=self.palette.cyan)),
            cv2.COLOR_RGB2BGR,
        )
        self.bg_alert_bgr = cv2.cvtColor(
            np.array(build_stage_background(w, h, self.palette, spot_color=self.palette.danger)),
            cv2.COLOR_RGB2BGR,
        )
        self.font_black = str(brand.visual_style.resolve_font_path("primary"))
        self.font_bold = str(brand.visual_style.resolve_font_path("secondary"))
        self.beat_map = {b.id: (b.camera_preset, b.scene_key) for b in script.beats}
        self.beat_index = {b.id: idx for idx, b in enumerate(script.beats)}

    def _add_submarine_3d(
        self,
        sc: Scene3D,
        center: tuple[float, float, float] = (0.0, 0.0, 0.0),
        pitch: float = 0.0,
        cutaway: bool = True,
        water_fill: float = 0.0,
        vents_open: bool = False,
        air_blow: bool = False,
        plane_angle: float = 0.0,
        bolt_in_tower: bool = False,
        t: float = 0.0,
    ) -> None:
        """Double-hull 3D nuclear submarine with visible ballast tanks, top vents, 4,500 PSI flasks & hydroplanes."""
        cx, cy, cz = center
        cp, sp = math.cos(pitch), math.sin(pitch)

        def _xform(dx: float, dy: float, dz: float) -> tuple[float, float, float]:
            return (cx + dx * cp - dy * sp, cy + dx * sp + dy * cp, cz + dz)

        # Outer outer hull (translucent cutaway shell)
        sc.add_cylinder(_xform(-2.15, 0.0, 0.0), _xform(1.95, 0.0, 0.0), 0.88, 0.88, SUB_DARK, segments=22, metallic=0.62, alpha=0.38 if cutaway else 1.0)
        sc.add_sphere(_xform(1.95, 0.0, 0.0), 0.88, SUB_DARK, metallic=0.62)
        sc.add_cylinder(_xform(-2.15, 0.0, 0.0), _xform(-2.85, 0.0, 0.0), 0.88, 0.20, SUB_DARK, segments=18, metallic=0.62)
        # Propeller blades spinning at stern
        sc.add_gear_3d(_xform(-2.90, 0.0, 0.0), 0.36, 0.14, 5, t * 7.5, BRASS, rot=(0.0, math.pi * 0.5, 0.0), metallic=0.88)

        # Inner crew pressure hull (solid titanium/steel core)
        sc.add_cylinder(_xform(-1.75, 0.0, 0.0), _xform(1.55, 0.0, 0.0), 0.52, 0.52, SUB_INNER, segments=20, metallic=0.82)

        # Main Ballast Tanks (front & rear rings between inner & outer hulls)
        if cutaway:
            for tx in (-1.25, 1.05):
                # Water portion (bottom) + air portion (top)
                w_h = clamp(water_fill)
                if w_h > 0.05:
                    sc.add_box(_xform(tx, -0.68 + 0.30 * w_h, 0.24), (0.85, 0.62 * w_h, 0.42), WATER_BLUE, metallic=0.15, emissive=0.30, alpha=0.88)
                if w_h < 0.95:
                    a_h = 1.0 - w_h
                    sc.add_box(_xform(tx, 0.68 - 0.30 * a_h, 0.24), (0.85, 0.62 * a_h, 0.42), AIR_GOLD if air_blow else CYAN, metallic=0.10, emissive=0.38, alpha=0.72)
                # Top vent valve cap
                vy = 0.95 + (0.20 if vents_open else 0.0)
                sc.add_cylinder(_xform(tx, 0.84, 0.0), _xform(tx, vy, 0.0), 0.16, 0.16, EMERALD if vents_open else STEEL_LIGHT, segments=12, metallic=0.80)
                if vents_open:
                    sc.add_arrow_3d(_xform(tx, 1.05, 0.15), _xform(tx, 1.75, 0.15), CYAN, shaft_r=0.05, head_r=0.13)
                    sc.add_arrow_3d(_xform(tx, -1.55, 0.15), _xform(tx, -0.82, 0.15), WATER_BLUE, shaft_r=0.05, head_r=0.13)
                if air_blow:
                    sc.add_arrow_3d(_xform(tx, -0.78, 0.15), _xform(tx, -1.72, 0.15), WATER_BLUE, shaft_r=0.06, head_r=0.16)

        # 4,500 PSI High-pressure steel air flasks inside central keel
        if cutaway:
            for fx in (-0.35, 0.0, 0.35):
                sc.add_cylinder(_xform(fx, -0.35, 0.35), _xform(fx, 0.22, 0.35), 0.12, 0.12, AIR_GOLD if air_blow else BRASS, segments=12, metallic=0.85, emissive=0.45 if air_blow else 0.0)

        # Conning tower (sail) + tilting hydroplane diving fins
        sc.add_box(_xform(0.25, 1.25, 0.0), (0.95, 0.95, 0.46), SUB_DARK, rot=(0.0, 0.0, pitch), metallic=0.58)
        sc.add_box(_xform(0.25, 1.25, 0.62), (0.55, 0.10, 0.78), STEEL_LIGHT, rot=(0.0, 0.0, pitch + plane_angle), metallic=0.82)
        sc.add_box(_xform(0.25, 1.25, -0.62), (0.55, 0.10, 0.78), STEEL_LIGHT, rot=(0.0, 0.0, pitch + plane_angle), metallic=0.82)

        if bolt_in_tower:
            # BOLT waves cleanly from open conning tower hatch (show_legs=False!)
            add_crash_test_dummy(sc, pos=_xform(0.25, 1.68, 0.0), scale=0.68, yaw=0.35, pose="relief_wave", emotion="relief", t=t, show_legs=False)

    def render_cover_hero(self, img: Image.Image, draw: ImageDraw.ImageDraw, is_cover: bool = True) -> None:
        assert self.palette is not None and self.bg_ocean_bgr is not None
        target_y = 0.92 if is_cover else -0.1
        cam = Camera3D(eye=(0.0, 0.55, 8.2), target=(0.0, target_y, 0.0), fov_deg=42.0)
        sc = Scene3D(cam)
        self._add_submarine_3d(sc, center=(0.0, -0.45, 0.0), pitch=0.24, cutaway=True, water_fill=0.35, air_blow=True, bolt_in_tower=True, t=1.2)
        img.paste(Image.fromarray(cv2.cvtColor(sc.render_to_bgr(self.bg_ocean_bgr), cv2.COLOR_BGR2RGB)))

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
        assert self.palette is not None and self.bg_ocean_bgr is not None
        assert self.bg_deep_bgr is not None and self.bg_studio_bgr is not None and self.bg_alert_bgr is not None
        p = self.palette
        _, scene_key = self.beat_map.get(beat_id, ("ISO_WIDE", "sub_surface_hero"))
        b_idx = self.beat_index.get(beat_id, 0)
        overall_progress = (b_idx + beat_progress) / max(1.0, float(len(self.beat_index)))

        telemetry_cfg: dict[str, tuple[str, str, str, bool, int | None, str | None]] = {
            "sub_surface_hero": ("SURFACE", "DEPTH", "000 FT", False, None, None),
            "bolt_sub_dive_hatch": ("DIVING", "WEIGHT", "20,000 T", False, None, "DOUBLE-HULL DIVE"),
            "ballast_tanks_cutaway": ("CUTAWAY", "TANKS", "EMPTY", True, 1, "MAIN BALLAST TANKS"),
            "buoyancy_air_float": ("BUOYANT", "AIR", "100%", True, 1, "LIGHTER THAN WATER"),
            "vent_valves_flooding": ("FLOODING", "DEPTH", "180 FT", True, 2, "OPEN TOP VENTS"),
            "neutral_buoyancy_cruise": ("NEUTRAL", "DEPTH", "450 FT", False, 2, "WEIGHTLESS HOVER"),
            "hydroplane_wings_pitch": ("STEERING", "DEPTH", "620 FT", True, 3, "DIVING PLANES"),
            "deep_emergency_alarm": ("ALERT!", "DEPTH", "800 FT", False, None, "SCRAM — SURFACE NOW"),
            "high_pressure_air_blow": ("BLOW!", "AIR", "4,500 PSI", True, 4, "EMERGENCY AIR FLASKS"),
            "ballast_water_expulsion": ("PURGING", "DEPTH", "310 FT", True, 4, "ZERO ELECTRICITY"),
            "sub_emergency_breach": ("BREACH!", "DEPTH", "000 FT", False, None, "SAFELY SURFACED"),
            "verdict_cta_card": ("SURFACE", "DEPTH", "000 FT", False, None, None),
        }
        spd_lbl, m_lbl, m_val, is_slow, step_num, plaque_txt = telemetry_cfg.get(
            scene_key, ("SURFACE", "DEPTH", "000 FT", False, None, None)
        )

        bg = self.bg_ocean_bgr
        if scene_key in ("neutral_buoyancy_cruise", "hydroplane_wings_pitch", "ballast_water_expulsion"):
            bg = self.bg_deep_bgr
        elif scene_key == "deep_emergency_alarm":
            bg = self.bg_alert_bgr
        elif scene_key in ("ballast_tanks_cutaway", "buoyancy_air_float", "high_pressure_air_blow", "verdict_cta_card"):
            bg = self.bg_studio_bgr

        cam = Camera3D(eye=(0.3 * math.sin(t * 0.6), 0.5, 7.9), target=(0.0, -0.1, 0.0), fov_deg=42.0)
        sc = Scene3D(cam)

        if scene_key == "sub_surface_hero":
            self._add_submarine_3d(sc, center=(0.0, 0.2 - 0.55 * beat_progress, 0.0), pitch=-0.12 * beat_progress, cutaway=False, bolt_in_tower=True, t=t)
        elif scene_key == "bolt_sub_dive_hatch":
            self._add_submarine_3d(sc, center=(0.0, -0.1 - 0.4 * beat_progress, 0.0), pitch=-0.16, cutaway=True, water_fill=0.15, bolt_in_tower=True, t=t)
        elif scene_key in ("ballast_tanks_cutaway", "buoyancy_air_float"):
            self._add_submarine_3d(sc, center=(0.0, -0.15, 0.0), cutaway=True, water_fill=0.05, t=t)
            if scene_key == "buoyancy_air_float":
                sc.add_arrow_3d((0.0, -1.65, 0.4), (0.0, -0.95, 0.4), EMERALD)
                sc.add_arrow_3d((0.0, 1.55, 0.4), (0.0, 0.95, 0.4), AIR_GOLD)
        elif scene_key == "vent_valves_flooding":
            self._add_submarine_3d(sc, center=(0.0, 0.1 - 0.6 * beat_progress, 0.0), pitch=-0.10, cutaway=True, water_fill=ease_out_cubic(beat_progress), vents_open=True, t=t)
        elif scene_key == "neutral_buoyancy_cruise":
            self._add_submarine_3d(sc, center=(0.0, -0.1 + 0.12 * math.sin(t * 2.0), 0.0), cutaway=True, water_fill=1.0, t=t)
        elif scene_key == "hydroplane_wings_pitch":
            pa = 0.45 * math.sin(beat_progress * math.pi * 1.5)
            self._add_submarine_3d(sc, center=(0.0, -0.1, 0.0), pitch=pa * 0.45, cutaway=False, plane_angle=pa, t=t)
        elif scene_key == "deep_emergency_alarm":
            self._add_submarine_3d(sc, center=(0.0, -0.45, 0.0), pitch=-0.08, cutaway=True, water_fill=1.0, t=t)
        elif scene_key in ("high_pressure_air_blow", "ballast_water_expulsion"):
            wf = max(0.05, 1.0 - 0.90 * ease_out_cubic(beat_progress))
            self._add_submarine_3d(sc, center=(0.0, -0.35 + 0.5 * beat_progress, 0.0), pitch=0.22 * beat_progress, cutaway=True, water_fill=wf, air_blow=True, t=t)
        elif scene_key == "sub_emergency_breach":
            self._add_submarine_3d(sc, center=(0.0, -0.95 + 1.35 * ease_out_cubic(beat_progress), 0.0), pitch=0.38 * (1.0 - 0.4 * beat_progress), cutaway=False, bolt_in_tower=True, t=t)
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

        if scene_key == "high_pressure_air_blow":
            draw_pressure_gauge(draw, 735, 1080, 96, 0.94, "AIR FLASKS", "4,500 PSI", p, self.font_black)
        elif scene_key == "verdict_cta_card":
            draw_diegetic_follow_sign(draw, t, p, self.font_black, self.font_bold, x0=415, y0=605, width=435, height=410)
            draw_cta_buttons(draw, t, p, self.font_black, by=1135)
