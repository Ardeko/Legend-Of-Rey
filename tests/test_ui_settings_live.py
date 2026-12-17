"""Faz 5 ayarlari gercekten isliyor mu - otomatik combo, hasar sayilari,
arayuz boyutu, ipucu kartinin tusu ve govdesi.

`docs/plan-buyuk-gecis.md` Faz 1 #12: *"auto_combo, damage_numbers,
ui_scale ayarlari menude var, etkisiz"*; #14: *"Ipucu kartlari hep
klavye etiketi gosteriyor; kart govdesi 2x22 karakterde kirpiliyor"*.
Olculenler:

  * Otomatik combo: tusu TUTMAK zinciri bitiriciye goturuyor; kapaliyken
    tutmak tek vurus. Zaman cizelgesi her kare basmakla AYNI (kare
    butcesi degismedi). Bitiriciden sonra tutmak yeni zincir baslatmiyor.
  * Hasar sayilari: ayar kapaliyken sayi yok; acikken vurulanin
    ustunde, ayni hedefe art arda gelen vurus toplaniyor, tur rengi
    agir olana geciyor, ust sinir tutuyor.
  * Arayuz boyutu: Buyuk'te HUD, kart ve etkilesim kapagi 2x; kapagin
    oku yine nesnenin ustunde; uzun bildirim 240 piksellik katmanda
    satira sariliyor.
  * Ipucu karti: tus o an kullanilan cihazdan; uc satirlik govde tam
    gorunuyor (kart uzuyor).

Calistir:
    python tests/test_ui_settings_live.py
"""
from __future__ import annotations

import os
import sys
import tempfile
from pathlib import Path
from types import SimpleNamespace

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
os.environ.setdefault("SDL_AUDIODRIVER", "dummy")
# **Oyuncunun kaydina DOKUNMA** (bkz. tests/test_lang.py basligi).
os.environ["LORE_SAVE_DIR"] = tempfile.mkdtemp(prefix="lore_uisettings_")
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

import pygame  # noqa: E402

from src.combat import weapons  # noqa: E402
from src.combat.hitbox import DamageResult  # noqa: E402
from src.config import INTERNAL_HEIGHT, INTERNAL_WIDTH  # noqa: E402
from src.core.game import Game  # noqa: E402
from src.core.input import Action  # noqa: E402
from src.scenes.play import PlayScene  # noqa: E402
from src.systems import bindings as binds  # noqa: E402
from src.systems.save import SaveData  # noqa: E402
from src.ui import damage_numbers as dn  # noqa: E402
from src.ui import mechanic_card  # noqa: E402
from src.ui.hud import HUD  # noqa: E402
from src.ui import keycap  # noqa: E402
from src.ui.interact_prompt import InteractPrompts, _render  # noqa: E402

failures: list[str] = []
SHOTS = ROOT / "build" / "testshots" / "ui_settings"
HOLD_FRAMES = 140


def check(condition: bool, label: str, detail: str = "") -> None:
    print(("OK " if condition else "!! ") + label
          + (f" ({detail})" if detail else ""))
    if not condition:
        failures.append(label)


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
    scene.enemies.clear()           # Zincir zamanlamasini kimse bozmasin
    scene.player.equip_weapon(weapons.SWORD)
    return scene


def _key(game: Game, action: Action, down: bool) -> None:
    code = game.input.keyboard[action][0]
    kind = pygame.KEYDOWN if down else pygame.KEYUP
    event = pygame.event.Event(kind, key=code, mod=0, unicode="", scancode=0)
    game.input.handle_event(event)


def _timeline(game: Game, play: PlayScene, mode: str) -> list[tuple[int, str]]:
    """Her karenin (vurus, faz) durumu. `mode`: hold | mash | tap."""
    player = play.player
    player.chain.cancel()
    player.chain.window_frames_left = 0
    player.body.vx = 0.0
    seen: list[tuple[int, str]] = []
    for step in range(HOLD_FRAMES):
        game.input.begin_frame()
        if step == 0 or mode == "mash":
            _key(game, Action.ATTACK, True)
            if mode == "mash":
                _key(game, Action.ATTACK, False)
        if mode == "tap" and step == 1:
            _key(game, Action.ATTACK, False)
        game.input.end_frame()
        game.scenes.update()
        seen.append((player.chain.index, player.chain.phase.name))
    _key(game, Action.ATTACK, False)
    game.input.begin_frame()
    game.input.end_frame()
    return seen


def _starts(seen: list[tuple[int, str]]) -> list[int]:
    """Her yeni vurusun basladigi kare (WINDUP'a giris)."""
    starts = []
    previous = (-1, "IDLE")
    for frame, state in enumerate(seen):
        if state[1] == "WINDUP" and (previous[1] != "WINDUP"
                                     or previous[0] != state[0]):
            starts.append(frame)
        previous = state
    return starts


def test_auto_combo(game: Game, play: PlayScene) -> None:
    print("\n--- Otomatik combo ---")
    finisher = len(play.player.chain.chain_table) - 1
    game.settings.set("auto_combo", False)
    held_off = _timeline(game, play, "hold")
    check(max(i for i, _ in held_off) == 0, "kapali: tusu tutmak tek vurus",
          f"en yuksek vurus {max(i for i, _ in held_off)}")

    mash = _timeline(game, play, "mash")
    game.settings.set("auto_combo", True)
    held_on = _timeline(game, play, "hold")
    check(max(i for i, _ in held_on) == finisher,
          "acik: tusu tutmak bitiriciye kadar goturuyor",
          f"en yuksek {max(i for i, _ in held_on)} / {finisher}")
    first_chain = _starts(mash)[:finisher + 1]
    check(_starts(held_on) == first_chain,
          "acik: zincir her kare basmakla AYNI karelerde (kare butcesi ayni)",
          f"tut {_starts(held_on)} bas {first_chain}")
    check(len(_starts(held_on)) == finisher + 1,
          "bitiriciden sonra tutmak yeni zincir baslatmiyor",
          f"{len(_starts(held_on))} vurus")
    tap_on = _timeline(game, play, "tap")
    check(max(i for i, _ in tap_on) == 0,
          "acik: tek dokunus yine tek vurus (yalniz TUTMAK surduruyor)")
    game.settings.set("auto_combo", False)


def test_damage_numbers_unit() -> None:
    print("\n--- Hasar sayilari (birim) ---")
    numbers = dn.DamageNumbers()
    a, b = object(), object()
    numbers.spawn(a, 100, 50, 4, dn.HIT)
    numbers.spawn(a, 100, 50, 6, dn.FINISHER)
    check(numbers.count == 1, "ayni hedefe art arda vurus toplaniyor")
    check(numbers._numbers[0].amount == 10, "toplam dogru",
          str(numbers._numbers[0].amount))
    check(numbers._numbers[0].kind == dn.FINISHER, "tur agir olana geciyor")
    numbers.spawn(b, 140, 50, 3, dn.HIT)
    check(numbers.count == 2, "baska hedef ayri sayi")
    numbers.spawn(b, 140, 50, 0, dn.HIT)
    check(numbers._numbers[1].amount == 3, "sifir hasar sayi uretmiyor")
    for _ in range(dn.MERGE_FRAMES):
        numbers.update()
    numbers.spawn(b, 140, 50, 2, dn.HIT)
    check(numbers.count == 3, "pencere gecince yeni vurus yeni sayi")
    crowd = [object() for _ in range(dn.MAX_NUMBERS + 5)]
    for index, target in enumerate(crowd):
        numbers.spawn(target, index, 0, 1)
    check(numbers.count == dn.MAX_NUMBERS, "ust sinir tutuyor",
          str(numbers.count))
    for _ in range(dn.LIFE):
        numbers.update()
    check(numbers.count == 0, "omrunu dolduran siliniyor")


def _fake_hit(play: PlayScene, target, amount: int):
    box = SimpleNamespace(is_finisher=False, is_counter=False, owner=None)
    result = DamageResult(hit=True, amount=amount)
    play.on_hit(box, target, result, (1.0, 0.0))


def test_damage_numbers_scene(play: PlayScene) -> None:
    print("\n--- Hasar sayilari (sahne) ---")
    play.damage_numbers.clear()
    play.game.settings.set("damage_numbers", False)
    _fake_hit(play, play.player, 5)
    check(play.damage_numbers.count == 0, "ayar kapali: sayi yok")
    play.game.settings.set("damage_numbers", True)
    _fake_hit(play, play.player, 5)
    check(play.damage_numbers.count == 1, "ayar acik: sayi var")
    number = play.damage_numbers._numbers[0]
    check(number.kind == dn.HURT, "oyuncunun yedigi kirmizi tur")
    check(number.y < play.player.body.rect.top + 1,
          "sayi vurulanin tepesinde", f"y {number.y}")

    surface = pygame.Surface((INTERNAL_WIDTH, INTERNAL_HEIGHT))
    offset = play.camera.offset
    widths = []
    for scale in (1, 2):
        surface.fill((0, 0, 0))
        play.damage_numbers.draw(surface, offset, scale)
        widths.append(_ink_rect(surface).width)
    check(widths[0] > 0 and widths[1] >= widths[0] * 2 - 2,
          "buyuk arayuzde sayi 2x", f"{widths}")
    play.game.settings.set("damage_numbers", False)
    play.damage_numbers.clear()


def _ink_rect(surface: pygame.Surface) -> pygame.Rect:
    mask = pygame.mask.from_threshold(surface, (0, 0, 0), (1, 1, 1, 255))
    mask.invert()
    rects = mask.get_bounding_rects()
    if not rects:
        return pygame.Rect(0, 0, 0, 0)
    return rects[0].unionall(rects[1:])


def test_hud_scale(game: Game, play: PlayScene) -> None:
    print("\n--- Arayuz boyutu: HUD ---")
    surface = pygame.Surface((INTERNAL_WIDTH, INTERNAL_HEIGHT))
    boxes = {}
    for scale in (1, 2):
        game.settings.set("ui_scale", scale)
        hud = HUD(game)
        hud.reveal_health()
        hud.reveal_gold()
        hud.update(play.player, gold=37, echo_tier=2)
        hud.gold_frames = hud.health_frames = 100
        surface.fill((0, 0, 0))
        hud.draw(surface, play.player, 37, 2)
        boxes[scale] = _ink_rect(surface)
        pygame.image.save(surface, str(SHOTS / f"hud_x{scale}.png"))
    check(boxes[2].width >= boxes[1].width * 2 - 2,
          "Buyuk: can+altin blogu 2x genis", f"{boxes[1].size} -> {boxes[2].size}")
    check(boxes[2].left <= 2 * boxes[1].left + 1 and boxes[2].top <= 2 * boxes[1].top + 1,
          "Buyuk: blok sol uste yasli", f"{boxes[1].topleft} -> {boxes[2].topleft}")

    long_toast = "Ç" * 70
    surface.fill((0, 0, 0))
    game.settings.set("ui_scale", 2)
    HUD(game).draw(surface, None, 0, 2, toast=long_toast)
    rect = _ink_rect(surface)
    check(rect.left >= 0 and rect.right <= INTERNAL_WIDTH and rect.height > 30,
          "Buyuk: uzun bildirim satira sarildi, ekrandan tasmiyor",
          f"{rect}")
    pygame.image.save(surface, str(SHOTS / "toast_x2.png"))
    game.settings.set("ui_scale", 1)


def test_prompt_scale(game: Game) -> None:
    print("\n--- Arayuz boyutu: etkilesim kapagi ---")
    surface = pygame.Surface((INTERNAL_WIDTH, INTERNAL_HEIGHT))
    rects = {}
    for scale in (1, 2):
        prompts = InteractPrompts()
        prompts.offer("kapi", 200, 150, Action.INTERACT, verb_key="")
        for _ in range(20):
            prompts.update(None)
            prompts.begin_frame()
            prompts.offer("kapi", 200, 150, Action.INTERACT, verb_key="")
        surface.fill((0, 0, 0))
        prompts.draw(surface, (0, 0), game.input, 0, scale)
        rects[scale] = _ink_rect(surface)
    small, big = rects[1], rects[2]
    check(big.width >= small.width * 2 - 2, "Buyuk: kapak 2x",
          f"{small.size} -> {big.size}")
    check(abs(big.bottom - small.bottom) <= 2,
          "ok ucu yine nesnenin ustunde (alt kenar ayni)",
          f"{small.bottom} / {big.bottom}")
    check(abs(big.centerx - small.centerx) <= 2, "kapak nesneye ortali",
          f"{small.centerx} / {big.centerx}")


def test_hint_card(game: Game, play: PlayScene) -> None:
    print("\n--- Ipucu karti: cihaz ve govde ---")
    play.save_data.flags.pop("hint_test_card", None)
    play.mechanic_card = None
    game.input.last_device = "keyboard"
    play.hint_once("hint_test_card", "hint.bell", Action.INTERACT,
                   icon="resonance")
    card = play.mechanic_card
    check(card is not None, "hint_once kart acti")
    keys = binds.labels_for(binds.read(game.settings), Action.INTERACT)
    pads = binds.labels_for(binds.read(game.settings, gamepad=True),
                            Action.INTERACT, gamepad=True)
    check(keys != pads and "—" not in pads, "bu aksiyonun iki cihazda ayri tusu var",
          f"{keys!r} / {pads!r}")
    check(card.label == keys, "klavyede klavye tusu", card.label)
    game.input.last_device = "gamepad"
    check(card.label == pads, "kola gecince AYNI kart kol tusunu gosteriyor",
          f"{card.label!r} / {pads!r}")
    game.input.last_device = "keyboard"

    long_card = mechanic_card.MechanicCard("hint.bell_title", "hint.bell",
                                           "resonance", "Shift / Ctrl")
    rows = long_card.body_rows()
    joined = " ".join(rows)
    check(len(rows) >= 3 and joined.rstrip().endswith(("çal", "bell")),
          "uc satirlik govde tam (son kelime duruyor)", f"{rows}")
    check(long_card.height_for(len(rows)) > mechanic_card.HEIGHT,
          "kart govdeye gore uzuyor",
          f"{long_card.height_for(len(rows))} > {mechanic_card.HEIGHT}")
    short = mechanic_card.MechanicCard("hint.bell_title", "hint.bell",
                                       "resonance", "G")
    check(short.height_for(len(short.body_rows())) == mechanic_card.HEIGHT,
          "iki satirlik govdede kart eski boyunda")

    surface = pygame.Surface((INTERNAL_WIDTH, INTERNAL_HEIGHT))
    long_card.frames = mechanic_card.ICON_IN + 10
    for scale in (1, 2):
        surface.fill((0, 0, 0))
        long_card.draw(surface, scale)
        rect = _ink_rect(surface)
        pygame.image.save(surface, str(SHOTS / f"card_x{scale}.png"))
        if scale == 1:
            check(rect.width == mechanic_card.WIDTH, "Normal: kart 188 genis",
                  str(rect.width))
        else:
            check(rect.width == mechanic_card.WIDTH * 2
                  and rect.top == mechanic_card.LARGE_TOP,
                  "Buyuk: kart 2x ve ustte", f"{rect}")
            check(rect.bottom <= INTERNAL_HEIGHT, "Buyuk: kart ekrana sigiyor",
                  str(rect.bottom))
    play.mechanic_card = None


def _has_colour(surface: pygame.Surface, name: str) -> bool:
    from src.art import palette
    target = palette.color(name)
    width, height = surface.get_size()
    return any(surface.get_at((x, y))[:3] == target
               for x in range(width) for y in range(height))


def test_face_buttons() -> None:
    print("\n--- Kol simgeleri ---")
    face = _render("A", "", False)
    key = _render("E", "", False)
    check(_has_colour(face, keycap.FACE_COLOURS["A"]),
          "etkilesim kapagi: A yesil yuvarlak")
    check(not _has_colour(key, keycap.FACE_COLOURS["A"]),
          "klavye tusu kare kalir (yesil yok)")
    check(not keycap.is_face("A / X") and not keycap.is_face("LB"),
          "ikili etiket ve omuz dugmesi kare kalir")
    surface = pygame.Surface((mechanic_card.WIDTH, 90), pygame.SRCALPHA)
    card = mechanic_card.MechanicCard("hint.bell_title", "hint.bell",
                                      "resonance", "B")
    card._draw_keycap(surface, 0, 0)
    check(_has_colour(surface, keycap.FACE_COLOURS["B"]),
          "mekanik karti: B kirmizi yuvarlak")
    sheet = pygame.Surface((80, 20))
    sheet.fill((0, 0, 0))
    for index, label in enumerate(("A", "B", "X", "Y", "E")):
        sheet.blit(_render(label, "", False), (index * 16, 2))
    pygame.image.save(pygame.transform.scale(sheet, (320, 80)),
                      str(SHOTS / "face_buttons.png"))


def main() -> int:
    SHOTS.mkdir(parents=True, exist_ok=True)
    game = Game()
    play = make_play(game)
    test_auto_combo(game, play)
    test_damage_numbers_unit()
    test_damage_numbers_scene(play)
    test_hud_scale(game, play)
    test_prompt_scale(game)
    test_hint_card(game, play)
    test_face_buttons()
    print()
    if failures:
        print(f"BASARISIZ: {len(failures)}")
        for label in failures:
            print("  - " + label)
        return 1
    print("HEPSI GECTI")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
