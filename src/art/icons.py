"""Esya ikonlari - AI sayfasindan dilimlenmis 16x16 ve 32x32 PNG'ler.

Uretim `tools/import_sheet.py`: kirp, kucult, 37 renge cek, 1 px kontur.
Yukleme `src/art/imported.py` yolundan gidiyor - renk korlugu remap'i
portre ve panellerle AYNI yerde (ayrissalar sessiz bir erisilebilirlik
acigi olurdu, `imported.py` basligi).

Dosya yoksa `None`: cagiran eski cizimine (dukkanin 9x9 ikonlari) donuyor.
Bir ikonun eksikligi oyunu durdurmamali.

`dimmed()` - alinmis/dolu satirlar icin TAS tonlarina cekilmis kopya.
Renk degil **ton** kaybediyor: siluet ayni kaliyor, yani "bu var ama
artik alinamaz" sekille de okunuyor (`CLAUDE.md` 10).
"""
from __future__ import annotations

from pathlib import Path

import numpy as np
import pygame

from src.art import imported, palette

ICON_DIR = Path(__file__).resolve().parents[2] / "assets" / "icons"
SMALL = 16
LARGE = 32
# Soluk kopyanin rampasi - koyudan aciga, hepsi palet ici.
_DIM_RAMP = ("ink", "stone_darkest", "stone_dark", "stone", "stone_light")

_cache: dict[tuple[str, int, bool], pygame.Surface | None] = {}


def clear_cache() -> None:
    _cache.clear()


def _path(name: str, size: int) -> Path:
    return ICON_DIR / (f"{name}.png" if size == SMALL else f"large/{name}.png")


def icon(name: str, size: int = SMALL, dim: bool = False) -> pygame.Surface | None:
    """`name` ikonu (16 ya da 32). Yoksa `None`."""
    key = (name, size, dim)
    if key in _cache:
        return _cache[key]
    image = imported.load_art(_path(name, size), f"icon:{name}:{size}",
                              expect=(size, size))
    if image is not None and dim:
        image = _dim(image)
    _cache[key] = image
    return image


def has(name: str) -> bool:
    return icon(name) is not None


def _dim(image: pygame.Surface) -> pygame.Surface:
    """Parlakliga gore tas rampasina esle - palet disina cikmadan soluk."""
    result = image.copy()
    rgb = pygame.surfarray.pixels3d(result)
    luma = (rgb[..., 0] * 0.299 + rgb[..., 1] * 0.587 + rgb[..., 2] * 0.114)
    steps = np.clip((luma / 256.0 * len(_DIM_RAMP)).astype(int), 0,
                    len(_DIM_RAMP) - 1)
    for index, name in enumerate(_DIM_RAMP):
        rgb[steps == index] = palette.color(name)
    del rgb
    return result
