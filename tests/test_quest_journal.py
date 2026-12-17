"""Görev günlüğünün gerçek sahne yığını, girdiler ve iki dil ile denetimi."""
from __future__ import annotations

import os
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

os.environ["LORE_SAVE_DIR"] = tempfile.mkdtemp(prefix="lore_quest_journal_")
os.environ["SDL_VIDEODRIVER"] = "dummy"
os.environ["SDL_AUDIODRIVER"] = "dummy"
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import pygame

from src.config import MENU_TRANSITION_MAX_FRAMES
from src.core.game import Game
from src.core.input import Action
from src.systems import quests
from src.systems.save import SaveData
from src.ui import i18n, text, widgets
from src.ui.i18n import t
from src.ui.pause import PauseScene
from src.ui.quest_journal import QuestJournalScene


class QuestJournalTests(unittest.TestCase):
    game: Game

    @classmethod
    def setUpClass(cls) -> None:
        cls.game = Game()
        cls.addClassCleanup(cls.game.shutdown)

    def setUp(self) -> None:
        i18n.set_language("tr")
        self.game.input.last_device = "keyboard"
        self.game.input.clear()
        self.data = SaveData()

    def open_journal(self) -> QuestJournalScene:
        self.game.scenes.set_root(QuestJournalScene, transition=False, save_data=self.data)
        self.game.scenes.update()
        scene = self.game.scenes.current
        assert isinstance(scene, QuestJournalScene)
        return scene

    def send(self, event: pygame.event.Event) -> None:
        self.game.input.begin_frame()
        self.game.input.handle_event(event)
        self.game.scenes.handle_event(event)
        self.game.input.end_frame()
        self.game.scenes.update()

    def rendered(self, scene: QuestJournalScene) -> list[tuple[str, pygame.Rect]]:
        """Gerçek çizimden dönen kutuları ölç. Kırpılmış metin de yakalanır."""
        drawn: list[tuple[str, pygame.Rect]] = []
        draw = text.draw

        def record(surface: pygame.Surface, value: str, *args: object,
                   **kwargs: object) -> pygame.Rect:
            rect = draw(surface, value, *args, **kwargs)
            drawn.append((value, rect))
            return rect

        with patch.object(text, "draw", record):
            scene.draw(self.game.canvas)
        return drawn

    def test_empty(self) -> None:
        scene = self.open_journal()
        self.send(pygame.event.Event(pygame.KEYDOWN, key=pygame.K_DOWN))
        self.assertEqual(scene.entries, [])
        lines = dict(self.rendered(scene))
        self.assertIn(t("journal.empty"), lines)
        self.assertIn(t("journal.title"), lines)
        self.assertNotIn(t("journal.unknown_step"), lines)

    def test_quest_translations(self) -> None:
        # Kaynak dile geri dönüş eksik bir çeviriyi gizlemesin.
        keys = {key for quest in quests.QUESTS
                for key in (quest.title_key, quest.desc_key, quest.reward_key)}
        keys.update(step.label_key for quest in quests.QUESTS for step in quest.steps)
        for lang in ("tr", "en"):
            table = i18n.table(lang)
            self.assertSetEqual(keys, {k for k in table if k.startswith("quest.")}, lang)

    def test_started_and_partial(self) -> None:
        quest = quests.HALF_MAP
        self.data.flags["ch04_half_map"] = True
        scene = self.open_journal()
        self.assertEqual([e.quest for e in scene.entries], [quest])
        lines = [s for s, _ in self.rendered(scene)]
        self.assertIn(t("journal.progress", done=0, total=len(quest.steps)), lines)
        self.assertEqual(lines.count(t("journal.unknown_step")), len(quest.steps))
        step = quest.steps[1]
        quests.mark(self.data, quest.key, step.key)
        lines = [s for s, _ in self.rendered(self.open_journal())]
        self.assertIn(t(step.label_key), lines)
        self.assertEqual(lines.count("✓"), 1)
        self.assertIn(t("journal.progress", done=1, total=len(quest.steps)), lines)
        self.assertNotIn(t("journal.complete"), lines)
        self.assertNotIn(t("journal.reward", reward=t(quest.reward_key)), lines)
        for hidden in quest.steps:
            if hidden != step:
                self.assertNotIn(t(hidden.label_key), lines)
                self.assertIn(t("journal.chapter", chapter=hidden.chapter), lines)

    def test_pause_and_input(self) -> None:
        for quest in quests.QUESTS:
            quests.mark(self.data, quest.key, quest.steps[0].key)
        self.game.scenes.set_root(PauseScene, transition=False, save_data=self.data)
        self.game.scenes.update()
        pause = self.game.scenes.current
        assert isinstance(pause, PauseScene)
        labels = [item.label for item in pause.menu.items]
        pause.menu.index = labels.index("pause.skills") + 1
        self.assertEqual(pause.menu.selected.label, "pause.quests")
        self.assertTrue(pause.menu.selected.visible)
        with patch("src.ui.pause.panel", wraps=widgets.panel) as panel:
            pause.draw(self.game.canvas)
        bounds = panel.call_args.args[1]
        self.assertTrue(self.game.canvas.get_rect().contains(bounds))
        for index in range(len(labels)):
            self.assertTrue(bounds.contains(pause.menu.item_rect(index)), labels[index])
        self.send(pygame.event.Event(pygame.KEYDOWN, key=pygame.K_RETURN))
        scene = self.game.scenes.current
        assert isinstance(scene, QuestJournalScene)
        self.assertEqual(scene.entries, quests.journal(self.data))
        self.assertLessEqual(self.game.scenes.transition.frames, MENU_TRANSITION_MAX_FRAMES)
        self.send(pygame.event.Event(pygame.KEYDOWN, key=pygame.K_UP))
        self.assertEqual(scene.index, len(quests.QUESTS) - 1)
        self.send(pygame.event.Event(pygame.JOYHATMOTION, value=(0, -1)))
        self.assertEqual(scene.index, 0)
        self.send(pygame.event.Event(pygame.JOYHATMOTION, value=(0, 1)))
        self.assertEqual(scene.index, len(quests.QUESTS) - 1)
        self.send(pygame.event.Event(pygame.KEYDOWN, key=pygame.K_DOWN))
        self.assertEqual(scene.index, 0)
        button = self.game.input.gamepad[Action.CANCEL][0]
        self.send(pygame.event.Event(pygame.JOYBUTTONDOWN, button=button))
        self.assertIs(self.game.scenes.current, pause)
        self.send(pygame.event.Event(pygame.KEYDOWN, key=pygame.K_RETURN))
        self.send(pygame.event.Event(pygame.KEYDOWN, key=pygame.K_ESCAPE))
        self.assertIs(self.game.scenes.current, pause)

    def test_mouse(self) -> None:
        for quest in quests.QUESTS:
            quests.mark(self.data, quest.key, quest.steps[0].key)
        scene = self.open_journal()
        with patch.object(self.game, "virtual_mouse_pos") as pos:
            pos.return_value = scene.row_rect(1).center
            self.send(pygame.event.Event(pygame.MOUSEMOTION))
            self.assertEqual(scene.index, 1)
            pos.return_value = scene.row_rect(2).center
            self.send(pygame.event.Event(pygame.MOUSEBUTTONDOWN, button=1))
            self.assertEqual(scene.index, 2)
            pos.return_value = scene.back.center
            self.send(pygame.event.Event(pygame.MOUSEBUTTONDOWN, button=1))
            self.assertIsNone(self.game.scenes.current)

    def test_complete_and_layout(self) -> None:
        for quest in quests.QUESTS:
            for step in quest.steps:
                quests.mark(self.data, quest.key, step.key)
        flags = self.data.flags.copy()
        scene = self.open_journal()
        for lang in ("tr", "en"):
            i18n.set_language(lang)
            for index, quest in enumerate(quests.QUESTS):
                with self.subTest(lang=lang, quest=quest.key):
                    scene.index = index
                    drawn = self.rendered(scene)
                    detail = [s.replace("\n", " ") for s, rect in drawn
                              if scene.detail.contains(rect)]
                    self.assertIn(t(quest.desc_key), detail)
                    self.assertIn(t("journal.complete"), detail)
                    self.assertIn(t("journal.reward", reward=t(quest.reward_key)), detail)
                    self.assertNotIn(t("journal.unknown_step"), detail)
                    self.assertEqual(detail.count("✓"), len(quest.steps))
                    for step in quest.steps:
                        self.assertIn(t(step.label_key), detail)
                    self.check_bounds(scene, drawn)
        self.assertEqual(self.data.flags, flags)

    def check_bounds(self, scene: QuestJournalScene,
                     drawn: list[tuple[str, pygame.Rect]]) -> None:
        screen = self.game.canvas.get_rect()
        self.assertTrue(screen.contains(scene.detail))
        for index, entry in enumerate(scene.entries):
            row = scene.row_rect(index)
            self.assertTrue(screen.contains(row))
            contents = [s for s, rect in drawn if row.contains(rect)]
            self.assertIn(t(entry.quest.title_key), contents)
            self.assertIn("✓", contents)
        for i, (value, rect) in enumerate(drawn):
            self.assertTrue(screen.contains(rect), (value, rect))
            if scene.detail.colliderect(rect):
                self.assertLessEqual(text.text_width(value), scene.detail.right - rect.x)
                self.assertTrue(scene.detail.contains(rect), (value, rect))
            for other, box in drawn[:i]:
                self.assertFalse(rect.colliderect(box), (value, other))


if __name__ == "__main__":
    unittest.main(verbosity=2)
