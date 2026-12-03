"""PowerPoint timing tree (<p:timing>) builder.

PowerPoint stores animations as a SMIL-like tree:

  tmRoot
   └ mainSeq
      └ par  (one per *click group*; the first can auto-start onBegin)
         └ par  (one per *after-previous* sub-group, with an absolute delay)
            └ par  (one per effect: presetClass / nodeType / behaviours)

This module hides that tree behind a flat API:

    tl = Timeline()
    tl.add(fx.rise_in(500), spid, trigger="after", delay=0)

Effects are small objects that render their behaviour XML; they know their own
duration so the builder can compute absolute start times for "after" groups
(PowerPoint itself stores those times explicitly).
"""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Callable, Optional
from xml.sax.saxutils import quoteattr

# --------------------------------------------------------------------------
# Effect definitions
# --------------------------------------------------------------------------


@dataclass
class Effect:
    dur: int                      # ms (single iteration)
    preset_id: int
    preset_class: str             # entr | exit | emph | path | mediacall
    preset_subtype: int = 0
    body: Callable[["_Ctx"], str] = None  # returns behaviour XML
    accel: float = 0.0            # 0..1
    decel: float = 0.0            # 0..1
    repeat: Optional[str] = None  # "indefinite" or a number of repeats
    iterate_ms: Optional[int] = None  # by-letter delay (typewriter)
    letters: int = 0              # used to compute total time of iterate
    auto_reverse: bool = False
    kind: str = ""                # factory name (for the web player export)
    args: dict = field(default_factory=dict)

    def total(self) -> int:
        t = self.dur
        if self.auto_reverse:
            t *= 2
        if self.repeat and self.repeat != "indefinite":
            t = int(t * float(self.repeat))
        if self.iterate_ms and self.letters > 1:
            t += self.iterate_ms * (self.letters - 1)
        return t


class _Ctx:
    """Passed to effect bodies so they can allocate cTn ids and target XML."""

    def __init__(self, ids: Callable[[], int], tgt: str, dur: int):
        self._ids = ids
        self.tgt = tgt
        self.dur = dur

    def id(self) -> int:
        return self._ids()


def _tgt(spid: int, para: Optional[tuple[int, int]] = None) -> str:
    if para is None:
        return f'<p:tgtEl><p:spTgt spid="{spid}"/></p:tgtEl>'
    st, en = para
    return (f'<p:tgtEl><p:spTgt spid="{spid}"><p:txEl><p:pRg st="{st}" end="{en}"/>'
            f'</p:txEl></p:spTgt></p:tgtEl>')


def _set_vis(c: _Ctx, val="visible", delay=0) -> str:
    cond = f'<p:stCondLst><p:cond delay="{delay}"/></p:stCondLst>' if delay else ""
    return (f'<p:set><p:cBhvr><p:cTn id="{c.id()}" dur="1" fill="hold">{cond}</p:cTn>{c.tgt}'
            f'<p:attrNameLst><p:attrName>style.visibility</p:attrName></p:attrNameLst></p:cBhvr>'
            f'<p:to><p:strVal val="{val}"/></p:to></p:set>')


def _filter(c: _Ctx, transition: str, flt: str, dur=None) -> str:
    return (f'<p:animEffect transition="{transition}" filter="{flt}"><p:cBhvr>'
            f'<p:cTn id="{c.id()}" dur="{dur or c.dur}"/>{c.tgt}</p:cBhvr></p:animEffect>')


def _anim(c: _Ctx, attr: str, frm: str, to: str, dur=None) -> str:
    return (f'<p:anim calcmode="lin" valueType="num"><p:cBhvr additive="base">'
            f'<p:cTn id="{c.id()}" dur="{dur or c.dur}" fill="hold"/>{c.tgt}'
            f'<p:attrNameLst><p:attrName>{attr}</p:attrName></p:attrNameLst></p:cBhvr>'
            f'<p:tavLst><p:tav tm="0"><p:val><p:strVal val={quoteattr(frm)}/></p:val></p:tav>'
            f'<p:tav tm="100000"><p:val><p:strVal val={quoteattr(to)}/></p:val></p:tav>'
            f'</p:tavLst></p:anim>')


# ---- entrance -------------------------------------------------------------

def appear(dur=1) -> Effect:
    return Effect(max(1, dur), 1, "entr", 0, lambda c: _set_vis(c))


def typewriter(text_len: int, per_letter_ms=60) -> Effect:
    """Appear, iterated by letter (the classic typewriter build)."""
    e = appear(1)
    e.iterate_ms = per_letter_ms
    e.letters = text_len
    return e


def fade_in(dur=500) -> Effect:
    return Effect(dur, 10, "entr", 0,
                  lambda c: _set_vis(c) + _filter(c, "in", "fade"))


def rise_in(dur=600, dist=0.04) -> Effect:
    """Fade + drift up (ease-out). dist is a fraction of slide height."""
    return Effect(dur, 42, "entr", 0, lambda c: (
        _set_vis(c) + _filter(c, "in", "fade") +
        _anim(c, "ppt_x", "#ppt_x", "#ppt_x") +
        _anim(c, "ppt_y", f"#ppt_y+{dist}", "#ppt_y")), decel=1.0)


def zoom_in(dur=600, frm=0.3) -> Effect:
    return Effect(dur, 53, "entr", 16, lambda c: (
        _set_vis(c) + _filter(c, "in", "fade") +
        _anim(c, "ppt_w", f"#ppt_w*{frm}", "#ppt_w") +
        _anim(c, "ppt_h", f"#ppt_h*{frm}", "#ppt_h")), decel=1.0)


def wipe_in(dur=500, direction="left") -> Effect:
    sub = {"left": 8, "right": 2, "up": 1, "down": 4}[direction]
    return Effect(dur, 22, "entr", sub,
                  lambda c: _set_vis(c) + _filter(c, "in", f"wipe({direction})"))


# ---- exit -----------------------------------------------------------------

def fade_out(dur=400) -> Effect:
    return Effect(dur, 10, "exit", 0, lambda c: (
        _filter(c, "out", "fade") + _set_vis(c, "hidden", delay=c.dur - 1)))


def disappear() -> Effect:
    return Effect(1, 1, "exit", 0, lambda c: _set_vis(c, "hidden"))


def wipe_out(dur=300, direction="right") -> Effect:
    sub = {"left": 8, "right": 2, "up": 1, "down": 4}[direction]
    return Effect(dur, 22, "exit", sub, lambda c: (
        _filter(c, "out", f"wipe({direction})") + _set_vis(c, "hidden", delay=c.dur - 1)))


def fly_out(dur=400, direction="left") -> Effect:
    to_x, to_y = {"left": ("0-#ppt_w/2", "#ppt_y"), "right": ("1+#ppt_w/2", "#ppt_y"),
                  "up": ("#ppt_x", "0-#ppt_h/2"), "down": ("#ppt_x", "1+#ppt_h/2")}[direction]
    sub = {"left": 8, "right": 2, "up": 1, "down": 4}[direction]
    return Effect(dur, 2, "exit", sub, lambda c: (
        _anim(c, "ppt_x", "ppt_x", to_x) + _anim(c, "ppt_y", "ppt_y", to_y) +
        _set_vis(c, "hidden", delay=c.dur - 1)), accel=1.0)


# ---- emphasis / motion ----------------------------------------------------

def scale(dur=600, sx=1.5, sy=1.5) -> Effect:
    return Effect(dur, 6, "emph", 0, lambda c: (
        f'<p:animScale><p:cBhvr><p:cTn id="{c.id()}" dur="{c.dur}" fill="hold"/>{c.tgt}</p:cBhvr>'
        f'<p:by x="{int(sx*100000)}" y="{int(sy*100000)}"/></p:animScale>'))


def fill_color(dur=400, color="FF5A36") -> Effect:
    """Emphasis: change fill colour."""
    return Effect(dur, 1, "emph", 2, lambda c: (
        f'<p:animClr clrSpc="rgb" dir="cw"><p:cBhvr override="childStyle"><p:cTn id="{c.id()}" '
        f'dur="{c.dur}" fill="hold"/>{c.tgt}<p:attrNameLst><p:attrName>fillcolor</p:attrName>'
        f'</p:attrNameLst></p:cBhvr><p:to><a:srgbClr val="{color}"/></p:to></p:animClr>'
        f'<p:set><p:cBhvr><p:cTn id="{c.id()}" dur="{c.dur}" fill="hold"/>{c.tgt}<p:attrNameLst>'
        f'<p:attrName>fill.type</p:attrName></p:attrNameLst></p:cBhvr><p:to><p:strVal val="solid"/>'
        f'</p:to></p:set><p:set><p:cBhvr><p:cTn id="{c.id()}" dur="{c.dur}" fill="hold"/>{c.tgt}'
        f'<p:attrNameLst><p:attrName>fill.on</p:attrName></p:attrNameLst></p:cBhvr><p:to>'
        f'<p:strVal val="true"/></p:to></p:set>'))


def spin(dur=2000, degrees=360) -> Effect:
    return Effect(dur, 8, "emph", 0, lambda c: (
        f'<p:animRot by="{int(degrees*60000)}"><p:cBhvr><p:cTn id="{c.id()}" dur="{c.dur}" fill="hold"/>'
        f'{c.tgt}<p:attrNameLst><p:attrName>r</p:attrName></p:attrNameLst></p:cBhvr></p:animRot>'))


def transparency(dur=500, to=0.5) -> Effect:
    return Effect(dur, 9, "emph", 0, lambda c: (
        f'<p:set><p:cBhvr><p:cTn id="{c.id()}" dur="{c.dur}" fill="hold"/>{c.tgt}'
        f'<p:attrNameLst><p:attrName>style.opacity</p:attrName></p:attrNameLst></p:cBhvr>'
        f'<p:to><p:strVal val="{1-to:.2f}"/></p:to></p:set>'))


def motion(path: str, dur=1000, accel=0.0, decel=0.0, repeat=None, auto_reverse=False) -> Effect:
    """Custom motion path. path uses slide-relative units, e.g. "M 0 0 L 0.1 -0.2 E"
    or cubic "M 0 0 C 0.1 0 0.2 0.1 0.3 0.1 E". Origin = shape's layout position."""
    def body(c):
        return (f'<p:animMotion origin="layout" path={quoteattr(path)} pathEditMode="relative" '
                f'ptsTypes=""><p:cBhvr><p:cTn id="{c.id()}" dur="{c.dur}" fill="hold"/>{c.tgt}'
                f'<p:attrNameLst><p:attrName>ppt_x</p:attrName><p:attrName>ppt_y</p:attrName>'
                f'</p:attrNameLst></p:cBhvr><p:rCtr x="0" y="0"/></p:animMotion>')
    return Effect(dur, 0, "path", 0, body, accel=accel, decel=decel, repeat=repeat,
                  auto_reverse=auto_reverse)


def media_play(dur_ms: int) -> Effect:
    return Effect(dur_ms, 1, "mediacall", 0, lambda c: (
        f'<p:cmd type="call" cmd="playFrom(0.0)"><p:cBhvr><p:cTn id="{c.id()}" dur="{c.dur}" '
        f'fill="hold"/>{c.tgt}</p:cBhvr></p:cmd>'))


# --------------------------------------------------------------------------
# Timeline
# --------------------------------------------------------------------------


@dataclass
class _Item:
    fx: Effect
    spid: int
    trigger: str
    delay: int
    para: Optional[tuple[int, int]] = None


@dataclass
class _Group:
    auto: bool
    subs: list = field(default_factory=list)  # list[list[_Item]]


class Timeline:
    def __init__(self):
        self.groups: list[_Group] = []
        self.media: list[int] = []        # spids of video shapes

    def add(self, fx: Effect, spid: int, trigger="click", delay=0, para=None):
        """trigger: 'click' | 'with' | 'after'. para=(st,end) paragraph range."""
        it = _Item(fx, spid, trigger, delay, para)
        if trigger == "click" or not self.groups:
            self.groups.append(_Group(auto=(trigger != "click")))
            self.groups[-1].subs.append([it])
        elif trigger == "with":
            self.groups[-1].subs[-1].append(it)
        else:  # after
            self.groups[-1].subs.append([it])
        return self

    def export(self) -> list:
        """Plain-data form of the timeline (consumed by the web player)."""
        out = []
        for g in self.groups:
            subs, t = [], 0
            for sub in g.subs:
                subs.append({"start": t, "items": [{
                    "fx": it.fx.kind, "args": it.fx.args, "cls": it.fx.preset_class,
                    "dur": it.fx.dur, "total": it.fx.total(), "spid": it.spid,
                    "delay": it.delay, "para": list(it.para) if it.para else None,
                    "accel": it.fx.accel, "decel": it.fx.decel, "repeat": it.fx.repeat,
                    "autoRev": it.fx.auto_reverse, "iterate": it.fx.iterate_ms} for it in sub]})
                t += self._sub_len(sub)
            out.append({"auto": g.auto, "subs": subs, "len": t})
        return out

    def empty(self) -> bool:
        return not self.groups and not self.media

    def duration(self) -> int:
        """Total duration of the auto-started part (ms)."""
        tot = 0
        for g in self.groups:
            if not g.auto:
                break
            tot += sum(self._sub_len(s) for s in g.subs)
        return tot

    @staticmethod
    def _sub_len(sub) -> int:
        # endless loops (ambient motion) never block the "after previous" chain
        return max([it.delay + it.fx.total() for it in sub if it.fx.repeat != "indefinite"] + [0])

    # ---- XML --------------------------------------------------------------
    def to_xml(self, text_spids=frozenset()) -> str:
        """text_spids: ids of shapes that carry a txBody (needed for <p:bldLst>)."""
        counter = [2]

        def nid():
            counter[0] += 1
            return counter[0]

        groups_xml = []
        builds: dict[int, str] = {}
        for g in self.groups:
            gid = nid()
            if g.auto:
                cond = '<p:cond delay="indefinite"/><p:cond evt="onBegin" delay="0"><p:tn val="2"/></p:cond>'
            else:
                cond = '<p:cond delay="indefinite"/>'
            subs_xml, t = [], 0
            for si, sub in enumerate(g.subs):
                sid = nid()
                effs = []
                for it in sub:
                    node = {"click": "clickEffect", "with": "withEffect",
                            "after": "afterEffect"}[it.trigger]
                    if si == 0 and it is sub[0] and g.auto and it.trigger == "with":
                        node = "withEffect"
                    eid = nid()
                    fx = it.fx
                    attrs = (f'id="{eid}" presetID="{fx.preset_id}" presetClass="{fx.preset_class}" '
                             f'presetSubtype="{fx.preset_subtype}" fill="hold" ')
                    if fx.preset_class != "mediacall":
                        attrs += 'grpId="0" '
                    if fx.accel:
                        attrs += f'accel="{int(fx.accel*100000)}" '
                    if fx.decel:
                        attrs += f'decel="{int(fx.decel*100000)}" '
                    if fx.auto_reverse:
                        attrs += 'autoRev="1" '
                    if fx.repeat:
                        rc = "indefinite" if fx.repeat == "indefinite" else str(int(float(fx.repeat) * 1000))
                        attrs += f'repeatCount="{rc}" '
                    attrs += f'nodeType="{node}"'
                    iterate = (f'<p:iterate type="lt"><p:tmAbs val="{fx.iterate_ms}"/></p:iterate>'
                               if fx.iterate_ms else "")
                    ctx = _Ctx(nid, _tgt(it.spid, it.para), fx.dur)
                    body = fx.body(ctx)
                    effs.append(f'<p:par><p:cTn {attrs}><p:stCondLst><p:cond delay="{it.delay}"/>'
                                f'</p:stCondLst>{iterate}<p:childTnLst>{body}</p:childTnLst></p:cTn></p:par>')
                    if it.spid in text_spids and fx.preset_class != "mediacall":
                        builds[it.spid] = "p" if it.para else builds.get(it.spid, "whole")
                subs_xml.append(f'<p:par><p:cTn id="{sid}" fill="hold"><p:stCondLst><p:cond delay="{t}"/>'
                                f'</p:stCondLst><p:childTnLst>{"".join(effs)}</p:childTnLst></p:cTn></p:par>')
                t += self._sub_len(sub)
            groups_xml.append(f'<p:par><p:cTn id="{gid}" fill="hold"><p:stCondLst>{cond}</p:stCondLst>'
                              f'<p:childTnLst>{"".join(subs_xml)}</p:childTnLst></p:cTn></p:par>')

        main = ""
        if groups_xml:
            main = ('<p:seq concurrent="1" nextAc="seek"><p:cTn id="2" dur="indefinite" nodeType="mainSeq">'
                    f'<p:childTnLst>{"".join(groups_xml)}</p:childTnLst></p:cTn>'
                    '<p:prevCondLst><p:cond evt="onPrev" delay="0"><p:tgtEl><p:sldTgt/></p:tgtEl></p:cond></p:prevCondLst>'
                    '<p:nextCondLst><p:cond evt="onNext" delay="0"><p:tgtEl><p:sldTgt/></p:tgtEl></p:cond></p:nextCondLst>'
                    '</p:seq>')
        media = "".join(
            f'<p:video><p:cMediaNode vol="80000"><p:cTn id="{nid()}" fill="hold"><p:stCondLst>'
            f'<p:cond delay="indefinite"/></p:stCondLst></p:cTn><p:tgtEl><p:spTgt spid="{sp}"/></p:tgtEl>'
            f'</p:cMediaNode></p:video>' for sp in self.media)
        bld = "".join(
            (f'<p:bldP spid="{sp}" grpId="0" build="p"/>' if b == "p" else
             f'<p:bldP spid="{sp}" grpId="0" animBg="1"/>') for sp, b in builds.items())
        bld = f"<p:bldLst>{bld}</p:bldLst>" if bld else ""
        return (f'<p:timing><p:tnLst><p:par><p:cTn id="1" dur="indefinite" restart="never" nodeType="tmRoot">'
                f'<p:childTnLst>{main}{media}</p:childTnLst></p:cTn></p:par></p:tnLst>{bld}</p:timing>')


# --------------------------------------------------------------------------
# record factory name + arguments on every Effect (for exports)
# --------------------------------------------------------------------------
import functools as _ft
import inspect as _insp


def _recorded(fn):
    sig = _insp.signature(fn)

    @_ft.wraps(fn)
    def wrap(*a, **k):
        e = fn(*a, **k)
        b = sig.bind(*a, **k)
        b.apply_defaults()
        e.kind, e.args = fn.__name__, dict(b.arguments)
        return e
    return wrap


for _n in ("appear", "typewriter", "fade_in", "rise_in", "zoom_in", "wipe_in", "fade_out",
           "disappear", "wipe_out", "fly_out", "scale", "fill_color", "spin", "transparency",
           "motion", "media_play"):
    globals()[_n] = _recorded(globals()[_n])
