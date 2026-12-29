"""Gorunus secimi - ayar, canli degisim ve "Nasil gorunmek istersin?" ekrani.

Arda, 17.12.2026: *"ayarlara bir gorunus secenegi eklemek ve oyun basinda
rey ve ardo sectikten sonra nasil gorunmek istersin kismi yapip skin
sectirmek isterdim."* Olculenler:

  * Her gorunus TAM set: alti silah varyantinin altisi, her birinin butun
    durumlari; boy ve ayak satiri prosedurel karakterle ayni; bir
    gorunusun butun varyantlari ayni dovus poz sayisinda (`CLAUDE.md` §6).
  * Ayar -> sprite: Klasik'te AI seridi yok (prosedurel), Sakalli'da
    `assets/sprites/skins/ardo_v1/`. Kahraman disi adlar etkilenmiyor.
  * Acik animator (oyuncu, yoldas) ayar degisince kendini yeniliyor.
  * Bozuk/bilinmeyen ayar degeri varsayilana dusuyor.
  * Siluet: varsayilan Rey x Ardo cifti %22'de. Oyuncunun BILEREK sectigi
    gorunus iceren ciftler %15'te - Arda'nin Sakalli icin verdigi karar
    (17.12.2026); olculen degerler asagida.
  * Ekran: karakter onayi gorunus ekranina gidiyor; sol/sag, kol, geri,
    fare; onay ayari yazip kaydi kurup prologu aciyor; geri ayari ve kaydi
    degistirmiyor. Kartlar ekrana, adlar kartlara, notlar iki satira sigiyor
    (iki dilde).
  * Ayarlar > Karakter sekmesinde iki satir; satirlar notun ustunde bitiyor;
    sekme adlari bes sekmeye sigiyor (iki dilde).

Calistir:
    python tests/test_skins.py
"""
from __future__ import annotations

import json
import os
import sys
import tempfile
from pathlib import Path

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
os.environ.setdefault("SDL_AUDIODRIVER", "dummy")
# **Oyuncunun kaydina DOKUNMA** (bkz. tests/test_lang.py basligi).
os.environ["LORE_SAVE_DIR"] = tempfile.mkdtemp(prefix="lore_skins_")
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

import pygame  # noqa: E402

from src.art import animator, caches, skins, sprite_override  # noqa: E402
from src.art.animation import CHARACTERS, build_animation, pose_table  # noqa: E402
from src.config import INTERNAL_HEIGHT, INTERNAL_WIDTH  # noqa: E402
from src.core.game import Game  # noqa: E402
from src.core.input import Action  # noqa: E402
from src.systems import settings as settings_mod  # noqa: E402
from src.systems.save import has_save, read_save  # noqa: E402
from src.ui import text  # noqa: E402
from src.ui.i18n import t  # noqa: E402

failures: list[str] = []
SHOTS = ROOT / "build" / "testshots" / "skins"
VARIANTS = {
    "rey": ("rey", "rey_armed", "rey_dagger", "rey_axe", "rey_whisper", "rey_sickle"),
    "ardo": ("ardo", "ardo_armed", "ardo_dagger", "ardo_axe", "ardo_spear", "ardo_sickle"),
}
SILHOUETTE_FLOOR = 0.22
# Olculdu 17.12.2026 (rey / ardo, idle):
#   ai/ai %32.9   ai/ai_v1 %17.2   ai/classic %20.7
#   classic/ai %44.3   classic/ai_v1 %34.1   classic/classic %23.2
# Ilk AI Ardo (Sakalli) Rey'e %17.4'te kaldigi icin degistirilmisti (DEVIR
# r6); Arda onu varsayilan olmayan secenek olarak istedi ve esigi o secim
# icin gevsetti. Ayni ilke: varsayilan cift %22'de kalir, oyuncunun sectigi
# gorunusu iceren cift %15'in altina dusmez.
SILHOUETTE_FLOOR_CHOSEN = 0.15


def check(condition: bool, label: str, detail: str = "") -> None:
    print(("OK " if condition else "!! ") + label
          + (f" ({detail})" if detail else ""))
    if not condition:
        failures.append(label)


def frame(game: Game, action: Action | None = None, pad: bool = False) -> None:
    """Bir oyun karesi - `Game.tick` ile ayni sira (bkz. test_equipment_screen)."""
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


def _bottom(surface: pygame.Surface) -> int:
    return surface.get_bounding_rect().bottom


# --- Tam set ----------------------------------------------------------------
def test_complete() -> None:
    print("\n--- her gorunus tam set ---")
    from src.art.animation import ATTACK_POSES
    from tools.import_heroes import SHEETS, TWEENED
    for character, choices in skins.SKINS.items():
        check(choices[0].key == (skins.COAT if character == "ardo" else skins.AI), f"{character}: ilk secenek varsayilan")
        for skin in choices:
            if skin.folder is None:
                continue
            counts = set()
            for name in VARIANTS[character]:
                path = sprite_override.folder(name, skin.key)
                files = {p.stem for p in path.glob("*.png")} if path and path.is_dir() else set()
                states = set(pose_table(name))
                check(states <= files, f"{skin.key}/{name}: {len(states)} durumun hepsi",
                      ", ".join(sorted(states - files)) or "tam")
                spec = CHARACTERS[name]
                frames = sprite_override.skin_strips(name, skin.key,
                                                     (spec.cell_width, spec.cell_height))
                proc = build_animation(CHARACTERS[character], "idle", shadow=False)[0]
                gaps = {abs(_bottom(f) - _bottom(proc)) for f in frames["idle"]}
                check(max(gaps) <= 1, f"{skin.key}/{name}: ayak satiri prosedurel zeminde",
                      f"fark {max(gaps)}")
                heights = [f.get_bounding_rect().height for f in frames["idle"]]
                check(max(heights) <= 32, f"{skin.key}/{name}: bosta 32 piksel sinirinda",
                      str(max(heights)))
                counts.add(tuple(len(frames[s]) for s, _n in SHEETS[TWEENED]))
            check(len(counts) == 1, f"{character}/{skin.key}: butun silahlar ayni dovus poz sayisi",
                  str(sorted(counts)))
            poses = next(iter(counts))
            check(set(poses) <= {4, ATTACK_POSES}, f"{character}/{skin.key}: 4 ya da {ATTACK_POSES} poz",
                  str(poses))


# --- Ayar -> sprite -----------------------------------------------------------
def _pixels(surface: pygame.Surface) -> bytes:
    return pygame.image.tobytes(surface, "RGBA")


def test_resolution(game: Game) -> None:
    print("\n--- ayar sprite'i degistiriyor ---")
    settings = game.settings
    check(settings.get("skin_rey") == skins.AI and settings.get("skin_ardo") == skins.COAT,
          "varsayilan: AI gorunusler", f"{settings.get('skin_rey')}/{settings.get('skin_ardo')}")
    live = animator.Animator("ardo_armed")
    live.play("idle")
    first = live.frames["idle"][0]

    settings.set("skin_ardo", skins.CLASSIC)
    check(skins.active("ardo") == skins.CLASSIC, "ayar uygulandi")
    check(not sprite_override.has_strips("ardo_armed"), "Klasik: AI seridi yok")
    check(sprite_override.has_strips("rey_armed"), "Rey etkilenmedi")
    check(sprite_override.has_strips("archer"), "kahraman disi ad etkilenmedi")
    live.render(1)
    proc = build_animation(CHARACTERS["ardo_armed"], "idle")[0]
    check(_pixels(live.frames["idle"][0]) == _pixels(proc),
          "acik animator prosedurel kareye gecti (canli degisim)")
    check(live.frames["idle"][0] is not first, "eski kare birakildi")

    settings.set("skin_ardo", skins.AI_V1)
    check(sprite_override.folder("ardo_armed") == sprite_override.SPRITE_DIR / "skins" / "ardo_v1"
          / "ardo_armed", "Sakalli: skins/ardo_v1 klasoru")
    live.update()
    v1 = sprite_override.skin_strips("ardo_armed", skins.AI_V1, (48, 40))["idle"][0]
    bare = animator.sprite_set("ardo_armed", shadow=False)["idle"][0]
    check(_pixels(bare) == _pixels(v1), "animator Sakalli seridinin AYNI karesini ciziyor")
    fresh = animator.Animator("ardo_armed")
    check(live.frames is fresh.frames, "acik animator yeni acilanla ayni sete gecti")

    settings.set("skin_ardo", skins.AI)
    check(sprite_override.folder("ardo_armed") == sprite_override.SPRITE_DIR / "ardo_armed",
          "AI: kok klasor")
    check(skins.set_active("ardo", "yok_boyle") is True and skins.active("ardo") == skins.COAT,
          "bilinmeyen anahtar varsayilan")


def test_load_validation() -> None:
    print("\n--- bozuk ayar dosyasi ---")
    store = settings_mod.Settings()
    path = store._path
    raw = json.loads(path.read_text(encoding="utf-8")) if path.exists() else {}
    raw["skin_ardo"] = "pembe_zirh"
    raw["skin_rey"] = skins.CLASSIC
    path.write_text(json.dumps(raw), encoding="utf-8")
    loaded = settings_mod.Settings()
    check(loaded.get("skin_ardo") == skins.COAT, "bilinmeyen gorunus varsayilana dustu",
          str(loaded.get("skin_ardo")))
    check(loaded.get("skin_rey") == skins.CLASSIC, "gecerli gorunus korundu")
    raw["skin_rey"] = skins.AI
    path.write_text(json.dumps(raw), encoding="utf-8")


# --- Siluet -----------------------------------------------------------------
def _mask(name: str) -> pygame.mask.Mask:
    anim = animator.Animator(name)
    anim.play("idle")
    for _ in range(8):
        anim.update()
    return pygame.mask.from_surface(anim.image)


def test_silhouettes(game: Game) -> None:
    print("\n--- siluet: her Rey x Ardo cifti ---")
    for rey_skin in skins.options("rey"):
        for ardo_skin in skins.options("ardo"):
            game.settings.set("skin_rey", rey_skin.key)
            game.settings.set("skin_ardo", ardo_skin.key)
            a, b = _mask("rey"), _mask("ardo")
            overlap = a.overlap_area(b, (0, 0))
            diff = 1.0 - overlap / max(1, a.count() + b.count() - overlap)
            default_pair = rey_skin.key == skins.AI and ardo_skin.key in (skins.COAT, skins.AI)
            floor = SILHOUETTE_FLOOR if default_pair else SILHOUETTE_FLOOR_CHOSEN
            check(diff >= floor, f"rey:{rey_skin.key} / ardo:{ardo_skin.key}",
                  f"%{diff * 100:.1f} (esik %{floor * 100:.0f})")
    game.settings.set("skin_rey", skins.AI)
    game.settings.set("skin_ardo", skins.COAT)


# --- Ekran ------------------------------------------------------------------
def _shot(game: Game, name: str) -> pygame.Surface:
    surface = pygame.Surface((INTERNAL_WIDTH, INTERNAL_HEIGHT))
    game.scenes.draw(surface)
    pygame.image.save(pygame.transform.scale(surface, (INTERNAL_WIDTH * 3, INTERNAL_HEIGHT * 3)),
                      str(SHOTS / name))
    return surface


def test_screen_flow(game: Game) -> None:
    print("\n--- karakter -> gorunus -> prolog ---")
    from src.scenes.prologue import ArdoPrologue
    from src.ui.character_select import CharacterSelectScene
    from src.ui.skin_select import SkinSelectScene

    game.scenes.set_root(CharacterSelectScene, transition=False)
    game.scenes._flush()
    select = game.scenes.current
    select.index = 1
    select._confirm()
    game.scenes._flush()
    screen = game.scenes.current
    check(isinstance(screen, SkinSelectScene), "Ardo onayi gorunus ekranina gitti",
          type(screen).__name__)
    check(not has_save(), "gorunus secilmeden kayit yazilmadi")
    check(screen.character == "ardo" and len(screen.options) == 4, "Ardo'nun dort gorunusu")
    check(screen.index == 0, "acik ayar onceden secili (Paltolu)")

    _shot(game, "select_ardo_coat.png")
    frame(game, Action.RIGHT)
    check(screen.index == 1, "sag ok: Kurklu", str(screen.index))
    frame(game, Action.RIGHT)
    check(screen.index == 2, "sag ok: Sakalli", str(screen.index))
    frame(game, Action.RIGHT)
    check(screen.index == 3, "sag ok: Klasik", str(screen.index))
    frame(game, Action.RIGHT)
    check(screen.index == 3, "sonda kaliyor")
    for _ in range(60):
        frame(game)
    _shot(game, "select_ardo_classic.png")
    check(game.settings.get("skin_ardo") == skins.COAT, "onaydan once ayar degismedi")

    frame(game, Action.CANCEL)
    game.scenes._flush()
    check(isinstance(game.scenes.current, CharacterSelectScene), "geri: karakter secimine")
    check(game.settings.get("skin_ardo") == skins.COAT and not has_save(),
          "geri: ayar ve kayit ayni")

    select = game.scenes.current
    select.index = 1
    select._confirm()
    game.scenes._flush()
    screen = game.scenes.current
    frame(game, Action.LEFT)
    frame(game, Action.RIGHT)
    frame(game, Action.RIGHT)
    frame(game, Action.RIGHT)
    check(screen.index == 3, "yeniden Klasik")
    # Kol: onay A dugmesi (yon tuslari kolda hat/eksen, dugme degil).
    frame(game, Action.CONFIRM, pad=True)
    game.scenes._flush()
    check(game.settings.get("skin_ardo") == skins.CLASSIC, "onay ayari yazdi")
    check(skins.active("ardo") == skins.CLASSIC, "onay gorunusu uyguladi")
    saved, _ = read_save()
    check(saved is not None and saved.character == "ardo" and saved.max_health == 120,
          "kayit kuruldu (Ardo, 120 can)")
    check(isinstance(game.scenes.current, ArdoPrologue), "prolog basladi",
          type(game.scenes.current).__name__)
    game.settings.set("skin_ardo", skins.COAT)

    print("\n--- fare ---")
    game.scenes.set_root(SkinSelectScene, transition=False, character="rey")
    game.scenes._flush()
    screen = game.scenes.current
    rects = screen.card_rects()
    view, scale = game.viewport, game.scale
    target = rects[1].center
    pygame.mouse.get_pos = lambda: (view.x + target[0] * scale, view.y + target[1] * scale)
    screen._click()
    check(screen.index == 1, "fare: ikinci karta tik secer")
    for _ in range(30):
        frame(game)
    _shot(game, "select_rey_classic.png")


def test_layout() -> None:
    print("\n--- yerlesim, iki dilde ---")
    from src.ui import i18n
    from src.ui.skin_select import NOTE_LINES, SkinSelectScene
    for language in ("tr", "en"):
        i18n.set_language(language)
        for character, choices in skins.SKINS.items():
            fake = SkinSelectScene.__new__(SkinSelectScene)
            fake.options = choices
            rects = fake.card_rects()
            check(all(r.left >= 0 and r.right <= INTERNAL_WIDTH for r in rects),
                  f"{language}/{character}: kartlar ekranda")
            check(all(a.right < b.left for a, b in zip(rects, rects[1:])),
                  f"{language}/{character}: kartlar ust uste binmiyor")
            for skin, rect in zip(choices, rects):
                width = text.measure(t(skin.label_key))[0]
                check(width <= rect.width, f"{language}: '{t(skin.label_key)}' karta sigiyor",
                      f"{width} <= {rect.width}")
                lines = text.wrap(t(skin.note_key), INTERNAL_WIDTH - 32)
                check(len(lines) <= NOTE_LINES, f"{language}: {skin.note_key} {NOTE_LINES} satirda",
                      str(len(lines)))
        later = text.measure(t("skin.later"))[0]
        check(later <= INTERNAL_WIDTH - 8, f"{language}: alt not tek satir", str(later))
    i18n.set_language("tr")


def test_settings_rows(game: Game) -> None:
    print("\n--- Ayarlar > Karakter ---")
    from src.ui.font_data import GLYPH_HEIGHT
    from src.ui.settings_scene import SettingsScene
    keys = [entry.key for entry in settings_mod.CHARACTER_OPTIONS]
    check(keys == ["skin_rey", "skin_ardo"], "Karakter sekmesinde iki satir")
    game.scenes.set_root(SettingsScene, transition=False)
    game.scenes._flush()
    scene = game.scenes.current
    frame(game)
    scene.tabs.index = next(i for i, (key, _) in enumerate(settings_mod.TABS)
                            if key == "settings.tab_character")
    scene.row = keys.index("skin_ardo")
    scene._adjust(1)
    check(game.settings.get("skin_ardo") == skins.AI, "Kurklu secilebiliyor")
    scene._adjust(1)
    check(game.settings.get("skin_ardo") == skins.AI_V1, "satirdan degisiyor",
          str(game.settings.get("skin_ardo")))
    for _ in range(40):
        frame(game)
    preview = scene._skin_preview()
    check(preview is not None and preview.frames["idle"][0].get_bounding_rect().size
          == sprite_override.skin_strips("ardo_armed", skins.AI_V1, (48, 40))["idle"][0]
          .get_bounding_rect().size, "onizleme secili gorunusu (Sakalli) gosteriyor")
    scene.row = 0
    check(scene._skin_preview() is not None, "Rey satirinda Rey onizlemesi")
    scene.row = 1
    check(scene._row_height() >= GLYPH_HEIGHT + 3, "satirlar sigiyor",
          f"{scene._row_height()} piksel, {len(scene.entries)} satir")
    last = scene._row_rect(len(scene.entries) - 1)
    note_top = scene._panel_rect().bottom - GLYPH_HEIGHT - 8
    check(last.bottom <= note_top, "son satir notun ustunde", f"{last.bottom} <= {note_top}")
    _shot(game, "settings_character.png")
    from src.ui import i18n
    for language in ("tr", "en"):
        i18n.set_language(language)
        for index, (key, _entries) in enumerate(settings_mod.TABS):
            width = text.measure(t(key))[0]
            span = scene.tabs.tab_rect(index).width
            check(width <= span - 4, f"{language}: sekme '{t(key)}' sigiyor", f"{width} <= {span - 4}")
    i18n.set_language("tr")
    game.settings.set("skin_ardo", skins.COAT)


def test_ingame(game: Game) -> None:
    print("\n--- oyun ici: oyuncu ve yoldas ---")
    from src.combat import weapons
    from src.scenes.chapter05 import Chapter05Scene
    from src.scenes.play import PlayScene
    from src.systems.save import SaveData
    for skin in (skins.CLASSIC, skins.AI_V1, skins.COAT):
        game.settings.set("skin_ardo", skin)
        game.scenes.set_root(Chapter05Scene, transition=False, character="ardo")
        game.scenes._flush()
        while not isinstance(game.scenes.current, PlayScene):
            game.scenes._do_pop()
        play = game.scenes.current
        if play.save_data is None:
            play.save_data = SaveData(character="ardo")
        play.card = None
        play.dialogue.stop()
        play.player.equip_weapon(weapons.SWORD)
        for _ in range(30):
            frame(game)
        name = play.player.animator.character
        expected = skin != skins.CLASSIC
        check(name.startswith("ardo") and sprite_override.has_strips(name) == expected,
              f"{skin}: oyuncu {name} dogru setten", "AI serit" if expected else "prosedurel")
        surface = _shot(game, f"ingame_ardo_{skin}.png")
        check(surface.get_bounding_rect().width > 0, f"{skin}: sahne cizildi")
    game.settings.set("skin_ardo", skins.COAT)


def main() -> int:
    SHOTS.mkdir(parents=True, exist_ok=True)
    game = Game()
    test_complete()
    test_resolution(game)
    test_load_validation()
    test_silhouettes(game)
    test_layout()
    test_screen_flow(game)
    test_settings_rows(game)
    test_ingame(game)
    caches.invalidate_all()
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
