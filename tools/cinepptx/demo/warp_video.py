"""Scene 4 video: a 3D "time warp" from today (2026) to age 30 (2040).

Rendered offline with numpy/PIL so the .pptx needs nothing but its own media.
Frame-exact handoff contract:
  * frame 0       == solid BG_DARK (what the previous Morph keyframe ends on)
  * last ~0.8s    == SUNRISE still, also exported as PNG and used as the next
                     slide's background, so the cut to vector content is invisible.
"""
from __future__ import annotations

import math
import os
import sys

import numpy as np
from PIL import Image, ImageDraw, ImageFont

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from cinepptx.video import encode, vertical_gradient, bloom  # noqa: E402

W, H, FPS = 1920, 1080, 30
DUR = 7.0
BG_DARK = (7, 11, 20)
FONT = "/usr/share/fonts/opentype/ipafont-gothic/ipag.ttf"

SUNRISE_STOPS = [(0.0, (16, 22, 58)), (0.38, (74, 52, 118)), (0.62, (226, 112, 92)),
                 (0.80, (255, 183, 107)), (1.0, (255, 226, 170))]


def sunrise() -> np.ndarray:
    img = vertical_gradient(W, H, SUNRISE_STOPS)
    # sun glow near the horizon
    y, x = np.mgrid[0:H, 0:W]
    d = np.sqrt(((x - W / 2) / W) ** 2 * 3 + ((y - H * 0.86) / H) ** 2 * 6)
    glow = np.clip(1 - d * 1.6, 0, 1) ** 2.2
    img += glow[..., None] * np.array([255, 210, 150], np.float32) * 0.55
    return np.clip(img, 0, 255)


def ease_in_out(t):
    return t * t * (3 - 2 * t)


def render(out_mp4: str, out_first: str, out_last: str):
    rng = np.random.default_rng(7)
    N = 2600
    # star tunnel: cylinder around the z axis
    ang = rng.uniform(0, 2 * np.pi, N)
    rad = rng.uniform(1.2, 9.0, N)
    sx, sy = np.cos(ang) * rad, np.sin(ang) * rad * 0.75
    sz = rng.uniform(0.5, 120, N)
    hue = rng.uniform(0, 1, N)
    sun = sunrise()
    focal = (W / 2) / math.tan(math.radians(70) / 2)
    font_big = ImageFont.truetype(FONT, 240)
    font_small = ImageFont.truetype(FONT, 54)
    years = [(2026 + i, 16 + i) for i in range(0, 15)]
    # years placed along z; camera travels through them
    yz = np.linspace(12, 300, len(years))
    total = int(DUR * FPS)
    last_np = None

    # camera z(t): accelerate, cruise, decelerate (integral of a smooth speed curve)
    ts = np.linspace(0, 1, total)
    speed = np.interp(ts, [0, .08, .35, .7, .82, 1], [0, 0.4, 3.2, 3.2, 0.4, 0])
    camz = np.cumsum(speed)
    camz = camz / camz[-1] * 310

    def frames():
        nonlocal last_np
        prev = None
        for f in range(total):
            t = f / (total - 1)
            cz = camz[f]
            # base: dark -> sunrise blend in the last 30%
            mix = ease_in_out(np.clip((t - 0.72) / 0.18, 0, 1))
            base = np.array(BG_DARK, np.float32)[None, None, :] * (1 - mix) + sun * mix
            if t < 0.02:
                frame = np.broadcast_to(np.array(BG_DARK, np.uint8), (H, W, 3)).copy()
                yield frame
                continue
            layer = Image.new("RGB", (W, H), (0, 0, 0))
            dr = ImageDraw.Draw(layer)
            # stars (wrap around so the tunnel is endless)
            rel = (sz - cz) % 120
            rel_prev = rel + (camz[f] - camz[f - 1]) * 1.6 if f else rel
            vis = (rel > 0.4)
            k = focal / rel
            kp = focal / np.maximum(rel_prev, 0.4)
            px, py = W / 2 + sx * k, H / 2 + sy * k
            qx, qy = W / 2 + sx * kp, H / 2 + sy * kp
            star_fade = (1 - mix) * min(1.0, t / 0.08)
            for i in np.nonzero(vis)[0]:
                b = min(1.0, 6 / rel[i]) * star_fade
                if b < 0.03:
                    continue
                c = (int(150 + 105 * b), int(170 + 85 * b * (0.6 + 0.4 * hue[i])), 255)
                c = tuple(int(v * b) for v in c)
                wdt = max(1, int(3.5 * b))
                dr.line([(qx[i], qy[i]), (px[i], py[i])], fill=c, width=wdt)
            # year markers
            for (yr, age), z in zip(years, yz):
                r = z - cz
                if r < 0.6 or r > 90:
                    continue
                kk = focal / r
                a = min(1, (90 - r) / 30) * min(1, (r - 0.6) / 3) * (1 - mix)
                if a <= 0.02:
                    continue
                scale = kk / focal * 3.2
                fs = int(240 * scale)
                if fs < 6:
                    continue
                fnt = font_big.font_variant(size=min(fs, 900))
                txt = str(yr)
                x0 = W / 2 + (((yr % 3) - 1) * 2.2) * kk
                y0 = H / 2 + (((yr % 2) * 2 - 1) * 1.0) * kk
                col = (int(120 * a), int(220 * a), int(255 * a))
                dr.text((x0, y0), txt, font=fnt, fill=col, anchor="mm")
                fs2 = max(6, int(54 * scale))
                dr.text((x0, y0 + fs * 0.62), f"{age}歳", font=font_small.font_variant(size=min(fs2, 300)),
                        fill=(int(255 * a), int(200 * a), int(140 * a)), anchor="mm")
            layer = bloom(layer, 14, 0.8)
            arr = np.asarray(layer, np.float32)
            # white flash at the arrival
            flash = math.exp(-((t - 0.80) / 0.035) ** 2)
            frame = base + arr + 255 * flash * 0.85
            frame = np.clip(frame, 0, 255).astype(np.uint8)
            last_np = frame
            yield frame

    n = encode(frames(), out_mp4, W, H, FPS)
    Image.fromarray(np.broadcast_to(np.array(BG_DARK, np.uint8), (H, W, 3)).copy()).save(out_first)
    Image.fromarray(sun.astype(np.uint8)).save(out_last)
    return n / FPS


if __name__ == "__main__":
    out = sys.argv[1] if len(sys.argv) > 1 else "build"
    os.makedirs(out, exist_ok=True)
    d = render(f"{out}/warp.mp4", f"{out}/warp_first.png", f"{out}/sunrise.png")
    print("rendered", d, "s")
