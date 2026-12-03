"""Technical demo: 「私の未来予想図 〜30歳の笑顔のために〜」

Five scenes, each testing one layer of the system:

  1. 退屈なスライド     plain Office look (the "before")
  2. スライドが自分を直す  auto-playing edit choreography (selection boxes,
                         typewriter, exits, fill change) + a roulette of built-in
                         transitions on auto-advance
  3. 3Dタイムライン     pseudo-3D world rendered as Morph keyframes (parallax,
                         fly-through, roll, 3D-rotation turn-to-face)
  4. 時間ジャンプ       embedded MP4 with frame-exact handoff on both ends
  5. 30歳の私 / まとめ   vector content on the video's last frame, living
                         background loops, Morph into the summary

Run:  python demo/build_demo.py  [out_dir]
"""
from __future__ import annotations

import io
import os
import random
import sys

from PIL import Image, ImageDraw

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, ".."))

from cinepptx import Cam, Deck, Gradient, Obj, Para, Run, World, fx  # noqa: E402
from cinepptx.video import glow_sprite  # noqa: E402

OUT = sys.argv[1] if len(sys.argv) > 1 else os.path.join(HERE, "..", "build")
os.makedirs(OUT, exist_ok=True)

FONT = "Yu Gothic UI"          # Windows 8.1+ standard
FONT_OFFICE = "Yu Gothic"      # Japanese Office default body font (the "boring" look)
FONT_MINCHO = "Yu Mincho"
FONT_MONO = "Consolas"
BG_DARK = "070B14"
CYAN = "6FE3FF"
AMBER = "FFB86B"

# --------------------------------------------------------------------------
# small assets (generated, embedded)
# --------------------------------------------------------------------------

def png_bytes(img: Image.Image) -> bytes:
    b = io.BytesIO()
    img.save(b, "PNG")
    return b.getvalue()


SPRITES = {
    "w": png_bytes(glow_sprite(96, (255, 255, 255))),
    "c": png_bytes(glow_sprite(96, (140, 225, 255))),
    "a": png_bytes(glow_sprite(96, (255, 196, 130))),
}


def selection_png(w: int, h: int, pad=12) -> bytes:
    """Office-style selection frame (thin border + 8 round handles + rotate)."""
    W2, H2 = w + pad * 2, h + pad * 2 + 40
    im = Image.new("RGBA", (W2 * 2, H2 * 2), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    s = 2
    ox, oy = pad * s, (pad + 40) * s
    d.rectangle([ox, oy, ox + w * s, oy + h * s], outline=(120, 120, 120, 255), width=2 * s)
    pts = [(0, 0), (.5, 0), (1, 0), (0, .5), (1, .5), (0, 1), (.5, 1), (1, 1)]
    for px, py in pts:
        cx, cy = ox + px * w * s, oy + py * h * s
        r = 7 * s
        d.ellipse([cx - r, cy - r, cx + r, cy + r], fill=(255, 255, 255, 255), outline=(110, 110, 110, 255), width=2 * s)
    # rotate handle
    cx = ox + w * s / 2
    d.ellipse([cx - 8 * s, oy - 34 * s, cx + 8 * s, oy - 18 * s], outline=(110, 110, 110, 255), width=2 * s)
    return png_bytes(im.resize((W2, H2), Image.LANCZOS))


def add_selection(slide, name, x, y, w, h):
    pad = 12
    return slide.picture(name, selection_png(int(w), int(h), pad), x - pad, y - pad - 40,
                         w + pad * 2, h + pad * 2 + 40)


deck = Deck(font=FONT)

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


s1 = deck.slide("FFFFFF")
s1.text("title", 160, 330, 1600, 200, Para([Run(TITLE, 110, "000000", font=FONT_OFFICE)], align="ctr"), anchor="ctr")
s1.text("sub", 160, 560, 1600, 90, Para([Run(SUB, 48, "7F7F7F", font=FONT_OFFICE)], align="ctr"), anchor="ctr")
s1.text("name", 160, 700, 1600, 70, Para([Run("1年○組　○○ ○○", 34, "7F7F7F", font=FONT_OFFICE)], align="ctr"), anchor="ctr")
s1.notes("【シーン1】わざと退屈な標準スライドから始める。淡々と読む。")

s2 = deck.slide("FFFFFF")
boring_agenda(s2)
s2.transition("fade", 500)
s2.notes("目次を読み上げる。読み終えたら次へを押して、黙る。（ここから先は自動で進む）")

# ==========================================================================
# Scene 2 — スライドが自分を直す (fully automatic)
# ==========================================================================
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
tl.add(fx.fill_color(300, "FF5A36"), s3["bar4"], "after", delay=100)
tl.add(fx.scale(1300, 1.0, grow), s3["bar4"], "after")
tl.add(fx.motion(f"M 0 0 L 0 {-(grow-1)*hb/2/1080:.4f} E", 1300), s3["bar4"], "with")
tl.add(fx.fade_out(300), s3["axis"], "with", delay=600)
tl.add(fx.disappear(), sel_c, "with")
tl.add(fx.appear(), sel_t2, "after", delay=200)
tl.add(fx.wipe_out(400, "left"), t1, "after", delay=400)
tl.add(fx.typewriter(len(q2), 110), t2, "after", delay=150)
tl.add(fx.disappear(), sel_t2, "after", delay=600)
s3.transition("none", advance_after=600)
s3.notes("【シーン2】何も触らない。スライドが自分で編集されていく（全自動）。")

# ---- template roulette (built-in transitions on auto-advance) ------------
ROULETTE = [
    # (bg, title color, font, align, transition, advance ms, sub color)
    ("1B1B1B", "FFD400", FONT, "l", "checker", 520, "FFFFFF"),
    ("0E3B43", "F4EBDD", FONT_MINCHO, "ctr", "circle", 480, "9FD6D2"),
    ("FFFFFF", "111111", FONT_MINCHO, "ctr", "blinds", 430, "FF5A36"),
    ("5B1A8C", "FFFFFF", FONT, "ctr", "ripple", 430, "E4C7FF"),
    ("0D3B2A", "E9C46A", FONT, "r", "honeycomb", 480, "CFE8D8"),
    ("C2185B", "FFFFFF", FONT, "l", "vortex", 560, "FFD1E1"),
    ("FFEFD6", "5A1404", FONT_MINCHO, "ctr", "wheel4", 650, "8C3B1C"),
]
for bg, col, font, align, kind, adv, subc in ROULETTE:
    s = deck.slide(bg)
    if align == "vert":
        s.shape("r_title", 1150, 60, 260, 960, text=Para([Run(TITLE, 130, col, font=font, bold=True)]),
                anchor="t", vert="eaVert")
        s.text("r_sub", 300, 480, 760, 120, Para([Run(SUB, 52, subc, font=font)], align="l"), anchor="ctr")
    else:
        x = {"l": 140, "ctr": 160, "r": 160}[align]
        s.text("r_title", x, 330, 1640, 230, Para([Run(TITLE, 150, col, font=font, bold=True)], align=align),
               anchor="b")
        s.text("r_sub", x, 580, 1640, 100, Para([Run(SUB, 52, subc, font=font)], align=align), anchor="t")
    s.transition(kind, dur=600, advance_after=adv)

# ==========================================================================
# Scene 3 — 3D timeline (Morph camera)
# ==========================================================================
world = World()
rng = random.Random(11)

# stars: three depth bands for strong parallax
for i in range(70):
    z = rng.uniform(-10, 75)
    world.add(Obj(f"!!star{i}", rng.uniform(-30, 30), rng.uniform(-17, 17), z,
                  s := rng.uniform(0.12, 0.38), s, kind="picture",
                  style={"src": SPRITES[rng.choice("wwca")]}, fog=(55, 90), min_px=5))

CARDS = [
    # name, pos, initial yaw, label, title, lines, accent
    ("card1", (0.0, 0.0, 0.0), 0, "01 — NOW / 2026", "現在の自分",
     ["高校1年生・16歳", "好き：プログラミング、音楽", "苦手：早起き"], CYAN),
    ("card2", (5.5, -0.6, 14.0), -28, "02 — START / TODAY", "今、始めること",
     ["毎日30分の英語", "基本情報技術者試験に挑戦", "作ったものをネットで公開"], "9DFFB0"),
    ("card3", (-5.0, 0.4, 28.0), 28, "03 — GOAL / 2040", "30歳の私",
     ["世界を旅するエンジニア", "好きな人たちと笑って暮らす"], AMBER),
]
CW, CH = 4.2, 2.6


def card_text(label, title, lines, accent):
    def f(k, a):
        paras = [Para([Run(label, 0.12 * k, accent, font=FONT_MONO, alpha=a, spacing=0.01 * k)]),
                 Para([Run(title, 0.34 * k, "FFFFFF", bold=True, alpha=a)], space_before=0.03 * k)]
        for j, ln in enumerate(lines):
            paras.append(Para([Run(ln, 0.15 * k, "DCE6F5", alpha=a)], space_before=(0.1 if j == 0 else 0.04) * k))
        return paras
    return f


for name, (x, y, z), yaw, label, title, lines, accent in CARDS:
    world.add(Obj(f"!!{name}", x, y, z, CW, CH, yaw=yaw,
                  style={"geom": "roundRect", "adj": {"adj": 6000}, "fill": ("0F1A33", 0.72),
                         "line": (accent, 2.0, 0.9), "line_ref_k": 277, "glow": (accent, 18, 0.35),
                         "glow_ref_k": 277, "anchor": "ctr", "inset": (0.32, 0.2, 0.32, 0.2)},
                  text=card_text(label, title, lines, accent), fog=(42, 70)))
    # big ghost year behind each card (extra parallax layer)
    yr = {"card1": "2026", "card2": "NOW", "card3": "2040"}[name]
    world.add(Obj(f"!!ghost_{name}", x + 1.2, y - 1.0, z + 4.0, 6.0, 2.0,
                  text=lambda k, a, yr=yr: Para([Run(yr, 1.5 * k, "FFFFFF", bold=True, alpha=0.07 * a)],
                                                align="ctr"),
                  style={"anchor": "ctr"}, fog=(45, 75)))

# dotted path linking the cards
path_pts = [(0, 1.9, -6), (0, 1.9, 0), (2.5, 1.6, 7), (5.5, 1.3, 14), (2, 1.4, 21), (-5, 1.7, 28), (-5, 1.7, 34)]


def sample_path(pts, n):
    out = []
    for i in range(n):
        u = i / (n - 1) * (len(pts) - 1)
        j = min(int(u), len(pts) - 2)
        t = u - j
        p0, p1 = pts[j], pts[j + 1]
        out.append(tuple(p0[c] + (p1[c] - p0[c]) * t for c in range(3)))
    return out


for i, (x, y, z) in enumerate(sample_path(path_pts, 48)):
    world.add(Obj(f"!!dot{i}", x, y, z, 0.07, 0.07, style={"geom": "ellipse", "fill": (CYAN, 0.75)},
                  fog=(38, 60), min_px=3))

# title floating in front of the world
world.add(Obj("!!w_title", 0, -1.3, -24, 6.4, 0.9,
              text=lambda k, a: Para([Run(TITLE, 0.5 * k, "FFFFFF", bold=True, alpha=a,
                                          glow=(CYAN, 0.08 * k, 0.35 * a))], align="ctr"),
              style={"anchor": "ctr"}, fog=(40, 70)))
world.add(Obj("!!w_sub", 0, -0.55, -24, 6.4, 0.45,
              text=lambda k, a: Para([Run(SUB, 0.19 * k, "9FB4D9", alpha=a, spacing=0.01 * k)], align="ctr"),
              style={"anchor": "ctr"}, fog=(40, 70)))


def hud(s, idx, label):
    s.text("!!hud", 70, 990, 1000, 50,
           Para([Run(f"{idx}  ", 24, CYAN, font=FONT_MONO), Run(label, 24, "8FA3C4", font=FONT_MONO)]),
           anchor="ctr")
    s.text("!!hud_r", 1050, 990, 800, 50,
           Para([Run("MY FUTURE MAP  2026 → 2040", 24, "51607A", font=FONT_MONO)], align="r"), anchor="ctr")


K = {
    "K0": Cam(0, 0, -30),
    "K1a": Cam(1.8, -1.4, -17, roll=-6),
    "K1": Cam(0, 0, -6),
    "K2a": Cam(2.6, -1.8, 3, roll=7),
    "K2": Cam(5.5, -0.6, 8),
    "K3a": Cam(-1.5, -1.6, 15, roll=-8),
    "K3": Cam(-5, 0.4, 22),
    "K4": Cam(0.3, -2.6, -19, fov=52),
    "K5": Cam(-5, 0.4, 27.3, fov=75),
}

# last roulette slide -> world title only, identical to K0's title
s_r = deck.slide(BG_DARK)
only = World()
only.objs = [world.get("!!w_title"), world.get("!!w_sub")]
only.render(s_r, K["K0"])
s_r.transition("fracture", dur=900, advance_after=700)
s_r.notes("テンプレートを試すように、標準の画面切り替えが次々と自動で流れる。")


def keyframe(cam, *, trans="morph", dur=1600, advance=None, hud_idx="", hud_label="",
             yaw=None, hide=None, notes=None, reveal=None):
    s = deck.slide(BG_DARK)
    ov = {f"!!{k}": {"yaw": v} for k, v in (yaw or {}).items()}
    world.render(s, cam, overrides=ov, hide=hide)
    hud(s, hud_idx, hud_label)
    s.transition(trans, dur=dur, advance_after=advance)
    if reveal:  # paragraph build on a card after the camera lands
        sp = s[f"!!{reveal}"]
        n = len(next(c for c in CARDS if c[0] == reveal)[5])
        for j in range(n):
            s.timeline.add(fx.rise_in(500, 0.02), sp, "after" if j == 0 else "after",
                           delay=200 if j == 0 else 60, para=(2 + j, 2 + j))
    if notes:
        s.notes(notes)
    return s


keyframe(K["K0"], dur=1800, hud_idx="00", hud_label="未来予想図",
         notes="【シーン3】ここから3D空間。クリックでカメラが移動する。")
keyframe(K["K1a"], dur=1300, advance=0, hud_idx="01", hud_label="現在の自分")
keyframe(K["K1"], dur=1300, hud_idx="01", hud_label="現在の自分", reveal="card1",
         notes="今の自分について話す。")
keyframe(K["K2a"], dur=1200, advance=0, hud_idx="02", hud_label="今、始めること", yaw={"card2": -14})
keyframe(K["K2"], dur=1300, hud_idx="02", hud_label="今、始めること", yaw={"card2": 0}, reveal="card2",
         notes="カードがこちらを向く（Morphによる3D回転の補間テスト）。")
keyframe(K["K3a"], dur=1200, advance=0, hud_idx="03", hud_label="30歳の私", yaw={"card2": 0, "card3": 14})
keyframe(K["K3"], dur=1300, hud_idx="03", hud_label="30歳の私", yaw={"card2": 0, "card3": 0}, reveal="card3",
         notes="30歳の自分。")
keyframe(K["K4"], dur=2200, hud_idx="--", hud_label="全体像：今 → 行動 → 30歳",
         yaw={"card2": 0, "card3": 0}, notes="カメラが引いて、三つのつながりを見せる。")
stars = {o.name for o in world.objs if o.name.startswith("!!star") or o.name.startswith("!!dot")}
keyframe(K["K5"], dur=1500, advance=0, hud_idx=">>", hud_label="2040へ", yaw={"card2": 0, "card3": 0},
         hide=stars | {"!!ghost_card3", "!!card3"})

# ==========================================================================
# Scene 4 — 時間ジャンプ (embedded video, frame-exact handoff)
# ==========================================================================
sys.path.insert(0, HERE)
mp4, first, last = (os.path.join(OUT, n) for n in ("warp.mp4", "warp_first.png", "sunrise.png"))
if not os.path.exists(mp4):
    from warp_video import render
    render(mp4, first, last)
VIDEO_MS = 7000

sv = deck.slide(BG_DARK)
vid = sv.video("warp", mp4, first)
sv.timeline.add(fx.media_play(VIDEO_MS), vid, "with")
sv.transition("fade", dur=400, advance_after=0)
sv.notes("【シーン4】動画（2026→2040のタイムワープ）。触らずに待つ。")

# ==========================================================================
# Scene 5 — 30歳の私 → まとめ
# ==========================================================================
BOKEH = [(rng.uniform(80, 1840), rng.uniform(380, 1040), rng.uniform(14, 46), rng.choice("wa"),
          rng.uniform(0.06, 0.16), rng.uniform(6000, 11000)) for _ in range(16)]
SUMMARY = [("今を知る", "好きなこと・苦手なことを\n言葉にする", CYAN),
           ("今日始める", "毎日30分の英語と\n小さな作品づくり", "9DFFB0"),
           ("30歳で笑う", "世界を旅する\nエンジニアになる", AMBER)]


def sunrise_base(s, living=True):
    bg = s.picture("bg", last, 0, 0, 1920, 1080)
    ids = []
    for i, (x, y, r, c, dy, dur) in enumerate(BOKEH):
        ids.append(s.picture(f"!!bokeh{i}", SPRITES[c], x - r, y - r, 2 * r, 2 * r, alpha=0.75))
    if living:
        s.timeline.add(fx.scale(24000, 1.06, 1.06), bg, "with")
        for sp, (x, y, r, c, dy, dur) in zip(ids, BOKEH):
            s.timeline.add(fx.motion(f"M 0 0 C 0 {-dy/3:.3f} 0.01 {-dy*2/3:.3f} 0 {-dy:.3f} E", int(dur),
                                     accel=0.5, decel=0.5, repeat="indefinite", auto_reverse=True), sp, "with")
    return bg


def card_summary(s, i, y, alpha=1.0):
    title, body, accent = SUMMARY[i]
    x = 180 + i * 540
    lines = body.split("\n")
    return s.round_rect(f"!!sum{i}", x, y, 480, 300, fill=("0D1430", 0.55 * alpha), radius=0.08,
                        line=(accent, 2, 0.9 * alpha),
                        text=[Para([Run(f"0{i+1}", 26, accent, font=FONT_MONO, alpha=alpha)]),
                              Para([Run(title, 52, "FFFFFF", bold=True, alpha=alpha)], space_before=6)] +
                             [Para([Run(l, 28, "E8ECF7", alpha=alpha)], space_before=10 if j == 0 else 2)
                              for j, l in enumerate(lines)],
                        anchor="ctr", inset=(36, 20, 36, 20))


e1 = deck.slide(BG_DARK)
sunrise_base(e1)
lab = e1.text("!!e_label", 160, 300, 1600, 60,
              Para([Run("2040  —  30歳", 34, "FFE7C2", font=FONT_MONO, spacing=6)], align="ctr"), anchor="ctr")
head = e1.text("!!e_head", 160, 380, 1600, 180,
               Para([Run("世界を旅するエンジニア", 120, "FFFFFF", bold=True, glow=("FF9A5A", 24, 0.45))],
                    align="ctr"), anchor="ctr")
sub = e1.text("!!e_sub", 160, 580, 1600, 80,
              Para([Run("好きな人と、好きな場所で、笑って暮らしている。", 44, "FFF4E2")], align="ctr"), anchor="ctr")
for i in range(3):
    card_summary(e1, i, 1180, alpha=0.0)       # parked below the frame for Morph
e1.timeline.add(fx.rise_in(900, 0.03), lab, "with", delay=300)
e1.timeline.add(fx.zoom_in(1100, 0.85), head, "with", delay=700)
e1.timeline.add(fx.rise_in(900, 0.03), sub, "with", delay=1500)
e1.transition("none")
e1.notes("【シーン5】動画の最終フレームと同じ画像が背景なので、切れ目なくベクター文字に戻る。背景は呼吸するように動き続ける。")

e2 = deck.slide(BG_DARK)
sunrise_base(e2)
e2.text("!!e_label", 160, 90, 1600, 50,
        Para([Run("まとめ", 30, "FFE7C2", font=FONT_MONO, spacing=6)], align="ctr"), anchor="ctr")
e2.text("!!e_head", 160, 140, 1600, 130,
        Para([Run("30歳の笑顔は、今日の一歩から。", 76, "FFFFFF", bold=True, glow=("FF9A5A", 18, 0.4))],
             align="ctr"), anchor="ctr")
for i in range(3):
    card_summary(e2, i, 360)
thanks = e2.text("thanks", 160, 820, 1600, 70,
                 Para([Run("ご清聴ありがとうございました", 40, "4A1E0A", bold=True)], align="ctr"), anchor="ctr")
e2.timeline.add(fx.fade_in(1200), thanks, "after", delay=1400)
e2.transition("morph", dur=1800)
e2.notes("まとめ。三つのカードが下からMorphで入ってくる。")

path = os.path.join(OUT, "cinematic_demo.pptx")
deck.save(path)
print("saved", path, f"{os.path.getsize(path)/1e6:.1f} MB", len(deck.slides), "slides")
web = deck.export_web(os.path.join(OUT, "web"))
print("web export", web)
