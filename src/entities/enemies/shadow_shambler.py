"""Golge Suruklenen - Bolum 3 Oda 4.

`docs/bolum-03.md`: *"Sadece karanlikta var. Isiga girince donar ve
saldiramaz (ama olmez). Isiktan cikinca tekrar canlanir. Oldurmek icin
isikta dovmelisin."*

`Shambler`'dan turuyor - ayni ritim/poise/sayilar, ustune iki sey ekliyor:

  * **Karanlikta vurulmazlik** - `Boss.phase_armor`in ayni deseni
    (`entities/boss.py`): `take_damage` karanlikta `DamageResult(hit=False)`
    donuyor. Bu, "isikta dov" ogretisini bir tasarim notu olmaktan
    cikarip zorunlu bir kurala ceviriyor - yoksa oyuncu karanlikta da
    vurup gecebilirdi ve "meshaleyi yere koy, dar isik dairesinde dov"
    aha anini hic yasamazdi.
  * **Isikta donma** - `Climber.hanging`in ayni ruhu: durum makinesinin
    saldiri/yaklasma kismi atlanir (vx sifira yaklasir), ama sendeleme/
    can/animasyon normal isler - donmus haldeyken de vurulabilir olmasi
    gerekiyor.

Isik sorgusu `scene.light` (`systems/light.py`) uzerinden - Bolum 3 disinda
bir sahnede `light` yoksa (Chapter01/02) hicbir zaman aydinlik sayilmaz,
yani bu dusman yanlislikla baska bir bolumde kullanilirsa hep karanlikta
kalir (guvenli varsayilan, olduren degil).
"""
from __future__ import annotations

from functools import lru_cache

import pygame

from src.art import palette
from src.combat.hitbox import DamageResult
from src.config import (SHADOW_GLYPH_LIFT, SHADOW_IMMUNE_GLYPH_FRAMES,
                        SHADOW_WISP_PERIOD)
from src.entities.enemies.shambler import Shambler
from src.entities.enemy import EnemyState

# --- Durum isareti: gunes --------------------------------------------------
# Arda (16.12.2026): *"yalnizca isiktayken hasar aliyor infosunu oyun
# icinde net bir sekilde ver"*. Kural bir kez, B11'de, kucuk bir yaziyla
# soyleniyordu; B3'te hic. Simdi uc katman:
#
#   1. Ilk bos vurusta mekanik karti (`PlayScene.on_shadow_shrug`).
#   2. Her bos vurusta: kilic mor dumandan GECIYOR + hayalet sesi + basin
#      ustunde ici bos, ustu cizili gunes ("isik yok - ise yaramaz").
#   3. Isiktayken: dolu altin gunes ("simdi vur") + govdeden yukselen
#      duman (isikta eriyor).
#
# Renk + SEKIL birlikte (`CLAUDE.md` 10): dolu gunes ile ici bos ve
# cizili gunes renk korlugu modunda da ayri okunuyor.
_SUN_FULL = (
    "..o.o..",
    "o.....o",
    "..ggg..",
    "o.gGg.o",
    "..ggg..",
    "o.....o",
    "..o.o..",
)
_SUN_EMPTY = (
    "..o.o.x",
    "o....xo",
    "..rrx..",
    "o.rxr.o",
    "..xrr..",
    "ox....o",
    "x.o.o..",
)


@lru_cache(maxsize=4)
def _glyph(lit: bool) -> pygame.Surface:
    rows = _SUN_FULL if lit else _SUN_EMPTY
    colours = {
        "o": "gold" if lit else "stone",
        "g": "gold", "G": "white_flash",
        "r": "stone_light", "x": "danger_bright",
    }
    surf = pygame.Surface((len(rows[0]), len(rows)), pygame.SRCALPHA)
    for y, row in enumerate(rows):
        for x, char in enumerate(row):
            if char in colours:
                surf.set_at((x, y), palette.color(colours[char]))
    return surf.convert_alpha() if pygame.display.get_surface() else surf


def clear_cache() -> None:
    _glyph.cache_clear()


class ShadowShambler(Shambler):
    sprite_name = "shambler"
    body_colour = "violet_dark"

    def __init__(self, scene, x: float, y: float) -> None:
        super().__init__(scene, x, y)
        # Karanlikta kac kez bosa vuruldu - sahne bunu okuyor.
        self.shrugged_off = 0
        # Bos vurustan sonra "isik yok" isaretinin kalan suresi.
        self.immune_glyph = 0

    @property
    def _in_light(self) -> bool:
        light = getattr(self.scene, "light", None)
        if light is None:
            return False
        return light.in_light(self.body.center_x, self.body.center_y)

    def take_damage(self, box, direction):
        if not self._in_light:
            # Karanlikta zirhli degil - **dokunulmaz**. Hasar hic islenmez,
            # sendeleme de yok; oyuncu bunun bir "direnc" degil bir "kural"
            # oldugunu vurustan hemen anlamali.
            #
            # `shrugged_off` sahnenin okudugu isaret: "oyuncu vurdu ve
            # hicbir sey olmadi". Bolum 11 bunu bir kez gorunce kurali
            # yaziyla da soyluyor - ders vurustan geliyor, yazi yalnizca
            # "oyun mu bozuk" sorusunu onluyor.
            self.shrugged_off += 1
            self.immune_glyph = SHADOW_IMMUNE_GLYPH_FRAMES
            hook = getattr(self.scene, "on_shadow_shrug", None)
            if hook is not None:
                hook(self, box)
            return DamageResult(hit=False)
        result = super().take_damage(box, direction)
        if result.hit and not result.killed:
            # **Isik onu civiliyor.** Geri savrulma yok: kenarinda duran
            # yaratik her vurusta karanliga itiliyor ve tekrar yurumesi
            # gerekiyordu (B11 huzmesi). "Isikta donar" sozunun tamami.
            self.body.vx = 0.0
        return result

    def update(self) -> None:
        super().update()
        if self.immune_glyph > 0:
            self.immune_glyph -= 1
        if (self._in_light and self.state is not EnemyState.DEAD
                and self.frames % SHADOW_WISP_PERIOD == 0):
            # Isikta eriyor: bas ve omuzlardan ince mor duman.
            particles = getattr(self.scene, "particles", None)
            if particles is not None:
                offset = (self.frames // SHADOW_WISP_PERIOD) % 3 - 1
                particles.burst(self.body.center_x + offset * 4,
                                self.body.top + 4, 1, path="violet",
                                direction=(0.0, -1.0), spread=0.4,
                                speed=(0.2, 0.5), life=(18, 30),
                                gravity=-0.02)

    def draw_extra(self, surface, offset) -> None:
        super().draw_extra(surface, offset)
        if self.state is EnemyState.DEAD:
            return
        lit = self._in_light
        if not lit and self.immune_glyph <= 0:
            return
        glyph = _glyph(lit)
        # Dolu gunes hafifce nabiz atiyor - "simdi" dedigi belli olsun.
        bob = (self.frames // 12) % 2 if lit else 0
        x = int(self.body.center_x) - offset[0] - glyph.get_width() // 2
        y = int(self.body.top) - offset[1] - SHADOW_GLYPH_LIFT - bob
        surface.blit(glyph, (x, y))

    def _think(self) -> None:
        if self._in_light and self.state is not EnemyState.STAGGER:
            self.body.approach_vx(0.0, 0.5)
            return
        super()._think()
