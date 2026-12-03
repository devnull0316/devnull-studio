"""Technical demo: 「私の未来予想図 〜30歳の笑顔のために〜」

Visual direction: 夜の側から、昼の側へ。A fictional planet shot like real orbital photography.
Generated images (demo/assets, see prompts.md) are placed as picture layers at different depths
in camera.World (stars 400, planet 30, moon 7-9); Morph between camera keyframes gives real parallax.

  1. 退屈なスライド        plain Office look (the "before")
  2. スライドが自分を直す   auto-playing edit choreography + roulette of built-in transitions;
                           then the finished slide flies away from the camera into the stars,
                           shrinks to a point and becomes the sun rising over the planet's limb
  3. 開幕 → 現在の自分 → 今、始めること
                           orbital sunrise with the title, down to the night side, a pan along the
                           planet to the terminator, then the camera turns to the moon and dives
  4. 月面飛行（動画）       2.5D video from the same layers (flyby_video.py): skims the moon, the sun
                           flashes over the horizon, the day side rises; ends on the next slide exactly
  5. 30歳の私 → まとめ      the planet in daylight over the moon, then pull far back for the summary

Run:  python demo/prep_assets.py      (once, after (re)generating images)
      python demo/flyby_video.py build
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
for bg, col, font, align, kind, adv, subc in ROULETTE[:-1]:
    s = deck.slide(bg)
    x = {"l": 140, "ctr": 160, "r": 160}[align]
    s.text("r_title", x, 330, 1640, 230, Para([Run(TITLE, 150, col, font=font, bold=True)], align=align), anchor="b")
    s.text("r_sub", x, 580, 1640, 100, Para([Run(SUB, 52, subc, font=font)], align=align), anchor="t")
    s.transition(kind, dur=600, advance_after=adv)

# ==========================================================================
# Shared pieces for the cinematic part
# ==========================================================================
REST = scenery.REST
# where things sit in each set, canvas px at the rest camera (measured on the generated images)
SUN_OP = (1363, 606)      # the sunrise point on op_planet's limb
SUN_HJ = (1507, 403)      # the sun just over hj_planet's limb
MOON_HJ = (283, 792)      # centre of hj_moon


def build_world(key, sky=True, ox=0.0, oy=0.0):
    w = scenery.world(key, sky=sky, ox=ox, oy=oy)
    sun = {"op": SUN_OP, "hj": SUN_HJ}.get(key)
    if sun:
        scenery.add(w, "flare", ox, oy, cx=sun[0] - W / 2, cy=sun[1] - H / 2, alpha=0.9)
    return w


def world_units(px, py, depth):
    """canvas px at rest -> world (x, y) on the plane at `depth`"""
    k = REST.focal / (depth - REST.z)
    return (px - W / 2) / k, (py - H / 2) / k


SKY = scenery.World()
scenery.add(SKY, "stars_far")

# slow ambient drift per layer (path, ms). Only on slides that wait for a click:
# an endless effect on an auto-advancing slide could keep PowerPoint from advancing.
DRIFT = {"planet": ("M 0 0 L 0.006 -0.002 E", 14000), "moon": ("M 0 0 L 0.016 -0.006 E", 9000),
         "far": ("M 0 0 L -0.0015 0 E", 20000)}


def shot(s, key, cam, alpha=1.0, sky=True, over=None, hide=None):
    """Render set `key` from `cam`. alpha<1 fades the set (not the stars) while dissolving
    from one place to the next, so both places keep moving during the Morph."""
    w = build_world(key, sky=sky)
    ov = {}
    if alpha < 1:
        ov = {o.name: {"alpha": o.alpha * alpha} for o in w.objs if o.name != "!!stars_far"}
    for k, v in (over or {}).items():
        v = dict(v)
        if "k" in v:          # size factor, kept centred
            o = w.get(k)
            v["w"], v["h"] = o.w * v["k"], o.h * v["k"]
            del v["k"]
        ov.setdefault(k, {}).update(v)
    w.render(s, cam, overrides=ov or None, hide=hide)
    return w


def stars(s, cam, alpha=1.0):
    SKY.render(s, cam, overrides={"!!stars_far": {"alpha": alpha}} if alpha < 1 else None)


def ambient(s, key):
    for o in build_world(key).objs:
        kind = "far" if "stars" in o.name else ("moon" if "moon" in o.name else ("planet" if "planet" in o.name else None))
        if kind:
            path, dur = DRIFT[kind]
            s.timeline.add(fx.motion(path, dur, accel=0.5, decel=0.5, repeat="indefinite", auto_reverse=True),
                           s[o.name], "with")


def letterbox(s, open_=False):
    """open_=True puts the bars just outside the frame, so Morph slides them in"""
    s.rect("!!lb_t", 0, -LB if open_ else 0, W, LB, fill="000000")
    s.rect("!!lb_b", 0, H if open_ else H - LB, W, LB, fill="000000")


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


def title_text(s, y=330):
    s.rect("!!tshade", 0, y - 80, W, 420,
           fill=Gradient([(0, "000000", 0), (0.5, "000000", 0.38), (1, "000000", 0)], angle=90))
    t = s.text("!!title", 0, y, W, 200,
               Para([Run(TITLE, 150, PAPER, font=FONT_TITLE, spacing=22)], align="ctr"), anchor="ctr", wrap=False)
    u = s.text("!!sub", 0, y + 210, W, 80,
               Para([Run(SUB, 46, MIST, font=FONT_MINCHO, spacing=12)], align="ctr"), anchor="ctr", wrap=False)
    return t, u


# ---- the finished slide as a sheet of paper that can fly away -------------
P_COL, P_SUB = "1B1B1B", "6E6E6E"


def paper(s, f=1.0, cx=W / 2, cy=H / 2, rot=0.0, texts=True):
    """The last roulette slide (white, black Mincho title) drawn as shapes: a white sheet the size
    of the slide, scaled by f about (cx, cy) and rotated. Font sizes scale with it, so Morph
    shrinks the whole page like a photograph moving away from the lens."""
    import math
    s.rect("!!paper", cx - W * f / 2, cy - H * f / 2, W * f, H * f, fill="FFFFFF", rot=rot)
    if not texts:
        return
    a = math.radians(rot)

    def box(name, x, y, w, h, para, anchor):
        # box centre relative to the slide centre, scaled and rotated with the sheet
        bx, by = x + w / 2 - W / 2, y + h / 2 - H / 2
        rx, ry = bx * math.cos(a) - by * math.sin(a), bx * math.sin(a) + by * math.cos(a)
        s.text(name, cx + rx * f - w * f / 2, cy + ry * f - h * f / 2, w * f, h * f, para,
               anchor=anchor, wrap=False, rot=rot)
    box("!!p_title", 160, 330, 1640, 230, Para([Run(TITLE, 150 * f, P_COL, font=FONT_MINCHO, bold=True)], align="ctr"), "b")
    box("!!p_sub", 160, 580, 1640, 100, Para([Run(SUB, 52 * f, P_SUB, font=FONT_MINCHO)], align="ctr"), "t")


# ==========================================================================
# Scene 2 (end) — the finished slide flies off into space and becomes the sun
# ==========================================================================
pz = deck.slide("000000")
paper(pz)
pz.transition("wheel4", dur=600, advance_after=650)

OP_REST = Cam(0.0, 0.0, 0.0, roll=-2.0)
OP_LOW = Cam(0.0, -17.0, -2.0, roll=-6.0)     # looking up: the planet is below the frame

p1 = deck.slide("000000")
stars(p1, Cam(roll=-6))
shot(p1, "op", OP_LOW, sky=False, over={"!!flare": {"alpha": 0.0}})
paper(p1, 0.30, W / 2 + 60, H / 2 - 30, rot=-8)
p1.transition("morph", dur=1700, advance_after=0)
p1.notes("（自動）直ったスライドが、写真のようにカメラから遠ざかっていく。後ろは星空。")

# the sun point as seen from the camera of p2 (Cam(roll=-3) looking at op): place the sheet there
def screen_of(cam, px, py, depth):
    from cinepptx.camera import project
    x, y = world_units(px, py, depth)
    p = project(cam, x, y, depth)
    return p.sx, p.sy


OP_RISE = Cam(0.0, -1.2, -1.0, roll=-3.5)
sx, sy = screen_of(OP_RISE, *SUN_OP, 30.0)
p2 = deck.slide("000000")
shot(p2, "op", OP_RISE, over={"!!flare": {"alpha": 0.5, "k": 0.35}})
paper(p2, 0.008, sx, sy, rot=-3)
letterbox(p2, open_=True)
p2.transition("morph", dur=2000, advance_after=0)
p2.notes("（自動）白い紙は小さな点になり、惑星の縁から昇る太陽の位置に重なる。")

scene("3 開幕（日の出）")
op0 = deck.slide("000000")
shot(op0, "op", OP_REST)
# the sun clears the limb as the Morph lands: a hard white pop that decays (under the bars)
flash = op0.rect("flash", 0, 0, W, H, fill=("FFF8EE", 0.9))
letterbox(op0)
tt, tu = title_text(op0)
op0.timeline.add(fx.appear(), flash, "after", delay=0)
op0.timeline.add(fx.fade_out(1100), flash, "after", delay=0)
op0.timeline.add(fx.fade_in(1600), tt, "with", delay=300)
op0.timeline.add(fx.fade_in(1100), tu, "after", delay=100)
ambient(op0, "op")
op0.transition("morph", dur=2600)
op0.notes("日の出の光が走り、タイトル。読んだらクリック。")

scene("3 現在の自分")
ima0 = deck.slide("000000")
shot(ima0, "op", Cam(0.6, 3.5, 17.0, roll=1.5), alpha=0)
shot(ima0, "ima", Cam(0.0, -1.0, 2.5, roll=2.5), sky=False)
letterbox(ima0)
ima0.transition("morph", dur=2200, advance_after=0)

ima1 = deck.slide("000000")
shot(ima1, "ima", REST)
letterbox(ima1)
progress(ima1, 0)
ambient(ima1, "ima")
chapter(ima1, 1, "現在の自分", ["毎日、それなりに忙しい", "好きなことは、ちゃんとある", "でも、まだ形になっていない"])
ima1.transition("morph", dur=2400)
ima1.notes("夜の側へ降りていく。灯りは点々とあるだけ。今の自分。")

scene("3 今、始めること")
hj0 = deck.slide("000000")
shot(hj0, "ima", Cam(2.6, -0.3, 1.0, roll=-2.0), alpha=0)
shot(hj0, "hj", Cam(-2.5, 0.3, 1.0, roll=3.0), sky=False)
letterbox(hj0)
progress(hj0, 1)
hj0.transition("morph", dur=1800, advance_after=0)

hj1 = deck.slide("000000")
shot(hj1, "hj", REST)
letterbox(hj1)
progress(hj1, 1)
ambient(hj1, "hj")
chapter(hj1, 2, "今、始めること", ["小さな習慣を、ひとつ続ける", "気になったら、まず行ってみる", "会いたい人に、会いに行く"], side="r")
hj1.transition("morph", dur=2600)
hj1.notes("惑星に沿って横へ。昼と夜の境目に最初の光。今から始めること。")

MOON = world_units(*MOON_HJ, 9.0)
hj2 = deck.slide("000000")
shot(hj2, "hj", Cam(MOON[0] * 0.72, MOON[1] * 0.72, 3.4, roll=-4.0))
letterbox(hj2)
progress(hj2, 1)
subtitle(hj2, "まずは、あの月まで。", delay=500)
hj2.transition("morph", dur=2600)
hj2.notes("月の方へ向き直る。クリックで月へ飛び込む（ここから動画まで自動）。")

hj3 = deck.slide("000000")
shot(hj3, "hj", Cam(MOON[0], MOON[1], 6.8, roll=-14.0))
hj3.rect("!!black", 0, 0, W, H, fill="000000")
letterbox(hj3)
progress(hj3, 2)
hj3.transition("morph", dur=1500, advance_after=0)

# ==========================================================================
# Scene 4 — 月面飛行（動画）
# ==========================================================================
scene("4 月面飛行（動画）")
mp4, first, last = (os.path.join(OUT, n) for n in ("flyby.mp4", "flyby_first.png", "arrival.png"))
if not os.path.exists(mp4):
    from flyby_video import render
    render(mp4, first, last)
VIDEO_MS = 12000
sv = deck.slide("000000")
vid = sv.video("flyby", mp4, first)
sv.timeline.add(fx.media_play(VIDEO_MS), vid, "with")
letterbox(sv)                  # bars and chapter labels stay on over the video: no pop at either end
progress(sv, 2)
sv.transition("none", advance_after=0)
sv.notes("動画。月面すれすれを飛び、地平線から昼の惑星が昇る。触らずに待つ。")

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
MT_REST = Cam(-9.0, 0.6, -8.0)     # pulled back; the planet sits at the right, the words at the left
# the mt planet starts exactly where the vs planet is (same centre and radius on screen), so the
# dissolve reads as one planet turning, not two; the moon sinks out of the frame meanwhile
VS_DISC = (1499.0, 969.0, 729.0)      # vs_planet disc at rest (centre x, y, radius), fitted to its alpha
MT_DISC = (948.0, 478.0, 375.0)       # mt_planet disc in its own image
_zk = VS_DISC[2] / MT_DISC[2]                       # magnification needed
_z = 30.0 - 30.0 / _zk
_k = REST.focal / (30.0 - _z)
_mx, _my = world_units(MT_DISC[0], MT_DISC[1], 30.0)
MT_ARRIVE = Cam(_mx - (VS_DISC[0] - W / 2) / _k, _my - (VS_DISC[1] - H / 2) / _k, _z)
vs2 = deck.slide("000000")
moon_y = build_world("vs").get("!!moon").y
shot(vs2, "vs", REST, alpha=0, over={"!!moon": {"y": moon_y + 2.2, "alpha": 0.0}})
shot(vs2, "mt", MT_ARRIVE, sky=False)
letterbox(vs2)
progress(vs2, 3)
vs2.transition("morph", dur=2000, advance_after=0)

mt1 = deck.slide("000000")
shot(mt1, "mt", MT_REST)
letterbox(mt1)
progress(mt1, 3)
ambient(mt1, "mt")
tl = mt1.timeline
shade = mt1.rect("shade", 0, LB, 1300, H - 2 * LB,
                 fill=Gradient([(0, "000000", 0.6), (0.5, "000000", 0.3), (1, "000000", 0)], angle=0))
lab = mt1.text("sum_label", 150, 300, 1200, 46,
               Para([Run("終章　まとめ", 30, MIST, font=FONT_MINCHO, spacing=18)], align="l"), anchor="ctr")
rule = mt1.rect("sum_rule", 152, 362, 72, 2, fill=(PAPER, 0.75))
head = mt1.text("sum_head", 144, 380, 1000, 230,
                [Para([Run("30歳の笑顔は、", 88, PAPER, font=FONT_MINCHO, spacing=4)], align="l"),
                 Para([Run("今日の一歩から。", 88, PAPER, font=FONT_MINCHO, spacing=4)], align="l")],
                anchor="t", wrap=False)
tl.add(fx.fade_in(900), shade, "after")
tl.add(fx.fade_in(700), lab, "with", delay=200)
tl.add(fx.wipe_in(600, "left"), rule, "after")
tl.add(fx.rise_in(1200, 0.012), head, "with", delay=100)
POINTS = [("好きなことを", "言葉にする"), ("小さな習慣を", "続ける"), ("よく笑う", "毎日へ")]
for i, (a, b) in enumerate(POINTS):
    x = 150 + i * 300
    if i:
        r_ = mt1.rect(f"sum_rule{i}", x - 28, 660, 1, 104, fill=(PAPER, 0.4))
        tl.add(fx.fade_in(500), r_, "with", delay=i * 260)
    p = mt1.text(f"sum_pt{i}", x, 650, 270, 130,
                 [Para([Run(a, 36, "E6E8EA", font=FONT_BODY, spacing=2)], align="l"),
                  Para([Run(b, 36, "E6E8EA", font=FONT_BODY, spacing=2)], align="l", space_before=6)], anchor="t")
    tl.add(fx.rise_in(800, 0.01), p, "after" if i == 0 else "with", delay=300 if i == 0 else i * 260)
subtitle(mt1, "ご清聴ありがとうございました", name="thanks", delay=700)
mt1.transition("morph", dur=2800)
mt1.notes("大きく引いて、惑星と月がひとつの絵に収まる。まとめ。")

path = os.path.join(OUT, "cinematic_demo.pptx")
deck.save(path)
print("saved", path, f"{os.path.getsize(path)/1e6:.1f} MB", len(deck.slides), "slides")
web = deck.export_web(os.path.join(OUT, "web"))
print("web export", web)
