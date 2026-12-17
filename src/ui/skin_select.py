"""Gorunus secimi - "Nasil gorunmek istersin?"

Arda, 17.12.2026: *"oyun basinda rey ve ardo sectikten sonra nasil gorunmek
istersin kismi yapip skin sectirmek isterdim."* Karakter seciminden SONRA,
prologdan ONCE. Gorunusler `src/art/skins.py`'de; secim ayara yaziliyor
(`skin_rey` / `skin_ardo`) ve Ayarlar > Karakter sekmesinde ayni satir duruyor.

Gorsel dil karakter seciminin aynisi (docs/menu-ui.md 4): secili kart
**buyuk, aydinlik, canli** - kilicla bosta durur, kosar, uc vurusluk
zincirini savurur; digerleri kucuk, karanlik, durgun. Oyuncu karakteri
oyunda gorecegi hareketlerle seciyor, tek bir pozla degil.

Onizleme etkin gorunusu DEGISTIRMIYOR: uc Ardo yan yana oynuyor ve her
biri kendi seritlerini `sprite_override.skin_strips` ile okuyor. Ayar
yalnizca onayda yaziliyor; geri donen oyuncunun ayari oldugu gibi kaliyor.
"""
from __future__ import annotations

import pygame

from src.art import palette, skins, sprite_override
from src.art.animation import CHARACTERS as SPRITES, build_sprite_set
from src.art.animator import hold_for
from src.art.forge import tint
from src.config import (
    INTERNAL_HEIGHT, INTERNAL_WIDTH, SKIN_CARD_GAP, SKIN_CARD_HEIGHT,
    SKIN_CARD_MARGIN, SKIN_CARD_MAX_WIDTH, SKIN_CARD_TOP, SKIN_FEET_INSET,
    SKIN_HEADING_Y, SKIN_IDLE_LOOPS, SKIN_LABEL_GAP, SKIN_LATER_Y,
    SKIN_NAME_Y, SKIN_NOTE_Y, SKIN_OTHER_SCALE, SKIN_RUN_LOOPS,
    SKIN_SELECTED_SCALE,
)
from src.core.input import Action
from src.core.scene import Scene
from src.ui import text
from src.ui.font_data import GLYPH_HEIGHT, LINE_GAP
from src.ui.i18n import t
from src.ui.widgets import panel

# Vitrin: (durum, dongu). Kilicli varyant - karakter en cok onunla gorunuyor.
SHOWCASE: tuple[tuple[str, int], ...] = (
    ("idle", SKIN_IDLE_LOOPS), ("run", SKIN_RUN_LOOPS),
    ("attack1", 1), ("attack2", 1), ("attack3", 1),
)
DIM_ALPHA = 200          # secili olmayan kart: karsilastirilabilsin diye karakter seciminden acik
DIM_TINT = 0.3           # secili olmayan: kisik ama renkleri okunur
PANEL_ALPHA = 140
CLIP_INSET = 2           # sprite kartin cercevesine binmesin
NOTE_LINES = 2
LINE = GLYPH_HEIGHT + LINE_GAP


def preview_sprite(character: str) -> str:
    """Onizlemede kilicli varyant; yoksa karakterin kendisi."""
    armed = f"{character}_armed"
    return armed if armed in SPRITES else character


class SkinPreview:
    """Bir gorunusun canli vitrini - etkin gorunuse dokunmadan."""

    def __init__(self, sprite_name: str, skin: skins.Skin) -> None:
        spec = SPRITES[sprite_name]
        cell = (spec.cell_width, spec.cell_height)
        strips = sprite_override.skin_strips(sprite_name, skin.key, cell)
        # Gorunus tam set (test: `test_skins.test_complete`): seridi olan
        # gorunus prosedurele hic dusmuyor; prosedurel gorunusun seridi yok.
        self.frames = strips or build_sprite_set(spec, shadow=False)
        self.foot_y = spec.foot_y
        self.step = 0
        self.loop = 0
        self.index = 0
        self.hold = 0.0

    @property
    def state(self) -> str:
        return SHOWCASE[self.step][0]

    def rewind(self) -> None:
        self.step = self.loop = self.index = 0
        self.hold = 0.0

    def update(self) -> None:
        sequence = self.frames.get(self.state) or self.frames["idle"]
        self.hold += 1
        if self.hold < hold_for(self.state, len(sequence)):
            return
        self.hold = 0.0
        self.index += 1
        if self.index < len(sequence):
            return
        self.index = 0
        self.loop += 1
        if self.loop >= SHOWCASE[self.step][1]:
            self.loop = 0
            self.step = (self.step + 1) % len(SHOWCASE)

    def image(self, still: bool) -> pygame.Surface:
        if still:
            return self.frames["idle"][0]
        sequence = self.frames.get(self.state) or self.frames["idle"]
        return sequence[min(self.index, len(sequence) - 1)]


class SkinSelectScene(Scene):
    def on_enter(self, character: str = "rey", **kwargs: object) -> None:
        self.character = character
        self.options = skins.options(character)
        current = self.game.settings.get(skins.SETTING_KEYS[character], skins.DEFAULT)
        self.index = next((i for i, s in enumerate(self.options) if s.key == current), 0)
        sprite = preview_sprite(character)
        self.previews = [SkinPreview(sprite, skin) for skin in self.options]

    # --- Girdi --------------------------------------------------------------
    def handle_event(self, event: pygame.event.Event) -> None:
        if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
            self._click()

    def _click(self) -> None:
        mx, my = pygame.mouse.get_pos()
        view = self.game.viewport
        if not view.collidepoint(mx, my) or self.game.scale <= 0:
            return
        point = ((mx - view.x) / self.game.scale, (my - view.y) / self.game.scale)
        for index, rect in enumerate(self.card_rects()):
            if rect.collidepoint(point):
                if index == self.index:
                    self._confirm()
                else:
                    self._select(index)
                return

    def _select(self, index: int) -> None:
        index = max(0, min(len(self.options) - 1, index))
        if index == self.index:
            return
        self.index = index
        self.previews[index].rewind()
        self.game.play_sound("ui_tick")

    def update(self) -> None:
        inp = self.game.input
        if inp.pressed(Action.LEFT):
            self._select(self.index - 1)
        elif inp.pressed(Action.RIGHT):
            self._select(self.index + 1)
        if inp.pressed(Action.CONFIRM):
            self._confirm()
        elif inp.pressed(Action.CANCEL):
            self.game.play_sound("ui_back")
            self.scenes.pop()
        # Yalnizca secili kart canli - digerleri durgun.
        self.previews[self.index].update()

    def _confirm(self) -> None:
        skin = self.options[self.index]
        self.game.play_sound("ui_confirm")
        self.game.settings.set(skins.SETTING_KEYS[self.character], skin.key)
        from src.ui.character_select import start_new_game
        start_new_game(self.scenes, self.character)

    # --- Yerlesim -----------------------------------------------------------
    def card_rects(self) -> list[pygame.Rect]:
        count = max(1, len(self.options))
        room = INTERNAL_WIDTH - 2 * SKIN_CARD_MARGIN - (count - 1) * SKIN_CARD_GAP
        width = min(SKIN_CARD_MAX_WIDTH, room // count)
        total = count * width + (count - 1) * SKIN_CARD_GAP
        left = (INTERNAL_WIDTH - total) // 2
        return [pygame.Rect(left + i * (width + SKIN_CARD_GAP), SKIN_CARD_TOP,
                            width, SKIN_CARD_HEIGHT) for i in range(count)]

    # --- Cizim --------------------------------------------------------------
    def draw(self, surface: pygame.Surface) -> None:
        surface.fill(palette.color("abyss_dark"))
        text.draw(surface, t("skin.heading"), INTERNAL_WIDTH // 2, SKIN_HEADING_Y,
                  color=palette.role("ui_text"), align="center", tracking=2)
        text.draw(surface, text.tr_upper(self.character), INTERNAL_WIDTH // 2, SKIN_NAME_Y,
                  color=palette.role("ui_text_dim"), align="center", tracking=2)
        for index, rect in enumerate(self.card_rects()):
            self._draw_card(surface, index, rect)
        skin = self.options[self.index]
        for row, line in enumerate(text.wrap(t(skin.note_key),
                                             INTERNAL_WIDTH - 2 * SKIN_CARD_MARGIN)[:NOTE_LINES]):
            text.draw(surface, line, INTERNAL_WIDTH // 2, SKIN_NOTE_Y + row * LINE,
                      color=palette.color("stone_light"), align="center")
        text.draw(surface, t("skin.later"), INTERNAL_WIDTH // 2, SKIN_LATER_Y,
                  color=palette.role("ui_text_dim"), align="center")
        text.draw(surface, t("character.controls"), INTERNAL_WIDTH // 2,
                  INTERNAL_HEIGHT - 13, color=palette.role("ui_text_dim"), align="center")

    def _draw_card(self, surface: pygame.Surface, index: int, rect: pygame.Rect) -> None:
        selected = index == self.index
        panel(surface, rect, alpha=PANEL_ALPHA if selected else PANEL_ALPHA // 2,
              border=selected)
        preview = self.previews[index]
        image = preview.image(still=not selected)
        scale = SKIN_SELECTED_SCALE if selected else SKIN_OTHER_SCALE
        if not selected:
            image = tint(image, palette.color("stone_darkest"), DIM_TINT)
        big = pygame.transform.scale(
            image, (image.get_width() * scale, image.get_height() * scale))
        if not selected:
            big.set_alpha(DIM_ALPHA)
        feet = rect.bottom - SKIN_FEET_INSET
        position = (rect.centerx - big.get_width() // 2, feet - preview.foot_y * scale)
        clip = surface.get_clip()
        surface.set_clip(rect.inflate(-CLIP_INSET, -CLIP_INSET))
        surface.blit(big, position)
        surface.set_clip(clip)

        label = t(self.options[index].label_key)
        colour = (palette.role("ui_text_bright") if selected
                  else palette.color("stone_dark"))
        text.draw(surface, label, rect.centerx, rect.bottom + SKIN_LABEL_GAP,
                  color=colour, align="center", outline=selected)

    def debug_lines(self) -> list[str]:
        return [f"görünüş: {self.character} {self.options[self.index].key}"]
