"""世界の定義: 生成画像のレイヤーを、奥行きの違う picture オブジェクトとして World に置く。

build_demo.py（Morph のキーフレーム）と flyby_video.py（動画のフレーム）の両方がここを読む。
同じ World・同じ Cam から作るので、動画の最後のフレームと次のスライドが同じ絵になる。

奥行き（カメラが Cam() のときの距離）:
  星空    400   ほぼ無限遠。カメラが動いても動かず、ロールと画角だけで回る・寄る
  惑星     30   ゆっくり動く
  月       7〜9 手前。カメラが動くと大きく流れる（視差がいちばん見える）
星空はどの場面にも同じ名前（!!stars_far）で 1 枚だけ置くので、Morph の間ずっとつながる。
"""
from __future__ import annotations

import os
import sys

from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, ".."))

from cinepptx import Cam, World  # noqa: E402

ASSETS = os.path.join(HERE, "assets")

SETS = {
    "op": ["op_planet"],                 # 開幕: 夜の側の縁、日の出の直前
    "ima": ["ima_planet"],               # 現在の自分: 夜の側を見下ろす
    "hj": ["hj_planet", "hj_moon"],      # 今、始めること: 昼と夜の境目と、手前の月
    "vs": ["vs_planet", "moon"],         # 30歳の私: 月の地平線から昇る昼の惑星
    "mt": ["mt_planet"],                 # まとめ: 引いて全体
}
# per-layer placement: depth, centre offset (canvas px at rest), scale (image px -> canvas px)
LAYER = {
    "stars_far": dict(depth=400.0, scale=1.3),       # bigger than the frame: room for roll
    "op_planet": dict(depth=30.0),
    "ima_planet": dict(depth=30.0),
    "hj_planet": dict(depth=30.0),
    "hj_moon": dict(depth=9.0),
    "vs_planet": dict(depth=30.0, cx=330.0),           # rising at the right; the words go left
    "moon": dict(depth=7.0, cy=400.0),                 # only the near edge of the moon shows at rest
    "mt_planet": dict(depth=30.0),
    "flare": dict(depth=29.0),
}


def asset(name: str) -> str:
    for ext in (".jpg", ".png"):
        p = os.path.join(ASSETS, name + ext)
        if os.path.exists(p):
            return p
    if name == "flare":
        return os.path.join(ASSETS, "vfx_flare.png")
    raise FileNotFoundError(f"{name}: run demo/prep_assets.py first")


def add(w: World, n: str, ox=0.0, oy=0.0, **kw):
    path = asset(n)
    iw, ih = Image.open(path).size
    t = {**LAYER.get(n, {}), **kw}
    sc = t.get("scale", 1.0)
    return w.add_layer("!!" + n, path, t["depth"], iw * sc, ih * sc,
                       cx=t.get("cx", 0.0) + ox, cy=t.get("cy", 0.0) + oy, alpha=t.get("alpha", 1.0))


def world(set_name: str, sky: bool = True, ox: float = 0.0, oy: float = 0.0) -> World:
    """sky=True puts the shared star field first. ox/oy shift the whole set (canvas px at rest),
    e.g. to put the next place beside this one so the camera can pan across."""
    w = World()
    if sky:
        add(w, "stars_far")
    for n in SETS[set_name]:
        add(w, n, ox, oy)
    return w


REST = Cam()   # every set is composed for this camera (1 image px = 1 canvas px)
