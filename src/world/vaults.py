"""Muhafiz Kasalari - Gorev 4 (Faz 4, 16.12.2026).

`docs/gdd.md` §6: *"Her bolum bir parca garanti eder (ana yol), bir parca
saklar (bulmaca arkasi)."* B5-B17'nin sirlari hep altin sandigiydi; bu
dort kasa sozun ilk kez dogru oldugu yer. Her biri bir **kural tilsimi**
saklar (Arda'nin sectigi yedinin dordu, `quests.STEP_CHARMS`).

## Oda degil, muhurlu sandik
Bolumler koridor; zeminin altinda oda acacak yer yok ve oda eklemek
bolum icerigini degistirmek olurdu (CLAUDE.md §3). Kasa dunyada duran
demir bir sandik: iki kilitli muhur. `docs/gdd.md` §9 kurali -
*"yeni mekanik + eski mekanik = yeni bulmaca"* - kilitlerde:

    B6   gizli (Yanki / Iz)       + Siskin patlamasi
    B9   rezonans halkasi (B8)    + bitirici vurus
    B11  ayna isini (yanlis duzen)+ bitirici vurus
    B15  rezonans                 + fark edilmeden dokunmak

Kilit lambalari **renk + sekil** (CLAUDE.md §10): sonukken bos halka,
acikken dolu elmas. Ustunde kilidin ne istedigini anlatan 5x5 glif.
"""
from __future__ import annotations

import math
from dataclasses import dataclass
from functools import lru_cache

import pygame

from src.art import palette
from src.art.glow import radial_glow
from src.config import TILE_SIZE
from src.core.input import Action
from src.systems import quests

HIDDEN = "hidden"
BLAST = "blast"
RESONANCE = "resonance"
FINISHER = "finisher"
BEAM = "beam"
UNSEEN = "unseen"

BODY_W, BODY_H = 18, 14
# Siskin bu kadar yakinda patlarsa muhuru kirar (bloated patlama yaricapi
# kadar - oyuncunun "yaklastirdim" hissi tutsun).
BLAST_RANGE = 48.0
# Fark edilmeden: bu yaricapta uyanik dusman yokken dokun.
UNSEEN_RANGE = 160.0
REACH_X = 18.0
REACH_Y = 24.0
OPEN_FRAMES = 30
FLOOR_LIFT = 4                  # `quest_spots.FLOOR_LIFT` ile ayni gerekce


@dataclass(frozen=True)
class VaultDef:
    tile_x: int
    tile_y: int                 # sandigin DURDUGU satir
    locks: tuple[str, str]


VAULTS: dict[int, VaultDef] = {
    6: VaultDef(5, 13, (HIDDEN, BLAST)),
    9: VaultDef(3, 28, (RESONANCE, FINISHER)),
    # Isin buraya yalniz alt ayna (52,12) "yanlis" cevrilince akiyor -
    # 12. satir boyunca sola. Dogru cozum sagdaki alıcıya gidiyor.
    11: VaultDef(36, 13, (BEAM, FINISHER)),
    15: VaultDef(84, 13, (RESONANCE, UNSEEN)),
}


class Vault:
    __slots__ = ("spec", "chapter", "x", "feet_y", "rect", "opened",
                 "open_frames", "fade", "seen", "taken")

    def __init__(self, chapter: int, spec: VaultDef) -> None:
        self.spec = spec
        self.chapter = chapter
        self.x = spec.tile_x * TILE_SIZE + TILE_SIZE * 0.5
        self.feet_y = float((spec.tile_y + 1) * TILE_SIZE)
        self.rect = pygame.Rect(int(self.x - BODY_W // 2),
                                int(self.feet_y - BODY_H - FLOOR_LIFT),
                                BODY_W, BODY_H)
        self.opened: set[str] = set()
        self.open_frames = 0
        self.fade = 0.0 if HIDDEN in spec.locks else 1.0
        self.seen = False
        self.taken = False

    @property
    def unsealed(self) -> bool:
        return all(lock in self.opened for lock in self.spec.locks)

    @property
    def tiles(self) -> tuple[tuple[int, int], ...]:
        return ((self.spec.tile_x, self.spec.tile_y),
                (self.spec.tile_x, self.spec.tile_y - 1))

    def near(self, body) -> bool:
        return (abs(body.center_x - self.x) <= REACH_X
                and abs(body.feet[1] - self.feet_y) <= REACH_Y)

    def release(self, lock: str, scene) -> bool:
        """Bir kilit acildi. Ilk kezse True: lamba yanar, ses."""
        if lock not in self.spec.locks or lock in self.opened:
            return False
        self.opened.add(lock)
        scene.game.play_sound("echo_wall" if not self.unsealed else "chest_open")
        scene.particles.burst(self.x, self.rect.y + 4, 8, path="spark",
                              speed=(0.4, 1.6), life=(12, 24))
        if self.unsealed:
            self.open_frames = OPEN_FRAMES
            scene.juice.explosion(self.x, self.rect.centery,
                                  _impact_normal())
        return True


def _impact_normal():
    from src.core.juice import ImpactWeight
    return ImpactWeight.NORMAL


class VaultField:
    """Bir bolumun kasasi (en fazla bir). Kasa yoksa her sey bos doner."""

    def __init__(self, chapter: int, save_data) -> None:
        spec = VAULTS.get(int(chapter or 0))
        self.vault: Vault | None = None
        if spec is not None and not quests.is_done(
                save_data, "guard_vaults", f"b{chapter}"):
            self.vault = Vault(int(chapter), spec)

    # --- Kancalar ---------------------------------------------------------
    def on_enemy_died(self, scene, enemy) -> None:
        vault = self.vault
        if vault is None or BLAST not in vault.spec.locks:
            return
        if type(enemy).__name__ != "Bloated":
            return
        if HIDDEN in vault.spec.locks and HIDDEN not in vault.opened:
            return                       # gorulmeyen muhur kirilmaz
        distance = math.hypot(enemy.body.center_x - vault.x,
                              enemy.body.center_y - vault.rect.centery)
        if distance <= BLAST_RANGE:
            vault.release(BLAST, scene)

    def on_swing(self, scene, box) -> None:
        vault = self.vault
        if (vault is None or FINISHER not in vault.spec.locks
                or not box.is_finisher or not box.rect.colliderect(vault.rect)):
            return
        others = [lock for lock in vault.spec.locks if lock != FINISHER]
        if all(lock in vault.opened for lock in others):
            vault.release(FINISHER, scene)
        else:
            # Erken vurus: muhur tutuyor - kivilcim ve ret sesi, kilit
            # sirasi metinsiz okunsun.
            scene.particles.burst(vault.x, vault.rect.y, 4, path="spark",
                                  speed=(0.3, 1.0), life=(6, 12))
            scene.game.play_sound("enemy_blocked")

    # --- Guncelleme -------------------------------------------------------
    def update(self, scene) -> None:
        vault = self.vault
        if vault is None:
            return
        if vault.open_frames > 0:
            vault.open_frames -= 1
        locks = vault.spec.locks
        if HIDDEN in locks:
            self._update_hidden(scene, vault)
            if vault.fade < 0.3:
                return
        if not vault.seen and vault.near(scene.player.body):
            vault.seen = True
            scene.say_player("line.quest_vault_rey", "line.quest_vault_ardo")
        if RESONANCE in locks:
            self._update_resonance(scene, vault)
        if BEAM in locks:
            self._update_beam(scene, vault)
        if vault.unsealed:
            self._update_take(scene, vault)
        elif UNSEEN in locks and UNSEEN not in vault.opened:
            self._update_unseen(scene, vault)

    def _update_hidden(self, scene, vault: Vault) -> None:
        body = scene.player.body
        echo = getattr(scene, "echo", None)
        tracking = getattr(scene, "tracking", None)
        reach = 0.0
        if echo is not None and echo.active:
            reach = echo.sight_range
        elif tracking is not None and tracking.active:
            reach = tracking.range
        distance = math.hypot(vault.x - body.center_x,
                              vault.rect.centery - body.center_y)
        if reach > 0 and distance < reach:
            vault.release(HIDDEN, scene)
        target = 1.0 if HIDDEN in vault.opened else 0.0
        vault.fade += (target - vault.fade) * 0.1

    def _update_resonance(self, scene, vault: Vault) -> None:
        resonance = getattr(scene, "resonance", None)
        if resonance is None or RESONANCE in vault.opened:
            return
        if resonance.unlocked:
            scene.offer_resonate([vault])
        if resonance.reaches(vault):
            vault.release(RESONANCE, scene)

    def _update_beam(self, scene, vault: Vault) -> None:
        if BEAM in vault.opened:
            return
        tiles = set(vault.tiles)
        for path in getattr(scene, "paths", ()):
            if tiles.intersection(path.tiles):
                vault.release(BEAM, scene)
                return

    def _update_unseen(self, scene, vault: Vault) -> None:
        others = [lock for lock in vault.spec.locks if lock != UNSEEN]
        if not all(lock in vault.opened for lock in others):
            return
        if not vault.near(scene.player.body):
            return
        scene.prompts.offer("vault", vault.x, vault.rect.y - 4,
                            verb_key="prompt.pull")
        if not scene.game.input.pressed(Action.INTERACT):
            return
        if _watched(scene, vault):
            scene.game.play_sound("ui_deny")
            scene.say_player("line.quest_vault_watched_rey",
                             "line.quest_vault_watched_ardo")
            return
        vault.release(UNSEEN, scene)

    def _update_take(self, scene, vault: Vault) -> None:
        if vault.taken or vault.open_frames > 0 or not vault.near(scene.player.body):
            return
        scene.prompts.offer("vault", vault.x, vault.rect.y - 8,
                            verb_key="prompt.take")
        if scene.game.input.pressed(Action.INTERACT):
            vault.taken = True
            scene.quest_step("guard_vaults", f"b{vault.chapter}")

    # --- Cizim --------------------------------------------------------------
    def draw(self, surface: pygame.Surface, offset, frame: int) -> None:
        vault = self.vault
        if vault is None or vault.fade < 0.05:
            return
        ox, oy = offset
        left = vault.rect.x - ox
        top = vault.rect.y - oy
        if left < -32 or left > surface.get_width() + 32:
            return
        if vault.fade < 0.6:
            # Gizli kasa beliriyor: yalnizca Yanki renginde kontur.
            pygame.draw.rect(surface, palette.color("echo_dark"),
                             (left, top, BODY_W, BODY_H), 1)
            return
        lid = 3 if vault.unsealed and vault.open_frames == 0 else 0
        surface.blit(_body_image(), (left, top))
        surface.blit(_lid_image(), (left - 1, top - 3 - lid))
        for index, lock in enumerate(vault.spec.locks):
            lx = left + 4 + index * 8
            _draw_lamp(surface, lx, top + 6, lock in vault.opened)
            if lock not in vault.opened:
                _draw_glyph(surface, lock, lx - 1, top - 12 - lid)
        if vault.unsealed and not vault.taken:
            pulse = 0.4 + 0.3 * math.sin(frame * 0.1)
            surface.blit(radial_glow(10, palette.color("gold"), pulse),
                         (left + BODY_W // 2 - 10, top - 14),
                         special_flags=pygame.BLEND_RGB_ADD)
            surface.fill(palette.color("gold"), (left + BODY_W // 2 - 1, top - 7, 3, 3))


def _watched(scene, vault: Vault) -> bool:
    for enemy in getattr(scene, "enemies", ()):
        if getattr(enemy, "dead", False) or not getattr(enemy, "aware", False):
            continue
        if math.hypot(enemy.body.center_x - vault.x,
                      enemy.body.center_y - vault.rect.centery) < UNSEEN_RANGE:
            return True
    return False


# --- Sprite'lar ------------------------------------------------------------------
@lru_cache(maxsize=1)
def _body_image() -> pygame.Surface:
    """Demir sandik govdesi - sol-ust isik, iki percin bandi."""
    image = pygame.Surface((BODY_W, BODY_H), pygame.SRCALPHA)
    image.fill(palette.color("ink"))
    image.fill(palette.color("stone_dark"), (1, 1, BODY_W - 2, BODY_H - 2))
    image.fill(palette.color("stone"), (1, 1, BODY_W - 2, 1))
    image.fill(palette.color("stone"), (1, 1, 1, BODY_H - 2))
    for y in (3, BODY_H - 4):
        image.fill(palette.color("stone_darkest"), (2, y, BODY_W - 4, 1))
    return image.convert_alpha()


@lru_cache(maxsize=1)
def _lid_image() -> pygame.Surface:
    image = pygame.Surface((BODY_W + 2, 4), pygame.SRCALPHA)
    image.fill(palette.color("ink"))
    image.fill(palette.color("stone"), (1, 1, BODY_W, 2))
    image.fill(palette.color("stone_light"), (1, 1, BODY_W, 1))
    return image.convert_alpha()


def _draw_lamp(surface: pygame.Surface, x: int, y: int, lit: bool) -> None:
    """Sonuk: bos halka (taş). Acik: dolu elmas (altin). Renk + sekil."""
    if lit:
        colour = palette.color("gold")
        surface.fill(colour, (x + 1, y, 1, 1))
        surface.fill(colour, (x, y + 1, 3, 1))
        surface.fill(colour, (x + 1, y + 2, 1, 1))
    else:
        colour = palette.color("stone_light")
        for dx, dy in ((1, 0), (0, 1), (2, 1), (1, 2)):
            surface.fill(colour, (x + dx, y + dy, 1, 1))


# 5x5 glifler: kilidin ne istedigi. '#' = piksel.
_GLYPHS: dict[str, tuple[str, ...]] = {
    HIDDEN:    (".###.", "#...#", "#.#.#", "#...#", ".###."),   # goz
    BLAST:     ("#.#.#", ".###.", "##.##", ".###.", "#.#.#"),   # patlama
    RESONANCE: ("..#..", ".#.#.", "#...#", ".#.#.", "..#.."),   # halka
    FINISHER:  ("....#", "...#.", "#.#..", ".#...", "#.#.."),   # kilic
    BEAM:      ("#....", ".#...", "..###", ".#...", "#...."),   # isin
    UNSEEN:    ("#...#", ".#.#.", "..#..", ".#.#.", "#...#"),   # kapali goz
}


def _draw_glyph(surface: pygame.Surface, lock: str, x: int, y: int) -> None:
    colour = palette.color("echo" if lock in (HIDDEN, RESONANCE, BEAM)
                           else "bone")
    for row, line in enumerate(_GLYPHS[lock]):
        for col, char in enumerate(line):
            if char == "#":
                surface.fill(colour, (x + col, y + row, 1, 1))


def clear_cache() -> None:
    _body_image.cache_clear()
    _lid_image.cache_clear()
