"""Yeni kadroyu gerçek odalarda çiz ve şeritleri eski pozlarla karşılaştır."""
from __future__ import annotations

import os
import sys
import tempfile
from pathlib import Path
from unittest.mock import patch

os.environ["LORE_SAVE_DIR"] = tempfile.mkdtemp(prefix="lore_cast_")
os.environ["SDL_VIDEODRIVER"] = os.environ["SDL_AUDIODRIVER"] = "dummy"
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

import pygame  # noqa: E402

from src.art import palette, sprite_override  # noqa: E402
from src.art.animation import CHARACTERS, VILLAGER_VARIANTS, build_animation  # noqa: E402
from src.config import INTERNAL_HEIGHT, INTERNAL_WIDTH  # noqa: E402
from src.core.game import Game  # noqa: E402
from src.entities import candle_keeper  # noqa: E402
from src.entities.watcher import FADE_FRAMES  # noqa: E402
from src.scenes.chapter01 import Chapter01Scene  # noqa: E402
from src.scenes.chapter03 import Chapter03Scene  # noqa: E402
from src.scenes.chapter05 import Chapter05Scene  # noqa: E402
from src.scenes.chapter06 import Chapter06Scene  # noqa: E402
from src.scenes.chapter13 import Chapter13Scene  # noqa: E402
from src.scenes.epilogue_village import EpilogueVillageScene  # noqa: E402
from src.scenes.play import PlayScene  # noqa: E402
from src.systems import horror  # noqa: E402
from src.systems.save import SaveData, write_save  # noqa: E402
from src.world.torch import Torch  # noqa: E402
from tools.import_cast import CAST, measure_target  # noqa: E402

SHOTS = ROOT / "build" / "testshots" / "kadro"
NAMES = ("rotted_one", "gaoler", "keeper", "watcher", *VILLAGER_VARIANTS)


def load_scene(game: Game, kind: type[PlayScene]) -> PlayScene:
    game.scenes.set_root(kind, transition=False, character="rey",
                         **({"postgame": True} if kind is EpilogueVillageScene else {}))
    game.scenes._flush()
    while not isinstance(game.scenes.current, PlayScene):
        game.scenes._do_pop()
    scene = game.scenes.current
    assert isinstance(scene, kind)
    scene.card = None
    scene.dialogue.stop()
    return scene


def capture(scene: PlayScene, actor: object, x: float, feet: float, key: str) -> None:
    """Hedefin görüntüye gerçekten katkısını aynı sahneyi onsuz çizerek ölç."""
    scene.dialogue.stop()
    scene.camera.snap_to(x - 48, feet - 60)
    canvas = pygame.Surface((INTERNAL_WIDTH, INTERNAL_HEIGHT)).convert()
    scene.draw(canvas)
    other = canvas.copy()
    with patch.object(type(actor), "draw", autospec=True):
        scene.draw(other)
    ox, oy = scene.camera.offset
    box = pygame.Rect(int(x) - ox - 14, int(feet) - oy - 26, 28, 25)
    assert canvas.get_rect().contains(box), key
    assert pygame.image.tobytes(canvas.subsurface(box), "RGB") != pygame.image.tobytes(
        other.subsurface(box), "RGB"), key
    pygame.image.save(pygame.transform.scale_by(canvas, 4), SHOTS / f"ingame_{key}.png")
    print("OK", key)


def test_scenes(game: Game) -> None:
    game.settings.set("horror", horror.FULL)
    scene = load_scene(game, Chapter01Scene)
    first = scene.villagers[0]
    capture(scene, first, first.x, first.feet_y, "01_village")

    scene = load_scene(game, Chapter03Scene)
    keeper = scene.candle_keeper
    scene._enter_room(scene._room_at(keeper.x))
    scene.player.body.set_feet(keeper.x - 42, keeper.feet_y)
    scene.torch = Torch(scene.player.body.center_x, keeper.feet_y)
    scene._update_torch_physics()
    scene._update_light()
    capture(scene, keeper, keeper.x, keeper.feet_y, "03_keeper")

    scene = load_scene(game, Chapter05Scene)
    scene._enter_room("vana_odasi")
    watcher = scene.watchers[0]
    scene.player.body.set_feet(watcher.x - 144, watcher.feet_y)
    for _ in range(FADE_FRAMES):
        watcher.update(game, scene)
    assert watcher.alpha == 1.0
    capture(scene, watcher, watcher.x, watcher.feet_y, "05_watcher")

    for kind, room, name in ((Chapter06Scene, "arena", "rotted_one"),
                             (Chapter13Scene, "zindan", "gaoler")):
        scene = load_scene(game, kind)
        scene._enter_room(room)
        boss = scene.boss
        assert boss.animator.character == name
        x, feet = boss.body.center_x, boss.body.bottom
        scene.player.body.set_feet(x - 96, feet)
        boss._face_player()
        if kind is Chapter13Scene:
            scene._update_lights()
            boss._update_lantern()
        capture(scene, boss, x, feet, f"{scene.chapter_number:02}_{name}")

    scene = load_scene(game, EpilogueVillageScene)
    assert {v.look for v in scene.villagers} == set(VILLAGER_VARIANTS)
    for v in scene.villagers:
        capture(scene, v, v.x, v.feet_y, f"epilogue_{v.look}")


def test_art() -> None:
    allowed = set(palette.COLORS.values())
    silhouettes = set()
    for name in NAMES:
        target = measure_target(name)
        raw = sprite_override.strips(name, target.cell)
        first = raw["idle"][0]
        mask = pygame.mask.from_surface(first)
        silhouettes.add(tuple(mask.outline()))
        for state, count in CAST[name]:
            assert len(raw[state]) == count
            for frame in raw[state]:
                box = frame.get_bounding_rect()
                assert box.width and box.height and frame.get_size() == target.cell
                if name not in ("rotted_one", "gaoler"):
                    assert box.height <= 32
                outline = pygame.mask.from_surface(frame).outline()
                assert all(frame.get_at(p)[:3] == palette.outline() for p in outline), (name, state)
                colours = [frame.get_at((x, y))[:3] for x in range(box.left, box.right)
                           for y in range(box.top, box.bottom) if frame.get_at((x, y)).a]
                assert set(colours) <= allowed, (name, state)
                if name == "watcher":
                    assert colours.count(palette.color("violet_bright")) >= 2
    assert len(silhouettes) == len(NAMES)
    point = candle_keeper.HAND_FLAME
    assert candle_keeper.body_image(1).get_at(point)[:3] == palette.color("violet")
    unlit = candle_keeper.body_image(1, False)
    assert not unlit.get_at(point).a
    flame = pygame.Rect(candle_keeper.HAND_FLAME_RECT)
    assert all(unlit.get_at((x, flame.bottom - 1))[:3] == palette.outline()
               for x in range(flame.left, flame.right))
    print("OK palet, kontur, siluet, gözler ve son mum")


def test_keeper_cache() -> None:
    point = candle_keeper.HAND_FLAME
    original = candle_keeper.body_image(1)
    assert candle_keeper.body_image(1) is original
    with patch.object(sprite_override, "SPRITE_DIR", Path(os.environ["LORE_SAVE_DIR"])):
        sprite_override.clear_cache()
        fallback = candle_keeper.body_image(1)
        assert not fallback.get_at(point).a
    sprite_override.clear_cache()
    restored = candle_keeper.body_image(1)
    assert restored.get_at(point)[:3] == palette.color("violet")
    sprite_override.clear_cache()
    assert candle_keeper.body_image(1) is not restored
    print("OK Mum Bekçisi şerit değişimini ve yeniden yüklemeyi izliyor")


def contact_sheet() -> None:
    rows = []
    for name in NAMES:
        target = measure_target(name)
        raw = sprite_override.strips(name, target.cell)
        for state, _ in CAST[name]:
            old = ([candle_keeper.procedural_body()] if name == "keeper" else
                   build_animation(CHARACTERS[name], state, shadow=False))
            rows.append((name, state, raw[state], old))
    height = sum(frames[0].height * 4 + 10 for _, _, frames, _ in rows)
    sheet = pygame.Surface((3900, height + 64)).convert()
    sheet.fill((25, 26, 38))
    font = pygame.font.Font(None, 32)
    for title, x in (("KADRO", 18), ("AI  /  4x", 310), ("PROSEDÜREL  /  4x", 1370)):
        sheet.blit(font.render(title, False, (233, 196, 131)), (x, 21))
    y = 64
    for name, state, frames, old in rows:
        h = frames[0].height * 4
        sheet.blit(font.render(name, False, "white"), (18, y + h // 2 - 24))
        sheet.blit(font.render(state, False, "lightblue"), (18, y + h // 2 + 4))
        for x, strip in ((310, frames), (1370, old)):
            for i, frame in enumerate(strip):
                w = frame.width * 4
                sheet.fill((83, 82, 95) if i % 2 else (74, 73, 86), (x, y, w, h))
                sheet.blit(pygame.transform.scale_by(frame, 4), (x, y))
                x += w
        y += h + 10
    pygame.image.save(sheet, SHOTS / "yeni_kadro.png")


if __name__ == "__main__":
    SHOTS.mkdir(parents=True, exist_ok=True)
    write_save(SaveData())
    game = Game()
    test_art()
    test_keeper_cache()
    contact_sheet()
    test_scenes(game)
