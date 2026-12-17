"""Hasar sayilari - ayarla acilan, vurulanin ustunde yukselen sayi.

Ayar menude vardi ama hicbir yerde okunmuyordu
(`docs/plan-buyuk-gecis.md` Faz 1 #12).

## "Dusman can bari yok" kurali bozulmuyor

`CLAUDE.md` 7: dusmanin durumu sendeleme, renk ve hizla okunur. Sayilar
bu yuzden **varsayilan KAPALI** ve Oynanis sekmesinde bir tercih
(`docs/derinlestirme.md` 7.2, granuler erisilebilirlik). Acik oldugunda
bile kalan cani GOSTERMIYOR - yalniz o vurusun degerini.

## Okuma

* Renk vurusun turunu soyluyor: duz kemik, bitirici altin, oldurucu
  kor, karsi vurus mor, oyuncunun yedigi kan kirmizisi.
* Ayni hedefe art arda gelen vuruslar (orak zinciri, yan yana iki
  muttefik) kisa bir pencerede **toplaniyor**: ekran rakam yagmuruna
  donmuyor, toplam buyuyor.
* Hitstop sirasinda sahne guncellenmedigi icin sayi da duruyor - darbe
  ile ayni anda "asili" kaliyor.
"""
from __future__ import annotations

from dataclasses import dataclass

import pygame

from src.art import palette
from src.ui import text, ui_scale

RISE = 12            # Omur boyunca yukselme (px)
LIFE = 42            # Toplam omur (kare)
FADE = 12            # Son kac karede soner
MERGE_FRAMES = 8     # Bu kadar genc bir sayi ayni hedefin yeni vurusunu yutar
MAX_NUMBERS = 24     # Ekranda ayni anda en fazla
SPREAD = 3           # Ust uste binmesin diye sira ile sola/saga kayma (px)

HIT = "hit"
FINISHER = "finisher"
KILL = "kill"
COUNTER = "counter"
HURT = "hurt"

# Tur -> palet rengi. Agirlik sirasi: daha agir tur, toplanan sayida kalir.
COLOURS: dict[str, str] = {
    HIT: "bone",
    FINISHER: "gold",
    KILL: "ember_light",
    COUNTER: "violet_bright",
    HURT: "blood_bright",
}
_RANK = {HIT: 0, COUNTER: 1, FINISHER: 2, KILL: 3, HURT: 0}


@dataclass
class _Number:
    # Hedefin kendisi - toplamak icin. `id()` DEGIL: olen bir dusmanin
    # kimligi yeni bir nesneye verilebiliyor ve yeni hedefin ilk vurusu
    # eskinin sayisina ekleniyordu (testte yakalandi). Omur 42 kare;
    # nesneyi o kadar tutmak bedava.
    target: object
    x: float
    y: float
    amount: int
    kind: str
    age: int = 0


def kind_for(result, box, on_player: bool) -> str:
    """Vurusun turu - `PlayScene.on_hit` ile ayni oncelik."""
    if on_player:
        return HURT
    if getattr(result, "killed", False):
        return KILL
    if getattr(box, "is_finisher", False):
        return FINISHER
    if getattr(box, "is_counter", False):
        return COUNTER
    return HIT


class DamageNumbers:
    """Sahnenin butun hasar sayilari. `spawn` / `update` / `draw`."""

    def __init__(self) -> None:
        self._numbers: list[_Number] = []
        self._spawned = 0

    @property
    def count(self) -> int:
        return len(self._numbers)

    def clear(self) -> None:
        self._numbers.clear()

    def spawn(self, target: object, x: float, y: float, amount: int,
              kind: str = HIT) -> None:
        """`(x, y)`: hedefin tepesi, dunya koordinatinda."""
        if amount <= 0:
            return
        for number in self._numbers:
            if number.target is target and number.age < MERGE_FRAMES:
                number.amount += amount
                number.age = 0
                if _RANK.get(kind, 0) >= _RANK.get(number.kind, 0):
                    number.kind = kind
                return
        side = SPREAD if self._spawned % 2 else -SPREAD
        self._spawned += 1
        if len(self._numbers) >= MAX_NUMBERS:
            self._numbers.pop(0)
        self._numbers.append(_Number(target, x + side, y, amount, kind))

    def update(self) -> None:
        for number in self._numbers:
            number.age += 1
        self._numbers = [n for n in self._numbers if n.age < LIFE]

    def draw(self, surface: pygame.Surface, offset: tuple[int, int],
             scale: int = 1) -> None:
        ox, oy = offset
        for number in self._numbers:
            progress = number.age / LIFE
            # Yumusak cikisli yukselis; konum TAM SAYI (titreme olmasin).
            lift = round(RISE * (1.0 - (1.0 - progress) ** 2))
            x = round(number.x) - ox
            y = round(number.y) - oy - lift
            left = LIFE - number.age
            alpha = 255 if left >= FADE else int(255 * left / FADE)
            colour = palette.color(COLOURS.get(number.kind, "bone"))
            label = str(number.amount)
            if scale <= 1:
                text.draw(surface, label, x, y - text.measure(label)[1],
                          color=colour, align="center", outline=True,
                          alpha=alpha)
                continue
            _draw_large(surface, label, x, y, colour, alpha, scale)


def _draw_large(surface: pygame.Surface, label: str, x: int, y: int,
                colour, alpha: int, scale: int) -> None:
    """Buyuk arayuz: sayi kendi yuzeyine cizilip 2x basiliyor.

    Taban noktasi (`x`, `y`) ayni - sayi hedefin tepesinden buyuyor.
    """
    width, height = text.measure(label)
    image = pygame.Surface((width + 2, height + 2), pygame.SRCALPHA)
    text.draw(image, label, 1, 1, color=colour, outline=True)
    big = ui_scale.enlarge(image, scale)
    if alpha < 255:
        big.set_alpha(alpha)
    surface.blit(big, (x - big.get_width() // 2, y - big.get_height()))
