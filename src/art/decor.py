"""Bolum dekoru: zincir, kafes, sancak, kemik, mum dibi (Faz 6).

`docs/plan-buyuk-gecis.md` FAZ 6 "Dekor seti". Karo suslerinden
(`tileset._prop_top/_prop_hang`, en fazla 8 px) buyuk ama ayni kurallar:

  * **Kodla uretilir**, bir kez, onbellekte (CLAUDE.md §4, §6).
  * Renkler paletten; dekor TASTAN KOYU - karoyla yarismaz, arka planin
    bir parcasi gibi okunur. Isik sol ustten.
  * Karolarla ayni gecisle, **aktorlerin arkasinda** cizilir: hicbir
    dusmanin tell'ini ortmez.
  * Carpismasi yok, oynanisa dokunmaz.
  * Yerlestirme dunya koordinatindan hash: kamera donunce ayni yerde.

## Okunurluk siniri

Sarkan dekor yalnizca altinda en az `HANG_CLEARANCE` bos hucre olan
tavana asilir: 2 karolik koridorda (oyunun en dar gecidi, CLAUDE.md §6)
zincir sallanmaz. Yerdeki dekor yalnizca ustunde iki bos hucre olan
zemine konur. Mum dibi **sonmus** (alevsiz): B3'un mesale ekonomisinde
yanan bir mum oynanabilir bir isik kaynagi sanilirdi.
"""
from __future__ import annotations

from dataclasses import dataclass
from functools import lru_cache

import pygame

from src.art import palette
from src.config import TILE_SIZE

HANG_CLEARANCE = 4      # Sarkan dekorun altinda gereken bos hucre
STAND_CLEARANCE = 2     # Yerdeki dekorun ustunde gereken bos hucre

HANGING = ("chain", "cage", "banner")
STANDING = ("bones", "stub", "crate")


@dataclass(frozen=True)
class DecorSet:
    """Bir bolumun dekor dili: hangi parcalar, ne siklikta."""
    hanging: tuple[str, ...] = ()
    standing: tuple[str, ...] = ()
    hang_every: int = 11
    stand_every: int = 9


# Bolum kimligiyle ayni yerden: fonun anlattigini dekor tekrar eder.
# Bos set = dekor yok (B1 yuzey, B12 kendi dunyasi).
CHAPTER_DECOR: dict[int, DecorSet] = {
    2: DecorSet(hanging=("chain",), standing=("bones",), hang_every=14),
    3: DecorSet(standing=("bones", "stub"), stand_every=7),
    4: DecorSet(hanging=("banner",), standing=("stub", "crate")),
    5: DecorSet(hanging=("chain",), hang_every=8),
    6: DecorSet(hanging=("banner", "chain"), standing=("bones",)),
    7: DecorSet(standing=("bones",), stand_every=13),
    8: DecorSet(standing=("stub",), stand_every=12),
    9: DecorSet(hanging=("chain",), hang_every=8),
    10: DecorSet(hanging=("chain",), standing=("bones",), hang_every=15),
    11: DecorSet(standing=("stub",)),
    13: DecorSet(hanging=("cage", "chain"), standing=("bones",), hang_every=9),
    14: DecorSet(standing=("bones",), stand_every=12),
    15: DecorSet(standing=("bones",)),
    16: DecorSet(hanging=("chain",), standing=("bones", "crate"), stand_every=7),
    17: DecorSet(hanging=("chain", "cage"), hang_every=8),
    18: DecorSet(standing=("bones",), stand_every=6),
}
NO_DECOR = DecorSet()


def set_for(chapter: int) -> DecorSet:
    return CHAPTER_DECOR.get(chapter, NO_DECOR)


def _seed(tx: int, ty: int, salt: int) -> int:
    return ((tx * 2654435761) ^ (ty * 40503) ^ salt) & 0xFFFFFFFF


def pick(decor: DecorSet, tx: int, ty: int, hanging: bool) -> str:
    """Bu karoda dekor var mi - varsa turu. Bos dize: yok."""
    kinds = decor.hanging if hanging else decor.standing
    every = decor.hang_every if hanging else decor.stand_every
    if not kinds or every <= 0:
        return ""
    seed = _seed(tx, ty, 0x9E37 if hanging else 0x7F4A)
    if (seed >> 5) % every:
        return ""
    return kinds[(seed >> 11) % len(kinds)]


def variant_of(tx: int, ty: int) -> int:
    return (_seed(tx, ty, 0x1234) >> 9) % 3


# --- Sprite'lar ----------------------------------------------------------------
def _col(name: str) -> tuple[int, int, int]:
    return palette.color(name)


def _finish(surf: pygame.Surface) -> pygame.Surface:
    return surf.convert_alpha() if pygame.display.get_surface() else surf


def _chain(variant: int) -> pygame.Surface:
    """Sarkan zincir: halkalar donusumlu yuz/kenar, ucta kanca."""
    length = 18 + variant * 5
    surf = pygame.Surface((5, length), pygame.SRCALPHA)
    for y in range(0, length - 3, 3):
        if (y // 3) % 2 == 0:
            surf.fill(_col("stone_darkest"), (1, y, 3, 3))
            surf.set_at((1, y), _col("stone_dark"))
            surf.set_at((2, y + 1), (0, 0, 0, 0))
        else:
            surf.fill(_col("stone_darkest"), (2, y, 1, 3))
    hook = length - 3
    surf.fill(_col("stone_dark"), (2, hook, 1, 2))
    surf.fill(_col("stone_darkest"), (3, hook + 1, 1, 2))
    surf.set_at((1, hook + 2), _col("stone_darkest"))
    surf.fill(_col("stone_dark"), (1, hook + 2, 3, 1))
    surf.set_at((1, hook + 1), _col("stone"))
    return surf


def _cage(variant: int) -> pygame.Surface:
    """Zincirde asili kafes: dikey parmaklik, ust kubbe, bos ici."""
    chain = 6 + variant * 3
    surf = pygame.Surface((11, chain + 14), pygame.SRCALPHA)
    surf.fill(_col("stone_darkest"), (5, 0, 1, chain))
    top = chain
    surf.fill(_col("stone_darkest"), (2, top, 7, 1))
    surf.fill(_col("stone_dark"), (3, top, 4, 1))
    for x in (1, 3, 5, 7, 9):
        surf.fill(_col("stone_darkest"), (x, top + 1, 1, 12))
    surf.fill(_col("stone_dark"), (1, top + 1, 1, 6))     # sol ust isik
    surf.fill(_col("stone_darkest"), (0, top + 12, 11, 2))
    return surf


def _banner(variant: int) -> pygame.Surface:
    """Yirtik sancak: cubuk + kan koyusu kumas, alt kenar disli."""
    height = 16 + variant * 3
    surf = pygame.Surface((10, height), pygame.SRCALPHA)
    surf.fill(_col("earth_dark"), (0, 0, 10, 1))
    surf.fill(_col("blood_dark"), (1, 1, 8, height - 4))
    surf.fill(_col("blood"), (1, 1, 2, height - 6))       # sol kenar isikta
    surf.fill(_col("ink"), (7, 2, 2, height - 6))         # sag kivrim golgede
    # Disli alt kenar: uzun ve kisa sacaklar.
    for x, extra in ((1, 3), (3, 1), (5, 2 + variant % 2), (7, 0)):
        surf.fill(_col("blood_dark"), (x, height - 3, 2, extra))
    # Soluk arma: ortada tek koyu baklava.
    mid = 2 + (height - 6) // 2
    surf.set_at((5, mid - 1), _col("ink"))
    surf.fill(_col("ink"), (4, mid, 3, 1))
    surf.set_at((5, mid + 1), _col("ink"))
    surf.fill(_col("earth"), (4, mid - 3, 1, 2))
    surf.fill(_col("earth"), (4, mid + 2, 1, 4 + variant))
    surf.fill(_col("stone_dark"), (0, 0, 10, 1))
    return surf


def _bones(variant: int) -> pygame.Surface:
    """Yerde kemik yigini: kafatasi + capraz uzun kemik."""
    surf = pygame.Surface((12, 6), pygame.SRCALPHA)
    # Kemik `bone` degil `stone`: tastan parlak olsaydi arka plan degil
    # toplanabilir bir esya gibi okunurdu.
    bone, shade = _col("stone"), _col("stone_dark")
    # Uzun kemik (yatik), uclari yumru.
    surf.fill(shade, (1, 4, 9, 1))
    surf.fill(bone, (1, 3, 9, 1))
    for x in (0, 10):
        surf.fill(bone, (x, 2 + variant % 2, 2, 2))
    if variant != 1:
        # Kafatasi: sol ust isik, iki koyu goz.
        sx = 3 + variant
        surf.fill(shade, (sx, 1, 5, 4))
        surf.fill(bone, (sx, 0, 4, 4))
        surf.set_at((sx + 1, 2), _col("ink"))
        surf.set_at((sx + 3, 2), _col("ink"))
        surf.fill(shade, (sx + 1, 4, 3, 2))
        surf.set_at((sx + 2, 3), _col("ink"))
        surf.fill(_col("stone_light"), (sx + 1, 0, 2, 1))
    return surf


def _stub(variant: int) -> pygame.Surface:
    """Sonmus mum dibi: erimis balmumu birikintisi, kararmis fitil."""
    surf = pygame.Surface((8, 7), pygame.SRCALPHA)
    wax, shade = _col("stone"), _col("stone_dark")
    heights = ((1, 4), (4, 6), (6, 3)) if variant != 2 else ((2, 5), (5, 3))
    for x, h in heights:
        surf.fill(shade, (x, 7 - h, 2, h))
        surf.fill(wax, (x, 7 - h, 1, h - 1))
        surf.set_at((x, 6 - h), _col("ink"))             # kararmis fitil
        surf.set_at((x, 7 - h), _col("stone_light"))
        if variant == 1:
            surf.set_at((x, 6 - h), _col("earth_dark"))
    surf.fill(shade, (0, 6, 8, 1))                        # akmis balmumu
    return surf


def _crate(variant: int) -> pygame.Surface:
    """Kapaksız çapraz kuşaklı yük kasası. Sandığın altın kilidi yok."""
    h = 11 + variant * 2
    surf = pygame.Surface((15, h), pygame.SRCALPHA)
    surf.fill(_col("ink"))
    surf.fill(_col("earth_dark"), (1, 1, 13, h - 2))
    for x in (4, 8, 12):
        surf.fill(_col("ink"), (x, 2, 1, h - 4))
    for y in (1, h - 3):
        surf.fill(_col("earth"), (1, y, 13, 1))
        surf.set_at((2, y), _col("stone"))
        surf.set_at((12, y), _col("stone_darkest"))
    pygame.draw.line(surf, _col("earth"), (2, h - 4), (12, 2))
    if variant == 2:
        pygame.draw.line(surf, _col("earth"), (2, 2), (12, h - 4))
    return surf


_MAKERS = {"crate": _crate, "chain": _chain, "cage": _cage, "banner": _banner,
           "bones": _bones, "stub": _stub}


@lru_cache(maxsize=64)
def sprite(kind: str, variant: int) -> pygame.Surface:
    """Bir kez uretilen dekor sprite'i (renk korlugu degisince temizlenir)."""
    return _finish(_MAKERS[kind](variant))


def clear_cache() -> None:
    sprite.cache_clear()


def placement(kind: str, image: pygame.Surface, x: int, y: int,
              hanging: bool) -> tuple[int, int]:
    """Karo ekran konumundan sprite konumu: tavana yapisik ya da zemine
    oturmus, karonun ortasinda."""
    left = x + (TILE_SIZE - image.get_width()) // 2
    if hanging:
        return left, y + TILE_SIZE
    return left, y - image.get_height()
