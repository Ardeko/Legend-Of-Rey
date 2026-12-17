"""Bolum dekoru (Faz 6, `src/art/decor.py`) - 16.12.2026.

Olculen:
  1. Her dekor sprite'i palet icinde, <= 32 px, tastan (stone_light) koyu
     ya da esit - karoyla yarismaz.
  2. Sarkan dekor 2 karolik koridorda YOK (oyunun en dar gecidi); yuksek
     tavanda var. Yerdeki kucuk dekor (en fazla 7 px) oyuncunun arkasinda.
  3. Yerlestirme deterministik: ayni karo iki cizimde ayni dekoru verir.
  4. Gercek bolumlerde dekor cikiyor (B6, B13) ve dekorsuz bolumde (B1)
     hic cikmiyor.

Calistir:
    python tests/test_decor.py
"""
from __future__ import annotations

import json
import os
import sys
import tempfile
from pathlib import Path

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
os.environ.setdefault("SDL_AUDIODRIVER", "dummy")
os.environ["LORE_SAVE_DIR"] = tempfile.mkdtemp(prefix="lore_decor_")

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

import numpy as np  # noqa: E402
import pygame  # noqa: E402

pygame.display.init()
pygame.display.set_mode((1, 1))

from src.art import decor  # noqa: E402
from src.world.tilemap import TileMap  # noqa: E402

failures: list[str] = []


def check(condition: bool, label: str, detail: str = "") -> None:
    print(("OK " if condition else "!! ") + label
          + (f"  ({detail})" if detail else ""))
    if not condition:
        failures.append(label)


def palette_rgb() -> dict[tuple[int, int, int], str]:
    data = json.loads((ROOT / "tools" / "palette.json").read_text("utf-8"))
    out = {}
    for name, value in data["colors"].items():
        rgb = value["rgb"] if isinstance(value, dict) else value
        out[tuple(rgb)] = name
    return out


def luma(rgb) -> float:
    return 0.30 * rgb[0] + 0.59 * rgb[1] + 0.11 * rgb[2]


def collected(tilemap: TileMap) -> list:
    props: list = []
    for ty in range(tilemap.height):
        for tx in range(tilemap.width):
            if tilemap.tiles[ty][tx] == 0:
                continue
            tilemap._collect_decor(props, tx, ty, tx * 16, ty * 16)
    return props


def main() -> int:
    print("--- sprite'lar ---")
    colours = palette_rgb()
    limit = luma(next(rgb for rgb, n in colours.items() if n == "stone_light"))
    for kind in (*decor.HANGING, *decor.STANDING):
        for variant in range(3):
            image = decor.sprite(kind, variant)
            arr = pygame.surfarray.array3d(image).reshape(-1, 3)
            alpha = pygame.surfarray.array_alpha(image).reshape(-1)
            used = {tuple(int(c) for c in px) for px in arr[alpha > 0]}
            foreign = [c for c in used if c not in colours]
            bright = [colours[c] for c in used if c in colours and luma(c) > limit]
            check(not foreign and image.get_height() <= 32 and not bright,
                  f"{kind}/{variant} palette, <=32 px, tastan parlak degil",
                  f"{image.get_size()} yabanci {len(foreign)} parlak {bright}")

    print("\n--- okunurluk ---")
    every = decor.DecorSet(hanging=("chain",), standing=("bones",),
                           hang_every=1, stand_every=1)
    corridor = TileMap(["#" * 20, "." * 20, "." * 20, "#" * 20])
    corridor.decor = every
    props = collected(corridor)
    # Sarkan dekor tavan karosunun hemen altinda baslar (y = 16).
    hanging_in_corridor = [p for p in props if p[1][1] == 16]
    check(not hanging_in_corridor and props,
          "2 karolik koridorda SARKAN dekor yok (yerde kemik olabilir)",
          f"sarkan {len(hanging_in_corridor)}, duran {len(props)}")
    hall = TileMap(["#" * 20, *["." * 20] * 6, "#" * 20])
    hall.decor = every
    props = collected(hall)
    check(len(props) >= 20, "yuksek salonda sarkan + duran dekor var",
          f"{len(props)} parca")
    check(all(y + img.get_height() <= 7 * 16 for img, (x, y) in props),
          "dekor salonun zeminine tasmiyor")
    again = collected(hall)
    check([(id(i), p) for i, p in props] == [(id(i), p) for i, p in again],
          "yerlesim deterministik")

    print("\n--- bolumler ---")
    check(decor.set_for(1) is decor.NO_DECOR, "B1 (yuzey) dekorsuz")
    for number in (6, 13):
        spec = decor.set_for(number)
        check(bool(spec.hanging), f"B{number} sarkan dekor tanimli",
              str(spec.hanging))

    print("\n=== SONUC ===")
    if failures:
        print(f"{len(failures)} BASARISIZ:")
        for label in failures:
            print("  -", label)
        return 1
    print("Dekor: palette, koyu, dar gecitte yok, deterministik.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
