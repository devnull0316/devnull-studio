"""Technical demo: 「私の未来予想図 〜30歳の笑顔のために〜」

Motif: a fictional railway, みらい線. The future is a route map; the talk is a ride.

  1. 退屈なスライド        plain Office look (the "before")
  2. スライドが自分を直す   auto-playing edit choreography + roulette of built-in transitions
  3. みらい線の路線図       top-down map camera (Morph keyframes): zoom, pan, roll, parallax
                           clouds, a train that follows the line, station-sign overlays
  4. 乗車（動画）           cab-view MP4; starts black (tunnel), ends on a still frame
  5. 30歳駅 / まとめ        vector content on the video's last frame, Morph into a route strip

Run:  python demo/build_demo.py [out_dir]
"""
from __future__ import annotations

import io
import math
import os
import random
import sys

from PIL import Image, ImageDraw

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, ".."))

from cinepptx import Cam, Deck, Obj, Para, Run, World, fx  # noqa: E402
from cinepptx.camera import unproject  # noqa: E402
from cinepptx.video import glow_sprite  # noqa: E402

OUT = sys.argv[1] if len(sys.argv) > 1 else os.path.join(HERE, "..", "build")
os.makedirs(OUT, exist_ok=True)

FONT = "Yu Gothic UI"          # Windows 8.1+
FONT_OFFICE = "Yu Gothic"      # Japanese Office default body font (the "boring" look)
FONT_MINCHO = "Yu Mincho"
FONT_LATIN = "Segoe UI"

INK = "222831"
SUBINK = "5E6672"
LINE = "F39800"                # みらい線のラインカラー
LAND = "EEF0EA"
BLOCK = ("DCE0D6", "E4E1D7", "D6DDD8")
WATER = "BCD6E3"
PARK = "CDE1C1"
WHITE = "FFFFFF"

deck = Deck(font=FONT)
deck.scenes = []


def scene(label):
    deck.scenes.append([len(deck.slides), label])


def png_bytes(img: Image.Image) -> bytes:
    b = io.BytesIO()
    img.save(b, "PNG")
    return b.getvalue()


CLOUD = png_bytes(glow_sprite(160, (255, 255, 255), core=0.0, falloff=1.4))


def selection_png(w: int, h: int, pad=12) -> bytes:
    """Office-style selection frame (thin border + 8 round handles + rotate)."""
    W2, H2 = w + pad * 2, h + pad * 2 + 40
    im = Image.new("RGBA", (W2 * 2, H2 * 2), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    s = 2
    ox, oy = pad * s, (pad + 40) * s
    d.rectangle([ox, oy, ox + w * s, oy + h * s], outline=(120, 120, 120, 255), width=2 * s)
    for px, py in [(0, 0), (.5, 0), (1, 0), (0, .5), (1, .5), (0, 1), (.5, 1), (1, 1)]:
        cx, cy = ox + px * w * s, oy + py * h * s
        r = 7 * s
        d.ellipse([cx - r, cy - r, cx + r, cy + r], fill=(255, 255, 255, 255), outline=(110, 110, 110, 255), width=2 * s)
    cx = ox + w * s / 2
    d.ellipse([cx - 8 * s, oy - 34 * s, cx + 8 * s, oy - 18 * s], outline=(110, 110, 110, 255), width=2 * s)
    return png_bytes(im.resize((W2, H2), Image.LANCZOS))


def add_selection(slide, name, x, y, w, h):
    pad = 12
    return slide.picture(name, selection_png(int(w), int(h), pad), x - pad, y - pad - 40,
                         w + pad * 2, h + pad * 2 + 40)


# ==========================================================================
# Scene 1 — 退屈なスライド
# ==========================================================================
TITLE = "私の未来予想図"
SUB = "〜30歳の笑顔のために〜"
AGENDA = ["現在の自分", "今、始めること", "30歳の私", "まとめ"]
BARS = [180, 240, 210, 300, 330]


def boring_agenda(s):
    s.text("title", 130, 90, 1200, 130, Run("目次", 80, "000000", font=FONT_OFFICE), anchor="ctr")
    for i, item in enumerate(AGENDA):
        s.text(f"b{i}", 150, 300 + i * 110, 820, 90,
               Para([Run(item, 46, "262626", font=FONT_OFFICE)], bullet="•"), anchor="ctr")
    s.rect("axis", 1120, 900, 640, 3, fill="7F7F7F")
    for i, h in enumerate(BARS):
        s.rect(f"bar{i}", 1160 + i * 120, 900 - h, 80, h, fill="A6A6A6")
    s.text("chartcap", 1120, 920, 640, 60,
           Para([Run("やる気の推移（イメージ）", 26, "7F7F7F", font=FONT_OFFICE)], align="ctr"))


scene("1 退屈なスライド")
s1 = deck.slide("FFFFFF")
s1.text("title", 160, 330, 1600, 200, Para([Run(TITLE, 110, "000000", font=FONT_OFFICE)], align="ctr"), anchor="ctr")
s1.text("sub", 160, 560, 1600, 90, Para([Run(SUB, 48, "7F7F7F", font=FONT_OFFICE)], align="ctr"), anchor="ctr")
s1.text("name", 160, 700, 1600, 70, Para([Run("氏名　○○ ○○", 34, "7F7F7F", font=FONT_OFFICE)], align="ctr"), anchor="ctr")
s1.notes("わざと退屈な標準スライドから始める。淡々と読む。")

s2 = deck.slide("FFFFFF")
boring_agenda(s2)
s2.transition("fade", 500)
s2.notes("目次を読み上げる。読み終えたら次へを押して、黙る。（ここから先は自動で進む）")

# ==========================================================================
# Scene 2 — スライドが自分を直す (fully automatic)
# ==========================================================================
scene("2 スライドが自分を直す")
s3 = deck.slide("FFFFFF")
boring_agenda(s3)
tl = s3.timeline
sel_t = add_selection(s3, "sel_title", 120, 95, 300, 120)
sel_b = add_selection(s3, "sel_bullets", 140, 290, 700, 440)
sel_c = add_selection(s3, "sel_chart", 1130, 540, 620, 370)
sel_t2 = add_selection(s3, "sel_title2", 120, 95, 1200, 120)
q1 = "このスライド、退屈じゃない？"
q2 = "直せます。"
t1 = s3.text("title_q1", 130, 90, 1500, 130, Run(q1, 80, "000000", font=FONT_OFFICE), anchor="ctr", wrap=False)
t2 = s3.text("title_q2", 130, 90, 1500, 130, Run(q2, 80, "000000", font=FONT_OFFICE, bold=True), anchor="ctr", wrap=False)

tl.add(fx.appear(), sel_t, "after", delay=700)
tl.add(fx.wipe_out(350, "left"), s3["title"], "after", delay=350)
tl.add(fx.typewriter(len(q1), 75), t1, "after", delay=150)
tl.add(fx.disappear(), sel_t, "after", delay=900)
tl.add(fx.appear(), sel_b, "with")
for i in range(len(AGENDA)):
    tl.add(fx.fly_out(380, "left"), s3[f"b{i}"], "with" if i else "after", delay=500 + i * 140)
tl.add(fx.disappear(), sel_b, "after", delay=300)
tl.add(fx.appear(), sel_c, "with")
for i in range(4):
    tl.add(fx.fade_out(300), s3[f"bar{i}"], "with" if i else "after", delay=400 + i * 90)
tl.add(fx.fade_out(300), s3["chartcap"], "with", delay=400)
grow, hb = 5.2, BARS[-1]
tl.add(fx.fill_color(300, LINE), s3["bar4"], "after", delay=100)
tl.add(fx.scale(1300, 1.0, grow), s3["bar4"], "after")
tl.add(fx.motion(f"M 0 0 L 0 {-(grow-1)*hb/2/1080:.4f} E", 1300), s3["bar4"], "with")
tl.add(fx.fade_out(300), s3["axis"], "with", delay=600)
tl.add(fx.disappear(), sel_c, "with")
tl.add(fx.appear(), sel_t2, "after", delay=200)
tl.add(fx.wipe_out(400, "left"), t1, "after", delay=400)
tl.add(fx.typewriter(len(q2), 110), t2, "after", delay=150)
tl.add(fx.disappear(), sel_t2, "after", delay=600)
s3.transition("none", advance_after=600)
s3.notes("何も触らない。スライドが自分で編集されていく（全自動）。")

ROULETTE = [
    ("1B1B1B", "FFD400", FONT, "l", "checker", 520, "FFFFFF"),
    ("0E3B43", "F4EBDD", FONT_MINCHO, "ctr", "circle", 480, "9FD6D2"),
    ("FFFFFF", "111111", FONT_MINCHO, "ctr", "blinds", 430, "D0402A"),
    ("5B1A8C", "FFFFFF", FONT, "ctr", "ripple", 430, "E4C7FF"),
    ("0D3B2A", "E9C46A", FONT, "r", "honeycomb", 480, "CFE8D8"),
    ("C2185B", "FFFFFF", FONT, "l", "vortex", 560, "FFD1E1"),
    ("FFFFFF", "1B1B1B", FONT_MINCHO, "ctr", "wheel4", 650, "6E6E6E"),
]
for bg, col, font, align, kind, adv, subc in ROULETTE:
    s = deck.slide(bg)
    x = {"l": 140, "ctr": 160, "r": 160}[align]
    s.text("r_title", x, 330, 1640, 230, Para([Run(TITLE, 150, col, font=font, bold=True)], align=align), anchor="b")
    s.text("r_sub", x, 580, 1640, 100, Para([Run(SUB, 52, subc, font=font)], align=align), anchor="t")
    s.transition(kind, dur=600, advance_after=adv)

# ==========================================================================
# Scene 3 — みらい線の路線図 (top-down map camera)
# ==========================================================================
world = World()
rng = random.Random(5)

ROUTE = [(-7, 1.5), (0, 0), (4, 0), (7, -3), (11, -3), (13.6, -3), (16, -0.5), (19, 1), (23, 1),
         (25.5, 3.5), (28.5, 3.5), (31, 1), (36, 1)]
TUNNEL = ((13.6, -3), (16, -0.5))  # underground stretch
STATIONS = [  # key, label, romaji, pos, major
    ("ima", "いま", "IMA", (0, 0), True),
    ("hajime", "はじめ", "HAJIME", (11, -3), True),
    ("mayoi", "まよい", "MAYOI", (17.5, 0.25), False),
    ("tsuzuke", "つづけ", "TSUZUKE", (21.5, 1), False),
    ("yorimichi", "よりみち", "YORIMICHI", (27, 3.5), False),
    ("san", "30歳", "SANJUSSAI", (31, 1), True),
]
ST = {k: (lab, ro, pos, major) for k, lab, ro, pos, major in STATIONS}
LW = 0.42  # line width (world units)

# --- ground: blocks, river, parks, area names ---
world.add(Obj("!!land", 14, 0, 0, 70, 44, style={"fill": LAND}))
for i in range(150):
    cx, cy = rng.uniform(-10, 38), rng.uniform(-12, 12)
    w, h = rng.uniform(0.8, 2.6), rng.uniform(0.6, 2.0)
    world.add(Obj(f"!!blk{i}", cx, cy, 0, w, h, style={"fill": rng.choice(BLOCK)}, rot=rng.choice([0, 0, 8, -6])))


def segment(name, a, b, width, fill, alpha=1.0):
    (x0, y0), (x1, y1) = a, b
    L = math.hypot(x1 - x0, y1 - y0)
    ang = math.degrees(math.atan2(y1 - y0, x1 - x0))
    return world.add(Obj(name, (x0 + x1) / 2, (y0 + y1) / 2, 0, L + 0.0001, width,
                         style={"fill": (fill, alpha)}, rot=ang))


RIVER = [(2.5, -13), (3.5, -5), (5.6, 0.5), (5.2, 6), (6.5, 13)]
for i in range(len(RIVER) - 1):
    segment(f"!!riv{i}", RIVER[i], RIVER[i + 1], 1.3, WATER)
    world.add(Obj(f"!!rivj{i}", *RIVER[i + 1], 0, 1.3, 1.3, style={"geom": "ellipse", "fill": WATER}))
world.add(Obj("!!lake", 22, -6, 0, 6, 3.4, style={"geom": "ellipse", "fill": WATER}))
for i, (x, y, w, h) in enumerate([(-3, -5, 4, 3), (9, 4, 4.5, 2.6), (29, -4, 5, 3), (17, 6, 3, 2.2)]):
    world.add(Obj(f"!!park{i}", x, y, 0, w, h, style={"geom": "roundRect", "adj": {"adj": 30000}, "fill": PARK}))
AREAS = [("ひかり町", -4, -8), ("みなと台", 8, 7.5), ("かぜの森", 29, -7), ("あおば", 20, 8.5), ("みずべ", 2, -10)]
for i, (nm, x, y) in enumerate(AREAS):
    world.add(Obj(f"!!area{i}", x, y, 0, 6, 1.0,
                  text=lambda k, a, nm=nm: Para([Run(nm, 0.62 * k, "9AA197", alpha=a, spacing=0.12 * k)], align="ctr"),
                  style={"anchor": "ctr"}))

# --- the line ---
for i in range(len(ROUTE) - 1):
    a, b = ROUTE[i], ROUTE[i + 1]
    under = a == TUNNEL[0]
    segment(f"!!ln{i}", a, b, LW, LINE, alpha=0.35 if under else 1.0)
    world.add(Obj(f"!!lnj{i}", *b, 0, LW, LW, style={"geom": "ellipse", "fill": LINE}))
world.add(Obj("!!tunnel", 13.6, -3, 0, 0.9, 1.1,
              style={"geom": "roundRect", "adj": {"adj": 50000}, "fill": "3A3F47"}))
world.add(Obj("!!tunnel2", 16, -0.5, 0, 0.9, 1.1, rot=45,
              style={"geom": "roundRect", "adj": {"adj": 50000}, "fill": "3A3F47"}))

for key, lab, ro, (x, y), major in STATIONS:
    r = 0.62 if major else 0.42
    world.add(Obj(f"!!st_{key}", x, y, 0, r, r,
                  style={"geom": "ellipse", "fill": WHITE, "line": (INK if major else LINE, 5 if major else 4),
                         "line_ref_k": 60}))
    world.add(Obj(f"!!stl_{key}", x, y + (1.15 if major else 0.85), 0, 4, 0.9,
                  text=lambda k, a, lab=lab, major=major: Para(
                      [Run(lab, (0.62 if major else 0.44) * k, INK, bold=major, alpha=a)], align="ctr"),
                  style={"anchor": "ctr"}))

world.add(Obj("!!train", 0, 0, 0, 1.25, 0.5, style={"geom": "roundRect", "adj": {"adj": 40000},
                                                    "fill": INK, "line": (WHITE, 3), "line_ref_k": 60}))

# clouds float between the camera and the map -> real parallax
for i, (x, y, z, s) in enumerate([(3, -6, -9, 6), (-4, 6, -12, 8), (14, 5, -10, 7), (8, -9, -14, 9),
                                  (24, -3, -11, 7), (33, 6, -9, 6), (19, -10, -13, 8)]):
    world.add(Obj(f"!!cloud{i}", x, y, z, s, s * 0.6, kind="picture", style={"src": CLOUD}, alpha=0.9))

# title plate, placed so it sits top-left in the overview shot
CAM0 = Cam(14.5, 0.6, -36)
k0 = CAM0.focal / 36
tx, ty = unproject(CAM0, 700, 195)
world.add(Obj("!!plate", tx, ty, 0, 1100 / k0, 270 / k0,
              text=lambda k, a: [Para([Run("■ ", 0.56 * k, LINE, alpha=a), Run("みらい線　路線図", 0.56 * k, SUBINK, alpha=a)]),
                                 Para([Run(TITLE, 1.9 * k, INK, bold=True, alpha=a)], space_before=0.12 * k),
                                 Para([Run(SUB, 0.72 * k, SUBINK, alpha=a)], space_before=0.06 * k)],
              style={"fill": WHITE, "line": ("C9CDC4", 2), "line_ref_k": k0, "anchor": "ctr",
                     "inset": (0.9, 0.4, 0.9, 0.4)}))


def train_at(pos, ang):
    return {"!!train": {"x": pos[0], "y": pos[1], "rot": ang}}


# ---- screen-space overlays ------------------------------------------------
def route_indicator(s, cur):
    s.text("!!ri_name", 90, 985, 240, 50, Para([Run("みらい線", 24, SUBINK, bold=True)]), anchor="ctr")
    s.rect("!!ri_line", 340, 1007, 540, 6, fill=INK)
    for i, (k, x) in enumerate([("ima", 340), ("hajime", 610), ("san", 880)]):
        on = k == cur
        s.ellipse(f"!!ri_dot{i}", x, 1010, 15, fill=LINE if on else WHITE, line=(INK, 4))
        s.text(f"!!ri_lab{i}", x - 120, 1030, 240, 40,
               Para([Run(ST[k][0], 22, INK if on else SUBINK, bold=on)], align="ctr"), anchor="t")


def station_sign(s, key, x, y, w=720, prev="", nxt="", anim=True):
    lab, ro = ST[key][0], ST[key][1]
    panel = s.rect(f"!!sign_{key}", x, y, w, 290, fill=WHITE, line=("B9BEC6", 2),
                   text=[Para([Run(lab, 104, INK, bold=True)], align="ctr"),
                         Para([Run(ro, 30, "6E7580", font=FONT_LATIN, spacing=6)], align="ctr")],
                   anchor="t", inset=(20, 18, 20, 0))
    band = s.rect(f"!!band_{key}", x, y + 196, w, 26, fill=LINE)
    pn = s.text(f"!!pn_{key}", x + 24, y + 226, w - 48, 56,
                Para([Run(("← " + prev) if prev else " ", 26, INK)]), anchor="ctr")
    nn = s.text(f"!!nn_{key}", x + 24, y + 226, w - 48, 56,
                Para([Run((nxt + " →") if nxt else " ", 26, INK)], align="r"), anchor="ctr")
    if anim:
        s.timeline.add(fx.rise_in(600, 0.03), panel, "after", delay=150)
        s.timeline.add(fx.wipe_in(500, "left"), band, "after")
        s.timeline.add(fx.fade_in(400), pn, "with")
        s.timeline.add(fx.fade_in(400), nn, "with")
    return panel


def info_board(s, key, title, lines, x, y, w=720, anim=True):
    paras = [Para([Run(title, 54, INK, bold=True)])]
    paras += [Para([Run(ln, 36, "333A45")], space_before=22 if j == 0 else 12) for j, ln in enumerate(lines)]
    b = s.rect(f"!!board_{key}", x, y, w, 130 + 62 * len(lines), fill=(WHITE, 0.94), line=("D3D7DD", 2),
               text=paras, anchor="t", inset=(44, 34, 44, 30))
    if anim:
        s.timeline.add(fx.fade_in(400), b, "after", delay=100)
        for j in range(len(lines)):
            s.timeline.add(fx.rise_in(500, 0.015), b, "after", delay=60, para=(1 + j, 1 + j))
    return b


def map_slide(cam, *, trans="morph", dur=1800, advance=None, train=None, cur="ima", hide=None, notes=None,
              bg=LAND, extra=None, plate=False):
    s = deck.slide(bg)
    world.render(s, cam, overrides=train or {}, hide=(hide or set()) | (set() if plate else {"!!plate"}))
    route_indicator(s, cur)
    if extra:
        extra(s)
    s.transition(trans, dur=dur, advance_after=advance)
    if notes:
        s.notes(notes)
    return s


def at_station(key, sx=1380, sy=520, h=13.0, roll=0.0):
    x, y = ST[key][2]
    c = Cam(0, 0, -h, roll=roll)
    k = c.focal / h
    c.x, c.y = x - (sx - 960) / k, y - (sy - 540) / k
    return c


scene("3 みらい線の路線図")
# plate alone on white == the overview's plate, so the roulette lands on the map
s_r = deck.slide(WHITE)
only = World()
only.objs = [world.get("!!plate")]
only.render(s_r, CAM0)
s_r.transition("fracture", dur=900, advance_after=700)
s_r.notes("テンプレートを試すように、標準の画面切り替えが次々と自動で流れる。")

map_slide(CAM0, dur=2000, train=train_at((0, 0), -12), plate=True, notes="路線図。ここから先はクリックで進む。")
map_slide(at_station("ima"), dur=2000, train=train_at((0, 0), 0), cur="ima",
          extra=lambda s: (station_sign(s, "ima", 120, 110, prev="ふりだし", nxt="はじめ"),
                           info_board(s, "ima", "現在の自分",
                                      ["毎日、それなりに忙しい", "好きなことは、ちゃんとある", "でも、まだ形になっていない"],
                                      120, 470)),
          notes="今の自分。")
map_slide(Cam(5.4, -1.7, -8.5, roll=-30), dur=1300, advance=0, train=train_at((5.5, -1.5), -45), cur="hajime")
map_slide(at_station("hajime"), dur=1300, train=train_at((11, -3), 0), cur="hajime",
          extra=lambda s: (station_sign(s, "hajime", 120, 110, prev="いま", nxt="まよい"),
                           info_board(s, "hajime", "今、始めること",
                                      ["小さな習慣を、ひとつ続ける", "気になったら、まず行ってみる", "会いたい人に、会いに行く"],
                                      120, 470)),
          notes="今から始めること。")
map_slide(Cam(23.5, 0.5, -24), dur=2200, train=train_at((12.6, -3), 0), cur="hajime",
          extra=lambda s: s.rect("!!ahead", 120, 110, 980, 190, fill=(WHITE, 0.94), line=("D3D7DD", 2),
                                 text=[Para([Run("この先は、トンネルの向こう", 54, INK, bold=True)]),
                                       Para([Run("まよい・つづけ・よりみち を通って、30歳へ", 32, SUBINK)], space_before=12)],
                                 anchor="ctr", inset=(44, 20, 44, 20)),
          notes="先の駅を見せる。クリックでトンネルに入る。")
clouds = {o.name for o in world.objs if o.name.startswith("!!cloud")}


def blackout(s):
    s.rect("!!black", 0, 0, 1920, 1080, fill="000000")


map_slide(Cam(13.6, -3, -0.9, roll=-25), dur=1500, advance=0, train=train_at((13.4, -3), 0), cur="hajime",
          hide=clouds, extra=blackout)

# ==========================================================================
# Scene 4 — 乗車（動画）
# ==========================================================================
scene("4 乗車（動画）")
sys.path.insert(0, HERE)
mp4, first, last = (os.path.join(OUT, n) for n in ("train.mp4", "train_first.png", "arrival.png"))
if not os.path.exists(mp4):
    from train_video import render
    render(mp4, first, last)
VIDEO_MS = 9000
sv = deck.slide("000000")
vid = sv.video("ride", mp4, first)
sv.timeline.add(fx.media_play(VIDEO_MS), vid, "with")
sv.transition("none", advance_after=0)
sv.notes("動画。トンネルを抜けて、途中の駅を通過し、30歳駅に止まる。触らずに待つ。")

# ==========================================================================
# Scene 5 — 30歳駅 → まとめ
# ==========================================================================
scene("5 30歳駅 → まとめ")
CLOUDS2 = [(260, 150, 300, 14000), (980, 90, 380, 18000), (1560, 190, 280, 16000)]


def arrival_base(s):
    s.picture("bg", last, 0, 0, 1920, 1080)
    for i, (x, y, w, dur) in enumerate(CLOUDS2):
        c = s.picture(f"!!sky{i}", CLOUD, x - w / 2, y - w * 0.3, w, w * 0.6, alpha=0.55)
        s.timeline.add(fx.motion("M 0 0 L 0.035 0 E", dur, accel=0.5, decel=0.5, repeat="indefinite",
                                 auto_reverse=True), c, "with")


e1 = deck.slide("000000")
arrival_base(e1)
station_sign(e1, "san", 600, 110, prev="よりみち", nxt="その先へ")
info_board(e1, "san", "30歳の私",
           ["自分で選んだ場所で働いている", "大切な人たちと、よく笑っている", "休みの日は、少し遠くまで出かける"],
           600, 470)
e1.transition("none")
e1.notes("動画の最終フレームと同じ画像が背景なので、切れ目なく文字に戻る。")

e2 = deck.slide("000000")
arrival_base(e2)
e2.rect("!!sign_san", 1500, 110, 300, 121, fill=WHITE, line=("B9BEC6", 2),
        text=[Para([Run("30歳", 43, INK, bold=True)], align="ctr"),
              Para([Run("SANJUSSAI", 12.5, "6E7580", font=FONT_LATIN, spacing=2.5)], align="ctr")],
        anchor="t", inset=(8, 7, 8, 0))
e2.rect("!!band_san", 1500, 192, 300, 11, fill=LINE)
e2.rect("!!board_san", 120, 300, 1680, 580, fill=(WHITE, 0.95), line=("D3D7DD", 2))
e2.text("sum_title", 140, 110, 1300, 170,
        [Para([Run("まとめ", 30, INK, bold=True, spacing=4)]),
         Para([Run("30歳の笑顔は、今日の一歩から。", 66, INK, bold=True)], space_before=8)], anchor="t")
strip = e2.rect("strip", 300, 520, 1320, 10, fill=LINE)
e2.timeline.add(fx.wipe_in(1400, "left"), strip, "after", delay=200)
STRIP = [("ima", 300, "好きなことを\n言葉にする"), ("hajime", 760, "小さな習慣を\n続ける"),
         ("mayoi", 1010, None), ("tsuzuke", 1160, None), ("yorimichi", 1310, None), ("san", 1620, "よく笑う\n毎日へ")]
for i, (key, x, msg) in enumerate(STRIP):
    major = msg is not None
    r = 26 if major else 16
    dot = e2.ellipse(f"sd{i}", x, 525, r, fill=WHITE, line=(INK if major else LINE, 6 if major else 5))
    lab = e2.text(f"sl{i}", x - 150, 380 if major else 400, 300, 100,
                  Para([Run(ST[key][0], 52 if major else 30, INK, bold=major)], align="ctr"), anchor="b")
    e2.timeline.add(fx.zoom_in(350, 0.2), dot, "after" if i == 0 else "with", delay=0 if i == 0 else i * 180)
    e2.timeline.add(fx.fade_in(350), lab, "with", delay=0 if i == 0 else i * 180)
    if msg:
        m = e2.text(f"sm{i}", x - 190, 570, 380, 150,
                    [Para([Run(t, 34, "333A45")], align="ctr") for t in msg.split("\n")], anchor="t")
        e2.timeline.add(fx.rise_in(500, 0.015), m, "with", delay=150 + i * 180)
thanks = e2.text("thanks", 120, 770, 1680, 70,
                 Para([Run("ご清聴ありがとうございました", 40, INK, bold=True)], align="ctr"), anchor="ctr")
e2.timeline.add(fx.fade_in(900), thanks, "after", delay=500)
e2.transition("morph", dur=1600)
e2.notes("まとめ。路線が左から引かれて、駅が順に現れる。")

path = os.path.join(OUT, "cinematic_demo.pptx")
deck.save(path)
print("saved", path, f"{os.path.getsize(path)/1e6:.1f} MB", len(deck.slides), "slides")
web = deck.export_web(os.path.join(OUT, "web"))
print("web export", web)
