"""Animasyon oynatici ve sprite onbellegi.

Iki oynatma kipi var, ikisi de gerekli:

  * **Zamanla surulen** (bosta, kosu, dusme): her sanat karesi sabit sayida
    oyun karesi durur - 8 FPS hissi.
  * **Ilerlemeyle surulen** (saldirilar): kare, saldirinin kendi kare
    butcesindeki (`4/3/8`) ilerleme oranindan secilir. Animasyon dovus
    zamanlamasini asla kaydiramaz - kare hassasiyeti dovusun kalbidir.

Sprite'lar **bir kez** uretilir ve onbellege alinir; her karede yeniden
uretmek kare butcesini yer (CLAUDE.md 4).
"""
from __future__ import annotations

import pygame

from src.art import palette, skins, sprite_override
from src.art.animation import (
    CHARACTERS, ENEMY_NAMES, SWAY_BIASES, SWAY_NEUTRAL, build_animation,
    build_sprite_set, has_cloth, pose_table,
)
from src.art.forge import flip_h, silhouette, squash_surface, tint
from src.art.spritegen import CharSpec
from src.config import (ARDO_MOVE_MULTIPLIER, LAND_SWAY_FRAMES, NPC_SWAY_TARGET,
                        PLAYER_GROUND_ACCEL, PLAYER_RUN_SPEED, REY_MOVE_MULTIPLIER)

# Bosta/kosu gibi donguselerde her sanat karesi kac oyun karesi durur.
DEFAULT_HOLD_FRAMES = 7
HOLD_OVERRIDES: dict[str, int] = {
    "fall": 6,
    "death": 8,
    # Gecis kareleri kisa: uc kare x uc oyun karesi = 9 kare (~0.15 sn).
    # Varsayilan 7'de tutulsalardi inis ve donus agir cekim gorunurdu.
    "land": 3,
    "turn": 3,
    "brake": 3,
}
# **Zamanla surulen durumlarin TOPLAM suresi** (oyun karesi). Poz sayisi
# 25.09.2026'da artti (akici animasyon); bekleme bu sureden turetiliyor ki
# dongunun temposu ve dusmanlarin savurusu eskisiyle AYNI kalsin:
#   bosta 6x9=54, kosu 8x5=40, saldiri 5x7=35, hasar/kacinma 2x7=14.
# Poz sayisi degisse de sure degismiyor - kare kare ayni zaman, daha cok poz.
DURATIONS: dict[str, int] = {
    "idle": 54,
    "run": 40,
    "attack1": 35,
    "attack2": 35,
    "attack3": 35,
    "hurt": 14,
    "dodge": 14,
    "jump": 16,
}


def hold_for(state: str, count: int) -> float:
    """Bu durumda bir pozun kac oyun karesi durdugu (kesirli olabilir)."""
    total = DURATIONS.get(state)
    if total is not None and count > 0:
        return total / count
    return float(HOLD_OVERRIDES.get(state, DEFAULT_HOLD_FRAMES))

# Onbellek anahtari (ad, sallanma_indeksi, sprite_golgesi). Kumasi olmayan karakterler
# yalnizca notr varyanti alir - varyant uretmek bos maliyet olurdu.
_sprite_cache: dict[tuple[str, int, bool], dict[str, list[pygame.Surface]]] = {}

# Jet ve Kalachev yalnızca hareket ve bekleme için ek yüzey tutar.
NPC_SWAY = frozenset({"jet", "jet_unarmed", "kalachev"})
SWAY_CHARACTERS: frozenset[str] = frozenset({
    "rey", "rey_armed", "ardo", "ardo_armed", *NPC_SWAY,
})
_flipped_cache: dict[int, pygame.Surface] = {}
_silhouette_cache: dict[tuple[int, palette.RGB], pygame.Surface] = {}
_tint_cache: dict[tuple, pygame.Surface] = {}


def sway_levels(name: str) -> int:
    """Bu karakterin kac sallanma varyanti var? Kumasi yoksa 1."""
    spec = CHARACTERS.get(name)
    if spec is None or name not in SWAY_CHARACTERS or not has_cloth(spec):
        return 1
    # AI seridi kumasi karenin icinde ciziyor: sallanma varyantlari ayni
    # AI karelerine donerdi - prosedurel seti bes kez uretmek bos maliyet.
    if sprite_override.has_strips(name):
        return 1
    return len(SWAY_BIASES)


def sprite_set(name: str, sway: int = SWAY_NEUTRAL, *, shadow: bool = True
               ) -> dict[str, list[pygame.Surface]]:
    """Karakterin tum animasyonlari - ilk cagirmada uretilir, sonra onbellek."""
    if sway_levels(name) == 1:
        sway = SWAY_NEUTRAL
    key = (name, sway, shadow)
    cached = _sprite_cache.get(key)
    if cached is None:
        spec: CharSpec = CHARACTERS[name]
        if name in NPC_SWAY and sway != SWAY_NEUTRAL:
            cached = sprite_set(name, shadow=shadow).copy()
            for state in ("idle", "run"):
                cached[state] = build_animation(spec, state, SWAY_BIASES[sway],
                                                shadow=shadow)
        else:
            cached = build_sprite_set(spec, SWAY_BIASES[sway], shadow=shadow)
        cached = _with_strips(name, spec, cached, sway, shadow)
        _sprite_cache[key] = cached
    return cached


def _with_strips(name: str, spec: CharSpec, frames: dict[str, list[pygame.Surface]],
                 sway: int, shadow: bool) -> dict[str, list[pygame.Surface]]:
    """AI seridi olan durumlari degistir (`sprite_override`). Yoksa ayni set."""
    if not sprite_override.has_strips(name):
        return frames
    source = None
    if shadow and frames.get("idle"):
        bare = build_animation(spec, "idle", SWAY_BIASES[sway], shadow=False)[0]
        source = (frames["idle"][0], bare)
    return sprite_override.apply(name, frames, source, timed=frozenset(DURATIONS))


def _prepare_atlas(name: str, levels: int) -> None:
    """İlk adımda veya ilk dönüşte toplu üretim olmasın."""
    if (name not in ENEMY_NAMES and not name.startswith(("rey", "ardo"))
            and name not in NPC_SWAY):
        return
    for sway in range(levels):
        if name not in ("jet", "jet_unarmed"):
            sprite_set(name, sway, shadow=False)
        if levels > 1:
            sprite_set(name, sway)


def clear_cache() -> None:
    """Palet ya da rig degistiginde cagrilir."""
    _sprite_cache.clear()
    _flipped_cache.clear()
    _silhouette_cache.clear()
    _tint_cache.clear()


def _flipped(surface: pygame.Surface) -> pygame.Surface:
    key = id(surface)
    cached = _flipped_cache.get(key)
    if cached is None:
        cached = flip_h(surface)
        _flipped_cache[key] = cached
    return cached


def _silhouetted(surface: pygame.Surface,
                 colour: palette.RGB) -> pygame.Surface:
    key = (id(surface), colour)
    cached = _silhouette_cache.get(key)
    if cached is None:
        cached = silhouette(surface, colour)
        if len(_silhouette_cache) > 512:
            _silhouette_cache.clear()
        _silhouette_cache[key] = cached
    return cached


def _tinted(surface: pygame.Surface, colour: palette.RGB,
            strength: float) -> pygame.Surface:
    """Renge dogru **karistirir** - siluet korunur.

    `_silhouetted` sprite'i tek renge duzlestirir; iki karelik vurus flasi
    icin dogru, kalici bir durum icin degil. Az canli dusman o yolla
    ciziliyordu ve omrunun geri kalaninda sekilsiz bir bloga donuyordu -
    "durumu renkle anlat" kurali siluet okunurlugunu yemeyecek.
    """
    key = (id(surface), colour, round(strength, 2))
    cached = _tint_cache.get(key)
    if cached is None:
        if colour in (palette.role("enemy_tell"), palette.color("danger_bright")):
            # Karışım ara renk üretir. Hazırlıkta konturu ve koyu bölgeleri
            # koruyup paletin iki tehlike tonuyla nabız ver.
            cached = silhouette(surface, colour)
            pixels = pygame.surfarray.pixels3d(cached)
            source = pygame.surfarray.array3d(surface)
            pixels[(source == palette.outline()).all(axis=2)] = palette.outline()
            pixels[(source == palette.color("ink_soft")).all(axis=2)] = palette.color("blood")
            del pixels
        else:
            cached = tint(surface, colour, strength)
        if len(_tint_cache) > 512:
            _tint_cache.clear()
        _tint_cache[key] = cached
    return cached


class Animator:
    """Bir karakterin animasyon durumunu surer."""

    def __init__(self, character: str) -> None:
        self.character = character
        self.levels = sway_levels(character)
        # Sallanma yayı: hedefi GECIKMELI takip eder. Ikincil hareketin
        # tamami bu gecikmede - anlik takip etseydi pelerin govdeye
        # yapisik olurdu ve hicbir sey kazanmazdik. Duran karakterde
        # hedef 0'a duser ama yay asar (overshoot) ve pelerin one
        # savrulur: durusun "agirligi" buradan okunuyor.
        self.sway_value = 0.0        # -1..+1 surekli
        self.sway_velocity = 0.0
        self.sway_index = SWAY_NEUTRAL
        self._landing = 0
        self._speed = 0.0
        self._accelerating = False
        self._starting = False
        _prepare_atlas(character, self.levels)
        self.frames = sprite_set(character, self.sway_index)
        # Gorunus (`skins.py`) ayarlardan oyun ortasinda degisebilir:
        # sayac farkliysa kareler yeniden istenir.
        self._skin_generation = skins.generation
        self.state = "idle"
        self.index = 0
        self.hold = 0
        self.finished = False
        # Kare bekleme carpani: 1.0 normal. Sessiz yuruyuste kosu dongusu
        # yavasliyor - yavas kayan govde tam hizda kosuyor gibi gorunmesin.
        self.hold_scale = 1.0

    def play(self, state: str, restart: bool = False) -> None:
        if state not in self.frames:
            return
        if state == self.state and not restart:
            return
        self._starting = (state == "run" and self.state == "idle"
                          and "run_start" in self.frames and self._accelerating
                          and self.hold_scale == 1.0)
        if state == "land" and self.levels > 1:
            self._landing = LAND_SWAY_FRAMES
        self.state = state
        self.index = 0
        self.hold = 0
        self.finished = False

    def _sync_skin(self) -> None:
        """Gorunus degistiyse kareleri yeni setten al (tek tamsayi karsilastirmasi)."""
        if self._skin_generation == skins.generation:
            return
        self._skin_generation = skins.generation
        self.levels = sway_levels(self.character)
        if self.sway_index >= self.levels:
            self.sway_index = SWAY_NEUTRAL
        _prepare_atlas(self.character, self.levels)
        self.frames = sprite_set(self.character, self.sway_index)

    def update(self) -> None:
        """Zamanla surulen kip - bir oyun karesi ilerlet."""
        self._sync_skin()
        if self.character in NPC_SWAY:
            self.update_sway(NPC_SWAY_TARGET if self.state == "run" else 0.0)
        sequence = self.frames.get(self.state)
        if not sequence:
            return
        _, _, looping = pose_table(self.character)[self.state]
        if self.finished and not looping:
            return

        self.hold += 1
        limit = hold_for(self.state, len(sequence)) * self.hold_scale
        if self.hold < limit:
            return
        # Kesirli bekleme: kalan birikiyor - 35 karelik saldiri 8 pozla
        # yine 35 karede biter, 40'ta degil.
        self.hold -= limit
        self.index += 1
        if self.index >= len(sequence):
            if looping:
                self.index = 0
            else:
                self.index = len(sequence) - 1
                self.finished = True

    def _track_start(self, target: float) -> None:
        """Hız, temel koşu hızına bölünmüş olarak gelir."""
        top = (ARDO_MOVE_MULTIPLIER if self.character.startswith("ardo")
               else REY_MOVE_MULTIPLIER)
        # İlk ivme adımında oyuncu hâlâ idle. İki karakterde de ilk
        # görülen koşu karesi sıfırıncı pozdan başlasın.
        step = PLAYER_GROUND_ACCEL / PLAYER_RUN_SPEED
        speed = (target - step) / (top - step)
        self._accelerating = self._speed < speed < 1.0
        self._speed = max(0.0, speed)
        if not self._accelerating:
            self._starting = False

    def update_sway(self, target: float) -> None:
        """Sallanmayi bir yay gibi hedefe yaklastirir.

        `target` -1..+1: **arkaya dogru** ne kadar savruluyor. Genelde
        yatay hizdan turetiliyor (bkz. `player_anim.update_animation`).

        Kritik sayilar: sertlik dusuk (0.14) ki gecikme hissedilsin,
        sonumleme 0.80 ki durusta bir kez asip geri gelsin. Sonumlemeyi
        1.0'a yaklastirmak sonsuz salinim, 0.5'e cekmek gecikmesiz
        takip demek - ikisi de ikincil hareketi oldururdu.
        """
        if "run_start" in self.frames:
            self._track_start(target)
        if self.levels <= 1:
            return
        if self._landing:
            # Ayaklar durduktan sonra uçlar bir süre daha yukarı gider.
            if self.state == "land":
                target = 1.0
                self._landing -= 1
            else:
                self._landing = 0
        target = max(-1.0, min(1.0, target))
        self.sway_velocity += (target - self.sway_value) * 0.14
        self.sway_velocity *= 0.80
        self.sway_value += self.sway_velocity

        # Surekli degeri ayrik varyanta cevir. Histerezis (0.34/0.26)
        # sinirdaki bir degerin iki varyant arasinda titremesini onler -
        # tek esik olsaydi karakter kosarken pelerin carpardi.
        index = self.sway_index
        if self.sway_value > 0.34:
            index = 2
        elif self.sway_value < -0.34:
            index = 0
        elif abs(self.sway_value) < 0.26:
            index = SWAY_NEUTRAL
        if index != self.sway_index:
            self.sway_index = index
            self.frames = sprite_set(self.character, index)

    def set_progress(self, ratio: float) -> None:
        """Ilerlemeyle surulen kip - saldirilar icin.

        `ratio` saldirinin kendi kare butcesindeki konumu (0..1).
        """
        self._sync_skin()
        sequence = self.frames.get(self.state)
        if not sequence:
            return
        ratio = max(0.0, min(1.0, ratio))
        self.index = min(len(sequence) - 1, int(ratio * len(sequence)))
        self.hold = 0

    @property
    def visible_pose(self) -> tuple[str, int]:
        """Koşu saati ilk adımın arkasında da ilerler."""
        if self._starting and self.hold_scale == 1.0:
            count = len(self.frames["run_start"])
            return "run_start", min(count - 1, int(self._speed * count))
        return self.state, self.index

    @property
    def image(self) -> pygame.Surface | None:
        state, index = self.visible_pose
        sequence = self.frames.get(state)
        if not sequence:
            return None
        return sequence[min(index, len(sequence) - 1)]

    def render(self, facing: int, *, flash: bool = False,
               squash: tuple[float, float] = (1.0, 1.0),
               silhouette_mode: bool = False,
               tint_colour: palette.RGB | None = None,
               tint_strength: float = 1.0,
               alpha: int = 255, shadow: bool = True,
               pose: tuple[str, int] | None = None,
               gild: bool = False) -> pygame.Surface | None:
        """Cizime hazir yuzey: yon, flas, deformasyon ve siluet uygulanmis.

        `gild`: bitirici vurus - karedeki savurma izi pirince (`gild.py`).
        Aynalama ve deformasyondan ONCE: boyanmis kare de sabit bir
        onbellek nesnesi kalsin.
        """
        self._sync_skin()
        state, index = pose or self.visible_pose
        atlas = self.frames if shadow else sprite_set(self.character, self.sway_index,
                                                     shadow=False)
        sequence = atlas.get(state)
        if not sequence:
            return None
        image = sequence[min(index, len(sequence) - 1)]
        if gild:
            from src.art.gild import gilded
            image = gilded(image)
        if facing < 0:
            image = _flipped(image)

        if silhouette_mode:
            image = _silhouetted(image, palette.color("stone_light"))
        elif flash:
            image = _silhouetted(image, palette.role("hit_flash"))
        elif tint_colour is not None:
            # strength 1.0 = tam duzlestirme (eski davranis), altinda
            # karistirma: renk okunur ama siluet kaybolmaz.
            if tint_strength >= 1.0:
                image = _silhouetted(image, tint_colour)
            else:
                image = _tinted(image, tint_colour, tint_strength)

        image = squash_surface(image, squash)

        if alpha < 255:
            image = image.copy()
            image.set_alpha(alpha)
        return image
