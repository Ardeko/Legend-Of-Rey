"""GPU sunumu, yazılıma dönüş, Bölüm 2 görüntüleri ve 1080p ölçümü."""
from __future__ import annotations

import os
import sys
import tempfile
import unittest
from pathlib import Path
from time import perf_counter
from typing import TYPE_CHECKING
from unittest.mock import Mock, patch

os.environ["LORE_SAVE_DIR"] = tempfile.mkdtemp(prefix="lore_gpu_")
os.environ["SDL_VIDEODRIVER"] = "dummy"
os.environ["SDL_AUDIODRIVER"] = "dummy"
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

import numpy as np
import pygame

from src.config import (
    FPS, GPU_PULSE_FRAMES, GPU_PULSE_KILL, INTERNAL_HEIGHT, INTERNAL_WIDTH,
)
from src.core.game import Game, viewport_for
from src.core.gpu import GpuPresenter
from src.core.juice import ImpactEvent, ImpactWeight, Juice
from src.scenes.chapter02 import Chapter02Scene
from src.systems.save import SaveData, write_save
from src.systems.settings import Settings
from src.ui.font_data import GLYPH_HEIGHT
from src.ui.settings_scene import SettingsScene

if TYPE_CHECKING:
    import moderngl as gl

SHOTS = ROOT / "build" / "testshots" / "gpu"
FULL_HD = (1920, 1080)
SAMPLES = FPS * 3
WARMUP = 30
SCENE_FRAMES = 180


class WindowTests(unittest.TestCase):
    def test_dummy(self) -> None:
        game = Game()
        self.addCleanup(game.shutdown)
        self.assertTrue(game.settings["gpu"])
        self.assertEqual(game.settings["gpu_bloom"], 1.0)
        self.assertEqual(game.settings["crt"], "off")
        self.assertIsNone(game.gpu)
        self.assertFalse(game.gpu_bloom_active)
        self.assertFalse(game.screen.get_flags() & pygame.OPENGL)
        game.canvas.fill((32, 64, 128))
        game.present()
        self.assertEqual(game.screen.get_at(game.viewport.center)[:3], (32, 64, 128))
        with patch.object(game, "_create_window", wraps=game._create_window) as create:
            game.settings.set("gpu", False)
            game.settings.set("gpu", True)
            self.assertEqual(create.call_count, 2)

    def test_setup_failure(self) -> None:
        # SDL'nin GL çağrısını taklit et. İkinci çağrı gerçek yazılım penceresi.
        original = pygame.display.set_mode

        def mode(size: tuple[int, int], flags: int, vsync: int = 0) -> pygame.Surface:
            return original(size, flags & ~(pygame.OPENGL | pygame.DOUBLEBUF))

        with (patch.object(pygame.display, "get_driver", return_value="windows"),
              patch.object(pygame.display, "gl_set_attribute"),
              patch.object(pygame.display, "set_mode", side_effect=mode) as create,
              patch("src.core.game.GpuPresenter", side_effect=RuntimeError("GL\nshader")),
              patch("builtins.print") as log):
            game = Game()
        self.addCleanup(game.shutdown)
        first, second = create.call_args_list
        self.assertTrue(first.args[1] & pygame.OPENGL)
        self.assertTrue(first.args[1] & pygame.DOUBLEBUF)
        self.assertFalse(second.args[1] & pygame.OPENGL)
        self.assertEqual([first.kwargs["vsync"], second.kwargs["vsync"]], [1, 0])
        messages = [c.args[0] for c in log.call_args_list if "[gpu]" in c.args[0]]
        self.assertEqual(len(messages), 1)
        self.assertNotIn("\n", messages[0])
        self.assertIsNone(game.gpu)
        game.present()

    def test_display_options(self) -> None:
        game = Game()
        self.addCleanup(game.shutdown)
        game.scenes.set_root(SettingsScene, transition=False)
        game.scenes._flush()
        scene = game.scenes.current
        rows = [scene._row_rect(i) for i in range(len(scene.entries))]
        self.assertTrue(all(a.bottom <= b.top for a, b in zip(rows, rows[1:])))
        self.assertLess(rows[-1].bottom, scene._panel_rect().bottom - GLYPH_HEIGHT)
        for key, expected in (("gpu", False), ("gpu_bloom", 0.0), ("crt", "soft")):
            scene.row = next(i for i, entry in enumerate(scene.entries) if entry.key == key)
            scene._adjust(1)
            self.assertEqual(Settings()[key], expected)
            scene._adjust(-1)
            game._render()

    def test_hit_and_runtime_failure(self) -> None:
        game = Game()
        self.addCleanup(game.shutdown)
        game.gpu = gpu = Mock(spec=GpuPresenter)
        juice = Juice(game)
        for weight in (ImpactWeight.NORMAL, ImpactWeight.BOSS):
            juice.on_hit(ImpactEvent(0, 0, (1, 0), weight))
        gpu.pulse.assert_not_called()
        for weight in (ImpactWeight.FINISHER, ImpactWeight.KILL):
            juice.on_hit(ImpactEvent(0, 0, (1, 0), weight))
        self.assertEqual(gpu.pulse.call_count, 2)
        game.settings.set("screen_shake", 0.0)
        gpu.pulse.assert_called_with(0.0)
        gpu.pulse.reset_mock()
        juice.on_hit(ImpactEvent(0, 0, (1, 0), ImpactWeight.KILL))
        gpu.pulse.assert_not_called()
        game.settings.set("screen_shake", 1.0)
        gpu.draw.side_effect = RuntimeError("GL")
        game.present()
        gpu.release.assert_called_once()
        self.assertIsNone(game.gpu)
        game.present()


class ShaderTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        try:
            import moderngl
            cls.ctx = moderngl.create_standalone_context()
        except Exception as exc:
            raise unittest.SkipTest(f"GL baglami yok: {exc}") from exc
        cls.addClassCleanup(cls.ctx.release)
        cls.default_target = cls.ctx.detect_framebuffer(0)
        cls.game = Game()
        cls.addClassCleanup(cls.game.shutdown)
        # Bağlam kurulduktan sonraki hatalar (özellikle derleme) testi kırar.
        cls.gpu = GpuPresenter(cls.ctx)
        cls.addClassCleanup(cls.gpu.release)
        print("GL", cls.ctx.version_code, cls.ctx.info["GL_RENDERER"])

    def setUp(self) -> None:
        self.gpu.pulse(0.0)
        self.canvas = self.game.canvas
        self.canvas.fill((0, 0, 0))

    def tearDown(self) -> None:
        # ModernGL yeni hedefi kurarken önceki bağı geri yükler. Silinecek
        # framebuffer bağlı kalırsa sonraki test geçersiz bir ada döner.
        self.default_target.use()

    def target(self, size: tuple[int, int]) -> gl.Framebuffer:
        color = self.ctx.renderbuffer(size)
        self.addCleanup(color.release)
        target = self.ctx.framebuffer([color])
        self.addCleanup(target.release)
        return target

    def render(self, target: gl.Framebuffer, bloom: float = 0.0,
               crt: str = "off") -> np.ndarray:
        _, view = viewport_for(*target.size)
        self.gpu.draw(self.canvas, view, target=target, bloom=bloom, crt=crt)
        data = target.read(components=3, alignment=1)
        self.assertEqual(self.ctx.error, "GL_NO_ERROR")
        return np.frombuffer(data, np.uint8).reshape(target.height, target.width, 3)[::-1]

    def test_nearest_and_borders(self) -> None:
        rng = np.random.default_rng(42)
        pixels = rng.integers(256, size=(*self.canvas.get_size(), 3), dtype=np.uint8)
        pygame.surfarray.blit_array(self.canvas, pixels)
        for scale in (2, 3):
            w, h = INTERNAL_WIDTH * scale, INTERNAL_HEIGHT * scale
            for size in ((w, h), (w + 7, h + 5)):
                with self.subTest(size=size):
                    target = self.target(size)
                    target.clear(1, 1, 1)
                    output = self.render(target)
                    reference = pygame.Surface(size).convert()
                    _, view = viewport_for(*size)
                    reference.blit(pygame.transform.scale(self.canvas, view.size), view)
                    expected = pygame.surfarray.array3d(reference).transpose(1, 0, 2)
                    np.testing.assert_array_equal(output, expected)

    def test_bloom(self) -> None:
        self.canvas.fill((16, 16, 16))
        self.canvas.set_at((1, 1), (255, 255, 255))
        for scale in (2, 3):
            target = self.target((INTERNAL_WIDTH * scale, INTERNAL_HEIGHT * scale))
            base = self.render(target)
            low = self.render(target, bloom=0.5)
            full = self.render(target, bloom=1.0)
            self.assertTrue(np.all(full >= low) and np.all(low >= base))
            self.assertGreater(full[scale, 2 * scale, 0], base[scale, 2 * scale, 0])
            self.assertGreater(full[2 * scale, scale, 0], base[2 * scale, scale, 0])
            np.testing.assert_array_equal(full[:, target.width // 2:],
                                          base[:, target.width // 2:])
            np.testing.assert_array_equal(self.render(target), base)

    def test_bloom_source(self) -> None:
        """Isima yalniz verilen kaynaktan: arayuz pikseli hale yapmiyor."""
        self.canvas.fill((16, 16, 16))
        self.canvas.set_at((1, 1), (255, 255, 255))
        world = pygame.image.tobytes(self.canvas, "RGBA")   # arayuzden ONCE
        hud = (INTERNAL_WIDTH - 40, INTERNAL_HEIGHT - 20)
        self.canvas.set_at(hud, (255, 255, 255))            # HUD yazisi
        target = self.target((INTERNAL_WIDTH * 2, INTERNAL_HEIGHT * 2))
        base = self.render(target)
        _, view = viewport_for(*target.size)
        self.gpu.draw(self.canvas, view, target=target, bloom=1.0, bloom_source=world)
        data = target.read(components=3, alignment=1)
        lit = np.frombuffer(data, np.uint8).reshape(target.height, target.width, 3)[::-1]
        self.assertGreater(lit[2, 4, 0], base[2, 4, 0])     # dunya isigi hale yapiyor
        x, y = hud[0] * 2, hud[1] * 2
        np.testing.assert_array_equal(lit[y - 6:y + 8, x - 6:x + 8],
                                      base[y - 6:y + 8, x - 6:x + 8])
        # Kaynaksiz cagri eskisi gibi tuvalin kendisinden (geri uyum).
        full = self.render(target, bloom=1.0)
        self.assertGreater(full[y, x + 4, 0], base[y, x + 4, 0])

    def test_crt(self) -> None:
        self.canvas.fill((96, 128, 192))
        for scale in (1, 2, 3, 4):
            target = self.target((INTERNAL_WIDTH * scale, INTERNAL_HEIGHT * scale))
            base = self.render(target)
            soft = self.render(target, crt="soft")
            for row in range(scale):
                if scale > 1 and row == scale - 1:
                    self.assertTrue(np.all(soft[row::scale] < base[row::scale]))
                else:
                    np.testing.assert_array_equal(soft[row::scale], base[row::scale])

    def test_pulse(self) -> None:
        target = self.target(self.canvas.get_size())
        x, y = self.canvas.get_rect().center
        self.canvas.set_at((x, y), (255, 255, 255))
        base = self.render(target)
        self.gpu.pulse(GPU_PULSE_KILL)
        previous = 255
        for _ in range(GPU_PULSE_FRAMES):
            frame = self.render(target)
            value = frame[y, x + 1, 0]
            self.assertTrue(0 < value < previous)
            self.assertEqual(value, frame[y, x - 1, 2])
            np.testing.assert_array_equal(frame[:, :, 1], base[:, :, 1])
            self.assertFalse(frame[:, :x - 1].any() or frame[:, x + 2:].any())
            previous = value
        np.testing.assert_array_equal(self.render(target), base)

    def test_scene_and_cost(self) -> None:
        write_save(SaveData(chapter=2))
        game = self.game
        game.scenes.set_root(Chapter02Scene, transition=False, character="rey")
        game.scenes._flush()
        for _ in range(SCENE_FRAMES):
            game.input.begin_frame()
            game._step()
        with (patch.object(game, "gpu", self.gpu), patch.object(game, "present"),
              patch("src.scenes.play.bloom.apply") as software):
            game.settings.set("gpu_bloom", 0.0)
            game._render()
            software.assert_called_once()
            game.settings.set("gpu_bloom", 1.0)
            game._render()
            software.assert_called_once()
            # Sahne dunyayi arayuzden once birakti; boyut tuvalinki.
            self.assertEqual(len(game._bloom_source or b""),
                             INTERNAL_WIDTH * INTERNAL_HEIGHT * 4)
        SHOTS.mkdir(parents=True, exist_ok=True)
        target = self.target((INTERNAL_WIDTH * 3, INTERNAL_HEIGHT * 3))
        base = self.render(target)
        for name, level, crt in (("off", 0, "off"), ("bloom", 1, "off"),
                                 ("crt", 0, "soft"), ("pulse", 0, "off")):
            if name == "pulse":
                self.gpu.pulse(GPU_PULSE_KILL)
            frame = self.render(target, level, crt)
            if name != "off":
                self.assertFalse(np.array_equal(base, frame), name)
            shot = pygame.image.frombytes(frame.tobytes(), target.size, "RGB").convert()
            pygame.image.save(shot, str(SHOTS / f"{name}.png"))
        self.gpu.pulse(0.0)
        # Oyundaki yol: hale sahnenin arayuzden onceki karesinden.
        _, view = viewport_for(*target.size)
        self.gpu.draw(self.canvas, view, target=target, bloom=1.0,
                      bloom_source=game._bloom_source)
        frame = np.frombuffer(target.read(components=3, alignment=1),
                              np.uint8).reshape(target.height, target.width, 3)[::-1]
        shot = pygame.image.frombytes(frame.tobytes(), target.size, "RGB").convert()
        pygame.image.save(shot, str(SHOTS / "bloom_world.png"))
        self.measure(self.target(FULL_HD))

    def measure(self, target: gl.Framebuffer) -> None:
        """Yükleme ve çizim dahil. Her kareyi bekle, görüntüyü CPU'ya okuma."""
        _, view = viewport_for(*target.size)
        for level in (0.0, 1.0):
            times = []
            for i in range(WARMUP + SAMPLES):
                start = perf_counter()
                self.gpu.draw(self.canvas, view, target=target, bloom=level)
                self.ctx.finish()
                if i >= WARMUP:
                    times.append((perf_counter() - start) * 1000)
            print(f"1080p bloom={level} n={SAMPLES} ort={np.mean(times):.3f} ms "
                  f"medyan={np.median(times):.3f} ms p95={np.percentile(times, 95):.3f} ms")


if __name__ == "__main__":
    unittest.main(verbosity=2)
