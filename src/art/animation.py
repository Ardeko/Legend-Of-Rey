"""Animasyon pozlari ve karakter kutuphanesi.

Bir animasyon, **poz ureten bir fonksiyondur**: `t` (0..1) alir, `Pose` doner.
Kare listesi bu fonksiyonun orneklenmesiyle olusur. Elle kare cizmek yerine
matematikle uretmek, yeni bir karakterin tum animasyonlarini bedava yapar.

Hiz: dongusel hareketler (bosta, kosu, dusus) zamanla surulur ve kendi
tempolarinda kalir. **Hizli eylemler** - saldiri, kacinma, ziplama, hasar -
ilerlemeyle surulur: kare, eylemin kendi kare butcesindeki konumundan
seciliyor. Onlara daha cok poz vermek zamanlamayi DEGISTIRMIYOR, yalnizca
akicilastiriyor.

## 8 FPS kurali neden gevsedi (Arda, 25.09.2026)

*"8 fps kuralini oyunu bozmadan dikkatlice gecebilirsin, akici ve guzel
gozuken animasyonlar yap."* Olculen: kacinma 18 karelik bir eylemi iki
pozla anlatiyordu, ziplama tek pozdu, hasar iki. Simdi kacinma 8, ziplama 4,
hasar 5, saldirilar 8 poz; bosta 8, kosu 10.

**Zaman bozulmuyor:** zamanla surulen bir durumun TOPLAM suresi eskisiyle
ayni (`animator.DURATIONS`). Dusmanlar saldiri ve hasari zamanla
oynatiyor; kare sayisi artip bekleme ayni kalsaydi dusmanin savurusu
vurusundan geri kalirdi.
"""
from __future__ import annotations

import math
from dataclasses import replace

import pygame

from src.art.spritegen import CharSpec, Pose, draw_humanoid
from src.config import (ENEMY_IDLE_POSES, ENEMY_TELL_POSES, ENEMY_WALK_POSES,
                        RUN_START_POSES)

TAU = math.tau

# Her sanat karesi kac oyun karesi durur (8 FPS hissi) - zamanla surulen
# durumlarin varsayilani. Hizli eylemler ilerlemeyle surulur (yukari bkz.).
FRAMES_PER_ART_FRAME = 7


def _mix(a: float, b: float, k: float) -> float:
    return a + (b - a) * k


def _ease(k: float) -> float:
    """Yumusak gecis (smoothstep): anahtar pozlar arasinda hiz 0'dan baslar,
    0'da biter - pozlar birbirine "carpmiyor", akiyor."""
    k = max(0.0, min(1.0, k))
    return k * k * (3.0 - 2.0 * k)


def _blend(a: Pose, b: Pose, k: float) -> Pose:
    """Iki anahtar poz arasinda ara poz. Silah eli `a`dan."""
    k = _ease(k)
    return Pose(
        dx=_mix(a.dx, b.dx, k), dy=_mix(a.dy, b.dy, k),
        lean=_mix(a.lean, b.lean, k),
        head_dx=_mix(a.head_dx, b.head_dx, k),
        head_dy=_mix(a.head_dy, b.head_dy, k),
        squash=_mix(a.squash, b.squash, k),
        leg_back=(_mix(a.leg_back[0], b.leg_back[0], k),
                  _mix(a.leg_back[1], b.leg_back[1], k)),
        leg_front=(_mix(a.leg_front[0], b.leg_front[0], k),
                   _mix(a.leg_front[1], b.leg_front[1], k)),
        arm_back=(_mix(a.arm_back[0], b.arm_back[0], k),
                  _mix(a.arm_back[1], b.arm_back[1], k)),
        arm_front=(_mix(a.arm_front[0], b.arm_front[0], k),
                   _mix(a.arm_front[1], b.arm_front[1], k)),
        weapon_angle=_mix(a.weapon_angle, b.weapon_angle, k),
        weapon_hand=a.weapon_hand,
        cape_sway=_mix(a.cape_sway, b.cape_sway, k),
    )


def _keyframes(keys: tuple[tuple[float, Pose], ...], t: float) -> Pose:
    """(zaman, poz) anahtarlari arasinda `t` anindaki poz."""
    if t <= keys[0][0]:
        return keys[0][1]
    for (t0, a), (t1, b) in zip(keys, keys[1:]):
        if t <= t1:
            return _blend(a, b, (t - t0) / max(1e-6, t1 - t0))
    return keys[-1][1]


# --- Poz ureticileri --------------------------------------------------------
def _idle(t: float) -> Pose:
    """Nefes alma: kucuk dikey salinim, kollarin gecikmeli takibi."""
    breath = math.sin(t * TAU)
    return Pose(
        dy=-0.5 + breath * 0.5,
        squash=1.0 + breath * 0.02,
        head_dy=breath * 0.3,
        leg_back=(math.pi / 2 + 0.10, 0.05),
        leg_front=(math.pi / 2 - 0.08, 0.05),
        arm_back=(math.pi / 2 + 0.18, 0.22 + breath * 0.05),
        arm_front=(math.pi / 2 - 0.14, 0.20 - breath * 0.05),
        weapon_angle=math.pi / 2 + 0.35,
        cape_sway=breath * 0.4,
    )


def _run(t: float) -> Pose:
    """Kosu dongusu.

    Bacaklar zit fazda; govde adim basina bir kez ziplar, bu yuzden dikey
    salinim iki kat frekansta. Bu detay olmadan kosu "kayiyor" gibi gorunur.
    """
    angle = t * TAU
    bob = abs(math.sin(angle)) * 1.4
    return Pose(
        dy=-bob,
        lean=0.55,
        head_dx=0.6,
        head_dy=bob * 0.2,
        leg_front=(math.pi / 2 + math.sin(angle) * 0.85,
                   max(0.0, math.cos(angle)) * 0.75),
        leg_back=(math.pi / 2 + math.sin(angle + math.pi) * 0.85,
                  max(0.0, math.cos(angle + math.pi)) * 0.75),
        arm_front=(math.pi / 2 + math.sin(angle + math.pi) * 0.75, 0.55),
        arm_back=(math.pi / 2 + math.sin(angle) * 0.75, 0.55),
        weapon_angle=math.pi / 2 + 0.6,
        cape_sway=1.2 + math.sin(angle) * 0.4,
    )


def _run_start(t: float) -> Pose:
    """Tabanı yükle, arkadaki ayakla it, ilk açık adıma bağlan."""
    return _keyframes((
        (0.0, Pose(
            lean=0.28, head_dx=0.6, squash=0.94,
            leg_front=(1.30, 0.44), leg_back=(1.65, 0.14),
            arm_front=(1.04, 0.34), arm_back=(1.72, 0.25),
            weapon_angle=2.64, cape_sway=-0.25)),
        (0.45, Pose(
            lean=0.98, head_dx=2.2, squash=0.88,
            leg_front=(1.90, 0.30), leg_back=(1.08, 0.72),
            arm_front=(0.45, 0.52), arm_back=(2.18, 0.44),
            weapon_angle=2.86, cape_sway=0.12)),
        (1.0, replace(_run(0.17), lean=0.76, head_dx=1.6, weapon_angle=2.58)),
    ), t)


def _pivot(t: float) -> Pose:
    """Yön değiştiği karede ağırlık iki ayağın arasında, kumaş eski yönde."""
    return Pose(
        squash=0.91, head_dx=0.35, leg_back=(1.82, 0.24),
        leg_front=(1.01, 0.54), arm_front=(0.79, 0.32),
        arm_back=(2.16, 0.42), weapon_angle=2.78, cape_sway=-1.2)


def _enemy_idle(t: float) -> Pose:
    """Göğüs yükselirken baş ve bilekler farklı fazda takip eder."""
    a = TAU * t
    breath, lag = math.sin(a), math.sin(a - math.pi / 3)
    return Pose(
        lean=0.13 * lag, squash=0.95 + 0.035 * breath,
        head_dx=0.55 * lag, head_dy=0.38 * math.cos(a),
        leg_back=(1.73, 0.10), leg_front=(1.28, 0.28),
        arm_back=(1.89 + 0.13 * lag, 0.16),
        arm_front=(0.95 - 0.13 * breath, 0.30 + 0.12 * lag),
        weapon_angle=2.87 + 0.08 * lag, cape_sway=0.42 * lag)


def _walk(t: float) -> Pose:
    """Düşman adımı. Destek ayağı alçakta kalır, öteki diz öne katlanır."""
    a = TAU * t
    stride, lift = math.sin(a), math.cos(a)
    swing = math.sin(a - math.pi / 6)
    return Pose(
        dy=0.82 * stride ** 2, lean=0.30 + 0.09 * swing,
        head_dx=0.65 + 0.4 * swing, head_dy=0.35 * math.sin(2 * a),
        squash=0.97,
        leg_front=(1.51 + 0.49 * stride - 0.32 * max(0, lift), 0.12 + 0.80 * max(0, lift)),
        leg_back=(1.51 - 0.49 * stride - 0.32 * max(0, -lift), 0.12 + 0.80 * max(0, -lift)),
        arm_front=(1.03 - 0.51 * swing, 0.32),
        arm_back=(1.70 + 0.52 * swing, 0.30),
        weapon_angle=2.91 + 0.13 * swing, cape_sway=0.68 + 0.32 * swing)


def _tell(t: float) -> Pose:
    """Ön kolu geri çekip kaldır, son anda ağırlığı öne ver."""
    load = math.sin(t * math.pi / 2)
    release = _ease((t - 0.70) / 0.30)
    return Pose(
        lean=-0.22 - 0.64 * load + 0.39 * release,
        head_dx=-1.6 * load + 0.82 * release, squash=0.95 - 0.09 * load,
        leg_back=(1.83, 0.28), leg_front=(1.06, 0.57),
        arm_back=(1.04 - 0.66 * t, 0.26),
        arm_front=(2.57 + 1.56 * load, 0.20 + 0.38 * t),
        weapon_angle=3.04 + 0.27 * t, cape_sway=-0.65 * load + 0.4 * release)


def _guard_idle(t: float) -> Pose:
    """Hazırlığa girerken eldeki uzun parçanın yönü birden ters dönmesin."""
    wave = math.sin(TAU * t)
    return replace(_enemy_idle(t), arm_front=(1.06 - 0.10 * wave, 0.22),
                   weapon_angle=0.22 + 0.05 * wave)


def _guard_walk(t: float) -> Pose:
    wave = math.sin(TAU * t)
    return replace(_walk(t), arm_front=(1.22 - 0.20 * wave, 0.22),
                   weapon_angle=0.16 + 0.07 * wave)


def _aim(t: float) -> Pose:
    """Mızrak ucu yükselirken arka el gövdeye yaklaşır."""
    return replace(_tell(t), arm_front=(1.12 - 0.28 * t, 0.14),
                   arm_back=(0.45 + 1.60 * t, -0.62 - t),
                   weapon_angle=0.28 * (1.0 - t))


def _draw_bow(t: float) -> Pose:
    """Yayı omuz hizasına kaldırırken kiriş eli çeneye gelir."""
    return replace(_aim(t), arm_front=(0.65 - 0.80 * t, 0.14),
                   arm_back=(0.58 + 1.95 * t, -0.95 - 1.50 * t))


# Ziplama: kalkis -> yukselis -> tepe. Oyuncuda DIKEY HIZLA suruluyor
# (`player_anim`): t=0 ayak yerden kesildigi an, t=1 tepe noktasi.
_JUMP_KEYS: tuple[tuple[float, Pose], ...] = (
    (0.0, Pose(                           # kalkis: govde gerilir, kollar savrulur
        dy=-1.4, lean=0.15, squash=1.10,
        leg_front=(math.pi / 2 + 0.12, 0.05),
        leg_back=(math.pi / 2 + 0.30, 0.10),
        arm_front=(math.pi / 2 - 1.55, 0.20),
        arm_back=(math.pi / 2 - 1.20, 0.25),
        weapon_angle=math.pi / 2 + 1.1,
        cape_sway=0.8)),
    (0.5, Pose(                           # yukselis: on diz yukarida
        dy=-1.0, lean=0.3, squash=1.06,
        leg_front=(math.pi / 2 - 0.55, 0.85),
        leg_back=(math.pi / 2 + 0.30, 0.35),
        arm_front=(math.pi / 2 - 0.95, 0.25),
        arm_back=(math.pi / 2 - 0.55, 0.30),
        weapon_angle=math.pi / 2 + 0.9,
        cape_sway=1.8)),
    (1.0, Pose(                           # tepe: dizler toplanir, kollar acilir
        dy=-0.8, lean=0.12, squash=1.0,
        leg_front=(math.pi / 2 - 0.40, 0.95),
        leg_back=(math.pi / 2 + 0.05, 0.85),
        arm_front=(math.pi / 2 - 0.60, 0.35),
        arm_back=(math.pi / 2 - 0.25, 0.35),
        weapon_angle=math.pi / 2 + 1.0,
        cape_sway=2.2)),
)


def _jump(t: float) -> Pose:
    return _keyframes(_JUMP_KEYS, t)


def _fall(t: float) -> Pose:
    flap = math.sin(t * TAU) * 0.15
    return Pose(
        lean=-0.2, squash=1.04,
        leg_front=(math.pi / 2 + 0.30 + flap, 0.30),
        leg_back=(math.pi / 2 - 0.15, 0.55),
        arm_front=(math.pi / 2 - 1.25 + flap, 0.35),
        arm_back=(math.pi / 2 - 1.05 - flap, 0.40),
        weapon_angle=math.pi / 2 + 1.1,
        cape_sway=2.2,
    )


# Kacinma: itis -> atilis -> toparlanma. Eskiden iki sabit pozdu; 18
# karelik bir eylem "isinlaniyor" gibi okunuyordu. Ilerlemeyle surulur
# (`player_anim`), yani 6/18'lik baglayici zamanlama aynen duruyor.
_DODGE_LUNGE = Pose(
    dy=-1.0, lean=1.5, squash=0.92, head_dx=1.5,
    leg_front=(math.pi / 2 + 0.95, 0.25),
    leg_back=(math.pi / 2 - 0.75, 0.95),
    arm_front=(math.pi / 2 + 1.15, 0.15),
    arm_back=(math.pi / 2 - 1.15, 0.25),
    weapon_angle=0.15,
    cape_sway=3.2,
)
_DODGE_KEYS: tuple[tuple[float, Pose], ...] = (
    (0.0, Pose(                           # itis: comelip one yuklenir
        dy=1.2, lean=0.9, squash=0.86, head_dx=0.8,
        leg_front=(math.pi / 2 - 0.30, 0.65),
        leg_back=(math.pi / 2 + 0.45, 0.25),
        arm_front=(math.pi / 2 + 0.60, 0.35),
        arm_back=(math.pi / 2 - 0.50, 0.30),
        weapon_angle=0.4,
        cape_sway=1.8)),
    (0.18, _DODGE_LUNGE),                 # atilis: govde yere paralel
    (0.58, replace(_DODGE_LUNGE, dy=-0.6, cape_sway=3.4)),
    (1.0, Pose(                           # toparlanma: ayaklar govdenin altinda
        dy=0.2, lean=0.35, squash=1.0, head_dx=0.3,
        leg_front=(math.pi / 2 + 0.25, 0.35),
        leg_back=(math.pi / 2 - 0.20, 0.40),
        arm_front=(math.pi / 2 + 0.20, 0.25),
        arm_back=(math.pi / 2 - 0.25, 0.25),
        weapon_angle=math.pi / 2 + 0.5,
        cape_sway=1.6)),
)


def _dodge(t: float) -> Pose:
    return _keyframes(_DODGE_KEYS, t)


# Hasar: darbe -> savrulma -> toparlanma. Oyuncuda hasar suresiyle suruluyor.
_HURT_KEYS: tuple[tuple[float, Pose], ...] = (
    (0.0, Pose(                           # darbe: sikisma, kollar korunmaya
        dy=0.4, lean=-0.5, head_dx=-0.6, squash=0.92,
        leg_front=(math.pi / 2 - 0.15, 0.40),
        leg_back=(math.pi / 2 + 0.25, 0.35),
        arm_front=(math.pi / 2 - 1.25, 0.65),
        arm_back=(math.pi / 2 - 0.95, 0.60),
        weapon_angle=math.pi / 2 + 1.4,
        cape_sway=-0.6)),
    (0.3, Pose(                           # savrulma: govde geri, kafa geride
        dy=-0.8, lean=-1.3, head_dx=-1.4, head_dy=-0.5, squash=1.05,
        leg_front=(math.pi / 2 - 0.35, 0.45),
        leg_back=(math.pi / 2 + 0.55, 0.30),
        arm_front=(math.pi / 2 - 1.7, 0.5),
        arm_back=(math.pi / 2 - 1.3, 0.6),
        weapon_angle=math.pi + 0.5,
        cape_sway=-2.0)),
    (1.0, Pose(                           # toparlanma: ayaga geri oturur
        dy=0.0, lean=-0.25, head_dx=-0.3, squash=0.98,
        leg_front=(math.pi / 2 - 0.12, 0.20),
        leg_back=(math.pi / 2 + 0.15, 0.20),
        arm_front=(math.pi / 2 - 0.35, 0.30),
        arm_back=(math.pi / 2 + 0.10, 0.30),
        weapon_angle=math.pi / 2 + 0.6,
        cape_sway=-0.4)),
)


def _hurt(t: float) -> Pose:
    return _keyframes(_HURT_KEYS, t)


def _death(t: float) -> Pose:
    """Yere yigilma: govde basiklasir, kafa one duser."""
    return Pose(
        dy=t * 5.0, squash=max(0.18, 1.0 - t * 0.85), lean=-1.2 * t,
        head_dx=-2.5 * t, head_dy=1.5 * t,
        leg_front=(math.pi / 2 + 1.2 * t, 0.9 * t),
        leg_back=(math.pi / 2 - 1.0 * t, 1.1 * t),
        arm_front=(math.pi / 2 - 1.9 * t, 0.3),
        arm_back=(math.pi / 2 + 1.6 * t, 0.3),
        weapon_angle=math.pi / 2 + 1.6 * t,
        cape_sway=-1.0,
    )


def _attack_swing(t: float) -> Pose:
    """Yatay savurma - zincirin 1. vurusu. Geriden yukle, hizli gec."""
    if t < 0.35:
        k = t / 0.35
        angle = -2.5 + k * 0.4
        lean = -0.6 * k
    else:
        k = (t - 0.35) / 0.65
        angle = -2.1 + k * 3.2
        lean = 0.4 + k * 0.9
    return Pose(
        dy=-0.5, lean=lean, head_dx=lean * 0.8,
        leg_front=(math.pi / 2 - 0.25, 0.35),
        leg_back=(math.pi / 2 + 0.45, 0.30),
        arm_front=(angle, 0.15),
        arm_back=(math.pi / 2 + 0.5, 0.5),
        weapon_angle=angle - 0.25,
        weapon_hand="front",
        cape_sway=lean,
    )


def _attack_overhead(t: float) -> Pose:
    """Tepeden indirme - zincirin 2. vurusu."""
    if t < 0.35:
        k = t / 0.35
        angle = -math.pi / 2 - k * 0.9
        lean = -0.5 * k
    else:
        k = (t - 0.35) / 0.65
        angle = -math.pi / 2 - 0.9 + k * 2.6
        lean = 0.3 + k * 1.0
    return Pose(
        dy=-0.8 + (0.6 if t > 0.4 else 0.0), lean=lean,
        leg_front=(math.pi / 2 - 0.35, 0.45),
        leg_back=(math.pi / 2 + 0.55, 0.35),
        arm_front=(angle, 0.1),
        arm_back=(angle + 0.4, 0.3),
        weapon_angle=angle,
        weapon_hand="both",
        cape_sway=lean * 1.2,
    )


def _attack_thrust(t: float) -> Pose:
    """Sapla - bitirici. Ileri atilma ile."""
    if t < 0.4:
        k = t / 0.4
        reach = -2.0 * k
        lean = -0.4 * k
    else:
        k = (t - 0.4) / 0.6
        reach = -2.0 + k * 6.0
        lean = 0.2 + k * 1.3
    return Pose(
        dx=reach * 0.35, dy=-0.6, lean=lean,
        leg_front=(math.pi / 2 + 0.55, 0.15),
        leg_back=(math.pi / 2 - 0.45, 0.85),
        arm_front=(0.05, 0.0),
        arm_back=(math.pi / 2 + 0.6, 0.6),
        weapon_angle=0.0,
        weapon_hand="front",
        cape_sway=lean * 1.4,
    )


def _ardo_attack_rise(t: float) -> Pose:
    """Alcak muhafazadan yukari capraz - Ardo'nun 1. vurusu.

    Rey yatay savurur; Ardo kilici kalcadan omza ceker. Ayni kare
    butcesi, baska bir siluet.
    """
    if t < 0.35:
        k = t / 0.35
        angle = 1.15 - k * 0.55
        lean = -0.35 * k
        dip = 0.8 * k
    else:
        k = (t - 0.35) / 0.65
        angle = 0.60 - k * 3.15
        lean = -0.35 + k * 1.45
        dip = 0.8 - k * 1.4
    return Pose(
        dy=dip, lean=lean, head_dx=lean * 0.55, squash=1.0 + 0.06 * (1.0 - t),
        leg_front=(math.pi / 2 + 0.55, 0.55),
        leg_back=(math.pi / 2 - 0.40, 0.70),
        arm_front=(angle, 0.20),
        arm_back=(angle + 0.85, 0.35),
        weapon_angle=angle + 0.35,
        weapon_hand="front",
        cape_sway=lean * 0.8,
    )


def _ardo_attack_cleave(t: float) -> Pose:
    """Iki elli yatay bicis - Ardo'nun 2. vurusu.

    Rey tepeden indirir; Ardo govdeyi cevirip yatay tarar.
    """
    if t < 0.35:
        k = t / 0.35
        angle = -0.35 - k * 1.1
        lean = -0.85 * k
    else:
        k = (t - 0.35) / 0.65
        angle = -1.45 + k * 3.4
        lean = -0.85 + k * 2.0
    return Pose(
        dy=-0.2, lean=lean, head_dx=lean * 0.7,
        leg_front=(math.pi / 2 - 0.15, 0.40),
        leg_back=(math.pi / 2 + 0.70, 0.25),
        arm_front=(angle - 0.15, 0.08),
        arm_back=(angle + 0.55, 0.12),
        weapon_angle=angle,
        weapon_hand="both",
        cape_sway=lean * 1.5,
    )


def _ardo_attack_crash(t: float) -> Pose:
    """Iki elli asagi ezme - Ardo'nun bitiricisi.

    Rey ileri saplar; Ardo ayagini eker ve ustten cokertir. `dx`
    neredeyse yok - ayni hitbox, baska bir agirlik.
    """
    if t < 0.40:
        k = t / 0.40
        angle = -math.pi / 2 - 1.15 * k
        lean = -0.7 * k
        lift = -1.4 * k
    else:
        k = (t - 0.40) / 0.60
        angle = -math.pi / 2 - 1.15 + k * 3.4
        lean = -0.7 + k * 1.8
        lift = -1.4 + k * 2.2
    return Pose(
        dx=0.15, dy=lift, lean=lean, squash=1.0 + 0.08 * max(0.0, t - 0.4),
        leg_front=(math.pi / 2 - 0.55, 0.90),
        leg_back=(math.pi / 2 + 0.35, 0.40),
        arm_front=(angle, 0.05),
        arm_back=(angle + 0.25, 0.12),
        weapon_angle=angle + 0.15,
        weapon_hand="both",
        cape_sway=lean * 1.3,
    )


def _land(t: float) -> Pose:
    """Inis - dizler bukulur, govde cokup toparlanir.

    Gecis karesi: `fall` ile `idle` arasindaki bosluk. Olmadiginda
    karakter havadan zemine ANINDA gecip hicbir agirlik hissettirmiyordu -
    inisin bedeli yalnizca squash'la anlatiliyordu, poz sabit kaliyordu.
    """
    # Ilk yaride cok, sonra hizla toparlanir: bir kavis degil, bir DARBE.
    dip = math.sin(min(1.0, t * 1.6) * math.pi) if t < 0.62 else 0.0
    return Pose(
        dy=dip * 2.4, squash=1.0 - dip * 0.22, lean=0.25 * dip,
        head_dy=dip * 1.2,
        leg_front=(math.pi / 2 - 0.30 * dip, 0.85 * dip),
        leg_back=(math.pi / 2 + 0.34 * dip, 0.80 * dip),
        arm_front=(math.pi / 2 - 0.55 * dip, 0.35),
        arm_back=(math.pi / 2 + 0.50 * dip, 0.30),
        weapon_angle=math.pi / 2 + 0.5,
        cape_sway=1.6 * (1.0 - dip),
    )


def _player_land(t: float) -> Pose:
    """İlk anda kumaş havada, çökerken alçalır, son pozda yay devralır."""
    return replace(_land(t), weapon_angle=2.74,
                   cape_sway=1.1 * (1.0 - t) - math.sin(math.pi * t))


# Uzanma - bir seye elini uzatmak (B3 "Mor": alevin soguk oldugunu
# anlamak). Sinematik pozu: oynanista kullanilmiyor, `StageActor` zamanla
# oynatiyor ve son pozda duruyor - el uzanmis kalir.
_REACH_KEYS: tuple[tuple[float, Pose], ...] = (
    (0.0, Pose(
        dy=-0.3, lean=0.05,
        leg_front=(math.pi / 2 - 0.08, 0.05),
        leg_back=(math.pi / 2 + 0.10, 0.05),
        arm_front=(math.pi / 2 - 0.20, 0.25),
        arm_back=(math.pi / 2 + 0.18, 0.22),
        weapon_angle=math.pi / 2 + 0.35,
        cape_sway=0.2)),
    (1.0, Pose(                           # kol omuz hizasinda, parmaklar alevde
        dy=-0.4, lean=0.35, head_dx=0.4,
        leg_front=(math.pi / 2 - 0.28, 0.25),
        leg_back=(math.pi / 2 + 0.22, 0.20),
        arm_front=(0.18, 0.04),
        arm_back=(math.pi / 2 + 0.30, 0.30),
        weapon_angle=math.pi / 2 + 0.5,
        cape_sway=0.5)),
)


def _reach(t: float) -> Pose:
    return _keyframes(_REACH_KEYS, t)


# Frenin ne kadari KAYIS (poz geride tutulur), gerisi toparlanma.
BRAKE_SKID_PART = 0.5


def _brake(t: float) -> Pose:
    """Fren - tam hizda kosarken durmak: on ayak yere cakilir, govde geri.

    Eskiden kosu bir karede bosta durusuna donuyordu ve hiz surtunmeyle
    eriyip giderken ayaklar hic kaymiyordu - "buz ustunde" gibi. Bu poz
    durusun AGIRLIGINI tasiyor.

    Iki evre (oyuncuda fren suresiyle surulur, `player_anim`): ilk yarida
    govde geride ve ON AYAK YERE CAKILI - kayis bu; ikinci yarida ayaga
    oturur. Ilk surum tek dogrusal bir donustu ve 9 karede bitiyordu,
    goz kaciriyordu (Arda 25.09.2026).
    """
    if t < BRAKE_SKID_PART:
        k = 1.0 - 0.15 * (t / BRAKE_SKID_PART)      # kayis: poz tutuluyor
    else:
        k = 0.85 * (1.0 - _ease((t - BRAKE_SKID_PART) / (1.0 - BRAKE_SKID_PART)))
    return Pose(
        dy=0.8 * k, lean=-0.85 * k, head_dx=-0.6 * k, squash=1.0 - 0.07 * k,
        leg_front=(math.pi / 2 - 0.60 * k, 0.08),
        leg_back=(math.pi / 2 + 0.40 * k, 0.60 * k),
        arm_front=(math.pi / 2 - 0.95 * k, 0.30),
        arm_back=(math.pi / 2 - 0.50 * k, 0.35),
        weapon_angle=math.pi / 2 + 0.7,
        cape_sway=-1.4 * k + 0.5 * (1.0 - k),   # kumas one savrulur, oturur
    )


def _turn(t: float) -> Pose:
    """Donus - hizli yon degistirirken ayak kaydirma (pivot).

    Kosarken yon degistirmek eskiden ANINDA aynalanmayla oluyordu:
    karakter tek karede ters donuyordu ve hareket "kayiyor" gibi
    okunuyordu. Bu poz o bir kareyi uc kareye yayiyor.
    """
    lean = -0.9 * (1.0 - t)          # once geri yaslanir, sonra duzelir
    return Pose(
        dy=-0.4, lean=lean, head_dx=lean * 1.1, squash=1.0 + 0.05 * (1.0 - t),
        leg_front=(math.pi / 2 + 0.55 * (1.0 - t), 0.20),
        leg_back=(math.pi / 2 - 0.45 * (1.0 - t), 0.55),
        arm_front=(math.pi / 2 - 0.75 * (1.0 - t), 0.30),
        arm_back=(math.pi / 2 + 0.65 * (1.0 - t), 0.35),
        weapon_angle=math.pi / 2 + 0.7,
        cape_sway=2.4 * (1.0 - t),        # pelerin donuse en gec uyar
    )


# Hizli eylemlerin poz sayisi. Saldirilar ILERLEMEYLE surulur (dovus kare
# butcesi degismez); 8 poz 15 karelik bir vurusa ~2 oyun karesinde bir
# yeni poz demek - zincirin yayi akiyor.
ATTACK_POSES = 8

# state -> (poz fonksiyonu, kare sayisi, dongusel mu)
ANIMATIONS: dict[str, tuple] = {
    "land": (_land, 3, False),
    "turn": (_turn, 3, False),
    "brake": (_brake, 5, False),
    "reach": (_reach, 4, False),
    "idle": (_idle, 8, True),
    "run": (_run, 10, True),
    "jump": (_jump, 4, False),
    "fall": (_fall, 4, True),
    "dodge": (_dodge, 8, False),
    "hurt": (_hurt, 5, False),
    "death": (_death, 6, False),
    "attack1": (_attack_swing, ATTACK_POSES, False),
    "attack2": (_attack_overhead, ATTACK_POSES, False),
    "attack3": (_attack_thrust, ATTACK_POSES, False),
}

# Ardo'nun vurusu Rey'inki degil: ayni zincir kareleri, baska siluet.
# Tablolar `pose_table` ile secilir; kare sayisi degismez (CLAUDE.md 7).
ARDO_ANIMATIONS: dict[str, tuple] = {
    **ANIMATIONS,
    "attack1": (_ardo_attack_rise, ATTACK_POSES, False),
    "attack2": (_ardo_attack_cleave, ATTACK_POSES, False),
    "attack3": (_ardo_attack_crash, ATTACK_POSES, False),
}

PLAYER_TRANSITIONS = {"land": (_player_land, ANIMATIONS["land"][1], False),
                      "run_start": (_run_start, RUN_START_POSES, False),
                      "pivot": (_pivot, 1, False)}
REY_POSES = {**ANIMATIONS, **PLAYER_TRANSITIONS}
ARDO_POSES = {**ARDO_ANIMATIONS, **PLAYER_TRANSITIONS}
ENEMY_POSES = {
    **ANIMATIONS,
    "idle": (_enemy_idle, ENEMY_IDLE_POSES, True),
    "run": (_walk, ENEMY_WALK_POSES, True),
    "tell": (_tell, ENEMY_TELL_POSES, False),
}
SPEARMAN_POSES = {
    **ENEMY_POSES,
    "idle": (_guard_idle, ENEMY_IDLE_POSES, True),
    "run": (_guard_walk, ENEMY_WALK_POSES, True),
    "tell": (_aim, ENEMY_TELL_POSES, False),
}
ARCHER_POSES = {**SPEARMAN_POSES, "tell": (_draw_bow, ENEMY_TELL_POSES, False)}


def pose_table(name: str) -> dict[str, tuple]:
    """Karaktere gore animasyon tablosu."""
    if name.startswith("ardo"):
        return ARDO_POSES
    if name.startswith("rey"):
        return REY_POSES
    if name == "archer":
        return ARCHER_POSES
    if name == "spearman":
        return SPEARMAN_POSES
    if name in ENEMY_NAMES:
        return ENEMY_POSES
    return ANIMATIONS


# --- Ikincil hareket: sallanma varyantlari ----------------------------------
# Pelerin/sac/etek gercek ikincil harekette govdeyi GERIDEN takip eder ve
# durunca one savrulur. Sprite'lar onceden uretilip onbelleklendigi icin
# bunu cizim aninda yapamayiz - o yuzden ayni animasyonu uc farkli
# sallanma yanliligiyla uretip calisma zamaninda GECIKMELI olarak
# seciyoruz (bkz. `Animator.sway`).
#
# Yanliligin isareti onemli: `draw_humanoid` pelerinin alt kenarini
# `-sway*3` ile ceker, yani POZITIF sallanma pelerini SOLA - saga bakan
# bir karakterde ARKAYA - atar. Trailing = pozitif.
SWAY_BIASES: tuple[float, ...] = (-1.2, 0.0, 1.8)
SWAY_NEUTRAL = 1                      # SWAY_BIASES icindeki notr indeks


def build_animation(spec: CharSpec, state: str,
                    sway_bias: float = 0.0, *,
                    shadow: bool = True) -> list[pygame.Surface]:
    """Bir durumun tum karelerini uretir (saga bakar halde)."""
    pose_fn, count, looping = pose_table(spec.name).get(state, ANIMATIONS["idle"])
    if state in ("idle", "run") and spec.name in ("jet", "jet_unarmed"):
        spec = replace(spec, long_hair=True, hair_length=5.0)
    frames: list[pygame.Surface] = []
    for index in range(count):
        # Donguseller [0,1) tarar (son kare ilkine esit olmasin);
        # tek seferlikler [0,1] tam araligi tarar.
        t = index / count if looping else index / max(1, count - 1)
        pose = pose_fn(t)
        if sway_bias:
            pose = replace(pose, cape_sway=pose.cape_sway + sway_bias)
        if spec.name == "kalachev" and state not in ("idle", "run"):
            pose = replace(pose, cape_sway=0.0)
        frames.append(draw_humanoid(spec, pose, shadow=shadow).resolve())
    return frames


def build_sprite_set(spec: CharSpec,
                     sway_bias: float = 0.0, *,
                     shadow: bool = True) -> dict[str, list[pygame.Surface]]:
    """Bir karakterin tum animasyonlari. Baslangicta bir kez uretilir."""
    return {state: build_animation(spec, state, sway_bias, shadow=shadow)
            for state in pose_table(spec.name)}


def has_cloth(spec: CharSpec) -> bool:
    """Sallanacak bir seyi var mi? Yoksa varyant uretmek bos maliyet."""
    return bool(spec.cape or spec.long_hair or spec.hem or spec.tail or spec.hood)


# --- Karakter kutuphanesi ---------------------------------------------------
# Rey - Yankisoyleyen. Esmer, uzun gur duz koyu kahve sacli.
# Sag kopruck kemiginin altinda geyik isareti.
# **Oranlar 29.08.2026'da elden gecirildi.** Olculdu: eski Rey 14x29
# piksel ciziliyordu ve kafasi 8 piksseldi - yani **3.5 kafa boyu**, ki bu
# literal olarak chibi orani (gercekci yetiskin 7-8, kahraman oyun
# karakteri 6-7). Arda: *"Karakterler cocuk gibi veya chibi gorunmesin.
# Daha olgun, karizmatik ve estetik yuz oranlari kullan."*
#
# Kafa kucultuldu (8 -> 7), govde ve bacaklar uzatildi: ~4.4 kafa boyu.
# Daha fazlasi mumkun DEGIL ve bu tahmin degil, olculdu: oyunun en dar
# gecidi 2 tile = 32 piksel (Bolum 1 ve 2). Sprite 32'yi gecerse karakter
# koridorlardan gecemez ve bes bolumun oda geometrisi + ziplama zarfi +
# `tools/reachability.py` dogrulamasi birden gecersiz olur.
#
# Yuzun gercek detayi bu yuzden **portrede** yasiyor
# (`src/art/portrait.py`, kafa 40 piksel).
REY_SPEC = CharSpec(
    name="rey",
    cell_width=48, cell_height=40, foot_y=34,
    head_radius=3.4, torso_height=8.2, torso_width=6.2,
    thigh=4.9, shin=4.9, upper_arm=4.3, fore_arm=4.1,
    limb_width=2.3, shoulder_width=5.6, brow_tilt=1, neck=1.0,
    skin="skin_tan", hair="hair_dark", cloth="cloth_blue",
    cloth_dark="shadow", armor="brass", accent="gore",
    long_hair=True, hair_length=11.0,
    hem=11.5, hem_length=6.0, tattoo=True, cape=True,
    weapon="none",          # Bolum 1'de silahsiz; kilic sonradan bulunuyor
)

# Kilicli Rey. Bolum 1'de Rey **silahsiz** basliyor; kilic zindanda
# bulunuyor (src/systems/abilities.py). Ayni iskeletten ciktigi icin
# degisim bedava - tek fark silah.
REY_ARMED_SPEC = replace(REY_SPEC, name="rey_armed", weapon="sword")

# Bolum 2 mini-boss odulu: Hancer ya da Balta (`docs/bolum-02.md`).
# Ayni iskelet, yalnizca silah sekli degisiyor - tutarlilik bedava,
# varyasyon ucuz (CLAUDE.md 6). Sayilar `config.DAGGER_CHAIN`/`AXE_CHAIN`.
#
# Bunlar bir ara `sprite_suffix="_armed"` ile kilicla AYNI gorunuyordu ve
# bu bilerek boyleydi ("sanat Gorev 9'da gelecek"). Ama silah secimi bir
# KARAR ekrani; secilen sey elde gorunmuyorsa karar geri bildirimsiz
# kaliyor. Tek satirlik `replace` ile cozuluyorsa ertelemenin anlami yok.
REY_DAGGER_SPEC = replace(REY_SPEC, name="rey_dagger", weapon="knife")
REY_AXE_SPEC = replace(REY_SPEC, name="rey_axe", weapon="axe")
# Karaktere ozel ve ortak silahlar (23.09.2026, `combat/weapons.py`).
REY_WHISPER_SPEC = replace(REY_SPEC, name="rey_whisper", weapon="whisper",
                           weapon_chain="arcane")
REY_SICKLE_SPEC = replace(REY_SPEC, name="rey_sickle", weapon="sickle")

# Ardo - yabanci. Daha agir, genis omuzlu, Yanki'si yok.
#
# **Kukulete kaldirildi (22.08.2026).** Onceki tasarim kapusonluydu; Arda
# iki kez geri bildirdi ("insana benzemiyor", sonra acikca "kafasindaki o
# sey yuzunden yaratiga benziyor - havali ve yakisikli bir karakter ciz
# demistim"). Kukulete + golge + kucuk piksel tuvalinde bir kapusonu hem
# "insan" hem "havali" okutmak bu boyutta guvenilir olmadi - yuz acikca
# gorunmeyince yakisiklilik da okunamiyor. Cozum: yuzu Rey'inki gibi
# tamamen acik birak, gri/gumus kisa sac ile ("deneyimli savasci" - Rey'in
# koyu uzun sacindan hem renk hem siluet olarak ayri).
#
# Siluet ayrimi hala bilincli, baska eksenlerden: Rey ince/uzun sacli/
# etegi acik; Ardo genis omuzlu/kisa sacli/etegi yok/omuz zirhli. Tek
# renge indirildiginde bile hangisinin kim oldugu anlasilmali
# (docs/asset-plani.md 4) - degisiklikten sonra siluet testiyle
# (tools/sprite_sheet.py --siluet) dogrulandi.
ARDO_SPEC = replace(
    REY_SPEC,
    name="ardo",
    # Ayni sema, agir varyant: genis omuz, kalin uzuv, kisa bacak. Arda:
    # *"Ardo daha guclu, genis omuzlu ve agir bir anatomiye sahip olsun."*
    # `brow_tilt=-1`: kas ic ucu ASAGIDA = catik ve ciddi (Rey'de +1).
    torso_height=8.2, torso_width=8.0, shoulder_width=8.0, limb_width=2.8,
    thigh=4.6, shin=4.6, brow_tilt=-1,   # Daha kisa bacak, daha agir durus
    # Arda'nin referans gorseli koyu/siyaha yakin sac gosteriyordu - "steel"
    # (gri/gumus) o gorsele uymuyordu, sadece Rey'den ayrisin diye
    # secilmisti. Siluet testi zaten renge degil SEKLE bakiyor (duz siyaha
    # indiriliyor) - saci koyulastirmak siluet ayrimini bozmuyor, genis
    # omuz/kisa sac/kurk yaka zaten yeterli.
    skin="skin_tan", hair="hair_dark", cloth="cloth_grey",
    # Arka bacak/kol "cloth_dark" ile bir basamak koyu cizilir. Varsayilan
    # "shadow" zinciri "abyss_dark" arka planla neredeyse ayni koyulukta -
    # Ardo'nun etegi olmadigi icin (Rey'in aksine) bacaklar dogrudan
    # gorunuyor ve arka bacak kayboluyordu ("tek bacakli" gibi okunuyordu).
    # "steel" zaten zirhinin tonu - ayni aile, ama secilebilir.
    cloth_dark="steel",
    armor="steel", accent="leather",
    long_hair=False, hair_length=0.0, hem=0.0, tattoo=False,
    hood=False, cape=True, shoulder_pads=True,
    # Kurklu omuzluk (Arda'nin istegi): "bone_pale" - acik/soluk gri,
    # koyu "steel" zirhtan siluette hemen ayrisir. Ayni tonda olsaydi
    # omuzluk zirhla birlesip kurk hissi kayboluyordu.
    shoulder_chain="bone_pale",
    weapon="none",
)

# Kilicli Ardo. Bolum 1'de o da silahsiz basliyor; kilici Jet veriyor.
# Ayni iskelet, tek fark silah - ve vurus pozlari `ARDO_ANIMATIONS`.
ARDO_ARMED_SPEC = replace(ARDO_SPEC, name="ardo_armed", weapon="sword")

# Ardo da ayni secimi yapiyor - Bolum 2 iki karakterle de oynanabiliyor.
ARDO_DAGGER_SPEC = replace(ARDO_SPEC, name="ardo_dagger", weapon="knife")
ARDO_AXE_SPEC = replace(ARDO_SPEC, name="ardo_axe", weapon="axe")
ARDO_SPEAR_SPEC = replace(ARDO_SPEC, name="ardo_spear", weapon="trackspear")
ARDO_SICKLE_SPEC = replace(ARDO_SPEC, name="ardo_sickle", weapon="sickle")

# --- Katman 1: Curuyenler (docs/gdd.md 7) -----------------------------------
# Ucu de ayni iskeletten cikiyor ama **oranlari bilincli olarak zit**.
# Bir donem ucu de ayni spec'i paylasiyordu ve yalnizca rengi degisiyordu;
# uc dusman tipi degil, uc renkli tek dusman gibi okunuyordu. Siluet testi
# (F4) bunun sinavi: tek renge indirildiginde hangisi oldugu anlasilmali.
#
#   Suruklenen  uzun sarkan kollar, one egik - "surukleniyor"
#   Tirmanan    kucuk govde, upuzun ince uzuvlar, genis omuz - boceksi
#   Sismek      kocaman yuvarlak govde, minik kafa, guduk uzuvlar - balon

# Suruklenen - combo hedef tahtasi. Yavas, tek saldiri.
# ============================================================================
# DUSMAN KADROSU - docs/gdd.md 7, uc katman
# ============================================================================
# Olculmus tasarim kurali (23.08.2026, prototiple kiyaslama):
#
#   1. **Her dusmanin siluetten disari tasan bir parcasi olmali.** Prototipin
#      dusmanlari okunurdu cunku hepsinde vardi (bicak, yay, boynuz,
#      kafatasi). Bizim ilk uc dusmanimizin ucunde de `weapon="none"` idi ve
#      hicbir cikinti yoktu - Arda'nin "karisik cizgilerden ibaret, hicbir
#      sey anlasilmiyor" geri bildiriminin birinci sebebi buydu.
#   2. **Kafa govdeden ACIK olmali.** Prototipte yesil surat/beyaz kafatasi
#      koyu govdenin uzerinde duruyordu; bizimkinde kafa govdeyle ayni
#      koyuluktaydi ve Suruklenen'in kafasi gorunmuyordu bile.
#   3. **Govde parlaklik araligi >= 0.40 olmali.** Olculdu: Tirmanan 0.153
#      (hair+cloth+cloth_dark UCU DE "shadow" idi), prototip iskelet 0.722.
#      Ayni renk sayisi, dort kat az kontrast.
#   4. **Boyut hiyerarsisi gorunur olmali.** Uc dusmanimiz da 40x36 idi;
#      prototipte 32'den 72'ye yayiliyordu. Tehdit seviyesi siluetten
#      okunmali, can barindan degil (CLAUDE.md 7: dusman can bari yok).
#
# `rot` zinciri artik YESIL (23.08.2026). Eskiden ['ink_soft','echo_dark',
# 'echo','echo_bright'] idi - yani camgobegi, cunku palette hic yesil yoktu.
# Dusmanlarin turkuaz gorunmesinin sebebi buydu. Arda +5 renk onayladi.

# --- KATMAN 1 · Curuyenler --------------------------------------------------
# *Soru: combo kurmayi ogren* - yavas, okunur, affedici.

# Suruklenen - combo hedef tahtasi. Yavas, tek saldiri.
SHAMBLER_SPEC = CharSpec(
    name="shambler",
    cell_width=40, cell_height=36, foot_y=31,
    # Kollar bacaklardan uzun: yerde surunuyormus gibi sarkiyor.
    # Bacaklar bir donem 3.4'tu ve siluet bacaksiz bir sutuna donuyordu -
    # govdeyi kisaltip bacagi uzatmak ikisini de cozdu.
    thigh=4.4, shin=4.4, upper_arm=5.0, fore_arm=5.2,
    head_radius=2.8, torso_height=5.6, torso_width=6.0,
    limb_width=2.5, shoulder_width=5.0,
    # Deri ve giysi **ayri zincir**: bir donem ikisi de "rot" idi ve dusman
    # tek duz kutle gibi okunuyordu. Curuyen et uzerinde kahverengi pacavra.
    skin="rot", hair="shadow", cloth="leather",
    cloth_dark="shadow", armor="rock", accent="rot",
    glow_eyes=150,
    weapon="none",
    claws=3.4,          # Silahsiz ama silueti kiran uzun pence
    hunch=1.2,          # Cokmus omuz - "surukleniyor" duruştan okunur
)

# Tirmanan - dikey farkindalik. Tavanda bekler, tepeden iner.
CLIMBER_SPEC = CharSpec(
    name="climber",
    cell_width=44, cell_height=34, foot_y=28,
    # Minik govde + upuzun ince uzuv + genis omuz = orumceksi siluet.
    head_radius=2.7, torso_height=4.4, torso_width=4.2,
    thigh=5.4, shin=5.6, upper_arm=5.2, fore_arm=5.4,
    limb_width=1.7, shoulder_width=6.6,
    # DUZELTME: hair/cloth/cloth_dark UCU DE "shadow" idi - govde parlaklik
    # araligi 0.153, yani neredeyse duz siyah. Ekranda kalan sey gercekten
    # "karisik cizgiler"di. Govde artik "rock" (orta ton), uzuvlar "rot"
    # (yesil), sadece en derin golge "shadow".
    skin="rot", hair="shadow", cloth="rock",
    cloth_dark="shadow", armor="steel", accent="arcane",
    pointed_ears=True,
    glow_eyes=215,               # Karanlikta once gozleri gorunur
    weapon="none",
    claws=4.2,          # Tavana tutunan uzun pence - asili haldeyken de okunur
)

# Izleyen - `docs/korku.md` 5.2. **Dusman degil.**
#
# Saldirmiyor, hasar vermiyor, ulasilamiyor. Odanin uzak ucunda durup
# bakiyor; yaklasirsan geri cekiliyor. B14'ten sonra artik cekilmiyor.
#
# Silueti hicbir dusmana BENZEMEMELI - tanidik bir siluet "dusman" diye
# okunur ve oyuncu dovus refleksine girer. Izleyen'in isi tam tersi:
# oyuncunun ne yapacagini bilememesi.
#
#     Suruklenen  cokuk ve genis     (hunch=1.2, torso_width=6.0)
#     Tirmanan    yatay ve orumceksi (shoulder_width=6.6)
#     IZLEYEN     dikey ve ince      - zindanin en dar seyi
#
# Kollari YOK denecek kadar ince ve kisa: saldirmayacagi siluetten
# okunmali. Silah yok, pence yok, diken yok - hicbir cikinti.
#
# Renk: govde en koyu iki zincir (`shadow`), gozler Yanki'nin moru.
# `glow_eyes` en yuksek degerde - karanlikta once gozler goruluyor ve
# oyuncu bakan seyin ne oldugunu ancak sonra anliyor.
WATCHER_SPEC = CharSpec(
    name="watcher",
    cell_width=34, cell_height=42, foot_y=37,
    # Uzun ve ince. Govde dar, bacaklar cok uzun: oran insani degil.
    head_radius=2.3, torso_height=6.6, torso_width=3.4,
    thigh=5.6, shin=5.8, upper_arm=2.6, fore_arm=2.4,
    limb_width=1.5, shoulder_width=3.2,
    neck=1.9,               # Uzun boyun - kafa govdeden ayri okunuyor
    skin="shadow", hair="shadow", cloth="shadow",
    cloth_dark="shadow", armor="shadow", accent="arcane",
    glow_eyes=255,          # En yuksek: karanlikta ONCE gozler gorunur
    eye_step=2,             # violet_bright - Yanki'nin rengi (korku.md 5.2)
    weapon="none",
    claws=0.0,              # Cikinti YOK - saldirmayacagi siluetten okunur
    hunch=0.0,              # Dimdik. Suruklenen'in tam karsiti.
)

# Sismek - konumlandirma. Yaklasir, siser, patlar.
BLOATED_SPEC = CharSpec(
    name="bloated",
    cell_width=44, cell_height=40, foot_y=34,
    # Govde genis ve yuvarlak, uzuvlar guduk: balon gibi okunsun.
    # 11 genislik denendi - yaratik degil kutu gibi gorunuyordu ve minik
    # kafa tamamen kayboluyordu.
    head_radius=2.8, torso_height=8.0, torso_width=12.0,
    thigh=3.0, shin=3.0, upper_arm=2.6, fore_arm=2.6,
    limb_width=3.0, shoulder_width=7.4,
    # Sisen kese kirmizi: tehlike rengiyle akraba, "patlayacak" okunur.
    skin="rot", hair="shadow", cloth="gore",
    cloth_dark="shadow", armor="leather", accent="torchlight",
    glow_eyes=120,
    weapon="none",
    spikes=3,           # Sirttan cikan kabarcik dikenleri - "sisiyor" okunur
)

# --- BOSS 1: Curumus Olan (Bolum 6) -----------------------------------------
# `docs/gdd.md` 8: dort buyuk boss, ilki B6'da - "Ardo'yla ilk beraber
# dovus". Katman 1'in (Curuyenler, B1-B6) **finali**, o yuzden uc dusmanin
# da izini tasiyor: Suruklenen'in cokuk durusu (`hunch`), Tirmanan'in
# penceleri (`claws`), Sismek'in sisik govdesi (genis `torso_width`).
#
# Mini-boss'lardan (Sismis Olan, Sonmus Olan) ayrilmasi SART: onlar
# "buyutulmus dusman", bu bir boss - `docs/gdd.md` 8 "kendi arenasi, kendi
# animasyon seti". Ayrimi uc cikinti tasiyor: sirt dikenleri, uzun
# penceler, kuyruk. Tek renge indirildiginde hicbir Katman 1 dusmaniyla
# karistirilmiyor.
ROTTED_ONE_SPEC = CharSpec(
    name="rotted_one",
    cell_width=64, cell_height=56, foot_y=48,
    head_radius=4.2, torso_height=12.0, torso_width=13.0,
    thigh=7.0, shin=7.0, upper_arm=7.5, fore_arm=7.0,
    limb_width=4.2, shoulder_width=13.0, neck=1.0,
    skin="rot", hair="rot", cloth="gore", cloth_dark="shadow",
    armor="bone_pale", accent="gore",
    weapon="none",
    claws=5.0, claw_chain="bone_pale",
    spikes=5, hunch=2.2, tail=9.0,
    glow_eyes=3, brow_tilt=-1,
)

# --- KATMAN 2 · Lanetli Muhafizlar ------------------------------------------
# *Soru: combo'yu KIRMAYI ogren.* Her biri combo'yu farkli bir yerinden
# keser: Kalkanli onden, Mizrakli mesafeden, Okcu uzaktan, Komutan
# kalabalikla. Hepsi zirhli/askeri - Curuyenler'in pacavrasindan bir
# bakista ayrilir.
#
# Goblin kanonu: CLAUDE.md "Goblin ayri dusman olarak eklenmiyor; Katman
# 2'nin Kalkanli'si goblin'in ruhuyla yapilacak" diyor. Kalkanli bu yuzden
# yesil derili + sivri kulakli - prototipin goblin'inin devami.

SHIELDBEARER_SPEC = CharSpec(          # Kalkanli
    name="shieldbearer",
    cell_width=44, cell_height=40, foot_y=34,
    head_radius=3.05, torso_height=6.6, torso_width=7.0,
    thigh=4.4, shin=4.4, upper_arm=4.0, fore_arm=4.0,
    limb_width=2.7, shoulder_width=6.6,
    skin="moss", hair="hair_dark", cloth="leather",
    cloth_dark="shadow", armor="steel", accent="brass",
    shoulder_pads=True, shoulder_chain="steel",
    pointed_ears=True,          # goblin ruhu
    weapon="knife", shield=True, shield_chain="steel",
)

SPEARMAN_SPEC = CharSpec(              # Mizrakli
    name="spearman",
    cell_width=56, cell_height=40, foot_y=34,   # Mizrak icin genis hucre
    head_radius=3.4, torso_height=6.4, torso_width=6.0,
    thigh=5.0, shin=5.0, upper_arm=4.2, fore_arm=4.2,
    limb_width=2.4, shoulder_width=5.8,
    skin="moss", hair="hair_dark", cloth="cloth_grey",
    cloth_dark="shadow", armor="steel", accent="brass",
    pointed_ears=True,
    weapon="spear",
    crest=2.4, crest_chain="gore",      # Kisa migfer tepeligi
)

ARCHER_SPEC = CharSpec(                # Okcu
    name="archer",
    cell_width=48, cell_height=40, foot_y=34,
    head_radius=3.15, torso_height=6.0, torso_width=5.6,
    thigh=4.6, shin=4.6, upper_arm=4.0, fore_arm=4.0,
    limb_width=2.2, shoulder_width=5.4,
    skin="moss", hair="hair_dark", cloth="moss",
    cloth_dark="shadow", armor="leather", accent="rot",
    pointed_ears=True, hood=True,
    weapon="bow",
)

COMMANDER_SPEC = CharSpec(             # Komutan
    name="commander",
    cell_width=52, cell_height=48, foot_y=41,   # Kadronun en uzunu
    # Geniş omuzlar ve sorguç korunur. Gölge dahil 32 piksele sığar.
    head_radius=3.2, torso_height=6.4, torso_width=8.0,
    thigh=4.6, shin=4.6, upper_arm=4.2, fore_arm=4.2,
    limb_width=3.0, shoulder_width=8.4,
    skin="moss", hair="hair_dark", cloth="cloth_grey",
    cloth_dark="shadow", armor="brass", accent="gore",
    shoulder_pads=True, shoulder_chain="brass", cape=True,
    pointed_ears=True,
    weapon="axe", weapon_chain="brass",
    crest=3.0, crest_chain="gore",
)

# --- KATMAN 3 · Yanki'nin Cocuklari -----------------------------------------
# *Soru: yardimci sisteminin ihanetiyle yuzles.* Hicbiri "et" degil -
# ucu de Yanki'nin morunu tasiyor ve insansi orandan bilincli olarak
# sapiyor. Katman 1/2'nin yanina konunca AYRI BIR TURDEN olduklari
# anlasilmali.

SILENT_SPEC = CharSpec(                # Sessiz - Yanki onu gostermez
    name="silent",
    cell_width=44, cell_height=40, foot_y=34,
    head_radius=3.0, torso_height=6.8, torso_width=5.0,
    thigh=5.2, shin=5.2, upper_arm=4.6, fore_arm=4.6,
    limb_width=2.0, shoulder_width=5.0,
    # Neredeyse tamamen koyu - ADI bu. Ama "shadow" tuzagina dusmuyoruz:
    # govde "rock", yalniz orta hat "shadow". Gozu YOK (glow_eyes=0):
    # kadronun tek gozsuz uyesi, siluetten taninir.
    skin="rock", hair="shadow", cloth="shadow",
    cloth_dark="shadow", armor="rock", accent="arcane",
    hood=True, cape=True,
    weapon="knife",
    claws=2.6,
)

ECHOING_SPEC = CharSpec(               # Yankilayan - sesini taklit eder
    name="echoing",
    cell_width=48, cell_height=42, foot_y=36,
    # Oyuncunun oranlarina KASITLI olarak yakin - "seni taklit ediyor"
    # rahatsizligi buradan gelir. Ama uzuvlar bir tik uzun: tam degil,
    # neredeyse. Tekinsiz vadi bilincli.
    head_radius=3.4, torso_height=7.4, torso_width=6.2,
    thigh=5.2, shin=5.2, upper_arm=4.4, fore_arm=4.6,
    limb_width=2.3, shoulder_width=5.4,
    skin="arcane", hair="arcane", cloth="arcane",
    cloth_dark="shadow", armor="arcane", accent="arcane",
    long_hair=True, hair_length=9.0, cape=True,
    glow_eyes=235,
    weapon="sword", weapon_chain="arcane",
)

SPLITTER_SPEC = CharSpec(              # Bolunen - vurunca ikiye ayrilir
    name="splitter",
    cell_width=48, cell_height=42, foot_y=36,
    head_radius=3.05, torso_height=7.0, torso_width=8.4,
    thigh=4.2, shin=4.2, upper_arm=4.0, fore_arm=4.0,
    limb_width=2.6, shoulder_width=7.8,
    skin="rot", hair="arcane", cloth="arcane",
    cloth_dark="shadow", armor="arcane", accent="rot",
    glow_eyes=200,
    weapon="none",
    claws=3.0,
    spikes=4,           # Bolunme cizgileri gibi okunan sirt dikenleri
    tail=5.0,           # Ikiye ayrilacak govdenin uzantisi
)

# Cemo - Rey'in kucuk kardesi. Esmer, kivircik sacli, tatli bir cocuk.
# **Cocuk oranlari:** kafa govdeye gore buyuk, uzuvlar kisa. Yetiskini
# kucultmek cocuk yapmaz - oran degismeli, yoksa "uzaktaki yetiskin" okunur.
# Bolum 1 ve 13 icerigi henuz yazilmadi; bu spec simdilik yalnizca menu
# 5. asamasinda (oyun bitti) kullaniliyor.
CEMO_SPEC = CharSpec(
    name="cemo",
    cell_width=40, cell_height=32, foot_y=27,
    head_radius=3.6, torso_height=4.6, torso_width=4.8,
    thigh=3.0, shin=3.0, upper_arm=2.8, fore_arm=2.8,
    limb_width=2.0, shoulder_width=4.0,
    skin="skin_tan", hair="hair_dark", cloth="leather",
    cloth_dark="shadow", armor="rock", accent="brass",
    curly_hair=True,
    weapon="none",
)

# Koylu - Bolum 1'in koyunu yasayan bir yer yapan pasif NPC.
# Kasitli olarak SILIK: oyuncu, Cemo ve dusmanlarla yarismamali. Sade
# giysi, aksesuar yok, silah yok. Kalabaligin bir uyesi gibi okunsun -
# tek tek karakter gibi degil. Farklilik `seed` ile gelen ritimden
# geliyor, sprite'tan degil (bes ayri sprite uretmek bu olcekte
# gorunmeyecek bir maliyet olurdu).
VILLAGER_SPEC = CharSpec(
    name="villager",
    cell_width=40, cell_height=38, foot_y=32,
    head_radius=3.5, torso_height=6.6, torso_width=5.6,
    thigh=4.6, shin=4.6, upper_arm=3.8, fore_arm=3.8,
    limb_width=2.3, shoulder_width=5.0,
    skin="skin_tan", hair="hair_dark", cloth="leather",
    cloth_dark="shadow", armor="rock", accent="earth_dark"
    if False else "leather",
    hem=6.0, hem_length=4.0,     # Basit tunik - koylu kiyafeti
    weapon="none",
)

# **Koylu varyantlari** (25.09.2026). Arda: *"Koylulere sadece renk degil
# kiyafet varyanti da ekle."* Yukaridaki not "bes ayri sprite bu olcekte
# gorunmez" diyordu - B1'in gecesinde dogruydu. Epilogun sabahinda ve ates
# basinda (2x) koylu yakindan goruluyor ve hepsinin ayni tunigi giymesi
# bir klon ordusu gibi okundu.
#
# Ayni iskelet (`CLAUDE.md` 6: tutarlilik), degisen **kiyafet bicimi**
# ve kumas zinciri - palet disi renk yok:
#
#   villager         deri tunik (tabandaki)
#   villager_elder   agarmis sac, gri uzun cuppe, hafif kambur
#   villager_scarf   yesil basortu, uzun etek
#   villager_worker  mavi kisa tunik, pantolon - etek yok
#   villager_linen   keten gomlek, deri etek (hanci, firinci)
#   villager_red     kirmizi uzun elbise, uzun sac
#
# Hardal bir aday da cizildi ve elendi: `brass` zinciri kostum gibi
# parliyordu, koyu bir koyde goz ona gidiyordu.
VILLAGER_ELDER_SPEC = replace(
    VILLAGER_SPEC, name="villager_elder", hair="bone_pale",
    cloth="cloth_grey", hunch=1.2, hem=6.6, hem_length=7.0)
VILLAGER_SCARF_SPEC = replace(
    VILLAGER_SPEC, name="villager_scarf", hood=True, cloth="moss",
    hem=6.4, hem_length=8.0, torso_width=5.2)
VILLAGER_WORKER_SPEC = replace(
    VILLAGER_SPEC, name="villager_worker", cloth="cloth_blue", hem=0.0,
    hair="leather", shoulder_width=5.4)
VILLAGER_LINEN_SPEC = replace(
    VILLAGER_SPEC, name="villager_linen", cloth="bone_pale",
    cloth_dark="leather", hem=5.4, hem_length=3.0, curly_hair=True)
VILLAGER_RED_SPEC = replace(
    VILLAGER_SPEC, name="villager_red", cloth="gore", long_hair=True,
    hair_length=5.0, hem=6.8, hem_length=8.0, torso_width=5.2)
# Tohumdan secilen sira. Ilk eleman taban - tohumsuz koylu eskisi gibi.
VILLAGER_VARIANTS: tuple[str, ...] = (
    "villager", "villager_worker", "villager_scarf", "villager_linen",
    "villager_red", "villager_elder",
)


# Jet - kilici veren arkadas (Bolum 1). Hem Rey'in hem Ardo'nun dostu.
#
# Koylu iskeletinden turuyor ama **ondan ayrilmali**: koyde bir suru
# koylu var ve Jet bir kez gorunup gidiyor, o tek gorunuste taninmali.
# Uc fark yetiyor:
#
#   omuz cantasi (shoulder_pads)  yolcu - burada yasamiyor, geciyor
#   kisa kilic (weapon)           varsayilan `jet` silahli: veren adam
#                                 silahli, verdigi bir yedek - portre
#                                 ve siluet icin duruyor
#   acik kas egimi (brow_tilt +1) koyde Rey'e ters bakmayan tek yuz
#
# Sonuncusu en onemlisi: `brow_tilt` tek sayiyla ifade degistiriyor
# (CLAUDE.md 6) ve Jet'in butun anlami bu - koy ona "Lanetli" derken
# Jet ona kilic veriyor.
JET_SPEC = CharSpec(
    name="jet",
    cell_width=44, cell_height=40, foot_y=34,
    # 32 piksel siniri (CLAUDE.md 6). Ilk surum 34'tu ve testi asiyordu.
    head_radius=3.2, torso_height=6.4, torso_width=5.8,
    thigh=4.6, shin=4.6, upper_arm=3.8, fore_arm=3.8,
    limb_width=2.4, shoulder_width=5.4,
    skin="skin_tan", hair="hair_dark", cloth="cloth_blue",
    cloth_dark="shadow", armor="leather", accent="brass",
    shoulder_pads=True, shoulder_chain="leather",
    hem=4.0, hem_length=3.0,
    brow_tilt=1,                 # Acik, sempatik - koyde tek dost yuz
    weapon="sword",
)

# Kilic sahnesi. Varsayilan `jet` belinde kilic tasiyor; ayni kilic
# bir de prop olarak uzatilinca teslimden sonra IKI namlu kaliyordu.
# Sahne `jet_unarmed` kullanir: veren el bos, kilic yalnizca prop
# (sonra oyuncunun armed sprite'i). Ayni iskelet, tek fark silah.
JET_UNARMED_SPEC = replace(JET_SPEC, name="jet_unarmed", weapon="none")



# Kalachev - Ardo'nun eski dostu, serseri maceraci (`docs/kalachev.md`).
#
# ## Silueti Ardo'ya BENZEMEMELI
#
# Ikisi de agir yapili adamlar ve ikisi de yaninda dovusuyor; oyuncu
# uzaktan hangisinin geldigini anlamali. Ardo'nun okunma isaretleri
# **pelerin + omuzluk + genis omuz**. Kalachev'inkiler baska olmali:
#
#   kambur (hunch)      Ardo dimdik durur; Kalachev one egik - yorgun
#   pelerin YOK         Ardo'nun en buyuk siluet parcasi onda yok
#   balta               Ardo kilic tasiyor; balta govdeden disari tasan
#                       farkli bir sekil (CLAUDE.md 6, siluet kirici)
#   dagilmis sac        uzun ve bakimsiz; Ardo'nunki kisa
#
# ## Neden balta
#
# `docs/kalachev.md` 4: tell okumuyor, mesafe kapatiyor, kacinmasi yok.
# Balta bu oynayisin resmi - yavas, agir, geri alinamaz. Bir hancer
# temkinli bir adamin silahi olurdu ve Kalachev temkinli degil.
#
# Renk: `rot` DEGIL (o dusman ailesi). Yipranmis deri ve kir - koyde
# yasamayan, aylardir asagida olan bir adam.
KALACHEV_SPEC = replace(
    REY_SPEC,
    name="kalachev",
    # Ardo'dan biraz daha kisa ve daha genis: yorgun, cokmus bir govde.
    # Ardo'dan daha genis ve daha kisa: agir, cokmus bir govde. Ilk
    # surum daha inceydi ve ekranda Rey'den bile HAFIF okunuyordu
    # (263 piksel, Rey 302) - "agir" demek yetmiyor, olculmeli.
    torso_height=7.6, torso_width=9.0, shoulder_width=8.4, limb_width=3.2,
    thigh=4.2, shin=4.2,
    brow_tilt=-1,                # Catik - Rey'de +1, Jet'te +1
    # **Bunlar GOLGE ZINCIRI adi, palet rengi degil.** "earth_dark"
    # yazildi ve patladi (`PaletteError: tanimsiz golge zinciri`);
    # bugun ucuncu kez ayni karisiklik - "soot" ve "brass" da ayni
    # sekilde patlamisti, o ikisi tersinden (zincir adi, renk
    # beklenen yerde). Gecerli zincirler `tools/palette.json`
    # `shade_chains` altinda.
    # `cloth="leather"` denendi ve ten renginden ayrismiyordu - ekranda
    # ciplak govdeli gibi okunuyordu. "rock" (yipranmis gri) hem
    # ayrisiyor hem "aylardir asagida" anlamini tasiyor.
    skin="skin_tan", hair="hair_dark", cloth="rock",
    cloth_dark="shadow", armor="leather", accent="gore",
    long_hair=False, hair_length=0.0,
    hem=0.0, tattoo=False,
    # **KUKULETA** - Kalachev'in siluet isareti. Olculdu: baltanin
    # silueti yalnizca 2-3 piksel genisletiyor, yani tek basina
    # "siluet kirici" degil (CLAUDE.md 6). Kukuleta kafa formunu
    # tamamen degistiriyor ve Ardo'da YOK.
    #
    #   Ardo      pelerin + omuzluk + kisa sac + kilic
    #   Kalachev  KUKULETA + kambur + balta
    #
    # Ayrica anlatiyi tasiyor: aylardir asagida yasayan bir adam.
    hood=True,
    cape=False,                  # **Pelerin YOK** - Ardo'nun isareti o
    shoulder_pads=False,
    hunch=1.4,                   # One egik durus - Ardo dimdik
    weapon="axe",                # Siluet kirici + oynayisin resmi
)


# --- BOSS 2: Zindanci (Bolum 13) --------------------------------------------
# `docs/asset-listesi.md`: *"2 - Zindanci | B13 | 64x80"* - oyunun en
# buyuk sprite'i. Curumus Olan 64x56'ydi; buyume kasitli, cunku ikisi
# ayni odada olmasa bile ayni hafizada yarisiyor.
#
# ## Silueti Curumus Olan'in TAM ZITTI olmali
#
# BOSS 1 bir hayvan: cokuk (`hunch=2.2`), pencelı, kuyruklu, ortadan
# genis. Zindanci bir **adam**: dimdik, zirhli, omuzdan genis, kukuletali.
# Tek renge indirildiginde ilki "yerde surunen sey", ikincisi "ayakta
# duran sey" okunuyor - iki boss'u karistirmanin yolu yok.
#
# Bu ayrim anlatiyi da tasiyor. Katman 1 curumeydi (hastalik, kaza).
# Katman 2 **kasit**: bu zindani biri isletiyor, ve o biri Cemo'yu
# kafeste tutuyor. Bir canavar degil bir gorevli.
#
# ## Feneri burada YOK
#
# Fener sprite'a girmedi, `Gaoler.draw_extra` ciziyor. Sebep: fener
# dovus boyunca **degisiyor** (parlak -> catlak -> kirik) ve bir
# sprite karesine cakilirsa faz gecisi gorunmez olurdu. Sprite govdeyi
# anlatir, durumu degil.
GAOLER_SPEC = CharSpec(
    name="gaoler",
    cell_width=64, cell_height=80, foot_y=64,
    # Kafa kucuk, omuz cok genis: yetiskin oranin abartilmis hali.
    # `head_radius*2 = 8.4`, boy ~46 -> oran 5.5, chibi'nin cok uzagi.
    head_radius=4.2, torso_height=14.0, torso_width=12.0,
    thigh=8.0, shin=8.0, upper_arm=8.0, fore_arm=7.5,
    limb_width=4.4, shoulder_width=17.0, neck=1.0,
    # Demir ve tas - Katman 2'nin askeri dili, Curuyenler'in
    # pacavrasindan bir bakista ayrilir.
    #
    # Ilk deneme `cloth="leather"` + `cape=True` idi ve ekranda TURUNCU
    # BIR PANO cikti: pelerin genis bir dikdortgen olarak cizilince
    # siluet "kutu + iki bacak" oluyordu, yani `docs/asset-plani.md`
    # 4'un siluet testinden kaliyordu. Pelerin kalkti, yerine uzun
    # etek (`hem`) geldi - artik siluet dimdik bir SUTUN, ve Curumus
    # Olan'in cokuk-genis govdesiyle karistirilmasi imkansiz.
    skin="skin_tan", hair="shadow", cloth="rock",
    cloth_dark="shadow", armor="steel", accent="brass",
    hood=True,              # Yuzu gorunmuyor - gozler disinda
    cape=False,
    shoulder_pads=True,
    shoulder_chain="steel",
    # Uzun palto: bacaklari yutuyor. Bir gorevlinin uniformasi.
    hem=13.0, hem_length=13.0,
    # Balta SILUET ICIN secildi, hasar icin degil: saldiri pozunda
    # sapiyla birlikte govdenin disina cikan tek parca o. Duz bir
    # sutunun neye niyetlendigi ancak boyle okunuyor
    # (`docs/asset-plani.md`: *"silahin siluetten disari tasmasi tam
    # olarak bunun icin"*). Kilic ve mizrak da denendi; balta agirligi
    # en iyi tasiyan oldu.
    #
    # Zincir, anahtar demeti ve FENER sprite'ta YOK - `draw_extra`
    # ciziyor, cunku ucu de dovus boyunca degisiyor.
    weapon="axe", weapon_chain="steel",
    glow_eyes=210,          # Karanlikta once gozleri gorunur
    brow_tilt=-2,
    claws=0.0, spikes=0, tail=0.0, hunch=0.0,
    crest=0.0,
)


# --- BOSS 3: Kaynak (Bolum 14) ----------------------------------------------
# `docs/asset-listesi.md`: *"3 - Yanki Kaynagi | B14 | 96x96"* - oyunun
# en buyuk sprite'i, Zindanci'nin (64x80) bir kademe ustunde.
#
# ## Bu bir CANAVAR degil, bir SES
#
# Iki boss da katmanlarinin en buyuk dusmaniydi: Curumus Olan bir
# hayvan (cokuk, kuyruklu), Zindanci bir adam (dimdik, zirhli). Kaynak
# ucuncu bir sey olmali - **ne hayvan ne insan**. Silueti ikisinden de
# ayrilmali, yoksa "daha buyuk bir zindanci" okunur.
#
# Cozum oran: **kafa kocaman, govde ince, uzuvlar upuzun.** Ses
# cikaran sey buyuk, tasiyan sey zayif. Uzun sac ve pelerin siluetin
# kenarlarini bulaniklastiriyor - keskin bir hatti yok, cunku bir
# sesin hatti olmaz.
#
# Renk: `arcane` (Yanki'nin camgobegi/moru). On uc bolumdur oyuncunun
# YARDIM rengi olarak ogrendigi ton, ilk kez bir dusmanin uzerinde.
# Twist'i tek bir renk tasiyor - metin degil.
SOURCE_SPEC = CharSpec(
    name="source",
    cell_width=96, cell_height=96, foot_y=76,
    # Kafa/boy orani kasitli olarak BOZUK: 4.4 kurali oynanabilir
    # karakterler icin (`tests/test_sprites.py`). Bu sey insan degil
    # ve oyle gorunmemeli.
    # Olculdu: bes varyant denendi, Zindanci'yle siluet ortusmesi
    # (IoU) en dusuk olan secildi - 0.73'ten 0.67'ye. Kazandiran sey
    # **kol acikligi**: iki boss da uzun bir sutun, ama bunun kollari
    # govdesinden genis. Silueti "duran bir adam" degil "acilan bir
    # sey" okutuyor.
    head_radius=11.0, torso_height=15.0, torso_width=9.0,
    thigh=11.0, shin=11.0, upper_arm=17.0, fore_arm=17.0,
    limb_width=3.0, shoulder_width=16.0, neck=3.0,
    skin="arcane", hair="arcane", cloth="shadow",
    cloth_dark="shadow", armor="arcane", accent="arcane",
    long_hair=True, hair_length=20.0, cape=True,
    glow_eyes=255,          # Karanlikta once - ve yalnizca - gozleri
    brow_tilt=0,            # Ifadesiz. Ofke insani bir sey olurdu.
    weapon="none",
    claws=9.0, claw_chain="arcane",
    spikes=0, tail=0.0, hunch=0.0,
)


CHARACTERS: dict[str, CharSpec] = {
    # Oynanabilirler
    "rey": REY_SPEC,
    "rey_armed": REY_ARMED_SPEC,
    "rey_dagger": REY_DAGGER_SPEC,
    "rey_axe": REY_AXE_SPEC,
    "rey_whisper": REY_WHISPER_SPEC,
    "rey_sickle": REY_SICKLE_SPEC,
    "ardo": ARDO_SPEC,
    "ardo_armed": ARDO_ARMED_SPEC,
    "ardo_dagger": ARDO_DAGGER_SPEC,
    "ardo_axe": ARDO_AXE_SPEC,
    "ardo_spear": ARDO_SPEAR_SPEC,
    "ardo_sickle": ARDO_SICKLE_SPEC,
    "cemo": CEMO_SPEC,
    "villager": VILLAGER_SPEC,
    "villager_elder": VILLAGER_ELDER_SPEC,
    "villager_scarf": VILLAGER_SCARF_SPEC,
    "villager_worker": VILLAGER_WORKER_SPEC,
    "villager_linen": VILLAGER_LINEN_SPEC,
    "villager_red": VILLAGER_RED_SPEC,
    # Jet - Bolum 1'de kilici veren arkadas.
    "jet": JET_SPEC,
    "jet_unarmed": JET_UNARMED_SPEC,
    # Kalachev - Ardo'nun dostu, B5'ten itibaren beliriyor.
    "kalachev": KALACHEV_SPEC,
    # Katman 1 - Curuyenler (B1-B6)
    "shambler": SHAMBLER_SPEC,
    "climber": CLIMBER_SPEC,
    "bloated": BLOATED_SPEC,
    # Izleyen - dusman degil (docs/korku.md 5.2). Katman 1'den itibaren
    # goruluyor ama hicbir katmana ait degil: saldirmiyor, olmuyor.
    "watcher": WATCHER_SPEC,
    # Katman 2 - Lanetli Muhafizlar (B7-B13)
    # SANAT hazir; hicbir bolume YERLESTIRILMEDI (CLAUDE.md 3: ileri bolum
    # icerigi sirasi gelmeden yazilmaz). Dovus test odasindan gorulebilir.
    "rotted_one": ROTTED_ONE_SPEC,
    # BOSS 2 - Bolum 13'un arenasinda, Katman 2'nin finali.
    "gaoler": GAOLER_SPEC,
    "shieldbearer": SHIELDBEARER_SPEC,
    "spearman": SPEARMAN_SPEC,
    "archer": ARCHER_SPEC,
    "commander": COMMANDER_SPEC,
    # Katman 3 - Yanki'nin Cocuklari (B14-B18)
    # BOSS 3 - onlarin atasi. B14'un arenasinda.
    "source": SOURCE_SPEC,
    "silent": SILENT_SPEC,
    "echoing": ECHOING_SPEC,
    "splitter": SPLITTER_SPEC,
}

# Katman uyeligi - kadro sayfasi ve ileride dusman havuzu secimi icin.
TIERS: dict[str, tuple[str, ...]] = {
    "curuyenler": ("shambler", "climber", "bloated"),
    "muhafizlar": ("shieldbearer", "spearman", "archer", "commander"),
    "yanki": ("silent", "echoing", "splitter"),
}
ENEMY_NAMES = frozenset(name for tier in TIERS.values() for name in tier)
