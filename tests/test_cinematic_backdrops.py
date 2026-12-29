"""Sahne fonu varken ve yokken aynı anı çiz. --shots ile karşılaştırmayı sakla."""
from __future__ import annotations

import importlib
import os
from pathlib import Path
import sys
import tempfile
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
os.environ["LORE_SAVE_DIR"] = tempfile.mkdtemp(prefix="lore_cinema_")
os.environ["SDL_VIDEODRIVER"] = os.environ["SDL_AUDIODRIVER"] = "dummy"

import pygame  # noqa: E402

from src.art import imported  # noqa: E402
from src.config import INTERNAL_HEIGHT, INTERNAL_WIDTH  # noqa: E402
from src.core.game import Game  # noqa: E402
from src.scenes.staging import StagedScene, panel_prefix  # noqa: E402
from src.world import cave_backdrop  # noqa: E402

PLATES = cave_backdrop.BACKDROP_DIR
SIZE = (INTERNAL_WIDTH, INTERNAL_HEIGHT)
SHOTS = ROOT / "build/testshots/sinematik"

# Yakın plan, kararma ve seçim panelleri yerine mekanın okunduğu anlar.
MOMENTS = {
    "chapter01_sword": "uzatma", "chapter02_descent": "dehliz",
    "chapter03_descent": "basamak", "chapter03_purple": "yaklasma",
    "chapter06_ardo_entrance": "dogrulma", "chapter07_seal": "muhur",
    "chapter07_gap": "takilma", "chapter07_alone": "arkana_bak",
    "chapter07_hand": "temas", "chapter08_fireside": "sarma",
    "chapter08_whisper": "fisilti", "chapter09_trust": "firlatma",
    "chapter10_parting": "isaret", "chapter10_lie": "yanki",
    "chapter12_camp": "duzenek", "chapter12_letter": "dip",
    "chapter13_cage": "gorus", "chapter13_mark": "kan",
    "chapter13_gaoler": "govde", "chapter13_gate": "bos_kafes",
    "chapter14_source": "cevap", "chapter14_arena": "govde",
    "chapter14_after": "sessizlik", "chapter15_passed": "arkana_bak",
    "chapter16_return": "kim", "chapter16_lift": "yanina",
    "chapter16_heart": "bak", "chapter17_held_door": "el",
    "chapter18_descent": "bak", "chapter18_voice": "kos",
    "chapter18_name": "ad", "chapter18_silence": "soru",
    "ending_dawn": "uclu", "epilogue_homecoming_fire": "ates",
    "jet_jet_return": "karsilasma", "kalachev_kalachev": "bakisma",
}


def scenes() -> dict[str, type[StagedScene]]:
    result = {}
    for path in sorted((ROOT / "src/scenes").glob("*.py")):
        if "StagedScene" not in path.read_text("utf-8"):
            continue
        module = importlib.import_module(f"src.scenes.{path.stem}")
        for name, cls in vars(module).items():
            if (isinstance(cls, type) and issubclass(cls, StagedScene)
                    and cls.__module__ == module.__name__
                    and cls is not StagedScene and not name.startswith("_")):
                result[panel_prefix(cls)] = cls
    assert result.keys() == MOMENTS.keys(), result.keys() ^ MOMENTS.keys()
    return result


def advance(scene: StagedScene, moment: str) -> None:
    for _ in range(2000):
        panel = scene.panel
        assert panel is not None, moment
        if panel.name == moment and scene.panel_frames >= panel.frames // 2:
            return
        if scene.panel_frames >= panel.frames:
            scene.dialogue.stop()
        scene.update()
    raise AssertionError(moment)


def render(scene: StagedScene, directory: Path) -> tuple[pygame.Surface, str]:
    canvas = pygame.Surface(SIZE).convert()
    with patch.object(cave_backdrop, "BACKDROP_DIR", directory), patch.object(
            cave_backdrop, "_plate_cache", {}) as cache:
        scene.draw(canvas)
        names = [key for key in cache if key.startswith("cinematic/")]
        assert len(names) == 1, names
        name = names[0]
        plate = cache[name]
        assert scene.plate_drawn == (directory == PLATES)
        if directory == PLATES:
            assert plate is not None and plate.get_size() == SIZE, name
            assert imported.off_palette(plate) == 0, name
            # Eski dikdortgenler yarigin ve koridorun ust koselerinde
            # kaya dokusunu siliyordu. Isik ve vinyetten once denetle.
            areas = {"cinematic/source": (305, 60, 36, 44),
                     "cinematic/sleepers": (20, 98, 36, 44)}
            if name in areas and scene.panel is not None:
                layer = pygame.Surface(SIZE).convert()
                scene.draw_stage_background(layer, scene.panel, scene.panel_progress, scene.stage_offset)
                area = areas[name]
                assert pygame.image.tobytes(layer.subsurface(area), "RGB") == pygame.image.tobytes(
                    plate.subsurface(area), "RGB"), name
        else:
            assert plate is None, name
    return canvas, name


def save_shots(pairs: list[tuple[str, pygame.Surface, pygame.Surface]]) -> None:
    for folder in ("once", "sonra"):
        (SHOTS / folder).mkdir(parents=True, exist_ok=True)
    sheet = pygame.Surface((1960, 300 * ((len(pairs) + 1) // 2))).convert()
    sheet.fill((12, 12, 22))
    font = pygame.font.Font(None, 22)
    for index, (name, before, after) in enumerate(pairs):
        x, y = 980 * (index % 2) + 5, 300 * (index // 2)
        for side, (folder, canvas) in enumerate((("once", before), ("sonra", after))):
            title = font.render(f"{name}   /   {folder}", True, (210, 210, 225))
            sheet.blit(title, (x + 485 * side, y + 5))
            sheet.blit(canvas, (x + 485 * side, y + 25))
            pygame.image.save(pygame.transform.scale_by(canvas, 4),
                              SHOTS / folder / f"{name}.png")
    pygame.image.save(sheet, SHOTS / "karsilastirma.png")


def test_backdrops() -> None:
    game = Game()
    classes = scenes()
    cases = [(key, cls, MOMENTS[key], {}) for key, cls in classes.items()]
    pairs = []
    seen = set()
    cases.extend((f"jet_{n}", classes["jet_jet_return"], "karsilasma", {"chapter": n})
                 for n in (9, 15))
    cases.extend((f"kalachev_{beat}", classes["kalachev_kalachev"], "bakisma", {"beat": beat})
                 for beat in ("sighting", "trap", "gate", "last"))
    cases.append(("chapter02_fall", classes["chapter02_descent"], "dusus", {}))
    cases.append(("epilogue_wall", classes["epilogue_homecoming_fire"], "resim", {}))
    with tempfile.TemporaryDirectory() as empty:
        for key, cls, moment, kwargs in cases:
            scene = cls(game)
            scene.on_enter(**kwargs)
            advance(scene, moment)
            before, missing = render(scene, Path(empty))
            after, name = render(scene, PLATES)
            assert name == missing
            assert pygame.image.tobytes(before, "RGB") != pygame.image.tobytes(after, "RGB"), key
            seen.add(name)
            pairs.append((key, before, after))
            print(f"OK {key} / {moment} -> {name}")
    assert seen == {f"cinematic/{p.stem}" for p in (PLATES / "cinematic").glob("*.png")}
    if "--shots" in sys.argv:
        save_shots(pairs)
    print(f"OK {len(MOMENTS)} sinematik, {len(pairs)} kare cifti, {len(seen)} fon")


if __name__ == "__main__":
    test_backdrops()
