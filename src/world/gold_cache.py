"""Olumde dusen altin ve ganimetin yeniden dogmamasi (gdd §5).

`docs/gdd.md` §5: *"Altinin %30'u duser - yerde kalir, gidip alinabilir.
Dusmanlar geri gelir."* `DEATH_GOLD_LOSS_RATIO` 11.12.2026'dan beri
`config.py`'de duruyordu ve hicbir yer okumuyordu: olum kaydi diskten
yeniden okuyordu, son yazimdan beri kazanilan altinin **tamami** gidiyordu.

## Neden ikisi birlikte

Altini olumden oteye tasimak tek basina bir **ciftlik** acardi: odayi
temizle, bilerek ol, yeniden doğan dusmanlari ve yeniden kapanan
sandiklari tekrar topla. Arda (16.12.2026): *"yeniden doganlar altin
dusurmesin"*. Yani:

  * `LootLedger` - bir denemede altin vermis dusmanlari (tur + dogdugu
    yer) ve acilmis sandiklari hatirlar. Olumden sonra ayni dusman altin
    sacmaz, ayni sandik bos ve acik dogar.
  * `GoldCache` - altinin %30'u **son ayakta durulan yerde** bekler.
    Olunen yer degil: cukura dusen oyuncunun altini boslukta kalirdi.
    Alinmadan yeniden olunurse yigin kaybolur (turun bilinen kurali:
    geri donmek bir risk, bir karar olmali).

Ikisi de sahneye ait (global yok) ve `PlayScene.restart` tarafindan
denemeden denemeye tasinir. Yeni bolum = yeni defter.
"""
from __future__ import annotations

import math
from collections import Counter
from dataclasses import dataclass
from functools import lru_cache
from typing import Iterable

import pygame

from src.art import palette
from src.config import (DEATH_GOLD_LOSS_RATIO, GOLD_CACHE_GLINT_PERIOD,
                        GOLD_CACHE_PICKUP_RADIUS)

EnemyKey = tuple[str, int, int]
ChestKey = tuple[int, int]


def split_death_gold(gold: int) -> tuple[int, int]:
    """(kalan, dusen). Dusen yukari yuvarlanir - 1 altinin da bedeli var."""
    if gold <= 0:
        return max(0, gold), 0
    dropped = min(gold, int(math.ceil(gold * DEATH_GOLD_LOSS_RATIO)))
    return gold - dropped, dropped


def enemy_key(enemy) -> EnemyKey | None:
    """Dusmanin denemeler arasi kimligi. Kimligi olmayan (cagrilan) yok."""
    return getattr(enemy, "spawn_key", None)


def chest_key(chest) -> ChestKey:
    return int(chest.x), int(chest.feet_y)


class LootLedger:
    """Bu bolumde altin vermis kaynaklar - olumu atlatir."""

    def __init__(self) -> None:
        self._claimed: Counter[EnemyKey] = Counter()
        self._this_attempt: Counter[EnemyKey] = Counter()
        self._chests: set[ChestKey] = set()
        self._once: set[str] = set()

    def new_attempt(self) -> None:
        """Olum: dusmanlar yeniden dogdu, sayac bastan."""
        self._this_attempt = Counter()

    def claim_enemy(self, enemy) -> bool:
        """Dusman altin verebilir mi? Verebiliyorsa hakki dusulur.

        Sayac, ayni noktada dogan iki ayni tur dusmani da ayirir: ilk
        denemede ikisi de olduyse ikinci denemede ikisi de bos gelir.
        """
        key = enemy_key(enemy)
        if key is None:
            return True
        self._this_attempt[key] += 1
        if self._this_attempt[key] <= self._claimed[key]:
            return False
        self._claimed[key] = self._this_attempt[key]
        return True

    def claim_once(self, key: str) -> bool:
        """Tek seferlik odul (boss altini, erzak). Ilk cagri True."""
        if key in self._once:
            return False
        self._once.add(key)
        return True

    def remember_chests(self, chests: Iterable) -> None:
        """Acilmis sandiklari not et - olumden HEMEN once cagrilir."""
        for chest in chests:
            if chest.opened:
                self._chests.add(chest_key(chest))

    def empty_chests(self, chests: Iterable,
                     owned_charms: Iterable[str] = ()) -> None:
        """Yeniden kurulan bolumde altin vermis sandiklari bosalt.

        Tilsimli sandik **kapali** birakiliyor, yalnizca altini sifir:
        tilsim kaydin bir parcasi ve olum kaydi diskten okudugu icin
        yazilmadan once kazanilan tilsim geri gitmis olabilir - sandik
        acik dogsaydi o tilsim bu kosuda bir daha alinamazdi. Tilsim
        kayitta ZATEN varsa (`owned_charms`) sandik acik dogar.
        """
        owned = set(owned_charms)
        for chest in chests:
            if chest_key(chest) not in self._chests:
                continue
            chest.gold = 0
            charm = getattr(chest, "charm", "")
            if not charm or charm in owned:
                chest.opened = True

    # --- Kalicilik (Faz 1, 16.12.2026) ------------------------------------
    # Defter yalnizca bellekteydi: olum `restart` onu tasiyordu ama
    # duraklat > ANA MENU > DEVAM ET sahneyi kayittan kuruyor ve defter
    # bos geliyordu. Altin kayitta kaldigi icin ayni sandik ve ayni boss
    # odulu ikinci kez alinabiliyordu - sinirsiz altin.
    def to_json(self) -> dict[str, list]:
        """Kayit bayragina yazilacak sade hal (JSON uyumlu)."""
        return {
            "chests": sorted([x, y] for x, y in self._chests),
            "once": sorted(self._once),
            "enemies": sorted([kind, x, y, count]
                              for (kind, x, y), count in self._claimed.items()
                              if count > 0),
        }

    @classmethod
    def from_json(cls, raw: object) -> "LootLedger":
        """Bayraktan defter. Bozuk/eksik veri bos defter demek - cokme yok."""
        ledger = cls()
        if not isinstance(raw, dict):
            return ledger
        for item in raw.get("chests", ()) or ():
            if isinstance(item, (list, tuple)) and len(item) == 2:
                ledger._chests.add((int(item[0]), int(item[1])))
        for key in raw.get("once", ()) or ():
            if isinstance(key, str):
                ledger._once.add(key)
        for item in raw.get("enemies", ()) or ():
            if isinstance(item, (list, tuple)) and len(item) == 4:
                kind, x, y, count = item
                ledger._claimed[(str(kind), int(x), int(y))] = int(count)
        return ledger


@dataclass
class GoldCache:
    """Olunce yerde kalan altin."""
    x: float
    feet_y: float
    amount: int

    def touches(self, x: float, y: float) -> bool:
        return math.hypot(self.x - x, self.feet_y - y) <= GOLD_CACHE_PICKUP_RADIUS


@lru_cache(maxsize=1)
def _pile_sprite() -> pygame.Surface:
    """7x5 sikke yigini - bir kez uretilir (CLAUDE.md 4), isik sol ustten."""
    gold = palette.color("gold")
    dark = palette.color("ember_dark")
    light = palette.color("white_flash")
    surf = pygame.Surface((7, 5), pygame.SRCALPHA)
    # Alt sira uc sikke, ustte bir tane; koyu kenar sag altta.
    for cx, cy in ((1, 3), (3, 3), (5, 3), (3, 1)):
        surf.fill(dark, (cx - 1, cy, 3, 2))
        surf.fill(gold, (cx - 1, cy - 1, 2, 2))
    surf.set_at((2, 0), light)
    return surf.convert_alpha() if pygame.display.get_surface() else surf


def draw_cache(surface: pygame.Surface, cache: GoldCache,
               offset: tuple[int, int], frame: int) -> None:
    """Yigin + periyodik parilti. Parilti tek piksel - dikkat cekmeli ama
    zemindeki bir tile'la yarismamali."""
    ox, oy = offset
    x = int(cache.x) - ox
    y = int(cache.feet_y) - oy
    pile = _pile_sprite()
    surface.blit(pile, (x - pile.get_width() // 2, y - pile.get_height()))
    phase = frame % GOLD_CACHE_GLINT_PERIOD
    if phase < 6:
        glint = palette.color("white_flash")
        rise = phase // 2
        surface.fill(glint, (x - 1, y - 7 - rise, 1, 1))
        if phase in (2, 3):
            surface.fill(glint, (x - 2, y - 8 - rise, 3, 1))
            surface.fill(glint, (x - 1, y - 9 - rise, 1, 3))
