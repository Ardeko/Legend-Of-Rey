"""Arayuz boyutu - iki kademe (`CLAUDE.md` 10, `docs/menu-ui.md` AYARLAR).

Ayar menude 26.09.2026'dan beri vardi ama hicbir yerde okunmuyordu
(`docs/plan-buyuk-gecis.md` Faz 1 #12).

## Neden yalniz 2x

Ic cozunurluk 480x270 ve her sey en yakin komsu ile buyutuluyor
(`CLAUDE.md` 4). 1.5x gibi tam olmayan bir kat pikselleri esitsiz
boyardi: bir sutun iki, yandaki bir piksel olurdu ve 5 piksellik
harfler titrek okunurdu. "Buyuk" bu yuzden **2x**.

## Kapsam

HUD (can, altin, kademe, combo, cephane, bildirim), mekanik karti,
etkilesim kapaklari ve hasar sayilari. **Diyalog kutusu kapsam disinda:**
portreyle birlikte 2x ekrana sigmiyor, yazisi zaten ekranin en buyuk
metni. Menuler de disinda - kendi duzenleri var ve kisa suruyor.
"""
from __future__ import annotations

import pygame

NORMAL = 1
LARGE = 2


def factor(settings) -> int:
    """Ayardan kat: 1 ya da 2. Ayar yoksa (testler, eski kayit) 1."""
    if settings is None:
        return NORMAL
    try:
        value = int(settings.get("ui_scale", NORMAL))
    except (TypeError, ValueError):
        return NORMAL
    return LARGE if value >= LARGE else NORMAL


def enlarge(image: pygame.Surface, scale: int) -> pygame.Surface:
    """En yakin komsu ile tam sayi kat. `smoothscale` YOK (`CLAUDE.md` 12)."""
    if scale <= 1:
        return image
    width, height = image.get_size()
    return pygame.transform.scale(image, (width * scale, height * scale))
