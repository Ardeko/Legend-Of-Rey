"""Dusman altini (docs/ekonomi-uretim.md §1) - 11.12.2026.

`GOLD_ENEMY_MIN/MAX` tanimliydi, hicbir dusman altin dusurmuyordu: dovus
ekonomik olarak bos bir eylemdi. Olculen:

  1. `split_value` toplami koruyor.
  2. Sikkeler sacildiktan sonra kisa bir sure ASILI kaliyor (toplanmiyor),
     sonra oyuncuya akiyor ve **tamami** toplanmis oluyor.
  3. Olen normal dusman 3-8 x combo carpani altin veriyor; altin kayda,
     bolum kazancina ve HUD'a ayni kapidan (`award_gold`) giriyor.
  4. Combo carpani uygulanıyor (yuksek combo -> x2).
  5. Cagrilmis dusman (boss/komutan cagirdigi) altin VERMIYOR - uzun
     bir boss kavgasi altin ciftligi olmasin.
  6. Boss/mini-boss sikke sacmiyor (onlarin odulu bolumde yazili).

Calistir:
    python tests/test_enemy_gold.py
"""
from __future__ import annotations

import os
import random
import sys
import tempfile
from pathlib import Path

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
os.environ.setdefault("SDL_AUDIODRIVER", "dummy")

# **Oyuncunun kaydina DOKUNMA** (`DEVIR.md` §0.6). `src`'den ONCE.
os.environ["LORE_SAVE_DIR"] = tempfile.mkdtemp(prefix="lore_gold_")

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

import pygame  # noqa: E402,F401

from src.config import (  # noqa: E402
    COIN_HOME_DELAY, COMBO_GOLD_MULTIPLIER_HIGH, COMBO_THRESHOLD_HIGH,
    GOLD_ENEMY_MAX, GOLD_ENEMY_MIN,
)
from src.core.game import Game  # noqa: E402
from src.entities.boss import Boss  # noqa: E402
from src.entities.enemies.shambler import Shambler  # noqa: E402
from src.scenes.chapter02 import Chapter02Scene  # noqa: E402
from src.systems.save import SaveData, write_save  # noqa: E402
from src.world.coins import CoinField, split_value  # noqa: E402

failures: list[str] = []


def check(condition: bool, label: str, detail: str = "") -> None:
    print(("OK " if condition else "!! ") + label
          + (f"  ({detail})" if detail else ""))
    if not condition:
        failures.append(label)


def make(game: Game) -> Chapter02Scene:
    write_save(SaveData(chapter=2, gold=0))
    game.scenes.set_root(Chapter02Scene, transition=False, character="rey")
    game.scenes._flush()
    scene = game.scenes.current
    scene.save_data.gold = 0
    scene.earned_gold = 0
    return scene


def step(game: Game, scene, count: int = 1) -> None:
    for _ in range(count):
        game.input.begin_frame()
        game.input.end_frame()
        scene.update()


def kill_near(scene, enemy) -> None:
    """Dusmani oyuncunun yanina koyup oldurur."""
    body = scene.player.body
    enemy.body.x = body.x + 20
    enemy.body.y = body.bottom - enemy.body.height
    scene.enemies.append(enemy)
    enemy.health = 0
    enemy.die()


def main() -> int:
    # --- 1. Bolme ---------------------------------------------------------
    print("--- bolme ---")
    for amount, pieces in ((7, 3), (3, 5), (16, 5), (1, 1)):
        parts = split_value(amount, pieces)
        check(sum(parts) == amount and max(parts) - min(parts) <= 1,
              f"split_value({amount}, {pieces}) toplami koruyor", str(parts))

    # --- 2. Alan: asili kal, sonra ak, hepsi toplanir --------------------
    print("\n--- sikke alani ---")
    field = CoinField(random.Random(4))
    field.spill(100.0, 100.0, 7)
    check(len(field.coins) >= 2, "birden fazla sikke sacildi",
          str(len(field.coins)))
    got: list[int] = []
    for _ in range(COIN_HOME_DELAY - 1):
        field.update((100.0, 100.0), got.append)
    check(not got, "miknatis gecikmesinden once TOPLANMIYOR",
          "oyuncunun ustunde bile - sikke once gorunmeli")
    for _ in range(240):
        field.update((160.0, 80.0), got.append)
    check(sum(got) == 7 and not field.coins,
          "sonra oyuncuya akiyor ve TAMAMI toplaniyor", f"{sum(got)}/7")

    # --- 3. Sahne: olen dusman altin veriyor ----------------------------
    print("\n--- sahnede ---")
    game = Game()
    scene = make(game)
    step(game, scene)
    scene.player.combo.reset()
    kill_near(scene, Shambler(scene, 0, 0))
    check(scene.coins.coins, "olen dusmandan sikke sacildi",
          str(len(scene.coins.coins)))
    step(game, scene, 200)
    gold = scene.save_data.gold
    check(GOLD_ENEMY_MIN <= gold <= GOLD_ENEMY_MAX,
          f"normal dusman {GOLD_ENEMY_MIN}-{GOLD_ENEMY_MAX} altin", str(gold))
    check(scene.earned_gold == gold, "bolum kazanci ayni sayi",
          f"{scene.earned_gold} == {gold}")

    # --- 4. Combo carpani ------------------------------------------------
    print("\n--- combo carpani ---")
    scene = make(game)
    step(game, scene)
    scene.player.combo.count = COMBO_THRESHOLD_HIGH
    scene.player.combo.frames_since_hit = 0
    scene._loot_rng = random.Random(1)
    kill_near(scene, Shambler(scene, 0, 0))
    step(game, scene, 200)
    high = scene.save_data.gold
    check(GOLD_ENEMY_MIN * COMBO_GOLD_MULTIPLIER_HIGH <= high
          <= GOLD_ENEMY_MAX * COMBO_GOLD_MULTIPLIER_HIGH,
          f"yuksek combo x{COMBO_GOLD_MULTIPLIER_HIGH}", str(high))

    # --- 5. Cagrilmis dusman ----------------------------------------------
    print("\n--- cagrilmis dusman ---")
    scene = make(game)
    step(game, scene)
    minion = Shambler(scene, 0, 0)
    minion.drops_gold = False
    kill_near(scene, minion)
    step(game, scene, 200)
    check(scene.save_data.gold == 0 and not scene.coins.coins,
          "cagrilmis dusman altin VERMIYOR", str(scene.save_data.gold))

    from src.entities.enemies.commander import Commander
    import inspect
    source = inspect.getsource(Commander)
    check("summon_minion" in source,
          "Komutan cagirdigini `summon_minion` ile ekliyor")

    # --- 6. Boss sikke sacmiyor -----------------------------------------
    print("\n--- boss ---")
    scene = make(game)
    step(game, scene)
    boss_like = Shambler(scene, 0, 0)
    check(not isinstance(boss_like, Boss), "kontrol: Shambler boss degil")
    from src.entities.enemies.bloated_one import BloatedOne
    boss = BloatedOne(scene, scene.player.body.x + 40,
                      scene.player.body.bottom)
    kill_near(scene, boss)
    check(not scene.coins.coins, "boss/mini-boss sikke SACMIYOR",
          "odulu bolum kodunda")

    print("\n=== SONUC ===")
    if failures:
        print(f"{len(failures)} BASARISIZ:")
        for item in failures:
            print("  - " + item)
        return 1
    print("Dovusmek artik altin kazandiriyor - belgedeki gibi.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
