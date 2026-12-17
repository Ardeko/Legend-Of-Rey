"""Ekipman ekraninin cizimi ve canli silah onizlemesi.

Durum (secim, sahiplik, kusanma, girdi) `equipment.py`'de; burasi
yalnizca goruntu - dukkan panelinin (`shop.py`) ayni ayrimi.

## Yerlesim (17.12.2026)

    baslik   EKIPMAN + kac silaha sahip olundugu
    sol      ikonlu liste; kusanili olan UC kanaldan: altin renk, onay
             isareti ve "kusanili" yazisi (`CLAUDE.md` 10)
    sag      sahne (karakterin o silahla zincirini savurdugu canli
             onizleme), 32 px ikon + ad + durum, aciklama, dort cubuk
    alt      sarf seridi - elde hic yoksa cizilmiyor (asamali aciga
             cikarma, `CLAUDE.md` 9)

## Sayilar uydurulmuyor

Cubuklarin hepsi `config.py`'nin zincir tablolarindan okunuyor ve tum
silahlarin en buyuguyle oranlaniyor; yanlarindaki sayi tablonun kendisi.
"Hiz" cubugu bitiricinin kare butcesinden: kisa butce = uzun cubuk, ama
yanindaki yazi yine kare sayisi - cubuk yon verir, sayi yalan soylemez.

## Onizleme buyutulmuyor

`weapon_choice.py` ile ayni gerekce: 2x olceklenmis sprite'in pikselleri
ekranin geri kalanindan buyuk olur ve iki cozunurluk yan yana gelir.
"""
from __future__ import annotations

from dataclasses import dataclass

import pygame

from src.art import icons, palette
from src.art.animation import CHARACTERS
from src.art.animator import Animator
from src.combat import weapons
from src.config import (
    EQUIP_AMMO, EQUIP_AMMO_SLOT, EQUIP_DESC_COLUMNS, EQUIP_DESC_LINES,
    EQUIP_FOOTER, EQUIP_GUTTER, EQUIP_HEADER, EQUIP_LIST_WIDTH, EQUIP_PAD,
    EQUIP_PREVIEW_REST, EQUIP_ROW, EQUIP_STAGE_FLOOR, EQUIP_STAGE_HEIGHT,
    EQUIP_STAGE_WIDTH, EQUIP_STAT_BAR_HEIGHT, EQUIP_STAT_GAP, EQUIP_STAT_ROW, EQUIP_WIDTH, INTERNAL_HEIGHT, INTERNAL_WIDTH,
)
from src.systems import consumables
from src.ui import text
from src.ui.dialogue import _wrap
from src.ui.font_data import GLYPH_HEIGHT, LINE_GAP
from src.ui.i18n import t
from src.ui.widgets import panel

LINE = GLYPH_HEIGHT + LINE_GAP
MARK = "✓"
ICON_GAP = 20                       # 16 px ikon + 4 bosluk
STAT_ROWS = 4
# Detay sutunu: sahne + aciklama + cubuklar. Liste bundan uzunsa govde uzar.
DETAIL_HEIGHT = (EQUIP_STAGE_HEIGHT + 4 + EQUIP_DESC_LINES * LINE + 4
                 + STAT_ROWS * EQUIP_STAT_ROW)

# Dil anahtarlari **duz dize** (`tests/test_lang.py` f-string'i goremiyor).
LABEL_KEYS: dict[str, str] = {
    weapons.FISTS: "weapon.fists",
    weapons.SWORD: "weapon.sword",
    weapons.DAGGER: "weapon.dagger",
    weapons.AXE: "weapon.axe",
    weapons.WHISPER: "weapon.whisper",
    weapons.SPEAR: "weapon.spear",
    weapons.SICKLE: "weapon.sickle",
}
DESC_KEYS: dict[str, str] = {
    weapons.FISTS: "equipment.desc_fists",
    weapons.SWORD: "equipment.desc_sword",
    weapons.DAGGER: "equipment.desc_dagger",
    weapons.AXE: "equipment.desc_axe",
    weapons.WHISPER: "equipment.desc_whisper",
    weapons.SPEAR: "equipment.desc_spear",
    weapons.SICKLE: "equipment.desc_sickle",
}
# Ikon dosyalari silah anahtariyla ayni ad; yumrugunki menu sayfasindan.
ICON_FILES: dict[str, str] = {weapons.FISTS: "fists"}


# --- Sayilar ----------------------------------------------------------------
@dataclass(frozen=True)
class Stat:
    label_key: str
    value: str
    ratio: float
    icon: str = ""


def budget(hit) -> int:
    """Bir vurusun toplam kare butcesi: hazirlik + aktif + toparlanma."""
    return hit.windup + hit.active + hit.recovery


def stats(key: str) -> tuple[Stat, ...]:
    """Dort cubuk - hepsi zincir tablolarindan, tum silahlara oranli."""
    chains = [w.chain for w in weapons.WEAPONS.values()]
    chain = weapons.get(key).chain
    last = chain[-1]
    most_hits = max(len(c) for c in chains)
    most_damage = max(c[-1].damage for c in chains)
    fastest = min(budget(c[-1]) for c in chains)
    most_push = max(c[-1].knockback for c in chains)
    return (
        Stat("weapon.stat_hits", str(len(chain)), len(chain) / most_hits, "stat_hits"),
        Stat("weapon.stat_finisher", str(last.damage), last.damage / most_damage,
             "stat_damage"),
        Stat("equipment.stat_speed", t("equipment.frames", frames=budget(last)),
             fastest / budget(last), "stat_speed"),
        Stat("weapon.stat_knockback", f"{last.knockback:.1f}",
             last.knockback / most_push, "stat_knockback"),
    )


# --- Onizleme ---------------------------------------------------------------
def sprite_name(character: str, key: str) -> str:
    """Karakterin o silahi tutan sprite'i; varyant yoksa silahsiz govde."""
    name = f"{character}{weapons.get(key).sprite_suffix}"
    return name if name in CHARACTERS else character


class WeaponPreview:
    """Karakter secili silahla zincirini savuruyor - dongu halinde.

    Saldirilar oyundaki gibi **ilerlemeyle** suruluyor (`CLAUDE.md` 6):
    her vurus kendi kare butcesi kadar suruyor, yani onizlemedeki tempo
    oyundakinin aynisi. Hancer hizli, balta agir gorunuyorsa sayilar oyle.
    """

    def __init__(self, character: str, key: str) -> None:
        self.animator = Animator(sprite_name(character, key))
        chain = weapons.get(key).chain
        self.steps: list[tuple[str, int]] = [("idle", EQUIP_PREVIEW_REST)]
        self.steps += [(f"attack{min(i + 1, 3)}", budget(hit))
                       for i, hit in enumerate(chain)]
        self.restart()

    def restart(self, step: int = 0) -> None:
        self.step = step % len(self.steps)
        self.tick = 0
        self.animator.play(self.steps[self.step][0], restart=True)

    def update(self) -> None:
        state, length = self.steps[self.step]
        self.tick += 1
        if self.tick >= length:
            self.restart(self.step + 1)
            state, length = self.steps[self.step]
        if state.startswith("attack"):
            self.animator.set_progress(self.tick / length)
        else:
            self.animator.update()

    def image(self) -> pygame.Surface | None:
        return self.animator.render(1)


# --- Yerlesim ---------------------------------------------------------------
def panel_rect(rows: int, has_ammo: bool, slide: int = 0) -> pygame.Rect:
    body = max(rows * EQUIP_ROW, DETAIL_HEIGHT) + 2 * EQUIP_PAD
    height = EQUIP_HEADER + body + (EQUIP_AMMO if has_ammo else 0) + EQUIP_FOOTER
    return pygame.Rect((INTERNAL_WIDTH - EQUIP_WIDTH) // 2,
                       (INTERNAL_HEIGHT - height) // 2 + slide,
                       EQUIP_WIDTH, height)


def row_rect(rect: pygame.Rect, index: int) -> pygame.Rect:
    return pygame.Rect(rect.x + EQUIP_PAD,
                       rect.y + EQUIP_HEADER + EQUIP_PAD + index * EQUIP_ROW,
                       EQUIP_LIST_WIDTH, EQUIP_ROW - 1)


def detail_rect(rect: pygame.Rect) -> pygame.Rect:
    x = rect.x + EQUIP_PAD + EQUIP_LIST_WIDTH + EQUIP_GUTTER
    return pygame.Rect(x, rect.y + EQUIP_HEADER + EQUIP_PAD,
                       rect.right - EQUIP_PAD - x, DETAIL_HEIGHT)


def ammo_rect(rect: pygame.Rect) -> pygame.Rect:
    return pygame.Rect(rect.x + EQUIP_PAD, rect.bottom - EQUIP_FOOTER - EQUIP_AMMO,
                       rect.width - 2 * EQUIP_PAD, EQUIP_AMMO)


def ammo_slot(rect: pygame.Rect, index: int) -> pygame.Rect:
    strip = ammo_rect(rect)
    label = ICON_GAP + text.text_width(t("equipment.ammo_heading")) + 10
    return pygame.Rect(strip.x + label + index * (EQUIP_AMMO_SLOT + 4),
                       strip.y + 4, EQUIP_AMMO_SLOT, EQUIP_AMMO - 8)


# --- Cizim ------------------------------------------------------------------
@dataclass
class View:
    """Bir karelik cizim girdisi - sahne her karede doldurur."""
    rect: pygame.Rect
    items: list[str]
    index: int
    equipped: str
    total: int
    preview: WeaponPreview | None
    save_data: object
    equip_label: str
    close_label: str
    flash: int = 0


def draw(surface: pygame.Surface, view: View) -> None:
    panel(surface, view.rect)
    _draw_header(surface, view)
    for row, key in enumerate(view.items):
        _draw_row(surface, row_rect(view.rect, row), key,
                  row == view.index, key == view.equipped)
    line_x = view.rect.x + EQUIP_PAD + EQUIP_LIST_WIDTH + EQUIP_GUTTER // 2
    top = view.rect.y + EQUIP_HEADER + EQUIP_PAD
    surface.fill(palette.color("stone_dark"), (line_x, top, 1, DETAIL_HEIGHT))
    if view.items:
        _draw_detail(surface, view)
    if consumables.carried(view.save_data):
        _draw_ammo(surface, view)
    _draw_footer(surface, view)


def _draw_header(surface: pygame.Surface, view: View) -> None:
    rect = view.rect
    surface.fill(palette.color("ink_soft"), (rect.x + 1, rect.y + 1,
                                             rect.width - 2, EQUIP_HEADER - 4))
    surface.fill(palette.color("ember_dark"), (rect.x + 1, rect.y + EQUIP_HEADER - 3,
                                               rect.width - 2, 1))
    x = rect.x + 8
    emblem = icons.icon("armory")
    if emblem is not None:
        surface.blit(emblem, (x, rect.y + 1))
        x += icons.SMALL + 4
    text.draw(surface, t("equipment.heading"), x, rect.y + 4,
              palette.color("gold"), tracking=2)
    text.draw(surface, t("equipment.count", owned=len(view.items), total=view.total),
              rect.right - 8, rect.y + 4, palette.role("ui_text_dim"), align="right")


def _draw_row(surface: pygame.Surface, rect: pygame.Rect, key: str,
              selected: bool, is_on: bool) -> None:
    if selected:
        surface.fill(palette.color("ink_soft"), rect)
        surface.fill(palette.color("gold"), (rect.x, rect.y, 2, rect.height))
    image = icons.icon(ICON_FILES.get(key, key))
    if image is not None:
        surface.blit(image, (rect.x + 4, rect.y + (rect.height - icons.SMALL) // 2))
    colour = palette.color("gold" if is_on else ("bone" if selected else "stone_light"))
    name = t(LABEL_KEYS.get(key, "weapon.fists"))
    area = text.draw(surface, name, rect.x + 24, rect.y + 4, colour)
    if not is_on:
        return
    # Kusanili: isaret her zaman, yazi sigdiysa (dar dilde ad uzayabilir).
    tag = f"{MARK} {t('equipment.equipped')}"
    if area.right + 8 + text.text_width(tag) > rect.right - 4:
        tag = MARK
    text.draw(surface, tag, rect.right - 4, rect.y + 4, palette.color("gold"),
              align="right")


def _draw_detail(surface: pygame.Surface, view: View) -> None:
    rect = detail_rect(view.rect)
    key = view.items[view.index]
    stage = pygame.Rect(rect.x, rect.y, EQUIP_STAGE_WIDTH, EQUIP_STAGE_HEIGHT)
    _draw_stage(surface, stage, view.preview, view.flash)

    x = stage.right + 8
    image = icons.icon(ICON_FILES.get(key, key), icons.LARGE)
    if image is not None:
        surface.blit(image, (x, rect.y))
    name_x = x + (icons.LARGE + 6 if image is not None else 0)
    text.draw(surface, t(LABEL_KEYS.get(key, "weapon.fists")), name_x, rect.y + 2,
              palette.color("gold"))
    if key == view.equipped:
        status = f"{MARK} {t('equipment.equipped')}"
        text.draw(surface, status, name_x, rect.y + 2 + LINE, palette.color("gold"))
    else:
        text.draw(surface, t("equipment.equip_prompt", key=view.equip_label),
                  name_x, rect.y + 2 + LINE, palette.role("ui_text_dim"))
    reach = weapons.get(key).reach_bonus
    if reach:
        tag_y = rect.y + icons.LARGE + 4
        image = icons.icon("stat_reach")
        if image is not None:
            surface.blit(image, (x, tag_y))
        text.draw(surface, t("equipment.reach", px=reach), x + ICON_GAP,
                  tag_y + (icons.SMALL - GLYPH_HEIGHT) // 2, palette.color("echo_bright"))

    y = stage.bottom + 4
    for line in _wrap(t(DESC_KEYS.get(key, "equipment.desc_fists")),
                      EQUIP_DESC_COLUMNS)[:EQUIP_DESC_LINES]:
        text.draw(surface, line, rect.x, y, palette.role("ui_text"))
        y += LINE
    y = stage.bottom + 4 + EQUIP_DESC_LINES * LINE + 4
    rows = stats(key)
    # Sutunlar yazidan olculuyor: Ingilizce etiketler Turkceden uzun
    # ("Finisher damage") ve sabit bir genislik ilk surumde cubuga binmisti.
    label_w = ICON_GAP + max(text.text_width(t(stat.label_key)) for stat in rows)
    value_w = max(text.text_width(stat.value) for stat in rows)
    bar = pygame.Rect(rect.x + label_w + EQUIP_STAT_GAP, 0,
                      rect.width - label_w - value_w - 2 * EQUIP_STAT_GAP,
                      EQUIP_STAT_BAR_HEIGHT)
    for stat in rows:
        _draw_stat(surface, rect, y, bar, stat)
        y += EQUIP_STAT_ROW


def _draw_stage(surface: pygame.Surface, stage: pygame.Rect,
                preview: WeaponPreview | None, flash: int) -> None:
    """Karanlik bir zemin, bir zemin cizgisi ve karakter - buyutmeden."""
    surface.fill(palette.color("void"), stage)
    floor = stage.bottom - EQUIP_STAGE_FLOOR
    # Arkada tek bir isik lekesi (palet ici iki ton) - koyu zirhli govde
    # duz siyah zeminde kayboluyordu.
    glow = pygame.Rect(0, 0, stage.width - 16, stage.height - 4)
    glow.midbottom = (stage.centerx, floor + 2)
    pygame.draw.ellipse(surface, palette.color("ink"), glow)
    pygame.draw.ellipse(surface, palette.color("ink_soft"), glow.inflate(-28, -14))
    surface.fill(palette.color("stone_darkest"), (stage.x + 1, floor, stage.width - 2,
                                                  EQUIP_STAGE_FLOOR - 1))
    surface.fill(palette.color("stone_dark"), (stage.x + 1, floor, stage.width - 2, 1))
    image = preview.image() if preview is not None else None
    if image is not None:
        w, h = image.get_size()
        # Hucrenin tabani zemin cizgisinin hemen altinda: ayak satiri
        # hucrenin alt bosluguna gore zeminde duruyor.
        surface.blit(image, (stage.centerx - w // 2, floor + EQUIP_STAGE_FLOOR // 2 - h))
    border = "gold" if flash > 0 else "stone_dark"
    pygame.draw.rect(surface, palette.color(border), stage, 1)


def _draw_stat(surface: pygame.Surface, column: pygame.Rect, y: int,
               bar: pygame.Rect, stat: Stat) -> None:
    image = icons.icon(stat.icon) if stat.icon else None
    if image is not None:
        surface.blit(image, (column.x, y))
    text_y = y + (EQUIP_STAT_ROW - GLYPH_HEIGHT) // 2
    text.draw(surface, t(stat.label_key), column.x + ICON_GAP, text_y,
              palette.role("ui_text_dim"))
    bar = bar.move(0, y + (EQUIP_STAT_ROW - EQUIP_STAT_BAR_HEIGHT) // 2)
    surface.fill(palette.color("ink"), bar)
    filled = max(1, round(bar.width * min(1.0, stat.ratio)))
    surface.fill(palette.color("ember"), (bar.x, bar.y, filled, bar.height))
    surface.fill(palette.color("gold"), (bar.x, bar.y, filled, 1))
    pygame.draw.rect(surface, palette.color("stone_dark"), bar.inflate(2, 2), 1)
    text.draw(surface, stat.value, column.right, text_y, palette.color("bone"), align="right")


def _draw_ammo(surface: pygame.Surface, view: View) -> None:
    """Sarf seridi: ikon + adet; secili olan cerceveli ve altin (iki kanal)."""
    strip = ammo_rect(view.rect)
    surface.fill(palette.color("stone_dark"), (strip.x, strip.y, strip.width, 1))
    image = icons.icon("pouch")
    if image is not None:
        surface.blit(image, (strip.x, strip.y + (EQUIP_AMMO - icons.SMALL) // 2 + 1))
    text.draw(surface, t("equipment.ammo_heading"), strip.x + ICON_GAP, strip.y + 8,
              palette.role("ui_text_dim"))
    have = consumables.carried(view.save_data)
    chosen = consumables.selected(view.save_data)
    for index, key in enumerate(have):
        slot = ammo_slot(view.rect, index)
        on = key == chosen
        if on:
            surface.fill(palette.color("ink_soft"), slot)
            pygame.draw.rect(surface, palette.color("gold"), slot, 1)
        image = icons.icon(key)
        if image is not None:
            surface.blit(image, (slot.x + 3, slot.y + (slot.height - icons.SMALL) // 2))
        amount = consumables.count(view.save_data, key)
        text.draw(surface, f"x{amount}", slot.x + 22, slot.y + 4,
                  palette.color("gold" if on else "stone_light"))
    if len(have) > 1:
        text.draw(surface, t("equipment.ammo_cycle"), strip.right, strip.y + 8,
                  palette.role("ui_text_dim"), align="right")


def _draw_footer(surface: pygame.Surface, view: View) -> None:
    rect = view.rect
    y = rect.bottom - EQUIP_FOOTER
    surface.fill(palette.color("stone_dark"), (rect.x + 8, y, rect.width - 16, 1))
    footer = t("equipment.footer", equip=view.equip_label, close=view.close_label)
    text.draw(surface, footer, rect.centerx, y + 3, palette.role("ui_text_dim"),
              align="center")
