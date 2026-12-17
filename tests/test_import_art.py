"""`tools/import_art.py --zemin-sil`: kenara bagli duz zemin saydam, govdedeki koyu ton kalir.

`--soldur`: quantize oncesi soldurma - parlaklik korunur, doygunluk
duser, 0 hicbir seyi degistirmez (eski portreler ayni).

`--leke`: soldurma yalniz kucuk doygun lekelere - yuzdeki uc piksellik
turuncu leke ten olur, ayni renkteki buyuk atki yerinde kalir.
"""
from __future__ import annotations

import os
import sys
import tempfile
from pathlib import Path

os.environ["LORE_SAVE_DIR"] = tempfile.mkdtemp(prefix="lore_importart_")
os.environ["SDL_VIDEODRIVER"] = "dummy"
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import numpy as np  # noqa: E402
import pygame  # noqa: E402

from tools import import_art  # noqa: E402
from tools.imagelib import ensure_display, from_arrays, save  # noqa: E402

failures: list[str] = []


def check(condition: bool, label: str, detail: str = "") -> None:
    print(("OK " if condition else "!! ") + label + (f"  ({detail})" if detail else ""))
    if not condition:
        failures.append(label)


def test_backdrop() -> None:
    print("\n--- zemin: kenardan ulasilan duz zemin siliniyor ---")
    background = (16, 14, 26)                      # Codex'in #100E1A zemini
    rgb = np.zeros((96, 64, 3), dtype=np.uint8)
    rgb[:] = background
    rgb[40:, 12:52] = (64, 108, 58)                # palto (alt kenara degiyor)
    rgb[60:70, 24:40] = (22, 20, 30)               # paltonun ICINDE zemine yakin golge
    found = import_art._backdrop(rgb)
    check(bool(found[5, 5]) and bool(found[30, 2]), "kenardaki zemin siliniyor")
    check(not found[50, 20], "palto kaliyor")
    check(not found[65, 30].any(), "paltonun icindeki koyu golge KALIYOR (kenara bagli degil)")
    # Ucuc: dosyadan gecen yol alfa 0 veriyor, govde opak.
    out = Path(tempfile.mkdtemp()) / "p.png"
    src = out.with_name("src.png")
    save(from_arrays(rgb, np.full((96, 64), 255, np.uint8)), src)
    import_art.convert(src, out, 64, 96, report=False, backdrop=True)
    alpha = pygame.surfarray.array_alpha(pygame.image.load(str(out))).T
    check(alpha[5, 5] == 0 and alpha[65, 30] == 255 and alpha[50, 20] == 255,
          "cikti: zemin saydam, palto ve golgesi opak", f"{alpha[5, 5]} {alpha[65, 30]} {alpha[50, 20]}")
    import_art.convert(src, out, 64, 96, report=False)
    alpha = pygame.surfarray.array_alpha(pygame.image.load(str(out))).T
    check(alpha[5, 5] == 255, "secenek kapaliyken zemin dokunulmuyor (eski portreler ayni)")


def test_fade() -> None:
    print("\n--- soldurma: doygunluk duser, parlaklik kalir ---")
    rgb = np.zeros((4, 4, 3), dtype=np.uint8)
    rgb[:] = (255, 198, 96)                        # doygun altin (rim isigi)
    same = import_art.desaturate(rgb, 0.0)
    check(np.array_equal(same, rgb), "oran 0: hicbir sey degismiyor")
    faded = import_art.desaturate(rgb, 0.3).astype(np.float32)
    spread = lambda a: float(a[..., :].max(axis=-1).mean() - a.min(axis=-1).mean())
    check(spread(faded) < spread(rgb.astype(np.float32)) * 0.75,
          "oran 0.3: renk yayilimi en az %25 dustu",
          f"{spread(rgb.astype(np.float32)):.0f} -> {spread(faded):.0f}")
    weights = np.array([0.299, 0.587, 0.114], dtype=np.float32)
    before = float((rgb.astype(np.float32) * weights).sum(axis=-1).mean())
    after = float((faded * weights).sum(axis=-1).mean())
    check(abs(before - after) <= 1.0, "parlaklik (luma) korunuyor",
          f"{before:.1f} / {after:.1f}")
    grey = np.full((2, 2, 3), 90, dtype=np.uint8)
    check(np.array_equal(import_art.desaturate(grey, 0.5), grey),
          "gri piksel ayni kaliyor")


def test_spots() -> None:
    print("\n--- leke: kucuk doygun leke solar, buyuk ayni renk kalir ---")
    from src.art import palette
    skin = (154, 102, 74)                          # ten (flesh)
    loud = (240, 160, 70)                          # ham: turuncuya, soluk: tene duser
    rgb = np.zeros((20, 20, 3), dtype=np.uint8)
    rgb[:] = skin
    rgb[2:5, 2] = loud                             # 3 piksellik yuz lekesi
    rgb[10:16, 10:16] = loud                       # 36 piksellik atki
    alpha = np.full((20, 20), 255, dtype=np.uint8)
    raw, _, _ = import_art._quantize(rgb, alpha, 0.0, 0)
    loud_rgb = raw[12, 12].copy()
    names = {tuple(palette.color(n)) for n in import_art.LOUD_COLOURS}
    check(tuple(int(v) for v in loud_rgb) in names and (raw[3, 2] == loud_rgb).all(),
          "soldurmasiz: ikisi de ayni doygun renk (deneyin on sarti)",
          str(tuple(int(v) for v in loud_rgb)))
    flat, _, _ = import_art._quantize(rgb, alpha, 0.3, 0)
    check(not (flat[12, 12] == loud_rgb).all(),
          "duz soldurma atkiyi de siliyor (sorunun kendisi)")
    spot, _, _ = import_art._quantize(rgb, alpha, 0.3, 8)
    check(not (spot[3, 2] == loud_rgb).all(), "leke modu: yuz lekesi soldu",
          str(tuple(int(v) for v in spot[3, 2])))
    check((spot[12, 12] == loud_rgb).all(), "leke modu: buyuk atki doygun kaldi")
    check((spot[0, 0] == raw[0, 0]).all(), "leke modu: ten dokunulmadi")


if __name__ == "__main__":
    ensure_display()
    test_backdrop()
    test_fade()
    test_spots()
    print("\n=== SONUC ===")
    if failures:
        print(f"{len(failures)} BASARISIZ:")
        for item in failures:
            print(f"  - {item}")
        raise SystemExit(1)
    print("Zemin silme govdeye dokunmuyor; soldurma parlakligi koruyor.")
