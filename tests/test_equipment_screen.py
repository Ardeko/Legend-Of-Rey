"""Ekipman ekrani - Tab ile acilip kapanma, kol girdisi, onizleme temposu.

Arda, 17.12.2026: *"silah secme ekranini guzel bir menuye koy, tab bossa
tab olur"*. Olculenler:

  * Tab oyunda ekrani aciyor **ve** kapatiyor (ayni tus).
  * Girdi `update()`'te: eski ekran yalnizca KEYDOWN dinliyordu ve kol
    (gamepad) bu ekranda hic calismiyordu.
  * Kusanma diske yaziliyor ve canli oyuncunun silahini degistiriyor.
  * Onizleme oyunun temposunda: her vurus zincir tablosundaki kare
    butcesi kadar suruyor.
  * Cubuklarin sayilari zincir tablosunun kendisi; oranlar (0, 1].
  * Acilis kaymasi <= 12 kare (`CLAUDE.md` 9); panel ekrana sigiyor.
  * Fare: ustune gelince secer, sarf kutusu tiklaninca secilir.
  * Her silahin ikonu var (yumrugunki dahil).

Calistir:
    python tests/test_equipment_screen.py
"""
from __future__ import annotations

import os
import sys
import tempfile
from pathlib import Path

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
os.environ.setdefault("SDL_AUDIODRIVER", "dummy")
# **Oyuncunun kaydina DOKUNMA** (bkz. tests/test_lang.py basligi).
os.environ["LORE_SAVE_DIR"] = tempfile.mkdtemp(prefix="lore_equipscreen_")
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

import pygame  # noqa: E402

from src.art import icons  # noqa: E402
from src.combat import weapons  # noqa: E402
from src.config import (  # noqa: E402
    EQUIP_OPEN_FRAMES, EQUIP_PREVIEW_REST, INTERNAL_HEIGHT, INTERNAL_WIDTH,
)
from src.core.game import Game  # noqa: E402
from src.core.input import Action  # noqa: E402
from src.scenes.play import PlayScene  # noqa: E402
from src.systems import consumables  # noqa: E402
from src.systems.save import SaveData, read_save  # noqa: E402
from src.ui import equipment_view as view  # noqa: E402
from src.ui.equipment import ORDER, EquipmentScene  # noqa: E402

failures: list[str] = []
OWNED = [weapons.FISTS, weapons.SWORD, weapons.DAGGER, weapons.AXE,
         weapons.SICKLE, weapons.WHISPER]
MENU_FRAME_LIMIT = 12


def check(condition: bool, label: str, detail: str = "") -> None:
    print(("OK " if condition else "!! ") + label
          + (f" ({detail})" if detail else ""))
    if not condition:
        failures.append(label)


def frame(game: Game, action: Action | None = None, pad: bool = False) -> None:
    """Bir oyun karesi - `Game.tick` ile ayni sira.

    Olay once girdiye, sonra sahne yiginina (`handle_event`); ardindan
    `end_frame` ve yigin guncellemesi. Ilk surum olaysiz yalnizca
    `_activate` cagiriyordu ve oyunun Tab'i KEYDOWN'da okudugunu
    goremiyordu - asil hata (acan basisin ayni karede kapatmasi) bu
    siradaydi.
    """
    game.input.begin_frame()
    if action is not None:
        if pad:
            code = game.input.gamepad[action][0]
            down = pygame.event.Event(pygame.JOYBUTTONDOWN, button=code, joy=0, instance_id=0)
            up = pygame.event.Event(pygame.JOYBUTTONUP, button=code, joy=0, instance_id=0)
        else:
            code = game.input.keyboard[action][0]
            down = pygame.event.Event(pygame.KEYDOWN, key=code, mod=0, unicode="", scancode=0)
            up = pygame.event.Event(pygame.KEYUP, key=code, mod=0, unicode="", scancode=0)
        game.input.handle_event(down)
        game.scenes.handle_event(down)
        game.input.handle_event(up)
    game.input.end_frame()
    game.scenes.update()


def make_play(game: Game) -> PlayScene:
    from src.scenes.chapter05 import Chapter05Scene
    game.scenes.set_root(Chapter05Scene, transition=False, character="rey")
    game.scenes._flush()
    while not isinstance(game.scenes.current, PlayScene):
        game.scenes._do_pop()
    scene = game.scenes.current
    if scene.save_data is None:
        scene.save_data = SaveData(character="rey")
    scene.card = None
    scene.dialogue.stop()
    scene.save_data.owned_weapons = list(OWNED)
    scene.save_data.weapon = weapons.SWORD
    scene.player.equip_weapon(weapons.SWORD)
    consumables.add(scene.save_data, consumables.ARROW, 3)
    consumables.add(scene.save_data, consumables.BOMB, 2)
    return scene


def test_tab_toggles(game: Game, play: PlayScene) -> None:
    print("\n--- Tab acar, Tab kapatir ---")
    frame(game, Action.NEXT_TAB)
    check(isinstance(game.scenes.current, EquipmentScene), "Tab ekrani acti")
    frame(game)
    check(isinstance(game.scenes.current, EquipmentScene),
          "acan basis ayni karede kapatmiyor")
    frame(game, Action.NEXT_TAB)
    check(game.scenes.current is play, "Tab ekrani kapatti")
    frame(game)
    check(game.scenes.current is play, "kapatan basis yeniden acmiyor")
    if game.input.gamepad.get(Action.NEXT_TAB):
        frame(game, Action.NEXT_TAB, pad=True)
        check(isinstance(game.scenes.current, EquipmentScene), "kol (RB) da aciyor")
        frame(game)
        frame(game, Action.NEXT_TAB, pad=True)
        check(game.scenes.current is play, "kol (RB) da kapatiyor")


def test_pad_equip(game: Game, play: PlayScene) -> None:
    print("\n--- kol/klavye eylemleri: sec, kusan, diske yaz ---")
    frame(game, Action.NEXT_TAB)
    screen = game.scenes.current
    frame(game)
    start = screen.index
    frame(game, Action.DOWN)
    check(screen.index == (start + 1) % len(screen.items),
          "ASAGI eylemi secimi kaydirdi (KEYDOWN olmadan)")
    target = screen.items[screen.index]
    frame(game, Action.CONFIRM)
    stored, _ = read_save()
    check(play.player.weapon == target, "canli oyuncu yeni silahi kusandi",
          play.player.weapon)
    check(stored is not None and stored.weapon == target, "secim diske yazildi",
          stored.weapon if stored else "-")
    check(screen.flash > 0, "kusaninca sahne cercevesi parliyor")
    before = consumables.selected(play.save_data)
    frame(game, Action.RIGHT)
    check(consumables.selected(play.save_data) != before,
          "SAG eylemi sarf malzemesini degistirdi")
    frame(game, Action.CANCEL)
    check(game.scenes.current is play, "Esc/geri de kapatiyor")


def test_preview_tempo() -> None:
    print("\n--- onizleme oyunun temposunda ---")
    for key in (weapons.SWORD, weapons.AXE, weapons.SICKLE):
        preview = view.WeaponPreview("rey", key)
        chain = weapons.get(key).chain
        expected = [("idle", EQUIP_PREVIEW_REST)] + [
            (f"attack{min(i + 1, 3)}", view.budget(hit)) for i, hit in enumerate(chain)]
        check(preview.steps == expected, f"{key}: adimlar zincir tablosundan",
              str(preview.steps))
        for _ in range(EQUIP_PREVIEW_REST + view.budget(chain[0])):
            preview.update()
        state = "attack2" if len(chain) > 1 else "idle"
        check(preview.animator.state == state,
              f"{key}: ilk vurus kendi butcesi kadar surdu", preview.animator.state)
        check(preview.image() is not None, f"{key}: onizleme cizilebiliyor")


def test_stats() -> None:
    print("\n--- cubuklar zincir tablosundan ---")
    for key in ORDER:
        rows = view.stats(key)
        last = weapons.get(key).chain[-1]
        check(rows[0].value == str(len(weapons.get(key).chain))
              and rows[1].value == str(last.damage),
              f"{key}: sayilar tablonun kendisi")
        check(all(0.0 < row.ratio <= 1.0 for row in rows),
              f"{key}: oranlar (0, 1]", str([round(r.ratio, 2) for r in rows]))


def test_layout(game: Game, play: PlayScene) -> None:
    print("\n--- yerlesim ---")
    game.scenes.push(EquipmentScene, save_data=play.save_data, player=play.player)
    game.scenes._flush()
    screen = game.scenes.current
    opening = screen.rect()
    for _ in range(EQUIP_OPEN_FRAMES):
        frame(game)
    rest = screen.rect()
    check(EQUIP_OPEN_FRAMES <= MENU_FRAME_LIMIT and opening != rest,
          "acilis kaymasi var ve 12 kareyi gecmiyor", f"{EQUIP_OPEN_FRAMES}")
    frame(game)
    check(screen.rect() == rest, "kayma bitince panel sabit")
    full = view.panel_rect(len(ORDER), True)
    check(full.top >= 0 and full.bottom <= INTERNAL_HEIGHT
          and full.left >= 0 and full.right <= INTERNAL_WIDTH,
          "yedi silah + sarf seridiyle panel ekrana sigiyor", str(full))
    surface = pygame.Surface((INTERNAL_WIDTH, INTERNAL_HEIGHT))
    screen.draw(surface)
    check(True, "cizim hatasiz")

    # Fare: satirin ustune gelince secer.
    row = view.row_rect(rest, 2)
    game.virtual_mouse_pos = lambda: (row.centerx, row.centery)
    screen.handle_event(pygame.event.Event(pygame.MOUSEMOTION, pos=(0, 0)))
    check(screen.index == 2, "fare satirin ustunde -> secili", str(screen.index))
    carried = consumables.carried(play.save_data)
    slot = view.ammo_slot(rest, len(carried) - 1)
    game.virtual_mouse_pos = lambda: (slot.centerx, slot.centery)
    screen.handle_event(pygame.event.Event(pygame.MOUSEBUTTONDOWN, button=1, pos=(0, 0)))
    check(consumables.selected(play.save_data) == carried[-1],
          "sarf kutusuna tiklamak onu seciyor")
    game.scenes.pop()
    game.scenes._flush()


def test_icons() -> None:
    print("\n--- her silahin ikonu ---")
    missing = [key for key in ORDER
               if icons.icon(view.ICON_FILES.get(key, key)) is None
               or icons.icon(view.ICON_FILES.get(key, key), icons.LARGE) is None]
    check(not missing, "16 ve 32 px ikonlar tam", ", ".join(missing))


def main() -> int:
    game = Game()
    play = make_play(game)
    test_tab_toggles(game, play)
    test_pad_equip(game, play)
    test_preview_tempo()
    test_stats()
    test_layout(game, play)
    test_icons()
    print()
    if failures:
        print(f"BASARISIZ: {len(failures)} kontrol")
        for label in failures:
            print(f"  - {label}")
        return 1
    print("Tum kontroller gecti.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
