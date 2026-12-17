"""Akici animasyon - 8 FPS kurali gevsedi, zamanlama bozulmadi.

Arda (25.09.2026): *"8 fps kuralini oyunu bozmadan dikkatlice
gecebilirsin, akici ve guzel gozuken animasyonlar yap."* Iki soz var ve
ikisi de burada olculuyor:

  1. **Oyun bozulmadi.** Zamanla surulen her durumun TOPLAM suresi
     eskisiyle ayni (`animator.DURATIONS`): dusmanlar saldiri/hasari
     zamanla oynatiyor, poz sayisi artip sure uzasaydi savurus vurustan
     geri kalirdi. Dovus kare degerleri (`CLAUDE.md` 7) zaten zincirde;
     animasyon onlari okumuyor, onlar animasyonu suruyor.
  2. **Daha akici.** Hizli eylemler (kacinma, ziplama, hasar, saldiri)
     ilerlemeyle suruluyor ve eylem boyunca GERCEKTEN birden cok poz
     gosteriyor.

Calistir:
    python tests/test_animation_flow.py
"""
from __future__ import annotations

import os
import sys
import tempfile
from collections.abc import Callable
from pathlib import Path
from unittest.mock import patch

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
os.environ.setdefault("SDL_AUDIODRIVER", "dummy")
os.environ["LORE_SAVE_DIR"] = tempfile.mkdtemp(prefix="lore_test_")

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from src.systems.save import SaveData, write_save  # noqa: E402

write_save(SaveData())

import pygame  # noqa: E402

pygame.display.init()
pygame.display.set_mode((64, 64))

from src.art import palette, sprite_override  # noqa: E402
from src.art.animation import ANIMATIONS, SWAY_NEUTRAL  # noqa: E402
from src.art.animator import DURATIONS, Animator, hold_for, sprite_set  # noqa: E402
from src.combat.hitbox import Hitbox, Team  # noqa: E402
from src.config import (DODGE_TOTAL_FRAMES, ENEMY_MIN_TELL_FRAMES, HITSTOP_KILL,
                        PLAYER_GROUND_ACCEL, PLAYER_RUN_SPEED, TILE_SIZE)
from src.core.game import Game  # noqa: E402
from src.entities.character_stats import REY, ARDO
from src.entities.enemy import EnemyState
from src.entities.enemies.archer import Archer
from src.entities.enemies.commander import Commander
from src.entities.enemies.shambler import Shambler
from src.entities.enemies.spearman import Spearman
from src.entities.player import Player
from src.scenes.combat_room import CombatRoomScene  # noqa: E402
from src.systems import abilities  # noqa: E402

failures: list[str] = []


def check(condition: bool, label: str, detail: str = "") -> None:
    print(("OK " if condition else "!! ") + label + (f"  ({detail})" if detail else ""))
    if not condition:
        failures.append(label)


# Eski (poz sayisi, bekleme) - 25.09.2026 oncesi. Sure = carpim.
BEFORE = {"idle": (6, 9), "run": (8, 5), "attack1": (5, 7), "attack2": (5, 7),
          "attack3": (5, 7), "hurt": (2, 7), "dodge": (2, 7), "jump": (1, 16)}


def frames_to_finish(name: str, state: str) -> int:
    """Zamanla surulen tek seferlik bir durum kac karede son poza variyor."""
    animator = Animator(name)
    animator.play(state)
    last = len(animator.frames[state]) - 1
    for frame in range(1, 400):
        animator.update()
        if animator.index >= last:
            return frame
    return -1


def frames_per_loop(name: str, state: str) -> int:
    """Dongunun bir turu kac kare: son pozdan ilk poza SARDIGI an."""
    animator = Animator(name)
    animator.play(state)
    previous = animator.index
    for frame in range(1, 400):
        animator.update()
        if animator.index < previous:
            return frame
        previous = animator.index
    return -1


def check_durations() -> None:
    print("--- toplam sure eskisiyle ayni ---")
    for state, (count, hold) in BEFORE.items():
        check(DURATIONS.get(state) == count * hold,
              f"{state}: sure {count}x{hold}={count * hold} kare korunuyor",
              str(DURATIONS.get(state)))
    for state in ("attack1", "attack3", "hurt"):
        n = len(Animator("shambler").frames[state])
        old_count, old_hold = BEFORE[state]
        # Eski sistemde son poza (count-1) x hold karede variliyordu.
        want = DURATIONS[state] - round(hold_for(state, n))
        got = frames_to_finish("shambler", state)
        check(abs(got - want) <= 1,
              f"dusman {state}: son poza ayni zamanda variyor",
              f"{got} kare (beklenen ~{want}, eskiden "
              f"{(old_count - 1) * old_hold})")
    for state in ("idle", "run"):
        got = frames_per_loop("rey_armed", state)
        check(abs(got - DURATIONS[state]) <= 1,
              f"{state} dongusunun temposu ayni", f"{got} kare")
        check(frames_per_loop("shambler", state) == DURATIONS[state],
              f"düşman {state} tam tur süresi değişmedi")


def check_pose_counts() -> None:
    print("\n--- hizli eylemlerde daha cok poz ---")
    for state, minimum in (("dodge", 6), ("jump", 3), ("hurt", 4),
                           ("attack1", 7), ("attack2", 7), ("attack3", 7)):
        count = ANIMATIONS[state][1]
        check(count >= minimum, f"{state}: en az {minimum} poz", str(count))
    check("brake" in ANIMATIONS and not ANIMATIONS["brake"][2],
          "fren (kosudan durus) gecis pozu var, dongusel degil")


def check_sway() -> None:
    for name in ("jet", "jet_unarmed", "kalachev"):
        animator = Animator(name)
        if sprite_override.has_strips(name):
            # AI seridi kumasi karenin icinde ciziyor (`animator.sway_levels`
            # 1 donuyor): sallanma varyanti yok, kumas bosta/kosu karelerinde.
            idle = {pygame.image.tobytes(f, "RGBA") for f in sprite_set(name)["idle"]}
            check(animator.levels == 1 and len(idle) >= 2,
                  f"{name}: AI seridi, kumas hareketi karelerin icinde", f"{len(idle)} bosta poz")
            continue
        frames = [sprite_set(name, i)["idle"][0] for i in range(animator.levels)]
        check(len({pygame.image.tobytes(f, "RGBA") for f in frames}) == 3,
              f"{name} üç ayrı kumaş pozu")
        with patch("src.art.animator.build_animation", side_effect=AssertionError), \
                patch("src.art.animator.build_sprite_set", side_effect=AssertionError):
            animator.play("run")
            for _ in range(12):
                animator.update()
                animator.render(1, shadow=name != "kalachev")
            check(animator.sway_index > SWAY_NEUTRAL, f"{name} koşuda savruluyor")
            animator.play("idle")
            for _ in range(30):
                animator.update()
            check(animator.sway_index == SWAY_NEUTRAL, f"{name} duruşta yatışıyor")


def check_start(scene: CombatRoomScene) -> None:
    for stats in (REY, ARDO):
        player = Player(scene, 100, 208, stats)
        player.body.grounded = True
        expected = 0.0
        seen = []
        for _ in range(12):
            scene.game.input.begin_frame()
            scene.game.input.handle_event(pygame.event.Event(pygame.KEYDOWN, key=pygame.K_RIGHT))
            scene.game.input.end_frame()
            player.update()
            expected = min(PLAYER_RUN_SPEED * stats.move_multiplier,
                           expected + PLAYER_GROUND_ACCEL)
            assert player.body.vx == expected
            state, index = player.animator.visible_pose
            if state == "run_start":
                seen.append(index)
        check(sorted(set(seen)) == list(range(4)) and seen == sorted(seen)
              and state == "run", f"{stats.name} ilk adım ve tam hız", str(seen))
        scene.game.input.begin_frame()
        scene.game.input.handle_event(pygame.event.Event(pygame.KEYUP, key=pygame.K_RIGHT))
        scene.game.input.handle_event(pygame.event.Event(pygame.KEYDOWN, key=pygame.K_LEFT))
        scene.game.input.end_frame()
        with patch.object(player.animator, "render", wraps=player.animator.render) as render:
            for _ in range(3):
                player.update()
                player.draw(scene.game.canvas, (0, 0))
            poses = [c.kwargs["pose"] for c in render.call_args_list]
            check(poses == [("pivot", 0), None, None], f"{stats.name} tek kare pivot")
        scene.game.input.handle_event(pygame.event.Event(pygame.KEYUP, key=pygame.K_LEFT))
        scene.game.input.end_frame()


def check_guards(scene: CombatRoomScene) -> None:
    """Kendi oynatıcısını ilerletmeyen üç tipin ekrana gelen kareleri."""
    for cls in (Archer, Spearman, Commander):
        enemy = cls(scene, 12 * TILE_SIZE, 13 * TILE_SIZE)
        for state, vx in (("idle", 0.0), ("run", 1.0)):
            enemy.body.vx = vx
            seen = []
            for tick in range(DURATIONS[state] + 1):
                enemy.frames = tick
                enemy.draw(scene.game.canvas, (0, 0))
                seen.append(enemy.last_render[0])
            count = len(enemy.animator.frames[state])
            check(len(set(seen)) == count and seen[0] is seen[-1],
                  f"{cls.__name__} {state} zamanında sarıyor", f"{count} poz")


def check_tell(scene: CombatRoomScene) -> None:
    for cls in (Shambler, Archer):
        enemy = cls(scene, 12 * TILE_SIZE, 13 * TILE_SIZE)
        enemy._begin_tell()
        poses = []
        shapes = set()
        with patch.object(enemy.animator, "render", wraps=enemy.animator.render) as render:
            for _ in range(enemy.tell_frames):
                assert enemy.state is EnemyState.TELL
                enemy.draw(scene.game.canvas, (0, 0))
                image = enemy.last_render[0]
                poses.append(render.call_args.kwargs["pose"])
                shapes.add(pygame.surfarray.array_alpha(image).tobytes())
                if enemy.state_frames == 0 or enemy.tell_progress > 0.65:
                    assert enemy.tell_colour() in colours(image)
                enemy.update()
        check(len(poses) >= ENEMY_MIN_TELL_FRAMES and enemy.state is EnemyState.ATTACK
              and sorted(set(poses)) == [("tell", i) for i in range(7)]
              and poses == sorted(poses) and len(shapes) >= 7,
              f"{cls.__name__} hazırlık, renk ve siluet", f"{len(poses)} kare")


def colours(image: pygame.Surface) -> set[tuple[int, int, int]]:
    rgb = pygame.surfarray.array3d(image)
    return {tuple(c) for c in rgb[pygame.surfarray.array_alpha(image) > 0]}


def check_impact(scene: CombatRoomScene) -> None:
    pair = [Shambler(scene, 12 * TILE_SIZE, 13 * TILE_SIZE) for _ in range(2)]
    enemy, control = pair
    for target in pair:
        box = Hitbox(target.body.rect, 1, None, Team.ENEMY, knockback=3, poise_damage=3)
        result = target.take_damage(box, (1, 0))
        scene.on_hit(box, target, result, (1, 0))
    shown = []
    distances = []
    for tick in range(10):
        enemy.draw(scene.game.canvas, (tick, 0))
        image, (x, _) = enemy.last_render
        shown.append(x + image.get_width() // 2)
        distances.append(enemy.body.center_x)
        for actor in pair:
            actor.update()
        assert enemy.body.feet == control.body.feet
        assert (enemy.body.vx, enemy.body.vy) == (control.body.vx, control.body.vy)
    check(shown[0] == shown[1] < shown[2] and shown == sorted(shown)
          and shown[-1] == distances[-1] and distances[1] > distances[0],
          "iki kare asılı, sonra aynı fizik ve mesafe", f"{shown} / {distances}")

    scene.enemies = [enemy]
    scene.hitboxes.spawn(Hitbox(enemy.body.rect, enemy.health, None, Team.ENEMY))
    scene.hitboxes.update({Team.ENEMY: scene.enemies, Team.PLAYER: [scene.player]})
    assert enemy.dead and scene.game.frozen
    enemy.draw(scene.game.canvas, (0, 0))
    check(colours(enemy.last_render[0]) == {palette.role("enemy_tell")},
          "öldürücü vuruşta yalnız tehlike rengi")
    for _ in range(HITSTOP_KILL):
        scene.game.real_frame += 1
        scene.game._step()
        scene.game.canvas.fill(palette.color("ink"))
        enemy.draw(scene.game.canvas, (0, 0))
        assert enemy.last_render is None
        assert len(set(pygame.surfarray.array2d(scene.game.canvas).ravel())) == 1
    check(not scene.game.frozen, "tek siluet, öldürücü hitstop hâlâ 12 kare")


def check_player_flow() -> None:
    print("\n--- oyuncu: eylem boyunca pozlar akiyor ---")
    game = Game()
    game.scenes.set_root(CombatRoomScene, transition=False)
    game.scenes._flush()
    scene = game.scenes.current
    scene.enemies = []
    player = scene.player
    player.grant(abilities.SWORD)
    player.grant(abilities.DODGE)

    def step(press: tuple[int, ...] = (), release: tuple[int, ...] = (),
             count: int = 1) -> None:
        for index in range(count):
            game.input.begin_frame()
            if index == 0:
                for key in press:
                    game.input.handle_event(
                        pygame.event.Event(pygame.KEYDOWN, key=key))
                for key in release:
                    game.input.handle_event(
                        pygame.event.Event(pygame.KEYUP, key=key))
            game.input.end_frame()
            scene.update()

    check_start(scene)
    check_actions(scene, step)
    check_brake(scene, step)
    check_guards(scene)
    check_tell(scene)
    check_impact(scene)
    game.shutdown()


def expected_poses(player, state: str, minimum: int) -> int:
    """Prosedurel ara poz sayisi ya da AI seridinin BUTUN pozlari.

    AI seridi (`sprite_override`, `CLAUDE.md` §6) daha az ama daha guclu
    anahtar poz tasiyor (kacinma 4, ziplama 2, hasar 3 - savurma izi
    karenin icinde). O zaman akis kurali: seridin her pozu sirayla
    gorunuyor, hicbiri atlanmiyor.
    """
    return min(minimum, len({id(f) for f in player.animator.frames.get(state, ())}))


def check_actions(scene: CombatRoomScene, step: Callable[..., None]) -> None:
    player = scene.player
    step(count=10)
    seen: list[int] = []
    step(press=(pygame.K_LSHIFT,))
    for _ in range(DODGE_TOTAL_FRAMES):
        if player.animator.state == "dodge":
            seen.append(player.animator.index)
        step(release=(pygame.K_LSHIFT,))
    want = expected_poses(player, "dodge", 6)
    check(len(set(seen)) >= want, f"kacinma boyunca en az {want} farkli poz",
          str(sorted(set(seen))))
    check(seen == sorted(seen), "kacinma pozlari geri sarmiyor (ilerlemeyle)")

    step(count=30)
    step(press=(pygame.K_SPACE,))
    jump: list[int] = []
    landing = []
    for _ in range(80):
        if player.animator.state == "jump":
            jump.append(player.animator.index)
        if player.animator.state == "land":
            landing.append(player.animator.sway_index)
        step()
    want = expected_poses(player, "jump", 3)
    check(len(set(jump)) >= max(2, want), "ziplama kalkistan tepeye birden cok poz",
          str(sorted(set(jump))))
    step(release=(pygame.K_SPACE,), count=20)

    if player.animator.levels > 1:
        check(landing[:3] == [2, 2, 2] and player.animator.sway_index == SWAY_NEUTRAL,
              "inişte kumaş gecikmeli oturuyor", str(landing))
    else:
        # AI seridinde kumas karenin icinde: inis pozlari oynuyor, yay yok.
        check(bool(landing) and set(landing) == {SWAY_NEUTRAL},
              "inişte AI iniş pozları oynuyor (kumaş karede)", str(landing))
    scene.hitboxes.spawn(Hitbox(rect=player.body.rect.inflate(4, 4),
                                damage=5, owner=None, targets=Team.PLAYER,
                                active_frames=1))
    hurt: list[int] = []
    for _ in range(16):
        step()
        if player.animator.state == "hurt":
            hurt.append(player.animator.index)
    want = expected_poses(player, "hurt", 4)
    check(len(set(hurt)) >= max(3, want), "hasar: darbe, savrulma, toparlanma",
          str(sorted(set(hurt))))


def check_brake(scene: CombatRoomScene, step: Callable[..., None]) -> None:
    player = scene.player
    step(count=60)
    step(press=(pygame.K_RIGHT,), count=30)
    marks_before = scene.decals.count
    step(release=(pygame.K_RIGHT,))
    check(player.brake_frames > 0, "tam hizdan durunca fren basliyor")
    brake: list[int] = []
    for _ in range(player.brake_animation_frames):
        if player.animator.state == "brake":
            brake.append(player.animator.index)
        step()
    # Fren belirgin olsun diye uzadi (Arda 25.09.2026, "1 olsun") ama
    # YALNIZCA GORSEL: surtunme ayni, poz fren suresine yayiliyor.
    check(len(set(brake)) >= 4 and brake == sorted(brake),
          "fren: kayis ve toparlanma, pozlar ileri akiyor",
          str(sorted(set(brake))))
    check(scene.decals.count == marks_before + 1,
          "zeminde tek bir surtunme izi (leke butcesini yemiyor)",
          f"{scene.decals.count - marks_before}")
    step(count=30)
    step(press=(pygame.K_RIGHT, pygame.K_LCTRL), count=3)
    check(player.animator.visible_pose[0] == "run", "sessiz adımda koşu kalkışı yok")
    step(count=17)
    step(release=(pygame.K_RIGHT,))
    check(player.brake_frames == 0, "yavas yuruyusten durmak fren degil")


def main() -> int:
    check_durations()
    check_pose_counts()
    check_sway()
    check_player_flow()
    print("\n=== SONUC ===")
    if failures:
        print(f"{len(failures)} BASARISIZ:")
        for item in failures:
            print(f"  - {item}")
        return 1
    print("Animasyon akici, zamanlama eskisiyle ayni.")
    return 0


raise SystemExit(main())
