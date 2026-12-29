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


def main() -> None:
    pygame.display.init()
    screen = pygame.display.set_mode((480, 270))
    peak = pygame.surfarray.array3d(shafts._shaft(160)).max()
    assert 11 not in shafts._OPENINGS
    for chapter, (tone, style, *bands) in shafts._OPENINGS.items():
        rows = import_module(f"src.world.rooms.chapter{chapter:02}").LEVEL.terrain_rows
        assert pygame.surfarray.array3d(shafts._shaft(160, tone, style)).max() < peak
        for top, floor, columns in bands:
            for x in columns:
                assert rows[top-1][x] == rows[floor][x] == "#", (chapter, x)
                assert all(row[x] == "." for row in rows[top:floor]), (chapter, x)
        for budget in (0, 1, 4):
            assert 0 <= shafts.draw_decor(screen, (0, 0), chapter, 60, budget) <= budget
    print("OK Tavan, zemin, parlaklık ve zerre sınırı")


if __name__ == "__main__":
    main()
