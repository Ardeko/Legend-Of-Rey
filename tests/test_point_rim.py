"""Noktasal kenar isigi (G2, docs/plan-gorsel-his.md) - 16.12.2026.

Olculen:
  1. Kaynak sagdaysa SAG kenar, soldaysa SOL kenar aydinlaniyor.
  2. Govdenin ortasindaki kaynak (elde mesale, kolye) kenar isigi vermiyor.
  3. Menzil disi kaynak hicbir sey eklemiyor; en guclu kaynak kazaniyor.
  4. Cizim yalnizca isik tarafindaki piksellere dokunuyor ve ayak
     cizgisinin altini (golge elipsi) aydinlatmiyor.
  5. B2 sahnesi duvar mesalelerini isik listesine koyuyor.

Calistir:
    python tests/test_point_rim.py
"""
from __future__ import annotations

import os
import sys
import tempfile
from pathlib import Path

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
os.environ.setdefault("SDL_AUDIODRIVER", "dummy")
os.environ["LORE_SAVE_DIR"] = tempfile.mkdtemp(prefix="lore_pointrim_")

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

import pygame  # noqa: E402

from src.art import rimlight  # noqa: E402

failures: list[str] = []


def check(condition: bool, label: str, detail: str = "") -> None:
    print(("OK " if condition else "!! ") + label
          + (f"  ({detail})" if detail else ""))
    if not condition:
        failures.append(label)


def lit_columns(surface: pygame.Surface) -> set[int]:
    w, h = surface.get_size()
    return {x for x in range(w) for y in range(h)
            if surface.get_at((x, y))[:3] != (0, 0, 0)}


def main() -> int:
    pygame.init()
    print("--- yon ---")
    right = rimlight.strongest_point([(130.0, 100.0, 120.0, "ember")], 100, 100)
    left = rimlight.strongest_point([(70.0, 100.0, 120.0, "ember")], 100, 100)
    check(right is not None and right[2] == 1, "sagdaki kaynak -> sag kenar")
    check(left is not None and left[2] == -1, "soldaki kaynak -> sol kenar")
    check(rimlight.strongest_point([(101.0, 100.0, 120.0, "ember")], 100, 100)
          is None, "govde ortasindaki kaynak (elde mesale) yok sayiliyor")
    check(rimlight.strongest_point([(400.0, 100.0, 120.0, "ember")], 100, 100)
          is None, "menzil disi kaynak yok")
    both = rimlight.strongest_point([(170.0, 100.0, 120.0, "ember"),
                                     (80.0, 100.0, 120.0, "ember")], 100, 100)
    check(both is not None and both[2] == -1, "yakin (guclu) kaynak kazaniyor")

    print("\n--- cizim ---")
    image = pygame.Surface((10, 12), pygame.SRCALPHA)
    image.fill((40, 40, 40, 255), (3, 0, 4, 10))      # govde 3..6, ayak 10
    image.fill((40, 40, 40, 255), (2, 10, 6, 2))       # golge elipsi
    for side, light_x in ((1, 160.0), (-1, 40.0)):
        canvas = pygame.Surface((10, 12))
        canvas.fill((0, 0, 0))
        rimlight.draw_point(canvas, image, (0, 0),
                            [(light_x, 100.0, 120.0, "ember")], (100.0, 100.0),
                            foot_row=10)
        cols = lit_columns(canvas)
        expect = {6} if side == 1 else {3}
        check(cols == expect, f"yalniz {'sag' if side == 1 else 'sol'} kenar",
              str(sorted(cols)))
        below = any(canvas.get_at((x, y))[:3] != (0, 0, 0)
                    for x in range(10) for y in range(9, 12))
        check(not below, "ayak cizgisinin alti (golge) isik almiyor")

    print("\n--- B2 mesaleleri ---")
    from src.core.game import Game
    from src.scenes.chapter02 import Chapter02Scene
    from src.systems.save import SaveData, write_save
    from src.world.rooms.chapter02 import TORCHES
    game = Game()
    write_save(SaveData(chapter=2))
    game.scenes.set_root(Chapter02Scene, transition=False, character="rey")
    game.scenes._flush()
    scene = game.scenes.current
    lights = scene.point_lights()
    check(len(lights) == sum(1 for t in TORCHES if t[2]),
          "her yanan mesale bir isik", str(len(lights)))
    check(scene.point_lights() is lights, "liste kare basina bir kez")
    game.shutdown()

    print("\n=== SONUC ===")
    if failures:
        print(f"{len(failures)} BASARISIZ:")
        for label in failures:
            print("  -", label)
        return 1
    print("Noktasal kenar isigi: dogru kenar, dogru menzil.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
