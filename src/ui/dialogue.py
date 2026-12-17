"""Diyalog - konusan karakterler ve kafadaki ses.

`docs/gdd.md` 2 oyunu **diyalogsuz** tasarlamisti (statik panel, jest, ikon
balonu). Arda bu karari degistirdi (22.08.2026): konusma eklenebilir.

## Yanki'nin kutusu yok

En onemli tasarim karari bu. Yanki bir karakter degil, **Rey'in kafasinin
icindeki ses**. Onu diger konusmacilarla ayni cerceveli kutuya koymak onu
"odadaki bir baska kisi" yapardi ve butun tekinsizligini oldururdu.

    Rey / Ardo / Cemo   cerceveli kutu, ad etiketi, sabit
    Yanki               cerceve yok, mor, hafifce suzuluyor, harfler titrek

Oyuncu ikisini **bakmadan** ayirt ediyor. B14'te ses susunca o bosluk da
gorsel olarak hissedilecek.

## Jest kaybolmuyor

Diyalog bir kanal **ekliyor**, digerlerini degistirmiyor. Cemo'nun yariga
cekildigi an hala kelimesiz - orada bir replik yazmak ani ucuzlatirdi.
Kelimeler sesin kendisi konustugunda ve iki kisi karsi karsiya geldiginde
devreye giriyor.

## Ceviri yuku

Bu karar ceviri yukunu buyutuyor: her replik iki dilde. Altyapi zaten
hazir (JSON tablolari, parite testi), yalnizca satir sayisi artiyor.
Repliker dil anahtari olarak yaziliyor, metin olarak degil.
"""
from __future__ import annotations

import math
from dataclasses import dataclass

import pygame

from src.art import palette
from src.art import portrait as portrait_art
from src.config import INTERNAL_HEIGHT, INTERNAL_WIDTH
from src.core.input import Action
from src.ui import text
from src.ui.font_data import GLYPH_HEIGHT, GLYPH_WIDTH, TRACKING
from src.ui.i18n import t
from src.ui.widgets import panel

# Yazim hizi: kare basina karakter. 2.0 = saniyede 120 karakter, okunakli
# ama beklemeye zorlamiyor. Basili tutunca aninda tamamlaniyor.
TYPE_SPEED = 2.0
ADVANCE_LOCK_FRAMES = 8          # Yanlislikla iki repligi birden gecme

# Sureli sinematiklerin mevcut ritmi. Oynanis replikleri daha uzun,
# metne bagli okuma suresi kullanir; onemli sinematikler onay bekler.
AUTO_ADVANCE_HOLD_FRAMES = 50
READ_MIN_FRAMES = 180
READ_MAX_FRAMES = 600
READ_BASE_FRAMES = 60
READ_FRAMES_PER_CHAR = 3

BOX_X = 24
BOX_WIDTH = INTERNAL_WIDTH - 48
BOX_BOTTOM = INTERNAL_HEIGHT - 16
BOX_PADDING = 8
LINE_STEP = GLYPH_HEIGHT + 3
MAX_LINES = 3
CHAR_ADVANCE = GLYPH_WIDTH + TRACKING
WRAP_WIDTH = (BOX_WIDTH - 20) // CHAR_ADVANCE

# --- Portre ------------------------------------------------------------------
# Konusan kisinin bustu kutunun **solunda**, alt kenari kutuyla hizali ve
# uzeri kutunun ustune tasiyor - klasik JRPG kadraji.
#
# Neden portre: oyun ici sprite'ta kafa 7 piksel ve yuz ifadesi
# okunamiyor (`src/art/portrait.py` basligindaki olcum). Konusan kisinin
# YUZUNU gormek anlatimin yarisi; Arda'nin 29.08.2026 istegi tam olarak
# buydu ve tek karsilanabilecegi yer burasi.
PORTRAIT_X = 6
PORTRAIT_GAP = 4
# Portre varken metin bu kadar iceri kayiyor ve satir genisligi daraliyor.
PORTRAIT_INSET = 56
WRAP_WIDTH_PORTRAIT = (BOX_WIDTH - 20 - PORTRAIT_INSET) // CHAR_ADVANCE

# Konusmaci kimligi renkle tasiniyor - ad etiketi okunmadan da anlasilsin.
SPEAKER_COLOURS = {
    "rey": "abyss_light",
    "ardo": "stone_light",
    "cemo": "gold",
    "echo": "violet_bright",
    # Jet - Bolum 1'de kilici veren arkadas. Sicak ama Cemo'nun
    # altinindan AYRI: ikisi ayni bolumde konusuyor ve etiket rengi
    # kimin konustugunu okumadan soylemeli.
    #
    # ("brass" denendi ve patladi: o bir GOLGE ZINCIRI, palet rengi
    # degil - `palette.color` PaletteError firlatiyor. Ayni tuzaga
    # magara arka planinda "soot" ile de dusulmustu.)
    "jet": "ember_light",
    # Kalachev - kisa, keskin karsiliklar; B18'de son sozu da ayni
    # renkte. Renk "bone": otekilerin hicbiri gibi degil ve zaten
    # yipranmis bir sey soyluyor. ("blood_bright" denendi - tehlike
    # rengiyle karisiyordu, oysa konusan bir dusman degil.)
    "kalachev": "bone",
    # Epilog (24.09.2026): koyluler ve hanci. Koylu sabah yesili -
    # oyunda ilk kez konusan bir kalabalik, otekilerden ayrilmali.
    "villager": "moss_light",
    "innkeeper": "flesh_light",
}

# Ad etiketlerinin dil anahtarlari **acikca** yazili. f-string ile
# kurulani tests/test_lang.py kaynak taramasinda goremiyor ve "olu
# anahtar" sayiyor. Bu tuzaga dorduncu kez dusuldu; artik her yerde
# anahtarlar duz yaziliyor.
SPEAKER_KEYS = {
    "rey": "speaker.rey",
    "ardo": "speaker.ardo",
    "cemo": "speaker.cemo",
    "echo": "speaker.echo",
    "jet": "speaker.jet",
    "kalachev": "speaker.kalachev",
    "villager": "speaker.villager",
    "innkeeper": "speaker.innkeeper",
}
ECHO = "echo"


@dataclass(frozen=True)
class Line:
    """Tek bir replik. `key` dil anahtari, metin degil.

    `params` metnin yer tutuculari (`{count}` gibi). Epilogda koylu
    oyuncunun kac kez dustugunu soyluyor - sayi kayittan geliyor,
    metin tablodan. Tuple cunku sinif donuk (`frozen`), sozluk
    hashlenemez.
    """

    speaker: str
    key: str
    params: tuple[tuple[str, object], ...] = ()


class Dialogue:
    """Bir replik dizisini oynatir.

    Sahne `start()` ile baslatir, `update()` her karede cagrilir, `done`
    olunca sahne devam eder. Oynanis metni otomatik, sinematik metni
    sahnenin secimine gore onayli veya surelidir. Dunyayi durdurmak
    diyalog kutusunun degil, sahne yigininin sorumlulugudur.
    """

    def __init__(self) -> None:
        # Sinematiklerde kapatilabilir - bkz. `_portrait_name`.
        self.show_portrait = True
        self.lines: tuple[Line, ...] = ()
        self.index = 0
        self.revealed = 0.0
        self.lock = 0
        self.hold = 0
        self.auto_advance = False
        self.gameplay = False
        self.active = False

    # --- Denetim ------------------------------------------------------------
    def start(self, lines: tuple[Line, ...], auto_advance: bool = False,
              *, gameplay: bool = False) -> None:
        """Sinematik varsayilani onay bekler; oynanis kendi suresinde akar."""
        if not lines:
            return
        self.lines = lines
        self.index = 0
        self.revealed = 0.0
        self.lock = ADVANCE_LOCK_FRAMES
        self.hold = 0
        self.auto_advance = auto_advance or gameplay
        self.gameplay = gameplay
        self.active = True

    def enqueue(self, lines: tuple[Line, ...]) -> None:
        """Yeni oynanis replikleri okunani ezmez; soruyu spamlamak biriktirmez."""
        if not lines:
            return
        if self.done:
            self.start(lines, gameplay=True)
            return
        pending = self.lines[self.index:]
        if any(pending[i:i + len(lines)] == lines
               for i in range(len(pending))):
            return
        self.lines += lines

    def silence(self, speaker: str) -> None:
        """Susturulan sesin bekleyen sozleri de silinir; digerleri korunur."""
        remaining = tuple(line for line in self.lines[self.index:]
                          if line.speaker != speaker)
        if not remaining:
            self.stop()
        elif self.current is not None and self.current.speaker == speaker:
            self.start(remaining, self.auto_advance, gameplay=self.gameplay)
        else:
            self.lines = self.lines[:self.index] + remaining

    def stop(self) -> None:
        self.active = False
        self.lines = ()

    @property
    def done(self) -> bool:
        return not self.active

    @property
    def current(self) -> Line | None:
        if not self.active or self.index >= len(self.lines):
            return None
        return self.lines[self.index]

    @property
    def full_text(self) -> str:
        line = self.current
        if line is None:
            return ""
        return t(line.key, **dict(line.params)) if line.params else t(line.key)

    @property
    def complete(self) -> bool:
        """Replik tamamen yazildi mi?"""
        return self.revealed >= len(self.full_text)

    @property
    def hold_frames(self) -> int:
        """Tam metin gorundukten sonra okuma suresi: oynanista 3-10 saniye."""
        if not self.gameplay:
            return AUTO_ADVANCE_HOLD_FRAMES
        return max(READ_MIN_FRAMES, min(READ_MAX_FRAMES,
                   READ_BASE_FRAMES + len(self.full_text) * READ_FRAMES_PER_CHAR))

    # --- Dongu --------------------------------------------------------------
    def update(self, game) -> None:
        if not self.active:
            return
        if self.lock > 0:
            self.lock -= 1

        pressed = not self.gameplay and (
            game.input.pressed(Action.CONFIRM)
            or game.input.pressed(Action.INTERACT))

        if not self.complete:
            # Basili tutmak yazimi hizlandirir; **atlamaz**. Ayni kural
            # sinematiklerde de gecerli (src/scenes/cinematic.py).
            fast = not self.gameplay and (
                game.input.held(Action.CONFIRM)
                or game.input.held(Action.INTERACT))
            self.revealed += TYPE_SPEED * (4.0 if fast else 1.0)
            return

        # Tamamlandi - onayla hemen ilerler; `auto_advance` acikken bir
        # sure sonra kendiliginden de ilerler (bkz. AUTO_ADVANCE_HOLD_FRAMES).
        self.hold += 1
        if (pressed and self.lock <= 0) or (
                self.auto_advance and self.hold >= self.hold_frames):
            self._advance()

    def _advance(self) -> None:
        self.index += 1
        self.revealed = 0.0
        self.lock = ADVANCE_LOCK_FRAMES
        self.hold = 0
        if self.index >= len(self.lines):
            self.stop()

    # --- Cizim --------------------------------------------------------------
    def _box_rect(self) -> pygame.Rect:
        """Kutu **tam metne** gore boyutlanir, yazilana gore degil.

        Yazilana gore olcseydik kutu her yeni satirda buyur ve metin
        zaplardi. Tam metne gore olcunce kutu bastan dogru boyda duruyor,
        icine yazi akiyor.
        """
        rows = _wrap(self.full_text, self._wrap_width())[:MAX_LINES]
        height = len(rows) * LINE_STEP + BOX_PADDING * 2 - 3
        return pygame.Rect(BOX_X, BOX_BOTTOM - height, BOX_WIDTH, height)

    def _portrait_name(self) -> str:
        """Bu replikte gosterilecek portre. Yoksa bos dize.

        Yanki'nin portresi **yok** ve bu bilincli: kafanin icindeki sesin
        yuzu olmaz. Ayni gerekce onun kutusunu da kaldirmisti.

        `show_portrait=False` sinematikler icin: prolog panelleri zaten
        yuzu **tam ekran** gosteriyor ve kutunun yaninda ikinci bir kucuk
        kopya cikinca hata gibi okunuyordu. Ayni yuzu iki olcekte ayni
        anda gostermek anlatimi degil karmasayi artiriyor.
        """
        line = self.current
        if line is None or line.speaker == ECHO or not self.show_portrait:
            return ""
        # **`PORTRAITS` DEGIL** - o yalnizca prosedurel speclerin
        # listesi. Elle cizilmis bir portre (`assets/portraits/*.png`)
        # oraya girmiyor ve bu yuzden Jet ile Kalachev'in cizilmis
        # portreleri diskte durup oyunda hic gorunmuyordu
        # (`portrait.has_portrait` docstring'i).
        return line.speaker if portrait_art.has_portrait(line.speaker) else ""

    def _wrap_width(self) -> int:
        """Satir genisligi portre varken daralir - metin bustun altina
        akmamali."""
        return WRAP_WIDTH_PORTRAIT if self._portrait_name() else WRAP_WIDTH

    def draw(self, surface: pygame.Surface, frame: int = 0) -> None:
        line = self.current
        if line is None:
            return
        shown = self.full_text[:int(self.revealed)]
        rows = _wrap(shown, self._wrap_width())[:MAX_LINES]

        if line.speaker == ECHO:
            self._draw_echo(surface, rows, frame)
        else:
            self._draw_box(surface, line, rows)

    def _draw_box(self, surface: pygame.Surface, line: Line,
                  rows: list[str]) -> None:
        """Odadaki bir kisi konusuyor - portre + cerceveli kutu + ad."""
        box = self._box_rect()
        panel(surface, box)
        colour = palette.color(SPEAKER_COLOURS.get(line.speaker, "bone"))

        inset = 0
        name = self._portrait_name()
        if name:
            bust = portrait_art.portrait(name)
            if bust is not None:
                # Alt kenar kutuyla hizali, ust kismi kutunun UZERINE
                # tasiyor - portre kutunun icine sigmiyor (96 > 55) ve
                # sigdirmak icin kirpmak yuzu kesip atardi.
                surface.blit(bust, (PORTRAIT_X,
                                    box.bottom - bust.get_height()))
                inset = PORTRAIT_INSET

        label = SPEAKER_KEYS.get(line.speaker, "speaker.rey")
        name_text = t(label)
        # Ad kutuya BAGLI bir sekmede (11.12.2026). Eskiden kutunun ustune,
        # arka plansiz yaziliyordu; oynanis replikleri dunyayi durdurmadigi
        # icin o noktadan gecen dusmanin ustune biniyordu (B16 ekrani).
        tab = pygame.Rect(box.x + 4 + inset, box.y - 12,
                          text.text_width(name_text) + 10, 13)
        panel(surface, tab, alpha=235)
        surface.fill(colour, (tab.x + 1, tab.bottom - 2, tab.width - 2, 1))
        text.draw(surface, name_text, tab.x + 5, tab.y + 3,
                  color=colour, outline=True)

        y = box.y + BOX_PADDING
        for row in rows:
            text.draw(surface, row, box.x + 10 + inset, y,
                      color=palette.role("ui_text"))
            y += LINE_STEP

        if self.complete:
            self._draw_prompt(surface, box)

    def _draw_echo(self, surface: pygame.Surface, rows: list[str],
                   frame: int) -> None:
        """Kafanin icindeki ses - **cerceve yok**.

        Mor, ortalanmis, hafifce suzulen ve harf harf titreyen metin.
        Cerceveli kutuya koymak onu odadaki bir baska kisi yapardi.
        """
        box = self._box_rect()
        drift = int(round(math.sin(frame * 0.05) * 2))
        y = box.y + BOX_PADDING + drift
        colour = palette.color("violet_bright")

        for row_index, row in enumerate(rows):
            width = text.text_width(row)
            x = INTERNAL_WIDTH // 2 - width // 2
            # Harfler bagimsiz titrer - tek parca metin "arayuz" gibi
            # okunuyordu, titrek harfler "ses" gibi okunuyor.
            for i, char in enumerate(row):
                wobble = int(round(math.sin(frame * 0.13 + i * 0.9
                                            + row_index) * 0.8))
                text.draw(surface, char, x + i * CHAR_ADVANCE, y + wobble,
                          color=colour)
            y += LINE_STEP

        if self.complete:
            self._draw_prompt(surface, box)

    def _draw_prompt(self, surface: pygame.Surface,
                     box: pygame.Rect) -> None:
        """Devam isareti - yanip sonuyor, oyuncu bekledigini bilsin.

        Arda, canli oynanis (31.08.2026): prolog artik oyuncuyu
        bekliyor ve ilk tepki "donmus mu?" olabiliyor. Isaret zaten
        vardi ama **fark edilmiyordu**: `ui_text_dim` ile tek bir
        karakter, koyu bir zeminde.

        Iki degisiklik. Rengi metnin kendisiyle ayni oldu - hala kucuk
        ve hala yanip sonuyor, yani goze batmiyor ama goruluyor. Ve
        ucgenin altina ince bir cizgi geldi: **sekil kanali**, cunku
        `CLAUDE.md` 10 hicbir seyin yalnizca renkle anlatilmamasini
        istiyor.

        Tusun **adi** burada yazmiyor: o `PlayScene`in bir kerelik
        ipucunda, ve orada tus tablosundan okunuyor (tuslar yeniden
        atanabiliyor - sabit yazmak yalan olurdu).
        """
        if self.gameplay:
            # Bekleyen tus oku yerine sessiz bir sure cizgisi.
            width = 20
            x, y = box.right - width - 8, box.bottom - 4
            surface.fill(palette.role("ui_text_dim"), (x, y, width, 1))
            left = max(0, round(width * (1 - self.hold / self.hold_frames)))
            if left:
                surface.fill(palette.role("ui_text"), (x, y, left, 1))
            return
        if (pygame.time.get_ticks() // 400) % 2 == 0:
            return
        x = box.right - 12
        y = box.bottom - 12
        text.draw(surface, "▸", x, y, color=palette.role("ui_text"))
        surface.fill(palette.role("ui_text_dim"), (x, y + 7, 5, 1))


def _wrap(value: str, width: int) -> list[str]:
    """Kelime bazli satir kirma.

    Karakter bazli kirsaydik kelimeler ortadan bolunurdu ve yazim
    animasyonu sirasinda satirlar surekli yeniden duzenlenirdi.
    """
    rows: list[str] = []
    current = ""
    for word in value.split(" "):
        candidate = f"{current} {word}".strip()
        if len(candidate) <= width:
            current = candidate
        else:
            if current:
                rows.append(current)
            current = word
    if current:
        rows.append(current)
    return rows or [""]
