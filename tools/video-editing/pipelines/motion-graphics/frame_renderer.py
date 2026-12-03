#!/usr/bin/env python3
"""Reusable programmatic 2D motion-graphics & FFmpeg x264 pipe helpers."""

from __future__ import annotations

import subprocess
from pathlib import Path
from typing import Callable, Iterable


def clamp01(x: float) -> float:
    """Clamp scalar x to [0.0, 1.0]."""
    return 0.0 if x <= 0.0 else (1.0 if x >= 1.0 else float(x))


def progress(t: float, start: float, duration: float) -> float:
    """Return normalized linear progress in [0.0, 1.0] for time t over [start, start + duration]."""
    if duration <= 0.0:
        return 1.0 if t >= start else 0.0
    return clamp01((t - start) / duration)


def ease_out_cubic(x: float) -> float:
    """Fast-launch cubic ease-out curve in [0.0, 1.0]."""
    x = clamp01(x)
    return 1.0 - (1.0 - x) ** 3


def ease_in_out_cubic(x: float) -> float:
    """Symmetric S-curve cubic ease in [0.0, 1.0]."""
    x = clamp01(x)
    if x < 0.5:
        return 4.0 * x * x * x
    return 1.0 - ((-2.0 * x + 2.0) ** 3) / 2.0


def even_dimension(n: int) -> int:
    """Round an integer pixel dimension up to the nearest even integer required by yuv420p/libx264."""
    return n if n % 2 == 0 else n + 1


def make_vignette_scrim(
    width: int = 1920,
    height: int = 1080,
    rgb: tuple[int, int, int] = (5, 19, 44),
    base_alpha: float = 0.62,
    top_boost: float = 0.24,
    left_boost: float = 0.14,
    clarity_center: tuple[float, float] = (0.78, 0.52),
    clarity_radii: tuple[float, float] = (0.22, 0.18),
    clarity_dip: float = 0.24,
) -> "Image.Image":
    """Build a translucent RGBA scrim that keeps typography sharp while preserving a focal window."""
    import numpy as np
    from PIL import Image

    y = np.linspace(0.0, 1.0, height, dtype=np.float32)[:, None]
    x = np.linspace(0.0, 1.0, width, dtype=np.float32)[None, :]

    alpha = np.full((height, width), base_alpha, dtype=np.float32)
    alpha += np.clip((0.18 - y) / 0.18, 0.0, 1.0) * top_boost
    alpha += np.clip((0.68 - x) / 0.20, 0.0, 1.0) * left_boost

    cx, cy = clarity_center
    rx, ry = clarity_radii
    dist2 = ((x - cx) / max(rx, 1e-4)) ** 2 + ((y - cy) / max(ry, 1e-4)) ** 2
    alpha -= np.exp(-dist2) * clarity_dip
    alpha = np.clip(alpha, 0.36, 0.88)

    scrim_rgb = np.empty((height, width, 3), dtype=np.uint8)
    scrim_rgb[..., 0] = rgb[0]
    scrim_rgb[..., 1] = rgb[1]
    scrim_rgb[..., 2] = rgb[2]
    rgba = np.dstack([scrim_rgb, np.clip(alpha * 255.0, 0, 255).astype(np.uint8)])
    return Image.fromarray(rgba, mode="RGBA")


def stream_encode_mp4(
    frame_iter: Iterable["Image.Image"] | Callable[[int], "Image.Image"],
    total_frames: int,
    out_path: str | Path,
    width: int = 1920,
    height: int = 1080,
    fps: int = 60,
    crf: int = 16,
    preset: str = "medium",
) -> Path:
    """Pipe RGB video frames directly into ffmpeg libx264 (yuv420p, +faststart)."""
    w = even_dimension(width)
    h = even_dimension(height)
    out = Path(out_path)
    out.parent.mkdir(parents=True, exist_ok=True)

    cmd = [
        "ffmpeg", "-y",
        "-f", "rawvideo",
        "-vcodec", "rawvideo",
        "-s", f"{w}x{h}",
        "-pix_fmt", "rgb24",
        "-r", str(fps),
        "-i", "-",
        "-c:v", "libx264",
        "-pix_fmt", "yuv420p",
        "-preset", preset,
        "-crf", str(crf),
        "-movflags", "+faststart",
        str(out),
    ]
    proc = subprocess.Popen(cmd, stdin=subprocess.PIPE, stderr=subprocess.PIPE)
    assert proc.stdin is not None
    try:
        if callable(frame_iter):
            for idx in range(total_frames):
                img = frame_iter(idx).convert("RGB")
                if img.size != (w, h):
                    img = img.resize((w, h))
                proc.stdin.write(img.tobytes())
        else:
            for count, img in enumerate(frame_iter):
                if count >= total_frames:
                    break
                rgb = img.convert("RGB")
                if rgb.size != (w, h):
                    rgb = rgb.resize((w, h))
                proc.stdin.write(rgb.tobytes())
        proc.stdin.close()
        stderr = proc.stderr.read().decode("utf-8", errors="replace") if proc.stderr else ""
        rc = proc.wait()
        if rc != 0:
            raise RuntimeError(f"ffmpeg failed (rc={rc}): {stderr[-500:]}")
    finally:
        if proc.poll() is None:
            proc.terminate()
    return out
