"""Shared brand art: the pixel wave from the team presentation.

The three PNGs in static/ come straight from the Applied AI Lab deck (title-slide wave, and the
two faint content-slide waves), saved as 16-colour PNGs of a few KB each. They are inlined as
data URIs so they work in the component's shadow DOM and need no static-file server.
"""
from base64 import b64encode
from functools import lru_cache
from pathlib import Path

STATIC = Path(__file__).resolve().parent.parent / "static"


@lru_cache(maxsize=None)
def wave(name):
    """name: "hero" (bright, for dark backgrounds and the loading screen), "curve" or "band" (faint)."""
    return "data:image/png;base64," + b64encode((STATIC / f"wave-{name}.png").read_bytes()).decode("ascii")
