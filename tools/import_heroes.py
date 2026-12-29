"""Rey ve Ardo'nun AI seritleri - varyant basina uc sayfa, on alti durum.

Arda, 16.12.2026: *"evet, Rey ve Ardo'yu tam gecir"*. `CLAUDE.md` §6
AI istisnasinin sarti: yarim karakter konmaz - bir varyantin oyunda
kullanilan BUTUN durumlari hazir olmali. Prosedurel tablo
(`animation.REY_POSES` / `ARDO_POSES`) on alti durum:

    A  hareket   idle 4 · run 8 · jump 2 · fall 2
    B  dovus     attack1 4 · attack2 4 · attack3 4 · dodge 4
    C  tepki     hurt 3 · death 5 · land 2 · brake 2 · turn 2 · reach 2
    turetilen    run_start = run[0..1] (one egilis) · pivot = turn[0]
    T  ara kare  B'nin her hucresinden bir sonrakine yarim yol (istege bagli)

Ara kare sayfasi (17.12.2026, r6 onerisi 3): varsa dovus satirlari ic ice
gecer - anahtar, ara, anahtar, ara... 4 + 4 = 8 poz, prosedurel
`animation.ATTACK_POSES` ve kacinmanin 8 pozuyla ayni. Saldiri ve kacinma
ilerlemeyle suruluyor (`CLAUDE.md` §6): poz eklemek kare butcesini
degistirmiyor, yalniz her poz ekranda yarisi kadar kaliyor.

Olcek UC sayfada da A'nin bosta boyundan (`import_frames.reference_height`):
B ve C'de bosta pozu yok, kendi saldiri/hasar pozlarindan olculse kayardi.

Kaynaklar `assets/source/sprites/heroes/<varyant>_<A|B|C>.<png|jpg>`
(pakete girmez). Cikti `assets/sprites/<varyant>/<durum>.png`.

Kullanim:

    python tools/import_heroes.py                 # sayfasi tam olan her varyant
    python tools/import_heroes.py rey_armed ardo  # yalniz bunlar
    python tools/import_heroes.py --palto         # Paltolu Ardo, ara karelerle
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

import pygame  # noqa: E402

from tools.imagelib import ensure_display  # noqa: E402
from tools.import_frames import (  # noqa: E402
    SPRITE_DIR, Options, load_sheet, measure_target, reference_height, write_strips,
)

SOURCE_DIR = ROOT / "assets" / "source" / "sprites" / "heroes"
GRID = (4, 4)
SHEETS: dict[str, list[tuple[str, int]]] = {
    "A": [("idle", 4), ("run", 8), ("jump", 2), ("fall", 2)],
    "B": [("attack1", 4), ("attack2", 4), ("attack3", 4), ("dodge", 4)],
    "C": [("hurt", 3), ("death", 5), ("land", 2), ("brake", 2), ("turn", 2), ("reach", 2)],
}
# Ara kare sayfasi: B ile ayni duzen, her hucre B'deki hucreyle bir
# sonrakinin ortasi (son sutun: sakin durusa donus). Zorunlu degil.
TWEEN = "T"
TWEENED = "B"
# Ayri sayfa istemeye degmeyen gecis durumlari - var olan karelerden.
DERIVED: dict[str, tuple[str, tuple[int, ...]]] = {
    "run_start": ("run", (0, 1)),
    "pivot": ("turn", (0,)),
}
# Gri bant - karakter basina (yukseltme sonrasi parlaklik araligi).
#
# Ardo'nun kanonu "gri kurk omuzluk" (DEVIR.md §7). Paletin acik grisi
# (`stone_light`) ile kemik beyazi (`bone`) arasinda ara ton yok ve AI
# seridindeki soluk gri kurk en yakin renge, kemige dusuyordu: 32 pikselde
# omuzda duz beyaz bir blok (17.12.2026). Kaynakta olculdu: kurk ortanca
# 174 (yukseltmeyle ~184), pantolon 155, savurma izi 215+. Bant yalniz
# kurku tutuyor; AI'nin kendi gölgelemesindeki en parlak sol-ust kenar
# kemik kaliyor, iz ve pantolon degismiyor.
#
# Ilk surum quantize SONRASI geometrik bir ton adimiydi (govde acilisi):
# kalin savurma izini de govde sanip griye cekiyordu.
GREY_BANDS: dict[str, tuple[int, int]] = {"ardo": (172, 208)}

VARIANTS: tuple[str, ...] = (
    "rey", "rey_armed", "rey_dagger", "rey_axe", "rey_whisper", "rey_sickle",
    "ardo", "ardo_armed", "ardo_dagger", "ardo_axe", "ardo_spear", "ardo_sickle",
)


def base_character(name: str) -> str:
    """`rey_axe` -> `rey`: govde olcusunun alindigi silahsiz karakter."""
    return name.split("_", 1)[0]


def sheet_path(name: str, key: str, source: Path = SOURCE_DIR) -> Path | None:
    for suffix in (".png", ".jpg", ".jpeg", ".webp"):
        path = source / f"{name}_{key}{suffix}"
        if path.exists():
            return path
    return None


def interleave(keys: list[pygame.Surface], between: list[pygame.Surface]
               ) -> list[pygame.Surface]:
    """Anahtar, ara, anahtar, ara... (ara sayfanin hucresi kendi anahtarindan SONRA)."""
    if len(keys) != len(between):
        raise ValueError(f"ara kare sayisi anahtarla ayni degil: {len(between)} != {len(keys)}")
    return [frame for pair in zip(keys, between) for frame in pair]


def ready(name: str, source: Path = SOURCE_DIR, tween: bool = False) -> bool:
    keys = (*SHEETS, TWEEN) if tween else tuple(SHEETS)
    return all(sheet_path(name, key, source) is not None for key in keys)


def options_for(name: str) -> Options:
    """Varyantin ice aktarma ayarlari - gri bant govde karakterinden."""
    return Options(grey_band=GREY_BANDS.get(base_character(name)))


def import_variant(name: str, out_dir: Path = SPRITE_DIR,
                   options: Options | None = None,
                   source_dir: Path = SOURCE_DIR) -> dict[str, list[pygame.Surface]]:
    """Uc sayfayi tek olcekle oku, turetilenleri ekle, yaz."""
    ensure_display()
    options = options or options_for(name)
    # Govde silahsiz karakterden: prosedurel silahin ucu bostaki boyu
    # sisiriyor (kilicli Rey 33, yumruklu 30) - silah degisince Rey buyumesin.
    target = measure_target(name, body=base_character(name))
    rows, cols = GRID
    ref = reference_height(sheet_path(name, "A", source_dir), rows, cols, SHEETS["A"][0][1], options)
    result: dict[str, list[pygame.Surface]] = {}
    for key, layout in SHEETS.items():
        result.update(load_sheet(sheet_path(name, key, source_dir), rows, cols, layout,
                                 target, ref, options))
    tween = sheet_path(name, TWEEN, source_dir)
    if tween is not None:
        between = load_sheet(tween, rows, cols, SHEETS[TWEENED], target, ref, options)
        for state, frames in between.items():
            result[state] = interleave(result[state], frames)
    for state, (source, indices) in DERIVED.items():
        result[state] = [result[source][i] for i in indices]
    write_strips(result, out_dir / name, target.cell)
    return result


def main() -> int:
    parser = argparse.ArgumentParser(description="Rey/Ardo AI seritlerini ice aktarir.")
    parser.add_argument("names", nargs="*", help="varyantlar (bos = sayfasi tam olan hepsi)")
    parser.add_argument("--cikti", type=Path)
    parser.add_argument("--palto", action="store_true", help="Paltolu Ardo setini aktar")
    args = parser.parse_args()
    folder = "skins/ardo_coat" if args.palto else ""
    source = SOURCE_DIR / folder
    output = args.cikti or SPRITE_DIR / folder
    names = args.names or ([n for n in VARIANTS if base_character(n) == "ardo"]
                           if args.palto else [n for n in VARIANTS if ready(n)])
    missing = [n for n in names if not ready(n, source, args.palto)]
    if missing:
        print(f"!! sayfasi eksik: {', '.join(missing)}")
        return 1
    for name in names:
        # Paltonun açık deri kıvrımlarına kürk filtresi uygulanmaz.
        options = Options(own_floor=frozenset({"idle", "jump", "fall"}),
                          max_height=32, min_part=6, bridge_max=24) if args.palto else None
        result = import_variant(name, output, options, source)
        print(f"  {name}: {len(result)} durum, {sum(len(v) for v in result.values())} kare")
    print(f"-> {output}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
