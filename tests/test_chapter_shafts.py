"""Dekor ışığının oda sınırları, parlaklığı ve zerre bütçesi."""
from __future__ import annotations

import os
import sys
import tempfile
from importlib import import_module
from pathlib import Path

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
os.environ.setdefault("LORE_SAVE_DIR", tempfile.mkdtemp(prefix="lore_shaft_"))
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import pygame

from src.world import light_shaft as shafts


def _brightness(tone: str, style: str) -> float:
    # Kaynak çizimini ve tozu dışarıda tutarak gövdenin ortasını ölç.
    beam = shafts._shaft(160, tone, style)
    r, g, b, _ = beam.get_at((beam.get_width() // 2, 80))
    return .30*r + .59*g + .11*b


def _floor(style: str, frame: int) -> bytes:
    # Aynı renk, aynı genişlik, toz yok. Yalnızca zeminin silueti.
    image = pygame.Surface((64, 160)).convert()
    image.fill((0, 0, 0))
    shafts.draw(image, (0, 0), 32, 0, 160, frame, style=style, budget=0)
    return (pygame.surfarray.array3d(image)[:, -18:, 0] > 180).tobytes()


def main() -> None:
    pygame.display.init()
    screen = pygame.display.set_mode((480, 270))
    peak = _brightness("bone", "puzzle")
    half = shafts.PULSE_PERIOD // 2
    mark = _floor("puzzle", 0)
    assert any(mark) and mark != _floor("puzzle", half)
    assert mark == _floor("puzzle", shafts.PULSE_PERIOD)
    assert not any(_floor("crack", 0)) and not any(_floor("crack", half))
    assert .85 <= _brightness("stone_light", "sky") / peak <= 1.2
    assert 11 not in shafts._OPENINGS
    for chapter, (tone, style, *bands) in shafts._OPENINGS.items():
        rows = import_module(f"src.world.rooms.chapter{chapter:02}").LEVEL.terrain_rows
        assert .85 <= _brightness(tone, style) / peak <= 1.2, chapter
        for top, floor, columns in bands:
            for x in columns:
                assert rows[top-1][x] == rows[floor][x] == "#", (chapter, x)
                assert all(row[x] == "." for row in rows[top:floor]), (chapter, x)
        for budget in (0, 1, 4):
            assert 0 <= shafts.draw_decor(screen, (0, 0), chapter, 60, budget) <= budget
    print("OK Tavan, zemin, parlaklık, renkten bağımsız nabız ve zerre sınırı")


if __name__ == "__main__":
    main()
