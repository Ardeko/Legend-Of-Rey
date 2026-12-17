# ASSET KAYDI

`CLAUDE.md` 6: uretilen her asset buraya kaydedilir.

**Bu projede sprite'lar PNG degil.** Hepsi `src/art/spritegen.py`
icindeki `draw_humanoid()` ile **calisma zamaninda** uretiliyor;
disk uzerinde sprite dosyasi yok. Bu yuzden kayit "hangi dosya"
degil, **hangi spec** sorusunu cevapliyor.

> Bu dosya `tools/registry.py` tarafindan uretilir. **Elle
> duzenleme** - spec degisince araci yeniden calistir.

## Karakterler

Uretici: `src/art/spritegen.py :: draw_humanoid(spec, pose)`  
Spec'ler: `src/art/animation.py :: CHARACTERS`

| Ad | Hucre | Taban (foot_y) | Kare | Rol |
|---|---|---|---|---|
| `rey` | 48x40 | 34 | 84 | Oynanabilir - Yankisoyleyen |
| `rey_armed` | 48x40 | 34 | 84 | Rey, kilic kusanmis (Bolum 1 sonrasi) |
| `rey_dagger` | 48x40 | 34 | 84 | Rey + Hancer (Bolum 2 mini-boss odulu) |
| `rey_axe` | 48x40 | 34 | 84 | Rey + Balta (Bolum 2 mini-boss odulu) |
| `rey_whisper` | 48x40 | 34 | 84 | - |
| `rey_sickle` | 48x40 | 34 | 84 | - |
| `ardo` | 48x40 | 34 | 84 | Oynanabilir - yabanci |
| `ardo_armed` | 48x40 | 34 | 84 | Ardo, kilic kusanmis (Bolum 1 sonrasi) |
| `ardo_dagger` | 48x40 | 34 | 84 | Ardo + Hancer (Bolum 2 mini-boss odulu) |
| `ardo_axe` | 48x40 | 34 | 84 | Ardo + Balta (Bolum 2 mini-boss odulu) |
| `ardo_spear` | 48x40 | 34 | 84 | - |
| `ardo_sickle` | 48x40 | 34 | 84 | - |
| `cemo` | 40x32 | 27 | 84 | Rey'in kucuk kardesi - menu 5. asama |
| `villager` | 40x38 | 32 | 84 | Bolum 1 koylusu - olay patlayinca evine kaciyor |
| `villager_elder` | 40x38 | 32 | 84 | Koylu varyanti - yasli, gri cuppe (epilog: ad soyleyen) |
| `villager_scarf` | 40x38 | 32 | 84 | Koylu varyanti - yesil basortu, uzun etek |
| `villager_worker` | 40x38 | 32 | 84 | Koylu varyanti - mavi kisa tunik, pantolon |
| `villager_linen` | 40x38 | 32 | 84 | Koylu varyanti - keten gomlek (epilog: hanci) |
| `villager_red` | 40x38 | 32 | 84 | Koylu varyanti - kirmizi uzun elbise |
| `jet` | 44x40 | 34 | 84 | B1'de kilici veren arkadas |
| `jet_unarmed` | 44x40 | 34 | 84 | Jet, kilicsiz - B1 hediye; B4/B9/B15 donus sahneleri |
| `kalachev` | 48x40 | 34 | 84 | Onceki maceraci (docs/kalachev.md) - B4/B5/B6/B10/B12/B13/B15, B18'de olur |
| `shambler` | 40x36 | 31 | 84 | Katman 1 - Suruklenen |
| `climber` | 44x34 | 28 | 84 | Katman 1 - Tirmanan |
| `bloated` | 44x40 | 34 | 84 | Katman 1 - Sismek |
| `watcher` | 34x42 | 37 | 84 | Izleyen (docs/korku.md 5.2) - saldirmaz, bakar. B5/B11/B14 |
| `rotted_one` | 64x56 | 48 | 84 | BOSS 1 - Curumus Olan (B6), Ardo'yla ilk beraber dovus |
| `gaoler` | 64x80 | 64 | 84 | BOSS 2 - Zindanci (B13), zaman kapilari |
| `shieldbearer` | 44x40 | 34 | 84 | Katman 2 - Kalkanli (B5'te tanitiliyor) |
| `spearman` | 56x40 | 34 | 84 | Katman 2 - Mizrakli (B10) |
| `archer` | 48x40 | 34 | 84 | Katman 2 - Okcu (B13) |
| `commander` | 52x48 | 41 | 84 | Katman 2 - Komutan (B13) |
| `source` | 96x96 | 76 | 84 | BOSS 3 - Kaynak (B14), twist'in kendisi |
| `silent` | 44x40 | 34 | 84 | Katman 3 - Sessiz - Yanki onu gostermez (B14) |
| `echoing` | 48x42 | 36 | 84 | Katman 3 - Yankilayan - sahte ipucu verir (B14) |
| `splitter` | 48x42 | 36 | 84 | Katman 3 - Bolunen - vurunca ikiye ayrilir (B14) |

**Animasyon durumlari (kare sayisi):** attack1 (8) · attack2 (8) · attack3 (8) · brake (5) · death (6) · dodge (8) · fall (4) · hurt (5) · idle (8) · jump (4) · land (3) · reach (4) · run (10) · turn (3)

Her karakter bu durumlarin tamamini uretir; toplam kare sayisi bu
yuzden kadroda ayni.

## Portreler

Uretici: `src/art/portrait.py :: draw_portrait(spec)`  
Spec'ler: `src/art/portrait.py :: PORTRAITS`

| Ad | Boyut | Rol |
|---|---|---|
| `rey` | 64x96 | Diyalog + karakter secimi |
| `ardo` | 64x96 | Diyalog + karakter secimi |
| `cemo` | 64x96 | Diyalog |
| `keeper` | 64x96 | Tezgâh — **elle/AI**, `assets/portraits/keeper.png` (16.12.2026) |

**Neden ayri bir varlik sinifi:** oyun ici sprite'ta kafa ~7 piksel ve 
goz kapagi/iris/highlight/burun kumesi/dudak oraya sigmiyor. Sprite'i 
buyutmek de mumkun degil - oyunun en dar gecidi 2 tile = 32 piksel 
(olculdu, `tests/test_sprites.py` koruyor). Portrede kafa 40 piksel ve 
istenen her sey gercekten ciziliyor.

Yanki'nin portresi **yok**: kafanin icindeki sesin yuzu olmaz (ayni 
gerekce onun diyalog kutusunu da kaldirmisti).

## Palet

Tek kaynak: `tools/palette.json` - **37 renk**, 
degistirilemez. `src/art/palette.py` okur ve palet disi her rengi 
`PaletteError` ile reddeder. Golge zincirleri (15 adet) rampalar arasi gecerek renk 
sinirini asmadan tonlama saglar.

## Font

`src/ui/font_data.py` - 5x11 bitmap, tam Turkce seti. Eksik glif 
sessizce dusmez, konsola rapor edilir.

## Dil

`src/ui/lang/tr.json` (kanonik) ve `en.json`. Anahtar paritesi 
`tests/test_lang.py` ile korunuyor.

## Ses

`src/audio/sfx.py :: SFX` - **85 efekt anahtari**.
Bes olayda `assets/audio/sfx/` altindaki 10 gercek WAV kullanilir;
digerleri ve eksik dosya yedegi numpy ile sentezlenir.
Her tekrarli ses +-%8 rastgele perdeyle calinir (`CLAUDE.md` 7).

Esleme: `src/audio/recordings.py :: RECORDINGS`.
48 kHz/stereo/24-bit kaynaklar mixer bicimine acilista cevrilir;
Yanki filtresi ve perde varyantlari onbellekte hazirlanir.

| Olay | Kaynak dosyalar |
|---|---|
| `dodge` | `dash.wav` |
| `dodge_perfect` | `dash perfect.wav` |
| `hit_light` | `Light Hit V1.wav`, `Light Hit V2.wav`, `Light Hit V3.wav` |
| `hit_kill` | `Light Hit Kill.wav`, `Light Hit Kill V2.wav` |
| `swing_heavy` | `swing heavy.wav`, `swing heavy v2.wav`, `swing heavy v3.wav` |

Donguli/surekli **efektler** bilerek kaldirildi (Arda: *"cizirti gibi, 
rahatsiz edici"*); altyapi (`play_loop`/`stop_loop`) duruyor.

## Muzik

`src/audio/music.py :: TRACKS` - **gercek kayit**, sentez degil. 
Dosyalar `assets/audio/music/` altindadir.

| Baglam | Parca | Nerede |
|---|---|---|
| `menu` | Azula.mp3 | Ana menu |
| `explore` | Fade.mp3 | Kesif - B5 ve B12 gibi sulu/sakin bolumler |
| `combat` | Mai.mp3 | Dovus |
| `miniboss` | Fuze.mp3 | Mini-boss |
| `boss` | Iron and Bone.mp3 | Buyuk boss - B6, B13, B14, B18 |
| `echo` | Rey.mp3 | Yanki kisimlari |
| `companion` | Ardo.mp3 | Oteki karakterin girisi |
| `sad` | Loki.mp3 | Uzucu kisimlar - B10, B15, B17 |
| `emotional` | Raze.mp3 | Cok nadir duygusal anlar - yalnizca B18 kapanisi |

Parcalar `assets/audio/music/` altinda ve **akitilarak** calmiyor: 
`Fade.mp3` (479 sn) cozuldugunde ~80 MB tutar, dokuzu birden bellege 
alinamaz. `music.py` tek seferde tek parca tutuyor.

## Balon ikonlari

`src/ui/balloon.py :: ICONS` - **7x7 piksel deseni**, font glifi 
degil. Oyunda hicbir replik yok (`docs/gdd.md` 2); duygu ve niyet 
bu ikonlarla tasiniyor.

| Ikon | Nerede |
|---|---|
| `question` | B6 - Ardo'yla ilk karsilasma |
| `alert` | Genel uyari |
| `heart` | B16 kapanisi ve B18 son paneli |
| `necklace` | B1 Cemo'nun kolyesi, B18 geri takilmasi |
| `hand` | Jest secimi - elini uzat (B16, B18) |
| `nod` | Jest secimi - basini salla (B16, B18) |
| `back` | Jest secimi - geri cekil (B16, B18) |
| `echo` | Yanki isareti |

## Bolum kimlik fonlari (11.12.2026)

Kaynak: Google Antigravity / Gemini 4 Neon gorsel uretimi →
`tools/import_backdrop.py` (alan ortalamasi, yatay dikis kapatma,
karartma, paletin koyu alt kumesi + `quantize_arrays`). Ham kaynaklar
`assets/source/backdrops/` (pakete girmez). Yukleyen:
`src/world/cave_backdrop.py` `BIOME_PLATES`, test
`tests/test_biome_backdrop.py`.

| Ad | Boyut | Kare | Bolum | Komut |
|---|---|---|---|---|
| `backdrops/mirror_hall.png` | 485×270 | 1 | B11 Ayna Salonu | `--karart 0.55 --vurgu violet,stone_dark --ust 0.25` |
| `backdrops/echo_source.png` | 485×270 | 1 | B14 Yanki'nin Kaynagi | `--karart 0.8 --vurgu violet --ust 0.25` |
| `backdrops/deep_mine.png` | 485×270 | 1 | B16 Sirt Sirta | `--karart 0.5 --vurgu ember --ust 0.2` |
| `backdrops/first_descent.png` | 485×270 | 1 | B2 Ilk Inis (kok, iksa) | `--karart 0.55 --vurgu earth_dark,stone_dark --ust 0.4` |
| `backdrops/fireside_hollow.png` | 485×270 | 1 | B8 Ates Basi (magara resmi) | `--karart 0.7 --vurgu ember,stone_dark --ust 0.35` |
| `backdrops/sleepers_hall.png` | 485×270 | 1 | B15 Uyuyanlar (koza nisleri) | `--karart 0.55 --vurgu stone_dark --ust 0.3` |
| `backdrops/caller_lair.png` | 485×270 | 1 | B18 Cagiran (kemik, yuz kabartma) | `--karart 0.8 --vurgu violet,stone_dark --ust 0.3` |
| `backdrops/crypt_cellar.png` | 485×270 | 1 | B3 Mahzen (mezar nisleri, lahit) | `--karart 1.1 --vurgu stone_dark --haric moss_darkest --ust 0.3` |
| `backdrops/record_hall.png` | 485×270 | 1 | B4 Kayit Salonu (tablet raflari, inis duvar resmi) | `--karart 1.1 --vurgu stone_dark --haric moss_darkest --ust 0.3` |
| `backdrops/cistern.png` | 485×270 | 1 | B5 Sarnic (kemer, boru, vana) | `--karart 1.0 --vurgu abyss,stone_dark --haric moss_darkest --ust 0.3` |
| `backdrops/guard_hall.png` | 485×270 | 1 | B6 Muhafiz Salonu (demir kapi, karsi agirlik) | `--karart 1.1 --vurgu stone_dark --haric moss_darkest --ust 0.3` |
| `backdrops/narrow_rift.png` | 485×270 | 1 | B7 Dar Yarik (kaya levhalari) | `--karart 1.1 --vurgu abyss --haric moss_darkest --ust 0.5` |
| `backdrops/bell_tower.png` | 480×890 | 1 | B9 Can Kulesi — **kule plakasi**, iki yonde doser | `--karart 1.1 --vurgu stone_dark,ember --haric moss_darkest,abyss_dark --dikey` |
| `backdrops/split_chasm.png` | 485×270 | 1 | B10 Ayrilan Yol (bosluktaki kopru kalintilari) | `--karart 0.7 --vurgu stone_dark --haric moss_darkest,abyss_dark --ust 0.35` |
| `backdrops/gaol.png` | 485×270 | 1 | B13 Zindan (hucre katlari, kafes) | `--karart 1.1 --vurgu stone_dark --haric moss_darkest --ust 0.3` |
| `backdrops/twin_towers.png` | 480×890 | 1 | B17 Ikiz Kuleler — **kule plakasi** (disli, zincir, kol) | `--karart 1.1 --vurgu stone_dark --haric moss_darkest --dikey` |

B3–B7, B9, B10, B13, B17 kaynaklari **Codex (`gpt-6.3-astra`, yerlesik
image_gen)** ile uretildi (16.12.2026; Gemini kotasi dolmustu), digerleri
Gemini 4 Neon. `--haric`: kaynagin tonunu bozan taban rengini disarida
birakir (mavi-gri taslar `moss_darkest`'e dusup yesile kayiyordu).
Plakalar `_quiet_wrap` ile en sakin sutun ciftinden baslar (dosemeyi
degistirmez; B18'in kesimi bir kemik kenarina denk geliyordu).

### Mum Bekçisi tılsım ikonları (16.12.2026)

| Ad | Boyut | Kare | Üretim |
|---|---|---|---|
| Derin Sadak, İlk Kıvılcım, Kerkenez, Demir Düğüm, Kısık Ses, Son Köz | Her biri 9×9 | 1 | `src/ui/shop.py` · `_draw_stone` (alınmış hali aynı çizimin soluk paleti) |

### Hareket ve hazırlık pozları (16.12.2026)

| Ad | Atlas hücresi | Poz | Üretim |
|---|---|---|---|
| Rey ve Ardo, bütün ekipmanlar | 48×40 | 4 kalkış, 1 dönüş, 3 iniş | `src/art/animation.py` · `_run_start`, `_pivot`, `_player_land` |
| Jet, silahlı ve silahsız | 44×40 | 8 bekleme, 10 koşu, 3 salınım | `_idle`, `_run`, `spritegen._draw_back_hair` |
| Kalachev | 48×40 | 8 bekleme, 10 koşu, 3 salınım | `_idle`, `_run`, `spritegen._draw_head` |
| Sürüklenen, Tırmanan, Şişen | 40×36, 44×34, 44×40 | 12 bekleme, 16 adım, 7 hazırlık | `_enemy_idle`, `_walk`, `_tell` |
| Kalkanlı, Mızraklı, Okçu, Komutan | 44×40, 56×40, 48×40, 52×48 | 12 bekleme, 16 adım, 7 hazırlık | `_enemy_idle`, `_walk`, `_tell`, `_aim`, `_draw_bow` |
| Sessiz, Yankılayan, Bölünen | 44×40, 48×42, 48×42 | 12 bekleme, 16 adım, 7 hazırlık | `_enemy_idle`, `_walk`, `_tell` |

`animation.build_animation` pozları `spritegen.draw_humanoid` ile çizer. Hücrelerdeki
saydam pay hariç yeni pozların yüksekliği gölgeli ve gölgesiz en çok 32 pikseldir.
Mızraklı ve Okçu için `_guard_idle` ve `_guard_walk` eldeki parçayı hazırlık yönünde tutar.

### Yan görev nesneleri ve muhafız kasası (16.12.2026, Faz 4)

| Ad | Boyut | Kare | Üretim |
|---|---|---|---|
| Cemo'nun işareti (Yankı/İz ile beliren "V") | 10×6 + hale | 1 (soluklaşma eğrisi) | `src/world/quest_spots.py` · `_draw_mark` (B2/B13 işaretinin aynısı) |
| Sönmüş mum kütüğü | 6×7 | 1 + parıltı | `quest_spots._stub_image`, `_glint` |
| Kalachev'in zulası (bohça) | 12×9 | 1 + parıltı | `quest_spots._stash_image` |
| Yol boyu ocak (taş halka + çapraz odun) | 16×10 | sönük / yanan (3 kare alev) | `quest_spots._pit_image`, `_draw_fire` |
| Muhafız kasası (demir sandık + kapak) | 18×14 + 20×4 | mühürlü / açık | `src/world/vaults.py` · `_body_image`, `_lid_image` |
| Kasa kilit lambası (boş halka / dolu elmas) | 3×3 | 2 durum | `vaults._draw_lamp` |
| Kasa kilit glifleri (göz, patlama, halka, kılıç, ışın, kapalı göz) | 5×5 | 1 | `vaults._GLYPHS` |
| Epilog resmi ekleri: işaret izi, tahta kuş | 24×2, 6×3 | 1 | `src/scenes/epilogue_render.py` · `draw_drawing_extras` |

Hepsi palet rengiyle kodda üretiliyor; sprite yüksekliği 32 pikselin çok altında.
Küçük nesneler `FLOOR_LIFT = 4` ile zeminin taş dudağına oturuyor (sınırda çizilince
gömülüyordu).

### Işık efektleri (16.12.2026)

| Ad | Boyut | Kare | Üretim |
|---|---|---|---|
| B11 giriş huzmesi (tavan çatlağı + koni + zemin havuzu + toz zerreleri) | 44×176 + 52×26 havuz | 1 yüzey, zerreler kareden | `src/world/light_shaft.py` · `_shaft`, `draw` |
| Noktasal kenar ışığı (ışığa bakan kenar, sol/sağ) | sprite ile aynı | 10 kademe × 2 yön, önbellekli | `src/art/rimlight.py` · `draw_point` |

Huzme eklemeli (`BLEND_RGB_ADD`), meşale halesiyle aynı yol; renk `bone`.

### Eşya ikonları — AI sayfası (16.12.2026)

Kaynak: Google Antigravity (Gemini 4 Neon) — 4×4 ikon sayfası, düz
`#100E1A` zemin. Ham sayfalar `assets/source/icons/sheet_a.jpg`,
`sheet_b.jpg` (pakete girmez). Boru hattı `tools/import_sheet.py`
(kenar medyanı zemin, leke ayıklama, kare kırpma, alan ortalaması,
`quantize_arrays`, 1 px kontur). Yükleyen `src/art/icons.py`
(`imported.load_art` yolu → renk körü remap'i portrelerle aynı yerde).

| Ad | Boyut | Kare | Kullanım |
|---|---|---|---|
| Sayfa A: `arrow`, `bomb`, `shield`, `torch`, `echo_repair`, `sword`, `dagger`, `axe`, `spear`, `sickle`, `whisper`, `coin`, `key`, `candle`, `map`, `bird` | 16×16 + 32×32 (`large/`) | 1 | Tezgâh satırı (16), açıklama şeridi (32); silahlar/anahtar/harita sonraki ekranlar için |
| Sayfa B: `quiver`, `first_spark`, `kestrel`, `iron_knot`, `faint_echo`, `fener`, `bloody_whet`, `chain_link`, `ember_wrist`, `blood_bond`, `returning_arrow`, `still_water`, `kalachev_cloak`, `rusted_key`, `last_ember`, `eye_charm` (yedek) | 16×16 + 32×32 | 1 | Tılsımların hepsi — dosya adı tılsım anahtarıyla aynı |
| Sayfa C (17.12.2026, Codex, 3×3 — `sheet_c.png`): `fists`, `stat_hits`, `stat_damage`, `stat_speed`, `stat_knockback`, `stat_reach`, `pouch`, `finisher` (yedek), `armory` | 16×16 + 32×32 | 1 | Ekipman ekranı: yumruk satırı, dört stat çubuğu, menzil etiketi, sarf şeridi, başlık amblemi (`src/ui/equipment_view.py`) |

Soluk kopya (`icons.icon(..., dim=True)`) parlaklığı taş rampasına
eşliyor: alınmış/dolu satır sekliyle de okunur. Dosya yoksa tezgâh eski
9×9 çizime (`shop._draw_icon`) döner. Test: `tests/test_shop_variety.py`.

### AI sprite şeritleri (16.12.2026)

Prosedürel karelerin yerine geçen şeritler (`src/art/sprite_override.py`,
`CLAUDE.md` §6 AI sprite istisnası). Kaynak: Antigravity (Gemini 4 Neon)
4×4 şerit → `tools/import_frames.py`. Ham: `assets/source/sprites/`.

| Ad | Boyut | Kare | Durum | Komut |
|---|---|---|---|---|
| `sprites/source/idle.png` | 96×96 hücre | 4 | süzülme döngüsü | `--durumlar idle:4,attack1:4,attack3:4,hurt:1,death:3 --esle source --ad source --olcu maske` |
| `sprites/source/attack1.png` | 96×96 | 4 | pençe (hazırlık → uzanma) | ↑ |
| `sprites/source/attack3.png` | 96×96 | 4 | çığlık/çağrı (maskeden ses halkaları) | ↑ |
| `sprites/source/hurt.png` | 96×96 | 1 | sendeleme | ↑ |
| `sprites/source/death.png` | 96×96 | 3 | çatlayıp dumana dağılma (B14 "suret" anlatısına uyuyor) | ↑ |

Kaynak (B14) ve Çağıran (B18) aynı sprite'ı kullanıyor (`sprite_name =
"source"`).

#### Rey ve Ardo — 12 varyantın 12'si (16.12.2026)

Arda: *"evet, Rey ve Ardo'yu tam geçir"*. Her varyant üç 4×4 sayfadan
(`assets/source/sprites/heroes/<varyant>_<A|B|C>.png`, Codex imagegen —
Antigravity kotası dolmuştu) → `tools/import_heroes.py` →
`assets/sprites/<varyant>/<durum>.png`. Hücre 48×40 (prosedürelle aynı),
ayak satırı 35, gövde boyu silahsız Rey/Ardo'dan ölçülüyor
(`measure_target(body=...)`, `tests/test_import_frames.py`); kaynakta
gövde maskesi (silah/iz ayıklanmış, koyu saç dahil), küçültmede kopan
balta/orak sapı köprüleniyor. Yeniden üretim belirleyici (0 piksel fark).

| Sayfa | Durumlar (kare) |
|---|---|
| A — hareket | `idle` 4 · `run` 8 · `jump` 2 · `fall` 2 |
| B — dövüş | `attack1` 4 · `attack2` 4 · `attack3` 4 · `dodge` 4 |
| C — tepki | `hurt` 3 · `death` 5 · `land` 2 · `brake` 2 · `turn` 2 · `reach` 2 |
| türetilen | `run_start` = run[0,1] · `pivot` = turn[0] |

Varyant başına 16 durum, 51 kare. Ana sayfalar (`rey_armed_*`,
`ardo_armed_*`) karakter + portre referansıyla; diğer silahlar ana
sayfanın **aynı pozlarla yeniden çizimi** (`variant` prompt'u), yumruklu
B sayfası (`rey_B`, `ardo_B`) kendi ana prompt'uyla (yumruk/çekiç
yumruk/uçan tekme).

| Varyant | Silah | Varyant | Silah |
|---|---|---|---|
| `rey` | yumruk | `ardo` | yumruk |
| `rey_armed` | kılıç | `ardo_armed` | kılıç |
| `rey_dagger` | hançer | `ardo_dagger` | hançer |
| `rey_axe` | balta | `ardo_axe` | balta |
| `rey_whisper` | Fısıltı (mor) | `ardo_spear` | İzci mızrağı |
| `rey_sickle` | zincirli orak | `ardo_sickle` | zincirli orak |

`DURATIONS` durumları (bosta, koşu, saldırılar, hasar, kaçınma, zıplama) kendi kare sayısında,
süre `DURATIONS`'tan; diğerleri prosedürel kare sayısına yayılıyor
(`sprite_override._fit`) — dövüş kare bütçesi ve toplam süreler aynı.

#### Ardo yeniden — 6 varyantın 6'sı (17.12.2026)

Arda: *"silüet ayrımından başla … ardo karakterini daha yakışıklı, havalı
ve tarife uygun yap … codex imagegen kullan"*. Eski Ardo dağınık saçlı,
tam sakallı ve dardı; Rey ile boşta IoU farkı %17.4'e inmişti (testte
%15'lik geçici istisna). Yeni ana sayfa `ardo2` tarifiyle (yakışıklı genç
savaşçı, kısa düzgün dalgalı koyu saç, kısa sakal, **çok geniş gri kürk
omuzluk**, koyu çelik zırh, koyu atkı, belde biten kahverengi pelerin;
portre referansı). İki A adayından geniş omuzlu olan seçildi; B/C ve 15
varyant ondan. 18 sayfa, Codex imagegen, üçer paralel.

| Ölçü | Eski | Yeni |
|---|---|---|
| Boşta gövde kutusu (silahlı) | 24×29 | 28×29 |
| Rey/Ardo boşta IoU farkı (`test_sprites`) | %17.4 (eşik %15) | **%32.9** (eşik yine %22, istisna kaldırıldı) |

**Kürk tonu — gri bant** (`tools/import_frames._grey_band`,
`import_heroes.GREY_BANDS = {"ardo": (172, 208)}`, hedef `(130, 260)`):
paletin açık grisiyle (`stone_light`, parlaklık 134) kemik beyazı (222)
arasında ara ton yok; kaynakta 174 civarındaki soluk gri kürk toptan
kemiğe düşüp omuzda düz beyaz bir blok oluyordu. **Quantize'dan önce**,
düşük doygunluklu ve bu banttaki pikseller doğrusal olarak yeniden
eşleniyor: kürkün üst çeyreği (sol-üst ışık) kemik, gerisi açık gri, AI'nin
kendi gölgelemesi korunuyor. Sonuç bandın üst sınırına kapanıyor, kürk
`white_flash`'e taşmıyor. Bandın üstü (savurma izi, bıçak) ve altı
(pantolon) aynen kalıyor: ayrım geometriyle değil renkle yapılıyor, kalın
iz de dokunulmadan kalıyor. Palet içi, yeni renk yok
(`tests/test_import_frames.test_fur_tone`).
- İlk deneme (kemik → açık gri, geometrik açma) kalın savurma izlerini de
  griye boyuyordu; kaldırıldı.
- Beş hedefin karşılaştırması: `build/testshots/ardo2/band_grid.png`.
  Bantsız sonuç beyaz blok, 120-200 düz gri battaniye, **130-260** dokulu.
- Geri almak: `GREY_BANDS`'ı boşalt, `python tools/import_heroes.py ardo
  ardo_armed ardo_dagger ardo_axe ardo_spear ardo_sickle` yeniden.

Eski 18 sayfa ve eski çıktılar oturumun geçici klasöründe yedekli; kalıcı
yedek istenirse ayrıca alınmalı.

#### Ara kareler — 12 varyantın 12'si (17.12.2026)

Her varyant için dördüncü bir sayfa: `assets/source/sprites/heroes/<varyant>_T.png`.
Bu sayfa B sayfasının (dövüş) dört satırının, her ardışık poz çifti
arasındaki **ara pozu** taşıyor. Codex imagegen kullanıldı; referans
olarak aynı varyantın B sayfası verildi. `rey_armed_T` pilot oldu, diğer
11 sayfa ondan sonra çizildi. `tools/import_heroes.py` T sayfasını B ile
aynı hücre, ayak ve ölçekle alıyor, sonra `interleave` ile
anahtar–ara–anahtar sırasında birleştiriyor.

| Durum | Önce | Şimdi |
|---|---|---|
| `attack1` · `attack2` · `attack3` · `dodge` | 4 kare | **8 kare** |
| Varyant toplamı | 51 kare | **67 kare** |

Saldırı ve kaçınma **ilerlemeyle** sürülüyor: poz, eylemin kendi kare
bütçesindeki konumundan seçiliyor. Bu yüzden kare eklemek dövüş
zamanlamasını değiştirmiyor (`ATTACK_POSES = 8`, prosedürel poz sayısıyla
aynı). Testler `tests/test_import_frames.test_interleave` ve
`tests/test_sprite_override._check_tweens`. İkincisi her varyantın aynı
kare sayısını taşıdığını, ara kare varsa sayının tam 8 olduğunu doğruluyor.

Karşılaştırma görüntüleri:
- `build/testshots/ardo2/tween_pilot.png`
- `tween_ingame.png`
- `tween_all.png`

Geri almak için `_T.png` dosyasını sil ve varyantı yeniden içe aktar.

#### Kadro — 10 düşman + Kalachev, Cemo, Jet (17.12.2026)

Arda: *"sonra sırayla devam et … codex imagegen kullan"* (r6 önerisi 1).
Karakter başına **tek 4×4 sayfa** (Codex imagegen, üçer paralel). Kaynak
`assets/source/sprites/cast/<ad>.png`, içe aktarma `tools/import_cast.py`
(ölçü, ayak satırı ve çapa prosedürel karakterden; 37 renk; 1 px kontur).
Referanslar: portre (Kalachev, Cemo, Jet), prosedürel sayfanın 4× hâli
(renk/kıyafet/şekil) ve yeni Ardo'nun A sayfası (**yalnız stil**).
Tarifler ve kalıp: `assets/PROMPTLAR.md` §6.4.

| Ad | Hücre | Kare | Şerit durumları (kullanılanlar kalın) |
|---|---|---|---|
| `shambler` | 40×36 | 16 | **idle 4, run 4, tell 2, attack1 2, attack3 1, hurt 1, death 2** |
| `climber` | 44×34 | 16 | **idle 4, run 4, tell 2, attack1 2, fall 1, hurt 1, death 2** |
| `bloated` | 44×40 | 16 | **idle 4, run 4, tell 2, attack1 2**, hurt 1, **death 3** |
| `shieldbearer` | 44×40 | 16 | **idle 4, run 4, tell 2, attack1 2, turn 1, hurt 1, death 2** |
| `spearman` | 56×40 | 16 | **idle 4, run 4, tell 4**, attack1 2, hurt 1, death 1 |
| `archer` | 48×40 | 16 | **idle 4, run 4, tell 4**, attack1 2, hurt 1, death 1 |
| `commander` | 52×48 | 16 | **idle 4, run 4, tell 4**, attack1 2, hurt 1, death 1 |
| `silent` | 44×40 | 16 | **idle 4**, run 4, **tell 4**, attack1 2, hurt 1, death 1 |
| `echoing` | 48×42 | 16 | **idle 4**, run 4, **tell 4**, attack1 2, hurt 1, death 1 |
| `splitter` | 48×42 | 16 | **idle 4**, run 4, **tell 4**, attack1 2, hurt 1, death 1 |
| `kalachev` | 48×40 | 16 | **idle 4, run 4, attack1 4**, hurt 1, fall 1, **death 2** |
| `cemo` | 40×32 | 16 | **idle 4, run 4, hurt 2**, fall 1, land 1, turn 2, reach 2 |
| `jet` | 44×40 | 16 | **idle 4, run 4**, hurt 2, fall 1, land 1, turn 2, reach 2 |
| `jet_unarmed` | 44×40 | 16 | aynı — `jet` sayfasının kılıçsız/kınsız yeniden çizimi |

- Kullanılan durumlar koddan çıkarıldı (`import_cast.USED`); test
  `test_sprite_override.test_no_half_cast` hepsini arıyor. Kalan hücreler
  boş kalmasın diye ek durumlar da var; oynatılırsa prosedürelle karışmaz.
- Şişmiş Olan (boss, `shambler`), Sönmüş Olan (boss, `climber`) ve eğitim
  mankeni (`shambler`) bu şeritleri paylaşıyor; oynattıkları durumların
  hepsi şeritte.
- Karakter başına ayarlar (`import_cast.OPTIONS`, `BODY`):
  - **Hepsi:** boşta kendi ayağına oturuyor (`Options.own_floor`). Codex
    Şişen'in 3. boşta karesini %17 büyük çizmişti, ortak zemin onu 3
    piksel gömüyordu.
  - **Mızrakçı:** uzun köprü (`bridge_max` 24). Yatay sap 1 pikselin altına
    iniyor, uç elden kopup havada kalıyordu.
  - **Sessiz:** orta köprü + leke atma (`min_part`). Bıçak elden kopuktu,
    yerde Codex'in gölge lekesi vardı.
  - **Sessiz, Yankılanan:** `max_height` 30. Hazırlıkta başın üstündeki
    bıçak gölge elipsiyle 34 pikseldi; üst satırlar kesiliyor, kontur
    kesiği kapatıyor.
  - **Yankılanan:** görünen maskeyle ölçü. Koyu iz çizgileri gövde
    ölçüsüne girip figürü 1 piksel kısaltıyordu (kafa/boy 4.26 → 4.41).
  - **Jet:** ölçü `jet_unarmed`'dan. Prosedürel kılıç ucu ayağın altına
    sarkıyor, AI Jet %15 büyük ve 4 piksel gömülü çıkıyordu.
- Kanıt: `build/testshots/cast/` (`enemies_contact.png`, `npc_contact.png`
  kaynak; `cmp_*.png` prosedürel/AI yan yana; `ingame_enemies.png` meşale
  ışığında boşta + hazırlık; `ingame_npc.png` Rey'in yanında).
- Geri almak: `assets/sprites/<ad>/` klasörünü silmek (karakter başına).

#### Kalachev ve Jet yeniden + portreleri (17.12.2026)

Arda'nın karakter ayrışması isteği (`assets/PROMPTLAR.md` §6.4.1,
`DEVIR.md` §7 kanonu). Hücre, kare sayısı, durumlar ve içe aktarma ayarı
**aynı**; yalnız kaynak sayfa ve portre değişti.

| Varlık | Kaynak | Çıktı | Not |
|---|---|---|---|
| `kalachev` şeridi | `assets/source/sprites/cast/kalachev.png` | `assets/sprites/kalachev/` 48×40, 16 kare | kızıl palto, altın atkı (tarif: şarap kırmızısı) |
| `jet` / `jet_unarmed` şeridi | `…/cast/jet.png`, `jet_unarmed.png` | `assets/sprites/jet*/` 44×40, 16 kare | filozof: cübbe, şal, kitap, kalın gözlük |
| `kalachev` portresi | `assets/portraits/kaynak/kalachev.png` (1024×1536) | `assets/portraits/kalachev.png` 64×96 | `--zemin-sil --soldur 0.3 --leke 8` |
| `jet` portresi | `assets/portraits/kaynak/jet.png` (1024×1536) | `assets/portraits/jet.png` 64×96 | `--zemin-sil --soldur 0.3 --leke 8` |

Ölçüldü (boşta, eski → yeni): Kalachev boy 31 → 31, ayak 39 → 39; Jet
boy 27 → 27–28, ayak 36 → 36. Yan yana: `build/testshots/cast/cmp_v3.png`,
`ingame_v3.png`, `portraits_64_v3.png`. Eski kaynaklar ve şeritler
oturumun geçici klasöründe yedekli; kalıcı yedek istenirse ayrıca
alınmalı.

#### Görünüşler — ilk AI Ardo geri döndü (17.12.2026)

Arda: *"ayarlara bir görünüş seçeneği … rey ve ardo sectikten sonra nasıl
görünmek istersin"* (`src/art/skins.py`, `src/ui/skin_select.py`). Yeni
görsel üretilmedi: r6'da yerini Kürklü Ardo'ya bırakan **ilk AI Ardo**
seti, oturumun geçici klasöründen kalıcı yere taşındı.

| Varlık | Kaynak | Çıktı | Not |
|---|---|---|---|
| Sakallı Ardo — 6 varyant | `assets/source/sprites/heroes/skins/ardo_v1/<varyant>_<A\|B\|C>.png` (18 sayfa) | `assets/sprites/skins/ardo_v1/<varyant>/` 48×40, 16 durum × 6 = 96 şerit | ara karesiz (dövüş 4 poz); Rey'e siluet farkı %17,2 |

Görünüş tablosu: Rey *Yeni çizim* (`assets/sprites/rey*`) · *Klasik*
(prosedürel); Ardo *Kürklü* (`assets/sprites/ardo*`) · *Sakallı* (yukarıda)
· *Klasik* (prosedürel). Tamlık `tests/test_skins.py`'de. Karşılaştırma:
`build/testshots/skins/`.

### Mum Bekçisi portresi (16.12.2026)

| Ad | Boyut | Kare | Üretim |
|---|---|---|---|
| `portraits/keeper.png` | 64×96 | 1 | Antigravity → `tools/import_art.py --tur portre --ad keeper` (ortalama kayma 6.7/255). Ham: `assets/source/portraits/keeper.jpg`. Tezgâhın sol sütunu (`src/ui/shop.py` `_draw_keeper`) |
