"""Bölüm panolarının paleti, kamera dönüşü ve dekor ışıkları."""
from __future__ import annotations

import os
import sys
import tempfile
from pathlib import Path

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
os.environ.setdefault("LORE_SAVE_DIR", tempfile.mkdtemp(prefix="lore_panels_"))
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import pygame

from src.art import chapter_decor, lighting, palette
from src.systems.light import LightState
from tools.imagelib import to_arrays
from tools.quantize import quantize_arrays


def main() -> None:
    pygame.display.init()
    pygame.display.set_mode((1, 1))
    canvas = pygame.Surface((480, 270)).convert()
    for chapter in (2, 3, 4, 6, 7, 8, 9, 10, 11, 13, 14, 15, 16, 17, 18):
        panel = chapter_decor._panel(chapter)
        rgb, alpha = to_arrays(panel.image)
        _, _, changed = quantize_arrays(rgb, alpha)
        assert changed == 0, chapter
        offset = (0, 472) if chapter in (9, 17) else (1640, 0)
        canvas.fill(palette.color("void"))
        chapter_decor.draw(canvas, chapter, offset, 90)
        first = pygame.image.tobytes(canvas, "RGB")
        chapter_decor.clear_cache()
        canvas.fill(palette.color("void"))
        chapter_decor.draw(canvas, chapter, offset, 90)
        assert pygame.image.tobytes(canvas, "RGB") == first, chapter
        if chapter in (3, 13):
            state = LightState()
            canvas.fill(palette.color("bone"))
            lighting.render(canvas, offset, state, chapter=chapter)
            x, y = next((x, y) for x, y, _, _ in chapter_decor.lights(chapter, offset)
                        if 0 <= x < 480 and 0 <= y < 270)
            assert canvas.get_at((x, y)).r > canvas.get_at((x, 0)).r
            assert not list(state.all_sources())
    print("OK 15 bölüm palette ve deterministik. Dekor ışıkları görüşe eklenmedi.")


if __name__ == "__main__":
    main()
