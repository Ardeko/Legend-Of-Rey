"""Disaridan gelen arka plan resmini bolum fonu katmanina cevirir.

`import_art.py` portre ve panel icin: tek kare, ekrana sabit. Bolum fonu
baska bir sey istiyor:

    1. **Yatayda dikissiz.** Fon kamerayla kayiyor ve tekrar ediyor;
       AI ureticisi "seamless" desen de kenarlari tutmuyor. Burada sag
       ucun bir seridi sol uca **capraz soluklastirilarak** dikis
       kapatiliyor - kenarlar artik birbirinin devami.
    2. **Oyun alaninin ARKASINDA kalmali.** Tile'lar `stone_dark`
       (58,64,84). Fon ondan parlak olursa goz oynanan seyi degil
       duvari okur (`cave_backdrop.py` basligi: "oynanan seyin arkasinda
       kalmali"). Resim once karartiliyor, sonra paletin yalnizca **koyu
       alt kumesine** indiriliyor; birkac vurgu rengi (ayna parlamasi,
       mor damar) bilerek az izinli.
    3. **Palet.** Alt kume paletin kendisi; sonra yine `quantize_arrays`
       (CLAUDE.md 6: her gorsel quantize'dan gecer).

Kucultme `import_art.py` ile ayni ilke: alan ortalamasi, numpy ile,
`smoothscale` YOK. Oran tam sayi olmayabilecegi icin kutu sinirlari
`np.add.reduceat` ile hesaplaniyor.

Kullanim:

    python tools/import_backdrop.py kaynak.jpg --ad mirror_hall \\
        --vurgu violet --karart 0.7 --ust 0.2

Cikti: `assets/backdrops/<ad>.png`, 270 piksel yuksek.

Dikey bolumler (B9, B17 - kule) icin `--dikey`: kaynak dik (9:16),
cikti 480 genis ve 270'ten uzun; **iki yonde de** dikissiz, cunku kamera
yukari tirmaniyor ve fon alt alta tekrar ediyor.
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

import pygame  # noqa: E402

from tools.imagelib import (  # noqa: E402
    ensure_display, from_arrays, load, save, to_arrays,
)
from tools.quantize import quantize_arrays  # noqa: E402

PLATE_HEIGHT = 270          # Ic cozunurluk yuksekligi (CLAUDE.md 4)
SCALE_HEIGHT = 300          # Once bu yukseklige kucult, sonra 270 kirp
SEAM_BLEND = 48             # Dikisi kapatan capraz soluklastirma (px)
VERTICAL_WIDTH = 480 + SEAM_BLEND   # Dikey fon: dikis sonrasi ekran eni
OUT_DIR = ROOT / "assets" / "backdrops"

# Fonun kullanabilecegi renkler: hepsi tile'dan (stone_dark) koyu.
BASE_COLOURS = (
    "void", "ink", "ink_soft", "stone_darkest", "abyss_dark",
    "earth_dark", "ember_dark", "blood_dark", "violet_dark", "echo_dark",
    "moss_darkest",
)
# Vurgu: az ve bilerek. Ayna parlamasi, mor damar, sonmus fener.
ACCENTS = ("violet", "abyss", "stone_dark", "ember")


def _palette() -> dict[str, tuple[int, int, int]]:
    data = json.loads((ROOT / "tools" / "palette.json").read_text("utf-8"))
    return {name: tuple(value) for name, value in data["colors"].items()}


def _area_resize(rgb: np.ndarray, width: int, height: int) -> np.ndarray:
    """Tam sayi olmayan oranda alan ortalamasi (kutu sinirlari yuvarlanir)."""
    src_h, src_w = rgb.shape[:2]
    rows = (np.arange(height) * src_h // height).astype(np.intp)
    cols = (np.arange(width) * src_w // width).astype(np.intp)
    data = rgb.astype(np.float64)
    summed = np.add.reduceat(np.add.reduceat(data, rows, axis=0), cols, axis=1)
    row_n = np.diff(np.append(rows, src_h))[:, None, None]
    col_n = np.diff(np.append(cols, src_w))[None, :, None]
    return summed / (row_n * col_n)


def _seamless(rgb: np.ndarray, blend: int, axis: int = 1) -> np.ndarray:
    """Son seridi bas uca karistirir: sonuc o eksende dikissiz doser.

    Cikti `blend` piksel daha kisa. Ilk sutun (ya da satir), kirpilan
    son seridin ilk sutunu oluyor - yani sondan sonra gelen piksel tam
    olarak bastaki. `axis=1` yatay, `axis=0` dikey.
    """
    if axis == 0:
        return np.transpose(_seamless(np.transpose(rgb, (1, 0, 2)), blend),
                            (1, 0, 2))
    width = rgb.shape[1]
    out = rgb[:, :width - blend].copy()
    t = np.linspace(0.0, 1.0, blend)[None, :, None]
    out[:, :blend] = rgb[:, width - blend:] * (1.0 - t) + rgb[:, :blend] * t
    return out


def _quiet_wrap(rgb: np.ndarray, axis: int = 1) -> np.ndarray:
    """Plakayi en sakin komsu sutun ciftinden baslayacak sekilde dondurur.

    `_seamless` sonrasi sondan basa gecis kaynaktaki iki komsu pikseldir -
    ama o komsuluk bir kemik ya da kaya kenarina denk gelebilir (B18).
    Dondurmek dosemeyi hic degistirmez (dongu ayni dongu); sadece resmin
    kenarini, yani paketlenmis dosyanin bas/sonunu en duz yere tasir.
    """
    if axis == 0:
        return np.transpose(_quiet_wrap(np.transpose(rgb, (1, 0, 2))),
                            (1, 0, 2))
    looped = np.concatenate([rgb, rgb[:, :1]], axis=1)
    step = np.abs(np.diff(looped, axis=1)).sum(axis=2).mean(axis=0)
    start = int(step.argmin()) + 1
    return np.roll(rgb, -start, axis=1)


def _to_subset(rgb: np.ndarray, names: tuple[str, ...]) -> np.ndarray:
    palette = _palette()
    colours = np.array([palette[n] for n in names], dtype=np.float64)
    flat = rgb.reshape(-1, 3)
    # Algisal agirlikli mesafe: yesil gozde daha agir (Rec.601).
    weights = np.array([0.30, 0.59, 0.11])
    distance = (((flat[:, None, :] - colours[None, :, :]) ** 2)
                * weights).sum(axis=2)
    nearest = distance.argmin(axis=1)
    return colours[nearest].reshape(rgb.shape).astype(np.uint8)


def _fit(rgb: np.ndarray, top: float, vertical: bool) -> np.ndarray:
    """Kucult + kirp + dikisleri kapat (karartmadan once)."""
    src_h, src_w = rgb.shape[:2]
    if vertical:
        height = int(round(src_h * VERTICAL_WIDTH / src_w))
        small = _area_resize(rgb, VERTICAL_WIDTH, height)
        small = _quiet_wrap(_seamless(small, SEAM_BLEND, axis=1), axis=1)
        return _quiet_wrap(_seamless(small, SEAM_BLEND, axis=0), axis=0)
    width = int(round(src_w * SCALE_HEIGHT / src_h))
    small = _area_resize(rgb, width, SCALE_HEIGHT)
    offset = int(round((SCALE_HEIGHT - PLATE_HEIGHT) * top))
    small = small[offset:offset + PLATE_HEIGHT]
    return _quiet_wrap(_seamless(small, SEAM_BLEND))


def convert(source: Path, name: str, darken: float, accents: tuple[str, ...],
            top: float, vertical: bool = False,
            exclude: tuple[str, ...] = (), *, cinematic: bool = False,
            shift_y: int = 0) -> Path:
    ensure_display()
    surface = load(source)
    rgb, _alpha = to_arrays(surface)
    src_h, src_w = rgb.shape[:2]
    # Sabit kadrajda kenarlar birlesmez, resim yatayda donmez.
    if cinematic:
        small = _area_resize(rgb, 480, PLATE_HEIGHT) * darken
        # Oyuncunun sabit ayak satirina hizala, kadraj disinda kenari uzat.
        rows = np.arange(PLATE_HEIGHT) - shift_y
        small = small[rows.clip(0, PLATE_HEIGHT - 1)]
    else:
        small = _fit(rgb, top, vertical) * darken

    # `exclude`: kaynagin tonunu bozan taban rengi (B3 mahzen taslari
    # moss_darkest'e dusup yesile kayiyordu).
    base = tuple(n for n in BASE_COLOURS if n not in exclude)
    # Sabit sahnelerde gun dogumu ve sis icin ara tonlar da secilebilir.
    allowed = ACCENTS + ("stone", "stone_light", "earth", "gold",
                         "ember_light", "bone") if cinematic else ACCENTS
    names = base + tuple(a for a in accents if a in allowed)
    mapped = _to_subset(small, names)
    alpha = np.full(mapped.shape[:2], 255, dtype=np.uint8)
    mapped, alpha, _changed = quantize_arrays(mapped, alpha)

    out = OUT_DIR / f"{name}.png"
    out.parent.mkdir(parents=True, exist_ok=True)
    save(from_arrays(mapped, alpha), out)
    _report(source, out, mapped, src_w, src_h)
    return out


def _report(source: Path, out: Path, rgb: np.ndarray, src_w: int,
            src_h: int) -> None:
    luma = rgb.astype(np.float64) @ np.array([0.30, 0.59, 0.11])
    tile = 0.30 * 58 + 0.59 * 64 + 0.11 * 84     # stone_dark
    brighter = float((luma >= tile).mean()) * 100
    print(f"  {source.name} -> {out}")
    print(f"    {src_w}x{src_h} -> {rgb.shape[1]}x{rgb.shape[0]}"
          f"  ortalama parlaklik {luma.mean():.1f}  "
          f"tile kadar parlak piksel %{brighter:.1f}")
    if brighter > 6.0:
        print("    ! Fon tile'larla yarisiyor: --karart degerini dusur.")


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("source", type=Path)
    parser.add_argument("--ad", required=True, help="cikti adi (uzantisiz)")
    parser.add_argument("--karart", type=float, default=0.75)
    parser.add_argument("--vurgu", default="", help="virgulle: violet,abyss")
    parser.add_argument("--ust", type=float, default=0.3,
                        help="dikey kirpma: 0 ust, 1 alt")
    parser.add_argument("--haric", default="",
                        help="virgulle: kullanilmayacak taban renkleri")
    parser.add_argument("--kaydir", type=int, default=0,
                        help="sinematikte dikey kaydirma (px, asagi pozitif)")
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--sinematik", action="store_true",
                      help="sabit kadraj, 480x270, dikissiz doseme yok")
    mode.add_argument("--dikey", action="store_true",
                        help="kule bolumu: iki yonde dikissiz, 480 genis")
    args = parser.parse_args()
    if not args.source.exists():
        print(f"bulunamadi: {args.source}")
        return 1
    accents = tuple(a.strip() for a in args.vurgu.split(",") if a.strip())
    exclude = tuple(a.strip() for a in args.haric.split(",") if a.strip())
    convert(args.source, args.ad, args.karart, accents, args.ust, args.dikey,
            exclude, cinematic=args.sinematik, shift_y=args.kaydir)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
