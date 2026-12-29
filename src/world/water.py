"""Su seviyesi - Bolum 5'in mekanigi.

`docs/yapi.md` mekanik havuzu 3: *"Su seviyesi | B5 | Vana cevir, alan
yuksel/alcal, yuzerek gecis"*. Bulmaca: *"Suyu yukselt -> yuzerek ust
kata gec -> suyu indir -> alttaki kapiyi ac."*

## Tek duzlem, oda basina

Su bir **yatay duzlem**: `level` dunya koordinatinda bir y degeri, altinda
kalan her sey suyun icinde. Tile basina su tutmak (hucre otomati, akis)
bu bulmaca icin gereksiz karmasiklik olurdu - vana bir sayiyi
degistiriyor, o kadar. Basit oldugu icin de OKUNUR: oyuncu suyun nereye
kadar cikacagini tahmin edebiliyor.

## Seviye ANINDA degismiyor

Vana cevrilince `target` degisiyor, `level` ona **kare basina sabit hizla**
yaklasiyor. Ani siçrama hem okunmaz (oyuncu neyin degistigini goremez)
hem tehlikeli olurdu (oyuncu bir anda suyun icinde kalirdi). Yavas
yukselen su ayrica gerilim uretiyor - oyuncu yukselirken kosmak zorunda.

## Kaldirma kuvveti `gravity_scale` uzerinden

`Body` zaten `gravity_scale` tasiyor; su onu **eziyor** degil, sahne her
karede ayarliyor. Yeni bir fizik yolu acmadik - suyun disina cikan govde
kendiliginde eski davranisina donuyor.

Batma orani (`submersion`) 0..1: govdenin ne kadari suyun altinda.
Yarim batmis bir govde yarim kaldirma aliyor - esik olsaydi su yuzeyinde
titreme olurdu.
"""
from __future__ import annotations

import math

import numpy as np
import pygame

from src.art import palette
from src.config import (
    INTERNAL_HEIGHT, INTERNAL_WIDTH, TILE_SIZE, WATER_BUOYANCY,
    WATER_DRAG_X, WATER_LEVEL_SPEED, WATER_MAX_SINK_SPEED, WATER_SWIM_SPEED,
    WATER_SURFACE_WAVE,
)
from src.world.tilemap import TileMap


class WaterState:
    """Bir odanin su seviyesi. Sahne basina bir tane."""

    __slots__ = ("level", "target", "min_level", "max_level", "frame")

    def __init__(self, level: float, min_level: float,
                 max_level: float) -> None:
        # Dunya koordinatinda y. **Kucuk y = yuksek su** (ekran yukari
        # dogru azaliyor) - bu ters sezgi kodun her yerinde tuzak, o
        # yuzden sinirlar `min_level`/`max_level` degil "en yuksek/en
        # alcak" diye dusunulmemeli: min_level SAYICA kucuk, yani suyun
        # EN YUKSEK hali.
        self.level = float(level)
        self.target = float(level)
        self.min_level = float(min_level)
        self.max_level = float(max_level)
        self.frame = 0

    # --- Sorgular -----------------------------------------------------------
    @property
    def moving(self) -> bool:
        return abs(self.target - self.level) > 0.5

    @property
    def rising(self) -> bool:
        return self.target < self.level - 0.5

    def contains(self, x: float, y: float) -> bool:
        """Bu nokta suyun altinda mi?"""
        return y >= self.level

    def submersion(self, body) -> float:
        """Govdenin ne kadari suyun altinda (0..1).

        Esik yerine oran: yarim batmis govde yarim kaldirma aliyor.
        Esik olsaydi su yuzeyinde govde her karede iceri/disari girip
        titrerdi.
        """
        if body.height <= 0:
            return 0.0
        depth = (body.y + body.height) - self.level
        return max(0.0, min(1.0, depth / body.height))

    # --- Denetim ------------------------------------------------------------
    def set_target(self, level: float) -> None:
        self.target = max(self.min_level, min(self.max_level, float(level)))

    def raise_by(self, tiles: float) -> None:
        """Suyu `tiles` tile YUKSELTIR (y azalir)."""
        self.set_target(self.target - tiles * TILE_SIZE)

    def lower_by(self, tiles: float) -> None:
        self.set_target(self.target + tiles * TILE_SIZE)

    def toggle(self) -> None:
        """Vana: su en ustteyse en alta, degilse en uste."""
        midpoint = (self.min_level + self.max_level) * 0.5
        self.set_target(self.max_level if self.target < midpoint
                        else self.min_level)

    # --- Dongu --------------------------------------------------------------
    def update(self) -> None:
        self.frame += 1
        if not self.moving:
            self.level = self.target
            return
        step = math.copysign(WATER_LEVEL_SPEED, self.target - self.level)
        if abs(self.target - self.level) <= WATER_LEVEL_SPEED:
            self.level = self.target
        else:
            self.level += step

    def apply(self, body, swimming_up: bool = False) -> float:
        """Govdeye suyun etkisini uygular. Batma oranini doner.

        Sahne her karede cagiriyor. Sudan cikan govde bir sonraki karede
        oran 0 aldigi icin **kendiliginden** eski davranisina donuyor -
        ayri bir "sudan cikti" yolu yok.
        """
        ratio = self.submersion(body)
        if ratio <= 0.0:
            body.gravity_scale = 1.0
            return 0.0

        # Kaldirma: yercekimi orana gore azaliyor. Tam batmis govde
        # neredeyse asili kaliyor ama SIFIR degil - sifir olsaydi oyuncu
        # suda donup kalirdi, hafif batma "yuzmek icin tusa bas" diyor.
        body.gravity_scale = 1.0 - WATER_BUOYANCY * ratio

        # Batma hizi tavani: suda dusus yavas. Yoksa derin suya giren
        # oyuncu dibe cakiliyordu.
        if body.vy > WATER_MAX_SINK_SPEED:
            body.vy = WATER_MAX_SINK_SPEED

        # Yatay surtunme: suda hareket agir.
        body.vx *= (1.0 - WATER_DRAG_X * ratio)

        if swimming_up:
            body.vy = -WATER_SWIM_SPEED
        return ratio


# --- Cizim ------------------------------------------------------------------
REFLECTION_DEPTH = 18
REFLECTION_ALPHA = 38
# Yatayda kesintisiz iki tekrar. Dalgalar ile ışık aynı fazı kullanır.
PERIOD = INTERNAL_WIDTH // 2
PHASES = 16
DRIP_SPACING = 8
_draw_cache: dict[str, pygame.Surface] = {}


def clear_cache() -> None:
    """Palet değiştiğinde tüm atlası yenile."""
    _draw_cache.clear()


def prepare() -> None:
    """İlk yüzme sırasında dizi hesaplanmasın."""
    for phase in range(PHASES):
        _layer(phase)
        _crest(phase)


def _layer(phase: int) -> pygame.Surface:
    """Kırılan ışık ağını ve derinlik rengini tek geçişte basmak için birleştir."""
    key = f"layer{phase}"
    if key in _draw_cache:
        return _draw_cache[key]
    layer = pygame.Surface((PERIOD, INTERNAL_HEIGHT), pygame.SRCALPHA).convert_alpha()
    x, y = np.ogrid[:PERIOD, :INTERNAL_HEIGHT]
    a = x * math.tau / PERIOD
    t = phase * math.tau / PHASES
    # Geniş ışık şeritleri sağ alta kırılır. İnce çizgiler kesişimlerde parlar.
    u = a * 3 - y * .023 + .56 * np.sin(a * 2) + .19 * np.sin(a * 7 + t)
    scatter = .5 + .5 * np.sin(a * 5 - .018 * y + .4 * np.cos(t))
    v = y * .34 + np.sin(a * 6 + t) + .5 * np.cos(a * 9 - t)
    net = np.abs(np.cos(u * 2 + .7 * np.sin(v)) + np.sin(v))
    beam = np.maximum(0, np.cos(u)) ** 2 * (.48 + .52 * scatter)
    rgb = pygame.surfarray.pixels3d(layer)
    alpha = pygame.surfarray.pixels_alpha(layer)
    rgb[:] = palette.color("abyss")
    alpha[:] = np.clip(144 - y * .58, 65, 144)
    # Seyrek tarama sert bantlar yerine iki tonu piksel piksel geçirir.
    dither = ((x * 3 + y * 5) % 11) / 11
    rays = beam * .63 + np.maximum(0, 1 - y / 46)
    rgb[rays > .74 + .45 * dither] = palette.color("abyss_light")
    rgb[rays > .96 + .4 * dither] = palette.color("echo")
    glint = (net < .09) & (rays < .72) & (y < 180)
    rgb[glint] = palette.color("echo_bright")
    alpha[glint] = (alpha * .34 + (15 * beam + 9 * scatter) / (1 + y / 150))[glint]
    del rgb, alpha
    _draw_cache[key] = layer
    return layer


def _crest(phase: int) -> pygame.Surface:
    """Kesintisiz su kotu çevresinde bir piksellik köpük ve kırık parıltılar."""
    key = f"crest{phase}"
    if key in _draw_cache:
        return _draw_cache[key]
    strip = pygame.Surface((PERIOD, 15), pygame.SRCALPHA).convert_alpha()
    t = phase * math.tau / PHASES
    for x in range(PERIOD):
        a = math.tau * x / PERIOD
        wave = .7 * math.sin(3 * a + t) + .3 * math.sin(7 * a - t)
        y = 2 + round(WATER_SURFACE_WAVE * wave)
        shine = math.cos(5 * a + t) + math.sin(11 * a - t)
        strip.fill((*palette.color("abyss_light"), 150), (x, y, 1, 3))
        strip.set_at((x, y), palette.color("echo_bright" if shine > 1 else "echo"))
        if shine > 1.55:
            strip.set_at((x, y + 2), palette.color("echo_bright"))
        if math.cos(9 * a - t) + math.sin(4 * a + t) > 1.46:
            strip.set_at((x, 8 + round(2 * math.sin(4 * a + t))),
                         (*palette.color("echo"), 155))
    _draw_cache[key] = strip
    return strip


def ripple(surface: pygame.Surface, x: int, y: int, age: int) -> None:
    """İki yana açılan kırık halkalar. Yaş sabit fizik adımıyla ilerler."""
    if not 0 <= age < 24:
        return
    r = 2 + age
    tone = palette.color("echo_bright" if age < 9 else "echo")
    w = 5 - age // 6
    for side in (-1, 1):
        surface.fill(tone, (x + side * r - w // 2, y, w, 1))
        surface.fill(palette.color("abyss_light"), (x + side * (r - 2), y + 2, w, 1))


def draw_drip(surface: pygame.Surface, x: int, start: int, end: int,
              age: int, interval: int) -> None:
    """Damla tavanda birikir, hızlanır ve ses anında yüzeye değer."""
    if end <= start:
        return
    remaining = interval - age
    fall = min(32, max(6, (end - start) // 5))
    if remaining <= fall:
        y = start + round((end - start) * (1 - remaining / fall) ** 2)
        surface.fill(palette.color("echo"), (x, y - 4, 1, 5))
        surface.fill(palette.color("echo_bright"), (x - 1, y, 2, 2))
    else:
        size = 1 + age * 3 // (interval - fall)
        surface.fill(palette.color("echo_dark"), (x - 1, start, 3, size))
        surface.fill(palette.color("echo"), (x - 1, start + size - 1, 2, size))
        surface.set_at((x - 1, start + size), palette.color("echo_bright"))
    ripple(surface, x, end, age)


def _contacts(surface: pygame.Surface, tiles: TileMap, water: WaterState,
              ox: int, oy: int, top: int, crest: pygame.Surface) -> None:
    """Dalga yalnız açık aralıklarda. Savak değişince yeni kenar hemen görünür."""
    row = round(water.level) // TILE_SIZE
    left = ox // TILE_SIZE
    right = (ox + INTERNAL_WIDTH - 1) // TILE_SIZE
    batch = []
    foam = []
    for tx in range(left, right + 1):
        if tiles.is_solid(tx, row):
            continue
        x = tx * TILE_SIZE - ox
        batch.append((crest, (x, top - 2), (tx * TILE_SIZE % PERIOD, 0, TILE_SIZE, 15)))
        for side in (-1, 1):
            if tiles.is_solid(tx + side, row):
                edge = x + (TILE_SIZE if side > 0 else 0)
                width = 4 + (water.frame // 6 + tx) % 4
                foam.append((edge - width if side > 0 else edge, top - 1, width, 2))
        if tx % DRIP_SPACING == 3:
            ceiling = row - 1
            while ceiling >= 0 and not tiles.is_solid(tx, ceiling):
                ceiling -= 1
            if ceiling >= 0:
                draw_drip(surface, x + 8, (ceiling + 1) * TILE_SIZE - oy, top,
                          (water.frame + tx * 17) % 127, 127)
    surface.blits(batch, doreturn=False)
    for rect in foam:
        surface.fill(palette.color("echo_bright"), rect)


def _draw_reflection(surface: pygame.Surface, top: int, frame: int) -> None:
    """Yuzeyin hemen ustundeki dunyanin kirik, soluk yansimasi."""
    if not 2 <= top < INTERNAL_HEIGHT:
        return
    reflection = _draw_cache.get("reflection")
    if reflection is None:
        reflection = pygame.Surface((INTERNAL_WIDTH, REFLECTION_DEPTH),
                                    pygame.SRCALPHA).convert_alpha()
        reflection.set_alpha(REFLECTION_ALPHA)
        _draw_cache["reflection"] = reflection
    reflection.fill((0, 0, 0, 0))
    depth = min(REFLECTION_DEPTH, top, INTERNAL_HEIGHT - top)
    # Once yansima yuzeyine kopyala; hedefin kendisinden art arda okumak
    # yeni cizilen sudan ikinci bir yansima uretirdi.
    for row in range(0, depth, 2):
        shift = round(math.sin(frame * 0.035 + row * 0.65) * 2)
        reflection.blit(surface, (shift, row),
                        (0, top - row - 2, INTERNAL_WIDTH, 2))
    surface.blit(reflection, (0, top))


def draw(surface: pygame.Surface, offset: tuple[int, int], water: WaterState,
         tiles: TileMap | None = None, feet: tuple[float, float] | None = None,
         height: int = 0) -> None:
    """Dünya koordinatına sabit su. Kamera su altındayken sahte ufuk çizilmez."""
    ox, oy = offset
    top = round(water.level) - oy
    if top >= INTERNAL_HEIGHT:
        return
    phase = water.frame // 5 % PHASES
    _draw_reflection(surface, top, water.frame)
    layer = _layer(phase)
    starts = range(-(ox % PERIOD), INTERNAL_WIDTH, PERIOD)
    surface.blits([(layer, (x, top)) for x in starts], doreturn=False)
    if top < 0:
        # Kamera dalarsa altta kalan boşluğa son derinlik tonunu uzat.
        deep = _draw_cache.get("deep")
        if deep is None:
            deep = pygame.Surface((INTERNAL_WIDTH, INTERNAL_HEIGHT),
                                  pygame.SRCALPHA).convert_alpha()
            deep.fill((*palette.color("abyss"), 65))
            _draw_cache["deep"] = deep
        surface.blit(deep, (0, max(0, INTERNAL_HEIGHT + top)))
    if top < -2:
        return
    crest = _crest(phase)
    if tiles is None:
        surface.blits([(crest, (x, top - 2)) for x in starts], doreturn=False)
    else:
        _contacts(surface, tiles, water, ox, oy, top, crest)
    if feet and 0 <= feet[1] - water.level <= height:
        x = round(feet[0]) - ox
        ripple(surface, x, top + 1, water.frame % 24)
        ripple(surface, x, top + 2, (water.frame + 12) % 24)
