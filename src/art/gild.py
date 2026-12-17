"""Bitirici savurma izi - AI karelerinde pirinc.

## Neden

Prosedurel karakterde bitirici vurusun izi ALTIN cizilir (`player_anim.
_feed_trail`: `trail.chain = "brass"`), normal vurusunki kemik beyazi. Bu,
zincirin ucuncu vurusunun agirligini (7 kare hitstop, iptal edilemez -
`docs/dovus-sistemi.md`) gozle okutuyordu.

AI seridinde iz karenin ICINDE (smear) ve prosedurel iz kapali
(`sprite_override.has_strips`) - 16.12.2026'dan beri bitirici izi de
beyazdi (DEVIR r5 onerisi 2).

## Nasil

Bitirici durum adina bagli DEGIL: baltada bitirici `attack2`, orakta
dorduncu vurus ama oynatilan `attack3` ucuncuyle ayni. O yuzden ice
aktarmada degil, cizimde: `Animator.render(gild=True)` bitirici sirasinda
ham kareyi bu modulden geciriyor.

Izin pikselleri: govdenin DISINDA kalan acik tonlar. Govde = opak maskenin
morfolojik acilisi (yaricap `BODY_RADIUS`); savurma yayi ve bicak ince oldugu icin
acilistan sag cikmiyor, kurk/zirh/yuz kalin oldugu icin cikiyor. Acik
tonlar pirinc zincirine (`palette.json` "brass") esleniyor - palet ici.
"""
from __future__ import annotations

import numpy as np
import pygame

from src.art import palette

BODY_RADIUS = 3
# Bu renge DEGEN acik pikseller iz degil: Ardo'nun kurk kenari (ic tonu
# `stone_light`, isik kenari `bone` - `import_heroes.GREY_BANDS`) turuncu benek
# oluyordu.
KEEP_NEXT_TO = "stone_light"
# Iz renkleri -> pirinc zinciri (parlak -> koyu): en parlak altin, kemik
# turuncunun acigi. Celik grisi (bicak govdesi) dokunulmuyor.
GILD_MAP: tuple[tuple[str, str], ...] = (
    ("white_flash", "gold"),
    ("bone", "ember_light"),
)

_cache: dict[int, tuple[pygame.Surface, pygame.Surface]] = {}


def clear_cache() -> None:
    _cache.clear()


def _box(mask: np.ndarray, radius: int) -> np.ndarray:
    """Her pikselin (2r+1) karelik komsulugundaki dolu sayisi."""
    size = 2 * radius + 1
    padded = np.pad(mask.astype(np.int32), radius + 1)[:-1, :-1]
    total = padded.cumsum(0).cumsum(1)
    return (total[size:, size:] - total[:-size, size:]
            - total[size:, :-size] + total[:-size, :-size])


def body_mask(solid: np.ndarray, radius: int = BODY_RADIUS) -> np.ndarray:
    """Acilis: `radius`tan ince parcalar (iz, bicak) duser, govde kalir."""
    full = (2 * radius + 1) ** 2
    eroded = _box(solid, radius) == full
    return _box(eroded, radius) > 0


def _gild(image: pygame.Surface) -> pygame.Surface:
    result = image.copy()
    rgb = pygame.surfarray.pixels3d(result)
    alpha = pygame.surfarray.pixels_alpha(result)
    outside = (alpha > 0) & ~body_mask(alpha > 0)
    near = _box(np.all(rgb == palette.color(KEEP_NEXT_TO), axis=-1), 1) > 0
    outside &= ~near
    for source, target in GILD_MAP:
        hit = outside & np.all(rgb == palette.color(source), axis=-1)
        rgb[hit] = palette.color(target)
    del rgb, alpha
    return result


def gilded(image: pygame.Surface) -> pygame.Surface:
    """`image`in bitirici kopyasi - kaynak kare basina bir kez uretilir.

    Anahtar `id`; deger kaynagi da tutuyor ki id baska bir yuzeye
    gecmesin (kaynak kareler atlasta sabit, yani onbellek sinirli).
    """
    hit = _cache.get(id(image))
    if hit is not None and hit[0] is image:
        return hit[1]
    result = _gild(image)
    _cache[id(image)] = (image, result)
    return result
