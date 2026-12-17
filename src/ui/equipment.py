"""Ekipman ekrani - sahip olunan silahi kusanmak.

## Neden var

Duraklatma menusundeki EKIPMAN girdisi kapaliydi ve ipucu olarak
**"Bolum 2'de acilir"** yaziyordu. Bolum 2'de bir sey acilmiyordu.

Arda, canli oynanis (29.08.2026): *"Bolum 2'ye gectigimde balta'm veya
hancerime gecemedim."*

Iki ayri sorun ic ice geciyordu:

  1. Arayuz **tutamayacagi bir soz** veriyordu. Bu, olum yazisinin
     "R ile sifirla" deyip R'nin hicbir yerde dinlenmemesiyle ayni sinif
     hata - bir kez daha.
  2. `SaveData` yalnizca **kusanilan** silahi tutuyordu (`weapon`).
     Bolum 2'de Hancer secen oyuncu kilica bir daha donemiyordu; secim
     geri alinamaz bir kayipti, oysa `weapon_choice.py` acikca *"kilic
     kaybolmuyor"* diyordu.

## Sahiplik nereden geliyor

`SaveData.owned_weapons` artik var, ama **eski kayitlarda bos**. O yuzden
`owned()` bos listeden makul bir varsayilan turetiyor: yumruk her zaman,
kilic yetenek kazanildiysa, ve kusanilan silah ne ise o. Boylece bu
degisiklikten once kaydedilmis bir oyun ekrani actiginda elinde ne varsa
onu goruyor - kimse ilerlemesini kaybetmiyor.

## Sayilar UYDURULMUYOR

`weapon_choice.py` ile ayni kural: hasar/kare/itis degerleri `config.py`'nin
zincir tablolarindan **okunuyor**. Iki ekran ayni sayiyi iki yerde
yazsaydi biri denge gecisinde geride kalirdi.

## 17.12.2026 - yeniden

Arda: *"silah secme ekranini guzel bir menuye koy, tab bossa tab olur"*.
Tab oyunda bu ekrani zaten aciyordu (`play.py`); artik **kapatiyor da** -
ayni tusla acilip kapanmayan bir envanter el aliskanligini bozar.

Cizim `equipment_view.py`'ye tasindi (dukkanin `shop.py` ayrimi): ikonlu
liste, karakterin secili silahla zincirini savurdugu canli onizleme,
zincir tablosundan cubuklar, sarf seridi.

Girdi `update()`'te okunuyor. Eskiden yalnizca `KEYDOWN` olayinda
okunuyordu ve **kol (gamepad) bu ekranda hic calismiyordu** - uc girdi
yontemi esit (`CLAUDE.md` 9). Fare: ustune gelince secer, tiklayinca
kusandirir, sarf kutusuna tiklayinca onu secer, panel disi kapatir.
"""
from __future__ import annotations

import pygame

from src.art import palette
from src.combat import weapons
from src.config import EQUIP_FLASH_FRAMES, EQUIP_OPEN_FRAMES, EQUIP_OPEN_SLIDE
from src.core.input import Action
from src.core.scene import Scene
from src.systems import consumables
from src.ui import equipment_view as view
from src.ui import widgets

# Gosterim sirasi - zincir uzunluguna gore degil, kazanma sirasina gore.
ORDER = (weapons.FISTS, weapons.SWORD, weapons.DAGGER, weapons.AXE,
         weapons.WHISPER, weapons.SPEAR, weapons.SICKLE)
# Eski adlar - baska modullerin okudugu tek kaynak `equipment_view`.
LABEL_KEYS = view.LABEL_KEYS
# Arka plan: bulanik oyun + koyu ortu (duraklatma menusuyle ayni olcu).
BLUR = 4
VEIL_ALPHA = 170


def owned(save_data) -> list[str]:
    """Oyuncunun sahip oldugu silahlar.

    `SaveData.owned_weapons` bos ise (bu alandan onceki kayitlar) kayittan
    turetiliyor - eski bir kayit ekrani actiginda elini bos bulmamali.
    """
    if save_data is None:
        return [weapons.FISTS]

    listed = [key for key in ORDER
              if key in getattr(save_data, "owned_weapons", ())]
    if listed:
        return listed

    # Turetim: yumruk her zaman var; kilic yetenegi varsa kilic; ve
    # kusanilan silah her halukarda listede olmali (yoksa oyuncu onu
    # cikarip bir daha takamaz).
    from src.systems import abilities
    derived = [weapons.FISTS]
    if abilities.SWORD in getattr(save_data, "abilities", ()):
        derived.append(weapons.SWORD)
    current = getattr(save_data, "weapon", "")
    if current in ORDER and current not in derived:
        derived.append(current)
    return [key for key in ORDER if key in derived]


def grant(save_data, key: str) -> None:
    """Bir silahi sahiplik listesine ekler. Cift eklemez."""
    if save_data is None:
        return
    current = list(getattr(save_data, "owned_weapons", []) or [])
    if key not in current:
        current.append(key)
    # Kusanilan silah her zaman listede olmali.
    equipped = getattr(save_data, "weapon", "")
    if equipped in ORDER and equipped not in current:
        current.append(equipped)
    save_data.owned_weapons = current


def character_of(save_data, player) -> str:
    """Onizlemenin govdesi: canli oyuncu varsa onunki, yoksa kayittaki."""
    stats = getattr(player, "stats", None)
    name = getattr(stats, "sprite_name", "") if stats is not None else ""
    return name or getattr(save_data, "character", "rey") or "rey"


class EquipmentScene(Scene):
    """Silah degistirme bindirmesi. Oyunda Tab, duraklatmada EKIPMAN."""

    blocks_update = True
    blocks_draw = False

    def on_enter(self, save_data=None, player=None, **kwargs: object) -> None:
        self.save_data = save_data
        self.player = player
        self.character = character_of(save_data, player)
        self.items = owned(save_data)
        equipped = getattr(save_data, "weapon", weapons.FISTS)
        self.index = (self.items.index(equipped)
                      if equipped in self.items else 0)
        self.frames = 0
        self.flash = 0
        self._blurred: pygame.Surface | None = None
        # Onizlemeler bir kez kuruluyor, secim degisince yeniden degil
        # (`CLAUDE.md` 4: her karede uretme).
        self._previews: dict[str, view.WeaponPreview] = {}

    # --- Girdi --------------------------------------------------------------
    def update(self) -> None:
        self.frames += 1
        self.flash = max(0, self.flash - 1)
        preview = self.preview()
        if preview is not None:
            preview.update()
        if self.frames == 1:
            # **Acan basis bu karede okunmuyor.** Sahne yigini itilen
            # ekrani AYNI karede guncelliyor; Tab ile acilan ekran ayni
            # Tab'i "kapat" diye okuyup aninda kapaniyordu, duraklatmadan
            # Enter ile girince de ilk silahi istemeden kusandiriyordu.
            return
        inp = self.game.input
        if (inp.pressed(Action.CANCEL) or inp.pressed(Action.PAUSE)
                or inp.pressed(Action.NEXT_TAB)):
            self._close()
        elif inp.pressed(Action.UP):
            self._move(-1)
        elif inp.pressed(Action.DOWN):
            self._move(1)
        elif inp.pressed(Action.LEFT) or inp.pressed(Action.RIGHT):
            # Yukari/asagi silahi seciyor, **sag/sol** sarf malzemesini:
            # iki liste ayni tuslari paylassaydi hangisinin secildigi
            # belirsiz olurdu.
            self._cycle_consumable()
        elif inp.pressed(Action.CONFIRM):
            self._equip()

    def handle_event(self, event: pygame.event.Event) -> None:
        """Fare - klavye ve kol `update()`'te."""
        click = event.type == pygame.MOUSEBUTTONDOWN and event.button == 1
        if not click and event.type != pygame.MOUSEMOTION:
            return
        pos = self.game.virtual_mouse_pos()
        if pos is None:
            return
        rect = self.rect()
        for index in range(len(self.items)):
            if view.row_rect(rect, index).collidepoint(pos):
                self._select(index)
                if click:
                    self._equip()
                return
        if not click:
            return
        for index, key in enumerate(consumables.carried(self.save_data)):
            if view.ammo_slot(rect, index).collidepoint(pos):
                self._pick_consumable(key)
                return
        if not rect.collidepoint(pos):
            self._close()

    def _close(self) -> None:
        self.game.play_sound("ui_back")
        self.scenes.pop()

    def _select(self, index: int) -> None:
        if index != self.index:
            self.index = index
            self.game.play_sound("ui_tick")

    def _move(self, direction: int) -> None:
        if len(self.items) < 2:
            return
        self._select((self.index + direction) % len(self.items))

    def _equip(self) -> None:
        """Secili silahi kusandirir.

        Zaten kusanilmissa **sessizce gecmiyor**: reddedilen bir giris
        oyuncuya "tus mu calismadi" dedirtir (ayni gerekce
        `skill_tree.py`'de de yazili).
        """
        key = self.items[self.index]
        if getattr(self.save_data, "weapon", "") == key:
            self.game.play_sound("ui_deny")
            return
        if self.save_data is not None:
            self.save_data.weapon = key
            # **Diske yaz.** Bir donem yalnizca bellekte tutuluyordu:
            # oyuncu silahini degistirip oynamaya devam ediyor, oyunu
            # kapatinca degisiklik yok oluyordu. (Arda, 08.09.2026:
            # *"hancer balta falan hafizada kalmiyor"*.)
            from src.systems.save import write_save
            write_save(self.save_data)
        if self.player is not None:
            self.player.equip_weapon(key)
        self.flash = EQUIP_FLASH_FRAMES
        # Kusaninca onizleme bastan: ilk savurus yeni silahla hemen gorunsun.
        preview = self.preview()
        if preview is not None:
            preview.restart(1)
        self.game.play_sound("ui_confirm")

    def _cycle_consumable(self) -> None:
        """Secili malzemeyi degistir. Elde tek cesit varsa reddediyor."""
        if len(consumables.carried(self.save_data)) < 2:
            self.game.play_sound("ui_deny")
            return
        consumables.select_next(self.save_data)
        self._save_consumable()

    def _pick_consumable(self, key: str) -> None:
        if consumables.selected(self.save_data) == key:
            return
        consumables.select(self.save_data, key)
        self._save_consumable()

    def _save_consumable(self) -> None:
        self.game.play_sound("ui_tick")
        if self.save_data is not None:
            from src.systems.save import write_save
            write_save(self.save_data)

    # --- Durum --------------------------------------------------------------
    def preview(self) -> view.WeaponPreview | None:
        if not self.items:
            return None
        key = self.items[self.index]
        if key not in self._previews:
            self._previews[key] = view.WeaponPreview(self.character, key)
        return self._previews[key]

    def rect(self) -> pygame.Rect:
        """Panel - acilista kisa bir kayma (`CLAUDE.md` 9: <= 12 kare)."""
        left = max(0, EQUIP_OPEN_FRAMES - self.frames)
        slide = round(EQUIP_OPEN_SLIDE * (left / EQUIP_OPEN_FRAMES) ** 2)
        return view.panel_rect(len(self.items),
                               bool(consumables.carried(self.save_data)), slide)

    def _total(self) -> int:
        """Bu karakterin kusanabilecegi silah sayisi (ozel silahlar dahil)."""
        return sum(1 for key in ORDER if weapons.usable_by(key, self.character))

    def _label(self, action: Action) -> str:
        return self.game.input.binding_label(action) or "?"

    # --- Cizim --------------------------------------------------------------
    def draw(self, surface: pygame.Surface) -> None:
        if self._blurred is None:
            self._blurred = widgets.blur(surface, BLUR)
            veil = pygame.Surface(surface.get_size()).convert()
            veil.fill(palette.color("void"))
            veil.set_alpha(VEIL_ALPHA)
            self._blurred.blit(veil, (0, 0))
        surface.blit(self._blurred, (0, 0))
        view.draw(surface, view.View(
            rect=self.rect(), items=self.items, index=self.index,
            equipped=getattr(self.save_data, "weapon", ""),
            total=self._total(), preview=self.preview(),
            save_data=self.save_data,
            equip_label=self._label(Action.CONFIRM),
            close_label=self._label(Action.NEXT_TAB), flash=self.flash))
