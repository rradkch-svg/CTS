"""Episode 12: An Airbag EXPLODES Faster Than You Blink — True 3D Cockpit, MEMS Accelerometer, Solid Propellant Ignition & Vented Nylon Cushion."""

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
    draw_sparks,
    draw_telemetry_speed_bar,
)
from cts_factory.engine.projection import clamp, ease_out_cubic
from cts_factory.engine.renderer3d import Camera3D, Scene3D
from cts_factory.episodes.base import EpisodeScene, register_scene

CAR_NAVY = (28, 42, 66)
DASH_DARK = (38, 50, 72)
STEEL_LIGHT = (202, 218, 236)
STEEL_MID = (120, 140, 168)
GOLD = (238, 186, 62)
NYLON_BAG = (232, 238, 248)
AMBER = (255, 148, 28)
CYAN = (0, 212, 255)
EMERALD = (46, 229, 139)
DANGER = (255, 46, 76)


@register_scene("ep12_car_airbag_explosion")
class CarAirbagExplosionScene(EpisodeScene):
    """Articulated 12-beat True 3D Car Airbag 30ms Deployment, MEMS Chip, Propellant Ignition & Rear Vent Holes."""

    slug = "ep12_car_airbag_explosion"
    episode_id = "ep12"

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

    def _add_cockpit_and_airbag(
        self,
        sc: Scene3D,
        inflate: float = 0.0,
        venting: float = 0.0,
        bolt_lean: float = 0.0,
        with_wall: bool = False,
        rigid_danger: bool = False,
    ) -> None:
        """Open side cutaway of driver cockpit with steering column, airbag & BOLT (show_legs=False!)."""
        # Cockpit chassis floor & dashboard bulkhead
        sc.add_box((0.0, -2.05, 0.0), (4.6, 0.34, 1.8), CAR_NAVY, metallic=0.45)
        sc.add_box((1.35, -0.75, 0.0), (0.75, 2.25, 1.75), DASH_DARK, metallic=0.38)
        # Windshield pillar
        sc.add_cylinder((1.45, 0.35, -0.75), (0.35, 1.55, -0.75), 0.10, 0.10, STEEL_MID, segments=12, metallic=0.75)
        # Steering column & wheel rim
        sc.add_cylinder((1.30, -0.55, 0.0), (0.45, -0.15, 0.0), 0.11, 0.11, STEEL_LIGHT, segments=14, metallic=0.85)
        sc.add_cylinder((0.40, -0.18, 0.0), (0.52, -0.12, 0.0), 0.56, 0.56, DASH_DARK, segments=22, metallic=0.45)
        # Driver seat back & cushion + BOLT seated safely (show_legs=False per QUALITY_STANDARDS!)
        sc.add_box((-1.45, -0.85, 0.0), (0.36, 2.1, 1.15), DASH_DARK, rot=(0.0, 0.0, 0.14), metallic=0.25)
        sc.add_box((-0.88, -1.68, 0.0), (1.28, 0.34, 1.15), DASH_DARK, metallic=0.25)
        bx = -0.85 + bolt_lean * 0.65
        pose = "brace_impact" if bolt_lean > 0.25 else ("relief_wave" if venting > 0.5 else "pilot_sub")
        emotion = "shock" if bolt_lean > 0.25 else ("relief" if venting > 0.5 else "engineer")
        add_crash_test_dummy(sc, pos=(bx, -1.25, 0.0), scale=0.86, yaw=1.35, pose=pose, emotion=emotion, show_legs=False)

        if inflate > 0.02:
            r = 0.22 + 0.72 * ease_out_cubic(clamp(inflate)) - 0.16 * venting
            bag_col = DANGER if rigid_danger else NYLON_BAG
            sc.add_sphere((0.18 - 0.30 * inflate, -0.08, 0.0), r, bag_col, metallic=0.12, emissive=0.25 if rigid_danger else 0.06)
            if venting > 0.05:
                # Rear vent gas jets bleeding nitrogen cleanly
                sc.add_arrow_3d((0.28, 0.45, 0.22), (0.78, 0.92, 0.35), CYAN, shaft_r=0.055, head_r=0.14)
                sc.add_arrow_3d((0.28, -0.55, 0.22), (0.82, -0.95, 0.35), CYAN, shaft_r=0.055, head_r=0.14)

        if with_wall:
            sc.add_box((2.35, -0.25, 0.0), (0.55, 3.6, 2.2), (138, 146, 158), texture="concrete", metallic=0.05)

    def _add_mems_chip_macro(self, sc: Scene3D, shift: float) -> None:
        """Giant 3D silicon MEMS accelerometer chip with gold proof-mass sliding between spring fingers."""
        sc.add_box((0.0, -0.1, -0.35), (3.1, 2.2, 0.32), (24, 52, 48), metallic=0.35)
        # Copper pins along top & bottom edges
        for i in range(6):
            px = -1.25 + i * 0.50
            sc.add_box((px, 1.15, -0.30), (0.18, 0.36, 0.16), GOLD, metallic=0.85)
            sc.add_box((px, -1.35, -0.30), (0.18, 0.36, 0.16), GOLD, metallic=0.85)
        # Fixed comb electrodes
        for k in (-0.62, 0.62):
            sc.add_box((-0.95, k, 0.05), (0.65, 0.16, 0.22), CYAN, metallic=0.72)
            sc.add_box((0.95, k, 0.05), (0.65, 0.16, 0.22), CYAN, metallic=0.72)
        # Suspended proof-mass + real coil springs
        mx = 0.52 * shift
        sc.add_coil_spring((-1.22, -0.1, 0.08), (mx - 0.55, -0.1, 0.08), coil_radius=0.12, wire_radius=0.028, turns=4, rgb=STEEL_LIGHT)
        sc.add_coil_spring((mx + 0.55, -0.1, 0.08), (1.22, -0.1, 0.08), coil_radius=0.12, wire_radius=0.028, turns=4, rgb=STEEL_LIGHT)
        sc.add_box((mx, -0.1, 0.08), (1.05, 0.92, 0.28), GOLD, metallic=0.86, emissive=0.35 if shift > 0.6 else 0.0)
        if shift > 0.3:
            sc.add_arrow_3d((-0.4, 0.72, 0.4), (0.85, 0.72, 0.4), DANGER if shift > 0.65 else AMBER)

    def _add_inflator_cutaway(self, sc: Scene3D, burn: float) -> None:
        """Open cutaway steel inflator canister with igniter spark, solid chemical pellets & cooling metal mesh."""
        sc.add_cylinder((0.0, -1.25, 0.0), (0.0, 0.85, 0.0), 1.25, 1.25, STEEL_MID, segments=26, metallic=0.78, alpha=0.36)
        # Central igniter squib
        sc.add_cylinder((0.0, -1.15, 0.0), (0.0, -0.15, 0.0), 0.24, 0.24, GOLD, segments=16, metallic=0.85, emissive=0.75 * burn)
        # Solid chemical propellant pellets glowing as they ignite
        for i in range(10):
            ang = i * (2.0 * math.pi / 10.0)
            px = math.cos(ang) * 0.65
            pz = math.sin(ang) * 0.45
            py = -0.55 + (i % 3) * 0.24
            col = AMBER if burn > 0.35 else (210, 214, 224)
            sc.add_cylinder((px, py - 0.07, pz), (px, py + 0.07, pz), 0.14, 0.14, col, segments=10, metallic=0.25, emissive=0.65 * burn)
        # Cooling steel filter screen collar at top
        sc.add_cylinder((0.0, 0.35, 0.0), (0.0, 0.75, 0.0), 1.08, 1.08, STEEL_LIGHT, segments=22, metallic=0.88)
        if burn > 0.2:
            for ang in (-0.65, 0.0, 0.65):
                sc.add_arrow_3d((math.sin(ang) * 0.3, 0.65, 0.2), (math.sin(ang) * 1.45, 1.65, 0.3), CYAN)

    def render_cover_hero(self, img: Image.Image, draw: ImageDraw.ImageDraw, is_cover: bool = True) -> None:
        assert self.palette is not None and self.bg_alert_bgr is not None
        target_y = 0.45 if is_cover else -0.45
        cam = Camera3D(eye=(0.0, 0.45, 7.8), target=(0.0, target_y, 0.0), fov_deg=42.0)
        sc = Scene3D(cam)
        sc.add_floor_grid(y_level=-2.25, span=8.0, t=0.4)
        self._add_cockpit_and_airbag(sc, inflate=0.92, venting=0.3, bolt_lean=0.45, with_wall=True)
        img.paste(Image.fromarray(cv2.cvtColor(sc.render_to_bgr(self.bg_alert_bgr), cv2.COLOR_BGR2RGB)))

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
        _, scene_key = self.beat_map.get(beat_id, ("ISO_WIDE", "airbag_impact_hero"))
        b_idx = self.beat_index.get(beat_id, 0)
        overall_progress = (b_idx + beat_progress) / max(1.0, float(len(self.beat_index)))

        telemetry_cfg: dict[str, tuple[str, str, str, bool, int | None, str | None]] = {
            "airbag_impact_hero": ("REAL SPEED", "TIME", "030 MS", False, None, None),
            "bolt_crash_slowdown": ("1000X SLOW", "TIME", "001 MS", True, None, "60 MPH CRASH TEST"),
            "mems_accelerometer_chip": ("1000X SLOW", "TIME", "003 MS", True, 1, "THE CRASH SENSOR"),
            "gforce_threshold_check": ("1000X SLOW", "LOAD", "25 G+", True, 1, "POTHOLE VS CRASH"),
            "inflator_pellet_ignition": ("500X SLOW", "TIME", "010 MS", True, 2, "SOLID PROPELLANT"),
            "nitrogen_mesh_filter": ("500X SLOW", "GAS", "60 LITERS", True, 2, "NITROGEN BLAST"),
            "wheel_seam_burst": ("250X SLOW", "TIME", "020 MS", True, 3, "200 MPH TEAR SEAM"),
            "sealed_bag_rebound_risk": ("250X SLOW", "PRESS", "TOO HARD", True, None, "WHY NOT SEALED?"),
            "airbag_vent_holes_cutaway": ("100X SLOW", "TIME", "030 MS", True, 4, "HIDDEN REAR VENTS"),
            "force_reduction_bars": ("50X SLOW", "FORCE", "-80% PEAK", True, 4, "SOFT DECELERATION"),
            "bolt_safe_cockpit_finish": ("REAL SPEED", "TIME", "100 MS", False, None, "FASTER THAN A BLINK"),
            "verdict_cta_card": ("REAL SPEED", "TIME", "030 MS", False, None, None),
        }
        spd_lbl, m_lbl, m_val, is_slow, step_num, plaque_txt = telemetry_cfg.get(
            scene_key, ("REAL SPEED", "TIME", "030 MS", False, None, None)
        )

        bg = self.bg_studio_bgr
        if scene_key in ("airbag_impact_hero", "inflator_pellet_ignition", "wheel_seam_burst", "sealed_bag_rebound_risk"):
            bg = self.bg_alert_bgr
        elif scene_key in ("airbag_vent_holes_cutaway", "force_reduction_bars", "bolt_safe_cockpit_finish", "verdict_cta_card"):
            bg = self.bg_safe_bgr

        cam = Camera3D(eye=(0.2 * math.sin(t * 0.6), 0.45, 7.6), target=(0.0, -0.45, 0.0), fov_deg=42.0)
        sc = Scene3D(cam)
        sc.add_floor_grid(y_level=-2.25, span=8.0, t=t)

        if scene_key == "airbag_impact_hero":
            self._add_cockpit_and_airbag(sc, inflate=0.2 + 0.8 * ease_out_cubic(beat_progress), venting=0.15, bolt_lean=0.4, with_wall=True)
        elif scene_key == "bolt_crash_slowdown":
            self._add_cockpit_and_airbag(sc, inflate=0.0, bolt_lean=0.25 * beat_progress, with_wall=True)
        elif scene_key in ("mems_accelerometer_chip", "gforce_threshold_check"):
            cam = Camera3D(eye=(0.3 * math.sin(t), 0.35, 5.4), target=(0.0, -0.1, 0.0), fov_deg=42.0)
            sc = Scene3D(cam)
            sc.add_floor_grid(y_level=-2.4, span=8.0, t=t)
            shift = ease_out_cubic(beat_progress) if scene_key == "mems_accelerometer_chip" else (0.25 if beat_progress < 0.45 else 0.95)
            self._add_mems_chip_macro(sc, shift=shift)
        elif scene_key in ("inflator_pellet_ignition", "nitrogen_mesh_filter"):
            cam = Camera3D(eye=(0.35 * math.sin(t), 0.55, 5.6), target=(0.0, 0.0, 0.0), fov_deg=42.0)
            sc = Scene3D(cam)
            sc.add_floor_grid(y_level=-2.4, span=8.0, t=t)
            self._add_inflator_cutaway(sc, burn=ease_out_cubic(beat_progress) if scene_key == "inflator_pellet_ignition" else 1.0)
        elif scene_key == "wheel_seam_burst":
            self._add_cockpit_and_airbag(sc, inflate=ease_out_cubic(beat_progress), bolt_lean=0.35, with_wall=True)
        elif scene_key == "sealed_bag_rebound_risk":
            self._add_cockpit_and_airbag(sc, inflate=1.0, bolt_lean=0.65 - 0.35 * abs(math.sin(beat_progress * 4.0)), rigid_danger=True)
        elif scene_key in ("airbag_vent_holes_cutaway", "force_reduction_bars"):
            self._add_cockpit_and_airbag(sc, inflate=1.0, venting=ease_out_cubic(beat_progress), bolt_lean=0.55 * ease_out_cubic(beat_progress))
        elif scene_key == "bolt_safe_cockpit_finish":
            self._add_cockpit_and_airbag(sc, inflate=0.85, venting=0.95, bolt_lean=0.1)
        elif scene_key == "verdict_cta_card":
            cam = Camera3D(eye=(0.0, 0.4, 7.6), target=(0.0, -0.5, 0.0), fov_deg=42.0)
            sc = Scene3D(cam)
            sc.add_floor_grid(y_level=-2.45, span=8.0, t=t)
            add_crash_test_dummy(sc, pos=(-1.45, -1.35, 0.5), scale=0.95, yaw=0.38, pose="relief_wave", emotion="relief", t=t)

        bgr = sc.render_to_bgr(bg)
        img.paste(Image.fromarray(cv2.cvtColor(bgr, cv2.COLOR_BGR2RGB)))

        if scene_key in ("inflator_pellet_ignition", "wheel_seam_burst"):
            draw_sparks(draw, 540, 960, t, 18, 200, 180, p, seed=12)
        if b_idx >= 1:
            draw_telemetry_speed_bar(draw, spd_lbl, overall_progress, m_lbl, m_val, p, self.font_bold, self.font_black, is_slowmo=is_slow)
        if plaque_txt:
            draw_chapter_plaque(draw, plaque_txt, p, self.font_black, step_num=step_num)

        if scene_key == "force_reduction_bars":
            draw_comparison_bars(
                draw,
                x0=96,
                y0=1025,
                width=745,
                height=245,
                items=[
                    ("HARD STEEL IMPACT", "100% PEAK G", 1.0, p.danger),
                    ("VENTED AIRBAG", "20% PEAK G", 0.20, p.emerald),
                ],
                progress=ease_out_cubic(beat_progress),
                palette=p,
                font_path=self.font_black,
            )
        elif scene_key == "gforce_threshold_check":
            draw_pressure_gauge(draw, 735, 1080, 96, 0.86, "G-SENSOR", "25G FIRE", p, self.font_black)
        elif scene_key == "verdict_cta_card":
            draw_diegetic_follow_sign(draw, t, p, self.font_black, self.font_bold, x0=415, y0=605, width=435, height=410)
            draw_cta_buttons(draw, t, p, self.font_black, by=1135)
