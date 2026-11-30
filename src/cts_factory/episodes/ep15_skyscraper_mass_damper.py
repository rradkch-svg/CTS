"""Episode 15: The 730-Ton Steel Ball SAVING This Tower — True 3D Taipei 101 Tuned Mass Damper, 41 Welded Gold Plates & 8 Hydraulic Oil Pistons."""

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
    draw_telemetry_speed_bar,
)
from cts_factory.engine.projection import clamp, ease_out_cubic
from cts_factory.engine.renderer3d import Camera3D, Scene3D
from cts_factory.episodes.base import EpisodeScene, register_scene

TMD_GOLD = (238, 188, 56)
TMD_GOLD_DEEP = (196, 146, 36)
TOWER_JADE = (44, 118, 128)
STEEL_DARK = (42, 54, 72)
STEEL_LIGHT = (196, 212, 232)
CABLE_STEEL = (158, 174, 196)
HEAT_ORANGE = (255, 112, 34)
CYAN = (0, 212, 255)
EMERALD = (46, 229, 139)
DANGER = (255, 46, 76)
AMBER = (255, 176, 32)


@register_scene("ep15_skyscraper_mass_damper")
class SkyscraperMassDamperScene(EpisodeScene):
    """Articulated 12-beat True 3D 730-Ton Tuned Mass Damper Sphere, 8 Suspension Cables & 8 Hydraulic Oil Pistons."""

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
    ) -> None:
        """Floors 87-92 cutaway skyscraper core housing the 730-ton golden steel TMD pendulum."""
        # Structural steel frame (Floors 87 to 92) swaying by tower_sway
        top_y = 2.05
        bot_y = -1.95
        for sx in (-1.95, 1.95):
            for sz in (-1.35, 1.35):
                sc.add_cylinder(
                    (sx + tower_sway * 0.4, bot_y, sz),
                    (sx + tower_sway, top_y, sz),
                    0.13,
                    0.13,
                    STEEL_DARK,
                    segments=10,
                    metallic=0.72,
                )
        # Floor 92 upper anchor ceiling & Floor 87 observation deck
        sc.add_box((tower_sway, top_y, 0.0), (4.35, 0.24, 3.0), STEEL_DARK, metallic=0.65)
        sc.add_box((tower_sway * 0.4, bot_y, 0.0), (4.35, 0.24, 3.0), STEEL_DARK, metallic=0.65)
        # Jade-tinted curtain wall glass rails (translucent back wall)
        sc.add_box((tower_sway * 0.7, 0.05, -1.42), (4.15, 3.9, 0.12), TOWER_JADE, metallic=0.35, alpha=0.45)

        # Ball position hangs from top anchor collar with independent out-of-phase swing
        anchor_x = tower_sway
        bx = anchor_x + ball_offset
        by = -0.22 + 0.14 * (ball_offset ** 2)

        # 8 Heavy steel suspension cables (4 pairs around equatorial steel cradle ring)
        if show_cables:
            for k in range(8):
                ang = (k / 8.0) * math.tau + 0.25
                ax = anchor_x + 0.65 * math.cos(ang)
                az = 0.65 * math.sin(ang)
                cx = bx + 0.92 * math.cos(ang)
                cz = 0.92 * math.sin(ang)
                sc.add_cylinder((ax, top_y - 0.12, az), (cx, by + 0.18, cz), 0.045, 0.045, CABLE_STEEL, segments=8, metallic=0.88)

        # 730-Ton Golden Sphere — either exploded into visible circular welded steel plates or solid banded sphere
        if plates_explode > 0.03:
            n_plates = 11
            for i in range(n_plates):
                u = (i / (n_plates - 1)) * 2.0 - 1.0  # -1..+1
                rad = 0.96 * math.sqrt(max(0.08, 1.0 - (u * 0.92) ** 2))
                py = by + u * (0.92 + 1.05 * plates_explode)
                col = TMD_GOLD if i % 2 == 0 else TMD_GOLD_DEEP
                sc.add_cylinder((bx, py - 0.06, 0.0), (bx, py + 0.06, 0.0), rad, rad, col, segments=22, metallic=0.86)
        else:
            sc.add_sphere((bx, by, 0.0), 0.96, TMD_GOLD, metallic=0.88)
            # Equatorial steel cradle belt + weld seam ribs
            sc.add_cylinder((bx, by - 0.08, 0.0), (bx, by + 0.08, 0.0), 1.02, 1.02, STEEL_LIGHT, segments=22, metallic=0.85)
            sc.add_cylinder((bx, by + 0.38, 0.0), (bx, by + 0.43, 0.0), 0.91, 0.91, TMD_GOLD_DEEP, segments=20, metallic=0.85)
            sc.add_cylinder((bx, by - 0.43, 0.0), (bx, by - 0.38, 0.0), 0.91, 0.91, TMD_GOLD_DEEP, segments=20, metallic=0.85)

        # 8 Angled Hydraulic Viscous Oil Damper Pistons beneath the golden sphere
        if show_pistons:
            for k in range(8):
                ang = (k / 8.0) * math.tau + 0.39
                fx = tower_sway * 0.4 + 1.55 * math.cos(ang)
                fz = 1.25 * math.sin(ang)
                px = bx + 0.62 * math.cos(ang)
                pz = 0.62 * math.sin(ang)
                mx = 0.52 * fx + 0.48 * px
                my = 0.52 * (bot_y + 0.14) + 0.48 * (by - 0.72)
                mz = 0.52 * fz + 0.48 * pz
                cyl_col = HEAT_ORANGE if heat_glow > 0.35 else (64, 82, 108)
                sc.add_cylinder((fx, bot_y + 0.14, fz), (mx, my, mz), 0.11, 0.11, cyl_col, segments=10, metallic=0.68, emissive=0.55 * heat_glow)
                sc.add_cylinder((mx, my, mz), (px, by - 0.72, pz), 0.055, 0.055, STEEL_LIGHT, segments=10, metallic=0.92)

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
            y0 = -2.2 + i * 0.76
            x_off = base_x + sway_top * (u ** 1.6)
            w = 1.35 - 0.12 * i
            col = DANGER if (cracked and i in (2, 3)) else TOWER_JADE
            sc.add_box((x_off, y0, 0.0), (w, 0.68, w * 0.85), col, rot=(0.0, 0.0, -sway_top * 0.14 * u), metallic=0.45, alpha=0.52 if (show_internal_ball and i >= 4) else 0.94)
            if cracked and i == 3:
                sc.add_box((x_off + 0.35, y0, 0.52), (0.65, 0.10, 0.12), DANGER, rot=(0.0, 0.0, 0.45), emissive=0.85)
        # Spire antenna
        sc.add_cylinder((base_x + sway_top, 2.05, 0.0), (base_x + sway_top * 1.15, 2.85, 0.0), 0.08, 0.02, STEEL_LIGHT, segments=10, metallic=0.90)
        if show_internal_ball:
            sc.add_sphere((base_x + sway_top * 0.85 + ball_lag, 1.35, 0.15), 0.32, TMD_GOLD, metallic=0.90, emissive=0.25)

    def render_cover_hero(self, img: Image.Image, draw: ImageDraw.ImageDraw, is_cover: bool = True) -> None:
        assert self.palette is not None and self.bg_studio_bgr is not None
        target_y = 0.65 if is_cover else -0.1
        cam = Camera3D(eye=(0.0, 0.35, 7.8), target=(0.0, target_y, 0.0), fov_deg=42.0)
        sc = Scene3D(cam)
        self._add_tmd_chamber_3d(sc, tower_sway=0.32, ball_offset=-0.42, show_cables=True, show_pistons=True, heat_glow=0.55)
        sc.add_arrow_3d((-2.4, 0.85, 0.6), (-1.1, 0.85, 0.6), CYAN, shaft_r=0.06, head_r=0.15)
        sc.add_arrow_3d((0.65, -0.25, 1.15), (-0.75, -0.25, 1.15), AMBER, shaft_r=0.06, head_r=0.15)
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

        telemetry_cfg: dict[str, tuple[str, str, str, bool, int | None, str | None]] = {
            "tmd_sphere_hero": ("1,000 FT", "MASS", "730 TONS", False, None, None),
            "bolt_tower_typhoon_sway": ("TYPHOON", "WIND", "130 MPH", False, None, "SUPERTALL SWAY"),
            "brittle_vs_flexible_tower": ("COMPARE", "RISK", "BRITTLE", True, 1, "STIFF TOWERS SNAP"),
            "sphere_41_plates_stack": ("ASSEMBLY", "PLATES", "41 STEEL", True, 2, "41 WELDED PLATES"),
            "eight_cables_suspension": ("FLOORS", "CABLES", "8 STEEL", False, 2, "FLOORS 87 TO 92"),
            "pendulum_tuning_arc": ("TUNED", "SWING", "EXACT", True, 3, "NATURAL FREQUENCY"),
            "counter_phase_swing": ("0.25x", "PHASE", "OPPOSITE", True, 3, "INERTIA COUNTER-SWING"),
            "hydraulic_dampers_heat": ("0.25x", "DAMPERS", "8 OIL", True, 4, "SWAY -> HEAT"),
            "blackout_passive_damper": ("BLACKOUT", "POWER", "0 WATTS", False, None, "100% PASSIVE FAIL-SAFE"),
            "sway_comparison_bars": ("RESULT", "SWAY", "-40%", False, None, "40% LESS SWAY"),
            "bolt_steady_deck_finish": ("FLOOR 88", "SWAY", "STEADY", False, None, "ROCK STEADY SKY"),
            "verdict_cta_card": ("FLOOR 88", "MASS", "730 TONS", False, None, None),
        }
        spd_lbl, m_lbl, m_val, is_slow, step_num, plaque_txt = telemetry_cfg.get(
            scene_key, ("FLOOR 88", "MASS", "730 TONS", False, None, None)
        )

        bg = self.bg_studio_bgr
        if scene_key in ("bolt_tower_typhoon_sway", "brittle_vs_flexible_tower", "counter_phase_swing"):
            bg = self.bg_storm_bgr
        elif scene_key in ("blackout_passive_damper", "bolt_steady_deck_finish"):
            bg = self.bg_blackout_bgr

        cam = Camera3D(eye=(0.35 * math.sin(t * 0.55), 0.35, 7.8), target=(0.0, -0.1, 0.0), fov_deg=42.0)
        sc = Scene3D(cam)

        if scene_key == "tmd_sphere_hero":
            sw = 0.25 * math.sin(t * 2.2)
            self._add_tmd_chamber_3d(sc, tower_sway=sw, ball_offset=-sw * 1.45, heat_glow=0.3)
        elif scene_key == "bolt_tower_typhoon_sway":
            sw = 0.65 * math.sin(t * 3.8)
            self._add_exterior_tower_3d(sc, base_x=-0.55, sway_top=sw, show_internal_ball=True, ball_lag=-sw * 0.6)
            for wy in (-0.8, 0.2, 1.2):
                sc.add_arrow_3d((-2.6, wy, 0.5), (-1.2, wy, 0.5), CYAN, shaft_r=0.05, head_r=0.14)
            add_crash_test_dummy(sc, pos=(1.45 + 0.18 * sw, -1.15, 0.55), scale=0.88, yaw=-0.35, pose="brace_impact", emotion="shock", t=t)
        elif scene_key == "brittle_vs_flexible_tower":
            # Left brittle concrete tower snapping vs right ductile flexible tower
            self._add_exterior_tower_3d(sc, base_x=-1.45, sway_top=0.12, cracked=True, show_internal_ball=False)
            sw = 0.42 * math.sin(t * 3.2)
            self._add_exterior_tower_3d(sc, base_x=1.45, sway_top=sw, cracked=False, show_internal_ball=True, ball_lag=-sw * 0.65)
        elif scene_key == "sphere_41_plates_stack":
            exp = max(0.0, 1.0 - ease_out_cubic(beat_progress))
            self._add_tmd_chamber_3d(sc, tower_sway=0.0, ball_offset=0.0, show_cables=False, show_pistons=False, plates_explode=exp)
        elif scene_key == "eight_cables_suspension":
            self._add_tmd_chamber_3d(sc, tower_sway=0.08 * math.sin(t * 2.0), ball_offset=-0.12 * math.sin(t * 2.0), show_cables=True, show_pistons=False)
        elif scene_key == "pendulum_tuning_arc":
            ang = 0.68 * math.sin(t * 2.6)
            self._add_tmd_chamber_3d(sc, tower_sway=0.22 * math.sin(t * 2.6), ball_offset=-ang, show_cables=True, show_pistons=True)
            sc.add_arrow_3d((-1.1, -1.25, 1.05), (1.1, -1.25, 1.05), CYAN, shaft_r=0.05, head_r=0.13)
        elif scene_key == "counter_phase_swing":
            phase = math.sin(t * 3.0)
            tw = 0.48 * phase
            bo = -0.82 * phase
            self._add_tmd_chamber_3d(sc, tower_sway=tw, ball_offset=bo, show_cables=True, show_pistons=True, heat_glow=0.45)
            # Explicit opposing force vectors: wind right vs ball inertia left
            sc.add_arrow_3d((-2.3, 1.25, 0.75), (-0.9, 1.25, 0.75), CYAN, shaft_r=0.06, head_r=0.16)
            sc.add_arrow_3d((0.85, -0.22, 1.15), (-0.85, -0.22, 1.15), AMBER, shaft_r=0.07, head_r=0.18)
        elif scene_key == "hydraulic_dampers_heat":
            cam = Camera3D(eye=(0.0, -0.55, 6.2), target=(0.0, -0.95, 0.0), fov_deg=42.0)
            sc = Scene3D(cam)
            bo = 0.55 * math.sin(t * 3.5)
            self._add_tmd_chamber_3d(sc, tower_sway=-0.18 * math.sin(t * 3.5), ball_offset=bo, show_cables=True, show_pistons=True, heat_glow=0.95)
        elif scene_key == "blackout_passive_damper":
            phase = math.sin(t * 2.6)
            self._add_tmd_chamber_3d(sc, tower_sway=0.35 * phase, ball_offset=-0.62 * phase, show_cables=True, show_pistons=True, heat_glow=0.65)
        elif scene_key == "sway_comparison_bars":
            self._add_tmd_chamber_3d(sc, tower_sway=0.15 * math.sin(t * 2.4), ball_offset=-0.35 * math.sin(t * 2.4), show_cables=True, show_pistons=True, heat_glow=0.35)
        elif scene_key == "bolt_steady_deck_finish":
            self._add_tmd_chamber_3d(sc, tower_sway=0.05 * math.sin(t * 2.0), ball_offset=-0.12 * math.sin(t * 2.0), show_cables=True, show_pistons=True, heat_glow=0.25)
            add_crash_test_dummy(sc, pos=(-1.35, -0.85, 0.85), scale=0.84, yaw=0.45, pose="relief_wave", emotion="relief", t=t)
            # Tiny steady coffee mug resting beside BOLT on Floor 88 observation deck!
            sc.add_cylinder((-0.68, -1.83, 0.95), (-0.68, -1.56, 0.95), 0.11, 0.11, (240, 244, 248), segments=12, metallic=0.25)
            sc.add_cylinder((-0.68, -1.58, 0.95), (-0.68, -1.54, 0.95), 0.09, 0.09, (92, 54, 28), segments=12, metallic=0.1)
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

        if scene_key == "sway_comparison_bars":
            draw_comparison_bars(
                draw,
                x0=84,
                y0=945,
                width=760,
                height=345,
                items=[
                    ("NO DAMPER SWAY", "100% FULL", 0.96, DANGER),
                    ("730-TON TMD BALL", "60% (-40%)", 0.58, EMERALD),
                    ("ELECTRICITY USED", "0 WATTS", 0.02, CYAN),
                ],
                progress=beat_progress,
                palette=p,
                font_path=self.font_black,
            )
        elif scene_key == "verdict_cta_card":
            draw_diegetic_follow_sign(draw, t, p, self.font_black, self.font_bold, x0=415, y0=605, width=435, height=410)
            draw_cta_buttons(draw, t, p, self.font_black, by=1135)
