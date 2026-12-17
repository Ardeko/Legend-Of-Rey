"""Duraklatma menüsünden açılan, yalnızca başlamış görevleri gösteren günlük."""
from __future__ import annotations

import pygame

from src.art import icons, palette
from src.config import (
    INTERNAL_HEIGHT, INTERNAL_WIDTH,
    QUEST_JOURNAL_BAR_HEIGHT as BAR_HEIGHT,
    QUEST_JOURNAL_BLUR as BLUR,
    QUEST_JOURNAL_DIM as DIM,
    QUEST_JOURNAL_GAP as GAP,
    QUEST_JOURNAL_GUTTER as GUTTER,
    QUEST_JOURNAL_LIST_WIDTH as LIST_WIDTH,
    QUEST_JOURNAL_MARGIN as MARGIN,
    QUEST_JOURNAL_PADDING as PAD,
    QUEST_JOURNAL_ROW_HEIGHT as ROW_HEIGHT,
    QUEST_JOURNAL_TOP as TOP,
    QUEST_JOURNAL_TRACKING as TRACKING,
    QUEST_JOURNAL_VEIL as VEIL,
)
from src.core.input import Action
from src.core.scene import Scene
from src.systems import quests
from src.systems.save import SaveData
from src.ui import text, widgets
from src.ui.font_data import GLYPH_HEIGHT, LINE_GAP
from src.ui.i18n import t


# Gorev -> ikon (`assets/icons`, 16 px; satirda ve detay basliginda). Ikon yoksa
# metin eski yerinde kalir - bir dosyanin eksikligi gunlugu bozmamali.
QUEST_ICONS: dict[str, str] = {
    "cemo_marks": "rusted_key",
    "spent_candles": "candle",
    "half_map": "map",
    "guard_vaults": "key",
    "roadside_fires": "torch",
}
ICON_GAP = 6


def _quest_icon(entry: quests.JournalEntry, size: int, dim: bool) -> pygame.Surface | None:
    name = QUEST_ICONS.get(entry.quest.key)
    return icons.icon(name, size, dim) if name else None


class QuestJournalScene(Scene):
    """Alttaki oyun durur. Günlük açıkken ilerleme değişmez."""

    blocks_update = True
    blocks_draw = False

    def on_enter(self, save_data: SaveData | None = None, **kwargs: object) -> None:
        self.entries = quests.journal(save_data)
        self.index = 0
        self._blurred: pygame.Surface | None = None
        left = MARGIN + LIST_WIDTH + GUTTER
        self.detail = pygame.Rect(left, TOP, INTERNAL_WIDTH - left - MARGIN,
                                  INTERNAL_HEIGHT - 2 * TOP)
        self.back = pygame.Rect(0, self.detail.bottom, LIST_WIDTH, TOP)
        self.back.centerx = INTERNAL_WIDTH // 2

    @staticmethod
    def row_rect(index: int) -> pygame.Rect:
        return pygame.Rect(MARGIN, TOP + index * (ROW_HEIGHT + GAP),
                           LIST_WIDTH, ROW_HEIGHT)

    def _select(self, index: int) -> None:
        if self.index != index:
            self.index = index
            self.game.play_sound("ui_tick")

    def _close(self) -> None:
        self.game.play_sound("ui_back")
        self.scenes.pop()

    def handle_event(self, event: pygame.event.Event) -> None:
        click = event.type == pygame.MOUSEBUTTONDOWN and event.button == 1
        if not click and event.type != pygame.MOUSEMOTION:
            return
        pos = self.game.virtual_mouse_pos()
        if pos is None:
            return
        if click and self.back.collidepoint(pos):
            self._close()
            return
        for index in range(len(self.entries)):
            if self.row_rect(index).collidepoint(pos):
                self._select(index)
                return

    def update(self) -> None:
        # Menu.update gibi eylemleri oku, kolun yön tuşları da aynı yolu izler.
        inp = self.game.input
        if inp.pressed(Action.CANCEL) or inp.pressed(Action.PAUSE):
            self._close()
        elif self.entries:
            if inp.pressed(Action.UP):
                self._select((self.index - 1) % len(self.entries))
            elif inp.pressed(Action.DOWN):
                self._select((self.index + 1) % len(self.entries))

    def draw(self, surface: pygame.Surface) -> None:
        if self._blurred is None:
            self._blurred = pygame.transform.box_blur(surface, BLUR).convert()
            veil = pygame.Surface(surface.get_size()).convert()
            veil.fill(palette.color("void"))
            veil.set_alpha(VEIL)
            self._blurred.blit(veil, (0, 0))
        surface.blit(self._blurred, (0, 0))
        text.draw(surface, t("journal.title"), INTERNAL_WIDTH // 2,
                  (TOP - GLYPH_HEIGHT) // 2, palette.role("ui_text"),
                  align="center", outline=True, tracking=TRACKING)
        if self.entries:
            for index, entry in enumerate(self.entries):
                self._draw_row(surface, index, entry)
            self._draw_detail(surface, self.entries[self.index])
        else:
            message = t("journal.empty")
            rect = pygame.Rect(0, 0, text.text_width(message) + 4 * PAD, ROW_HEIGHT)
            rect.center = surface.get_rect().center
            widgets.panel(surface, rect)
            text.draw(surface, message, rect.centerx, rect.centery - GLYPH_HEIGHT // 2,
                      palette.role("ui_text_dim"), align="center")
        pos = self.game.virtual_mouse_pos() if self.game.input.last_device == "mouse" else None
        hover = pos is not None and self.back.collidepoint(pos)
        key = self.game.input.binding_label(Action.CANCEL)
        text.draw(surface, f"[{key}] {t('journal.back')}", self.back.centerx,
                  self.back.centery - GLYPH_HEIGHT // 2,
                  palette.role("ui_text_bright" if hover else "ui_text_dim"),
                  align="center")

    def _draw_row(self, surface: pygame.Surface, index: int,
                  entry: quests.JournalEntry) -> None:
        rect = self.row_rect(index)
        selected = index == self.index
        if selected:
            widgets.panel(surface, rect)
            pygame.draw.rect(surface, palette.role("ui_text_bright"), rect, 1)
        else:
            widgets.panel(surface, rect, alpha=DIM)
        x = rect.left + PAD
        y = rect.centery - GLYPH_HEIGHT - LINE_GAP
        colour = palette.role("ui_text" if selected else "ui_text_dim")
        # Soluk kopya burada yanlis anlam tasirdi: secili olmayan gorev "alinamaz" degil.
        image = _quest_icon(entry, icons.SMALL, dim=False)
        if image is not None:
            surface.blit(image, (rect.left + PAD // 2,
                                 rect.centery - image.get_height() // 2))
            x = rect.left + PAD // 2 + image.get_width() + ICON_GAP
        text.draw(surface, t(entry.quest.title_key), x, y, colour)
        if entry.complete:
            text.draw(surface, "✓", rect.right - PAD, y,
                      palette.role("ui_text_bright"), align="right")
        count = len(entry.done)
        progress = t("journal.progress", done=entry.done_count, total=count)
        label = text.draw(surface, progress, x, rect.centery + LINE_GAP, colour)
        # Her parça bir adıma karşılık gelir. Atlanan adımın yeri korunur.
        start = label.right + PAD
        span = rect.right - PAD - start + GAP
        for step, done in enumerate(entry.done):
            left = start + step * span // count
            right = start + (step + 1) * span // count - GAP
            tone = palette.role("ui_text_bright" if done else "ui_border")
            surface.fill(tone, (left, label.centery - BAR_HEIGHT // 2,
                                right - left, BAR_HEIGHT))

    def _draw_detail(self, surface: pygame.Surface, entry: quests.JournalEntry) -> None:
        widgets.panel(surface, self.detail)
        area = self.detail.inflate(-2 * PAD, -2 * PAD)
        # Ikon yalniz baslik satirinda: aciklama tam genislikte kalsin, yoksa
        # alti adimli gorevlerde adimlar "Tamamlandi" yazisina iniyordu.
        left = area.x
        image = _quest_icon(entry, icons.SMALL, dim=False)
        if image is not None:
            surface.blit(image, (area.x, area.y + (GLYPH_HEIGHT - image.get_height()) // 2))
            left = area.x + image.get_width() + ICON_GAP
        title = text.draw(surface, t(entry.quest.title_key), left, area.y,
                          palette.role("ui_text_bright"))
        desc = text.wrap(t(entry.quest.desc_key), area.width)
        body = text.draw(surface, "\n".join(desc), area.x, title.bottom + LINE_GAP + GAP,
                         palette.role("ui_text"))
        line = body.bottom + GUTTER
        pygame.draw.line(surface, palette.role("ui_border"),
                         (area.x, line), (area.right - 1, line))
        y = line + GUTTER
        for step, done in zip(entry.quest.steps, entry.done):
            if done:
                text.draw(surface, "✓", area.x, y, palette.role("ui_text_bright"))
                lines = text.wrap(t(step.label_key), area.width - PAD)
                row = text.draw(surface, "\n".join(lines), area.x + PAD, y)
            else:
                dim = palette.role("ui_text_dim")
                row = text.draw(surface, t("journal.unknown_step"), area.x + PAD, y, dim)
                text.draw(surface, t("journal.chapter", chapter=step.chapter),
                          area.right, y, dim, align="right")
            y = row.bottom + LINE_GAP + GAP
        if entry.complete:
            reward = t("journal.reward", reward=t(entry.quest.reward_key))
            lines = "\n".join(text.wrap(reward, area.width))
            y = area.bottom - text.measure(lines)[1]
            text.draw(surface, t("journal.complete"), area.x, y - GLYPH_HEIGHT - GAP,
                      palette.role("ui_text_bright"))
            text.draw(surface, lines, area.x, y, palette.role("ui_text"))
