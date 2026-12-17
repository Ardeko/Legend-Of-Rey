"""Dusmandan dusen altin - sacilir, asilir, oyuncuya akar.

`docs/ekonomi-uretim.md` §1 "Normal dusman: 3-8 altin" diyor ve
`GOLD_ENEMY_MIN/MAX` `config.py`'de tanimliydi; 11.12.2026'ya kadar hicbir
dusman altin dusurmuyordu. Gelirin tamami sandiklardan geliyordu, yani
**dovusmek ekonomik olarak bos bir eylemdi** - en iyi strateji dusmanlarin
yanindan kosup gecmekti. Belgenin "~180 (dikkatsiz) / ~350 (her seyi bulan)"
bandi da bu yuzden tutmuyordu.

Tasarim:
  * Olen dusmandan birkac sikke yayla firlar (fiziksel - "bir sey dustu").
  * Kisa bir askidan sonra oyuncuya **miknatisla** akar. Zemine carpma
    yok: sikkenin cukura dusup kaybolmasi oyuncuyu cezalandirir, ve
    yerden tek tek toplamak dovusun ritmini bozar.
  * Toplanan her sikke ayni kapidan gecer (`collect` geri cagrisi ->
    `PlayScene.award_gold`), boylece kayit, HUD ve bolum ozeti ayni sayiyi
    gorur.

Global durum yok: alan sahneye ait, rastgelelik disaridan verilen
`random.Random`.
"""
from __future__ import annotations

import math
import random
from dataclasses import dataclass
from typing import Callable

import pygame

from src.art import palette
from src.config import (
    COIN_COLLECT_RADIUS, COIN_GRAVITY, COIN_HOME_ACCEL, COIN_HOME_DELAY,
    COIN_HOME_MAX_SPEED, COIN_MAX_ALIVE, COIN_MAX_PER_DROP,
    COIN_POP_SPEED_X, COIN_POP_SPEED_Y,
)


@dataclass
class Coin:
    x: float
    y: float
    vx: float
    vy: float
    value: int
    age: int = 0
    spin: int = 0


def split_value(amount: int, pieces: int) -> list[int]:
    """`amount`i `pieces` sikkeye bol - toplam korunur, fark en fazla 1."""
    pieces = max(1, min(pieces, amount))
    base, extra = divmod(amount, pieces)
    return [base + (1 if i < extra else 0) for i in range(pieces)]


class CoinField:
    """Sahnedeki ucusan sikkeler."""

    def __init__(self, rng: random.Random | None = None) -> None:
        self.coins: list[Coin] = []
        self._rng = rng or random.Random()
        self._sprites: list[pygame.Surface] | None = None

    # --- Dogurma ------------------------------------------------------------
    def spill(self, x: float, y: float, amount: int) -> None:
        """Bir noktadan `amount` altin degerinde sikke sacar."""
        if amount <= 0:
            return
        room = COIN_MAX_ALIVE - len(self.coins)
        if room <= 0:
            # Tavan doluysa deger kaybolmasin: son sikkeye eklenir.
            if self.coins:
                self.coins[-1].value += amount
            return
        values = split_value(amount, min(COIN_MAX_PER_DROP, room))
        for index, value in enumerate(values):
            spread = (index - (len(values) - 1) * 0.5)
            self.coins.append(Coin(
                x=x, y=y,
                vx=spread * COIN_POP_SPEED_X * 0.5
                + self._rng.uniform(-0.4, 0.4),
                vy=-COIN_POP_SPEED_Y * self._rng.uniform(0.75, 1.0),
                value=value, spin=self._rng.randrange(4)))

    # --- Dongu --------------------------------------------------------------
    def update(self, target: tuple[float, float],
               collect: Callable[[int], None]) -> int:
        """Sikkeleri ilerletir; toplananlarin toplamini dondurur."""
        tx, ty = target
        gathered = 0
        alive: list[Coin] = []
        for coin in self.coins:
            coin.age += 1
            if coin.age < COIN_HOME_DELAY:
                coin.vy += COIN_GRAVITY
                coin.vx *= 0.96
            else:
                self._home(coin, tx, ty)
            coin.x += coin.vx
            coin.y += coin.vy
            if (coin.age >= COIN_HOME_DELAY
                    and math.hypot(tx - coin.x, ty - coin.y) <= COIN_COLLECT_RADIUS):
                gathered += coin.value
                continue
            alive.append(coin)
        self.coins = alive
        if gathered:
            collect(gathered)
        return gathered

    @staticmethod
    def _home(coin: Coin, tx: float, ty: float) -> None:
        dx, dy = tx - coin.x, ty - coin.y
        distance = math.hypot(dx, dy) or 1.0
        # Hiz yasla artiyor: once nazik bir cekilis, sonra kararli akis.
        pull = COIN_HOME_ACCEL * (1.0 + (coin.age - COIN_HOME_DELAY) * 0.08)
        coin.vx = coin.vx * 0.82 + dx / distance * pull
        coin.vy = coin.vy * 0.82 + dy / distance * pull
        speed = math.hypot(coin.vx, coin.vy)
        if speed > COIN_HOME_MAX_SPEED:
            scale = COIN_HOME_MAX_SPEED / speed
            coin.vx *= scale
            coin.vy *= scale

    def clear(self) -> None:
        self.coins.clear()

    @property
    def pending_value(self) -> int:
        """Havada olup henuz toplanmamis altin (bolum biterken bosaltmak icin)."""
        return sum(coin.value for coin in self.coins)

    # --- Cizim --------------------------------------------------------------
    def _frames(self) -> list[pygame.Surface]:
        """Dort karelik donus: tam yuz, daralan, kenar, daralan.

        Bir kez uretilir (CLAUDE.md 4). Isik sol ustten: parlak piksel
        sol ustte, koyu kenar sag altta.
        """
        if self._sprites is not None:
            return self._sprites
        gold = palette.color("gold")
        light = palette.color("white_flash")
        dark = palette.color("ember_dark")
        frames: list[pygame.Surface] = []
        for width in (5, 3, 1, 3):
            surf = pygame.Surface((5, 5), pygame.SRCALPHA)
            left = (5 - width) // 2
            surf.fill(dark, (left, 0, width, 5))
            if width >= 3:
                surf.fill(gold, (left, 0, width - 1, 4))
                surf.fill(light, (left, 1, 1, 1))
            else:
                surf.fill(gold, (left, 0, 1, 4))
            if width == 5:
                # Yuvarlak okunsun: koseleri kes.
                for corner in ((0, 0), (4, 0), (0, 4), (4, 4)):
                    surf.set_at(corner, (0, 0, 0, 0))
            frames.append(surf.convert_alpha() if pygame.display.get_surface()
                          else surf)
        self._sprites = frames
        return frames

    def draw(self, surface: pygame.Surface, offset: tuple[int, int],
             frame: int) -> None:
        if not self.coins:
            return
        frames = self._frames()
        ox, oy = offset
        blits = []
        for coin in self.coins:
            image = frames[(frame // 4 + coin.spin) % len(frames)]
            blits.append((image, (int(coin.x) - ox - 2, int(coin.y) - oy - 2)))
        surface.blits(blits, doreturn=False)
