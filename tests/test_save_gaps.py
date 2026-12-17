"""Faz 1 kayit bosluklari (16.12.2026) - ganimet disindakiler.

Ganimet defteri ayri dosyada (`tests/test_loot_persist.py`). Burada:

  1. FIRLAT yeniden atanabilir; kolda varsayilan dugmesi var ve hicbir
     kol eylemiyle cakismiyor. Olum ekrani R'yi eylemden okuyor: FIRLAT
     baska tusa alininca R artik yeniden denemiyor, yeni tus deniyor.
  2. `record_finish` tek kapi: her bolum sonu ekrani en iyi zinciri ve
     gecilen bolumu kayda yaziyor (B8, B9, B12, B15-B17 yazmiyordu).
  3. B9 guven ara sahnesi bir kez: firlatma ogretildikten sonra olmek
     onu yeniden oynatmiyor; DEVAM ET de oynatmiyor.

Calistir:
    python tests/test_save_gaps.py
"""
from __future__ import annotations

import os
import sys
import tempfile
from pathlib import Path

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
os.environ.setdefault("SDL_AUDIODRIVER", "dummy")

# **Oyuncunun kaydina DOKUNMA** (`DEVIR.md` §0.6). `src`'den ONCE.
os.environ["LORE_SAVE_DIR"] = tempfile.mkdtemp(prefix="lore_savegaps_")

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

import pygame  # noqa: E402

from src.core.game import Game  # noqa: E402
from src.core.input import DEFAULT_GAMEPAD, Action  # noqa: E402
from src.systems.bindings import REBINDABLE  # noqa: E402
from src.systems.save import SaveData, write_save  # noqa: E402
from src.ui.chapter_end import ChapterEndScene, ChapterResult  # noqa: E402
from src.ui.death import FADE_IN_FRAMES, DeathScene  # noqa: E402

failures: list[str] = []


def check(condition: bool, label: str, detail: str = "") -> None:
    print(("OK " if condition else "!! ") + label
          + (f"  ({detail})" if detail else ""))
    if not condition:
        failures.append(label)


def tap(game: Game, key: int) -> None:
    """Bir tusa bas-birak; sahne yigini bir kare ilerler."""
    game.input.begin_frame()
    game.input.handle_event(pygame.event.Event(pygame.KEYDOWN, key=key))
    game.input.end_frame()
    game.scenes.update()
    game.scenes._flush()
    game.input.begin_frame()
    game.input.handle_event(pygame.event.Event(pygame.KEYUP, key=key))
    game.input.end_frame()


def idle(game: Game, frames: int) -> None:
    for _ in range(frames):
        game.input.begin_frame()
        game.input.end_frame()
        game.scenes.update()
        game.scenes._flush()


def check_throw_binding(game: Game) -> None:
    print("--- FIRLAT atanabilir ---")
    actions = [binding.action for binding in REBINDABLE]
    check(Action.THROW in actions, "FIRLAT Ayarlar > Tuslar listesinde")
    pad = DEFAULT_GAMEPAD.get(Action.THROW, ())
    check(bool(pad), "FIRLAT'in varsayilan kol dugmesi var", str(pad))
    gameplay = {b.action for b in REBINDABLE} - {Action.THROW}
    clash = [a.name for a in gameplay
             if set(DEFAULT_GAMEPAD.get(a, ())) & set(pad)]
    check(not clash, "kol dugmesi baska oyun eylemiyle cakismiyor",
          str(clash))

    print("\n--- olum ekrani FIRLAT'i okuyor ---")
    retried: list[int] = []

    def open_death() -> DeathScene:
        game.scenes.push(DeathScene, on_retry=lambda: retried.append(1))
        game.scenes._flush()
        screen = game.scenes.current
        idle(game, FADE_IN_FRAMES)
        return screen

    screen = open_death()
    tap(game, pygame.K_r)
    check(len(retried) == 1, "varsayilan R yeniden deniyor")

    game.input.rebind(Action.THROW, (pygame.K_t,))
    screen = open_death()
    tap(game, pygame.K_r)
    check(not retried[1:] and game.scenes.current is screen,
          "FIRLAT T'ye alininca R yeniden DENEMIYOR")
    tap(game, pygame.K_t)
    check(len(retried) == 2, "yeni tus (T) yeniden deniyor")
    game.input.rebind(Action.THROW, (pygame.K_r,))


def check_record_finish(game: Game) -> None:
    print("\n--- bolum sonu tek kapi ---")
    from src.ui.chapter_end import record_finish
    data = SaveData(chapter=8, best_combo=4)
    write_save(data)
    for key, combo in (("chapter.fireside", 11), ("chapter.bell_tower", 7),
                       ("chapter.letter", 15)):
        result = ChapterResult(chapter_key=key, frames=600, best_combo=combo,
                               gold=0, secrets_found=0, secrets_total=0)
        game.scenes.push(ChapterEndScene, result=result, save_data=data,
                         on_continue=lambda: None)
        game.scenes._flush()
        game.scenes.pop()
        game.scenes._flush()
    check(data.best_combo == 15, "en iyi zincir her bolum sonunda",
          str(data.best_combo))
    check(data.chapters_cleared == ["chapter.fireside", "chapter.bell_tower",
                                    "chapter.letter"],
          "gecilen bolumler sirayla", str(data.chapters_cleared))
    record_finish(data, "chapter.fireside", 2)
    check(data.chapters_cleared.count("chapter.fireside") == 1
          and data.best_combo == 15,
          "tekrar: cift kayit yok, zincir dusmuyor")
    record_finish(None, "chapter.end", 3)          # cokmemeli
    for number in range(2, 18):
        source = (ROOT / f"src/scenes/chapter{number:02d}.py").read_text(
            encoding="utf-8")
        check("ChapterEndScene" in source,
              f"B{number} bolum sonu ekranindan geciyor")
    b18 = (ROOT / "src/scenes/chapter18.py").read_text(encoding="utf-8")
    check("record_finish(" in b18, "B18 (ekransiz) ayni kapiyi cagiriyor")


def check_trust_once(game: Game) -> None:
    print("\n--- B9 guven sahnesi bir kez ---")
    from src.scenes.chapter09 import Chapter09Scene
    from src.scenes.chapter09_cinematics import TrustCinematic
    pushed: list[type] = []
    real_push = game.scenes.push

    def spy(scene_cls, *args, **kwargs):
        pushed.append(scene_cls)
        return real_push(scene_cls, *args, **kwargs)

    game.scenes.push = spy                      # type: ignore[method-assign]
    try:
        write_save(SaveData(chapter=9))
        game.scenes.set_root(Chapter09Scene, transition=False,
                             character="rey")
        game.scenes._flush()
        scene = game.scenes.current
        scene._teach_boost()
        check(pushed.count(TrustCinematic) == 1, "ilk ogretimde sahne oynadi")
        check(bool(scene.save_data.flags.get("boost")),
              "firlatma bayragi ogretildigi an yazildi")
        scene.restart()
        scene = game.scenes.current
        scene.taught = False                    # sayac yeniden isledi gibi
        scene._teach_boost()
        check(pushed.count(TrustCinematic) == 1,
              "olumden sonra sahne YENIDEN oynamiyor",
              str(pushed.count(TrustCinematic)))
        check(scene.boost.unlocked, "firlatma yine acik")

        write_save(scene.save_data)             # duraklat > ANA MENU
        game.scenes.set_root(Chapter09Scene, transition=False,
                             character="rey", resume_save=True)
        game.scenes._flush()
        scene = game.scenes.current
        scene._teach_boost()
        check(pushed.count(TrustCinematic) == 1,
              "DEVAM ET'ten sonra da oynamiyor")
    finally:
        game.scenes.push = real_push            # type: ignore[method-assign]


def main() -> int:
    game = Game()
    write_save(SaveData(chapter=2))
    check_throw_binding(game)
    check_record_finish(game)
    check_trust_once(game)
    game.shutdown()

    print("\n=== SONUC ===")
    if failures:
        print(f"{len(failures)} BASARISIZ:")
        for label in failures:
            print("  -", label)
        return 1
    print("Kayit bosluklari kapali: FIRLAT, bolum sonu, guven sahnesi.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
