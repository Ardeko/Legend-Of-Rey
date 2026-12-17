"""Olumde dusen altin + yeniden doganlar altin vermez (gdd §5) - 16.12.2026.

Arda: *"yeniden doganlar altin dusurmesin"*. Olculen:

  1. `split_death_gold`: %30 duser (yukari yuvarlanir), toplam korunur.
  2. Olunce altinin %70'i KALIR ve olumu atlatir (eskiden kayit diskten
     okununca son yazimdan beri kazanilan her sey gidiyordu).
  3. %30 son ayakta durulan yerde yigin olarak bekler; dokununca altin
     sikke sikke geri akar ve **kazanc sayilmaz** (bolum ozeti sismez).
  4. Yeniden dogan dusman (ayni tur + dogum noktasi) altin SACMAZ;
     ilk denemede olmemis bir dusman sacar.
  5. Acilmis sandik olumden sonra bos ve acik dogar.
  6. Boss altini bolum basina bir kez (`award_gold_once`).
  7. Alinmadan yeniden olunurse eski yigin kaybolur, yenisi kalir.

Calistir:
    python tests/test_death_gold.py
"""
from __future__ import annotations

import os
import sys
import tempfile
from pathlib import Path

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
os.environ.setdefault("SDL_AUDIODRIVER", "dummy")

# **Oyuncunun kaydina DOKUNMA** (`DEVIR.md` §0.6). `src`'den ONCE.
os.environ["LORE_SAVE_DIR"] = tempfile.mkdtemp(prefix="lore_deathgold_")

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

import pygame  # noqa: E402,F401

from src.core.game import Game  # noqa: E402
from src.entities.enemies.shambler import Shambler  # noqa: E402
from src.scenes.chapter02 import Chapter02Scene  # noqa: E402
from src.systems.save import SaveData, write_save  # noqa: E402
from src.world.gold_cache import split_death_gold  # noqa: E402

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
    """Verilen dogum noktasinda bir Shambler oldurur; sacilan altin."""
    enemy = Shambler(scene, x, y)
    body = scene.player.body
    enemy.body.x = body.x + 20
    enemy.body.y = body.bottom - enemy.body.height
    scene.enemies.append(enemy)
    before = scene.coins.pending_value
    enemy.health = 0
    enemy.die()
    return scene.coins.pending_value - before


def die(scene) -> None:
    scene.player.dead = True
    scene.on_player_died(scene.player)


def main() -> int:
    print("--- bolme ---")
    for gold, expect in ((100, (70, 30)), (1, (0, 1)), (0, (0, 0)),
                         (33, (23, 10))):
        got = split_death_gold(gold)
        check(got == expect and sum(got) == gold,
              f"split_death_gold({gold}) = {expect}", str(got))

    game = Game()
    write_save(SaveData(chapter=2, gold=0))
    game.scenes.set_root(Chapter02Scene, transition=False, character="rey")
    game.scenes._flush()
    scene = game.scenes.current
    step(game, scene, 30)
    scene.player.combo.reset()

    print("\n--- ilk deneme ---")
    first = kill(scene, 400, 100)
    check(first > 0, "ilk denemede dusman altin sacti", str(first))
    step(game, scene, 200)
    scene.save_data.gold = 100           # sandik/dukkan sonrasi gibi
    chest = scene.chests[0] if scene.chests else None
    if chest is not None:
        chest.opened = True               # sandik acildi (altini verildi)
    earned_before = scene.earned_gold
    stand = scene._last_ground
    check(stand is not None, "son ayakta durulan yer izleniyor", str(stand))
    die(scene)
    check(scene.save_data.gold == 70, "olunce %70 kaliyor",
          str(scene.save_data.gold))
    cache = scene.gold_cache
    check(cache is not None and cache.amount == 30,
          "%30 yerde yigin", f"{cache.amount if cache else None}")
    if cache is not None and stand is not None:
        check((cache.x, cache.feet_y) == stand,
              "yigin SON AYAKTA DURULAN yerde (cukurda degil)")

    print("\n--- yeniden dogus ---")
    scene.restart()
    check(scene.save_data.gold == 70, "kalan altin olumu atlatti",
          f"diskte 0, bellekte {scene.save_data.gold}")
    check(scene.gold_cache is not None, "yigin olumu atlatti")
    again = kill(scene, 400, 100)
    check(again == 0, "YENIDEN DOGAN dusman altin sacmiyor", str(again))
    fresh = kill(scene, 520, 100)
    check(fresh > 0, "ilk kez olen dusman hala saciyor", str(fresh))
    if chest is not None:
        reborn = [c for c in scene.chests
                  if (int(c.x), int(c.feet_y)) == (int(chest.x), int(chest.feet_y))]
        check(bool(reborn) and reborn[0].gold == 0,
              "acilmis sandik bos dogdu",
              f"altin {reborn[0].gold if reborn else '-'}")
    else:
        print("-- bu bolumde sandik yok, sandik adimi atlandi")

    print("\n--- yigini geri al ---")
    # Taze sikkeleri hemen cuzdana al (yigina dokunmadan once olcmek icin).
    scene.award_gold(scene.coins.pending_value)
    scene.coins.clear()
    gold_before = scene.save_data.gold
    earned_before = scene.earned_gold
    cache = scene.gold_cache
    body = scene.player.body
    body.x = cache.x - body.width / 2
    body.y = cache.feet_y - body.height
    step(game, scene, 240)
    check(scene.gold_cache is None, "yigina dokununca alindi")
    check(scene.save_data.gold == gold_before + 30, "30 altin geri geldi",
          f"{gold_before} -> {scene.save_data.gold}")
    check(scene.earned_gold == earned_before,
          "geri alinan altin KAZANC sayilmiyor (ozet sismez)",
          f"{earned_before} -> {scene.earned_gold}")

    print("\n--- tek seferlik odul ---")
    check(scene.award_gold_once("boss", 10), "boss altini ilk kez verildi")
    scene.restart()
    check(not scene.award_gold_once("boss", 10),
          "boss ikinci kez yenilince altin YOK (olumden sonra bile)")

    print("\n--- ust uste olum ---")
    scene.save_data.gold = 50
    step(game, scene, 5)
    die(scene)
    first_cache = scene.gold_cache       # 50 -> 35 kalir, 15 yerde
    scene.restart()
    first_cache.x += 400                  # yigina hic ulasilmadi
    step(game, scene, 5)
    die(scene)                            # 35 -> 24 kalir, 11 yerde
    check(scene.save_data.gold == 24 and scene.gold_cache is not None
          and scene.gold_cache.amount == 11,
          "eski yigin (15) kayboldu, yenisi (11) kaldi",
          f"altin {scene.save_data.gold}, yigin "
          f"{scene.gold_cache.amount if scene.gold_cache else '-'}")

    print("\n=== SONUC ===")
    if failures:
        print(f"{len(failures)} BASARISIZ:")
        for label in failures:
            print("  -", label)
        return 1
    print("Olum altini: %30 yerde, %70 tasiniyor, yeniden doganlar bos.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
