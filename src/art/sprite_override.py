"""AI animasyon seritleri - prosedurel karelerin yerine, durum durum.

Arda, 16.12.2026: *"oyundaki karakterlere imagegen ile guncelleme
yapacak misin?"* Seritler `tools/import_frames.py` ile uretiliyor (tek
referanstan tek seferde izgara, ortak olcek, prosedurel karakterden
olculen ayak satiri ve govde capasi, 37 renk, 1 px kontur).

## Sozlesme

    assets/sprites/<karakter>/<durum>.png    kareler yan yana, hucre
                                             boyu CharSpec ile AYNI

Klasor yoksa hicbir sey degismiyor. Dosyasi olan durum prosedurel
seridin YERINE geciyor; olmayan durum prosedurel kaliyor. Kare sayisi
serbest: animator suresi `len(sequence)`'ten turetiyor (`hold_for`),
ilerlemeyle surulen durumlar da kare sayisini seritten okuyor - yani
dovus kare butcesi (`CLAUDE.md` 7) degismiyor.

## Neden durum durum ama karakter butun

Bir karakterin bazi durumlari AI, bazilari prosedurel olursa ayni
figur iki stilde cizilir. Bu yuzden bir klasore yalnizca **butun
kullanilan durumlari** hazir olan karakter konuyor (Kaynak: idle,
attack1, attack3, hurt, death - bes durumun besi). Eksik karakterin
seritleri `build/` altinda bekliyor.

Golge: oyun ici cizim `shadow=False` kullaniyor, ama ara sahneler ve
atlas golgeli seti de istiyor. Golge prosedurel bosta karesinden
**ayiklaniyor** (golgeli eksi golgesiz) ve AI karesinin altina
seriliyor - elips ayni yerde, ayni renkte kaliyor.
"""
from __future__ import annotations

from pathlib import Path

import pygame

from src.art import imported, skins

SPRITE_DIR = Path(__file__).resolve().parents[2] / "assets" / "sprites"

_strips: dict[str, dict[str, list[pygame.Surface]]] = {}
_shadows: dict[str, pygame.Surface | None] = {}
# `has_strips` saldiri boyunca her kare soruluyor (iz beslemesi): disk
# yoklamasi bir kez.
_present: dict[str, bool] = {}
# Secim ekraninin onizlemesi: etkin olmayan gorunusun seritleri.
_previews: dict[tuple[str, str], dict[str, list[pygame.Surface]]] = {}
_warned: set[str] = set()


def clear_cache() -> None:
    """Palet/renk korlugu/gorunus degisiminde: seritler yeniden okunsun."""
    _strips.clear()
    _shadows.clear()
    _present.clear()
    _previews.clear()


def folder(name: str, skin: str | None = None) -> Path | None:
    """`name`'in serit klasoru, etkin (ya da verilen) gorunuse gore. Prosedurelse None.

    Kahramanlar (`rey*`, `ardo*`) `src/art/skins.py`'deki gorunuse gore
    cozuluyor; digerleri her zaman `assets/sprites/<ad>/`.
    """
    sub = skins.folder_for(name, skin)
    if sub is None:
        return None
    return SPRITE_DIR / sub / name if sub else SPRITE_DIR / name


def has_strips(name: str) -> bool:
    if name not in _present:
        path = folder(name)
        _present[name] = path is not None and path.is_dir()
    return _present[name]


def _warn(key: str, message: str) -> None:
    if key not in _warned:
        _warned.add(key)
        print(f"[sanat] {message}")


def _split(strip: pygame.Surface, cell: tuple[int, int], key: str) -> list[pygame.Surface]:
    width, height = cell
    if strip.get_height() != height or strip.get_width() % width:
        _warn(key, f"{key}: {strip.get_size()} - hucre {cell} ile bolunmuyor, "
                   "prosedurel kare kullaniliyor")
        return []
    return [strip.subsurface((i * width, 0, width, height)).copy()
            for i in range(strip.get_width() // width)]


def strips(name: str, cell: tuple[int, int]) -> dict[str, list[pygame.Surface]]:
    """`name` karakterinin AI seritleri (durum -> kareler). Yoksa bos."""
    cached = _strips.get(name)
    if cached is None:
        cached = _strips[name] = _load(folder(name), name, cell)
    return cached


def skin_strips(name: str, skin: str, cell: tuple[int, int]
                ) -> dict[str, list[pygame.Surface]]:
    """Belirli bir gorunusun seritleri - etkin gorunuse dokunmadan.

    Gorunus secim ekrani uc Ardo'yu yan yana oynatiyor; etkin gorunusu
    gecici degistirmek her animatorun onbellegini bozardi. Prosedurel
    gorunus icin bos (cagiran prosedurel seti kullaniyor).
    """
    key = (name, skin)
    cached = _previews.get(key)
    if cached is None:
        cached = _previews[key] = _load(folder(name, skin), name, cell)
    return cached


def _load(path: Path | None, name: str, cell: tuple[int, int]
          ) -> dict[str, list[pygame.Surface]]:
    found: dict[str, list[pygame.Surface]] = {}
    if path is None or not path.is_dir():
        return found
    for strip_path in sorted(path.glob("*.png")):
        key = f"sprite:{name}:{strip_path.stem}"
        image = imported.load_art(strip_path, key)
        frames = _split(image, cell, key) if image is not None else []
        if frames:
            found[strip_path.stem] = frames
    return found


def _shadow_layer(name: str, shadowed: pygame.Surface,
                  bare: pygame.Surface) -> pygame.Surface | None:
    """Golgeli kare eksi golgesiz kare = yalniz elips."""
    if name in _shadows:
        return _shadows[name]
    layer = pygame.Surface(shadowed.get_size(), pygame.SRCALPHA)
    with_alpha = pygame.surfarray.array_alpha(shadowed)
    without = pygame.surfarray.array_alpha(bare)
    found = False
    for x, y in zip(*((with_alpha > 0) & (without == 0)).nonzero()):
        layer.set_at((int(x), int(y)), shadowed.get_at((int(x), int(y))))
        found = True
    result = layer.convert_alpha() if found else None
    _shadows[name] = result
    return result


def _fit(sequence: list[pygame.Surface], count: int) -> list[pygame.Surface]:
    """Seridi `count` kareye yay (en yakin): 2 AI karesi -> 5 yuva = 0,0,0,1,1."""
    if count <= 0 or len(sequence) == count:
        return sequence
    return [sequence[i * len(sequence) // count] for i in range(count)]


def apply(name: str, frames: dict[str, list[pygame.Surface]],
          shadow_source: tuple[pygame.Surface, pygame.Surface] | None = None,
          timed: frozenset[str] = frozenset()) -> dict[str, list[pygame.Surface]]:
    """Seridi olan durumlari degistir. `shadow_source` = (golgeli, golgesiz) bosta.

    `timed`: suresi `DURATIONS`'tan gelen durumlar - kare sayisi serbest,
    animator tutma suresini `len`'den turetiyor. Digerlerinde (inis, fren,
    donus, dusus, olum...) toplam sure KARE SAYISI x sabit tutma; AI seridi
    prosedurel kare sayisina YAYILIYOR ki sure degismesin (`CLAUDE.md` §6,
    `tests/test_animation_flow.py`).

    Prosedurel set degismeden donuyor; degisen bir KOPYA.
    """
    idle = frames.get("idle")
    if not idle or not has_strips(name):
        return frames
    found = strips(name, idle[0].get_size())
    if not found:
        return frames
    layer = _shadow_layer(name, *shadow_source) if shadow_source else None
    result = dict(frames)
    for state, sequence in found.items():
        if state not in timed and frames.get(state):
            sequence = _fit(sequence, len(frames[state]))
        if layer is None:
            result[state] = sequence
            continue
        composed = []
        for frame in sequence:
            image = layer.copy()
            image.blit(frame, (0, 0))
            composed.append(image)
        result[state] = composed
    return result
