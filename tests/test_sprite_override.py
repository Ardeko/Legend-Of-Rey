"""AI sprite seritleri: yukleme, palet, hiza, golge ve geri donus."""
from __future__ import annotations

import os
import sys
import tempfile
from pathlib import Path
from unittest.mock import patch

os.environ["LORE_SAVE_DIR"] = tempfile.mkdtemp(prefix="lore_sprite_override_")
os.environ["SDL_VIDEODRIVER"] = "dummy"
os.environ["SDL_AUDIODRIVER"] = "dummy"
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

import numpy as np  # noqa: E402
import pygame  # noqa: E402

pygame.display.init()
pygame.display.set_mode((1, 1))

from src.art import animator, palette, sprite_override  # noqa: E402
from src.art.animator import DURATIONS  # noqa: E402
from src.art.animation import CHARACTERS, build_animation  # noqa: E402
from src.config import TILE_SIZE  # noqa: E402

failures: list[str] = []
# Kaynak/Caller'in kullandigi bes durum (`source.py`, `caller.py`
# `_update_animation`). Biri eksik olsaydi boss iki stilde cizilirdi.
SOURCE_STATES = {"idle": 4, "attack1": 4, "attack3": 4, "hurt": 1, "death": 3}
# Silah bosta kafanin ustune cikabilir (dik mizrak) - `test_sprites.ARMED_ALLOWANCE`.
WEAPON_ALLOWANCE = 2


def check(condition: bool, label: str, detail: str = "") -> None:
    print(("OK " if condition else "!! ") + label + (f"  ({detail})" if detail else ""))
    if not condition:
        failures.append(label)


def _bottom(surface: pygame.Surface) -> int:
    ys, _xs = np.nonzero(pygame.surfarray.array_alpha(surface).T > 0)
    return int(ys.max())


def test_source_strips() -> None:
    print("\n--- Kaynak: AI seridi ---")
    animator.clear_cache()
    frames = animator.sprite_set("source", shadow=False)
    procedural = build_animation(CHARACTERS["source"], "idle", shadow=False)
    # Farkli kare sayisi = serit; suresi DURATIONS'ta olmayan durum (olum)
    # prosedurel kare sayisina YAYILIYOR ki toplam sure degismesin.
    distinct = {state: len({id(f) for f in frames[state]}) for state in SOURCE_STATES}
    check(distinct == SOURCE_STATES, "bes durumun besi seritten", str(distinct))
    death_proc = len(build_animation(CHARACTERS["source"], "death", shadow=False))
    check(len(frames["death"]) == death_proc,
          "olum prosedurel kare sayisina yayildi (sure ayni)",
          f"{len(frames['death'])} == {death_proc}")
    check(all(len(frames[s]) == n for s, n in SOURCE_STATES.items() if s in DURATIONS),
          "sureli durumlar kendi kare sayisinda (tutma len'den)")
    check(all(f.get_size() == procedural[0].get_size()
              for state in SOURCE_STATES for f in frames[state]),
          "hucre boyu prosedurelle ayni (96x96)")
    off = 0
    for state in SOURCE_STATES:
        for frame in frames[state]:
            rgb = pygame.surfarray.array3d(frame)
            alpha = pygame.surfarray.array_alpha(frame)
            colours = {tuple(int(c) for c in rgb[x, y])
                       for x, y in zip(*np.nonzero(alpha))}
            off += sum(1 for c in colours if palette.nearest(c) != c)
    check(off == 0, "butun pikseller 37 renk paletinde", str(off))
    gap = abs(_bottom(frames["idle"][0]) - _bottom(procedural[0]))
    check(gap <= 1, "ayak satiri prosedurel bostayla hizali", f"fark {gap}")
    # Seridi olmayan durum prosedurel kaliyor (kullanilmiyor ama atlas tam).
    check(len(frames["run"]) == len(build_animation(CHARACTERS["source"], "run",
                                                       shadow=False)),
          "seridi olmayan durum prosedurel")


def test_shadow() -> None:
    print("\n--- golge ---")
    animator.clear_cache()
    shadowed = animator.sprite_set("source", shadow=True)["idle"][0]
    bare = animator.sprite_set("source", shadow=False)["idle"][0]
    proc_with = build_animation(CHARACTERS["source"], "idle", shadow=True)[0]
    proc_without = build_animation(CHARACTERS["source"], "idle", shadow=False)[0]
    proc_shadow = ((pygame.surfarray.array_alpha(proc_with) > 0)
                   & (pygame.surfarray.array_alpha(proc_without) == 0))
    if not proc_shadow.any():
        check(shadowed.get_size() == bare.get_size(), "prosedurel golge yok - atla")
        return
    alpha = pygame.surfarray.array_alpha(shadowed)
    check(bool((alpha[proc_shadow] > 0).all()), "golge elipsi AI karesinin altinda")


def test_missing_and_bad() -> None:
    print("\n--- klasor yok / bozuk serit ---")
    with tempfile.TemporaryDirectory() as folder:
        with patch.object(sprite_override, "SPRITE_DIR", Path(folder)):
            sprite_override.clear_cache()
            frames = {"idle": [pygame.Surface((48, 40), pygame.SRCALPHA)]}
            check(sprite_override.apply("rey_armed", frames) is frames,
                  "klasor yoksa ayni set donuyor")
            target = Path(folder) / "rey_armed"
            target.mkdir()
            bad = pygame.Surface((50, 40), pygame.SRCALPHA)
            pygame.image.save(bad, str(target / "idle.png"))
            result = sprite_override.apply("rey_armed", frames)
            check(result["idle"] is frames["idle"], "bolunmeyen serit atlaniyor")
    sprite_override.clear_cache()
    animator.clear_cache()


def test_no_half_heroes() -> None:
    """`CLAUDE.md` §6: yarim karakter konmaz - klasoru olan varyantin HER durumu var."""
    print("\n--- kahramanlar: yarim karakter yok ---")
    from src.art.animation import pose_table
    folders = sorted(p for p in sprite_override.SPRITE_DIR.iterdir()
                     if p.is_dir() and p.name.startswith(("rey", "ardo")))
    for folder in folders:
        states = set(pose_table(folder.name))
        files = {path.stem for path in folder.glob("*.png")}
        check(states <= files, f"{folder.name}: {len(states)} durumun hepsi",
              ", ".join(sorted(states - files)) or "tam")
        frames = animator.sprite_set(folder.name, shadow=False)
        # Olcu SILAHSIZ govdeden: prosedurel kilicli Rey'in bostaki kilic
        # ucu ayagin altina sarkiyor (boy 33, ayak 38). Ona gore olculen ilk
        # AI seti %10 buyuk cikip zemine 3 piksel gomuluyordu - bu test o
        # sayilari "prosedurel butcede" diye geciriyordu.
        base = folder.name.split("_", 1)[0]
        proc = build_animation(CHARACTERS[base], "idle", shadow=False)[0]
        allowance = 1 + (WEAPON_ALLOWANCE if folder.name != base else 0)
        heights = [f.get_bounding_rect().height for f in frames["idle"]]
        limit = proc.get_bounding_rect().height + allowance
        check(max(heights) <= limit, f"{folder.name}: bosta boyu silahsiz govdeyle",
              f"{max(heights)} <= {limit}")
        gaps = {abs(_bottom(f) - _bottom(proc)) for f in frames["idle"]}
        check(max(gaps) <= 1, f"{folder.name}: ayak satiri prosedurel zeminde",
              f"fark {max(gaps)}")
    _check_tweens(folders)
    if not folders:
        print("   (henuz kahraman klasoru yok)")


def _check_tweens(folders: list[Path]) -> None:
    """Ara kare (`import_heroes.TWEEN`): bir karakterin varyantlari ayni akicilikta.

    Rey kilicla 8, baltayla 4 pozla vurmasin - silah degisince hareket
    kesiklesirse silah degil animasyon degismis gibi okunur. Ara kareli
    varyantta dovus satirlari prosedurel poz sayisinda (`ATTACK_POSES`).
    """
    from src.art.animation import ATTACK_POSES
    from tools.import_heroes import SHEETS, TWEENED
    for base in ("rey", "ardo"):
        counts = {}
        for folder in folders:
            if folder.name.split("_", 1)[0] != base:
                continue
            frames = animator.sprite_set(folder.name, shadow=False)
            counts[folder.name] = {state: len(frames[state]) for state, _n in SHEETS[TWEENED]}
        shapes = {tuple(sorted(c.items())) for c in counts.values()}
        check(len(shapes) <= 1, f"{base}: butun varyantlarda ayni dovus poz sayisi",
              str(sorted({n for c in counts.values() for n in c.values()})))
        keys_only = dict(SHEETS[TWEENED])
        for name, per_state in counts.items():
            if per_state != keys_only:
                check(all(n == ATTACK_POSES for n in per_state.values()),
                      f"{name}: ara kareli dovus {ATTACK_POSES} poz", str(per_state))


def test_no_half_cast() -> None:
    """Kadro (dusmanlar, Kalachev, Cemo, Jet): kullanilan her durum var, olcu ayni."""
    print("\n--- kadro: yarim karakter yok ---")
    from src.art.animation import VILLAGER_VARIANTS
    from src.entities import candle_keeper
    from tools.import_cast import BODY, CAST, USED
    found = [name for name in CAST if (sprite_override.SPRITE_DIR / name).is_dir()]
    required = {"rotted_one", "gaoler", "watcher", "keeper", *VILLAGER_VARIANTS}
    check(required <= set(found), "yeni kadro eksiksiz", str(required - set(found)))
    for name in found:
        folder = sprite_override.SPRITE_DIR / name
        files = {path.stem for path in folder.glob("*.png")}
        check(USED[name] <= files, f"{name}: kullanilan {len(USED[name])} durumun hepsi",
              ", ".join(sorted(USED[name] - files)) or "tam")
        check(files <= set(dict(CAST[name])), f"{name}: tablo disi durum yok",
              ", ".join(sorted(files - set(dict(CAST[name])))) or "yok")
        # Silahli Jet'in prosedurel kilic ucu ayagin altinda: olcu silahsizdan.
        if name == "keeper":
            proc = candle_keeper.procedural_body()
            frames = {"idle": [candle_keeper.body_image(0)]}
        else:
            proc = build_animation(CHARACTERS[BODY.get(name, name)], "idle", shadow=False)[0]
            frames = animator.sprite_set(name, shadow=False)
        raw = sprite_override.strips(name, proc.get_size())
        check(all(len(raw.get(key, [])) == count for key, count in CAST[name]),
              f"{name}: hücre ve kare sayıları doğru")
        if name in required and name != "keeper":
            check(all(state in raw and all(f in raw[state] for f in frames[state])
                      for state in USED[name]), f"{name}: oyun bütün pozları şeritten okuyor")
        # Olcek medyanla: ice aktarici da olcegi bosta karelerinin medyan
        # boyundan aliyor. Tek karenin dikelmesi (Tirmanan dogrulup
        # soluyor) poz, olcek kaymasi degil - ona 32 piksel siniri yetiyor.
        heights = sorted(f.get_bounding_rect().height for f in frames["idle"])
        median = heights[len(heights) // 2]
        limit = proc.get_bounding_rect().height + 1
        check(median <= limit, f"{name}: bosta boyu prosedurelle", f"{median} <= {limit}")
        if name not in {"rotted_one", "gaoler"}:
            check(heights[-1] <= 2 * TILE_SIZE, f"{name}: bosta 32 piksel sinirinda",
                  f"{heights[-1]}")
        gaps = {abs(_bottom(f) - _bottom(proc)) for f in frames["idle"]}
        check(max(gaps) <= 1, f"{name}: ayak satiri prosedurel zeminde", f"fark {max(gaps)}")
    pairs = [("jet", "jet_unarmed")]
    for first, second in pairs:
        check((first in found) == (second in found),
              f"{first}/{second} birlikte (ayni kisi iki stilde cizilmesin)")
    if not found:
        print("   (henuz kadro klasoru yok)")


if __name__ == "__main__":
    test_no_half_heroes()
    test_no_half_cast()
    test_source_strips()
    test_shadow()
    test_missing_and_bad()
    print("\n=== SONUC ===")
    if failures:
        print(f"{len(failures)} BASARISIZ:")
        for item in failures:
            print(f"  - {item}")
        raise SystemExit(1)
    print("AI seritleri yerinde, palet ici, hizali.")
