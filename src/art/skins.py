"""Gorunusler - kahramanin hangi TAM sprite setiyle cizildigi.

Arda, 17.12.2026: *"ayarlara bir gorunus secenegi eklemek ve oyun basinda
rey ve ardo sectikten sonra nasil gorunmek istersin kismi yapip skin
sectirmek isterdim."* Magazadan alinan kiyafet fikri (`docs/plan-kiyafet.md`)
gorsel yuku yuzunden birakildi; bu ise elde zaten TAM olan setleri
secilebilir yapiyor - yeni gorsel istemiyor.

## Gorunus = tam set

Bir gorunus, karakterin **alti silah varyantinin altisini** ve her birinin
on alti durumunu tasir (`CLAUDE.md` §6: yarim karakter konmaz).

    coat      assets/sprites/skins/ardo_coat/<varyant>/ Paltolu Ardo
    ai        assets/sprites/<varyant>/              Rey ve Kürklü Ardo
    ai_v1     assets/sprites/skins/ardo_v1/<varyant>/ ilk AI Ardo (16.12)
    classic   klasor yok                              prosedurel - kodla cizilen

Prosedurel gorunus bedava: AI klasoru "yokmus gibi" davranilinca
`sprite_override` hicbir seridi degistirmiyor ve oyun ilk haline donuyor.

## Neden modul durumu

Gorunus, renk korlugu modu gibi bir **cizim ayari**: `palette.set_mode`
ile ayni desen. Ayar (`skin_rey`, `skin_ardo`) `Game` kurulurken ve
degisince buraya uygulanir; `sprite_override` her serit yolunu buradan
cozer. Yuzlerce `Animator(...)` cagrisina (oyuncu, yoldas, ara sahneler,
ekipman onizlemesi) gorunus parametresi tasimak yerine tek kaynak.
`generation` sayaci degisimi canli animatorlere duyurur (`Animator.update`).

## Siluet

Rey/Ardo boşta IoU farki kurali %22 (`tests/test_sprites.py`). Ilk AI
Ardo (`ai_v1`) Rey'e %17.4'te kaliyordu - degistirilme sebebi buydu.
Arda (17.12.2026) onu yine de secenek olarak istedi: varsayilan DEGIL,
yalniz oyuncu bilerek secerse. Test bu gorunus icin esigi acikca %15
tutuyor.
"""
from __future__ import annotations

from dataclasses import dataclass

AI = "ai"
AI_V1 = "ai_v1"
CLASSIC = "classic"
COAT = "coat"


@dataclass(frozen=True)
class Skin:
    """Tek gorunus. `folder`: SPRITE_DIR'e gore alt klasor; "" = kok, None = prosedurel."""

    key: str
    label_key: str
    note_key: str
    folder: str | None


# Etiket anahtarlari ACIKCA yaziliyor: `tests/test_lang.py` kodu tarayip
# kullanilan her anahtarin tabloda oldugunu dogruluyor.
SKINS: dict[str, tuple[Skin, ...]] = {
    "rey": (
        Skin(AI, "skin.rey_ai", "skin.rey_ai_note", ""),
        Skin(CLASSIC, "skin.classic", "skin.classic_note", None),
    ),
    "ardo": (
        Skin(COAT, "skin.ardo_coat", "skin.ardo_coat_note", "skins/ardo_coat"),
        Skin(AI, "skin.ardo_ai", "skin.ardo_ai_note", ""),
        Skin(AI_V1, "skin.ardo_v1", "skin.ardo_v1_note", "skins/ardo_v1"),
        Skin(CLASSIC, "skin.classic", "skin.classic_note", None),
    ),
}
SETTING_KEYS: dict[str, str] = {"rey": "skin_rey", "ardo": "skin_ardo"}

# Ayarlar ve seçim ekranı da ilk kartı varsayılan kabul eder.
_active: dict[str, str] = {name: choices[0].key for name, choices in SKINS.items()}
# Her degisimde artar; animatorler kendi kopyalariyla karsilastirip
# karelerini yeniden ister.
generation = 0


def owner(name: str) -> str | None:
    """Sprite adinin karakteri: `ardo_spear` -> `ardo`. Kahraman degilse None."""
    base = name.split("_", 1)[0]
    return base if base in SKINS else None


def options(character: str) -> tuple[Skin, ...]:
    return SKINS.get(character, ())


def find(character: str, key: str | None) -> Skin | None:
    """Karakterin `key` gorunusu; bilinmiyorsa ilki (varsayilan)."""
    choices = options(character)
    if not choices:
        return None
    return next((skin for skin in choices if skin.key == key), choices[0])


def active(character: str) -> str:
    return _active.get(character, AI)


def set_active(character: str, key: object) -> bool:
    """Gorunusu uygula. Bilinmeyen anahtar varsayilana duser. Degistiyse True."""
    global generation
    skin = find(character, key if isinstance(key, str) else None)
    if skin is None or _active.get(character) == skin.key:
        return False
    _active[character] = skin.key
    generation += 1
    return True


def apply_settings(settings) -> bool:
    """Ayar deposundaki iki gorunusu uygula. Herhangi biri degistiyse True."""
    changed = False
    for character, key in SETTING_KEYS.items():
        changed |= set_active(character, settings.get(key))
    return changed


def folder_for(name: str, key: str | None = None) -> str | None:
    """Sprite adinin serit alt klasoru: "" kok, "skins/..." alt, None prosedurel.

    `key` verilirse etkin gorunus yerine o gorunus (secim ekrani onizlemesi).
    Kahraman olmayan adlar her zaman kokten.
    """
    character = owner(name)
    if character is None:
        return ""
    skin = find(character, key if key is not None else active(character))
    return None if skin is None else skin.folder
