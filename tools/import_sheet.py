"""AI ikon SAYFASINI tek tek oyun ikonlarina boler (16x16 + 32x32).

Arda, 16.12.2026: *"kilic, balta, dusman ve dost karakterler icin
imagegen ... magazalarda ve daha kaliteli olacagini dusundugun her
seyde"*. Uretici tek tek 16x16 ikon cizemiyor; ama bir izgara halinde
"buyutulmus 32x32 piksel sanat" cizebiliyor. Bu arac aradaki yolu
yapiyor:

    1. HUCRE     sayfa satir x sutun hucreye bolunur
    2. MASKE     arka plan rengi (kenarlardan olculur) ayiklanir, kucuk
                 lekeler (gurultu, komsu hucreden tasan kenar) atilir
    3. KIRP      nesnenin sinir kutusu, kareye ORTALANIR (sikistirma yok)
    4. KUCULT    alan ortalamasi (`import_art._box_downscale`) -> hedef-2
    5. QUANTIZE  37 renk (`tools/quantize.py`) - `CLAUDE.md` 6 sarti
    6. KONTUR    1 piksel, paletin kontur rengi (`tools/outline.py`):
                 kucultmede AI'nin konturu dagiliyor; yeniden cizmek
                 butun ikonlara AYNI kalinligi veriyor

Cikti `assets/icons/<ad>.png` (16) ve `assets/icons/large/<ad>.png` (32).
Kullanim:

    python tools/import_sheet.py sayfa.png --izgara 4x4 \\
        --adlar arrow,bomb,shield,...   (bos hucre icin "-")
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

import pygame  # noqa: E402

from tools.imagelib import ensure_display, from_arrays, load, save, to_arrays  # noqa: E402
from tools.import_art import _box_downscale  # noqa: E402
from tools.outline import add_outline  # noqa: E402
from tools.quantize import quantize_arrays  # noqa: E402

ICON_DIR = ROOT / "assets" / "icons"
SIZES = (16, 32)
# Arka plandan bu kadar uzak (RGB oklid) piksel "nesne".
BACKGROUND_DISTANCE = 38.0
# Hucre kenarindan iceri bu oranda pay - komsu nesnenin tasan ucu girmesin.
CELL_INSET = 0.04
# En buyuk parcanin bu oranindan kucuk lekeler atiliyor.
SPECK_RATIO = 0.04


def background_colour(rgb: np.ndarray) -> np.ndarray:
    """Sayfanin dis cercevesinin medyani - "duz arka plan" sozune guvenme, olc."""
    edge = np.concatenate([rgb[0], rgb[-1], rgb[:, 0], rgb[:, -1]])
    return np.median(edge, axis=0)


def object_mask(rgb: np.ndarray, background: np.ndarray) -> np.ndarray:
    distance = np.sqrt(((rgb.astype(np.float32) - background) ** 2).sum(axis=-1))
    mask = distance > BACKGROUND_DISTANCE
    return _drop_specks(mask)


def _drop_specks(mask: np.ndarray) -> np.ndarray:
    """Kucuk bagli parcalari at (pygame.mask - ek kutuphane yok)."""
    height, width = mask.shape
    surface = pygame.Surface((width, height), pygame.SRCALPHA)
    alpha = pygame.surfarray.pixels_alpha(surface)
    alpha[:, :] = mask.T.astype(np.uint8) * 255
    del alpha
    components = pygame.mask.from_surface(surface).connected_components()
    if not components:
        return mask
    biggest = max(c.count() for c in components)
    keep = np.zeros_like(mask)
    for component in components:
        if component.count() < biggest * SPECK_RATIO:
            continue
        bits = pygame.surfarray.array_alpha(
            component.to_surface(setcolor=(255, 255, 255, 255),
                                 unsetcolor=(0, 0, 0, 0)))
        keep |= bits.T > 0
    return keep


def _square_crop(rgb: np.ndarray, mask: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    ys, xs = np.nonzero(mask)
    if ys.size == 0:
        raise ValueError("bos hucre")
    top, bottom, left, right = ys.min(), ys.max() + 1, xs.min(), xs.max() + 1
    side = max(bottom - top, right - left)
    canvas_rgb = np.zeros((side, side, 3), dtype=np.uint8)
    canvas_alpha = np.zeros((side, side), dtype=np.uint8)
    oy = (side - (bottom - top)) // 2
    ox = (side - (right - left)) // 2
    canvas_rgb[oy:oy + bottom - top, ox:ox + right - left] = rgb[top:bottom, left:right]
    canvas_alpha[oy:oy + bottom - top, ox:ox + right - left] = (
        mask[top:bottom, left:right].astype(np.uint8) * 255)
    return canvas_rgb, canvas_alpha


def make_icon(rgb: np.ndarray, mask: np.ndarray, size: int) -> pygame.Surface:
    """Kare kirp -> (size-2)'ye kucult -> quantize -> 1 px kontur."""
    crop_rgb, crop_alpha = _square_crop(rgb, mask)
    inner = size - 2
    small_rgb, small_alpha = _box_downscale(crop_rgb, crop_alpha, inner, inner)
    small_alpha = np.where(small_alpha >= 110, 255, 0).astype(np.uint8)
    q_rgb, q_alpha, _changed = quantize_arrays(small_rgb, small_alpha)
    out_rgb, out_alpha = add_outline(q_rgb, q_alpha, diagonal=False, pad=1)
    return from_arrays(out_rgb.astype(np.uint8), out_alpha.astype(np.uint8))


def cells(rgb: np.ndarray, rows: int, cols: int):
    height, width = rgb.shape[:2]
    for row in range(rows):
        for col in range(cols):
            y0, y1 = row * height // rows, (row + 1) * height // rows
            x0, x1 = col * width // cols, (col + 1) * width // cols
            iy = int((y1 - y0) * CELL_INSET)
            ix = int((x1 - x0) * CELL_INSET)
            yield row * cols + col, (slice(y0 + iy, y1 - iy), slice(x0 + ix, x1 - ix))


def import_sheet(source: Path, rows: int, cols: int, names: list[str],
                 out_dir: Path = ICON_DIR) -> list[Path]:
    ensure_display()
    rgb, _alpha = to_arrays(load(source))
    background = background_colour(rgb)
    written: list[Path] = []
    for index, area in cells(rgb, rows, cols):
        if index >= len(names) or names[index] in ("", "-"):
            continue
        name = names[index]
        cell_rgb = rgb[area]
        mask = object_mask(cell_rgb, background)
        try:
            for size in SIZES:
                icon = make_icon(cell_rgb, mask, size)
                target = out_dir / (f"{name}.png" if size == 16
                                    else f"large/{name}.png")
                target.parent.mkdir(parents=True, exist_ok=True)
                save(icon, target)
                written.append(target)
        except ValueError:
            print(f"  ! {name}: hucre bos - atlandi")
    return written


def main() -> int:
    parser = argparse.ArgumentParser(description="AI ikon sayfasini boler.")
    parser.add_argument("source", type=Path)
    parser.add_argument("--izgara", default="4x4", help="satir x sutun")
    parser.add_argument("--adlar", required=True,
                        help="virgulle, okuma sirasinda; bos hucre '-'")
    parser.add_argument("--cikti", type=Path, default=ICON_DIR)
    args = parser.parse_args()
    rows, cols = (int(v) for v in args.izgara.lower().split("x"))
    names = [n.strip() for n in args.adlar.split(",")]
    written = import_sheet(args.source, rows, cols, names, args.cikti)
    print(f"{len(written)} dosya yazildi -> {args.cikti}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
