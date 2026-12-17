"""Mekanik tanitim karti - "yeni bir sey ogrendin, tusu bu."

Arda, 08.09.2026: *"yeni mekanik acilan her bolum icin guzel
grafiklerle ve belirgin UX UI ile ipuclari versin oyun."*

## Bildirim (toast) neden yetmiyordu

Oyunda `hint_once()` vardi ve dogru calisiyordu: tusu bir kez
soyluyor, tus adini atama tablosundan okuyor, kayda isaretliyor. Ama
ciktisi ekranin ustunde 3.5 saniye duran **kucuk gri bir yazi** -
dovus bildirimleriyle, combo sayaciyla ve hasar yazilariyla ayni yer,
ayni bicim.

Yani oyunun "bu senin yeni yetenegin" demesiyle "14 COMBO" demesi
gorsel olarak ayni seydi. Bir mekanigin dogdugu an, bir combo
sayacindan daha onemli.

Kart farki **bicimle** kuruyor: ortada, cerceveli, ikonlu ve tus
kapakli. Oyuncu onu bir daha hicbir yerde gormuyor - o yuzden
gorunce duruyor.

## Ama oynanisi DURDURMUYOR

`ChapterCard` ile ayni ilke (`CLAUDE.md` 9). Oyuncu ilk kareden
itibaren yuruyebiliyor; kart ustunde soner. Durdursaydik her yeni
mekanik bir kesinti olurdu ve oyuncu okumak yerine gecmeye calisirdi -
tam da onlemek istedigimiz sey.

## Ikon **cizilir**, harf degil

Bir tus kapaginin icine "G" yazip birakmak tusu soyler ama **ne ise
yaradigini** soylemez. Her mekanigin kendi kucuk ikonu var: rezonans
icin genisleyen halkalar, firlatma icin yukari ok, karakter degisimi
icin iki siluet. Ikon "ne", tus kapagi "nasil".

Zamanlama - toplam 260 kare (~4.3 sn):
    0-24     kart asagidan suzulerek belirir
    24-60    ikon cizilir, halka darbesi
    60-200   durur (okuma suresi)
    200-260  soner
"""
from __future__ import annotations

import math
from collections.abc import Callable

import pygame

from src.art import palette
from src.config import INTERNAL_HEIGHT
from src.ui import keycap, text, ui_scale
from src.ui.dialogue import _wrap
from src.ui.font_data import GLYPH_HEIGHT, GLYPH_WIDTH, TRACKING
from src.ui.i18n import t
from src.ui.widgets import panel

# **Baslik anahtarlari DUZ DIZE.** Ilk surum `f"{message_key}_title"`
# ile kuruyordu; PyInstaller ve oyun icin sorun yok ama
# `tests/test_lang.py` kaynak taramasi onlari goremiyor ve "olu
# anahtar" diye bildiriyor. Bu tuzaga projede DORT kez dusuldu (dil
# anahtarlari, ses adlari, panel onekleri, yetenek etiketleri) ve
# kural her seferinde ayni: anahtarlar her yerde duz yazilir.
TITLES: dict[str, str] = {
    "hint.bell": "hint.bell_title",
    "hint.resonance": "hint.resonance_title",
    "hint.boost": "hint.boost_title",
    "hint.switch": "hint.switch_title",
    "hint.companion_wait": "hint.companion_wait_title",
    "hint.inventory": "hint.inventory_title",
    "hint.rescue": "hint.rescue_title",
    "hint.throw": "hint.throw_title",
    "hint.weapon_whisper": "hint.weapon_whisper_title",
    "hint.weapon_spear": "hint.weapon_spear_title",
    "hint.weapon_sickle": "hint.weapon_sickle_title",
    "hint.sneak": "hint.sneak_title",
    "hint.foresight": "hint.foresight_title",
    "hint.echo_moment": "hint.echo_moment_title",
    "hint.shadow": "hint.shadow_title",
}


def title_for(message_key: str) -> str:
    """Gövde anahtarindan baslik anahtari. Yoksa govdenin kendisi.

    Eksik bir baslik karti bozmamali: metin iki kez cikar, ama oyun
    calisir ve eksiklik ekranda gorunur - sessizce kaybolmaz.
    """
    return TITLES.get(message_key, message_key)


CARD_IN = 24
ICON_IN = 60
HOLD_UNTIL = 200
TOTAL = 260

WIDTH = 188
HEIGHT = 70           # En az; govde uzunsa kart asagi uzuyor
CENTER_Y = INTERNAL_HEIGHT // 2 - 30
# Buyuk arayuzde kart 2x ve ekranin USTUNE yaslaniyor: ortada 376 piksel
# genis bir kart oyuncunun durdugu yeri kapatirdi.
LARGE_TOP = 4

# Tus kapagi - ikonun sagindaki kucuk cerceve.
CAP_HEIGHT = 13
CAP_PADDING = 4

# Govde metni bu genislikte sariliyor. Kart 188 piksel, ikon 46 yiyor,
# sag kenarda 8 piksel pay: (188-46-8) / karakter genisligi.
BODY_COLUMNS = (WIDTH - 46 - 8) // (GLYPH_WIDTH + TRACKING)
# **Govde kirpilmiyor** (Faz 1 #14). Ilk surum iki satirdan sonrasini
# atiyordu; tus etiketi iki tus tasidiginda ("Shift / Ctrl") on bir
# govde (TR 5, EN 6) ucuncu satira tasiyor ve son kelime kayboluyordu:
# "...sesini gonder - cani" ve "cal" yok. Kart artik satir sayisina gore
# uzuyor; bu sinir yalnizca bozuk bir metne karsi emniyet.
BODY_LINES = 5
LINE_STEP = GLYPH_HEIGHT + 2
BODY_TOP = 21
# Govdenin altinda: 2 px bosluk + tus kapagi + 8 px alt pay.
CARD_FOOT = 2 + CAP_HEIGHT + 8


def _ease_out(value: float) -> float:
    value = max(0.0, min(1.0, value))
    return 1.0 - (1.0 - value) * (1.0 - value)


class MechanicCard:
    """Tek bir mekanigin tanitimi. Sahne `update()`/`draw()` cagirir.

    `icon` asagidaki cizicilerden birinin adi; bilinmeyen ad sessizce
    genel bir isaret ciziyor - bir ikon eksikligi oyunu durdurmamali.

    `key_label` bir dize ya da **her karede** cagrilan bir fonksiyon.
    Fonksiyon verilirse kart oyuncunun o an kullandigi cihazin tusunu
    gosteriyor: kart acikken kola gecen oyuncu kol dugmesini goruyor
    (Faz 1 #14 - kart hep klavye etiketi gosteriyordu).
    """

    __slots__ = ("title_key", "body_key", "icon", "key_label", "frames",
                 "active")

    def __init__(self, title_key: str, body_key: str, icon: str,
                 key_label: str | Callable[[], str]) -> None:
        self.title_key = title_key
        self.body_key = body_key
        self.icon = icon
        self.key_label = key_label
        self.frames = 0
        self.active = True

    @property
    def label(self) -> str:
        source = self.key_label
        return (source() if callable(source) else source) or "?"

    def body_rows(self) -> list[str]:
        """Govde, karta sarilmis - `key` yer tutucusu dolu."""
        body = t(self.body_key, key=self.label)
        return _wrap(body, BODY_COLUMNS)[:BODY_LINES]

    def height_for(self, rows: int) -> int:
        return max(HEIGHT, BODY_TOP + rows * LINE_STEP + CARD_FOOT)

    @property
    def done(self) -> bool:
        return not self.active

    def update(self) -> None:
        if not self.active:
            return
        self.frames += 1
        if self.frames >= TOTAL:
            self.active = False

    # --- Cizim --------------------------------------------------------------
    def _alpha(self) -> float:
        if self.frames < CARD_IN:
            return _ease_out(self.frames / CARD_IN)
        if self.frames > HOLD_UNTIL:
            return max(0.0, 1.0 - (self.frames - HOLD_UNTIL)
                       / (TOTAL - HOLD_UNTIL))
        return 1.0

    def draw(self, surface: pygame.Surface, scale: int = 1) -> None:
        """`scale`: arayuz boyutu (`ui_scale`) - 2'de kart 2x ve ustte."""
        if not self.active:
            return
        alpha = self._alpha()
        if alpha <= 0.01:
            return

        rows = self.body_rows()
        height = self.height_for(len(rows))
        card = pygame.Surface((WIDTH, height), pygame.SRCALPHA)
        panel(card, pygame.Rect(0, 0, WIDTH, height))
        self._draw_icon(card)
        self._draw_text(card, rows)
        card = ui_scale.enlarge(card, scale)
        card.set_alpha(int(255 * alpha))

        # Asagidan suzulerek gelir - `ChapterCard` ile ayni hareket.
        rise = int(round((1.0 - _ease_out(self.frames / CARD_IN)) * 10))
        top = CENTER_Y if scale <= 1 else LARGE_TOP
        surface.blit(card, (surface.get_width() // 2 - card.get_width() // 2,
                            top + rise * scale))

    def _draw_text(self, card: pygame.Surface,
                   rows: list[str] | None = None) -> None:
        left = 46
        text.draw(card, t(self.title_key), left, 8,
                  color=palette.color("violet_bright"), outline=True)

        # **Govde SARILIYOR.** Ilk surum tek satir ciziyordu ve Turkce
        # metin kartin sag kenarindan tasip kirpiliyordu ("G ile sesini
        # gonder - ça|"). Ekran goruntusu yakaladi; olcum degil GOZ.
        #
        # **`key` yer tutucusu da doldurulmali** - onceki surum
        # `t(body_key)` diyordu ve ekranda ham "{key}" yaziyordu; font
        # `{` karakterini bile tanimiyor (konsola uyari dusuyordu).
        y = BODY_TOP
        for row in (self.body_rows() if rows is None else rows):
            text.draw(card, row, left, y, color=palette.role("ui_text_dim"))
            y += LINE_STEP
        self._draw_keycap(card, left, y + 2)

    def _draw_keycap(self, card: pygame.Surface, x: int, y: int) -> None:
        """Tus kapagi - **atama tablosundan gelen** etiketle.

        Sabit "G" yazsaydik tusu degistiren oyuncuya yalan soylerdik;
        `hint_once` ile ayni gerekce (`src/scenes/play.py`).
        """
        label = self.label
        if keycap.is_face(label):
            keycap.draw_face(card, label, x, y, CAP_HEIGHT)
            return
        width = text.text_width(label) + CAP_PADDING * 2
        cap = pygame.Rect(x, y, width, CAP_HEIGHT)
        card.fill(palette.role("ui_border"), cap)
        card.fill(palette.color("ink"), cap.inflate(-2, -2))
        text.draw(card, label, x + CAP_PADDING, y + 3,
                  color=palette.role("ui_text_bright"))

    # --- Ikonlar ------------------------------------------------------------
    def _draw_icon(self, card: pygame.Surface) -> None:
        """Ikon **cizilir**: "ne" sorusunu tus kapagi degil bu cevapliyor.

        Ilerleme 0..1 - ikon kartla birlikte kuruluyor, hazir gelmiyor.
        """
        progress = max(0.0, min(1.0, (self.frames - CARD_IN)
                                / max(1, ICON_IN - CARD_IN)))
        cx, cy = 25, card.get_height() // 2
        drawer = {
            "resonance": _icon_resonance,
            "boost": _icon_boost,
            "switch": _icon_switch,
            "companion": _icon_companion,
            "inventory": _icon_inventory,
            "throw": _icon_throw,
            "weapon": _icon_weapon,
            "sneak": _icon_sneak,
            "foresight": _icon_foresight,
            "moment": _icon_moment,
            "shadow": _icon_shadow,
        }.get(self.icon, _icon_generic)
        drawer(card, cx, cy, progress, self.frames)


def _icon_resonance(card, cx: int, cy: int, progress: float,
                    frame: int) -> None:
    """Genisleyen halkalar - ses dalgasi. Rezonansin tamami bu."""
    colour = palette.color("violet_bright")
    card.fill(colour, (cx - 1, cy - 1, 3, 3))
    for index in range(3):
        # Halkalar sirayla aciliyor ve surekli nabiz atiyor: durgun
        # bir halka "ses" gibi okunmuyordu.
        phase = (frame * 0.05 + index * 0.45) % 1.0
        if phase > progress + 0.34:
            continue
        radius = int(4 + phase * 12)
        tone = "violet_bright" if index == 0 else "violet"
        pygame.draw.circle(card, palette.color(tone), (cx, cy), radius, 1)


def _icon_foresight(card, cx: int, cy: int, progress: float,
                    frame: int) -> None:
    """Bir govde ve onunde DOLAN bir serit - "vurus buraya inecek"."""
    body = palette.color("stone_light")
    card.fill(body, (cx - 9, cy - 6, 4, 4))           # bas
    card.fill(body, (cx - 10, cy - 2, 6, 8))          # govde
    zone = pygame.Rect(cx - 3, cy - 1, 14, 5)
    pygame.draw.rect(card, palette.color("violet"), zone, 1)
    cycle = (frame % 60) / 60.0
    filled = int(zone.width * min(1.0, cycle * 1.2) * progress)
    if filled > 0:
        card.fill(palette.color("violet_bright"),
                  (zone.x, zone.y, filled, zone.height))


def _icon_moment(card, cx: int, cy: int, progress: float,
                 frame: int) -> None:
    """Kacinan bir iz ve etrafinda acilan halka - zaman yavaslar."""
    trail = palette.color("violet")
    for step in range(3):
        card.fill(trail, (cx - 8 + step * 3, cy - 2, 2, 6))
    card.fill(palette.color("bone"), (cx + 1, cy - 4, 3, 9))
    phase = (frame % 48) / 48.0
    radius = int(4 + 10 * phase * progress)
    pygame.draw.circle(card, palette.color("violet_bright"), (cx + 2, cy),
                       max(2, radius), 1)


def _icon_shadow(card, cx: int, cy: int, progress: float,
                 frame: int) -> None:
    """Tavandan inen isik serit + iceride mor bir siluet + ustte gunes.

    Dunyadaki isaretle AYNI dil: dolu gunes "isikta - vur". Kart ile
    basin ustundeki isaret ayni seyi soyluyor, oyuncu esini kuruyor.
    """
    beam = palette.color("stone")
    height = int(22 * progress)
    for dx in (-3, -2, 2, 3):
        card.fill(beam, (cx + dx, cy - 11, 1, height))
    card.fill(palette.color("bone"), (cx - 1, cy - 11, 2, height))
    figure = palette.color("violet")
    card.fill(figure, (cx - 3, cy - 2, 6, 9))        # govde
    card.fill(figure, (cx - 2, cy - 5, 4, 3))        # bas
    card.fill(palette.color("violet_bright"), (cx - 1, cy - 4, 1, 1))
    if progress >= 1.0:
        from src.entities.enemies.shadow_shambler import _glyph
        glyph = _glyph(True)
        bob = (frame // 12) % 2
        card.blit(glyph, (cx - glyph.get_width() // 2, cy - 18 - bob))


def _icon_sneak(card, cx: int, cy: int, progress: float, frame: int) -> None:
    """Comelmis bir siluet ve arkasinda sonen, KUCUK ayak izleri.

    Uc iz nokta nokta beliriyor: yavas adim. Halka yok - ses yok.
    """
    body = palette.color("stone_light")
    card.fill(body, (cx - 3, cy - 4, 5, 4))          # sirt, one egik
    card.fill(body, (cx + 1, cy - 6, 3, 3))          # bas
    card.fill(body, (cx - 3, cy, 2, 5))              # arka bacak
    card.fill(body, (cx + 1, cy + 1, 2, 4))          # on bacak
    steps = int(3 * progress + (frame // 24) % 2 * progress)
    for index in range(min(3, steps)):
        x = cx - 8 - index * 5
        card.fill(palette.color("stone_dark"), (x, cy + 5, 2, 1))


def _icon_boost(card, cx: int, cy: int, progress: float, frame: int) -> None:
    """Yukari ok + altinda iki el - "seni yukari atiyor"."""
    colour = palette.color("gold")
    height = int(12 * progress)
    card.fill(colour, (cx - 1, cy + 6 - height, 2, height))
    for step in range(4):
        card.fill(colour, (cx - 1 - step, cy - 6 + step + (12 - height), 2, 1))
        card.fill(colour, (cx + step, cy - 6 + step + (12 - height), 2, 1))
    # Iki el: alt kenarda iki kisa cizgi.
    card.fill(palette.color("stone_light"), (cx - 6, cy + 8, 4, 2))
    card.fill(palette.color("stone_light"), (cx + 2, cy + 8, 4, 2))


def _icon_switch(card, cx: int, cy: int, progress: float, frame: int) -> None:
    """Iki siluet, aralarinda gidip gelen bir isaret."""
    left = palette.color("abyss_light")
    right = palette.color("stone_light")
    card.fill(left, (cx - 9, cy - 5, 4, 11))
    card.fill(right, (cx + 5, cy - 5, 4, 11))
    swing = int(round(math.sin(frame * 0.09) * 3))
    card.fill(palette.color("violet_bright"), (cx - 1 + swing, cy - 1, 3, 2))


def _icon_companion(card, cx: int, cy: int, progress: float,
                    frame: int) -> None:
    """Bir siluet duruyor, oteki uzakta - "burada bekle"."""
    card.fill(palette.color("abyss_light"), (cx - 8, cy - 5, 4, 11))
    card.fill(palette.color("stone_light"), (cx + 4, cy - 3, 3, 9))
    for x in range(cx - 2, cx + 3, 2):
        card.fill(palette.role("ui_text_dim"), (x, cy, 1, 1))


def _icon_inventory(card, cx: int, cy: int, progress: float,
                    frame: int) -> None:
    """Uc yuva, ortadaki secili."""
    for index, offset in enumerate((-9, -1, 7)):
        rect = pygame.Rect(cx + offset, cy - 5, 7, 10)
        card.fill(palette.role("ui_border"), rect)
        card.fill(palette.color("ink"), rect.inflate(-2, -2))
        if index == 1:
            card.fill(palette.color("gold"), rect.inflate(-4, -4))


def _icon_throw(card, cx: int, cy: int, progress: float, frame: int) -> None:
    """Ucan bir ok + arkasinda iz. Uzakligi iz anlatiyor."""
    colour = palette.color("bone")
    reach = int(14 * progress)
    card.fill(palette.color("stone_light"), (cx - 7, cy, reach, 1))
    tip = cx - 7 + reach
    card.fill(colour, (tip, cy - 1, 2, 3))
    # Iz: geride kalan uc nokta, giderek soluk.
    for step in range(3):
        x = tip - 4 - step * 3
        if x > cx - 8:
            card.fill(palette.color("stone_dark"), (x, cy, 1, 1))


def _icon_weapon(card, cx: int, cy: int, progress: float, frame: int) -> None:
    """Capraz bir agiz - kaideden cekilen silah. Ustunde gecen bir parlama."""
    length = int(16 * progress)
    for step in range(length):
        x = cx - 8 + step
        y = cy + 6 - step * 3 // 4
        card.fill(palette.color("stone_light"), (x, y, 2, 1))
    if length > 4:
        card.fill(palette.color("earth"), (cx - 10, cy + 7, 4, 2))
        card.fill(palette.color("ember_light"), (cx - 7, cy + 5, 1, 4))
    glint = (frame // 6) % 12
    if progress >= 1.0 and glint < 8:
        gx = cx - 6 + glint * 2
        card.set_at((gx, cy + 5 - glint * 3 // 2), palette.color("white_flash"))


def _icon_generic(card, cx: int, cy: int, progress: float,
                  frame: int) -> None:
    """Bilinmeyen ikon adi - kart yine de calisiyor.

    Eksik bir ikon yuzunden oyunun durmasi kabul edilemez; bir mekanik
    tanitimi, ikonundan onemli.
    """
    pygame.draw.circle(card, palette.color("violet"), (cx, cy), 7, 1)
    card.fill(palette.color("violet_bright"), (cx - 1, cy - 4, 2, 5))
    card.fill(palette.color("violet_bright"), (cx - 1, cy + 3, 2, 2))
