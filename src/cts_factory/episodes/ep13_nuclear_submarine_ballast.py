"""Episode 13 (v2): How a 20,000-Ton Sub SINKS On Command — Exploded Double-Hull Layers, Animated Ballast Cross-Section (Top Vents + Bottom Flood Ports), Diving-Plane Flow & 4,500 PSI Emergency Blow."""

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
    draw_diegetic_follow_sign,
    draw_telemetry_speed_bar,
)
from cts_factory.engine.projection import clamp, ease_out_cubic
from cts_factory.engine.renderer3d import Camera3D, Scene3D
from cts_factory.episodes.base import EpisodeScene, register_scene

SUB_DARK = (30, 42, 62)
SUB_MID = (52, 68, 94)
SUB_INNER = (126, 148, 178)
STEEL_LIGHT = (204, 220, 238)
STEEL_DARK = (42, 54, 74)
BRASS = (232, 180, 62)
WATER_BLUE = (24, 152, 238)
WATER_DEEP = (16, 98, 178)
AIR_GOLD = (255, 204, 58)
CYAN = (0, 212, 255)
EMERALD = (46, 229, 139)
DANGER = (255, 46, 76)


def _build_ocean_gradient_bgr(w: int, h: int, deep: bool = False) -> np.ndarray:
    """Clean ocean underwater/surface gradient (zero black floor grid in open water!)."""
    ys = np.linspace(0.0, 1.0, h, dtype=np.float32)[:, None]
    img = np.zeros((h, w, 3), dtype=np.float32)
    if deep:
        img[:, :, 0] = 74.0 - 46.0 * ys
        img[:, :, 1] = 40.0 - 26.0 * ys
        img[:, :, 2] = 16.0 - 10.0 * ys
    else:
        surface = (ys < 0.36).astype(np.float32)
        img[:, :, 0] = surface * (94.0 + 44.0 * ys) + (1.0 - surface) * (110.0 - 66.0 * ys)
        img[:, :, 1] = surface * (56.0 + 32.0 * ys) + (1.0 - surface) * (66.0 - 44.0 * ys)
        img[:, :, 2] = surface * (28.0 + 20.0 * ys) + (1.0 - surface) * (20.0 - 12.0 * ys)
    return np.clip(img, 0, 255).astype(np.uint8)


@register_scene("ep13_nuclear_submarine_ballast")
class NuclearSubmarineBallastScene(EpisodeScene):
    """Articulated 12-beat True 3D Submarine Double-Hull Ballast Tanks, Cross-Section Vents, Diving Planes & 4,500 PSI Blow."""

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

    def _add_ocean_surface_ribbon(self, sc: Scene3D, y_surf: float = 0.85, t: float = 0.0) -> None:
        """Continuous translucent ocean surface wave band + foam shimmer (no rigid sticks)."""
        segs = 10
        for i in range(segs):
            x0 = -3.8 + i * (7.6 / segs)
            x1 = -3.8 + (i + 1) * (7.6 / segs)
            w0 = 0.07 * math.sin(x0 * 1.6 + t * 2.8)
            w1 = 0.07 * math.sin(x1 * 1.6 + t * 2.8)
            sc.add_cylinder((x0, y_surf + w0, -0.4), (x1, y_surf + w1, -0.4), 0.06, 0.06, CYAN, segments=8, metallic=0.1, emissive=0.45, alpha=0.72)

    def _add_submarine_3d(
        self,
        sc: Scene3D,
        center: tuple[float, float, float] = (0.0, 0.0, 0.0),
        pitch: float = 0.0,
        cutaway: bool = True,
        water_fill: float = 0.0,
        plane_angle: float = 0.0,
        bolt_in_tower: bool = False,
        alert_glow: bool = False,
        scale: float = 0.88,
        t: float = 0.0,
    ) -> dict[str, tuple[float, float, float]]:
        """Polished double-hull nuclear submarine strictly framed inside safe width (never clipping propeller!)."""
        cx, cy, cz = center
        cp, sp = math.cos(pitch), math.sin(pitch)
        s = scale

        def _xf(dx: float, dy: float, dz: float = 0.0) -> tuple[float, float, float]:
            px = (dx * cp - dy * sp) * s
            py = (dx * sp + dy * cp) * s
            return (cx + px, cy + py, cz + dz * s)

        # Outer teardrop hull (24 segments) + bow sonar dome + tapered stern + cruciform tail fins
        sc.add_cylinder(_xf(-1.85, 0.0), _xf(1.65, 0.0), 0.78 * s, 0.78 * s, SUB_DARK, segments=24, metallic=0.62, alpha=0.34 if cutaway else 1.0)
        sc.add_sphere(_xf(1.65, 0.0), 0.78 * s, SUB_DARK, metallic=0.62)
        sc.add_cylinder(_xf(-1.85, 0.0), _xf(-2.48, 0.0), 0.78 * s, 0.18 * s, SUB_DARK, segments=20, metallic=0.62)
        # Rudder & stern stabilizers
        sc.add_box(_xf(-2.22, 0.45), (0.48 * s, 0.78 * s, 0.08 * s), SUB_MID, rot=(0.0, 0.0, pitch), metallic=0.55, texture=None)
        sc.add_box(_xf(-2.22, -0.42), (0.44 * s, 0.68 * s, 0.08 * s), SUB_MID, rot=(0.0, 0.0, pitch), metallic=0.55, texture=None)
        # 5-blade brass skew propeller cleanly inside frame
        sc.add_gear_3d(_xf(-2.55, 0.0), 0.34 * s, 0.12 * s, 5, t * 8.0, BRASS, rot=(0.0, math.pi * 0.5, 0.0), metallic=0.88)

        # Inner crew pressure hull + glowing ribs
        sc.add_cylinder(_xf(-1.45, 0.0), _xf(1.30, 0.0), 0.46 * s, 0.46 * s, DANGER if alert_glow else SUB_INNER, segments=22, metallic=0.80, emissive=0.32 if alert_glow else 0.0)
        if cutaway:
            for tx in (-1.05, 0.85):
                w_h = clamp(water_fill)
                if w_h > 0.04:
                    sc.add_box(_xf(tx, -0.62 + 0.28 * w_h, 0.22), (0.76 * s, 0.54 * w_h * s, 0.36 * s), WATER_BLUE, metallic=0.15, emissive=0.25, alpha=0.85, texture=None)
                if w_h < 0.96:
                    a_h = 1.0 - w_h
                    sc.add_box(_xf(tx, 0.62 - 0.28 * a_h, 0.22), (0.76 * s, 0.54 * a_h * s, 0.36 * s), CYAN, metallic=0.10, emissive=0.30, alpha=0.65, texture=None)

        # Sculpted tapered conning sail + bridge slit + periscope mast + tilting diving planes
        sc.add_box(_xf(0.28, 1.05), (0.96 * s, 0.82 * s, 0.40 * s), SUB_DARK, rot=(0.0, 0.0, pitch), metallic=0.58, texture=None)
        sc.add_box(_xf(0.60, 1.18), (0.28 * s, 0.14 * s, 0.42 * s), CYAN, rot=(0.0, 0.0, pitch), metallic=0.85, emissive=0.35, texture=None)
        sc.add_cylinder(_xf(0.45, 1.44), _xf(0.45, 1.92), 0.045 * s, 0.035 * s, STEEL_LIGHT, segments=10, metallic=0.88)
        for sz in (-0.52, 0.52):
            sc.add_box(_xf(0.28, 1.02, sz), (0.58 * s, 0.09 * s, 0.68 * s), STEEL_LIGHT, rot=(0.0, 0.0, pitch + plane_angle), metallic=0.84, texture=None)

        if bolt_in_tower:
            add_crash_test_dummy(sc, pos=_xf(0.18, 1.48, 0.0), scale=0.60 * s, yaw=0.45, pose="relief_wave", emotion="relief", t=t, show_legs=False)

        return {
            "sail": _xf(0.28, 1.15, 0.45),
            "planes": _xf(0.28, 1.02, 0.65),
            "hull": _xf(-0.15, 0.0, 0.48),
            "bow": _xf(1.65, 0.25, 0.0),
        }

    def _add_exploded_sub_layers(self, sc: Scene3D, ex_u: float) -> list[tuple[str, tuple[float, float, float]]]:
        """Vertical exploded view of the submarine's double-hull architecture (plaque = 'WHAT'S INSIDE?')."""
        cx = -0.62
        y_sail = 0.65 + 1.18 * ex_u
        y_vent = 0.35 + 0.62 * ex_u
        y_outer = 0.05 + 0.08 * ex_u
        y_bal = -0.25 - 0.46 * ex_u
        y_inner = -0.55 - 1.00 * ex_u
        y_flask = -0.82 - 1.48 * ex_u

        if ex_u > 0.15:
            for i in range(0, 15, 2):
                ya = y_flask + (y_sail - y_flask) * (i / 15.0)
                yb = y_flask + (y_sail - y_flask) * (min(15, i + 1) / 15.0)
                sc.add_cylinder((cx, ya, -0.05), (cx, yb, -0.05), 0.032, 0.032, CYAN, segments=8, metallic=0.2, emissive=0.5)

        # 1. Conning Sail & Diving Planes
        sc.add_box((cx, y_sail, 0.0), (0.95, 0.48, 0.40), SUB_DARK, metallic=0.58, texture=None)
        sc.add_box((cx, y_sail, 0.42), (0.48, 0.08, 0.44), STEEL_LIGHT, metallic=0.85, texture=None)
        # 2. Top Hydraulic Vent Valves
        for vx in (cx - 0.34, cx + 0.34):
            sc.add_cylinder((vx, y_vent - 0.12, 0.0), (vx, y_vent + 0.14, 0.0), 0.16, 0.16, EMERALD, segments=16, metallic=0.75)
        # 3. Outer Hydrodynamic Hull Shell
        sc.add_cylinder((cx - 0.95, y_outer, 0.0), (cx + 0.95, y_outer, 0.0), 0.34, 0.34, SUB_DARK, segments=22, metallic=0.62, alpha=0.60)
        # 4. Crescent Main Ballast Tanks
        sc.add_box((cx - 0.48, y_bal, 0.0), (0.68, 0.34, 0.46), WATER_BLUE, metallic=0.20, emissive=0.22, alpha=0.85, texture=None)
        sc.add_box((cx + 0.48, y_bal, 0.0), (0.68, 0.34, 0.46), CYAN, metallic=0.20, emissive=0.25, alpha=0.75, texture=None)
        # 5. Titanium Crew Pressure Hull
        sc.add_cylinder((cx - 0.85, y_inner, 0.0), (cx + 0.85, y_inner, 0.0), 0.28, 0.28, SUB_INNER, segments=22, metallic=0.85)
        # 6. 4,500 PSI Compressed-Air Steel Flasks
        for fx in (-0.36, 0.0, 0.36):
            sc.add_cylinder((cx + fx, y_flask - 0.16, 0.0), (cx + fx, y_flask + 0.18, 0.0), 0.12, 0.12, AIR_GOLD, segments=14, metallic=0.85, emissive=0.35)

        return [
            ("DIVING PLANES", (cx + 0.56, y_sail, 0.0)),
            ("TOP VENT VALVES", (cx + 0.52, y_vent, 0.0)),
            ("OUTER HULL", (cx + 0.95, y_outer, 0.0)),
            ("BALLAST TANKS", (cx + 0.84, y_bal, 0.0)),
            ("PRESSURE HULL", (cx + 0.85, y_inner, 0.0)),
            ("4,500 PSI FLASKS", (cx + 0.52, y_flask, 0.0)),
        ]

    def _add_ballast_cross_section(
        self,
        sc: Scene3D,
        water_fill: float,
        vents_open: bool = False,
        air_blow: bool = False,
        show_buoyancy_arrows: bool = False,
        focus: str | None = None,
        t: float = 0.0,
    ) -> dict[str, tuple[float, float, float]]:
        """Crystal-clear FRONT CROSS-SECTION CUTAWAY of the double-hull submarine ring:
        outer hull ring + inner circular crew pressure hull + left/right crescent ballast chambers +
        animated top hydraulic vent valves + open bottom flood ports + 4,500 PSI flasks."""
        R_out = 1.62
        R_in = 0.92
        segs = 32

        # Outer steel hull ring (32 continuous curved wall segments)
        for i in range(segs):
            a0 = i * (2.0 * math.pi / segs)
            a1 = (i + 1) * (2.0 * math.pi / segs)
            # Leave visual gap at top vents & bottom flood ports!
            mid = 0.5 * (a0 + a1)
            if abs(math.sin(mid)) > 0.94 and abs(math.cos(mid)) < 0.32:
                continue
            p0 = (R_out * math.cos(a0), R_out * math.sin(a0), 0.0)
            p1 = (R_out * math.cos(a1), R_out * math.sin(a1), 0.0)
            sc.add_cylinder(p0, p1, 0.11, 0.11, SUB_DARK, segments=10, metallic=0.68)

        # Left & Right crescent ballast chamber fill: water rises from bottom (-1.35) to top (+1.35)
        w_lvl = -1.32 + 2.64 * clamp(water_fill)
        n_slices = 14
        for i in range(n_slices):
            u = (i + 0.5) / n_slices
            sy = -1.30 + 2.60 * u
            if abs(sy) >= R_out - 0.14:
                continue
            xo = math.sqrt(max(0.05, (R_out - 0.11) ** 2 - sy * sy))
            xi = math.sqrt(max(0.0, (R_in + 0.06) ** 2 - sy * sy)) if abs(sy) < R_in else 0.18
            w_slice = max(0.14, xo - xi)
            xc = 0.5 * (xo + xi)
            is_water = sy <= w_lvl
            col = WATER_BLUE if is_water else (AIR_GOLD if air_blow else CYAN)
            em = 0.25 if is_water else (0.48 if air_blow else 0.22)
            for side in (-1.0, 1.0):
                sc.add_box((side * xc, sy, -0.04), (w_slice, 0.17, 0.42), col, metallic=0.12, emissive=em, alpha=0.82 if is_water else 0.55, texture=None)

        # Inner titanium crew pressure hull + steel deck floor + full standing BOLT (never floating without legs!)
        sc.add_cylinder((0.0, 0.0, -0.28), (0.0, 0.0, 0.28), R_in, R_in, SUB_INNER, segments=28, metallic=0.84)
        sc.add_cylinder((0.0, 0.0, 0.24), (0.0, 0.0, 0.31), R_in - 0.10, R_in - 0.10, (18, 28, 44), segments=28, metallic=0.25)
        # Interior steel deck walkway & subtle control console inside the pressure hull
        sc.add_box((0.0, -0.58, 0.32), (1.30, 0.09, 0.28), SUB_INNER, metallic=0.78, texture=None)
        sc.add_box((-0.44, -0.34, 0.28), (0.24, 0.38, 0.14), STEEL_DARK, metallic=0.60, texture=None)
        sc.add_box((-0.44, -0.24, 0.35), (0.18, 0.12, 0.03), CYAN, emissive=0.55, texture=None)
        add_crash_test_dummy(sc, pos=(0.08, -0.02, 0.36), scale=0.43, yaw=0.0, pose="relief_wave" if air_blow else "explain", emotion="relief" if air_blow else "engineer", show_legs=True, ground_shadow=False, t=t)

        # Top hydraulic vent valve cap (visibly lifts open on vents_open!)
        lift = 0.28 if vents_open else 0.0
        sc.add_cylinder((-0.38, R_out - 0.06 + lift, 0.0), (0.38, R_out - 0.06 + lift, 0.0), 0.13, 0.13, EMERALD if vents_open else STEEL_LIGHT, segments=14, metallic=0.80, emissive=0.4 if vents_open else 0.0)
        # Bottom open flood port jaws
        for sx in (-0.42, 0.42):
            sc.add_box((sx, -R_out, 0.0), (0.24, 0.18, 0.44), STEEL_LIGHT, metallic=0.82, texture=None)

        # Animated flow arrows & bubbles
        if vents_open:
            # Air escaping UP out top vent + seawater rushing IN bottom flood port!
            sc.add_arrow_3d((0.0, R_out + 0.10, 0.25), (0.0, R_out + 0.82, 0.25), CYAN, shaft_r=0.065, head_r=0.16)
            sc.add_arrow_3d((0.0, -R_out - 0.66, 0.25), (0.0, -R_out - 0.05, 0.25), WATER_BLUE, shaft_r=0.07, head_r=0.17)
            pulse = (t * 2.5) % 1.0
            for k in range(3):
                by = R_out + 0.15 + 0.68 * ((pulse + k / 3.0) % 1.0)
                sc.add_sphere((0.18 * math.sin(k * 2.1 + t * 4.0), by, 0.32), 0.08, CYAN, emissive=0.55)

        if air_blow:
            # High-pressure 4,500 PSI golden flasks mounted beside the inner hull blasting air into top of ballast tanks!
            for side in (-1.0, 1.0):
                sc.add_cylinder((side * 0.56, 0.55, 0.42), (side * 0.56, 1.02, 0.42), 0.13, 0.13, AIR_GOLD, segments=14, metallic=0.86, emissive=0.65)
                sc.add_arrow_3d((side * 0.62, 0.98, 0.42), (side * 1.18, 0.82, 0.32), AIR_GOLD, shaft_r=0.055, head_r=0.14)
            # Seawater violently blasted DOWN out of the bottom flood port (clamped clear of lower captions!)
            sc.add_arrow_3d((0.0, -R_out + 0.12, 0.25), (0.0, -R_out - 0.64, 0.25), WATER_BLUE, shaft_r=0.08, head_r=0.19)
            pulse = (t * 3.2) % 1.0
            for k in range(3):
                by = -R_out - 0.08 - 0.56 * ((pulse + k / 3.0) % 1.0)
                sc.add_sphere((0.20 * math.sin(k * 2.3 + t * 5.0), by, 0.32), 0.095, WATER_BLUE, emissive=0.45)

        if show_buoyancy_arrows:
            sc.add_arrow_3d((-1.92, -0.75, 0.30), (-1.92, 0.65, 0.30), EMERALD, shaft_r=0.065, head_r=0.16)
            sc.add_arrow_3d((1.92, 0.55, 0.30), (1.92, -0.45, 0.30), AIR_GOLD, shaft_r=0.055, head_r=0.14)

        return {
            "outer": (-R_out, 0.55, 0.10),
            "ballast": (1.28, 0.15, 0.15),
            "inner": (0.0, -0.82, 0.30),
            "vent": (0.0, R_out + 0.55, 0.25),
            "flood": (0.0, -R_out - 0.45, 0.25),
            "flask": (-0.56, 0.88, 0.42),
            "buoy_up": (-1.92, 0.72, 0.30),
            "weight_dn": (1.92, -0.52, 0.30),
        }

    def render_cover_hero(self, img: Image.Image, draw: ImageDraw.ImageDraw, is_cover: bool = True) -> None:
        assert self.palette is not None and self.bg_ocean_bgr is not None
        cam = Camera3D(eye=(0.0, 0.35, 9.2 if is_cover else 8.6), target=(0.0, 0.35 if is_cover else -0.15, 0.0), fov_deg=42.0)
        sc = Scene3D(cam)
        self._add_ocean_surface_ribbon(sc, y_surf=0.20, t=0.8)
        self._add_submarine_3d(sc, center=(0.0, -0.35, 0.0), pitch=0.22, cutaway=True, water_fill=0.25, bolt_in_tower=True, scale=0.82, t=1.2)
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

        # Sprint 1 telemetry cfg: (spd_lbl, m_lbl, m_val, is_slow, hud_status, plaque_status, step_num, plaque_txt)
        telemetry_cfg: dict[str, tuple[str, str, str, bool, str, str, int, str | None]] = {
            "sub_surface_hero": ("SURFACE", "DEPTH", "000 FT", False, "info", "info", 0, None),
            "bolt_sub_dive_hatch": ("1X", "WEIGHT", "20,000 T", False, "info", "info", 0, "WHAT'S INSIDE?"),
            "ballast_tanks_cutaway": ("CUTAWAY", "TANKS", "AIR-FILLED", True, "info", "info", 1, "MAIN BALLAST TANKS"),
            "buoyancy_air_float": ("BUOYANT", "AIR", "100%", True, "info", "safe", 1, "LIGHTER THAN WATER"),
            "vent_valves_flooding": ("FLOODING", "DEPTH", "180 FT", True, "info", "info", 2, "OPEN TOP VENTS"),
            "neutral_buoyancy_cruise": ("NEUTRAL", "DEPTH", "450 FT", False, "info", "info", 2, "WEIGHTLESS HOVER"),
            "hydroplane_wings_pitch": ("STEERING", "DEPTH", "620 FT", True, "info", "info", 3, "DIVING PLANES"),
            "deep_emergency_alarm": ("ALERT!", "DEPTH", "800 FT", False, "danger", "danger", 3, "SCRAM — SURFACE NOW"),
            "high_pressure_air_blow": ("BLOW!", "AIR", "4,500 PSI", True, "info", "attn", 4, "EMERGENCY AIR FLASKS"),
            "ballast_water_expulsion": ("PURGING", "DEPTH", "310 FT", True, "info", "safe", 4, "ZERO ELECTRICITY"),
            "sub_emergency_breach": ("BREACH!", "DEPTH", "000 FT", False, "info", "safe", 4, "SAFELY SURFACED"),
            "verdict_cta_card": ("SURFACE", "DEPTH", "000 FT", False, "safe", "safe", 4, None),
        }
        spd_lbl, m_lbl, m_val, is_slow, hud_status, plaque_status, step_num, plaque_txt = telemetry_cfg.get(
            scene_key, ("SURFACE", "DEPTH", "000 FT", False, "info", "info", 0, None)
        )

        bg = self.bg_ocean_bgr
        if scene_key in ("neutral_buoyancy_cruise", "hydroplane_wings_pitch", "ballast_water_expulsion"):
            bg = self.bg_deep_bgr
        elif scene_key == "deep_emergency_alarm":
            bg = self.bg_alert_bgr
        elif scene_key in ("bolt_sub_dive_hatch", "ballast_tanks_cutaway", "buoyancy_air_float", "high_pressure_air_blow", "verdict_cta_card"):
            bg = self.bg_studio_bgr

        cam = Camera3D(eye=(0.18 * math.sin(t * 0.5), 0.35, 8.8), target=(0.0, -0.15, 0.0), fov_deg=42.0)
        sc = Scene3D(cam)
        anchors: dict[str, tuple[float, float, float]] = {}
        exploded_tags: list[tuple[str, tuple[float, float, float]]] = []

        if scene_key == "sub_surface_hero":
            # Framed lower so BOLT's helmet stays strictly clear of top hook ("SINKS IN SECONDS.") and propeller fits cleanly!
            cam = Camera3D(eye=(0.0, 0.30, 9.2), target=(0.0, 0.25, 0.0), fov_deg=42.0)
            sc = Scene3D(cam)
            self._add_ocean_surface_ribbon(sc, y_surf=0.35, t=t)
            anchors = self._add_submarine_3d(sc, center=(0.0, -0.25 - 0.55 * beat_progress, 0.0), pitch=-0.12 * beat_progress, cutaway=False, bolt_in_tower=True, scale=0.80, t=t)

        elif scene_key == "bolt_sub_dive_hatch":
            # Vertical exploded view of double-hull submarine layers (plaque = "WHAT'S INSIDE?", never "EXPLODED VIEW")
            cam = Camera3D(eye=(0.0, 0.15, 7.9), target=(0.0, -0.30, 0.0), fov_deg=41.0)
            sc = Scene3D(cam)
            sc.add_floor_grid(y_level=-2.65, span=8.0, t=t)
            ex_u = ease_out_cubic(clamp(beat_progress / 0.45))
            exploded_tags = self._add_exploded_sub_layers(sc, ex_u)

        elif scene_key in ("ballast_tanks_cutaway", "buoyancy_air_float"):
            cam = Camera3D(eye=(0.0, 0.10, 6.8), target=(0.0, -0.12, 0.0), fov_deg=41.0)
            sc = Scene3D(cam)
            sc.add_floor_grid(y_level=-2.35, span=8.0, t=t)
            anchors = self._add_ballast_cross_section(sc, water_fill=0.05, show_buoyancy_arrows=(scene_key == "buoyancy_air_float"), t=t)

        elif scene_key == "vent_valves_flooding":
            cam = Camera3D(eye=(0.0, 0.10, 7.1), target=(0.0, -0.10, 0.0), fov_deg=41.0)
            sc = Scene3D(cam)
            anchors = self._add_ballast_cross_section(sc, water_fill=ease_out_cubic(beat_progress), vents_open=True, t=t)

        elif scene_key == "neutral_buoyancy_cruise":
            anchors = self._add_submarine_3d(sc, center=(0.0, -0.15 + 0.14 * math.sin(t * 2.0), 0.0), cutaway=True, water_fill=1.0, scale=0.82, t=t)
            sc.add_arrow_3d((0.0, -1.65, 0.4), (0.0, -0.95, 0.4), EMERALD, shaft_r=0.055, head_r=0.14)
            sc.add_arrow_3d((0.0, 1.55, 0.4), (0.0, 0.85, 0.4), AIR_GOLD, shaft_r=0.055, head_r=0.14)

        elif scene_key == "hydroplane_wings_pitch":
            # Closer 3/4 macro on the sail & tilting diving planes + hydrodynamic water flow streamlines
            cam = Camera3D(eye=(0.45, 0.45, 7.6), target=(0.05, 0.08, 0.0), fov_deg=41.0)
            sc = Scene3D(cam)
            pa = 0.48 * math.sin(beat_progress * math.pi * 1.6)
            anchors = self._add_submarine_3d(sc, center=(0.15, -0.35, 0.0), pitch=pa * 0.42, cutaway=False, plane_angle=pa, scale=0.80, t=t)
            # Animated water flow streamlines deflecting over the tilting diving planes
            for fy in (0.35, 0.72):
                sc.add_arrow_3d((1.65, fy, 0.55), (-0.45, fy - 0.55 * pa, 0.55), CYAN, shaft_r=0.05, head_r=0.13)

        elif scene_key == "deep_emergency_alarm":
            anchors = self._add_submarine_3d(sc, center=(0.0, -0.35, 0.0), pitch=-0.08, cutaway=True, water_fill=1.0, alert_glow=True, scale=0.82, t=t)

        elif scene_key in ("high_pressure_air_blow", "ballast_water_expulsion"):
            cam = Camera3D(eye=(0.0, 0.10, 7.1), target=(0.0, -0.10, 0.0), fov_deg=41.0)
            sc = Scene3D(cam)
            if scene_key == "high_pressure_air_blow":
                sc.add_floor_grid(y_level=-2.45, span=8.0, t=t)
                wf = 1.0 - 0.48 * ease_out_cubic(beat_progress)
            else:
                wf = max(0.04, 0.52 - 0.48 * ease_out_cubic(beat_progress))
            anchors = self._add_ballast_cross_section(sc, water_fill=wf, air_blow=True, t=t)

        elif scene_key == "sub_emergency_breach":
            cam = Camera3D(eye=(0.0, 0.25, 9.0), target=(0.0, 0.0, 0.0), fov_deg=42.0)
            sc = Scene3D(cam)
            self._add_ocean_surface_ribbon(sc, y_surf=0.35, t=t)
            bu = ease_out_cubic(beat_progress)
            anchors = self._add_submarine_3d(sc, center=(0.0, -0.95 + 1.25 * bu, 0.0), pitch=0.36 * (1.0 - 0.45 * bu), cutaway=False, bolt_in_tower=True, scale=0.80, t=t)

        elif scene_key == "verdict_cta_card":
            cam = Camera3D(eye=(0.0, 0.35, 7.8), target=(0.0, -0.50, 0.0), fov_deg=42.0)
            sc = Scene3D(cam)
            sc.add_floor_grid(y_level=-2.45, span=8.0, t=t)
            add_crash_test_dummy(sc, pos=(-1.62, -1.40, 0.5), scale=0.88, yaw=0.42, pose="relief_wave", emotion="relief", t=t)

        bgr = sc.render_to_bgr(bg)
        img.paste(Image.fromarray(cv2.cvtColor(bgr, cv2.COLOR_BGR2RGB)))

        # --- Anchored 2D labels (fixed non-overlapping Y lanes, strictly x <= 852) ---
        if scene_key == "bolt_sub_dive_hatch" and beat_progress >= 0.34:
            for ti, (tname, pt3) in enumerate(exploded_tags):
                if beat_progress < 0.34 + 0.06 * ti:
                    continue
                tu, tv, _, _ = cam.project_point(pt3)
                draw_anchored_label(draw, tname, 675, int(tv), CYAN, self.font_black, size=30, anchor_pt=(int(tu), int(tv)))

        elif scene_key == "ballast_tanks_cutaway":
            ou, ov, _, _ = cam.project_point(anchors["outer"])
            bu, bv, _, _ = cam.project_point(anchors["ballast"])
            iu, iv, _, _ = cam.project_point(anchors["inner"])
            draw_anchored_label(draw, "OUTER HULL", 215, 515, STEEL_LIGHT, self.font_black, size=30, anchor_pt=(int(ou), int(ov)))
            draw_anchored_label(draw, "MAIN BALLAST TANKS", 665, 515, CYAN, self.font_black, size=30, anchor_pt=(int(bu), int(bv)))
            draw_anchored_label(draw, "CREW PRESSURE HULL", 455, 1265, SUB_INNER, self.font_black, size=32, anchor_pt=(int(iu), int(iv)))

        elif scene_key == "buoyancy_air_float":
            bu, bv, _, _ = cam.project_point(anchors["buoy_up"])
            wu, wv, _, _ = cam.project_point(anchors["weight_dn"])
            draw_anchored_label(draw, "BUOYANCY (UP)", 230, 515, EMERALD, self.font_black, size=32, anchor_pt=(int(bu), int(bv)))
            draw_anchored_label(draw, "WEIGHT (DOWN)", 695, 515, AIR_GOLD, self.font_black, size=32, anchor_pt=(int(wu), int(wv)))
            draw_anchored_label(draw, "AIR IN TANKS = FLOATS", 455, 1265, EMERALD, self.font_black, size=32)

        elif scene_key == "vent_valves_flooding":
            vu, vv, _, _ = cam.project_point(anchors["vent"])
            fu, fv, _, _ = cam.project_point(anchors["flood"])
            draw_anchored_label(draw, "AIR ESCAPES UP", 240, 485, CYAN, self.font_black, size=32, anchor_pt=(int(vu), int(vv)))
            draw_anchored_label(draw, "SEAWATER FLOODS IN", 720, 1295, WATER_BLUE, self.font_black, size=28, anchor_pt=(int(fu), int(fv)))

        elif scene_key == "neutral_buoyancy_cruise":
            wu, wv, _, _ = cam.project_point((0.0, 1.25, 0.4))
            bu, bv, _, _ = cam.project_point((0.0, -1.30, 0.4))
            draw_anchored_label(draw, "WEIGHT = BUOYANCY", 455, 515, AIR_GOLD, self.font_black, size=32, anchor_pt=(int(wu), int(wv)))
            draw_anchored_label(draw, "NEUTRAL HOVER", 455, 1245, EMERALD, self.font_black, size=32, anchor_pt=(int(bu), int(bv)))

        elif scene_key == "hydroplane_wings_pitch":
            pu, pv, _, _ = cam.project_point(anchors["planes"])
            draw_anchored_label(draw, "TILTING DIVING PLANES", 320, 515, STEEL_LIGHT, self.font_black, size=32, anchor_pt=(int(pu), int(pv)))
            draw_anchored_label(draw, "WATER FLOW", 715, 595, CYAN, self.font_black, size=30)

        elif scene_key == "deep_emergency_alarm":
            draw_anchored_label(draw, "REACTOR SCRAM AT 800 FT", 455, 520, DANGER, self.font_black, size=34)

        elif scene_key == "high_pressure_air_blow":
            fu, fv, _, _ = cam.project_point(anchors["flask"])
            fl_u, fl_v, _, _ = cam.project_point(anchors["flood"])
            draw_anchored_label(draw, "4,500 PSI AIR FLASKS", 265, 485, AIR_GOLD, self.font_black, size=32, anchor_pt=(int(fu), int(fv)))
            draw_anchored_label(draw, "WATER BLASTED OUT", 720, 1295, WATER_BLUE, self.font_black, size=28, anchor_pt=(int(fl_u), int(fl_v)))

        elif scene_key == "ballast_water_expulsion":
            fl_u, fl_v, _, _ = cam.project_point(anchors["flood"])
            draw_anchored_label(draw, "100% PNEUMATIC — ZERO ELECTRIC PUMP", 455, 485, EMERALD, self.font_black, size=30)
            draw_anchored_label(draw, "FLOOD PORTS PURGING", 720, 1295, WATER_BLUE, self.font_black, size=28, anchor_pt=(int(fl_u), int(fl_v)))

        elif scene_key == "sub_emergency_breach" and beat_progress >= 0.30:
            draw_anchored_label(draw, "EMERGENCY BREACH: SAFE!", 455, 505, EMERALD, self.font_black, size=34)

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
                total_steps=4,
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

        if scene_key == "verdict_cta_card":
            draw_diegetic_follow_sign(draw, t, p, self.font_black, self.font_bold, x0=380, y0=415, width=470, height=465)
            draw_comment_prompt_card(
                draw,
                question="RIDE AN EMERGENCY BLOW?",
                palette=p,
                font_black=self.font_black,
                font_bold=self.font_bold,
                y0=945,
                prompt="ANSWER IN THE COMMENTS",
                x0=365,
                x1=852,
            )
