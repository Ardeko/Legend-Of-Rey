"""Uzak fonla yakın moloz arasında kayan, bölüme özgü duvar işleri."""
from __future__ import annotations

import math
import random
from functools import lru_cache

import pygame

from src.art.glow import radial_glow
from src.art.palette import color
from src.config import INTERNAL_HEIGHT, INTERNAL_WIDTH

Point = tuple[int, int]
WIDTH = 640
TOWERS = (9, 17)
HEIGHT = 360
SCROLL = 0.38


class Panel:
    """Durgun çizim bir kere üretilir. Işık merkezleri aynı düzlemde kalır."""

    def __init__(self, chapter: int) -> None:
        size = (WIDTH, HEIGHT if chapter in TOWERS else INTERNAL_HEIGHT)
        self.image = pygame.Surface(size, pygame.SRCALPHA).convert_alpha()
        self.lights: list[tuple[int, int, str, int]] = []
        self.rng = random.Random(chapter)

    def line(self, name: str, *points: Point, width: int = 1) -> None:
        pygame.draw.lines(self.image, color(name), False, points, width)

    def box(self, name: str, x: int, y: int, w: int, h: int) -> None:
        self.image.fill(color(name), (x, y, w, h))

    def shape(self, name: str, *points: Point) -> None:
        pygame.draw.polygon(self.image, color(name), points)

    def oval(self, name: str, x: int, y: int, w: int, h: int) -> None:
        pygame.draw.ellipse(self.image, color(name), (x-w, y-h, w*2+1, h*2+1))

    def chain(self, x: int, end: int, start: int = 0) -> None:
        self.box("ink", x-1, start, 3, end-start)
        for y in range(start, end, 7):
            pygame.draw.rect(self.image, color("stone_darkest"), (x-2, y, 5, 6), 1, 2)
            self.box("stone_dark", x-2, y+1, 1, 2)

    def lamp(self, x: int, y: int) -> None:
        self.chain(x, y-6)
        self.shape("ink", (x, y-11), (x+7, y-5), (x+5, y+8),
                   (x-5, y+8), (x-7, y-5))
        self.box("ember", x-3, y-3, 7, 9)
        self.box("gold", x-2, y-3, 3, 7)
        self.box("earth_dark", x+1, y-4, 1, 10)
        self.box("earth", x-6, y-6, 12, 1)
        self.lights.append((x, y, "ember_light", 71))

    def rays(self, x: int, tone: str) -> None:
        for dx, w, strength in ((0, 22, 34), (28, 4, 29), (38, 11, 21)):
            for y in range(200):
                alpha = strength * (200-y) // 200
                self.image.fill((*color(tone), alpha), (x+dx+y//3, y, w+y//14, 1))


def _descent(p: Panel) -> None:
    for x in (27, 226, 392, 596):
        p.rays(x, "echo_bright")
        for side in (-1, 1):
            p.line("ink", (x, 134), (x+side*69, 54), width=10)
            p.line("earth_dark", (x, 128), (x+side*69, 48), width=3)
        p.box("ink", x-10, 0, 22, 243)
        p.box("earth_dark", x-8, 0, 11, 222)
        for y in range(64, 208, 23):
            p.box("earth", x-8, y, 1, p.rng.randrange(6, 22))
        for y in (79, 135, 185):
            p.box("stone_darkest", x-11, y, 24, 6)
            p.box("stone", x-8, y+2, 2, 2)
        for i in range(9):
            a = x+p.rng.randrange(-45, 46)
            b = p.rng.randrange(91, 168)
            p.line("moss_dark", (a, 20), (a-6, 72), (a, b))
            for j in range(78, b, 6):
                side = p.rng.choice((-1, 1))
                leaf = a-6+(j-72)*6//(b-72)
                p.shape(p.rng.choice(("moss", "moss_dark", "moss_darkest")),
                        (leaf, j), (leaf+side*5, j+2), (leaf+side*3, j+7))
    for x, y in ((108, 129), (468, 114)):
        p.lamp(x, y)


def _crypt(p: Panel) -> None:
    for x in range(64, WIDTH, 128):
        y = p.rng.choice((145, 164, 175))
        for w, tone in ((38, "ink"), (35, "stone_dark"), (31, "stone_darkest"),
                        (26, "void")):
            p.oval(tone, x, 113, w, w+9)
            p.box(tone, x-w, 113, 2*w+1, y-113)
        p.box("stone", x-39, y, 78, 2)
        p.box("stone_darkest", x-37, y+2, 74, 5)
        for dx in (-13, 0, 11, 17):
            h = p.rng.randrange(6, 23)
            p.box("earth", x+dx, y-h, 4, h)
            p.box("flesh_light", x+dx, y-h, 2, h-2)
            p.oval("ember_light", x+dx+1, y-h-4, 1, 3)
            p.box("gold", x+dx+1, y-h-4, 1, 3)
        p.lights.append((x, y-18, "ember_light", 65))


def _archive(p: Panel) -> None:
    for x in (22, 164, 331, 476):
        p.box("ink", x, 41, 123, 185)
        for y in range(69, 207, 28):
            for a in range(x+7, x+111, 12):
                if p.rng.random() < .18:
                    continue
                h = p.rng.randrange(12, 24)
                tone = p.rng.choice(("earth", "stone_dark", "stone_darkest", "earth_dark"))
                p.box(tone, a, y-h, 10, h)
                p.box("stone", a, y-h, 7, 1)
                for j in range(y-h+4, y-2, 3):
                    p.box("ink_soft", a+2, j, p.rng.randrange(2, 7), 1)
            p.box("earth_dark", x-2, y, 127, 5)
            p.box("earth", x-2, y, 127, 1)
    for x in (148, 453):
        for y in range(60, 210, 14):
            p.line("earth", (x-y//6, y), (x+21-y//6, y), width=2)
        for dx in (0, 21):
            p.line("earth_dark", (x+dx, 0), (x+dx-40, 240), width=5)
        p.lamp(x+20, 117)


def _gate(p: Panel) -> None:
    for x in (148, 474):
        for a in range(x-72, x+73, 16):
            p.shape("ink", (a-5, 0), (a+5, 0), (a+4, 153), (a, 168), (a-5, 153))
            p.box("stone_dark", a-4, 0, 2, 151)
        for y in (80, 129):
            p.box("ink", x-83, y, 166, 12)
            p.box("stone_darkest", x-83, y, 166, 7)
            for a in range(x-72, x+73, 16):
                p.oval("stone", a, y+3, 1, 1)
        for a in (x-102, x+102):
            y = p.rng.randrange(96, 159)
            p.chain(a, y)
            p.box("ink", a-13, y, 26, 47)
            p.box("stone_darkest", a-10, y+2, 13, 42)
            for dy in (4, 32):
                p.box("earth", a-13, y+dy, 26, 3)
        p.lamp(x+23, 111)


def _rift(p: Panel) -> None:
    for x in (45, 211, 372, 535):
        p.rays(x, "echo_bright")
        for i in range(13):
            a = x+p.rng.randrange(-43, 44)
            y = p.rng.randrange(85, 167)
            w = p.rng.randrange(9, 30)
            p.shape("ink", (a-w, 17), (a+w, 21), (a+4, y-21), (a, y))
            p.shape("echo_dark", (a-w, 17), (a-3, y-13), (a-7, 65))
            p.line("echo", (a-4, y-33), (a-2, y-15))
        p.line("echo_dark", (x-7, 57), (x, 132), width=3)
        p.line("echo", (x-2, 111), (x, 132))
        p.lights.append((x, 132, "echo", 69))


def _paintings(p: Panel) -> None:
    for x in (83, 297, 522):
        for dx in ((-39, 12) if x != 297 else (-12,)):
            a = x+dx
            p.shape("flesh_dark", (a-18, 121), (a+9, 119), (a+16, 115),
                    (a+13, 130), (a+4, 134), (a-14, 130))
            p.line("flesh_dark", (a-15, 124), (a-21, 119))
            p.line("flesh_dark", (a+12, 127), (a+19, 111), (a+25, 113), width=4)
            for side in (-1, 1):
                p.line("flesh", (a+19, 110), (a+side*7+19, 102), (a+side*8+19, 96))
                for leg in (0, 5):
                    p.line("flesh_dark", (a+side*10, 129), (a+side*(14+leg), 144), width=2)
        if x == 297:
            for a in (x-44, x+39):
                p.oval("flesh_dark", a, 108, 3, 4)
                p.line("flesh_dark", (a-6, 140), (a, 126), (a+6, 140), width=2)
                p.line("flesh_dark", (a, 108), (a, 126), width=3)
                p.line("flesh_dark", (a-10, 106), (a, 120), (a+10, 106), width=2)
        for i in range(6):
            a = x-15+i*5
            p.shape("ember", (a, 183), (a+1, 172), (a-3, p.rng.randrange(155, 174)),
                    (a+7, 174), (a+9, 183))
        p.oval("ember_light", x, 181, 10, 4)
        p.shape("ink", (x-21, 184), (x+21, 184), (x+8, 198),
                (x+11, 234), (x-13, 234), (x-8, 198))
        p.box("earth", x-21, 184, 42, 2)
        p.lights.append((x, 161, "ember_light", 98))

def _bells(p: Panel) -> None:
    for x in (67, 182, 305, 421):
        p.box("earth_dark", x, 0, 4, HEIGHT)
        p.box("earth", x, 0, 1, HEIGHT)
        for y in range(0, HEIGHT, 6):
            p.box("ink", x+1, y, 3, 2)
    for x, y in ((110, 74), (351, 163), (215, 276)):
        p.line("ink", (x-84, y+67), (x-25, y), width=11)
        p.box("earth_dark", x-107, y, 213, 14)
        p.box("earth", x-107, y, 213, 2)
        p.oval("ink", x, y+62, 6, 7)
        for side, tone in ((1, "earth_dark"), (-1, "earth")):
            p.shape(tone, (x, y+13), (x+side*15, y+22), (x+side*20, y+48),
                    (x+side*29, y+59), (x, y+59))
        p.box("flesh", x-27, y+56, 47, 2)
        p.line("flesh_light", (x-12, y+25), (x-16, y+45), width=2)
        p.lights.append((x-14, y+35, "ember_light", 55))


def _bridge(p: Panel) -> None:
    for x in range(WIDTH):
        y = 112 + round(50 * math.sin(x*math.pi/320)**2)
        p.box("earth_dark", x, y, 1, 7 if x%9 else 2)
        for dy in (0, -25):
            p.box("earth", x, y+dy, 1, 2)
        if x%20 == 0:
            p.box("ink_soft", x, y-30, 2, 35)
    for x in (53, 238, 388, 581):
        p.shape("stone_darkest", (x-46, 244), (x-24, 179), (x+18, 175),
                (x+35, 197), (x+45, 244))
        p.shape("ink", (x-17, 240), (x-9, 188), (x+19, 178), (x+44, 244))
        for i in range(6):
            a = x+p.rng.randrange(-21, 16)
            y = p.rng.randrange(153, 178)
            p.box("echo_dark", a, y, 3, 183-y)
            p.oval("echo", a, y, 6, 4)
            p.box("echo_bright", a-4, y-2, 4, 1)
            p.box("echo_dark", a-6, y+2, 13, 2)
        p.lights.append((x, 170, "echo", 76))


def _mirrors(p: Panel) -> None:
    for x in (68, 231, 394, 555):
        y = p.rng.randrange(114, 145)
        for w, tone in ((37, "ink"), (33, "stone"), (31, "stone_darkest"),
                        (26, "ink"), (24, "abyss")):
            p.shape(tone, (x, y-w-30), (x+w, y-30), (x+w, y+30),
                    (x, y+30+w), (x-w, y+30), (x-w, y-30))
        for dy, w in ((-18, 11), (1, 3), (14, 5)):
            p.shape("stone_dark", (x-23, y+dy+17), (x+23, y+dy-17),
                    (x+23, y+dy-17+w), (x-23, y+dy+17+w))
        p.line("stone", (x-33, y-30), (x, y-63), (x+7, y-56))
        p.line("ink_soft", (x+23, y-22), (x+4, y+7), (x+9, y+14), (x, y+38))
        p.line("ink_soft", (x+4, y+7), (x-13, y+2))
        p.lights.append((x-24, y-35, "echo_bright", 45))


def _prison(p: Panel) -> None:
    for x, y in ((80, 114), (211, 86), (384, 123), (553, 97)):
        p.chain(x, y-22)
        for dx in range(-24, 25, 8):
            p.line("ink", (x, y-22), (x+dx, y), (x+dx, y+62), width=5)
            p.line("stone_dark", (x-1, y-22), (x+dx-1, y), (x+dx-1, y+61))
        for dy in (0, 44, 60):
            p.box("ink", x-29, y+dy, 58, 8)
            p.box("stone_dark", x-28, y+dy, 55, 2)
            for dx in (-21, -12, 12, 21):
                p.box("earth", x+dx, y+dy+3, 2, 2)
        p.lamp(x+45, y+17)


def _roots(p: Panel) -> None:
    for x in (82, 256, 404, 542):
        y = p.rng.randrange(103, 155)
        for i in range(10):
            a = x+p.rng.randrange(-72, 73)
            end = p.rng.randrange(191, 236) if i%2 else 0
            pts = [(x, y)]
            for k in range(1, 8):
                pts.append((x+(a-x)*k//7+p.rng.randrange(-12, 13),
                            y+(end-y)*k//7+p.rng.randrange(-5, 6)))
            for j in range(7):
                p.line("ink", pts[j], pts[j+1], width=12-j)
                p.line("violet_dark", pts[j], pts[j+1], width=8-j)
            p.line("violet", *pts[:p.rng.randrange(3, 8)])
        for i in range(6):
            a, b = x+p.rng.randrange(-13, 14), y+p.rng.randrange(-11, 12)
            p.oval("violet_dark", a, b, 6, 9)
            p.oval("violet", a, b, 4, 6)
            p.oval("violet_bright", a-1, b-2, 1, 2)
        p.lights.append((x, y, "violet_bright", 84))


def _sleepers(p: Panel) -> None:
    for x in range(42, WIDTH, 80):
        y = p.rng.randrange(105, 162)
        w = p.rng.randrange(13, 23)
        for dx in (-34, -11, 0, 24):
            p.line("stone_dark", (x+dx, 0), (x, y-21))
        for r, tone in ((w+2, "ink"), (w, "stone_darkest"), (w-5, "ink_soft")):
            p.oval(tone, x, y, r, r+22)
        for j in range(-26, 32, 4):
            a = round(w*math.sqrt(1-(j/(w+22))**2))
            p.line(p.rng.choice(("stone_dark", "stone", "stone_darkest")),
                   (x-a, y+j), (x-4, y+j+p.rng.randrange(-5, 6)),
                   (x+a, y+j+p.rng.randrange(-7, 8)), width=2)
        p.line("stone_light", (x-w+6, y-25), (x-w, y-5), (x-w+1, y+8))
        if x%160 == 42:
            p.lights.append((x-12, y, "flesh_light", 58))


def _mine(p: Panel) -> None:
    for x in range(0, WIDTH, 16):
        p.box("earth_dark", x, 177, 11, 11)
    p.box("stone_dark", 0, 176, WIDTH, 2)
    for x in (74, 261, 348, 531):
        p.box("earth_dark", x-37, 0, 11, 233)
        p.line("earth", (x-32, 129), (x+9, 71), width=5)
        for dx in (-18, 18):
            p.oval("ink", x+dx, 168, 9, 9)
            p.oval("stone_dark", x+dx, 168, 5, 5)
            p.oval("ink", x+dx, 168, 3, 3)
        for dx in range(-22, 23, 6):
            p.oval("ink", x+dx, 139-p.rng.randrange(9), 7, 7)
        p.shape("stone_darkest", (x-32, 136), (x+32, 136), (x+24, 162), (x-24, 162))
        for dy in (136, 154):
            p.box("earth", x-32, dy, 64, 3)
        for dx in (-21, 18):
            p.box("ink_soft", x+dx, 137, 4, 24)
            p.box("stone", x+dx, 140, 2, 2)
    for x in (119, 391, 580):
        p.lamp(x, 112)


def _gears(p: Panel) -> None:
    for x in (76, 323):
        p.box("ink", x-7, 0, 15, HEIGHT)
        p.box("earth", x-6, 0, 2, HEIGHT)
        p.chain(x+57, HEIGHT)
    for x, y, r in ((110, 74, 54), (190, 127, 36), (333, 166, 60),
                    (117, 282, 48), (285, 261, 39)):
        for i in range(20):
            angle = math.pi*i/10
            dx, dy = math.cos(angle), math.sin(angle)
            tip = x+round(dx*(r+9)), y+round(dy*(r+9))
            base = x+round(dx*(r-3)), y+round(dy*(r-3))
            p.line("earth_dark", base, tip, width=10)
            if i%4 == 0:
                p.line("earth_dark", (x, y), base, width=8)
        for tone, radius, w in (("ink", r, 14), ("earth", r, 9), ("earth_dark", r-2, 7)):
            pygame.draw.circle(p.image, color(tone), (x, y), radius, w)
        p.oval("earth", x, y, 13, 13)
        p.oval("ink", x, y, 8, 8)
        p.lights.append((x-31, y-19, "stone_light", 68))


def _spine(p: Panel) -> None:
    # Kenar omurları komşu panoya taşar.
    for x in range(-20, WIDTH+40, 40):
        y = 100+round(37*math.cos(x*math.tau/WIDTH))
        h = random.Random(x % WIDTH).randrange(25, 56)
        rib = [(x-8, y), (x+11, y+26), (x+21, y+62), (x+19, y+99), (x+11, y+116)]
        for w, tone in ((15, "ink"), (10, "stone_darkest"), (5, "violet_dark")):
            p.line(tone, *rib, width=w)
        p.line("violet", *((a-5, b) for a, b in rib[:-1]))
        p.shape("stone_darkest", (x-12, y), (x+4, y-h), (x+12, y-h-4), (x+9, y))
        p.line("violet", (x-11, y), (x+4, y-h), (x+12, y-h-4), width=2)
        p.shape("ink", (x-24, y-10), (x-6, y-18), (x+23, y-10),
                (x+21, y+13), (x-11, y+19), (x-21, y+9))
        p.shape("stone_darkest", (x-18, y-6), (x-7, y-14), (x+11, y-14),
                (x+19, y+7), (x-13, y+13))
        p.line("violet", (x-18, y-6), (x-7, y-14), (x+11, y-14), width=2)
        p.shape("ink_soft", (x-11, y+4), (x-5, y-8), (x+15, y+3))
        p.line("stone_dark", (x-9, y-11), (x-6, y-6), (x-14, y+3))
        if 0 <= x < WIDTH and x%120 == 60:
            p.lights.append((x, y-10, "violet_bright", 75))


_PAINTERS = {
    2: _descent, 3: _crypt, 4: _archive, 6: _gate, 7: _rift, 8: _paintings,
    9: _bells, 10: _bridge, 11: _mirrors, 13: _prison, 14: _roots,
    15: _sleepers, 16: _mine, 17: _gears, 18: _spine,
}


@lru_cache(maxsize=4)
def _panel(chapter: int) -> Panel:
    panel = Panel(chapter)
    _PAINTERS[chapter](panel)
    return panel


def clear_cache() -> None:
    _panel.cache_clear()


def _scroll(chapter: int, offset: Point) -> Point:
    return round(offset[0]*SCROLL), round(offset[1]*SCROLL) if chapter in TOWERS else 0


def lights(chapter: int, offset: Point) -> list[tuple[int, int, str, int]]:
    # Komşu panodaki merkez de kenardan ışık verebilir.
    sx, sy = _scroll(chapter, offset)
    result = []
    for x, y, tone, r in _panel(chapter).lights:
        left = (x-sx+r) % WIDTH - r
        top = (y-sy+r) % HEIGHT - r if chapter in TOWERS else y
        for a in range(left, INTERNAL_WIDTH+r, WIDTH):
            for b in range(top, INTERNAL_HEIGHT+r, HEIGHT):
                result.append((a, b, tone, r))
    return result


def draw_near(surface: pygame.Surface, chapter: int, near: Point) -> None:
    """Yakın siluetler de karoların, tehlikelerin ve aktörlerin gerisinde."""
    if chapter not in (2, 3, 4, 6, 7, 10, 13, 14, 15, 16, 18):
        return
    shade = color("void")
    for x in range(183-near[0]%347, INTERNAL_WIDTH+32, 347):
        if chapter in (6, 13, 16):
            for y in range(0, 120, 14):
                pygame.draw.rect(surface, shade, (x-5, y, 11, 13), 3, 4)
                surface.fill(shade, (x-2, y+10, 5, 7))
        elif chapter in (2, 3, 4):
            surface.fill(shade, (x-7, 0, 15, INTERNAL_HEIGHT))
            surface.fill(shade, (x-12, 0, 25, 85))
            surface.fill(shade, (x-11, 166, 23, 75))
        else:
            pygame.draw.polygon(surface, shade, [(x-32, 0), (x+13, 0),
                                (x-5, 67), (x+9, 91), (x, 130), (x+1, 90), (x-18, 69)])


def draw(surface: pygame.Surface, chapter: int, offset: Point, frame: int) -> None:
    if chapter not in _PAINTERS:
        return
    panel = _panel(chapter)
    sx, sy = _scroll(chapter, offset)
    surface.blits([(panel.image, (x, y))
                   for x in range(-(sx % WIDTH), INTERNAL_WIDTH, WIDTH)
                   for y in range(-(sy % HEIGHT), INTERNAL_HEIGHT, HEIGHT)], doreturn=False)
    halos = []
    wave = math.sin(frame*.035)
    for x, y, tone, r in lights(chapter, offset):
        peak = .32 + .17*wave if chapter == 14 else .25 + .03*wave
        if chapter == 11:
            size = round(3+3*wave)
            surface.fill(color("echo_bright"), (x-size, y, 2*size+1, 1))
            surface.fill(color("echo_bright"), (x, y-size, 1, 2*size+1))
        elif chapter == 7:
            drop = frame % 72
            surface.fill(color("echo"), (x, y+drop*drop//38, 1, 4))
        elif chapter == 17:
            for phase in (0, 27, 54):
                rise = (frame+phase) % 81
                radius = 9+rise//5
                peak = .23*math.sin(math.pi*rise/81)
                steam = radial_glow(radius, color(tone), peak)
                pos = x+round(6*math.sin(rise*.11))-radius, y-rise//2-radius
                halos.append((steam, pos, None, pygame.BLEND_RGB_ADD))
            continue
        halos.append((radial_glow(r, color(tone), peak), (x-r, y-r), None, pygame.BLEND_RGB_ADD))
    surface.blits(halos, doreturn=False)
