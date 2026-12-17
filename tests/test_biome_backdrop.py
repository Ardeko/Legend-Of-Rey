"""Bolum kimlik fonlari - yeralti bolumlerinin hepsi (11-16.12.2026).

Denetim: uc bolum ayni fonu gosteriyordu (kemer + lav catlagi + dag
silueti). Simdi her biri `assets/backdrops/` altinda kendi resmine sahip.
Olculen:

  1. Her kimlik fonu var, 270 piksel yuksek, paketin icinde.
  2. **Palet:** tek piksel bile paletin disinda degil (CLAUDE.md 6).
  3. **Oyunun arkasinda kaliyor:** tile (`stone_dark`) kadar parlak piksel
     orani dusuk - duvar oynanan seyle yarismiyor.
  4. **Yatayda dikissiz:** son sutundan ilk sutuna gecis, resmin icindeki
     olagan sutun farkindan buyuk degil.
  5. Bolum gercekten o fonu ciziyor (prosedurel fondan farkli kare) ve
     fonu olmayan bolum eskisi gibi.

Calistir:
    python tests/test_biome_backdrop.py
"""
from __future__ import annotations

import os
import sys
import tempfile
from pathlib import Path

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
os.environ.setdefault("SDL_AUDIODRIVER", "dummy")
os.environ["LORE_SAVE_DIR"] = tempfile.mkdtemp(prefix="lore_biome_")

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

import numpy as np  # noqa: E402
import pygame  # noqa: E402

pygame.display.init()
pygame.display.set_mode((1, 1))

from src.art import palette  # noqa: E402
from src.world import cave_backdrop  # noqa: E402

failures: list[str] = []
TILE_LUMA = 0.30 * 58 + 0.59 * 64 + 0.11 * 84       # stone_dark
MAX_BRIGHT_SHARE = 0.06


def check(condition: bool, label: str, detail: str = "") -> None:
    print(("OK " if condition else "!! ") + label
          + (f"  ({detail})" if detail else ""))
    if not condition:
        failures.append(label)


def rgb_of(surface: pygame.Surface) -> np.ndarray:
    return np.transpose(pygame.surfarray.array3d(surface), (1, 0, 2)).astype(
        np.int32)


def main() -> int:
    allowed = {tuple(palette.color(name)) for name in palette.ORDERED_NAMES}
    spec = (ROOT / "Legend of Rey.spec").read_text(encoding="utf-8")
    check("('assets/backdrops', 'assets/backdrops')" in spec,
          "kimlik fonlari pakete giriyor")

    for chapter, name in cave_backdrop.BIOME_PLATES.items():
        print(f"\n--- B{chapter}: {name} ---")
        path = cave_backdrop.BACKDROP_DIR / f"{name}.png"
        check(path.exists(), "dosya var", str(path.name))
        if not path.exists():
            continue
        plate = cave_backdrop.plate_for(chapter)
        tall = plate is not None and plate.get_height() > 270
        check(plate is not None and (plate.get_height() == 270 or tall)
              and plate.get_width() >= 480,
              "ekran boyu (270) ya da kule fonu (uzun, 480 genis)",
              str(plate.get_size() if plate else None))
        if plate is None:
            continue
        rgb = rgb_of(plate)
        colours = {tuple(c) for c in np.unique(rgb.reshape(-1, 3), axis=0)}
        check(colours <= allowed, "tum pikseller palette",
              f"{len(colours - allowed)} yabanci renk")
        luma = rgb @ np.array([30, 59, 11]) / 100.0
        share = float((luma >= TILE_LUMA).mean())
        check(share <= MAX_BRIGHT_SHARE,
              f"tile kadar parlak piksel <= %{MAX_BRIGHT_SHARE * 100:.0f}",
              f"%{share * 100:.1f}")
        inner = np.abs(np.diff(rgb, axis=1)).sum(axis=2).mean()
        seam = np.abs(rgb[:, 0] - rgb[:, -1]).sum(axis=1).mean()
        check(seam <= inner * 2.0, "yatayda dikissiz",
              f"dikis {seam:.1f} / ic {inner:.1f}")
        if tall:
            inner_v = np.abs(np.diff(rgb, axis=0)).sum(axis=2).mean()
            seam_v = np.abs(rgb[0] - rgb[-1]).sum(axis=1).mean()
            check(seam_v <= inner_v * 2.0, "dikeyde dikissiz (kule)",
                  f"dikis {seam_v:.1f} / ic {inner_v:.1f}")

    print("\n--- cizim ---")
    canvas_plate = pygame.Surface((480, 270))
    canvas_proc = pygame.Surface((480, 270))
    cave_backdrop.draw(canvas_plate, (300, 0), 0, 0.6, chapter=11)
    cave_backdrop.draw(canvas_proc, (300, 0), 0, 0.6, chapter=0)
    differs = (rgb_of(canvas_plate) != rgb_of(canvas_proc)).any(axis=2).mean()
    check(differs > 0.3, "B11 kendi fonunu ciziyor (prosedurelden farkli)",
          f"%{differs * 100:.0f} piksel farkli")
    # Fonu olmayan bolum: B1 yuzeyde baslar, yeralti fonu hic eslenmez.
    bare = next(n for n in range(1, 19) if n not in cave_backdrop.BIOME_PLATES)
    cave_backdrop.draw(canvas_proc, (300, 0), 0, 0.6, chapter=bare)
    again = pygame.Surface((480, 270))
    cave_backdrop.draw(again, (300, 0), 0, 0.6)
    check((rgb_of(again) == rgb_of(canvas_proc)).all(),
          f"fonu olmayan bolum (B{bare}) eskisi gibi")

    print("\n=== SONUC ===")
    if failures:
        print(f"{len(failures)} BASARISIZ:")
        for item in failures:
            print("  - " + item)
        return 1
    print(f"{len(cave_backdrop.BIOME_PLATES)} bolumun kendi yuzu var - "
          "palette, karanlikta, dikissiz.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
