"""Yanma - Kul Bilegi tilsiminin durumu (Faz 4, gdd §6 "Combo 5+ yakar").

## Neden ayri bir hasar yolu
Yanma tiki `HitboxManager`dan gecmiyor: oradan gecseydi her tik `on_hit`'i
tetiklerdi - 3 kare hitstop, sarsinti, combo sayaci. Yanan bir dusman
saniyede iki kez oyunu dondururdu. Tik dogrudan `take_damage` cagiriyor ve
darbenin **yan etkilerini geri aliyor**: geri itme (yon sifir oldugu icin
dusmani olduruyordu), dokunulmazlik kareleri (oyuncunun bir sonraki
vurusunu yutardi).

Olum yine `Enemy.die` -> `on_enemy_died`'den geciyor: altin, leke, ses
oyuncunun kendi vurusuyla ayni.
"""
from __future__ import annotations

import pygame

from src.combat.hitbox import Hitbox, Team
from src.config import EMBER_WRIST_DAMAGE, EMBER_WRIST_FRAMES, EMBER_WRIST_TICK

# Yanan dusmanin ustunden kac karede bir kor yukseliyor (gorunurluk).
EMBER_PUFF_STEP = 6
BURN_FLASH_FRAMES = 2


def ignite(enemy: object, source: object) -> bool:
    """Dusmani tutustur. Yaniyorsa sure **tazelenir**, ust uste binmez."""
    if getattr(enemy, "dead", True) or not hasattr(enemy, "burn_frames"):
        return False
    fresh = enemy.burn_frames <= 0
    enemy.burn_frames = EMBER_WRIST_FRAMES
    if fresh:
        enemy.burn_next = EMBER_WRIST_TICK
    enemy.burn_source = source
    return fresh


def update(enemy) -> None:
    """Her dusman karesinde bir kez (`Enemy.update`)."""
    if enemy.burn_frames <= 0 or enemy.dead:
        return
    enemy.burn_frames -= 1
    _puff(enemy)
    enemy.burn_next -= 1
    # Tik zamani geldi ama dusman dokunulmazsa (oyuncunun vurusu az once
    # degdi) bekle - tik kaybolmasin, bir sonraki uygun karede insin.
    if enemy.burn_next > 0 or enemy.invulnerable:
        return
    enemy.burn_next = EMBER_WRIST_TICK
    _tick(enemy)


def _tick(enemy) -> None:
    body = enemy.body
    velocity = (body.vx, body.vy)
    box = Hitbox(rect=pygame.Rect(body.rect), damage=EMBER_WRIST_DAMAGE,
                 owner=enemy.burn_source, targets=Team.ENEMY,
                 knockback=0.0, knockback_up=0.0, active_frames=1,
                 poise_damage=0)
    result = enemy.take_damage(box, (0.0, 0.0))
    if not result.hit or result.killed:
        return
    body.vx, body.vy = velocity
    enemy.iframes = 0
    # Kisa beyaz flas: tik okunsun ama vurus flasiyla (HIT_FLASH_FRAMES)
    # karismasin.
    enemy.flash.trigger(BURN_FLASH_FRAMES)
    particles = getattr(enemy.scene, "particles", None)
    if particles is not None:
        particles.burst(body.center_x, body.y + 4, 4, path="spark",
                        direction=(0.0, -1.0), speed=(0.4, 1.2),
                        life=(10, 20), gravity=-0.02)


def _puff(enemy) -> None:
    if enemy.burn_frames % EMBER_PUFF_STEP:
        return
    particles = getattr(enemy.scene, "particles", None)
    if particles is None:
        return
    body = enemy.body
    particles.burst(body.center_x, body.y + body.rect.height * 0.5, 1,
                    path="spark", direction=(0.0, -1.0), speed=(0.2, 0.6),
                    life=(10, 18), gravity=-0.03)
