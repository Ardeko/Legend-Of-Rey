"""Tezgâh, tılsım, kayıt ve iki dilde 480×270 yerleşimi. --shots görsel de üretir."""
from __future__ import annotations

import os
import sys
import tempfile
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

os.environ["LORE_SAVE_DIR"] = tempfile.mkdtemp(prefix="lore_shop_variety_")
os.environ["SDL_VIDEODRIVER"] = "dummy"
os.environ["SDL_AUDIODRIVER"] = "dummy"
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

import pygame

from src.art import icons, palette
from src.config import (
    ECHO_TIER_CLEAR, ECHO_TIER_MURKY, INTERNAL_HEIGHT, INTERNAL_WIDTH, SHOP_DESC_COLUMNS,
)
from src.core.game import Game
from src.core.input import Action
from src.scenes.chapter12 import Chapter12Scene
from src.systems import charms, consumables, economy, merchant
from src.systems.economy import TradeOffer
from src.systems.save import SaveData, read_save, write_save
from src.ui import i18n, shop, text
from src.ui.dialogue import _wrap

# Bekci'nin GERCEKTEN durdugu bolumler (B3 kendi sahnesi; B7/B12/B16
# `merchant_tile`). 6/9/15 ulasilamaz tabaklardi - Faz 4'te kaldirildi.
STOPS = (3, 7, 12, 16)
SIZE = (INTERNAL_WIDTH, INTERNAL_HEIGHT)


def stock(chapter: int, rey: bool = True) -> tuple[TradeOffer, ...]:
    scene = SimpleNamespace(chapter_number=chapter, echo=object() if rey else None)
    return merchant.offers_for(scene)


def test_stock() -> None:
    for rey in (True, False):
        menus = [stock(n, rey) for n in STOPS]
        assert len(set(menus)) == len(STOPS)
        prices = []
        for offers in menus:
            assert all(item in offers for item in merchant.TRAVEL_OFFERS)
            assert (merchant.ECHO_REPAIR_OFFER in offers) == rey
            assert len({o.key for o in offers}) == len(offers)
            extras = [o for o in offers if o.charm]
            assert 1 <= len(extras) <= 2
            assert all(not o.repeatable and 300 <= o.cost <= 1200 for o in extras)
            prices.append(min(o.cost for o in extras))
        assert all(a < b for a, b in zip(prices, prices[1:]))
    assert stock(3)[0].key == "candle_keeper_torch"
    assert merchant.FAINT_ECHO not in stock(12, False)
    assert [o.cost for o in merchant.TRAVEL_OFFERS] == [18, 30, 60]
    assert merchant.ECHO_REPAIR_OFFER.cost == 120
    new = {o.charm for n in STOPS for o in stock(n) if o.charm}
    # B3 Bekcisi ana yolda (atlanamaz) - Derin Sadak yalniz orada satilsa
    # da kacirilmiyor. Odul tilsimlari tezgaha hic cikmiyor (Faz 4).
    assert not (new & charms.REWARD_ONLY)
    assert len(new) == 6
    print("OK Dört ayrı tabak, iki karakter, altı tılsım ve fiyat eğrisi")


def test_purchase(scene: Chapter12Scene) -> None:
    data = SaveData.from_dict({"gold": 0, "flags": {}})
    assert not data.charms
    scene.save_data = data
    data.gold = merchant.IRON_KNOT.cost
    with patch.object(merchant, "write_save", return_value=False):
        assert not merchant.buy(scene, merchant.IRON_KNOT)
    assert data.gold == merchant.IRON_KNOT.cost and not data.charms and not data.flags
    assert charms.IRON_KNOT not in scene.player.charms
    print("OK Kayıt yazılamazsa altın ve tılsım geri alınıyor")
    for number in STOPS:
        scene.chapter_number = number
        for offer in stock(number):
            if not offer.charm:
                continue
            data.gold = offer.cost - 1
            assert not merchant.buy(scene, offer) and data.gold == offer.cost - 1
            assert not economy.already_bought(data, offer)
            data.gold = offer.cost * 2
            assert merchant.buy(scene, offer) and data.gold == offer.cost
            assert offer.charm in scene.player.charms
            assert data.flags[offer.key] and data.charms.count(offer.charm) == 1
            assert not merchant.buy(scene, offer) and data.gold == offer.cost
            saved, status = read_save()
            assert status == "ok" and saved.gold == data.gold
            assert saved.charms == data.charms and economy.already_bought(saved, offer)
            assert economy.already_bought(SaveData(charms=[offer.charm]), offer)
    scene.chapter_number = 12
    fresh = scene.make_player(0, 0)
    charms.equip_saved(fresh, saved.charms + [charms.FENER, charms.BLOODY_WHET, "old"])
    assert fresh.charms == set(saved.charms) | {charms.FENER, charms.BLOODY_WHET}
    print("OK Tekil satın alma, yetersiz altın, kuşanma, disk ve eski kayıt")


def test_effects(scene: Chapter12Scene) -> None:
    player, data = scene.player, scene.save_data
    assert consumables.add(SaveData(), consumables.ARROW, 99) == 9
    assert consumables.add(data, consumables.ARROW, 99) == 12
    assert consumables.full(data, consumables.ARROW)
    assert consumables.max_carry(consumables.BOMB, data) == 9
    assert consumables.max_carry(consumables.SHIELD, data) == 1
    print("OK Sadak yalnız ok sınırını değiştiriyor (9 -> 12)")

    player.combo.count = 1
    player.body.grounded = True
    player.health = player.max_health = 100
    scene.echo.tier = ECHO_TIER_CLEAR
    assert charms.damage_scale(player.charms, player) == 1.0
    player.combo.count = 0
    player.body.grounded = False
    consumables.add(data, consumables.SHIELD)
    scene.echo.tier = ECHO_TIER_MURKY
    player.health = 25
    for key, factor in ((charms.FIRST_SPARK, 1.15), (charms.KESTREL, 1.15),
                        (charms.IRON_KNOT, 1.10), (charms.FAINT_ECHO, 1.15),
                        (charms.LAST_EMBER, 1.20)):
        assert charms.damage_scale([key], player) == factor, key
    assert charms.damage_scale([charms.FAINT_ECHO], SimpleNamespace()) == 1.0
    assert consumables.spend(data, consumables.SHIELD)
    assert charms.damage_scale([charms.IRON_KNOT], player) == 1.0
    player.health = 26
    assert charms.damage_scale([charms.LAST_EMBER], player) == 1.0
    player.chain.start(0)
    player._spawn_attack_hitbox()
    assert scene.hitboxes.boxes[-1].damage == round(player.chain.spec.damage * 1.15 ** 3)
    print("OK Beş koşullu etki, kalkanın kırılması, can eşiği ve gerçek vuruş hasarı")


def check_panel(game: Game, offers: tuple[TradeOffer, ...], index: int,
                data: SaveData) -> None:
    surface = pygame.Surface(SIZE).convert()
    boxes: list[pygame.Rect] = []
    labels: list[str] = []
    draw = text.draw

    def record(target: pygame.Surface, value: str, x: int, y: int,
               **kwargs: object) -> pygame.Rect:
        area = draw(target, value, x, y, **kwargs)
        assert area.collidelist(boxes) == -1, (value, area, labels)
        boxes.append(area)
        labels.append(value)
        return area

    with patch.object(shop, "panel", wraps=shop.panel) as panel, patch.object(text, "draw", record):
        shop.draw(surface, offers, index, data, "shop.title_travel", game.input)
        rect = panel.call_args.args[1]
    assert surface.get_rect().contains(rect) and all(rect.contains(b) for b in boxes)
    assert i18n.t(offers[index].label_key) in labels
    if economy.already_bought(data, offers[index]):
        assert i18n.t("chapter03.trade_owned") in labels


def test_layout(game: Game) -> None:
    all_charms = tuple(o for n in STOPS for o in stock(n) if o.charm)
    # 16.12.2026: aciklama alttaki seritte, satirlar esit. Her durakta
    # tek sayfa; butun teklifler birlikte sayfalanmak zorunda.
    everything = tuple(dict.fromkeys(o for n in STOPS for o in stock(n)))
    assert len(shop._pages(everything)) > 1
    assert all(len(shop._pages(stock(n))) == 1 for n in STOPS)
    columns = SHOP_DESC_COLUMNS
    for lang in ("tr", "en"):
        i18n.set_language(lang)
        for offer in everything:
            rows = _wrap(i18n.t(shop._desc_key(offer)), columns)
            assert 1 <= len(rows) <= 2 and all(len(row) <= columns for row in rows), rows
        owned = SaveData(gold=4500, charms=[o.charm for o in all_charms],
                         consumables={"arrow": 12, "bomb": 9, "shield": 1})
        for offers in [stock(n) for n in (*STOPS, 7, 16)] + [stock(12, False), everything]:
            for index in range(len(offers)):
                check_panel(game, offers, index, owned)
                check_panel(game, offers, index, SaveData(gold=50, echo_tier=ECHO_TIER_MURKY))
        with patch.object(game.input, "binding_label", return_value="LONG KEY NAME FOR TEST"):
            check_panel(game, stock(3), 0, owned)
        print(f"OK {lang} · 2×{columns}, 480×270, sayfalar, tam çanta ve alındı")
    for offer in all_charms:
        icon = pygame.Surface((9, 9)).convert()
        icon.fill(palette.color("void"))
        shop._draw_icon(icon, 4, 4, shop._icon_for(offer), 0, False)
        pixels = {tuple(icon.get_at((x, y)))[:3] for y in range(9) for x in range(9)}
        assert palette.outline() in pixels and all(palette.nearest(c) == c for c in pixels)
    # AI ikonlari: her teklifin 16 ve 32 px dosyasi var, palet ici, soluk
    # kopya da palet ici (renk korlugu remap'i ayni yoldan).
    for offer in everything:
        name = shop._ICON_FILES.get(shop._icon_for(offer), shop._icon_for(offer))
        for size in (icons.SMALL, icons.LARGE):
            for dim in (False, True):
                image = icons.icon(name, size, dim)
                assert image is not None and image.get_size() == (size, size), name
                colours = {tuple(image.get_at((x, y)))[:3] for y in range(size)
                           for x in range(size) if image.get_at((x, y)).a}
                assert all(palette.nearest(c) == c for c in colours), (name, size, dim)
    print("OK Tılsım ikonları palet içinde · AI ikonları 16/32 ve soluk kopyalar")


def test_keeper(scene: Chapter12Scene) -> None:
    """Gerçek B12 gezgininde ilk satırdan yukarı sar, tılsımı al ve tekrar dene."""
    def press(action: Action) -> None:
        inp = scene.game.input
        inp.begin_frame()
        inp._activate(action)
        inp._deactivate(action)
        inp.end_frame()
        scene.merchant.update(scene)

    scene.card = None
    scene.dialogue.stop()
    scene.save_data = SaveData(chapter=12, gold=720 + merchant.IRON_KNOT.cost,
                               echo_tier=ECHO_TIER_MURKY,
                               consumables={"arrow": 9, "bomb": 1},
                               charms=[charms.QUIVER])
    scene.echo.tier = ECHO_TIER_MURKY
    keeper = scene.merchant.keeper
    scene.player.body.set_feet(keeper.x - 15, keeper.feet_y)
    scene.camera.snap_to(keeper.x, keeper.feet_y)
    press(Action.INTERACT)
    assert scene.merchant.open
    press(Action.UP)
    press(Action.UP)
    assert stock(12)[scene.merchant.index] == merchant.IRON_KNOT
    press(Action.CONFIRM)
    assert charms.IRON_KNOT in scene.player.charms
    press(Action.CONFIRM)
    assert scene.save_data.gold == 720 and scene.merchant.open
    press(Action.DOWN)
    assert stock(12)[scene.merchant.index] == merchant.FAINT_ECHO
    print("OK B12 gezgininde gezinme, satın alma ve ikinci ödemeyi engelleme")


def screenshots(scene: Chapter12Scene) -> None:
    folder = ROOT / "build" / "testshots" / "codex"
    folder.mkdir(parents=True, exist_ok=True)
    surface = pygame.Surface(SIZE).convert()
    scene.toast_frames = 0
    for lang in ("tr", "en"):
        i18n.set_language(lang)
        scene.draw(surface)
        pygame.image.save(surface, folder / f"shop_12_{lang}.png")


def main() -> None:
    test_stock()
    assert write_save(SaveData(chapter=12))
    game = Game()
    try:
        game.scenes.set_root(Chapter12Scene, transition=False, character="rey")
        game.scenes._flush()
        scene = game.scenes.current
        assert isinstance(scene, Chapter12Scene) and scene.merchant is not None
        test_layout(game)
        test_keeper(scene)
        if "--shots" in sys.argv:
            screenshots(scene)
        scene.player.charms.clear()
        test_purchase(scene)
        test_effects(scene)
    finally:
        game.shutdown()


if __name__ == "__main__":
    main()
