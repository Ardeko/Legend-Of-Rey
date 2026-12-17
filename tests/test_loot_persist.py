"""Ganimet defteri DEVAM ET'i atlatir (Faz 1, 16.12.2026).

Defter (`LootLedger`) yalnizca bellekteydi. Olum `restart`'i onu tasiyordu
ama duraklat > ANA MENU > DEVAM ET sahneyi kayittan kuruyor ve defter bos
geliyordu; altin kayitta kaldigi icin ayni sandik, ayni boss odulu ve
ayni dusmanin altini **ikinci kez** alinabiliyordu. Olculen:

  1. `to_json` / `from_json` gidip donus kayipsiz; bozuk veri bos defter.
  2. Sandik acilinca defter AYNI anda kayit bayragina giriyor.
  3. Kayit diske yazilip DEVAM ET ile bolum yeniden kurulunca:
     - acilmis sandik acik ve bos,
     - boss altini (`award_gold_once`) yeniden verilmiyor,
     - altini alinmis dusman yeniden altin sacmiyor,
     - ilk kez olen dusman hala sacuyor.
  4. Bayrak bolume ozel: baska bolumun defteri karismiyor.

Calistir:
    python tests/test_loot_persist.py
"""
from __future__ import annotations

import os
import sys
import tempfile
from pathlib import Path

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
os.environ.setdefault("SDL_AUDIODRIVER", "dummy")

# **Oyuncunun kaydina DOKUNMA** (`DEVIR.md` §0.6). `src`'den ONCE.
os.environ["LORE_SAVE_DIR"] = tempfile.mkdtemp(prefix="lore_lootpersist_")

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

import pygame  # noqa: E402,F401

from src.core.game import Game  # noqa: E402
from src.entities.enemies.shambler import Shambler  # noqa: E402
from src.scenes.chapter02 import Chapter02Scene  # noqa: E402
from src.systems.save import SaveData, read_save, write_save  # noqa: E402
from src.world.gold_cache import LootLedger, chest_key  # noqa: E402

failures: list[str] = []


def check(condition: bool, label: str, detail: str = "") -> None:
    print(("OK " if condition else "!! ") + label
          + (f"  ({detail})" if detail else ""))
    if not condition:
        failures.append(label)


def step(game: Game, scene, count: int = 1) -> None:
    for _ in range(count):
        game.input.begin_frame()
        game.input.end_frame()
        scene.update()


def kill(scene, x: int, y: int) -> int:
    """Dogum noktasi (x, y) olan bir Shambler oldurur; sacilan altin."""
    enemy = Shambler(scene, x, y)
    body = scene.player.body
    enemy.body.x = body.x + 20
    enemy.body.y = body.bottom - enemy.body.height
    scene.enemies.append(enemy)
    before = scene.coins.pending_value
    enemy.health = 0
    enemy.die()
    return scene.coins.pending_value - before


def enter(game: Game, resume: bool):
    game.scenes.set_root(Chapter02Scene, transition=False, character="rey",
                         resume_save=resume)
    game.scenes._flush()
    scene = game.scenes.current
    step(game, scene, 20)
    return scene


def check_roundtrip() -> None:
    print("--- gidip donus ---")
    ledger = LootLedger()
    ledger._chests.add((120, 208))
    ledger._once.add("boss")
    ledger._claimed[("Shambler", 400, 100)] = 2
    back = LootLedger.from_json(ledger.to_json())
    check(back._chests == ledger._chests and back._once == ledger._once
          and back._claimed == ledger._claimed, "defter kayipsiz donuyor",
          str(back.to_json()))
    for bad in (None, "x", 3, {"chests": [[1]], "enemies": [["a", 1]]}):
        empty = LootLedger.from_json(bad)
        check(not (empty._chests or empty._once or empty._claimed),
              f"bozuk veri bos defter: {bad!r}")


def main() -> int:
    check_roundtrip()

    game = Game()
    write_save(SaveData(chapter=2, gold=0))
    scene = enter(game, resume=False)
    scene.player.combo.reset()

    print("\n--- ilk kosu ---")
    chest = next((c for c in scene.chests if c.gold > 0), None)
    check(chest is not None, "B2'de altinli sandik var")
    key = chest_key(chest)
    scene._open_chest(chest)
    flag = scene.save_data.flags.get("loot:b2", {})
    check(list(key) in flag.get("chests", []),
          "sandik acilinca defter ayni anda kayitta", str(flag))
    check(scene.award_gold_once("boss", 10), "boss altini ilk kez verildi")
    first = kill(scene, 400, 100)
    check(first > 0, "ilk kosuda dusman altin sacti", str(first))
    scene.award_gold(scene.coins.pending_value)   # sikkeler toplandi
    scene.coins.clear()
    gold = scene.save_data.gold
    scene._persist_checkpoint()
    check(write_save(scene.save_data), "duraklat > kaydet")

    print("\n--- DEVAM ET ---")
    data, _ = read_save()
    check(data is not None and data.gold == gold, "altin diskte", str(gold))
    scene = enter(game, resume=True)
    scene.player.combo.reset()
    reborn = [c for c in scene.chests if chest_key(c) == key]
    check(bool(reborn) and reborn[0].opened and reborn[0].gold == 0,
          "acilmis sandik DEVAM ET'ten sonra acik ve bos",
          f"acik={reborn[0].opened if reborn else '-'} "
          f"altin={reborn[0].gold if reborn else '-'}")
    check(not scene.award_gold_once("boss", 10),
          "boss altini DEVAM ET'ten sonra yeniden verilmiyor")
    again = kill(scene, 400, 100)
    check(again == 0, "altini alinmis dusman yeniden sacmiyor", str(again))
    fresh = kill(scene, 520, 100)
    check(fresh > 0, "ilk kez olen dusman hala saciyor", str(fresh))
    check(scene.save_data.gold == gold, "altin ikiye katlanmadi",
          f"{gold} -> {scene.save_data.gold}")

    print("\n--- bolume ozel ---")
    check(set(k for k in scene.save_data.flags if k.startswith("loot:"))
          == {"loot:b2"}, "yalnizca B2 bayragi var",
          str([k for k in scene.save_data.flags if k.startswith("loot:")]))

    print("\n=== SONUC ===")
    if failures:
        print(f"{len(failures)} BASARISIZ:")
        for label in failures:
            print("  -", label)
        return 1
    print("Ganimet defteri DEVAM ET'i atlatiyor.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
