"""Technical demo: 「私の未来予想図 〜30歳の笑顔のために〜」

Visual direction: 夜明けの大陸を、一本の線路が貫く。
Generated matte paintings (demo/assets, see prompts.md) are placed as picture layers at
different depths in camera.World; Morph between camera keyframes gives real parallax.

  1. 退屈なスライド        plain Office look (the "before")
  2. スライドが自分を直す   auto-playing edit choreography + roulette of built-in transitions
  3. 開幕 → 現在の自分 → 今、始めること
                           title card, descent through a sea of clouds, a plain at dawn,
                           first light and a tunnel portal; the camera dives into the tunnel
  4. 乗車（動画）           2.5D video from the same layers (train_video.py); starts black,
                           ends on exactly the next slide's layer composite
  5. 30歳の私 → まとめ      the valley at morning, then a high aerial for the summary

Run:  python demo/prep_assets.py      (once, after (re)generating images)
      python demo/train_video.py build
      python demo/build_demo.py build
"""
from __future__ import annotations

import io
import os
import sys

from PIL import Image, ImageDraw

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, ".."))
sys.path.insert(0, HERE)

from cinepptx import Cam, Deck, Gradient, Para, Run, W, H, fx  # noqa: E402
import scenery  # noqa: E402

OUT = sys.argv[1] if len(sys.argv) > 1 else os.path.join(HERE, "..", "build")
os.makedirs(OUT, exist_ok=True)

FONT = "Yu Gothic UI"            # Windows 8.1+
FONT_OFFICE = "Yu Gothic"        # Japanese Office default body font (the "boring" look)
FONT_MINCHO = "Yu Mincho"
FONT_TITLE = "Yu Mincho Demibold"
FONT_BODY = "Yu Gothic UI Semilight"

PILLAR = "1E1E1E"                # the bar that grows during the self-edit
PAPER = "F3F1EC"                 # warm white for type on images
MIST = "C3C8CE"                  # secondary type
DIM = "7D828A"                   # inactive labels
LB = 136                         # letterbox bar height (1920x808 picture, ~2.37:1)

TITLE = "私の未来予想図"
SUB = "〜30歳の笑顔のために〜"
AGENDA = ["現在の自分", "今、始めること", "30歳の私", "まとめ"]
BARS = [180, 240, 210, 300, 330]

deck = Deck(font=FONT)
deck.scenes = []


def scene(label):
    deck.scenes.append([len(deck.slides), label])


def png_bytes(img: Image.Image) -> bytes:
    b = io.BytesIO()
    img.save(b, "PNG")
    return b.getvalue()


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
tl.add(fx.fill_color(300, PILLAR), s3["bar4"], "after", delay=100)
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
    ("E8E2D6", "1E2A24", FONT_MINCHO, "ctr", "ripple", 430, "5E6B63"),
    ("0D3B2A", "E9C46A", FONT, "r", "honeycomb", 480, "CFE8D8"),
    ("9E2B25", "FFFFFF", FONT, "l", "vortex", 560, "F2C9C4"),
    ("FFFFFF", "1B1B1B", FONT_MINCHO, "ctr", "wheel4", 650, "6E6E6E"),
]
for bg, col, font, align, kind, adv, subc in ROULETTE:
    s = deck.slide(bg)
    x = {"l": 140, "ctr": 160, "r": 160}[align]
    s.text("r_title", x, 330, 1640, 230, Para([Run(TITLE, 150, col, font=font, bold=True)], align=align), anchor="b")
    s.text("r_sub", x, 580, 1640, 100, Para([Run(SUB, 52, subc, font=font)], align=align), anchor="t")
    s.transition(kind, dur=600, advance_after=adv)

# ==========================================================================
# Shared pieces for the cinematic part
# ==========================================================================
WORLDS = {k: scenery.world(k) for k in scenery.SETS}
REST = scenery.REST

# slow ambient drift per depth class (path, ms). Only on slides that wait for a click:
# an endless effect on an auto-advancing slide could keep PowerPoint from advancing.
# Amplitudes stay small because Morph starts from the slide's static layout.
DRIFT = {"near": ("M 0 0 L 0.014 -0.005 E", 9000), "mid": ("M 0 0 L 0.004 -0.0015 E", 13000),
         "far": ("M 0 0 L -0.002 0 E", 17000)}


def shot(s, key, cam, alpha=1.0):
    """Render set `key` from `cam`. alpha<1 fades the whole set (used while dissolving
    from one place to the next, so both sets keep moving during the Morph)."""
    w = WORLDS[key]
    ov = {o.name: {"alpha": o.alpha * alpha} for o in w.objs} if alpha < 1 else None
    w.render(s, cam, overrides=ov)


def veil(s, color):
    """A full-frame haze on the bridge slide between two places: Morph fades it in while the
    old place recedes and out while the new one arrives, so the mid-dissolve never looks muddy."""
    s.rect("!!veil", 0, 0, W, H, fill=Gradient([(0, color, 0.8), (0.5, color, 0.92), (1, color, 0.85)], angle=90))


def ambient(s, key):
    for o in WORLDS[key].objs:
        path, dur = DRIFT[o.name.split("_")[1]]
        s.timeline.add(fx.motion(path, dur, accel=0.5, decel=0.5, repeat="indefinite", auto_reverse=True),
                       s[o.name], "with")


def letterbox(s):
    s.rect("!!lb_t", 0, 0, W, LB, fill="000000")
    s.rect("!!lb_b", 0, H - LB, W, LB, fill="000000")


PROGRESS = [("現在の自分", 1218, 110), ("今、始めること", 1372, 154), ("30歳の私", 1570, 100), ("まとめ", 1714, 66)]


def progress(s, cur):
    """chapter labels in the top bar; a 2px mark slides (Morph) under the current one"""
    for i, (lab, x, w) in enumerate(PROGRESS):
        on = i == cur
        s.text(f"!!pg{i}", x - 10, 44, w + 20, 44,
               Para([Run(lab, 22, PAPER if on else DIM, font=FONT_BODY, spacing=1)], align="ctr"),
               anchor="ctr", wrap=False)
    lab, x, w = PROGRESS[cur]
    s.rect("!!pg_mark", x, 92, w, 2, fill=(PAPER, 0.8))


def subtitle(s, text, name="subtitle", anim=True, delay=300):
    t = s.text(name, 0, H - LB + 30, W, 76,
               Para([Run(text, 32, PAPER, font=FONT_BODY, spacing=2)], align="ctr"), anchor="ctr")
    if anim:
        s.timeline.add(fx.fade_in(900), t, "after", delay=delay)
    return t


KANJI = {1: "一", 2: "二", 3: "三"}


def chapter(s, no, title, lines, side="l", m=150):
    """Big Mincho heading + subtitle-like lines in the left (or right) third, on a soft shade
    that falls off towards the middle of the picture."""
    tl = s.timeline
    r = side == "r"
    al = "r" if r else "l"
    stops = [(0, "000000", 0.62), (0.45, "000000", 0.34), (1, "000000", 0)]
    shade = s.rect("shade", W - 1300 if r else 0, LB, 1300, H - 2 * LB, fill=Gradient(stops, angle=180 if r else 0))
    bx = W - m - 1200 if r else m
    label = s.text("ch_label", bx, 300, 1200, 46,
                   Para([Run(f"第{KANJI[no]}章" if no else "終章", 30, MIST, font=FONT_MINCHO, spacing=18)], align=al),
                   anchor="ctr", wrap=False)
    rule = s.rect("ch_rule", W - m - 74 if r else m + 2, 362, 72, 2, fill=(PAPER, 0.75))
    head = s.text("ch_head", bx + (6 if r else -6), 376, 1200, 180,
                  Para([Run(title, 128, PAPER, font=FONT_MINCHO, spacing=4)], align=al), anchor="t", wrap=False)
    body = s.text("ch_body", bx, 590, 1200, 300,
                  [Para([Run(ln, 40, "E6E8EA", font=FONT_BODY, spacing=2)], align=al, space_before=0 if j == 0 else 30)
                   for j, ln in enumerate(lines)], anchor="t")
    tl.add(fx.fade_in(900), shade, "after", delay=0)
    tl.add(fx.fade_in(700), label, "with", delay=250)
    tl.add(fx.wipe_in(600, "right" if r else "left"), rule, "after")
    tl.add(fx.rise_in(1100, 0.012), head, "with", delay=100)
    for j in range(len(lines)):
        tl.add(fx.rise_in(800, 0.01), body, "after", delay=150 if j == 0 else 250, para=(j, j))


def title_text(s):
    s.rect("!!tshade", 0, 300, W, 420,
           fill=Gradient([(0, "000000", 0), (0.5, "000000", 0.42), (1, "000000", 0)], angle=90))
    t = s.text("!!title", 0, 380, W, 200,
               Para([Run(TITLE, 150, PAPER, font=FONT_TITLE, spacing=22)], align="ctr"), anchor="ctr", wrap=False)
    u = s.text("!!sub", 0, 590, W, 80,
               Para([Run(SUB, 46, MIST, font=FONT_MINCHO, spacing=12)], align="ctr"), anchor="ctr", wrap=False)
    return t, u


# ==========================================================================
# Scene 3 — 開幕 → 現在の自分 → 今、始めること
# ==========================================================================
scene("3 開幕（雲海）")
t1 = deck.slide("000000")
letterbox(t1)
tt, tu = title_text(t1)
t1.timeline.add(fx.fade_in(1400), tt, "after", delay=200)
t1.timeline.add(fx.fade_in(1000), tu, "after", delay=100)
t1.transition("fracture", dur=900, advance_after=1200)
t1.notes("タイトル。ここから先は映画のオープニングのように自動で進み、雲海の上で止まる。")

op0 = deck.slide("000000")
shot(op0, "op", Cam(0, -0.2, -0.8))
letterbox(op0)
title_text(op0)
ambient(op0, "op")
op0.transition("morph", dur=3200)
op0.notes("雲海の上。タイトルを読んだらクリック。")

op1 = deck.slide("000000")
shot(op1, "op", Cam(0.1, 1.9, 11.0))
letterbox(op1)
op1.transition("morph", dur=2200, advance_after=0)

scene("3 現在の自分")
ima0 = deck.slide("000000")
shot(ima0, "op", Cam(0.1, 2.3, 12.8), alpha=0)
shot(ima0, "ima", Cam(-0.4, 0.5, 3.5))
veil(ima0, "9AA4AE")
letterbox(ima0)
ima0.transition("morph", dur=1300, advance_after=0)

ima1 = deck.slide("000000")
shot(ima1, "ima", REST)
letterbox(ima1)
progress(ima1, 0)
ambient(ima1, "ima")
chapter(ima1, 1, "現在の自分", ["毎日、それなりに忙しい", "好きなことは、ちゃんとある", "でも、まだ形になっていない"], side="r")
ima1.transition("morph", dur=2800)
ima1.notes("雲の下に出ると、夜明け前の平原に一本の線路。今の自分。")

ima2 = deck.slide("000000")
shot(ima2, "ima", Cam(-1.8, -0.2, 6.5))
letterbox(ima2)
progress(ima2, 1)
ima2.transition("morph", dur=1800, advance_after=0)

scene("3 今、始めること")
hj0 = deck.slide("000000")
shot(hj0, "ima", Cam(-2.6, -0.3, 9.5), alpha=0)
shot(hj0, "hj", Cam(0.6, 0.25, 2.2))
veil(hj0, "A9B3BC")
letterbox(hj0)
progress(hj0, 1)
hj0.transition("morph", dur=1300, advance_after=0)

hj1 = deck.slide("000000")
shot(hj1, "hj", REST)
letterbox(hj1)
progress(hj1, 1)
ambient(hj1, "hj")
chapter(hj1, 2, "今、始めること", ["小さな習慣を、ひとつ続ける", "気になったら、まず行ってみる", "会いたい人に、会いに行く"])
hj1.transition("morph", dur=2600)
hj1.notes("線路に沿って進むと、山の頂に最初の光。今から始めること。")

# the tunnel portal in hj_far, in world units (rest camera, depth 40)
PORTAL = ((1444 - W / 2) / (REST.focal / 40), (688 - H / 2) / (REST.focal / 40))

hj2 = deck.slide("000000")
shot(hj2, "hj", Cam(PORTAL[0] - 6.6, PORTAL[1] - 2.2, 7.0))
letterbox(hj2)
progress(hj2, 1)
subtitle(hj2, "この先は、トンネルの向こう。", delay=500)
hj2.transition("morph", dur=2400)
hj2.notes("トンネルの口へ寄る。クリックで飛び込む（ここから動画まで自動）。")

hj3 = deck.slide("000000")
shot(hj3, "hj", Cam(PORTAL[0], PORTAL[1], 33.5, roll=-3))
hj3.rect("!!black", 0, 0, W, H, fill="000000")
letterbox(hj3)
progress(hj3, 1)
hj3.transition("morph", dur=1700, advance_after=0)

# ==========================================================================
# Scene 4 — 乗車（動画）
# ==========================================================================
scene("4 乗車（動画）")
mp4, first, last = (os.path.join(OUT, n) for n in ("train.mp4", "train_first.png", "arrival.png"))
if not os.path.exists(mp4):
    from train_video import render
    render(mp4, first, last)
VIDEO_MS = 10000
sv = deck.slide("000000")
vid = sv.video("ride", mp4, first)
sv.timeline.add(fx.media_play(VIDEO_MS), vid, "with")
letterbox(sv)                  # bars and chapter labels stay on over the video: no pop at either end
progress(sv, 2)
sv.transition("none", advance_after=0)
sv.notes("動画。トンネルを抜けて、朝の大渓谷へ。触らずに待つ。")

# ==========================================================================
# Scene 5 — 30歳の私 → まとめ
# ==========================================================================
scene("5 30歳の私")
vs1 = deck.slide("000000")
shot(vs1, "vs", REST)          # == the video's last frame (same World, same camera)
letterbox(vs1)
progress(vs1, 2)
ambient(vs1, "vs")
chapter(vs1, 3, "30歳の私", ["自分で選んだ場所で働いている", "大切な人たちと、よく笑っている", "休みの日は、少し遠くまで出かける"])
vs1.transition("none")
vs1.notes("動画の最後の絵と同じ重ね方なので、切れ目なく文字に戻る。30歳の私。")

scene("5 まとめ")
vs2 = deck.slide("000000")
shot(vs2, "vs", Cam(-0.5, -1.2, 4.5), alpha=0)
shot(vs2, "mt", Cam(0.2, 0.5, 2.0))
veil(vs2, "EEF1F4")
letterbox(vs2)
progress(vs2, 3)
vs2.transition("morph", dur=1600, advance_after=0)

mt1 = deck.slide("000000")
shot(mt1, "mt", REST)
letterbox(mt1)
progress(mt1, 3)
ambient(mt1, "mt")
tl = mt1.timeline
shade = mt1.rect("shade_b", 0, 400, W, H - LB - 400,
                 fill=Gradient([(0, "000000", 0), (0.35, "000000", 0.42), (1, "000000", 0.55)], angle=90))
lab = mt1.text("sum_label", 0, 440, W, 46,
               Para([Run("終章　まとめ", 30, MIST, font=FONT_MINCHO, spacing=18)], align="ctr"), anchor="ctr")
head = mt1.text("sum_head", 0, 496, W, 140,
                Para([Run("30歳の笑顔は、今日の一歩から。", 92, PAPER, font=FONT_MINCHO, spacing=4)], align="ctr"),
                anchor="ctr", wrap=False)
tl.add(fx.fade_in(900), shade, "after")
tl.add(fx.fade_in(700), lab, "with", delay=200)
tl.add(fx.rise_in(1200, 0.012), head, "after")
POINTS = [("好きなことを", "言葉にする"), ("小さな習慣を", "続ける"), ("よく笑う", "毎日へ")]
for i, (a, b) in enumerate(POINTS):
    cx = 560 + i * 400
    if i:
        rule = mt1.rect(f"sum_rule{i}", cx - 200, 700, 1, 104, fill=(PAPER, 0.4))
        tl.add(fx.fade_in(500), rule, "with", delay=i * 260)
    p = mt1.text(f"sum_pt{i}", cx - 190, 690, 380, 130,
                 [Para([Run(a, 38, "E6E8EA", font=FONT_BODY, spacing=2)], align="ctr"),
                  Para([Run(b, 38, "E6E8EA", font=FONT_BODY, spacing=2)], align="ctr", space_before=6)], anchor="t")
    tl.add(fx.rise_in(800, 0.01), p, "after" if i == 0 else "with", delay=300 if i == 0 else i * 260)
subtitle(mt1, "ご清聴ありがとうございました", name="thanks", delay=700)
mt1.transition("morph", dur=2800)
mt1.notes("高く上がって、大陸の端まで続く線路を見せる。まとめ。")

path = os.path.join(OUT, "cinematic_demo.pptx")
deck.save(path)
print("saved", path, f"{os.path.getsize(path)/1e6:.1f} MB", len(deck.slides), "slides")
web = deck.export_web(os.path.join(OUT, "web"))
print("web export", web)
