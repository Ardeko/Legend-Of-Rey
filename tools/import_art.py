"""Disaridan gelen gorseli oyun varligina cevirir.

AI ureticileri (ve cogu cizim programi) **gercek piksel sanati
uretmez**: yuksek cozunurlukte, anti-aliasing'li, binlerce renkli
"piksel gorunumlu" bir goruntu verir. Oyle bir dosya 64x96'lik bir
yuvaya dogrudan girmez - girse bile paletin disinda kalir ve oteki
varliklarla tutmaz.

Bu arac aradaki uc adimi yapiyor:

    1. KIRP     hedef en/boy oranina ortalayarak
    2. KUCULT   hedef boyuta - **alan ortalamasi**, sonra nearest
    3. QUANTIZE 37 renge (`tools/quantize.py` ile ayni fonksiyon)

Ucuncusu `CLAUDE.md` 6'nin sarti: *"Kaynagi ne olursa olsun - kod,
elle cizim, harici arac - her gorsel `tools/quantize.py` filtresinden
gecer. Bu tek kural tutarsizlik riskini yapisal olarak cozer."*

## Neden once alan ortalamasi, sonra quantize

Dogrudan nearest-neighbor ile kucultmek AI ciktisinda **gurultu**
uretiyor: kaynakta yan yana duran iki farkli ton arasindan rastgele
biri seciliyor ve sonuc titrek oluyor. Alan ortalamasi once formu
koruyup renkleri yumusatiyor, quantize sonra palete cakiyor - yani
"hangi palet rengi bu bolgeyi en iyi temsil eder" sorusu dogru
sirada soruluyor.

Kullanim:

    python tools/import_art.py indirilen.png --tur portre --ad rey
    python tools/import_art.py panel.png --tur panel --ad ch14_kaynak
    python tools/import_art.py x.png --boyut 64x96 --cikti assets/a.png
    python tools/import_art.py codex.png --tur portre --ad jet --zemin-sil
    python tools/import_art.py codex.png --tur portre --ad kalachev --zemin-sil --soldur 0.3 --leke 8

Turler ve hedef boyutlari `TARGETS`te; yeni bir tur eklemek bir
satir.
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

# **Pillow kullanilmiyor.** `CLAUDE.md` 4: yeni bagimlilik sormadan
# eklenmez, ve `tools/imagelib.py` zaten pygame ile PNG okuyup
# yaziyor. Ilk surum Pillow ile yazilmisti ve venv'de kurulu bile
# degildi - proje bu karari bilerek vermis.
import pygame  # noqa: E402

from tools.imagelib import (  # noqa: E402
    ensure_display, from_arrays, load, save, to_arrays,
)
from tools.quantize import quantize_arrays  # noqa: E402

from src.art import palette  # noqa: E402

# --- Hedefler ---------------------------------------------------------------
# (genislik, yukseklik, klasor). Boyutlar tahmin degil: portre
# `src/art/portrait.py`den, panel ic cozunurlukten (`CLAUDE.md` 4).
TARGETS: dict[str, tuple[int, int, str]] = {
    "portre": (64, 96, "assets/portraits"),
    "panel": (480, 270, "assets/panels"),
    "ikon": (16, 16, "assets/icons"),
}


def _fit_crop(surface: pygame.Surface, width: int,
              height: int) -> pygame.Surface:
    """Hedef orana **ortalayarak** kirpar - sikistirmaz.

    Sikistirma yuzu bozar ve bunu fark etmek zor: portre bir piksel
    genis olunca "sisman" gorunuyor ama neden oldugu anlasilmiyor.
    Kirpmak kaybediyor ama yalan soylemiyor.
    """
    src_w, src_h = surface.get_size()
    target = width / height
    source = src_w / src_h
    if abs(source - target) < 1e-3:
        return surface
    if source > target:
        new_w = int(round(src_h * target))
        left = (src_w - new_w) // 2
        return surface.subsurface(pygame.Rect(left, 0, new_w, src_h)).copy()
    new_h = int(round(src_w / target))
    # Ustten degil **ust ucte birden** kirpiyor: portrede onemli olan
    # yuz ve o ustte duruyor. Ortalamak ceneyi kesiyordu.
    top = (src_h - new_h) // 3
    return surface.subsurface(pygame.Rect(0, top, src_w, new_h)).copy()


def _box_downscale(rgb: np.ndarray, alpha: np.ndarray, width: int,
                   height: int) -> tuple[np.ndarray, np.ndarray]:
    """Alan ortalamasiyla kucultme - **numpy ile, kutuphanesiz.**

    Kaynak hedefin tam kati degilse once en yakin kata kirpiliyor;
    kalan birkac piksel satiri gorunmeyecek kadar kucuk ve bir
    "yeniden orneklemeyi yeniden orneklemek"ten iyi.

    `pygame.transform.smoothscale` de alan ortalamasi yapar ama
    `CLAUDE.md` 4 onu piksel sanatinda YASAKLIYOR. Burada kural
    teknik olarak ihlal edilmiyor (kucultmede bulanikilik istiyoruz,
    sonra quantize netlestiriyor) - ama yasak bir cagriyi boru
    hattina sokmak ileride yanlis ornek olurdu. numpy ile yapmak hem
    aciik hem kurala dokunmuyor.
    """
    src_h, src_w = rgb.shape[:2]
    fy, fx = src_h // height, src_w // width
    if fy < 1 or fx < 1:
        # Kaynak hedeften kucuk - buyutmek gerekiyor, nearest yeterli.
        yi = (np.arange(height) * src_h // height).clip(0, src_h - 1)
        xi = (np.arange(width) * src_w // width).clip(0, src_w - 1)
        return rgb[np.ix_(yi, xi)], alpha[np.ix_(yi, xi)]
    rgb = rgb[:fy * height, :fx * width]
    alpha = alpha[:fy * height, :fx * width]
    rgb = rgb.reshape(height, fy, width, fx, 3).mean(axis=(1, 3))
    alpha = alpha.reshape(height, fy, width, fx).mean(axis=(1, 3))
    return rgb.astype(np.uint8), alpha.astype(np.uint8)


# Duz zemine bu kadar yakin (RGB uzakligi) ve kenara bagli pikseller zemin.
BACKDROP_DISTANCE = 14


def _backdrop(rgb: np.ndarray) -> np.ndarray:
    """Ust, sol ya da sag kenara BAGLI, zemin rengine cok yakin bolge.

    Codex portreyi saydam degil duz koyu zeminle (#100E1A) veriyor.
    Renk esigiyle kesmek yetmiyor: Jet'in koyu yesil paltosunun golgeleri
    zemine o kadar yakin ki palto delik delik saydam kaliyordu. Yalniz
    kenardan ulasilabilen zemin siliniyor; alt kenar govde (omuzlar).
    """
    edge = np.concatenate([rgb[0], rgb[:, 0], rgb[:, -1]])
    background = np.median(edge, axis=0)
    near = np.sqrt(((rgb.astype(np.float32) - background) ** 2).sum(axis=-1)) < BACKDROP_DISTANCE
    height, width = near.shape
    surface = pygame.Surface((width, height), pygame.SRCALPHA)
    alpha = pygame.surfarray.pixels_alpha(surface)
    alpha[:, :] = near.T.astype(np.uint8) * 255
    del alpha
    found = np.zeros_like(near)
    for part in pygame.mask.from_surface(surface).connected_components():
        bits = pygame.surfarray.array_alpha(part.to_surface(
            setcolor=(255, 255, 255, 255), unsetcolor=(0, 0, 0, 0))).T > 0
        if bits[0].any() or bits[:, 0].any() or bits[:, -1].any():
            found |= bits
    return found


def desaturate(rgb: np.ndarray, amount: float) -> np.ndarray:
    """Doygunlugu `amount` (0..1) oraninda parlakliga dogru cek.

    **Quantize'dan ONCE**, kucultulmus goruntude. Codex portresinde sol
    ustten vuran sicak isik yuzun kenarinda doygun bir serit birakiyor;
    64 piksele inince paletin en doygun renklerine (altin, safra, parlak
    kan) dusuyor ve yuzde renkli lekeler gibi okunuyordu (Kalachev,
    17.12.2026). Biraz soldurmak o pikselleri ten tonlarina geri
    getiriyor ve portreyi digerlerinin soluk tonuna yaklastiriyor.
    Parlaklik (luma) korunuyor - isik kurali bozulmuyor.
    """
    if amount <= 0.0:
        return rgb
    values = rgb.astype(np.float32)
    luma = (values * np.array([0.299, 0.587, 0.114], dtype=np.float32)).sum(
        axis=-1, keepdims=True)
    mixed = luma + (values - luma) * (1.0 - min(1.0, amount))
    return np.clip(np.rint(mixed), 0, 255).astype(np.uint8)


# Portrede tek basina "leke" sayilabilen doygun vurgu renkleri. Ten,
# kumas dokusu ve konturdaki koyu tonlar bu listede YOK: onlarin kucuk
# parcalari doku, leke degil (Jet'in krem salinda soldurma kucuk krem
# parcalari gri-maviye ceviriyordu).
LOUD_COLOURS = ("gold", "bile", "blood_bright", "ember_light", "ember",
                "danger", "danger_bright", "echo_bright", "violet_bright",
                "moss_light")


def _small_parts(rgb: np.ndarray, alpha: np.ndarray, smallest: int) -> np.ndarray:
    """Ayni renkli, 8-komsulu, `smallest`'tan kucuk parcalar (64x96'da hizli)."""
    height, width = alpha.shape
    key = (rgb[..., 0].astype(np.int32) << 16) | (rgb[..., 1].astype(np.int32) << 8) | rgb[..., 2]
    seen = np.zeros((height, width), dtype=bool)
    small = np.zeros((height, width), dtype=bool)
    for y in range(height):
        for x in range(width):
            if seen[y, x] or not alpha[y, x]:
                continue
            seen[y, x] = True
            stack, part = [(y, x)], []
            while stack:
                cy, cx = stack.pop()
                part.append((cy, cx))
                for ny in range(max(0, cy - 1), min(height, cy + 2)):
                    for nx in range(max(0, cx - 1), min(width, cx + 2)):
                        if not seen[ny, nx] and alpha[ny, nx] and key[ny, nx] == key[y, x]:
                            seen[ny, nx] = True
                            stack.append((ny, nx))
            if len(part) < smallest:
                for py, px in part:
                    small[py, px] = True
    return small


def _loud_spots(base: np.ndarray, faded: np.ndarray, alpha: np.ndarray,
                smallest: int) -> np.ndarray:
    """Soldurulunca rengi degisen, kucuk, doygun parcalar - yuzdeki lekeler."""
    loud = np.zeros(alpha.shape, dtype=bool)
    for name in LOUD_COLOURS:
        loud |= (base == np.array(palette.color(name))).all(axis=-1)
    changes = (base != faded).any(axis=-1)
    return loud & changes & _small_parts(base, alpha, smallest)


def _quantize(rgb: np.ndarray, alpha: np.ndarray, fade: float,
              spot: int) -> tuple[np.ndarray, np.ndarray, int]:
    """Palete indir; `fade` > 0 ise soldurarak.

    `spot` > 0: soldurma YALNIZ kucuk doygun lekelere (`_loud_spots`).
    Duz soldurma Kalachev'in yuzunu temizliyordu ama paletin altin ile
    turuncu arasinda soluk bir hardal tonu olmadigi icin %10'da bile
    atkiyi ten rengine atlatiyordu - atki kayboluyor, bogaz ciplak
    gogus gibi okunuyordu. Iki kez indirip yalniz lekeleri soluk
    sonuctan almak atkiyi (buyuk parca) yerinde birakiyor.
    """
    if fade <= 0.0:
        return quantize_arrays(rgb, alpha)
    faded_rgb, faded_alpha, faded_changed = quantize_arrays(desaturate(rgb, fade), alpha)
    if spot <= 0:
        return faded_rgb, faded_alpha, faded_changed
    base_rgb, base_alpha, changed = quantize_arrays(rgb, alpha)
    pick = _loud_spots(base_rgb, faded_rgb, base_alpha, spot)
    return np.where(pick[..., None], faded_rgb, base_rgb), base_alpha, changed


def convert(source: Path, out: Path, width: int, height: int,
            report: bool = True, backdrop: bool = False,
            fade: float = 0.0, spot: int = 0) -> Path:
    """`backdrop`: kenara bagli duz zemini saydam yap (`_backdrop`).
    `fade`: quantize'dan once soldurma orani (`desaturate`).
    `spot`: soldurmayi bu boydan kucuk doygun lekelere sinirla (`_quantize`)."""
    ensure_display()
    surface = load(source)
    src_w, src_h = surface.get_size()
    surface = _fit_crop(surface, width, height)

    rgb, alpha = to_arrays(surface)
    if backdrop:
        alpha = np.where(_backdrop(rgb), 0, alpha).astype(np.uint8)
    rgb, alpha = _box_downscale(rgb, alpha, width, height)

    # Yari saydam pikselleri **ikiye ayir**: piksel sanatinda yumusak
    # kenar yoktur. Esik olmadan konturlar bulanik kaliyor ve
    # `outline.py` yanlis yere cizgi cekiyor.
    alpha = np.where(alpha >= 128, 255, 0).astype(np.uint8)

    new_rgb, new_alpha, changed = _quantize(rgb, alpha, fade, spot)

    out.parent.mkdir(parents=True, exist_ok=True)
    save(from_arrays(new_rgb, new_alpha), out)

    if report:
        solid = int(np.count_nonzero(alpha))
        print(f"  {source.name} -> {out}")
        print(f"    {src_w}x{src_h} kaynak -> {width}x{height} hedef")

        # **Kac piksel degisti** degil, **ne kadar** degisti.
        #
        # Ilk surum degisen piksel sayisini raporluyor ve %85 ustunde
        # uyariyordu. AI ciktisinda bu deger her zaman %100 - yani
        # uyari her seferinde cikiyordu ve hicbir sey soylemiyordu.
        # Her zaman yanan bir uyari, olmayan bir uyaridir.
        #
        # Anlamli olcut renk MESAFESI: paletin 37 rengi kaynagin
        # tonlarini ne kadar iyi karsiladi. Kucukse cikti kaynaga
        # benziyor demektir, sayilan piksel ne olursa olsun.
        mask = alpha > 0
        if solid:
            delta = np.abs(rgb[mask].astype(np.int16)
                           - new_rgb[mask].astype(np.int16))
            shift = float(delta.mean())
            print(f"    {changed}/{solid} piksel palete cekildi, "
                  f"ortalama kayma {shift:.1f}/255")
            if shift > 26.0:
                print("    ! Kayma buyuk: kaynakta paletin karsilayamadigi "
                      "tonlar var (cok doygun renk ya da yumusak gecis). "
                      "Sonuc lekeli gorunebilir.")
    return out


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Disaridan gelen gorseli oyun varligina cevirir.")
    parser.add_argument("source", type=Path, help="kaynak gorsel")
    parser.add_argument("--tur", choices=sorted(TARGETS),
                        help="hazir hedef (portre/panel/ikon)")
    parser.add_argument("--ad", help="cikti dosya adi (uzantisiz)")
    parser.add_argument("--boyut", help="elle boyut, orn. 64x96")
    parser.add_argument("--cikti", type=Path, help="elle cikti yolu")
    parser.add_argument("--zemin-sil", action="store_true",
                        help="kenara bagli duz zemini saydam yap (Codex portresi)")
    parser.add_argument("--soldur", type=float, default=0.0,
                        help="quantize oncesi soldurma orani 0..1 (doygun leke)")
    parser.add_argument("--leke", type=int, default=0,
                        help="soldurmayi bu boydan kucuk doygun lekelere sinirla (piksel)")
    args = parser.parse_args()

    if not args.source.exists():
        print(f"bulunamadi: {args.source}")
        return 1

    if args.tur:
        width, height, folder = TARGETS[args.tur]
        name = args.ad or args.source.stem
        out = args.cikti or (ROOT / folder / f"{name}.png")
    elif args.boyut and args.cikti:
        width, height = (int(v) for v in args.boyut.lower().split("x"))
        out = args.cikti
    else:
        print("--tur ya da (--boyut + --cikti) gerekli")
        return 1

    convert(args.source, out, width, height, backdrop=args.zemin_sil,
            fade=args.soldur, spot=args.leke)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
