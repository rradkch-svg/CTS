"""Episode 11 (v2): Why a 15,360 RPM Drill Doesn't Snap Your Wrist — True 3D Motor (15,360 RPM), 16:1 Planetary Gearbox (960 Bit RPM), NO-Clutch Kickback vs. Spring-Ball Failsafe Slip."""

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
    load_font,
    draw_anchored_label,
    draw_chapter_plaque,
    draw_comment_prompt_card,
    draw_comparison_bars,
    draw_diegetic_follow_sign,
    draw_pressure_gauge,
    draw_sparks,
    draw_telemetry_speed_bar,
)
from cts_factory.engine.projection import clamp, ease_out_cubic
from cts_factory.engine.renderer3d import Camera3D, Scene3D
from cts_factory.episodes.base import EpisodeScene, register_scene

DRILL_YELLOW = (242, 184, 34)
DRILL_GRIP = (32, 42, 58)
STEEL_LIGHT = (196, 212, 232)
STEEL_MID = (120, 138, 166)
STEEL_DARK = (46, 58, 76)
COPPER = (224, 120, 56)
BRASS = (228, 174, 62)
MAG_N = (232, 54, 72)
MAG_S = (38, 148, 240)
CYAN = (0, 212, 255)
EMERALD = (46, 229, 139)
DANGER = (255, 46, 76)
AMBER = (255, 176, 32)


@register_scene("ep11_cordless_drill_planetary_gear")
class CordlessDrillPlanetaryGearScene(EpisodeScene):
    """Articulated 10-beat True 3D Cordless Drill: 15,360 Motor RPM -> 960 Bit RPM (16x Torque), NO-Clutch Wrist Kickback vs. Clutch Failsafe."""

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
        kick_tilt_z: float = 0.0,
        scale: float = 1.0,
        show_clutch_springs: bool = True,
        show_bit: bool = True,
        focus: str | None = None,
    ) -> None:
        """Full 3D 18V cordless drill with kickback tilt support, brushless coils, planetary stage, clutch springs/balls & 3-jaw chuck."""
        cx, cy, cz = center

        # Part-by-part spotlight: the part being explained keeps full colour, every other part is ghosted.
        def _c(part: str, rgb: tuple[int, int, int]) -> tuple[int, int, int]:
            if focus is None or focus == part:
                return rgb
            return tuple(int(v * 0.30 + g * 0.70) for v, g in zip(rgb, (58, 74, 104)))  # type: ignore[return-value]

        def _a(part: str, alpha: float) -> float:
            return alpha if (focus is None or focus == part) else min(alpha, 0.34)

        s = scale
        ck, sk = math.cos(kick_tilt_z), math.sin(kick_tilt_z)

        def _p(dx: float, dy: float, dz: float = 0.0) -> tuple[float, float, float]:
            # Rotate local coordinates around chuck axis pivot when drill kicks backwards!
            px = dx * ck - dy * sk
            py = dx * sk + dy * ck
            return (cx + px * s, cy + py * s, cz + dz * s)

        # 1. Battery pack (18V base) & pistol grip handle
        sc.add_box(_p(-0.55, -1.55, 0.0), (1.35 * s, 0.52 * s, 0.78 * s), _c("body", DRILL_GRIP), rot=(0.0, 0.0, kick_tilt_z), metallic=0.35, texture=None)
        sc.add_box(_p(-0.55, -1.59, 0.40), (1.02 * s, 0.30 * s, 0.04 * s), _c("body", DRILL_YELLOW), rot=(0.0, 0.0, kick_tilt_z), metallic=0.25, texture=None)
        # Handle: tapered housing + rubber grip band with ridges (polished, not a plain block)
        sc.add_cylinder(_p(-0.50, -0.30), _p(-0.63, -1.32), 0.29 * s, 0.25 * s, _c("body", DRILL_YELLOW), segments=20, metallic=0.28)
        sc.add_cylinder(_p(-0.54, -0.66), _p(-0.61, -1.20), 0.315 * s, 0.285 * s, _c("body", DRILL_GRIP), segments=20, metallic=0.18)
        for li in range(3):  # battery charge LEDs
            sc.add_box(_p(-0.88 + 0.30 * li, -1.60, 0.44), (0.16 * s, 0.09 * s, 0.04 * s), _c("body", EMERALD), rot=(0.0, 0.0, kick_tilt_z), metallic=0.1, emissive=0.5, texture=None)
        sc.add_box(_p(-0.24, -0.46, 0.0), (0.20 * s, 0.28 * s, 0.24 * s), _c("body", DANGER), rot=(0.0, 0.0, kick_tilt_z), metallic=0.25, texture=None)

        # 2. Motor housing (rear drum: cutaway reveals copper stator coils + N/S rotor magnet!)
        mx = -0.62
        if not cutaway:
            sc.add_cylinder(_p(mx - 0.62, 0.0), _p(mx + 0.48, 0.0), 0.56 * s, 0.54 * s, _c("motor", DRILL_YELLOW), segments=16, metallic=0.32)
            sc.add_cylinder(_p(mx - 0.66, 0.0), _p(mx - 0.54, 0.0), 0.52 * s, 0.56 * s, _c("motor", DRILL_GRIP), segments=14, metallic=0.45)
            for ri in range(3):  # cooling ribs
                rx_ = mx - 0.30 + ri * 0.26
                sc.add_cylinder(_p(rx_, 0.0), _p(rx_ + 0.035, 0.0), 0.575 * s, 0.575 * s, _c("motor", (120, 92, 20)), segments=16, metallic=0.3)
        else:
            sc.add_box(_p(mx - 0.08, 0.0, -0.46), (1.05 * s, 1.05 * s, 0.14 * s), _c("motor", DRILL_YELLOW), rot=(0.0, 0.0, kick_tilt_z), metallic=0.30, texture=None)
            for i in range(4):
                ang = i * (math.pi * 0.5) + math.pi * 0.25
                cy_c = math.sin(ang) * 0.42
                cz_c = math.cos(ang) * 0.34
                em = 0.48 * (0.5 + 0.5 * math.sin(spin_angle * 2.0 + i * 1.57))
                sc.add_cylinder(_p(mx - 0.42, cy_c, cz_c), _p(mx + 0.32, cy_c, cz_c), 0.14 * s, 0.14 * s, _c("motor", COPPER), segments=8, metallic=0.72, emissive=em)
            sc.add_box(_p(mx - 0.05, 0.0, 0.0), (0.68 * s, 0.24 * s, 0.22 * s), _c("motor", MAG_N), rot=(spin_angle, 0.0, kick_tilt_z), metallic=0.55, texture=None)
            sc.add_box(_p(mx - 0.05, 0.0, 0.0), (0.66 * s, 0.22 * s, 0.24 * s), _c("motor", MAG_S), rot=(spin_angle + math.pi * 0.5, 0.0, kick_tilt_z), metallic=0.55, texture=None)

        # Central motor drive shaft
        shaft_end = 1.75 + explode * 1.45
        sc.add_cylinder(_p(mx - 0.30, 0.0), _p(shaft_end, 0.0), 0.08 * s, 0.08 * s, _c("motor", STEEL_LIGHT), segments=8, metallic=0.88)

        # 3. Planetary gearbox stage (exploded along +X)
        gx = 0.28 + explode * 0.55
        sc.add_cylinder(_p(gx - 0.18, 0.0), _p(gx + 0.18, 0.0), 0.54 * s, 0.54 * s, _c("gearbox", STEEL_DARK), segments=8, metallic=0.65, alpha=_a("gearbox", 0.42 if cutaway else 1.0))
        if cutaway or explode > 0.10:
            sc.add_cylinder(_p(gx - 0.11, 0.0), _p(gx + 0.11, 0.0), 0.21 * s, 0.21 * s, _c("gearbox", BRASS), segments=10, metallic=0.84)
            carrier_ang = spin_angle * 0.0625  # exact 16:1 reduction!
            for k in range(3):
                pa = carrier_ang + k * (2.0 * math.pi / 3.0)
                py = math.sin(pa) * 0.33
                pz = math.cos(pa) * 0.33
                sc.add_cylinder(_p(gx - 0.10, py, pz), _p(gx + 0.10, py, pz), 0.16 * s, 0.16 * s, _c("gearbox", STEEL_LIGHT), segments=8, metallic=0.84)

        # 4. Torque clutch collar + helical compression springs + ball bearings
        clx = 0.82 + explode * 1.05
        sc.add_cylinder(_p(clx - 0.18, 0.0), _p(clx + 0.20, 0.0), 0.50 * s, 0.48 * s, _c("clutch", DRILL_GRIP), segments=8, metallic=0.45, alpha=_a("clutch", 0.40 if cutaway else 1.0))
        sc.add_cylinder(_p(clx + 0.04, 0.0), _p(clx + 0.18, 0.0), 0.51 * s, 0.51 * s, _c("clutch", DRILL_YELLOW), segments=8, metallic=0.35, alpha=_a("clutch", 0.48 if cutaway else 1.0))
        if show_clutch_springs and (cutaway or explode > 0.15):
            for k in range(3):
                ca = k * (2.0 * math.pi / 3.0) + 0.4
                by = math.sin(ca) * 0.34
                bz = math.cos(ca) * 0.34
                hop = 0.10 * abs(math.sin(clutch_slip * 20.0 + k)) if clutch_slip > 0.0 else 0.0
                sc.add_coil_spring(_p(clx - 0.26, by, bz), _p(clx + 0.04 - hop, by, bz), coil_radius=0.065 * s, wire_radius=0.018 * s, turns=2, rgb=_c("clutch", STEEL_LIGHT))
                sc.add_sphere(_p(clx + 0.10 - hop, by, bz), 0.072 * s, _c("clutch", EMERALD) if clutch_slip > 0.0 else _c("clutch", STEEL_LIGHT), metallic=0.90)

        # 5. 3-Jaw Chuck + Hex Screwdriver Bit
        chkx = 1.40 + explode * 1.45
        sc.add_cylinder(_p(chkx - 0.26, 0.0), _p(chkx + 0.34, 0.0), 0.40 * s, 0.30 * s, _c("chuck", STEEL_DARK), segments=10, metallic=0.72, alpha=_a("chuck", 0.38 if cutaway else 1.0))
        for k in range(3):
            ja = spin_angle * 0.0625 + k * (2.0 * math.pi / 3.0)
            p_in = _p(chkx + 0.36, math.sin(ja) * 0.10, math.cos(ja) * 0.10)
            p_out = _p(chkx - 0.18, math.sin(ja) * 0.24, math.cos(ja) * 0.24)
            sc.add_cylinder(p_out, p_in, 0.065 * s, 0.055 * s, _c("chuck", STEEL_LIGHT), segments=8, metallic=0.86)
        for ki in range(5):  # knurled chuck sleeve
            kx = chkx - 0.16 + ki * 0.085
            kr = 0.405 - 0.10 * ((kx - (chkx - 0.26)) / 0.6)
            sc.add_cylinder(_p(kx, 0.0), _p(kx + 0.022, 0.0), kr * s, kr * s, _c("chuck", (28, 36, 52)), segments=14, metallic=0.5, alpha=_a("chuck", 0.38 if cutaway else 1.0))
        if show_bit:
            sc.add_cylinder(_p(chkx + 0.26, 0.0), _p(chkx + 1.15, 0.0), 0.072 * s, 0.055 * s, _c("chuck", STEEL_LIGHT), segments=6, metallic=0.92)
            sc.add_cylinder(_p(chkx + 1.15, 0.0), _p(chkx + 1.32, 0.0), 0.055 * s, 0.015 * s, _c("chuck", STEEL_MID), segments=4, metallic=0.90)

    def _add_clutch_closeup(self, sc: Scene3D, t: float, mode: str, setting: float) -> dict:
        """Working clutch model (side cutaway): driver plate with 3 balls, bit-side plate with 3 notches,
        3 springs squeezed by the numbered dial. mode='locked': both plates turn together.
        mode='slip': bit-side plate stops, balls ride out of the notches (springs compress) and snap into the next notch (CLICK)."""
        pitch = 2.0 * math.pi / 3.0
        drive = t * (1.3 if mode == "locked" else 4.2)
        out = drive if mode == "locked" else 0.35
        rel = drive - out
        frac = (rel / pitch) % 1.0
        if mode == "slip":
            ramp = frac / 0.8 if frac < 0.8 else (1.0 - frac) / 0.2
            ramp = max(0.0, min(1.0, ramp))
            lift = 0.22 * (ramp * ramp * (3.0 - 2.0 * ramp))
        else:
            lift = 0.0
        xl0, xl1 = -0.95, -0.68
        ball_x = xl1 + 0.05
        xf = -0.40 + lift
        xb = xf + 0.26
        nut_x = 1.62 - 0.115 * setting
        R = 1.15
        rr = 0.74
        # gearbox output shaft + driver plate (spins, yellow)
        sc.add_cylinder((-1.75, 0.0, 0.0), (xl0, 0.0, 0.0), 0.16, 0.16, STEEL_LIGHT, segments=12, metallic=0.85)
        sc.add_cylinder((xl0, 0.0, 0.0), (xl1, 0.0, 0.0), R, R, DRILL_YELLOW, segments=36, metallic=0.30)
        sc.add_box((xl0 + 0.135, R * math.sin(drive), R * math.cos(drive)), (0.32, 0.12, 0.12), DANGER, rot=(drive, 0.0, 0.0), metallic=0.2, texture=None)
        # bit-side plate (blue-grey) with 3 notches
        sc.add_cylinder((xf, 0.0, 0.0), (xb, 0.0, 0.0), R, R, (84, 112, 150), segments=36, metallic=0.55)
        sc.add_box((xf + 0.13, R * math.sin(out), R * math.cos(out)), (0.32, 0.12, 0.12), CYAN, rot=(out, 0.0, 0.0), metallic=0.2, emissive=0.4, texture=None)
        for k in range(3):
            na = out + k * pitch
            sc.add_cylinder((xf - 0.012, rr * math.sin(na), rr * math.cos(na)), (xf + 0.01, rr * math.sin(na), rr * math.cos(na)), 0.21, 0.21, (14, 20, 32), segments=14, metallic=0.1)
        ball_pts = []
        for k in range(3):
            ba = drive + k * pitch
            bp = (ball_x, rr * math.sin(ba), rr * math.cos(ba))
            ball_pts.append(bp)
            sc.add_sphere(bp, 0.21, EMERALD if (mode == "slip" and lift > 0.03) else STEEL_LIGHT, metallic=0.92)
        # springs push the bit-side plate toward the balls; dial (nut) sets how hard
        spring_pts = []
        for k in range(3):
            sa = out + k * pitch + pitch * 0.5
            sy, sz = 0.80 * math.sin(sa), 0.80 * math.cos(sa)
            sc.add_coil_spring((xb, sy, sz), (nut_x, sy, sz), coil_radius=0.11, wire_radius=0.032, turns=6, rgb=(255, 210, 90))
            spring_pts.append((0.5 * (xb + nut_x), sy, sz))
        # dial (adjustment collar) with tick marks
        sc.add_cylinder((nut_x, 0.0, 0.0), (nut_x + 0.34, 0.0, 0.0), R + 0.06, R + 0.06, DRILL_GRIP, segments=36, metallic=0.40)
        for ti in range(10):
            ta = ti * (2.0 * math.pi / 10.0)
            sc.add_box((nut_x + 0.17, (R + 0.06) * math.sin(ta), (R + 0.06) * math.cos(ta)), (0.30, 0.07, 0.07), STEEL_LIGHT, rot=(ta, 0.0, 0.0), metallic=0.3, texture=None)
        # output spindle toward the chuck
        sc.add_cylinder((nut_x + 0.34, 0.0, 0.0), (2.35, 0.0, 0.0), 0.22, 0.30, STEEL_MID, segments=14, metallic=0.80)
        return {"frac": frac, "lift": lift, "ball": max(ball_pts, key=lambda q: q[2]), "spring": spring_pts[0], "nut": (nut_x + 0.17, R + 0.06, 0.0), "plate_l": (xl0 + 0.1, R, 0.0), "plate_r": (xb - 0.1, R, 0.0)}

    def _add_planetary_closeup(self, sc: Scene3D, spin_angle: float) -> None:
        """Giant macro 3D planetary gear cutaway: fast brass sun gear + 3 steel planets + toothed outer ring."""
        rot_front = (0.0, 0.22, 0.0)
        # F02: continuous ring (touching chord segments) + inward teeth that mesh with the planets.
        n_seg = 36
        chord = 2.0 * 1.62 * math.sin(math.pi / n_seg) * 1.06
        for i in range(n_seg):
            a = i * (2.0 * math.pi / n_seg)
            px = math.cos(a) * 1.62
            py = math.sin(a) * 1.62
            sc.add_box((px, py, 0.0), (0.22, chord, 0.56), STEEL_DARK, rot=(0.0, 0.0, a), metallic=0.72, texture=None)
        for i in range(24):
            a = i * (2.0 * math.pi / 24.0) + 0.06
            tx = math.cos(a) * 1.42
            ty = math.sin(a) * 1.42
            sc.add_box((tx, ty, 0.0), (0.16, 0.13, 0.44), STEEL_MID, rot=(0.0, 0.0, a), metallic=0.80, texture=None)

        sc.add_gear_3d((0.0, 0.0, 0.08), 0.52, 0.46, 10, spin_angle, BRASS, rot=rot_front, metallic=0.86)
        carrier_ang = spin_angle * 0.25
        for k in range(3):
            pa = carrier_ang + k * (2.0 * math.pi / 3.0)
            px = math.cos(pa) * 0.94
            py = math.sin(pa) * 0.94
            sc.add_gear_3d((px, py, 0.08), 0.44, 0.42, 9, -spin_angle * 0.75, STEEL_LIGHT, rot=rot_front, metallic=0.88)
            sc.add_cylinder((0.0, 0.0, 0.36), (px, py, 0.36), 0.08, 0.08, DANGER, segments=10, metallic=0.45)
            sc.add_sphere((px, py, 0.38), 0.13, AMBER, metallic=0.72)
        sc.add_sphere((0.0, 0.0, 0.38), 0.16, DANGER, metallic=0.55)

    def render_cover_hero(self, img: Image.Image, draw: ImageDraw.ImageDraw, is_cover: bool = True) -> None:
        assert self.palette is not None and self.bg_studio_bgr is not None
        if is_cover:
            cam = Camera3D(eye=(0.15, 0.70, 9.1), target=(-0.15, 0.20, 0.0), fov_deg=42.0)
            sc = Scene3D(cam)
            sc.add_floor_grid(y_level=-2.35, span=8.0, t=0.4)
            self._add_drill_assembly(sc, center=(-0.22, 0.25, 0.0), spin_angle=0.8, explode=0.32, cutaway=True, scale=0.86)
            add_crash_test_dummy(sc, pos=(-1.72, -1.05, 0.75), scale=0.76, yaw=0.48, pose="brace_impact", emotion="shock", t=0.4)
        else:
            cam = Camera3D(eye=(0.3, 0.85, 7.8), target=(0.0, -0.35, 0.0), fov_deg=42.0)
            sc = Scene3D(cam)
            sc.add_floor_grid(y_level=-2.35, span=8.0, t=0.4)
            self._add_drill_assembly(sc, center=(-0.25, -0.35, 0.0), spin_angle=0.8, explode=0.42, cutaway=True, scale=1.06)
            add_crash_test_dummy(sc, pos=(-2.20, -1.32, 0.8), scale=0.88, yaw=0.45, pose="brace_impact", emotion="shock", t=0.4)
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
        _, scene_key = self.beat_map.get(beat_id, ("ISO_WIDE", "drill_wrist_risk_hero"))
        b_idx = self.beat_index.get(beat_id, 0)
        overall_progress = (b_idx + beat_progress) / max(1.0, float(len(self.beat_index)))

        # Sprint 1 (E1/E3/E4/E7):
        # - Strict semantic colors: info (cyan) = ALL numeric/data readings (RPM, ratio, dial);
        #   attn (amber) = attention; danger (red) = ONLY failure/risk (WRIST SNAP!); safe (green) = ONLY resolved/safe.
        # - Exact 3 engineering steps (1/3 Motor, 2/3 16:1 Planetary Gearbox, 3/3 Spring-Ball Clutch).
        # - Compact strings guarantee >=30px in telemetry bar and >=40px in chapter plaques!
        # Tuple: (speed_label, metric_label, metric_value, is_slow, status, step_num, plaque_txt)
        telemetry_cfg: dict[str, tuple[str, str, str, bool, str, int | None, str | None]] = {
            "drill_wrist_risk_hero": ("1X REAL", "MOTOR", "15,360", False, "info", None, None),
            "bolt_drill_slowdown": ("1024X", "MOTOR", "15,360", True, "info", 0, "WHAT'S INSIDE?"),
            "motor_coils_magnet": ("512X", "MOTOR", "15,360", True, "info", 1, "FAST... BUT WEAK?"),
            "planetary_gear_exploded": ("128X", "RATIO", "16:1 DROP", True, "info", 2, "HOW TO ADD TORQUE?"),
            "planetary_torque_16x": ("64X", "BIT", "960 RPM", True, "info", 2, "16X TORQUE GAIN"),
            "no_clutch_wrist_snap": ("ALERT!", "RISK", "WRIST SNAP", False, "danger", 2, "NO CLUTCH = SNAP!"),
            "clutch_springs_balls": ("32X", "DIAL", "SETTING 4", True, "info", 3, "WHY THE NUMBERS?"),
            "clutch_slip_click": ("16X", "CLUTCH", "SLIP SAFE", True, "safe", 3, "WITH CLUTCH: SAVED!"),
            "drill_real_speed_finish": ("1X REAL", "BIT", "960 RPM", False, "info", 3, "MOTOR 15K -> BIT 960"),
            "verdict_cta_card": ("", "", "", False, "info", None, None),
        }
        spd_lbl, m_lbl, m_val, is_slow, status, step_num, plaque_txt = telemetry_cfg.get(
            scene_key, ("1X REAL", "BIT", "960 RPM", False, "info", 3, None)
        )

        bg = self.bg_studio_bgr
        if scene_key in ("drill_wrist_risk_hero", "no_clutch_wrist_snap"):
            bg = self.bg_alert_bgr
        elif scene_key in ("clutch_slip_click", "drill_real_speed_finish", "verdict_cta_card"):
            bg = self.bg_safe_bgr

        cam = Camera3D(eye=(0.2 + 0.25 * math.sin(t * 0.7), 0.7, 7.6), target=(0.0, -0.35, 0.0), fov_deg=42.0)
        sc = Scene3D(cam)
        sc.add_floor_grid(y_level=-2.4, span=8.0, t=t)

        if scene_key == "drill_wrist_risk_hero":
            # F07/F09: wood + chuck fully inside frame; BOLT hands inside left margin.
            cam = Camera3D(eye=(0.15, 0.7, 8.0), target=(0.0, -0.35, 0.0), fov_deg=42.0)
            sc = Scene3D(cam)
            sc.add_floor_grid(y_level=-2.4, span=8.0, t=t)
            strain = 0.14 * math.sin(t * 28.0) * beat_progress
            self._add_drill_assembly(sc, (-0.45, -0.15, 0.0), spin_angle=t * 30.0, explode=0.0, cutaway=False, kick_tilt_z=strain, scale=1.04)
            sc.add_box((2.20, -0.20, 0.0), (0.65, 3.20, 0.85), BRASS, metallic=0.65, texture=None)
            sc.add_cylinder((1.75, -0.15, 0.0), (2.05, -0.15, 0.0), 0.18, 0.12, STEEL_LIGHT, segments=6, metallic=0.90)
            sc.add_arrow_3d((0.40, 0.82, 0.45), (-0.70, 1.15, 0.45), DANGER, shaft_r=0.06, head_r=0.16)
            kick_label = ((-0.15, 1.45, 0.45))
            add_crash_test_dummy(sc, pos=(-1.90, -1.40, 0.75), scale=0.86, yaw=0.55, pose="brace_impact", emotion="shock", t=t)

        elif scene_key == "bolt_drill_slowdown":
            # Vertical exploded assembly (motor on top, bit pointing down) clear of lower caption zone (R6).
            ex_s, ex_cx, ex_cy = 0.84, -0.55, 1.50
            cam = Camera3D(eye=(0.0, 0.0, 8.1), target=(0.0, -0.05, 0.0), fov_deg=42.0)
            sc = Scene3D(cam)
            sc.add_floor_grid(y_level=-2.9, span=8.0, t=t)
            ex_u = ease_out_cubic(clamp(beat_progress / 0.45))
            slow_spin = t * (20.0 * (1.0 - 0.92 * ease_out_cubic(beat_progress)))
            self._add_drill_assembly(sc, (ex_cx, ex_cy, 0.0), spin_angle=slow_spin, explode=1.0 * ex_u, cutaway=True, scale=ex_s, show_bit=True, kick_tilt_z=-math.pi / 2.0)
            if ex_u > 0.25:  # dashed assembly axis
                y_a, y_b = ex_cy + 1.0 * ex_s, ex_cy - (1.40 + 1.45 * ex_u + 1.32) * ex_s
                n_d = 30
                for di in range(0, n_d, 2):
                    ya = y_a + (y_b - y_a) * di / n_d
                    yb = y_a + (y_b - y_a) * (di + 0.6) / n_d
                    sc.add_line_3d((ex_cx, ya, 0.0), (ex_cx, yb, 0.0), (0, 212, 255), width=3, depth_bias=-0.4)
            # Grounded cleanly on lower-right stage above lower caption band (R6)
            add_crash_test_dummy(sc, pos=(1.38, -1.78, 0.9), scale=0.56, yaw=-0.45, pose="point_right", emotion="engineer", t=t)
            exploded_tags = [
                ("MOTOR", -0.62),
                ("GEARBOX", 0.28 + 0.55 * ex_u),
                ("CLUTCH", 0.82 + 1.05 * ex_u),
                ("CHUCK", 1.40 + 1.45 * ex_u),
            ]

        elif scene_key == "motor_coils_magnet":
            # R6: raise drill slightly so battery pack stays clear of lower captions (y <= 1340).
            cam = Camera3D(eye=(0.35, 0.45, 5.8), target=(0.35, -0.25, 0.0), fov_deg=40.0)
            sc = Scene3D(cam)
            sc.add_floor_grid(y_level=-2.4, span=8.0, t=t)
            self._add_drill_assembly(sc, (0.0, 0.28, 0.0), spin_angle=t * 10.0, explode=0.0, cutaway=True, scale=0.95, show_clutch_springs=False, show_bit=False, focus="motor")

        elif scene_key in ("planetary_gear_exploded", "planetary_torque_16x"):
            # E5 Keep-out: lift gears upward on planetary_torque_16x so bottom comparison panel NEVER overlaps a tooth!
            z_cam = 5.6 if scene_key == "planetary_gear_exploded" else 6.25
            ty = 0.0 if scene_key == "planetary_gear_exploded" else -1.02
            cam = Camera3D(eye=(0.65 * math.sin(beat_progress * 1.4), 0.35, z_cam), target=(0.0, ty, 0.0), fov_deg=42.0)
            sc = Scene3D(cam)
            sc.add_floor_grid(y_level=-2.8, span=8.0, t=t)
            self._add_planetary_closeup(sc, spin_angle=t * (4.2 if scene_key == "planetary_gear_exploded" else 2.8))

        elif scene_key == "no_clutch_wrist_snap":
            kick_u = ease_out_cubic(clamp((beat_progress - 0.18) / 0.55))
            shake = 0.06 * math.sin(t * 42.0) * kick_u
            cam = Camera3D(eye=(0.15 + shake, 0.62, 8.0), target=(0.0, -0.25, 0.0), fov_deg=42.0)
            sc = Scene3D(cam)
            sc.add_floor_grid(y_level=-2.4, span=8.0, t=t)
            kick_ang = 0.58 * kick_u
            self._add_drill_assembly(sc, (-0.10, -0.20, 0.0), spin_angle=0.4, explode=0.0, cutaway=False, kick_tilt_z=kick_ang, scale=1.00)
            sc.add_box((2.30, -0.20, 0.0), (0.65, 3.0, 0.85), BRASS, metallic=0.65, texture=None)
            sc.add_cylinder((1.90, -0.20, 0.0), (2.20, -0.20, 0.0), 0.18, 0.12, DANGER, segments=6, metallic=0.85, emissive=0.55)
            sc.add_arrow_3d((0.30, 0.85, 0.5), (-1.10, 1.35, 0.5), DANGER, shaft_r=0.075, head_r=0.19)
            kick_label = (-0.40, 1.65, 0.5)
            add_crash_test_dummy(sc, pos=(-1.50 - 0.15 * kick_u, -1.38 + 0.12 * kick_u, 0.72), scale=0.84, yaw=0.58, pose="panic_freefall", emotion="shock", tilt_z=0.20 * kick_u, t=t)

        elif scene_key in ("clutch_springs_balls", "clutch_slip_click"):
            cam = Camera3D(eye=(1.55, 1.1, 7.1), target=(0.25, -0.82, 0.0), fov_deg=40.0)
            sc = Scene3D(cam)
            sc.add_floor_grid(y_level=-2.05, span=8.0, t=t)
            slip_v = 1.0 if scene_key == "clutch_slip_click" else 0.0
            # dial walks 1 -> 4 on the explain beat, stays on 4 on the slip beat
            dial = 4.0 if slip_v > 0.0 else 1.0 + 3.0 * clamp((beat_progress - 0.18) / 0.5)
            dial_i = int(round(dial))
            clutch_info = self._add_clutch_closeup(sc, t, "slip" if slip_v > 0.0 else "locked", dial)
            if slip_v > 0.0:
                # R5: position BOLT cleanly in lower-left so right-aligned action banner & dial plate never cross him
                add_crash_test_dummy(sc, pos=(-1.52, -2.05, 0.95), scale=0.54, yaw=0.42, pose="relief_wave", emotion="relief", t=t)

        elif scene_key == "drill_real_speed_finish":
            cam = Camera3D(eye=(0.15, 0.7, 8.0), target=(0.0, -0.35, 0.0), fov_deg=42.0)
            sc = Scene3D(cam)
            sc.add_floor_grid(y_level=-2.4, span=8.0, t=t)
            self._add_drill_assembly(sc, (-0.55, -0.20, 0.0), spin_angle=t * 28.0, explode=0.0, cutaway=False, scale=1.02)
            sc.add_box((2.10, -0.20, 0.0), (0.55, 2.8, 0.8), BRASS, metallic=0.65, texture=None)
            add_crash_test_dummy(sc, pos=(-1.95, -1.40, 0.75), scale=0.86, yaw=0.45, pose="relief_wave", emotion="relief", t=t)

        elif scene_key == "verdict_cta_card":
            cam = Camera3D(eye=(0.0, 0.4, 7.6), target=(0.0, -0.5, 0.0), fov_deg=42.0)
            sc = Scene3D(cam)
            sc.add_floor_grid(y_level=-2.45, span=8.0, t=t)
            # R3: BOLT stands completely unobstructed on left while Follow + Comment cards stack on right (x=368..852)
            add_crash_test_dummy(sc, pos=(-1.74, -1.35, 0.5), scale=0.85, yaw=0.40, pose="relief_wave", emotion="relief", t=t)

        bgr = sc.render_to_bgr(bg)
        img.paste(Image.fromarray(cv2.cvtColor(bgr, cv2.COLOR_BGR2RGB)))

        if scene_key in ("drill_wrist_risk_hero", "no_clutch_wrist_snap", "drill_real_speed_finish"):
            tip_u, tip_v, _, _ = cam.project_point((1.85, -0.20, 0.0))
            draw_sparks(draw, int(tip_u), int(tip_v + 120), t, 16, 150, 150, p, seed=11)

        # F06 / H-07: anchor a label to the kickback arrow (G2: no unlabeled arrows).
        if scene_key in ("drill_wrist_risk_hero", "no_clutch_wrist_snap"):
            ku, kv, _, _ = cam.project_point(kick_label)
            draw_anchored_label(draw, "KICKBACK", int(ku), int(kv), DANGER, self.font_black, size=38)

        # Exploded-view part tags: right-side plates with horizontal leader lines (inside x<=852 safe zone)
        if scene_key == "bolt_drill_slowdown" and beat_progress >= 0.46:
            for ti, (tname, lx) in enumerate(exploded_tags):
                if beat_progress < 0.46 + 0.07 * ti:
                    continue
                tu, tv, _, _ = cam.project_point((ex_cx, ex_cy - lx * ex_s, 0.0))
                draw_anchored_label(draw, tname, 735, int(tv), CYAN, self.font_black, size=34, anchor_pt=(int(tu) + 65, int(tv)))

        # Clutch close-up overlay: fixed non-overlapping lanes (R4) + right-aligned lower banner clear of BOLT (R5)
        if scene_key in ("clutch_springs_balls", "clutch_slip_click"):
            def _tag_fixed(pt: tuple[float, float, float], text: str, lab_x: int, lab_y: int, col: tuple[int, int, int] = CYAN, size: int = 32) -> None:
                tu, tv, _, _ = cam.project_point(pt)
                draw_anchored_label(draw, text, lab_x, lab_y, col, self.font_black, size=size, anchor_pt=(int(tu), int(tv)))

            if scene_key == "clutch_springs_balls":
                if beat_progress >= 0.10:
                    _tag_fixed(clutch_info["ball"], "BALL", 155, 505, CYAN, size=32)
                if beat_progress >= 0.20:
                    _tag_fixed(clutch_info["spring"], "SPRING", 465, 475, AMBER, size=32)
                if beat_progress >= 0.30:
                    _tag_fixed(clutch_info["nut"], "DIAL", 765, 555, CYAN, size=32)
            else:
                _tag_fixed(clutch_info["plate_l"], "MOTOR: SPINS", 225, 495, (242, 184, 34), size=30)
                _tag_fixed(clutch_info["plate_r"], "BIT: STOPS", 720, 495, CYAN, size=30)

            f_n = load_font(self.font_black, 42)
            parts = [(dgt, draw.textlength(dgt + "   ", font=f_n)) for dgt in "12345"]
            tw = sum(w for _, w in parts) - draw.textlength("   ", font=f_n)
            center_x = 460 if scene_key == "clutch_springs_balls" else 590
            px0 = int(max(90, min(center_x - tw / 2, 845 - tw - 24)))
            py0 = 1045
            draw.rounded_rectangle([px0 - 18, py0 - 10, px0 + tw + 18, py0 + 60], radius=12, fill=(14, 20, 34), outline=CYAN, width=3)
            x_cur = px0
            for dgt, w in parts:
                draw.text((x_cur, py0), dgt, font=f_n, fill=CYAN if int(dgt) == dial_i else (255, 255, 255))
                x_cur += w

            if scene_key == "clutch_springs_balls":
                draw_anchored_label(draw, "TIGHTER SPRING = HARDER TO SLIP", 455, 1170, CYAN, self.font_black, size=32)
            else:
                # R5: strictly right of BOLT (x >= 330..852) and above lower caption band
                draw_anchored_label(draw, "BALLS POP OUT & SLIP!", 590, 1165, EMERALD, self.font_black, size=32)
                if clutch_info["frac"] > 0.82:
                    draw_anchored_label(draw, "CLICK!", 660, 1265, EMERALD, self.font_black, size=52)

        # E6 / H-06: NO residual telemetry HUD on verdict_cta_card!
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
                status=status,
                current_step=step_num,
                total_steps=3,
            )
        if plaque_txt:
            p_acc = SEMANTIC_TOKENS[status]
            draw_chapter_plaque(draw, plaque_txt, p, self.font_black, step_num=step_num if step_num and step_num > 0 else None, accent=p_acc)

        # E2 / H-10 / H-11: Q->A delayed reveal (>=0.22), exact 1:16 proportional bars in lower keep-out zone
        if scene_key == "planetary_torque_16x" and beat_progress >= 0.22:
            reveal_p = clamp((beat_progress - 0.22) / 0.45)
            draw_comparison_bars(
                draw,
                x0=76,
                y0=1100,
                width=770,
                height=230,
                items=[
                    ("MOTOR: 15,360 RPM", "1X TORQUE", 0.0625, SEMANTIC_TOKENS["info"]),
                    ("BIT: 960 RPM (16:1)", "16X TORQUE", 1.0, SEMANTIC_TOKENS["info"]),
                ],
                progress=reveal_p,
                palette=p,
                font_path=self.font_black,
            )
        elif scene_key == "verdict_cta_card":
            # E6 / H-06 / R3: Clean end-card — zero HUD, BOLT unobstructed on left, Follow + Comment stacked on right!
            draw_diegetic_follow_sign(draw, t, p, self.font_black, self.font_bold, x0=368, y0=415, width=484, height=465)
            draw_comment_prompt_card(
                draw,
                question="USE A DRILL WITH NO CLUTCH?",
                palette=p,
                font_black=self.font_black,
                font_bold=self.font_bold,
                y0=915,
                prompt="ANSWER IN THE COMMENTS",
                x0=368,
                x1=852,
            )
