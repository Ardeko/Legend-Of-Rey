"""AI serit ice aktarici: govde olcusu silahtan etkilenmiyor.

16.12.2026: prosedurel kilicli Rey'in bostaki kilic ucu ayagin altina
sarkiyor; olcu boyu 30 yerine 33, ayak satirini 35 yerine 38 buluyordu.
Ilk AI seti bu yuzden %10 buyuk cikti ve zemine 3 piksel gomuldu. Kaynak
tarafta da kaldirilan bir mizrak "kafanin ustu" sayiliyordu.

17.12.2026: Ardo'nun kurk tonu (`import_frames._grey_band`) - quantize
oncesi yalniz kurkun gri bandi koyulasiyor; iz (daha parlak) ve pantolon
(daha koyu) dokunulmuyor.
"""
from __future__ import annotations

import os
import sys
import tempfile
from pathlib import Path
from unittest.mock import patch

os.environ["LORE_SAVE_DIR"] = tempfile.mkdtemp(prefix="lore_import_frames_")
os.environ["SDL_VIDEODRIVER"] = "dummy"
os.environ["SDL_AUDIODRIVER"] = "dummy"
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

import numpy as np  # noqa: E402
import pygame  # noqa: E402

pygame.display.init()
pygame.display.set_mode((1, 1))

from tools import import_cast, import_frames as frames  # noqa: E402
from tools.import_heroes import (  # noqa: E402
    GREY_BANDS, VARIANTS, base_character, interleave, options_for,
)

failures: list[str] = []


def check(condition: bool, label: str, detail: str = "") -> None:
    print(("OK " if condition else "!! ") + label + (f"  ({detail})" if detail else ""))
    if not condition:
        failures.append(label)


def test_head_proportion_bottom() -> None:
    """Yuvarlama tabanı ne hücre dışına ne de arka plana taşımalı."""
    for padding in (0, 1):
        bottom = 9
        mask = np.zeros((bottom + 1 + padding, 1), dtype=bool)
        mask[:bottom + 1] = True
        rgb = np.zeros((*mask.shape, 3), dtype=np.uint8)
        rgb[bottom] = 255
        frame = frames.Frame(rgb, mask, mask, mask, 0, bottom)
        result = frames._head_proportion(frame, (0.65, 0.20))
        check(bool(result.mask[bottom, 0]) and np.array_equal(result.rgb[bottom], rgb[bottom]),
              "Baş oranı değişince taban korunuyor", f"alt boşluk {padding}")


def test_missing_sheet() -> None:
    with patch.object(import_cast, "sheet_path", return_value=None):
        try:
            import_cast.import_one("keeper")
        except FileNotFoundError as error:
            check("keeper" in str(error), "Eksik sayfa karakter adıyla bildiriliyor")
        else:
            check(False, "Eksik sayfa reddediliyor")


def test_body_mask() -> None:
    print("\n--- govde maskesi ---")
    mask = np.zeros((200, 200), dtype=bool)
    mask[80:180, 60:120] = True          # govde
    mask[10:120, 130:136] = True         # kafanin ustune cikan ince mizrak
    mask[100:104, 120:130] = True        # mizragi tutan ince kol
    body = frames._body_mask(mask, 8)
    ys, xs = np.nonzero(body)
    check(int(ys.min()) == 80, "kalkik mizrak ust kenari yukseltmiyor", f"ust {ys.min()}")
    check(int(xs.max()) < 130, "mizrak govdeye sayilmiyor", f"sag {xs.max()}")
    check(bool(body[80:180, 60:120].all()), "kalin govde aynen kaliyor")

    ring = np.zeros((60, 60), dtype=bool)
    ring[10:50, 10:50] = True
    ring[16:44, 16:44] = False           # koyu sac/tunik: arka plana yakin
    check(bool(frames._fill_holes(ring)[30, 30]), "kapali delik doluyor")
    check(not frames._fill_holes(ring)[2, 2], "dis bolge bos kaliyor")

    thin = np.zeros((40, 40), dtype=bool)
    thin[5:35, 18:21] = True
    check(bool((frames._body_mask(thin, 8) == thin).all()),
          "hicbir sey sigmazsa maskenin kendisi")


def test_dark_head() -> None:
    """Ardo'nun koyu saci nesne maskesinin esiginin altinda kaliyordu."""
    print("\n--- koyu kafa govdeye sayiliyor ---")
    from tools.imagelib import from_arrays, save
    rgb = np.zeros((200, 200, 3), dtype=np.uint8)
    rgb[:, :] = (16, 14, 26)                 # sayfanin duz arka plani
    rgb[80:190, 60:130] = (150, 150, 150)    # acik govde
    rgb[40:80, 75:115] = (40, 30, 40)        # koyu sac: uzaklik ~32 < 38
    alpha = np.full((200, 200), 255, dtype=np.uint8)
    with tempfile.TemporaryDirectory() as folder:
        path = Path(folder) / "sheet.png"
        save(from_arrays(rgb, alpha), path)
        found = frames._frames(path, 1, 1, 1)[0]
    # `cells` hucreyi kenar payiyla kesiyor: koordinatlar goreli.
    mask_top = int(np.nonzero(found.mask)[0].min())
    head = found.top
    check(mask_top - head >= 38, "nesne maskesi koyu kafayi gormuyor (sebep)",
          f"maske ustu {mask_top}, govde ustu {head}")
    check(abs((mask_top - head) - 40) <= 2, "govde olcusu kafanin ustunden",
          f"fark {mask_top - head} ~ 40")


def test_target_from_body() -> None:
    print("\n--- hedef olcu silahsiz govdeden ---")
    bare = frames.measure_target("rey")
    armed_raw = frames.measure_target("rey_armed")
    armed = frames.measure_target("rey_armed", body="rey")
    check(armed_raw.foot_row > bare.foot_row,
          "prosedurel kilic ucu ayagin altina sarkiyor (olcunun sebebi)",
          f"{armed_raw.foot_row} > {bare.foot_row}")
    check((armed.foot_row, armed.height) == (bare.foot_row, bare.height),
          "govde olcusu silahsiz Rey ile ayni",
          f"{armed.foot_row}/{armed.height} == {bare.foot_row}/{bare.height}")
    check(armed.cell == armed_raw.cell, "hucre silahli karakterden")
    bases = {base_character(name) for name in VARIANTS}
    check(bases == {"rey", "ardo"}, "her varyantin govdesi Rey ya da Ardo", str(bases))


def test_fur_tone() -> None:
    print("\n--- gri bant: kurk koyulasir, iz ve pantolon kalir ---")
    band = GREY_BANDS["ardo"]
    pixels = np.array([[[184, 184, 184],      # kurk
                        [232, 232, 228],      # savurma izi
                        [166, 166, 166],      # pantolon
                        [200, 160, 120]]],    # ten (renkli, ayni parlaklik)
                      dtype=np.uint8)
    low, high = frames.Options().grey_target
    out = frames._grey_band(pixels, band, (low, high))
    check(low <= int(out[0, 0].mean()) < 184, "kurk koyulasti, hedef araligin icinde",
          str(out[0, 0].tolist()))
    middle = (band[0] + band[1]) // 2
    edges = frames._grey_band(np.array([[[band[0]] * 3, [middle] * 3, [band[1]] * 3]],
                                       dtype=np.uint8), band, (low, high))
    top = min(high, band[1])
    check(abs(int(edges[0, 0, 0]) - low) <= 1 and abs(int(edges[0, 2, 0]) - top) <= 1
          and int(edges[0, 0, 0]) < int(edges[0, 1, 0]) <= int(edges[0, 2, 0]),
          "bant dogrusal: alt uc -> koyu, ust uc -> acik (golgeleme korunuyor)",
          str(edges[0].tolist()))
    check(int(edges[0].max()) <= band[1], "bant ust sinirini asmiyor (white_flash'e tasma yok)",
          str(edges[0].tolist()))
    check((out[0, 1:] == pixels[0, 1:]).all(), "iz, pantolon ve ten aynen kaldi")
    check(options_for("ardo_axe").grey_band == band, "Ardo'nun butun varyantlarinda bant")
    check(options_for("rey_axe").grey_band is None, "Rey'de bant yok")
    check(set(GREY_BANDS) <= {"rey", "ardo"}, "bant yalnizca kahraman govdelerinde")

def test_interleave() -> None:
    print("\n--- ara kare: anahtar, ara, anahtar, ara ---")
    keys = [pygame.Surface((1, 1)) for _ in range(4)]
    between = [pygame.Surface((1, 1)) for _ in range(4)]
    merged = interleave(keys, between)
    check([id(f) for f in merged] == [id(f) for pair in zip(keys, between) for f in pair],
          "ara hucre kendi anahtarindan SONRA", str(len(merged)))
    try:
        interleave(keys, between[:3])
        check(False, "eksik ara kare reddediliyor")
    except ValueError:
        check(True, "eksik ara kare reddediliyor")


if __name__ == "__main__":
    test_head_proportion_bottom()
    test_missing_sheet()
    test_interleave()
    test_body_mask()
    test_dark_head()
    test_target_from_body()
    test_fur_tone()
    print("\n=== SONUC ===")
    if failures:
        print(f"{len(failures)} BASARISIZ:")
        for item in failures:
            print(f"  - {item}")
        raise SystemExit(1)
    print("Ice aktarici govdeyi silahtan ayiriyor.")
