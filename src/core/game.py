"""Ana dongu: sabit 60 kare, 480x270 ic yuzey, tam sayi olcekleme.

**Sabit adim, kare birimi.** Fizik her zaman 1/60'lik esit adimlarla ilerler.
Makine yavassa birden fazla adim yakalanir, hizliysa beklenir. `dt` tabanli
fizik yapilmaz - degisken adim combo penceresini bozar (CLAUDE.md 4).

**Ölçekleme.** 480×270 tuval GL veya `pygame.transform.scale` ile tam
sayı katında büyütülür. İki yol da aynı görünümü kullanır.

**Hitstop burada yasar.** Vurus aninda birkac kare fizik ve animasyon durur,
cizim surer. `game.hitstop(frames)` cagirmak yeterli; tum sahneler yararlanir.
Bu, en yuksek getirili 15 satirlik kod (docs/dovus-sistemi.md 5).
"""
from __future__ import annotations

import time
from pathlib import Path

import pygame

from src.art import brightness, palette, postfx, skins
from src.audio import synth
from src.audio.mixer import AudioMixer
from src.config import (
    BRIGHTNESS_DEFAULT, FPS, GPU_GL_VERSION, INTERNAL_HEIGHT, INTERNAL_WIDTH,
    MAX_CATCHUP_FRAMES,
)
from src.core import display
from src.core.gpu import GpuPresenter
from src.core.input import Action, InputManager
from src.core.scene import SceneManager
from src.systems.settings import Settings
from src.ui import cursor, i18n

WINDOW_TITLE = "Legend of Rey"
MIN_SCALE = 1
MAX_SCALE = 8
# Baslik cubugu + kenarlik payi. `set_mode` **ic alani** kuruyor; pencere
# cercevesi onun disinda kalip pencereyi asagi itiyor. Bir donem
# `SCALE_SCREEN_MARGIN = 80` diye kaba bir pay vardi ve gorev cubugunu
# hesaba katmiyordu - artik gercek calisma alani soruluyor
# (`src/core/display.py`), bu sabit yalnizca cerceveyi karsiliyor.
WINDOW_CHROME_HEIGHT = 40


def viewport_for(width: int, height: int) -> tuple[int, pygame.Rect]:
    """Verilen ekran icin (olcek, ortalanmis dikdortgen).

    Olcek **daima tam sayi**: piksel art kesirli olcekte titrer ve bulanir.
    Artan yer siyah bant olarak kalir - gerdirmek bozmaktan iyidir demiyoruz,
    bant birakmak dogru olan.

    Sahne disinda tutuldu ki tam ekran matematigi bir pencere acmadan
    dogrulanabilsin (tests/test_window.py).
    """
    scale = max(MIN_SCALE,
                min(width // INTERNAL_WIDTH, height // INTERNAL_HEIGHT))
    view_w, view_h = INTERNAL_WIDTH * scale, INTERNAL_HEIGHT * scale
    return scale, pygame.Rect((width - view_w) // 2, (height - view_h) // 2,
                              view_w, view_h)


def window_origin(size: tuple[int, int], fullscreen: bool,
                  monitor: display.Monitor | None = None) -> tuple[int, int]:
    """Pencerenin masaustundeki sol ust kosesi.

    `set_mode` var olan bir pencereyi **tasimiyor** - yalnizca yeniden
    boyutlandiriyor. Konum ayrica verilmezse pencere nerede idiyse
    orada kaliyor, ve tam ekranda bu su hataya yol aciyordu:

        pencere (2560, 1440) ama konum (560, 315)
        -> solda 560, ustte 315 piksel masaustu goruluyor
        -> sag alt kose ekran disinda kaliyor

    **Oyuncunun uzerinde oldugu ekranda kaliniyor.** Bir donem tam ekran
    kosulsuz (0, 0)'a gidiyordu - yani daima birincil monitore. Iki
    ekranli bir masaustunde bu, ikinci ekranda oynayan oyuncuyu F11'e
    basinca **diger ekrana firlatiyordu** (olculdu, `src/core/display.py`
    baslik notu). Ekran secimi artik `display.current()`'in isi; burasi
    yalnizca o ekranin icine yerlestiriyor.

    Pencereli kipte ekranin **calisma alanina** gore ortalaniyor -
    gorev cubugunun kapladigi yer haric. Tam alana gore ortalasaydik
    pencerenin alti gorev cubugunun altinda kalirdi.
    """
    screen = monitor or display.current(size)
    if fullscreen:
        return screen.bounds.topleft
    area = screen.work
    return (area.x + max(0, (area.width - size[0]) // 2),
            area.y + max(0, (area.height - size[1]) // 2))


def place_window(size: tuple[int, int], fullscreen: bool,
                 monitor: display.Monitor | None = None) -> None:
    """Pencereyi `window_origin`'in soyledigi yere koyar.

    Konum hesabi ayri tutuldu ki pencere acmadan dogrulanabilsin
    (`tests/test_window.py`); tasima isi burada.
    """
    move = getattr(pygame.display, "set_window_position", None)
    if move is None:            # cok eski pygame - konum ayarlanamaz
        return
    try:
        # Tek **dizi** aliyor, iki ayri sayi degil.
        move(window_origin(size, fullscreen, monitor))
    except pygame.error:
        pass


def scale_fits(scale: int, monitor: display.Monitor) -> bool:
    """`scale` katindaki pencere bu ekranin calisma alanina siğiyor mu?

    Yukseklikte ayrica `WINDOW_CHROME_HEIGHT` dusuluyor: `set_mode`
    **ic alani** kuruyor, baslik cubugu ve kenarlik onun disinda kalip
    pencereyi asagi itiyor.
    """
    area = monitor.work
    return (INTERNAL_WIDTH * scale <= area.width
            and INTERNAL_HEIGHT * scale <= area.height - WINDOW_CHROME_HEIGHT)


def largest_scale(monitor: display.Monitor) -> int:
    """Bu ekrana siğan en buyuk tam sayi olcek."""
    for scale in range(MAX_SCALE, MIN_SCALE, -1):
        if scale_fits(scale, monitor):
            return scale
    return MIN_SCALE


def desktop_size() -> tuple[int, int]:
    """Gercek masaustu cozunurlugu.

    `pygame.display.Info()` **bunun icin kullanilamaz**: bir pencere
    acildiktan sonra masaustunu degil o anki kipi doner.
    `get_desktop_sizes()` kipten bagimsiz.

    Sahne disinda tutuldu ki `tests/test_display.py` dogrulayabilsin.
    """
    try:
        sizes = pygame.display.get_desktop_sizes()
        if sizes and sizes[0][0] > 0 and sizes[0][1] > 0:
            return sizes[0]
    except (pygame.error, AttributeError):
        pass
    return (INTERNAL_WIDTH * 3, INTERNAL_HEIGHT * 3)


class Game:
    @staticmethod
    def _init_pygame() -> None:
        # Mixer formati alt sistem acilmadan ONCE kilitlenir (44.1kHz mono) -
        # sonradan cagrilirsa platforma gore degisen bir varsayimla kalirdik.
        synth.init_mixer()

        # **`pygame.init()` CAGRILMIYOR.** O cagri BUTUN alt sistemleri
        # aciyor, joystick dahil - ve joystick taramasi bu makinede
        # **40.30 saniye** suruyor (olculdu, sonunda sifir kol buluyor):
        #
        #     display.init     0.00 sn
        #     font.init        0.00 sn
        #     joystick.init   40.30 sn   <-- burada
        #     mixer.init       0.00 sn
        #
        # Sebep sistemde: SDL'in cihaz taramasi bozuk bir surucude
        # (Arda'nin tespiti: NGENUITY/HyperX) takilip zaman asimina
        # dusuyor. Yedi ayri SDL ayari denendi (HIDAPI, RAWINPUT, WGI,
        # DIRECTINPUT, XINPUT, THREAD), hicbiri degistirmedi - sure her
        # seferinde 40.3 saniye, yani sabit bir zaman asimi.
        #
        # Oyunun bunu beklemesi gerekmiyor: klavye ve fare hazir, kol
        # `JOYDEVICEADDED` ile zaten sonradan da yakalaniyor
        # (`input.py`). Bu yuzden yalnizca gereken alt sistemler
        # aciliyor; joystick arka planda (`InputState`).
        pygame.display.init()
        pygame.font.init()
        # **Ses alt sistemi elle aciliyor** ve bu satiri unutmak butun
        # oyunun sesini kesti (Arda, 30.08.2026: *"main.py ile
        # calistirdigimda oyunun seslerini duyamiyorum"*).
        #
        # `synth.init_mixer()` yalnizca `pre_init` yapiyor - formati
        # secer, alt sistemi ACMAZ. Acan sey `pygame.init()` idi ve o
        # cagri joystick yuzunden kaldirildi. Yukaridaki olcum
        # tablosunda "mixer.init 0.00 sn" yaziyor; olcup eklemeyi
        # atlamisim.
        #
        # Ses cihazi olmayan bir makinede oyun **calismaya devam
        # etmeli**: mixer acilamazsa `AudioMixer` sessiz calisiyor.
        try:
            pygame.mixer.init()
        except pygame.error as exc:
            print(f"[ses] mixer acilamadi, sessiz devam: {exc}")

    def __init__(self, settings: Settings | None = None) -> None:
        self._init_pygame()
        self.settings = settings or Settings()
        self.settings.on_change(self._on_setting_changed)
        # Gorev 10: gercek kaydedilmis ses yok, dalga formlari koddan
        # sentezleniyor (`src/audio/`) - CLAUDE.md 6'nin sprite ilkesiyle
        # ayni. `AudioMixer` kendi paylasilan onbellegini kullanir, burada
        # yalnizca ayarlara (hacim) erisim icin bir ornek tutuluyor.
        self.audio = AudioMixer(self.settings)
        # Kayitli dili **arayuz kurulmadan once** uygula: menuler kurulurken
        # metinleri o anki dilden cozuyor.
        self._apply_language(self.settings.get("language", i18n.DEFAULT_LANGUAGE))
        # Renk korlugu modu da **sprite/tileset hic uretilmeden once**
        # uygulanir - sonradan degisirse _on_setting_changed onbellekleri
        # temizler ve bir sonraki cizimde yeniden uretilirler.
        palette.set_mode(self.settings.get("colorblind", "none"))
        # Kahraman gorunusu (`src/art/skins.py`) de ayni sebeple sprite
        # uretilmeden once.
        skins.apply_settings(self.settings)

        self.input = InputManager(self.settings.get("bindings"),
                                  self.settings.get("pad_bindings"))
        # Kayitli kol ayarini uygula. **Acilis yolunda 40 saniye demek** -
        # ama oyuncu bunu bilerek acti ve kolunu kullanmak istiyor. Kapali
        # (varsayilan) ise hicbir bedel yok.
        if self.settings.get("gamepad", False):
            self.input.set_gamepad_enabled(True)
        self.scenes = SceneManager(self)

        self.running = False
        self.debug_overlay = False
        # F4 uc kip arasinda gezer:
        #   sprite     - normal oyun
        #   silhouette - siluet testi: sprite tek renge iner, okunurluk sinavi
        #   box        - "kutularla oyna": sanat tamamen kalkar, dovusun kendisi
        #                eglenceli mi diye bakilir (DEVIR gorev 1)
        self.render_modes = ("sprite", "silhouette", "box")
        self.render_mode = "sprite"
        self.last_ui_sound = ""      # Gorev 10'da ses sistemine baglanacak
        self._init_timing()
        self._init_display()

    def _init_timing(self) -> None:
        # --- Zaman ----------------------------------------------------------
        self.clock = pygame.time.Clock()
        self.frame = 0                   # Oyun karesi (donmalarda ilerlemez)
        # Muzik kisilma orani 0..1. Sahne doldurur, ses sistemi (Gorev 10)
        # okuyacak. Simdiden burada durmasi, o gun sahneleri tekrar
        # dolasmak gerekmemesi demek - dikis hazir, govde bos.
        # Muzik yonetmeni - baglama gore parca secer
        # (`src/audio/music.py`). `music_hush` bir donem doldurulup hic
        # okunmuyordu; artik `update()` her kare onu yonetmene veriyor.
        from src.audio.music import MusicDirector
        self.music = MusicDirector(self.settings)
        self.music_hush = 0.0
        self.real_frame = 0              # Gercek kare (asla durmaz)
        self.fps = 0.0
        self._accumulator = 0.0
        self._last_time = time.perf_counter()
        self._hitstop_frames = 0

    def _init_display(self) -> None:
        # Pencere once acilir: convert()/convert_alpha() bir ekran bicimi
        # olmadan calismaz ve pygame hata firlatir.
        self.screen: pygame.Surface | None = None
        self.gpu: GpuPresenter | None = None
        # GPU isimasinin kaynagi - bu karede sahnenin biraktigi dunya
        # (`mark_bloom_source`). Yoksa o karede isima yok.
        self._bloom_source: bytes | None = None
        self.scale = 1
        # Gorunumun hangi ekran boyutuna gore hesaplandigi -
        # her karede karsilastiriliyor (bkz. `_render`).
        self._viewport_for_size = (0, 0)
        self.viewport = pygame.Rect(0, 0, INTERNAL_WIDTH, INTERNAL_HEIGHT)
        self._create_window()
        self.canvas = pygame.Surface(
            (INTERNAL_WIDTH, INTERNAL_HEIGHT)).convert_alpha()
        # Isletim sisteminin varsayilan oku bu oyunun piksel-art diline
        # uymuyor - kendi imlecimizi ciziyoruz (src/ui/cursor.py), OS
        # oku bir daha hic gorunmuyor.
        pygame.mouse.set_visible(False)

    # --- Pencere ------------------------------------------------------------
    def _best_scale(self, monitor: display.Monitor) -> int:
        """Pencere modunda bu ekrana sigan en buyuk tam sayi olcek.

        **`pygame.display.Info()` KULLANILMAZ.** O cagri bir pencere
        acildiktan sonra masaustunu degil **o anki kipi** doner - yani
        pencerenin kendi boyutunu. Olcegi ondan hesaplayinca her ayar
        degisimi pencereyi bir kat daha kucultuyordu:

            1920 -> olcek 3 -> pencere 1440 -> olcek 2 -> pencere 960 -> ...

        Arda bunu canli oynanista buldu (29.08.2026): ayari degistirince
        pencere kuculuyor ve arayuz kirpiliyordu.

        Olcut artik **o ekranin calisma alani**: masaustunun tamami
        degil. 1920x1080 bir ekranda gorev cubugu 48 piksel aliyor ve
        pencereye kalan 1032 - 4x (1080 piksel) sigmiyor.
        """
        return largest_scale(monitor)

    def _create_window(self, *, allow_gpu: bool = True) -> None:
        """Pencereyi kurar.

        **`pygame.SCALED` KULLANILMAZ.** O bayrak pygame'in kendi olceklemesini
        devreye sokar ve o olcek tam sayi olmak zorunda degildir: 1920x1080
        ekranda mantiksal 1440x810 yuzey 1.333x gerilir, piksel art bozulur.
        Ustelik `screen.get_size()` fiziksel degil **mantiksal** boyutu doner,
        yani viewport hesabi gercek ekrani hic gormez.

        Bunun yerine olcegi kendimiz hesapliyoruz (`_recompute_viewport`):
        daima tam sayi kat, ortalanmis, artan yer siyah bant. 480x270 icin
        1920x1080 tam 4x; 2560x1440'ta en buyuk tam kat 5 ve kenarlarda
        80/45 piksel bant kaliyor - bant birakmak gerdirmekten iyi.

        **Pencere konumu da burada kuruluyor** ve bu sonradan eklendi:
        `set_mode` var olan bir pencereyi TASIMIYOR, yalnizca yeniden
        boyutlandiriyor. Tam ekrana gecince 2560x1440'lik kenarliksiz
        pencere eski konumunda (ornegin 560, 315) kaliyordu - solda ve
        ustte masaustu goruluyor, sag alt kose ekran disina tasiyordu.
        Arda 02.09.2026: *"tam ekran pencereli ekran ayari duzgun
        calismiyor."*
        """
        # **Ekran secimi `set_mode`'dan ONCE.** `set_mode` pencereyi
        # tasiyabiliyor; sonra sorarsak zaten tasinmis olani ogrenir ve
        # tam ekrani yanlis monitore acariz. Iki ekranli masaustunde
        # bulunan hatanin tam olarak bu sirasi vardi.
        monitor = display.current(self._window_size() if self.gpu else None)
        self._release_gpu()

        fullscreen = bool(self.settings.get("fullscreen", False))
        size, flags = self._window_mode(monitor, fullscreen)
        first_window = self.screen is None
        vsync = 1 if first_window and self.settings.get("vsync", True) else 0
        self._open_window(size, flags, vsync, allow_gpu)
        pygame.display.set_caption(WINDOW_TITLE)
        place_window(size, fullscreen, monitor)

        # Dönüştürülmüş yüzeyler eski ekran biçimine bağlıdır. Yeniden
        # üretmezsek her blit biçim dönüşümünü tekrarlayabilir.
        from src.art import caches
        caches.invalidate_all()
        self._recompute_viewport()

    def _window_mode(self, monitor: display.Monitor,
                     fullscreen: bool) -> tuple[tuple[int, int], int]:
        if fullscreen:
            # **Kenarliksiz pencere, gercek tam ekran DEGIL.**
            #
            # `pygame.FULLSCREEN` SDL'in ozel (exclusive) kipini aciyor ve
            # o kip ekran modunu gercekten degistiriyor. Windows'ta bu
            # surucuye gore saniyeler surebiliyor, bazen hic donmuyor -
            # Arda'nin "ayari degistirince oyun donuyor" bildiriminin
            # ikinci sebebi bu.
            #
            # Masaustu boyutunda kenarliksiz bir pencere ayni gorunuyu
            # veriyor ama mod degisimi YOK: gecis aninda, alt-tab
            # calisiyor, surucu kilitlenmesi riski ortadan kalkiyor.
            flags = pygame.NOFRAME
            # Masaustunun degil, **oyuncunun uzerinde oldugu ekranin**
            # boyutu. `desktop_size()` daima birincil ekrani doner.
            size = monitor.bounds.size
        else:
            flags = pygame.RESIZABLE
            configured = int(self.settings.get("scale") or 0)
            scale = configured or self._best_scale(monitor)
            # **Elle secilen olcek de siniri asamaz.** Bir donem yalnizca
            # otomatik olcek ekrana sigmayi gozetiyordu (`configured or
            # _best_scale()`), yani ayarlardan 4x secen oyuncunun
            # penceresi 1920x1080 oluyor ve 1920x1032'lik calisma alanina
            # sigmiyordu: altta gorev cubugu, ustte baslik cubugu -
            # ekranin alt kismi kirpiliyordu.
            if not scale_fits(scale, monitor):
                scale = self._best_scale(monitor)
            size = (INTERNAL_WIDTH * scale, INTERNAL_HEIGHT * scale)
        return size, flags

    def _open_window(self, size: tuple[int, int], flags: int,
                     vsync: int, allow_gpu: bool) -> None:
        # **vsync YALNIZCA ilk pencerede isteniyor.**
        #
        # Tekrarli `set_mode(..., vsync=1)` pygame-ce 2.5.8'de SEGFAULT
        # veriyor - ikinci cagrida. Bu LORE'a ozel degil, saf pygame ile
        # de uretiliyor:
        #
        #     for i in range(6):
        #         pygame.display.set_mode((960,540), RESIZABLE, vsync=1)
        #         pygame.display.set_mode((1024,768), NOFRAME, vsync=1)
        #     -> 2. turda "pygame parachute: Segmentation Fault"
        #
        # Ayni dongu `vsync` olmadan sekiz tur sorunsuz donuyor. Arda'nin
        # "ayari degistirince oyun donuyor" bildiriminin ucuncu ve en sert
        # sebebi buydu: surec cokuyor ama ses is parcacigi bir sure daha
        # calmaya devam ediyor - ekrandan tam olarak "dondu" gibi
        # gorunuyor.
        #
        # Bedeli: vsync ayari **bir sonraki acilista** etkili oluyor.
        # Cokmeyen bir oyun, aninda uygulanan bir ayardan onemli.
        use_gpu = allow_gpu and self.settings.get("gpu", True)
        if pygame.display.get_driver() == "dummy":
            if use_gpu:
                print("[gpu] SDL dummy, yazilimla devam.")
            vsync = 0
        elif use_gpu:
            try:
                major, minor = GPU_GL_VERSION
                pygame.display.gl_set_attribute(pygame.GL_CONTEXT_MAJOR_VERSION, major)
                pygame.display.gl_set_attribute(pygame.GL_CONTEXT_MINOR_VERSION, minor)
                pygame.display.gl_set_attribute(pygame.GL_CONTEXT_PROFILE_MASK,
                                                pygame.GL_CONTEXT_PROFILE_CORE)
                self.screen = pygame.display.set_mode(
                    size, flags | pygame.OPENGL | pygame.DOUBLEBUF, vsync=vsync)
                self.gpu = GpuPresenter()
                return
            except Exception as exc:
                self._log_gpu_error(exc)
                vsync = 0
        try:
            self.screen = pygame.display.set_mode(size, flags, vsync=vsync)
        except pygame.error:
            # vsync bazi surucularde reddedilir; onsuz tekrar dene.
            self.screen = pygame.display.set_mode(size, flags)

    @staticmethod
    def _log_gpu_error(exc: Exception) -> None:
        detail = " ".join(str(exc).splitlines())
        print(f"[gpu] {type(exc).__name__}: {detail} - yazilimla devam.")

    def _release_gpu(self) -> None:
        if self.gpu is not None:
            try:
                self.gpu.release()
            except Exception as exc:
                self._log_gpu_error(exc)
            self.gpu = None

    def _window_size(self) -> tuple[int, int]:
        if self.gpu is not None:
            return pygame.display.get_window_size()
        assert self.screen is not None
        return self.screen.get_size()

    def _recompute_viewport(self) -> None:
        if self.screen is None:
            return
        size = self._window_size()
        self._viewport_for_size = size
        self.scale, self.viewport = viewport_for(*size)

    def toggle_fullscreen(self) -> None:
        # `Settings.set` degisiklik olayini tetikler, o da pencereyi kurar.
        self.settings.set("fullscreen",
                          not self.settings.get("fullscreen", False))

    def _on_setting_changed(self, key: str, value: object) -> None:
        """Ayar degisince aninda uygula - 'Kaydet' butonu yok."""
        if key == "gamepad":
            # Acmak 40 saniye blokluyor (bkz. `InputState`). Ayarlar
            # ekrani bu cagridan once uyari yazisini ciziyor.
            self.input.set_gamepad_enabled(bool(value))
        elif key in ("fullscreen", "scale", "vsync", "gpu"):
            self._create_window()
        elif key == "screen_shake" and not value and self.gpu is not None:
            self.gpu.pulse(0.0)
        elif key == "bindings" and isinstance(value, dict):
            self.input.apply_bindings(value)
        elif key == "pad_bindings" and isinstance(value, dict):
            self.input.apply_bindings(value, gamepad=True)
        elif key == "language" and isinstance(value, str):
            self._apply_language(value)
        elif key == "colorblind" and isinstance(value, str):
            palette.set_mode(value)
            # Onbellekteki her sprite/karo/portre eski renklerle cizilmis.
            # Liste `src/art/caches.py`'de tek yerde: bir donem burada
            # elle sayiliyordu ve `postfx` unutulmustu - renk korlugu
            # moduna gecince sahne yeni renklerde, vinyet eski tonda
            # kaliyordu.
            from src.art import caches
            caches.invalidate_all()
        elif key in skins.SETTING_KEYS.values():
            # Gorunus degisti: seritler ve animator onbellegi bayat. Canli
            # animatorler `skins.generation` ile kendini yeniliyor.
            if skins.apply_settings(self.settings):
                from src.art import caches
                caches.invalidate_all()
        # Ses ve sarsinti ayarlarini sahneler kendi okur; burada zorlamiyoruz.

    def _apply_language(self, code: object) -> None:
        """Dili degistirir. Basarisiz olursa varsayilana doner.

        Yeniden baslatma gerekmiyor: arayuz metinleri cizim aninda cozuluyor,
        metin yuzeyleri de dizeyle anahtarlandigi icin onbellek kendiliginden
        tazeleniyor.
        """
        try:
            i18n.set_language(str(code))
        except i18n.LanguageError as exc:
            # Elle duzenlenmis ya da bozulmus bir ayar dosyasi oyunu
            # baslatmamazlik etmesin.
            print(f"[game] dil yuklenemedi ({code}): {exc}")
            i18n.set_language(i18n.DEFAULT_LANGUAGE)

    def screenshot(self, directory: Path | None = None) -> Path:
        target = directory or Path.cwd() / "build" / "screenshots"
        target.mkdir(parents=True, exist_ok=True)
        path = target / f"lore_{int(time.time())}.png"
        pygame.image.save(self.canvas, str(path))
        print(f"[game] ekran goruntusu: {path}")
        return path

    # --- Ses (Gorev 10) -------------------------------------------------------
    def play_sound(self, name: str, muffled: bool = False,
                  bus: str = "volume_sfx", volume: float = 1.0) -> None:
        """Tek seferlik efekt calar. `muffled=True` -> Yanki'nin bogulmus
        kopyasi (yalnizca `sfx.MUFFLED_KEYS` icindekiler icin gecerli)."""
        self.last_ui_sound = name
        self.audio.play(name, muffled=muffled, bus=bus, volume=volume)

    def play_loop(self, channel_key: str, name: str,
                 bus: str = "volume_music", volume: float = 1.0) -> None:
        """Mantiksal bir kanalda surekli ses baslatir (ruzgar, Yanki
        fisiltisi, ...). Ayni ses zaten caliyorsa yalnizca hacmi guncellenir."""
        self.audio.play_loop(channel_key, name, bus=bus, volume=volume)

    def set_loop_volume(self, channel_key: str, volume: float,
                        bus: str = "volume_music") -> None:
        self.audio.set_loop_volume(channel_key, volume, bus=bus)

    def stop_loop(self, channel_key: str) -> None:
        self.audio.stop_loop(channel_key)

    # --- Zaman kontrolu -----------------------------------------------------
    def hitstop(self, frames: int) -> None:
        """Vurus aninda oyunu dondurur. En uzun istek kazanir, birikmez."""
        self._hitstop_frames = max(self._hitstop_frames, frames)

    @property
    def frozen(self) -> bool:
        return self._hitstop_frames > 0

    # --- Ana dongu ----------------------------------------------------------
    def run(self, first_scene: type) -> None:
        self.scenes.set_root(first_scene, transition=False)
        self.running = True
        self._last_time = time.perf_counter()
        try:
            while self.running:
                self.tick()
        except KeyboardInterrupt:
            pass
        finally:
            self.shutdown()

    def tick(self) -> None:
        """Tek bir gercek kare: girdi, yakalanan tickler, cizim."""
        now = time.perf_counter()
        elapsed = min(now - self._last_time, MAX_CATCHUP_FRAMES / FPS)
        self._last_time = now
        self.real_frame += 1
        self.fps = self.clock.get_fps()

        self.input.begin_frame()
        self._pump_events()

        self._accumulator += elapsed * FPS
        steps = 0
        while self._accumulator >= 1.0 and steps < MAX_CATCHUP_FRAMES:
            self._step()
            self._accumulator -= 1.0
            steps += 1
        if steps == 0:
            # Donma sirasinda bile girdi okunmali; yoksa tuslar yutulur.
            self.input.end_frame()

        self._render()
        self.clock.tick(FPS)

    def _step(self) -> None:
        """Bir oyun karesi. Hitstop varsa fizik atlanir, cizim surer."""
        self.input.end_frame()
        if self._hitstop_frames > 0:
            self._hitstop_frames -= 1
            # Sahne guncellemesi atlanir ama sahne degisimi kuyrugu islenmeli,
            # yoksa donma sirasinda istenen gecis kaybolur.
            self.scenes.transition.update()
            return
        self.music.duck(self.music_hush)
        self.music.update()
        self.scenes.update()
        self.frame += 1

    def _pump_events(self) -> None:
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                self.quit()
                return
            if event.type == pygame.VIDEORESIZE:
                self._recompute_viewport()
                continue
            self.input.handle_event(event)

            if event.type == pygame.KEYDOWN and self._handle_debug_key():
                continue
            self.scenes.handle_event(event)

    def _handle_debug_key(self) -> bool:
        """Hata ayiklama tuslarini yakalar. Yakalarsa True doner."""
        if self.input.pressed(Action.FULLSCREEN):
            self.toggle_fullscreen()
            return True
        if self.input.pressed(Action.SCREENSHOT):
            self.screenshot()
            return True
        if self.input.pressed(Action.DEBUG_OVERLAY):
            self.debug_overlay = not self.debug_overlay
            return True
        if self.input.pressed(Action.DEBUG_SILHOUETTE):
            index = self.render_modes.index(self.render_mode)
            self.render_mode = self.render_modes[(index + 1) % len(self.render_modes)]
            print(f"[game] cizim kipi: {self.render_mode}")
            return True
        return False

    @property
    def silhouette_mode(self) -> bool:
        return self.render_mode == "silhouette"

    @property
    def box_mode(self) -> bool:
        return self.render_mode == "box"

    def _render(self) -> None:
        if self.screen is None:
            return
        self.canvas.fill(palette.color("void"))
        self._bloom_source = None
        self.scenes.draw(self.canvas)
        # Post-fx sahneden SONRA, parlaklik ondan da sonra: vinyet
        # bolumun atmosferi, parlaklik oyuncunun monitoru. Imlec ve
        # hata ayiklama ikisinin de ustunde kalmali - karartilmaz.
        self._apply_postfx()
        self._apply_brightness()
        if self.debug_overlay:
            self._draw_debug()
        self._draw_cursor()
        self.present()

    @property
    def gpu_bloom_active(self) -> bool:
        return self.gpu is not None and self._gpu_bloom_strength() > 0

    def mark_bloom_source(self, surface: pygame.Surface) -> None:
        """Sahne dunyayi cizdi, arayuzu henuz cizmedi: GPU isimasi buradan.

        Yazilim isimasi (`bloom.apply`) ayni anda uygulaniyor; GPU yolu
        sunumda calistigi icin o ana kadar tuvale eklenen her sey - HUD,
        diyalog, duraklatma menusu - parliyordu (r5'te gorulen kusur).
        Isaretlemeyen sahne (menu, ara sahne) yazilim yolundaki gibi
        isimasiz.
        """
        if self.gpu_bloom_active:
            self._bloom_source = pygame.image.tobytes(surface, "RGBA")

    def _gpu_bloom_strength(self) -> float:
        # Atmosfer kapalıyken yazılım yolundaki gibi ışıma da kapanır.
        return (float(self.settings.get("gpu_bloom", 1.0))
                * float(self.settings.get("postfx", 1.0)))

    def present(self) -> None:
        """Tuvali ekrana olcekleyip **basar**.

        `_render`'dan ayri duruyor cunku bazen normal dongu disinda bir
        kare gostermek gerekiyor: uzun surecek bir isten (kol taramasi)
        hemen once. Dongu o sirada donmus oluyor; bu cagri olmadan
        oyuncu ekranin cakildigini sanir.
        """
        if self.screen is None:
            return
        # VIDEORESIZE gelmese bile iki yol da aynı dikdörtgeni kullanır.
        if self._window_size() != self._viewport_for_size:
            self._recompute_viewport()
        if self.gpu is not None:
            try:
                source = self._bloom_source
                self.gpu.draw(self.canvas, self.viewport,
                              bloom=self._gpu_bloom_strength() if source else 0.0,
                              bloom_source=source,
                              crt=self.settings.get("crt", "off"))
                pygame.display.flip()
                return
            except Exception as exc:
                self._log_gpu_error(exc)
                self._create_window(allow_gpu=False)
        self.screen.fill((0, 0, 0))
        if self.viewport.size == self.canvas.get_size():
            self.screen.blit(self.canvas, self.viewport.topleft)
        else:
            # Tam sayi olceklemede `scale` en hizli ve en keskin yol.
            # smoothscale burada YASAK - piksel art bulaniklasir.
            scaled = pygame.transform.scale(self.canvas, self.viewport.size)
            self.screen.blit(scaled, self.viewport.topleft)
        pygame.display.flip()

    def _apply_postfx(self) -> None:
        """Vinyet + bolum renk derecelendirmesi (src/art/postfx.py).

        Derecelendirmeyi sahne secer (`Scene.postfx_grade`); vermeyen
        sahne katmani hic almaz - menu ve sinematikler kendi kompozisyonunu
        zaten kuruyor.
        """
        scene = self.scenes.current
        grade = getattr(scene, "postfx_grade", "") if scene else ""
        if not grade:
            return
        strength = float(self.settings.get("postfx", 1.0))
        postfx.apply(self.canvas, grade, strength)

    def _apply_brightness(self) -> None:
        """Monitor parlakligi. 1.0 = tasarlandigi gibi, hic dokunulmaz.

        Bolum 3'un mesale maskesi sahne ciziminde; postfx vinyeti ondan
        sonra. Parlaklik en sonda oldugu icin karanlik odayi da, gece
        koyunu da ayni oranda acar/kapatir - atmosferi silmez.
        """
        brightness.apply(
            self.canvas,
            float(self.settings.get("brightness", BRIGHTNESS_DEFAULT)))

    def _draw_cursor(self) -> None:
        """Ozel imlec - yalnizca fare **son kullanilan** girdiyse gorunur.

        Ic cozunurlukte cizilir (dis cizimden once) ki geri kalan her sey
        gibi tam sayida buyusun - ekran uzayinda cizilseydi piksel art
        olceklemesiyle uyumsuz, bulanik bir imlec olurdu.
        """
        if self.input.last_device != "mouse":
            return
        position = self.virtual_mouse_pos()
        if position is not None:
            cursor.draw(self.canvas, position)

    def virtual_mouse_pos(self) -> tuple[float, float] | None:
        """Gercek fare konumunu ic (480x270) cozunurluge cevirir.

        Menu/ayarlar/karakter secimi kendi kopyalarini tutuyordu; tek
        kaynaga tasimak yerine (gerek yoksa dokunma) burada da var -
        ozel imlec ayni donusumu kullanmak zorunda.
        """
        mx, my = pygame.mouse.get_pos()
        if not self.viewport.collidepoint(mx, my) or self.scale <= 0:
            return None
        return ((mx - self.viewport.x) / self.scale,
                (my - self.viewport.y) / self.scale)

    def _draw_debug(self) -> None:
        from src.ui import text
        scene = self.scenes.current
        lines = [
            f"FPS {self.fps:5.1f}   kare {self.frame}",
            f"sahne {type(scene).__name__ if scene else '-'} "
            f"x{len(self.scenes.stack)}",
        ]
        if self.render_mode != "sprite":
            lines.append(f"cizim kipi: {self.render_mode.upper()} (F4)")
        extra = getattr(scene, "debug_lines", None)
        if callable(extra):
            lines.extend(extra())

        # Koyu zemin: hata ayiklama metni HUD'un ya da sahnenin uzerine binince
        # ikisi de okunmaz hale geliyordu.
        width = max((text.text_width(line) for line in lines), default=0) + 8
        height = len(lines) * 13 + 6
        backdrop = pygame.Surface((width, height), pygame.SRCALPHA)
        backdrop.fill((*palette.color("void"), 205))
        self.canvas.blit(backdrop, (2, 2))

        for index, line in enumerate(lines):
            text.draw(self.canvas, line, 6, 6 + index * 13,
                      color=palette.color("echo_bright"))

    # --- Kapanis ------------------------------------------------------------
    def quit(self) -> None:
        self.running = False

    def shutdown(self) -> None:
        self.scenes.shutdown()
        # Cozulemeyen dil anahtarlarini kapanista bildir: eksik ceviri
        # sessizce gecmesin (font'un eksik glif davranisiyla ayni mantik).
        i18n.report_missing()
        self._release_gpu()
        pygame.quit()
