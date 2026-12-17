"""Yanki 2.0 - Onsezi ve Yanki Ani (11.12.2026).

Arda: *"su an Yanki cok kullanisli degil."* Iki kazanc eklendi, ikisi de
bedelin (karartma, hasar x1.25) ICINDE. Olculen:

  1. **Onsezi** yalniz Yanki gercekten acikken; BERRAK hemen, BULANIK
     tell'in sonuna dogru ve yakinda, SESSIZ hic.
  2. **Yanki Ani** yalniz Yanki acikken bir vurusun icinden kacininca:
     an baslar, saldiran ACIK kalir, kacinma sarji geri gelir, kacinilan
     vurus dokunulmazlik bitince oyuncuyu yakalayamaz.
  3. Yanki KAPALIYKEN ayni kacinma eskisi gibi: an yok, acik yok.
  4. ACIK dusmana vurus x1.5.
  5. Anda dusmanlar seyrek guncelleniyor; oyuncu normal hizda.
  6. Baglayici dovus degerleri yerinde (CLAUDE.md 7).

Calistir:
    python tests/test_echo_moment.py
"""
from __future__ import annotations

import os
import sys
import tempfile
from pathlib import Path

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
os.environ.setdefault("SDL_AUDIODRIVER", "dummy")

# **Oyuncunun kaydina DOKUNMA** (`DEVIR.md` §0.6). `src`'den ONCE.
os.environ["LORE_SAVE_DIR"] = tempfile.mkdtemp(prefix="lore_moment_")

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

import pygame  # noqa: E402,F401

from src.combat.hitbox import Hitbox, Team  # noqa: E402
from src.config import (  # noqa: E402
    COUNTER_WINDOW_FRAMES, DODGE_IFRAMES, DODGE_TOTAL_FRAMES,
    ECHO_EXPOSE_SCALE, ECHO_FORESIGHT_MURKY_DELAY, ECHO_MOMENT_FRAMES_CLEAR,
    ECHO_TIER_CLEAR, ECHO_TIER_MURKY, ECHO_TIER_SILENT, TILE_SIZE,
)
from src.core.game import Game  # noqa: E402
from src.entities.enemies.shambler import Shambler  # noqa: E402
from src.entities.enemy import EnemyState  # noqa: E402
from src.scenes.combat_room import CombatRoomScene  # noqa: E402
from src.systems.echo import EchoState  # noqa: E402

failures: list[str] = []
_GAME: Game | None = None


def check(condition: bool, label: str, detail: str = "") -> None:
    print(("OK " if condition else "!! ") + label
          + (f"  ({detail})" if detail else ""))
    if not condition:
        failures.append(label)


def make_scene(echo_open: bool) -> tuple[Game, CombatRoomScene]:
    global _GAME
    if _GAME is None:
        _GAME = Game()
    _GAME.scenes.set_root(CombatRoomScene, transition=False)
    _GAME.scenes._flush()
    scene = _GAME.scenes.current
    scene.echo_held = lambda: echo_open
    return _GAME, scene


def step(game: Game, scene, count: int = 1) -> None:
    for _ in range(count):
        game.input.begin_frame()
        game.input.end_frame()
        scene.update()
        game.frame += 1


def place(scene, cls, tile_x: float, tile_y: int = 12):
    return cls(scene, tile_x * TILE_SIZE + TILE_SIZE // 2,
               (tile_y + 1) * TILE_SIZE)


def test_foresight_curve() -> None:
    print("--- onsezi egrisi ---")
    echo = EchoState(tier=ECHO_TIER_CLEAR, seed=1)
    check(echo.foresight(40.0, 0.1) == 0.0, "Yanki kapaliyken onsezi yok")
    for _ in range(20):
        echo.update(True)
    check(echo.attuned, "egri dolunca Yanki 'acik'")
    check(echo.foresight(40.0, 0.05) > 0.0, "BERRAK: tell basinda gorunur")
    check(echo.foresight(900.0, 0.5) == 0.0, "BERRAK: menzil disi gorunmez")
    echo.tier = ECHO_TIER_MURKY
    check(echo.foresight(40.0, ECHO_FORESIGHT_MURKY_DELAY - 0.05) == 0.0,
          "BULANIK: tell'in basinda gorunmez")
    check(echo.foresight(40.0, 0.9) > 0.0, "BULANIK: sonuna dogru gorunur")
    check(echo.foresight(200.0, 0.9) == 0.0, "BULANIK: yalniz yakin")
    echo.tier = ECHO_TIER_SILENT
    echo.update(True)
    check(echo.foresight(10.0, 0.9) == 0.0, "SESSIZ: hic")


def _dodge_into_swing(echo_open: bool):
    """Shambler'in vurusunun ICINE kacin. (scene, enemy, hp_before)."""
    game, scene = make_scene(echo_open)
    scene.enemies = [place(scene, Shambler, 8)]
    enemy = scene.enemies[0]
    scene.player.body.x = 7 * TILE_SIZE
    scene.tokens.clear()
    hp_before = scene.player.health
    dodged = False
    for _ in range(600):
        if (not dodged and enemy.state is EnemyState.TELL
                and enemy.state_frames >= enemy.tell_frames - 1):
            # Vurus bir sonraki karede acilacak: dusmana dogru kacin.
            scene.player.dodge.start(1 if enemy.body.center_x
                                     > scene.player.body.center_x else -1)
            dodged = True
            charges_after_start = scene.player.dodge.charges
        step(game, scene)
        if dodged and scene.player.dodge.frames_left == 0:
            break
    # Dokunulmazlik bittikten sonra da birkac kare - kutu yakalamasin.
    step(game, scene, 6)
    return scene, enemy, hp_before, dodged, charges_after_start if dodged else 0


def test_moment_triggers_with_echo() -> None:
    print("\n--- Yanki acikken kacinma = Yanki Ani ---")
    scene, enemy, hp_before, dodged, charges = _dodge_into_swing(True)
    check(dodged, "kacinma vurus aninda yapildi")
    check(scene.echo.moments == 1, "Yanki Ani tetiklendi",
          f"an={scene.echo.moments}")
    check(enemy.exposed_frames > 0, "saldiran ACIK kaldi",
          f"{enemy.exposed_frames} kare")
    check(scene.player.health == hp_before,
          "kacinilan vurus dokunulmazliktan sonra yakalamadi",
          f"{hp_before} -> {scene.player.health}")
    check(scene.player.dodge.charges >= charges + 1 or
          scene.player.dodge.charges == scene.player.dodge.max_charges,
          "kacinma sarji geri geldi",
          f"{charges} -> {scene.player.dodge.charges}")


def test_no_moment_without_echo() -> None:
    print("\n--- Yanki kapaliyken eski davranis ---")
    scene, enemy, _hp, dodged, _ = _dodge_into_swing(False)
    check(dodged, "kacinma vurus aninda yapildi")
    check(scene.echo.moments == 0, "an yok")
    check(enemy.exposed_frames == 0, "acik yok")


def test_exposed_damage() -> None:
    print("\n--- ACIK dusmana vurus ---")
    game, scene = make_scene(False)
    normal = place(scene, Shambler, 10)
    exposed = place(scene, Shambler, 14)
    exposed.exposed_frames = 60
    amounts = []
    for enemy in (normal, exposed):
        box = Hitbox(rect=enemy.body.rect.copy(), owner=scene.player,
                     targets=Team.ENEMY, damage=4, active_frames=2)
        result = enemy.take_damage(box, (1.0, 0.0))
        amounts.append(result.amount)
    check(amounts[1] == round(4 * ECHO_EXPOSE_SCALE),
          f"ACIK: x{ECHO_EXPOSE_SCALE}", f"{amounts[0]} -> {amounts[1]}")


def test_world_slows() -> None:
    print("\n--- anda dunya yavas ---")
    game, scene = make_scene(True)
    scene.enemies = [place(scene, Shambler, 20)]
    enemy = scene.enemies[0]
    step(game, scene, 20)                       # Yanki acilsin
    scene.echo.moment_cooldown = 0
    check(scene.echo.trigger_moment(), "an elle baslatildi")
    before = enemy.frames
    step(game, scene, 20)
    advanced = enemy.frames - before
    check(8 <= advanced <= 12, "dusman yari hizda", f"20 karede {advanced}")
    step(game, scene, ECHO_MOMENT_FRAMES_CLEAR)
    before = enemy.frames
    step(game, scene, 10)
    check(enemy.frames - before == 10, "an bitince normal hiz")


def test_binding_values() -> None:
    print("\n--- baglayici degerler ---")
    check(DODGE_IFRAMES == 6 and DODGE_TOTAL_FRAMES == 18,
          "kacinma 6/18 kare")
    check(COUNTER_WINDOW_FRAMES == 9, "karsi vurus penceresi 9 kare")


def main() -> int:
    test_foresight_curve()
    test_moment_triggers_with_echo()
    test_no_moment_without_echo()
    test_exposed_damage()
    test_world_slows()
    test_binding_values()

    print("\n=== SONUC ===")
    if failures:
        print(f"{len(failures)} BASARISIZ:")
        for item in failures:
            print(f"  - {item}")
        return 1
    print("Yanki acikken bilgi bir avantaj: vurusu gor, icinden kacin.")
    return 0


raise SystemExit(main())
