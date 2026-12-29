"""Bolum 5 - "Sular". Oynanabilir sahne.

Oda verisi `src/world/rooms/chapter05.py` icinde; burasi onu oynatiyor.

Bulmaca dort adim (`docs/yapi.md` B5): vana suyu yukseltir -> oyuncu
yuzerek ust kata cikar -> oradaki ikinci vana suyu indirir -> alttaki
savak acilir. Ucuncu adimda oyuncu **kendisi de asagi iniyor** - cozumun
bedeli konumunu kaybetmek, ve bulmacayi bir karar yapan sey bu.

## Vana etkilesimle, savak KENDILIGINDEN

Vana tusla ceviriliyor (bir KARAR), savak su seviyesini izleyip
kendiliginden aciliyor/kapaniyor (bir SONUC). Ayrim bilincli: oyuncunun
verdigi karar ile onun dogurdugu sonuc farkli kanallardan gelmeli, yoksa
"ben mi yaptim, oyun mu yapti" belirsizligi olusuyor.

## Savak tilemap'e yaziliyor

`keydoor.LockedDoor` ile ayni yol: gorsel bir kapak degil, gercek `SOLID`
tile'lar. Carpisma zaten tilemap'ten geliyor.
"""
from __future__ import annotations

import math

import pygame

from src.systems import secrets as secret_ledger
from src.art import palette
from src.config import INTERNAL_WIDTH, TILE_SIZE
from src.core.input import Action
from src.core.juice import ImpactWeight
from src.scenes.play import PlayScene
from src.ui.chapter_end import ChapterEndScene, ChapterResult
from src.ui.dialogue import Line
from src.ui.i18n import t
from src.world import cave_backdrop
from src.world.pickups import Chest
from src.world.rooms.chapter05 import (
    CHEST_GOLD, LEVEL, ROOM_STARTS, SECRETS_TOTAL, SLUICE_CLOSE_LEVEL,
    SLUICE_ROWS, SLUICE_TILE_COLUMN, VALVE_HIGH_TILE, VALVE_LOW_TILE,
    WATER_HIGH, WATER_LOW,
)
from src.world.tilemap import EMPTY, SOLID, TileMap
from src.world.water import WaterState, prepare as prepare_water

# --- Kalachev'in ilk gorusu (`docs/kalachev.md` 5) ---------------------------
# Vana odasinin uzak ucu. Oyuncu vanadayken (~sutun 30) burasi ekranin
# sag kenarinda: goruluyor ama ulasilamiyor - belgenin "uzakta"si.
SIGHTING_COLUMN = 52
# **Cikintinin ustu** (satir 6, sutun 50-63), zemin degil. Olculdu:
# su yukselirken cikinti 320 kare kuru kaliyor, sonra ortuluyor -
# yani dovus icin yer var ve bitince adam suyun icinde kaliyor.
# Belgenin "suya atlayip kayboluyor"u bir efekt degil, ZEMININ kendisi.
#
# Ilk surum onu zemine (satir 12) koymustu ve suru **bogularak**
# oluyordu: `kesim=0` olculdu. "Hepsini kesiyor" cumlesi yalan
# oluyordu - oyuncu bir adamin bir suruyu bicmesini degil, suyun
# yukselmesini izliyordu.
SIGHTING_ROW = 5
# Su **yukselmis** olmali (yuksek vana zaten suyu gerektiriyor) ve
# oyuncu **gorecek kadar yakin**.
#
# Ilk surum yalnizca suya bakiyordu ve olay ekran DISINDA oluyordu:
# oyuncu sutun 34'te, Kalachev 55'te - 21 tile, kamera yarim genisligi
# 15. Olculdu ve ekran goruntusuyle goruldu. "Uzakta" demek
# "gorunmuyor" demek degil.
SIGHTING_WATER_DROP = 4
# Oyuncu cikintiya bu kadar yaklasinca basliyor (tile). 13 secildi:
# ekranin yarisi 15 tile, yani olay kenardan biraz iceride basliyor -
# oyuncu once **hareketi** goruyor, sonra ne oldugunu anliyor.
SIGHTING_NEAR_TILES = 13
# Kac kare kaliyor. Belge "~15 sn" diyor; 60 FPS'te 900 kare. Suruyu
# bitirince zaten `Kalachev.leave()` cagriliyor, bu bir UST SINIR.
SIGHTING_STAY = 900
SIGHTING_LINGER = 40
SIGHTING_INTRO_FLAG = "ch05_kalachev_intro_seen"
# Suru: uc Suruklenen, aralarinda iki tile.
SIGHTING_PACK_OFFSETS = (2, 4, 6)

# Oyuncu vanaya bu kadar yaklasinca cevirebilir (piksel).
VALVE_REACH = 20.0
# Vana cevrildikten sonra tekrar cevrilemeyecegi kare sayisi. Su yavas
# hareket ettigi icin arka arkaya basmak seviyeyi titretirdi.
VALVE_COOLDOWN = 45

ENEMY_CLASSES = {
    "shambler": "src.entities.enemies.shambler:Shambler",
    # Katman 2'nin ilk uyesi, tek ornek (DEVIR 3 madde 8). Yerlesim
    # gerekcesi `src/world/rooms/chapter05.py` Oda 3'te yazili.
    "shieldbearer": "src.entities.enemies.shieldbearer:Shieldbearer",
}


def _load(path: str):
    module_name, class_name = path.split(":")
    return getattr(__import__(module_name, fromlist=[class_name]), class_name)


class Chapter05Scene(PlayScene):
    """Sular: uc oda, bir su bulmacasi, bir gizli sandik."""

    chapter_number = 5
    chapter_name_key = "chapter.waters"
    # **Kesif muzigi burada.** `docs/ekonomi-uretim.md` bu bolumu
    # "bulmaca agirlikli" diye etiketliyor - dovus seyrek, yani
    # muzigin degismesi nadir ve anlamli oluyor. Oteki bolumlerde
    # varsayilan "combat" (gerekce `PlayScene.music_context`).
    music_context = "explore"
    postfx_grade = "descent"
    ambience_preset = "mist"
    dark_ambient = True    # docs/korku.md 5.1 - yalniz ve karanlikta

    def setup(self) -> None:
        self.tilemap = TileMap(LEVEL.terrain_rows)
        spawn = LEVEL.first("player")
        self.player = self.make_player(spawn.x, spawn.feet_y)

        # Su bastan ALCAK: oyuncu once kuru hali goruyor.
        prepare_water()
        self.water = WaterState(level=WATER_LOW, min_level=WATER_HIGH,
                                max_level=WATER_LOW)
        self.sluice_open = True
        self._apply_sluice(opened=True)

        self.valve_frames = 0
        self.valves_turned = 0
        self.room = ""
        self.room_frames = 0
        self.frames = 0
        self.entered_rooms: set[str] = set()
        self.earned_gold = 0
        self.secret_found = False
        self.finished = False
        self.shield_hinted = False
        # Kalachev'in ILK GORUSU (`docs/kalachev.md` 5). Suyun
        # yukselmesine bagli - gerekce `_update_sighting`da.
        self.sighting_done = False
        self.sighting_pack: list = []
        self._sighting_intro_pending = False

        self.chests = [Chest(spot.x, spot.feet_y, gold=CHEST_GOLD,
                             secret=True)
                       for spot in LEVEL.of("chest")]

        self._enter_room(self._room_at(self.player.body.center_x))

    # --- Odalar -------------------------------------------------------------
    def _room_at(self, x: float) -> str:
        tile_x = int(x) // TILE_SIZE
        name = ROOM_STARTS[0][0]
        for room_name, start in ROOM_STARTS:
            if tile_x >= start:
                name = room_name
        return name

    def _room_span(self, name: str) -> tuple[int, int]:
        for index, (room_name, start) in enumerate(ROOM_STARTS):
            if room_name != name:
                continue
            end = (ROOM_STARTS[index + 1][1] if index + 1 < len(ROOM_STARTS)
                   else 10_000)
            return start, end
        return 0, 0

    def _enter_room(self, name: str) -> None:
        self.room = name
        self.room_frames = 0
        if name in self.entered_rooms:
            return
        self.entered_rooms.add(name)
        self._spawn_room(name)
        self._narrate_room(name)

    def _spawn_room(self, name: str) -> None:
        start, end = self._room_span(name)
        for kind, path in ENEMY_CLASSES.items():
            for spot in LEVEL.of(kind):
                if start <= spot.tile_x < end:
                    self.enemies.append(_load(path)(self, spot.x, spot.feet_y))

    def _narrate_room(self, name: str) -> None:
        # Izleyen (docs/korku.md 5.2). Ilk gorulus. Vana odasinin uzak ucu - oyuncu vanayla ugrasirken
        # arka planda duruyor ve donunce hala orada.
        if name == "vana_odasi":
            self.spawn_watcher(55, 13, retreats=True)
        if name == "esik":
            self._voice("line.ch05_echo_enter", "line.ch05_ardo_enter")
        elif name == "vana_odasi":
            self._voice("line.ch05_echo_valve", "line.ch05_ardo_valve")
        elif name == "alt_gecit":
            # Kalkanli'yi **gormeden once** tanitiyoruz: yeni bir siluet
            # bir de aciklamasiz gelirse oyuncu once olur, sonra anlar.
            self._voice("line.ch05_echo_guard", "line.ch05_ardo_guard")

    def _voice(self, echo_key: str, ardo_key: str) -> None:
        """Yanki konusur, Yanki yoksa oynanan karakter (Bolum 3/4 deseni)."""
        if self.has_echo:
            self.say(Line("echo", echo_key))
        else:
            self.say(Line(self.character, ardo_key))

    # --- Dongu --------------------------------------------------------------
    def update_scene(self) -> None:
        self.frames += 1
        self.room_frames += 1
        room = self._room_at(self.player.body.center_x)
        if room != self.room:
            self._enter_room(room)

        if self.valve_frames > 0:
            self.valve_frames -= 1
        self._update_valves()
        self._update_sluice()
        self._update_sighting()
        self._update_chests()
        self._check_exit()

    # --- Kalachev: ILK GORUS ------------------------------------------------
    def _update_sighting(self) -> None:
        """B5: ilk karsilasma, kisa konusma ve cikintidaki gercek dovus.

        ## Iki sart: su yukselmis VE oyuncu yakin

        Yalnizca suya bakan ilk surum olayi ekran DISINDA oynatiyordu -
        oyuncu sutun 34'te, Kalachev 55'te, kamera yarim genisligi 15
        tile. Olculdu ve ekran goruntusuyle goruldu.

        Ikinci sart bunu kapatiyor: oyuncu cikintiya 13 tile
        yaklasinca basliyor. Ve o yolculuk zaten **zorunlu** - yuksek
        vana (57, 5) cikintinin ustunde, yani oyuncu suyu yukseltip
        oraya yuzmek durumunda.

        Sahnenin sekli boylece kendiliginden dogru oluyor:
        su yukseliyor -> oyuncu vanaya dogru yuzuyor -> karsida,
        cikintinin ustunde biri uc yaratigi biciyor -> suya atlayip
        kayboluyor -> oyuncu vardiginda cikinti bos.

        Ayrica belgenin "suya atlayip kayboluyor" cumlesi ancak su
        VARKEN dogru olabilir: bolum kuru basliyor (`WATER_LOW`). Kuru
        bir odada suya atlamak bir hata olurdu.

        Dovus **cikintinin ustunde** geciyor (bkz. `SIGHTING_ROW`):
        orasi su yukselirken 320 kare kuru kaliyor, sonra ortuluyor.
        Yani adam once biciyor, sonra su onu aliyor. Zemine
        konuldugunda suru bogularak oluyordu ve "hepsini kesiyor"
        yalan oluyordu - olculdu.

        Arda'nin 18.09.2026 istegiyle ilk goruse sinematik eklendi.
        Konusurken sahne yigini suyu ve dovusu durdurur; donuste ayni
        suru ve Kalachev devam eder. Rey'e adini Ardo B6'da soyler.
        """
        if self.sighting_done:
            return
        # `WATER_HIGH` daha KUCUK bir y: yukari cikmak sayinin dusmesi.
        # Yani "yukselmeye basladi" = seviye `WATER_LOW`un altina indi.
        if self.water.level > WATER_LOW - SIGHTING_WATER_DROP:
            return
        # Ve oyuncu **gorecek kadar yakin** olmali.
        distance = abs(self.player.body.center_x
                       - SIGHTING_COLUMN * TILE_SIZE)
        if distance > SIGHTING_NEAR_TILES * TILE_SIZE:
            return
        self.sighting_done = True

        feet_y = (SIGHTING_ROW + 1) * TILE_SIZE
        ally = self.summon_kalachev(
            SIGHTING_COLUMN * TILE_SIZE + TILE_SIZE * 0.5, feet_y,
            stay=SIGHTING_STAY)
        if ally is None:
            return
        # **Kesecegi suru.** Kalachev'in AI'i en yakin dusmani seciyor;
        # onu bir suruye birakmak yeterli, koreografi gerekmiyor.
        from src.entities.enemies.shambler import Shambler
        for offset in SIGHTING_PACK_OFFSETS:
            enemy = Shambler(self, (SIGHTING_COLUMN + offset) * TILE_SIZE,
                             feet_y)
            self.enemies.append(enemy)
            self.sighting_pack.append(enemy)

    def on_kalachev_arrived(self, ally) -> None:
        """Ilk gorusu oynat; tamamlanmis konusma kayittan tekrar etmez."""
        self.camera.linger(SIGHTING_LINGER)
        self.game.play_sound("swing_heavy")
        data = self.save_data
        if self._sighting_intro_pending or (
                data is not None and data.flags.get(SIGHTING_INTRO_FLAG)):
            return
        from src.scenes.kalachev_cinematics import KalachevCinematic
        from src.systems.save import write_save

        self._sighting_intro_pending = True

        def complete() -> None:
            self._sighting_intro_pending = False
            if data is not None:
                data.flags[SIGHTING_INTRO_FLAG] = True
                write_save(data)

        # `_resuming` tek basina atlama sebebi degil: eski kayitlarda
        # bu yeni sahne henuz gorulmedi. Karari tamamlanma bayragi verir.
        self.scenes.push(KalachevCinematic, character=self.character,
                         beat="sighting", on_complete=complete)

    # --- Kalkanli -----------------------------------------------------------
    def on_shield_block(self, enemy) -> None:
        """Kalkan ilk kez blokladi - **ipucu tam burada** veriliyor.

        Odaya girerken degil, oyuncu **kendi elleriyle** duvara toslayinca:
        onceden soylenen bir ipucu bilgi, tam o anda soylenen bir ipucu
        cevaptir. Yankı'nin ucuncu goz rolu de bu - oyuncunun goremedigini
        gosteriyor (Arda, 24.08.2026).

        Bir kez. Tekrarlanan ipucu ogut olur.
        """
        super().on_shield_block(enemy)
        if self.shield_hinted:
            return
        self.shield_hinted = True
        self._voice("line.ch05_echo_block", "line.ch05_ardo_block")

    # --- Vana ---------------------------------------------------------------
    def _valve_positions(self) -> tuple[tuple[float, float], ...]:
        return tuple(
            (tile[0] * TILE_SIZE + TILE_SIZE * 0.5,
             (tile[1] + 1) * TILE_SIZE)
            for tile in (VALVE_LOW_TILE, VALVE_HIGH_TILE))

    def _valve_near(self) -> int:
        """Oyuncunun yanindaki vananin indeksi, yoksa -1."""
        for index, (vx, vy) in enumerate(self._valve_positions()):
            if (abs(self.player.body.center_x - vx) <= VALVE_REACH
                    and abs(self.player.body.bottom - vy) <= TILE_SIZE * 2):
                return index
        return -1

    def _update_valves(self) -> None:
        if self.valve_frames > 0:
            return
        index = self._valve_near()
        if index >= 0:
            vx, vy = self._valve_positions()[index]
            self.prompts.offer("valve", vx, vy - TILE_SIZE - 4,
                               verb_key="prompt.turn")
        if index < 0 or not self.game.input.pressed(Action.INTERACT):
            return
        self.water.toggle()
        self.valve_frames = VALVE_COOLDOWN
        self.valves_turned += 1
        vx, vy = self._valve_positions()[index]
        self.juice.explosion(vx, vy - 8, ImpactWeight.NORMAL)
        self.particles.burst(vx, vy - 8, 10, path="echo", speed=(0.4, 1.4))
        self.game.play_sound("rift_open")
        if self.valves_turned == 1:
            self.show_toast(t("chapter05.valve_turned"), frames=170)

    # --- Savak --------------------------------------------------------------
    def _update_sluice(self) -> None:
        """Su yuksekken kapak KAPALI, cekilince ACIK.

        Samandirali savak: mekanik bir sebep. "Kapi suyun altinda kaliyor"
        demek bogulma sistemi gerektirirdi - oyunda yok.
        """
        should_open = self.water.level > SLUICE_CLOSE_LEVEL
        if should_open == self.sluice_open:
            return
        self.sluice_open = should_open
        self._apply_sluice(should_open)
        self.game.play_sound("rift_close" if not should_open else "rift_open")
        x = SLUICE_TILE_COLUMN * TILE_SIZE
        self.juice.explosion(x, self.player.body.center_y, ImpactWeight.NORMAL)

    def _apply_sluice(self, opened: bool) -> None:
        tile = EMPTY if opened else SOLID
        for row in SLUICE_ROWS:
            self.tilemap.set_tile(SLUICE_TILE_COLUMN, row, tile)

    # --- Sandik ve cikis ----------------------------------------------------
    def _update_chests(self) -> None:
        for chest in self.chests:
            chest.update()
            if chest.opened or not chest.rect.colliderect(self.player.body.rect):
                continue
            chest.open()
            self.award_gold(chest.gold)
            self.secret_found = True
            self.show_toast(t("chapter05.chest_found", count=chest.gold),
                            frames=180)

    def _check_exit(self) -> None:
        exit_at = LEVEL.first("exit")
        if self.finished or exit_at is None:
            return
        if self.player.body.center_x < exit_at.x - 8:
            return
        self.finished = True
        self._end_chapter()

    def _end_chapter(self) -> None:
        self.game.play_sound("chapter_end")
        result = ChapterResult(
            chapter_key="chapter.waters",
            frames=self.frames,
            best_combo=self.player.combo.best,
            gold=self.earned_gold,
            secrets_found=1 if self.secret_found else 0,
            secrets_total=SECRETS_TOTAL,
        )
        data = self.save_data
        if data is not None:
            data.chapter = 5
            data.chapter_name = "chapter.waters"
            secret_ledger.record(data, 5, result.secrets_found)
        # Bolum 6'ya baglaniyor: ozet ekrani kapaninca oradan devam.
        character = self.character

        def _continue() -> None:
            from src.scenes.chapter06 import Chapter06Scene
            self.scenes.set_root(Chapter06Scene, character=character)

        self.scenes.push(ChapterEndScene, result=result,
                         save_data=self.save_data,
                         on_continue=_continue)

    # --- Cizim --------------------------------------------------------------
    def draw_background(self, surface: pygame.Surface, offset) -> None:
        cave_backdrop.draw(surface, offset, self.game.frame, self.depth,
                           chapter=5)

    def draw_foreground(self, surface: pygame.Surface, offset) -> None:
        self._draw_valves(surface, offset)
        for chest in self.chests:
            chest.draw(surface, offset, self.game.frame)

    def _draw_valves(self, surface: pygame.Surface, offset) -> None:
        """Vana: duvara gomulu bir carkin dort kolu.

        Yakindayken parliyor - "burada bir sey var" bilgisi ipucu
        metninden ONCE gelmeli.
        """
        ox, oy = offset
        near = self._valve_near()
        for index, (vx, vy) in enumerate(self._valve_positions()):
            x = int(vx) - ox
            y = int(vy) - oy - 9
            if x < -16 or x > INTERNAL_WIDTH + 16:
                continue
            active = index == near
            spin = self.frames * (0.09 if self.water.moving else 0.02)
            # "brass" bir ZINCIR adi, palet rengi degil - dogru renk adi
            # "gold". (Zincir adi != renk adi; DEVIR 6'daki tuzak.)
            tone = palette.color("gold" if active else "ember_light")
            pygame.draw.circle(surface, palette.color("ink"), (x, y), 7)
            pygame.draw.circle(surface, palette.color("earth"), (x, y), 6, 2)
            pygame.draw.arc(surface, tone, (x - 6, y - 6, 12, 12), .9, 3.2)
            surface.fill(palette.color("stone_darkest"), (x - 4, y - 4, 9, 9))
            for arm in range(4):
                angle = spin + arm * math.pi / 2
                ex = x + int(round(math.cos(angle) * 4))
                ey = y + int(round(math.sin(angle) * 4))
                pygame.draw.line(surface, tone, (x, y), (ex, ey))
            surface.fill(tone, (x - 1, y - 1, 3, 3))
            surface.set_at((x - 1, y - 1), palette.color("gold"))
