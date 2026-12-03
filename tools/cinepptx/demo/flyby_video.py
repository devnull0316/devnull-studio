"""シーン4の動画: 月面すれすれを飛び、地平線の向こうから昼の側の惑星が昇る（生成画像の 2.5D）。

オフラインで描くので、.pptx には MP4 が 1 本入るだけ。
  0.0-0.3 s  黒            直前のスライド（月へ飛び込んで黒になる）と同じ
  0.3-5.0 s  月面飛行       月面の画像 1 枚を、地面の遠近の式でゆがめて前へ進む。
                            地平線から下の距離 r（px）は地面までの奥行きに反比例するので、
                            カメラが Δ 進むと r_out = r_src / (1 - a r_src)（a は Δ に比例）。
                            手前ほど速く流れ、地平線は動かない＝本当に地面の上を飛んでいる。
                            シャッター区間の平均でブラー、わずかに左右へ傾く
  4.3-5.4 s  日の出         地平線の右から太陽が出て、フレアの筋が伸び、露出が上がって白く飛ぶ
  5.0-10.6 s 惑星が昇る     scenery の vs（星空・惑星・月）を、Morph と同じ World / Cam で合成。
                            月の正面から引きながら上を向くクレーン。月（奥行き 7）は大きく、
                            惑星（30）は少し、星（400）はほとんど動かない（視差）
  10.6-12 s  静止           vs を REST カメラで見た絵＝次のスライドと同じ

Run:  python demo/flyby_video.py [out_dir]
"""
from __future__ import annotations

import math
import os
import sys

import numpy as np
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, ".."))
sys.path.insert(0, HERE)

from cinepptx import Cam  # noqa: E402
from cinepptx.video import compose, encode, load_layer  # noqa: E402
import scenery  # noqa: E402

W, H, FPS = 1920, 1080, 30
DUR = 12.0
T_BLACK, T_FLASH, T_SETTLE = 0.30, 5.0, 10.6
SHUTTER = 0.5


def smooth(x):
    x = min(1.0, max(0.0, x))
    return x * x * (3 - 2 * x)


# ---------------------------------------------------------------- ground ----
class Ground:
    """The moon layer (premultiplied RGBA, padded) cut back to the frame, remapped as a ground plane."""

    def __init__(self, path):
        im = np.asarray(Image.open(path).convert("RGBA"), np.float32)
        ph, pw = im.shape[:2]
        px, py = (pw - W) // 2, (ph - H) // 2
        im = im[py:py + H, px:px + W]
        a = im[..., 3:4] / 255.0
        self.rgba = np.concatenate([im[..., :3] * a, a * 255.0], -1)     # premultiplied
        rows = np.where(a[..., 0] > 0.5, np.arange(H)[:, None], H).min(0)
        self.yh = float(np.median(rows))                                   # horizon line
        self.vx = W * 0.5
        ys, xs = np.mgrid[0:H, 0:W].astype(np.float32)
        self.dx, self.dy = xs - self.vx, ys - self.yh
        self.r = np.maximum(self.dy, 0)
        self.rmax = float(self.r.max())

    def sample(self, a):
        import cv2
        k = 1.0 / (1.0 + a * self.r / self.rmax)
        mx = (self.vx + self.dx * k).astype(np.float32)
        my = (self.yh + self.dy * k).astype(np.float32)
        return cv2.remap(self.rgba, mx, my, cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT_101)


def travel(t):
    """forward travel a(t): fast from the start, still accelerating into the flash"""
    u = (t - T_BLACK) / (T_FLASH - T_BLACK)
    return 6.0 * (0.55 * u + 0.45 * u * u)


def sway(t):
    return 1.3 * math.sin(t * 1.7) + 0.5 * math.sin(t * 3.1 + 1.0)        # roll, degrees


# ---------------------------------------------------------------- valley ----
MOON = scenery.LAYER["moon"]
# looking straight at the moon layer (it fills the frame like the original photo), a little closer
C0 = Cam(0.0, MOON["cy"] / (scenery.REST.focal / MOON["depth"]) * 0.97, 0.6, roll=1.2)


def crane(t):
    s = min(1.0, max(0.0, (t - T_FLASH) / (T_SETTLE - T_FLASH)))
    u = 1 - (1 - s) ** 3
    return C0.lerp(scenery.REST, u), s


def rise(s):
    """extra downward offset of the planet (world units at its depth): it climbs from behind
    the horizon faster than parallax alone would give"""
    return 9.0 * (1 - smooth(s / 0.85))


def exposure(t):
    if t < 4.3:
        return 0.0
    if t < T_FLASH:
        return smooth((t - 4.3) / (T_FLASH - 4.3)) ** 1.8
    e = 1 - smooth((t - T_FLASH) / 1.1)
    return e if e > 1e-3 else 0.0


def flare_amount(t):
    if t < 4.0:
        return 0.0
    if t < T_FLASH:
        return smooth((t - 4.0) / (T_FLASH - 4.0))
    return 1 - smooth((t - T_FLASH) / 2.6)


def bloom(img, strength):
    import cv2
    if strength <= 0:
        return img
    hi = np.maximum(img - 180.0, 0)
    return img + (cv2.GaussianBlur(hi, (0, 0), 18) + 0.5 * cv2.GaussianBlur(hi, (0, 0), 55)) * strength


def roll_frame(img, deg, zoom=1.04):
    import cv2
    if abs(deg) < 1e-3 and zoom == 1:
        return img
    M = cv2.getRotationMatrix2D((W / 2, H / 2), deg, zoom)
    return cv2.warpAffine(img, M, (W, H), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT_101)


def render(out_mp4, out_first, out_last):
    import cv2
    n = int(round(DUR * FPS))
    vs = scenery.world("vs")
    images = {o.style["src"]: load_layer(o.style["src"]) for o in vs.objs}
    ground = Ground(scenery.asset("moon"))
    fl = np.asarray(Image.open(scenery.asset("flare")).convert("RGBA"), np.float32)
    fl_rgb = fl[..., :3] * (fl[..., 3:4] / 255.0)                       # additive light
    sky = scenery.world("vs")
    sky.objs = [o for o in sky.objs if o.name != "!!moon"]              # stars + planet, no moon
    planet = next(o for o in vs.objs if o.name == "!!vs_planet")
    rest = compose(vs, scenery.REST, images)
    rest_u8 = np.clip(rest, 0, 255).astype(np.uint8)
    dt = 1.0 / FPS
    ys, xs = np.mgrid[0:H, 0:W].astype(np.float32)
    vign = 1 - 0.35 * np.clip(((xs - W / 2) / (W * 0.62)) ** 2 + ((ys - H / 2) / (H * 0.62)) ** 2, 0, 1)[..., None]
    rng = np.random.default_rng(3)

    def add_flare(img, x, y, amount, size):
        if amount <= 0:
            return img
        f = cv2.resize(fl_rgb, (int(fl.shape[1] * size), int(fl.shape[0] * size)), interpolation=cv2.INTER_LINEAR)
        fh, fw = f.shape[:2]
        x0, y0 = int(x - fw / 2), int(y - fh / 2)
        ax0, ay0, ax1, ay1 = max(0, x0), max(0, y0), min(W, x0 + fw), min(H, y0 + fh)
        if ax1 > ax0 and ay1 > ay0:
            img[ay0:ay1, ax0:ax1] += f[ay0 - y0:ay1 - y0, ax0 - x0:ax1 - x0] * amount * 1.6
        return img

    def frame(f):
        t = f * dt
        if t < T_BLACK:
            return np.zeros((H, W, 3), np.uint8)
        if t >= T_SETTLE:
            return rest_u8
        e = exposure(t)
        fa = flare_amount(t)
        if t < T_FLASH:
            # sky (stars; the planet still hidden below the horizon) + the remapped moon on top
            back = compose(sky, C0, images, overrides={"!!vs_planet": {"y": planet.y + 30}})
            a1 = travel(t)
            a0 = travel(max(T_BLACK, t - dt * SHUTTER))
            k = int(min(10, 2 + abs(a1 - a0) * 70))
            acc = np.zeros((H, W, 4), np.float32)
            for i in range(k):
                acc += ground.sample(a0 + (a1 - a0) * (i + 0.5) / k)
            g = acc / k
            img = back * (1 - g[..., 3:4] / 255.0) + g[..., :3]
            # the sun comes up over the horizon at the right
            sun_y = ground.yh - 30 * smooth((t - 4.0) / 1.0)
            img = add_flare(img, W * 0.78, sun_y, fa, 1.0 + 1.6 * fa)
            img = roll_frame(img, sway(t) * (1 - smooth((t - 4.2) / 0.8)))
            img *= smooth((t - T_BLACK) / 0.5)
        else:
            cam, s = crane(t)
            cam0, _ = crane(t - dt * SHUTTER)
            ov = {"!!vs_planet": {"y": planet.y + rise(s)}}
            moved = abs(cam.y - cam0.y) * 140 + abs(cam.z - cam0.z) * 60
            k = int(min(8, 1 + moved / 3.0))
            if k <= 1:
                img = compose(vs, cam, images, overrides=ov)
            else:
                acc = np.zeros((H, W, 3), np.float32)
                for i in range(k):
                    q = (i + 0.5) / k
                    acc += compose(vs, cam0.lerp(cam, q), images,
                                   overrides={"!!vs_planet": {"y": planet.y + rise(s - (1 - q) * dt * SHUTTER / (T_SETTLE - T_FLASH))}})
                img = acc / k
            # the sun stays at the upper right while the camera tilts down to the planet
            img = add_flare(img, W * 0.78, ground.yh - 30 - 520 * (1 - (1 - s) ** 3), fa, 2.6)
        img = bloom(img, 0.6 * max(e, fa * 0.5))
        if e > 0:
            img = img + (255.0 - img) * e * 0.95
        # film look while moving; gone by the time the frame has to match the slide
        live = 1 - smooth((t - (T_SETTLE - 1.6)) / 1.5)
        if live > 0:
            img = img * (1 - live + live * vign)
            img = img + rng.normal(0, 1.6 * live, (H, W, 1)).astype(np.float32)
        return np.clip(img, 0, 255).astype(np.uint8)

    def frames():
        for f in range(n):
            if f % 30 == 0:
                print(f"  frame {f}/{n}", flush=True)
            yield frame(f)

    encode(frames(), out_mp4, W, H, FPS, crf=21)
    Image.fromarray(np.zeros((H, W, 3), np.uint8)).save(out_first)
    Image.fromarray(rest_u8).save(out_last)
    return DUR


def preview(out_dir, times):
    """a few single frames for checking: python demo/flyby_video.py build --at 1,3,4.8,6,8"""
    os.makedirs(out_dir, exist_ok=True)
    saved = []

    def fake_encode(frames, path, *a, **k):
        want = {int(round(t * FPS)) for t in times}
        for i, fr in enumerate(frames):
            if i in want:
                p = os.path.join(out_dir, f"fly_{i:03d}.jpg")
                Image.fromarray(fr).save(p, quality=88)
                saved.append(p)
            if i >= max(want):
                break
    g = globals()
    real = g["encode"]
    g["encode"] = fake_encode
    try:
        render(os.path.join(out_dir, "_unused.mp4"), os.path.join(out_dir, "_f.png"), os.path.join(out_dir, "_l.png"))
    finally:
        g["encode"] = real
    print("\n".join(saved))


if __name__ == "__main__":
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    out = args[0] if args else os.path.join(HERE, "..", "build")
    os.makedirs(out, exist_ok=True)
    if "--at" in sys.argv:
        ts = [float(x) for x in sys.argv[sys.argv.index("--at") + 1].split(",")]
        preview(os.path.join(out, "check", "fly"), ts)
    else:
        render(os.path.join(out, "flyby.mp4"), os.path.join(out, "flyby_first.png"), os.path.join(out, "arrival.png"))
        print("ok")
