"""Kol dugmesi simgesi - yuz dugmeleri (A/B/X/Y) yuvarlak kapak.

`docs/plan-buyuk-gecis.md` Faz 5: *"Gamepad simgeleri (son kullanilan
girdiye gore)"*. Etiket zaten son kullanilan cihazdan geliyordu
(`Input.binding_label`, `PlayScene.action_label`), ama kol dugmesi de
klavye tusu gibi kare bir kapakta yaziyordu: "A" bir klavye harfi gibi
okunuyor, oyuncu elindeki kolun hangi dugmesi oldugunu harfi okuyup
eslestirmek zorunda kaliyordu.

Yuz dugmeleri artik **yuvarlak** ve kendi renginde (kolun uzerindeki
renk dili). **Harf her zaman yazili** - renk tek basina bilgi degil
(`CLAUDE.md` 10: renk + sekil). Omuz ve menu dugmeleri (LB, RB, Start)
kare kapakta kaliyor: onlar zaten kolun kenarinda, sekilleri de ince
uzun.
"""
from __future__ import annotations

import pygame

from src.art import palette
from src.ui import text

# Dugme -> palet rengi (yesil / kirmizi / mavi / sari). X icin paletin
# acik mavisi: koyu mavi (`abyss_light`) murekkep zeminde okunmuyordu.
FACE_COLOURS: dict[str, str] = {
    "A": "moss_light",
    "B": "blood_bright",
    "X": "echo_bright",
    "Y": "gold",
}
# Harf glifin 2.-8. satirlarinda (7 piksel); glifin tepesi merkezin bu
# kadar ustunde olunca harf halkanin icinde tam ortada.
GLYPH_LIFT = 5


def is_face(label: str) -> bool:
    """Tek bir yuz dugmesi mi? ("A / X" gibi ikili etiket kare kalir.)"""
    return label in FACE_COLOURS


def draw_face(surface: pygame.Surface, label: str, x: int, y: int,
              size: int, depth: int = 0) -> None:
    """`(x, y)` sol-ust, `size` cap. `depth`: alttaki koyu kenar (tus hissi).

    Sol-ust isik kurali: halkanin ust-sol kesiminde tek piksellik parlama.
    """
    colour = palette.color(FACE_COLOURS.get(label, "bone"))
    radius = size // 2
    centre = (x + radius, y + radius)
    if depth:
        pygame.draw.circle(surface, palette.color("stone_darkest"),
                           (centre[0], centre[1] + depth), radius)
    pygame.draw.circle(surface, palette.color("ink"), centre, radius)
    pygame.draw.circle(surface, colour, centre, radius, 1)
    surface.fill(palette.color("white_flash"),
                 (centre[0] - radius + 2, centre[1] - radius + 2, 1, 1))
    text.draw(surface, label, centre[0], centre[1] - GLYPH_LIFT,
              align="center", color=colour)
