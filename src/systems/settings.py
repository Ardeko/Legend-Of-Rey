"""Kalici ayarlar - goruntu, ses, oynanis.

Erisilebilirlik felsefesi (docs/menu-ui.md 5): **zorluk on ayari yok.**
"Kolay/Normal/Zor" secmiyorsun; mucadelenin hangi parcasini tutacagini
seciyorsun. Hicbir ayar "Kolay Mod" diye etiketlenmez, hicbir sey kilitlenmez.

Her ayar bir `Option` - degeri, secenekleri ve etiketleri birlikte tasir.
Boylece ayarlar ekrani listeyi gezerek kendini kurar; yeni bir ayar eklemek
tek satirlik is olur ve arayuz kodu hic degismez.
"""
from __future__ import annotations

import json
from dataclasses import dataclass
from typing import Any, Callable

from src.art import skins
from src.config import (
    BRIGHTNESS_DEFAULT, BRIGHTNESS_MAX, BRIGHTNESS_MIN, BRIGHTNESS_STEP,
)
from src.systems.save import SETTINGS_NAME, user_data_dir
from src.ui.i18n import t


@dataclass
class Option:
    """Tek bir ayar: anahtar, etiket **anahtarlari**, degerler.

    Etiketler dize degil dil anahtari tutar. Bu liste modul yuklenirken bir
    kez kurulur; metni burada saklasaydik oyuncunun dil degistirmesi hicbir
    sey yapmazdi - eski dil import aninda pismis olurdu. `label` ve `note`
    birer ozellik: cizim aninda, o anki dilde cozulurler.
    """

    key: str
    label_key: str
    values: tuple[Any, ...]
    label_keys: tuple[str, ...]
    default_index: int = 0
    note_key: str = ""                  # Ayarlar ekraninda alt aciklama

    @property
    def label(self) -> str:
        return t(self.label_key)

    @property
    def note(self) -> str:
        return t(self.note_key) if self.note_key else ""

    @property
    def labels(self) -> tuple[str, ...]:
        return tuple(t(k) for k in self.label_keys)

    def index_of(self, value: Any) -> int:
        try:
            return self.values.index(value)
        except ValueError:
            return self.default_index

    def label_for(self, value: Any) -> str:
        return t(self.label_keys[self.index_of(value)])


@dataclass
class Slider:
    """Surekli deger - ses seviyeleri ve parlaklik.

    Ses 0-1 kalir. Parlaklik 0.75-1.25: 1.0 tasarlandigi gibi, cubuk
    ortada, hem karartma hem acma mumkun. `adjust` eskiden her seyi
    0-1'e kistiriyordu - parlaklik cubugu varsayilanda dolu durur ve
    acmak imkansiz olurdu.
    """

    key: str
    label_key: str
    default: float = 1.0
    step: float = 0.05
    lo: float = 0.0
    hi: float = 1.0
    note_key: str = ""

    @property
    def label(self) -> str:
        return t(self.label_key)

    @property
    def note(self) -> str:
        return t(self.note_key) if self.note_key else ""

    def clamp(self, value: float) -> float:
        try:
            number = float(value)
        except (TypeError, ValueError):
            return self.default
        return max(self.lo, min(self.hi, number))

    def fill_ratio(self, value: float) -> float:
        """Cubuk dolulugu 0-1. Degeri degil, araliktaki yerini gosterir."""
        span = self.hi - self.lo
        if span <= 1e-9:
            return 1.0
        return (self.clamp(value) - self.lo) / span


def _skin_option(character: str, label_key: str) -> "Option":
    choices = skins.options(character)
    return Option(skins.SETTING_KEYS[character], label_key,
                  tuple(skin.key for skin in choices),
                  tuple(skin.label_key for skin in choices),
                  note_key="settings.skin_note")


# --- Sekme tanimlari --------------------------------------------------------
DISPLAY_OPTIONS: tuple[Option | Slider, ...] = (
    Option("fullscreen", "settings.fullscreen", (False, True),
           ("settings.fullscreen_windowed", "settings.fullscreen_on")),
    Option("scale", "settings.scale", (0, 2, 3, 4),
           ("settings.scale_auto", "settings.scale_2x", "settings.scale_3x",
            "settings.scale_4x")),
    Option("screen_shake", "settings.screen_shake", (0.0, 0.5, 1.0),
           ("common.off", "settings.screen_shake_low",
            "settings.screen_shake_normal"),
           default_index=2,
           note_key="settings.screen_shake_note"),
    Option("colorblind", "settings.colorblind",
           ("none", "protanopia", "deuteranopia", "tritanopia"),
           ("settings.colorblind_none", "settings.colorblind_prot",
            "settings.colorblind_deut", "settings.colorblind_trit")),
    Option("postfx", "settings.postfx", (0.0, 0.5, 1.0),
           ("common.off", "settings.postfx_low", "settings.postfx_normal"),
           default_index=2,
           note_key="settings.postfx_note"),
    Option("gpu", "settings.gpu", (True, False),
           ("common.on", "common.off"), note_key="settings.gpu_note"),
    Option("gpu_bloom", "settings.gpu_bloom", (0.0, 0.5, 1.0),
           ("common.off", "settings.postfx_low", "settings.postfx_normal"),
           default_index=2, note_key="settings.gpu_bloom_note"),
    Option("crt", "settings.crt", ("off", "soft"),
           ("common.off", "settings.crt_soft"), note_key="settings.crt_note"),
    Option("ui_scale", "settings.ui_scale", (1, 2),
           ("settings.ui_scale_normal", "settings.ui_scale_large"),
           note_key="settings.ui_scale_note"),
    # Fotosensitivite. Korku ayarindan **bagimsiz** tutuluyor: korkuyu
    # seven ama fotosensitif epilepsisi olan oyuncu, guvende olmak icin
    # butun katmani kapatmak zorunda kalmasin (docs/korku.md 8).
    # Parlama atlanir, OLAY atlanmaz.
    Option("flash_limit", "settings.flash_limit", (False, True),
           ("common.off", "common.on"),
           note_key="settings.flash_limit_note"),
    Slider("brightness", "settings.brightness",
           default=BRIGHTNESS_DEFAULT, step=BRIGHTNESS_STEP,
           lo=BRIGHTNESS_MIN, hi=BRIGHTNESS_MAX,
           note_key="settings.brightness_note"),
)

AUDIO_OPTIONS: tuple[Option | Slider, ...] = (
    Slider("volume_master", "settings.volume_master", default=0.9),
    Slider("volume_music", "settings.volume_music", default=0.6),
    Slider("volume_sfx", "settings.volume_sfx", default=0.8),
    Slider("volume_echo", "settings.volume_echo", default=0.7,
           note_key="settings.volume_echo_note"),
)

GAMEPLAY_OPTIONS: tuple[Option | Slider, ...] = (
    # Dil secenegi kendi adini hic cevirmez: "Türkçe" ve "English" her dilde
    # ayni yazilir. Yanlis dile dusen oyuncu geri donebilmeli.
    Option("language", "settings.language", ("tr", "en"),
           ("settings.lang_tr", "settings.lang_en")),
    Option("damage_taken", "settings.damage_taken", (0.5, 0.75, 1.0, 1.5),
           ("settings.pct_50", "settings.pct_75",
            "settings.pct_100", "settings.pct_150"),
           default_index=2),
    Option("enemy_speed", "settings.enemy_speed", (0.75, 1.0),
           ("settings.pct_75", "settings.pct_100"), default_index=1),
    Option("echo_penalty", "settings.echo_penalty", (True, False),
           ("common.on", "common.off"),
           note_key="settings.echo_penalty_note"),
    # Yanki tusu basili tutulur (gdd); tutmak motor engeli olan oyuncu
    # icin yorucu. Ac/kapa ayni bedeli oduyor - yalnizca parmak serbest
    # (CLAUDE.md 10, plan-buyuk-gecis Faz 2).
    Option("echo_toggle", "settings.echo_key", (False, True),
           ("settings.echo_key_hold", "settings.echo_key_toggle"),
           note_key="settings.echo_key_note"),
    Option("auto_combo", "settings.auto_combo", (False, True),
           ("common.off", "common.on"),
           note_key="settings.auto_combo_note"),
    Option("damage_numbers", "settings.damage_numbers", (False, True),
           ("common.off", "common.on"),
           note_key="settings.damage_numbers_note"),
    # Korku katmani (docs/korku.md). **Katman 1 asla kapanmaz** - Yanki'nin
    # yalan soylemesi bir korku efekti degil, oyunun ana mekanigi.
    # Kapanan Katman 2 (atmosfer) ve Katman 3 (sok).
    Option("horror", "settings.horror", ("full", "reduced", "off"),
           ("settings.horror_full", "settings.horror_reduced",
            "settings.horror_off"),
           note_key="settings.horror_note"),
    Option("rumble", "settings.rumble", (True, False),
           ("common.on", "common.off")),
    # **Gamepad varsayilan KAPALI** ve bu bir tercih degil bir zorunluluk.
    #
    # `pygame.joystick.init()` bu makinede **40.3 saniye** suruyor ve
    # sonunda sifir kol buluyor (olculdu). Sebep sistemde: SDL'in cihaz
    # taramasi bozuk bir surucude takilip zaman asimina dusuyor. Yedi ayri
    # SDL ayari denendi (HIDAPI, RAWINPUT, WGI, DIRECTINPUT, XINPUT,
    # THREAD), hicbiri degistirmedi; arka plan is parcacigi da ise
    # yaramadi cunku cagri GIL'i birakmiyor (40 saniyede ana is parcacigi
    # 1 tur donebildi).
    #
    # Yani tarama **kacinilmaz olarak** oyunu dondurur. Kolu olmayan
    # oyuncunun bunu odemesi icin hicbir sebep yok; kolu olan bir kez
    # aciyor ve o oturumda odiyor.
    Option("gamepad", "settings.gamepad", (False, True),
           ("common.off", "common.on"),
           note_key="settings.gamepad_note"),
)

# Kahraman gorunusu (Arda 17.12.2026). Secenekler `skins.SKINS`'ten: tek
# kaynak. Ayni deger yeni oyunun "Nasil gorunmek istersin?" adiminda da
# yaziliyor (`src/ui/skin_select.py`).
#
# Kendi sekmesi, cunku panel en fazla 11 satir tasiyor (satir en az
# GLYPH_HEIGHT + 3 = 14 piksel): Goruntu 11 satirla dolu, Oynanis'a
# eklenince 12. satir alttaki notun ustune biniyordu (`tests/test_skins.py`
# olctu). Ardo'nun paltosu gelince ayni satira bir secenek daha ekleniyor.
CHARACTER_OPTIONS: tuple[Option | Slider, ...] = (
    _skin_option("rey", "settings.skin_rey"),
    _skin_option("ardo", "settings.skin_ardo"),
)

# Tus atama sekmesi: girdileri `Binding` / `ResetBindings` - `Option` ya
# da `Slider` degil. Ayarlar ekrani uc turu de tanıyor.
#
# Ayri dosyada (`src/systems/bindings.py`) cunku tus atamanin kendi
# kurallari var: catisma, ayrilmis tuslar, son tusu koruma. Gerekce orada.
from src.systems.bindings import CONTROL_ENTRIES        # noqa: E402

TABS: tuple[tuple[str, tuple], ...] = (
    ("settings.tab_display", DISPLAY_OPTIONS),
    ("settings.tab_audio", AUDIO_OPTIONS),
    ("settings.tab_gameplay", GAMEPLAY_OPTIONS),
    ("settings.tab_character", CHARACTER_OPTIONS),
    ("settings.tab_controls", CONTROL_ENTRIES),
)

ALL_ENTRIES: tuple = DISPLAY_OPTIONS + AUDIO_OPTIONS + GAMEPLAY_OPTIONS + CHARACTER_OPTIONS


def _defaults() -> dict[str, Any]:
    values: dict[str, Any] = {}
    for entry in ALL_ENTRIES:
        if isinstance(entry, Option):
            values[entry.key] = entry.values[entry.default_index]
        else:
            values[entry.key] = entry.default
    values["bindings"] = {}
    values["vsync"] = True
    return values


class Settings:
    """Ayar deposu. Her degisiklik aninda diske yazilir.

    "Kaydet" butonu yok: oyuncunun ayar yapip cikmasi kendi hatasi degildir.
    """

    def __init__(self) -> None:
        self._path = user_data_dir() / SETTINGS_NAME
        self._values: dict[str, Any] = _defaults()
        self._listeners: list[Callable[[str, Any], None]] = []
        self.load()

    # --- Erisim -------------------------------------------------------------
    def get(self, key: str, fallback: Any = None) -> Any:
        return self._values.get(key, fallback)

    def set(self, key: str, value: Any) -> None:
        if self._values.get(key) == value:
            return
        self._values[key] = value
        for listener in self._listeners:
            listener(key, value)
        self.save()

    def __getitem__(self, key: str) -> Any:
        return self.get(key)

    def on_change(self, listener: Callable[[str, Any], None]) -> None:
        """Ayar degisince haberdar ol - tam ekran, ses, sarsinti icin."""
        self._listeners.append(listener)

    # --- Secenek gezinme ----------------------------------------------------
    def cycle(self, option: Option, direction: int) -> Any:
        """Secenegi ileri/geri kaydir ve yeni degeri doner."""
        index = option.index_of(self.get(option.key))
        index = (index + direction) % len(option.values)
        value = option.values[index]
        self.set(option.key, value)
        return value

    def adjust(self, slider: Slider, direction: int) -> float:
        value = slider.clamp(
            float(self.get(slider.key, slider.default))
            + direction * slider.step)
        self.set(slider.key, round(value, 3))
        return value

    def reset_to_defaults(self) -> None:
        for key, value in _defaults().items():
            self.set(key, value)

    # --- Kalicilik ----------------------------------------------------------
    def load(self) -> None:
        try:
            raw = json.loads(self._path.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            return          # Ilk calistirma ya da bozuk dosya - varsayilanlar
        if not isinstance(raw, dict):
            return
        by_key = {entry.key: entry for entry in ALL_ENTRIES}
        for key in self._values:
            if key not in raw:
                continue
            value = raw[key]
            entry = by_key.get(key)
            if isinstance(entry, Slider):
                value = round(entry.clamp(value), 3)
            elif isinstance(entry, Option) and (key in ("gpu", "gpu_bloom", "crt")
                                                or key in skins.SETTING_KEYS.values()):
                # Bozuk bir kayıt ilk çizimde shader'a geçersiz değer göndermesin.
                value = entry.values[entry.index_of(value)]
            self._values[key] = value

    def save(self) -> None:
        try:
            self._path.write_text(
                json.dumps(self._values, indent=2, ensure_ascii=False),
                encoding="utf-8")
        except OSError as exc:
            print(f"[settings] kaydedilemedi: {exc}")

    def as_dict(self) -> dict[str, Any]:
        return dict(self._values)
