"""Gezgin Mum Bekcisi - ok ve bombayi bolum bolum yeniden alabilmek.

Arda, 23.09.2026: *"Firlatilabilir itemler olunce sifirlanacak mi?
Sifirlancaksa olduktan sonra bir daha nasil alabilecek? Adaletsiz olur
eger dukkan olmazsa. Daha fazla dukkan olmali."*

## Sorun olculdu

Oyunun tek saticisi B3'teki Mum Bekcisi'ydi. B3'ten sonra oku biten
oyuncu **on bes bolum** boyunca yeniden alamiyordu - ve altin birikmeye
devam ediyordu, harcanacak yeri yoktu.

## Neden yeni bir karakter degil

Bekci zaten "konusmayan, savasmayan, ticaret yapan varlik"
(`candle_keeper.py`). Onun B7, B12 ve B16'da **yeniden** belirmesi
bir dukkan zincirinden fazlasi: oyuncu uc bolum asagida ayni kukuletali
sekli goruyor ve "bu nasil buraya indi?" diye soruyor. Korku katmaninin
istedigi tekinsizlik (`docs/korku.md` - "dusman olmayan varliklar
yalnizligi derinlestirir") bedavaya geliyor.

Tabakta durağa özgü tılsımlar ve ortak sarf malzemeleri var: ok, bomba ve **Eski Kalkan**
(ilk darbeyi karsilayip kirilan tek kullanimlik; Arda 25.09.2026:
*"koruyucu mum olmasin, kalkan veya zirh olsun"*). Sonmez Fitil ve
Koruyucu Mum tezgahtan kalkti: ikisinin de oyunda hicbir etkisi yoktu.
Onlari almis eski kayitlar parasini geri aliyor (`refund_legacy`).

## Sahneye nasil baglanir

`PlayScene` bolumun iki sinif ozelligine bakiyor, ikisi de `None` ise
bekci yok:

    merchant_tile     (sutun, satir) - acik yer. Girisi bir dovus ya da
                      sinematik olan bolumler icin (B6: kurtaris).
    merchant_offset   oyuncunun dogdugu noktadan piksel uzaklik.

Iki durumda da zemine oturtuluyor; zemin bulunamazsa bekci konmuyor.
"""
from __future__ import annotations

from typing import TYPE_CHECKING

import pygame

from src.config import (
    CANDLE_KEEPER_PRICE_ARROWS, CANDLE_KEEPER_PRICE_BOMB, CANDLE_KEEPER_PRICE_TORCH,
    ECHO_REPAIR_PRICE, ECHO_TIER_CLEAR, FAINT_ECHO_PRICE, FIRST_SPARK_PRICE,
    IRON_KNOT_PRICE, KESTREL_PRICE, LAST_EMBER_PRICE, LEGACY_CANDLE_REFUND,
    LEGACY_WICK_REFUND, QUIVER_PRICE, SHIELD_PRICE, TILE_SIZE,
)
from src.core.input import Action
from src.entities.candle_keeper import DEFAULT_CANDLES, CandleKeeper
from src.systems import charms, consumables, economy
from src.systems.economy import TradeOffer
from src.systems.save import write_save
from src.ui import shop
from src.ui.i18n import t

if TYPE_CHECKING:
    from src.scenes.play import PlayScene

# Gezgin tabagi - B3'un sarf teklifleriyle **ayni anahtar ve fiyat**.
# Fiyat farkli olsaydi oyuncu B3'te "ucuzmus" diye stok yapmayi ogrenirdi.
# Kalkan teklifi B3 ile gezgin tabaginin ORTAK nesnesi - fiyat ve adet
# tek yerde. Tabagin sonunda: once saldiri, sonra korunma.
SHIELD_OFFER = TradeOffer("buy_shield", SHIELD_PRICE, "trade.shield",
                          repeatable=True, item=consumables.SHIELD, amount=1)
TRAVEL_OFFERS: tuple[TradeOffer, ...] = (
    TradeOffer("buy_arrows", CANDLE_KEEPER_PRICE_ARROWS, "trade.arrows",
               repeatable=True, item=consumables.ARROW, amount=3),
    TradeOffer("buy_bomb", CANDLE_KEEPER_PRICE_BOMB, "trade.bomb",
               repeatable=True, item=consumables.BOMB, amount=1),
    SHIELD_OFFER,
)

# Yanki onarimi (docs/ekonomi-uretim.md §1: "Nefes bolumu beklemeden kademe
# geri al", 120). Belgede vardi, tezgahta yoktu: olen oyuncu kademesini
# ancak 20 combo ya da kontrol noktasiyla geri alabiliyordu. Bekci MOR
# alevli - Yanki'yi onaran sey de o; tekinsiz ama tutarli. Yalnizca Rey'in
# tabaginda (`offers_for`).
ECHO_REPAIR = "echo_repair"
ECHO_REPAIR_OFFER = TradeOffer("buy_echo_repair", ECHO_REPAIR_PRICE,
                               "trade.echo_repair", repeatable=True,
                               effect=ECHO_REPAIR)


def _charm_offer(key: str, cost: int) -> TradeOffer:
    return TradeOffer("buy_" + key, cost, charms.CHARMS[key].label_key, charm=key)


TORCH_OFFER = TradeOffer("candle_keeper_torch", CANDLE_KEEPER_PRICE_TORCH, "trade.torch")
QUIVER = _charm_offer(charms.QUIVER, QUIVER_PRICE)
FIRST_SPARK = _charm_offer(charms.FIRST_SPARK, FIRST_SPARK_PRICE)
KESTREL = _charm_offer(charms.KESTREL, KESTREL_PRICE)
IRON_KNOT = _charm_offer(charms.IRON_KNOT, IRON_KNOT_PRICE)
FAINT_ECHO = _charm_offer(charms.FAINT_ECHO, FAINT_ECHO_PRICE)
LAST_EMBER = _charm_offer(charms.LAST_EMBER, LAST_EMBER_PRICE)

# B7 ve B16 sahnelerindeki mevcut gezginler de altı parçaya erişim sağlar.
# Yalniz Bekci'nin GERCEKTEN durdugu bolumler: B3 (kendi sahnesi), B7,
# B12, B16 (`merchant_tile`). B6/B9/B15 girdileri vardi ama o bolumlerde
# bekci yok - ulasilamaz teklifti (Faz 4 kesfi, 16.12.2026). Tilsimlarin
# hepsi asagidaki duraklarda zaten satiliyor.
# Fiyat egrisi duraktan duraga yukseliyor (300 -> 400 -> 600 -> 800).
_SPECIALS: dict[int, tuple[TradeOffer, ...]] = {
    3: (QUIVER,),
    7: (FIRST_SPARK, KESTREL),
    12: (IRON_KNOT, FAINT_ECHO),
    16: (LAST_EMBER,),
}


def offers_for(scene: PlayScene) -> tuple[TradeOffer, ...]:
    """B3'te meşale ilk sırada kalır. Yankı teklifleri yalnız Rey'e açılır."""
    chapter = getattr(scene, "chapter_number", None)
    offers = (TORCH_OFFER,) + TRAVEL_OFFERS if chapter == 3 else TRAVEL_OFFERS
    special = _SPECIALS.get(chapter, ())
    if getattr(scene, "echo", None) is not None:
        return offers + (ECHO_REPAIR_OFFER,) + special
    return offers + tuple(offer for offer in special if offer != FAINT_ECHO)


def echo_whole(save_data) -> bool:
    """Kademe zaten BERRAK mi (onarilacak bir sey yok)."""
    return getattr(save_data, "echo_tier", ECHO_TIER_CLEAR) >= ECHO_TIER_CLEAR


# Eski tezgahin etkisiz iki tekil urunu: bayrak -> iade edilecek altin.
_LEGACY_OFFERS: dict[str, int] = {
    "eternal_wick": LEGACY_WICK_REFUND,
    "death_candle": LEGACY_CANDLE_REFUND,
}
REFUND_FLAG = "shop_refund_v1"


def refund_legacy(save_data) -> int:
    """Sonmez Fitil / Koruyucu Mum almis ESKI KAYDA altinini bir kez iade eder.

    Iki urunun de oyunda karsiligi yoktu (mesale zaten sonmuyordu,
    olumde altin da kaybolmuyordu) - oyuncu 320 altini bosa odemisti.
    Iade edilen toplami doner; ikinci cagri hicbir sey yapmaz.
    """
    if save_data is None or save_data.flags.get(REFUND_FLAG):
        return 0
    save_data.flags[REFUND_FLAG] = True
    total = 0
    for flag, amount in _LEGACY_OFFERS.items():
        if save_data.flags.get(flag):
            total += amount
    save_data.gold += total
    return total

# Oyuncu bu kadar yakinsa tus gostergesi cikiyor ve INTERACT tabagi aciyor.
REACH_X = 20
REACH_Y = 24
# Bu mesafede uyanik bir dusman varken tezgah ACILMIYOR, aciksa kapaniyor.
# Tezgah acikken oyuncu komut almiyor (`PlayScene._update_player`);
# dovusun ortasinda acilabilseydi alisveris bir tuzak olurdu.
THREAT_RANGE = 150.0


# --- Satin alma (B3 ve gezgin ortak) -----------------------------------------
def buy(scene: PlayScene, offer: TradeOffer) -> bool:
    """Tek satin alma kurali. Basarili olursa `True`.

    Siralama onemli: once "alabilir mi" sorulari, SONRA altin dusuyor.
    Dolu cantaya satis eskiden altini alip hicbir sey vermiyordu
    (`consumables.add` `MAX_CARRY`de kirpiyordu).
    """
    data = scene.save_data
    if offer.effect == ECHO_REPAIR:
        return _buy_echo_repair(scene, offer)
    if offer.charm and offer not in offers_for(scene):
        scene.game.play_sound("ui_deny")
        return False
    if economy.already_bought(data, offer):
        scene.show_toast(t("chapter03.already_bought"))
        scene.game.play_sound("ui_deny")
        return False
    if (offer.repeatable and offer.item
            and consumables.full(data, offer.item)):
        scene.show_toast(t("shop.full_toast"))
        scene.game.play_sound("ui_deny")
        return False
    if not economy.spend(data, offer.cost):
        scene.show_toast(t("chapter03.not_enough_gold"))
        scene.game.play_sound("ui_deny")
        return False
    if offer.repeatable:
        total = consumables.add(data, offer.item, offer.amount)
        if offer.item in consumables.PASSIVE:
            # Kalkanin tusu yok - ne yaptigini bir kez soyle.
            scene.show_toast(t("shop.shield_toast"), frames=200)
            scene.game.play_sound("chest_open")
            return True
        if total == offer.amount:
            # Ilk kez alindi - firlatma tusunu ogret.
            scene.hint_once("hint_throw", "hint.throw", Action.THROW,
                            icon="throw")
        scene.show_toast(t("chapter03.bought_item",
                           name=t(offer.label_key), count=total), frames=160)
    else:
        economy.mark_bought(data, offer)
        if offer.charm and not _save_charm(scene, offer):
            return False
        scene.show_toast(t(offer.label_key), frames=160)
    scene.game.play_sound("chest_open")
    return True


def _save_charm(scene: PlayScene, offer: TradeOffer) -> bool:
    """Kalıcı ekipman ve bedeli aynı kayıtta. Başarısız yazımda satışı geri al."""
    data = scene.save_data
    if write_save(data):
        scene.player.equip(offer.charm)
        return True
    data.gold += offer.cost
    data.flags.pop(offer.key)
    data.charms.remove(offer.charm)
    scene.show_toast(t("shop.save_failed"))
    scene.game.play_sound("ui_deny")
    return False


def _buy_echo_repair(scene, offer: TradeOffer) -> bool:
    """Bir kademe geri. Tavan BERRAK - dolu kademeye para alinmaz."""
    if scene.echo is None or echo_whole(scene.save_data):
        scene.show_toast(t("shop.echo_whole"))
        scene.game.play_sound("ui_deny")
        return False
    if not economy.spend(scene.save_data, offer.cost):
        scene.show_toast(t("chapter03.not_enough_gold"))
        scene.game.play_sound("ui_deny")
        return False
    scene.repair_echo()
    return True


# --- Gezgin ------------------------------------------------------------------
class TravellingMerchant:
    """Bir bolumde oturan bekci ve tabagi."""

    def __init__(self, x: float, feet_y: float, candles: int = 4) -> None:
        self.keeper = CandleKeeper(x, feet_y, candles=candles)
        self.open = False
        self.index = 0

    def near(self, player) -> bool:
        return (abs(self.keeper.x - player.body.center_x) < REACH_X
                and abs(self.keeper.feet_y - player.body.feet[1]) < REACH_Y)

    def update(self, scene) -> None:
        """Kare isi. **Once** acik tabak, sonra acma - ayni E basisi hem
        acip hem satin almasin (`CONFIRM` E'yi de iceriyor)."""
        self.keeper.update()
        inp = scene.game.input
        threatened = _threatened(scene)
        if self.open and threatened:
            self.open = False
            scene.game.play_sound("ui_deny")
            return
        if self.open:
            offers = offers_for(scene)
            self.index = shop.step_index(inp, self.index, len(offers))
            if inp.pressed(Action.UP) or inp.pressed(Action.DOWN):
                scene.game.play_sound("ui_tick")
            if shop.wants_close(inp) or not self.near(scene.player):
                self.open = False
            elif shop.wants_buy(inp):
                buy(scene, offers[self.index])
            return
        if scene.player.dead or threatened or not self.near(scene.player):
            return
        scene.prompts.offer("merchant", self.keeper.x, self.keeper.feet_y - 24,
                            verb_key="prompt.trade")
        if inp.pressed(Action.INTERACT):
            self.open = True
            self.index = 0
            scene.game.play_sound("ui_confirm", bus="volume_sfx")

    def draw_world(self, surface: pygame.Surface, offset) -> None:
        self.keeper.draw(surface, offset)

    def draw_panel(self, surface: pygame.Surface, scene) -> None:
        if self.open:
            shop.draw(surface, offers_for(scene), self.index, scene.save_data,
                      "shop.title_travel", scene.game.input, scene.game.frame)


def _threatened(scene) -> bool:
    """Oyuncunun yakininda uyanik, diri bir dusman var mi?"""
    player = scene.player.body
    for enemy in getattr(scene, "enemies", ()):
        if getattr(enemy, "dead", False) or not getattr(enemy, "aware", False):
            continue
        if (abs(enemy.body.center_x - player.center_x) < THREAT_RANGE
                and abs(enemy.body.center_y - player.center_y) < THREAT_RANGE):
            return True
    return False


def place(scene, offset: float) -> TravellingMerchant | None:
    """Oyuncunun dogdugu yerden `offset` piksel otede."""
    return _grounded(scene, scene.player.body.center_x + offset,
                     scene.player.body.feet[1])


def place_at_tile(scene, tile_x: int, tile_y: int) -> TravellingMerchant | None:
    """Acik bir karonun ortasinda; `tile_y` bekcinin durdugu satir."""
    return _grounded(scene, tile_x * TILE_SIZE + TILE_SIZE * 0.5,
                     (tile_y + 1) * TILE_SIZE)


def _grounded(scene, x: float, feet_hint: float) -> TravellingMerchant | None:
    """Zemine oturtulmus bir bekci - ya da hic.

    Zemin asagi dogru araniyor; bulunamazsa ya da nokta duvarin
    icindeyse bekci **hic konmuyor** - havada asili bir satici, hic
    olmamasindan kotu.
    """
    feet = scene.tilemap.floor_below(x, feet_hint, 12, 20)
    if feet is None:
        return None
    return TravellingMerchant(x, feet, candles_for(scene))


def candles_for(scene) -> int:
    """*"Her seferinde biraz daha az mumla"* (`docs/bolum-03.md` 122).

    B3'te bes; B7'de dort, B12'de uc, B16'da iki. Bolum numarasindan
    turuyor - her bolume elle bir sayi yazmak birinin unutulmasiydi.
    """
    chapter = getattr(scene, "chapter_number", 0) or 0
    base = max(1, DEFAULT_CANDLES - max(0, chapter - 3) // 4)
    # Sonmus Mumlar (Faz 4): teslim edilen her kutuk tabaga bir mum
    # olarak geri donuyor - eksilen mumlar oyuncunun elinde tamamlanir.
    from src.systems import quests
    given = quests.done_count(getattr(scene, "save_data", None), "spent_candles")
    return min(DEFAULT_CANDLES, base + given)
