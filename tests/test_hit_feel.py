"""Vurus hissi V1/V3/V6 (`docs/plan-gorsel-his.md` §4) - 16.12.2026.

Hitstop degerlerine (3/7/12) DOKUNMADAN hissi artiran uc ek:

  V1. Yonlu vurus hilali: temas noktasinda, darbe yonune bakan, palet
      yolunu izleyen 3-4 karelik hilal. `Juice.on_hit` ile AYNI karede.
  V3. Bitirici itisi: kamera darbe yonunde 3 px itilip doner - tam sayi,
      yalnizca bitiricide, sarsinti ayari kapaliysa hic.
  V6. Yonlu hasar nabzi: darbenin GELDIGI kenarda 6 kare; renk + ok ucu.
  G5. Nefes buhari: soguk bolumde (B11) dururken duzenli, B2'de yok.

Calistir:
    python tests/test_hit_feel.py
"""
from __future__ import annotations

import json
import os
import sys
import tempfile
from pathlib import Path

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
os.environ.setdefault("SDL_AUDIODRIVER", "dummy")
os.environ["LORE_SAVE_DIR"] = tempfile.mkdtemp(prefix="lore_hitfeel_")

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

import numpy as np  # noqa: E402
import pygame  # noqa: E402

from src.art.impact_marks import HurtPulse, ImpactMarks, _arc_points  # noqa: E402
from src.config import (FINISHER_PUNCH, HITSTOP_FINISHER,  # noqa: E402
                        HITSTOP_KILL, HITSTOP_NORMAL, HURT_PULSE_FRAMES,
                        INTERNAL_HEIGHT, INTERNAL_WIDTH)
from src.core.game import Game  # noqa: E402
from src.core.juice import ImpactEvent, ImpactWeight  # noqa: E402
from src.scenes.chapter02 import Chapter02Scene  # noqa: E402
from src.systems.save import SaveData, write_save  # noqa: E402

failures: list[str] = []


def check(condition: bool, label: str, detail: str = "") -> None:
    print(("OK " if condition else "!! ") + label
          + (f"  ({detail})" if detail else ""))
    if not condition:
        failures.append(label)


def palette_rgb() -> set[tuple[int, int, int]]:
    data = json.loads((ROOT / "tools" / "palette.json").read_text("utf-8"))
    return {tuple(v["rgb"] if isinstance(v, dict) else v)
            for v in data["colors"].values()}


def drawn_colours(surface: pygame.Surface) -> set[tuple[int, int, int]]:
    rgb = pygame.surfarray.array3d(surface).reshape(-1, 3)
    return {tuple(int(c) for c in px) for px in np.unique(rgb, axis=0)}


def main() -> int:
    print("--- degismezler ---")
    check((HITSTOP_NORMAL, HITSTOP_FINISHER, HITSTOP_KILL) == (3, 7, 12),
          "hitstop 3/7/12 ayni (CLAUDE.md §7)")

    print("\n--- V1 hilal ---")
    marks = ImpactMarks()
    marks.add(100, 100, (0.0, 0.0), ImpactWeight.NORMAL)
    check(not marks.marks, "yonsuz darbe (patlama) hilal birakmiyor")
    marks.add(100, 100, (1.0, 0.0), ImpactWeight.NORMAL)
    marks.add(100, 100, (0.0, 1.0), ImpactWeight.FINISHER)
    lives = []
    for frame in range(8):
        lives.append(len(marks.marks))
        marks.update()
    check(lives[:5] == [2, 2, 2, 1, 0], "normal 3 kare, bitirici 4 kare",
          str(lives[:5]))
    facing = all(px > 0 for px, _py in _arc_points(6, 0))
    check(facing, "hilal darbe yonune bakiyor (saga vurus -> sagda)")
    surface = pygame.Surface((200, 200))
    surface.fill((0, 0, 0))
    marks.add(100, 100, (1.0, 0.0), ImpactWeight.KILL)
    marks.draw(surface, (0, 0))
    colours = drawn_colours(surface) - {(0, 0, 0)}
    check(bool(colours) and colours <= palette_rgb(),
          "hilal palet icinde", f"{len(colours)} renk")

    print("\n--- V3 bitirici itisi ---")
    game = Game()
    write_save(SaveData(chapter=2))
    game.scenes.set_root(Chapter02Scene, transition=False, character="rey")
    game.scenes._flush()
    scene = game.scenes.current
    juice = scene.juice
    juice.configure(shake_enabled=False)
    juice.on_hit(ImpactEvent(200, 100, (1.0, 0.0), ImpactWeight.NORMAL))
    check(juice.punch.offset == (0, 0), "normal vurusta itis yok")
    juice.on_hit(ImpactEvent(200, 100, (1.0, 0.0), ImpactWeight.FINISHER))
    check(juice.punch.offset == (0, 0),
          "sarsinti KAPALIYKEN bitiricide de itis yok (erisilebilirlik)")
    juice.configure(shake_enabled=True)
    juice.shake.frames_left = 0
    juice.on_hit(ImpactEvent(200, 100, (0.0, 1.0), ImpactWeight.FINISHER))
    profile = []
    for _ in range(len(FINISHER_PUNCH) + 2):
        profile.append(juice.punch.offset)
        juice.update()
    check(profile[:len(FINISHER_PUNCH)] == [(0, p) for p in FINISHER_PUNCH]
          and profile[-1] == (0, 0),
          "bitirici: darbe yonunde 3-2-1-1 px, sonra yerinde", str(profile))
    check(all(isinstance(v, int) for o in profile for v in o),
          "ofset tam sayi (CLAUDE.md §9)")

    print("\n--- V1 senkron ---")
    scene.impact_marks.clear()
    juice.on_hit(ImpactEvent(200, 100, (-1.0, 0.0), ImpactWeight.NORMAL))
    check(len(scene.impact_marks.marks) == 1,
          "hilal `on_hit` ile AYNI cagrida dogdu (uclu senkron)")

    print("\n--- V6 hasar nabzi ---")
    pulse = HurtPulse()
    pulse.trigger((1.0, 0.0))
    check(pulse.side == -1, "saga itildi -> darbe SOLDAN, nabiz solda")
    canvas = pygame.Surface((INTERNAL_WIDTH, INTERNAL_HEIGHT))
    canvas.fill((0, 0, 0))
    pulse.draw(canvas)
    rgb = pygame.surfarray.array3d(canvas)
    left = int(rgb[:10].sum())
    right = int(rgb[-10:].sum())
    check(left > 0 and right == 0, "yalnizca sol kenar boyandi",
          f"sol {left}, sag {right}")
    frames = 0
    while pulse.frames_left > 0:
        pulse.update()
        frames += 1
    check(frames == HURT_PULSE_FRAMES, f"nabiz {HURT_PULSE_FRAMES} kare",
          str(frames))
    scene.player.last_hurt_direction = (-1.0, 0.0)
    scene.on_player_hurt(scene.player, None)
    check(scene.hurt_pulse.frames_left == HURT_PULSE_FRAMES
          and scene.hurt_pulse.side == 1,
          "sahnede: oyuncu vurulunca nabiz darbenin geldigi (sag) kenarda")

    print("\n--- G5 nefes ---")
    from src.config import BREATH_PERIOD
    from src.scenes.chapter11 import Chapter11Scene
    for number, cls, expect in ((11, Chapter11Scene, True),
                                (2, Chapter02Scene, False)):
        write_save(SaveData(chapter=number))
        game.scenes.set_root(cls, transition=False, character="rey")
        game.scenes._flush()
        cold = game.scenes.current
        calls: list[tuple] = []
        field_cls = type(cold.particles)
        original = field_cls.burst

        def spy(self, *args, _calls=calls, _orig=original, **kwargs):
            if kwargs.get("path") == "dust" and args[2:3] == (2,):
                _calls.append(args)
            return _orig(self, *args, **kwargs)

        field_cls.burst = spy
        cold.player.body.vx = 0.0
        for _ in range(BREATH_PERIOD * 3):
            game.input.begin_frame()
            game.input.end_frame()
            cold.update()
            game.frame += 1
        field_cls.burst = original
        breathed = len(calls) >= 2
        check(breathed == expect,
              f"B{number}: dururken nefes {'VAR' if expect else 'YOK'}",
              f"{len(calls)} nefes / {BREATH_PERIOD * 3} kare")

    print("\n=== SONUC ===")
    if failures:
        print(f"{len(failures)} BASARISIZ:")
        for label in failures:
            print("  -", label)
        return 1
    print("Vurus hissi: hilal, bitirici itisi, yonlu nabiz - hitstop ayni.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
