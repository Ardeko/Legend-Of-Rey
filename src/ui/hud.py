"""HUD - asamali aciga cikarma.

Bilgi **yalnizca ilgili oldugunda** gorunur (docs/menu-ui.md 8.2):

  * Can gostergesi  : hasar aldiktan sonra 3 saniye
  * Altin sayaci    : altin toplayinca birkac saniye
  * Yanki gostergesi: kademe degisince yanip soner
  * Combo sayaci    : zincir surerken

**Kesif sirasinda ekran tamamen temiz olabilir.** Bu, karanlik atmosferi
guclendirir; bos ekran yalnizlik demektir.

Diegetik tercih (8.1): Yanki kademesi bir HUD cubugu degil, ekran kenarindaki
vinyet yogunlugudur. Buradaki gosterge yalnizca kademe *degisirken* kisa bir
onay olarak cikar.
"""
from __future__ import annotations

import math

import pygame

from src.art import palette
from src.config import (
    COMBO_THRESHOLD_HIGH, COMBO_THRESHOLD_LOW, COMBO_THRESHOLD_MID,
    HUD_HEALTH_VISIBLE_FRAMES,
)
from src.ui import text, ui_scale
from src.ui.font_data import GLYPH_HEIGHT

MARGIN = 6
HEALTH_WIDTH = 62
HEALTH_HEIGHT = 5
# Can cubugu **bolmeli**: duz bir dolgu "ne kadar kaldi" sorusunu
# ancak goz karariyla cevapliyordu. Bolmeler "kac vurus kaldi"yi bir
# bakista veriyor - okuma degil sayma isi.
HEALTH_SEGMENTS = 8
# Kaybedilen kisim ANINDA silinmiyor: soluk bir "hayalet" olarak durup
# geriden bosaliyor. Oyuncu boylece NE KADAR yedigini goruyor; anlik
# silinmede darbenin buyuklugu hic okunmuyordu.
GHOST_DELAY_FRAMES = 14       # Bosalmaya baslamadan once bekleme
GHOST_DRAIN_PER_FRAME = 0.012 # Kare basina EN AZ bosalan oran
# Erime yumusak cikisli (ease-out): fark buyukken hizli, kapanirken yavas.
# Sabit hizda bosalan bant "dolum cubugu" gibi okunuyordu; buyuk bir
# darbenin hayaleti uzun suren dumduz bir kayma oluyordu.
GHOST_EASE = 0.07
HIT_FLASH_FRAMES = 4          # Darbe aninda cubugun beyaz parlamasi
HEART_SIZE = 7                # Cubugun solundaki kalp ikonu (px)
BAR_X = MARGIN + HEART_SIZE + 3
FADE_FRAMES = 20              # Gorunurluk bitiminde yumusak sonme
# Cephane gostergesi - sol ALT kose. Can ve combo ustte, altin
# sagda; sol alt bos duruyordu ve goz oraya en son gidiyor - bir
# sayac icin dogru yer.
AMMO_X = 6
AMMO_BOTTOM = 14

GOLD_VISIBLE_FRAMES = 150
ECHO_VISIBLE_FRAMES = 120
TOAST_FRAMES = 150
# Bildirim satirinin ust kenari ve yan payi. Buyuk arayuzde katman
# 240 piksel genis; uzun bir bildirim artik satira sariliyor.
TOAST_Y = 42
TOAST_SIDE = 4


_HEART_ROWS = (".XX.XX.", "XXXXXXX", "XXXXXXX", "XXXXXXX",
               ".XXXXX.", "..XXX..", "...X...")
_heart_cache: dict[bool, pygame.Surface] = {}


def _heart_icon(beat: bool) -> pygame.Surface:
    """Kalp bir kez uretilir (CLAUDE.md 4); atan hali 2 px buyuk kopya."""
    cached = _heart_cache.get(beat)
    if cached is not None:
        return cached
    icon = pygame.Surface((HEART_SIZE, HEART_SIZE), pygame.SRCALPHA)
    body = palette.color("blood_bright")
    for row, line in enumerate(_HEART_ROWS):
        for col, cell in enumerate(line):
            if cell == "X":
                icon.set_at((col, row), body)
    # Sol-ust isik + sag-alt golge (CLAUDE.md 6).
    icon.set_at((1, 1), palette.color("white_flash"))
    icon.set_at((5, 4), palette.color("blood_dark"))
    icon.set_at((4, 5), palette.color("blood_dark"))
    if beat:
        icon = pygame.transform.scale(icon, (HEART_SIZE + 2, HEART_SIZE + 2))
    if pygame.display.get_surface() is not None:
        icon = icon.convert_alpha()
    _heart_cache[beat] = icon
    return icon


class HUD:
    def __init__(self, game) -> None:
        self.game = game
        self.health_frames = 0
        # Hayalet can: gercek canin gerisinden gelen soluk bant.
        self.ghost_ratio = 1.0
        self.ghost_hold = 0
        self.hit_flash = 0
        self.frame = 0
        self.gold_frames = 0
        # Secili sarf malzemesi - sahne her karede tazeliyor.
        self._ammo_key = ""
        self._ammo_count = 0
        self.echo_frames = 0
        self.toast = ""
        self.toast_frames = 0

        # Buyuk arayuz katmani (`ui_scale`): ekranin yarisi kadar, her
        # karede temizlenip 2x basiliyor. Bir kez uretilir.
        self._layer: pygame.Surface | None = None

        self._last_health: int | None = None
        self._last_gold: int | None = None
        self._last_echo: int | None = None
        self._shown_gold = 0.0

    # --- Bildirimler --------------------------------------------------------
    def show_toast(self, message: str, frames: int = TOAST_FRAMES) -> None:
        self.toast = message
        self.toast_frames = frames

    def reveal_health(self) -> None:
        self.health_frames = HUD_HEALTH_VISIBLE_FRAMES

    def reveal_gold(self) -> None:
        self.gold_frames = GOLD_VISIBLE_FRAMES

    def reveal_echo(self) -> None:
        self.echo_frames = ECHO_VISIBLE_FRAMES

    # --- Dongu --------------------------------------------------------------
    def update(self, player=None, gold: int = 0, echo_tier: int = 2) -> None:
        self.frame += 1
        self._update_ghost(player)
        self.health_frames = max(0, self.health_frames - 1)
        self.gold_frames = max(0, self.gold_frames - 1)
        self.echo_frames = max(0, self.echo_frames - 1)
        self.toast_frames = max(0, self.toast_frames - 1)
        self.hit_flash = max(0, self.hit_flash - 1)

        if player is not None:
            if self._last_health is not None and player.health < self._last_health:
                self.reveal_health()
                self.hit_flash = HIT_FLASH_FRAMES
            self._last_health = player.health
            # Toparlanma havuzu varken cubuk acik kalir: geri alinabilir
            # can GORUNMEZSE oyuncu karsilik vermesi gerektigini bilmez.
            if getattr(player, "rally_pool", 0) > 0:
                self.reveal_health()

        if self._last_gold is not None and gold != self._last_gold:
            self.reveal_gold()
        self._last_gold = gold

        if self._last_echo is not None and echo_tier != self._last_echo:
            self.reveal_echo()
        self._last_echo = echo_tier

        # Sayac hedefe kayarak gider: artis gorunur, hissedilir.
        difference = gold - self._shown_gold
        if abs(difference) > 0.5:
            self._shown_gold += max(1.0, abs(difference) * 0.15) * (
                1 if difference > 0 else -1)
        else:
            self._shown_gold = float(gold)

    # --- Cizim --------------------------------------------------------------
    def draw(self, surface: pygame.Surface, player=None, gold: int = 0,
             echo_tier: int = 2, toast: str = "") -> None:
        """Butun gostergeler. `toast`: sahnenin kendi bildirimi (opak).

        **Buyuk arayuz:** her sey ekranin yarisi boyutundaki bir katmana
        ayni kodla ciziliyor ve katman 2x basiliyor. Konumlar sabit
        degil yuzeyin boyundan okundugu icin koseler kendiliginden
        dogru kaliyor. Normal kademede katman yok - cizim oncekiyle
        piksel piksel ayni.
        """
        scale = ui_scale.factor(getattr(self.game, "settings", None))
        target = surface if scale == 1 else self._layer_for(surface, scale)
        if player is not None:
            self._draw_health(target, player)
            self._draw_combo(target, player)
        self._draw_gold(target, gold)
        self._draw_echo(target, echo_tier)
        self._draw_ammo(target)
        self._draw_toast(target)
        if toast:
            self._draw_line(target, toast, 255)
        if target is not surface:
            surface.blit(ui_scale.enlarge(target, scale), (0, 0))

    def _layer_for(self, surface: pygame.Surface, scale: int) -> pygame.Surface:
        size = (surface.get_width() // scale, surface.get_height() // scale)
        if self._layer is None or self._layer.get_size() != size:
            self._layer = pygame.Surface(size, pygame.SRCALPHA)
        self._layer.fill((0, 0, 0, 0))
        return self._layer

    def set_ammo(self, key: str, amount: int) -> None:
        """Secili sarf malzemesi ve adedi (`src/systems/consumables.py`).

        Sahne her karede veriyor; HUD **saklamiyor**, yalnizca ciziyor.
        """
        self._ammo_key = key
        self._ammo_count = amount

    def _draw_ammo(self, surface: pygame.Surface) -> None:
        """Ok/bomba sayaci - **yalnizca elde bir sey varsa.**

        Asamali aciga cikarma (`CLAUDE.md` 9): sarf malzemesi olmayan
        oyuncu bos bir yuva gormuyor. Bolum 1 ve 2'de bu gosterge hic
        yok, cunku orada satin alinacak bir sey de yok.
        """
        key = getattr(self, "_ammo_key", "")
        amount = getattr(self, "_ammo_count", 0)
        if not key or amount <= 0:
            return
        x = AMMO_X
        y = surface.get_height() - AMMO_BOTTOM
        self._draw_ammo_icon(surface, key, x, y)
        text.draw(surface, str(amount), x + 11, y + 1,
                  color=palette.role("ui_text"), outline=True)

    def _draw_ammo_icon(self, surface: pygame.Surface, key: str,
                        x: int, y: int) -> None:
        """Ikon **cizilir** - hangisinin secili oldugu bakisla anlasilsin.

        Harf yazsaydik ("O"/"B") oyuncunun okumasi gerekirdi; siluet
        farki bir bakista okunuyor (`CLAUDE.md` 9, diegetik tercih).
        """
        if key == "bomb":
            pygame.draw.circle(surface, palette.color("ink"), (x + 4, y + 5), 4)
            pygame.draw.circle(surface, palette.color("stone_dark"),
                               (x + 4, y + 5), 4, 1)
            surface.fill(palette.color("ember"), (x + 4, y - 1, 1, 2))
            return
        # Ok: ince govde + uc.
        surface.fill(palette.color("stone_light"), (x, y + 4, 9, 1))
        surface.fill(palette.color("bone"), (x + 7, y + 3, 2, 3))
        surface.fill(palette.color("earth_dark"), (x, y + 3, 2, 3))

    def _update_ghost(self, player) -> None:
        """Hayalet cani gercek canin ardindan surukler.

        Can ARTINCA hayalet aninda yetisiyor (iyilesme geriden gelmemeli -
        kazanc hemen okunmali); AZALINCA once bekliyor, sonra yavasca
        bosaliyor.
        """
        if player is None:
            return
        ratio = player.health_ratio
        if ratio >= self.ghost_ratio:
            self.ghost_ratio = ratio
            self.ghost_hold = 0
            return
        if self.ghost_hold < GHOST_DELAY_FRAMES:
            self.ghost_hold += 1
            return
        gap = self.ghost_ratio - ratio
        drain = max(GHOST_DRAIN_PER_FRAME, gap * GHOST_EASE)
        self.ghost_ratio = max(ratio, self.ghost_ratio - drain)

    @staticmethod
    def _fade_alpha(frames_left: int) -> int:
        if frames_left <= 0:
            return 0
        if frames_left >= FADE_FRAMES:
            return 255
        return int(255 * frames_left / FADE_FRAMES)

    def _draw_health(self, surface: pygame.Surface, player) -> None:
        """Bolmeli can cubugu + geriden bosalan hayalet + kalp.

        Uc bilgi ayni anda okunuyor:
          * **Ne kadar var**   - dolu bolme sayisi
          * **Ne kadar yedin** - hayalet bant, SOLUK (kemik) renkte: koyu
            kirmiziydi ve bos zeminle ayni okunuyordu - yenen can
            gorunmuyordu
          * **Tehlikede misin**- %25 altinda kalp ve cubuk nabiz atiyor

        11.12.2026 cilasi: isikli cerceve (sol-ust isik kurali), dolguya
        ust parlak / alt koyu iki ton, darbe aninda beyaz flas.
        """
        alpha = self._fade_alpha(self.health_frames)
        if alpha <= 0:
            return
        ratio = player.health_ratio
        rect = pygame.Rect(BAR_X, MARGIN, HEALTH_WIDTH, HEALTH_HEIGHT)
        layer = pygame.Surface((rect.width + 2, rect.height + 2),
                               pygame.SRCALPHA)
        self._draw_bar_frame(layer, alpha)
        critical = ratio < 0.25
        pulse = 0.5 + 0.5 * math.sin(self.frame * 0.22)

        # Hayalet once (altta), gercek can ustune biner.
        ghost = int(rect.width * self.ghost_ratio)
        if ghost > 0:
            layer.fill((*palette.color("bone"), int(alpha * 0.75)),
                       (1, 1, ghost, rect.height))

        filled = int(rect.width * ratio)
        if filled > 0:
            self._fill_health(layer, filled, rect.height, alpha,
                              critical and pulse > 0.5)
        self._draw_rally(layer, rect, player, ratio, alpha)

        # Bolme cizgileri EN USTTE - dolgunun uzerine oyuluyor.
        step = rect.width / HEALTH_SEGMENTS
        for index in range(1, HEALTH_SEGMENTS):
            x = 1 + int(index * step)
            layer.fill((*palette.color("ink"), alpha), (x, 1, 1, rect.height))

        if self.hit_flash > 0:
            flash = int(alpha * self.hit_flash / HIT_FLASH_FRAMES)
            layer.fill((*palette.color("white_flash"), flash),
                       (1, 1, rect.width, rect.height))
        surface.blit(layer, (rect.x - 1, rect.y - 1))
        beat = critical and pulse > 0.75
        self._draw_heart(surface, MARGIN, MARGIN - 1, alpha, beat)

    @staticmethod
    def _draw_bar_frame(layer: pygame.Surface, alpha: int) -> None:
        """Koyu zemin + 1 px cerceve: ust kenar isikli, alt kenar golgeli."""
        width, height = layer.get_size()
        layer.fill((*palette.color("ink"), alpha))
        layer.fill((*palette.color("stone_dark"), alpha), (0, 0, width, 1))
        layer.fill((*palette.color("stone_dark"), alpha), (0, 0, 1, height))
        layer.fill((*palette.color("void"), alpha), (0, height - 1, width, 1))

    @staticmethod
    def _fill_health(layer: pygame.Surface, filled: int, height: int,
                     alpha: int, throb: bool) -> None:
        """Dolu kisim iki tonlu: ust sira parlak, alt sira koyu (hacim)."""
        body = palette.color("danger_bright" if throb else "blood_bright")
        top = palette.color("white_flash" if throb else "flesh_light")
        bottom = palette.color("blood")
        layer.fill((*body, alpha), (1, 1, filled, height))
        layer.fill((*top, int(alpha * 0.55)), (1, 1, filled, 1))
        layer.fill((*bottom, alpha), (1, height, filled, 1))

    def _draw_heart(self, surface: pygame.Surface, x: int, y: int,
                    alpha: int, beat: bool) -> None:
        """7x7 piksel kalp. Kritik canda atiyor (bir piksel buyur)."""
        icon = _heart_icon(beat)
        if beat:
            x, y = x - 1, y - 1
        if alpha < 255:
            icon = icon.copy()
            icon.set_alpha(alpha)
        surface.blit(icon, (x, y))

    def _draw_rally(self, layer: pygame.Surface, rect: pygame.Rect, player,
                    ratio: float, alpha: int) -> None:
        """Toparlanma (yetenek agaci, TAS 3b): geri alinabilir can.

        Gercek canin hemen saginda, ALTIN ve CIZGILI bir bant - renk korlugu
        icin sekil kanali cizgiler (`CLAUDE.md` 10). Sure bitmeye yakin
        yanip soner: "simdi vur ya da kaybet".
        """
        pool = getattr(player, "rally_pool", 0)
        if pool <= 0 or not player.max_health:
            return
        left = getattr(player, "rally_frames", 0)
        if left < 40 and (self.frame // 6) % 2 == 0:
            return
        start = int(rect.width * ratio)
        width = min(rect.width - start,
                    max(1, int(rect.width * pool / player.max_health)))
        tone = (*palette.color("gold"), alpha)
        for x in range(start, start + width):
            if x % 2 == 0:
                layer.fill(tone, (1 + x, 1, 1, rect.height))
            else:
                layer.fill(tone, (1 + x, 1, 1, 1))

    def _draw_combo(self, surface: pygame.Surface, player) -> None:
        combo = getattr(player, "combo", None)
        if combo is None or combo.count < 2:
            return
        colour = palette.role("ui_text")
        if combo.count >= COMBO_THRESHOLD_HIGH:
            colour = palette.color("violet_bright")
        elif combo.count >= COMBO_THRESHOLD_MID:
            colour = palette.color("gold")
        elif combo.count >= COMBO_THRESHOLD_LOW:
            colour = palette.color("ember_light")

        # Esik asildiginda kisa bir buyume - sayiyi izlemeye gerek kalmadan
        # ilerlemeyi hissedersin.
        pop = 0
        if combo.frames_since_hit < 6:
            pop = 1
        text.draw(surface, str(combo.count),
                  surface.get_width() - MARGIN, MARGIN - pop,
                  color=colour, align="right", outline=True)

    def _draw_gold(self, surface: pygame.Surface, gold: int) -> None:
        alpha = self._fade_alpha(self.gold_frames)
        if alpha <= 0:
            return
        y = MARGIN + HEALTH_HEIGHT + 6
        # Jeton da SOLMALI. `pygame.draw.circle` alfayi yok sayiyor -
        # sayi silinirken jeton tam opak kalip birden kayboluyordu.
        # Alfali bir yuzeye cizip blit etmek tek dogru yol.
        coin = pygame.Surface((7, 7), pygame.SRCALPHA)
        pygame.draw.circle(coin, (*palette.color("gold"), alpha), (3, 3), 3)
        # Sol ustten isik (CLAUDE.md 6): tek piksellik parlak nokta.
        coin.fill((*palette.color("white_flash"), alpha), (2, 1, 1, 1))
        surface.blit(coin, (MARGIN, y + 1))
        text.draw(surface, str(int(self._shown_gold)), MARGIN + 10, y,
                  color=palette.role("ui_text_bright"), alpha=alpha)

    def _draw_echo(self, surface: pygame.Surface, echo_tier: int) -> None:
        alpha = self._fade_alpha(self.echo_frames)
        if alpha <= 0:
            return
        # Kademe degisince kisa bir yanip sonme.
        blink = (math.sin(self.frame * 0.3) * 0.5 + 0.5)
        alpha = int(alpha * (0.55 + blink * 0.45))
        dots = "●" * (echo_tier + 1) + "○" * (2 - echo_tier)
        # **MOR** (24.08.2026). Kademe gostergesi camgobegi kalan son
        # yerdi: ses mor, vinyet mor, ortaya cikanlar mor ama kademe
        # camgobegi. Yanki'nin butun kanallari ayni renk ailesinde olmali
        # (Arda: "mor konusan seyin senin yankin oldugunu anlamasi lazim").
        colour = (palette.color("violet_bright") if echo_tier > 0
                  else palette.color("stone_dark"))
        text.draw(surface, dots, surface.get_width() - MARGIN,
                  MARGIN + GLYPH_HEIGHT + 4, color=colour, align="right",
                  alpha=alpha)

    def _draw_toast(self, surface: pygame.Surface) -> None:
        alpha = self._fade_alpha(self.toast_frames)
        if alpha <= 0 or not self.toast:
            return
        self._draw_line(surface, self.toast, alpha)

    @staticmethod
    def _draw_line(surface: pygame.Surface, message: str, alpha: int) -> None:
        """Bildirim - ortada, sigmazsa satira sarilarak.

        Tek satirlik ilk surum 480 piksele gore yazilmisti; buyuk arayuzun
        240 piksellik katmaninda uzun Turkce bildirim iki kenardan
        tasiyordu.
        """
        width = surface.get_width()
        rows = text.wrap(message, width - TOAST_SIDE * 2)
        y = TOAST_Y
        for row in rows:
            text.draw(surface, row, width // 2, y,
                      color=palette.color("violet_bright"), align="center",
                      outline=True, alpha=alpha)
            y += GLYPH_HEIGHT + 2
