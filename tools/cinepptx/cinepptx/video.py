"""Offline video rendering helpers (numpy/PIL frames -> H.264 MP4 via ffmpeg).

PowerPoint compatibility notes (Windows PowerPoint 2013+ / Microsoft 365):
  * H.264 High profile, yuv420p, AAC-less (silent) MP4 plays through Media
    Foundation without any codec pack.
  * +faststart puts the moov atom first (faster start when embedded).
  * Even width/height; 1920x1080 @ 30fps keeps files small enough to embed.
"""
from __future__ import annotations

import shutil
import subprocess
from typing import Iterable, Optional

import numpy as np
from PIL import Image, ImageDraw, ImageFilter


def ffmpeg_exe() -> str:
    """ffmpeg on PATH, else the binary bundled with imageio-ffmpeg (pip install imageio-ffmpeg)."""
    exe = shutil.which("ffmpeg")
    if exe:
        return exe
    try:
        import imageio_ffmpeg
        return imageio_ffmpeg.get_ffmpeg_exe()
    except ImportError:
        raise RuntimeError("ffmpeg not found (install it or `pip install imageio-ffmpeg`)")


def encode(frames: Iterable[np.ndarray], path: str, w: int, h: int, fps: int = 30, crf: int = 23):
    cmd = [ffmpeg_exe(), "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24",
           "-s", f"{w}x{h}", "-r", str(fps), "-i", "-", "-an",
           # RGB -> BT.709 limited-range YUV, tagged as such (untagged HD video is decoded as
           # BT.709; converting with ffmpeg's default BT.601 matrix would shift hues and make
           # the last frame differ from the PNG layers on the next slide)
           "-vf", "scale=out_color_matrix=bt709:out_range=tv:flags=accurate_rnd+full_chroma_int",
           "-colorspace", "bt709", "-color_primaries", "bt709", "-color_trc", "bt709", "-color_range", "tv",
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


# --------------------------------------------------------------------------
# 2.5D compositing: the same World/Cam layout that becomes Morph keyframes,
# rasterised into a video frame.  A frame rendered for camera C is therefore
# the same picture PowerPoint draws for a slide rendered with camera C, which is
# what makes the video <-> slide handoff seamless.
# --------------------------------------------------------------------------

def load_layer(path: str) -> np.ndarray:
    """Image -> premultiplied float32 RGBA (0..1)."""
    im = Image.open(path).convert("RGBA")
    a = np.asarray(im, np.float32) / 255.0
    a[..., :3] *= a[..., 3:4]
    return a


def compose(world, cam, images: dict, w: int = 1920, h: int = 1080, overrides: Optional[dict] = None,
            hide: Optional[set] = None, background=(0, 0, 0), alpha_mul: Optional[dict] = None) -> np.ndarray:
    """Rasterise the picture objects of `world` seen from `cam`.

    images: src -> premultiplied RGBA float array (see load_layer); the key is the
    object's style["src"].  Returns float32 HxWx3 in 0..255."""
    import cv2
    out = np.empty((h, w, 3), np.float32)
    out[:] = np.asarray(background, np.float32) / 255.0
    sx_c, sy_c = w / 1920.0, h / 1080.0          # canvas px -> output px
    for o, p, x, y, ww, hh, a, rot in world.layout(cam, overrides, hide):
        if o.kind != "picture" or a <= 0.002:
            continue
        if alpha_mul and o.name in alpha_mul:
            a *= alpha_mul[o.name]
        src = images[o.style["src"]]
        ih, iw = src.shape[:2]
        kx, ky = ww * sx_c / iw, hh * sy_c / ih
        img = src
        if min(kx, ky) < 0.5:                      # big minification: pre-shrink (area) to avoid aliasing
            f = max(1, int(0.75 / min(kx, ky)))
            img = cv2.resize(src, (max(1, iw // f), max(1, ih // f)), interpolation=cv2.INTER_AREA)
            kx, ky = kx * iw / img.shape[1], ky * ih / img.shape[0]
        cx, cy = (x + ww / 2) * sx_c, (y + hh / 2) * sy_c
        th = np.radians(rot)
        c, s = np.cos(th), np.sin(th)
        ih2, iw2 = img.shape[:2]
        # src px (u,v) -> dst: centre, scale, rotate (clockwise in screen space), translate
        M = np.array([[c * kx, -s * ky, 0.0], [s * kx, c * ky, 0.0]], np.float64)
        M[:, 2] = [cx, cy] - M[:, :2] @ np.array([iw2 / 2.0, ih2 / 2.0])
        warped = cv2.warpAffine(img, M, (w, h), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_CONSTANT,
                                borderValue=(0, 0, 0, 0))
        al = warped[..., 3:4] * a
        out = out * (1 - al) + warped[..., :3] * a
    return out * 255.0
