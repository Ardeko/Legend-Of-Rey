"""Vurus izleri ve hasar nabzi (`docs/plan-gorsel-his.md` §4: V1, V6).

## V1 - yonlu vurus kivilcimi

Parcaciklar vurusun **oldugunu** soyluyordu ama **nereye** indigini
soylemiyordu: kan ve kivilcim hedefin merkezinden radyal sacilir. Temas
noktasinda, darbe yonune bakan 3-4 karelik bir hilal bunu okutur. Hilal
her kare palet uzerinde bir yol izler (parlak -> altin -> kor), CLAUDE.md
§7 "parcacik renk yolu" kuraliyla ayni dil.

Tetikleyen `PlayScene._emit_particles` - yani `Juice.on_hit`'in kendisi.
Ayri bir cagri olsaydi hitstop/sarsinti/parcacik ile kare kaymasi olurdu
(CLAUDE.md §7 "uclu senkron").

## V6 - yonlu hasar nabzi

Oyuncu vuruldugunda darbenin GELDIGI kenarda 6 karelik kan nabzi. Renk
tek basina anlatmasin (CLAUDE.md §10): kenarda iceri bakan ok uclari da
var - renk + sekil + konum.

Hepsi tam sayi koordinatta, sprite'lar bir kez uretilir.
"""
from __future__ import annotations

import math
from dataclasses import dataclass
from functools import lru_cache

import pygame

from src.art import palette
from src.config import (HURT_PULSE_ALPHA, HURT_PULSE_FRAMES, HURT_PULSE_WIDTH,
                        IMPACT_MARK_ARC_DEGREES, INTERNAL_HEIGHT,
                        INTERNAL_WIDTH)
from src.core.juice import ImpactWeight

# Agirlik -> (baslangic yaricapi, bitis yaricapi, omur). Bitirici ve
# oldurucu daha genis ve uzun: hitstop'larinin (7/12) icinde gorunsun.
_MARK_SHAPE: dict[ImpactWeight, tuple[int, int, int]] = {
    ImpactWeight.NORMAL: (3, 6, 3),
    ImpactWeight.FINISHER: (4, 9, 4),
    ImpactWeight.KILL: (5, 10, 4),
    ImpactWeight.BOSS: (5, 10, 4),
}
# Omur boyunca renk yolu: parlak -> altin -> kor -> koyu kor.
_MARK_PATH = ("white_flash", "gold", "ember", "ember_dark")
_MAX_MARKS = 12
_CONTACT_INSET = 4.0           # Merkezden saldirgana dogru temas noktasi


@dataclass
class _Mark:
    x: float
    y: float
    angle: float
    weight: ImpactWeight
    age: int = 0


class ImpactMarks:
    """Sahnedeki canli vurus hilalleri."""

    def __init__(self) -> None:
        self.marks: list[_Mark] = []

    def add(self, x: float, y: float, direction: tuple[float, float],
            weight: ImpactWeight) -> None:
        dx, dy = direction
        length = math.hypot(dx, dy)
        if length < 1e-5:
            return              # yonsuz darbe (patlama) - hilal yok
        dx, dy = dx / length, dy / length
        self.marks.append(_Mark(x - dx * _CONTACT_INSET,
                                y - dy * _CONTACT_INSET,
                                math.atan2(dy, dx), weight))
        if len(self.marks) > _MAX_MARKS:
            del self.marks[0]

    def update(self) -> None:
        alive = []
        for mark in self.marks:
            mark.age += 1
            if mark.age < _MARK_SHAPE[mark.weight][2]:
                alive.append(mark)
        self.marks = alive

    def clear(self) -> None:
        self.marks.clear()

    def draw(self, surface: pygame.Surface, offset: tuple[int, int]) -> None:
        ox, oy = offset
        for mark in self.marks:
            start, end, life = _MARK_SHAPE[mark.weight]
            t = mark.age / max(1, life - 1)
            radius = round(start + (end - start) * t)
            colour = palette.color(_MARK_PATH[min(mark.age, len(_MARK_PATH) - 1)])
            cx, cy = round(mark.x) - ox, round(mark.y) - oy
            for px, py in _arc_points(radius, round(math.degrees(mark.angle))):
                surface.set_at((cx + px, cy + py), colour)
            if mark.weight in (ImpactWeight.KILL, ImpactWeight.BOSS) and mark.age == 0:
                _draw_star(surface, cx, cy, colour)


@lru_cache(maxsize=256)
def _arc_points(radius: int, degrees: int) -> tuple[tuple[int, int], ...]:
    """Darbe yonune bakan hilal - yaricap ve aci basina bir kez hesaplanir.

    Uclari incelir: ortada iki piksel kalinlik, uclarda bir.
    """
    half = IMPACT_MARK_ARC_DEGREES / 2
    centre = math.radians(degrees)
    points: set[tuple[int, int]] = set()
    steps = max(6, radius * 4)
    for i in range(steps + 1):
        f = -1.0 + 2.0 * i / steps
        a = centre + math.radians(half * f)
        points.add((round(math.cos(a) * radius), round(math.sin(a) * radius)))
        if abs(f) < 0.5 and radius > 3:
            inner = radius - 1
            points.add((round(math.cos(a) * inner), round(math.sin(a) * inner)))
    return tuple(points)


def _draw_star(surface: pygame.Surface, cx: int, cy: int,
               colour: tuple[int, int, int]) -> None:
    """Oldurucu vurusta tek karelik dort kollu yildiz - kill cancel'in ani."""
    for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
        for step in (1, 2, 3):
            surface.set_at((cx + dx * step, cy + dy * step), colour)


class HurtPulse:
    """Oyuncunun vuruldugu kenarda kisa kan nabzi (V6)."""

    def __init__(self) -> None:
        self.frames_left = 0
        self.side = 0           # -1 sol kenar, +1 sag kenar, 0 iki kenar

    def trigger(self, direction: tuple[float, float]) -> None:
        """`direction` darbenin ITTIGI yon; nabiz darbenin GELDIGI kenarda."""
        dx = direction[0]
        self.side = 0 if abs(dx) < 0.3 else (-1 if dx > 0 else 1)
        self.frames_left = HURT_PULSE_FRAMES

    def update(self) -> None:
        if self.frames_left > 0:
            self.frames_left -= 1

    def draw(self, surface: pygame.Surface) -> None:
        if self.frames_left <= 0:
            return
        strength = self.frames_left / HURT_PULSE_FRAMES
        level = max(1, round(strength * 4))
        if self.side <= 0:
            surface.blit(_edge(level, False), (0, 0))
        if self.side >= 0:
            surface.blit(_edge(level, True),
                         (INTERNAL_WIDTH - HURT_PULSE_WIDTH, 0))


@lru_cache(maxsize=8)
def _edge(level: int, right: bool) -> pygame.Surface:
    """Kenar seridi + iceri bakan ok uclari, `level` 1..4 yogunluk."""
    surf = pygame.Surface((HURT_PULSE_WIDTH, INTERNAL_HEIGHT), pygame.SRCALPHA)
    alpha = HURT_PULSE_ALPHA * level // 4
    blood = palette.color("blood_dark")
    for x in range(HURT_PULSE_WIDTH):
        fade = 1.0 - x / HURT_PULSE_WIDTH
        column = HURT_PULSE_WIDTH - 1 - x if right else x
        surf.fill((*blood, int(alpha * fade)), (column, 0, 1, INTERNAL_HEIGHT))
    # Iceri bakan ok ucu: solda ">", sagda "<". Tepe x=3, kollar x=1'e.
    bright = (*palette.color("blood"), min(255, alpha + 60))
    for y in range(INTERNAL_HEIGHT // 6, INTERNAL_HEIGHT, INTERNAL_HEIGHT // 3):
        for d in range(3):
            x = 3 - d
            if right:
                x = HURT_PULSE_WIDTH - 1 - x
            surf.fill(bright, (x, y - d, 1, 1))
            surf.fill(bright, (x, y + d, 1, 1))
    return surf.convert_alpha() if pygame.display.get_surface() else surf
