"""Gizli alan sayaci - bolum basina EN IYI sonuc, toplam tek kaynaktan.

## Neden ayri modul (11.12.2026)

Sayac on yedi bolumde ayri ayri `data.secrets_found += ...` diye
tutuluyordu ve uc ayri hata ayni satirdan cikiyordu:

  * **Tekrar oynamak sayaci sisiriyordu.** Bolumu ikinci kez bitiren
    oyuncu ayni sirri ikinci kez "buluyordu".
  * **B5-B17 toplami hic yazmiyordu.** Yalniz B2/B3/B4 `secrets_total`'a
    ekliyordu; menude Arda'nin gercek kaydi **"Gizli 4/2"** gosteriyordu.
  * **B12 izleri sirlara karisiyordu.** O bolumun kendi yorumu "sirlar
    degil, IZLER" diyor - anlam baska, sayac ayni alandi.

Artik her bolum sonucunu `record()` ile birakiyor; kayit bolum basina en
iyi sonucu bayrakta tutuyor ve iki alan bu bayraklardan **turetiliyor**.
Toplam, oda verisindeki `SECRETS_TOTAL` sabitlerinin toplami: oyuncu menude
"oyunun butun sirlarindan kacini buldum" okuyor.
"""
from __future__ import annotations

import importlib
from functools import lru_cache
from typing import Any

from src.scenes.catalog import CHAPTER_COUNT

FOUND_PREFIX = "secrets:"           # bayrak: "secrets:7" -> o bolumde en iyi
LEGACY_FLAG = "secrets:legacy"      # eski kayittan devralinan, bolumu belirsiz


@lru_cache(maxsize=None)
def chapter_total(chapter: int) -> int:
    """Bir bolumun gizli alan sayisi - oda verisindeki tek sabit.

    Oda modulu salt veri; sahneyi (ve pygame'i) yuklemiyor. Sabiti olmayan
    bolumun (B1, B12 izleri, B18) gizlisi yok.
    """
    try:
        module = importlib.import_module(f"src.world.rooms.chapter{chapter:02d}")
    except ImportError:
        return 0
    return max(0, int(getattr(module, "SECRETS_TOTAL", 0)))


@lru_cache(maxsize=None)
def game_total() -> int:
    """Oyunun butun gizli alanlari. Menu karti bunu payda yapar."""
    return sum(chapter_total(n) for n in range(1, CHAPTER_COUNT + 1))


def record(data: Any, chapter: int, found: int) -> None:
    """Bolum sonunda cagrilir. Tekrar oynamak sayaci asla sisirmez.

    Bolumun en iyi sonucu tutulur: ikinci oyunda bulamayan oyuncu ilkinde
    buldugunu kaybetmez, ikinci kez bulan da iki kez saymaz.
    """
    total = chapter_total(chapter)
    key = f"{FOUND_PREFIX}{chapter}"
    best = max(int(data.flags.get(key, 0) or 0), int(found))
    data.flags[key] = max(0, min(best, total))
    recount(data)


def recount(data: Any) -> None:
    """Iki sayac alanini bayraklardan yeniden turetir."""
    found = int(data.flags.get(LEGACY_FLAG, 0) or 0)
    for chapter in range(1, CHAPTER_COUNT + 1):
        found += int(data.flags.get(f"{FOUND_PREFIX}{chapter}", 0) or 0)
    total = game_total()
    data.secrets_total = total
    data.secrets_found = max(0, min(found, total))


def normalise(data: Any) -> None:
    """Kayit okununca cagrilir - eski birikmis sayaci tutarli yapar.

    Eski kayitta hangi sirrin hangi bolumde bulundugu bilinmiyor. Bulunan
    sayi korunuyor ama **gecilen bolumlerin** toplamini asamaz (Arda'nin
    kaydi 4 diyordu, gecilen bolumlerde 3 sir vardi). Bolumu belirsiz
    oldugu icin tek bir `legacy` bayraginda duruyor; o bolumleri yeniden
    oynayan biri en kotu ihtimalle tavana (toplam) carpar, asamaz.
    """
    flags = data.flags
    has_new = any(str(k).startswith(FOUND_PREFIX) for k in flags)
    if not has_new and int(getattr(data, "secrets_found", 0) or 0) > 0:
        # Gecilen bolumler = kayittaki bolumden oncekiler. `chapters_cleared`
        # kullanilamiyor: yalniz B2-B4 onu dolduruyor (DEVIR 11.12.2026).
        current = int(getattr(data, "chapter", 1) or 1)
        cap = sum(chapter_total(n) for n in range(1, current))
        flags[LEGACY_FLAG] = max(0, min(int(data.secrets_found), cap))
    recount(data)
