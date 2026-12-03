"""生成画像（demo/assets/raw/）を、ビルドで使うレイヤー画像（demo/assets/）に下ごしらえする。

  * 16:9 に切りそろえて 1920x1080 にし、軽くシャープをかける
  * 上下左右に PAD px の余白を足す（不透明な層は鏡像で延長してぼかす、透過の層は透明）。
    カメラが少し引いたり横に動いたりしても、層の端が画面に出ない
  * 中景（*_mid）は主画像から地面だけを切り出す: 境界線より上を透明にしてぼかす。
    遠景（*_far）は主画像そのもの。静止時の合成は主画像と同じになり、
    カメラが動くと地面と山が別々に動く（視差）
  * 不透明な層は JPEG、透過の層は PNG

Run:  python demo/prep_assets.py [--sheet]
"""
from __future__ import annotations

import os
import sys

import numpy as np
from PIL import Image, ImageFilter

HERE = os.path.dirname(os.path.abspath(__file__))
RAW = os.path.join(HERE, "assets", "raw")
OUT = os.path.join(HERE, "assets")
W, H = 1920, 1080
PAD_X, PAD_Y = 160, 90

# daylight sets come out saturated like stock photos: pull them towards the film look of the
# dawn sets (less saturation, softer contrast, slightly cool shadows)
DAY = dict(sat=0.74, contrast=0.9, lift=6, cool=(0.985, 1.0, 1.03))

# name -> how to make it
#   opaque: whole image          alpha: transparent PNG as generated
#   mask:   master with everything above `edge` (list of (x, y) in 0..1) made transparent
LAYERS = {
    "op_far": dict(src="op_far.png", kind="opaque"),
    "op_mid": dict(src="op_mid.png", kind="alpha"),
    "op_near": dict(src="op_near.png", kind="alpha", gain=0.78),
    "ima_far": dict(src="ima_master.png", kind="opaque"),
    "ima_mid": dict(src="ima_master.png", kind="mask", edge=[(0, 0.318), (0.5, 0.312), (1, 0.318)], feather=0.035),
    "ima_near": dict(src="ima_near.png", kind="alpha", gain=0.9),
    "hj_far": dict(src="hj_master.png", kind="opaque"),
    "hj_near": dict(src="hj_near.png", kind="alpha"),
    "tunnel_in": dict(src="tunnel_in.png", kind="opaque", pad=False),
    "vs_far": dict(src="vs_master.png", kind="opaque", grade=DAY),
    "vs_mid": dict(src="vs_master.png", kind="mask", grade=DAY,
                   edge=[(0, 0.405), (0.42, 0.44), (0.62, 0.38), (0.82, 0.30), (1, 0.27)], feather=0.05),
    "vs_near": dict(src="vs_near.png", kind="alpha", grade=DAY),
    "mt_far": dict(src="mt_master.png", kind="opaque", grade=DAY),
    "mt_near": dict(src="mt_near.png", kind="alpha", grade=DAY),
}


def fit169(im: Image.Image) -> Image.Image:
    """Centre-crop to 16:9 and resize to W x H (premultiplied for RGBA, so edges don't darken)."""
    w, h = im.size
    if w / h > 16 / 9:
        nw = round(h * 16 / 9)
        im = im.crop(((w - nw) // 2, 0, (w - nw) // 2 + nw, h))
    else:
        nh = round(w * 9 / 16)
        im = im.crop((0, (h - nh) // 2, w, (h - nh) // 2 + nh))
    if im.mode == "RGBA":
        a = np.asarray(im, np.float32) / 255
        a[..., :3] *= a[..., 3:4]
        pm = Image.merge("RGBA", [Image.fromarray((a[..., i] * 255).astype(np.uint8)) for i in range(4)])
        pm = pm.resize((W, H), Image.LANCZOS)
        b = np.asarray(pm, np.float32) / 255
        b[..., :3] /= np.maximum(b[..., 3:4], 1e-4)
        return Image.fromarray((np.clip(b, 0, 1) * 255).astype(np.uint8), "RGBA")
    return im.resize((W, H), Image.LANCZOS)


def sharpen(im: Image.Image) -> Image.Image:
    return im.filter(ImageFilter.UnsharpMask(radius=1.4, percent=45, threshold=2))


def reflect_pad(rgb: np.ndarray) -> np.ndarray:
    """Mirror-extend by PAD and blur the extension a little (hides the mirror seam)."""
    import cv2
    big = cv2.copyMakeBorder(rgb, PAD_Y, PAD_Y, PAD_X, PAD_X, cv2.BORDER_REFLECT_101)
    blur = cv2.GaussianBlur(big, (0, 0), 6)
    m = np.zeros(big.shape[:2], np.float32)
    m[PAD_Y:-PAD_Y, PAD_X:-PAD_X] = 1
    m = cv2.GaussianBlur(m, (0, 0), 12)[..., None]
    m = np.maximum(m, np.pad(np.ones((H, W, 1), np.float32), ((PAD_Y, PAD_Y), (PAD_X, PAD_X), (0, 0))))
    return big * m + blur * (1 - m)


def grade(rgb, sat=1.0, contrast=1.0, lift=0.0, cool=(1, 1, 1)):
    lum = (rgb * np.array([0.2126, 0.7152, 0.0722], np.float32)).sum(-1, keepdims=True)
    out = lum + (rgb - lum) * sat
    out = 128 + (out - 128) * contrast
    out = lift + out * (1 - lift / 255)
    return np.clip(out * np.array(cool, np.float32), 0, 255)


def edge_mask(edge, feather) -> np.ndarray:
    """1 below the polyline, 0 above, smooth over `feather` (fraction of height)."""
    xs = np.linspace(0, 1, W)
    ey = np.interp(xs, [p[0] for p in edge], [p[1] for p in edge]) * H
    ys = np.arange(H)[:, None]
    f = feather * H
    return np.clip((ys - ey[None, :]) / f + 0.5, 0, 1).astype(np.float32)


def make(name, cfg):
    im = Image.open(os.path.join(RAW, cfg["src"]))
    kind = cfg["kind"]
    if kind == "alpha" and im.mode != "RGBA":
        raise SystemExit(f"{name}: expected a transparent PNG, got {im.mode}")
    im = fit169(im.convert("RGBA") if kind == "alpha" else im.convert("RGB"))
    im = sharpen(im)
    a = np.asarray(im, np.float32)
    if cfg.get("gain"):
        a[..., :3] *= cfg["gain"]
    if cfg.get("grade"):
        a[..., :3] = grade(a[..., :3], **cfg["grade"])
    pad = cfg.get("pad", True)
    if kind == "opaque":
        rgb = reflect_pad(a) if pad else a
        out = Image.fromarray(np.clip(rgb, 0, 255).astype(np.uint8), "RGB")
        path = os.path.join(OUT, name + ".jpg")
        out.save(path, quality=90, optimize=True, progressive=False)
    elif kind == "mask":
        m = edge_mask(cfg["edge"], cfg.get("feather", 0.03))
        rgb = reflect_pad(a)
        import cv2
        mm = cv2.copyMakeBorder(m, PAD_Y, PAD_Y, PAD_X, PAD_X, cv2.BORDER_REPLICATE)
        out = np.dstack([rgb, mm * 255])
        path = os.path.join(OUT, name + ".png")
        Image.fromarray(np.clip(out, 0, 255).astype(np.uint8), "RGBA").save(path, optimize=True)
    else:  # alpha
        # clouds/trees usually touch the frame edge: mirror them outwards too, then fade the
        # alpha to 0 towards the outer border, so a zoomed-out layer never shows a straight cut
        if pad:
            import cv2
            out = cv2.copyMakeBorder(a, PAD_Y, PAD_Y, PAD_X, PAD_X, cv2.BORDER_REFLECT_101)
            hh, ww = out.shape[:2]
            rx = np.clip(np.minimum(np.arange(ww), ww - 1 - np.arange(ww)) / PAD_X, 0, 1)
            ry = np.clip(np.minimum(np.arange(hh), hh - 1 - np.arange(hh)) / PAD_Y, 0, 1)
            ramp = np.minimum(ry[:, None], rx[None, :])
            out[..., 3] *= (ramp * ramp * (3 - 2 * ramp))
        else:
            out = a
        path = os.path.join(OUT, name + ".png")
        Image.fromarray(np.clip(out, 0, 255).astype(np.uint8), "RGBA").save(path, optimize=True)
    print(f"{name:10s} {os.path.getsize(path) / 1e6:5.2f} MB  {path}")


def sheet(path):
    """Contact sheet: each set's layers composited at rest (what the slide shows)."""
    sets = {}
    for n in LAYERS:
        sets.setdefault(n.split("_")[0], []).append(n)
    tiles = []
    for s, names in sets.items():
        canvas = None
        for n in sorted(names, key=lambda n: ["far", "mid", "near", "in"].index(n.split("_")[1])):
            f = os.path.join(OUT, n + (".jpg" if LAYERS[n]["kind"] == "opaque" else ".png"))
            if not os.path.exists(f):
                continue
            im = Image.open(f).convert("RGBA")
            canvas = im if canvas is None else (canvas.alpha_composite(im) or canvas)
        if canvas is not None:
            if canvas.size != (W, H):
                canvas = canvas.crop((PAD_X, PAD_Y, PAD_X + W, PAD_Y + H))
            tiles.append(canvas.convert("RGB").resize((640, 360)))
    out = Image.new("RGB", (1280, 360 * ((len(tiles) + 1) // 2)), (16, 16, 16))
    for i, t in enumerate(tiles):
        out.paste(t, ((i % 2) * 640, (i // 2) * 360))
    os.makedirs(os.path.dirname(path), exist_ok=True)
    out.save(path, quality=85)
    print("sheet", path)


if __name__ == "__main__":
    only = [a for a in sys.argv[1:] if not a.startswith("--")]
    for n, c in LAYERS.items():
        if only and n not in only:
            continue
        if os.path.exists(os.path.join(RAW, c["src"])):
            make(n, c)
        else:
            print(f"{n:10s} (raw/{c['src']} がまだ無い)")
    if "--sheet" in sys.argv:
        sheet(os.path.join(HERE, "..", "build", "assets_sheet.jpg"))
