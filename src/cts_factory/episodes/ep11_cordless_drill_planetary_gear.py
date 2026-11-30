"""Episode 11: How a Drill Spins FASTER Than a Race Car — True 3D Brushless Motor, Exploded Planetary Gearbox, Spring-Ball Torque Clutch & 3-Jaw Chuck."""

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
from cts_factory.engine.renderer3d import Camera3D, Scene3D, rot_matrix
from cts_factory.episodes.base import EpisodeScene, register_scene

DRILL_YELLOW = (252, 198, 28)
DRILL_GRIP = (34, 44, 62)
STEEL_LIGHT = (202, 218, 236)
STEEL_MID = (122, 142, 170)
STEEL_DARK = (46, 60, 84)
BRASS = (228, 176, 66)
COPPER = (224, 118, 56)
MAG_N = (248, 58, 78)
MAG_S = (38, 156, 245)
AMBER = (255, 148, 28)
CYAN = (0, 212, 255)
EMERALD = (46, 229, 139)
DANGER = (255, 46, 76)


@register_scene("ep11_cordless_drill_planetary_gear")
class CordlessDrillPlanetaryGearScene(EpisodeScene):
    """Articulated 12-beat True 3D Cordless Drill with 15,360 RPM Speed-Ramp Telemetry, Planetary Gearbox & Clutch."""

    slug = "ep11_cordless_drill_planetary_gear"
    episode_id = "ep11"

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

    def _add_drill_assembly(
        self,
        sc: Scene3D,
        center: tuple[float, float, float],
        spin_angle: float,
        explode: float = 0.0,
        cutaway: bool = False,
        clutch_slip: float = 0.0,
        show_power_flow: bool = False,
        scale: float = 1.0,
        show_clutch_springs: bool = True,
    ) -> None:
        """Full 3D 18V cordless drill with brushless coils, planetary gears, clutch springs/balls & 3-jaw chuck."""
        cx, cy, cz = center
        s = scale

        # 1. Battery pack (18V base) & pistol grip handle
        batt_y = cy - 1.55 * s
        sc.add_box((cx - 0.55 * s, batt_y, cz), (1.35 * s, 0.52 * s, 0.78 * s), DRILL_GRIP, metallic=0.35, texture=None)
        sc.add_box((cx - 0.55 * s, batt_y - 0.04 * s, cz + 0.40 * s), (1.02 * s, 0.30 * s, 0.04 * s), DRILL_YELLOW, metallic=0.25, texture=None)
        # Handle + red trigger
        sc.add_box((cx - 0.55 * s, cy - 0.80 * s, cz), (0.48 * s, 1.15 * s, 0.52 * s), DRILL_YELLOW, rot=(0.0, 0.0, 0.14), metallic=0.28, texture=None)
        sc.add_box((cx - 0.62 * s, cy - 0.80 * s, cz), (0.28 * s, 0.96 * s, 0.55 * s), DRILL_GRIP, rot=(0.0, 0.0, 0.14), metallic=0.22, texture=None)
        sc.add_box((cx - 0.24 * s, cy - 0.46 * s, cz), (0.20 * s, 0.28 * s, 0.24 * s), DANGER, metallic=0.25, emissive=0.25 if show_power_flow else 0.0, texture=None)

        if show_power_flow:
            # Glowing lithium power conduit from 18V pack -> trigger chip -> motor coils
            sc.add_box((cx - 0.46 * s, cy - 0.62 * s, cz + 0.14 * s), (0.24 * s, 0.24 * s, 0.10 * s), EMERALD, emissive=0.65, texture=None)
            sc.add_arrow_3d((cx - 0.52 * s, batt_y + 0.30 * s, cz + 0.26 * s), (cx - 0.44 * s, cy - 0.60 * s, cz + 0.26 * s), CYAN, shaft_r=0.045 * s, head_r=0.11 * s)
            sc.add_arrow_3d((cx - 0.44 * s, cy - 0.50 * s, cz + 0.26 * s), (cx - 0.55 * s, cy + 0.05 * s, cz + 0.26 * s), EMERALD, shaft_r=0.045 * s, head_r=0.11 * s)

        # 2. Motor housing (rear drum: cutaway reveals copper stator coils + N/S rotor magnet!)
        mx = cx - 0.62 * s
        if not cutaway:
            sc.add_cylinder((mx - 0.62 * s, cy, cz), (mx + 0.48 * s, cy, cz), 0.56 * s, 0.54 * s, DRILL_YELLOW, segments=16, metallic=0.32)
            sc.add_cylinder((mx - 0.66 * s, cy, cz), (mx - 0.54 * s, cy, cz), 0.52 * s, 0.56 * s, DRILL_GRIP, segments=14, metallic=0.45)
        else:
            # Rear open shell backing
            sc.add_box((mx - 0.08 * s, cy, cz - 0.46 * s), (1.05 * s, 1.05 * s, 0.14 * s), DRILL_YELLOW, metallic=0.30, texture=None)
            # 4 copper electromagnetic stator coils around the rotor
            for i in range(4):
                ang = i * (math.pi * 0.5) + math.pi * 0.25
                cy_c = cy + math.sin(ang) * 0.42 * s
                cz_c = cz + math.cos(ang) * 0.34 * s
                em = 0.45 * (0.5 + 0.5 * math.sin(spin_angle * 2.0 + i * 1.57))
                sc.add_cylinder((mx - 0.42 * s, cy_c, cz_c), (mx + 0.32 * s, cy_c, cz_c), 0.14 * s, 0.14 * s, COPPER, segments=8, metallic=0.72, emissive=em)
            # Central spinning N/S permanent magnet rotor
            sc.add_box((mx - 0.05 * s, cy, cz), (0.68 * s, 0.24 * s, 0.22 * s), MAG_N, rot=(spin_angle, 0.0, 0.0), metallic=0.55, texture=None)
            sc.add_box((mx - 0.05 * s, cy, cz), (0.66 * s, 0.22 * s, 0.24 * s), MAG_S, rot=(spin_angle + math.pi * 0.5, 0.0, 0.0), metallic=0.55, texture=None)

        # Central motor drive shaft
        shaft_end = cx + (1.75 + explode * 1.45) * s
        sc.add_cylinder((mx - 0.30 * s, cy, cz), (shaft_end, cy, cz), 0.08 * s, 0.08 * s, STEEL_LIGHT, segments=8, metallic=0.88)

        # 3. Planetary gearbox stage (exploded along +X)
        gx = cx + (0.28 + explode * 0.55) * s
        # Outer ring gear collar (translucent when cutaway)
        sc.add_cylinder((gx - 0.18 * s, cy, cz), (gx + 0.18 * s, cy, cz), 0.54 * s, 0.54 * s, STEEL_DARK, segments=8, metallic=0.65, alpha=0.42 if cutaway else 1.0)
        if cutaway or explode > 0.10:
            # Central brass sun gear + 3 orbiting planet gears (sleek side-view hubs)
            sc.add_cylinder((gx - 0.11 * s, cy, cz), (gx + 0.11 * s, cy, cz), 0.21 * s, 0.21 * s, BRASS, segments=10, metallic=0.84)
            carrier_ang = spin_angle * 0.25
            for k in range(3):
                pa = carrier_ang + k * (2.0 * math.pi / 3.0)
                py = cy + math.sin(pa) * 0.33 * s
                pz = cz + math.cos(pa) * 0.33 * s
                sc.add_cylinder((gx - 0.10 * s, py, pz), (gx + 0.10 * s, py, pz), 0.16 * s, 0.16 * s, STEEL_LIGHT, segments=8, metallic=0.84)

        # 4. Torque clutch collar + helical compression springs + ball bearings
        clx = cx + (0.82 + explode * 1.05) * s
        sc.add_cylinder((clx - 0.18 * s, cy, cz), (clx + 0.20 * s, cy, cz), 0.50 * s, 0.48 * s, DRILL_GRIP, segments=8, metallic=0.45, alpha=0.40 if cutaway else 1.0)
        sc.add_cylinder((clx + 0.04 * s, cy, cz), (clx + 0.18 * s, cy, cz), 0.51 * s, 0.51 * s, DRILL_YELLOW, segments=8, metallic=0.35, alpha=0.48 if cutaway else 1.0)
        if show_clutch_springs and (cutaway or explode > 0.15):
            for k in range(3):
                ca = k * (2.0 * math.pi / 3.0) + 0.4
                by = cy + math.sin(ca) * 0.34 * s
                bz = cz + math.cos(ca) * 0.34 * s
                hop = 0.08 * s * abs(math.sin(clutch_slip * 18.0 + k)) if clutch_slip > 0.0 else 0.0
                sc.add_coil_spring((clx - 0.26 * s, by, bz), (clx + 0.04 * s - hop, by, bz), coil_radius=0.065 * s, wire_radius=0.018 * s, turns=2, rgb=STEEL_LIGHT)
                sc.add_sphere((clx + 0.10 * s - hop, by, bz), 0.068 * s, AMBER if clutch_slip > 0.0 else STEEL_LIGHT, metallic=0.90)

        # 5. 3-Jaw Chuck + Hex Screwdriver Bit
        chkx = cx + (1.40 + explode * 1.45) * s
        sc.add_cylinder((chkx - 0.26 * s, cy, cz), (chkx + 0.34 * s, cy, cz), 0.40 * s, 0.30 * s, STEEL_DARK, segments=10, metallic=0.72, alpha=0.38 if cutaway else 1.0)
        for k in range(3):
            ja = spin_angle * 0.18 + k * (2.0 * math.pi / 3.0)
            p_in = (chkx + 0.36 * s, cy + math.sin(ja) * 0.10 * s, cz + math.cos(ja) * 0.10 * s)
            p_out = (chkx - 0.18 * s, cy + math.sin(ja) * 0.24 * s, cz + math.cos(ja) * 0.24 * s)
            sc.add_cylinder(p_out, p_in, 0.065 * s, 0.055 * s, STEEL_LIGHT, segments=8, metallic=0.86)
        # Hex screwdriver bit
        sc.add_cylinder((chkx + 0.26 * s, cy, cz), (chkx + 1.15 * s, cy, cz), 0.072 * s, 0.055 * s, STEEL_LIGHT, segments=6, metallic=0.92)
        sc.add_cylinder((chkx + 1.15 * s, cy, cz), (chkx + 1.32 * s, cy, cz), 0.055 * s, 0.015 * s, STEEL_MID, segments=4, metallic=0.90)

    def _add_planetary_closeup(self, sc: Scene3D, spin_angle: float) -> None:
        """Giant macro 3D planetary gear cutaway: central brass sun gear + 3 steel planets + outer toothed ring."""
        rot_front = (0.0, 0.22, 0.0)
        # Outer steel ring housing (open cutaway collar)
        for i in range(14):
            a = i * (2.0 * math.pi / 14.0)
            px = math.cos(a) * 1.62
            py = math.sin(a) * 1.62
            sc.add_box((px, py, 0.0), (0.30, 0.26, 0.56), STEEL_DARK, rot=(0.0, 0.0, a), metallic=0.72, texture=None)
            # Internal ring teeth pointing inward
            tx = math.cos(a) * 1.40
            ty = math.sin(a) * 1.40
            sc.add_box((tx, ty, 0.0), (0.14, 0.12, 0.44), STEEL_MID, rot=(0.0, 0.0, a), metallic=0.80, texture=None)

        # Central sun gear (fast brass)
        sc.add_gear_3d((0.0, 0.0, 0.08), 0.52, 0.46, 10, spin_angle, BRASS, rot=rot_front, metallic=0.86)
        # 3 planet gears orbiting slowly on red carrier spider
        carrier_ang = spin_angle * 0.25
        for k in range(3):
            pa = carrier_ang + k * (2.0 * math.pi / 3.0)
            px = math.cos(pa) * 0.94
            py = math.sin(pa) * 0.94
            sc.add_gear_3d((px, py, 0.08), 0.44, 0.42, 9, -spin_angle * 0.75, STEEL_LIGHT, rot=rot_front, metallic=0.88)
            # Carrier arm connecting center to planet hub
            sc.add_cylinder((0.0, 0.0, 0.36), (px, py, 0.36), 0.08, 0.08, DANGER, segments=10, metallic=0.45)
            sc.add_sphere((px, py, 0.38), 0.13, AMBER, metallic=0.72)
        sc.add_sphere((0.0, 0.0, 0.38), 0.16, DANGER, metallic=0.55)

    def render_cover_hero(self, img: Image.Image, draw: ImageDraw.ImageDraw, is_cover: bool = True) -> None:
        assert self.palette is not None and self.bg_studio_bgr is not None
        target_y = 0.55 if is_cover else -0.35
        cam = Camera3D(eye=(0.3, 0.85, 7.8), target=(0.0, target_y, 0.0), fov_deg=42.0)
        sc = Scene3D(cam)
        sc.add_floor_grid(y_level=-2.35, span=8.0, t=0.4)
        self._add_drill_assembly(sc, center=(-0.25, -0.35, 0.0), spin_angle=0.8, explode=0.42, cutaway=True, scale=1.06)
        add_crash_test_dummy(sc, pos=(-2.20, -1.32, 0.8), scale=0.88, yaw=0.45, pose="point_right", emotion="engineer", t=0.4)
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
        _, scene_key = self.beat_map.get(beat_id, ("ISO_WIDE", "drill_real_speed_hero"))
        b_idx = self.beat_index.get(beat_id, 0)
        overall_progress = (b_idx + beat_progress) / max(1.0, float(len(self.beat_index)))

        # Speed-ramp telemetry parameters per beat (inspired by @engineeredwithin1 speed arc!)
        telemetry_cfg: dict[str, tuple[str, str, str, bool, int | None, str | None]] = {
            "drill_real_speed_hero": ("REAL SPEED", "RPM", "15,360", False, None, None),
            "bolt_drill_slowdown": ("1024X SLOW", "RPM", "00,015", True, None, "TOO FAST TO SEE"),
            "motor_coils_magnet": ("512X SLOW", "RPM", "00,030", True, 1, "WHAT SPINS IT?"),
            "motor_high_rpm_low_torque": ("256X SLOW", "RPM", "00,060", True, 1, "FAST BUT WEAK"),
            "planetary_gear_exploded": ("128X SLOW", "RPM", "00,120", True, 2, "WHY GEARS?"),
            "planetary_torque_16x": ("64X SLOW", "TORQUE", "16X GAIN", True, 2, "16X STRONGER"),
            "clutch_springs_balls": ("32X SLOW", "CLUTCH", "FORCE 4", True, 3, "WHY THE NUMBERS?"),
            "clutch_slip_click": ("16X SLOW", "CLUTCH", "SLIPPING!", True, 3, "TOO TIGHT? IT SLIPS"),
            "chuck_three_jaws": ("16X SLOW", "CHUCK", "3 JAWS", True, 4, "WHAT HOLDS THE BIT?"),
            "full_drill_power_flow": ("8X SLOW", "POWER", "18 VOLTS", True, 5, "WHAT POWERS IT?"),
            "drill_real_speed_finish": ("REAL SPEED", "RPM", "15,360", False, None, "256 TURNS / SEC"),
            "verdict_cta_card": ("REAL SPEED", "RPM", "15,360", False, None, None),
        }
        spd_lbl, m_lbl, m_val, is_slow, step_num, plaque_txt = telemetry_cfg.get(
            scene_key, ("REAL SPEED", "RPM", "15,360", False, None, None)
        )

        bg = self.bg_studio_bgr
        if scene_key in ("clutch_slip_click", "motor_high_rpm_low_torque"):
            bg = self.bg_alert_bgr
        elif scene_key in ("planetary_torque_16x", "drill_real_speed_finish", "verdict_cta_card"):
            bg = self.bg_safe_bgr

        cam = Camera3D(eye=(0.2 + 0.25 * math.sin(t * 0.7), 0.7, 7.6), target=(0.0, -0.35, 0.0), fov_deg=42.0)
        sc = Scene3D(cam)
        sc.add_floor_grid(y_level=-2.4, span=8.0, t=t)

        if scene_key == "drill_real_speed_hero":
            self._add_drill_assembly(sc, (-0.55, -0.15, 0.0), spin_angle=t * 28.0, explode=0.0, cutaway=False, scale=1.08)
            # Gold frame & steel screw being driven on the right
            sc.add_box((2.45, -0.20, 0.0), (0.65, 3.20, 0.85), BRASS, metallic=0.65)
            screw_x = 2.02 + 0.14 * beat_progress
            sc.add_cylinder((screw_x - 0.35, -0.15, 0.0), (screw_x + 0.20, -0.15, 0.0), 0.18, 0.12, STEEL_LIGHT, segments=6, metallic=0.90)
            sc.add_arrow_3d((0.6, 0.75, 0.4), (1.7, 0.75, 0.4), AMBER)

        elif scene_key == "bolt_drill_slowdown":
            slow_spin = t * (20.0 * (1.0 - 0.92 * ease_out_cubic(beat_progress)))
            self._add_drill_assembly(sc, (0.35, -0.25, 0.0), spin_angle=slow_spin, explode=0.25 * ease_out_cubic(beat_progress), cutaway=True, scale=0.96)
            add_crash_test_dummy(sc, pos=(-1.95, -1.40, 0.7), scale=0.86, yaw=0.5, pose="brace_impact", emotion="shock", t=t)

        elif scene_key in ("motor_coils_magnet", "motor_high_rpm_low_torque"):
            cam = Camera3D(eye=(0.4, 0.5, 5.4), target=(-0.55, -0.15, 0.0), fov_deg=40.0)
            sc = Scene3D(cam)
            sc.add_floor_grid(y_level=-2.4, span=8.0, t=t)
            spin_rate = 3.2 if scene_key == "motor_coils_magnet" else 14.0
            self._add_drill_assembly(sc, (0.0, -0.15, 0.0), spin_angle=t * spin_rate, explode=0.18, cutaway=True, scale=1.18, show_clutch_springs=False)
            sc.add_arrow_3d((-1.45, 0.65, 0.45), (-0.75, 0.42, 0.35), CYAN)
            sc.add_arrow_3d((-0.15, -0.82, 0.45), (-0.62, -0.52, 0.35), MAG_N)

        elif scene_key in ("planetary_gear_exploded", "planetary_torque_16x"):
            cam = Camera3D(eye=(0.6 * math.sin(beat_progress * 1.1), 0.35, 5.6), target=(0.0, 0.0, 0.0), fov_deg=42.0)
            sc = Scene3D(cam)
            sc.add_floor_grid(y_level=-2.5, span=8.0, t=t)
            self._add_planetary_closeup(sc, spin_angle=t * 3.8)
            if scene_key == "planetary_torque_16x":
                sc.add_arrow_3d((-1.85, 1.2, 0.5), (-0.9, 1.2, 0.5), EMERALD)

        elif scene_key in ("clutch_springs_balls", "clutch_slip_click"):
            cam = Camera3D(eye=(0.4, 0.55, 5.8), target=(0.85, -0.15, 0.0), fov_deg=40.0)
            sc = Scene3D(cam)
            sc.add_floor_grid(y_level=-2.4, span=8.0, t=t)
            slip_v = 1.0 if scene_key == "clutch_slip_click" else 0.0
            self._add_drill_assembly(sc, (-0.2, -0.15, 0.0), spin_angle=t * 4.5, explode=0.45, cutaway=True, clutch_slip=slip_v, scale=1.12, show_clutch_springs=True)
            if slip_v > 0.0:
                add_crash_test_dummy(sc, pos=(-1.85, -1.46, 0.9), scale=0.80, yaw=0.55, pose="relief_wave", emotion="relief", t=t)

        elif scene_key == "chuck_three_jaws":
            cam = Camera3D(eye=(0.3, 0.45, 5.4), target=(1.45, -0.15, 0.0), fov_deg=40.0)
            sc = Scene3D(cam)
            sc.add_floor_grid(y_level=-2.4, span=8.0, t=t)
            self._add_drill_assembly(sc, (-0.35, -0.15, 0.0), spin_angle=t * 4.0, explode=0.32, cutaway=True, scale=1.18, show_clutch_springs=False)
            sc.add_arrow_3d((1.65, 0.78, 0.4), (1.65, 0.28, 0.2), CYAN)
            sc.add_arrow_3d((1.65, -0.98, 0.4), (1.65, -0.45, 0.2), CYAN)

        elif scene_key == "full_drill_power_flow":
            self._add_drill_assembly(sc, (0.0, -0.20, 0.0), spin_angle=t * 10.0, explode=0.28 * (1.0 - beat_progress), cutaway=True, show_power_flow=True, scale=1.08, show_clutch_springs=False)

        elif scene_key == "drill_real_speed_finish":
            self._add_drill_assembly(sc, (-0.35, -0.20, 0.0), spin_angle=t * 28.0, explode=0.0, cutaway=False, scale=1.02)
            sc.add_box((2.35, -0.20, 0.0), (0.55, 2.8, 0.8), BRASS, metallic=0.65)
            add_crash_test_dummy(sc, pos=(-2.15, -1.40, 0.75), scale=0.86, yaw=0.45, pose="relief_wave", emotion="relief", t=t)

        elif scene_key == "verdict_cta_card":
            cam = Camera3D(eye=(0.0, 0.4, 7.6), target=(0.0, -0.5, 0.0), fov_deg=42.0)
            sc = Scene3D(cam)
            sc.add_floor_grid(y_level=-2.45, span=8.0, t=t)
            add_crash_test_dummy(sc, pos=(-1.45, -1.35, 0.5), scale=0.95, yaw=0.38, pose="relief_wave", emotion="relief", t=t)

        bgr = sc.render_to_bgr(bg)
        img.paste(Image.fromarray(cv2.cvtColor(bgr, cv2.COLOR_BGR2RGB)))

        # Sparks on real-speed screw driving & clutch click
        if scene_key in ("drill_real_speed_hero", "drill_real_speed_finish"):
            draw_sparks(draw, 815, 920, t, 14, 140, 140, p, seed=11)

        # Persistent top CAD telemetry bar (Beats 2..12) + Chapter plaque
        if b_idx >= 1:
            draw_telemetry_speed_bar(draw, spd_lbl, overall_progress, m_lbl, m_val, p, self.font_bold, self.font_black, is_slowmo=is_slow)
        if plaque_txt:
            draw_chapter_plaque(draw, plaque_txt, p, self.font_black, step_num=step_num)

        # Comparison bars on torque 16x beat
        if scene_key == "planetary_torque_16x":
            draw_comparison_bars(
                draw,
                x0=96,
                y0=1025,
                width=745,
                height=245,
                items=[
                    ("RAW MOTOR", "1X TORQUE", 0.12, p.amber),
                    ("2-STAGE PLANETARY", "16X TORQUE", 1.0, p.emerald),
                ],
                progress=ease_out_cubic(beat_progress),
                palette=p,
                font_path=self.font_black,
            )
        elif scene_key == "clutch_slip_click":
            draw_pressure_gauge(draw, 735, 1080, 96, 0.88, "CLUTCH", "SLIP SAFE", p, self.font_black, invert_scale=True)
        elif scene_key == "verdict_cta_card":
            draw_diegetic_follow_sign(draw, t, p, self.font_black, self.font_bold, x0=415, y0=605, width=435, height=410)
            draw_cta_buttons(draw, t, p, self.font_black, by=1135)
