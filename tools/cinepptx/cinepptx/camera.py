"""Pseudo-3D world + camera, rendered as Morph keyframes.

PowerPoint has no scene graph, but Morph interpolates position, size,
rotation, colour/alpha (and, in current builds, 3D rotation) of shapes that
share a name on consecutive slides.  So a camera move = render the same world
from two camera poses onto two slides and let Morph tween between them.

Because every object is projected with its own depth, parallax, dolly-zoom,
fly-throughs and roll all come out of the same projection.  Non-linear paths
are approximated by inserting intermediate keyframes (auto-advanced slides).
"""
from __future__ import annotations

import math
from dataclasses import dataclass, field, replace
from typing import Callable, Optional

from .deck import W, H, Para, Run, Slide


@dataclass
class Cam:
    x: float = 0.0
    y: float = 0.0
    z: float = 0.0
    roll: float = 0.0       # degrees, screen-space rotation
    fov: float = 60.0       # horizontal field of view, degrees
    yaw: float = 0.0        # degrees, small yaw (approximate: shifts by depth)
    pitch: float = 0.0

    @property
    def focal(self) -> float:
        return (W / 2) / math.tan(math.radians(self.fov) / 2)

    def lerp(self, o: "Cam", t: float) -> "Cam":
        f = lambda a, b: a + (b - a) * t
        return Cam(f(self.x, o.x), f(self.y, o.y), f(self.z, o.z), f(self.roll, o.roll),
                   f(self.fov, o.fov), f(self.yaw, o.yaw), f(self.pitch, o.pitch))


@dataclass
class Proj:
    sx: float        # screen centre x (px)
    sy: float
    k: float         # px per world unit at that depth
    depth: float
    visible: bool


def project(cam: Cam, x, y, z) -> Proj:
    dx, dy, dz = x - cam.x, y - cam.y, z - cam.z
    # yaw / pitch (rotate world around camera)
    if cam.yaw:
        a = math.radians(cam.yaw)
        dx, dz = dx * math.cos(a) - dz * math.sin(a), dx * math.sin(a) + dz * math.cos(a)
    if cam.pitch:
        a = math.radians(cam.pitch)
        dy, dz = dy * math.cos(a) - dz * math.sin(a), dy * math.sin(a) + dz * math.cos(a)
    near = 0.35
    vis = dz > near
    d = max(dz, near)
    k = cam.focal / d
    px, py = dx * k, dy * k
    if cam.roll:
        a = math.radians(cam.roll)
        px, py = px * math.cos(a) - py * math.sin(a), px * math.sin(a) + py * math.cos(a)
    return Proj(W / 2 + px, H / 2 + py, k, dz, vis)


# --------------------------------------------------------------------------
# World objects
# --------------------------------------------------------------------------

@dataclass
class Obj:
    """A billboard in world space. Size in world units. kind decides how it is
    drawn; style is passed through to the Slide shape call."""
    name: str
    x: float
    y: float
    z: float
    w: float
    h: float
    kind: str = "shape"                  # shape | picture | card
    style: dict = field(default_factory=dict)
    yaw: float = 0.0                     # world yaw of the panel (deg) -> 3D rotation
    pitch: float = 0.0
    fog: tuple = (40.0, 70.0)            # depth where it starts fading / is gone
    min_px: float = 0.0                  # keep at least this size (stars)
    text: Optional[Callable[[float], object]] = None  # f(px_per_unit) -> TextLike
    alpha: float = 1.0
    rot: float = 0.0                     # in-plane rotation (deg), added to camera roll


def unproject(cam: "Cam", sx: float, sy: float, z: float = 0.0) -> tuple:
    """Screen px -> world (x, y) on the plane at depth z (roll ignored)."""
    k = cam.focal / (z - cam.z)
    return cam.x + (sx - W / 2) / k, cam.y + (sy - H / 2) / k


class World:
    def __init__(self):
        self.objs: list[Obj] = []

    def add(self, o: Obj) -> Obj:
        self.objs.append(o)
        return o

    def get(self, name) -> Obj:
        return next(o for o in self.objs if o.name == name)

    def render(self, slide: Slide, cam: Cam, overrides: Optional[dict] = None,
               hide: Optional[set] = None) -> dict:
        """Project every object and add it to slide (far to near).
        overrides: name -> dict of Obj field overrides for this keyframe.
        Returns name -> Proj."""
        overrides = overrides or {}
        hide = hide or set()
        items = []
        for o in self.objs:
            if o.name in overrides:
                o = replace(o, **overrides[o.name])
            p = project(cam, o.x, o.y, o.z)
            items.append((p.depth, o, p))
        items.sort(key=lambda t: -t[0])
        out = {}
        for depth, o, p in items:
            out[o.name] = p
            w = max(o.w * p.k, o.min_px)
            h = max(o.h * p.k, o.min_px * (o.h / o.w if o.w else 1))
            fog0, fog1 = o.fog
            a = o.alpha * (1 - min(1, max(0, (depth - fog0) / (fog1 - fog0))))
            if not p.visible or o.name in hide:
                a = 0.0
            # objects too close blow up: let them grow (fly-through) but fade out
            if p.visible and depth < 2.5:
                a *= max(0.0, (depth - 0.35) / 2.15)
            x, y = p.sx - w / 2, p.sy - h / 2
            rot = cam.roll + o.rot
            st = dict(o.style)
            rot3d = None
            if o.yaw or o.pitch:
                rot3d = (o.pitch, -o.yaw, 40)
            if o.kind == "picture":
                slide.picture(o.name, st["src"], x, y, w, h, alpha=a, rot=rot)
            else:
                fill = st.get("fill")
                if isinstance(fill, tuple):
                    fill = (fill[0], fill[1] * a)
                elif isinstance(fill, str):
                    fill = (fill, a)
                line = st.get("line")
                if line:
                    line = (line[0], max(0.5, line[1] * p.k / st.get("line_ref_k", p.k)), (line[2] if len(line) > 2 else 1) * a)
                glow = st.get("glow")
                if glow:
                    glow = (glow[0], glow[1] * p.k / st.get("glow_ref_k", p.k), glow[2] * a)
                text = o.text(p.k, a) if o.text else None
                slide.shape(o.name, x, y, w, h, geom=st.get("geom", "rect"), fill=fill,
                            line=line, glow=glow, rot=rot, rot3d=rot3d, text=text,
                            anchor=st.get("anchor", "ctr"),
                            inset=tuple(v * p.k for v in st.get("inset", (0, 0, 0, 0))),
                            adj=st.get("adj"))
        return out
