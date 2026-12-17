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

from functools import lru_cache

import numpy as np
import pygame

from src.art import palette
from src.art.glow import radial_glow

SHAFT_WIDTH = 44          # piksel - zeminde; isik yaricapi (22) x 2 ile ayni
SHAFT_TOP_WIDTH = 12      # catlakta
SHAFT_PEAK = 0.26         # merkez cizgideki isik gucu (0..1)
POOL_RADIUS = 26          # zemindeki isik havuzu
POOL_PEAK = 0.30
MOTE_COUNT = 5
MOTE_PERIOD = 240         # bir zerrenin tepeden zemine inme suresi (kare)


def clear_cache() -> None:
    _shaft.cache_clear()


@lru_cache(maxsize=4)
def _shaft(height: int) -> pygame.Surface:
    """Asagi dogru genisleyen yumusak huzme. Kenarlar karesel duser."""
    colour = np.array(palette.color("bone"), dtype=np.float32)
    rgb = np.zeros((SHAFT_WIDTH, height, 3), dtype=np.float32)
    xs = np.arange(SHAFT_WIDTH, dtype=np.float32) - (SHAFT_WIDTH - 1) * 0.5
    for y in range(height):
        t = y / max(1, height - 1)
        half = (SHAFT_TOP_WIDTH + (SHAFT_WIDTH - SHAFT_TOP_WIDTH) * t) * 0.5
        across = np.clip(1.0 - np.abs(xs) / half, 0.0, 1.0) ** 1.5
        # Catlakta parlak, asagi indikce biraz sonuyor - ama zemine ulasiyor.
        power = SHAFT_PEAK * (1.0 - 0.35 * t)
        rgb[:, y, :] = across[:, None] * power * colour[None, :]
    surface = pygame.Surface((SHAFT_WIDTH, height))
    pygame.surfarray.blit_array(surface, rgb.astype(np.uint8))
    return surface.convert() if pygame.display.get_surface() else surface


def draw(surface: pygame.Surface, offset: tuple[int, int], x: float,
         top: float, floor: float, frame: int) -> None:
    """Huzmeyi (dunya) `x`te, `top` tavandan `floor` zemine ciz."""
    ox, oy = offset
    sx = int(x) - ox
    if sx < -SHAFT_WIDTH or sx > surface.get_width() + SHAFT_WIDTH:
        return
    height = max(1, int(floor - top))
    sy = int(top) - oy
    surface.blit(_shaft(height), (sx - SHAFT_WIDTH // 2, sy),
                 special_flags=pygame.BLEND_RGB_ADD)
    pool = radial_glow(POOL_RADIUS, palette.color("bone"), peak=POOL_PEAK)
    floor_y = int(floor) - oy
    surface.blit(pool, (sx - POOL_RADIUS, floor_y - POOL_RADIUS),
                 area=pygame.Rect(0, 0, POOL_RADIUS * 2, POOL_RADIUS),
                 special_flags=pygame.BLEND_RGB_ADD)
    # Catlagin kendisi: tavanda iki piksellik parlak yarik.
    surface.fill(palette.color("stone_light"), (sx - 2, sy, 4, 1))
    surface.fill(palette.color("bone"), (sx - 1, sy, 2, 1))
    _draw_motes(surface, sx, sy, height, frame)


def _draw_motes(surface: pygame.Surface, sx: int, sy: int, height: int,
                frame: int) -> None:
    """Huzmede yavasca inen toz zerreleri - isigin "hava" oldugunu soyler."""
    colour = palette.color("stone_light")
    for index in range(MOTE_COUNT):
        phase = (frame + index * (MOTE_PERIOD // MOTE_COUNT)) % MOTE_PERIOD
        y = sy + int(height * phase / MOTE_PERIOD)
        sway = ((frame // 20 + index * 3) % 5) - 2
        x = sx + (index * 5) % 9 - 4 + sway // 2
        surface.fill(colour, (x, y, 1, 1))
