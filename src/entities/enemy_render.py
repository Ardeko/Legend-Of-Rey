"""Dusman cizimi - uc kip: sprite, siluet, kutu.

Davranis `enemy.py`'de, cizim burada (CLAUDE.md 11: dosya basina tek
sorumluluk).

**Can bari yok** (CLAUDE.md 7). Durum uc kanaldan birden okunur:
  renk    - tell'de tehlike rengi, sendelemede acilma, az canda koyulasma
  siluet  - tell'de kabarma (renk gormeyen oyuncu icin sart)
  hareket - sendeleyen durur, yaralanan yavaslar

Tek kanala guvenmek erisilebilirligi bitirir: renk korlugu olan oyuncu
tell'i kacirir ve olum haksiz hissettirir.
"""
from __future__ import annotations

import pygame

from src.art import contact_shadow, palette, rimlight
from src.art.animator import DURATIONS
from src.config import (ENEMY_WALK_THRESHOLD, HIT_FLASH_FRAMES, HIT_HANG_FRAMES,
                        HIT_OFFSET_LIMIT, HIT_SLIDE_FRAMES)
from src.entities.enemy import Enemy, EnemyState

# Tell parlamasi nabiz atar - sabit renk "acik/kapali" gibi okunur,
# nabiz "yaklasiyor" gibi okunur.
TELL_PULSE_PERIOD = 6


def _enemy_pose(enemy: Enemy) -> tuple[str, int] | None:
    """Hazırlıkta savuruşu gösterme. Özel saldırılar kendi pozunu korur."""
    animator = enemy.animator
    if "tell" not in animator.frames:
        return None
    if enemy.state is EnemyState.TELL:
        count = len(animator.frames["tell"])
        return "tell", min(count - 1, int(enemy.tell_progress * count))
    # Bu üç muhafız Animator.update çağırmıyor. Yeniden çizim ve hitstop
    # döngüyü ilerletmesin diye düşmanın kendi saatini kullan.
    if animator.character in ("archer", "spearman", "commander"):
        if enemy.state is EnemyState.ATTACK:
            return "tell", len(animator.frames["tell"]) - 1
        state = "run" if abs(enemy.body.vx) > ENEMY_WALK_THRESHOLD else "idle"
        count = len(animator.frames[state])
        return state, enemy.frames % DURATIONS[state] * count // DURATIONS[state]
    return None


def _impact_offset(enemy: Enemy, offset: tuple[int, int]) -> tuple[int, int]:
    """Temasta iki kare sabitle, ardından gövdeyle aradaki farkı söndür."""
    if not isinstance(enemy, Enemy) or getattr(enemy, "hanging", False):
        return offset
    # Hitstop sırasında aynı kare birçok kez çizilebilir. Konumu dünya
    # uzayında tutmak kamera sarsıntısının da donmasını engeller.
    if enemy.flash.frames_left == HIT_FLASH_FRAMES:
        enemy._impact_origin = (enemy.frames, enemy.body.feet)
    origin = getattr(enemy, "_impact_origin", None)
    if origin is None:
        return offset
    frame, (x, y) = origin
    age = enemy.frames - frame
    if age >= HIT_HANG_FRAMES + HIT_SLIDE_FRAMES:
        enemy._impact_origin = None
        return offset
    lag = (1.0 - max(0, age + 1 - HIT_HANG_FRAMES) / HIT_SLIDE_FRAMES) ** 3
    dx = max(-HIT_OFFSET_LIMIT, min(HIT_OFFSET_LIMIT, enemy.body.center_x - x))
    dy = max(-HIT_OFFSET_LIMIT, min(HIT_OFFSET_LIMIT, enemy.body.bottom - y))
    return offset[0] + round(dx * lag), offset[1] + round(dy * lag)


def draw_enemy(enemy: Enemy, surface: pygame.Surface,
               offset: tuple[int, int]) -> None:
    rect = enemy.body.rect.move(-offset[0], -offset[1])

    if enemy.scene.game.box_mode:
        _draw_box(enemy, surface, rect)
        _draw_tell_marker(enemy, surface, rect)
        enemy.draw_extra(surface, offset)
        return

    if getattr(enemy, "animator", None) is None:
        _draw_box(enemy, surface, rect)
        enemy.draw_extra(surface, offset)
        return

    # Öldürücü hitstop boyunca fizik saati durur. Siluet yalnız ilk çizimde
    # görünür, sonra sahnenin mevcut parçacıkları kalır.
    killed = enemy.state is EnemyState.DEAD and enemy.flash.active
    camera = offset
    if killed:
        # Aynı görüntü karesi iki defa istenirse ikisi de aynı olmalı.
        frame = enemy.scene.game.real_frame
        if getattr(enemy, "_kill_frame", frame) != frame:
            enemy.last_render = None
            return
        enemy._kill_frame = frame
    else:
        offset = _impact_offset(enemy, offset)
    _draw_sprite(enemy, surface, offset, camera, killed)
    if not killed:
        rect = enemy.body.rect.move(-offset[0], -offset[1])
        _draw_tell_marker(enemy, surface, rect)
        enemy.draw_extra(surface, offset)


def _draw_sprite(enemy: Enemy, surface: pygame.Surface,
                 offset: tuple[int, int], camera: tuple[int, int], killed: bool) -> None:
    ox, oy = offset
    # İz sürme ve sahte suret saydamlığı birlikte uygulanır.
    opacity = ((1.0 - getattr(enemy.scene, "enemy_fade", 0.0))
               * getattr(enemy, "render_alpha", 1.0))
    squash = _combined_squash(enemy)
    colour, strength = (palette.role("enemy_tell"), 1.0) if killed else _tint(enemy)
    image = enemy.animator.render(
        enemy.facing,
        pose=_enemy_pose(enemy),
        flash=enemy.flash.active and not killed,
        squash=squash,
        silhouette_mode=enemy.scene.game.silhouette_mode and not killed,
        tint_colour=colour,
        tint_strength=strength,
        alpha=max(0, min(255, int(255 * opacity))),
        shadow=False,
    )
    if image is None:
        _draw_box(enemy, surface, enemy.body.rect.move(-ox, -oy))
        return

    foot = enemy.sprite_foot_y * squash[1]
    position = (int(enemy.body.center_x - image.get_width() * 0.5) - ox,
                int(enemy.body.bottom - foot) - oy)
    contact_shadow.draw(surface, enemy, offset, opacity)
    surface.blit(image, position)
    # Yanki gorusu konturu bu kareden cikariyor (ui/echo_view.py). Dunya
    # koordinatinda: kamera ayni karede kaymis olabilir.
    enemy.last_render = (image, (position[0] + camera[0], position[1] + camera[1]))
    if killed:
        return
    # Derinde golge kenarina ortamin rengi (`src/art/rimlight.py`).
    rimlight.draw(surface, image, position, getattr(enemy.scene, "rim_light", None),
                  foot_row=int(foot))
    # Mesale/ates o yone bakan kenari yakar (G2).
    lights = getattr(enemy.scene, "point_lights", None)
    if callable(lights):
        rimlight.draw_point(surface, image, position, lights(),
                            (enemy.body.center_x, enemy.body.center_y),
                            foot_row=int(foot))


def _combined_squash(enemy) -> tuple[float, float]:
    """Vurus squash'i ile tell kabarmasini birlestirir.

    Ikisi carpilir, birbirinin yerine gecmez: tell sirasinda vurus yiyen
    dusman hem kabarmis hem ezilmis gorunur, ikisi de dogru bilgi.
    """
    hit_x, hit_y = enemy.squash.current
    tell_x, tell_y = enemy.silhouette_scale()
    return (hit_x * tell_x, hit_y * tell_y)


# Renk ne kadar bassin? Tam 1.0 sprite'i tek renge duzlestirir - kisa
# suren bir olay icin dogru, kalici bir durum icin degil.
TELL_TINT_STRENGTH = 0.85       # Tell kisa surer, guclu bassin
STAGGER_TINT_STRENGTH = 0.55    # Sendeleme birkac kare
LOW_HEALTH_TINT_STRENGTH = 0.55 # Olene kadar surer - siluet kaybolmasin.
                                # 0.30 denendi: saglam dusmandan ayirt
                                # edilemiyordu, yani hicbir bilgi vermiyordu.


def _tint(enemy) -> tuple[palette.RGB | None, float]:
    """(renk, siddet). Renk None ise sprite oldugu gibi cizilir."""
    if enemy.flash.active:
        return None, 1.0                 # Vurus flasi her seyi ezer
    if enemy.state is EnemyState.TELL:
        # Nabiz: tell ilerledikce hizlanmiyor ama parlaklik artiyor.
        phase = (enemy.state_frames // (TELL_PULSE_PERIOD // 2)) % 2
        if phase == 0 or enemy.tell_progress > 0.65:
            return enemy.tell_colour(), TELL_TINT_STRENGTH
        return None, 1.0
    if enemy.state is EnemyState.STAGGER:
        return palette.color("stone_light"), STAGGER_TINT_STRENGTH
    if enemy.health_ratio < 0.35:
        return palette.color("ink_soft"), LOW_HEALTH_TINT_STRENGTH
    return None, 1.0


def _draw_tell_marker(enemy, surface: pygame.Surface,
                      rect: pygame.Rect) -> None:
    """Basin ustunde buyuyen tehlike cizgisi.

    Siluet degisimi + renk zaten var; bu ucuncu kanal kalabalikta ise
    yariyor - alti dusmanin arasinda hangisinin saldirdigi bir bakista
    goruluyor.
    """
    if enemy.state is not EnemyState.TELL:
        return
    width = max(2, int(12 * enemy.tell_progress))
    x = rect.centerx - width // 2
    y = rect.top - 5
    surface.fill(enemy.tell_colour(), (x, y, width, 2))


def _draw_box(enemy, surface: pygame.Surface, rect: pygame.Rect) -> None:
    """Kutu kipi: sanat yok, dovusun kendisi okunuyor mu diye bak."""
    scale_x, scale_y = _combined_squash(enemy)
    if scale_x != 1.0 or scale_y != 1.0:
        width = max(2, int(rect.width * scale_x))
        height = max(2, int(rect.height * scale_y))
        rect = pygame.Rect(rect.centerx - width // 2,
                           rect.bottom - height, width, height)
    surface.fill(_box_colour(enemy), rect)
    pygame.draw.rect(surface, palette.outline(), rect, 1)

    # Bakis yonu - kutuda yon okunabilmeli.
    marker_x = rect.right - 3 if enemy.facing > 0 else rect.left
    surface.fill(palette.color("ink"), (marker_x, rect.top + 2, 3, 3))


def _box_colour(enemy) -> palette.RGB:
    if enemy.flash.active:
        return palette.role("hit_flash")
    if enemy.state is EnemyState.TELL:
        return enemy.tell_colour()
    if enemy.state is EnemyState.STAGGER:
        return palette.color("stone_light")
    if enemy.state is EnemyState.ATTACK:
        return palette.color("danger_bright")
    # Can azaldikca koyulasir - bar olmadan da durum okunsun.
    base = palette.color(enemy.body_colour)
    if enemy.health_ratio < 0.35:
        return palette.color("ink_soft")
    return base
