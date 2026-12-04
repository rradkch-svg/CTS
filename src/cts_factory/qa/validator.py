"""Mandatory technical QA validator: ffprobe, ebur128, 0.5s RMS silence scan, and /reel-watch."""

from __future__ import annotations

import json
import re
import subprocess
import tempfile
import wave
from pathlib import Path
from typing import Any

import numpy as np

from cts_factory.config import BrandConfig


def _probe_video(mp4_path: Path) -> dict[str, Any]:
    res = subprocess.run(
        [
            "ffprobe",
            "-v",
            "error",
            "-print_format",
            "json",
            "-show_format",
            "-show_streams",
            str(mp4_path),
        ],
        capture_output=True,
        text=True,
        check=True,
    )
    data = json.loads(res.stdout)
    vstream = next((s for s in data["streams"] if s["codec_type"] == "video"), None)
    astream = next((s for s in data["streams"] if s["codec_type"] == "audio"), None)
    if vstream is None or astream is None:
        raise RuntimeError(f"Missing video or audio stream in {mp4_path}")

    fps_parts = str(vstream.get("r_frame_rate", "0/1")).split("/")
    fps = float(fps_parts[0]) / float(fps_parts[1]) if len(fps_parts) == 2 and float(fps_parts[1]) else 0.0
    return {
        "width": int(vstream["width"]),
        "height": int(vstream["height"]),
        "fps": round(fps, 3),
        "video_codec": str(vstream["codec_name"]),
        "pix_fmt": str(vstream["pix_fmt"]),
        "audio_codec": str(astream["codec_name"]),
        "audio_sample_rate": int(astream["sample_rate"]),
        "audio_channels": int(astream["channels"]),
        "duration_s": round(float(data["format"]["duration"]), 3),
        "size_bytes": int(data["format"]["size"]),
    }


def _measure_ebur128(mp4_path: Path) -> dict[str, float]:
    res = subprocess.run(
        [
            "ffmpeg",
            "-i",
            str(mp4_path),
            "-af",
            "ebur128=peak=true",
            "-f",
            "null",
            "-",
        ],
        capture_output=True,
        text=True,
        check=True,
    )
    stderr = res.stderr
    # Parse Summary block at end of ebur128 output
    summary_idx = stderr.rfind("Summary:")
    tail = stderr[summary_idx:] if summary_idx != -1 else stderr
    m_i = re.search(r"I:\s*(-?\d+(?:\.\d+)?)\s*LUFS", tail)
    m_lra = re.search(r"LRA:\s*(-?\d+(?:\.\d+)?)\s*LU", tail)
    m_tp = re.search(r"Peak:\s*(-?\d+(?:\.\d+)?)\s*dBFS", tail)
    return {
        "integrated_lufs": float(m_i.group(1)) if m_i else -99.0,
        "lra_lu": float(m_lra.group(1)) if m_lra else 99.0,
        "true_peak_dbtp": float(m_tp.group(1)) if m_tp else 0.0,
    }


def _scan_rms_gaps(mp4_path: Path, window_s: float = 0.5, silence_db: float = -55.0) -> dict[str, Any]:
    with tempfile.TemporaryDirectory() as tmpdir:
        wav = Path(tmpdir) / "decoded.wav"
        subprocess.run(
            [
                "ffmpeg",
                "-y",
                "-loglevel",
                "error",
                "-i",
                str(mp4_path),
                "-ac",
                "1",
                "-ar",
                "48000",
                "-sample_fmt",
                "s16",
                str(wav),
            ],
            check=True,
        )
        with wave.open(str(wav), "rb") as wf:
            raw = wf.readframes(wf.getnframes())
    samples = np.frombuffer(raw, dtype=np.int16).astype(np.float32) / 32768.0
    win = int(48000 * window_s)
    n_win = max(1, len(samples) // win)
    blocks = samples[: n_win * win].reshape(n_win, win)
    rms = np.sqrt(np.mean(blocks * blocks, axis=1) + 1e-12)
    dbs = 20.0 * np.log10(rms)
    # Ignore very last half-second fadeout window if slightly quieter
    interior = dbs[:-1] if len(dbs) > 2 else dbs
    gaps = [round(i * window_s, 2) for i, val in enumerate(interior) if float(val) < silence_db]
    return {
        "min_rms_db": round(float(np.min(interior)), 2),
        "median_rms_db": round(float(np.median(interior)), 2),
        "silence_gap_timestamps_s": gaps,
        "silence_gap_count": len(gaps),
    }


def _check_mp4_faststart(mp4_path: Path) -> bool | None:
    """Return True if the top-level MP4 'moov' atom precedes 'mdat' (-movflags +faststart)."""
    try:
        file_size = mp4_path.stat().st_size
        pos = 0
        moov_pos: int | None = None
        mdat_pos: int | None = None
        with mp4_path.open("rb") as fh:
            while pos + 8 <= file_size:
                fh.seek(pos)
                header = fh.read(8)
                if len(header) < 8:
                    break
                size = int.from_bytes(header[:4], "big")
                box_type = header[4:8]
                if size == 1:
                    ext = fh.read(8)
                    if len(ext) < 8:
                        break
                    size = int.from_bytes(ext, "big")
                elif size == 0:
                    size = file_size - pos
                if size < 8:
                    break
                if box_type == b"moov" and moov_pos is None:
                    moov_pos = pos
                elif box_type == b"mdat" and mdat_pos is None:
                    mdat_pos = pos
                if moov_pos is not None and mdat_pos is not None:
                    break
                pos += size
        if moov_pos is None or mdat_pos is None:
            return None
        return moov_pos < mdat_pos
    except OSError:
        return None


def _inspect_video_frames(mp4_path: Path, sample_max_s: float = 6.0, step_s: float = 0.5) -> dict[str, Any]:
    """Measure Frame 0 luma/contrast/hero sharpness/180x320 shelf contrast & best thumbnail timestamp."""
    try:
        import cv2  # type: ignore[import-not-found]
    except ImportError:
        return {"available": False}

    cap = cv2.VideoCapture(str(mp4_path))
    if not cap.isOpened():
        return {"available": False}

    try:
        fps = float(cap.get(cv2.CAP_PROP_FPS) or 30.0)
        total_frames = int(cap.get(cv2.CAP_PROP_FRAME_COUNT) or 0)
        if fps <= 0:
            fps = 30.0

        def _measure_bgr(frame_bgr: np.ndarray) -> tuple[float, float, float, float]:
            gray = cv2.cvtColor(frame_bgr, cv2.COLOR_BGR2GRAY)
            h, w = gray.shape[:2]
            luma_mean = float(gray.mean())
            luma_std = float(gray.std())
            y0, y1 = int(h * 0.27), int(h * 0.71)
            x0, x1 = int(w * 0.13), int(w * 0.87)
            hero = gray[y0:y1, x0:x1]
            hero_lap = float(cv2.Laplacian(hero, cv2.CV_64F).var())
            shelf = cv2.resize(gray, (180, 320), interpolation=cv2.INTER_AREA)
            shelf_std = float(shelf.std())
            return luma_mean, luma_std, hero_lap, shelf_std

        ok0, frame0 = cap.read()
        if not ok0 or frame0 is None:
            return {"available": False}

        f0_luma, f0_std, f0_lap, f0_shelf_std = _measure_bgr(frame0)
        best_sec = 0.0
        best_score = f0_lap * max(1.0, f0_shelf_std)
        best_lap = f0_lap

        t_s = step_s
        while t_s <= sample_max_s + 1e-6:
            idx = int(round(t_s * fps))
            if total_frames > 0 and idx >= total_frames:
                break
            cap.set(cv2.CAP_PROP_POS_FRAMES, idx)
            ok, fr = cap.read()
            if ok and fr is not None:
                _, _, lap, shelf_std = _measure_bgr(fr)
                score = lap * max(1.0, shelf_std)
                if score > best_score:
                    best_score = score
                    best_sec = round(t_s, 2)
                    best_lap = lap
            t_s += step_s

        return {
            "available": True,
            "frame0_luma_mean": round(f0_luma, 2),
            "frame0_std": round(f0_std, 2),
            "frame0_hero_lap_var": round(f0_lap, 2),
            "frame0_shelf_180x320_std": round(f0_shelf_std, 2),
            "best_thumbnail_frame_sec": best_sec,
            "best_thumbnail_hero_lap_var": round(best_lap, 2),
        }
    finally:
        cap.release()


def run_episode_qa(
    brand: BrandConfig,
    mp4_path: Path,
    episode_dir: Path,
    with_reel_watch: bool = False,
    repo_root: Path | None = None,
) -> dict[str, Any]:
    """Execute full technical, Frame 0, and YouTube Search SEO QA gate and save qa_report.json."""
    from cts_factory.config import validate_youtube_title
    from cts_factory.seo import (
        check_youtube_title_front_load,
        validate_youtube_description_seo,
        validate_youtube_tags,
        youtube_tag_budget_chars,
    )

    probe = _probe_video(mp4_path)
    loud = _measure_ebur128(mp4_path)
    rms = _scan_rms_gaps(mp4_path)
    faststart_ok = _check_mp4_faststart(mp4_path)
    probe["faststart_moov_before_mdat"] = faststart_ok

    vs = brand.video_spec
    min_d, max_d = vs.target_duration_sec
    violations: list[str] = []
    advisories: list[str] = []

    if (probe["width"], probe["height"]) != (vs.width, vs.height):
        violations.append(f"Resolution {probe['width']}x{probe['height']} != {vs.width}x{vs.height}")
    if abs(probe["fps"] - vs.fps) > 0.05:
        violations.append(f"FPS {probe['fps']} != {vs.fps}")
    if probe["video_codec"] != "h264":
        violations.append(f"video_codec {probe['video_codec']} != 'h264'")
    if probe["pix_fmt"] != vs.pixel_format:
        violations.append(f"pix_fmt {probe['pix_fmt']} != {vs.pixel_format}")
    if faststart_ok is False:
        advisories.append("MP4 moov atom appears after mdat (recommend encoding with -movflags +faststart).")
    if probe["audio_codec"] != vs.audio_codec:
        violations.append(f"audio_codec {probe['audio_codec']} != {vs.audio_codec}")
    if probe["audio_sample_rate"] != vs.audio_sample_rate:
        violations.append(f"audio_sample_rate {probe['audio_sample_rate']} != {vs.audio_sample_rate}")
    if probe["audio_channels"] != vs.audio_channels:
        violations.append(f"audio_channels {probe['audio_channels']} != {vs.audio_channels}")
    if not (min_d <= probe["duration_s"] <= max_d):
        violations.append(f"Duration {probe['duration_s']}s outside [{min_d}, {max_d}]s")
    if abs(loud["integrated_lufs"] - vs.audio_lufs) > 1.2:
        violations.append(f"Loudness {loud['integrated_lufs']} LUFS too far from {vs.audio_lufs}")
    if loud["true_peak_dbtp"] > vs.audio_true_peak_max:
        violations.append(f"True peak {loud['true_peak_dbtp']} dBTP > {vs.audio_true_peak_max}")
    if loud["lra_lu"] > vs.audio_lra_max + 0.2:
        violations.append(f"LRA {loud['lra_lu']} LU > {vs.audio_lra_max}")
    if rms["silence_gap_count"] > 0:
        violations.append(f"Detected {rms['silence_gap_count']} silence gaps < -55 dB at {rms['silence_gap_timestamps_s']}")

    # Minimum Visual & Packaging Standards Check (QUALITY_STANDARDS.md)
    from PIL import Image

    visual_standards: dict[str, Any] = {}
    cover_path = episode_dir / "cover.png"
    cover_jpg_path = episode_dir / "cover.jpg"
    grid_preview_path = episode_dir / "cover_grid_preview.png"
    if not cover_path.is_file():
        violations.append("Missing cover.png (required by QUALITY_STANDARDS.md)")
    else:
        with Image.open(cover_path) as cov:
            cw, ch = cov.size
            visual_standards["cover_size"] = [cw, ch]
            if (cw, ch) != (vs.width, vs.height):
                violations.append(f"Cover size {cw}x{ch} != {vs.width}x{vs.height}")
            crop_1x1 = np.asarray(cov.crop((0, 420, cw, 1500)).convert("RGB"), dtype=np.float32)
            crop_std = round(float(crop_1x1.std()), 2)
            visual_standards["cover_1x1_std"] = crop_std
            if crop_std < 12.0:
                violations.append(f"Cover 1:1 center crop looks blank/low-contrast (std={crop_std})")
    if cover_jpg_path.is_file():
        jpg_bytes = cover_jpg_path.stat().st_size
        visual_standards["cover_jpg_bytes"] = jpg_bytes
        if jpg_bytes > 50 * 1024 * 1024:
            violations.append(f"cover.jpg exceeds YouTube 50 MB thumbnail cap ({jpg_bytes} bytes)")
    else:
        advisories.append("Missing cover.jpg (required by Instagram Reels / YouTube thumbnails.set).")
    if not grid_preview_path.is_file():
        violations.append("Missing cover_grid_preview.png (required by QUALITY_STANDARDS.md)")

    frame_qa = _inspect_video_frames(mp4_path)
    if frame_qa.get("available"):
        visual_standards["frame0_qa"] = frame_qa
        if frame_qa["frame0_luma_mean"] < 12.0 or frame_qa["frame0_std"] < 12.0:
            violations.append(
                f"Frame 0 looks black/faded-in (luma={frame_qa['frame0_luma_mean']}, std={frame_qa['frame0_std']})"
            )
        if frame_qa["frame0_hero_lap_var"] < 200.0:
            advisories.append(
                f"Frame 0 hero sharpness is soft (Laplacian var={frame_qa['frame0_hero_lap_var']} < 200); "
                f"consider keeping t=0.0s dof_strength <= 0.45 or scrubbing Shorts thumbnail to t={frame_qa['best_thumbnail_frame_sec']}s."
            )

    script_path = episode_dir / "script.json"
    if script_path.is_file():
        script_raw = script_path.read_text(encoding="utf-8")
        for banned in ("DEG F", "(3 IN IN)"):
            if banned in script_raw:
                violations.append(f"Banned formatting token {banned!r} found in script.json")
        visual_standards["script_format_clean"] = True

    # Packaging & YouTube Search SEO Audit (publish_meta.json)
    seo_metadata: dict[str, Any] = {}
    meta_path = episode_dir / "publish_meta.json"
    if meta_path.is_file():
        meta = json.loads(meta_path.read_text(encoding="utf-8"))
        yt_title = str(meta.get("youtube_title", ""))
        yt_desc = str(meta.get("youtube_description", ""))
        yt_tags = [str(t) for t in (meta.get("youtube_tags") or [])]

        for err in validate_youtube_title(yt_title, max_chars=brand.publishing.youtube_title_max_chars):
            violations.append(f"publish_meta.youtube_title: {err}")

        front_load = check_youtube_title_front_load(yt_title)
        for warn in front_load["warnings"]:
            advisories.append(f"Title front-load: {warn}")

        for err in validate_youtube_description_seo(
            yt_desc,
            require_non_empty=False,
            max_chars=brand.publishing.youtube_description_max_chars,
        ):
            violations.append(f"publish_meta.youtube_description: {err}")
        if not yt_desc.strip():
            advisories.append(
                "publish_meta.youtube_description is blank (populate 1-2 natural English SEO sentences, 120-320 chars)."
            )

        if yt_tags:
            for err in validate_youtube_tags(yt_tags):
                violations.append(f"publish_meta.youtube_tags: {err}")
        else:
            advisories.append("publish_meta.youtube_tags is empty (add 8-10 focused multi-word en-US engineering tags).")

        seo_metadata = {
            "youtube_title_length": len(yt_title),
            "title_front_load": front_load,
            "youtube_description_chars": len(yt_desc.strip()),
            "youtube_tags_count": len(yt_tags),
            "youtube_tags_budget_chars": youtube_tag_budget_chars(yt_tags),
            "youtube_category_id": str(meta.get("youtube_category_id") or brand.publishing.youtube_category_id),
        }

    reel_watch_out: str | None = None
    if with_reel_watch:
        root = Path(repo_root) if repo_root else Path.cwd()
        reel_script = root / ".agents" / "skills" / "reel-watch" / "scripts" / "reel.py"
        res = subprocess.run(
            [
                "uv",
                "run",
                "--offline",
                "--with",
                "faster-whisper",
                "--with",
                "rapidocr",
                "--with",
                "onnxruntime",
                "--with",
                "imageio-ffmpeg",
                "python",
                str(reel_script),
                str(mp4_path),
                "--engine",
                "local",
                "--max-frames",
                "16",
                "--llm",
                "off",
            ],
            cwd=str(root),
            capture_output=True,
            text=True,
            check=True,
        )
        reel_watch_out = res.stdout.strip()

    report: dict[str, Any] = {
        "mp4_path": str(mp4_path),
        "passed": len(violations) == 0,
        "violations": violations,
        "advisories": advisories,
        "ffprobe": probe,
        "ebur128": loud,
        "rms_scan": rms,
        "visual_standards": visual_standards,
        "seo_metadata": seo_metadata,
        "reel_watch_stdout": reel_watch_out,
    }
    (episode_dir / "qa_report.json").write_text(
        json.dumps(report, indent=2, ensure_ascii=False) + "\n", encoding="utf-8"
    )
    return report
