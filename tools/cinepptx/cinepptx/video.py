"""Offline video rendering helpers (numpy/PIL frames -> H.264 MP4 via ffmpeg).

PowerPoint compatibility notes (Windows PowerPoint 2013+ / Microsoft 365):
  * H.264 High profile, yuv420p, AAC-less (silent) MP4 plays through Media
    Foundation without any codec pack.
  * +faststart puts the moov atom first (faster start when embedded).
  * Even width/height; 1920x1080 @ 30fps keeps files small enough to embed.
"""
from __future__ import annotations

import subprocess
from typing import Iterable

import numpy as np
from PIL import Image, ImageDraw, ImageFilter


def encode(frames: Iterable[np.ndarray], path: str, w: int, h: int, fps: int = 30, crf: int = 23):
    cmd = ["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24",
           "-s", f"{w}x{h}", "-r", str(fps), "-i", "-", "-an",
           "-c:v", "libx264", "-profile:v", "high", "-level", "4.1", "-pix_fmt", "yuv420p",
           "-preset", "slow", "-crf", str(crf), "-tune", "film", "-movflags", "+faststart", path]
    proc = subprocess.Popen(cmd, stdin=subprocess.PIPE)
    n = 0
    for f in frames:
        proc.stdin.write(np.ascontiguousarray(f, dtype=np.uint8).tobytes())
        n += 1
    proc.stdin.close()
    if proc.wait() != 0:
        raise RuntimeError("ffmpeg failed")
    return n


def glow_sprite(size=128, color=(255, 255, 255), core=0.12, falloff=2.2) -> Image.Image:
    """Radial soft glow PNG (RGBA) – used for stars / bokeh / particles."""
    y, x = np.mgrid[-1:1:size * 1j, -1:1:size * 1j]
    r = np.sqrt(x * x + y * y)
    a = np.clip(1 - r, 0, 1) ** falloff
    a = np.maximum(a, (r < core).astype(float))
    img = np.zeros((size, size, 4), np.uint8)
    img[..., 0], img[..., 1], img[..., 2] = color
    img[..., 3] = (a * 255).astype(np.uint8)
    return Image.fromarray(img, "RGBA")


def vertical_gradient(w, h, stops) -> np.ndarray:
    """stops: [(pos0..1, (r,g,b)), ...] -> float32 HxWx3"""
    ys = np.linspace(0, 1, h)
    out = np.zeros((h, 3), np.float32)
    pos = [s[0] for s in stops]
    for c in range(3):
        out[:, c] = np.interp(ys, pos, [s[1][c] for s in stops])
    return np.repeat(out[:, None, :], w, axis=1)


def bloom(img: Image.Image, radius=18, strength=0.9) -> Image.Image:
    """Cheap bloom: blurred copy added on top (screen-ish)."""
    blur = img.filter(ImageFilter.GaussianBlur(radius))
    a = np.asarray(img, np.float32)
    b = np.asarray(blur, np.float32)
    return Image.fromarray(np.clip(a + b * strength, 0, 255).astype(np.uint8))
