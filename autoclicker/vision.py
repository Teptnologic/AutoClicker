"""Screenshot decoding and OpenCV template matching."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

import cv2
import numpy as np


@dataclass
class Match:
    name: str
    score: float
    x: int  # center of the matched region
    y: int
    w: int
    h: int


def decode_png(png_bytes: bytes) -> np.ndarray:
    img = cv2.imdecode(np.frombuffer(png_bytes, dtype=np.uint8), cv2.IMREAD_COLOR)
    if img is None:
        raise ValueError("could not decode screenshot PNG")
    return img


class TemplateBank:
    """Loads template PNGs from a directory and matches them against screenshots.

    Templates are cropped screenshots of buttons/banners taken at the SAME
    emulator resolution the bot runs at (default 1080x1920 portrait).
    """

    def __init__(self, template_dir: str | Path):
        self.dir = Path(template_dir)
        self._cache: dict[str, np.ndarray] = {}

    def _load(self, name: str) -> np.ndarray:
        if name not in self._cache:
            path = self.dir / f"{name}.png"
            tpl = cv2.imread(str(path), cv2.IMREAD_COLOR)
            if tpl is None:
                raise FileNotFoundError(f"template not found or unreadable: {path}")
            self._cache[name] = tpl
        return self._cache[name]

    def find(self, screen: np.ndarray, name: str, threshold: float = 0.87) -> Match | None:
        tpl = self._load(name)
        result = cv2.matchTemplate(screen, tpl, cv2.TM_CCOEFF_NORMED)
        _, max_val, _, max_loc = cv2.minMaxLoc(result)
        if max_val < threshold:
            return None
        h, w = tpl.shape[:2]
        return Match(name, float(max_val), max_loc[0] + w // 2, max_loc[1] + h // 2, w, h)

    def find_any(
        self, screen: np.ndarray, names: list[str], threshold: float = 0.87
    ) -> Match | None:
        best: Match | None = None
        for name in names:
            m = self.find(screen, name, threshold)
            if m and (best is None or m.score > best.score):
                best = m
        return best
