"""Unit tests for Engine v3.0 Fluid Motion & Living Animation upgrades."""

from __future__ import annotations

import math

import numpy as np
from PIL import Image, ImageDraw

from cts_factory.engine.dummy import add_crash_test_dummy
from cts_factory.engine.motion import (
    anticipate_overshoot,
    impact_envelope,
    impact_impulse,
    make_cinema_camera,
    organic_drift,
    solve_two_bone_ik,
    spring_needle_value,
    spring_step,
    squash_stretch,
)
from cts_factory.engine.primitives import draw_anchored_label
from cts_factory.engine.renderer3d import Camera3D, Scene3D


def test_spring_step_and_anticipate_overshoot_curves() -> None:
    assert spring_step(0.0, 1.0, 0.5) == 0.0
    assert spring_step(1.5, 1.0, 0.5) == 1.0
    samples = [spring_step(1.0 + i * 0.02, 1.0, 0.5, stiffness=18.0, damping=0.42) for i in range(26)]
    assert max(samples) > 1.05  # genuine physical overshoot!
    assert abs(samples[-1] - 1.0) < 1e-6

    ao = [anticipate_overshoot(i / 50.0, anticipate=0.14, overshoot=0.12) for i in range(51)]
    assert ao[0] == 0.0 and ao[-1] == 1.0
    assert min(ao) < -0.02  # pulls back (anticipation)
    assert max(ao) > 1.03   # overshoots before settling


def test_impact_impulse_squash_stretch_and_cinema_camera() -> None:
    assert impact_impulse(0.9, 1.0) == 0.0
    assert impact_impulse(2.0, 1.0, duration=0.45) == 0.0
    peak = max(abs(impact_impulse(1.0 + i * 0.01, 1.0)) for i in range(1, 40))
    assert peak > 0.25
    assert impact_envelope(1.04, 1.0, attack_s=0.04, decay_s=0.35) > 0.9

    # Volume-preserving squash & stretch: sxz^2 * sy == 1.0
    for imp in (-0.22, -0.10, 0.0, 0.14, 0.25):
        sxz, sy = squash_stretch(imp)
        assert math.isclose(sxz * sxz * sy, 1.0, rel_tol=1e-5)

    # Physical spring needle stays clamped within [0, 1] and moves toward target
    v_mid = spring_needle_value(0.0, 0.85, t=1.18, t0=1.0, duration=0.5, jitter_amp=0.02)
    assert 0.0 <= v_mid <= 1.0
    assert v_mid > 0.5

    cam_a = make_cinema_camera((0.0, 0.4, 6.2), (0.0, 0.0, 0.0), t=1.06, impacts=[(1.0, 0.08, (0.0, 0.8, 0.4))], fov_punch=-1.5)
    cam_b = make_cinema_camera((0.0, 0.4, 6.2), (0.0, 0.0, 0.0), t=1.06, drift_amp=(0.0, 0.0, 0.0))
    assert cam_a.eye != cam_b.eye
    assert cam_a.fov_deg < cam_b.fov_deg
    assert organic_drift(0.5) != organic_drift(1.7)


def test_two_bone_ik_and_bolt_hand_prop_interaction() -> None:
    sh = (0.0, 0.5, 0.0)
    tgt = (0.55, 0.35, 0.30)
    el, ha = solve_two_bone_ik(sh, tgt, len_upper=0.48, len_lower=0.48)
    d1 = math.dist(sh, el)
    d2 = math.dist(el, ha)
    assert math.isclose(d1, 0.48, abs_tol=1e-4)
    assert math.isclose(d2, 0.48, abs_tol=1e-4)
    assert math.dist(ha, tgt) < 1e-4  # hits reachable target exactly!

    # Over-extended target smoothly clamps without NaN or stretching bones
    el_far, ha_far = solve_two_bone_ik(sh, (5.0, 0.5, 0.0), len_upper=0.48, len_lower=0.48)
    assert math.isclose(math.dist(sh, el_far), 0.48, abs_tol=1e-4)
    assert math.isclose(math.dist(el_far, ha_far), 0.48, abs_tol=1e-4)

    # BOLT world-space IK places r_hand onto a physical prop handle and returns anchor dict
    cam = Camera3D(eye=(0.0, 0.3, 5.8), target=(0.0, 0.0, 0.0), fov_deg=42.0, width=360, height=640)
    sc = Scene3D(cam)
    handle_world = (-0.58, -0.02, 0.32)
    anchors = add_crash_test_dummy(
        sc,
        pos=(-1.15, -0.58, 0.42),
        scale=0.92,
        yaw=0.58,
        pose="push_operate",
        r_hand_target=handle_world,
        hand_ik_weight=1.0,
    )
    assert math.dist(anchors["r_hand"], handle_world) < 0.02
    assert set(anchors.keys()) >= {"l_hand", "r_hand", "head", "chest"}


def test_bolt_v4_expressive_poses_squash_hop_and_scene3d_motion_fx() -> None:
    bg = np.full((640, 360, 3), 16, dtype=np.uint8)
    cam = Camera3D(eye=(0.0, 0.3, 5.8), target=(0.0, 0.0, 0.0), fov_deg=42.0, width=360, height=640)

    for pose, emotion in (
        ("push_operate", "curious"),
        ("excited_point", "excited"),
        ("double_take", "shock"),
        ("celebrate_hop", "excited"),
    ):
        sc = Scene3D(cam)
        add_crash_test_dummy(
            sc,
            pos=(-0.2, -0.2, 0.4),
            scale=0.9,
            pose=pose,
            emotion=emotion,
            t=1.25,
            pose_to="relief_wave",
            pose_blend=0.35,
            squash=0.14,
            hop_y=0.12,
            arm_energy=1.35,
            visor_gaze=(0.65, -0.20),
        )
        sc.add_shockwave_ring_3d((0.2, 0.0, 0.2), radius=0.65, rgb=(0, 224, 255), opacity=0.8)
        sc.add_motion_arc_3d((0.2, 0.0, 0.2), radius=0.55, angle_start=0.0, angle_end=1.4, rgb=(140, 232, 255))
        sc.add_energy_pulse_3d([(-0.6, -0.4, 0.1), (0.0, 0.0, 0.1), (0.7, 0.3, 0.1)], t_phase=0.45)
        sc.add_spark_burst((0.2, 0.0, 0.2), (0.5, 0.4, 0.5), t_local=0.18, count=12, bounce_y=-0.8)
        out = sc.render_to_bgr(bg, focus_depth=5.4, dof_strength=0.40, dof_range=1.3, vignette=0.20)
        assert out.shape == (640, 360, 3)
        assert float(out.std()) > 12.0


def test_anchored_label_anim_p_stays_inside_safe_zone() -> None:
    img = Image.new("RGB", (1080, 1920), (10, 16, 28))
    draw = ImageDraw.Draw(img)
    for p in (0.0, 0.25, 0.65, 1.0, 1.12):
        x0, y0, x1, y1 = draw_anchored_label(
            draw,
            "5 MS BRAKE SLAM",
            cx=780,
            cy=640,
            color=(0, 212, 255),
            font_path="assets/fonts/Montserrat-ExtraBold.ttf",
            anchor_pt=(540, 820),
            anim_p=p,
        )
        assert x0 >= 48 and x1 <= 852
        assert y0 >= 240 and y1 <= 1340


def test_bolt_zero_self_collision_all_poses_and_ik() -> None:
    """Engine v4.0: verify zero self-penetration of hands/elbows/forearms into BOLT's torso or head."""
    from cts_factory.engine.motion import blend_hand_arc

    cam = Camera3D(eye=(0.0, 0.3, 5.8), target=(0.0, 0.0, 0.0), fov_deg=42.0, width=360, height=640)
    poses = (
        "explain",
        "inspect_lean",
        "push_operate",
        "double_take",
        "brace_impact",
        "startle_recoil",
        "excited_point",
        "celebrate_hop",
        "relief_wave",
    )

    def _dist_seg(p: tuple[float, float, float], a: tuple[float, float, float], b: tuple[float, float, float]) -> float:
        pa, aa, bb = np.array(p, dtype=np.float32), np.array(a, dtype=np.float32), np.array(b, dtype=np.float32)
        ab = bb - aa
        t_s = float(np.clip(np.dot(pa - aa, ab) / max(1e-8, float(np.dot(ab, ab))), 0.0, 1.0))
        return float(np.linalg.norm(pa - (aa + ab * t_s)))

    # 1. All poses & blend transitions stay clear of BOLT's head and torso core
    for pose in poses:
        for b in (0.0, 0.35, 0.70, 1.0):
            sc = Scene3D(cam)
            pts = add_crash_test_dummy(
                sc,
                pos=(0.0, -0.5, 0.0),
                scale=1.0,
                yaw=0.45,
                pose=pose,
                pose_to="double_take",
                pose_blend=b,
                t=1.15,
            )
            head = pts["head"]
            chest = pts["chest"]
            pelvis_approx = (chest[0], chest[1] - 0.56, chest[2])
            for ha, el in ((pts["l_hand"], pts["l_elbow"]), (pts["r_hand"], pts["r_elbow"])):
                assert math.dist(ha, head) >= 0.42, f"{pose} b={b} hand inside head"
                mid = tuple((0.5 * (np.array(el) + np.array(ha))).tolist())
                assert math.dist(mid, head) >= 0.39, f"{pose} b={b} forearm inside head"
                assert _dist_seg(ha, pelvis_approx, chest) >= 0.35, f"{pose} b={b} hand inside torso"

    # 2. Adversarial IK targets placed deliberately INSIDE chest & head are pushed cleanly outside!
    for w in (0.25, 0.50, 0.75, 1.0):
        sc = Scene3D(cam)
        pts = add_crash_test_dummy(
            sc,
            pos=(0.0, -0.5, 0.0),
            scale=1.0,
            yaw=0.2,
            pose="push_operate",
            l_hand_target=(0.0, 0.05, 0.04),   # directly inside chest center!
            r_hand_target=(0.0, 0.72, 0.04),   # directly inside head center!
            hand_ik_weight=w,
        )
        assert math.dist(pts["l_hand"], pts["chest"]) >= 0.36
        assert math.dist(pts["r_hand"], pts["head"]) >= 0.43

    # 3. Spherical arc blend preserves shoulder radius & avoids cutting linearly through origin
    sh = (0.4, 0.5, 0.0)
    arc_pt = blend_hand_arc(sh, (0.4, 0.0, 0.5), (0.4, 1.0, 0.5), 0.5, outward_hint=(1.0, 0.0, 0.0))
    assert math.dist(sh, arc_pt) > 0.65


def test_curved_glass_visor_and_pixel_capsule_rendering() -> None:
    """Engine v4.0: verify 3D curved smoked-glass OLED visor, per-pixel capsules, and turned_steel discs render cleanly."""
    bg = np.full((480, 360, 3), (24, 16, 11), dtype=np.uint8)
    cam = Camera3D(eye=(0.0, 0.5, 3.4), target=(0.0, 0.45, 0.0), fov_deg=38.0, width=360, height=480)
    for emo, hy, hp in (
        ("curious", -0.50, 0.0),
        ("shock", 0.0, 0.0),
        ("brace", 0.45, -0.15),
        ("excited", 0.30, 0.20),
        ("cta", 0.0, 0.0),
    ):
        sc = Scene3D(cam)
        add_crash_test_dummy(
            sc,
            pos=(-0.3, -0.55, 0.0),
            scale=0.95,
            yaw=hy * 0.5,
            pose="explain",
            emotion=emo,
            t=0.8,
            look_yaw=hy * 0.5,
            look_pitch=hp,
            visor_gaze=(0.25, 0.10),
        )
        sc.add_disc_textured((0.75, 0.15, -0.2), radius=0.45, rot=(0.0, -0.25, 0.4), texture="turned_steel")
        out = sc.render_to_bgr(bg, focus_depth=3.4, dof_strength=0.35, vignette=0.18)
        assert out.shape == (480, 360, 3)
        assert out.dtype == np.uint8
        assert float(out.std()) > 15.0

