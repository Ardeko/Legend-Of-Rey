"""Tilsimlar - kosullu, pasif guclendirmeler.

Ilk tilsim Bolum 2'nin gizli sandiginda veriliyor ("Kanli Bileme"), o
yuzden sistem burada dogdu. Ekonomi belgesi tilsimlari oyunun ilerleyen
bolumlerinde ana ilerleme kaynagi yapiyor; altyapiyi bastan genis kurmak
sonradan her tilsim icin yeni bir kanca acmaktan ucuz.

## Kosullu olmalari tesadufi degil

"Hasar +%15" duz bir tilsim olsaydi karar vermezdin - takar, unuturdun.
"5+ combo'da hasar +%15" ise oynayis bicimini odullendiriyor: saldirgan
oynayana calisiyor, cekingen oynayana calismiyor. Tilsim boylece bir sayi
degil bir **tercih** oluyor.

## Carpani vurus **uretilirken** biniyor

Hasar hesaplandiktan sonra duzeltmek olum esigini kaydirir ve "iki vurusta
oluyordu, simdi uc" gibi bulmasi zor dengesizlikler yaratir. Tek nokta:
`Player._spawn_attack_hitbox`.
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import TYPE_CHECKING, Callable, Iterable

from src.config import (
    ECHO_TIER_CLEAR, FAINT_ECHO_BONUS, FENER_DARK_DAMAGE_BONUS,
    FENER_LIGHT_RADIUS_BONUS, FIRST_SPARK_BONUS, IRON_KNOT_BONUS,
    KESTREL_BONUS, LAST_EMBER_BONUS, LAST_EMBER_HEALTH_RATIO,
    QUIVER_EXTRA_ARROWS,
)

if TYPE_CHECKING:
    from src.entities.player import Player

# Tilsim kimlikleri. Kayit dosyasina **bu dizeler** yaziliyor, o yuzden
# degistirilemezler - eski kayitlar tilsimlarini kaybeder.
BLOODY_WHET = "bloody_whet"
FENER = "fener"                  # Bolum 3 mini-boss odulu
QUIVER = "quiver"
FIRST_SPARK = "first_spark"
KESTREL = "kestrel"
IRON_KNOT = "iron_knot"
FAINT_ECHO = "faint_echo"
LAST_EMBER = "last_ember"
# Kural tilsimlari (Faz 4, 16.12.2026) - gorev ve kasa odulleri. Hasar
# carpani degil: oyunun bir kuralini bozuyorlar (gdd §6). Etkileri tek bir
# yerde degil, bozdugu kuralin oldugu yerde - `has()` ile soruluyor.
CHAIN_LINK = "chain_link"            # Zincir Halkasi - kasa B6
RETURNING_ARROW = "returning_arrow"  # Donen Ok - kasa B9
STILL_WATER = "still_water"          # Durgun Su - kasa B11
BLOOD_BOND = "blood_bond"            # Kan Bagi - kasa B15
RUSTED_KEY = "rusted_key"            # Pasli Anahtar - Cemo'nun Isaretleri
EMBER_WRIST = "ember_wrist"          # Kul Bilegi - Sonmus Mumlar
KALACHEV_CLOAK = "kalachev_cloak"    # Kalachev'in Pelerini - zula

# "Kanli Bileme" bu combo sayisindan itibaren calisir.
WHET_COMBO = 5
WHET_BONUS = 0.15


@dataclass(frozen=True)
class Charm:
    """Tek bir tilsim.

    `label_key` ve `desc_key` dil anahtari tutar, hazir metin degil -
    kayit ve arayuz dilden bagimsiz kalsin.
    """

    key: str
    label_key: str
    desc_key: str
    # Oyuncunun **o andaki** durumuna bakar. Kosullu olmasinin karsiligi bu:
    # tilsim her karede yeniden karar veriyor.
    damage_scale: Callable[[object], float] = lambda player: 1.0
    # Fener'in isik yaricapi bonusu icin ayri kanal - hasarla ayni
    # carpan olsaydi "karanlikta hasar" ile "isik yaricapi" birbirine
    # karisirdi (iki farkli soruya iki farkli sayi).
    light_scale: Callable[[object], float] = lambda player: 1.0
    extra_arrows: int = 0
    # Kural tilsimi: etkisi carpan degil, bir kural - hep "etkin".
    rule: bool = False

    def active_for(self, player: object) -> bool:
        if self.rule:
            return True
        return self.extra_arrows > 0 or self.damage_scale(player) != 1.0


def _bloody_whet(player: object) -> float:
    combo = getattr(player, "combo", None)
    count = getattr(combo, "count", 0)
    return 1.0 + WHET_BONUS if count >= WHET_COMBO else 1.0


def _fener_dark_damage(player: object) -> float:
    """Karanlikta hasar +%10. Isikta hicbir sey yapmaz."""
    light = getattr(getattr(player, "scene", None), "light", None)
    if light is None:
        return 1.0
    body = getattr(player, "body", None)
    if body is None:
        return 1.0
    if light.in_light(body.center_x, body.center_y):
        return 1.0
    return 1.0 + FENER_DARK_DAMAGE_BONUS


def _fener_light_radius(player: object) -> float:
    return 1.0 + FENER_LIGHT_RADIUS_BONUS


def _first_spark(player: object) -> float:
    combo = getattr(player, "combo", None)
    return 1.0 + FIRST_SPARK_BONUS if getattr(combo, "count", None) == 0 else 1.0


def _kestrel(player: object) -> float:
    body = getattr(player, "body", None)
    return 1.0 if getattr(body, "grounded", True) else 1.0 + KESTREL_BONUS


def _iron_knot(player: object) -> float:
    # Kalkanın kırıldığı anda etki de biter. İkinci bir sayaç tutulmaz.
    from src.systems import consumables
    data = getattr(getattr(player, "scene", None), "save_data", None)
    return 1.0 + IRON_KNOT_BONUS if consumables.count(data, consumables.SHIELD) else 1.0


def _faint_echo(player: object) -> float:
    echo = getattr(getattr(player, "scene", None), "echo", None)
    weak = getattr(echo, "tier", ECHO_TIER_CLEAR) < ECHO_TIER_CLEAR
    return 1.0 + FAINT_ECHO_BONUS if weak else 1.0


def _last_ember(player: object) -> float:
    limit = getattr(player, "max_health", 0) * LAST_EMBER_HEALTH_RATIO
    return 1.0 + LAST_EMBER_BONUS if 0 < getattr(player, "health", 0) <= limit else 1.0


# Anahtarlar **acikca** yazili: f-string ile kurulan dil anahtarini
# tests/test_lang.py kaynak taramasinda goremiyor ve "olu anahtar" sayiyor.
CHARMS: dict[str, Charm] = {
    BLOODY_WHET: Charm(
        key=BLOODY_WHET,
        label_key="charm.bloody_whet",
        desc_key="charm.bloody_whet_desc",
        damage_scale=_bloody_whet,
    ),
    FENER: Charm(
        key=FENER,
        label_key="charm.fener",
        desc_key="charm.fener_desc",
        damage_scale=_fener_dark_damage,
        light_scale=_fener_light_radius,
    ),
    QUIVER: Charm(QUIVER, "charm.quiver", "charm.quiver_desc",
                  extra_arrows=QUIVER_EXTRA_ARROWS),
    FIRST_SPARK: Charm(FIRST_SPARK, "charm.first_spark", "charm.first_spark_desc",
                       damage_scale=_first_spark),
    KESTREL: Charm(KESTREL, "charm.kestrel", "charm.kestrel_desc",
                   damage_scale=_kestrel),
    IRON_KNOT: Charm(IRON_KNOT, "charm.iron_knot", "charm.iron_knot_desc",
                     damage_scale=_iron_knot),
    FAINT_ECHO: Charm(FAINT_ECHO, "charm.faint_echo", "charm.faint_echo_desc",
                      damage_scale=_faint_echo),
    LAST_EMBER: Charm(LAST_EMBER, "charm.last_ember", "charm.last_ember_desc",
                      damage_scale=_last_ember),
    CHAIN_LINK: Charm(CHAIN_LINK, "charm.chain_link", "charm.chain_link_desc",
                      rule=True),
    RETURNING_ARROW: Charm(RETURNING_ARROW, "charm.returning_arrow",
                           "charm.returning_arrow_desc", rule=True),
    STILL_WATER: Charm(STILL_WATER, "charm.still_water", "charm.still_water_desc",
                       rule=True),
    BLOOD_BOND: Charm(BLOOD_BOND, "charm.blood_bond", "charm.blood_bond_desc",
                      rule=True),
    RUSTED_KEY: Charm(RUSTED_KEY, "charm.rusted_key", "charm.rusted_key_desc",
                      rule=True),
    EMBER_WRIST: Charm(EMBER_WRIST, "charm.ember_wrist", "charm.ember_wrist_desc",
                       rule=True),
    KALACHEV_CLOAK: Charm(KALACHEV_CLOAK, "charm.kalachev_cloak",
                          "charm.kalachev_cloak_desc", rule=True),
}

# Gorev/kasa odulu tilsimlar - dukkanda SATILMAZ (tezgah bunu okuyor).
REWARD_ONLY: frozenset[str] = frozenset({
    CHAIN_LINK, RETURNING_ARROW, STILL_WATER, BLOOD_BOND,
    RUSTED_KEY, EMBER_WRIST, KALACHEV_CLOAK,
})


def has(player: object, key: str) -> bool:
    """Oyuncu bu tilsimi takiyor mu? Kural tilsimlarinin tek sorusu."""
    return key in getattr(player, "charms", ())


def equip_saved(player: Player, keys: Iterable[str]) -> None:
    """Bölüm girişinde eski ödülleri ve satın alınmış tılsımları tak."""
    for key in keys:
        if key in CHARMS:
            player.equip(key)


def extra_arrows(keys: Iterable[str]) -> int:
    """Çanta kayıttan okunur. Yinelenen anahtar kapasiteyi katlamaz."""
    return sum(CHARMS[key].extra_arrows for key in set(keys) if key in CHARMS)


def get(key: str) -> Charm | None:
    return CHARMS.get(key)


def label_key(key: str) -> str:
    charm = CHARMS.get(key)
    return charm.label_key if charm else "charm.unknown"


def desc_key(key: str) -> str:
    charm = CHARMS.get(key)
    return charm.desc_key if charm else "charm.unknown"


def damage_scale(keys: Iterable[str], player: object) -> float:
    """Takili tilsimlarin hasar carpanlarini birlestirir.

    Carpanlar **carpilarak** birlesiyor, toplanarak degil: iki %15'lik
    tilsim %30 degil %32 veriyor. Toplama secilseydi tilsim sayisi artinca
    hasar dogrusal patlar; carpma dogal bir azalan getiri sagliyor.
    """
    total = 1.0
    for key in keys:
        charm = CHARMS.get(key)
        if charm is not None:
            total *= charm.damage_scale(player)
    return total


def light_scale(keys: Iterable[str], player: object) -> float:
    """Takili tilsimlarin isik yaricapi carpanlarini birlestirir (Fener)."""
    total = 1.0
    for key in keys:
        charm = CHARMS.get(key)
        if charm is not None:
            total *= charm.light_scale(player)
    return total
