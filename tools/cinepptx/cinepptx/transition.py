"""Slide transitions, always emitted as mc:AlternateContent.

Every transition is written the way PowerPoint itself writes it: a <mc:Choice>
that needs an extension namespace (p14 / p15 / p159) and a <mc:Fallback> made
only of ECMA-376 base transitions.  Old PowerPoint (2010/2013/2016 non-365) and
other viewers read the fallback, so the deck never breaks — it just gets
simpler.
"""
from __future__ import annotations

from dataclasses import dataclass

NS = {
    "p14": "http://schemas.microsoft.com/office/powerpoint/2010/main",
    "p15": "http://schemas.microsoft.com/office/powerpoint/2012/main",
    "p159": "http://schemas.microsoft.com/office/powerpoint/2015/09/main",
}

# kind -> (required ns, choice element xml, fallback element xml)
_BASE = {
    "none": "",
    "fade": "<p:fade/>",
    "cut": "<p:cut/>",
    "flash": '<p:fade thruBlk="1"/>',
    "push-left": '<p:push dir="l"/>',
    "push-up": '<p:push dir="u"/>',
    "wipe": '<p:wipe dir="r"/>',
    "checker": '<p:checker dir="horz"/>',
    "circle": "<p:circle/>",
    "blinds": '<p:blinds dir="vert"/>',
    "bars": '<p:randomBar dir="vert"/>',
    "dissolve": "<p:dissolve/>",
    "wheel": '<p:wheel spokes="1"/>',
    "wheel4": '<p:wheel spokes="4"/>',
    "zoom": '<p:zoom dir="in"/>',
    "diamond": "<p:diamond/>",
    "plus": "<p:plus/>",
    "strips": '<p:strips dir="rd"/>',
    "split": '<p:split orient="vert" dir="out"/>',
}

_EXT = {
    # PowerPoint 2010+
    "ripple": ("p14", '<p14:ripple dir="center"/>', "<p:circle/>"),
    "honeycomb": ("p14", "<p14:honeycomb/>", "<p:dissolve/>"),
    "vortex": ("p14", '<p14:vortex dir="r"/>', "<p:wheel spokes=\"4\"/>"),
    "glitter": ("p14", '<p14:glitter dir="l" pattern="hexagon"/>', "<p:dissolve/>"),
    "shred": ("p14", '<p14:shred pattern="strip" dir="in"/>', '<p:strips dir="rd"/>'),
    "switch": ("p14", '<p14:switch dir="r"/>', '<p:push dir="l"/>'),
    "flythrough": ("p14", '<p14:flythrough dir="in" hasBounce="0"/>', '<p:zoom dir="in"/>'),
    "gallery": ("p14", '<p14:gallery dir="l"/>', '<p:push dir="l"/>'),
    "conveyor": ("p14", '<p14:conveyor dir="l"/>', '<p:push dir="l"/>'),
    "doors": ("p14", '<p14:doors dir="vert"/>', '<p:split orient="vert" dir="out"/>'),
    "window": ("p14", '<p14:window dir="vert"/>', '<p:split orient="vert" dir="out"/>'),
    "prism": ("p14", '<p14:prism dir="l" isContent="1"/>', '<p:push dir="l"/>'),
    "warp": ("p14", '<p14:warp dir="in"/>', '<p:zoom dir="in"/>'),
    # PowerPoint 2013+
    "curtains": ("p15", '<p15:prstTrans prst="curtains"/>', '<p:split orient="vert" dir="out"/>'),
    "fracture": ("p15", '<p15:prstTrans prst="fracture"/>', "<p:dissolve/>"),
    "crush": ("p15", '<p15:prstTrans prst="crush"/>', "<p:fade/>"),
    "origami": ("p15", '<p15:prstTrans prst="origami"/>', "<p:fade/>"),
    "airplane": ("p15", '<p15:prstTrans prst="airplane"/>', "<p:fade/>"),
    "wind": ("p15", '<p15:prstTrans prst="wind"/>', '<p:push dir="l"/>'),
    "prestige": ("p15", '<p15:prstTrans prst="prestige"/>', "<p:fade/>"),
    # PowerPoint 2019 / Microsoft 365
    "morph": ("p159", '<p159:morph option="byObject"/>', "<p:fade/>"),
    "morph-word": ("p159", '<p159:morph option="byWord"/>', "<p:fade/>"),
    "morph-char": ("p159", '<p159:morph option="byChar"/>', "<p:fade/>"),
}


@dataclass
class Transition:
    kind: str = "none"
    dur: int = 700                 # ms
    advance_after: int | None = None  # ms, auto-advance (None = click only)
    advance_on_click: bool = True

    def _attrs(self, with_dur: bool) -> str:
        spd = "fast" if self.dur < 600 else ("med" if self.dur < 900 else "slow")
        a = f'spd="{spd}"'
        if with_dur:
            a += f' p14:dur="{self.dur}"'
        if not self.advance_on_click:
            a += ' advClick="0"'
        if self.advance_after is not None:
            a += f' advTm="{int(self.advance_after)}"'
        return a

    def to_xml(self) -> str:
        if self.kind in _EXT:
            ns, choice, fallback = _EXT[self.kind]
        elif self.kind in _BASE:
            ns, choice, fallback = "p14", _BASE[self.kind], _BASE[self.kind]
        else:
            raise ValueError(f"unknown transition {self.kind!r}")
        decl = f'xmlns:p14="{NS["p14"]}"'
        if ns != "p14":
            decl += f' xmlns:{ns}="{NS[ns]}"'
        return ('<mc:AlternateContent xmlns:mc="http://schemas.openxmlformats.org/markup-compatibility/2006">'
                f'<mc:Choice {decl} Requires="{ns}"><p:transition {self._attrs(True)}>{choice}</p:transition></mc:Choice>'
                f'<mc:Fallback><p:transition {self._attrs(False)}>{fallback}</p:transition></mc:Fallback>'
                '</mc:AlternateContent>')


KINDS = sorted(set(_BASE) | set(_EXT))
