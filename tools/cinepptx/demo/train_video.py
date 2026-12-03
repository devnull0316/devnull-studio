"""Scene 4 video: a cab-view train ride on the fictional みらい線.

Rendered offline (numpy/PIL), so the .pptx only carries an MP4.
Handoff contract:
  * frame 0      == pure black  (the previous Morph keyframe dives into a tunnel)
  * last ~1.2 s  == a still daylight frame, also saved as PNG and used as the
                    next slide's background, so the cut to vector text is invisible.
"""
from __future__ import annotations

import math
import os
import sys

import numpy as np
from PIL import Image, ImageDraw, ImageFont

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from cinepptx.video import encode  # noqa: E402

W, H, FPS = 1920, 1080, 30
SS = 2                         # supersampling factor
DUR = 9.0
FONT = "/usr/share/fonts/opentype/ipafont-gothic/ipag.ttf"
LINE = (243, 152, 0)           # みらい線 line colour
INK = (34, 40, 49)

CAM_H = 1.7                    # eye height (m)
FOC = 1250 * SS
HOR = int(H * SS * 0.47)
CX = W * SS / 2

TUNNEL_EXIT = 45.0
STATIONS = [(150, "まよい", "MAYOI"), (285, "つづけ", "TSUZUKE"), (405, "よりみち", "YORIMICHI")]
TOTAL = 520.0


def P(x, y, d):
    """world (lateral x, height y, forward distance d) -> supersampled screen"""
    d = max(d, 0.05)
    return (CX + FOC * x / d, HOR + FOC * (CAM_H - y) / d)


def sign_img(name, roma, prev, nxt):
    w, h = 900, 420
    im = Image.new("RGB", (w, h), (255, 255, 255))
    d = ImageDraw.Draw(im)
    f_big = ImageFont.truetype(FONT, 150)
    f_rom = ImageFont.truetype(FONT, 46)
    f_sm = ImageFont.truetype(FONT, 40)
    d.text((w / 2, 140), name, font=f_big, fill=INK, anchor="mm")
    d.text((w / 2, 250), roma, font=f_rom, fill=(110, 116, 125), anchor="mm")
    d.rectangle([0, 300, w, 340], fill=LINE)
    d.text((30, 385), "← " + prev, font=f_sm, fill=INK, anchor="lm")
    d.text((w - 30, 385), nxt + " →", font=f_sm, fill=INK, anchor="rm")
    d.rectangle([0, 0, w - 1, h - 1], outline=(150, 150, 150), width=4)
    return im


def sky_ground() -> np.ndarray:
    hh = H * SS
    ww = W * SS
    img = np.zeros((hh, ww, 3), np.float32)
    ys = np.arange(hh)[:, None]
    t = np.clip(ys / HOR, 0, 1)
    sky = (1 - t) * np.array([104, 166, 214]) + t * np.array([226, 238, 243])
    g = np.clip((ys - HOR) / (hh - HOR), 0, 1)
    grass = (1 - g) * np.array([150, 176, 128]) + g * np.array([92, 136, 70])
    img += np.where(ys < HOR, sky, grass)[:, None, :]
    return img


def hills(base: np.ndarray):
    im = Image.fromarray(base.astype(np.uint8))
    d = ImageDraw.Draw(im)
    ww = W * SS
    rng = np.random.default_rng(3)
    for layer, (col, amp, off) in enumerate([((182, 198, 206), 60, 0), ((160, 182, 176), 38, 9)]):
        pts = [(0, HOR)]
        for x in range(0, ww + 40, 40):
            y = HOR - SS * (off + amp * (0.5 + 0.5 * math.sin(x / (ww / (3 + layer * 2)) + layer * 2))
                            + 12 * rng.random())
            pts.append((x, y))
        pts.append((ww, HOR))
        d.polygon(pts, fill=col)
    # soft clouds
    for cx, cy, r in [(0.18, 0.12, 120), (0.32, 0.2, 80), (0.7, 0.1, 140), (0.85, 0.24, 90)]:
        for k in range(6):
            dx = (k - 2.5) * r * 0.55 * SS
            rr = r * SS * (0.55 + 0.25 * math.sin(k * 1.7))
            x0, y0 = cx * ww + dx, cy * H * SS
            d.ellipse([x0 - rr, y0 - rr * 0.6, x0 + rr, y0 + rr * 0.6], fill=(246, 249, 251))
    return np.asarray(im, np.float32)


def speed_profile(n):
    ts = np.linspace(0, 1, n)
    v = np.interp(ts, [0, .12, .3, .62, .78, .87, 1], [10, 30, 70, 70, 22, 0, 0])
    s = np.cumsum(v)
    return s / s[-1] * TOTAL


def render(out_mp4, out_first, out_last):
    n = int(DUR * FPS)
    s_all = speed_profile(n)
    base = hills(sky_ground())
    signs = {}
    names = ["いま", "はじめ"] + [s[1] for s in STATIONS] + ["30歳"]
    for i, (pos, nm, ro) in enumerate(STATIONS):
        signs[pos] = sign_img(nm, ro, names[i + 1], names[i + 3])
    last = None

    def frame(f):
        s = s_all[f]
        im = Image.fromarray(base.astype(np.uint8))
        d = ImageDraw.Draw(im)
        far = 900
        # ballast band
        d.polygon([P(-1.7, 0, 1.0), P(1.7, 0, 1.0), P(1.7, 0, far), P(-1.7, 0, far)], fill=(150, 146, 140))
        # sleepers
        sp = 0.62
        first = math.ceil((s + 1.0) / sp)
        for i in range(first + int(140 / sp), first - 1, -1):
            dd = i * sp - s
            if dd < 0.9:
                continue
            d.polygon([P(-1.15, 0, dd), P(1.15, 0, dd), P(1.15, 0, dd + 0.24), P(-1.15, 0, dd + 0.24)],
                      fill=(104, 88, 76))
        # rails
        for xr in (-0.75, 0.75):
            d.polygon([P(xr - 0.035, 0.15, 1.0), P(xr + 0.035, 0.15, 1.0), P(xr + 0.035, 0.15, far),
                       P(xr - 0.035, 0.15, far)], fill=(214, 216, 220))
        # objects along the track, far -> near
        objs = []
        for k in range(int(s // 50) - 1, int((s + 600) // 50) + 1):
            dd = k * 50 - s
            if 1.5 < dd < 600:
                objs.append((dd, "pole", None))
        for pos, img in signs.items():
            for side_off in (0,):
                dd = pos - s
                if 1.0 < dd < 700:
                    objs.append((dd, "station", img))
        objs.sort(key=lambda o: -o[0])
        for dd, kind, img in objs:
            if kind == "pole":
                for xp in (2.6, -2.6):
                    a, b = P(xp - 0.12, 0, dd), P(xp + 0.12, 6.0, dd)
                    d.rectangle([min(a[0], b[0]), b[1], max(a[0], b[0]), a[1]], fill=(96, 100, 106))
                    c1, c2 = P(xp, 5.6, dd), P(0, 5.6, dd)
                    d.line([c1, c2], fill=(96, 100, 106), width=max(1, int(0.08 * FOC / dd)))
            else:
                # platform slab on the right, 70 m long
                d0, d1 = max(1.0, dd), dd + 70
                if d1 > 1.0:
                    d.polygon([P(1.85, 1.0, d0), P(6.0, 1.0, d0), P(6.0, 1.0, d1), P(1.85, 1.0, d1)], fill=(196, 193, 186))
                    d.polygon([P(1.85, 0, d0), P(1.85, 1.0, d0), P(1.85, 1.0, d1), P(1.85, 0, d1)], fill=(150, 147, 142))
                    d.polygon([P(2.1, 1.0, d0), P(2.4, 1.0, d0), P(2.4, 1.0, d1), P(2.1, 1.0, d1)], fill=(236, 196, 52))
                # station sign standing on the platform, facing the train
                sd = dd + 12
                if sd > 1.2:
                    (x0, y0), (x1, y1) = P(2.9, 3.6, sd), P(5.3, 2.48, sd)
                    wpx, hpx = int(x1 - x0), int(y1 - y0)
                    if wpx > 2 and hpx > 2 and x0 < W * SS:
                        im.paste(img.resize((wpx, hpx), Image.BILINEAR), (int(x0), int(y0)))
                        for xp in (3.3, 4.9):
                            a, b = P(xp - 0.05, 1.0, sd), P(xp + 0.05, 2.48, sd)
                            d.rectangle([a[0], b[1], b[0], a[1]], fill=(120, 124, 130))
        # overhead wire
        d.line([P(0, 5.6, 1.5), P(0, 5.6, far)], fill=(70, 70, 74), width=2 * SS)
        # tunnel overlay
        D = TUNNEL_EXIT - s
        arr = np.asarray(im, np.float32)
        if D > 0.2:
            mask = Image.new("L", im.size, 0)
            md = ImageDraw.Draw(mask)
            (ax0, ay0), (ax1, ay1) = P(-2.8, 5.8, D), P(2.8, 0.0, D)
            md.rectangle([ax0, ay0 + (ay1 - ay0) * 0.35, ax1, ay1], fill=255)
            md.ellipse([ax0, ay0, ax1, ay0 + (ay1 - ay0) * 0.7], fill=255)
            m = np.asarray(mask, np.float32)[..., None] / 255
            dark = np.zeros_like(arr)
            # tunnel wall lights
            ld = Image.fromarray(dark.astype(np.uint8))
            lw = ImageDraw.Draw(ld)
            for k in range(int(s // 12), int((s + D) // 12) + 1):
                dd = k * 12 - s + 6
                if 0.8 < dd < D:
                    for xl in (-2.5, 2.5):
                        px, py = P(xl, 2.6, dd)
                        r = max(1.5, 0.12 * FOC / dd)
                        lw.ellipse([px - r * 2.4, py - r * 0.6, px + r * 2.4, py + r * 0.6], fill=(255, 196, 120))
            dark = np.asarray(ld, np.float32)
            arr = arr * m + dark * (1 - m)
        # exposure bloom just after the exit, fade-in from black at the start
        t = f / (n - 1)
        expo = math.exp(-((s - TUNNEL_EXIT - 4) / 9) ** 2) if s > TUNNEL_EXIT - 3 else 0
        arr = arr + (255 - arr) * expo * 0.75
        arr *= min(1.0, f / 6)
        out = Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8)).resize((W, H), Image.LANCZOS)
        return np.asarray(out)

    def frames():
        nonlocal last
        prev_s = None
        cache = None
        for f in range(n):
            if prev_s is not None and abs(s_all[f] - prev_s) < 1e-6 and cache is not None:
                yield cache
                continue
            if f == 0:
                cache = np.zeros((H, W, 3), np.uint8)
            else:
                cache = frame(f)
            prev_s = s_all[f]
            last = cache
            yield cache

    encode(frames(), out_mp4, W, H, FPS)
    Image.fromarray(np.zeros((H, W, 3), np.uint8)).save(out_first)
    Image.fromarray(last).save(out_last)
    return DUR


if __name__ == "__main__":
    out = sys.argv[1] if len(sys.argv) > 1 else "build"
    os.makedirs(out, exist_ok=True)
    render(f"{out}/train.mp4", f"{out}/train_first.png", f"{out}/arrival.png")
    print("ok")
