"""Kadro AI seritleri - dusmanlar ve dost karakterler, karakter basina TEK sayfa.

Arda, 17.12.2026: *"sonra sirayla devam et"* (oneri 1: Kalachev, Cemo, Jet
ve on dusman tipi kahramanlarla ayni boru hattindan). `CLAUDE.md` §6
AI istisnasi: yarim karakter konmaz - bir karakterin oyunda **kullanilan**
butun durumlari sayfada olmali.

Kullanilan durumlar koddan cikarildi (17.12.2026):

    Surunen/Tirmanan/Sisen   idle run tell attack1 (+attack3 / fall) hurt death
    Kalkanci                 + turn
    Okcu/Mizrakci/Komutan    idle run tell     (`enemy_render._enemy_pose`)
    Sessiz/Yankilayan/Bol.   idle tell
    Kalachev                 idle run attack1 death (+ ara sahne fall)
    Cemo / Jet               idle run hurt (+ ara sahne fall/land/turn/reach)

Tabloda kullanilanlardan FAZLASI var (ornegin muhafizlarin olumu): 4x4
sayfanin kalan hucreleri bos kalmasin, ileride bir durum oynatilirsa
prosedurel ile karismasin diye.

Kaynaklar `assets/source/sprites/cast/<ad>.png` (pakete girmez). Cikti
`assets/sprites/<ad>/<durum>.png`. Olcu, capa ve ayak satiri prosedurel
karakterin kendisinden (`import_frames.measure_target`).

Kullanim:

    python tools/import_cast.py                    # sayfasi olan herkes
    python tools/import_cast.py shambler kalachev  # yalniz bunlar
    python tools/import_cast.py --cikti build/cast # once bak
"""
from __future__ import annotations

import argparse
import sys
from dataclasses import replace
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

import pygame  # noqa: E402

from tools.imagelib import ensure_display  # noqa: E402
from tools.import_frames import (  # noqa: E402
    AIRBORNE, SPRITE_DIR, Options, load_sheet, measure_target, reference_height, write_strips,
)

SOURCE_DIR = ROOT / "assets" / "source" / "sprites" / "cast"
GRID = (4, 4)
GRIDS = {"keeper": (2, 2), "watcher": (2, 2), "villager": (6, 6)}
# Satır sırası kaynak görsele ait, oyundaki tohum sırası değişebilir.
VILLAGE_ROWS = ("villager", "villager_worker", "villager_scarf",
                "villager_linen", "villager_red", "villager_elder")
GUARD = [("idle", 4), ("run", 4), ("tell", 4), ("attack1", 2), ("hurt", 1), ("death", 1)]
CAST: dict[str, list[tuple[str, int]]] = {
    "rotted_one": [("idle", 4), ("run", 4), ("attack1", 3), ("attack3", 1),
                   ("jump", 1), ("hurt", 1), ("death", 2)],
    "gaoler": [("idle", 4), ("run", 4), ("attack1", 4), ("attack3", 2),
               ("hurt", 1), ("death", 1)],
    "watcher": [("idle", 4)],
    # Bekçi sabit durur. Gözler ve yerdeki mumlar ayrı çizilir.
    "keeper": [("idle", 1)],
    **{name: [("idle", 2), ("run", 4)] for name in VILLAGE_ROWS},
    "shambler": [("idle", 4), ("run", 4), ("tell", 2), ("attack1", 2),
                 ("attack3", 1), ("hurt", 1), ("death", 2)],
    "climber": [("idle", 4), ("run", 4), ("tell", 2), ("attack1", 2),
                ("fall", 1), ("hurt", 1), ("death", 2)],
    "bloated": [("idle", 4), ("run", 4), ("tell", 2), ("attack1", 2),
                ("hurt", 1), ("death", 3)],
    "shieldbearer": [("idle", 4), ("run", 4), ("tell", 2), ("attack1", 2),
                     ("turn", 1), ("hurt", 1), ("death", 2)],
    "spearman": GUARD,
    "archer": GUARD,
    "commander": GUARD,
    "silent": GUARD,
    "echoing": GUARD,
    "splitter": GUARD,
    "kalachev": [("idle", 4), ("run", 4), ("attack1", 4), ("hurt", 1),
                 ("fall", 1), ("death", 2)],
    "cemo": [("idle", 4), ("run", 4), ("hurt", 2), ("fall", 1), ("land", 1),
             ("turn", 2), ("reach", 2)],
    "jet": [("idle", 4), ("run", 4), ("hurt", 2), ("fall", 1), ("land", 1),
            ("turn", 2), ("reach", 2)],
    # B1'de kilici veren Jet: el bos, kilic ayri bir prop. Jet sayfasinin
    # ayni pozlarla silahsiz yeniden cizimi (yarim karakter olmasin diye
    # ikisi birlikte konur).
    "jet_unarmed": [("idle", 4), ("run", 4), ("hurt", 2), ("fall", 1), ("land", 1),
                    ("turn", 2), ("reach", 2)],
}
# Karakter basina ice aktarma ayari. Mizrakcinin yatay sapi kaynakta 6
# piksel: 40 piksellik hucreye inerken 1 pikselin altina dusuyor, uc
# elden kopup havada kaliyordu - uzun kopru sapi geri bagliyor.
SPEAR_BRIDGE = 24
# Sessiz'in hazirlik karesinde bicak elden 1-2 piksel kopuk, yerde de
# Codex'in koydugu golge lekesi var: orta kopru + leke atma.
BLADE_BRIDGE = 8
SPECK = 8
# Hazirligin son karesinde bicak basin ustunde (Sessiz, Yankilanan): golge
# elipsi ayagin 2 satir altina indigi icin figur + bicak 30 satiri
# gecmemeli (32 siniri).
BLADE_HEIGHT = 30
# Kadroda bosta da kendi ayagina oturur (`Options.own_floor`).
GROUNDED = AIRBORNE | {"idle"}
DEFAULT = Options(own_floor=GROUNDED)
OPTIONS: dict[str, Options] = {
    # Son iki satırda kuyruk, pençe ve balta komşu hücreye taşıyor.
    "rotted_one": Options(own_floor=GROUNDED, measure="maske", bounds={
        9: (312, 630, 600, 934), 10: (600, 630, 944, 934),
        13: (307, 947, 599, 1245), 14: (599, 947, 884, 1245),
        15: (884, 947, 1254, 1245),
    }),
    "gaoler": Options(own_floor=GROUNDED, bounds={
        10: (630, 630, 938, 923), 12: (0, 925, 310, 1245),
        14: (624, 947, 886, 1245), 15: (886, 947, 1254, 1245),
    }),
    # Küçülürken İzleyen'in iki mor gözü gölgede kaybolmasın.
    "watcher": Options(measure="maske", own_floor=GROUNDED, accent=25),
    "keeper": Options(own_floor=GROUNDED, accent=8),
    # Köylülerin başı kaynakta boyun üçte biri. Kırmızı elbiseyi
    # aydınlatmak kumaşı ten rengine kaydırıyor.
    **{name: Options(own_floor=GROUNDED, head_band=(0.34, 0.22),
                     lift=1.1 if name == "villager_red" else 0.85)
       for name in VILLAGE_ROWS},
    "spearman": Options(bridge_max=SPEAR_BRIDGE, own_floor=GROUNDED),
    "silent": Options(bridge_max=BLADE_BRIDGE, min_part=SPECK, own_floor=GROUNDED,
                      max_height=BLADE_HEIGHT),
    # Yankilanan'in basinin arkasindaki koyu iz cizgileri govde olcusune
    # giriyor (207 kaynak px) ama koyu zeminde gorunmuyor (maske 200): figur
    # 1 piksel kisa, kafa/boy orani 4.26 kaliyordu. Gorunen maskeyle 4.41.
    "echoing": Options(measure="maske", own_floor=GROUNDED, max_height=BLADE_HEIGHT),
}


# Olcu (boy, ayak satiri, capa) bu silahsiz karakterden, hucre kendisinden.
# Prosedurel Jet'in belindeki kilicin ucu ayagin ALTINA sarkiyor: olcu
# 27 yerine 31, ayak satiri 35 yerine 39 - AI Jet %15 buyuk ve zemine 4
# piksel gomulu cikiyordu (kahramanlarda ayni sorun: `import_heroes`).
BODY: dict[str, str] = {"jet": "jet_unarmed"}


# Oyunda gercekten oynatilan durumlar - test bunlarin hepsini arar.
USED: dict[str, frozenset[str]] = {
    "rotted_one": frozenset({"idle", "run", "attack1", "attack3", "jump", "hurt", "death"}),
    "gaoler": frozenset({"idle", "run", "attack1", "attack3", "hurt", "death"}),
    "watcher": frozenset({"idle"}),
    "keeper": frozenset({"idle"}),
    **{name: frozenset({"idle", "run"}) for name in VILLAGE_ROWS},
    "shambler": frozenset({"idle", "run", "tell", "attack1", "attack3", "hurt", "death"}),
    "climber": frozenset({"idle", "run", "tell", "attack1", "fall", "hurt", "death"}),
    "bloated": frozenset({"idle", "run", "tell", "attack1", "death"}),
    "shieldbearer": frozenset({"idle", "run", "tell", "attack1", "turn", "hurt", "death"}),
    "spearman": frozenset({"idle", "run", "tell"}),
    "archer": frozenset({"idle", "run", "tell"}),
    "commander": frozenset({"idle", "run", "tell"}),
    "silent": frozenset({"idle", "tell"}),
    "echoing": frozenset({"idle", "tell"}),
    "splitter": frozenset({"idle", "tell"}),
    "kalachev": frozenset({"idle", "run", "attack1", "death"}),
    "cemo": frozenset({"idle", "run", "hurt"}),
    "jet": frozenset({"idle", "run"}),
    "jet_unarmed": frozenset({"idle", "run"}),
}


def sheet_path(name: str) -> Path | None:
    if name in VILLAGE_ROWS:
        name = "villager"
    for suffix in (".png", ".jpg", ".jpeg", ".webp"):
        path = SOURCE_DIR / f"{name}{suffix}"
        if path.exists():
            return path
    return None


def import_one(name: str, out_dir: Path = SPRITE_DIR,
               options: Options | None = None) -> dict[str, list[pygame.Surface]]:
    """Tek sayfa, tek olcek (bosta boyundan), yaz."""
    ensure_display()
    options = options or OPTIONS.get(name, DEFAULT)
    layout = CAST[name]
    source = sheet_path(name)
    if source is None:
        raise FileNotFoundError(f"Kaynak sayfa bulunamadı: {name}")
    target = measure_target(name, BODY.get(name))
    rows, cols = GRIDS.get(source.stem, GRID)
    if name in VILLAGE_ROWS:
        options = replace(options, start=VILLAGE_ROWS.index(name) * cols)
    ref = reference_height(source, rows, cols, layout[0][1], options)
    result = load_sheet(source, rows, cols, layout, target, ref, options)
    write_strips(result, out_dir / name, target.cell)
    return result


def main() -> int:
    parser = argparse.ArgumentParser(description="Kadro AI seritlerini ice aktarir.")
    parser.add_argument("names", nargs="*", help="karakterler (bos = sayfasi olan hepsi)")
    parser.add_argument("--cikti", type=Path, default=SPRITE_DIR)
    args = parser.parse_args()
    names = args.names or [n for n in CAST if sheet_path(n) is not None]
    missing = [n for n in names if n not in CAST or sheet_path(n) is None]
    if missing:
        print(f"!! sayfasi ya da duzeni yok: {', '.join(missing)}")
        return 1
    for name in names:
        result = import_one(name, args.cikti)
        print(f"  {name}: {len(result)} durum, {sum(len(v) for v in result.values())} kare")
    print(f"-> {args.cikti}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
