"""Kayit butunlugu - 11.12.2026 denetiminde bulunanlar.

Hepsi "oyun oturum boyunca dogru davraniyor, kayit yanlis" sinifi
(DEVIR 6.26): elle oynayarak fark edilmesi en zor hatalar. Olculen:

  1. **Altin kayda giriyor.** B7-B17 sandik altinini yalniz ozet
     ekranina yaziyordu; HUD ve dukkan B6'dan sonra donuktu.
  2. **Yanki kademesi kalici.** Olum cezasi `restart` kaydi diskten
     yeniden okuyunca geri aliniyordu; kademe hic yazilmiyordu.
  3. **"Yanki cezasi: kapali" gercekten kapali.**
  4. **Olum sayaci artiyor** ve olumu atlatiyor (epilog okuyor).
  5. **Oynanan sure her karede** ve olumu atlatiyor.
  6. **"Alinan hasar" ayari hasari degistiriyor.**

Calistir:
    python tests/test_progress_integrity.py
"""
from __future__ import annotations

import os
import sys
import tempfile
from pathlib import Path

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
os.environ.setdefault("SDL_AUDIODRIVER", "dummy")

# **Oyuncunun kaydina DOKUNMA** (`DEVIR.md` §0.6). `src`'den ONCE.
os.environ["LORE_SAVE_DIR"] = tempfile.mkdtemp(prefix="lore_progress_")

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

import pygame  # noqa: E402,F401

from src.combat.hitbox import Hitbox, Team  # noqa: E402
from src.config import ECHO_TIER_CLEAR, ECHO_TIER_MURKY  # noqa: E402
from src.core.game import Game  # noqa: E402
from src.scenes.combat_room import CombatRoomScene  # noqa: E402
from src.systems.save import SaveData, read_save, write_save  # noqa: E402

failures: list[str] = []
_GAME: Game | None = None


def check(condition: bool, label: str, detail: str = "") -> None:
    print(("OK " if condition else "!! ") + label
          + (f"  ({detail})" if detail else ""))
    if not condition:
        failures.append(label)


def fresh_scene(**settings) -> tuple[Game, CombatRoomScene]:
    global _GAME
    write_save(SaveData(chapter=7, echo_tier=ECHO_TIER_CLEAR, gold=10))
    if _GAME is None:
        _GAME = Game()
    for key, value in {"echo_penalty": True, "damage_taken": 1.0,
                       **settings}.items():
        _GAME.settings.set(key, value)     # gecici klasore yazar
    _GAME.scenes.set_root(CombatRoomScene, transition=False)
    _GAME.scenes._flush()
    return _GAME, _GAME.scenes.current


def step(game: Game, scene, count: int = 1) -> None:
    for _ in range(count):
        game.input.begin_frame()
        game.input.end_frame()
        scene.update()


def test_gold() -> None:
    print("--- altin ---")
    game, scene = fresh_scene()
    before = scene.save_data.gold
    scene.award_gold(35)
    check(scene.save_data.gold == before + 35, "altin kayda girdi",
          f"{before} -> {scene.save_data.gold}")
    check(scene.earned_gold >= 35, "ozet ekrani da sayiyor")
    check(scene.gold == scene.save_data.gold, "HUD ayni kaynaktan")


def test_echo_tier_and_deaths() -> None:
    print("\n--- Yanki kademesi ve olum ---")
    game, scene = fresh_scene()
    scene.on_player_died(scene.player)
    check(scene.save_data.echo_tier == ECHO_TIER_MURKY,
          "olum cezasi kayda yazildi", str(scene.save_data.echo_tier))
    check(scene.save_data.deaths == 1, "olum sayildi")
    scene.restart()
    check(scene.echo.tier == ECHO_TIER_MURKY,
          "restart cezayi geri ALMIYOR", str(scene.echo.tier))
    check(scene.save_data.deaths == 1, "olum sayisi restart'i atlatiyor")

    game, scene = fresh_scene(echo_penalty=False)
    scene.on_player_died(scene.player)
    check(scene.echo.tier == ECHO_TIER_CLEAR,
          "'Yanki cezasi: kapali' kademeyi dusurmuyor")


def test_playtime() -> None:
    print("\n--- oynanan sure ---")
    game, scene = fresh_scene()
    start = scene.save_data.playtime_frames
    step(game, scene, 30)
    check(scene.save_data.playtime_frames - start == 30,
          "her kare sayiliyor", str(scene.save_data.playtime_frames - start))
    scene.restart()
    check(scene.save_data.playtime_frames - start >= 30,
          "sure restart'i atlatiyor")


def test_damage_setting() -> None:
    print("\n--- alinan hasar ayari ---")
    taken = []
    for scale in (1.0, 0.5):
        game, scene = fresh_scene(damage_taken=scale)
        player = scene.player
        before = player.health
        box = Hitbox(rect=player.hurtbox.copy(), owner=None,
                     targets=Team.PLAYER, damage=10, active_frames=2)
        player.take_damage(box, (1.0, 0.0))
        taken.append(before - player.health)
    check(taken[1] < taken[0], "%50 ayari daha az hasar",
          f"{taken[0]} -> {taken[1]}")


def test_disk_roundtrip() -> None:
    print("\n--- diske yazinca ---")
    game, scene = fresh_scene()
    scene.award_gold(12)
    scene.on_player_died(scene.player)
    write_save(scene.save_data)
    loaded, _ = read_save()
    # Altin 10 + 12 = 22; olumde %30'u (7) yerde kalir (gdd §5,
    # `src/world/gold_cache.py`, 16.12.2026) - diske 15 gider.
    check(loaded is not None and loaded.echo_tier == ECHO_TIER_MURKY
          and loaded.deaths == 1 and loaded.gold == 15,
          "kademe, olum, altin diskte",
          f"{loaded.echo_tier if loaded else '-'} / "
          f"{loaded.deaths if loaded else '-'} / {loaded.gold if loaded else '-'}")


def main() -> int:
    test_gold()
    test_echo_tier_and_deaths()
    test_playtime()
    test_damage_setting()
    test_disk_roundtrip()

    print("\n=== SONUC ===")
    if failures:
        print(f"{len(failures)} BASARISIZ:")
        for item in failures:
            print(f"  - {item}")
        return 1
    print("Kayit oyuncunun gercekte yasadigini tutuyor.")
    return 0


raise SystemExit(main())
