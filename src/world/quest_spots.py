"""Yan gorev nesneleri - isaret, mum kutugu, zula, ates (Faz 4).

Dort gorevin dunyadaki parcalari ayni kalipta: bir bolumde bir karo, bir
tur, bir gorev adimi. Her bolume ayri ayri kod yazmak yerine **tek tablo**
(`CHAPTER_SPOTS`) ve tek guncelleme/cizim yolu. Bolum sahnesi hicbir sey
bilmiyor; `PlayScene` alani kuruyor, guncelliyor ve ciziyor.

Turler:
  mark   Cemo'nun isareti. Cocuk boyunda kazinmis, **gozle gorulmuyor** -
         Yanki (Rey) ya da Iz Surme (Ardo) acikken menzildeyse beliriyor.
         Beliren isarete yaklasmak adimi yaziyor.
  stub   Olmus bir maceracinin sonmus mum kutugu. Alinir, ayni bolumdeki
         Mum Bekcisi'ne gotururulur (`docs/bolum-03.md`: Bekci "bir sey
         istiyor").
  stash  Kalachev'in zulasi. Ancak haritanin obur yarisi alinmissa var.
  fire   Yol boyu ates. Dinlenme: tam can + Yanki onarimi.

Sprite'lar kodla, bir kez uretiliyor (CLAUDE.md §6) - paletten.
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

MARK = "mark"
STUB = "stub"
STASH = "stash"
FIRE = "fire"

# Yaklasma mesafeleri (piksel).
TOUCH_X = 14.0
TOUCH_Y = 22.0
INTERACT_X = 18.0
KEEPER_REACH_X = 28.0
# Zemin karolarinin ust kenari karo sinirindan ~4 px yukarida cizili
# (tileset'in tas dudagi). Kucuk nesneler sinira oturunca zemine
# gomuluyordu - ocagin yalniz odun uclari gorunuyordu.
FLOOR_LIFT = 4
# Kutuk ve zulanin parlamasi: 120 karede bir, 6 kare.
GLINT_PERIOD = 120
GLINT_FRAMES = 6
# Isaret yerden bu kadar yukarida - Cemo'nun boyu (Rey'in belinin altinda).
MARK_HEIGHT = 12


@dataclass(frozen=True)
class SpotDef:
    kind: str
    quest: str
    step: str
    tile_x: int
    tile_y: int                 # nesnenin DURDUGU satir (zemin bir alti)
    # Ates zaten bolumun kendi cizimiyse (B8) yalniz istem verilir.
    draw: bool = True


# Yerlesimler. Ilkeler: isaret ana yolda ama sakin bir yerde (zorluk onu
# BULMAK degil GORMEK); kutuk yol disinda - cogu zaman oyuncunun dogdugu
# yerin ARKASINDA, kimsenin bakmadigi sol duvarin dibinde.
CHAPTER_SPOTS: dict[int, tuple[SpotDef, ...]] = {
    3: (SpotDef(MARK, "cemo_marks", "b3", 40, 13),
        SpotDef(STUB, "spent_candles", "b3", 1, 13)),
    5: (SpotDef(MARK, "cemo_marks", "b5", 60, 5),),
    7: (SpotDef(MARK, "cemo_marks", "b7", 50, 13),
        SpotDef(STUB, "spent_candles", "b7", 1, 13)),
    8: (SpotDef(FIRE, "roadside_fires", "b8", 11, 13, draw=False),),
    9: (SpotDef(MARK, "cemo_marks", "b9", 20, 28),),
    11: (SpotDef(MARK, "cemo_marks", "b11", 45, 13),),
    12: (SpotDef(STUB, "spent_candles", "b12", 26, 7),
         SpotDef(FIRE, "roadside_fires", "b12", 6, 63)),
    16: (SpotDef(STUB, "spent_candles", "b16", 1, 13),
         SpotDef(STASH, "half_map", "stash", 24, 13),
         SpotDef(FIRE, "roadside_fires", "b16", 156, 13)),
}


class QuestSpot:
    __slots__ = ("spec", "x", "feet_y", "revealed", "fade")

    def __init__(self, spec: SpotDef) -> None:
        self.spec = spec
        self.x = spec.tile_x * TILE_SIZE + TILE_SIZE * 0.5
        self.feet_y = float((spec.tile_y + 1) * TILE_SIZE)
        self.revealed = False
        self.fade = 0.0              # isaretin belirme egrisi 0..1

    def near(self, body, reach_x: float = TOUCH_X) -> bool:
        return (abs(body.center_x - self.x) <= reach_x
                and abs(body.feet[1] - self.feet_y) <= TOUCH_Y)


class QuestSpotField:
    """Bir bolumun gorev nesneleri + tasinan mum kutugu."""

    def lights(self, save_data) -> list[tuple[float, float, float, str]]:
        """Yakilmis ocaklar - noktasal kenar isigi icin (G2)."""
        from src.config import FIRE_RIM_RADIUS, POINT_RIM_FLAME_LIFT
        return [(spot.x, spot.feet_y - POINT_RIM_FLAME_LIFT,
                 FIRE_RIM_RADIUS, "ember")
                for spot in self.spots
                if spot.spec.kind == FIRE
                and quests.is_done(save_data, spot.spec.quest, spot.spec.step)]

    def __init__(self, chapter: int, save_data) -> None:
        self.spots: list[QuestSpot] = []
        # Kutuk bu DENEMEDE alindi mi. Kayda yazilmiyor: olen oyuncunun
        # kutugu yerine donuyor (teslim edilmemis bir sey kazanim degil).
        self.carrying = False
        for spec in CHAPTER_SPOTS.get(int(chapter or 0), ()):
            if self._wanted(spec, save_data):
                self.spots.append(QuestSpot(spec))

    @staticmethod
    def _wanted(spec: SpotDef, data) -> bool:
        if spec.kind == FIRE:
            return True              # yanmis ates dekor olarak kalir
        if quests.is_done(data, spec.quest, spec.step):
            return False
        if spec.kind == STASH:
            return quests.is_done(data, "half_map", "b15")
        return True

    # --- Guncelleme -----------------------------------------------------
    def update(self, scene) -> None:
        for spot in list(self.spots):
            kind = spot.spec.kind
            if kind == MARK:
                self._update_mark(scene, spot)
            elif kind == STUB:
                self._update_stub(scene, spot)
            elif kind == STASH:
                self._update_stash(scene, spot)
            elif kind == FIRE:
                self._update_fire(scene, spot)
        if self.carrying:
            self._deliver(scene)

    def _sense(self, scene, spot: QuestSpot) -> float:
        """Isareti gosteren duyunun su anki menzili (0 = kapali)."""
        body = scene.player.body
        echo = getattr(scene, "echo", None)
        tracking = getattr(scene, "tracking", None)
        if echo is not None and echo.active:
            reach = echo.sight_range
        elif tracking is not None and tracking.active:
            reach = tracking.range
        else:
            return 0.0
        distance = math.hypot(spot.x - body.center_x,
                              spot.feet_y - MARK_HEIGHT - body.center_y)
        return 1.0 - distance / reach if reach > 0 and distance < reach else 0.0

    def _update_mark(self, scene, spot: QuestSpot) -> None:
        sense = self._sense(scene, spot)
        target = min(1.0, sense * 2.0)
        spot.fade += (target - spot.fade) * 0.15
        if sense > 0 and not spot.revealed:
            spot.revealed = True
            scene.game.play_sound("echo_reveal", volume=0.6)
        if spot.revealed and spot.fade > 0.3 and spot.near(scene.player.body):
            self._finish(scene, spot)
            scene.camera.linger(40)
            scene.on_quest_mark_found(spot.spec.step)

    def _update_stub(self, scene, spot: QuestSpot) -> None:
        if self.carrying or not spot.near(scene.player.body, INTERACT_X):
            return
        scene.prompts.offer("quest_stub", spot.x, spot.feet_y - 10,
                            verb_key="prompt.take")
        if scene.game.input.pressed(Action.INTERACT):
            self.carrying = True
            self.spots.remove(spot)
            scene.game.play_sound("item_pickup")
            scene.say_player("line.quest_stub_rey", "line.quest_stub_ardo")

    def _deliver(self, scene) -> None:
        keeper = _keeper(scene)
        if keeper is None:
            return
        body = scene.player.body
        if (abs(keeper.x - body.center_x) > KEEPER_REACH_X
                or abs(keeper.feet_y - body.feet[1]) > TOUCH_Y):
            return
        self.carrying = False
        step = f"b{scene.chapter_number}"
        if not scene.quest_step("spent_candles", step):
            return
        keeper.candles = min(keeper.candles + 1, _max_candles())
        keeper.lit = keeper.candles
        x, y = keeper.candle_point(0)
        scene.particles.burst(x, y, 10, path="spark", direction=(0.0, -1.0),
                              speed=(0.3, 1.2), life=(14, 28), gravity=-0.02)
        scene.game.play_sound("torch_light")
        scene.say_player("line.quest_stub_given_rey",
                         "line.quest_stub_given_ardo")

    def _update_stash(self, scene, spot: QuestSpot) -> None:
        if not spot.near(scene.player.body, INTERACT_X):
            return
        scene.prompts.offer("quest_stash", spot.x, spot.feet_y - 12,
                            verb_key="prompt.take")
        if scene.game.input.pressed(Action.INTERACT):
            self._finish(scene, spot)
            scene.game.play_sound("chest_open")
            scene.say_player("line.quest_stash_rey", "line.quest_stash_ardo")

    def _update_fire(self, scene, spot: QuestSpot) -> None:
        data = scene.save_data
        if quests.is_done(data, spot.spec.quest, spot.spec.step):
            return
        if not spot.near(scene.player.body, INTERACT_X * 2):
            return
        scene.prompts.offer("quest_fire", spot.x, spot.feet_y - TILE_SIZE,
                            verb_key="prompt.rest")
        if scene.game.input.pressed(Action.INTERACT):
            scene.rest_at_fire(spot.x, spot.feet_y, spot.spec.step)

    def _finish(self, scene, spot: QuestSpot) -> None:
        if spot in self.spots:
            self.spots.remove(spot)
        scene.quest_step(spot.spec.quest, spot.spec.step)

    # --- Cizim ------------------------------------------------------------
    def draw(self, surface: pygame.Surface, offset, frame: int,
             data, player_body=None) -> None:
        ox, oy = offset
        for spot in self.spots:
            x = int(spot.x) - ox
            y = int(spot.feet_y) - oy - FLOOR_LIFT
            if x < -24 or x > surface.get_width() + 24:
                continue
            kind = spot.spec.kind
            if kind == MARK:
                _draw_mark(surface, x, y, spot.fade)
            elif kind == STUB:
                surface.blit(_stub_image(), (x - 3, y - 7))
                _glint(surface, x, y - 8, frame)
            elif kind == STASH:
                surface.blit(_stash_image(), (x - 6, y - 9))
                _glint(surface, x + 3, y - 10, frame)
            elif kind == FIRE and spot.spec.draw:
                lit = quests.is_done(data, spot.spec.quest, spot.spec.step)
                _draw_fire(surface, x, y, frame, lit)
        if self.carrying and player_body is not None:
            # Tasinan kutuk oyuncunun omzunun ustunde - "elimde bir sey
            # var, birine goturmeliyim" metinsiz okunsun.
            surface.blit(_stub_image(), (int(player_body.center_x) - ox - 3,
                                         int(player_body.y) - oy - 9))


def _keeper(scene):
    """Bu bolumun Mum Bekcisi - B3'te kendi varligi, digerlerinde tezgah."""
    keeper = getattr(scene, "candle_keeper", None)
    if keeper is not None:
        return keeper
    shop = getattr(scene, "merchant", None)
    return getattr(shop, "keeper", None)


def _max_candles() -> int:
    from src.entities.candle_keeper import DEFAULT_CANDLES
    return DEFAULT_CANDLES


# --- Sprite'lar (kod, palet, bir kez) -------------------------------------------
def _draw_mark(surface: pygame.Surface, x: int, y: int, fade: float) -> None:
    """B2 ve B13'teki isaretin AYNI: bes noktali 'V'. Yanki renginde soluk."""
    if fade < 0.05:
        return
    colour = palette.color("echo" if fade > 0.6 else "echo_dark")
    top = y - MARK_HEIGHT - 6
    for index in range(5):
        surface.fill(colour, (x - 5 + index * 2, top + abs(2 - index) * 2, 2, 2))
    if fade > 0.6:
        surface.blit(radial_glow(7, palette.color("echo_dark"), 0.35 * fade),
                     (x - 7, top - 5), special_flags=pygame.BLEND_RGB_ADD)


def _glint(surface: pygame.Surface, x: int, y: int, frame: int) -> None:
    """Iki saniyede bir kisa bir yildiz - goz kayarken takilsin."""
    phase = frame % GLINT_PERIOD
    if phase >= GLINT_FRAMES:
        return
    size = 1 if phase in (0, GLINT_FRAMES - 1) else 2
    colour = palette.color("bone")
    surface.fill(colour, (x - size, y, size * 2 + 1, 1))
    surface.fill(colour, (x, y - size, 1, size * 2 + 1))


@lru_cache(maxsize=1)
def _stub_image() -> pygame.Surface:
    """Sonmus mum kutugu: 6x7 - erimis govde, kararmis fitil."""
    image = pygame.Surface((6, 7), pygame.SRCALPHA)
    wax, shade = palette.color("bone"), palette.color("stone_light")
    image.fill(shade, (1, 2, 4, 5))
    image.fill(wax, (1, 2, 2, 4))                 # sol ust isik
    image.fill(wax, (0, 6, 6, 1))                 # erimis taban
    image.fill(palette.color("ink"), (2, 0, 1, 2))  # fitil
    return image.convert_alpha()


@lru_cache(maxsize=1)
def _stash_image() -> pygame.Surface:
    """Kalachev'in zulasi: dugumlenmis bez bohca, kirmizi serit (baslik)."""
    image = pygame.Surface((12, 9), pygame.SRCALPHA)
    cloth, dark = palette.color("earth"), palette.color("earth_dark")
    image.fill(dark, (1, 3, 10, 6))
    image.fill(cloth, (1, 3, 6, 4))
    image.fill(dark, (4, 1, 4, 2))
    image.fill(palette.color("blood"), (5, 0, 2, 2))   # dugum - kirmizi
    return image.convert_alpha()


def _draw_fire(surface: pygame.Surface, x: int, y: int, frame: int,
               lit: bool) -> None:
    """Tas halkali ocak. Sonukken icinde koz kipirdiyor - "otur, yak" diyor.

    Ilk surum iki odun cizgisiydi ve zeminde moloz gibi okunuyordu
    (B16 ekran goruntusu, 16.12.2026). Halka bir ocak oldugunu, koz
    hala sicak oldugunu soyluyor.
    """
    surface.blit(_pit_image(), (x - 8, y - 10))
    if not lit:
        surface.blit(radial_glow(10, palette.color("ember_dark"), 0.4),
                     (x - 10, y - 14), special_flags=pygame.BLEND_RGB_ADD)
        surface.fill(palette.color("ember_dark"), (x - 2, y - 4, 4, 1))
        if (frame // 20) % 3:
            surface.fill(palette.color("ember"), (x - 1 + (frame // 60) % 2, y - 4, 1, 1))
        return
    flick = (frame // 6) % 3
    surface.blit(radial_glow(22, palette.color("ember_dark"), 0.5),
                 (x - 22, y - 28), special_flags=pygame.BLEND_RGB_ADD)
    surface.fill(palette.color("ember"), (x - 3, y - 9 - flick, 6, 6 + flick))
    surface.fill(palette.color("ember_light"), (x - 2, y - 7, 3, 3))
    surface.fill(palette.color("gold"), (x - 1, y - 6, 1, 2))


@lru_cache(maxsize=1)
def _pit_image() -> pygame.Surface:
    """16x10 ocak: capraz (X) iki odun, dibinde tas halka.

    Odunlar dik acida - yatik cizilince tek bir kahverengi blok gibi
    birlesiyordu. X silueti siyaha boyandiginda da "ocak" okunuyor.
    """
    image = pygame.Surface((16, 10), pygame.SRCALPHA)
    # Karanlik bolumlerde `earth_dark` fonla birlesiyordu: govde `earth`,
    # yanmis uclar kul rengi (`stone_light`) - X siluet olarak okunsun.
    log, ash = palette.color("earth"), palette.color("stone_light")
    for i in range(7):
        image.fill(log, (3 + i, i, 2, 1))          # sol ust -> sag alt
        image.fill(log, (11 - i, i, 2, 1))         # sag ust -> sol alt
    image.fill(ash, (3, 0, 2, 1))                  # kul uclar
    image.fill(ash, (11, 0, 2, 1))
    image.fill(palette.color("earth_dark"), (6, 4, 4, 2))   # kesisim golgesi
    stone, stone_light = palette.color("stone"), palette.color("stone_light")
    for sx in (0, 4, 8, 12):
        image.fill(stone, (sx, 7, 4, 3))
        image.fill(stone_light, (sx, 7, 2, 1))
    return image.convert_alpha()


def clear_cache() -> None:
    _stub_image.cache_clear()
    _stash_image.cache_clear()
    _pit_image.cache_clear()
