"""Yanki'nin gorsel dili - yardim ve bedel ayni anda.

Gorevin bitis olcutu: *"Yanki'yi actigimda hem yardim aldigimi hem bir sey
kaybettigimi AYNI ANDA hissetmeliyim."* O yuzden acildigi anda ekranda iki
sey birden oluyor:

    **kazanc**  duvar ardindaki dusmanlar beliriyor, gizli gecitler parliyor
    **bedel**   ekran kenari kararıyor, renkler kayiyor, savunma dusuyor

Ikisi ayni egriden besleniyor (`EchoState.strength`), yani biri olmadan
digeri gorunemiyor. Ayri degiskenlere baglansaydi bir gun biri "vinyeti
biraz azaltalim" der ve mekanigin kalbi sessizce olurdu.

## Kademe HUD cubugu degil

Kademe **vinyetin yogunluguyla** okunuyor (CLAUDE.md 9: diegetik tercih
et). BERRAK'ta kenar hafif kararir ve uzagi gorursun; BULANIK'ta daha cok
kararir ama az gorursun - kotu takas gozle hissedilir. Sol ustte kucuk bir
gosterge yalnizca kademe **degistiginde** beliriyor (asamali aciga
cikarma).
"""
from __future__ import annotations

import math

import pygame

from src.art import palette
from src.art.glow import radial_glow
from src.config import (
    ECHO_TIER_CLEAR, ECHO_TIER_MURKY, ECHO_TIER_SILENT, INTERNAL_HEIGHT,
    INTERNAL_WIDTH, SONAR_MAX_RADIUS,
)
from src.systems.echo import Answer

# Kademeye gore vinyet rengi. BULANIK daha bogucu - takas gozle okunsun.
TIER_TINT = {
    ECHO_TIER_CLEAR: "violet_dark",
    ECHO_TIER_MURKY: "abyss_dark",
    ECHO_TIER_SILENT: "void",
}

# Kromatik kayma: kanallar birer piksel ayrilir. Bir piksel yeter -
# fazlasi "bozuk ekran" gibi okunur, "baska bir sey duyuyorum" gibi degil.
CHROMA_SHIFT = 1

_vignette_cache: dict[tuple, pygame.Surface] = {}


def clear_cache() -> None:
    """Ekran yeniden kurulunca cagriliyor (`src/art/caches.py`).

    Vinyet yuzeyleri de `convert`li: ekran bicimi degisince bayatliyorlar
    ve her karede tek tek donusturulmeye baslaniyorlar.
    """
    _vignette_cache.clear()
    _outline_cache.clear()
    _tint_cache.clear()


def draw_reveal(surface: pygame.Surface, offset: tuple[int, int],
                echo, player, enemies, walls=()) -> None:
    """Kazanc tarafi: duvar ardindaki dusmanlar ve gizli gecitler.

    Menzil disindakiler **hic** cizilmez - Yanki her seyi gostermiyor,
    yakini gosteriyor. BULANIK'ta menzil 96 piksel: bir odanin yarisi.
    """
    if not echo.active or echo.sight_range <= 0.0:
        return
    ox, oy = offset
    px, py = player.body.center_x, player.body.center_y
    reach = echo.sight_range
    # Yetenek agacinin gorus carpani (YANKI dali: ERIM, KAVRAYIS).
    # `EchoState`'e koymadik - o sinif oyuncuyu tanimiyor ve durumu saf
    # kalmali. Menzili KULLANAN taraf carpani biniyor.
    skills = getattr(player, "skills", None)
    if skills:
        from src.systems import skilltree
        reach *= skilltree.echo_sight_scale(skills, player)

    for enemy in enemies:
        # **Sessiz gorunmuyor.** Katman 3'un ilk sorusu: yardimci
        # sistem her seyi gostermiyor.
        if not getattr(enemy, "echo_visible", True):
            continue
        distance = math.hypot(enemy.body.center_x - px,
                              enemy.body.center_y - py)
        if distance > reach:
            continue
        # Uzaktakiler daha silik: menzilin kenarinda kayboluyor.
        fade = 1.0 - (distance / reach) ** 2
        _draw_silhouette(surface, enemy, ox, oy, fade, echo)

    for wall in walls:
        if math.hypot(wall.rect.centerx - px, wall.rect.centery - py) > reach:
            continue
        _draw_crack(surface, wall, ox, oy, echo)


def draw_phantom(surface: pygame.Surface, offset: tuple[int, int],
                 echo, phantom) -> None:
    """Orada olmayan sey (docs/korku.md 4.4).

    Gercek bir aciga cikarma gibi ciziliyor - **ayirt edilebilir
    olsaydi mekanik olurdu.** Tek fark yaklasinca sonmesi; oyuncu bunu
    ancak yanina gidince ogreniyor.

    `draw_reveal` ile ayni renkte ve ayni parlaklikta: uc kanal da mor
    (ses, vinyet, aciga cikan sey). Hayalet o aileye ait gorunmeli.
    """
    if not phantom.active or not echo.active:
        return
    ox, oy = offset
    alpha = phantom.alpha
    if alpha <= 0.0:
        return

    x = int(phantom.x) - ox
    y = int(phantom.y) - oy
    colour = palette.color("violet_bright")
    # Govde: gercek siluetlerle ayni olcude kucuk bir dikdortgen.
    width = max(1, int(6 * alpha))
    height = max(1, int(14 * alpha))
    glow = radial_glow(int(16 * alpha) or 1, colour, peak=0.42 * alpha)
    surface.blit(glow, (x - glow.get_width() // 2,
                        y - glow.get_height() // 2),
                 special_flags=pygame.BLEND_RGB_ADD)
    surface.fill(colour, (x - width // 2, y - height // 2, width, height))


def _draw_silhouette(surface, enemy, ox: int, oy: int, fade: float,
                     echo) -> None:
    """Dusmanin Yanki konturu - sprite'in KENDI cizgisi, blok degil.

    **11.12.2026'ya kadar dolgun bir mor dikdortgendi** (alfa 150). Ekranda
    zaten gorunen dusmanin ustune basiliyor ve tell pozunu, tehlike
    parlamasini, silahi tamamen ortuyordu: Yanki'yi acan oyuncu dovuste
    dusmani OKUYAMIYORDU. Yanki'nin "kullanissiz" bulunmasinin bir sebebi
    buydu. Artik sprite'in maskesinden cikan ince bir kontur + cok hafif
    bir ic dolgu: dusman gorunur kaliyor, Yanki onu "isaretliyor".

    Renk ailesi ayni (24.08.2026 karari): ses mor, vinyet mor, ortaya
    cikanlar mor - "mor olan sey sana gosteriyor".
    """
    colour = palette.color("violet_bright" if echo.tier == ECHO_TIER_CLEAR
                           else "violet")
    rendered = getattr(enemy, "last_render", None)
    if rendered is None:
        rect = enemy.body.rect.move(-ox, -oy)
        pygame.draw.rect(surface, colour, rect, 1)
        return
    image, (wx, wy) = rendered
    x, y = int(wx) - ox, int(wy) - oy
    points = _outline_points(image)
    if not points:
        return
    alpha_fill = int(38 * fade * echo.strength)
    if alpha_fill > 0:
        tint = _tint_mask(image, colour, alpha_fill)
        surface.blit(tint, (x, y))
    edge = colour if fade > 0.5 else palette.color("violet")
    for px, py in points:
        surface.set_at((x + px, y + py), edge)


_outline_cache: dict[int, list[tuple[int, int]]] = {}
_tint_cache: dict[tuple[int, tuple, int], pygame.Surface] = {}


def _outline_points(image: pygame.Surface) -> list[tuple[int, int]]:
    """Sprite'in dis kontur pikselleri - kare yuzeyi basina bir kez."""
    key = id(image)
    points = _outline_cache.get(key)
    if points is None:
        mask = pygame.mask.from_surface(image, 40)
        points = mask.outline() if mask.count() else []
        if len(_outline_cache) > 512:
            _outline_cache.clear()
        _outline_cache[key] = points
    return points


def _tint_mask(image: pygame.Surface, colour, alpha: int) -> pygame.Surface:
    """Sprite seklinde yari saydam mor dolgu (dikdortgen degil)."""
    step = max(1, alpha // 8) * 8          # onbellek kademeli
    key = (id(image), tuple(colour), step)
    tint = _tint_cache.get(key)
    if tint is None:
        mask = pygame.mask.from_surface(image, 40)
        tint = mask.to_surface(setcolor=(*colour, step),
                               unsetcolor=(0, 0, 0, 0)).convert_alpha()
        if len(_tint_cache) > 512:
            _tint_cache.clear()
        _tint_cache[key] = tint
    return tint


def _draw_crack(surface, wall, ox: int, oy: int, echo) -> None:
    """Kirilabilir duvarin catlagi - yalnizca Yanki ile gorunur."""
    rect = wall.rect.move(-ox, -oy)
    glow = radial_glow(max(6, rect.width // 2),
                       palette.color("violet_bright"),
                       peak=0.35 * echo.strength)
    surface.blit(glow, (rect.centerx - glow.get_width() // 2,
                        rect.centery - glow.get_height() // 2),
                 special_flags=pygame.BLEND_RGB_ADD)
    pygame.draw.rect(surface, palette.color("violet_bright"), rect, 1)


def draw_sonar(surface: pygame.Surface, offset: tuple[int, int], echo,
               player, enemies, walls=()) -> None:
    """Ses haritasi: genisleyen bir halka, gordugu her seyi bir an
    beyaz kontura bogar (docs/bolum-03.md Oda 2, "sonar gibi").

    `draw_reveal`'dan ayri bir mekanik - o surekli, karanlik-menzilli bir
    goruntu; bu tek seferlik bir darbe. Ikisi ayni karede de aktif olabilir
    (biri Yanki kademesinden, digeri sonar tetiklenmesinden).
    """
    if not echo.sonar_active:
        return
    ox, oy = offset
    progress = echo.sonar_progress
    radius = max(1, int(SONAR_MAX_RADIUS * progress))
    fade = 1.0 - progress
    px = int(player.body.center_x) - ox
    py = int(player.body.center_y) - oy

    ring = pygame.Surface((radius * 2 + 4, radius * 2 + 4), pygame.SRCALPHA)
    pygame.draw.circle(ring, (*palette.color("bone"), int(210 * fade)),
                       (radius + 2, radius + 2), radius, 2)
    surface.blit(ring, (px - radius - 2, py - radius - 2))

    reach = radius + 8.0
    colour = palette.color("bone")
    for enemy in enemies:
        if not getattr(enemy, "echo_visible", True):
            continue                    # sonar da gostermiyor
        distance = math.hypot(enemy.body.center_x - player.body.center_x,
                              enemy.body.center_y - player.body.center_y)
        if distance <= reach:
            pygame.draw.rect(surface, colour, enemy.body.rect.move(-ox, -oy), 1)
    for wall in walls:
        distance = math.hypot(wall.rect.centerx - player.body.center_x,
                              wall.rect.centery - player.body.center_y)
        if distance <= reach:
            pygame.draw.rect(surface, colour, wall.rect.move(-ox, -oy), 1)


def draw_dim(surface: pygame.Surface, echo) -> None:
    """Bedel: dunya kararir. **Ortaya cikanlardan ONCE cizilir.**

    Sira onemli. Once bedeli sonra kazanci cizmistim ve Yanki acilinca ekran
    kararacagina **aydinlaniyordu**: siluetler ve duvar parlamalari
    karartmanin ustune biniyordu. Dogrusu dunyanin geri cekilmesi, gizli
    seylerin o karanligi **delerek** cikmasi. Kontrast da boyle olusuyor -
    parlamalar parlak oldugu icin degil, geri kalan sondugu icin one cikiyor.

    Iki katman: butun ekrana hafif bir sonme + kenarlarda vinyet.
    """
    if not echo.active:
        return

    # Genel sonme - carpimla, alfayla degil. Yanki dunyayi **geri cekiyor**.
    fade = int(255 * (1.0 - 0.22 * echo.strength))
    surface.fill((fade, fade, fade), special_flags=pygame.BLEND_RGB_MULT)

    strength = echo.vignette
    if strength <= 0.0:
        return
    key = (round(strength, 2), echo.tier)
    veil = _vignette_cache.get(key)
    if veil is None:
        veil = _build_vignette(strength, echo.tier)
        if len(_vignette_cache) > 48:
            _vignette_cache.clear()
        _vignette_cache[key] = veil
    surface.blit(veil, (0, 0))


def draw_fringe(surface: pygame.Surface, echo) -> None:
    """Kromatik kayma - en son, her seyin uzerine."""
    if echo.active:
        _draw_chroma(surface, echo)


def _build_vignette(strength: float, tier: int) -> pygame.Surface:
    veil = pygame.Surface((INTERNAL_WIDTH, INTERNAL_HEIGHT), pygame.SRCALPHA)
    colour = palette.color(TIER_TINT.get(tier, "void"))
    # Kenardan merkeze dogru zayiflayan cerceveler - ucuz gradyan.
    steps = 34
    for i in range(steps):
        alpha = int(255 * strength * (1.0 - i / steps) ** 2 * 0.55)
        if alpha <= 0:
            continue
        pygame.draw.rect(veil, (*colour, alpha),
                         pygame.Rect(i, i, INTERNAL_WIDTH - i * 2,
                                     INTERNAL_HEIGHT - i * 2), 1)
    return veil.convert_alpha()


def _draw_chroma(surface: pygame.Surface, echo) -> None:
    """Kromatik kayma - tek kanal, bir piksel.

    **Ilk hali ekrani aydinlatiyordu.** Tum goruntuyu `set_alpha` ile
    solduruğ iki kez eklemeli harmanliyordum; `BLEND_RGB_ADD` alfayi agirlik
    olarak kullanmiyor, RGB'yi oldugu gibi ekliyor. Sonuc: Yanki acilinca
    ekran kararacagina parliyordu - bedel tam tersine donmustu.

    Dogrusu **gercek kromatik sapma**: yalnizca mavi kanal bir piksel
    kaydiriliyor ve eklemeden once carpimla kisiliyor. Kenarlarda mor bir
    hale birakiyor, goruntuyu aydinlatmiyor.

    Bu ders projede ucuncu kez ogrenildi (DEVIR.md 10). `tests/test_echo.py`
    artik parlakligi olcup bekciligini yapiyor.
    """
    if echo.strength < 0.4:
        return
    ghost = surface.copy()
    # Kirmizi ve yesili sifirla, maviyi kis: geriye ince bir mor fringe kalir.
    level = int(90 * echo.strength)
    ghost.fill((0, 0, level), special_flags=pygame.BLEND_RGB_MULT)
    surface.blit(ghost, (CHROMA_SHIFT, 0), special_flags=pygame.BLEND_RGB_ADD)


ANSWER_ARROW_HALF = 6             # Cevap okunun yarim boyu (px)
ANSWER_ARROW_HEAD = 4             # Ok ucunun derinligi (px)


def draw_answer(surface: pygame.Surface, offset: tuple[int, int],
                echo, player) -> None:
    """Yanki'nin cevabi - kelimesiz.

    Dogru cevap net bir ok; eksik cevap titrek bir ok; **yalan da net bir
    ok** cizer. Yalanin yalan oldugu ekranda yazmaz - oyuncu kademesini
    bilir ve riski kendi hesaplar. Yazsaydi mekanik anlamsizlasirdi.
    """
    if echo.answer_frames <= 0 or echo.last_answer is Answer.NONE:
        return
    ox, oy = offset
    x = int(player.body.center_x) - ox
    y = int(player.body.top) - oy - 16

    if echo.last_answer is Answer.PARTIAL:
        # Eksik cevap titrer - guvenilmezligi hareketiyle belli eder.
        x += int(math.sin(echo.answer_frames * 0.4) * 2)

    # Cevap oku da Yanki'nin isi - ayni mor. 11.12.2026'ya kadar yukari
    # egik bir ucgendi ve yonu hic degismiyordu (`answer_direction`
    # atanmiyordu); simdi kolyenin yonune (ya da yalaninda tersine)
    # bakan yatay bir ok: sap + uc. Koyu kontur, acik zeminde de okunsun.
    colour = palette.color("violet_bright")
    edge = palette.color("violet_dark")
    direction = echo.answer_direction or 1
    tip = x + direction * ANSWER_ARROW_HALF
    tail = x - direction * ANSWER_ARROW_HALF
    shaft_end = tip - direction * ANSWER_ARROW_HEAD
    left, right = sorted((tail, shaft_end))
    surface.fill(edge, (left - 1, y - 2, right - left + 3, 5))
    for i in range(ANSWER_ARROW_HEAD + 1):
        column = tip - direction * i
        surface.fill(edge, (column - 1, y - i - 1, 3, 2 * i + 3))
    surface.fill(colour, (left, y - 1, right - left + 1, 3))
    for i in range(ANSWER_ARROW_HEAD + 1):
        surface.fill(colour, (tip - direction * i, y - i, 1, 2 * i + 1))


# --- Yanki 2.0 (11.12.2026) ---------------------------------------------------
# Onsezi ve Yanki Ani - `systems/echo.py` ve `config.py` YANKI 2.0 basligi.
# Renk ayni aile (mor): "mor olan sey sana gosteriyor" kurali burada da.

MOMENT_RING_FRAMES = 16          # Anin acilis halkasi bu kadar genisler
MOMENT_RING_RADIUS = 64
MOMENT_TINT = 0.18               # Yavas dunyanin sonme payi (carpim)


def draw_foresight(surface: pygame.Surface, offset: tuple[int, int],
                   echo, player, enemies) -> None:
    """Onsezi: tell'deki dusmanin VURACAGI yer, dolan bir serit olarak.

    Serit dusmanin tarafindan ucuna dogru tell ilerledikce doluyor; dolu
    oldugu an vurus iniyor. Yani hem NEREYE hem NE ZAMAN okunuyor - ve
    sekil olarak, renge bagli degil (CLAUDE.md 10).

    Sessiz dusman gorunmuyor (Katman 3 kurali) ve kutusunu kendi kuran
    dusman (ok, patlama, boss) `foresight_rect` ile `None` donuyor.
    """
    if not echo.attuned:
        return
    ox, oy = offset
    px, py = player.body.center_x, player.body.center_y
    for enemy in enemies:
        if getattr(enemy, "dead", False) or not getattr(enemy, "telegraphing", False):
            continue
        if not getattr(enemy, "echo_visible", True):
            continue
        rect_fn = getattr(enemy, "foresight_rect", None)
        rect = rect_fn() if rect_fn is not None else None
        if rect is None:
            continue
        distance = math.hypot(enemy.body.center_x - px, enemy.body.center_y - py)
        progress = enemy.tell_progress
        weight = echo.foresight(distance, progress)
        if weight <= 0.0:
            continue
        _draw_strike(surface, rect.move(-ox, -oy), enemy.facing, progress,
                     weight, echo.tier)


def _draw_strike(surface: pygame.Surface, rect: pygame.Rect, facing: int,
                 progress: float, weight: float, tier: int) -> None:
    if rect.width <= 0 or rect.height <= 0:
        return
    bright = palette.color("violet_bright" if tier == ECHO_TIER_CLEAR
                           else "violet")
    zone = pygame.Surface(rect.size, pygame.SRCALPHA)
    zone.fill((*bright, int(22 * weight)))
    # Dolan serit: dusmanin tarafindan uca.
    filled = max(1, int(rect.width * min(1.0, progress)))
    fill_x = 0 if facing > 0 else rect.width - filled
    zone.fill((*bright, int(64 * weight)), (fill_x, 0, filled, rect.height))
    surface.blit(zone, rect.topleft)
    # Zemin cizgisi: dolan kismin ALT kenari parlak - serit ince kalsa da
    # ne kadarinin doldugu okunur.
    surface.fill(bright, (rect.x + fill_x, rect.bottom - 1, filled, 1))
    # Kose isaretleri - tam cerceve kutuyu "duvar" gibi gosteriyordu.
    corner = palette.color("bone") if progress > 0.8 else bright
    arm = 3
    for cx, cy, dx, dy in ((rect.left, rect.top, 1, 1),
                           (rect.right - 1, rect.top, -1, 1),
                           (rect.left, rect.bottom - 1, 1, -1),
                           (rect.right - 1, rect.bottom - 1, -1, -1)):
        pygame.draw.line(surface, corner, (cx, cy), (cx + dx * arm, cy))
        pygame.draw.line(surface, corner, (cx, cy), (cx, cy + dy * arm))


def draw_exposed(surface: pygame.Surface, offset: tuple[int, int],
                 enemies, frame: int) -> None:
    """ACIK dusman: Yanki Ani'nin odulu. Yanki kapansa da gorunur -
    kazanilmis bir sey, acik tutulan bir duyu degil."""
    ox, oy = offset
    for enemy in enemies:
        left = getattr(enemy, "exposed_frames", 0)
        if left <= 0 or getattr(enemy, "dead", False):
            continue
        rect = enemy.body.rect.move(-ox, -oy).inflate(4, 4)
        # Son yarim saniye titreyerek sonuyor - bittigini haber veriyor.
        if left < 30 and (frame // 3) % 2:
            continue
        colour = palette.color("violet_bright")
        pygame.draw.rect(surface, colour, rect, 1)
        # Bas ustunde elmas: renk gormeyen oyuncu da sekli gorur.
        cx, top = rect.centerx, rect.top - 5
        pygame.draw.polygon(surface, palette.color("bone"),
                            ((cx, top - 3), (cx + 3, top), (cx, top + 3),
                             (cx - 3, top)))


def draw_moment(surface: pygame.Surface, offset: tuple[int, int],
                echo, player) -> None:
    """Yanki Ani: dunya yavaslarken sonuk bir mor perde ve acilis halkasi."""
    if not echo.in_moment:
        return
    progress = echo.moment_progress
    # Perde: anin basinda en koyu, sonunda kalkiyor.
    shade = MOMENT_TINT * (1.0 - progress)
    level = int(255 * (1.0 - shade))
    blue = min(255, level + int(40 * shade))
    surface.fill((level, int(level * 0.92), blue),
                 special_flags=pygame.BLEND_RGB_MULT)
    elapsed = echo.moment_total - echo.moment_frames
    if elapsed > MOMENT_RING_FRAMES:
        return
    ox, oy = offset
    t = elapsed / MOMENT_RING_FRAMES
    radius = max(2, int(MOMENT_RING_RADIUS * (1.0 - (1.0 - t) ** 3)))
    px = int(player.body.center_x) - ox
    py = int(player.body.center_y) - oy
    ring = pygame.Surface((radius * 2 + 4, radius * 2 + 4), pygame.SRCALPHA)
    pygame.draw.circle(ring, (*palette.color("violet_bright"), int(220 * (1 - t))),
                       (radius + 2, radius + 2), radius, 2)
    surface.blit(ring, (px - radius - 2, py - radius - 2))
