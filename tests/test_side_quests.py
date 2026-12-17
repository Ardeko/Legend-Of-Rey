"""Yan gorevler (Faz 4, 16.12.2026) - `src/systems/quests.py` + `quest_spots`.

Olculenler:
  1. Cekirdek: adim tek kez, eski kayit bayragi (B4 kampi), baslama
     bayragi (yarim harita), gunluk yalniz baslamis gorevi gosteriyor.
  2. Odul bayraktan TURETILIYOR: kasa adimi tilsimini aninda, gorev
     sonu tilsimini bitince, yetenek puani esikte - ikinci kez yok.
  3. Olum gorev ilerlemesini silmiyor (restart diski yeniden okur).
  4. B3: kutuk alinir, Bekci'ye goturulur -> adim. Tasirken olunce
     kutuk yerine doner.
  5. Isaret Yanki kapaliyken BULUNAMIYOR; acikken yaklasinca bulunuyor.
  6. B12 atesi: tam can + adim; ikinci kez istem yok.
  7. Yarim harita: Kalachev B5'te belirince gecikmeyle adim yaziliyor;
     harita yoksa hicbir sey.

Calistir:
    python tests/test_side_quests.py
"""
from __future__ import annotations

import os
import sys
import tempfile
from pathlib import Path

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
os.environ.setdefault("SDL_AUDIODRIVER", "dummy")
os.environ["LORE_SAVE_DIR"] = tempfile.mkdtemp(prefix="lore_sidequests_")

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

import importlib  # noqa: E402

import pygame  # noqa: E402

from src.config import HALF_MAP_BEAT_DELAY, TILE_SIZE  # noqa: E402
from src.core.game import Game  # noqa: E402
from src.core.input import Action  # noqa: E402
from src.systems import charms, quests  # noqa: E402
from src.systems.save import SaveData, write_save  # noqa: E402
from src.world.quest_spots import CHAPTER_SPOTS, MARK, STUB  # noqa: E402

failures: list[str] = []


def check(condition: bool, label: str, detail: str = "") -> None:
    print(("OK " if condition else "!! ") + label
          + (f"  ({detail})" if detail else ""))
    if not condition:
        failures.append(label)


def open_scene(game: Game, chapter: int, character: str = "rey",
               flags: dict | None = None):
    module = importlib.import_module(f"src.scenes.chapter{chapter:02d}")
    cls = getattr(module, f"Chapter{chapter:02d}Scene")
    write_save(SaveData(chapter=chapter, character=character,
                        flags=dict(flags or {})))
    game.scenes.set_root(cls, transition=False, character=character)
    game.scenes._flush()
    return game.scenes.current


def step(game: Game, scene, frames: int = 1, action=None) -> None:
    for index in range(frames):
        game.input.begin_frame()
        if action is not None and index == 0:
            game.input._activate(action)
            game.input._deactivate(action)
        game.input.end_frame()
        scene.update()


def stand_at(scene, x: float, feet_y: float) -> None:
    scene.player.body.set_feet(x, feet_y)
    scene.player.body.vx = scene.player.body.vy = 0.0


def test_core() -> None:
    print("--- cekirdek ---")
    data = SaveData()
    check(quests.journal(data) == [], "bos kayit: gunluk bos")
    data.flags["ch04_half_map"] = True
    entries = quests.journal(data)
    check([e.quest.key for e in entries] == ["half_map"],
          "yarim harita gorevi BASLATIYOR")
    data.flags["ch04_rested"] = True
    check(quests.is_done(data, "roadside_fires", "b4"),
          "eski kaydin kamp bayragi B4 adimini sayiyor")
    check(not quests.mark(data, "roadside_fires", "b4"), "ve ikinci kez yazilmiyor")
    check(quests.mark(data, "guard_vaults", "b6"), "kasa adimi yazildi")
    check(quests.due_charms(data) == [charms.CHAIN_LINK],
          "kasa tilsimi adimla birlikte hak edildi")
    for key in ("b3", "b5", "b7", "b9", "b11"):
        quests.mark(data, "cemo_marks", key)
    check(charms.RUSTED_KEY not in quests.due_charms(data),
          "gorev bitmeden Pasli Anahtar yok")
    quests.mark(data, "cemo_marks", "b13")
    check(charms.RUSTED_KEY in quests.due_charms(data), "bitince var")
    quests.mark(data, "spent_candles", "b3")
    check(quests.due_points(data) == [], "1 mum: puan yok")
    quests.mark(data, "spent_candles", "b7")
    check(quests.due_points(data) == ["quest_spent_candles"], "2 mum: puan")
    for name, values in CHAPTER_SPOTS.items():
        for spec in values:
            quests._step(spec.quest, spec.step)     # yanlis anahtar patlar
    check(True, "her yerlesim gecerli bir gorev adimina bakiyor")


def test_rewards_on_scene(game: Game) -> None:
    print("\n--- odul kapisi ---")
    scene = open_scene(game, 6)
    points = scene.save_data.skill_points
    check(scene.quest_step("guard_vaults", "b6"), "kasa adimi")
    check(charms.CHAIN_LINK in scene.player.charms
          and charms.CHAIN_LINK in scene.save_data.charms,
          "Zincir Halkasi takildi ve kayda gecti")
    check(scene.player.combo.keep_ratio > 0, "ve sayaca islendi")
    check(not scene.quest_step("guard_vaults", "b6"), "ikinci kez yok")
    scene.save_data.flags.update({"quest:spent_candles:b3": True,
                                  "quest:spent_candles:b7": True})
    scene._sync_quest_rewards(announce=False)
    scene._sync_quest_rewards(announce=False)
    check(scene.save_data.skill_points == points + 1,
          "2 mum: tek yetenek puani (iki senkronda da bir)",
          f"{points} -> {scene.save_data.skill_points}")

    print("\n--- olum ilerlemeyi silmiyor ---")
    scene.restart()
    check(quests.is_done(scene.save_data, "guard_vaults", "b6"),
          "kasa adimi olumu atlatti")
    check(charms.CHAIN_LINK in scene.player.charms,
          "tilsim yeniden takildi (bayraktan turetildi)")
    check(scene.save_data.skill_points == points + 1,
          "puan olumde ne kayboldu ne katlandi", str(scene.save_data.skill_points))


def _spot(scene, kind: str):
    return next((s for s in scene.quest_spots.spots if s.spec.kind == kind), None)


def test_stub_b3(game: Game) -> None:
    print("\n--- B3 kutuk ---")
    scene = open_scene(game, 3)
    stub = _spot(scene, STUB)
    check(stub is not None, "B3'te kutuk var")
    if stub is None:
        return
    stand_at(scene, stub.x, stub.feet_y)
    step(game, scene, 1, Action.INTERACT)
    check(scene.quest_spots.carrying, "INTERACT ile alindi")
    scene.restart()
    check(not scene.quest_spots.carrying and _spot(scene, STUB) is not None,
          "tasirken olunce kutuk yerine dondu")
    stub = _spot(scene, STUB)
    stand_at(scene, stub.x, stub.feet_y)
    step(game, scene, 1, Action.INTERACT)
    keeper = scene.candle_keeper
    stand_at(scene, keeper.x, keeper.feet_y)
    step(game, scene, 2)
    check(quests.is_done(scene.save_data, "spent_candles", "b3"),
          "Bekci'ye goturuldu -> adim")
    check(not scene.quest_spots.carrying, "el bosaldi")


def test_mark(game: Game) -> None:
    print("\n--- isaret Yanki ile ---")
    scene = open_scene(game, 11)
    mark = _spot(scene, MARK)
    check(mark is not None, "B11'de isaret var")
    if mark is None:
        return
    stand_at(scene, mark.x, mark.feet_y)
    step(game, scene, 30)
    check(not quests.is_done(scene.save_data, "cemo_marks", "b11"),
          "Yanki kapaliyken ustunde durmak bulmuyor")
    scene.echo.strength = 1.0
    scene.echo.holding = True
    for _ in range(30):
        scene.echo.strength = 1.0
        step(game, scene, 1)
        if quests.is_done(scene.save_data, "cemo_marks", "b11"):
            break
    check(quests.is_done(scene.save_data, "cemo_marks", "b11"),
          "Yanki acikken bulundu")


def test_fire_b12(game: Game) -> None:
    print("\n--- B12 ates ---")
    scene = open_scene(game, 12, "ardo")
    fire = _spot(scene, "fire")
    check(fire is not None, "B12'de ates var")
    if fire is None:
        return
    scene.player.health = 10
    stand_at(scene, fire.x + 8, fire.feet_y)
    step(game, scene, 1, Action.INTERACT)
    check(scene.player.health == scene.player.max_health, "tam can")
    check(quests.is_done(scene.save_data, "roadside_fires", "b12"), "adim")
    step(game, scene, 1)
    check(not scene.prompts.active("quest_fire"), "ikinci kez istem yok")


def test_half_map(game: Game) -> None:
    print("\n--- yarim harita ---")
    for flagged in (False, True):
        scene = open_scene(game, 5, "ardo",
                           {"ch04_half_map": True} if flagged else {})
        body = scene.player.body
        scene.summon_kalachev(body.center_x + 30, body.feet[1])
        step(game, scene, HALF_MAP_BEAT_DELAY + 2)
        done = quests.is_done(scene.save_data, "half_map", "b5")
        check(done == flagged,
              ("harita varken" if flagged else "harita yokken")
              + (" B5 adimi yazildi" if flagged else " hicbir sey"))


def main() -> int:
    pygame.init()
    test_core()
    game = Game()
    test_rewards_on_scene(game)
    test_stub_b3(game)
    test_mark(game)
    test_fire_b12(game)
    test_half_map(game)
    print()
    print("SONUC:", "KIRIK " + str(failures) if failures else "HEPSI GECTI")
    return 1 if failures else 0


if __name__ == "__main__":
    sys.exit(main())
