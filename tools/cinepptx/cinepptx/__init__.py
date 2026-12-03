"""cinepptx – cinematic, self-contained .pptx generation.

Layers:
  deck.py       raw-OOXML shapes on top of python-pptx (Morph-friendly names, 3D, alpha)
  transition.py transitions with mc:AlternateContent fallbacks (Morph -> Fade, ...)
  anim.py       <p:timing> builder (entrance/exit/emphasis/motion/typewriter/media)
  camera.py     pseudo-3D world + camera projected into Morph keyframes
  video.py      offline-rendered MP4 segments with frame-exact handoff
"""
from .deck import Deck, Slide, Run, Para, Gradient, W, H
from .camera import Cam, Obj, World, project
from . import anim as fx
from .transition import Transition, KINDS

__all__ = ["Deck", "Slide", "Run", "Para", "Gradient", "W", "H", "Cam", "Obj", "World",
           "project", "fx", "Transition", "KINDS"]
