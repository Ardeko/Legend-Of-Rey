"""Yeni pozların iki atlasını, tek renk maskelerini ve yüzey bütçesini ölç."""
from __future__ import annotations

import os
import sys
import tempfile
import time
from pathlib import Path

os.environ["LORE_SAVE_DIR"] = tempfile.mkdtemp(prefix="lore_atlas_")
os.environ["SDL_VIDEODRIVER"] = "dummy"
os.environ["SDL_AUDIODRIVER"] = "dummy"
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import numpy as np
import pygame

from src.art import palette, sprite_override
from src.art.animation import CHARACTERS, ENEMY_NAMES, SWAY_NEUTRAL
from src.art.animator import NPC_SWAY, sprite_set, sway_levels
from src.config import TILE_SIZE
from tools.silhouette import to_silhouette


def new_states(name: str) -> tuple[str, ...]:
    if name in ENEMY_NAMES:
        return "idle", "run", "tell"
    if name in NPC_SWAY:
        return "idle", "run"
    if name.startswith(("rey", "ardo")):
        return "run_start", "pivot", "land"
    return ()


def check_frame(frame: pygame.Surface, label: str, shadow: bool) -> int:
    box = frame.get_bounding_rect()
    assert 0 < box.height <= 2 * TILE_SIZE, (label, box)
    assert box.left > 0 and box.right < frame.get_width(), (label, box)
    mask = pygame.mask.from_surface(frame)
    flat = pygame.mask.from_surface(to_silhouette(frame))
    assert mask.count() == flat.count() == mask.overlap_area(flat, (0, 0)), label
    if not shadow:
        assert len(mask.get_bounding_rects()) == 1, label
    opaque = pygame.surfarray.array_alpha(frame) > 0
    colours = np.unique(pygame.surfarray.array2d(frame)[opaque])
    assert all(tuple(frame.unmap_rgb(int(c)))[:3] in palette.ORDERED_COLORS
               for c in colours), label
    return box.height


def measure(shadow: bool) -> None:
    # Aynı yüzeye bakan NPC dizileri belleğe bir kez yazılır.
    surfaces: dict[int, pygame.Surface] = {}
    cloth: dict[int, pygame.Surface] = {}
    added: list[tuple[str, pygame.Surface]] = []
    start = time.perf_counter()
    for name in CHARACTERS:
        levels = range(sway_levels(name)) if sway_levels(name) > 1 else (SWAY_NEUTRAL,)
        for level in levels:
            atlas = sprite_set(name, level, shadow=shadow)
            assert atlas is sprite_set(name, level, shadow=shadow)
            if shadow and new_states(name):
                heights = sorted(f.get_bounding_rect().height for f in atlas["idle"])
                # AI seridinde olcek bosta karelerinin medyanindan geliyor
                # (`import_frames.reference_height`); soluk alirken tek kare
                # 1 piksel cokuyor - oran medyanla. Prosedurelde en kisa kare.
                height = (heights[len(heights) // 2] if sprite_override.has_strips(name)
                          else heights[0])
                assert height / (2 * CHARACTERS[name].head_radius) >= 4.4, name
            for state, sequence in atlas.items():
                for index, frame in enumerate(sequence):
                    surfaces[id(frame)] = frame
                    if state in new_states(name):
                        added.append((f"{name}/{state}/{level}/{index}", frame))
                        if name in NPC_SWAY and level != SWAY_NEUTRAL:
                            cloth[id(frame)] = frame
    elapsed = time.perf_counter() - start
    highest = max(check_frame(f, label, shadow) for label, f in added)
    for label, frames in (("atlas", surfaces), ("ek NPC", cloth)):
        size = sum(f.get_pitch() * f.get_height() for f in frames.values())
        print(f"{label} gölge={shadow} {len(frames)} yüzey {size / 2**20:.3f} MiB")
    print(f"OK {elapsed:.3f} s üretim, {len(added)} poz, en çok {highest} px")


if __name__ == "__main__":
    pygame.display.init()
    pygame.display.set_mode((64, 64))
    measure(False)
    measure(True)
    pygame.quit()
