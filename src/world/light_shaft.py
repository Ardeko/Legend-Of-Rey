"""Tavandaki catlaktan sizan isik huzmesi - B11 giris odasi (16.12.2026).

Arda: *"aynali bolumun basindaki ilk dusmani kesemiyorum"*. Golge
Suruklenen yalnizca isikta hasar aliyor ve giris odasinda **hic isik
yoktu**: kural ipucu *"isiga cek"* diyordu, cekilecek isik yoktu. Ders
"kilic bosa gider" olarak kaliyor; huzme dersi **cozulebilir** yapiyor -
yaratik oyuncuya yururken isiga girip donuyor ve kesilebiliyor.

Cizim eklemeli (`BLEND_RGB_ADD`), meşale halesiyle ayni yol; yuzeyler bir
kez uretilip onbellekte (`CLAUDE.md` 4). Zerreler deterministik - kareden
turuyor, rastgele sayi yok.
"""
from __future__ import annotations

import math
from functools import lru_cache

import numpy as np
import pygame

from src.art import palette
from src.config import TILE_SIZE
from src.art.glow import radial_glow

SHAFT_WIDTH = 44          # piksel - zeminde; isik yaricapi (22) x 2 ile ayni
SHAFT_TOP_WIDTH = 12      # catlakta
SHAFT_PEAK = 0.26         # merkez cizgideki isik gucu (0..1)
POOL_RADIUS = 26          # zemindeki isik havuzu
POOL_PEAK = 0.30
PULSE_PERIOD = 150  # 60 kare/s ile bir nefes 2,5 saniye
MOTE_COUNT = 5
MOTE_PERIOD = 240         # bir zerrenin tepeden zemine inme suresi (kare)


def clear_cache() -> None:
    _shaft.cache_clear()
    _gain.cache_clear()


@lru_cache(maxsize=16)
def _gain(tone: str) -> float:
    """Rengi koruyarak sütun ve havuzun parlaklığını B11'e yaklaştır."""
    def luma(name: str) -> int:
        r, g, b = palette.color(name)
        return 30*r + 59*g + 11*b

    return luma("bone") / max(1, luma(tone))


@lru_cache(maxsize=256)
def _shaft(height: int, tone: str = "bone", style: str = "puzzle") -> pygame.Surface:
    """Asagi dogru genisleyen yumusak huzme. Kenarlar karesel duser."""
    colour = np.array(palette.color(tone), dtype=np.float32)
    width = {"rift": 22, "sky": 86, "bars": 58, "well": 68}.get(style, SHAFT_WIDTH)
    opening = {"rift": 5, "sky": 14, "bars": 24, "well": 29}.get(style, SHAFT_TOP_WIDTH)
    peak = SHAFT_PEAK * _gain(tone)
    xs = np.arange(width, dtype=np.float32) - (width - 1) * 0.5
    t = np.arange(height, dtype=np.float64) / max(1, height - 1)
    half = ((opening + (width - opening) * t) * .5).astype(np.float32)
    distance = np.abs(xs[:, None]) / half
    across = np.clip(1.0 - distance, 0.0, 1.0) ** 1.5
    if style != "puzzle":
        # İnce yarıkta da merkezdeki iki piksel doğrudan ışık alır.
        across = np.maximum(across, np.clip(1.1 - distance * .95, 0, 1) ** 2)
    if style in ("bars", "grate"):
        # Kirişle birlikte genişleyen parmaklık gölgeleri.
        across *= np.where((distance * 3 + .5) % 1 < .25, .21, 1.0)
    power = (peak * (1.0 - .35 * t)).astype(np.float32)
    rgb = (across * power)[:, :, None] * colour
    surface = pygame.Surface((width, height))
    pygame.surfarray.blit_array(surface, rgb.astype(np.uint8))
    return surface.convert() if pygame.display.get_surface() else surface


def draw(surface: pygame.Surface, offset: tuple[int, int], x: float,
         top: float, floor: float, frame: int, *, tone: str = "bone",
         style: str = "puzzle", budget: int = MOTE_COUNT) -> int:
    """Huzmeyi (dunya) `x`te, `top` tavandan `floor` zemine ciz."""
    ox, oy = offset
    sx = int(x) - ox
    if sx < -SHAFT_WIDTH or sx > surface.get_width() + SHAFT_WIDTH:
        return 0
    height = max(1, int(floor - top))
    sy = int(top) - oy
    if sy >= surface.get_height() or sy + height < 0:
        return 0
    beam = _shaft(height, tone, style)
    surface.blit(beam, (sx - beam.get_width() // 2, sy),
                 special_flags=pygame.BLEND_RGB_ADD)
    pulse = 0.0
    if style == "puzzle":
        pulse = .5 - .5 * math.cos(math.tau * frame / PULSE_PERIOD)
    pool = radial_glow(POOL_RADIUS, palette.color(tone),
                       peak=POOL_PEAK * _gain(tone) + .12 * pulse)
    floor_y = int(floor) - oy
    surface.blit(pool, (sx - POOL_RADIUS, floor_y - POOL_RADIUS),
                 area=pygame.Rect(0, 0, POOL_RADIUS * 2, POOL_RADIUS),
                 special_flags=pygame.BLEND_RGB_ADD)
    _source(surface, sx, sy, style, tone)
    if style == "puzzle":
        _puzzle_mark(surface, sx, floor_y, pulse)
    # Uzun kuyuda ekran başına aynı yoğunluk. Bütçe aşılırsa önce toz azalır.
    count = min(max(0, budget), MOTE_COUNT * max(1, height // 200))
    _draw_motes(surface, sx, sy, height, frame, count, "stone_light")
    return count


def _puzzle_mark(surface: pygame.Surface, x: int, floor: int, pulse: float) -> None:
    """Yalnızca B11. Baklava ve iki uç, durağan karede de havuzu ayırır."""
    y = floor - 9
    radius = 4 + round(3 * pulse)
    edge = palette.color("bone")
    pygame.draw.lines(surface, edge, True, [(x, y-radius), (x+radius, y),
                                           (x, y+radius), (x-radius, y)])
    surface.fill(palette.color("white_flash"), (x-1, y-1, 3, 3))
    for side in (-1, 1):
        tip = x + side * (SHAFT_WIDTH // 2 - 1)
        pygame.draw.lines(surface, edge, False, [(tip, floor-5), (tip, floor-2),
                                                (tip-side*6, floor-2)])


def _source(surface: pygame.Surface, x: int, y: int, style: str, tone: str) -> None:
    if style == "sky":
        return  # Ay veya güneş zaten gökyüzünde.
    if style == "puzzle":
        surface.fill(palette.color("stone_light"), (x-2, y, 4, 1))
        surface.fill(palette.color("bone"), (x-1, y, 2, 1))
    elif style in ("bars", "grate", "well"):
        w = {"bars": 14, "grate": 8, "well": 20}[style]
        h = 14 if style == "bars" else 4
        surface.fill(palette.color("ink"), (x-w-2, y, 2*w+4, h+2))
        surface.fill(palette.color("stone_dark"), (x-w, y, 2*w, h))
        step = 4 if style == "bars" else 3
        for a in range(x-w+1, x+w, step):
            surface.fill(palette.color("stone_light"), (a, y, 2, h))
        surface.fill(palette.color(tone), (x-w+2, y+h, 2*w-4, 1))
    else:
        pygame.draw.lines(surface, palette.color("ink"), False,
                          [(x-9, y), (x-4, y+3), (x+4, y+1), (x+8, y+3)], 3)
        pygame.draw.lines(surface, palette.color(tone), False,
                          [(x-6, y), (x-3, y+2), (x+3, y)])


def _draw_motes(surface: pygame.Surface, sx: int, sy: int, height: int,
                frame: int, count: int, tone: str) -> None:
    """Huzmede yavasca inen toz zerreleri - isigin "hava" oldugunu soyler."""
    colour = palette.color(tone)
    for index in range(count):
        phase = (frame + index * (MOTE_PERIOD // count)) % MOTE_PERIOD
        y = sy + int(height * phase / MOTE_PERIOD)
        sway = ((frame // 20 + index * 3) % 5) - 2
        x = sx + (index * 5) % 9 - 4 + sway // 2
        surface.fill(colour, (x, y, 1, 1))


# Karo sütunu, tavanın altı ve ilk döşeme. Kulelerde her kat ayrı.
_OPENINGS = {
    2: ("stone_light", "crack", (4, 14, (9, 34, 72, 106, 127, 170)), (7, 14, (191,))),
    3: ("gold", "grate", (4, 14, (12, 39, 101, 136, 159, 192)), (3, 14, (65,))),
    4: ("gold", "crack", (4, 14, (14, 35, 51, 97)), (3, 11, (72,))),
    5: ("echo_bright", "grate", (3, 14, (12,)), (2, 14, (30, 44)), (3, 13, (72,))),
    6: ("stone_light", "bars", (3, 14, (10, 34, 56, 76)), (2, 14, (101,))),
    7: ("echo_bright", "rift", (3, 14, (14, 39, 52, 83, 107))),
    9: ("flesh_light", "crack", (2, 13, (14,)), (14, 21, (12,)),
        (22, 29, (14,)), (30, 37, (12,)), (38, 45, (10,))),
    12: ("echo_bright", "well", (2, 64, (15,))),
    13: ("bone", "bars", (3, 14, (9, 30, 53, 78, 102)), (2, 14, (124, 157))),
    14: ("violet_bright", "crack", (3, 14, (12, 39, 64, 88, 109)), (2, 14, (138,))),
    16: ("gold", "grate", (3, 14, (10, 37, 57, 79, 97, 124, 151))),
    17: ("stone_light", "grate", (3, 15, (5, 17)), (16, 21, (15,)),
         (22, 27, (10,)), (28, 33, (15,)), (34, 39, (10,)), (40, 45, (16,))),
}


def draw_decor(surface: pygame.Surface, offset: tuple[int, int], chapter: int,
               frame: int, budget: int, water_y: int | None = None) -> int:
    """Yalnızca çizim. LightState değişmez. Kullanılan zerre sayısını döndürür."""
    if chapter not in _OPENINGS:
        return 0
    tone, style, *bands = _OPENINGS[chapter]
    used = 0
    budget = max(0, budget)
    for top, floor, columns in bands:
        bottom = floor * TILE_SIZE
        if water_y is not None:
            bottom = min(bottom, water_y)
        for column in columns:
            x = column * TILE_SIZE + TILE_SIZE // 2
            used += draw(surface, offset, x, top*TILE_SIZE, bottom, frame+x,
                         tone=tone, style=style, budget=budget-used)
    return used


def shimmer(surface: pygame.Surface, offset: tuple[int, int], level: int, frame: int) -> None:
    """Sarnıçta dalganın üstünde kırılan küçük yansımalar."""
    ox, oy = offset
    for _, floor, columns in _OPENINGS[5][2:]:
        if level >= floor*TILE_SIZE:
            continue
        for column in columns:
            x = column*TILE_SIZE + TILE_SIZE//2 - ox
            if -20 <= x < surface.get_width()+20:
                for i in range(4):
                    shift = (frame//5 + i*7 + column) % 15 - 7
                    surface.fill(palette.color("echo_bright" if i == 0 else "echo"),
                                 (x+shift-5, level-oy+i*2, 10-2*i, 1))
