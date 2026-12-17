"""Bitirici izi AI karelerinde pirinc (`src/art/gild.py`).

16.12.2026'dan beri AI'li Rey/Ardo'da prosedurel iz kapali ve bitirici
izi de normal vurus gibi beyazdi; prosedurel karakterde altindi
(`player_anim._feed_trail`). Olculenler:

  * Ince iz pirince boyaniyor, kalin govde (kurk, zirh) dokunulmuyor.
  * Yalniz palet ici, yalniz pirinc zincirinin renkleri ekleniyor.
  * Ayni kare ikinci kez boyanmiyor (onbellek).
  * Gercek AI karesinde (Rey kilic, attack3) iz boyaniyor.
  * Oyuncu: kilic zincirinin bitiricisinde evet, ilk vurusta hayir;
    tek vuruslu yumrukta hayir.

Calistir:
    python tests/test_finisher_gild.py
"""
from __future__ import annotations

import os
import sys
import tempfile
from pathlib import Path

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
os.environ.setdefault("SDL_AUDIODRIVER", "dummy")
# **Oyuncunun kaydina DOKUNMA** (bkz. tests/test_lang.py basligi).
os.environ["LORE_SAVE_DIR"] = tempfile.mkdtemp(prefix="lore_gild_")
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

import pygame  # noqa: E402

from src.art import gild, palette, sprite_override  # noqa: E402
from src.art.animator import sprite_set  # noqa: E402
from src.combat import weapons  # noqa: E402
from src.core.game import Game  # noqa: E402
from src.entities.player_render import _gilds  # noqa: E402
from src.scenes.play import PlayScene  # noqa: E402

failures: list[str] = []


def check(condition: bool, label: str, detail: str = "") -> None:
    print(("OK " if condition else "!! ") + label
          + (f" ({detail})" if detail else ""))
    if not condition:
        failures.append(label)


def colours(surface: pygame.Surface) -> set[tuple[int, int, int]]:
    w, h = surface.get_size()
    return {tuple(surface.get_at((x, y)))[:3] for x in range(w) for y in range(h)
            if surface.get_at((x, y)).a}


def test_synthetic() -> None:
    print("\n--- yapay kare: ince iz boyanir, govde kalir ---")
    bone, flash = palette.color("bone"), palette.color("white_flash")
    image = pygame.Surface((30, 20), pygame.SRCALPHA)
    image.fill(bone, (2, 2, 10, 12))          # kalin govde (kurk)
    image.fill(flash, (16, 6, 12, 1))         # 1 px iz
    image.fill(bone, (16, 8, 12, 2))          # 2 px iz
    result = gild.gilded(image)
    at = lambda x, y: tuple(result.get_at((x, y)))[:3]   # noqa: E731
    check(at(6, 8) == bone and at(2, 2) == bone, "kalin govde dokunulmadi")
    check(at(20, 6) == palette.color("gold"), "parlak iz -> altin")
    check(at(20, 9) == palette.color("ember_light"), "kemik iz -> turuncu acik")
    added = colours(result) - colours(image)
    allowed = {palette.color(target) for _source, target in gild.GILD_MAP}
    check(added <= allowed, "yalniz pirinc zincirinden renk eklendi", str(added))
    check(gild.gilded(image) is result, "ayni kare ikinci kez boyanmiyor")


def test_real_frame() -> None:
    print("\n--- gercek AI karesi ---")
    if not sprite_override.has_strips("rey_armed"):
        print("   (AI seridi yok - atlandi)")
        return
    frames = sprite_set("rey_armed", shadow=False)["attack3"]
    changed = 0
    for frame in frames:
        before = pygame.surfarray.array3d(frame)
        after = pygame.surfarray.array3d(gild.gilded(frame))
        changed += int((before != after).any(axis=-1).sum())
    check(changed > 0, "kilicli Rey'in bitirici karelerinde iz boyandi", f"{changed} piksel")


def test_player(game: Game) -> None:
    print("\n--- oyuncu: yalniz bitiricide ---")
    from src.scenes.chapter05 import Chapter05Scene
    game.scenes.set_root(Chapter05Scene, transition=False, character="rey")
    game.scenes._flush()
    while not isinstance(game.scenes.current, PlayScene):
        game.scenes._do_pop()
    player = game.scenes.current.player
    player.equip_weapon(weapons.SWORD)
    player.chain.start(0)
    player.animator.play("attack1")
    first = _gilds(player)
    last = len(weapons.get(weapons.SWORD).chain) - 1
    player.chain.start(last)
    player.animator.play("attack3")
    finisher = _gilds(player)
    expected = sprite_override.has_strips(player.animator.character)
    check(not first, "kilic: ilk vurus boyanmiyor")
    check(finisher == expected, "kilic: bitirici boyaniyor (AI seridi varsa)",
          f"{finisher}")
    player.equip_weapon(weapons.FISTS)
    player.chain.start(0)
    player.animator.play("attack1")
    check(not _gilds(player), "yumruk: tek vurus, boyanmiyor")


def main() -> int:
    game = Game()
    test_synthetic()
    test_real_frame()
    test_player(game)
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
