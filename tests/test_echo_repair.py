"""Yanki onarimi - gezgin bekcinin tabaginda (docs/ekonomi-uretim.md §1).

Belgede "Yanki onarimi (acil) 120" vardi, tezgahta yoktu. Olculen:

  1. Rey'in tabaginda var, Ardo'nunkinde YOK (Yanki'si yok).
  2. BULANIK kademede 120 altina bir kademe geri; kayda da yaziliyor.
  3. BERRAK kademede para ALINMIYOR (dolu kademeye satis yok).
  4. Altin yetmezse kademe de altin da degismiyor.

Calistir:
    python tests/test_echo_repair.py
"""
from __future__ import annotations

import os
import sys
import tempfile
from pathlib import Path

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
os.environ.setdefault("SDL_AUDIODRIVER", "dummy")

# **Oyuncunun kaydina DOKUNMA** (`DEVIR.md` §0.6). `src`'den ONCE.
os.environ["LORE_SAVE_DIR"] = tempfile.mkdtemp(prefix="lore_repair_")

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

import pygame  # noqa: E402,F401

from src.config import (  # noqa: E402
    ECHO_REPAIR_PRICE, ECHO_TIER_CLEAR, ECHO_TIER_MURKY,
)
from src.core.game import Game  # noqa: E402
from src.scenes.chapter02 import Chapter02Scene  # noqa: E402
from src.systems import merchant  # noqa: E402
from src.systems.save import SaveData, write_save  # noqa: E402

failures: list[str] = []


def check(condition: bool, label: str, detail: str = "") -> None:
    print(("OK " if condition else "!! ") + label
          + (f"  ({detail})" if detail else ""))
    if not condition:
        failures.append(label)


def make(game: Game, character: str, tier: int, gold: int):
    write_save(SaveData(chapter=2))
    game.scenes.set_root(Chapter02Scene, transition=False, character=character)
    game.scenes._flush()
    scene = game.scenes.current
    scene.save_data.gold = gold
    scene.save_data.echo_tier = tier
    if scene.echo is not None:
        scene.echo.tier = tier
    return scene


def main() -> int:
    game = Game()

    print("--- tabak ---")
    rey = make(game, "rey", ECHO_TIER_MURKY, 500)
    ardo = make(game, "ardo", ECHO_TIER_MURKY, 500)
    check(merchant.ECHO_REPAIR_OFFER in merchant.offers_for(rey),
          "Rey'in tabaginda Yanki onarimi var")
    check(merchant.ECHO_REPAIR_OFFER not in merchant.offers_for(ardo),
          "Ardo'nun tabaginda YOK (Yanki'si yok)")
    check(merchant.ECHO_REPAIR_OFFER.cost == ECHO_REPAIR_PRICE == 120,
          "fiyat belgedeki gibi 120")

    print("\n--- satin alma ---")
    scene = make(game, "rey", ECHO_TIER_MURKY, 500)
    ok = merchant.buy(scene, merchant.ECHO_REPAIR_OFFER)
    check(ok and scene.echo.tier == ECHO_TIER_CLEAR,
          "BULANIK -> BERRAK", f"kademe {scene.echo.tier}")
    check(scene.save_data.gold == 500 - ECHO_REPAIR_PRICE, "120 altin dustu",
          str(scene.save_data.gold))
    check(scene.save_data.echo_tier == ECHO_TIER_CLEAR, "kayda da yazildi")

    ok = merchant.buy(scene, merchant.ECHO_REPAIR_OFFER)
    check(not ok and scene.save_data.gold == 500 - ECHO_REPAIR_PRICE,
          "BERRAK kademede para ALINMIYOR")

    scene = make(game, "rey", ECHO_TIER_MURKY, ECHO_REPAIR_PRICE - 1)
    ok = merchant.buy(scene, merchant.ECHO_REPAIR_OFFER)
    check(not ok and scene.echo.tier == ECHO_TIER_MURKY
          and scene.save_data.gold == ECHO_REPAIR_PRICE - 1,
          "altin yetmezse hicbir sey degismiyor")

    print("\n=== SONUC ===")
    if failures:
        print(f"{len(failures)} BASARISIZ:")
        for item in failures:
            print("  - " + item)
        return 1
    print("Yanki onarimi tezgahta - belgedeki fiyatla, yalniz Rey'e.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
