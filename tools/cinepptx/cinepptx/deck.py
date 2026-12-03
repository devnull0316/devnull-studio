"""Deck / Slide builder.

Coordinates are in *canvas px* of a 1920x1080 frame (1px = 6350 EMU on a
13.333in x 7.5in slide), font sizes are in canvas px too (1px = 0.5pt).
Shapes are written as raw OOXML so we control every attribute Morph cares
about: the "!!name" (Morph object identity), xfrm, 3D camera rotation, alpha.
"""
from __future__ import annotations

import copy
import dataclasses
import hashlib
import io
import json
import os
import shutil
from dataclasses import dataclass
from typing import Iterable, Optional, Sequence, Union
from xml.sax.saxutils import escape, quoteattr

from lxml import etree
from pptx import Presentation
from pptx.util import Emu

from .anim import Timeline
from .transition import Transition

W, H = 1920, 1080
EMU = 6350
NSMAP = {
    "a": "http://schemas.openxmlformats.org/drawingml/2006/main",
    "p": "http://schemas.openxmlformats.org/presentationml/2006/main",
    "r": "http://schemas.openxmlformats.org/officeDocument/2006/relationships",
}
_WRAP = ('<w xmlns:a="{a}" xmlns:p="{p}" xmlns:r="{r}">'.format(**NSMAP), "</w>")


def _frag(xml: str) -> list:
    root = etree.fromstring(_WRAP[0] + xml + _WRAP[1])
    return list(root)


def e(px: float) -> int:
    return int(round(px * EMU))


# --------------------------------------------------------------------------
# style helpers
# --------------------------------------------------------------------------

def color_xml(color: str, alpha: float = 1.0) -> str:
    """color: 'RRGGBB'. alpha 0..1."""
    color = color.lstrip("#").upper()
    a = "" if alpha >= 0.999 else f'<a:alpha val="{int(max(0, alpha) * 100000)}"/>'
    return f'<a:srgbClr val="{color}">{a}</a:srgbClr>'


def fill_xml(fill) -> str:
    """fill: None | 'RRGGBB' | ('RRGGBB', alpha) | Gradient"""
    if fill is None:
        return "<a:noFill/>"
    if isinstance(fill, Gradient):
        return fill.xml()
    if isinstance(fill, tuple):
        return f"<a:solidFill>{color_xml(*fill)}</a:solidFill>"
    return f"<a:solidFill>{color_xml(fill)}</a:solidFill>"


@dataclass
class Gradient:
    stops: Sequence[tuple]  # (pos 0..1, 'RRGGBB', alpha?)
    angle: float = 90       # degrees, 90 = top->bottom

    def xml(self) -> str:
        gs = "".join(f'<a:gs pos="{int(s[0]*100000)}">{color_xml(s[1], s[2] if len(s) > 2 else 1)}</a:gs>'
                     for s in self.stops)
        return (f'<a:gradFill rotWithShape="1"><a:gsLst>{gs}</a:gsLst>'
                f'<a:lin ang="{int(self.angle*60000)}" scaled="0"/></a:gradFill>')


def line_xml(line) -> str:
    """line: None | ('RRGGBB', width_px[, alpha[, dash]])"""
    if line is None:
        return "<a:ln><a:noFill/></a:ln>"
    col, w = line[0], line[1]
    alpha = line[2] if len(line) > 2 else 1.0
    dash = f'<a:prstDash val="{line[3]}"/>' if len(line) > 3 and line[3] else ""
    return f'<a:ln w="{e(w)}"><a:solidFill>{color_xml(col, alpha)}</a:solidFill>{dash}</a:ln>'


def glow_xml(glow) -> str:
    """glow: None | ('RRGGBB', radius_px, alpha)"""
    if not glow:
        return ""
    col, rad, alpha = glow
    return f'<a:effectLst><a:glow rad="{e(rad)}">{color_xml(col, alpha)}</a:glow></a:effectLst>'


def scene3d_xml(rot3d) -> str:
    """rot3d: None | (lat_deg, lon_deg[, fov_deg]) – PowerPoint perspective camera.
    lon rotates around the vertical axis (yaw), lat around the horizontal (pitch)."""
    if not rot3d:
        return ""
    lat, lon = rot3d[0] % 360, rot3d[1] % 360
    fov = rot3d[2] if len(rot3d) > 2 else 45
    return (f'<a:scene3d><a:camera prst="perspectiveFront" fov="{int(fov*60000)}">'
            f'<a:rot lat="{int(lat*60000)}" lon="{int(lon*60000)}" rev="0"/></a:camera>'
            f'<a:lightRig rig="flat" dir="t"/></a:scene3d>')


# --------------------------------------------------------------------------
# Text model
# --------------------------------------------------------------------------

@dataclass
class Run:
    text: str
    size: float = 40          # canvas px
    color: str = "FFFFFF"
    bold: bool = False
    font: Optional[str] = None
    alpha: float = 1.0
    spacing: float = 0       # letter spacing in px
    glow: Optional[tuple] = None


@dataclass
class Para:
    runs: Sequence[Run]
    align: str = "l"           # l | ctr | r
    space_before: float = 0    # px
    line: float = 1.0          # line spacing multiple
    bullet: Optional[str] = None


TextLike = Union[str, Run, Para, Sequence[Union[Para, Run]]]


def _plain(v):
    if v is None or isinstance(v, (str, int, float)):
        return v
    if isinstance(v, Gradient):
        return {"grad": [list(x) for x in v.stops], "angle": v.angle}
    if isinstance(v, (tuple, list)):
        return [_plain(x) for x in v]
    return v


def _plain_text(text):
    if text is None:
        return None
    if isinstance(text, (str, Run)):
        paras = [Para([text if isinstance(text, Run) else Run(text)])]
    elif isinstance(text, Para):
        paras = [text]
    else:
        paras = [p if isinstance(p, Para) else Para([p]) for p in text]
    return [{"align": p.align, "sb": p.space_before, "line": p.line, "bullet": p.bullet,
             "runs": [dataclasses.asdict(r) for r in p.runs]} for p in paras]


class Slide:
    def __init__(self, deck: "Deck", sl, bg=None):
        self.deck = deck
        self.sl = sl
        self.tree = sl.shapes._spTree
        self.timeline = Timeline()
        self.transition_: Optional[Transition] = None
        self.names: dict[str, int] = {}
        self.text_spids: set[int] = set()
        self.model: list[dict] = []     # plain-data mirror for the web player
        self.bg = None
        if bg is not None:
            self.background(bg)

    # ---- ids ------------------------------------------------------------
    def _next_id(self) -> int:
        ids = [int(x) for x in self.tree.xpath(".//p:cNvPr/@id")]
        return max(ids + [1]) + 1

    def __getitem__(self, name) -> int:
        return self.names[name]

    # ---- background -----------------------------------------------------
    def background(self, fill):
        cSld = self.sl._element.find("p:cSld", NSMAP)
        old = cSld.find("p:bg", NSMAP)
        if old is not None:
            cSld.remove(old)
        bg = _frag(f'<p:bg><p:bgPr>{fill_xml(fill)}<a:effectLst/></p:bgPr></p:bg>')[0]
        cSld.insert(0, bg)
        self.bg = _plain(fill)

    # ---- generic shape ----------------------------------------------------
    def shape(self, name: str, x, y, w, h, *, geom="rect", fill=None, line=None,
              rot=0.0, rot3d=None, glow=None, text: TextLike = None, anchor="ctr",
              inset=(0, 0, 0, 0), adj: Optional[dict] = None, wrap=True,
              autofit=False, txbox=False, flip_h=False, vert=None) -> int:
        """Add a preset-geometry shape (optionally with text). Returns its id.
        x,y = top-left in canvas px. name: Morph identity (use '!!' prefix to
        force object matching across slides)."""
        sid = self._next_id()
        av = "".join(f'<a:gd name="{k}" fmla="val {int(v)}"/>' for k, v in (adj or {}).items())
        rot_a = f' rot="{int(rot*60000)}"' if rot else ""
        flip = ' flipH="1"' if flip_h else ""
        txb = ' txBox="1"' if txbox else ""
        sp = (f'<p:sp><p:nvSpPr><p:cNvPr id="{sid}" name={quoteattr(name)}/><p:cNvSpPr{txb}/><p:nvPr/></p:nvSpPr>'
              f'<p:spPr><a:xfrm{rot_a}{flip}><a:off x="{e(x)}" y="{e(y)}"/><a:ext cx="{max(1,e(w))}" cy="{max(1,e(h))}"/></a:xfrm>'
              f'<a:prstGeom prst="{geom}"><a:avLst>{av}</a:avLst></a:prstGeom>'
              f'{fill_xml(fill)}{line_xml(line)}{glow_xml(glow)}{scene3d_xml(rot3d)}</p:spPr>'
              f'{self._txbody(text, anchor, inset, wrap, autofit, vert)}</p:sp>')
        self.tree.append(_frag(sp)[0])
        self.names[name] = sid
        self.model.append({"kind": "shape", "id": sid, "name": name, "x": x, "y": y, "w": w, "h": h,
                           "geom": geom, "fill": _plain(fill), "line": _plain(line), "rot": rot,
                           "rot3d": _plain(rot3d), "glow": _plain(glow), "text": _plain_text(text),
                           "anchor": anchor, "inset": list(inset), "adj": adj, "vert": vert,
                           "wrap": wrap})
        if text is not None:
            self.text_spids.add(sid)
        return sid

    def rect(self, name, x, y, w, h, fill=None, **kw):
        return self.shape(name, x, y, w, h, geom="rect", fill=fill, **kw)

    def round_rect(self, name, x, y, w, h, fill=None, radius=0.12, **kw):
        return self.shape(name, x, y, w, h, geom="roundRect", fill=fill,
                          adj={"adj": radius * 100000}, **kw)

    def ellipse(self, name, cx, cy, r, fill=None, **kw):
        return self.shape(name, cx - r, cy - r, 2 * r, 2 * r, geom="ellipse", fill=fill, **kw)

    def text(self, name, x, y, w, h, text: TextLike, anchor="t", **kw):
        kw.setdefault("txbox", True)
        return self.shape(name, x, y, w, h, geom="rect", text=text, anchor=anchor, **kw)

    def picture(self, name, path_or_bytes, x, y, w, h, alpha: float = 1.0, rot=0.0) -> int:
        src = io.BytesIO(path_or_bytes) if isinstance(path_or_bytes, (bytes, bytearray)) else path_or_bytes
        pic = self.sl.shapes.add_picture(src, Emu(e(x)), Emu(e(y)), Emu(max(1, e(w))), Emu(max(1, e(h))))
        pic.name = name
        el = pic._element
        if rot:
            el.spPr.find("a:xfrm", NSMAP).set("rot", str(int(rot * 60000)))
        if alpha < 0.999:
            blip = el.find(".//a:blip", NSMAP)
            blip.append(_frag(f'<a:alphaModFix amt="{int(max(0, alpha)*100000)}"/>')[0])
        self.names[name] = pic.shape_id
        data = path_or_bytes if isinstance(path_or_bytes, (bytes, bytearray)) else open(path_or_bytes, "rb").read()
        self.model.append({"kind": "picture", "id": pic.shape_id, "name": name, "x": x, "y": y, "w": w,
                           "h": h, "alpha": alpha, "rot": rot,
                           "src": self.deck._asset(data, ".jpg" if data[:2] == bytes((0xFF, 0xD8)) else ".png")})
        return pic.shape_id

    def video(self, name, mp4_path, poster_png, x=0, y=0, w=W, h=H) -> int:
        gf = self.sl.shapes.add_movie(mp4_path, Emu(e(x)), Emu(e(y)), Emu(e(w)), Emu(e(h)),
                                      poster_frame_image=poster_png, mime_type="video/mp4")
        gf.name = name
        # python-pptx writes its own click-to-play timing; we rebuild timing later.
        t = self.sl._element.find("p:timing", NSMAP)
        if t is not None:
            self.sl._element.remove(t)
        self.names[name] = gf.shape_id
        self.timeline.media.append(gf.shape_id)
        self.model.append({"kind": "video", "id": gf.shape_id, "name": name, "x": x, "y": y, "w": w,
                           "h": h, "src": self.deck._asset_file(mp4_path),
                           "poster": self.deck._asset(open(poster_png, "rb").read(), ".png")})
        return gf.shape_id

    # ---- text body --------------------------------------------------------
    def _txbody(self, text: TextLike, anchor, inset, wrap, autofit, vert=None) -> str:
        if text is None:
            return ""
        if isinstance(text, (str, Run)):
            paras = [Para([text if isinstance(text, Run) else Run(text)])]
        elif isinstance(text, Para):
            paras = [text]
        else:
            paras = [p if isinstance(p, Para) else Para([p]) for p in text]
        l, t, r, b = inset
        vert_a = f' vert="{vert}"' if vert else ""
        fit = "<a:normAutofit/>" if autofit else "<a:noAutofit/>"
        body = (f'<a:bodyPr wrap="{"square" if wrap else "none"}" lIns="{e(l)}" tIns="{e(t)}" rIns="{e(r)}" '
                f'bIns="{e(b)}" rtlCol="0"{vert_a} anchor="{anchor}">{fit}</a:bodyPr>')
        ps = []
        for p in paras:
            spc = f'<a:spcBef><a:spcPts val="{int(p.space_before*50)}"/></a:spcBef>' if p.space_before else ""
            ln = f'<a:lnSpc><a:spcPct val="{int(p.line*100000)}"/></a:lnSpc>' if p.line != 1.0 else ""
            bu = (f'<a:buFont typeface="Arial"/><a:buChar char={quoteattr(p.bullet)}/>' if p.bullet
                  else "<a:buNone/>")
            indent = ' marL="342900" indent="-342900"' if p.bullet else ""
            runs = "".join(self._run(r) for r in p.runs)
            end_sz = int(p.runs[-1].size * 50) if p.runs else 1800
            ps.append(f'<a:p><a:pPr algn="{p.align}"{indent}>{ln}{spc}{bu}</a:pPr>{runs}'
                      f'<a:endParaRPr lang="ja-JP" sz="{max(100,end_sz)}"/></a:p>')
        return f'<p:txBody>{body}<a:lstStyle/>{"".join(ps)}</p:txBody>'

    def _run(self, r: Run) -> str:
        font = r.font or self.deck.font
        sz = max(100, min(400000, int(round(r.size * 50))))
        spc = f' spc="{int(r.spacing*50)}"' if r.spacing else ""
        glow = glow_xml(r.glow)
        return (f'<a:r><a:rPr lang="ja-JP" altLang="en-US" sz="{sz}" b="{1 if r.bold else 0}"{spc} dirty="0">'
                f'<a:solidFill>{color_xml(r.color, r.alpha)}</a:solidFill>{glow}'
                f'<a:latin typeface={quoteattr(font)}/><a:ea typeface={quoteattr(font)}/>'
                f'<a:cs typeface={quoteattr(font)}/></a:rPr><a:t>{escape(r.text)}</a:t></a:r>')

    # ---- transitions / notes ---------------------------------------------
    def transition(self, kind="none", dur=700, advance_after=None, advance_on_click=True):
        self.transition_ = Transition(kind, dur, advance_after, advance_on_click)
        return self

    def notes(self, text: str):
        self.notes_text = text
        self.sl.notes_slide.notes_text_frame.text = text
        return self

    # ---- finalisation -----------------------------------------------------
    def finalize(self):
        root = self.sl._element
        for tag in ("p:transition", "p:timing"):
            for old in root.findall(tag, NSMAP):
                root.remove(old)
        for old in root.findall("{http://schemas.openxmlformats.org/markup-compatibility/2006}AlternateContent"):
            root.remove(old)
        clr = root.find("p:clrMapOvr", NSMAP)
        idx = list(root).index(clr) + 1 if clr is not None else 1
        if self.transition_ is not None:
            ac = etree.fromstring(
                f'<w xmlns:p="{NSMAP["p"]}">{self.transition_.to_xml()}</w>')[0]
            root.insert(idx, ac)
            idx += 1
        if not self.timeline.empty():
            root.insert(idx, _frag(self.timeline.to_xml(frozenset(self.text_spids)))[0])


class Deck:
    def __init__(self, font="Yu Gothic UI"):
        self.prs = Presentation()
        self.prs.slide_width = Emu(W * EMU)
        self.prs.slide_height = Emu(H * EMU)
        self.font = font
        self.slides: list[Slide] = []
        self.assets: dict[str, object] = {}   # filename -> bytes | source path
        self._blank = self.prs.slide_layouts[6]

    def slide(self, bg="FFFFFF") -> Slide:
        s = Slide(self, self.prs.slides.add_slide(self._blank), bg)
        self.slides.append(s)
        return s

    def _asset(self, data: bytes, ext: str) -> str:
        name = "a_" + hashlib.sha1(data).hexdigest()[:12] + ext
        self.assets[name] = bytes(data)
        return name

    def _asset_file(self, path: str) -> str:
        name = os.path.basename(path)
        self.assets[name] = path
        return name

    def export_web(self, out_dir: str, assets_prefix="media/") -> str:
        """Write deck.json + media/ for the web player (player/index.html)."""
        os.makedirs(os.path.join(out_dir, assets_prefix), exist_ok=True)
        for name, src in self.assets.items():
            dst = os.path.join(out_dir, assets_prefix, name)
            if isinstance(src, bytes):
                open(dst, "wb").write(src)
            else:
                shutil.copyfile(src, dst)
        slides = []
        for s in self.slides:
            t = s.transition_
            slides.append({"bg": s.bg, "shapes": s.model, "timeline": s.timeline.export(),
                           "transition": dataclasses.asdict(t) if t else None,
                           "notes": getattr(s, "notes_text", "")})
        doc = {"w": W, "h": H, "font": self.font, "media": assets_prefix, "slides": slides,
               "scenes": getattr(self, "scenes", [])}
        path = os.path.join(out_dir, "deck.json")
        with open(path, "w", encoding="utf-8") as f:
            json.dump(doc, f, ensure_ascii=False, separators=(",", ":"))
        return path

    def save(self, path):
        for s in self.slides:
            s.finalize()
        # python-pptx's template carries its author's name and a 2013 date: clear them
        import datetime
        cp = self.prs.core_properties
        cp.author = cp.last_modified_by = ""
        cp.comments = ""
        cp.created = cp.modified = datetime.datetime.now(datetime.timezone.utc).replace(microsecond=0, tzinfo=None)
        self.prs.save(path)
