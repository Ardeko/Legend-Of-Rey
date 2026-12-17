"""Muhafiz Kasalari (Faz 4 Gorev 4, 16.12.2026) - `src/world/vaults.py`.

Her kasa iki kilitli; kilitler bolumun mekanigi + eski bir mekanik:

  B6   gizli (Yanki/Iz) + Siskin patlamasi   -> Zincir Halkasi
  B9   rezonans + bitirici                   -> Donen Ok
  B11  ayna isini (yanlis duzen) + bitirici  -> Durgun Su
  B15  rezonans + fark edilmeden dokunmak    -> Kan Bagi

Calistir:
    python tests/test_guard_vaults.py
"""
from __future__ import annotations

import os
import sys
import tempfile
from pathlib import Path

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
os.environ.setdefault("SDL_AUDIODRIVER", "dummy")
os.environ["LORE_SAVE_DIR"] = tempfile.mkdtemp(prefix="lore_vaults_")

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

import importlib  # noqa: E402

import pygame  # noqa: E402

from src.combat.hitbox import Hitbox, Team  # noqa: E402
from src.core.game import Game  # noqa: E402
from src.core.input import Action  # noqa: E402
from src.systems import charms, quests  # noqa: E402
from src.systems.save import SaveData, write_save  # noqa: E402
from src.world import vaults  # noqa: E402

failures: list[str] = []


def check(condition: bool, label: str, detail: str = "") -> None:
    print(("OK " if condition else "!! ") + label
          + (f"  ({detail})" if detail else ""))
    if not condition:
        failures.append(label)


def open_scene(game: Game, chapter: int, character: str = "rey"):
    module = importlib.import_module(f"src.scenes.chapter{chapter:02d}")
    cls = getattr(module, f"Chapter{chapter:02d}Scene")
    write_save(SaveData(chapter=chapter, character=character,
                        flags={"resonance": True}))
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


def stand_by(scene, vault) -> None:
    scene.player.body.set_feet(vault.x - 10, vault.feet_y)
    scene.player.body.vx = scene.player.body.vy = 0.0


def finisher(scene, vault) -> Hitbox:
    return Hitbox(rect=vault.rect.inflate(4, 4), damage=10, owner=scene.player,
                  targets=Team.ENEMY | Team.BREAKABLE, is_finisher=True)


def take(game: Game, scene, vault, chapter: int, charm: str) -> None:
    step(game, scene, vaults.OPEN_FRAMES + 1)
    stand_by(scene, vault)
    step(game, scene, 1, Action.INTERACT)
    check(quests.is_done(scene.save_data, "guard_vaults", f"b{chapter}"),
          f"B{chapter}: tilsim alindi -> adim")
    check(charm in scene.player.charms, f"B{chapter}: {charm} takildi")


def clear_enemies(scene) -> None:
    for enemy in scene.enemies:
        enemy.aware = False
    scene.enemies = []


def test_b6(game: Game) -> None:
    print("--- B6: gizli + Siskin ---")
    from src.entities.enemies.bloated import Bloated
    scene = open_scene(game, 6)
    clear_enemies(scene)
    vault = scene.vaults.vault
    check(vault is not None and vault.fade == 0.0, "kasa gizli baslar")
    blob = Bloated(scene, vault.x + 10, vault.feet_y - 16)
    scene.on_enemy_died(blob)
    check(vaults.BLAST not in vault.opened, "gorulmeden patlama muhuru kirmiyor")
    stand_by(scene, vault)
    for _ in range(20):
        scene.echo.strength = 1.0
        step(game, scene, 1)
    check(vaults.HIDDEN in vault.opened, "Yanki gosterdi")
    scene.on_enemy_died(blob)
    check(vault.unsealed, "yakinda patlayan Siskin muhuru kirdi")
    take(game, scene, vault, 6, charms.CHAIN_LINK)


def test_b9(game: Game) -> None:
    print("\n--- B9: rezonans + bitirici ---")
    scene = open_scene(game, 9)
    clear_enemies(scene)
    vault = scene.vaults.vault
    scene.vaults.on_swing(scene, finisher(scene, vault))
    check(vaults.FINISHER not in vault.opened, "rezonanstan once bitirici tutmuyor")
    stand_by(scene, vault)
    check(scene.resonance.unlocked, "B9'da rezonans acik")
    scene.resonance.pulse(scene.player.body.center_x, scene.player.body.center_y)
    for _ in range(60):
        step(game, scene, 1)
        if vaults.RESONANCE in vault.opened:
            break
    check(vaults.RESONANCE in vault.opened, "halka muhure degdi")
    scene.vaults.on_swing(scene, finisher(scene, vault))
    check(vault.unsealed, "sonra bitirici kirdi")
    take(game, scene, vault, 9, charms.RETURNING_ARROW)


def test_b11(game: Game) -> None:
    print("\n--- B11: isin + bitirici ---")
    scene = open_scene(game, 11)
    clear_enemies(scene)
    vault = scene.vaults.vault
    step(game, scene, 3)
    check(vaults.BEAM not in vault.opened, "baslangic duzeninde isin ulasmiyor")
    by_tile = {(m.tile_x, m.tile_y): m for m in scene.hall_mirrors}
    from src.systems import beam
    by_tile[(52, 5)].kind = beam.BACKSLASH
    by_tile[(52, 12)].kind = beam.SLASH
    step(game, scene, 3)
    check(vaults.BEAM in vault.opened, "alt ayna 'yanlis' cevrilince isin kasada")
    scene.vaults.on_swing(scene, finisher(scene, vault))
    check(vault.unsealed, "bitirici kirdi")
    take(game, scene, vault, 11, charms.STILL_WATER)


def test_b15(game: Game) -> None:
    print("\n--- B15: rezonans + fark edilmeden ---")
    from src.entities.enemies.shambler import Shambler
    scene = open_scene(game, 15)
    clear_enemies(scene)
    vault = scene.vaults.vault
    stand_by(scene, vault)
    vault.release(vaults.RESONANCE, scene)
    watcher = Shambler(scene, vault.x + 60, vault.feet_y - 16)
    watcher.aware = True
    scene.enemies.append(watcher)
    watcher.update = lambda: None            # yerinde dursun, uyanik
    step(game, scene, 1, Action.INTERACT)
    check(vaults.UNSEEN not in vault.opened, "uyanik dusman bakarken acilmiyor")
    watcher.aware = False
    scene.enemies = []
    stand_by(scene, vault)
    step(game, scene, 1, Action.INTERACT)
    check(vault.unsealed, "kimse bakmiyorken acildi")
    take(game, scene, vault, 15, charms.BLOOD_BOND)


def test_persist(game: Game) -> None:
    print("\n--- kalicilik ---")
    scene = open_scene(game, 6)
    scene.save_data.flags["quest:guard_vaults:b6"] = True
    from src.world.vaults import VaultField
    check(VaultField(6, scene.save_data).vault is None,
          "alinmis kasa yeniden kurulmuyor")
    check(VaultField(7, scene.save_data).vault is None, "B7'de kasa yok")


def main() -> int:
    pygame.init()
    game = Game()
    test_b6(game)
    test_b9(game)
    test_b11(game)
    test_b15(game)
    test_persist(game)
    print()
    print("SONUC:", "KIRIK " + str(failures) if failures else "HEPSI GECTI")
    return 1 if failures else 0


if __name__ == "__main__":
    sys.exit(main())
