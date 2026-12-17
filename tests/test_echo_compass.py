"""Yanki'ya soru + kolye pusulasi + yalan yakalama (11.12.2026).

Denetimde bulunan uc kopuk bag:

  1. **Kolyenin hedefi hic yoktu.** `Compass.set_target` hicbir yerde
     cagrilmiyordu: kalp atisi hic calmiyor, `direction_from` hep 0.
  2. **Cevap oku hep saga bakiyordu.** `echo.answer_direction` hic
     atanmiyordu; cizim `hasattr` ile 1'e dusuyordu. F tusunun cevabi
     bilgi tasimiyordu - Yanki "kullanissiz" hissinin bir kaynagi.
  3. **Yalan asla yakalanmiyordu.** `catch_lie` vardi, cagiran yoktu.

Olculen: kolye cikisi gosteriyor (Rey), Ardo'da kolye yok, B1'de kolye
Cemo'dan gelene kadar yok; dogru cevap kolyeyle ayni yonde, yalan
tersinde; yalanin yonunde `LIE_EXPOSE_DISTANCE` yuruyen oyuncu yalani
yakaliyor ve Yanki susuyor; daha az yuruyen yakalamiyor.

Calistir:
    python tests/test_echo_compass.py
"""
from __future__ import annotations

import os
import sys
import tempfile
from pathlib import Path

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
os.environ.setdefault("SDL_AUDIODRIVER", "dummy")

# **Oyuncunun kaydina DOKUNMA** (`DEVIR.md` §0.6). `src`'den ONCE.
os.environ["LORE_SAVE_DIR"] = tempfile.mkdtemp(prefix="lore_compass_")

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

import pygame  # noqa: E402

from src.config import (  # noqa: E402
    ECHO_TIER_CLEAR, ECHO_TIER_MURKY, LIE_EXPOSE_DISTANCE, TILE_SIZE,
)
from src.core.game import Game  # noqa: E402
from src.scenes.chapter01 import Chapter01Scene  # noqa: E402
from src.scenes.chapter02 import Chapter02Scene  # noqa: E402
from src.systems.echo import Answer  # noqa: E402
from src.systems.save import SaveData, write_save  # noqa: E402
from src.ui import echo_view  # noqa: E402
from src.world.rooms.chapter02 import LEVEL as LEVEL02  # noqa: E402

failures: list[str] = []


def check(condition: bool, label: str, detail: str = "") -> None:
    print(("OK " if condition else "!! ") + label
          + (f"  ({detail})" if detail else ""))
    if not condition:
        failures.append(label)


def make(game: Game, scene_type, character: str = "rey",
         tier: int = ECHO_TIER_CLEAR):
    write_save(SaveData(chapter=2, echo_tier=tier))
    game.scenes.set_root(scene_type, transition=False, character=character)
    game.scenes._flush()
    scene = game.scenes.current
    # Onceki sahne cikarken kaydi KENDI kademesiyle yeniden yaziyor;
    # yukaridaki `write_save` o yuzden tek basina yetmiyor.
    if scene.echo is not None:
        scene.echo.tier = tier
    return scene


def step(game: Game, scene, count: int = 1) -> None:
    for _ in range(count):
        game.input.begin_frame()
        game.input.end_frame()
        scene.update()


def place(scene, x: float) -> None:
    """Oyuncuyu yatayda tasi; zemin ayni kalsin (kolye yalniz X'e bakar)."""
    body = scene.player.body
    body.x = x - body.width * 0.5
    body.vx = 0.0


class _FixedRoll:
    """Yanki'nin zarini sabitler: 0.0 her kademede yalan demek."""

    def __init__(self, value: float) -> None:
        self.value = value

    def random(self) -> float:
        return self.value


def main() -> int:
    game = Game()
    exit_at = LEVEL02.first("exit")
    check(exit_at is not None, "B2 haritasinda cikis var")

    # --- 1. Kolyenin hedefi cikis ---------------------------------------
    print("\n--- kolye hedefi ---")
    scene = make(game, Chapter02Scene)
    step(game, scene)
    goal = scene.compass.target
    check(goal is not None, "Rey: kolyenin hedefi var")
    if goal is not None:
        check(abs(goal[0] - exit_at.x) < 0.5, "hedef CIKISIN x'i",
              f"{goal[0]} ~ {exit_at.x}")
        check(abs(goal[1] - (exit_at.feet_y - TILE_SIZE)) < 0.5,
              "hedef cikisin bel hizasi")
    place(scene, exit_at.x - 200)
    step(game, scene)
    check(scene.compass.direction_from(scene.player) == 1,
          "cikis sagdaysa kolye SAGI gosteriyor")
    place(scene, exit_at.x + 200)
    step(game, scene)
    check(scene.compass.direction_from(scene.player) == -1,
          "cikis soldaysa kolye SOLU gosteriyor")

    ardo = make(game, Chapter02Scene, character="ardo")
    step(game, ardo)
    check(ardo.compass.target is None,
          "Ardo: kolye YOK (Rey'in, Cemo'nun hediyesi)")

    first = make(game, Chapter01Scene)
    step(game, first)
    check(not first.necklace and first.compass.target is None,
          "B1: kolye Cemo'dan gelmeden pusula sessiz")
    first.necklace = True
    step(game, first)
    check(first.compass.target is not None,
          "B1: kolye gelince pusula calisiyor")

    # --- 2. Dogru cevap kolyeyle ayni yonde -----------------------------
    print("\n--- cevap oku ---")
    scene = make(game, Chapter02Scene, tier=ECHO_TIER_CLEAR)
    place(scene, exit_at.x - 200)
    step(game, scene)
    scene.on_echo_ask()
    check(scene.echo.last_answer is Answer.TRUTH, "berrak kademe: dogru cevap")
    check(scene.echo.answer_direction == 1,
          "dogru cevap kolyeyle AYNI yon (sag)")
    check(not scene.lies.pending, "dogru cevap deftere YAZILMIYOR")

    scene = make(game, Chapter02Scene, tier=ECHO_TIER_CLEAR)
    place(scene, exit_at.x + 200)
    step(game, scene)
    scene.on_echo_ask()
    check(scene.echo.answer_direction == -1,
          "ok yonu SABIT degil - cikis soldaysa sola")

    # --- 3. Yalan ters yonde, deftere o yonle yaziliyor -----------------
    print("\n--- yalan ---")
    scene = make(game, Chapter02Scene, tier=ECHO_TIER_MURKY)
    scene.echo._rng = _FixedRoll(0.0)
    start_x = exit_at.x - 200
    place(scene, start_x)
    step(game, scene)
    scene.on_echo_ask()
    check(scene.echo.last_answer is Answer.LIE, "bulanik kademe + zar: yalan")
    check(scene.echo.answer_direction == -1,
          "yalan kolyenin TERSINI gosteriyor (sol)")
    pending = scene.lies.pending
    check(len(pending) == 1 and pending[0].direction == -1,
          "yalan deftere KENDI yonuyle yazildi",
          str([(p.direction, p.where) for p in pending]))

    # Az yurudu: yakalanmiyor.
    place(scene, start_x - (LIE_EXPOSE_DISTANCE - 20))
    step(game, scene)
    check(scene.lies.caught_count == 0,
          "yalanin yonunde AZ yurumek yetmiyor")

    # Yeterince yurudu, kolye hala tersini gosteriyor: yakalandi.
    place(scene, start_x - (LIE_EXPOSE_DISTANCE + 4))
    step(game, scene)
    check(scene.lies.caught_count == 1,
          f"yalanin yonunde {int(LIE_EXPOSE_DISTANCE)}px yurumek yakaliyor")
    check(scene.lies.silenced, "yakalanan Yanki SUSUYOR")
    check(not scene.lies.pending, "yakalanan yalan artik beklemiyor")

    # Kolyenin gosterdigi yone (yalanin tersine) yuruyen yakalamiyor.
    scene = make(game, Chapter02Scene, tier=ECHO_TIER_MURKY)
    scene.echo._rng = _FixedRoll(0.0)
    place(scene, start_x)
    step(game, scene)
    scene.on_echo_ask()
    place(scene, start_x + LIE_EXPOSE_DISTANCE * 1.5)
    step(game, scene)
    check(scene.lies.caught_count == 0,
          "kolyeyi izleyen (yalani dinlemeyen) bir sey kanitlamiyor")

    # --- 4. Ok cizimi yonu tasiyor --------------------------------------
    print("\n--- ok cizimi ---")
    scene = make(game, Chapter02Scene, tier=ECHO_TIER_CLEAR)
    place(scene, exit_at.x - 200)
    step(game, scene)
    scene.on_echo_ask()
    lit: dict[int, int] = {}
    for direction in (1, -1):
        scene.echo.answer_direction = direction
        canvas = pygame.Surface((480, 270))
        canvas.fill((0, 0, 0))
        echo_view.draw_answer(canvas, (int(scene.player.body.center_x) - 240,
                                       int(scene.player.body.top) - 135),
                              scene.echo, scene.player)
        cx = 240
        right = sum(1 for x in range(cx + 2, cx + 10) for y in range(100, 130)
                    if canvas.get_at((x, y))[:3] != (0, 0, 0))
        left = sum(1 for x in range(cx - 9, cx - 1) for y in range(100, 130)
                   if canvas.get_at((x, y))[:3] != (0, 0, 0))
        lit[direction] = right - left
    check(lit[1] > 0 and lit[-1] < 0,
          "ok ucu (agir taraf) gosterilen yonde", str(lit))

    # --- 5. Yanki tusu: ac/kapa erisilebilirlik ayari ------------------
    print("\n--- ac/kapa ayari ---")
    from src.core.input import Action

    def tap(scene) -> None:
        game.input.begin_frame()
        game.input._activate(Action.ECHO)
        game.input._deactivate(Action.ECHO)
        game.input.end_frame()
        scene.update()

    game.settings.set("echo_toggle", False)
    scene = make(game, Chapter02Scene, tier=ECHO_TIER_CLEAR)
    tap(scene)
    step(game, scene)
    check(not scene.echo_held(), "varsayilan (basili tut): birakinca KAPALI")

    game.settings.set("echo_toggle", True)
    scene = make(game, Chapter02Scene, tier=ECHO_TIER_CLEAR)
    tap(scene)
    step(game, scene, 30)
    check(scene.echo.active, "ac/kapa: bir bas -> tus birakilsa da ACIK",
          f"guc {scene.echo.strength:.2f}")
    tap(scene)
    step(game, scene, 60)
    check(not scene.echo.active, "ac/kapa: ikinci bas -> KAPALI")
    tap(scene)
    scene.echo.tier = 0                       # kademe SESSIZ'e dustu
    step(game, scene, 2)
    check(not scene.echo_held(), "Yanki sustuysa mandal kendiliginden duser")
    game.settings.set("echo_toggle", False)

    print("\n=== SONUC ===")
    if failures:
        print(f"{len(failures)} BASARISIZ:")
        for item in failures:
            print("  - " + item)
        return 1
    print("Kolye yon gosteriyor, Yanki'nin oku ona bagli, yalan yakalanabiliyor.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
