"""Kural tilsimlari (Faz 4, 16.12.2026) - gorev ve kasa odulleri.

Arda'nin sectigi yedi tilsim; her biri bir kurali bozuyor (gdd §6):

  Zincir Halkasi   combo kopunca yariya iner
  Kul Bilegi       5+ combo'da vurus tutusturur (hitstop'suz tik)
  Kan Bagi         oldurme can verir
  Donen Ok         oldurme ok verir
  Durgun Su        vurusun icinden kacininca dunya yavaslar (Yanki'siz)
  Kalachev'in Pelerini  gec fark edilir, fark etmeyen sendeler (boss haric)
  Pasli Anahtar    bulunmamis gizli sandik yakinsa titrer

Calistir:
    python tests/test_rule_charms.py
"""
from __future__ import annotations

import os
import sys
import tempfile
from pathlib import Path

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
os.environ.setdefault("SDL_AUDIODRIVER", "dummy")
os.environ["LORE_SAVE_DIR"] = tempfile.mkdtemp(prefix="lore_rulecharms_")

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

import pygame  # noqa: E402

from src.combat.combo import ComboCounter  # noqa: E402
from src.combat.hitbox import Hitbox, Team  # noqa: E402
from src.config import (  # noqa: E402
    BLOOD_BOND_HEAL, EMBER_WRIST_DAMAGE, EMBER_WRIST_FRAMES, EMBER_WRIST_TICK,
    ENEMY_SIGHT_RANGE, KALACHEV_CLOAK_SIGHT_SCALE, STILL_WATER_FRAMES,
)
from src.core.game import Game  # noqa: E402
from src.entities.enemies.shambler import Shambler  # noqa: E402
from src.systems import charms, consumables  # noqa: E402
from src.systems.save import SaveData, write_save  # noqa: E402

failures: list[str] = []


def check(condition: bool, label: str, detail: str = "") -> None:
    print(("OK " if condition else "!! ") + label
          + (f"  ({detail})" if detail else ""))
    if not condition:
        failures.append(label)


def open_scene(game: Game, chapter: int, character: str):
    import importlib
    module = importlib.import_module(f"src.scenes.chapter{chapter:02d}")
    cls = getattr(module, f"Chapter{chapter:02d}Scene")
    write_save(SaveData(chapter=chapter, character=character))
    game.scenes.set_root(cls, transition=False, character=character)
    game.scenes._flush()
    return game.scenes.current


def spawn_shambler(scene, dx: float = 40.0) -> Shambler:
    body = scene.player.body
    enemy = Shambler(scene, body.center_x + dx, body.feet[1] - 16)
    scene.enemies.append(enemy)
    return enemy


def sword_box(scene, enemy, damage: int = 1) -> Hitbox:
    return Hitbox(rect=pygame.Rect(enemy.body.rect), damage=damage,
                  owner=scene.player, targets=Team.ENEMY,
                  knockback=0.0, knockback_up=0.0, poise_damage=0)


def test_chain_link() -> None:
    print("--- Zincir Halkasi ---")
    plain = ComboCounter()
    for _ in range(8):
        plain.register_hit()
    plain.reset()
    check(plain.count == 0, "tilsimsiz: kopunca sifir (eski kural)")
    linked = ComboCounter(keep_ratio=0.5)
    for _ in range(8):
        linked.register_hit()
    linked.reset()
    check(linked.count == 4, "tilsimla: 8 -> 4", str(linked.count))
    crossed = linked.register_hit()
    check(crossed == [] or min(crossed) > 4,
          "kalan sayinin altindaki esik yeniden 'asilmiyor'", str(crossed))


def test_on_scene(game: Game) -> None:
    scene = open_scene(game, 5, "ardo")
    player = scene.player

    print("\n--- Kalachev'in Pelerini ---")
    base = player.sight_scale
    player.equip(charms.KALACHEV_CLOAK)
    check(abs(player.sight_scale - base * KALACHEV_CLOAK_SIGHT_SCALE) < 1e-6,
          "fark edilme menzili carpiliyor",
          f"{player.sight_scale:.2f} x {ENEMY_SIGHT_RANGE}")
    enemy = spawn_shambler(scene)
    enemy.aware = False
    result = enemy.take_damage(sword_box(scene, enemy), (1.0, 0.0))
    check(result.staggered and enemy.stagger_frames > 0,
          "fark etmeyen dusman sendeledi")
    enemy.stagger_frames = 0
    result = enemy.take_damage(sword_box(scene, enemy), (1.0, 0.0))
    check(not result.staggered, "fark eden dusman sendelemiyor (poise 0)")

    print("\n--- Kul Bilegi ---")
    player.equip(charms.EMBER_WRIST)
    target = spawn_shambler(scene, dx=60.0)
    target.aware = True
    for _ in range(4):
        player.combo.register_hit()
    scene._on_charm_hit(target, type("R", (), {"killed": False})())
    check(target.burn_frames == 0, "4 combo'da tutusmuyor")
    player.combo.register_hit()
    scene._on_charm_hit(target, type("R", (), {"killed": False})())
    check(target.burn_frames == EMBER_WRIST_FRAMES, "5 combo'da tutustu")
    health = target.health
    target.body.vx = 0.7
    juice_before = scene.juice.hitstop.frames if hasattr(scene.juice, "hitstop") else None
    for _ in range(EMBER_WRIST_TICK):
        from src.combat import burn
        burn.update(target)
    check(target.health == health - EMBER_WRIST_DAMAGE,
          "bir tik = EMBER_WRIST_DAMAGE", f"{health} -> {target.health}")
    check(abs(target.body.vx - 0.7) < 1e-6, "tik dusmani durdurmuyor (geri itme geri alindi)")
    check(target.iframes == 0, "tik dokunulmazlik birakmiyor")
    if juice_before is not None:
        check(scene.juice.hitstop.frames == juice_before, "tik hitstop tetiklemiyor")

    print("\n--- Kan Bagi + Donen Ok ---")
    player.equip(charms.BLOOD_BOND)
    player.equip(charms.RETURNING_ARROW)
    player.health = player.max_health - 10
    arrows = consumables.count(scene.save_data, consumables.ARROW)
    scene._on_charm_hit(target, type("R", (), {"killed": True})())
    check(player.health == player.max_health - 10 + BLOOD_BOND_HEAL,
          "oldurme can verdi", str(player.health))
    check(consumables.count(scene.save_data, consumables.ARROW) == arrows + 1,
          "oldurme ok verdi")

    print("\n--- Durgun Su (Ardo, Yanki yok) ---")
    check(scene.echo is None, "Ardo'da Yanki yok")
    attacker = spawn_shambler(scene, dx=20.0)
    box = Hitbox(rect=pygame.Rect(player.body.rect), damage=5, owner=attacker,
                 targets=Team.PLAYER)
    scene.still_water_cooldown = 0
    player.charms.discard(charms.STILL_WATER)
    check(not scene.on_graze(box, player), "tilsimsiz: kacinma yavas dunya acmiyor")
    player.equip(charms.STILL_WATER)
    check(scene.on_graze(box, player), "tilsimla: kacinma kutuyu harcadi")
    check(scene.still_water_frames == STILL_WATER_FRAMES, "dunya yavasladi")
    check(not scene.on_graze(box, player), "bekleme suresi icinde ikinci kez yok")
    slowed = sum(scene._echo_slowed() or 0 for scene.game.frame in range(10))
    check(slowed == 5, "dusmanlar iki karede bir ilerliyor", str(slowed))


def test_rusted_key(game: Game) -> None:
    print("\n--- Pasli Anahtar ---")
    scene = open_scene(game, 5, "rey")
    secret = [c for c in scene.chests if c.secret]
    check(bool(secret), "B5'te gizli sandik var")
    if not secret:
        return
    chest = secret[0]
    scene.player.body.set_feet(chest.x - 100, chest.feet_y)
    check(scene._nearest_secret() is not None, "100 px'te sir duyuluyor")
    scene.player.body.set_feet(chest.x - 400, chest.feet_y)
    check(scene._nearest_secret() is None, "400 px'te duyulmuyor")
    scene.player.body.set_feet(chest.x - 100, chest.feet_y)
    chest.open()
    check(scene._nearest_secret() is None, "acilmis sandik susuyor")


def main() -> int:
    pygame.init()
    test_chain_link()
    game = Game()
    test_on_scene(game)
    test_rusted_key(game)
    print("\n--- dukkan ---")
    from src.systems import merchant
    sold = {offer.charm for offers in merchant._SPECIALS.values()
            for offer in offers}
    check(not (sold & charms.REWARD_ONLY), "odul tilsimlari tezgahta yok")
    print()
    print("SONUC:", "KIRIK " + str(failures) if failures else "HEPSI GECTI")
    return 1 if failures else 0


if __name__ == "__main__":
    sys.exit(main())
