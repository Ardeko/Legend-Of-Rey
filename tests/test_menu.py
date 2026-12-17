"""Menu ve kayit sistemi dogrulamasi.

`docs/menu-ui.md` ve `CLAUDE.md` 9'daki UX kurallarinin kodda gercekten
tuttugunu kanitlar. Ozellikle **kayit guvenligi**: yazma sirasinda cokme
olursa yedekten donulmeli.

Test gercek kullanici dizinine dokunmaz - gecici bir klasore yonlendirilir.

Calistir:
    python tests/test_menu.py
"""
from __future__ import annotations

import os
import shutil
import sys
import tempfile
from pathlib import Path

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
os.environ.setdefault("SDL_AUDIODRIVER", "dummy")

# **Oyuncunun kaydina DOKUNMA.** (08.09.2026)
#
# Sahneler `read_save()` ile kaydi yukluyor ve `_sync_abilities()` gibi
# yerler `write_save()` ile geri yaziyor - yani bu paketi calistirmak
# Arda'nin gercek ilerlemesini siliyordu. 55 altin ve secilmis balta
# boyle kayboldu; yedek dosyasi da ustune yazildigi icin
# kurtarilamadi.
#
# Bir test, oyuncunun verisine asla dokunmamali. Kayit dizini her
# calistirmada gecici bir klasore aliniyor.
os.environ["LORE_SAVE_DIR"] = tempfile.mkdtemp(prefix="lore_test_")

# Klasore **varsayilan bir kayit** tohumlaniyor. Bos birakilsaydi
# `read_save()` None donerdi ve sahnelerin `save_data`si None olurdu -
# oysa testler gercek bir kaydin varligina gore yazilmis (bayrak
# okuyor, bolum numarasi yaziyor). Amac oyuncunun dosyasindan
# kurtulmak, testlerin davranisini degistirmek degil.
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from src.systems.save import SaveData as _SaveData  # noqa: E402
from src.systems.save import write_save as _write_save  # noqa: E402

_write_save(_SaveData())

# Kayitlari gecici dizine yonlendir - gercek kaydi bozmayalim.
_TEMP = Path(tempfile.mkdtemp(prefix="lore_test_"))
os.environ["APPDATA"] = str(_TEMP)
os.environ["XDG_DATA_HOME"] = str(_TEMP)

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

import pygame  # noqa: E402

from src.config import MENU_TRANSITION_MAX_FRAMES  # noqa: E402
from src.core.game import Game  # noqa: E402
from src.systems.save import (  # noqa: E402
    SLOT_COUNT, SaveData, backup_path, delete_save, has_save,
    read_save, save_path,
    write_save,
)
from src.systems.settings import DISPLAY_OPTIONS, Settings, TABS  # noqa: E402
from src.ui import i18n  # noqa: E402
from src.ui.widgets import CONFIRM_FLASH_FRAMES, SELECT_ANIM_FRAMES  # noqa: E402

failures: list[str] = []


def clear_all_slots() -> None:
    """Her yuvayi siler.

    `delete_save()` **tek** yuvayi siliyor (aktif olani) ama menu
    `any_save()` soruyor - yani "kayit yok" durumu ancak hepsi
    silinince olusuyor. 09.09.2026'da iki slot gelince bu testi
    kirdi ve dogrusu buydu.
    """
    for slot in range(1, SLOT_COUNT + 1):
        delete_save(slot)


def check(condition: bool, label: str, detail: str = "") -> None:
    print(("OK " if condition else "!! ") + label + (f"  ({detail})" if detail else ""))
    if not condition:
        failures.append(label)


def make_game() -> Game:
    game = Game()
    return game


def step(game, count: int = 1, keys: tuple[int, ...] = ()) -> None:
    for index in range(count):
        game.input.begin_frame()
        if index == 0:
            for key in keys:
                game.input.handle_event(
                    pygame.event.Event(pygame.KEYDOWN, key=key))
        game.input.end_frame()
        game.scenes.update()
        game.scenes._flush()


def main() -> int:
    # Test gorunen metni dogruluyor; dili acikca sabitle ki makinede kayitli
    # ayar ne olursa olsun ayni sonucu versin.
    i18n.set_language("tr")

    # --- 1. Kayit guvenligi -------------------------------------------------
    print("--- kayit guvenligi ---")
    clear_all_slots()
    check(not has_save(), "baslangicta kayit yok")

    data = SaveData(chapter=2, chapter_name="İlk İniş", gold=310,
                    playtime_frames=60 * 60 * 34, secrets_found=1,
                    secrets_total=1)
    check(write_save(data), "kayit yazildi")
    check(has_save(), "kayit var")

    loaded, status = read_save()
    check(status == "ok" and loaded is not None, "kayit okundu", status)
    check(loaded.gold == 310 and loaded.chapter == 2, "kayit icerigi dogru",
          f"bolum {loaded.chapter}, {loaded.gold} altin")
    check(loaded.playtime_text == "34dk", "sure metni dogru",
          loaded.playtime_text)

    # Ikinci yazma yedek olusturmali.
    data.gold = 420
    write_save(data)
    check(backup_path().is_file(), "ikinci yazmada yedek olustu")

    # Ana kaydi boz - yedekten donulmeli.
    save_path().write_text("{bozuk json", encoding="utf-8")
    recovered, status = read_save()
    check(status == "backup" and recovered is not None,
          "bozuk kayitta yedekten donuldu", status)
    check(recovered.gold == 310, "yedek onceki surumu tasiyor",
          f"{recovered.gold} altin")

    # Iki dosya da bozuksa cokmemeli.
    backup_path().write_text("bu da bozuk", encoding="utf-8")
    nothing, status = read_save()
    check(nothing is None and status == "none",
          "iki dosya da bozuksa temiz basarisizlik", status)

    clear_all_slots()

    # --- 2. Ayarlar ---------------------------------------------------------
    print("\n--- ayarlar ---")
    settings = Settings()
    # Bes sekme: Goruntu, Ses, Oynanis, Karakter, **Tuslar**. Tuslar
    # 30.08.2026'da eklendi (`CLAUDE.md` 10'un bastan zorunlu tuttugu tus
    # yeniden atama), Karakter 17.12.2026'da (gorunus secimi,
    # `tests/test_skins.py`). Sayiyi degil **hangi sekmeler oldugunu**
    # sinamak daha bilgilendirici: bir sekme yanlislikla dusetse sayi
    # yine tutabilir.
    tab_keys = [key for key, _ in TABS]
    check(tab_keys == ["settings.tab_display", "settings.tab_audio",
                       "settings.tab_gameplay", "settings.tab_character",
                       "settings.tab_controls"],
          "bes sekme, dogru sirada", ", ".join(tab_keys))

    shake_option = next(o for o in DISPLAY_OPTIONS
                        if getattr(o, "key", "") == "screen_shake")
    check(settings.get("screen_shake") == 1.0, "sarsinti varsayilani Normal")
    settings.cycle(shake_option, 1)
    check(settings.get("screen_shake") == 0.0, "sarsinti kapatilabiliyor",
          str(settings.get("screen_shake")))

    # Diske yazilmali - "Kaydet" butonu yok.
    reloaded = Settings()
    check(reloaded.get("screen_shake") == 0.0, "ayar diske yazildi")

    labels = [o.label for o in TABS[2][1]]
    check(not any("Kolay" in label for label in labels),
          "hicbir ayar 'Kolay Mod' diye etiketlenmemis")

    settings.reset_to_defaults()

    # --- 3. Ana menu --------------------------------------------------------
    print("\n--- ana menu ---")
    from src.ui.menu import MainMenuScene

    game = make_game()
    game.scenes.set_root(MainMenuScene, transition=False)
    game.scenes._flush()
    menu_scene = game.scenes.current
    step(game, 2)

    devam = menu_scene.menu.items[0]
    check(devam.text == "DEVAM ET", "DEVAM ET en ustte")
    check(not devam.visible, "kayit yokken DEVAM ET GORUNMEZ (gri degil)")
    check(menu_scene.menu.selected.text == "YENİ OYUN",
          "kayit yokken YENI OYUN secili", menu_scene.menu.selected.text)

    cikis = menu_scene.menu.items[-1]
    check(cikis.text == "ÇIKIŞ" and cikis.gap_before,
          "CIKIS en altta ve boslukla ayrilmis")

    # Kayit varken DEVAM ET gorunur ve onceden secili olmali.
    write_save(SaveData(chapter=3, chapter_name="Meşale Mahzeni", gold=120))
    menu_scene.on_resume()
    check(menu_scene.menu.items[0].visible, "kayit varken DEVAM ET gorunur")
    check(menu_scene.menu.selected.text == "DEVAM ET",
          "kayit varken DEVAM ET onceden secili",
          menu_scene.menu.selected.text)
    # Final bayragi SaveData.finished degil, diskteki flags icinde tutulur.
    # Menu finalde Cemo'yu ancak gercek kayit semasini okuyarak gosterebilir.
    from src.ui.menu_scene import stage_for
    finished = SaveData(chapter=18, flags={"finished": True})
    check(stage_for(finished).index == 5 and stage_for(finished).cemo,
          "final kaydi uc karakterli sicak menu sahnesini aciyor")

    # --- 4. Uzerine yazma uyarisi -------------------------------------------
    #
    # **09.09.2026'da yer degistirdi.** Onay artik ana menude degil
    # yuva ekraninda (`src/ui/slot_select.py`): iki slot gelince
    # "nereye baslanacagi" bir secim oldu ve onay o secimin yaninda
    # duruyor. Iki yerde iki ayri onay diyalogu tutmak ikisinin bir
    # gun ayrismasi demekti.
    #
    # **Olculen kural degismedi** (`CLAUDE.md` §9): yikici eylem onay
    # ister ve varsayilan secim daima IPTAL.
    print("\n--- uzerine yazma (yuva ekraninda) ---")
    menu_scene.menu.index = 1               # YENI OYUN
    menu_scene.menu.activate()
    game.scenes._flush()
    slot_scene = game.scenes.current
    check(type(slot_scene).__name__ == "SlotSelectScene",
          "YENI OYUN yuva ekranini aciyor", type(slot_scene).__name__)
    check(slot_scene.mode == "new", "ekran 'yeni' kipinde", slot_scene.mode)

    slot_scene.menu.index = 0               # 1. yuva - dolu
    slot_scene.menu.activate()
    check(slot_scene.confirm is not None,
          "dolu yuva secilince onay soruyor")
    check(slot_scene.confirm.selected.text == "İPTAL",
          "yikici eylemde varsayilan secim IPTAL",
          slot_scene.confirm.selected.text)
    check(slot_scene.confirm.items[1].danger,
          "yikici secenek tehlike olarak isaretli")
    slot_scene.confirm.activate()           # IPTAL
    check(slot_scene.confirm is None, "IPTAL uyariyi kapatti")
    check(has_save(1), "IPTAL kaydi SILMEDI")

    # Bos yuva onay sormadan geciyor - silinecek bir sey yok.
    slot_scene.menu.index = 1               # 2. yuva - bos
    slot_scene.menu.activate()
    check(slot_scene.confirm is None,
          "bos yuvada onay YOK - silinecek bir sey yok")
    game.scenes._flush()

    # Ana menuye don.
    game.scenes.set_root(MainMenuScene, transition=False)
    game.scenes._flush()
    menu_scene = game.scenes.current

    # --- 5. Gecis sureleri --------------------------------------------------
    print("\n--- gecis sureleri ---")
    check(SELECT_ANIM_FRAMES <= MENU_TRANSITION_MAX_FRAMES,
          f"secim animasyonu <= {MENU_TRANSITION_MAX_FRAMES} kare",
          f"{SELECT_ANIM_FRAMES}")
    check(CONFIRM_FLASH_FRAMES <= MENU_TRANSITION_MAX_FRAMES,
          f"onay flasi <= {MENU_TRANSITION_MAX_FRAMES} kare",
          f"{CONFIRM_FLASH_FRAMES}")
    check(game.scenes.transition.frames <= MENU_TRANSITION_MAX_FRAMES,
          "sahne gecisi siniri asmiyor",
          f"{game.scenes.transition.frames}")

    # --- 6. Gezinme gorunmezi atliyor mu ------------------------------------
    print("\n--- gezinme ---")
    clear_all_slots()
    menu_scene.on_resume()
    labels_seen = []
    for _ in range(5):
        labels_seen.append(menu_scene.menu.selected.text)
        menu_scene.menu.move(1)
    check("DEVAM ET" not in labels_seen,
          "gezinme gorunmez ogeyi atliyor", str(labels_seen))
    check("EKSTRALAR" not in labels_seen,
          "gezinme kapali ogeyi atliyor")

    # --- 7. Karakter secimi -------------------------------------------------
    print("\n--- karakter secimi ---")
    from src.ui.character_select import CHARACTERS, CharacterSelectScene

    game.scenes.set_root(CharacterSelectScene, transition=False)
    game.scenes._flush()
    select = game.scenes.current
    step(game, 2)
    check(len(CHARACTERS) == 2, "iki karakter")
    check(CHARACTERS[0].key == "rey" and CHARACTERS[0].has_echo,
          "Rey'in Yankisi var")
    check(CHARACTERS[1].key == "ardo" and not CHARACTERS[1].has_echo,
          "Ardo'nun Yankisi yok")

    select.index = 1
    select._confirm()
    # 17.12.2026: karakterden sonra gorunus secimi (`src/ui/skin_select.py`);
    # kayit onun onayinda yaziliyor. Akisin tamami `tests/test_skins.py`.
    game.scenes._flush()
    game.scenes.current._confirm()
    saved, _ = read_save()
    check(saved is not None and saved.character == "ardo",
          "secilen karakter kaydedildi",
          saved.character if saved else "kayit yok")
    check(saved.max_health == 120, "Ardo'nun cani 120", str(saved.max_health))

    # --- 8. Ayarlar ekrani --------------------------------------------------
    print("\n--- ayarlar ekrani ---")
    from src.ui.settings_scene import SettingsScene

    game.scenes.set_root(SettingsScene, transition=False)
    game.scenes._flush()
    settings_scene = game.scenes.current
    step(game, 2)
    check(settings_scene.tabs.index == 0, "ilk sekme GORUNTU")

    before = game.settings.get("colorblind")
    settings_scene.row = 3                   # Renk koru modu
    settings_scene._adjust(1)
    check(game.settings.get("colorblind") != before,
          "renk koru modu degistirilebiliyor",
          str(game.settings.get("colorblind")))

    settings_scene.tabs.index = 1            # SES
    settings_scene.row = 0
    volume_before = game.settings.get("volume_master")
    settings_scene._adjust(-1)
    check(game.settings.get("volume_master") < volume_before,
          "ses seviyesi kisilabiliyor",
          f"{volume_before} -> {game.settings.get('volume_master')}")

    # Arda'nin geri bildirimi: "Ses'e gitmek icin en asagiya inmek
    # gerekiyor sacma" - artik listenin ucundan tasmadan DOGRUDAN
    # sekme degistirilebiliyor (Tab tusu + fare tikla).
    settings_scene.tabs.index = 0
    settings_scene.row = 0
    step(game, 2, keys=(pygame.K_TAB,))
    check(settings_scene.tabs.index == 1,
          "Tab tusu satirdan bagimsiz dogrudan sonraki sekmeye atliyor",
          f"sekme={settings_scene.tabs.index}")

    # Fare ile sekme basligina tiklama: `pygame.mouse.get_pos()` "dummy"
    # video suruculusunde gercek bir imlec konumu vermiyor - test icin
    # gecici olarak sabit bir konum donecek sekilde degistiriliyor.
    settings_scene.tabs.index = 0
    settings_scene.row = 2                   # Listenin ortasinda - uctan degil
    target_tab = 2                           # OYNANIS
    target_rect = settings_scene.tabs.tab_rect(target_tab)
    screen_x = int(target_rect.centerx * game.scale + game.viewport.x)
    screen_y = int(target_rect.centery * game.scale + game.viewport.y)
    original_get_pos = pygame.mouse.get_pos
    pygame.mouse.get_pos = lambda: (screen_x, screen_y)
    try:
        settings_scene._click()
    finally:
        pygame.mouse.get_pos = original_get_pos
    check(settings_scene.tabs.index == target_tab,
          "fare ile sekme basligina tiklayinca dogrudan o sekmeye geciliyor",
          f"sekme={settings_scene.tabs.index}")

    # --- 9. Duraklatma ------------------------------------------------------
    print("\n--- duraklatma ---")
    from src.scenes.combat_room import CombatRoomScene
    from src.ui.pause import PauseScene

    game.scenes.set_root(CombatRoomScene, transition=False)
    game.scenes._flush()
    step(game, 3)
    game.scenes.push(PauseScene, save_data=read_save()[0])
    game.scenes._flush()
    pause = game.scenes.current
    check(isinstance(pause, PauseScene), "duraklatma acildi")
    check(len(game.scenes.stack) == 2, "oyun yiginda kaldi",
          f"{len(game.scenes.stack)} sahne")
    check(pause.blocks_update and not pause.blocks_draw,
          "oyun donar ama gorunur kalir")

    pause._ask_quit()
    check(pause.saved_notice > 0,
          "ana menuye donmeden once kaydedildi ve bildiriliyor")
    check(pause.confirm_quit.selected.text == "İPTAL",
          "ana menu onayinda varsayilan IPTAL")

    # Buradaki `game.shutdown()` + yeni `Game()` cifti KALDIRILDI:
    # `pygame.quit()` sonrasi bir sonraki `pygame.init()` bu makinede
    # 40 SANIYE suruyor (olculdu 23.08.2026; kodla ilgisi yok, SDL
    # yeniden baslatma maliyeti). Ayni Game surdurulunce hem 40 saniye
    # kazaniliyor hem de `Canvas.resolve()`'un istedigi acik ekran modu
    # zaten korunmus oluyor.

    # --- 10. Ozel imlec (C&C tarzi) ------------------------------------------
    print("\n--- ozel imlec ---")
    from src.ui import cursor

    game.scenes.set_root(CombatRoomScene, transition=False)
    game.scenes._flush()

    sprite = cursor.sprite()
    check(sprite.get_size()[0] > 0 and sprite.get_size()[1] > 0,
          "imlec yuzeyi uretiliyor", str(sprite.get_size()))
    check(cursor.sprite() is sprite, "imlec bir kez uretilip onbellekten okunuyor")

    check(game.input.last_device == "keyboard",
          "basta ozel imlec gizli (fare henuz kullanilmadi)")
    game.input.last_device = "mouse"
    step(game, 1)
    game._render()          # cokmeden calismali - konum ekran disinda olsa bile
    check(True, "fare 'son kullanilan' iken render cokmuyor")
    game.shutdown()

    # --- HUD can cubugu: bolmeli + hayalet ----------------------------------
    print("\n--- can cubugu ---")
    from src.ui.hud import GHOST_DELAY_FRAMES, HEALTH_SEGMENTS, HUD

    check(HEALTH_SEGMENTS >= 4,
          "can cubugu bolmeli - 'kac vurus kaldi' sayilarak okunuyor",
          str(HEALTH_SEGMENTS) + " bolme")

    class _FakePlayer:
        """HUD'un okudugu iki alan: `health` (aciga cikarma tetikleyicisi)
        ve `health_ratio` (cizim)."""

        def __init__(self) -> None:
            self.ratio = 1.0

        @property
        def health(self) -> int:
            return int(self.ratio * 100)

        @property
        def health_ratio(self) -> float:
            return self.ratio

    _hud = HUD(game)
    _fake = _FakePlayer()
    _hud.update(_fake)
    _fake.ratio = 0.4
    for _ in range(GHOST_DELAY_FRAMES - 2):
        _hud.update(_fake)
    check(_hud.ghost_ratio > 0.9,
          "hasarin hemen ardindan hayalet HALA yukarida (darbe okunuyor)",
          str(round(_hud.ghost_ratio, 2)))
    for _ in range(200):
        _hud.update(_fake)
    check(abs(_hud.ghost_ratio - 0.4) < 0.01,
          "hayalet sonunda gercek cana yetisiyor",
          str(round(_hud.ghost_ratio, 2)))

    # Iyilesme GERIDEN gelmemeli - kazanc hemen okunmali.
    _fake.ratio = 0.9
    _hud.update(_fake)
    check(abs(_hud.ghost_ratio - 0.9) < 0.01,
          "can artinca hayalet ANINDA yetisiyor (iyilesme gecikmiyor)",
          str(round(_hud.ghost_ratio, 2)))

    print("\n=== SONUC ===")
    if failures:
        print(f"{len(failures)} BASARISIZ:")
        for item in failures:
            print(f"  - {item}")
        return 1
    print("Menu, kayit ve ayarlar belgedeki UX kurallarina uyuyor.")
    return 0


try:
    code = main()
finally:
    shutil.rmtree(_TEMP, ignore_errors=True)
raise SystemExit(code)
