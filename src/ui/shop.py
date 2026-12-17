"""Dukkan paneli - Mum Bekcisi'nin tabagi, her yerde ayni.

Ilk surum `chapter03.py` icinde yaziliydi: bir baslik, yazilar, fiyatlar.
Arda, 23.09.2026: *"Daha fazla dukkan olmali"* - bekci artik B6, B9, B12
ve B15'te de beliriyor. Panel bolume ait olmaktan cikti; ciziminin tek
yeri burasi.

## Ne degisti (UX)

    Ikon      her satirin solunda cizilmis bir nesne (ok demeti, bomba,
              mesale, kalkan). Yazi okumadan "ne" anlasiliyor.
    Altin     panelin ustunde oyuncunun altini, sikke ikonuyla.
              Onceden fiyat vardi ama "param yetiyor mu" icin HUD'a
              bakmak gerekiyordu.
    Yetmiyor  fiyat kan renginde **ve** ustu cizili - renk korlugu icin
              sekil kanali (`CLAUDE.md` 10).
    Canta     sarf malzemelerinde elde kac tane oldugu (`3/9`). Dolu
              cantaya almak paranin cope gitmesi demekti ve oyuncu
              bunu goremiyordu.
    Tuslar    alt satirdaki ipucu **atama tablosundan**: "[Esc]" sabit
              yazisi tusu degistiren oyuncuya yalan soyluyordu.

## 16.12.2026 - gorsel gecis

    Portre    solda Mum Bekcisi (64x96, `assets/portraits/keeper.png`).
              Tezgah bir listeden cok bir **karsilasma** oldu.
    Ikonlar   AI sayfasindan dilimlenmis 16 px satir ikonu, secili
              teklif icin 32 px (`src/art/icons.py`). Dosya yoksa eski
              9x9 cizim (`_draw_icon`) - bir ikonun eksikligi tezgahi
              bozmamali.
    Serit     aciklama satirlarin icinden alttaki seride tasindi. Satirlar
              esit boyda; her teklifin (sarf, mesale, onarim dahil)
              artik bir aciklamasi var - onceden yalnizca tilsimlarin.
"""
from __future__ import annotations

from typing import Sequence

import pygame

from src.art import icons, palette
from src.art.portrait import portrait
from src.config import (
    INTERNAL_HEIGHT, INTERNAL_WIDTH, SHOP_BOTTOM_MARGIN, SHOP_DESC_COLUMNS,
    SHOP_DESC_LINES, SHOP_DETAIL, SHOP_FOOTER, SHOP_HEADER, SHOP_KEY_COLUMNS,
    SHOP_PORTRAIT_COLUMN, SHOP_ROW, SHOP_TOP, SHOP_WIDTH,
)
from src.core.input import Action, InputManager
from src.systems import charms, consumables, economy
from src.systems.economy import TradeOffer
from src.systems.save import SaveData
from src.ui import text
from src.ui.dialogue import _wrap
from src.ui.font_data import GLYPH_HEIGHT, LINE_GAP
from src.ui.i18n import t
from src.ui.widgets import panel

LINE = GLYPH_HEIGHT + LINE_GAP
BODY_HEIGHT = (INTERNAL_HEIGHT - SHOP_TOP - SHOP_HEADER - SHOP_FOOTER - SHOP_DETAIL
               - SHOP_BOTTOM_MARGIN)
KEEPER = "keeper"
PORTRAIT_SIZE = (64, 96)
# Satir ikonlarinin dosya adlari - tilsimlar kendi anahtariyla.
_ICON_FILES: dict[str, str] = {"echo": "echo_repair"}
# Her teklifin aciklamasi. Anahtarlar duz metin (`tests/test_lang.py`).
_DESC_KEYS: dict[str, str] = {
    "arrow": "item.arrow_desc",
    "bomb": "item.bomb_desc",
    "shield": "shop.shield_desc",
    "torch": "shop.torch_desc",
    "echo": "shop.echo_repair_desc",
}


def step_index(input_state: InputManager, index: int, count: int) -> int:
    """Yukari/asagi ile secim - uclar birbirine bagli."""
    if count <= 0:
        return 0
    if input_state.pressed(Action.UP):
        return (index - 1) % count
    if input_state.pressed(Action.DOWN):
        return (index + 1) % count
    return index


def wants_close(input_state: InputManager) -> bool:
    return input_state.pressed(Action.CANCEL) or input_state.pressed(Action.PAUSE)


def wants_buy(input_state: InputManager) -> bool:
    return input_state.pressed(Action.CONFIRM)


def _pages(offers: Sequence[TradeOffer]) -> list[range]:
    """Esit satirlarla sayfala - sayfa basina `BODY_HEIGHT // SHOP_ROW`."""
    per_page = max(1, BODY_HEIGHT // SHOP_ROW)
    pages = [range(i, min(i + per_page, len(offers)))
             for i in range(0, len(offers), per_page)]
    return pages or [range(0)]


def _panel_rect(rows: int) -> pygame.Rect:
    """Portre sutunu satir+seritten uzunsa panel portreye gore uzar."""
    body = max(rows * SHOP_ROW + SHOP_DETAIL, PORTRAIT_SIZE[1] + 6)
    height = SHOP_HEADER + body + SHOP_FOOTER
    return pygame.Rect((INTERNAL_WIDTH - SHOP_WIDTH) // 2, SHOP_TOP,
                       SHOP_WIDTH, height)


def draw(surface: pygame.Surface, offers: Sequence[TradeOffer], index: int,
         save_data: SaveData | None, title_key: str, input_state: InputManager | None,
         frame: int = 0) -> None:
    """Paneli ciz. Durum (acik mi, secim) sahnede; burasi yalnizca goruntu."""
    pages = _pages(offers)
    page = next((p for p in pages if index in p), pages[0])
    rect = _panel_rect(len(page))
    panel(surface, rect)
    _draw_header(surface, rect, title_key, save_data, pages, page)
    _draw_keeper(surface, rect)
    content = _content_rect(rect)
    y = content.y
    for i in page:
        _draw_row(surface, content, y, offers[i], i == index, save_data, frame)
        y += SHOP_ROW
    if 0 <= index < len(offers):
        _draw_detail(surface, content, offers[index], save_data)
    _draw_footer(surface, rect, input_state)


def _content_rect(rect: pygame.Rect) -> pygame.Rect:
    """Portre sutununun sagi, baslik ile alt bilgi arasi."""
    x = rect.x + SHOP_PORTRAIT_COLUMN
    return pygame.Rect(x, rect.y + SHOP_HEADER, rect.right - x,
                       rect.height - SHOP_HEADER - SHOP_FOOTER)


def _draw_header(surface: pygame.Surface, rect: pygame.Rect, title_key: str,
                 save_data: SaveData | None, pages: list[range], page: range) -> None:
    # Ust serit - bekcinin mor alevi, panelin kimligi.
    surface.fill(palette.color("violet_dark"), (rect.x + 1, rect.y + 1,
                                                rect.width - 2, SHOP_HEADER - 5))
    surface.fill(palette.color("violet"), (rect.x + 1, rect.y + SHOP_HEADER - 4,
                                           rect.width - 2, 1))
    text.draw(surface, t(title_key), rect.x + 8, rect.y + 4,
              color=palette.color("violet_bright"))
    gold = getattr(save_data, "gold", 0) if save_data is not None else 0
    _draw_coin(surface, rect.right - 12, rect.y + 9)
    text.draw(surface, str(gold), rect.right - 18, rect.y + 4,
              color=palette.color("gold"), align="right")
    if len(pages) > 1:
        text.draw(surface, f"{pages.index(page) + 1}/{len(pages)}",
                  rect.centerx + 30, rect.y + 4, align="center")


def _draw_keeper(surface: pygame.Surface, rect: pygame.Rect) -> None:
    """Sol sutun: bekcinin portresi ve ince mor cerceve."""
    x, y = rect.x + 5, rect.y + SHOP_HEADER + 1
    w, h = PORTRAIT_SIZE
    image = portrait(KEEPER)
    surface.fill(palette.color("ink"), (x - 1, y - 1, w + 2, h + 2))
    if image is not None:
        surface.blit(image, (x, y))
    pygame.draw.rect(surface, palette.color("violet_dark"), (x - 1, y - 1, w + 2, h + 2), 1)
    # Sutunu iceriktan ayiran cizgi - portrenin alti bos kalinca da panel bolunmus okunur.
    line_x = rect.x + SHOP_PORTRAIT_COLUMN - 4
    surface.fill(palette.color("stone_dark"),
                 (line_x, rect.y + SHOP_HEADER, 1, rect.height - SHOP_HEADER - SHOP_FOOTER))


def _draw_footer(surface: pygame.Surface, rect: pygame.Rect,
                 input_state: InputManager | None) -> None:
    footer = t("shop.footer",
               buy=_label(input_state, Action.CONFIRM),
               leave=_label(input_state, Action.CANCEL))
    y = rect.bottom - SHOP_FOOTER
    surface.fill(palette.color("stone_dark"), (rect.x + 8, y, rect.width - 16, 1))
    spacing = 0 if text.text_width(footer) > rect.width - 12 else text.TRACKING
    text.draw(surface, footer, rect.centerx, y + 4, tracking=spacing,
              color=palette.role("ui_text_dim"), align="center")


def _label(input_state: InputManager | None, action: Action) -> str:
    if input_state is None:
        return "?"
    label = input_state.binding_label(action) or "?"
    # Uzun, yeniden atanmış tuş adları en dar aralıkta da panele sığmalı.
    return label if len(label) <= SHOP_KEY_COLUMNS else label[:SHOP_KEY_COLUMNS - 1] + "…"


def _row_state(offer: TradeOffer, save_data: SaveData | None) -> str | None:
    """Satir neden alinamaz - dil anahtari; alinabiliyorsa `None`."""
    if economy.already_bought(save_data, offer):
        return "chapter03.trade_owned"
    if offer.repeatable and offer.item and consumables.full(save_data, offer.item):
        return "shop.full"
    if offer.effect and _effect_done(offer, save_data):
        return "shop.echo_whole_short"
    return None


def _draw_row(surface: pygame.Surface, rect: pygame.Rect, y: int, offer: TradeOffer,
              selected: bool, save_data: SaveData | None, frame: int) -> None:
    """Bir teklif: ikon, ad, (canta/tilsim etiketi), fiyat ya da durum."""
    state = _row_state(offer, save_data)
    dim = state is not None
    if selected:
        surface.fill(palette.color("ink_soft"), (rect.x, y, rect.width - 4, SHOP_ROW - 1))
        surface.fill(palette.color("violet_bright"), (rect.x, y, 2, SHOP_ROW - 1))
    colour = (palette.role("ui_text_dim") if dim
              else palette.color("bone") if selected
              else palette.role("ui_text"))
    _blit_icon(surface, rect.x + 4, y + 1, _icon_for(offer), icons.SMALL, frame, dim)
    text.draw(surface, t(offer.label_key), rect.x + 24, y + 4, color=colour)

    if offer.charm:
        text.draw(surface, t("shop.charm"), rect.right - 58, y + 4, align="right",
                  color=palette.role("ui_text_dim") if dim else palette.color("violet_bright"))
    elif offer.repeatable and offer.item:
        have = consumables.count(save_data, offer.item)
        text.draw(surface, f"{have}/{consumables.max_carry(offer.item, save_data)}",
                  rect.right - 58, y + 4,
                  color=palette.role("ui_text_dim"), align="right")
    if state is not None:
        text.draw(surface, t(state), rect.right - 8, y + 4,
                  color=palette.role("ui_text_dim"), align="right")
        return
    affordable = economy.can_afford(save_data, offer.cost)
    price_colour = palette.color("gold") if affordable else palette.color("blood_bright")
    area = text.draw(surface, str(offer.cost), rect.right - 16, y + 4,
                     color=price_colour, align="right")
    _draw_coin(surface, rect.right - 11, y + 9)
    if not affordable:
        # Sekil kanali: yetmeyen fiyatin ustu cizili.
        surface.fill(price_colour, (area.x - 1, area.centery, area.width + 2, 1))


def _draw_detail(surface: pygame.Surface, rect: pygame.Rect, offer: TradeOffer,
                 save_data: SaveData | None) -> None:
    """Alt serit: secili teklifin 32 px ikonu, adi ve aciklamasi."""
    top = rect.bottom - SHOP_DETAIL
    surface.fill(palette.color("stone_dark"), (rect.x + 2, top, rect.width - 10, 1))
    dim = _row_state(offer, save_data) is not None
    _blit_icon(surface, rect.x + 4, top + 7, _icon_for(offer), icons.LARGE, 0, dim)
    name_colour = palette.color("violet_bright" if offer.charm else "gold")
    text.draw(surface, t(offer.label_key), rect.x + 42, top + 4,
              color=palette.role("ui_text_dim") if dim else name_colour)
    rows = _wrap(t(_desc_key(offer)), SHOP_DESC_COLUMNS)[:SHOP_DESC_LINES]
    for line, value in enumerate(rows, 1):
        text.draw(surface, value, rect.x + 42, top + 4 + line * LINE,
                  color=palette.role("ui_text"))


def _desc_key(offer: TradeOffer) -> str:
    if offer.charm:
        return charms.desc_key(offer.charm)
    return _DESC_KEYS[_icon_for(offer)]


def _blit_icon(surface: pygame.Surface, x: int, y: int, kind: str, size: int,
               frame: int, dim: bool) -> None:
    """AI ikonu; yoksa eski 9x9 cizim kutunun ortasinda."""
    image = icons.icon(_ICON_FILES.get(kind, kind), size, dim)
    if image is not None:
        surface.blit(image, (x, y))
        return
    _draw_icon(surface, x + size // 2, y + size // 2, kind, frame, dim)


def _effect_done(offer: TradeOffer, save_data: SaveData | None) -> bool:
    """Etki teklifi su an anlamsiz mi (Yanki zaten BERRAK)."""
    from src.systems.merchant import ECHO_REPAIR, echo_whole
    return offer.effect == ECHO_REPAIR and echo_whole(save_data)


def _icon_for(offer: TradeOffer) -> str:
    if offer.charm:
        return offer.charm
    if offer.effect:
        return "echo"
    if offer.item == consumables.ARROW:
        return "arrow"
    if offer.item == consumables.BOMB:
        return "bomb"
    if offer.item == consumables.SHIELD:
        return "shield"
    return "torch"


# Sikke - 7x7, yuvarlak kenar, sol-ust isik, ortada basilmis cukur.
# Eski 5x5 dolgu 2x olcekte duz bir kare gibi okunuyordu.
_COIN = ("..###..", ".#*++#.", "#*+++-#", "#++-+-#", "#+++--#", ".#---#.", "..###..")
_COIN_COLOURS = {"#": "ember_dark", "*": "bone", "+": "gold", "-": "ember"}


def _draw_coin(surface: pygame.Surface, cx: int, cy: int) -> None:
    colours = {mark: palette.color(name) for mark, name in _COIN_COLOURS.items()}
    for y, row in enumerate(_COIN, cy - 3):
        for x, mark in enumerate(row, cx - 3):
            if mark != ".":
                surface.set_at((x, y), colours[mark])


# Tılsım taşları. # kontur, * sol üst ışık, + ana renk, - gölge.
_STONES: dict[str, tuple[str, str, tuple[str, ...]]] = {
    charms.QUIVER: ("gold", "earth", (
        "...##.##.", "..#**#*+#", "..#++#+-#", ".#***++#.", ".#*++--#.",
        ".#*+--#..", "#*++--#..", ".#++-#...", "..###....")),
    charms.FIRST_SPARK: ("ember_light", "ember", (
        "...###...", "...#*#...", "..##*##..", "###*++###", "#**++++-#",
        "###++-###", "..##-##..", "...#-#...", "...###...")),
    charms.KESTREL: ("echo_bright", "echo_dark", (
        ".......##", "....###*#", "..##**++#", ".#**++-#.", ".#*++##..",
        "#*++--#..", "#++###...", "#--#.....", ".##......")),
    charms.IRON_KNOT: ("bone", "stone", (
        "..#####..", ".#***+-#.", "#*+###+-#", "#*#.+.#-#", "#+#+++#-#",
        "#+#.+.#-#", "#++###--#", ".#++---#.", "..#####..")),
    charms.FAINT_ECHO: ("violet_bright", "violet", (
        "...###...", "..#**+#..", ".#*+#+-#.", "#*+#.#--#", "#+#.#+#-#",
        "#-#.+.#-#", ".#.#-#.#.", "...#-#...", "....#....")),
    charms.LAST_EMBER: ("blood_bright", "blood_dark", (
        "....##...", "...#*#...", "..#*+###.", ".#*++#+-#", ".#*++++-#",
        "#*++*++-#", "#++**+--#", ".#++---#.", "..#####..")),
}


def _draw_stone(surface: pygame.Surface, cx: int, cy: int, kind: str, dim: bool) -> None:
    main, shade, rows = _STONES[kind]
    colors = {"#": palette.outline(), "*": palette.color("stone_light" if dim else "bone"),
              "+": palette.color("stone" if dim else main),
              "-": palette.color("stone_dark" if dim else shade)}
    for y, row in enumerate(rows, cy - 4):
        for x, mark in enumerate(row, cx - 4):
            if mark != ".":
                surface.set_at((x, y), colors[mark])


def _draw_icon(surface: pygame.Surface, cx: int, cy: int, kind: str,
               frame: int, dim: bool) -> None:
    """Satir ikonu - 9x9 kutuda, sol-ust isik kurali."""
    if kind in _STONES:
        _draw_stone(surface, cx, cy, kind, dim)
        return
    wood = palette.color("stone" if dim else "earth")
    metal = palette.color("stone_light" if dim else "bone")
    fire = palette.color("stone" if dim else "ember_light")
    flicker = (frame // 8) % 2
    if kind == "arrow":
        for dx in (-2, 0, 2):
            surface.fill(wood, (cx + dx, cy - 3, 1, 7))
            surface.fill(metal, (cx + dx, cy - 4, 1, 1))
        surface.fill(palette.color("stone_light"), (cx - 3, cy + 3, 7, 1))
    elif kind == "bomb":
        body = palette.color("stone_dark" if dim else "ink_soft")
        surface.fill(body, (cx - 3, cy - 1, 7, 5))
        surface.fill(body, (cx - 2, cy - 2, 5, 7))
        surface.fill(palette.color("stone"), (cx - 2, cy - 1, 1, 1))
        surface.fill(wood, (cx + 1, cy - 4, 1, 2))
        if not dim:
            surface.fill(fire, (cx + 2, cy - 5 + flicker, 1, 1))
    elif kind == "torch":
        surface.fill(wood, (cx, cy - 1, 2, 6))
        surface.fill(fire, (cx - 1, cy - 4, 3, 3))
        surface.fill(palette.color("gold" if not dim else "stone"),
                     (cx, cy - 4 + flicker, 1, 1))
    elif kind == "echo":
        # Yanki onarimi: kirik bir halka, ortasinda mor kivilcim - Yanki'nin
        # rengi (mor = "sana gosteren sey" kurali).
        ring = palette.color("stone" if dim else "violet")
        pygame.draw.circle(surface, ring, (cx, cy), 4, 1)
        surface.fill(palette.color("void"), (cx + 2, cy - 4, 2, 2))
        spark = palette.color("stone_light" if dim else "violet_bright")
        surface.fill(spark, (cx - 1, cy - 1, 2, 2))
        if not dim:
            surface.fill(palette.color("white_flash"),
                         (cx - 1 + flicker, cy - 2, 1, 1))
    else:  # shield - yuvarlak tahta kalkan, demir gobek, sol-ust isik
        rim = palette.color("stone_dark" if dim else "earth_dark")
        face = palette.color("stone" if dim else "earth")
        pygame.draw.circle(surface, rim, (cx, cy), 4)
        pygame.draw.circle(surface, face, (cx, cy), 3)
        surface.fill(palette.color("stone_dark" if dim else "earth_dark"),
                     (cx - 3, cy, 7, 1))                          # tahta derz
        surface.fill(metal, (cx - 1, cy - 1, 2, 2))               # gobek
        surface.fill(palette.color("stone_light" if dim else "flesh_light"),
                     (cx - 2, cy - 3, 2, 1))                      # isik
