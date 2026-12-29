# DEVİR — Legend of Rey (LORE)

**Bu proje hakkında tek devir belgesi budur.** Başka bir AI oturumuna
devredildiğinde okunması gereken tek dosya.

Okuma sırası: **1) `CLAUDE.md`** (bağlayıcı kurallar — anayasa) → **2) bu
dosya** (nerede kaldık) → 3) gerekirse `docs/` altındaki ilgili tasarım
belgesi.

Son güncelleme: **29.12.2026** (r13: süs huzmeleri parlak; r12: çevre 2. tur, ışık huzmeleri, 23 ara sahne fonu; r11: kadro AI, Paltolu Ardo varsayılan, B5 su + çevre, argo/romantik diyalog, Kalachev küfrü; sürüm **x** — exe, müziksiz; r10: görünüş seçimi — Rey 2, Ardo 3 tam set; karakter seçiminden sonra "Nasıl görünmek istersin?" + Ayarlar > KARAKTER; r9: Ardo paltoyla başlıyor — set Codex kotasını bekliyor; kıyafet sistemi iptal; r8: Faz 5 ayarları gerçekten işliyor — otomatik combo, hasar sayıları, arayüz boyutu, ipucu kartı, kol simgeleri; r7: AI kadro, bitirici yaldızı, ara kareler, arayüz ışıması; büyük geçiş — `docs/plan-buyuk-gecis.md`) · Ardeko Studios · Arda Güner

## 29.12.2026-r13 — Süs huzmeleri parlak

Arda: *"süs hüzmeleri parlak olsun"*, sonuca da *"beğendim"* dedi.

- Süs huzmeleri artık B11 parlaklığına yakın.
  - Görünüm: parlak çekirdek, zeminde ışık havuzu, görünür toz.
  - Tema rengi korundu.
- B11'in bulmaca ışığı artık yalnız renkle değil, hareketle de ayrılıyor (CLAUDE.md: tehlike ya da etkileşim tek başına renkle anlatılmaz).
  - Kaynakta nabız gibi atan bir elmas, zeminde iki keskin işaret.
  - Bulmaca mantığı değişmedi.
- Kare süresi: B5 +%0,6, B13 +%3, B14 −%6.
- Testler:
  - `tests/test_chapter_shafts.py` artık parlaklığı ve bulmaca ışığının renkten başka bir şeyle de ayrıldığını denetliyor.
  - Tam süit 98/98.
- Kanıt: `build/testshots/cevre2/huzme_parlak.png`.

## 29.12.2026-r12 — Çevre 2. tur, ışık huzmeleri, ara sahne fonları

Arda'nın istekleri, 29.12.2026:
- *"Çevre grafiklerinin ikinci turu"*, *"Ara sahne arka planları ... evet"*.
- B11'in ışık huzmesi için: *"şu ışık çok iyi. her yerde bu tarz yapamaz mıyız?"*
- *"Kalachev'in küfürlerinde çeşitlilik. Gemini yapsın."*
- *"Çürümüş Olan ... böyle iyi. kalsın."*

**Çevre 2. tur (Codex F):**
- `src/art/chapter_decor.py` (yeni): 15 bölüme kimlik panelleri.
  - B3 mum nişleri, B4 raflar, B6 kapı ve zincir, B7 damlalar, B8 ateşli mağara resimleri, B9 çanlar.
  - B10 mantar ve köprüler, B11 aynalar, B13 kafes ve fener, B14 nabız gibi atan mor kökler, B15 kozalar.
  - B16 maden iskelesi, B17 dişliler, B18 mor ışıklı omurga.
- Kare süresi düştü: B5 %34, B13 %22, B14 %13.
- Kanıt: `build/testshots/cevre2/karsilastirma.png`. Test: `tests/test_chapter_decor.py`.

**Işık huzmeleri:**
- B11'in `light_shaft` çizimi genelleştirildi. 13 bölüme ve epiloga süs huzmesi kondu: ay ışığı, ızgara, çizgili pencere, yarık, sarnıç parıltısı, mor.
- Her huzmenin tavanda bir kaynağı var. Oyunu etkilemiyorlar.
- B11'in bulmaca ışığı piksel piksel aynı kaldı.
- Test: `tests/test_chapter_shafts.py`.
- Bu commit'te huzmeler bilerek soluk. Arda *"süs hüzmeleri parlak olsun"* dedi; parlatma bir sonraki işte (r13). Bulmaca ışığı o zaman başka bir yolla ayrılacak.

**Ara sahne fonları (Codex G):**
- 36 sinematik için 23 AI fon: `assets/backdrops/cinematic/`, kaynakları `assets/source/backdrops/cinematic/`.
- Fon dosyası yoksa prosedürel çizime dönülüyor. Spec klasörü zaten özyinelemeli paketliyor.
- Eski karanlık fonda görünmeyen kalıntılar fonlar gelince ortaya çıktı:
  - B14'te ve B15'te siyah dikdörtgen.
  - Benzer kalıntılar B2, B7, B12, B13, B17 ve Jet sahnelerinde.
  - Hepsi düzeltildi; regresyon kontrolü eklendi.
- Kanıt: `build/testshots/sinematik/karsilastirma.png`. Test: `tests/test_cinematic_backdrops.py`.

**Kalachev:** Gemini küfürleri çeşitlendirdi (`build/gemini/kalachev_kufur2.md`). "amına koyayım" artık yalnız B18'deki son sözünde geçiyor; 6 satır değişti.

**Önbellek kaydı:** Tam süitte `test_display` kırıktı. `chapter_decor`, `caches.invalidate_all`'a eklenmemişti; renk körü modu değişince paneller bayat kalırdı. Eklendi.

**Tam süit 98/98.**

## 29.12.2026-r11 — Kadro, Paltolu Ardo, su ve çevre, argo diyalog

Arda: *"aday gördüklerini çiz"*, *"su bölümündeki, etraftaki ve genel olarak oyundaki grafiklerin iyileştirilmesini de istiyorum"*, *"diyalogları da biraz argo yapsın"*, *"ardo ile rey arası romantik, kalachev argo ve şakacı, ardo havalı, jet alaycı bir nerd"*, *"kalachev bazı vurucu yerlerde küfür etsin ağır"*.

İşi büyük ölçüde dış ajanlar yaptı. Claude görevleri tarif etti ve sonuçları denetledi.
- **Codex `gpt-6.3-astra`:** kod ve görseller.
- **Gemini (agy, `gemini-4-neon-low`):** salt okuma inceleme ve Türkçe metin. Arda, 29.12: *"gemini a görsel üretme işini verme"*.

**Kadro (Codex A):**
- AI şeritleri `tools/import_cast.py` üzerinden geldi: Çürümüş Olan (B6, 64×56), Zindancı (B13, 64×80), Mum Bekçisi, İzleyen, köylü ve 5 kıyafeti.
- Kanıt: `build/testshots/kadro/yeni_kadro.png`, `ingame_*.png`.
- Açık nokta: Çürümüş Olan artık yeşil, dikenli bir canavar; "çürük" değil "trol" gibi okunuyor. Arda'ya soruldu, cevap bekliyor.
- Köylü animasyonları kısaldı: yürüyüş 10 → 4 kare, bekleme 8 → 2 kare.

**Paltolu Ardo (Codex B):**
- `skins/ardo_coat`: 24 kaynak sayfa, 6 varyant, 96 şerit. Yeni varsayılan bu ("1 ile başlasın").
- Kürklü, Sakallı ve Klasik seçilebilir kaldı.
- Portre paltolu yenilendi; eskisi `assets/portraits/kaynak/ardo_fur.png`.
- Siluet farkı Rey ile %31,3.
- Risk: siyah palto karanlık zeminde koyu kalıyor (`build/testshots/kadro/ardo_palto_chapter05.png`). Oynanışta bakılmalı; gerekirse kenar ışığı eklenir.

**Su ve çevre (Codex D):**
- B5 su: hareketli yüzey, yansıma, kırılan ışık desenleri, köpük, sıçrama, damla, yosunlu taş.
- B15: damla ve halka.
- Genel: 16 taş varyantı, dekor, ortam parçacıkları, meşale ışığı, görünür karo önbelleği.
- Yeni fonlar: `village_ridge`, `well_wall`.
- Dosyalar: `src/world/water.py`, `src/art/{ambience,decor,lighting,tileset}.py`.
- Kare süresi B5'te 2,31 → 1,67 ms, B13'te 2,01 → 1,44 ms.
- Kanıt: `build/testshots/cevre/karsilastirma.png`, `sular-x4.png`.
- **Dürüst not:** B1, B5 ve B12 dışında fark küçük. İkinci tur önerildi.

**Diyalog:**
- Codex C, 192 Türkçe repliği yeniden yazdı.
- Gemini denetledi (`build/gemini/diyalog_denetim.md`):
  - Ardo'dan "lan", "ulan" ve "be" çıkarıldı; ağır sahneler ciddi kaldı.
  - "sollamışsın" ve "kıyamet kopuyor" düzeltildi.
  - 5 romantik Ardo–Rey satırı eklendi.
- Kalachev'in 11 vurucu anında ağır küfür var (`build/gemini/kalachev_kufur.md`). Hakaret yok; Cemo'ya küfür yok.
- Not: "amına koyayım" 6 kez geçiyor; çeşitlendirme önerildi.
- Yama araçları `build/argo/`. Uygulanan son hali `tr_dialog_patch.json` (194 anahtar), Codex'in ilk hali `tr_dialog_patch.codex.json`. İngilizce değişmedi.
- READ-ME içerik uyarısına "strong language" eklendi.

**Kod incelemesi:**
- Gemini 4 bulgu buldu (`build/gemini/kod_inceleme.md`), Codex 4'ünü de düzeltip regresyon testi ekledi:
  - `import_frames` alt satır `IndexError`.
  - Mum Bekçisi gövde önbelleği.
  - `import_cast` eksik kaynak.
  - Fitil sabiti.

**Codex kullanımı:** Paralel 4 iş kotayı ~1 saatte doldurdu (14:47'de açıldı). Kesilen işler `codex exec resume <oturum>` ile devam etti. `codex exec`'e mutlaka `< /dev/null` verilmeli, yoksa stdin bekleyip asılı kalıyor.

## 17.12.2026-r10 — Görünüş seçimi: "Nasıl görünmek istersin?"

Arda: *"ayarlara bir görünüş seçeneği eklemek ve oyun başında rey ve ardo
seçtikten sonra nasıl görünmek istersin kısmı yapıp skin seçtirmek isterdim."*
Plan onaylandı; Arda eski Ardo'nun dahil edilmesini seçti.

**Yeni görsel yok.** Elde zaten tam olan setler seçilebilir oldu.

| Karakter | Görünüş | Kaynak |
|---|---|---|
| Rey | **Yeni çizim** (varsayılan) | `assets/sprites/rey*` |
| Rey | Klasik | prosedürel |
| Ardo | **Kürklü** (varsayılan) | `assets/sprites/ardo*` |
| Ardo | Sakallı | ilk AI Ardo (r5). Geçici klasörden `assets/sprites/skins/ardo_v1/` altına taşındı; kaynak sayfalar `assets/source/sprites/heroes/skins/ardo_v1/` |
| Ardo | Klasik | prosedürel |

**Kod:**
- `src/art/skins.py` (yeni):
  - Görünüş tablosu, etkin görünüş ve `generation` sayacı.
  - Desen `palette.set_mode` ile aynı: görünüş bir çizim ayarı.
- `sprite_override`:
  - Kahraman şerit yolu görünüşe göre çözülüyor.
  - `skin_strips` etkin görünüşe dokunmadan önizleme yapıyor.
- `Animator._sync_skin`: açık animatörler (oyuncu, yoldaş) ayar değişince kendini yeniliyor.
- `Game`: açılışta ve ayar değişince görünüşü uyguluyor, ardından `caches.invalidate_all()`.
- `src/ui/skin_select.py` (yeni):
  - Karakter seçiminden sonra açılıyor. Seçili kart 3×, canlı: kılıçla bekleme, koşu, üç vuruş.
  - Gezinme: sol/sağ, kol, fare. Geri tuşu karakter seçimine döner.
  - Kayıt artık bu ekranın onayında yazılıyor (`character_select.start_new_game`).
- **Ayarlar > KARAKTER** (yeni 5. sekme):
  - İki satır ve seçili satırın canlı önizlemesi.
  - Neden ayrı sekme: panel en fazla 11 satır taşıyor (satır ≥ 14 px). Görüntü ve Oynanış'a eklenince son satırlar alttaki notun üstüne biniyordu. Test ölçtü, ekran görüntüsü de gösterdi.
- `tests/test_menu.py` güncellendi:
  - Sekme listesi beş oldu.
  - Karakter onayından sonra görünüş onayı geliyor.

**Siluet (boşta, Rey / Ardo):**

| | Kürklü | Sakallı | Klasik |
|---|---|---|---|
| Rey Yeni çizim | **%32,9** | %17,2 | %20,7 |
| Rey Klasik | %44,3 | %34,1 | %23,2 |

- Varsayılan çift %22 eşiğinde.
- Oyuncunun bilerek seçtiği görünüşü içeren çiftler %15'te. Bu, Arda'nın Sakallı için verdiği kararın genelleştirilmiş hali.
- **Yeni Rey + Klasik Ardo da %20,7 ile %22'nin altında.** Arda'ya bildirildi.

**Testler:**
- `tests/test_skins.py` yeni: 148 kontrol, hepsi geçti.
- **Tam süit 93/93**, hiçbir günlükte Traceback yok.
- Kanıt: `build/testshots/skins/` (`select_*`, `settings_character.png`, `ingame_ardo_*`). Galeri: `1_kahramanlar.png` … `4_bosslar.png`.

**Ardo paltosu** bitince `skins.SKINS["ardo"]`'ya bir satır ekleniyor. Arda'nın "1 ile başlasın" kararı gereği varsayılan o oluyor.

### Sürüm "x" — exe (17.12.2026)

Arda: *"exe yi güncelleyip her şeyi origin main e commitle. sürüm ismi x"*.

- `src/version.py`: `BUILD_ID = "x · 2026.12.17"`. Ana menünün sağ altında görünüyor; `·` fontta var.
- PyInstaller 6.22.3 `.venv`'e kuruldu. Yalnız derleme aracı, oyunun bağımlılığı değil.
- Derleme: `python -m PyInstaller "Legend of Rey.spec" --noconfirm --clean` → çıkış 0 (`build/pyinstaller_x.log`).
- Çıktı:
  - `dist/Legend of Rey.exe`: 31.647.805 bayt.
  - `dist/LegendOfRey-Windows-x64-x.zip`: exe + `OKU-BENI.txt` + `READ-ME.txt`, 31.319.424 bayt.
- Arşiv denetimi (`archive_viewer --list`, yollar ters bölüyle):
  - 96 `skins\ardo_v1` şeridi, 82 ikon, 16 arka plan, `lang\tr.json`, portreler.
  - PYZ içinde `src.art.skins`, `src.ui.skin_select`, `src.art.sprite_override`.
- Duman testi: geçici `LORE_SAVE_DIR`, `SDL_VIDEODRIVER=dummy`. `intro` ve `menu` 15 sn çökmeden çalıştı. Gerçek kayıt klasörüne dokunulmadı (son değişiklik 16.12).
- **Müzik yok.** Exe eskisinden ~53 MB küçük, çünkü `assets/audio/music/*.mp3` bu makinede yok (git'te de yok, `.gitignore`).
  - OKU-BENI ve READ-ME bunu açıkça yazıyor.
  - Düzeltmek için: 9 parçayı `assets/audio/music/` altına koy, yeniden derle.
- **Palto bu sürümde yok.** Codex işi 19:12'de başlıyor.

## 17.12.2026-r9 — Ardo paltoyla başlıyor, kıyafet sistemi planı

Arda Ardo denemelerine şöyle cevap verdi: *"1 ile başlasın. ama diğerlerini de zırh olarak
mağaza'dan alabilsin. bu çok mu zor olur? rey'e de böyle seçenekler sunalım.
mağazada da resimle gösteririz zırhı."*

- **Ardo'nun varsayılan görünüşü deneme 1 olacak** (uzun siyah palto, mavi astar).
  - Tam set 23 sayfa: B, C, yumruk A/B/C, 4 silah × A/B/C, 6 ara kare.
  - Prompt'lar `scratchpad/art/coat/` altında (`mk_coat.py`, `q1.txt`). Usta sayfa
    `ardo_cool1.png`.
  - Codex kotası 15:23'te doldu, 19:11'de açılıyor. Neon da dolu (~25 saat).
  - 1. aşama (7 sayfa) 19:12'de otomatik başlayacak şekilde sıraya alındı
    (`wait_run.sh`).
  - Sonraki adımlar:
    - 2. aşama: yumruk B/C, 4 silah × B/C.
    - 3. aşama: 6 ara kare sayfası.
    - `GREY_BANDS["ardo"]` gözden geçirilecek; paltoda gri kürk yok.
    - Önce `--cikti build/` ile içe aktarılacak, siluet testi yapılacak, sonra kurulacak.
  - **Oyundaki Ardo henüz eski görünüşte.**
- **Kıyafet sistemi İPTAL.** Arda: *"vazgeçtim çok uzun sürermiş"*.
  - Maliyet: kıyafet başına 24 sayfa (6 silah × A/B/C/T), Ardo 3 + Rey 3 için ~150 sayfa.
  - Hiç kod yazılmadı. `docs/plan-kiyafet.md` ileride dönülürse diye döküm olarak duruyor.
  - Ardo'nun palto görünüşü (yukarıdaki 23 sayfa) bundan ayrı; sırası korunuyor.
- **Bu bilgisayarda müzik dosyası yok.** `assets/audio/music/*.mp3` gitignore'da;
  9 parçanın hiçbiri diskte bulunmadı (`find -iname "*.mp3"` boş). Kod sessizce müziksiz
  çalışıyor (`music.available`). Dosyalar Arda'nın öbür bilgisayarında olabilir.

## 17.12.2026-r8 — Faz 5: menüdeki ölü ayarlar canlandı

Arda: *"codex in limiti 2.10 da gelince devam edersin. o sırada kodda
senin yapman gereken şey varsa onları tamamla"*. Görsel sırası 14:12'yi
beklerken `docs/plan-buyuk-gecis.md`'de açık kalan kod satırları
kapatıldı. Faz 1 #12'de üç ayar menüde duruyor ama hiçbir yerde
okunmuyordu; #14'te ipucu kartı yanlış cihazın tuşunu gösteriyor ve
metni kırpıyordu.

- **Otomatik combo** (`Player._carry_chain`): saldırı tuşu **basılı
  tutulunca** zincir bitiriciye kadar sürüyor. Kuyruk yalnız kuralın
  izin verdiği fazda alınıyor (`ChainState.request_next`). Öldürücü
  vuruştan sonra pencere açıksa zincir devam ediyor. Ölçüldü: vuruşlar
  0/15/32. karelerde başlıyor, her kare basmakla aynı; pencere, hitstop
  ve kare bütçesi değişmedi. Bitiriciden sonra tutmak yeni zincir
  başlatmıyor, kaçınma kararı oyuncuda kalıyor. Tek dokunuş yine tek
  vuruş.
- **Hasar sayıları** (`src/ui/damage_numbers.py`):
  - Varsayılan **kapalı**; "düşman can barı yok" kuralı bozulmasın diye
    kalan canı değil vuruşun değerini gösteriyor.
  - `PlayScene.on_hit` ile aynı çağrıda doğuyor, hitstop'ta asılı
    kalıyor.
  - Renk türü söylüyor: kemik (düz), altın (bitirici), kor (öldürücü),
    mor (karşı vuruş), kırmızı (oyuncunun yediği).
  - Aynı hedefe 8 kare içinde gelen vuruşlar toplanıyor; en fazla 24
    sayı.
  - Hedef `id()` ile değil nesnenin kendisiyle tutuluyor. Test, ölen bir
    nesnenin kimliğinin yenisine geçtiğini yakaladı.
- **Arayüz boyutu** (`src/ui/ui_scale.py`): Büyük = **2×** en yakın
  komşu (tam sayı kat).
  - HUD ekranın yarısı boyutunda bir katmana aynı kodla çiziliyor ve 2×
    basılıyor. Konumlar artık `INTERNAL_*` değil, yüzeyin boyundan
    okunuyor.
  - Sahnenin bildirimi de HUD katmanına taşındı. Uzun bildirim satıra
    sarılıyor.
  - Mekanik kartı 2× ve ekranın üstünde. Etkileşim kapağı 2×, oku yine
    nesnenin üstünde.
  - Diyalog ve menüler kapsam dışı: diyalog portresiyle birlikte 2×
    ekrana sığmıyor.
  - Normal kademede katman yok; çizim öncekiyle aynı.
- **İpucu kartı** (`PlayScene.action_label`, `MechanicCard.label`):
  - Tuş son kullanılan cihazın atama tablosundan ve her karede okunuyor;
    kart açıkken kola geçen oyuncu kol düğmesini görüyor.
  - Gövde artık kırpılmıyor, kart satır sayısına göre uzuyor. İki tuşlu
    etikette ("Shift / Ctrl") 11 gövdenin (TR 5, EN 6) son kelimesi
    düşüyordu: "…çanı" yazıp "çal"ı atıyordu.
- **Kol simgeleri** (`src/ui/keycap.py`):
  - A/B/X/Y yuvarlak kapak, kendi renginde.
  - Harf her zaman yazılı, renk tek başına bilgi değil (`CLAUDE.md` 10).
  - X'in koyu mavisi mürekkep zeminde okunmuyordu, açık mavi yapıldı.
  - Omuz/menü düğmesi ve ikili etiket kare kalıyor.
- **Ölüm ekranı satırı** güncel değildi: taşma ve "söz" Faz 1 #10'da
  kapanmıştı. Tabloda düzeltildi.
- Ayarlar ekranında iki yeni not satırı (TR/EN):
  `settings.ui_scale_note`, `settings.damage_numbers_note`.
- Test: `tests/test_ui_settings_live.py` (yeni, 38 kontrol). Kanıt
  `build/testshots/ui_settings/`:
  - `ingame.png` — B5, Normal ile Büyük üst üste: hasar sayıları,
    bildirim, can/altın, tuş kapağı.
  - `card_x1/x2.png`, `hud_x1/x2.png`, `toast_x2.png`,
    `face_buttons.png`.
- Tam takım: **92/92 geçti** (yeni `test_ui_settings_live` dahil), dördü
  paralel, her dosya kendi geçici kayıt klasöründe; hiçbir logda
  Traceback yok. graphify kurulu değil; commit yok.

### r8 devamı — Kalachev ve Jet yeni görünüşte, Ardo seçimi Arda'da

Codex 14:10'da açıldı, sıra 14:12–14:16'da üç aşamada çalıştı (önce
portreler, sonra o portrelerden sayfalar, sonra silahsız Jet).

- **Kalachev ve Jet oyunda** (sprite + portre; kanon §7): Kalachev kızıl
  palto + altın-turuncu atkı, Jet filozof (cübbe, şal, kitap, kalın
  gözlük). Hücre, kare, durum, boy ve ayak satırı eskisiyle aynı
  (`build/testshots/cast/cmp_v3.png`, `ingame_v3.png`). Tarifler
  `assets/PROMPTLAR.md` §6.4.1, kayıt `assets/REGISTRY.md`.
- **Portre lekeleri → `import_art --soldur 0.3 --leke 8`.** Kalachev'in
  64×96 portresinde yüzün ışıklı kenarı altın/safra/parlak kan
  lekelerine dönüyordu (kaynaktaki doygun sıcak ışık).
  - Düz soldurma lekeyi siliyordu ama paletin altınla turuncu arasında
    soluk hardal tonu yok: %10'da bile atkı ten rengine atlıyor, boğaz
    çıplak göğüs gibi okunuyordu. Jet'in krem şalı da gri-maviye
    dönüyordu.
  - Tek piksel temizliği yetmedi, lekeler 2–4 piksellik şeritti.
  - Çözüm leke modu: iki kez quantize; yalnız 8 pikselden küçük,
    doygun ve soldurunca değişen parçalar soluk sonuçtan alınıyor.
    Atkı (büyük parça), ten ve kumaş dokusu yerinde
    (`tools/import_art._quantize`, `tests/test_import_art.test_spots`).
    Denemeler: `build/testshots/cast/portrait_variants.png`,
    `kalachev_desat.png`, `jet_desat.png`, `portrait_spots.png`.
  - Kalachev'in paltosu portrede de sprite'ta da canlı kırmızı (kaynak
    öyle); "şarap kırmızısı" ancak düz soldurmayla çıkıyordu, o da
    atkıyı siliyordu.
- **Ardo: dört deneme, seçim Arda'nın** (`build/testshots/ardo3/`
  `trials.png`, oyun ölçeğinde `trials_ingame.png`). Boşta Rey'den
  siluet farkı (kılıçlı, IoU; eşik %22, şimdiki Ardo %32.8):

  | Deneme | Görünüş | En az fark |
  |---|---|---|
  | 1 | uzun siyah palto, mavi astar | %29.0 |
  | 2 | mat siyah zırh, morumsu yarım pelerin | %26.3 |
  | 3 | kurt kürkü, kolsuz, **kırmızı pelerin** | %28.7 |
  | 4 | deri zırh ceket, turuncu kuşak | **%21.2** (eşiğin altında) |

  - 3'teki kırmızı pelerin istenmemişti, stil referansı olan Rey
    sayfasından sızdı; Rey'in pelerini de kırmızı. 2'nin moru Yankı'nın
    rengi. 4'ün kuşağı arkada Rey'in pelerini gibi dalgalanıyor.
  - 4. deneme ilk seferde OpenAI güvenlik filtresine takıldı
    ("violence", girişte); aynı prompt ikinci kez geçti — yanlış alarm.
  - Seçilince: B, C, yumruk B, 15 varyant, 6 ara kare sayfası (~24
    sayfa), içe aktarma, siluet testi.

## 17.12.2026-r7 — AI kadro, bitirici yaldızı, ara kareler, arayüz ışıması

Arda: *"sonra sırayla devam et … codex imagegen kullan"* — r6 önerileri
1, 2, 3, 5 sırayla. Görseller Codex imagegen.

- **Ardo kürk tonu kararı:** gri bant hedefi `(130, 260)`, sonuç bandın
  üst sınırına kapalı. Beş hedef denendi
  (`build/testshots/ardo2/band_grid.png`): bantsız beyaz blok, 120-200
  düz gri battaniye; 130-260'ta üst çeyrek kemik (ışık), gerisi açık gri.
  Altı varyant yeniden içe aktarıldı.
- **Öneri 1 — AI kadro** (`tools/import_cast.py`, 14 sayfa): 10 düşman
  tipi + Kalachev, Cemo, Jet, `jet_unarmed`. Karakter başına tek 4×4
  sayfa. Kullanılan her durum şeritte (`import_cast.USED`); Şişmiş Olan ve
  Sönmüş Olan bossları ile eğitim mankeni de bu şeritleri kullanıyor.
  Tarifler `assets/PROMPTLAR.md` §6.4, kayıt `assets/REGISTRY.md`.
  İçe aktarmada bulunan beş sorun, beşi de karakter başına ayarla
  (`import_cast.OPTIONS` / `BODY`; kahraman çıktıları değişmedi):
  1. **Jet zemine gömülüyordu.** Prosedürel Jet'in kılıç ucu ayağın
     altına sarkıyor; ölçü buradan alınınca AI Jet %15 büyük ve 4 piksel
     gömülü çıkıyordu. Ölçü artık `jet_unarmed`'dan (kahramanlardaki
     sorunun aynısı).
  2. **Mızrakçının ucu havada.** Yatay sap 1 pikselin altına iniyordu;
     uzun köprüyle (`bridge_max`) düzeldi.
  3. **Şişen'in bir bekleme karesi gömülüydü.** Codex hücreyi %17 büyük
     çizmişti; kadroda bekleme kareleri artık kendi ayağına oturuyor
     (`own_floor`).
  4. **Sessiz'de bıçak kopuktu, yerde leke vardı** → köprü + leke atma
     (`min_part`). Sessiz ve Yankılanan'ın hazırlıkta kaldırdığı bıçak
     gölgeyle 34 pikseldi → `max_height` 30 (üst satır kesilip kontur
     kapatıyor).
  5. **Yankılanan bir piksel kısaydı.** Koyu iz çizgileri gövde ölçüsüne
     giriyordu; görünen maskeyle ölçülünce kafa/boy oranı 4.26 → 4.41.
- **Öneri 2 — bitirici yaldızı** (`src/art/gild.py`): AI'lı kahramanın
  bitirici savuruşunda karedeki iz pirince boyanıyor (`white_flash`→`gold`,
  `bone`→`ember_light`). Prosedürel altın izinin karşılığı.
  - Gövde açılmayla ayıklanıyor; `stone_light`'a değen açık piksel (kürk
    kenarı) dokunulmuyor.
  - Tek vuruşlu zincirde (yumruk) yok.
  - `caches.invalidate_all`'a eklendi; `test_display` bu eksiği yakaladı.
- **Öneri 3 — ara kareler** (`import_heroes.TWEEN`, `<varyant>_T.png`):
  - Her varyantın dövüş sayfasının ara pozları (Codex, 12 sayfa).
  - Saldırı ve kaçınma 4 → **8 poz**, prosedürel `ATTACK_POSES` ile aynı.
  - İlerlemeyle sürüldüğü için kare bütçesi aynı.
  - Önce tek pilot üretildi (`rey_armed`), oyun ölçeğinde bakıldı
    (`build/testshots/ardo2/tween_ingame.png`), sonra kalan 11 sayfa.
  - Test: bir karakterin bütün varyantları aynı poz sayısında
    (`test_sprite_override._check_tweens`).
- **Öneri 5 — arayüz ışıması** (`Game.mark_bloom_source`, `GpuPresenter.draw(bloom_source=)`):
  - Sorun: GPU ışıması sunumda bütün tuvali kaynak alıyordu; HUD,
    öğretici yazı ve duraklatma menüsü de hale yapıyordu.
  - Çözüm: sahne dünyayı çizdikten sonra, arayüzden önce kareyi bırakıyor
    (yazılım ışımasının uygulandığı an); hale yalnız ondan doğuyor.
  - Bırakmayan sahne (menü, ara sahne) yazılım yolundaki gibi ışımasız.
  - Maliyet kare başına ~0,2 ms (480×270 RGBA kopyası).
  - Kanıt `build/testshots/gpu/hud_bloom_cmp.png`; test
    `test_gpu.test_bloom_source`.
- **Test uyarlamaları** (AI'a geçen karakterler yüzünden):
  - `test_sprite_override`: kadro boyu medyanla ölçülüyor, ayrıca 32
    piksel sınırı.
  - `test_animation_atlas`: AI'lı karakterde kafa/boy oranı medyan boyla.
  - `test_animation_flow` ve `test_combat`: Jet/Kalachev'in kumaşı artık
    karelerin içinde; yay mekaniği şeritsiz Kalachev'de sınanıyor
    (`has_strips` yamalı).
- Kanıt: `build/testshots/cast/` (kaynak sayfalar, prosedürel/AI yan
  yana, oyun içi düşmanlar ışıkta boşta + hazırlık, NPC'ler Rey'in
  yanında).
- Tam takım (ara kareler ve `test_import_art` dahil): **91/91 geçti**,
  dördü paralel, her dosya kendi geçici kayıt klasöründe. İlk koşuda
  `test_combat` (sallanma yayı Kalachev'i prosedürel sanıyordu) ve
  `test_display` (yaldız önbelleği `caches.invalidate_all`'a bağlı
  değildi — gerçek hata) düştü, ikisi de düzeltildi.
- **Karakter ayrışması — SÜRÜYOR.** Arda: *"bütün karakterler birbirine
  benzemesin, kalachev joker gibi, renkli biri, jet zeki nerd bir tip,
  ardo havalı bir tip olsun. cemo güzel olmuş"*. Kanon §7'de.
  - Kalachev ve Jet için yeni portre kaynakları üretildi (Codex). Yüzler
    eski portrelerden korundu. Kalachev'de yüz boyası yok, bilinen bir
    karakterin kopyası değil.
  - İlk Kalachev fazla renkliydi. Arda: *"bu kadar da olmasın biraz daha
    normalleştir"*. Yeni tarifte şarap kırmızısı palto ve altın atkı var (sonuç kızıl + altın-turuncu),
    yama ve desen yok. Jet için Arda: *"emre de filozof tarzı olsun"*.
    Yeni tarifte cübbe, şal, kitap ve kalın gözlük var. Her ikisinin
    portresi önce, sayfası o portreden üretiliyor (sıra üç aşamalı).
  - Portreyi 64×96'ya indirmek için `tools/import_art.py --zemin-sil`
    eklendi (`_backdrop`). Kenara değen ve arka plan rengine yakın bölge
    taşmayla siliniyor. Renk eşiği Jet'in koyu paltosunu deliyordu;
    taşma yöntemi deliksiz (`tests/test_import_art.py`).
  - Jet'in ince gözlüğü 64 pikselde kayboluyordu → kalın çerçeveli yeni
    portre sırada (`port_jet2`).
  - Ardo: Arda *"daha havalı birkaç deneme … tek sayfa … ben seçeyim"*
    dedi. Dört A sayfası denemesi hazırlandı:
    1. alt kesim saç + uzun siyah palto
    2. mat siyah plaka + tek omuz pelerin
    3. dev kurt kürkü omuzluk, kolsuz
    4. siyah deri ceket + kor turuncusu kuşak
  - **Kota:** Codex 10:09'da doldu (14:10'da açılıyor). Antigravity/Neon
    da hesap çapında dolu ("Individual quota reached", ~31 saat); başka
    `--model` seçmek de aşmıyor. Sıra 14:12'de kendiliğinden başlıyor:
    4 Ardo denemesi + iki portre → Kalachev ve Jet sayfaları →
    `jet_unarmed`.
  - Kalachev ve Jet r8'de oyuna girdi; Ardo seçim bekliyor. Eski
    sayfalar oturumun geçici klasöründe yedekli.
- Kaynak sayfalar (`assets/source/`) hâlâ git'te izlenmiyor (öneri 6,
  Arda'nın kararı). graphify kurulu değil.

## 17.12.2026-r6 — Yeni Ardo (silüet ayrımı) + ekipman menüsü

Arda: *"silüet ayrımından başla. sonra sırayla devam et. ardo karakterini
daha yakışıklı, havalı ve tarife uygun yap. ayrıca silah seçme ekranını
güzel bir menüyee koy tab boşsa tab olur. codex imageegen kullan"*

- **Ardo yeniden çizildi** (18 sayfa, Codex imagegen): yakışıklı genç
  savaşçı, kısa düzgün koyu dalgalı saç, kısa sakal, **çok geniş gri kürk
  omuzluk**, koyu çelik zırh, atkı, belde biten pelerin (§7 kanonu; eski
  AI Ardo tam sakallı/dağınık saçlıydı). Tarif `assets/PROMPTLAR.md` §6.2.
  Rey/Ardo boşta IoU farkı **%17.4 → %32.9**; `test_sprites`'taki %15
  istisnası kaldırıldı, bütün çiftler yine %22'de.
- **Kürk tonu — gri bant** (`import_frames._grey_band`,
  `import_heroes.GREY_BANDS`): palette açık gri ile kemik beyazı arasında
  ton yok, soluk gri kürk düz beyaz blok oluyordu. Quantize'dan ÖNCE
  düşük doygunluklu kürk tonları doğrusal olarak yeniden eşleniyor: üst
  çeyrek kemik (ışık), gerisi açık gri; iz/bıçak (bandın üstü) ve pantolon
  (altı) aynen. Test `test_import_frames.test_fur_tone`; karşılaştırma
  `build/testshots/ardo2/band_grid.png`. (İlk deneme, geometrik açmayla
  `bone` → `stone_light`, kalın savurma izlerini de griye boyuyordu.)
- **Ekipman ekranı yeniden** (`src/ui/equipment.py` durum/girdi,
  `src/ui/equipment_view.py` çizim, `config.EQUIP_*`): ikonlu liste,
  karakterin seçili silahla **zincirini oyun temposunda savurduğu** canlı
  önizleme (her vuruş kendi kare bütçesi kadar), açıklama, zincir
  tablosundan dört çubuk (Zincir / Bitirici hasar / Bitirici hız / İtiş —
  sayı tablonun kendisi, çubuk tüm silahlara oranlı), menzil etiketi,
  sarf şeridi (yoksa çizilmiyor), tuşlar atama tablosundan.
  **Tab açıyor ve kapatıyor.** Açılış 8 karelik kayma.
- **Yeni ikonlar** (Codex, `assets/source/icons/sheet_c.png`, 3×3):
  yumruk, dört stat, menzil, kese, bitirici (yedek), cephanelik amblemi.
- **Bulunan iki hata:**
  1. Ekran girdiyi yalnız `KEYDOWN`'da okuyordu → **kol (gamepad) bu
     ekranda hiç çalışmıyordu.** Girdi artık `update()`'te. Bunu yaparken
     ikinci hata göründü: yığın itilen sahneyi aynı karede güncelliyor,
     açan Tab aynı karede "kapat" okunup ekran anında kapanıyordu
     (duraklatmadan Enter'la girişte ilk silah istemeden kuşanılırdı).
     İlk kare girdisi yutuluyor.
  2. `PlayScene.handle_event` yalnız `KEYDOWN` dinliyordu → **kolla oyun
     ne duraklıyor ne envanter (RB) açılıyordu.** `JOYBUTTONDOWN` eklendi.
- **Testler:** `tests/test_equipment_screen.py` (yeni — Tab aç/kapa,
  kol RB, Esc, sarf değişimi, diske yazma, önizleme temposu, çubuklar,
  fare, 12 kare sınırı, ikonlar); `test_lang` panelin **sardığı**
  metinleri sütun genişliği ve satır sayısıyla ölçüyor (`WRAPPED`);
  `test_import_frames.test_fur_tone`; `test_sprites` eşik.
- Kanıt: `build/testshots/ardo2/` (`armed_cmp.png` Rey/eski/yeni,
  `all_ardo.png` 6 varyant, `variants_sheets.png` 12 kaynak sayfa,
  `fur_tone.png` tonsuz/tonlu, `ingame_sword.png`),
  `build/testshots/equip/after_tr.png`, `after_en.png` (önce:
  `before_tr.png`).
- **Tam süit 89/89** (yeni `test_equipment_screen` dahil).
- Eski Ardo sayfaları/çıktıları yalnız oturumun geçici klasöründe
  yedekli. Kaynak sayfalar (`assets/source/`) hâlâ git'te izlenmiyor.

## 16.12.2026-r5 — Rey ve Ardo tam AI geçişi + moderngl GPU katmanı

Arda: *"evet, Rey ve Ardo'yu tam geçir, moderngl'i de ekle"*

- **Rey + Ardo, 12 varyantın 12'si AI** (`assets/sprites/<varyant>/`,
  varyant başına 16 durum / 51 kare). 36 kaynak sayfa
  (`assets/source/sprites/heroes/`, Codex imagegen — Antigravity kotası
  doluydu): ana sayfalar karakter + portre referansıyla, diğer silahlar
  ana sayfanın aynı pozlarla yeniden çizimi. İçe aktarma
  `tools/import_heroes.py` (yeni).
- **İçe aktarıcıda üç ölçü hatası bulundu ve düzeltildi**
  (`tools/import_frames.py`, `tests/test_import_frames.py`):
  1. Prosedürel kılıçlı Rey'in bostaki kılıç ucu ayağın altına sarkıyor
     — hedef boy 30 yerine 33, ayak satırı 35 yerine 38 ölçülüyordu: AI
     Rey kılıcı alınca %10 büyüyor ve zemine 3 px gömülüyordu. Gövde
     artık silahsız karakterden (`measure_target(body=...)`).
  2. Kaynak sayfada kalkık mızrak/savurma izi "kafanın üstü"
     sayılıyordu → **gövde maskesi** (kapama + delik doldurma + açma).
  3. Ardo'nun koyu saçı nesne maskesinin eşiğinin altında: kafa
     ölçülmüyor, Ardo %13 büyük çıkıyordu → gövde **duyarlı eşikten**
     (arka plan gürültüsü × 2 + 4). Aynı kök: balta/orak sapı kayıp, baş
     havada → **köprü** (`_bridge`): kopuk parça duyarlı kaplamadan en
     çok 4 px'lik yolla, kaynağın gerçek rengiyle bağlanıyor.
  Sonuç: Rey 30, Ardo 29 px (prosedürelle aynı), ayak satırı 35, fark 0.
  Kaynak/Çağıran şeridi eski yöntemle üretilmişti: `--olcu maske` ile
  yeniden üretim **piksel piksel aynı** (REGISTRY'deki komut güncel).
- **Oyun tarafı:** `sprite_override.has_strips` önbellekli; AI'lı
  karakterde sallanma varyantı üretilmiyor (kumaş karede; prosedürel seti
  beş kez üretmek boşa) ve **prosedürel silah izi kapalı** (smear karenin
  içinde; prosedürel uç AI bıçağının yolunu izlemiyordu —
  `player_anim._feed_trail`).
- **Testler AI'ya göre:** `test_animation_flow` — AI şeridinde akış
  kuralı "her poz sırayla görünüyor" (kaçınma 4, zıplama 2, hasar 3;
  prosedürelde eski asgariler). `test_sprites` — Rey/Ardo IoU %17.4
  (prosedürel %25): çift %15'te, diğer bütün çiftler %22'de.
  `test_combat` sallanma yay testi Kalachev'de. `test_sprite_override` —
  ayak satırı ve boy **silahsız gövdeye** göre (eski hâli hatalı seti
  geçiriyordu).
- **moderngl** (Codex `gpt-6.3-astra`, `src/core/gpu.py`): tuval dokuya,
  tam sayı kat en yakın komşu (2×/3× piksel farkı 0), GPU bloom (yazılım
  bloom'u o sırada atlanıyor), bitirici/öldürücüde 10 karelik 1 px
  kromatik nabız (sarsıntı kapalıysa yok), isteğe bağlı CRT. GL hatasında
  yazılıma dönüş. Ayarlar `gpu` / `gpu_bloom` / `crt` (Görüntü sekmesi).
  1080p bloom açık ~0,79 ms/kare. `CLAUDE.md` §4 bağımlılık satırı.
- **Atlas:** 32.3 → 23.1 MiB, üretim 3.77 → 3.44 sn (AI'lı karakterde
  sallanma varyantı yok). Yeniden üretim belirleyici: 12 varyant + Kaynak
  ikinci çalıştırmada 0 piksel fark. **Tam süit 88/88.**
- Kanıt: `build/testshots/ai_sprites/heroes_all.png` (12 varyant),
  `ingame/heroes_ingame_cmp.png` (önce/sonra, meşale ışığında),
  `bridged.png`, `silhouettes.png`; `build/testshots/gpu/*.png`.
- `assets/source/sprites/heroes/` 51 MB ve git'te izlenmiyor — commit
  kararı Arda'nın (LFS ya da dışarıda tutmak).

## 16.12.2026-r4 — AI görseller: tezgâh, görev ikonları, Kaynak/Çağıran boss'u

Arda: *"xhigh yaptım, görsellere başla"* + *"karakterlere imagegen ile
güncelleme yapacak mısın? … internetten araştırarak, shader kullanarak …"*

- **Tezgâh yeniden** (`src/ui/shop.py`): 320 px panel, solda Mum
  Bekçisi portresi (`assets/portraits/keeper.png`), satırda 16 px AI
  ikonu, altta 32 px ikonlu açıklama şeridi. Açıklama satırlardan şeride
  taşındı; satırlar eşit, sayfa başına 6 (her durak tek sayfa). Meşale,
  kalkan ve Yankı onarımının ilk kez açıklaması var (`shop.*_desc`).
  Sikke yuvarlak 7×7. İkon yoksa eski 9×9 çizim.
- **Görev günlüğü** (Codex `gpt-6.3-astra`, `src/ui/quest_journal.py`,
  duraklat → GÖREVLER) entegre edildi + görev ikonları. Liste 180 → 198
  px (EN "The Other Half of the Map" ✓ ile çakışıyordu — test yakaladı).
- **Kaynak/Çağıran AI sprite'ı**: tasarım görseli + 4×4 şerit
  (Antigravity) → `tools/import_frames.py` (prosedürel karakterden
  ölçülen ayak satırı/çapa, ortak ölçek, durum başına ortak zemin
  çizgisi, kontrasta duyarlı mod küçültme, 37 renk, kontur) →
  `assets/sprites/source/` → `src/art/sprite_override.py`
  (`animator.sprite_set` içinden). B14 ve B18 ikisi de. `CLAUDE.md` §6'ya
  **AI sprite istisnası** yazıldı (geri almak = klasörü silmek).
- **Rey pilotu oyuna bağlanmadı**: bosta/koşu/vuruş var, zıplama/kaçınma/
  hasar/ölüm/2.-3. vuruş/geçiş pozları yok; yarım karakter iki stil
  demek. Karşılaştırma `build/testshots/ai_sprites/rey_cmp_v2.png`.
- **Paket**: spec `assets/icons` ve `assets/sprites`i içermiyordu
  (paketli oyunda sessizce eski çizime dönerdi). `test_build` yalnız ilk
  parçaya ("assets") baktığı için göremiyordu — sıkılaştırıldı; aynı
  sıkılaştırma `assets/panels` açığını da buldu (glob ile eklendi).
- `test_lang` artık üç parçalı anahtarları (`quest.x.y`) tanıyor;
  `test_skill_tree_ui` panel yüksekliğini `pause.PANEL_HEIGHT`'tan okuyor.
- `agy.sh` yol ayrıştırması düzeltildi (çıktı `file:///C:/...` biçimine
  geçmişti).

Araştırma (shader/animasyon/AI tutarlılık) ve öneriler: oturum raporu.
Bekleyen kararlar (r5'te kapandı): moderngl ve Rey/Ardo tam AI geçişi.

## 16.12.2026-r3 — Faz 1 kayıt boşlukları kapandı + G2 noktasal ışık

Tablo: `docs/plan-buyuk-gecis.md` Faz 1 (#10, #11, #13, #15) ve Faz 6.

- **Ganimet defteri kalıcı.** `LootLedger.to_json/from_json` → `save.flags["loot:bN"]`.
  `award_gold` her çağrıda defteri yazıyor (altın ve defter ayrı yazılırsa biri
  iki kez gelirdi), `_persist_checkpoint` de. DEVAM ET'te `_load_loot` sandıkları
  boşaltıyor. Tılsımı kayıtta olan sandık artık açık doğuyor (eskiden kapalı/boş).
- **FIRLAT** `bindings.REBINDABLE`'da, kolda R3 (9). `PlayScene.handle_event`'teki
  "ölüyken K_r → restart" silindi: R aynı zamanda FIRLAT'tı, ölürken bomba atan
  oyuncu ölüm ekranını görmeden sıfırlanıyordu. `DeathScene` FIRLAT eylemini
  `FADE_IN_FRAMES` sonra okuyor. `test_chapter02`'nin R testi bu yola taşındı.
- **`chapter_end.record_finish`** tek kapı: `best_combo` + `chapters_cleared`.
  `ChapterEndScene.on_enter` ve B18 `_end_game` çağırıyor; 10 bölümdeki kopya silindi.
- **B9 güven sahnesi bir kez.** `PlayScene.carried_flag_keys` (bölüm sınıfında
  tuple) ölümden taşınan bayraklar; B9 `("boost",)`. B9 oda kaydı tutmadığı için
  `after_restart` hiç çağrılmıyordu — kontrol `_teach_boost`'ta.
- **G2:** `rimlight.strongest_point/draw_point`, `PlayScene.point_lights()`,
  `extra_point_lights()` (B2/B4 `TORCHES`), `QuestSpotField.lights()`. Sabitler
  `config.py` "Noktasal kenar isigi". Görsel menzil oynanış yarıçapından geniş
  (tavandaki meşale zeminden ~140 px yukarıda); dikey mesafe yarıya basık.
  Kanıt: `build/testshots/rim/cmp.png`.
- Yeni testler: `test_loot_persist`, `test_save_gaps`, `test_point_rim`.
- **B11 giriş odası (Arda: *"ilk düşmanı kesemiyorum"*).** Gölge Sürüklenen yalnız ışıkta
  hasar alıyor ve giriş odasında **hiç ışık yoktu** — ipucu *"ışığa çek"* diyordu, çekilecek
  ışık yoktu. Tavandan bir huzme eklendi (`world/light_shaft.py`, oda 1 sütun 8,
  `LightState` anahtarı `shaft`, yarıçap `CH11_SHAFT_RADIUS`). Yaratık oyuncuya yürürken
  ~2 sn'de huzmeye giriyor, ışıkta duruyor, kesiliyor. Ders aynı: doğduğu yer karanlık.
  `test_chapter11.test_entry_shaft`. Huzme aynı zamanda soluk (`bone`) kenar ışığı veriyor.
- **Gölge Sürüklenen okunurluğu (Arda: *"yalnızca ışıkta hasar aldığını net ver"*).** Üç katman:
  ilk boş vuruşta mekanik kartı (`hint.shadow`, ikon `shadow`, saldırı tuşu); her boş vuruşta
  mor duman + `phantom_fade` + başın üstünde içi boş/üstü çizili güneş (`SHADOW_IMMUNE_GLYPH_FRAMES`);
  ışıktayken dolu altın güneş + yükselen duman. Işıkta vurulunca geri savrulmuyor ("ışık çiviliyor").
  Kancası `PlayScene.on_shadow_shrug` (B3 ve B11 ikisi de). B11 kural bildirimi kart açıksa susuyor.
- B4/B12 gizli sayacı **hata değil**: B4'ün gizlisi yok (`SECRETS_TOTAL = 0`), B12'nin sayacı
  "izler" ve bilerek gizli defterine yazılmıyor.
- Görev günlüğü (Codex) hâlâ bekliyor — `test_lang` yalnız `journal.*` yüzünden kırık.

## 16.12.2026-r2 — Faz 4: yan görevler + yedi kural tılsımı

Tablo ve ayrıntı: `docs/plan-buyuk-gecis.md` Faz 4.

- **Çekirdek:** `src/systems/quests.py`. İlerleme `save.flags` içinde
  (`quest:<görev>:<adım>`), kayıt sürümü artmadı. Bulunan adım ölümü
  atlatıyor. Ödül bayraktan **türetiliyor** (`due_charms`,
  `due_points`); `PlayScene._sync_quest_rewards` her girişte ve
  ölümden sonra eksik olanı tamamlıyor. Tek kapı `PlayScene.quest_step`.
- **Dünya nesneleri:** `src/world/quest_spots.py`. İşaret, kütük, zula ve
  ateş tek tabloda (`CHAPTER_SPOTS`).
- **Muhafız Kasaları:** `src/world/vaults.py`. Oda değil, iki kilitli
  demir sandık; kilit tipleri: gizli, patlama, rezonans, bitirici, ışın,
  fark edilmeden.
- **Yedi kural tılsımı** (Arda seçti): `charms.REWARD_ONLY`, tezgâhta
  yok. Yanma ayrı bir hasar yolundan geçiyor (`src/combat/burn.py`):
  hitstop yok, geri itme ve dokunulmazlık geri alınıyor.
- **Yan bulgular:**
  - `_SPECIALS` içindeki B6/B9/B15 tabakları ulaşılamazdı.
  - B3 (Mor Alev) ve B8 (ateş başı) Yankı'yı `restore()` ile
    yükseltiyor ama kancayı çağırmıyordu: kazanılan kademe **kayda
    geçmiyordu**. Düzeltildi; ateşteki onarım da `repair_echo`'dan geçiyor.
- **Epilog:** `Homecoming.cemo_trail` / `wooden_bird` → Cemo'nun resmine
  işaret izi ve tahta kuş.
- **Testler:** `tests/test_side_quests.py`, `test_guard_vaults.py`,
  `test_rule_charms.py`.
- **Görev günlüğü ekranı:** Codex `gpt-6.3-astra`'ya verildi
  (`src/ui/quest_journal.py`, duraklat → GÖREVLER).

## 16.12.2026 — Ekonomi, UX cilası ve bölüm kimliği (büyük geçiş devam)

Durum tablosu: `docs/plan-buyuk-gecis.md`. Bu turda bitenler:

- **Düşman altını** (`src/world/coins.py`, `tests/test_enemy_gold.py`).
  Altın 3–8 × combo çarpanı. Sikkeler saçılıyor, 22 kare havada asılı
  kalıyor, sonra oyuncuya akıyor. Çağrılmış düşman
  (`Enemy.summon_minion`: boss, komutan, bölünenin parçaları) ve boss
  sikke saçmıyor.
- **Yankı onarımı:** gezgin bekçide 120 altın. Yalnız Rey'e satılıyor;
  kademe berraksa satılmıyor (`tests/test_echo_repair.py`).
- **Yankı tuşu ayarı:** basılı tut / aç-kapa. Ayarlar sekmesi 10 satıra
  çıkınca satır aralığı nota çarpmayacak kadar daralıyor.
- **Ölüm ekranı:** metin satıra sarılıyor. Oda kaydı tutmayan bölümlerde
  "bölümün başından" yazıyor. Menüye dönüşte yeşil *"İlerleme
  kaydedildi"* bildirimi çıkıyor (CLAUDE.md §9).
- **Can barı:** kalp ikonu, ışıklı çerçeve, iki tonlu dolgu. Hayalet
  şerit kemik renginde ve yumuşakça eriyor; darbe anında flaş var.
- **Bölüm kimliği (Faz 6):** B11 ayna salonu, B14 mor damarlı kökler,
  B16 maden iskelesi. Görseller Google Antigravity / Gemini 4 Neon ile
  üretildi ve `tools/import_backdrop.py`'den geçti: yatay dikiş
  kapatıldı, karartıldı, paletin koyu alt kümesine indirildi. Ham
  kaynaklar `assets/source/backdrops/` altında. Resim yoksa bölüm eski
  prosedürel fona dönüyor. Pakete `assets/backdrops` eklendi.
- **Kimlik fonu — 16 yeraltı bölümünün hepsi:** B2 kök/iksa, B3 mezar
  nişleri, B4 tablet rafları ve iniş duvar resmi, B5 su basmış sarnıç,
  B6 demir kapı ve karşı ağırlıklar, B7 dar yarık, B8 mağara resimli
  oyuk, B9 çan kulesi, B10 boşlukta asılı köprüler, B11 ayna salonu,
  B13 zindan katları, B14 mor kökler, B15 koza nişleri, B16 maden,
  B17 dişli kulesi, B18 dev omurga. (B1 yüzeyde, B12 `cave_backdrop`
  kullanmıyor.) Gemini kotası dolunca kalan dokuzu **Codex
  `gpt-6.3-astra`** üretti. `import_backdrop.py`'ye eklenenler: `--dikey`
  (480×890 kule plakası, iki yönde dikişsiz; B9 ve B17), `--haric`
  (taş yeşile kaymasın diye taban rengi dışla), `_quiet_wrap`
  (plakayı en sakin sütun çiftinden başlatır; B18'in dikiş testi bu
  yüzden kırılmıştı). Komutların hepsi `assets/REGISTRY.md`'de.

- **Ölüm altını (Arda: *"yeniden doğanlar altın düşürmesin"*):**
  `src/world/gold_cache.py`. Ölünce altının %30'u son ayakta durulan
  yerde yığın olarak kalıyor, %70'i ölümü atlatıyor. Yığın alınmadan
  yeniden ölünürse kayboluyor. `LootLedger` yeniden doğan düşmanın
  (`Enemy.spawn_key`) ve açılmış sandığın altınını sıfırlıyor.
  Boss/erzak altını bölüm başına bir kez veriliyor
  (`PlayScene.award_gold_once`). Ölüm ekranı düşen miktarı yazıyor.
  Yan bulgu: B2 arenasında ölen oyuncu boss altınını alıyordu —
  düzeltildi. `tests/test_death_gold.py`.
  ⚠ Ledger **bellekte**: menüden Devam Et ile girince sandıklar yeniden
  dolu (Faz 1 açığı, `docs/plan-buyuk-gecis.md`).
- **Vuruş hissi (Faz 6):** `src/art/impact_marks.py` — yönlü hilal iz
  (V1), öldürmede yıldız; ikisi de `_emit_particles` içinden, yani üçlü
  senkron korunuyor. Kenar nabzı (`HurtPulse`, V6) darbenin geldiği
  taraftan geliyor. `CameraPunch` yalnız bitirici vuruşta çalışıyor ve
  sarsıntı kapalıysa o da kapalı (V3). Nefes buharı B7/B10/B11/B15'te
  (G5). `tests/test_hit_feel.py`.
- **Dekor:** `src/art/decor.py` — zincir, kafes, sancak, kemik ve
  kütük; bölüm başına `CHAPTER_DECOR`. Asılı dekor 2 tile'lık
  koridora girmiyor. `tests/test_decor.py`.
- **Ön plan parallax'ı denendi ve geri alındı:** siluetler koyu tavan
  ve zemin bantlarında görünmüyordu. Kod tamamen kaldırıldı.
- **Mağaza çeşitliliği — Codex `gpt-6.3-astra`:** durak başına tabak
  (`merchant._SPECIALS`), 8 tılsım, tezgâh sayfalı ve açıklamalı.
  `tests/test_shop_variety.py`. Yan bulgu: kayıttaki tılsımlar bölüm
  girişinde **takılmıyordu** — `charms.equip_saved` play.py'ye
  bağlandı.
- **Animasyon — Codex `gpt-6.3-astra`:** ek pozlar, darbe ötelemesi (V2)
  ve öldürme tonu (V5). Atlas 29.6 → 32.3 MiB, kurulum 3.5 → 3.8 sn.
  `tests/test_animation_atlas.py`. `BloatedOne` kendi `draw()`'unu
  kullandığı için V2/V5'e elle bağlandı.
- Tam takım: **78 OK, 0 KIRIK** (16.12.2026).

**Araçlar:**
- Codex CLI: `~/.vscode/extensions/openai.chatgpt-*/bin/windows-x86_64/codex.exe`,
  model `gpt-6.3-astra`.
- Antigravity CLI: `~/.gemini/bin/agy.exe -p ... --model gemini-4-neon-low`.
  `--dangerously-skip-permissions` **kullanma**; Claude Code'un güvenlik
  denetimi reddediyor ve gerek de yok. Görsel `~/.gemini/antigravity-cli/brain/`
  altına düşüyor.

## 11.12.2026 — Büyük geçiş başladı: kayıt bütünlüğü + Yankı 2.0

Arda: oyunu tamamen öğren, görselleri ve animasyonları üst seviyeye çıkar,
UX/UI'ı çok iyi yap, bozuk yerleri düzelt; hikâyeye göre eksik görev ekle;
*"şu an Yankı çok kullanışlı değil"*. Yol haritası ve durum tabloları:
**`docs/plan-buyuk-gecis.md`** (Faz 0–7). Codex/imagegen bu makinede yok;
görseller repodaki prosedürel boru hattıyla yapılıyor.

**⚠ Kayıt kazası ve düzeltmesi (Faz 0).** `tools/shot.py`,
`measure_jump.py` ve `panel_list.py` `LORE_SAVE_DIR` ayarlamıyordu. Bölüm
sahnesi açılırken `_stamp_progress` gerçek kaydı yazdı: Arda'nın B11
kaydı B3'e çekildi. `save1.json` ve `.bak` B11'e geri alındı; B11 içinde
bir checkpoint varsa o kaybolmuş olabilir. Üç araç artık varsayılan
olarak geçici klasör kullanıyor. Doğrulama: çekimden önce ve sonra
SHA-256 aynı. **Yeni bir araç yazarken §0.6'daki bloğu araçlara da koy.**

**Faz 1 — kayıt ve ilerleme bütünlüğü** (`tests/test_secrets.py`,
`tests/test_progress_integrity.py`):
- Gizli sayacı `systems/secrets.py` ile tutuluyor: her bölümün en iyi
  sonucu saklanıyor, toplam oda verisinden geliyor (14). Menüdeki
  *"Gizli 4/2"* hatası bitti; eski kayıtlar `normalise` ile onarılıyor.
- Altının tamamı `PlayScene.award_gold` üzerinden geçiyor. B7–B17 sandık
  altını ve B15/16/17 bonusları artık kayda giriyor.
- Yankı kademesi, ölüm sayısı ve oynama süresi `restart`'tan sonra
  korunuyor (`_carry_progress`). Süre her karede artıyor.
- `echo_penalty` ve `damage_taken` ayarları artık gerçekten okunuyor.
  Yetenek kilidi diske yazılıyor. B16/B17 bonus satırının etiketi doğru.
- Konuşmacı adı diyalog kutusuna bağlı bir sekmede gösteriliyor.

**Faz 2 — Yankı 2.0** (`tests/test_echo_moment.py`,
`tests/test_echo_compass.py`):
- **Önsezi:** Yankı açıkken, saldırıya hazırlanan düşmanın vuracağı yer
  bir şeritle gösteriliyor. Şerit dolarak vuruşun ne zaman ineceğini de
  anlatıyor. BERRAK kademede hemen, BULANIK kademede yakın mesafede ve
  geç beliriyor, SESSİZ kademede hiç görünmüyor.
- **Yankı Anı:** Yankı açıkken bir vuruşun içinden kaçınılırsa düşmanlar
  40 kare yarı hızda kalıyor (BULANIK kademede 20). Saldıran düşman 90
  kare boyunca AÇIK oluyor ve vuruşlar ×1.5 hasar veriyor. Oyuncu bir
  kaçınma hakkını geri alıyor. Bekleme süresi 90 kare.
  **§7'deki değerlerin hiçbiri değişmedi.**
- Düşman silueti artık dolu bir mor kutu değil, sprite konturu. Tell
  okunur kalıyor.
- **Kolye pusulası:** kolye bölümün çıkışını gösteriyor
  (`compass_goal`, bölüm ezebilir). Ardo'da kolye yok; B1'de Cemo
  kolyeyi atana kadar da yok. Kalp atışı ilk kez çalıyor.
- **F tuşunun cevabı:** gerçek yöne bakan yatay bir ok. Yalan ters yönü
  gösteriyor. Yalanın yönünde 96 px yürüyen oyuncu yalanı yakalıyor ve
  Yankı susuyor (`catch_lie` ilk kez çağrılıyor).

**Bilinen açıklar:** `docs/plan-buyuk-gecis.md` içinde ⬜ olan satırlar.

## 26.09.2026-r2 — Menü başlığı ve doğrulanan yeni exe

- Arda menüdeki oyun adını güzelleştirmeyi ve eski build yerine güncel exe
  istedi. `src/ui/title_art.py`: özel çizilmiş serif **REY**, üstte
  **LEGEND OF**, altta yerelleştirilmiş YANKILAR/ECHOES. Oyulmuş metal
  kenarları, bronz tonları, elmas süsler ve seyrek hafif ışık yansıması.
  Parlama sınırı açıkken yansıma durur. Pikseller tam sayı ölçeklenir.
- Menünün sağ altında **2026.09.26-r2** görünür (`src/version.py`);
  eski exe'yle karışması önlenir. Logo dil/palet değişiminde yeniden
  hazırlanır; her kare yeniden oluşturulmaz.
- Güncel dosyalar: `dist/Legend of Rey.exe` ve
  **`dist/LegendOfRey-Windows-x64-2026-09-26-r2.zip`** (85.362.732 bayt).
  Önceki tarihsiz-revizyonlu ZIP adı da aynı paketle yenilendi; eskiler
  `build/release-backup/` altında korundu.
- `test_menu.py`, `test_lang.py`, `test_build.py` geçti. İki dilde beş
  menü aşaması görüntülendi. Paket içindeki **237 Python modülünün kodu
  güncel kaynakla birebir karşılaştırıldı**; yeni başlık ve sürüm dahildir.
  26 medya/dil dosyası da eşleşiyor. ZIP proje dışında açılıp intro,
  ana menü ve B3 altışar saniye çalıştırıldı.
- Görseller, SHA-256 ve doğrulama: `build/verification/2026-09-26-r2/`.
  Aşağıdaki önceki sürüm notları tarihçedir; en güncel paket **r2**.

## 26.09.2026 — Oynanış yazıları ve görsel cila

Arda karma diyalog düzeninin kararını uygulayıcıya bıraktı; grafiklerin
geliştirilmesini ve ardından exe paketini istedi. Önce güncel kaynak
tarandı: Kalachev fiziği, ölümde eşya iadesi, ek dükkânlar, etkileşim
ipuçları, silahlar, derinlik/lav ve senaryo belgeleri zaten günceldi.
`senaryo-akisi.md` içindeki 630 blok ve `diyaloglar.md` içindeki 462 blok
dil dosyalarıyla eşleşiyordu. Kullanıcının replikleri değiştirilmedi.

- **Kısa oynanış replikleri otomatik:** metin tamamen göründükten sonra
  uzunluğa göre 3–10 saniye kalır. Aynı anda gelen konuşmalar sıraya girer;
  tekrar tekrar aynı soruyu sormak kuyruğu şişirmez. Space/E/Enter bu
  replikleri hızlandırmaz veya atlamaz. İnce bir süre çizgisi gösterilir.
- **Önemli sinematikler onay bekler:** alttaki oyun sahnesi durur.
  Köy açılışının onay bekleyen konuşmaları da korundu; onay verirken
  oyuncu zıplamaz. Cemo/kolye gibi sahneleme animasyonları sürer.
- **Özel zamanlama:** B18'in zorunlu gösterisinde `say(..., timed=True)`
  kullanılır; eski ortam yazısı bir aksiyon repliğini geciktiremez. Cemo'nun
  ilk duyulan sesi de şok anında başlar. Yakalanan Yankı sustuğunda bekleyen
  Yankı replikleri temizlenir, diğer konuşmacılar korunur.
- **Görsel cila:** meşalelerde geniş yumuşak ışık, daha belirgin bağlantı
  parçaları ve yükselen kıvılcım; kayalarda kırık yüzey ışıkları, nem/kireç
  izleri ve obsidyen yansımaları. Çarpışma ve mekanik ışık menzili değişmedi.
- **Temas gölgeleri:** oyuncu, düşmanlar, yoldaş ve Kalachev'in gölgesi
  gerçek zeminde kalır; zıplarken solar, kenarda kırpılır, çukurda görünmez.
  Sprite'a çizilmiş eski elips kaldırılırken bot ve silah pikselleri
  korunur. Sinematik/NPC atlaslarının varsayılanı değişmedi. B12'nin
  hareketli kafesi ayrı bir çizim katmanı olduğu için yeni gölge almaz.
  12 gölge için ölçülen ek çizim 0,039 ms/kare; dört ek atlas 2,42 MB.
- **HUD:** iki kez artan kare sayacı düzeltildi; can ve combo nabızları
  normal hızda. Kontrol: 60 güncelleme → 60 kare.
- Taşınabilir paketin Türkçe/İngilizce açıklamaları yeni kontroller,
  yetenekler ve diyalog düzenine göre güncellendi.

Doğrulama ve paket bilgisi: `build/verification/2026-09-26/`.
- **66/66 test betiği geçti:** `.venv/Scripts/python.exe build/verification/verify_current.py`;
  ayrıntılar `suite.json` ve test günlüklerinde. Kayıtlar geçici dizinlerde.
- **Paket hazır:** `dist/Legend of Rey.exe` ve
  `dist/LegendOfRey-Windows-x64-2026-09-26.zip` (85.357.413 bayt).
  ZIP yalnızca exe + `OKU-BENI.txt` + `READ-ME.txt` içerir.
- Windows x64 mimarisi, yeni modüller ve 26 ses/müzik/portre/dil dosyası
  kaynaklarla karşılaştırıldı. ZIP proje dışına çıkarılarak intro, menü,
  B3/B11/B18 ve iki oynanabilir epilog sahnesi altışar saniye açıldı.
  Bu kontroller başsızdır; baştan sona elle oynama veya fiziksel gamepad
  testi yapıldığı anlamına gelmez. SHA-256 ve sonuçlar `release.json` içinde.
- `graphify update .` tamamlandı: 8.530 düğüm, 18.209 ilişki.

Aşağıdaki 25 Eylül notları geçmiş durumu anlatır; güncel paket bilgisi
bu bölümde tutulur.

## ▶ BAŞKA BİLGİSAYARDAN DEVRALAN: ÖNCE BURASI (25.09.2026)

Önceki tur (`a598b2a`) `origin`'e itildi. Bu turun işi hemen altta
("üçüncü liste"). Aşağıdaki sıra önerim; her maddenin ayrıntısı altta ve
ilgili belgede.

### Arda'nın kararını bekleyenler

| # | Karar | Belge |
|---|---|---|
| ~~K1~~ | ~~Yetenek ağacı~~ — **karar verildi ve uygulandı** (bölüme yayılan puanlar, yeni hareketler) | `docs/plan-yetenek-agaci.md` |
| ~~K2~~ | ~~Koruyucu Mum~~ — **Eski Kalkan oldu**, fitil ve mum kalktı | `docs/plan-kalkan.md` |
| ~~K3~~ | ~~8 FPS~~ — **gevşedi**, hızlı eylemler akıcı | `docs/plan-gorsel-his.md`, `CLAUDE.md` §6 |
| ~~K4~~ | **Tamamlandı:** oynanış yazıları otomatik, Space/E atlamıyor; önemli konuşmalar onaylı | 26.09 bölümü |
| K5 | `docs/senaryo-oneriler.md`'deki 22 öneri | o belge |
| K6 | `echo_alone_voice` ulaşılamıyor (sadakat en çok 1, eşik 3) | `docs/senaryo-akisi.md` Denetim 2 |
| K7 | **Yetenek dengesi oynanarak** — Hamle beklemesi 45, Pusu ×1.5, Toparlanma %60/%50, Kalkan 60 altın. Sayılar oynanmadan seçildi | `src/config.py` YETENEK AGACI / ESKI KALKAN |

### Kararsız yapılabilecekler

1. **Exe 26.09'da yeniden derlendi.** Bu makinedeki dokuz müzik dosyası pakete dahil; yeni kaynak değişikliklerinden sonra yeniden derlenmeli.
2. **Baştan sona oyna.** Yeni olanlar özellikle:
   - B15'in sessiz yürüyüşü ve avı.
   - B14'ün yeni jumpscare'i. **Sesleri kulakla dinle** — başsız testte dinlenemedi.
   - Epilogun tamamı.
   - **Yetenek ağacı:** duraklat > YETENEKLER.
   - Yeni hareketler: Hamle, Havada Asılı, Kılıç Dalgası, Yankı Darbesi / Ayı Kükremesi.
   - Eski Kalkan.
   - Yeni pozlar: kaçınma, zıplama, hasar, fren.
   - Yeni üç sesi (`shield_break`, `sense_burst`, `bear_roar`) de kulakla dinle.
3. **Gerçek bir kolla dene:** titreşim (`RUMBLE_*`) ve L3 ile sessiz yürüyüş.
4. **Ok/bomba sanatı:** `docs/prompt-ok-bomba.md`'deki promptlarla üret, içe aktar, bağla (§5).
5. `docs/plan-gorsel-his.md` Aşama 1 (vuruş kıvılcımı, düşman tepki eğrisi, bitirici yumruğu, öldürme anı, vurulma nabzı, temas gölgesi) — kural dışı, onay gerektirmiyor.
6. `graphify update .` 26.09'da çalıştırıldı; sonraki kod değişikliğinde yenilenmeli.

### Keşifte bulunan ve bu turda düzeltilenler

- ✅ **B3 Bekçi tezgâhındaki iki ölü ürün** (320 altın) kalktı. Almış eski kayıtlara para iade ediliyor.
- ✅ **Yetenek ağacı fiilen yoktu** (tek puan, ekran yalnızca B4'te). Yeniden yazıldı.
- ✅ **Son şans (`CLAUDE.md` §8) hiç uygulanmıyordu.** Artık uygulanıyor.
- ✅ **Silah değişince "Akış"ın +2 karesi kayboluyordu** (`equip_weapon`).
- ✅ `apply_skills` iki kez çağrılınca canı iki kat artırıyordu. Artık tabandan hesaplanıyor.
- ✅ `src/ui/hud.py :: HUD.update` içindeki çift kare artışı 26.09'da düzeltildi; düşük can nabzı normal hızda.

## 25.09.2026 — B3 "Mor" sahnesi ve B6'nın adı

**Kaynak değişti, exe YENİDEN ÜRETİLMEDİ.**

1. **B3 "Mor" ara sahnesi yeniden yazıldı** (`src/scenes/chapter03_cinematics.py`, `docs/bolum-03.md` Ara Sahne 3). Arda: *"Ardo ile oynasam da Rey ile oynasam da ekranda Rey çıkıyor ve mor alev geliyor. Ne olduğu hiç anlaşılmıyor."*
   - **Hata:** bölüm sahneyi karakter vermeden açıyordu (`chapter03._narrate_room`), bu yüzden sahne hep Rey'i gösteriyordu.
   - **Anlaşılmazlık:** alev sağdan uçarak oyuncunun üstüne geliyor, sonra ekran sarsılıyordu; saldırı gibi okunuyordu. Belgedeki kaide, donmuş mumlar, uzanan el ve "ses susar" anı yoktu.
   - **Yeni hali belgedeki altı panel:** meşale söner → 2 sn karanlık (hızlandırılamaz) → kaidede kıpırdamayan mor alev → karakter yürür → elini uzatır, alev soğuk, nefesi buğulanır.
     - Rey'de Yankı ilk kez bağırır: *"BİZİM."*; ardından Rey: *"Sustu. Hayatımda ilk kez... sustu."*
     - Ardo'da Yankı yok: alev soğuk bir nefes verir, Ardo geri çekilir: *"Yanıyor ama ısıtmıyor. Bunu buraya biri koymuş."*
   - **Üç yeni replik ve "Tanışma" adı Arda tarafından onaylandı** (25.09.2026; `docs/senaryo-akisi.md` B3 §3). Yankı'nın **"BİZİM."** bağırışı ses kuralının (sakin, açıklamaz) bilinçli tek istisnası; `docs/bolum-03.md` Panel F'nin "ilk kez fısıltı değil" anı. Düzeltilmesin.
   - Yeni sinematik pozu: `reach` (uzanma).
2. **B6'nın adı "ARDO" → "Tanışma" / "The Meeting".** Ardo'yla oynarken de "ARDO" yazıyordu. Ad artık karaktere bağlı değil; B10 "Ayrılık" ile bir çift oluşturuyor. Anahtar `chapter.meeting`. Eski kayıtların kartı `SaveData.from_dict`'te taşınıyor (`LEGACY_CHAPTER_NAMES`).
3. **Test:** `tests/test_chapter03_purple.py` (iki karakter, panel sırası, konuşmacılar, hızlandırma, oyuncunun kaideye yürümesi, B6 adı, eski kayıt).

## 25.09.2026 — Arda'nın üçüncü listesi: yetenek ağacı, kalkan, akıcı animasyon

**Kaynak değişti, exe YENİDEN ÜRETİLMEDİ.**

Arda'nın isteği:

- *"Yetenek ağacını bölüme yayılmış puanlar olarak tekrar yap. Yeni hareketler versin."*
- *"Sönmez fitil ve koruyucu mum'u kaldır ve zırh alalım. Koruyucu mum olmasın, kalkan veya zırh olsun."*
- *"8 fps kuralını oyunu bozmadan dikkatlice geçebilirsin; akıcı ve güzel gözüken animasyonlar yap."*

### 1. Yetenek ağacı (`docs/plan-yetenek-agaci.md`)

- **Puanlar:**
  - 9 bölüm sonundan 1'er: B3, B6, B8, B10, B12, B13, B14, B16, B17. Özet ekranında "Yetenek puanı +1".
  - B4 kampı 1, B15 hayalet geçişi +1.
  - Garanti 10, ağaç 27: tamamlanamıyor.
  - Her kaynak bir kez verir (`flags["skillpt_*"]`). Eski kayıtlar geçtikleri kaynakların puanını bir kez alıyor (`skilltree.backfill`).
- **Erişim:** duraklat menüsünde **YETENEKLER** var. Harcanmamış puan altın renkli bir satırla gösteriliyor. Açılan düğüm oyuna **hemen** biniyor.
- **Ağaç:** karakter başına 3 dal × 5 kademe.
  - Rey: KESKİN / YANKI / TAŞ. Ardo: KESKİN / **İZ** (yeni dal) / TAŞ.
  - 3. kademe bir **seçim**: iki basış ister, öteki kalıcı olarak kilitlenir.
- **On yeni hareket:**
  - Hamle, Havada Asılı, Kılıç Dalgası.
  - Toparlanma, Sarsılmaz.
  - Yalan Sezgisi, Yankı Darbesi.
  - Pusu, Sessiz Adım, Ayı Kükremesi.
- Eski 12 anahtarın hepsi korundu.

### 2. Eski Kalkan (`docs/plan-kalkan.md`)

- Sırtta taşınır ve ilk darbeyi karşılayıp kırılır. En fazla 1 taşınır, fiyatı 60 altın.
- B3'te ve gezgin Bekçi'de satılıyor.
- Kırılınca 30 kare dokunulmazlık, yarım geri itme, talaş parçacığı ve yeni `splinter` renk yolu, yeni `shield_break` sesi.
- Kaçınmada harcanmıyor, ölümde geri geliyor.
- **Sönmez Fitil ve Koruyucu Mum kalktı**; almış kayda para iade ediliyor.
- **Son şans bağlandı:** can %15'in altındayken öldürücü darbe 1 can bırakıyor. Bölüm başına bir kez, sessiz, kalkandan sonra.

### 3. Akıcı animasyon (`docs/plan-gorsel-his.md` §5, `CLAUDE.md` §6)

- **Poz sayıları:**
  - Kaçınma 2 → 8, zıplama 1 → 4 (dikey hızla sürülüyor), hasar 2 → 5.
  - Saldırılar 5 → 8, bosta 6 → 8, koşu 8 → 10.
  - Yeni **fren**: tam hızda koşarken yön tuşu bırakılınca 14 karelik poz (önce kayış, sonra toparlanma), ayakta toz ve zeminde bölüm boyunca kalan bir sürtünme izi. **Yalnızca görsel**: sürtünme aynı, karakter eskisi kadar mesafede duruyor (Arda'nın seçimi). İz, leke bütçesinden fren başına bir kez düşüyor.
- **Zamanlama bozulmadı:**
  - Hızlı eylemler ilerlemeyle sürülüyor.
  - Zamanla sürülenlerin toplam süresi eskisiyle aynı (`animator.DURATIONS`).
  - Düşmanlar saldırı ve hasarı zamanla oynatıyor. Bu yapılmasaydı savuruşları vuruşlarından geri kalırdı.

### Doğrulama

- **Yeni testler:**
  - `tests/test_skill_moves.py`: 56 kontrol.
  - `tests/test_skill_tree_ui.py`.
  - `tests/test_animation_flow.py`.
  - `tests/test_skilltree.py`: yeniden yazıldı.
- **Eklemeler:** `test_merchant` (kalkan ve iade), `test_consumables`, `test_sprites`, `test_save_resume`. `test_save_resume` duraklat menüsündeki ANA MENÜ'yü sabit indeksle arıyordu; artık etiketle arıyor.
- **Görseller:** `build/testshots/yetenek/`: ağaç, onay uyarısı, kalkan, Hamle, Kılıç Dalgası, Yankı Darbesi, bölüm sonu.

## 25.09.2026 — Arda'nın ikinci listesi

**Kaynak değişti, exe YENİDEN ÜRETİLMEDİ.**

1. **Efe / Kalachev.** Arda: *"bazen Efe bazen Kalachev desin; göbek adı olduğunu bir yerde iletelim."* Dokuz replik değişti. Kural: Ardo içten anlarda **Efe** (B12 iz, B13 yara, B18 dur/yalnız/bakış, epilog kadeh), takılırken ve başkasına anlatırken **Kalachev** (B4 kamp, B6 buluşma, B10 tuzak, B18 hesap, Cemo'ya resim). Göbek adını **Kalachev kendisi** söylüyor: Ardo'nun oynanışında B5'te (*"Göbek adımı bağırma, burada herkes Kalachev der"*), Rey'in oynanışında B6'da (*"Efe mi? Göbek adım; bir tek bu ayı öyle der. Sen Kalachev de"*). Rey ona **bir kez**, B18'de onu durdurmaya çalışırken "Efe" diyor. `test_chapter06` "ardo: adi soyleniyor" artık geçiyor.
2. **B9:** tepe katın sözü çanlara bağlandı. Çözmeden çıkana ipucu, çözünce "Fresk doğruydu"; ikisi de açık konuşmanın üstüne yazmıyor.
3. **B10:** Kalachev'in tetikleyicisine yol denetimi. Yalnızca Yankı'nın üst yolunu seçene geliyor. Arda'nın sorusu (*"Yankı'yı zorunlu dinletmek çözüm olur mu?"*) — **hayır:** B10'un anlamı seçim; zorlasaydık B11'in şüphe repliği ve sadakat sayacı anlamsızlaşırdı. Sorun iki küçük kod hatasıydı.
4. **B11:** yalan ve şüphe cevabı tek `say()` ile sırayla.
5. **Ardo'nun Yankı'ları:** B2'nin alayı ve B15'in ikinci yorumu Ardo'da yok. B15'teki ilk yorum **bilerek** kaldı: Ardo sesi ilk kez orada duyuyor ve cevap veriyor (`ch15_ardo_hears`: *"Bu ses... Rey yıllardır bununla mı yaşıyor?"*).
6. **Yakın plan portresi** tek yerde: `StoryScene._start_panel` yakın planda portreyi kapatıyor (41 panel). Prolog `portraits = False`.
7. **B15 — sessiz yürüyüş ve av.** Teşhis: klavyede yavaş yürümenin yolu yoktu (yön tuşu hep tam hız); uyanan 0.45 hızla kovalıyordu, koşan oyuncu 2.0.
   - `Action.SNEAK` (Ctrl / kol L3, yeniden atanabilir): hız %40, koşu döngüsü yavaş, hafif çömelme.
   - İpuçları: ilk yaklaşmada "SESSİZ YÜRÜ" kartı, kıpırdanan uyuyanda tuşu söyleyen uyarı.
   - **Av** (`src/systems/herd.py`): uyanan çığlık atıyor (`NOISE_CRY` 5.0 — sürü aralığından hesaplandı), koşunun %80'iyle kovalıyor, kolay iz bırakmıyor, ayak sesi önündekileri uyandırıyor.
   - "Koşuyor" ölçüsü oyuncunun **kendi** tam hızına göre (Rey'in 1.15 çarpanı sessiz yürüyüşü koşu saydırabilirdi).
8. **B14 jumpscare** (`docs/korku.md` 6.1 güncellendi): ~1,8 sn sessizlik ve kenardan sızan karartma, koddan çizilen yüz (`src/art/horror_face.py`) 5 karede kameraya atılıyor, 18 kare titreyerek duruyor, kesme, karanlıkta kalan gözler, kalp atışı. İhanet bildirimi şokun sonuna alındı.
9. **Epilog:** Mum Bekçisi son mumunu söndürüyor (B12'deki sorunun cevabı). Batı yolunda tabela ve "Yola çık" (kenardan kazayla çıkış kalktı). Köylülere **altı kıyafet** (`VILLAGER_VARIANTS`): epilogda rolüne göre, B1'de tohuma göre.
10. **Kol titreşimi bağlandı** — ayar ve `InputManager.rumble` vardı, hiçbir yer çağırmıyordu. Artık `Juice.on_hit`'te, ağırlığa göre.
11. Tuş etiketi tekilleşti ("Ctrl / Ctrl" yazıyordu).
12. Yeni belgeler: `docs/plan-yetenek-agaci.md`, `docs/plan-koruyucu-mum.md` (sonradan `plan-kalkan.md`), `docs/plan-gorsel-his.md` (üçü de o gün **onay bekliyordu**; üçüncü listede karara bağlandı), `docs/prompt-ok-bomba.md`.

**Doğrulama:** yeni testler `tests/test_voices.py`; `test_chapter09/10/11/15/combat/epilogue`'a eklemeler (B9 tepe, B10 yol, B11 sıra, klavyeyle sessiz yürüyüş, av, çığlık, Bekçi, tabela, titreşim). Görseller `build/testshots/yeni/`, `jumpscare_after.png`, `horror_face.png`.

## 24.09.2026 — Epilog "Eve Dönüş" + diyaloglar yeniden yazıldı

**Kaynak değişti, exe YENİDEN ÜRETİLMEDİ** — `dist/` hâlâ 19.09 sürümü.

1. **Diyaloglar yeniden yazıldı** (`v5` commit'i). `docs/senaryo-akisi.md`
   üzerinden 276 blok, yalnızca tırnak içi; `--geri` ile dil tablolarına
   yazıldı, `docs/diyaloglar.md` yeniden üretildi. Kurallar: Yankı B14'teki
   Kaynak sahnesine kadar "biz" der; Jet'in İngilizcesinde kısaltma yok;
   ad teması Jet = Emre, Kalachev = Efe; romantik yay sözle söylenmez.
   Uygulanmamış 24 öneri `docs/senaryo-oneriler.md`'de.
   ⚠ **`tests/test_chapter06.py` "ardo: adi soyleniyor" v5'ten beri
   kırık:** Ardo'nun B6 tanışmasında "Kalachev" adı geçmiyor, Ardo ona
   "Efe" diyor (ad yalnızca konuşmacı etiketinde). `docs/kalachev.md` §3
   "adı söylenir" diyor. **Karar Arda'nın:** repliğe ad mı girsin, test mi
   Ardo için "Efe"yi kabul etsin?
2. **Epilog "Eve Dönüş"** (`docs/yapi.md` Epilog, replikler
   `docs/senaryo-akisi.md` → Epilog). Kapanış havada kalıyordu; zincir artık:
   B18 → `DawnCinematic` (jenerik çıktı; kolyeye Cemo'nun sorusu, öneri #1)
   → `EpilogueShaftScene` (Jet'in ipi, tuş göstergesi "Seslen")
   → `VerticalJourneyScene(variant="dawn")` → `EpilogueVillageScene`
   (Rezonans ile köy çanı zorunlu; köylüler kapıdan çıkar; Jet kılıcı geri
   almaz; hancı Kalachev'in parası/notu; köylü sözleri kayıttan — düşüş
   sayısı, B15 hayaleti; evde Cemo'nun duvar resmi) →
   `HomecomingFireCinematic` (ateş başı, Kalachev öldüyse kadeh, jenerik
   resmin yanında) → ana menü.
   - **Oyun sonrası:** bitmiş kayıtta DEVAM ET sabah köyüne çıkar
     (`vertical_journey.continue_kwargs` — menü ve yuva ekranı aynı kararı
     buradan alıyor). Batı yolundan çıkış menüye.
   - Yeni dosyalar: `src/scenes/epilogue_{shaft,village,cinematics,render}.py`,
     `src/world/rooms/epilogue.py`, `src/systems/homecoming.py`,
     `src/entities/npc.py` (Cemo/Jet için basit takipçi), `src/ui/credits.py`
     (jenerik `ending.py`'den taşındı), `tests/test_epilogue.py`.
   - Değişenler: `Villager` `EMERGE`/`GREET`; `village_backdrop` şafak
     (`DAWN`, `paint_bands`, güneş, han tabelası, çan iskelesi); `Line.params`
     (`{count}`); `PlayScene.companion_orders`; postfx `dawn`; ses
     `bell_village`; `main.py` SCENES `epilog-kuyu/koy/ates`; spec
     `hiddenimports`.
   - **Kararlar:** Yankı epilogda yok (vinyet de). Yoldaşa komut ve öğretici
     kartı kapalı. **Sürekli köy ambiyansı YOK** — Arda'nın "cızırtı" kuralı;
     yalnızca tek atımlık çan. Kalp balonu yalnızca B16'da kaldırdıysan.
     Köy B1'in aynısı ama **batıda 10 karoluk yol** var: B1'de ev sahnenin
     kenarındaydı, bitişteki resim portrenin altında kalıyordu. Cemo çizerken
     oyuncu resmin önüne geçemiyor (`_hold_back`). Ateş başında evler
     meydanın karşı yakasında: 2x aktörler 1x evlerle aynı zemine basınca evler
     kulübe gibi kalıyordu.
3. **Hatalar:**
   - `chapter18._end_game` "finished"i **diske yazmıyordu** (B18'de bölüm
     sonu ekranı yok, kaydı o yapıyordu). DEVAM ET oyunu bitireni son boss'a
     indiriyordu. Artık `write_save` + `ch18_clean` bayrağı.
   - Köy bacaları çatıdan ~14 px kopuk çiziliyordu (B1 dahil; gece koyu
     gökte görünmüyordu). Baca artık çatının eğimine oturuyor.
   - E hem repliği ilerletiyor hem etkileşiyor: son repliği kapatan basış
     aynı karede yeni konuşma/seslenme başlatıyordu. İki epilog sahnesinde
     `_dialogue_was_open` koruması; test onu kaldırınca kırıldığı görüldü.
   - Cemo'nun resminde Rey figürü 3x'te kafatası gibi okunuyordu (simetrik
     saç + boşluklu satır) — yeniden çizildi.

**Doğrulama:** `tests/test_epilogue.py` 14 test (zincir iki karakterle
uçtan uca **oynanarak**; kayıt diskte; "Seslen"; çan/köylüler; replikler
kayıttan; resmin önü; oyun sonrası). Paket: 59 dosyanın 58'i geçiyor, kırık
olan `test_chapter06` (yukarıda, v5'ten). `tools/reachability.py`: iki epilog
odası dahil hepsi geçilebilir. `senaryo-akisi.md` gidiş-dönüş: 612 blok,
0 fark. Kareler `build/testshots/epilog/`.

## 23–24.09.2026 — Arda'nın 8 maddelik isteği + "grafikleri geliştir"

**Kaynak değişti, exe YENİDEN ÜRETİLMEDİ** — `oyna.bat` kaynağı açar;
`dist/Legend of Rey.exe` hâlâ 19.09 sürümü.

1. **Dünya içi tuş göstergesi** (`src/ui/interact_prompt.py`). Etkileşilebilir
   her nesnenin üstünde, menzile girince beliren tuş kapağı + fiil ("E Çevir",
   "G Ses gönder"). Etiket atama tablosundan, son kullanılan cihaza göre
   (gamepad ise düğme). Sahne her kare `self.prompts.offer(...)` diyor; teklif
   edilmeyen söner. Bağlı: B3 meşale yuvası/Mor Alev/Bekçi/mangal, B4 kamp,
   B5 vana, B6 plaka emri, B7 çatlak/çark, B8/B9/B15 rezonans hedefi
   (`PlayScene.offer_resonate`), B9 fırlatma, B11 ayna, B13 kol, B16 kaldırma
   (basılı tutma çubuğu), satıcı, silah kaidesi. Ek: `ability.*` bildirimleri
   sabit "J/Shift/K" yerine `{key}` ile atanmış tuşu okuyor.
2. **Kalachev havada kalıyordu** — `update()` `Actor.update`'i eziyordu ve
   yalnız ölüyken yerçekimi uyguluyordu; flaş/dokunulmazlık sayaçları da
   işlemiyordu. Artık her dal `_fall_and_move` + `_tick_timers`.
   `tests/test_kalachev_physics.py` 14 kırık → 0.
3. **Ok/bomba ve dükkân.** Ölümde "yeniden dene" kaydı DİSKTEN okuyor (son
   yazımdan beri atılanlar zaten geri geliyordu). Oda girişindeki çanta
   (`checkpoint_bag`) hatırlanıyor, yeniden denemede `max(disk, oda girişi)`
   — arada duraklatma diske yazsa bile atılanlar geri geliyor, çoğaltma yok.
   **Mum Bekçisi `docs/bolum-03.md` 122'ye uygun olarak B7, B12, B16'da**
   tezgâh açıyor (`src/systems/merchant.py`; B7/B16 çıkış odasında, B12'deki
   mevcut bekçi). Yalnız ok/bomba, B3 fiyatı. Tezgâh açıkken oyuncu komut
   almıyor (`_update_player`), yakında uyanık düşman varsa açılmıyor/kapanıyor,
   dolu çantaya satmıyor. Her görünüşte bir mum eksik (5→4→3→2). Ortak panel
   `src/ui/shop.py` (ikon, altın, çanta 3/9, yetmeyen fiyat kırmızı+çizili,
   tuşlar atamadan); B3 de bunu kullanıyor ve alımdan sonra açık kalıyor.
   Bekçi yeniden çizildi (mor cüppe, tabak, mumlar).
4. **Alt yazılar — KARAR BEKLİYOR.** Bulgu: oyun içi diyalog `CONFIRM` bekliyor
   ve `CONFIRM` Boşluk'u da içeriyor; Boşluk aynı zamanda ZIPLA → geçmeye
   çalışan oyuncu zıplıyor. Kutu zeminin üstünü kapatıyor. Seçenekler Arda'ya
   sunuldu (otomatik ilerleme / konuşmada duraklatma / karma + balon).
5. **`docs/senaryo-akisi.md`** — bütün diyaloglar oynanış sırasıyla, her anın
   "Ne oluyor" notu, Rey/Ardo ayrımı, sonda denetim. `python
   tools/dialogue_dump.py --geri docs/senaryo-akisi.md` geri yazar (560 blok,
   gidiş-dönüş bayt bayt aynı doğrulandı). Denetimin bulduğu B4 hatası
   düzeltildi (`self.say(self._voice(...))` iskelet hatırası repliklerini
   aynı karede siliyordu).
6. **Derinlik: lav + morarma** (`cave_backdrop.depth_for`, B2=0 → B18=1).
   B7+ uzak duvardan dökülen akan lav şelaleleri (sırtın ardında parıltı),
   B9+ yarıklarda nabız atan magma damarları, derinde mor tortul katman ve
   kızıl alt sis. Renk derecelendirmesi `deep`/`deeper`/`core` (vinyet AYNI —
   karanlık artırılmadı). B13+ ortam "cinder" (yükselen kor).
7. **Silahlar** (`src/combat/weapons.py`, değerler `config.py`, YER TUTUCU):
   Fısıltı (yalnız Rey, B10 — bitirici mor ses dalgası), İz Mızrağı (yalnız
   Ardo, B10 — uzun/dar, bitiricide atılma), Zincir Orak (ikisi, B14 — 4 vuruş,
   bitirici iki yana). Kaide `src/world/weapon_shrine.py` (taşa saplı silah,
   "E Al", alınınca boş kaide). Sprite'lar `rey_whisper`, `rey_sickle`,
   `ardo_spear`, `ardo_sickle` (bütçe 33–34 ≤ 34). Hitstop 3/7 bağlayıcıya uygun.
8. **Grafik** — (a) **Mermiler hiç çizilmiyordu** (oyuncunun oku/bombası,
   Okçu'nun oku, Zindancı'nın anahtar/zinciri yalnız hata ayıklama kutusuydu):
   `Hitbox.visual` + `src/art/projectiles.py`; düşman oku tehlike rengi +
   çengel (renk körlüğü için şekil). (b) **Karo temaları + kütle içi karartma**
   (`tileset.theme_for`: zindan tuğlası / yosunlu mağara / mor bazalt+kristal /
   kor çatlaklı obsidyen; yüzeyden uzaklığa göre 0–3 kademe karartma, numpy
   ile, sürüm sayacıyla önbellekli; kırılabilir duvar hâlâ ayırt edilemez).
   (c) **Işıma** (`src/art/bloom.py`, "Efekt gücü" ayarına bağlı), (d) **sis**
   (derinliğe göre mavi→mor→kızıl), (e) **ortam kenar ışığı**
   (`src/art/rimlight.py`, B10+ mor, B14+ kor; gölge elipsi hariç).
   `radial_glow` artık önbellekli (her kare numpy ile üretiliyordu).
   Kare maliyeti ~2.9 ms (bütçe 16.7).

9. **B12 asansör kontrolü ters çevrildi** (Arda, 24.09: "basmayınca yavaş,
   basınca hızlı"). Fren artık varsayılan olarak devrede (0.45 px/kare, izler
   okunur); S/aşağı basılıyken bırakılıyor (1.15). `Rig` sınıfı ve hız
   değerleri aynı; tuşun anlamını `Chapter12Scene` çeviriyor. İpucu
   `hint.rig_fast` (yeni bayrak: eski kayıtlar da bir kez görür), giriş
   bildirimi "Kafes yavaşça iniyor. Acele edersen kaçırırsın." `gdd.md` §9 ve
   `yapi.md` mekanik 11 güncellendi. `test_chapter12.py` gerçek tuşla sınıyor.

**Doğrulama:** 58 test paketi geçti (yeniler: `test_merchant.py`,
`test_weapon_shrine.py`, `test_kalachev_physics.py`). Görseller
`build/testshots/prompts/`. `assets/REGISTRY.md` yeniden üretildi.

## 19.09.2026 — Rey ve Ardo'nun ilk karşılaşması uzatıldı

- B6 girişindeki kurtarış korunuyor; konuşma her karakter seçeneğinde
  3 replikten 12'ye çıktı. Cemo'nun izi, Ardo'nun kapalı cevabı ve
  beraber yürüme kararı eklendi. Arada bakışma, Ardo yakın planı ve
  birlikte hareket ederek kapanış var. Replikler oyuncunun onayını bekler.
- Konuşmalı paneller artık `dataclasses.replace` ile hazırlanıyor;
  yakın plan, geçiş ve hareket bilgileri diyalog eklenirken korunuyor.
- B8 Ateş Başı'ndaki rezonans kartı daha açık: `[G] ses gönder — kristali kır`
  (gerçek tuş ataması gösterilir). Kullanıcı ateş başındaki ipucunu belirsiz
  buldu; ayrıntılı görsel tarifi henüz gelmediğinden bu değişiklik B8 kartıyla sınırlı.
- `docs/diyaloglar.md` güncellendi: 406 metin. Yalnız Türkçe okuma kopyası
  `docs/tum-diyaloglar-tr.md`; karakter seçenekleri ve yazıtlar da dahil.
- `test_chapter06.py`, `test_lang.py`, `test_hints.py`, `test_staging.py` geçti.
  İki karakter ve iki dilde gerçek sinematik akışı çizdirildi, tüm replikler
  görülerek Kalachev sahnesine ve ardından oyuna dönüş doğrulandı.
  Görüntüler: `build/testshots/first_meeting_*.png`.
- Exe yeniden üretildi (85.396.042 bayt). Yeni diyalog anahtarları ve iki
  dil dosyası paket içinde doğrulandı; B6 geçici kayıtla, depo dışından
  altı saniye açık kaldı. Rapor: `build/verification/first-meeting-release.json`.

## 19.09.2026 — Efe'nin ilk konuşması ve görsel okunabilirlik

- **B5 Efe sinematiği:** Su yükselmişken ve oyuncu yakınken açılır.
  İki kıyı, yaklaşma, yüz yakın planı, Rey/Ardo için ayrı altışar replik,
  ardından mevcut gerçek sürü dövüşü. TR/EN karşılıklar eklendi.
  Konuşma sırasında su/fizik/düşmanlar durur; tamamlanınca
  `ch05_kalachev_intro_seen` kaydedilir. Eski kayıtta görülmemişse oynar;
  yarıda çıkılırsa sonraki girişte yeniden başlar. B6'daki isim tanıtımı korunur.
- **Menü:** Katmanlı taş kemerler, oyma kaide, zemin yansıması, büyük
  piksel başlık, seçili satır çerçevesi ve 18 bölümlük kayıt göstergesi.
  Final menüsü artık gerçek `flags['finished']` bilgisini okur.
- **Ortak grafik:** 18 bölümün taşları daha sakin yüzey dokusu ve açık
  yan/alt kenar gölgeleri kullanır. Gizli kırılabilir duvar aynı görünür.
  16 bölümün mağara fonuna dünyaya bağlı dikey parallax ve taş nişleri
  eklendi. Su, hafif yansıma/derinlik katmanı kullanır; yüzeyler önbelleklidir.
- **Karanlık geri bildirimi:** Arda bütün karanlık bölümleri belirtti.
  Işıksız siluet görünürlüğü 0.08 → 0.36, ışık iç çekirdeği daha okunur;
  genel yeraltı tint/vinyeti hafifletildi. B3 boss karanlık dalgasında
  tamamen siyah ekran yerine %24 görünürlük var. Işıkların mekanik
  yarıçapları, gölge düşmanı kuralları ve Mor Alev sinematiği değişmedi.
- **B7 Ardo:** Etkileşim tuşunu gösteren kalıcı `Rey'i dar geçitten gönder`
  ipucu; yeniden atanmış tuş/gamepad etiketi de doğru. Rey gönderilince
  kapanır. Ek hata düzeltmesi: geçiş sinematiği gönderilmiş Rey'i geri çağırmaz.
- **Rezonans/ayna/asansör:** Yüzeyleri belirgin kristal, metal mandal,
  bronz çan, ortak üç halkalı ses darbesi; kesintisiz ayna ışınları ve
  cam/metal ayrımı; kafeste raylar, zincir halkaları, dönen makaralar,
  ahşap döşeme, korkuluk ve frene tepki veren kol.
- **Doğrulama:** Mevcut 54 test betiği geçti; yeni
  `test_visual_readability.py` de geçti (toplam 55). Yeni B5 akışı dört
  karakter/dil birleşiminde oynatılıp çizildi. Loglar
  `build/verification/2026-09-19/`; hedef sahne görüntüleri
  `build/testshots/focus_graphics/`, menü görüntüleri
  `build/testshots/menu_polish_*.png`. Hepsi geçici kayıt dizininde çalıştı.
  `docs/diyaloglar.md` 394 replik içerir. `docs/emre-efe-diyaloglari.md`,
  Emre/Efe karşılaşmalarını ve ilgili yorumları oyun sırasıyla toplar
  (90 replik, Rey/Ardo seçenekleri ve yeni B5 dahil).
- **Yeni exe:** `dist/Legend of Rey.exe` 19 Eylül'de yeniden üretildi
  (85.393.453 bayt). Önceki sürüm `build/release-backup/Legend of Rey.before-2026-09-19.exe`.
  İç arşivde yeni çizim/sahne modülleri doğrulandı; 10 WAV, 9 MP3, 5 portre
  ve iki dil dosyası kaynaklarla bayt bayt eşit. Menü ve B3/B5/B7/B9/B11/B12/B13,
  kaynak klasörü dışından geçici kayıtla altışar saniye açık kaldı.
  293 Python dosyasının sözdizimi geçerli. 18 bölüm iki karakterle
  çizdirildi; görüntüler `build/testshots/graphics_review/` altında.
  Paket doğrulaması `build/verification/2026-09-19/release.json` dosyasında.

Kalan görsel değerlendirme: Oyuncunun kendi ekranında uzun oynanışla
karanlık/ışık dengesini hissetmesi; otomatik sahne çizimi bunu ölçemez.

## 18.09.2026 — Oynanış geri bildirimi ve ses ithali

- **Kalachev'in duvar sorunu yeniden üretildi ve düzeltildi.** Görseldeki
  Zindancı savaşı kodda B13'tür; B11 Ayna Salonu'nda boss/Kalachev yok.
  Önceki ölüm/DEVAM ET düzeltmesi altı arenada zaten çalışıyordu.
  Eksik yol ilk girişti: kapı kapanınca Kalachev oyuncunun 34 piksel
  arkasında, mühür dışında doğuyordu. `PlayScene.summon_kalachev` artık
  mühürlü arenada bütün gövdeyi iç tarafa yerleştiriyor. Rey/Ardo ve iki
  bakış yönü gerçek fizikle test edildi; mevcut final ayrılığı korunuyor.
- **Kayıt → menü → DEVAM ET doğrulandı.** `test_save_resume.py` B2/B11/B13,
  iki karakter, tek/çift dolu yuva ile 18 gerçek menü rotasını yürütüyor;
  bölüm, oda, altın, ekipman, yetenek ve diğer yuva korunuyor. Ek düzeltme:
  başarısız yazmada sahte başarı bildirimi/menüye çıkış yok; bozuk ana
  kayıt sağlam yedeği ezmiyor. Testler geçici `LORE_SAVE_DIR` kullanıyor.
- **10 gerçek WAV bağlandı.** `assets/audio/sfx/` özgün dosya adlarını
  taşır. `recordings.py` kaçınma, kusursuz kaçınma, hafif isabet (3),
  öldürücü isabet (2), ağır savuruş (3) eşlemesini tutar. 48 kHz stereo
  24-bit dosyalar SDL ile açılır; perde varyantları ve Yankı filtresi
  açılışta hazırlanır. Eksik/bozuk dosyada sentez yedeği var. Orijinaller
  değişmedi. `test_recordings.py` gerçek örnek verisini de doğruluyor.
- **Kalachev metinleri TR/EN yenilendi.** B6/B10/B13/B18 karşılaşmalarında
  artık kendi kısa karşılıklarını söylüyor. Rey'e mesafeli; Ardo'yla eski
  dostluk, yaralanma ve final arasında devam eden bir konuşma var.
  Bu tarihte B5/B15 sessizdi; B5, 19 Eylül isteğiyle yukarıdaki gibi genişletildi.
- **Jet B4/B9/B15 çıkışlarında tekrar görünüyor.** `jet_cinematics.py`:
  geliş, konuşma, mevcut portresiyle yakın plan, ayrılış. Bölümün bulmacası
  bittikten sonra oynar. Görüldü bayrağı tamamlanınca kayda yazılır;
  yeniden yükleme ve bölüm tekrarında yinelenmez. Rey/Ardo ve TR/EN
  akışları `test_story_returns.py` ile oynatılıp çizildi.
- **Doğrulama:** 54 test betiği geçti. İlk tam koşudaki B4/B9 testleri yeni
  çıkış sahnesini tamamlayacak şekilde güncellendi; taşan bir İngilizce
  replik kısaltıldı ve ilgili testler yeniden geçti. Loglar
  `build/verification/`, görseller `build/testshots/` altında.
- **Belgeler:** `docs/diyaloglar.md` yeniden üretildi (382 replik);
  `tools/registry.py` artık gerçek ses eşlemesini de kaydediyor.
  `assets/audio/sfx/OKU.md` dosya yerleşimini açıklar.

Kullanım: `oyna.bat` kaynak sürümü; kökteki mevcut kısayol
`dist/Legend of Rey.exe` dosyasını açar. Eski 10 Eylül exe'sinin yedeği
`build/release-backup/Legend of Rey.before-2026-09-18.exe` altında.
Yeni exe 18 Eylül'de üretildi (85.375.461 bayt). İç arşivinde 10 WAV,
9 MP3, 5 portre ve yeni sahne/ses modülleri doğrulandı; WAV içerikleri
kaynaklarla bayt bayt eşit. Kaynak klasörü dışından ve geçici kayıtla
menü/B13/B15 ayrı ayrı 6 saniye çalıştırıldı; erken kapanma görülmedi.
288 güncel Python dosyası sözdizimi taramasından geçti.

Kalan insan değerlendirmesi: yeni seslerin müzikle dengesi ve üç Jet
karşılaşmasının baştan sona oynanıştaki ritmi. Otomatik testler dört
saatlik insan oynanışının yerine geçmez.

> `GOREVLER.md` **silindi** (23.08.2026, Arda'nın isteği: "bir devir.md
> olsun diğerlerini sil kafa karıştırmasın"). İçindeki canlı bilgi bu
> dosyaya taşındı; eski hâli git geçmişinde duruyor.

---

## 0. SIRADA NE VAR — **YENİ OTURUM ÖNCE BURAYI OKU**

**50 test paketi yeşil.** 209 `src` modülünün 209'u import ediliyor.

> **Testler `unittest` sınıfı DEĞİL, bağımsız betik.** Koşma biçimi:
> ```
> for f in tests/test_*.py; do .venv/Scripts/python.exe "$f"; done
> ```
> `python -m unittest discover` **çalışmaz** — yükleyici `TestCase`
> bulamadığı için 27 modülü "hata" sayar. Bu bir arıza değil,
> konvansiyon. `pytest` de kurulu değil.

**Kalan işin tamamı aşağıda, dört grupta.** A grubu müziğin bulunduğu
bilgisayarda yapılmak *zorunda*; B–D her yerde yapılabilir.

---

### 0.1 ⚠ A GRUBU — YALNIZCA MÜZİĞİN OLDUĞU BİLGİSAYARDA

Sebep: `assets/audio/music/` **bu depoda yok** (`.gitignore:175`,
~53 MB MP3). Klasörün kendisi de yok. Paket onsuz çıkamaz.

**A1 — Müzikleri yerine koy.** `assets/audio/music/` klasörünü aç ve
dokuz dosyayı bırak. `src/audio/music.py:64 :: TRACKS` tam olarak bu
adları arıyor — adlar birebir eşleşmeli:

```
Azula.mp3          menu          Iron and Bone.mp3   boss
Fade.mp3           explore       Rey.mp3             echo
Mai.mp3            combat        Ardo.mp3            companion
Fuze.mp3           miniboss      Loki.mp3            sad
                                 Raze.mp3            emotional
```

**A2 — ✅ BİTTİ (09.09.2026, `7384470`).** `.spec` portreleri artık
**tek tek saymıyor** — `assets/portraits/*.png` glob'u alıyor.

Sorun doğrulandı ve Kalachev tarafı rapor edilenden bir tık kötüydü:

| | Ne olurdu |
|---|---|
| Jet | `staging._draw_closeup` prosedürele düşer — çizim kaybolur, sahne oynamaya devam eder |
| Kalachev | prosedürel bir spec'i **yok** (`PORTRAITS` üçü tutuyor), `portrait()` `None` döner ve `chapter04_render.py:381` paneli **hiç çizmeden** geri döner — B4'ün Kalachev açığı paketlenmiş oyunda görünmezdi |

*Eski notun "glob yapma" uyarısı haklıydı ama dar kapsamlıydı:* itiraz
`('assets/portraits', 'assets/portraits')`'e, yani **klasörü toptan**
almaya. `*.png` glob'u özyinelemeli değil, `kaynak/` yine dışarıda —
`test_build.py` bunu ayrıca ölçüyor ve yeşil.

`test_build.py`'ye iki ölçüm eklendi (çizilmiş her portre pakete
giriyor mu; adıyla istenen her portrenin karşılığı var mı) ve
**kanıtlandı**: spec eski hâline döndürülünce `DISARIDA: jet,
kalachev` diye kırılıyor.

**A1 — ✅ BU MAKİNEDE (10.09.2026).** Dokuz MP3 `assets/audio/music/`
içinde, adları `music.TRACKS` ile birebir (programla sayıldı: 0 eksik,
0 fazla). Müzik git'ten geçmiyor (`.gitignore:175`) — paketlenmiş oyunu
üretebilen tek makine bu.

**A3 — ✅ Derlendi ve ÇIKTI denetlendi (10.09.2026).** Eski not
haklıydı: `test_build.py` spec'i okur, çıktıyı değil. Bu yüzden exe'nin
kendi arşivi listelendi
(`python -m PyInstaller.utils.cliutils.archive_viewer --list`):

* **9 MP3'ün 9'u** içinde
* **5 portrenin 5'i** içinde — `jet.png` ve `kalachev.png` dahil (A2)

Paketlenmiş exe `LORE_SAVE_DIR` geçici bir dizine alınarak 40 saniye
çalıştırıldı: **çökmedi**, iz yok, gerçek kayda dokunmadı. ⚠ Exe'yi
test için çalıştırırken `LORE_SAVE_DIR` verilmezse ilk açılış senin
`save.json`'unu `save1.json`'a taşır (B grubunun göçü) — bu tasarım,
ama bir *deneme* çalıştırmasında istenmez.

Hâlâ gözle bakılması gereken: B1'de Jet'in yakın çekimi. Arşivde dosya
var; ekranda elle çizilmiş olanın göründüğünü **oynayan** doğrular.

**A4 — ✅ Zaten tek exe.** Spec'te `COLLECT` yok; `EXE(...)` binary'leri
ve verileri içine alıyor, yani `onefile`. `dist/Legend of Rey.exe`
(~84 MB) taşınabilir sürümün kendisi.

**A5 — ⬜ Inno Setup kurulum dosyası — Arda'nın kararıyla SONRAYA.**
Depoda hiç `.iss` yok, bu makinede `ISCC.exe` kurulu değil. Gerekenler:
`icon.ico` (kökte, 67 KB), `OKU-BENI.txt`, sürüm numarası, başlat menüsü
kısayolu, kaldırma. Kayıt dizini `%APPDATA%\LegendOfRey` — **kaldırma
onu silmemeli**, oyuncunun ilerlemesi orada.

> `dist/` ve `dist-yeni/` `.gitignore`'da (`441d9d6`: oyun açıkken exe
> kilitli kalıyor). Derleme çıktısı commit edilmez.

---

### 0.2 ✅ B GRUBU — 2 SAVE SLOTU — BİTTİ (09.09.2026)

`save1.json` · `save1.bak.json` · `save2.json` · `save2.bak.json`.
Dizin **değişmedi** — `LORE_SAVE_DIR` 49 test paketinin izolasyonunu
taşıyor, slot dosya adına girdi.

**Çağıranların hiçbiri değişmedi.** `read_save()` / `write_save()` /
`has_save()` imzaları duruyor; aktif slot modül düzeyinde
(`save.active_slot()`), menü seçiyor. Alternatifi — kırk küsur çağrı
yerine `slot` parametresi eklemek — "her yeni çağrı bir satır eklesin"
demekti ve biri unutulunca oyun sessizce yanlış yuvaya yazardı.

**Eski `save.json` kaybolmuyor.** `migrate_legacy()` ilk okumada onu
1. yuvaya taşıyor; 1. yuva doluysa **hiçbir şey yapmıyor**. Arda'nın
gerçek kaydının bir kopyası üzerinde denendi: bölüm, karakter,
yetenekler yerinde, asıl dosyaya dokunulmadı.

Yeni ekran: `src/ui/slot_select.py` — iki kart yan yana, her kartta
bölüm/süre/altın/karakter.

    DEVAM ET   tek yuva doluysa  -> ekran AÇILMAZ, doğrudan girer
               ikisi de doluysa  -> ekran açılır
    YENİ OYUN  her zaman         -> ekran açılır

Birincisi `CLAUDE.md` §9'un *"oyuncu enter'a basıp devam edebilmeli —
düşünmeden"* kuralı; tek kayıtlı oyuncuya seçim ekranı göstermek onu
bozardı.

Üzerine yazma onayı **ana menüden yuva ekranına taşındı** (iki yerde
iki diyalog bir gün ayrışırdı); varsayılan seçim hâlâ **İPTAL** ve
`tests/test_slots.py` bunu ölçüyor — iptal edince kaydın gerçekten
silinmediğini de.

`tests/test_slots.py` (yeni, 6 test) dört şeyi ölçüyor: yuvalar
birbirini görmüyor, eski kayıt göç ediyor, göç dolu yuvanın üzerine
yazmıyor, DEVAM ET tek kayıtta ekran açmıyor.

---

### 0.3 ✅ C GRUBU — KORKU KATMANI FAZ 5 ve 6 — BİTTİ (10.09.2026)

`docs/korku.md` §6'nın **beş anının beşi** yerinde:

| # | Bölüm | Ne | Nerede |
|---|---|---|---|
| 1 | B3 | Meşaleyi bırakınca ışığın kenarında bir şekil yürür, söner | `chapter03.py` `EdgeShape`, `_edge_shock` |
| 2 | B11 | Duvar aynasındaki yansıman **bir kez geç** döner | `chapter11.py` `_update_reflection` |
| 3 | B13 | Cemo taşınırken kenarda İzleyen — **Cemo ona bakar** | `chapter13_cinematics.py` `WATCHER_CUES` |
| ★ | B14 | Jumpscare | `systems/jumpscare.py` |
| 4 | B18 | Cemo'nun sesi ilk duyulduğunda — **sessizlik** | `chapter18.py` `_voice_shock` |

**Kapı tek yerde:** `PlayScene.try_shock(name)` iki şeyi birden soruyor —
bir kez mi (§3 kural 2) ve Katman 3 açık mı (§8). Dört bölüme ayrı ayrı
yazılsaydı biri unutulurdu ve "korku kapalı" diyen oyuncu bir bölümde
irkilirdi. (B13 bir sinematik, `PlayScene` değil; o `horror.shock`'u
doğrudan soruyor ve atlanamaz sinematik zaten bölüm başına bir kez oynuyor.)

Dördü de **ses çıkarmıyor** (§3 kural 3): B3 ve B18 müziği kısıyor —
korkutan şey beklenen sesin gelmemesi — ve kısma kendini geri alıyor.
Hiçbiri kontrolü almıyor (kural 1).

Üç karar ölçüme dayanıyor:

* **B3'ün şekli ilk sürümde ekran dışında kaldı** — duvar dibinde
  bırakılan meşalede "arka" taş ya da kamera dışıydı. B5'in ilk
  görüşüyle aynı sınıf hata. Artık `_shock_side()` önce arkayı, sonra
  önü deniyor; ikisi de kapalıysa şok hiç olmuyor.
* **B11'in "bir kare"si bir SANAT karesi** — 8 oyun karesi. Tek oyun
  karesi 16 ms ve algı eşiğinin altında; şok hiç olmamış olurdu.
  Yalnızca **yüz** gecikiyor, konum ve yürüyüş eşit — bütün yansıma
  geriden gelseydi B14'ün Yankılayan'ı gibi okunurdu.
* **B11'in aynası yeni** — ışın aynaları 16 piksellik bulmaca parçası,
  yansıma taşıyamaz. Öğrenme odasında (sütun 36-38), çünkü oyuncu ayna
  çevirmek için orada ileri geri yürüyor, yani dönüyor.

`tests/test_shocks.py` (yeni, 29 kontrol): her şok oluyor, görünür
yerde oluyor, bir kez oluyor, korku kapalıyken olmuyor.

**Faz 6 — diyaloglar:** `docs/diyaloglar.md` artık **337 repliğin
hepsini** taşıyor (v3'te `tools/dialogue_dump.py` B6'dan 18'e çıkarıldı,
konuşmacı adları çözüldü). Arda'nın isteği — *"diyalogların hepsini
bitirdikten sonra bana ilet"* — bu dosyanın kendisi. Düzenleyip
`python tools/dialogue_dump.py --geri` ile oyuna geri yazılıyor
(gidiş-dönüş kayıpsız, ölçüldü).

---

### 0.4 D GRUBU — KÜÇÜK İŞLER

| İş | Not |
|---|---|
| ~~**`tests/test_kalachev.py` satır bozulması**~~ ✅ `2bf1829` | Her satırın arasına boş satır girmiş: 578 satır, olması gereken 345. `9f04c9f` commit'inde (öteki bilgisayar) oldu — **merge yapmadı**. Test geçiyor, kozmetik; ama dosya okunmaz ve her diff'i şişiriyor. Repodaki tek bozuk dosya: 264 `.py` ve tüm `docs/` tarandı, temizler |
| **Baştan sona oynanış testi** | **Kalan en değerli iş.** Sistemler doğru, testler yeşil — ama dört saatlik akışın *ritmi* ölçülmez |
| **B9 freski** | Çan ipucu eklendi, **sıranın** okunabildiği doğrulanmadı. Arda oynayıp söyleyecek |
| ~~**İzleyen'in göz rengi**~~ ✅ | Göz `arcane` zincirinin 3. adımıyla çiziliyordu — o `white_flash`, yani beyaz (palet içi; "palet dışı" ilk ölçümde yanlış okunmuştu). `CharSpec.eye_step` eklendi, İzleyen'e 2 = `violet_bright` verildi. `arcane`'i paylaşan öteki sprite'lar değişmedi |
| **Ok/bomba sprite'ı** | Prosedürel çiziliyor, elle çizilmiş değil. Görev 9'un sanat geçişine bırakıldı |
| **`/code-review ultra`** | 17+ commit derin incelemeden geçmedi. **Arda tetiklemeli** — Claude kendisi başlatamaz |
| **Tam ekran ikinci monitörde** | §9 madde 9. **Bizim hatamız değil:** pygame-ce 2.5.8 pencerenin hangi ekranda olduğunu sormanın yolunu vermiyor (iki yol da ölçüldü). Kütüphane açarsa `window_origin()` tek noktadan düzelir |

---

### 0.5 Bu hatta eklenen sistemler — nerede oldukları

```
src/systems/horror.py        korku katmanı kapısı + fotosensitivite
src/systems/breath.py        nefes (üç tetikleyici)
src/systems/lies.py          yalan defteri
src/systems/phantom.py       Yankı Görüşü'nün yalanı
src/systems/false_silence.py yanlış sessizlik
src/systems/jumpscare.py     B14'ün tek jumpscare'i (korku.md §6.1)
src/systems/consumables.py   ok ve bomba
src/entities/watcher.py      İzleyen (düşman DEĞİL)
src/entities/ghost.py        ölüm hayaleti
src/entities/kalachev.py     Kalachev (Companion DEĞİL)
src/ui/mechanic_card.py      mekanik tanıtım kartı
src/core/display.py          monitör yerleşimi (ctypes)
src/scenes/chapter01_cinematics.py   Jet'in kılıç sahnesi
docs/korku.md  docs/kalachev.md      onaylı tasarım belgeleri
```

### 0.6 ⚠ EN PAHALI ŞEY — TEKRARLAMA

**Test paketi oyuncunun gerçek kaydını siliyordu.** Sahneler
`read_save()` ile Arda'nın kaydını yüklüyor, `_sync_abilities()` gibi
yerler geri yazıyordu — yani `python tests/test_chapter01.py`
çalıştırmak oynanan oyunu bozuyordu. Arda'nın 55 altını ve seçtiği
balta böyle kayboldu; yedek dosyası da aynı koşuda üzerine yazıldığı
için kurtarılamadı.

Artık `save.py` `LORE_SAVE_DIR` ortam değişkenini okuyor ve **48 test
paketinin hepsi** başlangıçta geçici bir klasöre geçiyor. Yeni bir test
dosyası açarken o bloğu **`src` import edilmeden önce** kopyalamayı
unutma — yoksa aynı şey tekrar olur.

**11.12.2026'da aynı şey `tools/` yoluyla tekrarlandı:** `shot.py`,
`measure_jump.py` ve `panel_list.py` ortam değişkenini ayarlamıyordu ve
B11 kaydını B3'e çekti (geri alındı). Bu blok **araçlar için de**
zorunlu.

**Doğrulama:** tam süiti çalıştır, `%APPDATA%\LegendOfRey\save.json`'ın
SHA256'sı önce ve sonra aynı olmalı. 09.09.2026'da doğrulandı: iki
hash de değişmedi.
---

## 1. OYUN NE

Pygame ile yapılan, yandan görünümlü aksiyon-RPG. Kafasının içindeki
sesler yüzünden lanetli sayılan **Rey**, kaçırılan kardeşi **Cemo**'yu
kurtarmak için zindana iner — ve o sesler ona yardım ederken, aslında onu
çağırıyordur.

**18 bölüm · ~4 saat · 2 oynanabilir karakter (Rey, Ardo) · PC (klavye +
gamepad) · mobil DEĞİL.**

Tasarım paketi `docs/` altında ve **bağlayıcı**: `gdd.md` (ana belge),
`dovus-sistemi.md` (kare değerleri), `yapi.md` (18 bölümün akışı),
`bolum-02.md` / `bolum-03.md` (oda oda tasarım), `menu-ui.md`,
`asset-plani.md`, `derinlestirme.md`, `ekonomi-uretim.md`,
`asset-listesi.md`, `asset-boru-hatti.md`.

---

## 2. NEREDE DURUYORUZ

**63.968 satır Python. 42 test paketi de yeşil — 108 saniyede.**
(02.09.2026'da ölçüldü.)

Oynanabilir akış:
`intro → menü → karakter seçimi → dikey yolculuk → **B1 Köy** → **B2 İlk
İniş** → **B3 Meşale Mahzeni** → **B4 Kayıt Odası** → **B5 Sular** →
**B6 ARDO** → **B7 Dar Geçit** → **B8 Ateş Başı** → **B9 Can Kulesi** →
**B10 Ayrılık** → **B11 Ayna Salonu** → **B12 Mektup** → **B13 Cemo** →
**B14 Yankı'nın Kaynağı** → **B15 Sessizlik** → **B16 Sırt Sırta** →
**B17 İkili Kule** → **B18 Son** → **Şafak + jenerik** → ana menü`

## ★ OYUN BAŞTAN SONA OYNANABİLİR (02.09.2026)

**18 bölümün 18'i bitti.** Zincir kesintisiz: B1→B2→…→B18→kapanış.
Dört büyük boss'un dördü de yerinde. Artık "henüz yok" diye biten bir
uç kalmadı — B18'in sonu ana menüye dönüyor çünkü **oyun bitiyor.**

**Katman 1 (Çürüyenler, B1–B6) ve Katman 2 (Lanetli Muhafızlar, B7–B13)
tamamlandı; Katman 3 (Yankı'nın Çocukları, B14–B18) başladı.**

### Açılış artık 0,4 saniye (30.08.2026)

Arda oyunun geç açıldığını söyledi. Ölçüldü: `pygame.joystick.init()` bu
makinede **40,30 saniye** sürüyor ve sıfır kol buluyor (NGENUITY/HyperX
kaynaklı bir sürücü sorunu, kodla ilgisi yok). Yedi SDL ipucu denendi,
etkisiz; ayrı iş parçacığına almak imkânsız (ölçüldü: ana iş parçacığı 40
saniyede **tek döngü turu** attı, GIL bırakılmıyor).

Çözüm tasarımsal ve Arda **B seçeneğini** seçti: kol desteği bir **ayar**,
varsayılanı kapalı. `Game.__init__` artık `pygame.init()` çağırmıyor
(`display.init()` + `font.init()`). Kolu olan oyuncu ayarı bir kez açıyor.
`tests/test_settings.py` varsayılanın kapalı kalmasını koruyor.

Aynı düzeltme test paketini de kurtardı: 21 paket `pygame.init()` çağırıp
o 40 saniyeyi ayrı ayrı ödüyordu. **14+ dakika → 97 saniye.** Bu arada
`test_combat` sessizce kırık çıktı (ortasında `pygame.quit()` vardı) —
kırıklığı 14 dakikanın arkasında görünmüyordu.

### Görev listesi (eski `GOREVLER.md`'den)

| # | Görev | Durum |
|---|---|---|
| 0 | Temel kurulum (palet, font, döngü, boru hattı) | ✅ |
| 1 | Dövüş çekirdeği (zincir, hitstop, kaçınma, kill cancel) | ✅ |
| 2 | Düşman AI (3 tip, saldırı hakkı, ritim imzaları) | ✅ |
| 3 | Yankı sistemi (3 kademe, yalan, pusula, kırılabilir duvar) | ✅ |
| 4 | Bölüm 2 — dikey dilim (8 oda, gizli oda, mini-boss) | ✅ |
| 5 | **Ara değerlendirme** | ⬜ **Arda'nın işi, Claude'a verilmez** |
| 6 | Menü ve UI | ✅ (sıra dışı yapıldı, Arda istedi) |
| 7 | Menü sahnesi cilası (mor alev, intro, dikey yolculuk) | ✅ |
| 8 | Bölüm 3 — Meşale Mahzeni | ✅ |
| 9 | Sanat geçişi | 🟡 sprite + tileset + post-fx var; 9-slice yok |
| 10 | Ses | 🟡 öncelik 1 seti sentezle var; müzik ve öncelik 2-3 yok |
| 11 | Değerlendirme (karar, kod değil) | ⬜ **Arda'nın işi** |
| 12 | Bölüm 4 — Kayıt Odası + **yetenek ağacı** | ✅ (29.08.2026) |
| 13 | Bölüm 5 — Sular + **su seviyesi mekaniği** | ✅ (29.08.2026) |
| 14 | **Kalkanlı** — Katman 2'nin ilk AI'ı | ✅ (29.08.2026) |
| 15 | **Bölüm 2 silah seçimi** (Hançer/Balta) | ✅ (29.08.2026) |
| 16 | **Kontrol noktası** — ölünce odanın başından devam | ✅ (29.08.2026) |
| 17 | **İz Sürme** — Ardo'nun karşı mekaniği | ✅ (29.08.2026) |
| 18 | **Portre sistemi + sprite oranları** | ✅ (29.08.2026) |
| 19 | **Bölüm 6 — ARDO** (yoldaş, plakalar, BOSS 1) | ✅ (29.08.2026) |
| 20 | **Oyun kolu ayarı** — açılış 40,7 sn → 0,4 sn | ✅ (30.08.2026) |
| 21 | **Sinematik sahneleme katmanı** (`staging.py`) | ✅ (30.08.2026) |
| 22 | **Bölüm 7 — Dar Geçit** (girth, çark, **el**) | ✅ (30.08.2026) |

**Bölüm 4 "Kayıt Odası"** (`docs/yapi.md` B4): yetenek ağacı sistemi
(`src/systems/skilltree.py` — 3 dal × 4 düğüm) + ağaç ekranı
(`src/ui/skill_tree.py`) + üç oda + günlük parçaları. Ağacın beş
toplayıcısı (`damage_scale`, `defence_scale`, `echo_sight_scale`,
`max_health_bonus`, `chain_window_bonus` …) gerçekten **bağlı** — bir
ara sürümde hesaplanıp hiçbir yerde okunmuyordu. Savunma çarpanı Yankı
cezasından **sonra** uygulanıyor: taş dalının işi tam olarak o cezayı
yumuşatmak.

**Bölüm 5 "Sular"** (`docs/yapi.md` B5): su tek bir **yatay düzlem**
(`src/world/water.py`), tile başına su yok — vana bir sayıyı değiştiriyor.
Kaldırma kuvveti `Body.gravity_scale` üzerinden, yani sudan çıkan gövde
**kendiliğinden** eski davranışına dönüyor. Batma bir **oran** (0..1),
eşik değil; eşik olsaydı su yüzeyinde gövde her karede girip çıkıp
titrerdi. Bulmaca dört adım, atlanamaz: alt geçidi şamandıralı bir savak
kapatıyor, yani ikinci vanaya çıkmak **zorunlu** (Bölüm 2/3'te boss
atlanabiliyordu — o ders `keydoor.py`'ye yazılmıştı, burada kilit
tasarıma gömülü).

### Grafik + anlatım geçişi — **YEDİ FAZ DA TAMAM (29.08.2026)**

Arda'nın 23.08.2026 isteği: *"grafikleri elinden geldiğince biraz daha
güzelleştir ve hikaye sunumları ile ara sinematikleri geliştir."*
Yedi faza bölündü:

| Faz | İş | Durum |
|---|---|---|
| **A** | Anlatım altyapısı (`story.py` panel sistemi, bölüm kartı, sinematikte diyalog) | ✅ |
| **B** | Bölüm 1 prologu — kolyenin verilişi | ✅ |
| **C** | Atmosfer + ışık (post-fx vinyet/tint, toz/zerre katmanı) | ✅ |
| **D** | Çevre ve dekor (köy, köylüler, gökyüzü katmanları) | ✅ |
| **E** | Karakter sprite'ları (silah izi, ikincil hareket, geçiş kareleri) | ✅ |
| **F** | HUD ve arayüz | ✅ bölmeli can çubuğu + hayalet, jeton solması, Yankı göstergeleri mor |
| **G** | Bölüm 2/3 anlatımı | ✅ B2 iniş sahnesi (`story.py`) · B3'e dört anlatım anı · Yankı/Ardo ayrımı üç bölümde de |

**Işık sistemi hakkında bir düzeltme (24.08.2026):** Bu belge bir ara
"ışık sistemi yalnızca Bölüm 3'e bağlı, B1/B2'ye de bağlanmalı" diyordu —
**yanlıştı.** `lighting.render` bir *tam karanlık maskesi*; Bölüm 3'ün
mekaniği ("Meşale Mahzeni") tam olarak o. Bölüm 1/2'ye takmak onları
oynanamaz yapardı. İkisinin de zaten meşale/yarık parıltısı (`radial_glow`)
var ve doğru görsel o. Işık huzmesi denendi, üç tur sonra kaldırıldı —
gerekçe `src/art/ambience.py` başında yazılı.

---

## 3. ARDA'NIN KARARLARI — PAKETE ÜSTÜN

Bunlar `CLAUDE.md` ve `docs/`'taki kuralları **bilinçli olarak** geçersiz
kılar. Kendiliğinden geri alma.

1. **Tam yetki (22.08.2026, tekrarlandı 23.08.2026).** Onay beklemeden
   ilerle, görevden göreve kendiliğinden geç. `CLAUDE.md` §13'ün "dur,
   sıradaki göreve kendiliğinden geçme" kuralını geçersiz kılar. Yine de:
   her iş sonunda **test kanıtı göster** ve **bu dosyayı güncelle**.

2. **400 satır sınırı kaldırıldı (23.08.2026).** `CLAUDE.md` §11 "400
   satırı geçen dosya bölünür" diyordu; Arda izin verdi. Bölmek yine de
   iyi bir refleks — `chapter01.py` üçe bölününce gerçekten okunaklı oldu
   — ama artık **zorunlu değil**.

3. **Palet 32 → 37 renk (23.08.2026).** Beş yeşil eklendi. Gerekçe ve
   ölçüm §5'te. `CLAUDE.md` §6'nın "32 renk sabit" ifadesi bu kadarıyla
   güncellendi; **palet dışı renk hâlâ yasak**, yeni renk için yine sor.

4. **numpy runtime bağımlılığı onaylandı.** Üçüncü bir kütüphane hâlâ
   izne tabi.

5. **Oyun artık diyalogsuz değil (22.08.2026).** `docs/gdd.md` §2'yi
   geçersiz kılar. **Sinematiklerde de konuşma var** (23.08.2026 kararı).
   Yankı'nın **kutusu yok** — kafadaki ses çerçeveli kutuya konmaz.

6. **Sprite'lar baştan açık.** Paket "Görev 1-4 boyunca kutularla oyna"
   diyordu. Yerine `F4` üç kip arasında geziyor: sprite → siluet → kutu.

7. **Karakter kanonu:**

   | Karakter | Cinsiyet | Görünüm |
   |---|---|---|
   | **Rey** | kadın (she) | Esmer, uzun düz koyu kahve saç, mavi savaş elbisesi, kırmızı pelerin, sağ köprücük altında geyik dövmesi |
   | **Ardo** | erkek (he) | İri savaşçı, geniş omuz, **koyu kısa saç**, gri kürk omuzluk, koyu zırh, büyük kılıç. Kukulete YOK. |
   | **Cemo** | erkek — Rey'in küçük kardeşi | Esmer, kıvırcık saç, çocuk oranları |
   | **Kalachev** (Efe) | erkek | **17.12.2026, Arda: *"joker gibi, renkli biri"*, sonra *"bu kadar da olmasın biraz daha normalleştir"*.** Yüz portredeki gibi (geriye taranmış kısa koyu saç, keçi sakalı, yanakta yara izi, küpe), muzip geniş gülüş; **kızıl** uzun palto (ince altın şerit, pirinç düğme), desensiz koyu kömür yelek, kırık beyaz gömlek, tek renk altın-turuncu atkı (tarifte soluk altın; palette ara ton yok). Yama, arlequin deseni, çizgili atkı, oyun kartı, mor/camgöbeği YOK; yüz boyası YOK. Şık, biraz gösterişli bir serseri — soytarı değil |
   | **Jet** (Emre) | erkek | **17.12.2026, Arda: *"zeki nerd bir tip"*, sonra *"emre de filozof tarzı olsun"*.** Yüz portredeki gibi (kısa koyu kıvırcık saç, kısa sakal); yuvarlak **kalın koyu çerçeveli** gözlük, dizi geçen **yosun yeşili cübbe** (ip kuşak, önü yırtmaçlı), omuzdan göğse krem keten şal, deri kaplı kalın kitap (portrede elinde, sprite'ta kalçada kayışla), kulağında tüy kalem, kınında kısa kılıç. Sakin, dik, düşünceli duruş; savaşçı değil. Cepli palto, alet çantası, büyüteç YOK |

   *Ayrışma kuralı (Arda, 17.12.2026: "bütün karakterler birbirine
   benzemesin"):* her karakterin kendi rengi var — Rey mavi + kırmızı,
   Kalachev kızıl + altın-turuncu, Jet yeşil + krem, Cemo kahverengi, Ardo koyu +
   (seçilecek) imza rengi. Eski Kalachev, Jet ve Ardo'nun üçü de koyu atkı +
   deri kayış + sakal taşıyordu. Ardo için *"havalı bir tip"* — dört
   deneme sayfası, seçim Arda'nın.

   **Bölüm 1 prologu iki karakter de oynuyor** (23.08.2026 kararı).
   Replikler bu yüzden **nötr** yazıldı (ne "abla" ne "kardeş" geçiyor) —
   Cemo'nun Rey'in kardeşi olduğu kanon bozulmadan Ardo oynanışında da
   doğru okunuyor. **Ardo'nun motivasyonu yazıldı (24.08.2026):** Yankı
   Rey'in laneti olduğu için Ardo onu **duymuyor** — yalnız iniyor, ve bu
   bir eksiklik değil karakter farkı. Kendi üç repliği var: kolyeye
   teşekkür, yarığı tanıması ("Bu yarığı daha önce gördüm"), ve inme
   gerekçesi ("Aşağıda ne olduğunu biliyorum. Onu orada bırakamam").

8. **Düşman katman sırası DEĞİŞMEDİ** (23.08.2026'da tartışıldı, Arda
   mevcut sırayı onayladı). Ama şu eklendi: **bir sonraki katmanın en
   kolay üyesi bir bölüm erken tanıtılacak** — B5'te tek bir Kalkanlı,
   B12 civarında ilk Sessiz. Çeşitlilik erken gelsin, öğretme sırası
   bozulmasın.

9. **Goblin ayrı düşman olarak eklenmiyor** — Katman 2'nin **Kalkanlı**'sı
   goblin'in ruhuyla yapıldı (yeşil ten, sivri kulak, bıçak+kalkan).

10. **Mor Alev meşale kısıtından muaf** (Görev 8). `docs/bolum-03.md`
    açıkça söylemiyor; sönmez ve doğaüstü olduğu için tek-elli dövüş
    kısıtı (2'li zincir) uygulanmıyor.

11. **`src/scenes/` eklendi** — `CLAUDE.md` §5'teki yapıda yok, mimari
    serbest olduğu için eklendi.

12. **Aseprite kurulmadı**, şimdilik gerek yok. Hazırlığı var
    (`tools/aseprite.py`, `tools/palette_to_gpl.py`).

---

## 4. ÇALIŞTIRMA VE DOĞRULAMA

```bash
.venv/Scripts/python.exe main.py           # intro → ana menü
.venv/Scripts/python.exe main.py dovus     # dövüş test odası
.venv/Scripts/python.exe main.py bolum3    # doğrudan Bölüm 3
```

Python 3.14, pygame-ce 2.5.8, numpy. Sanal ortam `.venv/`.

### Her değişiklikten sonra — istisnasız

```bash
for f in tests/test_*.py; do .venv/Scripts/python.exe "$f" || echo "KIRIK: $f"; done
.venv/Scripts/python.exe tools/reachability.py      # HER ODA GEÇİLEBİLİR Mİ
```

13 test paketi: `test_foundation` (palet, font, tr_upper, atmosfer katmanı),
`test_pipeline` (quantize→outline→shade), `test_combat` (**bağlayıcı kare
değerleri**), `test_menu`, `test_lang`, `test_window`, `test_enemy`,
`test_echo`, `test_level`, `test_dialogue`, `test_chapter01/02/03`.

`test_combat.py` `docs/dovus-sistemi.md`'deki her sayının kodda tuttuğunu
kanıtlar. Bir değer sessizce değişirse orası kırılır — **bu kasıtlı.**

### Görsel doğrulama — "çalışıyor" demeden önce BAK

```bash
.venv/Scripts/python.exe tools/shot.py --scene src.scenes.chapter01:Chapter01Scene --frames 60 --out build/testshots/x.png
.venv/Scripts/python.exe tools/roster.py                  # 10 düşmanın kadro sayfası (normal + siluet)
.venv/Scripts/python.exe tools/sprite_sheet.py --siluet   # siluet testi
.venv/Scripts/python.exe tools/measure_jump.py            # zıplama zarfı
```

Çıktılar `build/testshots/` altına düşer. `CLAUDE.md` §13 bakmayı **şart
koşuyor**.

**`tools/reachability.py` yeni bölüm yazarken şart.** Zıplama zarfını
ölçüp haritada BFS yürüyor; şimdiye kadar 5 gerçek hata yakaladı. Yeni
bölüm eklerken `_known_rooms()` içine eklemeyi unutma — eklenmeyen oda
doğrulanmaz ve sessizce bozuk kalır.

---

## 5. MİMARİ — HIZLI HARİTA

```
src/
├── config.py          TÜM sayısal değerler, KARE cinsinden. Sihirli sayı yok.
├── core/
│   ├── game.py        Sabit 60 kare döngü, 480×270, tam sayı ölçekleme, post-fx
│   ├── scene.py       Sahne yığını (tek döngü kuralı — ikinci while ASLA)
│   ├── input.py       Aksiyon eşlemesi + 8 karelik tampon
│   ├── camera.py      Takip, ölü bölge, ileri bakış
│   └── juice.py       ★ on_hit() — hitstop+sarsıntı+parçacık TEK çağrıdan
├── art/
│   ├── palette.py     37 renk, tools/palette.json'dan. Palet dışı YASAK.
│   ├── forge.py       İndeks tabanlı çizim (renk değil, zincir+basamak)
│   ├── spritegen.py   draw_humanoid — tek iskelet, çok karakter
│   ├── animation.py   Poz üreticileri + KARAKTER KÜTÜPHANESİ (10 düşman + 4 kişi)
│   ├── animator.py    Oynatıcı + sprite önbelleği
│   ├── particles.py   Olay parçacıkları (vuruş/ölüm), üst sınır 200
│   ├── ambience.py    ★ SÜREKLİ atmosfer (toz/gece zerresi/kor) — parallax'lı
│   ├── postfx.py      ★ Vinyet + bölüm renk derecelendirmesi
│   ├── lighting.py    Karartma + ışık delikleri (ŞU AN SADECE B3)
│   ├── tileset.py     Prosedürel tuğla/kiriş/diken
│   └── wind.py        Dikey dilim kaydırma (pelerin, saç, bayrak)
├── combat/
│   ├── combo.py       3'lü zincir (chain_table silaha göre), kaçınma, sayaç
│   ├── weapons.py     yumruk/kılıç/hançer/balta kaydı
│   ├── attack_token.py ★ aynı anda en fazla 2 saldırgan
│   └── hitbox.py      Kare bazlı — kimse doğrudan hasar vermez
├── entities/          actor · player · player_render · character_stats · dummy
│   ├── enemy.py       Durum makinesi, tell, poise
│   ├── enemy_navigation.py  Dikey erişim + kenar kaçışı
│   ├── enemies/       shambler · climber · bloated · bloated_one ·
│   │                  shadow_shambler · extinguished_one
│   ├── villager.py    ★ Bölüm 1 köylüsü — gezinir, tehlikede eve kaçar
│   ├── candle_keeper.py  Bölüm 3 tüccarı
│   └── boss.py        Faz geçişleri + can barı
├── systems/           save (yedekli) · settings · echo · compass · light ·
│                      economy · abilities · charms
├── ui/                text (tr_upper!) · widgets · menu · character_select ·
│                      settings_scene · pause · hud · font_data · cursor ·
│                      dialogue · chapter_card ★ · balloon · echo_view
│   ├── i18n.py        t() — TR/EN, çizim anında çözülür
│   └── lang/          tr.json (kanonik) · en.json
├── world/             tilemap · decals · level · pickups · torch
│   ├── cave_backdrop.py      Yeraltı arka planı (B2, B3)
│   ├── village_backdrop.py ★ Köy + gökyüzü katmanları (B1)
│   └── rooms/         chapter01 · chapter02 · chapter03 — ASCII oda verisi
└── scenes/            combat_room · foundation_check · intro · menu_reveal ·
                       vertical_journey · cinematic · chapter01/02/03 ·
                       chapter01_render ★ · chapter03_cinematics
    ├── play.py        ★ PlayScene — bütün game feel kancaları BURADA
    └── story.py       ★ Panelli anlatım katmanı (letterbox, kamera, replik)
```

### Değiştirmeden önce bilinmesi gerekenler

- **Zaman birimi karedir.** `dt` yok. Hız piksel/kare, ivme piksel/kare².
- **Renkle değil, gölge zinciriyle çizilir.** `forge.Canvas` her piksel
  için (zincir, basamak) tutar; `shade()` ve `outline()` bunun üstünde.
- **Hasar tek yerden geçer.** `hitboxes.spawn(Hitbox(...))` →
  `HitboxManager` çözer → `scene.on_hit()` game feel'i verir.
  `take_damage` doğrudan çağrılmaz.
- **`smoothscale` yasak** (ışık/bulanıklık katmanı hariç).
- **Türkçe:** yorumlar ve commit mesajları Türkçe, tanımlayıcılar
  İngilizce. Büyük harf için **her yerde** `text.tr_upper()`.

---

## 6. PAHALIYA ÖĞRENİLENLER — TEKRARLAMA

Hepsi gerçek hataydı, çoğu testle yakalandı.

1. **`convert()`/`convert_alpha()` `display.set_mode()`'dan önce
   çağrılamaz.** `Game.__init__` içinde pencere önce açılır.
2. **Kill cancel AKTİF karelerde tetiklenmeli.** Sadece `RECOVERY`'ye
   bakmak mekanizmayı pratikte hiç çalıştırmaz.
3. **Sprite ayak hizalaması.** Hücrenin altı ≠ karakterin ayağı.
   `sprite_foot_y` kullanılmazsa karakter havada durur.
4. **Gölge zincirleri monoton parlaklaşmalı.** Ters dönen zincir
   ışıklandırmayı tersine çevirir.
5. **Zıplama zarfı ölçülür, tahmin edilmez.** `PLAYER_JUMP_SPEED`
   değişirse **önce** `tools/measure_jump.py`.
6. **Boşluk genişliği ≠ atlanacak mesafe.** N tile boşluk = N+1 tile yol.
7. **Kayıt sırası:** önce yeni kaydı yaz, **sonra** eskisini yedekle.
8. **`BLEND_RGB_ADD` alfayı yok sayar.** Şiddeti `set_alpha` ile değil,
   `BLEND_RGB_MULT` ile ayarla.
9. **Arayüz metni asla koda gömülmez.** `src/ui/lang/*.json`, çizim
   anında `t()`. **Anahtarlar düz yazılır** — f-string ile kurulanı
   `test_lang.py` göremiyor ve "ölü anahtar" sayıyor (bu tuzağa 4 kez
   düşüldü).
10. **`pygame.SCALED` KULLANMA.** Ölçek tam sayı olmak zorunda değil ve
    `get_size()` fiziksel değil mantıksal boyut döner.
11. **Bölüm haritası yazınca `tools/reachability.py` çalıştır.**
12. **Arka planda boş karanlık bırakma — "gökyüzü" gibi okunur.** Mağara
    arka planında da köy arka planında da aynı tuzağa düşüldü. Boşluğu
    **mesafeye** çevirmek gerekiyor (uzak siluet katmanı).
13. **Çizilen her ışık kaynağı bir şeye bağlı olmalı.** Sabit satıra
    konan meşalelerin yarısı havada asılı kaldı.
14. **`body_colour` RENK adı tutar, gölge zinciri adı DEĞİL.** Aynı sınıf
    hata `CharSpec` alanlarında da yaşandı (`"bile"` renk, `"rot"`
    zincir). Yeni spec yazarken `palette.json`'un `shade_chains`
    anahtarlarına bak.
15. **Test kendi koşulunu kurduğundan emin olmalı.** Düşmanlar odaya
    yayılmıştı, altısının ancak ikisi oyuncuyu görüyordu — asıl soru hiç
    sorulmuyordu ama test geçiyordu. Aynı sınıf: kolye testi
    `make_scene()` kullanıyordu, o yardımcı prologu **atlıyor**.
16. **Yazılıp hiç çalıştırılmayan kod hatasız görünür, değildir.**
    `tileset.py` iki görev boyunca "yazıldı ama bağlanmadı" diye durdu;
    bağlanır bağlanmaz üç yerde var olmayan zincir adına başvurduğu
    ortaya çıktı. `Boss.draw_health_bar` da vardı, hiçbir sahne
    çağırmıyordu.
17. **`elif` iki koşulu "ya biri ya öbürü" sanmak.** İkisi aynı anda
    doğru olabiliyorsa iç içe `if` kur ki hangi dalın önceliği olduğu
    açıkça yazılsın (`Climber._think_hanging`).
18. **Paylaşılan sınıfa "bir yer için" davranış eklerken varsayılan eski
    davranışı korumalı.** `Dialogue`'un otomatik ilerlemesi ilk hâlde
    koşulsuzdu ve Bölüm 2/3'ün repliklerini de sessizce etkiliyordu →
    `auto_advance=False` varsayılan oldu.
19. **Teleport ile test etmek gerçek senaryoyu atlayabilir.** Mini-boss
    kapısının oyuncuyu duvara gömme hatası, `teleport()` tabanlı testlerin
    atladığı bir kare penceresindeydi. **Yürünen senaryoyu test et.**
20. **Gövdesi katı tile ile ÇAKIŞAN aktör tamamen donar.** Hiçbir yöne
    kımıldayamaz ve `grounded=True` bildirir. Çarpışma çözücünün
    "çakışmadan dışarı it" kurtarma yolu yok. Aynı sınıf hata **üç kez**
    çıktı: mini-boss kapısının oyuncuyu gömmesi, Tırmanan'ın tavana
    gömülü doğması, ve bir testin oyuncuyu platformun içine koyması.
    Bir şeyi elle konumlandırırken (spawn, teleport, tilemap değişikliği)
    gövdenin **tamamının** boş tile'da olduğunu doğrula.

21. **Ekranda verilen her söz tutulmalı.** Ölüm ekranı "R ile sıfırla"
    yazıyordu ama `K_r`'yi yalnızca dövüş odası dinliyordu. Yıllarca
    zararsız göründü; arena çıkışı anahtarla açılır olunca gerçek bir
    yumuşak kilide dönüştü. Bir metin bir tuştan söz ediyorsa o tuşun
    çalıştığı **test edilmeli**.

22. **`pygame.quit()` bu makinede ÇOK pahalı.** Ölçüldü (cProfile):
    `Game.shutdown()` sonrası bir sonraki `pygame.init()` **40 saniye**
    sürüyor. Kodla ilgisi yok, SDL yeniden başlatma maliyeti. Testler
    bunu 25 kez ödüyordu (suite 20+ dk). **Testte `Game`'i yeniden
    yaratma** — sahne durumu zaten `set_root` ile sıfırlanıyor. Tek
    `Game`, sonda tek `shutdown()`.

23. **İki yerde aynı matematik = sessiz kayma.** Silah izi kılıcın
    ucundan çıkmalı; formülleri `draw_humanoid`'den kopyalasaydık biri
    değiştiğinde iz kılıçtan kayardı ve bunu ancak ekran görüntüsüne
    bakınca fark ederdik. `spritegen.weapon_tip()` **aynı** iskelet
    zincirini paylaşıyor, `WEAPON_LENGTH` de silah boylarının tek
    kaynağı.

24. **Heredoc (`<<'EOF'`) Türkçe metin ve ters bölü ile güvenilmez.**
    Uzun metni Write aracıyla yaz, kısa yamaları Python betiğiyle uygula.
    `\n` kaçışları iki kez yorumlanıp gerçek satır sonuna dönüşebiliyor.

25. **★ TEST OYUNCUNUN VERİSİNE DOKUNMAMALI.** Sahneler `read_save()`
    ile gerçek kaydı yüklüyor ve bazı yerler geri yazıyordu; test paketi
    Arda'nın ilerlemesini **iki kez sildi** (55 altın + seçilmiş balta
    gitti, yedek de aynı koşuda ezildi). Artık `save.py` `LORE_SAVE_DIR`
    okuyor ve her test başında geçici klasöre geçiyor. **Yeni test
    dosyasına o bloğu kopyala.** Doğrulaması: tam süit sonrası
    `save.json`'ın SHA256'sı değişmemeli.

26. **Bellekte doğru görünen şey diskte yanlış olabilir.** `write_save`
    yalnızca üç yerde çağrılıyordu; bölüm bitirme, silah seçimi ve
    ekipman değişimi hiç yazılmıyordu. Oyun oturum boyunca doğru
    davrandığı için elle oynayarak fark edilmesi en zor hata sınıfı.
    `tests/test_persistence.py` her karar noktasından sonra **dosyayı
    tekrar okuyup** bakıyor — belleğe değil.

27. **Palet rengi ile gölge zinciri ayrı şeyler ve karıştırması kolay.**
    Bugün üç kez patladı: `soot` ve `brass` renk beklenen yerde
    (ikisi de zincir adı), `earth_dark` zincir beklenen yerde (renk
    adı). Renkler `tools/palette.json` → `colors`, zincirler →
    `shade_chains`.

28. **f-string ile kurulan dil anahtarını `test_lang.py` göremiyor** ve
    "ölü anahtar" sayıyor. Bugün **beşinci** kez düşüldü (mekanik
    kartının başlıkları). Anahtarlar her yerde **düz dize** yazılır;
    gerekirse `mechanic_card.TITLES` gibi bir harita kurulur.

29. **`radial_glow` toplama harmanı (`BLEND_RGB_ADD`) için üretiliyor.**
    Normal blit'te karanlık piksellerini siyah boyuyor — Kalachev'in
    hatıra paneli siyah bir dikdörtgene döndü. Yumuşak hale isteniyorsa
    alfayı elle azalt (iç içe halkalar).

30. **Bir sistemin "sahne çağırır" diye yazılması onu çağrılmış
    yapmıyor.** `Boss.draw_health_bar` aylarca oradaydı, hiçbir sahne
    çağırmıyordu — boss dövüşleri barsız oynanıyordu ve bu ancak ekran
    görüntüsüne bakınca görüldü. Aynı sınıf: `tileset.py`, `music_hush`.

31. **★ Ekran görüntüsü, ölçümün yakalayamadığını yakalıyor.** Bugün
    altı hata yalnızca *bakarak* bulundu: mağara arka planı şehir
    silueti gibi okunuyordu, meşaleler havada asılıydı, mekanik kartının
    metni taşıyordu, `{key}` ham çıkıyordu, Kalachev Rey'den hafif
    okunuyordu, kıyafeti ten renginden ayrışmıyordu. Hiçbiri testle
    yakalanamazdı. **"Çalışıyor" demeden önce BAK.**

---

## 7. 23.08.2026 GRAFİK KIYASLAMASI — ÖLÇÜLDÜ

Arda: *"prototype'taki oyun daha iyi duruyor ama nedenini anlamadım."*
`_prototype/` ile ölçülebilir karşılaştırma yapıldı. **"Prototipin 70
rengi vardı" hipotezi YANLIŞ çıktı:** tek sprite başına renk sayısı
goblin 15, Sürüklenen 11, Rey 16 — hiçbiri 32'ye yaklaşmıyor.

Gerçek beş sebep ve çözümleri:

1. **Prototipin HER düşmanında siluetten taşan bir parça vardı** (bıçak,
   yay, boynuz, kafatası); bizim üçünde de `weapon="none"` idi.
   → `shield/claws/spikes/crest/tail/hunch` alanları + spear/bow/axe.
2. **Kafa gövdeden açık değildi** — Sürüklenen'in kafası görünmüyordu.
3. **Gövde parlaklık aralığı:** Tırmanan **0.153** (hair/cloth/cloth_dark
   üçü de `"shadow"` idi), prototip iskelet **0.722**.
   → Zincirler ayrıldı.
4. **Boyut hiyerarşisi yoktu** — üç düşman da 40×36. Prototipte 32'den
   72'ye yayılıyordu.
5. **Post-fx katmanı hiç yoktu.** ← *"oyunun tamamı daha iyi duruyordu"nun
   asıl cevabı.* → `src/art/postfx.py` yazıldı.

**Palet:** 32 rengin ton dağılımında **hiç yeşil yoktu** (10 mavi, 9
turuncu, 7 kırmızı, 3 camgöbeği, 3 mor, **0 yeşil**). Bu yüzden `rot`
(çürüme) zinciri Yankı'nın camgöbeğine bağlanmıştı — düşmanların turkuaz
görünmesinin sebebi. Beş yeşil eklendi (32→37), `rot` ve `moss`
zincirleri kuruldu, renk körlüğü varyantları yeniden üretildi.

---

## 8. DÜŞMAN KADROSU — 10 TİP

`docs/gdd.md` §7. **Sanat hepsinin hazır** (`tools/roster.py` ile
görülebilir); Katman 2 ve 3 **hiçbir bölüme yerleştirilmedi** —
`CLAUDE.md` §3: ileri bölüm içeriği sırası gelmeden yazılmaz.

| Katman | Bölümler | Öğrettiği | Düşmanlar | Durum |
|---|---|---|---|---|
| **1 — Çürüyenler** | B1–B6 | combo **kurmayı** | Sürüklenen, Tırmanan, Şişmek | ✅ **tamamlandı** — B6 finali dahil |
| **2 — Lanetli Muhafızlar** | B7–B13 | combo'yu **kırmayı** | Kalkanlı, Mızraklı, Okçu, Komutan | ✅ dördü de tamam, **dördü de yerleşti** (B13) |
| **3 — Yankı'nın Çocukları** | B14–B18 | yardımcının ihaneti | Sessiz, Yankılayan, Bölünen | ✅ üçü de tamam, **üçü de yerleşti** (B14) |

**On düşman AI'ının onu da yazıldı.** Katman 2'nin dördü aynı cümleyi
dört ayrı dilbilgisiyle soruyor — Kalkanlı *yönle*, Mızraklı *mesafeyle*,
Okçu *zamanla*, Komutan *sayıyla*. Katman 3'ün üçü ise oyuncuya değil
**yardımcı sistemin kendisine** saldırıyor: Sessiz onu eksiltiyor
(Yankı göstermiyor), Yankılayan kirletiyor (sahte işaret), Bölünen
oyuncunun kendi becerisini aleyhine çeviriyor (combo çoğaltıyor).

Hiçbiri henüz bir bölüme **yerleştirilmedi** (Okçu/Komutan B13'e,
Katman 3 B14+'a ait) — `CLAUDE.md` §3: sırası gelmemiş bölüm içeriği
yazılmaz. Davranış hazır, yerleşim sırası gelince.

### Bölüm 6 "ARDO" — Katman 1'in finali (29.08.2026)

`docs/yapi.md` B6 + `docs/gdd.md` 10. **Üç yeni sistem** bir arada:

1. **Yoldaş** (`src/entities/companion.py`). Kim olduğu **kanondan**
   türüyor — `docs/gdd.md` §3: *"Seçmediğin, ara sahnelerde havalı girişi
   yapan taraf olur."* `Enemy` değil `Actor` alt sınıfı (saldırı hakkı /
   kuşatma yörüngesi düşmana ait). **Ölmez, diz çöker** — ölmesi dövüşü
   koruma görevine çevirir *ve* plaka bulmacasını çözülemez yapar.
   **Yardım eder, oynamaz:** hasar 7 (oyuncunun ilk vuruşu 10), vuruş
   aralığı 62 kare, tasma 120 px.
2. **Ağırlık plakaları** (`src/world/plate.py`). Kapı **bütün** plakalar
   aynı anda basılıyken açılıyor; tek kişi ikisine birden basamaz. Kapı
   bir bilmece değil bir **anlaşma** — B6'nın anlatısını anlatı
   söylemeden kapı yapıyor. Yarım saniyelik tolerans: sıfır olsaydı aynı
   *karede* basmak gerekirdi, bir yapay zekayla imkânsıza yakın.
3. **BOSS 1: Çürümüş Olan** (`src/entities/bosses/rotted_one.py`). Üç
   fazın her biri bir Katman 1 düşmanını geri getiriyor (Sürüklenen →
   Tırmanan → Şişmek): boss yeni bir şey öğretmiyor, **tier'ın sınavını**
   yapıyor. Üç hamle üç farklı çözüm istiyor.
   **Faz 2'nin mührü team-up'ın girdiği yer:** boss mühürlü, hiçbir vuruş
   işlemiyor; mühür yalnızca arena plakaları basılıyken kırılıyor ve 150
   kare (beş tam zincir) pencere açılıyor. Hasar *azalmıyor*, **geçmiyor**
   — azalma sayısal olurdu ve oyuncu farkı görmezdi.

**Öğret, sonra sına:** Oda 3 plakayı dövüşsüz öğretiyor, Oda 4 dövüşün
ortasına koyuyor (`docs/gdd.md` §9).

**Konuşma yok.** Yoldaş bölüm boyunca tek kelime etmiyor; Yankı da yoldaş
hakkında konuşmuyor — o an B8'e ait. Soru işareti **iki karakterin
arasında** duruyor (ilk sürümde oyuncunun tepesindeydi ve "oyuncu şaşırdı"
gibi okunuyordu; tarif edilen şey bir **bakışma**).

---

### Karakter sanatı — portre sistemi (29.08.2026)

Arda: *"Karakterler basit pixel bloklarından oluşmuş gibi değil,
profesyonel bir retro RPG'deki özenle çizilmiş karakterler gibi
görünmeli. Gözleri iki piksel nokta olarak bırakma… çocuk gibi veya chibi
görünmesin."* İstek 64×96 sprite'tı; **ölçüm başka bir cevap verdi.**

| Ölçülen | Değer |
|---|---|
| Rey'in eski çizilen boyu | 14×29 px, kafa 8 px = **3.5 kafa** (chibi) |
| Oyunun en dar yürünebilir geçidi | **2 tile = 32 px** (B1 (20,11), B2 (26,13)) |
| Oyuncu gövdesi | 10×22 |

64 piksellik karakter 32 piksellik koridordan geçemez — beş bölümün oda
geometrisi + zıplama zarfı + reachability doğrulaması çöper. 8 piksellik
kafada göz kapağı/iris/highlight/burun kümesi/dudak da **fiziksel olarak
sığmıyor**. Bu yüzden istek **iki katmana** bölündü:

1. **Portre** (`src/art/portrait.py`, 64×96, kafa 40 px) — yüzün gerçekten
   yaşadığı yer. Göz beş katman (kapak, sklera, iris, pupil, sol-üstte
   tek highlight); kaş eğimi **tek sayının işaretiyle** iki ifade
   (Rey +1 açık, Ardo −1 çatık); burun kısa sırt + uç kümesi + kanat
   gölgesi; ağız dört satır. Oranlar klasik çizim şemasından, elle
   ayarlanmadı. `shade()` bilerek çağrılmıyor — o geçiş gözün
   highlight'ını "kenar" sanıp eziyor.
   Bağlandığı yerler: **diyalog kutusu** ve **karakter seçimi**.
   Yankı'nın portresi **yok** — kafadaki sesin yüzü olmaz.
2. **Oyun içi sprite** — 32 px bütçesi içinde: 3.5 → **4.7 kafa boyu**,
   beli olan altı köşe gövde, **boyun**, daire olmayan kafa, saç çizgisi
   üst üçte bire indi, gövde içi hacim sütunları.

**İki yeni bağlayıcı kural** (`CLAUDE.md` §6'ya yazıldı, ikisi de
`tests/test_sprites.py` ile korunuyor ve birbirine **karşı** çalışıyor):
sprite ≤ 32 px, kafa/boy ≥ 4.4. Elden geçirme sırasında boy bir ara 35'e
çıktı ve **ancak ölçüldüğü için** fark edildi.

Siluet testi de gerçek hale geldi: kutu karşılaştırması kötü bir vekildi
(Sürüklenen ile Tırmanan'ın kutusu aynı, siluetleri bambaşka). Artık
maske IoU'su; ölçülen en dar çift **rey/ardo %25.3**.

---

### Bölüm 7 "Dar Geçit" — Katman 2'nin ilk bölümü (30.08.2026)

`docs/yapi.md` B7. Beş oda: Kapı Önü → Çarkhane → **El** → Geçit → Çıkış.

**Kanon `girth`'e bağlı, oynanan karaktere değil.** Çatlaktan her zaman
Rey geçiyor (girth 10 ≤ açıklık 12), Ardo hiçbir zaman (15 > 12). Bu iki
farklı oynanış üretiyor ve ikincisi tematik olarak daha da doğru:

* **Rey oynanırken** — sen geçiyorsun, çarkı sen çeviriyorsun.
* **Ardo oynanırken** — sen geçemiyorsun. Yoldaşı (Rey) çatlağa
  **gönderiyorsun** (`Companion.hold`, Bölüm 6'nın plaka emriyle aynı
  tuş), çarkı o çeviriyor, kapıyı sana o açıyor. Bölüm 6'da kurtaran
  taraftın; burada bekleyen taraf.

Uçurum ne atlanarak ne tırmanarak geçiliyor — **sayılar hesaplandı, tahmin
edilmedi**: karşı duvar 4 tile (`MAX_JUMP_HEIGHT_TILES` = 3), yatay
açıklık 6 tile (`MAX_JUMP_GAP_TILES` = 4). Çukura düşmek kilitlemiyor:
sol tarafta basamaklar var. `tests/test_chapter07.py` üçünü de ölçüyor.

`tools/reachability.py`'ye eklendi. Kapı **açık**, çukur **dolu** hâlde
doğrulanıyor (Bölüm 6'nın köşe duvarıyla aynı gerekçe). Çukuru `ignore`'a
atmak yerine doldurmak bilinçli: ignore edilseydi ötesindeki iki oda da
doğrulama dışında kalırdı.

*Not:* kapı ilk sürümde tek sütun açılıyordu — duvar üç tile kalın olduğu
için açılınca duvarın içinde bir çukur oluşuyordu ve kimse geçemiyordu.

### Sinematik sahneleme katmanı (30.08.2026)

Arda: *"Daha fazla sinematik ara sahne koyalım. Animasyonlu ve efektli
sahneler."*

Ortaya çıkan asıl eksik şuydu: **bugüne kadarki ara sahnelerde tek bir
karakter çizilmemişti.** Bölüm 3'ün "Mor" sahnesi büyüyen bir daire,
"İniş" küçülen bir daire. Oysa 20 karakterin 12 animasyon durumu zaten
üretilmiş ve `Animator.render()` yön/flaş/deformasyon/siluet/tint/alfa'yı
zaten destekliyor.

`src/scenes/staging.py` o boşluğu dolduruyor. `StoryScene`'in `Panel`
diline bir `Cue` katmanı ekliyor — kim, ne zaman, ne yapıyor:

    Panel(90, "el", cues=(
        Cue("above", state="idle", face=-1),
        Cue("below", move_to=(222.0, GROUND_Y), move_frames=40, state="jump"),
    ))

Getirdikleri: gerçek sprite'lı aktörler, yumuşatılmış hareket, parçacık,
eklemeli ışık, kenar ışığı (`rim_light`), vinyet, ekran flaşı, zemin
gölgesi, **tam sayı sinematik büyütmesi** (yakın planda 2×; 32 piksellik
figür 480×270'lik bir karede duygusal an için küçük kalıyordu).

Bölüm 7 bunu dört sahnede kullanıyor: **Mühür** (bölüm açılışı, Katman
2'nin ilk görüntüsü), **Sığmıyor** (yoldaş çatlağa giremiyor — tek kelime
yok), **Yalnız** (vinyet kapanıyor), **El** ★.

**"El" sahnesinde tek replik yok** — `docs/yapi.md`'nin açık talimatı
(*"Balon yok — sadece bir saniye fazla tutulan el"*). Anlam sürede:
eller birleştikten sonra sahne 60 kare daha bekliyor (`HOLD_TOO_LONG`).
Test bu iki şartı da koruyor. Müzik `Raze` (Arda: *"çok nadir duygusal
kısımlar için"*) — bütün oyunda bir kez çalan parça.

*Üç kez düşülen tuzak, üçüncüsü burada:* vinyet önce `set_alpha()` ile
yazıldı. `BLEND_RGB_SUB`/`ADD` **alfayı yok sayar** (`glow.py`'nin kendi
başlığında yazıyor) — karartma her zaman tam güçteydi ve iki sahne
simsiyah çıktı. Şiddet artık renk ölçekleyerek veriliyor.

### Rey'in "sakalı" (30.08.2026)

Arda: *"Rey yaptığın gölgelendirmeden dolayı sakallı gibi duruyor."*
Haklıydı ve **iki ayrı yerde** aynı hata vardı:

* `spritegen.py` — çene gölgesi çenenin tam **ortasına**, ağzın altına
  konuyordu; bu ölçekte bir sakal lekesinin durduğu tek yer orası.
  Gölge silinmedi, çenenin karanlık yanına taşındı ve bir adım açıldı.
* `portrait.py` — çene altı ve sağ çene kaması `step=0` ile
  boyanıyordu. `skin_tan`'ın 0. basamağı `earth_dark`, yani **saç rengi
  ailesi**. Göz onu gölge diye değil sakal diye okuyor. En koyu basamak
  bir piksellik kontura çekildi.

Ardo'nun sert çenesi etkilenmedi: onunki `stubble=1` + `face_shadow=1`
ile ayrıca çiziliyor.

### Kalkanlı — Katman 2'nin ilk AI'ı (29.08.2026)

`src/entities/enemies/shieldbearer.py`. B5'te **tek örnekle** tanıtıldı
(§3 madde 8). Sonraki üç Katman 2 düşmanı bunun desenini izlemeli:

- **Ders metinle değil oyuncunun kendi sayacıyla veriliyor:** önden vuran
  oyuncunun **zinciri kırılıyor**, combo sayacı sıfırlanıyor. Blok hasar
  vermiyor — ceza can değil **ritim**. Can cezası olsaydı oyuncu deneme
  yapmaktan korkar ve dersi hiç bulamazdı.
- **İki geçerli cevap, bilerek iki tane:** (1) arkaya geç — kaçınma
  düşmanın içinden geçiyor, arkadan gelen vuruş tam hasar + **kesin
  sendeleme**; (2) saldırısını yemle, toparlanırken vur — kalkan sadece
  beklerken yukarıda. Tek cevap bırakmak daha "saf" olurdu ama daha kötü.
- **Dönme gecikmesi tek ayar düğmesi.** `Enemy._face_player()` anında
  dönüyor; Kalkanlı onu **ezmek zorunda**, yoksa arkaya geçmek imkânsız
  olur. 34 kare sonra dönüyor, ama önce 10 kare parlıyor ve duruyor —
  sessizce dönmek "arkasındayım" sözleşmesini bozardı.
- **Kalkan gövdeye bağlı, ele değil** (`spritegen.py`). Ele bağlıyken
  bıçakla birlikte savruluyordu, yani "ön hat duvar" okuması tam da
  saldırı anında kayboluyordu.
- **Zeminle çözülen su sorunu:** Oda 3'ün tabanı bir tile yükseltildi.
  Su tek düzlem ve düşmanlara da uygulanıyor; kod istisnası yazmak
  "suda düşman yok" kararını gizlerdi.

Artı **4 büyük boss** (B6, B13, B14, B18) ve her bölümde bir mini-boss
("mevcut düşmanın büyütülmüş hâli, bir ek hamle" — bilinçli olarak ucuz).
Yapılan mini-boss'lar: Şişmiş Olan (B2), Sönmüş Olan (B3).
Yapılan büyük boss'lar — **dördün üçü**:

- **Çürümüş Olan (B6, BOSS 1)** — üç fazı Katman 1'in üç düşmanından
  alıyor, Faz 2'nin mührü ağırlık plakalarıyla kırılıyor.
- **Zindancı (B13, BOSS 2)** — üç fazı Katman 2'yi aynalıyor, feneri
  gerçek bir ışık kaynağı (`LightState`) ve söndükçe arena karanlığa
  gömülüyor.
- **Kaynak (B14, BOSS 3)** — tezi iki satır: `Source.echo_visible =
  False` (gerçeğini Yankı **göstermiyor**), `Mimic.echo_visible = True`
  (yalanını gösteriyor). Ölmüyor, düşüyor.

Kalan tek boss **B18** — sırası gelmedi.

---

### Bölüm 13 "Cemo" — BOSS 2 ve zaman kapıları (30.08.2026)

B12 atlandı, B13 önce yazıldı: yeni mekanik + BOSS 2 orada, B12 ise
nefes bölümü (`docs/yapi.md`: *"sıfır dövüş kodu ister"*). Zincirleme
B12 gelince kurulur — `main.py`'de not düşülü.

**Zaman kapıları** (`src/systems/timegate.py`). On iki bölümdür doğru
olan cümleyi bozuyor: *odayı temizle, sonra geç.* Kol çevriliyor, sürgü
iniyor, yoldaki her düşman **zaman** demek. Odalara konan iki düşman
bu yüzden Okçu ve Komutan — ikisi de "önce beni hallet" diye bağıran
düşmanlar, ve ikisinin de doğru cevabı burada hayır.

Sayaç **HUD'da değil, kapının kendisi**: sürgü indikçe boşluk azalıyor,
oyuncunun boyundan kısalınca geçiş kapanıyor. Kapı açıkken bile
görünüyor (tavan yuvasına çekilmiş halde) — ilk sürümde görünmüyordu
ve oyuncu nereye koşacağını bilmiyordu; ekran görüntüsü gösterdi.

**Süreler tahmin değil ölçüm.** Ölçüt: en yavaş karakterin (Ardo,
1.8 px/kare) koldan kapıya düz koşu süresi, ve pencerenin ondan en az
1.35 kat uzun olması. İlk yerleşimde Oda 6 **0.71x** çıktı — yani
kusursuz oynayan biri bile geçemezdi. `tests/test_chapter13.py` her
çalışmada yeniden ölçüyor. Zorluk sayacın küçüklüğünden değil
**mesafeden** geliyor: tile başına düşen süre 21.8 → 18.7 → 14.0 →
12.5.

**BOSS 2 "Zindancı"** (`src/entities/bosses/gaoler.py`, 64×80 —
oyunun en büyük sprite'ı). Çürümüş Olan Katman 1'in sınavıydı; bu
Katman 2'nin, çünkü Katman 2 burada bitiyor:

    Faz 0  GARDİYAN  Kalkanlı   YÖN      önden geçmez
    Faz 1  ZİNCİR    Mızraklı   MESAFE   menzilinin dışından
                     Okçu       ZAMAN    uçan anahtarlar
    Faz 2  ZİNDAN    Komutan    SAYI     çağırıyor + fener kırılıyor

**Feneri** tek imzası: arena karanlık, o taşıyor. Yani alışıldık boss
ritmi tersine dönüyor — uzaklaşırsan görmüyorsun. Her fazda bir kademe
soluyor, faz 2'de kırılıyor. Ardından mangallar (B3'ün ışık sistemi,
`docs/bolum-03.md`: *"ışıkla arena kontrolü → B13"*) tek kaynak.

Karanlık **tell'i gizlemiyor** (`CLAUDE.md` §7 bağlayıcı): gözleri bir
ışık kaynağı ve tell'de büyüyor. Karanlık konumu gizler, niyeti değil.
Oyuncunun kendi ışığı **kolye** — kendini ve kılıç menzilini görüyor,
boss'u değil. İlk sürümde bu yoktu ve arena oynanamayacak kadar
karanlıktı; yine ekran görüntüsü gösterdi.

Rey'in Yankısı bu fazda doğal avantaj ama **kodda hiçbir istisna yok**:
`echo_view.draw_reveal` zaten düşmanları çiziyor. Asimetri yazılmadı,
var olan sistemlerden düştü.

**Dört ara sahne** (`chapter13_cinematics.py`), kafes sahnesi
`skippable=False` — B3'ün "Mor" sahnesinden sonra bunu yapan ikinci
sahne. Gerekçe aynı: geçen şey bilgi değil **kayıp**.

### Beş gizli hata — hepsi tek bir eksik test yüzünden (30.08.2026)

Zindancı'nın feneri `self.frames` okuyordu ve `Enemy`de öyle bir alan
yoktu. Onu kovalarken ortaya beş ayrı hata çıktı ve **beşi de canlı
içerikte duruyordu**:

1. **`Enemy.draw` yoktu.** Mızraklı/Okçu/Komutan doğrudan `Enemy`den
   türüyor ve `Actor.draw` soyut. **Bölüm 11 gerçekten çöküyordu** —
   salondaki Mızraklı kameraya girdiği an `NotImplementedError`.
2. **`draw_extra`'yı hiçbir şey çağırmıyordu.** Komutan'ın sancağı,
   Okçu'nun yay gerilimi, Sessiz'in gözleri, Yankılayan'ın sahte
   işareti — hepsi ölü kod. Üçü tell'in kendisiydi, biri bir düşmanın
   **bütün mekaniği**.
3. **Altı düşman `silhouette_scale()` metodunu bir float ile
   gölgeliyordu.** Yani tell'deki siluet şişmesi — `CLAUDE.md` §10'un
   renk körlüğü garantisi — ölüydü, ve çizim `TypeError` veriyordu.
4. **Yankılayan'ın nabzı negatife düşüyordu** (`0.45 + 0.55*sin`),
   `surface.fill` "invalid color" atıyordu.
5. **`palette.color("brass")`** — zincir/renk tuzağına dördüncü kez
   düşüldü.

Ortak sebep: **testler hiç çizim çağırmıyordu.** Davranış yeşildi,
görüntü çökük. Üç kalıcı önlem yazıldı:

  * `tests/test_enemies.py` her düşmanın `draw`/`draw_extra`sını
    90 kare + tell boyunca çalıştırıyor, ve `silhouette_scale`ın
    metod olduğunu **ve tell'de gerçekten şiştiğini** ölçüyor.
  * `tests/test_pipeline.py` bütün `palette.color("...")` çağrılarını
    tarıyor — zincir adı geçerse kırılıyor.
  * `tests/test_audio.py`'nin deseni genişletildi: `tell_sound = "x"`
    gibi boşluklu atamalar görünmüyordu, uydurma `shield_clang` tam
    o delikten geçmişti.

Ders şu: bir düşmanın sözleşmesi yalnızca ne yaptığı değil, **ekranda
görünebildiği** de.

### Bölüm 12 "Mektup" — nefes bölümü + **mekanik #11: sürülebilir düzenek** (30.08.2026)

Arda sordu: *"jetpack, helikopter, araba veya tank gibi sürülebilir
bişey ekleyip bir bölümü de öyle oynatmak istiyorum ama çok absürt mü
kaçar?"*

Cevap: dördü de absürt, ama sorun "araç" değil **çağ**. Zindanda
meşale, zincir, kafes, anahtar var; oraya bir tank koymak sürpriz
değil tutarsızlık olur. Ama istek doğruydu — oyun kendi döngüsünü
zaten dört kez bilerek kırıyor. Değişen tek şey araç oldu:
**Ardo'nun kuyuya kurduğu iniş kafesi.**

`docs/gdd.md` §9 ve `docs/yapi.md` mekanik havuzuna 11. madde olarak
**açıkça** eklendi (gerekçesi ve reddedilen dört seçenek dahil).

**Neden bir nefes bölümüne araç konabiliyor.** İlk bakışta ters: araç
hızlandırır, nefes bölümü yavaşlatır. Çözüm aracın **kime ait
olduğunda** — `docs/yapi.md` B12 zaten *"kamp kalıntıları, senin için
bırakılmış erzak"* diyor; düzenek de o bırakılanlardan biri. Onun
yaptığı bir şeyin seni taşıması, "yoklukta yakınlık"ın en dolaysız
hali.

**Mekanik: tek kontrol, fren.** Kafes kendi iniyor. Duvarlarda altı iz
var ve yalnızca yavaşken okunuyor; izler iki duvara dağılmış, yani
kafes üstünde sağa sola yürümek bir **seçim**. Ceza yok, ölüm yok,
başarısızlık yok — değişen tek şey onun ne kadarını gördüğün. Gerilim
tek kuraldan: **yukarı çıkılmıyor.**

Fren hızı ölçüldü, seçilmedi: 0.22 ile tam frenli iniş **66 saniye**
sürüyordu. 0.45 seçildi — serbest 13 sn, gerçekçi oyun 27 sn, tam
frenli 33 sn. Üst sınır `MARK_READ_SPEED`: frenli halde izler
**mutlaka** okunabilmeli, yoksa mekanik kendi kendine yalan söyler.

**Aynı bölüm, iki zıt mahremiyet** — ve bu var olan sistemlerden
düştü:

    Rey oynuyor   -> Ardo'nun BİLEREK bıraktıkları  (mektup)
    Ardo oynuyor  -> Rey'in İSTEMEDEN bıraktıkları  (takip)

Altı izin her biri için iki ayrı replik. İz Sürme zaten Ardo'da açık,
işaretler zaten bölüm içeriği; tek satır özel kod yazılmadı.

**Ekran görüntüsü iki kez tasarımı düzeltti.** İlki: `cave_backdrop`
çağrılıyordu ve kuyunun içinde **gece göğü** görünüyordu — o arka plan
yatay mağara için yazılmış. İkincisi: harita 15 tile genişti ve
kamera haritanın dışını gösteriyordu, ekranın yarısı düz siyahtı.
Harita 30'a çıkarıldı ve kuyu **kayanın içine oyuldu** — düzeltme
görsel bir yama değil: kuyu artık boşlukta asılı değil, bir kütlenin
içinde.

**Hesaplanmış dil anahtarı tuzağına üçüncü kez düşüldü.** `key +
"_ardo"` ile üretilen on iki replik `tests/test_lang.py` tarafından
"ölü anahtar" diye raporlandı — hepsi kullanılıyordu ama tarayıcı
hesaplanmış adı göremiyor. Hepsi düz dizeye çevrildi; `MARKS` artık
iki anahtar taşıyor ve `LetterCinematic.VARIANTS` altı anahtarı açık
tabloda tutuyor.

Zincirleme kapandı: **B11 → B12 → B13.**

### Belge çelişkisi düzeltildi (30.08.2026)

`docs/yapi.md` B13 için *"ilk mini-boss"* diyordu; `docs/gdd.md` §8 ve
`docs/asset-listesi.md` ikisi de **BOSS 2 "Zindancı"** diyor. Satır
bayattı (mini-boss'lar B2 ve B3'te zaten geçti) — düzeltildi ve neden
düzeltildiği yazıldı.

### Bölüm 14 "Yankı'nın Kaynağı" — twist, BOSS 3, Katman 3 açılışı (30.08.2026)

`docs/yapi.md` B14: *"Rey anlar: Yankı lanet değil, aşağıdaki şeyin
sesi. Hep yardım ediyordu çünkü onu çağırıyordu."*
*Mekanik:* **Yankı tersine döner — açtığında düşmanlar da seni görür.**

**Bölümün işi bir refleksi kırmak.** On üç bölümdür oyuncunun eli o
tuşa gidiyor. Oda 1–2 bunu **son kez** doğruluyor; ara sahneden sonra
aynı tuş odanın tamamını uyandırıyor. Baştan kırmak yerine önce son
kez öğretmek: refleksin taze olması gerek ki ihanet hissedilsin.

**İhanet bölümde yaşamıyor.** Bayrak `SaveData.flags["sense_betrayed"]`,
mekanizma `PlayScene._update_betrayal`. Yani **B15–B18 hiçbir şey
yazmadan devralıyor** — "her bölüm bir satır eklemek zorunda" bu
projede üç kez hatanın şekliydi (kılıç verme, boss barı, yetenek geri
yükleme). Kısa bir gecikme var (24 kare): bir an bakmak ile açık
tutmak aynı şey olmamalı.

Ardo kapsam dışı değil: İz Sürme'yi açmak da ele veriyor. Aynı kural,
başka kurgu — onun twist'i *"sesler benim değil"* değil, **"izler
benim için bırakılmış"**.

**BOSS 3 "Kaynak"** (96×96, oyunun en büyük sprite'ı). Çürümüş Olan
Katman 1'in sınavıydı, Zindancı Katman 2'nin. Bu Katman 3'ün — ama bir
farkla: **onlar onun çocukları.** Öteki iki boss katmanını özetliyordu;
bu, katmanını **doğuruyor**.

Tezi iki satır taşıyor:

    Source.echo_visible = False    gerçeğini Yankı GÖSTERMİYOR
    Mimic.echo_visible  = True     yalanını GÖSTERİYOR

Yani Yankı'yı açan oyuncu ekranda siluetler görüyor ve hepsi yalan;
gerçeğini yalnızca gözüyle bulabiliyor. **Araç bozuk değil, senin
değil.** Ekran görüntüsüyle doğrulandı (`build/b14_tez.png`).

Oyuncuya dürüst bir işaret borçluyduk: suretler yarı saydam
(`render_alpha`, `Enemy`e genel alan olarak eklendi) **ve** titreşimli
— `CLAUDE.md` §10, bir şey asla tek kanalla anlatılmaz. Gerçek olanın
ayrıca yerde bir halkası var: süzülüyor ama odaya bağlı.

**Katman 3 burada açıldı.** Sessiz, Yankılayan ve Bölünen — üçü de
aylardır sanat+AI olarak hazırdı, ilk kez yerleştirildi. Her biri
kendi odasında ve sıra anlamlı: aracın eksiği → yalanı → oyuncunun
kendi becerisi.

Boss **ölmüyor, düşüyor**. `docs/yapi.md` B18 o şeyi finalde geri
getiriyor; burada yenilen bir suret. Bu ayrım bölümün sonunu bir zafer
değil bir **bilgi** yapıyor ve B15'in ("Yankı'yı kapalı oyna") sebebi
oluyor.

Zincirleme: **B13 → B14.** `docs/gdd.md` §7'ye Katman 3'ün sahneye
çıktığı not düşüldü.

### Bölüm 15 "Sessizlik" — gizlilik, mekanik #12: gürültü (02.09.2026)

`docs/yapi.md` B15: *"Yankı'yı kapalı oynamak zorundasın. Uyuyan sürü.
Koşarsan uyanırlar. **Tamamen dövüşsüz geçilebilir — ve daha iyi ödül
verir.**"*

Altı oda, 148 tile, 10 uyuyan. `src/systems/noise.py` (halka + alan),
`Enemy.alert_level/hear/wake/_investigate`, `src/scenes/chapter15.py`.

**B14'ün mirasını oynuyor, yeniden kurmuyor.** Duyuyu açmak menzildeki
herkesi uyandırıyor — bu `PlayScene._update_betrayal`, B14'te yazıldı.
B15 bu konuda **tek satır bile yazmıyor.**

#### Ayarlar hesapla değil ÖLÇÜMLE bulundu

İlk `NOISE_RUN = 0.60` aritmetikle seçildi: "adım ~50 pikselde bir gelir,
duyulma bölgesinde 6 adım olur, toplam 1.10 > eşik". Ölçünce **zirve
0,687** çıktı, yani koşmak kimseyi uyandırmıyordu — bölümün tek kuralı
sus olmuştu. Sebep: adım ~87 pikselde bir geliyor, bölgede **3** adım
var, 6 değil. `NOISE_RUN = 0.90`'da ölçüm 10/10 uyandırdı.

Aynı ders üçüncü kez: **B13'ün kapı penceresi, B12'nin fren hızı, B15'in
adım sesi.** Hepsinde ilk sayı akla yatkındı ve hepsinde yanlıştı.

`ALERT_DECAY` 0,005'te bırakıldı — hızlandırmak koşuyu duyulmaz yapıyor
(adımlar arası birikimi yiyor). Testin "2 saniye" barı keyfiydi ve
0,6'dan hesaplıyordu; artık eşiğin altından ölçülüyor ve bar
`DRIP_INTERVAL` (240 kare): damla bu bölümün metronomu, "bir damla
bekle" öğretilebilir bir kural.

#### Ekran görüntüsü bir okunabilirlik hatası yakaladı

Uyuyan düşman **dimdik ayaktaydı** — uyanıktan yalnızca kafasının
üstündeki 2×2 piksellik üç noktayla ayrılıyordu. Bütün bölümün kuralı
"uyuyan zararsız, uyanık tehlikeli" iken ayrım o kadar küçük bir işarete
biniyordu. `CLAUDE.md` §7 bunu zaten reddediyor (*"durum görsel olarak
okunur"*, *"siluet testi"*).

Düzeltme `Enemy.silhouette_scale()`'e yazıldı — tell şişmesinin zaten
kullandığı kanca, yani çizim tarafında iş yok ve **`asleep` koyan her
bölüm bunu bedava alıyor.** `SLEEP_SQUASH = (1.12, 0.72)`: uyuyan çöküp
genişliyor, uyanıklık arttıkça **doğruluyor** (oyuncu birinin kalkmakta
olduğunu görüp geri çekilebiliyor). Değer üç seçenek render edilip
bakılarak seçildi — 0,85 dik durandan ayırt edilemiyor, 0,55'te bacaklar
kayboluyor (`build/testshots/b15_squash_*`).

Davranış testleri bunu göremezdi çünkü hiçbiri görsel duruma bakmıyordu
— projedeki aynı kör nokta daha önce iki kez çökmeyle patladı.
`test_sleep_reads_in_silhouette` artık kuralı bağlıyor.

`step_water` PLANNED listesinden düştü: damla odası onu çalıyor — ayak
sesi olarak değil **metronom** olarak. Ses doğru sesti, beklediği
kullanım başkaymış.

Zincirleme: **B14 → B15.**

### Bölüm 16 "Sırt Sırta" — kaldırma, asist kombo, jest seçimi (02.09.2026)

`docs/yapi.md` B16: *"Ardo geri döner, havalı giriş. Ama bu sefer **Rey
de onu kurtarır.** Karşılıklı. Mekanik: En uzun team-up. Asist kombolar
zirvede. Bölüm sonu: kalp balonu."*

Yedi oda, 164 tile, 23 düşman (Katman 2 + Katman 3 birlikte — yeni
düşman yok, **yoğunluk** var). Zorluk 6.

#### Bölümün tezi tek satır

`Companion.self_recovers = False`. B6'dan beri yoldaş diz çöküp **kendi
kendine** kalkıyordu ve oyuncu onun için hiçbir şey yapmıyordu — B7'de
Ardo Rey'i aralıktan çekti, B9'da yukarı fırlattı, B12'de yolu işaretleyen
oydu. Oyuncu hep taşınan taraftı. Burada yoldaş **yalnızca sen
kaldırırsan** kalkıyor (`src/systems/rescue.py`, basılı tut).

Karar **örnekte** veriliyor, sınıfta değil: `Companion.self_recovers`
sınıf düzeyinde `True` kalıyor. Değiştirilseydi B6-B15'te yoldaş ilk
düşüşte yerde kalır ve ağırlık plakası bulmacası çözülemezdi.
`test_chapter16.py` bunu ayrıca kontrol ediyor.

#### Arda'nın iki kararı (02.09.2026)

1. **Jest seçimi kurulsun.** `docs/derinlestirme.md` §3.3 onu tarif
   ediyor ve dört andan biri olarak B16'yı adıyla anıyor — ama B7 ve B8
   onsuz yazılmıştı. `src/ui/gesture.py` + `balloon.py`'ye üç yeni ikon.
   B18 sistemi bedava alıyor.
2. **Yoldaş kendi kalkamasın, ama bir sinematikle öğretilsin.** Bu benim
   uyardığım riski kapattı: öğretilmemiş bir mekanik oyuncuyu bölümün
   yarısında yoldaşsız bırakırdı. Üç sinematiğin ortadakinin tek işi bu.

#### Üç sinematik, üçü de oynanan karaktere göre

    kapi     DÖNÜŞ   yalnızlığı bitiriyor — kurtarılan sensin
    dusus    KALDIR  mekaniği öğretiyor — kurtaran sensin
    cikis    KALP    jest seçimi ve kapanış

Fark bir palet değişimi değil: **Ardo ağır** (düşüşte toz, 4.2 sarsıntı,
`land_hard`), **Rey hafif** (2.1 sarsıntı, ama kolyeden mor bir flaş).
Aynı koreografi, iki farklı kütle.

Kalp balonu **üç seçimde de** çıkıyor (`docs/yapi.md` bağlayıcı); değişen
kimin gösterdiği: elini uzat → eller birleşiyor, başını salla → kalp
ikisinin arasında, geri çekil → o yine gösteriyor ama sen bakmıyorsun.
Yanlış cevap yok.

#### Ekran görüntüsü üç hata daha yakaladı

1. **Sahne yoldaşı hiç güncellemiyor ve çizmiyordu.** `PlayScene` bunu
   yapmıyor — B6 ve B9 da aynı satırı kendi yazıyor. Yoldaş donmuş
   duruyordu, yer çekimi bile işlemiyordu (`body.grounded` hep False) ve
   bu yüzden kaldırma **hiçbir zaman** mümkün olmuyordu. Testler yakaladı.
2. **Sinematik neredeyse tamamen siyahtı.** Çözüm karanlığı azaltmak
   değil ona bir **kaynak** vermek oldu: duvar meşaleleri + `add_light`.
   İlk denemede ışık havuzunu elle dikdörtgenlerle çizdim, ekran hatası
   gibi okudu — sistem varken elle taklit etmek yanlıştı.
3. **Diz çökmüş yoldaş dimdik duruyordu.** `_animate` `"hurt"`
   oynatıyordu; o bir *irkilme* pozu. `"death"` ("yere yığılma") doğru
   duruş — kurgu değil **duruş** adı. B15'teki uyuyan düşman hatasının
   birebir aynı şekli: durum siluete girmiyordu.

Ayrıca "nod" ikonu 7×7'de okunmayan bir kümeydi (çift aşağı çevron
oldu) ve jest balonları yoldaşın kafasına biniyordu.

#### `on_companion_attack` imzası KORUNDU

Asist bayrağını kancaya ikinci parametre olarak eklemek doğal
görünüyordu ama `on_companion_attack` B6/B7/B8/B9'da zaten tanımlı ve
dördünü de tek bölümün özelliği için değiştirmek gerekirdi. Bayrak
`Companion.last_swing_assisted`da duruyor. "Her bölüm bir satır eklemeli"
bu projede bir hatanın şekli.

Zincirleme: **B15 → B16.**

### Bölüm 17 "İkili Kule" — ikili kontrol, tutulan kapılar (02.09.2026)

`docs/yapi.md` B17: *"Ayrı yollardan tırmanış, karakter arası geçiş.
Bulmaca: Biri kolu tutar, diğeri geçer. **Sonra tersi.**"*

Tek kule 26×48, ortadan iki tile'lık bir bölmeyle ikiye ayrılmış. Beş
kat + zirve, altı kapı, sıfır düşman (`docs/gdd.md` §11 B17'yi dövüş
döngüsünü bilerek kıran dört bölümden biri sayıyor).

#### Mimariyi belge zaten yazmıştı — ve doğruydu

`docs/yapi.md:119`: *"iki `Player` nesnesi, aktif olanı `active_player`
işaretçisiyle değiştir. Mevcut kodun büyük kısmı yeniden kullanılır."*

Ölçtüm: `scene.player` dışarıdan **yalnızca iki yerde** okunuyor, 51
kullanımın hepsi `PlayScene` içinde. İşaretçiyi çevirmek kamerayı,
HUD'u, düşman hedeflemesini ve kayıt yazmayı **birlikte** çeviriyor.

Pasif oyuncu durdurulmuyor, `NEUTRAL_INPUT` ile sürülüyor —
`Player.update`'in girdiye tek girişi var, tek satır yetti. Bu bir
ayrıntı değil **bulmacanın temeli**: plakada bırakılan karakter orada
durmaya devam ediyor.

#### Arda'nın iki kararı

1. **Kapılar basılı tutulduğu sürece açık.** `latching` bayrağı
   eklendi, B6 varsayılanı aynen korundu. Hapsolma riski iki yerden
   kapalı: kapı sütununda biri dururken kapanmıyor, ve kule yukarı tek
   yön.
2. **Geçiş tuşu Y.** Arda "F boşta mı?" diye sordu — değil, `ECHO_ASK`
   onu kullanıyor. Kolda Back düğmesi `COMPANION_WAIT` ile
   **paylaşılıyor**: sekiz düğmenin sekizi de dolu ve boş bırakılsaydı
   B17 kolla kutudan çıktığı gibi oynanamazdı.

`tests/test_settings.py` doğru yakaladı: 15 satır 14 yuvaya sığmıyordu.
`CONTROL_ROWS` 7→8.

#### Yazarken çıkan tasarım hatası

İlk tasarım son kata **iki plaka** koyuyordu. Yazarken görüldü: iki
karakter var ve ikisi de plakadaysa **geçecek kimse kalmıyor** —
bulmaca çözülemezdi. Yerine geçen şey zaten belgede yazıyordu: zirvede
çıkış sol şaftta, önündeki kapıyı sağdaki karakter tutuyor. Bölüm
**"biri kapıyı tutarken öteki çıkıyor"** görüntüsüyle bitiyor.

#### Haritada iki gerçek hata

1. **Katlar tamamen doluydu** — çıkıntıda duran karakter yukarı
   zıplayınca tavana çarpıyordu, kule hiç tırmanılamıyordu.
2. **Geçit çıkıntı kadar genişti** — karakter delikten geçiyor, üstünde
   boş hava buluyor, geri düşüyordu.

Ayrıca kapı yüksekliği çıkıntının 2 tile üstüne çıkarıldı: apeks
kapının tepesiyle aynı hizadaydı, üzerinden atlanabilirdi.

#### Ulaşılabilirlik iki ayrı şaft olarak doğrulanıyor

Her şaft **kendi doğumundan** ayrı doğrulanıyor, öteki "bilerek
erişilemez" sayılıyor, ve kapılar **açık** haritayla bakılıyor — araç
geometriyi soruyor, bulmacayı değil. 70 + 70 nokta.

Zincirleme: **B16 → B17.**

### ★ Bölüm 18 "Son" — BOSS 4, susturma, kapanış (02.09.2026)

`docs/yapi.md` B18: *"Yaratık, Yankı'yı kullanarak Cemo'nun sesiyle
konuşur. Rey sesi susturmayı seçer — sessizlikte, **yardımsız**
savaşır. Kazanır. Cemo kurtulur. Gün ışığı. Rey kolyeyi Cemo'ya geri
takar, Ardo arkalarında. Rey'in kafası ilk kez sessiz."*

Zorluk 9 — oyunun en zoru. Üç bölge, beş sinematik, sıfır normal
düşman (tek düşman Çağıran).

#### Finalin tezi MEKANİK

    Yankı açıkken Çağıran ölmüyor.

On sekiz bölümdür Yankı oyuncunun aracıydı: görüş, hasar, ipucu. B14
onun bir çağrı olduğunu söyledi. B18 bunu bir **kurala** çeviriyor —
oyuncunun kendi aracı düşmanı ayakta tutuyor. Canı bitiyor, yaratık
diz çöküyor, sonra kalkıyor.

Kazanmanın tek yolu sesi susturmak (`[K]` basılı tut, 120 kare, geri
alınamaz) ve susturmak görüşü de hasarı da götürüyor. Belgenin
"yardımsız" kelimesi böylece bir anlatım değil bir **oynanış**.

`call` hamlesi Cemo'nun sesiyle bir **yem** koyuyor: yaklaşan oyuncu
hasar alıyor, ama yeme vurulamıyor. Sustuktan sonra `call` boş
dönüyor — yaratık çağırmaya devam ediyor ama artık kimse duymuyor.

#### İki ölüm yolu, bir unutulmuş kanca

Uçtan uca oynatınca çıktı: `take_damage` ve `die()` ayrı ayrı
yazılmıştı ve `die()` sahne kancasını çağırmıyordu. Gerçek yol o —
`Actor` can sıfıra inince `die()` çağırıyor. Sonuç: yaratık diz
çöküyordu ama **susturma hiç açılmıyordu**, yani bölüm
bitirilemiyordu. Finalin bitirilemez olması yapılabilecek en pahalı
hataydı ve testler değil **oynamak** yakaladı.

Düzeltme `_kneel()` — iki yol da oradan geçiyor. B16'daki
`Companion._stand` ile aynı ders: iki çıkışı olan her şeyin tek gövdesi
olmalı.

#### Kapanış dört bayrağı okuyor

`ch15_ghost`, `ch16_lifted`, `ch16_gesture`, `ch17_tidy`. Hiçbiri
kapanışı **kilitlemiyor** — değiştirdikleri şey kimin nerede durduğu.
Özellikle `ch16_gesture`: B16'da geri çekildiysen Ardo son panelde üç
adım geride duruyor (44/62/88 px). Ceza değil; iki bölüm önce verilmiş
bir cevabın hâlâ duruyor olması.

Ve **vinyet yok**. On sekiz bölümdür ekranın kenarında duran Yankı
karartması kalktı; *"Rey'in kafası ilk kez sessiz"* cümlesi bir
replikle değil o karartmanın yokluğuyla söyleniyor.

#### Bölüm sonu ekranı YOK

Öteki on yedi bölüm `ChapterEndScene` açıyor. Final açmıyor: oyunun
son dövüşünden çıkıp bir istatistik paneli görmek anın ağırlığını
alırdı. Sayılar jeneriğe taşındı (`credits.path_*`) ve orada bir puan
değil bir **hatırlatma** oluyorlar.

#### Render edilip bakılarak düzeltilen üç şey

1. **Açığa çıkma sahnesi neredeyse tamamen siyahtı** — silüet `void`
   rengiyle karanlık zemine çiziliyordu. Çözüm silüeti aydınlatmak
   değil **arkasını** aydınlatmak: yaratık hâlâ karanlık ama artık bir
   şeyin önünde duruyor.
2. **Ortak arka plan çok karanlıktı** — bir ton yukarı alındı.
3. **Jenerik yazısı görünmüyordu** — `ink` rengi karanlık zeminde
   kayboluyordu. Sahne hem çok aydınlık hem çok karanlık bölgeler
   taşıyor, yani tek düz renk her yerde okunamaz: açık renk + kontur.

Zincirleme: **B17 → B18 → Şafak → ana menü.**

### Tester sürümü nasıl hazırlanır (02.09.2026)

```
python -m PyInstaller "Legend of Rey.spec" --noconfirm --clean
cp OKU-BENI.txt dist/
```

İkinci satır **unutulmamalı**: `OKU-BENI.txt` tester'ın okuduğu tek
belge ve PyInstaller onu kopyalamıyor. Bir süre yalnızca `dist/`
içinde duruyordu — `dist/` gitignore'da olduğu için sürüm kontrolünde
yoktu ve bir silmede kaybolacaktı. Artık kök dizinde tutuluyor,
derlemeden sonra elle kopyalanıyor.

`dist/` içinde exe **açık kalırsa** derleme `PermissionError` veriyor
(Windows dosyayı kilitliyor). Önce süreci kapat:
`Get-Process "Legend of Rey" | Stop-Process -Force`

Exe **bölüm adı argümanı alıyor** — testte en çok işe yarayan şey:
`"Legend of Rey.exe" bolum18`. Geçerli 51 ad `main.py` `SCENES`
içinde; yanlış ad yazılınca liste basılıyor.

### Kapanış taraması — belgeler gerçekle hizalandı (02.09.2026)

Oyun bitince tüm proje baştan tarandı. Kod sağlamdı (42 paket yeşil,
sıfır TODO, sıfır yetim modül); **bayat olan belgelerdi.**

#### Bulunan ve düzeltilen

| Ne | Durum |
|---|---|
| `DEVIR.md` §9'un yarısı | 11 madde çoktan kapanmıştı, "açık" yazıyordu → yeniden yazıldı, kanıt tablosu eklendi |
| `CLAUDE.md` §14 | Faz 0–9 hepsi işaretsizdi, hepsi bitmişti → işaretlendi |
| `assets/REGISTRY.md` | "Müzik yok" diyordu (9 parça var), düşman rolleri "AI yok" diyordu (10 AI var), balon ikonları hiç kayıtlı değildi |
| `docs/asset-plani.md` · `asset-listesi.md` | "32 renk" (37), "Türkçe karakter eksik" (var), eski yüz kuralı |
| `docs/yapi.md` · `gdd.md` | Tamamlanma notu yoktu |
| 35 kullanılmayan import | 22 dosyada, silindi |
| Ana menüde gri **EKSTRALAR** | Kaldırıldı |

#### Kayıt üreticiden gelir, elle yazılmaz

`assets/REGISTRY.md`'yi elle düzeltmek yanlış olurdu — `tools/registry.py`
üretiyor. Araç düzeltildi ve müzik/ikon tabloları artık **kaynaktan**
üretiliyor (`music.TRACKS`, `balloon.ICONS`), yani bir daha bayatlayamaz.
Aynı ders `palette.COLORS` sayımında zaten uygulanmıştı.

#### EKSTRALAR neden kaldırıldı

`menu.py`'nin iki satır yukarısında zaten şu yazıyordu: *"Kayıt yoksa
görünmez — gri değil, YOK."* Aynı ölçüt EKSTRALAR için de geçerli:
içeriği yok, o hâlde satırı da olmamalı. Kalıcı gri bir satır oyuncuya
hiçbir şey öğretmiyor.

## 9. AÇIK KALANLAR

**02.09.2026'da baştan tarandı.** Yarısı çoktan kapanmıştı ama
kapandığı buraya yazılmamıştı — o yüzden liste yeniden yazıldı.
Kapanmış maddeler kanıtıyla duruyor; bir daha "acaba yapıldı mı"
diye bakılmasın.

### Bilinçli kararlar — yapılmayacak

Bunlar eksik değil, **karar**. Yeniden açılmasın diye gerekçeleriyle:

1. **B1/B2'de gerçek ışık yok.** Işık B3'ün mekaniği
   (`src/systems/light.py`, B3/B11/B13'te kullanılıyor). Geriye dönük
   eklemek iki yerleşik bölümün hissini sebepsiz değiştirir —
   `CLAUDE.md` §12: *"tasarım belgesindeki sayısal değerleri sessizce
   değiştirmek"* yasak, aynı ruh.
2. **`intro.py` hâlâ eski dilde.** Ardeko logosu; `StagedScene`
   karakter sahnelemesi için var, logoda sahnelenecek karakter yok.
   Öteki **14 ara sahnenin hepsi** yeni dile geçti.
3. **9-slice tileset yok.** Mevcut dikdörtgen blok tasarımı için
   gerekmiyor.
4. **B3'ün "5 yuva" ödülü basitleştirilmiş.** Belge "ısıyla açılan
   gizli kapı" tarif ediyor, kodda kutlama + toast var. Yerleşik bir
   bölüme yeni içerik eklemek `CLAUDE.md` §3'e göre sıraya bağlı ve
   sırası geçti.
5. **`tools/reachability.py` Bölüm 5'i yalnızca KURU doğruluyor.** BFS
   suyu bilmiyor; "su yüzeyi platformdur" denendi ve yanlış çıktı
   (yüzmek yüzeyde yürümek değil). Su yolu `tests/test_chapter05.py`
   içinde **gerçek fizikle** oynatılıyor. *Aynı desen ileride bir
   mekanik BFS'e sığmadığında tekrar kullanılmalı: aracı zorlama,
   testi yaz.*
6. **`_prototype/` referans, ASLA import etme.** İçinde işe yarar
   fikirler var (parallax, post-fx, ışıklandırma, tile üreteci).

### Gerçekten açık

**08.09.2026'da güncellendi.** Bu liste 02.09'da yazılmıştı ve o sırada
paralelde yürüyen Kalachev/korku hattını görmüyordu; merge sonrası
eksik kaldı.

7. ~~Kalachev'in yerleştirmesi yarım~~ — **kapandı (08.09.2026).**
   Sekiz maddenin sekizi de yazıldı; son ikisi B18'in üç fazlı finali
   ve kapanıştaki bakış. Ayrıntı §0.1.

   *Eski hâli:* **Yalnızca B18 kaldı.**
   08.09.2026'da yedi madde yazıldı: B4 (kamp anlamı), B5 (ilk
   görüş), B6 (tanışma — Ardo'nun kurtarılma anı), B10 (tuzağı
   kırar), B12 (yedinci iz — "iki çift ayak izi"), B13 (Zindancı
   dövüşü, faz 1'de yaralanır ve yara **kayıtta kalır**), B15
   (uyuyan sürünün arasında, sessiz). Kalan tek madde **B18** —
   üç fazlı final ve ölümü; belgenin kendi ölçüsünde "Büyük" ve
   şu anki finalin gerçek bir yeniden yazımı. **Önce oynanmalı.**

   *Eski hâli:* **★ Kalachev bölümlere YERLEŞTİRİLMEDİ.** `docs/kalachev.md` §9'un
   sırası: sprite → AI → B4 düzeltmesi. İlk ikisi yazıldı
   (`d91135b`, "KALACHEV 1/3"), üçüncüsü ve asıl yerleştirme
   (B5/B10/B13/B15/B18) bekliyor. **Yarım kalmış en büyük iş bu** —
   sprite ve AI var ama karakter hiçbir bölümde görünmüyor.

8. ~~Korku katmanının 11 maddesinden 2'si bağlanmadı~~ —
   **kapandı (08.09.2026).** 5.5 Zindan Değişiyor
   (`PlayScene._update_room_drift` + `DecalField.claw`) ve 6.1
   Jumpscare (`src/systems/jumpscare.py`, B14'ün ihanet anında).
   `PLANNED` ses listesi korku için **boşaldı**.

9. **Tam ekran her zaman BİRİNCİ monitörde açılıyor.** pygame-ce
   2.5.8 pencerenin hangi ekranda olduğunu sormanın bir yolunu
   vermiyor (`get_desktop_sizes` yalnızca boyut döner,
   `set_mode(display=…)` bu SDL/Windows bileşiminde pencereyi
   taşımıyor — ikisi de ölçüldü). Kütüphane bunu açarsa
   `window_origin()` tek noktadan düzeltilir.
10. **Baştan sona oynanış testi yapılmadı.** Sistemler doğru, testler
   yeşil — ama dört saatlik akışın *ritmi* ölçülmez. **Kalan en
   değerli iş bu.**
11. ~~`docs/asset-plani.md` ve `docs/asset-listesi.md` sayıları
   bayat~~ — **kapandı (08.09.2026).** İkisine de **§Z GERÇEKLEŞEN**
   bölümü eklendi: plan sayısı ile ölçülen sayı yan yana, ve sayıları
   yeniden üreten komutlar. En büyük iki fark — 40 elle çizilmiş
   panel hiç üretilmedi (yerine `staging.py`, 18 sahne, 186 `Panel`)
   ve boğuk ses için ikinci bir dosya seti tutulmadı (sesler zaten
   kod). Plan metinleri **tarihsel kayıt** olarak duruyor.

### 02.09.2026'da kapandığı doğrulananlar

Aşağıdakiler listede "açık" duruyordu; tarandı, **kapalı** çıktı:

| Eskiden | Durum | Kanıt |
|---|---|---|
| Katman 2'de sadece Kalkanlı'nın AI'ı var | **kapalı** | 10 AI, `tests/test_enemies.py` her birinin `gdd.md` §7 cümlesini ölçüyor |
| Ardo'nun oynanışı Rey'in aynısı | **kapalı** | `src/systems/tracking.py` — aynı tuş, zıt bilgi |
| Tuş yeniden atama arayüzü yok | **kapalı** | `bindings.py` 14 girdi + Ayarlar → Tuşlar sekmesi |
| B1-B6 ara sahneleri eski dilde | **kapalı** | 14 ara sahnenin 14'ü `StagedScene` (yalnızca `intro.py` hariç, madde 2) |
| Bölüm 2'nin ödülü eksik | **kapalı** | `src/ui/weapon_choice.py` |
| Checkpoint yok | **kapalı** | `PlayScene.restart()` odanın başından |
| Müzik yok | **kapalı** | `assets/audio/music/` — 9 parça, `music.py :: TRACKS` |
| `music_hush` doldurulup okunmuyor | **kapalı** | `music.py:140` okuyor |
| EKİPMAN menüde kapalı | **kapalı** | `src/ui/equipment.py` — duraklat menüsü + Tab |
| Boss kapısı + anahtar | **kapalı** | `src/world/keydoor.py`, B2/B3 |
| `docs/asset-plani.md` "Türkçe karakter eksik" | **kapalı** | tam Türkçe seti, `font_data.py` |

**EKSTRALAR** ana menüden **kaldırıldı** (02.09.2026): kalıcı gri bir
satır oyuncuya hiçbir şey öğretmiyor ve `CLAUDE.md` §9'un kendi kuralı
zaten *"kayıt yoksa DEVAM ET görünmez (gri değil)"* diyor.

---

## 10. GİT

Uzak depo: `https://github.com/Ardeko/Legend-Of-Rey.git` · dal: `main`

> **`git push` bu ortamda ÇALIŞMIYOR** — kimlik doğrulama yok
> (`fatal: could not read Username for 'https://github.com'`). Commit'ler
> yerelde birikiyor. Başka bir makineden ya da kimlik bilgisi girilmiş
> bir oturumdan push gerekiyor. **Devralan oturum bunu önce kontrol
> etsin:** `git log origin/main..main --oneline`

Eski motor `v2.1` etiketinde. Commit mesajları **niçin** öyle yapıldığını
anlatıyor — bir davranışı değiştirmeden önce ilgili commit'e bakmakta
fayda var.

Commit'lenmiş hiçbir şey kaybolmaz: `git log --oneline --all`,
`git reflog`.

Commit mesajları Türkçe ve şununla bitiyor:
`Co-Authored-By: Claude Opus 5 <noreply@anthropic.com>`

---

## 11. ÇALIŞMA DÜZENİ

1. `CLAUDE.md`'yi oku, sonra bu dosyayı, sonra `docs/`'tan ilgili belgeyi
2. Büyük işte **önce plan sun** (Arda tam yetki verdi ama plan yine iyi
   fikir — bir özellik 20 karar noktası içerir)
3. Kodu yaz
4. **Çalıştır ve kanıt göster** — test çıktısı, komut, **ekran görüntüsü**.
   "Çalışıyor" deme, göster.
5. Ne yaptığını özetle, açık kalanları söyle
6. **Bu dosyayı güncelle** (Arda'nın açık isteği, 23.08.2026)
7. Sıradaki işe geç — Arda "sormadan devam et" dedi

**Sandbox'ta çalışmayan bir adım varsa görevi "tamamlandı" ilan etme.**

### Efor kademesi (Arda'nın sorusu üzerine, 23.08.2026)

- **Max** — varsayılan. Tek şeritli görsel/tasarım döngüsü (sprite yaz →
  çiz → bak → düzelt) burada en verimli.
- **Ultracode** (xhigh + çok-ajanlı paralel dağıtım) — yalnızca
  **parçalara ayrılıp doğrulanması gereken geniş iş** için: Katman 2
  düşman AI'ları (4 bağımsız dosya), Bölüm 6 (team-up + ilk büyük boss),
  18 bölüm bittikten sonra bütünsel denge geçişi.
  *Bölüm 4 ve 5 bu listedeydi, ikisi de Ultracode'da yapıldı ve bitti.*
- Bu projede fan-out'un gerçek riski var: her alt-ajan **soğuk başlıyor**
  ve bu repo bağlayıcı geleneklerle dolu (37 renk paleti, zincir-adı
  tuzağı, Türkçe yorumlar, kare tabanlı zamanlama, sıra kuralı). Bağlam
  kaybı bu projedeki hataların ana kaynağı oldu.
