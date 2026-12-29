"""AI sprite SERIDINI oyunun animasyon karelerine cevirir.

Arda, 16.12.2026: *"oyundaki karakterlere (Rey, Ardo, Kalachev, Cemo
vb...) imagegen ile guncelleme yapacak misin?"* Uretici bir karakteri
kare kare cizemiyor ama bir izgara halinde **tek seferde** bir animasyon
seridi cizebiliyor. Arastirmanin ortak dersi de bu: kareleri tek tek
uretmek karakteri kaydiriyor, tek referanstan tek seritte uretmek
tutarli kaliyor. Bu arac seridi oyuna sokuyor:

    1. HUCRE    sayfa satir x sutun hucreye bolunur (`import_sheet.cells`)
    2. MASKE    arka plan olculup ayiklanir, lekeler atilir
    3. OLCEK    BUTUN seride TEK olcek - ilk durumun (bosta) medyan
                boyu, prosedurel karakterin olculen boyuna esitlenir.
                Kare basina olcek, kosarken karakteri "nefes aldirirdi".
    4. CAPA     ayak = maskenin alt kenari; yatay capa = govde bandinin
                (bas+gocus) medyan x'i - kilic ya da pelerin capayi
                cekmesin. Ikisi de prosedurel karakterden OLCULUR
                (`--esle`), elle sayi yazilmiyor.
    5. KUCULT   en yakin kata ornekle, sonra alan ortalamasi
    6. QUANTIZE 37 renk, sonra 1 px kontur (`CLAUDE.md` 6)

Cikti `assets/sprites/<ad>/<durum>.png`: kareler yan yana, hucre boyu
prosedurel karakterle ayni. Oyun bu dosyalari `src/art/sprite_override.py`
uzerinden okuyabilir; yoksa prosedurel uretim surer.

Kullanim:

    python tools/import_frames.py serit.png --izgara 4x4 \\
        --durumlar idle:4,run:8,attack1:4 --esle rey_armed --ad rey_armed
"""
from __future__ import annotations

import argparse
import os
import sys
from dataclasses import dataclass
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
os.environ.setdefault("LORE_SAVE_DIR", str(ROOT / "build" / "tool_saves"))

import pygame  # noqa: E402

from tools.imagelib import ensure_display, from_arrays, load, save, to_arrays  # noqa: E402
from tools.import_sheet import background_colour, cells, object_mask  # noqa: E402
from tools.outline import add_outline  # noqa: E402
from tools.quantize import quantize_arrays  # noqa: E402

SPRITE_DIR = ROOT / "assets" / "sprites"
# Govde bandi: boyun ustten bu araligi capa icin olculur (bas + gogus).
TORSO_BAND = (0.10, 0.55)
ALPHA_CUT = 110
# Kopru (`_bridge`): kucultmede incelip kopan sap (balta, orak) bu esigin
# ustundeki zayif kaplamali piksellerle, en fazla BRIDGE_MAX piksellik
# yolla govdeye baglanir. Uzaktaki savurma izi ve kivilcim dokunulmaz.
BRIDGE_CUT = 40
BRIDGE_MAX = 4
# Kucultmede alan ortalamasi icin en az bu kadar alt ornek.
MIN_SUPERSAMPLE = 2
# Kontrasta duyarli modda vurgu agirligi (`_pick`). 0 = saf mod.
ACCENT_WEIGHT = 2.5
# Govde maskesi (`_body_mask`): hucre boyunun bu kesri kadar kare cekirdekle
# (capi; yaricap yarisi) acma. Bas, govde ve cizme sigiyor; bicak, mizrak sapi, zincir, savurma izi
# sigmiyor - olcu (boy, ayak, capa) silahtan etkilenmiyor.
BODY_KERNEL = 0.10
# Govde maskesinin arka plan esigi (renk uzakligi). Nesne maskesininki 38:
# koyu sac/kontur onun altinda kaliyor. Duz arka planin gurultusu ~1.4.
BODY_DISTANCE = 8.0


@dataclass(frozen=True)
class Target:
    """Prosedurel karakterden olculen yerlesim."""
    cell: tuple[int, int]
    foot_row: int        # opak en alt satir
    anchor_x: float      # govde bandinin medyan x'i
    height: int          # bosta karesinin opak boyu


def _band_center(mask: np.ndarray, top: int, height: int) -> float:
    lo = top + int(height * TORSO_BAND[0])
    hi = top + max(int(height * TORSO_BAND[1]), 1)
    ys, xs = np.nonzero(mask[lo:hi])
    if xs.size == 0:
        ys, xs = np.nonzero(mask)
    return float(np.median(xs))


def measure_target(name: str, body: str | None = None) -> Target:
    """Prosedurel `name` karakterinin bosta karesini olc.

    `sprite_set` DEGIL: o, klasor varsa AI seridini dondurur - ikinci
    calistirmada arac kendi ciktisini olcup olcegi kaydirirdi.

    `body`: boy, ayak ve capa bu (silahsiz) karakterden olculur, hucre
    `name`den. Prosedurel kilicli Rey'in bostaki kilic ucu ayagin ALTINA
    sarkiyor: olcu boyu 30 yerine 33, ayak satirini 35 yerine 38 buluyordu
    - AI Rey kilici alinca %10 buyuyor ve zemine 3 piksel gomuluyordu.
    """
    if name == "keeper":
        from src.entities.candle_keeper import procedural_body
        frame = procedural_body()
        return _measure(frame.get_size(), frame)
    from src.art.animation import CHARACTERS, build_animation
    cell = build_animation(CHARACTERS[name], "idle", shadow=False)[0].get_size()
    frame = build_animation(CHARACTERS[body or name], "idle", shadow=False)[0]
    return _measure(cell, frame)


def _measure(cell: tuple[int, int], frame: pygame.Surface) -> Target:
    mask = pygame.surfarray.array_alpha(frame).T > 0
    ys, _xs = np.nonzero(mask)
    top, bottom = int(ys.min()), int(ys.max())
    height = bottom - top + 1
    return Target(cell, bottom, _band_center(mask, top, height), height)


def _window_sum(grid: np.ndarray, size: int) -> np.ndarray:
    """Sol ust kosesi (y, x) olan `size` x `size` pencerenin toplami."""
    total = np.pad(grid.astype(np.int32), ((1, 0), (1, 0))).cumsum(0).cumsum(1)
    return (total[size:, size:] - total[:-size, size:]
            - total[size:, :-size] + total[:-size, :-size])


def _box(mask: np.ndarray, radius: int) -> np.ndarray:
    """Her pikselin merkezli (2r+1) karelik komsulugundaki dolu sayisi."""
    return _window_sum(np.pad(mask, radius), 2 * radius + 1)


def _dilate(mask: np.ndarray, radius: int) -> np.ndarray:
    return _box(mask, radius) > 0


def _erode(mask: np.ndarray, radius: int) -> np.ndarray:
    return _box(mask, radius) == (2 * radius + 1) ** 2


def _parts(mask: np.ndarray) -> list[np.ndarray]:
    """8-komsulukla bagli parcalar (pygame.mask - ek kutuphane yok)."""
    height, width = mask.shape
    surface = pygame.Surface((width, height), pygame.SRCALPHA)
    alpha = pygame.surfarray.pixels_alpha(surface)
    alpha[:, :] = mask.T.astype(np.uint8) * 255
    del alpha
    return [pygame.surfarray.array_alpha(
                part.to_surface(setcolor=(255, 255, 255, 255),
                                unsetcolor=(0, 0, 0, 0))).T > 0
            for part in pygame.mask.from_surface(surface).connected_components()]


def _without_specks(solid: np.ndarray, smallest: int) -> np.ndarray:
    """`smallest` pikselden kucuk kopuk parcalari at; en buyuk parca kalir."""
    parts = sorted(_parts(solid), key=lambda bits: int(bits.sum()), reverse=True)
    kept = solid.copy()
    for part in parts[1:]:
        if int(part.sum()) < smallest:
            kept &= ~part
    return kept


def _capped(solid: np.ndarray, rows: int) -> np.ndarray:
    """Alt pikselden yukari en fazla `rows` satir kalir; ustu kesilir."""
    filled = np.nonzero(solid.any(axis=1))[0]
    if len(filled) == 0 or filled[-1] - filled[0] + 1 <= rows:
        return solid
    capped = solid.copy()
    capped[:filled[-1] - rows + 1] = False
    return capped


def _fill_holes(mask: np.ndarray) -> np.ndarray:
    """Kenara degmeyen bos bolgeler (kapali delikler) doluyor."""
    filled = mask.copy()
    for bits in _parts(~mask):
        if not (bits[0].any() or bits[-1].any() or bits[:, 0].any() or bits[:, -1].any()):
            filled |= bits
    return filled


_NEIGHBOURS = tuple((dy, dx) for dy in (-1, 0, 1) for dx in (-1, 0, 1) if dy or dx)


def _path_to(part: np.ndarray, main: np.ndarray, weak: np.ndarray,
             limit: int = BRIDGE_MAX) -> list[tuple[int, int]] | None:
    """`part`tan `main`e yalniz `weak` piksellerden gecen, en fazla `limit` adimlik yol."""
    height, width = part.shape
    came: dict[tuple[int, int], tuple[int, int] | None] = {
        (int(y), int(x)): None for y, x in zip(*np.nonzero(part))}
    frontier = list(came)
    for _depth in range(limit + 1):
        following: list[tuple[int, int]] = []
        for y, x in frontier:
            for dy, dx in _NEIGHBOURS:
                ny, nx = y + dy, x + dx
                if not (0 <= ny < height and 0 <= nx < width) or (ny, nx) in came:
                    continue
                if main[ny, nx]:
                    path, step = [], (y, x)
                    while came[step] is not None:
                        path.append(step)
                        step = came[step]
                    return path
                if weak[ny, nx]:
                    came[(ny, nx)] = (y, x)
                    following.append((ny, nx))
        frontier = following
    return None


def _bridge(solid: np.ndarray, weak: np.ndarray, limit: int = BRIDGE_MAX) -> np.ndarray:
    """Kopuk parcalari zayif kaplamali kisa bir yolla en buyuk parcaya bagla.

    Balta ve oragin ince ahsap sapi 32 piksele inerken kesik kesik
    kaplaniyor (koyu ahsap, koyu zemin): esigi gecemeyen hucreler kopuyor,
    bas elin onunde havada kaliyordu (`tests/test_animation_atlas.py`).
    """
    parts = sorted(_parts(solid), key=lambda bits: int(bits.sum()), reverse=True)
    if len(parts) < 2:
        return solid
    result, main = solid.copy(), parts[0].copy()
    for part in parts[1:]:
        path = _path_to(part, main, weak & ~solid, limit)
        if path is None:
            continue
        for y, x in path:
            result[y, x] = True
            main[y, x] = True
        main |= part
    return result


def _body_mask(mask: np.ndarray, radius: int) -> np.ndarray:
    """Figurun govdesi: silah, iz, zincir gibi ince parcalar ayiklanmis.

    Nesne maskesi delikli - koyu kontur, sac ve golge koyu arka plana
    yakin. Once bosluklar kapaniyor (kapama) ve kapali delikler doluyor;
    sonra acma: `radius` cekirdeginin sigmadigi ince parca gidiyor. Sonuc
    bossa (cok kucuk figur) maskenin kendisi.
    """
    if radius < 1 or min(mask.shape) <= 2 * radius:
        return mask
    gap = max(1, radius // 3)
    solid = _fill_holes(_erode(_dilate(mask, gap), gap) | mask)
    body = _dilate(_erode(solid, radius), radius) & solid
    return body if body.any() else mask


def _sample(rgb: np.ndarray, alpha: np.ndarray, x0: float, y0: float,
            src_w: float, src_h: float, width: int, height: int, k: int
            ) -> tuple[np.ndarray, np.ndarray]:
    """Kaynak penceresini hedefin k kati izgaraya en yakin ornekle (tasan saydam)."""
    ys = (y0 + (np.arange(height * k) + 0.5) * src_h / (height * k)).astype(int)
    xs = (x0 + (np.arange(width * k) + 0.5) * src_w / (width * k)).astype(int)
    inside_y = (ys >= 0) & (ys < rgb.shape[0])
    inside_x = (xs >= 0) & (xs < rgb.shape[1])
    ys_c, xs_c = ys.clip(0, rgb.shape[0] - 1), xs.clip(0, rgb.shape[1] - 1)
    big_rgb = rgb[np.ix_(ys_c, xs_c)]
    big_alpha = alpha[np.ix_(ys_c, xs_c)].copy()
    big_alpha[~inside_y, :] = 0
    big_alpha[:, ~inside_x] = 0
    return big_rgb, big_alpha


GREY_CHROMA = 45   # bu kadar renk sapmasina kadar "gri" sayilir


def _lift(rgb: np.ndarray, gamma: float) -> np.ndarray:
    """Koyu tonlari kaldir: 32 pikselde koyu pantolon arka planda kayboluyordu."""
    if gamma == 1.0:
        return rgb
    return (255.0 * (rgb.astype(np.float32) / 255.0) ** gamma).astype(np.uint8)


def _grey_band(rgb: np.ndarray, band: tuple[int, int], target: tuple[int, int],
               chroma: int = GREY_CHROMA) -> np.ndarray:
    """Dusuk doygunluklu, `band` parlakligindaki pikselleri `target` araligina yay.

    Quantize ONCESI: palette acik gri (`stone_light`) ile kemik (`bone`)
    arasinda ton yok; bu banttaki gri (Ardo'nun kurku) toptan kemige
    dusuyordu. Bant DOGRUSAL esleniyor - tek bir tona cekmek AI'nin kendi
    golgelemesini siliyor, kurk duz bir battaniyeye donuyordu: bandin alti
    koyu gri, ortasi acik gri, ustu (sol-ust isik kenari) kemik kaliyor.
    Hedefin ust ucu bandin ustunu asabilir (egim dik olsun diye) ama sonuc
    bandin ust sinirina kapaniyor: kurkun tepesi `white_flash`e tasmasin.
    Bandin ustu (savurma izi, bicak parlamasi) ve alti (pantolon) aynen
    kaliyor - ayrim geometriyle degil renkle, iz kalin da olsa.
    """
    values = rgb.astype(np.float32)
    luma = values @ np.array([0.299, 0.587, 0.114], dtype=np.float32)
    spread = values.max(axis=-1) - values.min(axis=-1)
    hit = (luma >= band[0]) & (luma <= band[1]) & (spread < chroma)
    span = max(1, band[1] - band[0])
    wanted = np.minimum(target[0] + (luma - band[0]) * (target[1] - target[0]) / span,
                        band[1])
    scale = np.where(hit, wanted / np.maximum(luma, 1.0), 1.0)[..., None]
    return np.clip(values * scale, 0, 255).astype(np.uint8)


def _mode_downscale(big_rgb: np.ndarray, big_alpha: np.ndarray, width: int,
                    height: int, k: int, accent: float = ACCENT_WEIGHT
                    ) -> tuple[np.ndarray, np.ndarray]:
    """Her blokta EN SIK palet rengi - ortalama gozu, kemeri camurlastiriyordu.

    Once butun ornekler palete cekiliyor, sonra blok icindeki opak
    orneklerin modu seciliyor: kucuk ama keskin ayrintilar (goz, toka)
    komsularinin ortalamasinda erimiyor.
    """
    q_rgb, q_alpha, _changed = quantize_arrays(big_rgb, big_alpha)
    keys = (q_rgb[..., 0].astype(np.int64) << 16) | (q_rgb[..., 1].astype(np.int64) << 8) \
        | q_rgb[..., 2].astype(np.int64)
    keys = np.where(q_alpha > 0, keys, -1)
    blocks = keys.reshape(height, k, width, k).transpose(0, 2, 1, 3).reshape(height, width, k * k)
    coverage = (blocks >= 0).mean(axis=2)
    out_rgb = np.zeros((height, width, 3), dtype=np.uint8)
    for y in range(height):
        for x in range(width):
            values = blocks[y, x]
            values = values[values >= 0]
            if values.size == 0:
                continue
            out_rgb[y, x] = _pick(values, accent)
    return out_rgb, (coverage * 255).astype(np.uint8)


def _pick(values: np.ndarray, accent: float = ACCENT_WEIGHT) -> tuple[int, int, int]:
    """Kontrasta duyarli mod: blok ortalamasindan uzak renk daha agir sayilir.

    Saf mod ince parlak ayrintiyi (goz, damar, toka) azinlikta kaldigi icin
    siliyordu. Ağırlik `1 + ACCENT_WEIGHT * uzaklik/255`: ortalamaya yakin
    zemin tonlari hala cogunlukla kazaniyor, ama bloğun 1/4'unu tutan
    keskin bir vurgu artik kaybolmuyor.
    """
    uniq, counts = np.unique(values, return_counts=True)
    colours = np.stack([(uniq >> 16) & 255, (uniq >> 8) & 255, uniq & 255], axis=1)
    mean = (colours * counts[:, None]).sum(axis=0) / counts.sum()
    distance = np.sqrt(((colours - mean) ** 2).sum(axis=1))
    score = counts * (1.0 + accent * distance / 255.0)
    best = colours[score.argmax()]
    return int(best[0]), int(best[1]), int(best[2])


def _mean_downscale(big_rgb: np.ndarray, big_alpha: np.ndarray, width: int,
                    height: int, k: int) -> tuple[np.ndarray, np.ndarray]:
    """Alan ortalamasi; saydam ornekler renge karismaz."""
    weight = big_alpha.astype(np.float32)[..., None] / 255.0
    rgb_sum = (big_rgb.astype(np.float32) * weight).reshape(height, k, width, k, 3).sum(axis=(1, 3))
    w_sum = weight.reshape(height, k, width, k, 1).sum(axis=(1, 3))
    small_rgb = np.where(w_sum > 0, rgb_sum / np.maximum(w_sum, 1e-6), 0)
    small_alpha = big_alpha.astype(np.float32).reshape(height, k, width, k).mean(axis=(1, 3))
    return small_rgb.astype(np.uint8), small_alpha.astype(np.uint8)


DOWNSCALERS = {"mod": _mode_downscale, "ortalama": _mean_downscale}


@dataclass
class Frame:
    rgb: np.ndarray
    mask: np.ndarray     # butun figur (silah, iz dahil) - ornekleme bunu kullanir
    body: np.ndarray     # govde maskesi - ust kenar ve capa bundan
    soft: np.ndarray     # duyarli esik (koyu sac, koyu ahsap sap) - kopru bundan
    top: int
    bottom: int


def _noise_floor(rgb: np.ndarray, background: np.ndarray) -> float:
    """Arka planin kendi gurultusu (sayfa kenarindan) + pay."""
    edge = np.concatenate([rgb[0], rgb[-1], rgb[:, 0], rgb[:, -1]]).astype(np.float32)
    spread = np.sqrt(((edge - background) ** 2).sum(axis=-1))
    return max(BODY_DISTANCE, float(np.percentile(spread, 95)) * 2.0 + 4.0)


def _frames(source: Path, rows: int, cols: int, count: int,
            measure: str = "govde", start: int = 0,
            bounds: dict[int, tuple[int, int, int, int]] | None = None) -> list[Frame]:
    """`measure="maske"`: govde = butun figur (eski yontem, `Options.measure`)."""
    rgb, _alpha = to_arrays(load(source))
    background = background_colour(rgb)
    floor = _noise_floor(rgb, background)
    found: list[Frame] = []
    for index, area in cells(rgb, rows, cols):
        if index < start:
            continue
        if index >= start + count:
            break
        if bounds and index in bounds:
            left, top, right, bottom = bounds[index]
            area = (slice(top, bottom), slice(left, right))
        cell_rgb = rgb[area]
        mask = object_mask(cell_rgb, background)
        if not mask.any():
            raise ValueError(f"hucre {index} bos")
        # Govde olcusu DUYARLI maskeden: Ardo'nun koyu saci arka plana o
        # kadar yakin ki normal maskede kafa yok - ust kenar omuzda
        # olculuyor, Ardo %13 buyuk cikiyordu (33 > 29+1).
        if measure == "maske":
            body = soft = mask
        else:
            distance = np.sqrt(((cell_rgb.astype(np.float32) - background) ** 2).sum(axis=-1))
            soft = mask | (distance > floor)
            body = _body_mask(soft, round(mask.shape[0] * BODY_KERNEL / 2))
        # Ust govdeden (havaya kalkan silah sayilmasin), alt butun figurden:
        # bacak ve cizme acmaya dayanacak kadar kalin degil, ama ayak orada.
        top = int(np.nonzero(body)[0].min())
        bottom = int(np.nonzero(mask)[0].max())
        found.append(Frame(cell_rgb, mask, body, soft, top, bottom))
    return found


# Havadaki durumlar kendi ayagina hizalanir: yuksekligi zaten fizik veriyor.
# Ortak zemin cizgisine hizalansalardi figur govdenin konumundan kopardi.
AIRBORNE = frozenset({"jump", "fall"})


@dataclass(frozen=True)
class Options:
    method: str = "mod"     # "mod" | "ortalama"
    lift: float = 0.85      # koyu ton kaldirma gamasi; 1.0 = dokunma
    # Olcu (ust kenar, capa): "govde" (silah/iz ayiklanmis, koyu sac dahil)
    # | "maske" (butun figur, eski yontem). Kaynak/Cagiran seridi
    # 16.12.2026'da "maske" ile uretildi; govde olcusu genis pelerinli
    # boss'u ~6 piksel kaydiriyor - yeniden uretimde ayni sonuc icin.
    measure: str = "govde"
    # Gri bant (yukseltme SONRASI parlaklik) ve hedefi - `_grey_band`.
    grey_band: tuple[int, int] | None = None
    # 130-260: kurkun ust ceyregi kemik (isik), gerisi acik gri; 120-200
    # duz gri battaniye, bantsiz beyaz blok (build/testshots/ardo2/band_grid.png).
    grey_target: tuple[int, int] = (130, 260)
    # Kopru en fazla kac piksel (`_bridge`). Varsayilan kisa: uzak savurma
    # izi govdeye yapismasin. Mizrakcinin yatay sapi kucultmede 1 pikselin
    # altina iniyor ve 20 piksel boyunca kopuyor - onda uzun kopru.
    bridge_max: int = BRIDGE_MAX
    # Kendi alt pikseline hizalanan durumlar; gerisi grubun ortak zeminine.
    # Kadroda bosta da burada: Codex tek hucreyi buyuk cizince (Sisen'in
    # 3. bosta karesi %17 buyuk, ayak 28 kaynak pikseli asagida) ortak
    # zemin onu yere gomuyordu. Kahramanlarda varsayilan - ciktilari ayni.
    own_floor: frozenset[str] = AIRBORNE
    # Kopruden sonra bundan kucuk kopuk parcalar atilir (en buyugu hic).
    # Codex'in yere koydugu golge lekesi govdeden ayri bir ada kaliyordu.
    min_part: int = 0
    # Konturla birlikte en fazla bu kadar satir (0 = sinir yok). Ustte
    # tasan satirlar kesilir, kontur kesigi kapatir. Sessiz'in hazirlikta
    # basin ustune kaldirdigi bicak golge elipsiyle 34 piksele cikiyordu.
    max_height: int = 0
    # Paylaşılan sayfada ilk hücre ve ızgaraya taşan pozların kaynak sınırları.
    start: int = 0
    bounds: dict[int, tuple[int, int, int, int]] | None = None
    accent: float = ACCENT_WEIGHT
    # Kaynakta büyük çizilen başın payını tüm pozlarda aynı oranda düzelt.
    head_band: tuple[float, float] | None = None


def _head_proportion(frame: Frame, band: tuple[float, float]) -> Frame:
    """Tepe ve taban sabit kalır, yalnız boyun çizgisi yukarı alınır."""
    old, new = band
    top, end = frame.top, frame.bottom + 1
    rows = np.arange(len(frame.mask))
    neck = top + (end - top) * new
    samples = np.interp(rows[top:end], [top, neck, end],
                        [top, top + (end - top) * old, end])
    # Yuvarlama son örneği tabanın bir satır altına taşıyabilir.
    rows[top:end] = samples.round().clip(top, frame.bottom).astype(int)
    return Frame(frame.rgb[rows], frame.mask[rows], frame.body[rows],
                 frame.soft[rows], top, frame.bottom)


def convert(frame: Frame, scale: float, target: Target, baseline: int,
            options: Options = Options()) -> pygame.Surface:
    """Tek kare: capaya oturt, kucult, quantize, kontur.

    `baseline` durumun ORTAK zemin satiri (hucre icinde). Kare kendi alt
    pikseline hizalansaydi kosunun havadaki kareleri yere cakilir,
    ziplayis kaybolurdu.
    """
    width, height = target.cell
    if options.head_band:
        frame = _head_proportion(frame, options.head_band)
    anchor = _band_center(frame.body, frame.top, frame.bottom - frame.top + 1)
    src_w, src_h = width / scale, height / scale
    # Kontur 1 px disari tasiyor: ayak satiri ve capa konturdan ONCE yerlesir.
    x0 = anchor - target.anchor_x / scale
    y0 = (baseline + 1) - target.foot_row / scale
    alpha = frame.mask.astype(np.uint8) * 255
    k = max(MIN_SUPERSAMPLE, int(src_w / width))
    lifted = _lift(frame.rgb, options.lift)
    if options.grey_band is not None:
        lifted = _grey_band(lifted, options.grey_band, options.grey_target)
    big_rgb, big_alpha = _sample(lifted, alpha, x0, y0, src_w, src_h, width, height, k)
    if options.method == "mod" and options.accent != ACCENT_WEIGHT:
        small_rgb, small_alpha = _mode_downscale(big_rgb, big_alpha, width, height, k,
                                                 options.accent)
    else:
        small_rgb, small_alpha = DOWNSCALERS[options.method](big_rgb, big_alpha,
                                                            width, height, k)
    solid = small_alpha >= ALPHA_CUT
    if options.measure == "govde":
        solid = _bridged(frame, lifted, solid, small_rgb,
                         (x0, y0, src_w, src_h, width, height, k), options.bridge_max)
    if options.min_part:
        solid = _without_specks(solid, options.min_part)
    if options.max_height:
        # Kontur ust ve alta birer satir ekleyecek.
        solid = _capped(solid, options.max_height - 2)
    small_alpha = np.where(solid, 255, 0).astype(np.uint8)
    q_rgb, q_alpha, _changed = quantize_arrays(small_rgb, small_alpha)
    out_rgb, out_alpha = add_outline(q_rgb, q_alpha, diagonal=False, pad=0)
    return from_arrays(out_rgb.astype(np.uint8), out_alpha.astype(np.uint8))


def _bridged(frame: Frame, lifted: np.ndarray, solid: np.ndarray,
             small_rgb: np.ndarray,
             window: tuple[float, float, float, float, int, int, int],
             limit: int = BRIDGE_MAX) -> np.ndarray:
    """Kopuk parcayi duyarli maskenin kaplamasindan gecen yolla bagla.

    Koprunun pikselleri kaynaktaki gercek rengi (koyu ahsap) aliyor -
    kontur rengi olsaydi sap koyu zeminde yine gorunmezdi. `small_rgb`
    yerinde guncelleniyor.
    """
    x0, y0, src_w, src_h, width, height, k = window
    soft = frame.soft.astype(np.uint8) * 255
    big_rgb, big_soft = _sample(lifted, soft, x0, y0, src_w, src_h, width, height, k)
    soft_rgb, coverage = _mean_downscale(big_rgb, big_soft, width, height, k)
    joined = _bridge(solid, coverage >= BRIDGE_CUT, limit)
    added = joined & ~solid
    small_rgb[added] = soft_rgb[added]
    return joined


def reference_height(source: Path, rows: int, cols: int, count: int,
                     options: Options | None = None) -> int:
    """Seridin ilk `count` karesinin (bosta) medyan boyu - olcek referansi.

    Bir karakterin B (dovus) ve C (tepki) sayfalarinda bosta pozu yok;
    olcek oradaki saldiri/hasar pozlarindan olculurse kayar. Hepsi ayni
    karakterin A sayfasindaki bosta boyuna baglaniyor.
    """
    options = options or Options()
    first = _frames(source, rows, cols, count, options.measure, options.start, options.bounds)
    return int(np.median([f.bottom - f.top + 1 for f in first]))


def load_sheet(source: Path, rows: int, cols: int, layout: list[tuple[str, int]],
               target: Target, ref_height: int,
               options: Options = Options()) -> dict[str, list[pygame.Surface]]:
    """Bir seridi durumlara bol ve donustur (diske yazmaz)."""
    # Kontur ust ve altta 1'er piksel ekliyor: govde 2 piksel kisa olculur.
    scale = (target.height - 2) / ref_height
    frames = _frames(source, rows, cols, sum(count for _state, count in layout),
                     options.measure, options.start, options.bounds)
    result: dict[str, list[pygame.Surface]] = {}
    cursor = 0
    for state, count in layout:
        group = frames[cursor:cursor + count]
        shared = max(f.bottom for f in group)
        result[state] = [convert(f, scale, target,
                                 f.bottom if state in options.own_floor else shared,
                                 options)
                         for f in group]
        cursor += count
    return result


def write_strips(result: dict[str, list[pygame.Surface]], folder: Path,
                 cell: tuple[int, int]) -> None:
    folder.mkdir(parents=True, exist_ok=True)
    for state, surfaces in result.items():
        strip = pygame.Surface((cell[0] * len(surfaces), cell[1]), pygame.SRCALPHA)
        for i, surface in enumerate(surfaces):
            strip.blit(surface, (i * cell[0], 0))
        save(strip, folder / f"{state}.png")


def import_frames(source: Path, rows: int, cols: int,
                  layout: list[tuple[str, int]], match: str, name: str,
                  out_dir: Path = SPRITE_DIR,
                  options: Options = Options(),
                  body: str | None = None) -> dict[str, list[pygame.Surface]]:
    ensure_display()
    target = measure_target(match, body)
    ref_height = reference_height(source, rows, cols, layout[0][1], options)
    result = load_sheet(source, rows, cols, layout, target, ref_height, options)
    write_strips(result, out_dir / name, target.cell)
    return result


def _layout(text: str) -> list[tuple[str, int]]:
    pairs = []
    for part in text.split(","):
        state, count = part.split(":")
        pairs.append((state.strip(), int(count)))
    return pairs


def main() -> int:
    parser = argparse.ArgumentParser(description="AI sprite seridini karelere boler.")
    parser.add_argument("source", type=Path)
    parser.add_argument("--izgara", default="4x4", help="satir x sutun")
    parser.add_argument("--durumlar", required=True, help="idle:4,run:8,attack1:4")
    parser.add_argument("--esle", required=True, help="olculecek prosedurel karakter")
    parser.add_argument("--govde", default=None,
                        help="boy/ayak bu (silahsiz) karakterden olculsun")
    parser.add_argument("--ad", required=True, help="cikti klasoru adi")
    parser.add_argument("--cikti", type=Path, default=SPRITE_DIR)
    parser.add_argument("--yontem", choices=sorted(DOWNSCALERS), default="mod")
    parser.add_argument("--olcu", choices=("govde", "maske"), default="govde",
                        help="ust kenar/capa: govde maskesi ya da butun figur (eski)")
    parser.add_argument("--aydinlat", type=float, default=0.85,
                        help="koyu ton gamasi (1.0 = dokunma)")
    args = parser.parse_args()
    rows, cols = (int(v) for v in args.izgara.lower().split("x"))
    result = import_frames(args.source, rows, cols, _layout(args.durumlar),
                           args.esle, args.ad, args.cikti,
                           Options(args.yontem, args.aydinlat, args.olcu), args.govde)
    for state, surfaces in result.items():
        print(f"  {state}: {len(surfaces)} kare")
    print(f"-> {args.cikti / args.ad}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
