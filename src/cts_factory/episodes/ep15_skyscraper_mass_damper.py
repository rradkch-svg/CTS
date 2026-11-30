"""Episode 15 (v2): The 730-Ton Steel Ball SAVING This Tower — True 41 Welded Steel Plates, Anchored 8-Cable TMD Chamber, Exploded Assembly, Animated Hydraulic Oil Piston Orifice Cutaway & Exact 0-Watt Bar."""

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
)
from cts_factory.engine.projection import clamp, ease_out_cubic
from cts_factory.engine.renderer3d import Camera3D, Scene3D
from cts_factory.episodes.base import EpisodeScene, register_scene

TMD_GOLD = (240, 190, 56)
TMD_GOLD_DEEP = (194, 144, 34)
TOWER_JADE = (44, 122, 134)
STEEL_DARK = (40, 52, 72)
STEEL_MID = (92, 110, 136)
STEEL_LIGHT = (202, 218, 236)
CABLE_STEEL = (170, 186, 208)
OIL_AMBER = (244, 168, 42)
HEAT_ORANGE = (255, 92, 34)
CYAN = (0, 212, 255)
EMERALD = (46, 229, 139)
DANGER = (255, 46, 76)
AMBER = (255, 176, 32)


@register_scene("ep15_skyscraper_mass_damper")
class SkyscraperMassDamperScene(EpisodeScene):
    """Articulated 12-beat True 3D 730-Ton Tuned Mass Damper: Exact 41 Plates, Exploded TMD, Counter-Phase Inertia & Oil Orifice Cutaway."""

    slug = "ep15_skyscraper_mass_damper"
    episode_id = "ep15"

    def __init__(self) -> None:
        self.brand: BrandConfig | None = None
        self.script: EpisodeScript | None = None
        self.palette: Palette | None = None
        self.bg_studio_bgr: np.ndarray | None = None
        self.bg_storm_bgr: np.ndarray | None = None
        self.bg_blackout_bgr: np.ndarray | None = None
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
            np.array(build_stage_background(w, h, self.palette, spot_color=self.palette.amber)),
            cv2.COLOR_RGB2BGR,
        )
        self.bg_storm_bgr = cv2.cvtColor(
            np.array(build_stage_background(w, h, self.palette, spot_color=self.palette.cyan)),
            cv2.COLOR_RGB2BGR,
        )
        self.bg_blackout_bgr = cv2.cvtColor(
            np.array(build_stage_background(w, h, self.palette, spot_color=self.palette.emerald)),
            cv2.COLOR_RGB2BGR,
        )
        self.font_black = str(brand.visual_style.resolve_font_path("primary"))
        self.font_bold = str(brand.visual_style.resolve_font_path("secondary"))
        self.beat_map = {b.id: (b.camera_preset, b.scene_key) for b in script.beats}
        self.beat_index = {b.id: idx for idx, b in enumerate(script.beats)}

    def _add_tmd_chamber_3d(
        self,
        sc: Scene3D,
        tower_sway: float = 0.0,
        ball_offset: float = 0.0,
        show_cables: bool = True,
        show_pistons: bool = True,
        heat_glow: float = 0.0,
        plates_explode: float = 0.0,
    ) -> dict[str, tuple[float, float, float]]:
        """Floors 87-92 cutaway skyscraper core with properly anchored 8 steel cables, exact 41-plate option & 8 hydraulic pistons."""
        top_y = 2.02
        bot_y = -1.92
        for sx in (-1.92, 1.92):
            for sz in (-1.30, 1.30):
                sc.add_cylinder(
                    (sx + tower_sway * 0.35, bot_y, sz),
                    (sx + tower_sway, top_y, sz),
                    0.12,
                    0.12,
                    STEEL_DARK,
                    segments=12,
                    metallic=0.72,
                )
        # Floor 92 upper anchor ceiling + heavy circular cable anchor ring + Floor 87 deck
        sc.add_box((tower_sway, top_y, 0.0), (4.25, 0.24, 2.85), STEEL_DARK, metallic=0.65, texture=None)
        sc.add_cylinder((tower_sway, top_y - 0.22, 0.0), (tower_sway, top_y - 0.02, 0.0), 0.78, 0.84, STEEL_MID, segments=22, metallic=0.82)
        sc.add_box((tower_sway * 0.35, bot_y, 0.0), (4.25, 0.24, 2.85), STEEL_DARK, metallic=0.65, texture=None)
        # Jade-tinted curtain wall back glass
        sc.add_box((tower_sway * 0.65, 0.05, -1.38), (4.05, 3.85, 0.10), TOWER_JADE, metallic=0.32, alpha=0.40, texture=None)

        anchor_x = tower_sway
        bx = anchor_x + ball_offset
        by = -0.22 + 0.14 * (ball_offset ** 2)

        # 8 Heavy steel suspension cables anchored cleanly INTO the Floor 92 ceiling collar -> cradle ring (zero floating ends!)
        if show_cables:
            for k in range(8):
                ang = (k / 8.0) * math.tau + 0.22
                ax = anchor_x + 0.62 * math.cos(ang)
                az = 0.62 * math.sin(ang)
                cx = bx + 0.90 * math.cos(ang)
                cz = 0.90 * math.sin(ang)
                sc.add_cylinder((ax, top_y - 0.10, az), (cx, by + 0.04, cz), 0.042, 0.042, CABLE_STEEL, segments=8, metallic=0.88)

        # 730-Ton Golden Sphere — EXACTLY 41 welded circular steel plates forming a true 1:1 spherical profile (L1/L2 exact count!)
        if plates_explode > 0.01:
            n_plates = 41
            sphere_r = 1.00
            for i in range(n_plates):
                u = (i / (n_plates - 1)) * 2.0 - 1.0  # -1..+1
                rad = sphere_r * math.sqrt(max(0.04, 1.0 - (u * 0.975) ** 2))
                py = by + u * (sphere_r * 0.96 + 0.42 * plates_explode)
                col = TMD_GOLD if i % 2 == 0 else TMD_GOLD_DEEP
                sc.add_cylinder((bx, py - 0.022, 0.0), (bx, py + 0.022, 0.0), rad, rad, col, segments=24, metallic=0.86)
        else:
            sc.add_sphere((bx, by, 0.0), 0.95, TMD_GOLD, metallic=0.88)
            # Sleek contoured steel cradle band hugging the equator cleanly
            sc.add_cylinder((bx, by - 0.055, 0.0), (bx, by + 0.055, 0.0), 0.985, 0.985, STEEL_LIGHT, segments=26, metallic=0.86)
            sc.add_cylinder((bx, by + 0.42, 0.0), (bx, by + 0.45, 0.0), 0.87, 0.87, TMD_GOLD_DEEP, segments=22, metallic=0.85)
            sc.add_cylinder((bx, by - 0.45, 0.0), (bx, by - 0.42, 0.0), 0.87, 0.87, TMD_GOLD_DEEP, segments=22, metallic=0.85)

        # 8 Angled Hydraulic Viscous Oil Damper Pistons mounted firmly to Floor 87 floor brackets & sphere base
        if show_pistons:
            for k in range(8):
                ang = (k / 8.0) * math.tau + 0.39
                fx = tower_sway * 0.35 + 1.52 * math.cos(ang)
                fz = 1.18 * math.sin(ang)
                px = bx + 0.56 * math.cos(ang)
                pz = 0.56 * math.sin(ang)
                mx = 0.52 * fx + 0.48 * px
                my = 0.52 * (bot_y + 0.12) + 0.48 * (by - 0.72)
                mz = 0.52 * fz + 0.48 * pz
                cyl_col = HEAT_ORANGE if heat_glow > 0.35 else (68, 86, 114)
                sc.add_cylinder((fx, bot_y + 0.08, fz), (mx, my, mz), 0.11, 0.11, cyl_col, segments=12, metallic=0.68, emissive=0.52 * heat_glow)
                sc.add_cylinder((mx, my, mz), (px, by - 0.72, pz), 0.052, 0.052, STEEL_LIGHT, segments=10, metallic=0.92)

        return {
            "anchor": (anchor_x, top_y - 0.15, 0.40),
            "cables": (bx + 0.78, 0.95, 0.40),
            "sphere": (bx, by, 0.95),
            "pistons": (bx + 1.05, -1.35, 0.60),
        }

    def _add_exploded_tmd_vertical(self, sc: Scene3D, ex_u: float) -> list[tuple[str, tuple[float, float, float]]]:
        """Vertical exploded view of the 730-ton TMD suspension system (Floors 92 -> 87, never labeled 'EXPLODED VIEW')."""
        cx = -0.62
        y_top = 0.65 + 1.12 * ex_u
        y_cab = 0.30 + 0.52 * ex_u
        y_sph = -0.05 - 0.05 * ex_u
        y_ring = -0.40 - 0.62 * ex_u
        y_pis = -0.78 - 1.18 * ex_u

        if ex_u > 0.15:
            for i in range(0, 15, 2):
                ya = y_pis + (y_top - y_pis) * (i / 15.0)
                yb = y_pis + (y_top - y_pis) * (min(15, i + 1) / 15.0)
                sc.add_cylinder((cx, ya, -0.05), (cx, yb, -0.05), 0.032, 0.032, CYAN, segments=8, emissive=0.5)

        # 1. Floor 92 Ceiling Anchor Collar
        sc.add_cylinder((cx, y_top - 0.12, 0.0), (cx, y_top + 0.12, 0.0), 0.66, 0.72, STEEL_MID, segments=22, metallic=0.82)
        # 2. 8 Steel Suspension Cables bundle
        for k in range(8):
            ang = (k / 8.0) * math.tau
            sc.add_cylinder((cx + 0.44 * math.cos(ang), y_cab + 0.24, 0.44 * math.sin(ang)), (cx + 0.54 * math.cos(ang), y_cab - 0.24, 0.54 * math.sin(ang)), 0.035, 0.035, CABLE_STEEL, segments=8, metallic=0.88)
        # 3. 730-Ton Golden Steel Sphere
        sc.add_sphere((cx, y_sph, 0.0), 0.54, TMD_GOLD, metallic=0.88)
        # 4. Equatorial Steel Cradle Ring
        sc.add_cylinder((cx, y_ring - 0.07, 0.0), (cx, y_ring + 0.07, 0.0), 0.66, 0.66, STEEL_LIGHT, segments=24, metallic=0.86)
        # 5. 8 Hydraulic Oil Pistons
        for k in range(8):
            ang = (k / 8.0) * math.tau
            sc.add_cylinder((cx + 0.36 * math.cos(ang), y_pis + 0.16, 0.36 * math.sin(ang)), (cx + 0.72 * math.cos(ang), y_pis - 0.18, 0.72 * math.sin(ang)), 0.065, 0.065, HEAT_ORANGE, segments=10, metallic=0.72, emissive=0.25)

        return [
            ("FL 92 ANCHOR", (cx + 0.70, y_top, 0.0)),
            ("8 STEEL CABLES", (cx + 0.56, y_cab, 0.0)),
            ("730-TON SPHERE", (cx + 0.54, y_sph, 0.0)),
            ("CRADLE RING", (cx + 0.66, y_ring, 0.0)),
            ("8 OIL DAMPERS", (cx + 0.70, y_pis, 0.0)),
        ]

    def _add_hydraulic_piston_closeup(self, sc: Scene3D, t: float) -> dict[str, tuple[float, float, float]]:
        """Animated cutaway close-up of ONE hydraulic oil damper piston squeezing thick oil through narrow orifices -> heat!"""
        stroke = 0.62 * math.sin(t * 2.8)
        vel = abs(math.cos(t * 2.8))
        # Outer translucent steel hydraulic cylinder barrel + solid endcaps
        sc.add_cylinder((-1.75, 0.0, 0.0), (-1.52, 0.0, 0.0), 0.92, 0.92, STEEL_DARK, segments=26, metallic=0.80)
        sc.add_cylinder((-1.52, 0.0, 0.0), (1.42, 0.0, 0.0), 0.88, 0.88, STEEL_MID, segments=26, metallic=0.75, alpha=0.30)
        sc.add_cylinder((1.42, 0.0, 0.0), (1.65, 0.0, 0.0), 0.92, 0.92, STEEL_DARK, segments=26, metallic=0.80)

        # Left & right hydraulic oil chambers (warm amber turns glowing heat-orange as oil squeezes through orifices!)
        p_x = stroke
        oil_hot = tuple(int(a + (b - a) * (0.35 + 0.65 * vel)) for a, b in zip(OIL_AMBER, HEAT_ORANGE))
        if p_x - (-1.50) > 0.15:
            sc.add_cylinder((-1.50, 0.0, 0.0), (p_x - 0.16, 0.0, 0.0), 0.74, 0.74, oil_hot if stroke < 0 else OIL_AMBER, segments=22, metallic=0.15, emissive=0.45 * vel if stroke < 0 else 0.18, alpha=0.68)
        if 1.40 - p_x > 0.15:
            sc.add_cylinder((p_x + 0.16, 0.0, 0.0), (1.40, 0.0, 0.0), 0.74, 0.74, oil_hot if stroke >= 0 else OIL_AMBER, segments=22, metallic=0.15, emissive=0.45 * vel if stroke >= 0 else 0.18, alpha=0.68)

        # Piston rod (connected to 730-ton sphere on right) + perforated steel piston head with 2 dark narrow ORIFICE HOLES!
        sc.add_cylinder((p_x, 0.0, 0.0), (2.35, 0.0, 0.0), 0.18, 0.18, STEEL_LIGHT, segments=16, metallic=0.92)
        sc.add_cylinder((p_x - 0.16, 0.0, 0.0), (p_x + 0.16, 0.0, 0.0), 0.78, 0.78, STEEL_LIGHT, segments=26, metallic=0.88)
        for oy in (-0.42, 0.42):
            sc.add_cylinder((p_x - 0.18, oy, 0.36), (p_x + 0.18, oy, 0.36), 0.11, 0.11, (14, 20, 34), segments=12, metallic=0.1)
            # Jet of hot oil squeezing through the narrow orifice opposite the stroke direction!
            dir_s = -1.0 if math.cos(t * 2.8) > 0 else 1.0
            sc.add_arrow_3d((p_x, oy, 0.42), (p_x + dir_s * 0.78, oy, 0.42), HEAT_ORANGE, shaft_r=0.055, head_r=0.14)

        # Rising thermal heat shimmer waves above cylinder barrel
        for hx in (-0.65, 0.0, 0.65):
            hy_off = 0.22 * ((t * 1.8 + abs(hx)) % 1.0)
            sc.add_arrow_3d((hx, 0.96 + hy_off, 0.15), (hx, 1.48 + hy_off, 0.15), HEAT_ORANGE, shaft_r=0.045, head_r=0.12)

        return {
            "orifice": (p_x, 0.42, 0.42),
            "oil": (-0.95, -0.35, 0.45),
            "rod": (1.95, 0.0, 0.18),
            "heat": (0.0, 1.45, 0.15),
        }

    def _add_exterior_tower_3d(
        self,
        sc: Scene3D,
        base_x: float = 0.0,
        sway_top: float = 0.0,
        cracked: bool = False,
        show_internal_ball: bool = False,
        ball_lag: float = 0.0,
    ) -> None:
        """Taipei 101-style tiered pagoda skyscraper exterior swaying in typhoon wind."""
        tiers = 6
        for i in range(tiers):
            u = i / float(tiers - 1)
            y0 = -2.15 + i * 0.74
            x_off = base_x + sway_top * (u ** 1.6)
            w = 1.32 - 0.12 * i
            col = DANGER if (cracked and i in (2, 3)) else TOWER_JADE
            sc.add_box((x_off, y0, 0.0), (w, 0.64, w * 0.82), col, rot=(0.0, 0.0, -sway_top * 0.14 * u), metallic=0.44, alpha=0.52 if (show_internal_ball and i >= 4) else 0.94, texture=None)
            if cracked and i == 3:
                sc.add_box((x_off + 0.35, y0, 0.50), (0.65, 0.10, 0.12), DANGER, rot=(0.0, 0.0, 0.45), emissive=0.85, texture=None)
        sc.add_cylinder((base_x + sway_top, 2.02, 0.0), (base_x + sway_top * 1.15, 2.75, 0.0), 0.08, 0.02, STEEL_LIGHT, segments=12, metallic=0.90)
        if show_internal_ball:
            sc.add_sphere((base_x + sway_top * 0.85 + ball_lag, 1.32, 0.15), 0.32, TMD_GOLD, metallic=0.90, emissive=0.25)

    def render_cover_hero(self, img: Image.Image, draw: ImageDraw.ImageDraw, is_cover: bool = True) -> None:
        assert self.palette is not None and self.bg_studio_bgr is not None
        # Dedicated 1:1 safe-crop framing: entire TMD chamber strictly clear of top headline (y<=636) and bottom pill (y>=1424)
        cam = Camera3D(eye=(0.0, 0.20, 10.6 if is_cover else 8.2), target=(0.0, 0.52 if is_cover else -0.1, 0.0), fov_deg=42.0)
        sc = Scene3D(cam)
        self._add_tmd_chamber_3d(sc, tower_sway=0.24, ball_offset=-0.38, show_cables=True, show_pistons=True, heat_glow=0.55)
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
        assert self.bg_storm_bgr is not None and self.bg_blackout_bgr is not None
        p = self.palette
        _, scene_key = self.beat_map.get(beat_id, ("ISO_WIDE", "tmd_sphere_hero"))
        b_idx = self.beat_index.get(beat_id, 0)
        overall_progress = (b_idx + beat_progress) / max(1.0, float(len(self.beat_index)))

        # Sprint 1 telemetry cfg: (spd_lbl, m_lbl, m_val, is_slow, hud_status, plaque_status, step_num, plaque_txt)
        telemetry_cfg: dict[str, tuple[str, str, str, bool, str, str, int, str | None]] = {
            "tmd_sphere_hero": ("1,000 FT", "MASS", "730 TONS", False, "info", "info", 0, None),
            "bolt_tower_typhoon_sway": ("TYPHOON", "WIND", "130 MPH", False, "info", "danger", 0, "SUPERTALL SWAY"),
            "brittle_vs_flexible_tower": ("COMPARE", "RISK", "BRITTLE", True, "danger", "danger", 1, "STIFF TOWERS SNAP"),
            "sphere_41_plates_stack": ("ASSEMBLY", "PLATES", "41 STEEL", True, "info", "info", 2, "41 WELDED PLATES"),
            "eight_cables_suspension": ("FLOORS", "CABLES", "8 STEEL", False, "info", "info", 2, "WHAT'S INSIDE?"),
            "pendulum_tuning_arc": ("TUNED", "SWING", "MATCHED", True, "info", "info", 3, "NATURAL FREQUENCY"),
            "counter_phase_swing": ("0.25X", "PHASE", "180 DEG", True, "info", "attn", 3, "INERTIA COUNTER-SWING"),
            "hydraulic_dampers_heat": ("0.25X", "DAMPERS", "8 OIL", True, "info", "attn", 4, "SWAY -> HEAT"),
            "blackout_passive_damper": ("BLACKOUT", "POWER", "0 WATTS", False, "info", "safe", 4, "100% PASSIVE FAIL-SAFE"),
            "sway_comparison_bars": ("RESULT", "SWAY", "-40%", False, "info", "safe", 4, "40% LESS SWAY"),
            "bolt_steady_deck_finish": ("FLOOR 88", "SWAY", "STEADY", False, "safe", "safe", 4, "ROCK STEADY SKY"),
            "verdict_cta_card": ("FLOOR 88", "MASS", "730 TONS", False, "safe", "safe", 4, None),
        }
        spd_lbl, m_lbl, m_val, is_slow, hud_status, plaque_status, step_num, plaque_txt = telemetry_cfg.get(
            scene_key, ("FLOOR 88", "MASS", "730 TONS", False, "info", "info", 0, None)
        )

        bg = self.bg_studio_bgr
        if scene_key in ("bolt_tower_typhoon_sway", "brittle_vs_flexible_tower", "counter_phase_swing"):
            bg = self.bg_storm_bgr
        elif scene_key in ("blackout_passive_damper", "bolt_steady_deck_finish", "verdict_cta_card"):
            bg = self.bg_blackout_bgr

        cam = Camera3D(eye=(0.24 * math.sin(t * 0.55), 0.30, 8.2), target=(0.0, -0.10, 0.0), fov_deg=42.0)
        sc = Scene3D(cam)
        anchors: dict[str, tuple[float, float, float]] = {}
        exploded_tags: list[tuple[str, tuple[float, float, float]]] = []

        if scene_key == "tmd_sphere_hero":
            cam = Camera3D(eye=(0.0, 0.25, 8.8), target=(0.0, 0.15, 0.0), fov_deg=42.0)
            sc = Scene3D(cam)
            sw = 0.22 * math.sin(t * 2.2)
            anchors = self._add_tmd_chamber_3d(sc, tower_sway=sw, ball_offset=-sw * 1.45, heat_glow=0.30)

        elif scene_key == "bolt_tower_typhoon_sway":
            sw = 0.58 * math.sin(t * 3.6)
            self._add_exterior_tower_3d(sc, base_x=-0.55, sway_top=sw, show_internal_ball=True, ball_lag=-sw * 0.6)
            for wy in (-0.6, 0.3, 1.1):
                sc.add_arrow_3d((-2.35, wy, 0.5), (-1.15, wy, 0.5), CYAN, shaft_r=0.05, head_r=0.14)
            add_crash_test_dummy(sc, pos=(1.35 + 0.14 * sw, -1.25, 0.55), scale=0.82, yaw=-0.38, pose="panic_freefall", emotion="shock", t=t)

        elif scene_key == "brittle_vs_flexible_tower":
            self._add_exterior_tower_3d(sc, base_x=-1.35, sway_top=0.10, cracked=True, show_internal_ball=False)
            sw = 0.38 * math.sin(t * 3.0)
            self._add_exterior_tower_3d(sc, base_x=1.35, sway_top=sw, cracked=False, show_internal_ball=True, ball_lag=-sw * 0.65)

        elif scene_key == "sphere_41_plates_stack":
            # Exact 41 circular golden steel plates stacking and welding cleanly into a round 18-ft sphere!
            exp = max(0.02, 0.65 * (1.0 - ease_out_cubic(clamp(beat_progress / 0.72))))
            anchors = self._add_tmd_chamber_3d(sc, tower_sway=0.0, ball_offset=0.0, show_cables=False, show_pistons=False, plates_explode=exp)

        elif scene_key == "eight_cables_suspension":
            # Vertical exploded view of the TMD suspension system (plaque = "WHAT'S INSIDE?", never "EXPLODED VIEW")
            cam = Camera3D(eye=(0.0, 0.15, 7.8), target=(0.0, -0.25, 0.0), fov_deg=41.0)
            sc = Scene3D(cam)
            sc.add_floor_grid(y_level=-2.55, span=8.0, t=t)
            ex_u = ease_out_cubic(clamp(beat_progress / 0.45))
            exploded_tags = self._add_exploded_tmd_vertical(sc, ex_u)

        elif scene_key == "pendulum_tuning_arc":
            ang = 0.62 * math.sin(t * 2.5)
            anchors = self._add_tmd_chamber_3d(sc, tower_sway=0.20 * math.sin(t * 2.5), ball_offset=-ang, show_cables=True, show_pistons=True)
            sc.add_arrow_3d((-1.05, -1.20, 1.05), (1.05, -1.20, 1.05), CYAN, shaft_r=0.05, head_r=0.13)

        elif scene_key == "counter_phase_swing":
            phase = math.sin(t * 2.8)
            tw = 0.44 * phase
            bo = -0.78 * phase
            anchors = self._add_tmd_chamber_3d(sc, tower_sway=tw, ball_offset=bo, show_cables=True, show_pistons=True, heat_glow=0.45)
            sc.add_arrow_3d((-2.25, 1.25, 0.75), (-0.85, 1.25, 0.75), CYAN, shaft_r=0.06, head_r=0.16)
            sc.add_arrow_3d((0.82, -0.22, 1.15), (-0.82, -0.22, 1.15), AMBER, shaft_r=0.07, head_r=0.18)

        elif scene_key == "hydraulic_dampers_heat":
            # Brand-new animated cutaway close-up of ONE hydraulic oil piston forcing oil through narrow orifices -> heat!
            cam = Camera3D(eye=(0.15, 0.35, 6.4), target=(0.15, -0.05, 0.0), fov_deg=41.0)
            sc = Scene3D(cam)
            sc.add_floor_grid(y_level=-2.25, span=8.0, t=t)
            anchors = self._add_hydraulic_piston_closeup(sc, t)

        elif scene_key == "blackout_passive_damper":
            phase = math.sin(t * 2.5)
            anchors = self._add_tmd_chamber_3d(sc, tower_sway=0.32 * phase, ball_offset=-0.58 * phase, show_cables=True, show_pistons=True, heat_glow=0.62)

        elif scene_key == "sway_comparison_bars":
            # Frame TMD chamber strictly in upper half so comparison bars sit cleanly below (ZERO overlap!)
            cam = Camera3D(eye=(0.0, 0.25, 9.4), target=(0.0, -1.30, 0.0), fov_deg=42.0)
            sc = Scene3D(cam)
            anchors = self._add_tmd_chamber_3d(sc, tower_sway=0.14 * math.sin(t * 2.4), ball_offset=-0.32 * math.sin(t * 2.4), show_cables=True, show_pistons=True, heat_glow=0.35)

        elif scene_key == "bolt_steady_deck_finish":
            anchors = self._add_tmd_chamber_3d(sc, tower_sway=0.04 * math.sin(t * 2.0), ball_offset=-0.10 * math.sin(t * 2.0), show_cables=True, show_pistons=True, heat_glow=0.22)
            add_crash_test_dummy(sc, pos=(-1.28, -0.82, 0.85), scale=0.80, yaw=0.45, pose="relief_wave", emotion="relief", t=t)
            # Steady coffee mug resting on Floor 88 observation deck beside BOLT
            sc.add_cylinder((-0.62, -1.80, 0.95), (-0.62, -1.52, 0.95), 0.11, 0.11, (242, 246, 250), segments=14, metallic=0.25)
            sc.add_cylinder((-0.62, -1.55, 0.95), (-0.62, -1.51, 0.95), 0.09, 0.09, (92, 54, 28), segments=14, metallic=0.1)

        elif scene_key == "verdict_cta_card":
            cam = Camera3D(eye=(0.0, 0.35, 7.8), target=(0.0, -0.50, 0.0), fov_deg=42.0)
            sc = Scene3D(cam)
            sc.add_floor_grid(y_level=-2.45, span=8.0, t=t)
            add_crash_test_dummy(sc, pos=(-1.62, -1.40, 0.5), scale=0.88, yaw=0.42, pose="relief_wave", emotion="relief", t=t)

        bgr = sc.render_to_bgr(bg)
        img.paste(Image.fromarray(cv2.cvtColor(bgr, cv2.COLOR_BGR2RGB)))

        # --- Anchored 2D labels (fixed non-overlapping Y lanes, strictly x <= 852) ---
        if scene_key == "bolt_tower_typhoon_sway":
            wu, wv, _, _ = cam.project_point((-1.75, 1.1, 0.5))
            draw_anchored_label(draw, "130 MPH TYPHOON WIND", 315, 515, CYAN, self.font_black, size=32, anchor_pt=(int(wu), int(wv)))

        elif scene_key == "brittle_vs_flexible_tower":
            draw_anchored_label(draw, "STIFF = SNAPS", 240, 515, DANGER, self.font_black, size=32)
            draw_anchored_label(draw, "FLEXIBLE + DAMPER", 670, 515, EMERALD, self.font_black, size=30)

        elif scene_key == "sphere_41_plates_stack":
            draw_anchored_label(draw, "41 WELDED STEEL PLATES (18 FT)", 455, 505, TMD_GOLD, self.font_black, size=30)

        elif scene_key == "eight_cables_suspension" and beat_progress >= 0.34:
            for ti, (tname, pt3) in enumerate(exploded_tags):
                if beat_progress < 0.34 + 0.07 * ti:
                    continue
                tu, tv, _, _ = cam.project_point(pt3)
                draw_anchored_label(draw, tname, 675, int(tv), CYAN, self.font_black, size=30, anchor_pt=(int(tu), int(tv)))

        elif scene_key == "pendulum_tuning_arc":
            au, av, _, _ = cam.project_point((0.0, -1.20, 1.05))
            draw_anchored_label(draw, "MATCHED SWAY FREQUENCY", 455, 1265, CYAN, self.font_black, size=32, anchor_pt=(int(au), int(av)))

        elif scene_key == "counter_phase_swing":
            wu, wv, _, _ = cam.project_point((-1.55, 1.25, 0.75))
            bu, bv, _, _ = cam.project_point((0.0, -0.22, 1.15))
            draw_anchored_label(draw, "WIND PUSHES RIGHT", 265, 495, CYAN, self.font_black, size=30, anchor_pt=(int(wu), int(wv)))
            draw_anchored_label(draw, "730-TON INERTIA PULLS LEFT", 455, 1275, AMBER, self.font_black, size=30, anchor_pt=(int(bu), int(bv)))

        elif scene_key == "hydraulic_dampers_heat":
            hu, hv, _, _ = cam.project_point(anchors["heat"])
            ou, ov, _, _ = cam.project_point(anchors["orifice"])
            oil_u, oil_v, _, _ = cam.project_point(anchors["oil"])
            draw_anchored_label(draw, "SWAY ENERGY -> HARMLESS HEAT", 455, 495, HEAT_ORANGE, self.font_black, size=30, anchor_pt=(int(hu), int(hv)))
            draw_anchored_label(draw, "THICK OIL CHAMBER", 240, 1225, OIL_AMBER, self.font_black, size=30, anchor_pt=(int(oil_u), int(oil_v)))
            draw_anchored_label(draw, "NARROW ORIFICE", 695, 1225, CYAN, self.font_black, size=30, anchor_pt=(int(ou), int(ov)))

        elif scene_key == "blackout_passive_damper":
            draw_anchored_label(draw, "GRID BLACKOUT: 0 WATTS NEEDED", 455, 505, EMERALD, self.font_black, size=32)

        elif scene_key == "bolt_steady_deck_finish" and beat_progress >= 0.25:
            draw_anchored_label(draw, "NOT EVEN A RIPPLE", 455, 505, EMERALD, self.font_black, size=34)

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

        # Delayed comparison bars strictly below TMD chamber with EXACT 0.0 empty track for 0 WATTS!
        if scene_key == "sway_comparison_bars" and beat_progress >= 0.20:
            reveal_p = clamp((beat_progress - 0.20) / 0.45)
            draw_comparison_bars(
                draw,
                x0=68,
                y0=1025,
                width=784,
                height=315,
                items=[
                    ("NO DAMPER SWAY", "100% FULL", 1.0, SEMANTIC_TOKENS["danger"]),
                    ("730-TON TMD BALL", "60% (-40%)", 0.60, SEMANTIC_TOKENS["info"]),
                    ("ELECTRICITY USED", "0 WATTS", 0.0, SEMANTIC_TOKENS["safe"]),
                ],
                progress=reveal_p,
                palette=p,
                font_path=self.font_black,
            )

        elif scene_key == "verdict_cta_card":
            draw_diegetic_follow_sign(draw, t, p, self.font_black, self.font_bold, x0=380, y0=415, width=470, height=465)
            draw_comment_prompt_card(
                draw,
                question="STAND HERE IN A TYPHOON?",
                palette=p,
                font_black=self.font_black,
                font_bold=self.font_bold,
                y0=945,
                prompt="ANSWER IN THE COMMENTS",
                x0=365,
                x1=852,
            )
