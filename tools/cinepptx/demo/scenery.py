"""世界の定義: 生成画像のレイヤーを、奥行きの違う picture オブジェクトとして World に置く。

build_demo.py（Morph のキーフレーム）と train_video.py（動画のフレーム）の両方がここを読む。
同じ World・同じ Cam から作るので、動画の最後のフレームと次のスライドが同じ絵になる。

奥行き（カメラが Cam() のときの距離）:
  far  40   空と山。カメラが動いてもほとんど動かない
  mid  16   地面（主画像から切り出した層）
  near  5   手前の雲・霧・木。カメラが前に出ると最初に通り過ぎて消える
"""
from __future__ import annotations

import os
import sys

from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, ".."))

from cinepptx import Cam, World  # noqa: E402

ASSETS = os.path.join(HERE, "assets")
DEPTH = {"far": 40.0, "mid": 16.0, "near": 5.0}

SETS = {
    "op": ["op_far", "op_mid", "op_near"],      # 雲海の上（オープニング）
    "ima": ["ima_far", "ima_mid", "ima_near"],  # 現在の自分（夜明け前の平原）
    "hj": ["hj_far", "hj_near"],                # 今、始めること（最初の光とトンネル）
    "vs": ["vs_far", "vs_mid", "vs_near"],      # 30歳の私（朝の大渓谷）
    "mt": ["mt_far", "mt_near"],                # まとめ（引きの空撮）
}
# per-layer tweaks: depth override, centre offset (canvas px at rest)
TWEAK = {
    "op_mid": dict(depth=14.0),
    "op_near": dict(depth=5.5),
    "mt_near": dict(depth=6.0),
}


def asset(name: str) -> str:
    for ext in (".jpg", ".png"):
        p = os.path.join(ASSETS, name + ext)
        if os.path.exists(p):
            return p
    raise FileNotFoundError(f"{name}: run demo/prep_assets.py first")


def world(set_name: str) -> World:
    w = World()
    for n in SETS[set_name]:
        path = asset(n)
        iw, ih = Image.open(path).size
        t = TWEAK.get(n, {})
        depth = t.get("depth", DEPTH[n.split("_")[1]])
        w.add_layer("!!" + n, path, depth, iw, ih, cx=t.get("cx", 0.0), cy=t.get("cy", 0.0))
    return w


REST = Cam()   # every set is composed for this camera (1 image px = 1 canvas px)
