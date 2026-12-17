"""Kare bazli hitbox ve hasar cozumu.

**Merkezi kural: kimse dogrudan kimseye hasar vermez.** Saldiran taraf kisa
omurlu bir `Hitbox` yaratir; `HitboxManager` her kare hedeflerle kesistirir.

Getirileri:
  * Bir saldiri ayni hedefe iki kez vuramaz (`already_hit` kumesi)
  * Vurus geri bildirimi tek yerde toplanir - her varlik kendi efektini uydurmaz
  * Parry, zirh, zayif nokta gibi kurallar tek cozum noktasinda yasar

Carpisma **alt-dikdortgen** ile yapilir: hitbox sprite'tan kucuktur. Hem hizli
hem oyuncu lehine affedici (docs/derinlestirme.md 8.2). Piksel-mukemmel
carpisma yapilmaz.
"""
from __future__ import annotations

import math
from dataclasses import dataclass, field
from enum import Flag, auto

import pygame


class Team(Flag):
    """Kimin kime vurabilecegi. Bayrak - bir hitbox birden fazla takimi vurabilir."""

    NONE = 0
    PLAYER = auto()
    ENEMY = auto()
    BREAKABLE = auto()
    ALL = PLAYER | ENEMY | BREAKABLE


@dataclass
class Hitbox:
    """Belirli karelerde aktif olan bir hasar hacmi."""

    rect: pygame.Rect
    damage: int
    owner: object
    targets: Team

    knockback: float = 1.6              # piksel / kare
    knockback_up: float = 0.9
    active_frames: int = 3
    poise_damage: int = 1               # Sendeleme icin
    is_finisher: bool = False
    is_counter: bool = False            # Karsi vurus - farkli flas rengi
    pierce: bool = False                # Vurdugu hedefte yok olmasin mi
    follow: object = None               # Sahibini takip etsin mi
    offset: tuple[int, int] = (0, 0)
    # **Mermi.** Sifirdan farkliysa kutu her karede bu kadar
    # kayiyor. `follow` ile birlikte kullanilmaz: biri sahibine
    # yapisik, oteki serbest.
    #
    # Okcu icin eklendi (`docs/gdd.md` 7: *"uzaktan bozar"*). Ayri bir
    # `Projectile` sinifi yazmak yerine: bir ok zaten "belirli
    # karelerde aktif bir hasar hacmi", yani tam olarak bir hitbox.
    # Tek eksigi hareketti.
    velocity: tuple[float, float] = (0.0, 0.0)
    # Duvara girince yok olsun mu. `HitboxManager` tilemap'i biliyorsa
    # uyguluyor; bilmiyorsa alan sessizce yok sayiliyor.
    stop_on_solid: bool = False
    # **Yercekimi** - mermi yay cizsin diye. Bomba icin eklendi
    # (`src/systems/consumables.py`): ok duz ucuyor (0.0), bomba
    # atiliyor. Ayri bir "firlatilan nesne" sinifi yazmak yerine tek
    # alan: bir bomba zaten hareket eden bir hasar hacmi, tek eksigi
    # dusmesiydi.
    gravity: float = 0.0
    # Kutu tukenince cagriliyor - **bombanin patlamasi bu.** Carpma
    # ani degil TUKENME ani, cunku bomba duvara carpinca da yere
    # dusunce de patlamali; ikisi de burada bitiyor.
    on_expire: object = None
    # **Gorunum.** Bos ise kutu gorunmez (yakin dovus savurusu - onu
    # sprite ve iz anlatiyor). Dolu ise `src/art/projectiles.py` o adla
    # ciziyor: "arrow", "enemy_arrow", "bomb", "keys", "chain_lash".
    #
    # 23.09.2026'ya kadar hareketli kutularin HICBIRI cizilmiyordu:
    # oyuncunun oku ve bombasi, Okcu'nun oku, Zindanci'nin anahtarlari
    # yalnizca hata ayiklama katmaninda kirmizi bir cerceveydi. Oyuncu
    # kacinmasi gereken oku goremiyordu.
    visual: str = ""

    frames_alive: int = 0
    already_hit: set = field(default_factory=set)
    # Kacinmanin dokunulmazligiyla ICINDEN gecilen hedefler. Bir kez
    # bildirilir (Yanki Ani, 11.12.2026) - `already_hit`ten ayri, cunku
    # siyirmak vurulmak degil.
    grazed: set = field(default_factory=set)
    expired: bool = False
    # Mermi hareketinin kesir birikimi - bkz. `update`.
    _drift_x: float = 0.0
    _drift_y: float = 0.0

    def update(self) -> None:
        self.frames_alive += 1
        if self.frames_alive >= self.active_frames:
            self.expired = True
        vx, vy = self.velocity
        if self.gravity:
            vy += self.gravity
            self.velocity = (vx, vy)
        if vx or vy:
            # Konum **tam sayiya yuvarlanmadan** birikiyor olsaydi
            # `pygame.Rect` her karede tabana yuvarlar ve yavas bir
            # mermi hic ilerlemezdi. Birikim ayri tutuluyor.
            self._drift_x += vx
            self._drift_y += vy
            step_x, self._drift_x = divmod_signed(self._drift_x)
            step_y, self._drift_y = divmod_signed(self._drift_y)
            self.rect.x += step_x
            self.rect.y += step_y
        if self.follow is not None:
            body = getattr(self.follow, "body", None)
            if body is not None:
                facing = getattr(self.follow, "facing", 1)
                self.rect.centerx = int(body.center_x + self.offset[0] * facing)
                self.rect.centery = int(body.center_y + self.offset[1])

    def direction_to(self, target_x: float, target_y: float) -> tuple[float, float]:
        """Hitbox merkezinden hedefe birim yon - sarsinti ve geri itme icin."""
        dx = target_x - self.rect.centerx
        dy = target_y - self.rect.centery
        if abs(dx) < 0.5 and abs(dy) < 0.5:
            facing = getattr(self.owner, "facing", 1)
            return (float(facing), 0.0)
        return (dx, dy)


def divmod_signed(value: float) -> tuple[int, float]:
    """Tam kismi ve kalani ayirir - negatif degerlerde de dogru.

    `int()` sifira dogru yuvarliyor, yani -0.6 icin 0 veriyor ve sola
    giden bir mermi asla ilerlemiyor. `math.floor` ile ayirmak iki
    yonde de tutarli.
    """
    step = math.floor(value)
    return int(step), value - step


@dataclass
class DamageResult:
    hit: bool = False
    killed: bool = False
    staggered: bool = False
    blocked: bool = False
    amount: int = 0
    # Pusu (yetenek agaci, IZ dali): arkadan / fark etmemis dusmana
    # vuruldu. Sahne bunu okuyup farkli bir geri bildirim veriyor.
    ambush: bool = False


class HitboxManager:
    """Aktif hitbox'lari tutar ve her kare cozer."""

    def __init__(self, on_hit=None, on_graze=None) -> None:
        self.boxes: list[Hitbox] = []
        # Mermilerin duvarda olmesi icin. Sahne kuruyor; `None` ise
        # `stop_on_solid` sessizce calismiyor (dovus test odasi gibi
        # tilemap'siz baglamlar).
        self.tilemap = None
        # Sahne bunu saglar; vurus degdiginde game feel'i tetikler.
        self._on_hit = on_hit
        # Kacinma bir vurusu YUTTU (kutu dokunulmaz hedefle kesisti).
        # Sahne True donerse kutu o hedef icin harcanir - kacinilan vurus
        # dokunulmazlik bitince ayni hedefi yakalayamaz.
        self._on_graze = on_graze

    def clear(self) -> None:
        self.boxes.clear()

    def spawn(self, box: Hitbox) -> Hitbox:
        self.boxes.append(box)
        return box

    def update(self, targets_by_team: dict[Team, list]) -> None:
        """Her hitbox'i ilerletir ve hedeflerle kesistirir."""
        for box in self.boxes:
            box.update()
            if (box.stop_on_solid and self.tilemap is not None
                    and self.tilemap.solid_overlap(box.rect)):
                box.expired = True
                continue
            for team, entities in targets_by_team.items():
                if not (box.targets & team):
                    continue
                self._resolve_against(box, entities)
                if box.expired and not box.pierce:
                    break
        # **Tukenen kutunun kancasi burada cagriliyor**, `Hitbox.update`
        # icinde degil: kutu duvara carparak da, hedefe degerek de, suresi
        # dolarak da tukenebiliyor ve ucu de bu satira geliyor. Kancayi
        # uc ayri yere koymak birini unutmak demekti.
        for box in self.boxes:
            if box.expired and box.on_expire is not None:
                hook, box.on_expire = box.on_expire, None
                hook(box)
        self.boxes = [b for b in self.boxes if not b.expired]

    def _resolve_against(self, box: Hitbox, entities: list) -> None:
        for entity in entities:
            # Sahibi kendi hitbox'indan hasar almaz. Yakin dovuste kutu zaten
            # onde acildigi icin bu hic sorun olmuyordu; **radyal patlamada**
            # oluyor: kutu patlayanin uzerinde duruyor, ilk hedef kendisi
            # cikiyor ve `pierce=False` ise kutu orada tukeniyor - patlama
            # kimseye ulasmiyor.
            if entity is box.owner:
                continue
            if entity in box.already_hit:
                continue
            if not _is_hittable(entity):
                self._graze(box, entity)
                continue
            if not box.rect.colliderect(entity.hurtbox):
                continue

            box.already_hit.add(entity)
            direction = box.direction_to(entity.body.center_x, entity.body.center_y)
            result = entity.take_damage(box, direction)

            if result.hit and self._on_hit is not None:
                self._on_hit(box, entity, result, direction)
            if not box.pierce:
                box.expired = True
                return

    def _graze(self, box: Hitbox, entity) -> None:
        """Dokunulmaz hedef KACINIRKEN kutunun icindeyse - bir kez bildir.

        Yalniz kacinmanin dokunulmazligi sayilir; vurulduktan sonraki
        dokunulmazlik (iframes) bir beceri degil, odul almamali.
        """
        if self._on_graze is None or entity in box.grazed:
            return
        dodge = getattr(entity, "dodge", None)
        if dodge is None or not getattr(dodge, "invulnerable", False):
            return
        if getattr(entity, "dead", False):
            return
        if not box.rect.colliderect(entity.hurtbox):
            return
        box.grazed.add(entity)
        if self._on_graze(box, entity):
            box.already_hit.add(entity)

    @property
    def active_count(self) -> int:
        return len(self.boxes)


def _is_hittable(entity) -> bool:
    return not getattr(entity, "dead", False) \
        and not getattr(entity, "invulnerable", False)


def melee_rect(body, facing: int, reach: int, height: int,
               forward: int = 2) -> pygame.Rect:
    """Yakin dovus hitbox'i: govdenin onunde, yone gore aynalanmis."""
    x = body.center_x + (forward if facing > 0 else -forward - reach)
    y = body.center_y - height * 0.5
    return pygame.Rect(int(x), int(y), reach, height)
