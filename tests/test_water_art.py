"""Su çizimi dünya koordinatını, vana geometrisini ve paleti korur."""
from __future__ import annotations

import os
from pathlib import Path
import sys
import tempfile

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
os.environ["LORE_SAVE_DIR"] = tempfile.mkdtemp(prefix="lore_water_art_")
os.environ["SDL_VIDEODRIVER"] = "dummy"
os.environ["SDL_AUDIODRIVER"] = "dummy"

import numpy as np
import pygame

from src.art import palette, tileset
from src.world import water
from src.world.tilemap import EMPTY, TileMap
from tools.quantize import quantize_arrays


def check_palette() -> None:
    """Alfa harmanından önceki tüm renkler ana palete ait olmalı."""
    water.prepare()
    images = [water._layer(i) for i in range(water.PHASES)]
    images.extend(water._crest(i) for i in range(water.PHASES))
    for theme in tileset.THEMES.values():
        images.extend(tileset._wall(theme, i, True, tileset.EDGE_LEFT, 0)
                      for i in range(tileset.WALL_VARIANTS))
    colours: set[tuple[int, int, int]] = set()
    for image in images:
        rgb = pygame.surfarray.array3d(image)
        alpha = pygame.surfarray.array_alpha(image)
        colours.update(map(tuple, np.unique(rgb[alpha > 0], axis=0)))
    pixels = np.array(list(colours), dtype=np.uint8).reshape(1, -1, 3)
    _, _, changed = quantize_arrays(pixels, np.full(pixels.shape[:2], 255, np.uint8))
    assert not changed
    print("OK su atlası ve taşlar palete uygun")


def check_tile_cache() -> None:
    rows = ["." * 60, "B" * 60, "#" * 60]
    tiles = TileMap(rows)
    canvas = pygame.Surface((480, 270)).convert()

    def render(world: TileMap, x: int) -> bytes:
        canvas.fill(palette.color("ink"))
        world.draw(canvas, (x, 0))
        return pygame.image.tobytes(canvas, "RGB")

    render(tiles, 0)
    shifted = render(tiles, 7)
    assert shifted == render(TileMap(rows), 7)
    tiles.break_at(8, 1)
    broken = render(tiles, 7)
    assert broken != shifted
    old = tiles._view_batch
    tileset.clear_cache()
    assert render(tiles, 7) == broken and tiles._view_batch is not old
    print("OK kayan kamera, kırılan duvar ve palet önbelleği")


def check_water() -> None:
    tiles = TileMap(["." * 40] * 4 + [".....#.." + "." * 32])
    state = water.WaterState(64, 32, 120)
    canvas = pygame.Surface((480, 270)).convert()

    def render(x: int) -> np.ndarray:
        canvas.fill(palette.color("ink"))
        water.draw(canvas, (x, 0), state, tiles)
        return pygame.surfarray.array3d(canvas)

    closed = render(0)
    assert np.array_equal(closed[20:440], render(7)[13:433])
    assert state.level == state.target == 64 and state.frame == 0
    tiles.set_tile(5, 4, EMPTY)
    opened = render(0)
    assert np.all(opened[80:96, 63:66, 1].max(axis=1) >= palette.color("echo")[1])
    assert closed[80:96, 63:66, 1].max() < palette.color("echo")[1]
    state.frame += 5
    assert not np.array_equal(opened, render(0))
    state.frame = water.PHASES * 5
    # Kenardaki köpük ve yansımanın kayması ayrı ritimler kullanır.
    assert np.array_equal(opened[16:-16], render(0)[16:-16])
    print("OK savak, kamera kayması ve dalga döngüsü")


if __name__ == "__main__":
    pygame.display.init()
    pygame.display.set_mode((1, 1))
    check_tile_cache()
    check_water()
    check_palette()
