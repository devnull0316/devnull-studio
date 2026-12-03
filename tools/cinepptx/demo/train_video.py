"""シーン4の動画: トンネルを抜けて、朝の大渓谷へ（生成画像の 2.5D パララックス）。

オフラインで描くので、.pptx には MP4 が 1 本入るだけ。
  0.0-0.3 s  黒            直前のスライド（トンネルの口へ飛び込んで黒になる）と同じ
  0.3-3.3 s  トンネル       1 枚のトンネル画像を遠近の式でゆがめて奥へ進む。
                            一点透視の画像では、消失点から最寄りの面（壁・床・天井）までの
                            距離 r が奥行きに反比例するので、カメラが Δ 進むと
                            r_out = r_src / (1 - a r_src)（a は Δ に比例）。
                            外側の壁ほど速く流れ、出口はなかなか近づかない＝本物の前進
  3.3-4.1 s  出口           出口の光に寄りながら露出が上がって白く飛ぶ
  4.1-8.9 s  渓谷           scenery の vs（遠景・中景・近景）を、Morph と同じ World / Cam で合成。
                            近くから引きながら上がるクレーンの動き。層ごとに動く量が違う（視差）。
                            速い間はシャッター区間のサンプルを平均したモーションブラー
  8.9-10 s   静止           vs を REST カメラで見た絵＝次のスライド（World.render(REST)）と同じ

Run:  python demo/train_video.py [out_dir]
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
DUR = 10.0
T_BLACK, T_TUNNEL_END, T_EXIT_END, T_SETTLE = 0.30, 3.30, 4.10, 8.90
SHUTTER = 0.5                    # fraction of a frame interval the "shutter" is open


def smooth(x):
    x = min(1.0, max(0.0, x))
    return x * x * (3 - 2 * x)


# ---------------------------------------------------------------- tunnel ----
class Tunnel:
    def __init__(self, path):
        import cv2
        im = np.asarray(Image.open(path).convert("RGB"), np.float32)
        if im.shape[:2] != (H, W):
            im = cv2.resize(im, (W, H), interpolation=cv2.INTER_LANCZOS4)
        self.img = im
        # vanishing point = the brightest blob (the exit), searched near the centre
        lum = cv2.GaussianBlur(im.mean(axis=2), (0, 0), 25)
        y0, y1, x0, x1 = int(H * .3), int(H * .75), int(W * .3), int(W * .7)
        vy, vx = np.unravel_index(np.argmax(lum[y0:y1, x0:x1]), (y1 - y0, x1 - x0))
        self.v = (x0 + vx, y0 + vy)
        ys, xs = np.mgrid[0:H, 0:W].astype(np.float32)
        self.dx, self.dy = xs - self.v[0], ys - self.v[1]
        # box-tunnel model: depth is inversely proportional to the distance from the vanishing
        # point measured against the nearest surface (walls |dx|/WALL, floor dy, ceiling -dy/CEIL).
        # Lines through V stay straight (rails) and so do lines at one depth (sleepers).
        WALL, CEIL = 1.6, 1.0
        self.r = np.maximum(np.maximum(np.abs(self.dx) / WALL, self.dy), -self.dy / CEIL)
        self.rmax = float(self.r.max())

    def sample(self, a, zoom):
        """a: forward travel (0 = the photo as is); zoom: extra magnification about the exit."""
        import cv2
        k = 1.0 / ((1.0 + a * self.r / self.rmax) * zoom)
        mx = (self.v[0] + self.dx * k).astype(np.float32)
        my = (self.v[1] + self.dy * k).astype(np.float32)
        return cv2.remap(self.img, mx, my, cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT_101)


def tunnel_state(t):
    """forward travel a(t) and zoom(t) for t in [T_BLACK, T_EXIT_END]"""
    u = (t - T_BLACK) / (T_TUNNEL_END - T_BLACK)
    a = 3.4 * (0.35 * u + 0.65 * u * u)                   # accelerating
    e = max(0.0, (t - (T_TUNNEL_END - 0.6)) / (T_EXIT_END - T_TUNNEL_END + 0.6))
    zoom = 1.0 + 7.0 * e ** 2.2                            # rush into the exit
    return a, zoom


# ---------------------------------------------------------------- valley ----
C0 = Cam(1.15, -0.55, 6.2, roll=-2.4)        # close over the viaduct, just after the exit


def valley_cam(t):
    s = (t - T_EXIT_END) / (T_SETTLE - T_EXIT_END)
    s = min(1.0, max(0.0, s))
    u = 1 - (1 - s) ** 3                       # fast, then settle (ease-out cubic)
    return C0.lerp(scenery.REST, u), s


def exposure(t):
    """0..1 white-out around the tunnel exit"""
    if t < T_TUNNEL_END - 0.5:
        return 0.0
    if t < 3.95:
        return smooth((t - (T_TUNNEL_END - 0.5)) / (3.95 - (T_TUNNEL_END - 0.5))) ** 1.6
    e = 1 - smooth((t - 3.95) / 0.95)
    return e if e > 1e-3 else 0.0


def bloom(img, strength):
    import cv2
    if strength <= 0:
        return img
    hi = np.maximum(img - 170.0, 0)
    b = cv2.GaussianBlur(hi, (0, 0), 22) + 0.5 * cv2.GaussianBlur(hi, (0, 0), 60)
    return img + b * strength


def render(out_mp4, out_first, out_last):
    n = int(round(DUR * FPS))
    tun = Tunnel(scenery.asset("tunnel_in"))
    vs = scenery.world("vs")
    images = {o.style["src"]: load_layer(o.style["src"]) for o in vs.objs}
    rest = compose(vs, scenery.REST, images)
    rest_u8 = np.clip(rest, 0, 255).astype(np.uint8)
    dt = 1.0 / FPS

    def frame(f):
        t = f * dt
        if t < T_BLACK:
            return np.zeros((H, W, 3), np.uint8)
        if t >= T_SETTLE:
            return rest_u8
        e = exposure(t)
        if t < T_EXIT_END:
            # tunnel: average samples over the shutter interval -> streaks on the walls/lamps
            a1, z1 = tunnel_state(t)
            a0, z0 = tunnel_state(max(T_BLACK, t - dt * SHUTTER))
            k = int(min(10, 2 + abs(a1 - a0) * 60 + abs(z1 - z0) * 6))
            acc = np.zeros((H, W, 3), np.float32)
            for i in range(k):
                q = (i + 0.5) / k
                acc += tun.sample(a0 + (a1 - a0) * q, z0 + (z1 - z0) * q)
            img = acc / k
            img = bloom(img, 0.6)
            img *= smooth((t - T_BLACK) / 0.6)              # fade up from black
        else:
            cam, s = valley_cam(t)
            cam0, _ = valley_cam(t - dt * SHUTTER)
            moved = abs(cam.z - cam0.z) * 40 + abs(cam.x - cam0.x) * 120 + abs(cam.y - cam0.y) * 120
            k = int(min(8, 1 + moved / 3.0))
            if k <= 1:
                img = compose(vs, cam, images)
            else:
                acc = np.zeros((H, W, 3), np.float32)
                for i in range(k):
                    acc += compose(vs, cam0.lerp(cam, (i + 0.5) / k), images)
                img = acc / k
            img = bloom(img, 0.5 * e)
        if e > 0:
            img = img + (255.0 - img) * e * 0.92
        return np.clip(img, 0, 255).astype(np.uint8)

    def frames():
        for f in range(n):
            if f % 30 == 0:
                print(f"  frame {f}/{n}", flush=True)
            yield frame(f)

    encode(frames(), out_mp4, W, H, FPS, crf=18)
    Image.fromarray(np.zeros((H, W, 3), np.uint8)).save(out_first)
    Image.fromarray(rest_u8).save(out_last)
    return DUR


if __name__ == "__main__":
    out = sys.argv[1] if len(sys.argv) > 1 else os.path.join(HERE, "..", "build")
    os.makedirs(out, exist_ok=True)
    render(os.path.join(out, "train.mp4"), os.path.join(out, "train_first.png"), os.path.join(out, "arrival.png"))
    print("ok")
