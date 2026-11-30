"""Episode 12 (v2): An Airbag EXPLODES Faster Than You Blink — Exploded Steering Hub, Animated MEMS Comb Sensor, Solid Propellant + Mesh Inflator, Tear-Seam Burst & Rear-Vented Cushion."""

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
    draw_sparks,
    draw_telemetry_speed_bar,
    load_font,
)
from cts_factory.engine.projection import clamp, ease_out_cubic
from cts_factory.engine.renderer3d import Camera3D, Scene3D
from cts_factory.episodes.base import EpisodeScene, register_scene

CAR_NAVY = (32, 46, 72)
DASH_DARK = (40, 54, 78)
TRIM_DARK = (24, 34, 52)
STEEL_LIGHT = (206, 222, 240)
STEEL_MID = (122, 144, 174)
STEEL_DARK = (52, 66, 88)
GOLD = (240, 188, 62)
COPPER = (224, 122, 54)
NYLON_BAG = (226, 234, 246)
NYLON_FOLD = (182, 196, 218)
AMBER = (255, 148, 28)
CYAN = (0, 212, 255)
EMERALD = (46, 229, 139)
DANGER = (255, 46, 76)
CONCRETE = (128, 138, 152)


@register_scene("ep12_car_airbag_explosion")
class CarAirbagExplosionScene(EpisodeScene):
    """Articulated 12-beat True 3D Car Airbag 30ms Deployment: Exploded Hub, MEMS Comb, Inflator Mesh, Tear Seam & Rear Vents."""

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
        deflate: float = 0.0,
        t: float = 0.0,
    ) -> dict[str, tuple[float, float, float]]:
        """Full side-cutaway 3D sedan: painted body shell, wheels/tires/rims, hood/headlight, arched roof & translucent windshield, trunk/taillight, pedals, elevated BOLT with bent legs, and clean airbag."""
        CAR_PAINT = (38, 108, 186)
        CAR_PAINT_DARK = (24, 68, 126)
        TIRE_BLACK = (20, 24, 32)
        GLASS_BLUE = (110, 210, 248)

        # 1. Underbody chassis + painted side rocker sill
        sc.add_box((-0.15, -1.72, 0.0), (4.55, 0.24, 1.56), CAR_NAVY, metallic=0.42, texture=None)
        sc.add_box((-0.15, -1.66, 0.72), (4.45, 0.16, 0.14), CAR_PAINT, metallic=0.58, texture="painted_metal")
        # Far-side cabin wall (gives unmistakable enclosed car interior depth in cutaway!)
        sc.add_box((-0.25, -0.82, -0.76), (3.55, 1.44, 0.10), CAR_PAINT_DARK, metallic=0.45, texture=None)
        sc.add_box((-0.25, 0.44, -0.74), (2.25, 0.96, 0.06), GLASS_BLUE, metallic=0.20, alpha=0.20, texture=None)

        # 2. Rear trunk deck + painted rear quarter panel + glowing red taillight
        sc.add_box((-2.08, -0.88, 0.0), (0.82, 1.32, 1.52), CAR_PAINT, metallic=0.55, texture="painted_metal")
        sc.add_box((-2.48, -0.52, 0.34), (0.08, 0.30, 0.62), DANGER, emissive=0.72, texture=None)
        sc.add_box((-2.46, -1.42, 0.0), (0.14, 0.34, 1.56), TRIM_DARK, metallic=0.35, texture=None)

        # 3. Sleek front hood (crumple zone) + front fender + bumper + glowing LED headlight!
        sc.add_box((1.50, -0.92, 0.0), (1.42, 1.12, 1.52), CAR_PAINT, metallic=0.55, texture="painted_metal")
        sc.add_box((1.46, -0.34, 0.0), (1.48, 0.16, 1.54), CAR_PAINT, rot=(0.0, 0.0, -0.11), metallic=0.62, texture="painted_metal")
        sc.add_box((2.22, -1.36, 0.0), (0.16, 0.40, 1.58), TRIM_DARK, metallic=0.35, texture=None)
        sc.add_box((2.20, -0.68, 0.46), (0.12, 0.22, 0.48), (255, 240, 185), emissive=0.88, texture=None)
        sc.add_box((2.21, -1.00, 0.0), (0.08, 0.26, 0.88), STEEL_DARK, metallic=0.75, texture=None)

        # 4. Sleek sedan roofline + angled A/C pillars + translucent windshield & rear glass
        sc.add_box((-0.36, 1.12, 0.0), (1.76, 0.15, 1.44), CAR_PAINT, metallic=0.62, texture="painted_metal")
        for pz in (-0.66, 0.66):
            sc.add_cylinder((0.96, -0.24, pz), (0.42, 1.10, pz), 0.072, 0.068, CAR_PAINT, segments=12, metallic=0.60)
            sc.add_cylinder((-1.88, -0.20, pz), (-1.16, 1.10, pz), 0.078, 0.072, CAR_PAINT, segments=12, metallic=0.60)
        sc.add_box((0.69, 0.44, 0.0), (0.08, 1.44, 1.28), GLASS_BLUE, rot=(0.0, 0.0, 0.39), metallic=0.25, alpha=0.28, texture=None)
        sc.add_box((-1.52, 0.45, 0.0), (0.08, 1.46, 1.28), GLASS_BLUE, rot=(0.0, 0.0, -0.49), metallic=0.25, alpha=0.24, texture=None)
        # Far-side B-pillar only so driver stays 100% unobstructed
        sc.add_cylinder((-0.60, -0.22, -0.68), (-0.60, 1.08, -0.68), 0.065, 0.065, TRIM_DARK, segments=10, metallic=0.50)

        # 5. Front & Rear Wheels (black rubber tires + brushed alloy rims + lug hubs!)
        for wx in (-1.56, 1.54):
            for wz_off, z_sign in ((0.76, 1.0), (-0.76, -1.0)):
                sc.add_cylinder((wx, -1.78, wz_off - 0.16), (wx, -1.78, wz_off + 0.16), 0.54, 0.54, TIRE_BLACK, segments=26, metallic=0.14)
                sc.add_cylinder((wx, -1.78, wz_off + z_sign * 0.12), (wx, -1.78, wz_off + z_sign * 0.18), 0.34, 0.34, STEEL_LIGHT, segments=22, metallic=0.88)
                sc.add_cylinder((wx, -1.78, wz_off + z_sign * 0.16), (wx, -1.78, wz_off + z_sign * 0.21), 0.11, 0.11, STEEL_DARK, segments=14, metallic=0.80)

        # 6. Interior: Sculpted dashboard, instrument cowl, pedals, steering column & 3-spoke wheel
        sc.add_box((0.76, -0.82, 0.0), (0.58, 1.32, 1.38), DASH_DARK, metallic=0.35, texture=None)
        sc.add_box((0.58, -0.12, 0.0), (0.48, 0.20, 1.34), TRIM_DARK, rot=(0.0, 0.0, 0.20), metallic=0.30, texture=None)
        # Foot pedals (brake & gas)
        sc.add_cylinder((0.46, -1.16, 0.16), (0.34, -1.48, 0.16), 0.032, 0.032, STEEL_MID, segments=8, metallic=0.80)
        sc.add_box((0.30, -1.50, 0.16), (0.08, 0.18, 0.14), STEEL_LIGHT, rot=(0.0, 0.0, -0.35), metallic=0.75, texture=None)
        sc.add_cylinder((0.48, -1.18, -0.14), (0.38, -1.50, -0.14), 0.030, 0.030, STEEL_MID, segments=8, metallic=0.80)
        sc.add_box((0.34, -1.52, -0.14), (0.08, 0.18, 0.12), STEEL_LIGHT, rot=(0.0, 0.0, -0.35), metallic=0.75, texture=None)
        # Steering column + 3-spoke wheel hub
        sc.add_cylinder((0.82, -0.36, 0.0), (0.36, 0.00, 0.0), 0.092, 0.092, STEEL_LIGHT, segments=16, metallic=0.86)
        sc.add_cylinder((0.28, 0.04, 0.0), (0.40, -0.02, 0.0), 0.42, 0.42, TRIM_DARK, segments=26, metallic=0.40)
        sc.add_cylinder((0.24, 0.06, 0.0), (0.32, 0.02, 0.0), 0.17, 0.17, STEEL_DARK, segments=18, metallic=0.65)

        # 7. Contoured high-back bucket seat + headrest + diagonal seat belt
        sc.add_box((-1.44, -0.62, 0.0), (0.28, 1.46, 0.96), DASH_DARK, rot=(0.0, 0.0, 0.14), metallic=0.22, texture=None)
        sc.add_box((-1.56, 0.34, 0.0), (0.24, 0.40, 0.56), TRIM_DARK, rot=(0.0, 0.0, 0.14), metallic=0.22, texture=None)
        sc.add_box((-0.90, -1.32, 0.0), (1.16, 0.28, 0.96), DASH_DARK, metallic=0.22, texture=None)
        sc.add_cylinder((-1.30, -0.02, 0.34), (-0.64, -0.96, 0.40), 0.042, 0.042, (24, 30, 44), segments=8, metallic=0.20)

        # 8. BOLT seated at natural driver height WITH ARTICULATED BENT LEGS resting on pedals (face 100% clear of airbag!)
        bx = -0.96 + bolt_lean * 0.22
        pose = "drive_car_shock" if rigid_danger else ("drive_car_relief" if (venting > 0.55 or deflate > 0.4) else "drive_car")
        emotion = "shock" if (bolt_lean > 0.25 or rigid_danger) else ("relief" if (venting > 0.55 or deflate > 0.4) else "engineer")
        add_crash_test_dummy(sc, pos=(bx, -0.98, 0.04), scale=0.80, yaw=1.34, pose=pose, emotion=emotion, show_legs=True, ground_shadow=False, t=t)

        anchors: dict[str, tuple[float, float, float]] = {
            "bolt_head": (bx, 0.12, 0.10),
            "wheel": (0.32, 0.04, 0.0),
        }

        if inflate > 0.02:
            e_inf = ease_out_cubic(clamp(inflate))
            # Pearlescent woven nylon airbag emerging cleanly in front of steering wheel (never covering BOLT's visor!)
            r = (0.14 + 0.38 * e_inf) * (1.0 - 0.14 * venting) * (1.0 - 0.38 * deflate)
            bag_x = 0.18 - 0.22 * e_inf + 0.08 * deflate
            bag_y = 0.06 - 0.28 * deflate
            bag_col = DANGER if rigid_danger else NYLON_BAG
            sc.add_sphere((bag_x, bag_y, 0.0), r, bag_col, metallic=0.06, emissive=0.28 if rigid_danger else 0.03)
            anchors["bag"] = (bag_x, bag_y + r * 0.85, 0.0)
            if venting > 0.08:
                for vy in (0.22, -0.26):
                    sc.add_sphere((bag_x + r * 0.72, bag_y + vy * 0.85, 0.26), 0.085, (16, 22, 34), metallic=0.1)
                sc.add_arrow_3d((bag_x + r * 0.74, bag_y + 0.18, 0.28), (bag_x + r * 0.74 + 0.42, bag_y + 0.56, 0.34), CYAN, shaft_r=0.040, head_r=0.10)
                sc.add_arrow_3d((bag_x + r * 0.74, bag_y - 0.22, 0.28), (bag_x + r * 0.74 + 0.42, bag_y - 0.60, 0.34), CYAN, shaft_r=0.040, head_r=0.10)
                anchors["vent"] = (bag_x + r * 0.74 + 0.36, bag_y + 0.58, 0.34)
            if rigid_danger:
                sc.add_arrow_3d((bx + 0.22, 0.46, 0.35), (bx - 0.66, 0.76, 0.35), DANGER, shaft_r=0.065, head_r=0.16)
                anchors["rebound"] = (bx - 0.22, 0.84, 0.35)

        if with_wall:
            # Concrete crash-test barrier flush against front bumper inside right margin
            sc.add_box((2.58, -0.45, 0.0), (0.44, 3.10, 1.85), CONCRETE, texture="concrete", metallic=0.05)
            sc.add_box((2.34, -0.45, 0.0), (0.06, 3.10, 1.85), AMBER, metallic=0.15, texture=None)
            anchors["wall"] = (2.38, 0.96, 0.0)
        return anchors

    def _add_exploded_airbag_module(self, sc: Scene3D, explode_u: float, t: float) -> list[tuple[str, tuple[float, float, float]]]:
        """Vertical exploded view of the steering-wheel airbag assembly (top -> bottom along dashed center axis)."""
        cx = -0.58
        # Vertical offsets along the deployment axis (top = Horn Cover, bottom = MEMS Crash Sensor)
        y_cover = 0.55 + 1.12 * explode_u
        y_bag = 0.20 + 0.56 * explode_u
        y_mesh = -0.10 - 0.04 * explode_u
        y_prop = -0.45 - 0.64 * explode_u
        y_mems = -0.82 - 1.24 * explode_u

        # Dashed cyan assembly axis connecting all 5 sub-assemblies
        if explode_u > 0.15:
            steps = 15
            for i in range(0, steps, 2):
                ya = y_mems + (y_cover - y_mems) * (i / steps)
                yb = y_mems + (y_cover - y_mems) * (min(steps, i + 1) / steps)
                sc.add_cylinder((cx, ya, -0.05), (cx, yb, -0.05), 0.032, 0.032, CYAN, segments=8, metallic=0.2, emissive=0.5)

        # 1. Horn cover with pre-scored H-seam
        sc.add_cylinder((cx, y_cover - 0.10, 0.0), (cx, y_cover + 0.10, 0.0), 0.72, 0.66, DASH_DARK, segments=26, metallic=0.38)
        sc.add_box((cx, y_cover + 0.11, 0.0), (0.92, 0.03, 0.06), AMBER, metallic=0.2, emissive=0.35, texture=None)

        # 2. Folded pleated nylon cushion pack
        for k in range(3):
            sc.add_cylinder((cx, y_bag - 0.16 + k * 0.13, 0.0), (cx, y_bag - 0.06 + k * 0.13, 0.0), 0.62 - k * 0.04, 0.62 - k * 0.04, NYLON_BAG if k % 2 == 0 else NYLON_FOLD, segments=24, metallic=0.08)

        # 3. Multi-ring stainless cooling mesh filter
        sc.add_cylinder((cx, y_mesh - 0.14, 0.0), (cx, y_mesh + 0.14, 0.0), 0.60, 0.60, STEEL_LIGHT, segments=24, metallic=0.86)
        for mi in range(8):
            ang = mi * (math.pi / 4.0) + t * 0.25
            sc.add_box((cx + 0.56 * math.cos(ang), y_mesh, 0.56 * math.sin(ang)), (0.08, 0.24, 0.08), STEEL_DARK, metallic=0.5, texture=None)

        # 4. Steel inflator canister + solid propellant pellets + brass squib
        sc.add_cylinder((cx, y_prop - 0.22, 0.0), (cx, y_prop + 0.22, 0.0), 0.56, 0.56, STEEL_MID, segments=22, metallic=0.72, alpha=0.46)
        sc.add_cylinder((cx, y_prop - 0.18, 0.0), (cx, y_prop + 0.14, 0.0), 0.14, 0.14, GOLD, segments=14, metallic=0.85, emissive=0.3)
        for pi in range(6):
            ang = pi * (math.pi / 3.0)
            sc.add_cylinder((cx + 0.34 * math.cos(ang), y_prop - 0.10, 0.34 * math.sin(ang)), (cx + 0.34 * math.cos(ang), y_prop + 0.08, 0.34 * math.sin(ang)), 0.10, 0.10, AMBER, segments=10, metallic=0.25)

        # 5. Silicon MEMS crash sensor chip
        sc.add_box((cx, y_mems, 0.0), (0.96, 0.26, 0.68), (22, 54, 48), metallic=0.40, texture=None)
        sc.add_box((cx, y_mems + 0.14, 0.0), (0.42, 0.08, 0.34), GOLD, metallic=0.88, texture=None)

        return [
            ("HORN COVER", (cx + 0.68, y_cover, 0.0)),
            ("NYLON CUSHION", (cx + 0.62, y_bag, 0.0)),
            ("COOLING MESH", (cx + 0.60, y_mesh, 0.0)),
            ("PROPELLANT", (cx + 0.56, y_prop, 0.0)),
            ("MEMS SENSOR", (cx + 0.52, y_mems, 0.0)),
        ]

    def _add_mems_chip_macro(self, sc: Scene3D, shift: float, fire: bool) -> dict[str, tuple[float, float, float]]:
        """Polished 3D silicon MEMS accelerometer chip with interdigitated comb capacitor fingers & sliding gold proof-mass."""
        # Dark ceramic package + beveled silicon cavity
        sc.add_box((0.0, 0.10, -0.38), (3.15, 2.05, 0.28), (20, 48, 46), metallic=0.38, texture=None)
        sc.add_box((0.0, 0.10, -0.22), (2.78, 1.66, 0.10), (14, 30, 36), metallic=0.28, texture=None)
        # Gold IC leads top & bottom
        for i in range(6):
            px = -1.20 + i * 0.48
            sc.add_box((px, 1.24, -0.32), (0.17, 0.30, 0.14), GOLD, metallic=0.86, texture=None)
            sc.add_box((px, -1.04, -0.32), (0.17, 0.30, 0.14), GOLD, metallic=0.86, texture=None)
        # Fixed cyan comb electrodes (3 fingers each side)
        for side in (-1.0, 1.0):
            sc.add_box((side * 1.15, 0.10, 0.02), (0.20, 1.25, 0.20), CYAN, metallic=0.72, emissive=0.35 if fire else 0.12, texture=None)
            for fy in (-0.36, 0.10, 0.56):
                sc.add_box((side * 0.88, fy, 0.04), (0.38, 0.10, 0.18), CYAN, metallic=0.72, emissive=0.45 if fire else 0.15, texture=None)
        # Sliding gold proof mass + moving comb fingers + twin suspension springs
        mx = 0.44 * shift
        sc.add_coil_spring((-1.25, 0.10, 0.06), (mx - 0.50, 0.10, 0.06), coil_radius=0.11, wire_radius=0.028, turns=5, rgb=STEEL_LIGHT)
        sc.add_coil_spring((mx + 0.50, 0.10, 0.06), (1.25, 0.10, 0.06), coil_radius=0.11, wire_radius=0.028, turns=5, rgb=STEEL_LIGHT)
        sc.add_box((mx, 0.10, 0.08), (0.96, 0.96, 0.26), GOLD, metallic=0.88, emissive=0.45 if fire else 0.08, texture=None)
        for fy in (-0.13, 0.33):
            sc.add_box((mx + 0.62, fy, 0.06), (0.32, 0.09, 0.16), GOLD, metallic=0.88, texture=None)
            sc.add_box((mx - 0.62, fy, 0.06), (0.32, 0.09, 0.16), GOLD, metallic=0.88, texture=None)
        if shift > 0.28:
            sc.add_arrow_3d((-0.45, 0.86, 0.38), (0.78, 0.86, 0.38), DANGER if fire else AMBER, shaft_r=0.065, head_r=0.16)
        return {
            "mass": (mx, 0.10, 0.20),
            "spring": (-0.88, 0.10, 0.14),
            "comb": (1.10, 0.56, 0.16),
            "arrow": (0.18, 0.92, 0.38),
        }

    def _add_inflator_cutaway(self, sc: Scene3D, burn: float, gas_flow: float) -> dict[str, tuple[float, float, float]]:
        """Detailed steel inflator canister cutaway: firing leads, glowing squib, packed solid pellets, multi-layer perforated cooling mesh & gas jets."""
        # Machined steel baseplate + half-cutaway pressure vessel wall
        sc.add_cylinder((0.0, -1.35, 0.0), (0.0, -1.12, 0.0), 1.24, 1.24, STEEL_DARK, segments=28, metallic=0.82)
        sc.add_cylinder((0.0, -1.12, 0.0), (0.0, 0.72, 0.0), 1.18, 1.18, STEEL_MID, segments=28, metallic=0.78, alpha=0.34)
        sc.add_cylinder((0.0, 0.70, 0.0), (0.0, 0.88, 0.0), 1.24, 1.18, STEEL_DARK, segments=28, metallic=0.84)
        # Firing leads entering bottom + brass squib igniter
        sc.add_cylinder((-0.18, -1.80, 0.10), (-0.12, -1.12, 0.10), 0.045, 0.045, COPPER, segments=8, metallic=0.75, emissive=0.5 * burn)
        sc.add_cylinder((0.18, -1.80, 0.10), (0.12, -1.12, 0.10), 0.045, 0.045, CYAN, segments=8, metallic=0.75, emissive=0.5 * burn)
        sc.add_cylinder((0.0, -1.12, 0.0), (0.0, -0.08, 0.0), 0.24, 0.22, GOLD, segments=18, metallic=0.88, emissive=0.85 * burn)
        # Dense layered bed of solid chemical propellant pellets igniting outward from the squib
        for row in range(3):
            py = -0.92 + row * 0.30
            for k in range(7):
                ang = k * (2.0 * math.pi / 7.0) + row * 0.45
                rad = 0.62 if (k % 2 == 0) else 0.48
                px, pz = math.cos(ang) * rad, math.sin(ang) * rad * 0.72
                lit = clamp(burn * 1.4 - row * 0.18)
                col = AMBER if lit > 0.35 else (208, 214, 226)
                sc.add_cylinder((px, py - 0.08, pz), (px, py + 0.08, pz), 0.135, 0.135, col, segments=12, metallic=0.20, emissive=0.72 * lit)
        # Multi-layer perforated stainless cooling mesh filter (distinct ribbed filter rings, not a solid block!)
        for ly in (0.14, 0.34, 0.54):
            sc.add_cylinder((0.0, ly - 0.055, 0.0), (0.0, ly + 0.055, 0.0), 1.06, 1.06, STEEL_LIGHT, segments=26, metallic=0.90)
            for mi in range(10):
                ma = mi * (math.pi / 5.0) + ly * 2.0
                sc.add_box((1.03 * math.cos(ma), ly, 1.03 * math.sin(ma)), (0.09, 0.09, 0.09), (18, 26, 40), metallic=0.1, texture=None)
        # Expanding nitrogen jets streaming out top ports
        if gas_flow > 0.12:
            reach = 0.45 + 0.85 * ease_out_cubic(gas_flow)
            for ang in (-0.58, 0.0, 0.58):
                p0 = (math.sin(ang) * 0.32, 0.78, 0.20)
                p1 = (math.sin(ang) * (0.45 + 1.10 * reach), 0.85 + 1.05 * reach, 0.25)
                sc.add_arrow_3d(p0, p1, CYAN, shaft_r=0.06, head_r=0.15)
        return {
            "squib": (0.0, -0.58, 0.22),
            "pellets": (-0.62, -0.62, 0.35),
            "mesh": (1.02, 0.34, 0.20),
            "gas": (0.0, 1.55, 0.25),
        }

    def _add_tear_seam_closeup(self, sc: Scene3D, open_u: float) -> dict[str, tuple[float, float, float]]:
        """Animated 3/4 macro close-up of the steering wheel horn pad ripping open along pre-scored H-shaped tear seams."""
        # Steering wheel outer rim (continuous 28-segment ring) + 3 spokes
        R_rim = 1.68
        segs = 28
        for i in range(segs):
            a0 = i * (2.0 * math.pi / segs)
            a1 = (i + 1) * (2.0 * math.pi / segs)
            sc.add_cylinder((R_rim * math.cos(a0), R_rim * math.sin(a0), -0.35), (R_rim * math.cos(a1), R_rim * math.sin(a1), -0.35), 0.14, 0.14, TRIM_DARK, segments=10, metallic=0.40)
        for sa in (-0.25, math.pi + 0.25, -math.pi * 0.5):
            sc.add_cylinder((0.72 * math.cos(sa), 0.72 * math.sin(sa), -0.35), (1.58 * math.cos(sa), 1.58 * math.sin(sa), -0.35), 0.12, 0.10, STEEL_MID, segments=10, metallic=0.72)
        # Recessed hub housing behind horn flaps
        sc.add_box((0.0, 0.0, -0.46), (1.62, 1.24, 0.32), STEEL_DARK, metallic=0.60, texture=None)

        # Pre-scored horn cover split into UPPER and LOWER flaps that hinge violently open!
        flap_ang = 1.18 * ease_out_cubic(clamp(open_u))
        # Upper flap hinges around y = +0.62
        uy = 0.62 - 0.26 * math.cos(flap_ang)
        uz = -0.14 + 0.34 * math.sin(flap_ang)
        sc.add_box((0.0, uy + 0.22 * math.sin(flap_ang), uz), (1.52, 0.56, 0.11), DASH_DARK, rot=(flap_ang, 0.0, 0.0), metallic=0.35, texture=None)
        sc.add_box((0.0, uy + 0.22 * math.sin(flap_ang) - 0.24 * math.cos(flap_ang), uz + 0.24 * math.sin(flap_ang)), (1.50, 0.05, 0.12), AMBER, rot=(flap_ang, 0.0, 0.0), metallic=0.2, emissive=0.55, texture=None)
        # Lower flap hinges around y = -0.62
        ly = -0.62 + 0.26 * math.cos(flap_ang)
        lz = -0.14 + 0.34 * math.sin(flap_ang)
        sc.add_box((0.0, ly - 0.22 * math.sin(flap_ang), lz), (1.52, 0.56, 0.11), DASH_DARK, rot=(-flap_ang, 0.0, 0.0), metallic=0.35, texture=None)
        sc.add_box((0.0, ly - 0.22 * math.sin(flap_ang) + 0.24 * math.cos(flap_ang), lz + 0.24 * math.sin(flap_ang)), (1.50, 0.05, 0.12), AMBER, rot=(-flap_ang, 0.0, 0.0), metallic=0.2, emissive=0.55, texture=None)
        # Glowing pre-scored H-seam strip right before & during split
        if open_u < 0.45:
            sc.add_box((0.0, 0.0, -0.08), (1.42, 0.05, 0.04), AMBER, metallic=0.2, emissive=0.75, texture=None)

        # Expanding nylon cushion bursting forward straight through the ripped seam!
        if open_u > 0.08:
            b_u = ease_out_cubic(clamp((open_u - 0.08) / 0.85))
            r_bag = 0.22 + 0.68 * b_u
            sc.add_sphere((0.0, 0.0, -0.12 + 0.88 * b_u), r_bag, NYLON_BAG, metallic=0.08, emissive=0.04)
            sc.add_arrow_3d((0.0, 0.20, 0.42 + 0.42 * b_u), (0.0, 0.62, 1.28 + 0.36 * b_u), AMBER, shaft_r=0.06, head_r=0.16)
        return {
            "seam": (0.62, uy + 0.24, uz + 0.10),
            "bag": (0.0, 0.0, 0.65),
            "rim": (-1.42, 0.88, -0.35),
        }

    def _add_vented_cushion_closeup(self, sc: Scene3D, vent_u: float, t: float) -> dict[str, tuple[float, float, float]]:
        """Dedicated animated cutaway of the airbag cushion compressing under BOLT's helmet while bleeding nitrogen through TWO dark rear vent holes."""
        ev = ease_out_cubic(clamp(vent_u))
        # Steering wheel hub on the right
        sc.add_cylinder((1.42, -0.15, 0.0), (1.92, -0.35, 0.0), 0.14, 0.14, STEEL_LIGHT, segments=16, metallic=0.85)
        sc.add_cylinder((1.22, -0.05, 0.0), (1.38, -0.12, 0.0), 0.88, 0.88, TRIM_DARK, segments=28, metallic=0.40)

        # Yielding nylon cushion (softly compresses along X as BOLT's head contacts it — clean pearlescent surface!)
        r_bag = 1.06 - 0.15 * ev
        bag_cx = 0.24 + 0.14 * ev
        sc.add_sphere((bag_cx, 0.08, 0.0), r_bag, NYLON_BAG, metallic=0.06, emissive=0.02)

        # TWO EXPLICIT DARK REAR VENT PORTS with reinforced rings on the back face of the cushion!
        v_top = (bag_cx + r_bag * 0.68, 0.58, 0.42)
        v_bot = (bag_cx + r_bag * 0.68, -0.46, 0.42)
        for vp in (v_top, v_bot):
            sc.add_sphere(vp, 0.19, STEEL_DARK, metallic=0.30)
            sc.add_sphere((vp[0] + 0.04, vp[1], vp[2] + 0.05), 0.135, (10, 14, 24), metallic=0.05)

        # Animated segmented nitrogen gas plumes bleeding straight out of BOTH rear vent holes!
        if vent_u > 0.08:
            pulse = (t * 2.8) % 1.0
            for vp, dy in ((v_top, 0.58), (v_bot, -0.58)):
                p_end = (vp[0] + 0.82 * ev, vp[1] + dy * ev, vp[2] + 0.12)
                sc.add_arrow_3d((vp[0] + 0.08, vp[1], vp[2]), p_end, CYAN, shaft_r=0.06, head_r=0.15)
                for k in range(3):
                    u_puff = (pulse + k / 3.0) % 1.0
                    px = vp[0] + 0.12 + (p_end[0] - vp[0]) * u_puff
                    py = vp[1] + (p_end[1] - vp[1]) * u_puff
                    sc.add_sphere((px, py, vp[2] + 0.06), 0.095 * (1.0 - 0.35 * u_puff), CYAN, metallic=0.05, emissive=0.55)

        # Seat cushion & backrest + BOLT seated with bent legs leaning softly into the yielding cushion!
        sc.add_box((-1.55, -1.26, 0.0), (1.05, 0.24, 0.90), DASH_DARK, metallic=0.22, texture=None)
        sc.add_box((-1.92, -0.55, 0.0), (0.26, 1.38, 0.90), DASH_DARK, rot=(0.0, 0.0, 0.14), metallic=0.22, texture=None)
        add_crash_test_dummy(sc, pos=(-1.28 + 0.30 * ev, -0.92, 0.12), scale=0.86, yaw=1.34, pose="drive_car_relief" if ev > 0.65 else "drive_car", emotion="relief" if ev > 0.55 else "engineer", show_legs=True, ground_shadow=False, t=t)

        return {
            "vent_top": v_top,
            "gas_top": (v_top[0] + 0.68, v_top[1] + 0.48, v_top[2] + 0.10),
            "cushion": (bag_cx - 0.15, r_bag * 0.88, 0.10),
        }

    def render_cover_hero(self, img: Image.Image, draw: ImageDraw.ImageDraw, is_cover: bool = True) -> None:
        assert self.palette is not None and self.bg_alert_bgr is not None
        # Dedicated 1:1 safe-crop framing: full cutaway car + BOLT + airbag + barrier strictly clear of headline (y<=636) and pill (y>=1424)
        cam = Camera3D(eye=(0.05, 0.22, 10.6 if is_cover else 9.6), target=(0.08, 0.18 if is_cover else -0.25, 0.0), fov_deg=42.0)
        sc = Scene3D(cam)
        sc.add_floor_grid(y_level=-2.35, span=8.0, t=0.4)
        self._add_cockpit_and_airbag(sc, inflate=0.92, venting=0.0, bolt_lean=0.30, with_wall=True, t=0.4)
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

        # Sprint 1 telemetry cfg: (speed_lbl, metric_lbl, metric_val, is_slow, hud_status, plaque_status, step_num, plaque_txt)
        # Numeric readings always stay cyan ("info"); risk/safe semantics tint only the chapter plaque or non-numeric status!
        telemetry_cfg: dict[str, tuple[str, str, str, bool, str, str, int, str | None]] = {
            "airbag_impact_hero": ("1X REAL", "TIME", "030 MS", False, "info", "danger", 0, None),
            "bolt_crash_slowdown": ("1000X", "TIME", "001 MS", True, "info", "info", 0, "WHAT'S INSIDE?"),
            "mems_accelerometer_chip": ("1000X", "TIME", "003 MS", True, "info", "info", 1, "THE CRASH SENSOR"),
            "gforce_threshold_check": ("1000X", "LOAD", "25 G+", True, "info", "info", 1, "POTHOLE VS CRASH"),
            "inflator_pellet_ignition": ("500X", "TIME", "010 MS", True, "info", "info", 2, "SOLID PROPELLANT"),
            "nitrogen_mesh_filter": ("500X", "GAS", "60 LITERS", True, "info", "info", 2, "NITROGEN BLAST"),
            "wheel_seam_burst": ("250X", "TIME", "020 MS", True, "info", "info", 3, "200 MPH TEAR SEAM"),
            "sealed_bag_rebound_risk": ("ALERT!", "RISK", "NECK SNAP", False, "danger", "danger", 3, "WHY NOT SEALED?"),
            "airbag_vent_holes_cutaway": ("100X", "TIME", "030 MS", True, "info", "safe", 4, "HIDDEN REAR VENTS"),
            "force_reduction_bars": ("50X", "FORCE", "-80% PEAK", True, "info", "safe", 4, "SOFT DECELERATION"),
            "bolt_safe_cockpit_finish": ("1X REAL", "TIME", "100 MS", False, "info", "safe", 4, "FASTER THAN A BLINK"),
            "verdict_cta_card": ("1X REAL", "TIME", "030 MS", False, "safe", "safe", 4, None),
        }
        spd_lbl, m_lbl, m_val, is_slow, hud_status, plaque_status, step_num, plaque_txt = telemetry_cfg.get(
            scene_key, ("1X REAL", "TIME", "030 MS", False, "info", "info", 0, None)
        )

        bg = self.bg_studio_bgr
        if scene_key in ("airbag_impact_hero", "sealed_bag_rebound_risk"):
            bg = self.bg_alert_bgr
        elif scene_key in ("airbag_vent_holes_cutaway", "force_reduction_bars", "bolt_safe_cockpit_finish", "verdict_cta_card"):
            bg = self.bg_safe_bgr

        cam = Camera3D(eye=(0.05 + 0.14 * math.sin(t * 0.6), 0.25, 10.0), target=(0.05, -0.32, 0.0), fov_deg=42.0)
        sc = Scene3D(cam)
        sc.add_floor_grid(y_level=-2.35, span=8.0, t=t)

        anchors: dict[str, tuple[float, float, float]] = {}
        exploded_tags: list[tuple[str, tuple[float, float, float]]] = []
        pothole_fire = False

        if scene_key == "airbag_impact_hero":
            anchors = self._add_cockpit_and_airbag(sc, inflate=0.25 + 0.75 * ease_out_cubic(beat_progress), venting=0.0, bolt_lean=0.30, with_wall=True, t=t)

        elif scene_key == "bolt_crash_slowdown":
            # Vertical exploded view of steering-wheel airbag assembly (plaque = "WHAT'S INSIDE?", never "EXPLODED VIEW")
            cam = Camera3D(eye=(0.0, 0.18, 7.7), target=(0.0, -0.30, 0.0), fov_deg=41.0)
            sc = Scene3D(cam)
            sc.add_floor_grid(y_level=-2.55, span=8.0, t=t)
            ex_u = ease_out_cubic(clamp(beat_progress / 0.45))
            exploded_tags = self._add_exploded_airbag_module(sc, ex_u, t)
            add_crash_test_dummy(sc, pos=(-1.72, -1.98, 0.85), scale=0.60, yaw=0.45, pose="explain", emotion="engineer", t=t)

        elif scene_key in ("mems_accelerometer_chip", "gforce_threshold_check"):
            is_thresh = scene_key == "gforce_threshold_check"
            cam = Camera3D(eye=(0.18 * math.sin(t * 0.8), 0.25, 6.2 if is_thresh else 5.6), target=(0.0, -0.52 if is_thresh else -0.05, 0.0), fov_deg=41.0)
            sc = Scene3D(cam)
            sc.add_floor_grid(y_level=-2.45, span=8.0, t=t)
            if not is_thresh:
                shift = ease_out_cubic(beat_progress)
                pothole_fire = shift > 0.65
            else:
                # First half = small pothole bounce (ignored); second half = violent crash slam (25G+ FIRE!)
                if beat_progress < 0.46:
                    shift = 0.20 * abs(math.sin(beat_progress * 10.0))
                    pothole_fire = False
                else:
                    shift = ease_out_cubic(clamp((beat_progress - 0.46) / 0.35))
                    pothole_fire = shift > 0.60
            anchors = self._add_mems_chip_macro(sc, shift=shift, fire=pothole_fire)

        elif scene_key in ("inflator_pellet_ignition", "nitrogen_mesh_filter"):
            cam = Camera3D(eye=(0.25 * math.sin(t * 0.7), 0.45, 6.1), target=(0.0, 0.05, 0.0), fov_deg=41.0)
            sc = Scene3D(cam)
            sc.add_floor_grid(y_level=-2.40, span=8.0, t=t)
            burn = ease_out_cubic(beat_progress) if scene_key == "inflator_pellet_ignition" else 1.0
            gas_flow = 0.0 if scene_key == "inflator_pellet_ignition" else ease_out_cubic(beat_progress)
            anchors = self._add_inflator_cutaway(sc, burn=burn, gas_flow=gas_flow)

        elif scene_key == "wheel_seam_burst":
            cam = Camera3D(eye=(0.55, 0.35, 6.2), target=(0.0, -0.10, 0.0), fov_deg=41.0)
            sc = Scene3D(cam)
            sc.add_floor_grid(y_level=-2.45, span=8.0, t=t)
            anchors = self._add_tear_seam_closeup(sc, open_u=beat_progress)

        elif scene_key == "sealed_bag_rebound_risk":
            anchors = self._add_cockpit_and_airbag(sc, inflate=1.0, bolt_lean=0.40 - 0.40 * abs(math.sin(beat_progress * 5.0)), rigid_danger=True, t=t)

        elif scene_key == "airbag_vent_holes_cutaway":
            cam = Camera3D(eye=(0.25, 0.25, 6.4), target=(0.0, -0.22, 0.0), fov_deg=41.0)
            sc = Scene3D(cam)
            sc.add_floor_grid(y_level=-2.35, span=8.0, t=t)
            anchors = self._add_vented_cushion_closeup(sc, vent_u=beat_progress, t=t)

        elif scene_key == "force_reduction_bars":
            # Frame full cutaway car strictly in the upper half so delayed comparison bars sit cleanly below (ZERO overlap!)
            cam = Camera3D(eye=(0.0, 0.25, 10.6), target=(0.0, -1.25, 0.0), fov_deg=42.0)
            sc = Scene3D(cam)
            sc.add_floor_grid(y_level=-2.35, span=8.0, t=t)
            anchors = self._add_cockpit_and_airbag(sc, inflate=1.0, venting=ease_out_cubic(beat_progress), bolt_lean=0.30, t=t)

        elif scene_key == "bolt_safe_cockpit_finish":
            anchors = self._add_cockpit_and_airbag(sc, inflate=0.90, venting=0.85, deflate=0.72 * ease_out_cubic(beat_progress), bolt_lean=0.05, t=t)

        elif scene_key == "verdict_cta_card":
            cam = Camera3D(eye=(0.0, 0.35, 7.8), target=(0.0, -0.50, 0.0), fov_deg=42.0)
            sc = Scene3D(cam)
            sc.add_floor_grid(y_level=-2.45, span=8.0, t=t)
            add_crash_test_dummy(sc, pos=(-1.62, -1.40, 0.5), scale=0.88, yaw=0.42, pose="relief_wave", emotion="relief", t=t)

        bgr = sc.render_to_bgr(bg)
        img.paste(Image.fromarray(cv2.cvtColor(bgr, cv2.COLOR_BGR2RGB)))

        # Targeted sparks on ignition / tear-seam burst
        if scene_key == "inflator_pellet_ignition" and beat_progress >= 0.15:
            su, sv, _, _ = cam.project_point((0.0, -0.45, 0.25))
            draw_sparks(draw, int(su), int(sv), t, 14, 140, 120, p, seed=12)
        elif scene_key == "wheel_seam_burst" and 0.12 <= beat_progress <= 0.72:
            draw_sparks(draw, 540, 920, t, 14, 170, 140, p, seed=122)

        # --- Anchored 2D labels (fixed non-overlapping Y lanes, strictly x <= 852) ---
        if scene_key == "bolt_crash_slowdown" and beat_progress >= 0.36:
            for ti, (tname, pt3) in enumerate(exploded_tags):
                if beat_progress < 0.36 + 0.07 * ti:
                    continue
                tu, tv, _, _ = cam.project_point(pt3)
                draw_anchored_label(draw, tname, 675, int(tv), CYAN, self.font_black, size=32, anchor_pt=(int(tu), int(tv)))

        elif scene_key == "mems_accelerometer_chip":
            if beat_progress >= 0.12:
                au, av, _, _ = cam.project_point(anchors["arrow"])
                draw_anchored_label(draw, "DECELERATION", 460, 560, AMBER if not pothole_fire else DANGER, self.font_black, size=34, anchor_pt=(int(au), int(av)))
            if beat_progress >= 0.25:
                mu, mv, _, _ = cam.project_point(anchors["mass"])
                draw_anchored_label(draw, "PROOF MASS", 240, 1180, GOLD, self.font_black, size=32, anchor_pt=(int(mu), int(mv)))
                cu, cv_, _, _ = cam.project_point(anchors["comb"])
                draw_anchored_label(draw, "CAPACITOR COMBS", 675, 1180, CYAN, self.font_black, size=30, anchor_pt=(int(cu), int(cv_)))

        elif scene_key == "gforce_threshold_check":
            if pothole_fire:
                au, av, _, _ = cam.project_point(anchors["arrow"])
                draw_anchored_label(draw, "25G+ IMPACT", 460, 485, DANGER, self.font_black, size=32, anchor_pt=(int(au), int(av)))
            # Clean lower keep-out G-force curve card: POTHOLE (4G IGNORED) vs CRASH (25G+ FIRE!)
            x0, y0, x1, y1 = 64, 1055, 852, 1300
            draw.rounded_rectangle([x0 + 4, y0 + 5, x1 + 4, y1 + 5], radius=16, fill=(4, 7, 14))
            draw.rounded_rectangle([x0, y0, x1, y1], radius=16, fill=(14, 20, 34), outline=DANGER if pothole_fire else CYAN, width=3)
            # Dashed 25G firing threshold line
            thresh_y = y0 + 88
            for dx in range(x0 + 24, x1 - 24, 24):
                draw.line([(dx, thresh_y), (min(x1 - 24, dx + 12), thresh_y)], fill=DANGER, width=3)
            f_sm = load_font(self.font_black, 25)
            draw.text((x0 + 24, y0 + 18), "25G FIRING THRESHOLD", font=f_sm, fill=DANGER)
            # Left bump: Pothole (short 4G spike below threshold)
            base_y = y1 - 46
            pot_pts = [(x0 + 36, base_y), (x0 + 125, base_y), (x0 + 170, base_y - 54), (x0 + 215, base_y), (x0 + 335, base_y)]
            draw.line(pot_pts, fill=AMBER, width=6)
            draw.text((x0 + 26, y1 - 36), "POTHOLE 4G: IGNORED", font=f_sm, fill=AMBER)
            # Right curve: Crash (sustained 25G+ curve crossing threshold!)
            cr_u = clamp((beat_progress - 0.42) / 0.38)
            if cr_u > 0.02:
                peak_h = int(152 * ease_out_cubic(cr_u))
                cr_pts = [(x0 + 430, base_y), (x0 + 510, base_y - int(peak_h * 0.72)), (x0 + 600, base_y - peak_h), (x0 + 695, base_y - int(peak_h * 0.85)), (x0 + 755, base_y)]
                draw.line(cr_pts, fill=DANGER, width=6)
                draw.text((x0 + 468, y1 - 36), "CRASH 25G+: FIRE!", font=f_sm, fill=DANGER)

        elif scene_key == "inflator_pellet_ignition":
            su, sv, _, _ = cam.project_point(anchors["squib"])
            pu, pv, _, _ = cam.project_point(anchors["pellets"])
            draw_anchored_label(draw, "ELECTRIC IGNITER", 665, 1185, GOLD, self.font_black, size=32, anchor_pt=(int(su), int(sv)))
            draw_anchored_label(draw, "SOLID PELLETS", 225, 1185, AMBER, self.font_black, size=32, anchor_pt=(int(pu), int(pv)))
            draw_anchored_label(draw, "NO COMPRESSED AIR TANK", 455, 515, CYAN, self.font_black, size=32)

        elif scene_key == "nitrogen_mesh_filter":
            mu, mv, _, _ = cam.project_point(anchors["mesh"])
            gu, gv, _, _ = cam.project_point(anchors["gas"])
            draw_anchored_label(draw, "60L NITROGEN GAS", 455, 495, CYAN, self.font_black, size=34, anchor_pt=(int(gu), int(gv)))
            draw_anchored_label(draw, "COOLING METAL MESH", 645, 860, STEEL_LIGHT, self.font_black, size=30, anchor_pt=(int(mu), int(mv)))

        elif scene_key == "wheel_seam_burst":
            su, sv, _, _ = cam.project_point(anchors["seam"])
            draw_anchored_label(draw, "PRE-SCORED TEAR SEAM", 455, 515, AMBER, self.font_black, size=34, anchor_pt=(int(su), int(sv)))
            if beat_progress >= 0.30:
                draw_anchored_label(draw, "200 MPH DEPLOYMENT", 455, 1215, CYAN, self.font_black, size=34)

        elif scene_key == "sealed_bag_rebound_risk":
            if "rebound" in anchors:
                ru, rv, _, _ = cam.project_point(anchors["rebound"])
                draw_anchored_label(draw, "NECK REBOUND", int(ru), int(rv) - 55, DANGER, self.font_black, size=34, anchor_pt=(int(ru), int(rv)))
            if "bag" in anchors:
                bu, bv, _, _ = cam.project_point(anchors["bag"])
                draw_anchored_label(draw, "SEALED = ROCK HARD", 615, 545, DANGER, self.font_black, size=32, anchor_pt=(int(bu), int(bv)))

        elif scene_key == "airbag_vent_holes_cutaway":
            vu, vv, _, _ = cam.project_point(anchors["vent_top"])
            gu, gv, _, _ = cam.project_point(anchors["gas_top"])
            draw_anchored_label(draw, "REAR VENT HOLES", 240, 520, EMERALD, self.font_black, size=32, anchor_pt=(int(vu), int(vv)))
            draw_anchored_label(draw, "NITROGEN BLEED", 680, 520, CYAN, self.font_black, size=32, anchor_pt=(int(gu), int(gv)))
            draw_anchored_label(draw, "SOFT CUSHION ON CONTACT", 585, 1235, EMERALD, self.font_black, size=30)

        elif scene_key == "bolt_safe_cockpit_finish" and beat_progress >= 0.25:
            draw_anchored_label(draw, "100 MS: DEFLATED & CLEAR", 455, 520, EMERALD, self.font_black, size=34)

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

        # Delayed Q->A comparison bars strictly in lower keep-out zone
        if scene_key == "force_reduction_bars" and beat_progress >= 0.20:
            reveal_p = clamp((beat_progress - 0.20) / 0.45)
            draw_comparison_bars(
                draw,
                x0=72,
                y0=1090,
                width=776,
                height=225,
                items=[
                    ("HARD STEEL IMPACT", "100% PEAK G", 1.0, SEMANTIC_TOKENS["danger"]),
                    ("VENTED AIRBAG", "20% PEAK G (-80%)", 0.20, SEMANTIC_TOKENS["info"]),
                ],
                progress=reveal_p,
                palette=p,
                font_path=self.font_black,
            )

        # Clean Sprint 1 end-card: zero HUD, zero fake buttons, clear of BOLT!
        elif scene_key == "verdict_cta_card":
            draw_diegetic_follow_sign(draw, t, p, self.font_black, self.font_bold, x0=380, y0=415, width=470, height=465)
            draw_comment_prompt_card(
                draw,
                question="TIMED CHEMICAL BLAST?",
                palette=p,
                font_black=self.font_black,
                font_bold=self.font_bold,
                y0=945,
                prompt="ANSWER IN THE COMMENTS",
                x0=365,
                x1=852,
            )
