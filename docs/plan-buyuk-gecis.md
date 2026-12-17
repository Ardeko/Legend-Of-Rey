# PLAN — Büyük geçiş: hatalar, Yankı 2.0, ekonomi, yan görevler, UX/UI, görsel

**Ardeko Studios · 11.12.2026 · Arda'nın isteği:**

> *"Oyuna full hakim olman, sonra internetten araştırma yapıp oyunun grafik
> ve animasyonlarını triple-A kalitesinde geliştirmen. UX/UI'ın ultra iyi
> olmasını istiyorum. Oyundaki bozuk ve sıkıntılı yerlerin giderilmesi ve
> oyunun gelişmesi. Hikâyenin akışına ve oynanış eksikliğine göre eksik
> görev varsa ekle. Oynanış mekaniklerini geliştirecek fikirlerin varsa
> onları da yap. Şu an Yankı çok kullanışlı değil mesela."*

Bu belge bir **yol haritası**. Her faz kendi içinde test kanıtıyla kapanır;
durum sütunu güncel tutulur. Bağlayıcı değerler (`CLAUDE.md` §7 dövüş, §4
teknik, 37 renk palet) **değişmez** — hepsi bu planın sınırları.

---

## 0. Nasıl ölçüldü

- `CLAUDE.md`, `DEVIR.md`, `docs/` okundu; 66/66 test betiği yeşil başladı.
- 11 sahnenin başsız ekran görüntüsü alındı ve **bakıldı**
  (`build/testshots/audit/`).
- İki salt-okur denetim: *hikâye/görev boşlukları* ve *ilerleme/UI hataları*.
  Bulgular aşağıda, her biri kodda doğrulandıktan sonra düzeltildi.
- Araştırma (web): 2D aksiyon oyunlarında derinlik katmanları (uzak / aksiyon
  / ön plan, mesafeyle azalan detay), Dead Cells'in değer hiyerarşisi (oyuncu
  sıcak ışıkta, çevre soğuk), biyom başına paralaks kimliği, can barında
  "hayalet şerit" (son hasarın gecikmeli izi), kusursuz kaçınmada net geri
  bildirim (Bayonetta'nın Witch Time'ı).

---

## FAZ 0 — Güvenlik ✅

| İş | Durum |
|---|---|
| `tools/shot.py`, `measure_jump.py`, `panel_list.py` oyuncunun **gerçek kaydına yazıyordu** (bölüm sahnesi açılışta `_stamp_progress`). Üçü de artık varsayılan olarak geçici `LORE_SAVE_DIR` kullanıyor | ✅ ölçüldü: çekim öncesi/sonrası `save1.json` SHA-256 aynı |
| Bu oturumda o yolla B3'e çekilen kayıt B11'e geri alındı | ✅ |

## FAZ 1 — Kayıt ve ilerleme bütünlüğü

"Oyun oturumda doğru, kayıt yanlış" sınıfı (`DEVIR.md` §6.26).

| # | Hata | Durum |
|---|---|---|
| 1 | **Gizli sayacı** `+=` ile birikiyordu: tekrar oynamak şişiriyordu, B5–B17 toplamı hiç yazmıyordu → menüde *"Gizli 4/2"*. Artık `systems/secrets.py`: bölüm başına en iyi sonuç, toplam oda verisinden (14) | ✅ `tests/test_secrets.py` |
| 2 | **B7–B17 altını kayda girmiyordu** (yalnız özet ekranında). B15/16/17 bonusları da. Artık tek kapı: `PlayScene.award_gold` | ✅ `tests/test_progress_integrity.py` |
| 3 | **Yankı kademesi hiç kaydedilmiyordu** — ölüm cezası `restart`'ta geri alınıyordu | ✅ aynı test |
| 4 | **Ölüm sayacı hiç artmıyordu** — herkes epilogda "hiç düşmeden mi döndün?" duyuyordu | ✅ |
| 5 | **Oynanan süre** yalnız son ölümden sonrasını sayıyordu; B1/epilog hiç saymıyordu. Artık her kare | ✅ |
| 6 | **Yetenek kilidi diske yazılmıyordu** (ölüm retry'ı geri alıyordu) | ✅ |
| 7 | "Yankı cezası: kapalı" ve "Alınan hasar" ayarları **hiçbir yerde okunmuyordu** | ✅ ikisi bağlandı |
| 8 | B16/B17 özet satırı "Sessiz geçiş" yazıyordu | ✅ `bonus_label_key` |
| 9 | Konuşmacı adı kutunun üstünde **arka plansız** dünyaya çiziliyordu (B16'da düşmanın üstünde) | ✅ kutuya bağlı sekme |
| 10 | Ölüm ekranı metni panelden taşıyor (EN 305 px / 190 px); B1/B9/B12/B17 oda kaydı tutmuyor → "odanın başından" sözü yalan; B9 güven sahnesi her ölümde tekrar | ✅ metin satıra sarılıyor, panel ve başlık yukarı büyüyor; oda kaydı yoksa *"bölümün başından"* yazıyor. B9: `boost` bayrağı öğretildiği an yazılıyor, `PlayScene.carried_flag_keys` ölümden taşıyor (`tests/test_save_gaps.py`) |
| 11 | Sandıklar ve boss ödülü DEVAM ET sonrası yeniden toplanabiliyor (B2–B6, kısmen doğrulanmadı) | ✅ `LootLedger` kayıt bayrağında (`loot:bN`): açılan sandık, tek seferlik ödül, altını alınmış düşman. Altınla **aynı anda** yazılıyor (`award_gold`) ve kontrol noktasında; tılsımı kayıtta olan sandık açık doğuyor (`tests/test_loot_persist.py`) |
| 12 | `auto_combo`, `damage_numbers`, `ui_scale` ayarları menüde var, etkisiz | ✅ 17.12.2026 (Faz 5 satırları): üçü de bağlandı, `tests/test_ui_settings_live.py` |
| 13 | `THROW` (R) yeniden atanamıyor ve ölüyken R'ye sabit bağlı | ✅ Ayarlar > Tuşlar'da; kolda R3 (eskiden kolla **hiç** atılamıyordu). Ölüyken sahnedeki anında R sıfırlaması kalktı; ölüm ekranı FIRLAT eylemini okuyor, ekran belirdikten sonra |
| 14 | İpucu kartları hep klavye etiketi gösteriyor; kart gövdesi 2×22 karakterde kırpılıyor | ✅ 17.12.2026: etiket son kullanılan cihazın atama tablosundan ve **her karede** (`PlayScene.action_label`; kart açıkken kola geçen oyuncu kol düğmesini görüyor). Gövde kırpılmıyor, kart satır sayısına göre uzuyor — iki tuşlu etikette ("Shift / Ctrl") 11 gövdenin son kelimesi düşüyordu (TR 5, EN 6) |
| 15 | `best_combo` B8/9/12/15–18'de güncellenmiyor; `chapters_cleared` yalnız B2–B4 | ✅ tek kapı `chapter_end.record_finish` — bölüm sonu ekranı çağırıyor, ekransız B18 de. On bölümdeki kopyalar silindi |
| 16 | "Kaydedildi" bildirimi 6 karelik geçişte kayboluyor | ✅ ana menü *"İlerleme kaydedildi"* yazıyor (yeşil); yedekten dönüş uyarısı öncelikli |

## FAZ 2 — Yankı 2.0 (oynanış)

**Teşhis (ölçüldü):** Yankı bir bedel (ekran kararır, hasar ×1.25) karşılığında
dövüşte **hiçbir şey** vermiyordu. 480 px ekranda 260 px görüş, zaten görünen
düşmanları gösteriyordu; açınca düşmanlar **dolgun mor bloklara** dönüşüp tell
pozunu örtüyordu. B3'ten sonra Yankı'nın bulabileceği kırılabilir duvar yok;
soru sorma (F) oku hep sağı gösteriyor (pusulaya hedef verilmiyor); yalanlar
deftere yazılıyor ama yakalanamıyor.

`gdd.md` §3: *"Rey bilgiyle avantaj kurar."* Kazançlar bedelin **içinde**:

| İş | Ne | Durum |
|---|---|---|
| **Önsezi** | Yankı açıkken tell'deki düşmanın **vuracağı yer** dolan bir şeritle görünür (nereye + ne zaman). BERRAK hemen, BULANIK yakında ve geç, SESSİZ hiç. Sessiz düşman gösterilmez; kutusunu kendi kuran düşman (ok, patlama, boss) yanlış yer göstermemek için gösterilmez | ✅ |
| **Yankı Anı** | Yankı açıkken bir vuruşun **içinden** kaçınmak: düşmanlar 40 kare yarı hızda (BULANIK 20), saldıran 90 kare **AÇIK** (vuruşlar ×1.5, başında elmas), bir kaçınma şarjı geri. Kaçınılan vuruş dokunulmazlık bitince yakalayamaz. 90 kare bekleme | ✅ `tests/test_echo_moment.py` |
| Kontur görünümü | Siluet artık sprite'ın kendi konturu + çok hafif iç dolgu — düşman okunur kalıyor | ✅ |
| Tanıtım | İki mekanik kartı (çizilmiş ikonlu), **sakin anda** açılır — kavgada değil | ✅ |
| Soru pusulası | Kolye artık bölümün **çıkışını** gösteriyor (`PlayScene.compass_goal`, bölüm ezebilir; Ardo'da ve B1'de kolye gelmeden yok). F'nin cevabı **yatay ok**: doğru ve eksik cevap kolyenin yönünde, yalan **tersinde**. Yalanın yönünde 96 px yürüyen ve kolyenin tersini gösterdiğini gören oyuncu yalanı **yakalar** (`catch_lie` → Yankı susar). Kalp atışı da ilk kez çalıyor (çıkışa 420 px) | ✅ `tests/test_echo_compass.py` |
| Erişilebilirlik | Ayarlar → Oynanış → **Yankı tuşu: Basılı tut / Aç-kapa**. Aç/kapa aynı bedeli ödüyor; Yankı susarsa mandal kendiliğinden düşüyor. Sekme 10 satıra çıkınca satır aralığı nota çarpmayacak kadar daralıyor | ✅ `test_echo_compass.py` §5 |
| Bulunacak şey | Yan görev 1 (Cemo'nun İşaretleri) Yankı ile görülür; Muhafız Kasası B6 gizli mühür | ✅ Faz 4 |

Bağlayıcı değerler değişmedi: tell ≥14, kaçınma 6/18, karşı vuruş 9, hitstop.
Yavaşlama yalnız **düşman güncellemesini** seyreltiyor.

## FAZ 3 — Ekonomi (`docs/ekonomi-uretim.md` sözleşmesi)

Belge bağlayıcı ama kodun çoğu yok: altının harcanacağı yer yok.

| İş | Belge | Durum |
|---|---|---|
| Düşman altını 3–8 × **combo çarpanı** (o da hiç okunmuyordu). Sikkeler saçılır, 22 kare asılı kalır, oyuncuya akar (`src/world/coins.py`). Çağrılmış düşman (`Enemy.summon_minion`) ve boss saçmaz — boss kavgası altın çiftliği olmasın | §1 | ✅ `tests/test_enemy_gold.py` |
| Ölünce altının %30'u yerde kalır, geri alınabilir | gdd §5 | ✅ **Arda (16.12.2026): "yeniden doğanlar altın düşürmesin".** `src/world/gold_cache.py`: %30 **son ayakta durulan yerde** yığın (çukura düşen oyuncunun altını boşlukta kalmasın), %70 ölümü atlatıyor; `LootLedger` yeniden doğan düşmanın (tür + doğum noktası) ve açılmış sandığın altınını sıfırlıyor, boss/erzak altını bölüm başına bir kez (`award_gold_once`). Alınmadan yeniden ölünürse yığın kaybolur. Ölüm ekranı düşeni söylüyor. Yan bulgu: B2 arenasında ölen oyuncu boss altınını alıyordu — düzeltildi. `tests/test_death_gold.py` |
| Yankı onarımı (120) gezgin bekçinin tabağında — yalnız Rey'de; berrak kademede satılmıyor | §1 | ✅ `tests/test_echo_repair.py` |
| Tezgâhta tılsım | §1 | ✅ Codex `gpt-6.3-astra` (16.12.2026): her durağın kendi tabağı (`merchant._SPECIALS`), tılsım tek seferlik, tezgâh sayfalı + açıklamalı. B3 sahnesi de `merchant.offers_for`'dan okuyor. `tests/test_shop_variety.py` |
| Tılsım havuzu: 2 → 8 (Derin Sadak, İlk Kıvılcım, Kerkenez, Demir Düğüm, Kısık Ses, Son Köz) | gdd §6 | ✅ Codex. Yan bulgu: kayıttaki tılsımlar bölüm girişinde **takılmıyordu** (B2'nin Kanlı Bileği B3'te etkisizdi) — `charms.equip_saved` bağlandı |

## FAZ 4 — Yan görevler (hikâye denetiminden) ✅ (16.12.2026)

Kural: yeni bölüm yok; mevcut oda/NPC/mekanik üzerine. Ödül altın değil
(altın Faz 3'e kadar boşa gidiyor) — tılsım, yetenek puanı, hikâye.

Çekirdek: `src/systems/quests.py` (tanım + ilerleme `save.flags`'te
`quest:<görev>:<adım>`, yeni kayıt alanı yok). Bulunan adım ölümü
atlatıyor (`carried_flags`). Ödül bayraktan **türetiliyor**
(`due_charms`, `due_points`): her giriş ve ölüm sonrası eksik olan
tamamlanıyor, ikinci ödül olmuyor. Tek kapı: `PlayScene.quest_step`.
Dünya nesneleri tek tabloda: `src/world/quest_spots.py` (`CHAPTER_SPOTS`).

**Ödül tılsımları (Arda seçti, 16.12.2026):** yedi kural tılsımı —
gdd §6 "tılsım bir kuralı bozar". `charms.REWARD_ONLY`, tezgâhta yok.
`tests/test_rule_charms.py`.

| Tılsım | Kural | Nereden |
|---|---|---|
| Zincir Halkası | combo kopunca yarıya iner | Kasa B6 |
| Dönen Ok | öldürme ok verir | Kasa B9 |
| Durgun Su | vuruşun içinden kaçınınca dünya yavaşlar (Yankı'sız; Ardo'ya ilk kez) | Kasa B11 |
| Kan Bağı | öldürme 4 can verir | Kasa B15 |
| Paslı Anahtar | bulunmamış gizli sandık yakınsa yönünde titrer | Görev 1 |
| Kül Bileği | 5+ combo'da vuruş tutuşturur (3 sn, hitstop'suz tik) | Görev 2 |
| Kalachev'in Pelerini | geç fark edilirsin; fark etmeyen sendeler (boss hariç) | Görev 3 |

"Sessiz Adım" adı Ardo'nun ağaç düğümüyle çakışıyordu → Kalachev'in Pelerini.

| # | Görev | Bölümler | Mekanik | Ödül | Durum |
|---|---|---|---|---|---|
| 1 | **Cemo'nun İşaretleri** | B3, B5 (üst kat, Vana 2), B7, B9, B11 → B13 | Yankı / İz açıkken menzildeyse beliriyor, yaklaşınca bulunuyor | Paslı Anahtar + B13'te "hepsi onundu" repliği + epilog resminde işaret izi | ✅ |
| 2 | **Sönmüş Mumlar** | B3 → B7 → B12 → B16 | Kütük (çoğu doğuş noktasının arkasında) alınır, aynı bölümün Bekçi'sine götürülür; tabağa mum olarak döner (`candles_for` + teslim). Ölünce kütük yerine döner | 2. mumda yetenek puanı, 4.'de Kül Bileği | ✅ |
| 3 | **Haritanın Öbür Yarısı** | B4 → B5, B6, B10, B13, B15 → B16 zula | Yarım harita varken Kalachev her durakta işaret koyar (2.5 sn sonra); B15'te yarısını verir; zula B16'da yalnız o zaman var | Kalachev'in Pelerini + B18 borç repliği "ödedim" (Ardo) | ✅ — plandaki B12 yanlıştı (orada yalnız ayak izi), B6 eklendi |
| 4 | **Muhafız Kasaları** | B6, B9, B11, B15 | Oda değil mühürlü demir sandık, iki kilit: B6 gizli+Şişkin patlaması · B9 rezonans+bitirici · B11 ayna ışını (alt ayna "yanlış" yöne)+bitirici · B15 rezonans+fark edilmeden dokunmak. Lambalar renk+şekil, kilit glifleri | Kasa başına bir tılsım | ✅ `tests/test_guard_vaults.py` |
| 5 | **Yol Boyu Ateşler** | B4, B8, B12, B16 | Dinlenme istemi: tam can + Yankı onarımı (`repair_echo` — kayda yazan tek kapı) | Yetenek puanı + epilog resminde tahta kuş; Ardo her ateşte kuşu oyar | ✅ |

Görev günlüğü: duraklat menüsünde **GÖREVLER** — Codex `gpt-6.3-astra`
(`src/ui/quest_journal.py`). Yan iş: merchant `_SPECIALS`'taki B6/B9/B15
tabakları ölüydü (o bölümlerde Bekçi yok) — gerçek duraklara (3/7/12/16)
yükselen fiyatla dağıtıldı. `tests/test_side_quests.py`.

## FAZ 5 — UX/UI

| İş | Durum |
|---|---|
| HUD: çerçeveli can barı + hayalet şerit (ease-out) + kritik nabız; altın sayacı; kademe | ✅ kalp ikonu (kritikte atar), ışıklı çerçeve, iki tonlu dolgu, **kemik renkli** hayalet (koyu kırmızıydı, boş zeminle aynı okunuyordu), darbe flaşı, ease-out erime. Altın ve kademe zaten vardı |
| `ui_scale` 2 kademe gerçekten | ✅ 17.12.2026: **Büyük = 2×** en yakın komşu (tam sayı kat; 1.5× pikselleri eşitsiz boyardı). HUD ekranın yarısı boyutunda bir katmana aynı kodla çiziliyor ve 2× basılıyor — konumlar yüzeyin boyundan okunduğu için köşeler kendiliğinden doğru; uzun bildirim satıra sarılıyor. Mekanik kartı 2× ve ekranın üstünde; etkileşim kapağı 2×, oku yine nesnenin üstünde; hasar sayıları 2×. Diyalog ve menüler kapsam dışı (`src/ui/ui_scale.py`). Normal kademe öncekiyle piksel piksel aynı |
| Gamepad simgeleri (son kullanılan girdiye göre) | ✅ 17.12.2026: yüz düğmeleri (A/B/X/Y) yuvarlak kapak, kendi renginde (yeşil/kırmızı/açık mavi/sarı), harf her zaman yazılı — renk tek başına bilgi değil. Omuz/menü düğmesi ve ikili etiket kare kalıyor (`src/ui/keycap.py`; etkileşim kapağı + mekanik kartı) |
| Hasar sayıları (ayar) | ✅ 17.12.2026: varsayılan **kapalı** ("düşman can barı yok" kuralı bozulmasın; kalan canı değil vuruşun değerini gösteriyor). Vurulanın tepesinden yükselir, `on_hit` ile aynı çağrıda doğar ve hitstop'ta asılı kalır; renk türü söyler (kemik / bitirici altın / öldürücü kor / karşı vuruş mor / oyuncunun yediği kırmızı); aynı hedefe 8 kare içinde gelen vuruş toplanır; en fazla 24 (`src/ui/damage_numbers.py`) |
| Otomatik combo (ayar) | ✅ 17.12.2026: saldırı tuşu **basılı tutulunca** zincir bitiriciye kadar sürüyor (`Player._carry_chain`); kuyruk yalnız kuralın izin verdiği fazda alınıyor, öldürücüden sonra pencere açıksa da devam. Zaman çizelgesi her kare basmakla aynı kare numaralarında (ölçüldü: 0/15/32) — pencere, hitstop, kare bütçesi değişmedi. Bitiriciden sonra tutmak yeni zincir başlatmıyor (kaçınma kararı kaybolmasın) |
| Ölüm ekranı yeniden (taşma, söz) | ✅ Faz 1 #10'da kapanmıştı (satır sarma + "bölümün başından" sözü); bu satır güncel değildi |
| Görev günlüğü | ✅ Codex `gpt-6.3-astra` (16.12.2026): duraklat → **GÖREVLER**, yalnız başlamış görevler, adım çubuğu, ??? + bölüm ipucu, ödül. Satırda ve detay başlığında 16 px görev ikonu. `tests/test_quest_journal.py` |
| Tezgâh yeniden | ✅ 16.12.2026: solda Mum Bekçisi portresi (AI), satırlarda 16 px AI ikon, altta 32 px ikonlu açıklama şeridi (her teklifin artık açıklaması var), yuvarlak sikke. `tests/test_shop_variety.py` |

## FAZ 6 — Görsel ve animasyon

Kural sınırı: 480×270, 32 px karakter, 37 renk, prosedürel üretim + quantize.
Gerçek AAA üretim değil; hedef **AAA'ya yakın cila**.

| İş | Not | Durum |
|---|---|---|
| **Bölüm kimliği** — B11, B14, B16 aynı arka planı kullanıyor (kemer + lav çatlağı + dağ silueti). Biyom başına arka plan teması | ölçüldü: 3 bölüm aynı | ✅ Gemini 4 Neon (Antigravity) ile üretildi, `tools/import_backdrop.py` ile dikişsiz + karartılmış + palete indirildi: **B11 kırık aynalı sütun salonu, B14 mor damarlı kökler, B16 terk edilmiş maden iskelesi**. `cave_backdrop.BIOME_PLATES`; resim yoksa eski fon. `tests/test_biome_backdrop.py` (palet, karanlık, dikiş). **Tamamlandı:** 16 yeraltı bölümünün hepsinin kendi fonu var (B3–B7, B9, B10, B13, B17 Codex ile; B9/B17 dikey kule plakası). |
| **Arka duvar katmanı** — yeraltında "dağ silueti" dışarısı gibi okunuyor | | ✅ Kimlik fonlarıyla çözüldü: 16 yeraltı bölümünde prosedürel dağ katmanı yerine bölümün kendi plakası |
| Tileset: üst kenar ışığı, yosun/kir, kenar varyasyonu | | ✅ zaten vardı (`tileset._wall_edges`, `_surface_finish`, `_prop_top/_prop_hang`; 4 tema) — satır güncel değildi |
| Dekor seti: zincir, kafes, sancak, kemik, sönmüş mum dibi | | ✅ `src/art/decor.py`: bölüm başına dil (`CHAPTER_DECOR`), karo gibi aktörlerin ARKASINDA, sarkan dekor yalnızca altında ≥4 boş hücre varsa (2 karolu koridorda yok), mum **sönmüş** (B3 ışık ekonomisiyle karışmasın). Heykel yapılmadı. `tests/test_decor.py` |
| Ön plan paralaks siluetleri | | ❌ **Denendi, geri alındı (16.12.2026).** Kamera ekranın üst ve alt şeridini zaten koyu tavan/derin zemin karosuyla dolduruyor: üstte de altta da silüet görünmüyordu (ekran görüntüleri). Ortada ise oynanış var — kapatırdı |
| Renkli noktasal ışık (kozmetik) + oyuncuya sıcak kenar ışığı | `plan-gorsel-his.md` G2 | ✅ `rimlight.draw_point`: meşale/ocak/mangal karakterin **o yöne bakan** kenarını yakıyor, geçince ışık öbür yana geçiyor. Kaynaklar `PlayScene.point_lights()` (LightState + B2/B4 duvar meşaleleri + yakılmış yol ateşleri), kare başına bir kez. Maliyet +0,05 ms/kare (`tests/test_point_rim.py`) |
| Vuruş hissi V1–V6 | `plan-gorsel-his.md` §4 | ✅ V1 yönlü hilal + öldürücüde yıldız (`src/art/impact_marks.py`, `on_hit` ile aynı çağrı), V3 bitirici kamera itişi 3-2-1-1 px (`juice.CameraPunch`, sarsıntı kapalıysa yok), V6 yönlü hasar nabzı (renk + ok ucu). V2 asılı kal + sönümlü kayma ve V5 öldürücüde tek kare tehlike silüeti Codex B (`enemy_render`; `BloatedOne`'ın kendi çizicisi de bağlandı). Ayrıca G5 nefes buharı (B7, B10, B11, B15). Hitstop 3/7/12 aynı. `tests/test_hit_feel.py` |
| Jet ve Kalachev'e kumaş sallanması (A6) + akıcı animasyon | | ✅ Codex `gpt-6.3-astra` (16.12.2026): Jet saç/giysi, Kalachev kapüşon salınımı; Rey/Ardo 4 pozlu koşu başlangıcı, dönüş ara pozu, gecikmeli iniş; 10 düşman tipinde bosta 12, yürüyüş 16, tell 7 poz. `DURATIONS`, fizik, geri itme aynı. Atlas 29.6 → 32.3 MiB, üretim 3.5 → 3.8 sn. `tests/test_animation_atlas.py`. *17.12.2026:* Jet, Kalachev ve düşmanlar AI şeridine geçti — kumaş hareketi karelerin içinde; yay mekaniği şeridi silinen karakter için duruyor (`test_combat`, has_strips yamalı) |

| **AI görseller** — ikon, portre, boss sprite'ı | Arda: *"tüm assetleri üretebilirsin"* | ✅ 16.12.2026: 32 eşya/tılsım ikonu (16+32 px, `tools/import_sheet.py`), Mum Bekçisi portresi, **Kaynak/Çağıran boss şeridi** (5 durumun 5'i, `tools/import_frames.py` → `src/art/sprite_override.py`, `CLAUDE.md` §6 AI istisnası). `tests/test_sprite_override.py` |
| AI kahraman şeritleri (Rey, Ardo) | Arda: *"evet, Rey ve Ardo'yu tam geçir"* | ✅ 16.12.2026: **12 varyantın 12'si**, varyant başına 16 durum / 51 kare (36 sayfa, Codex imagegen). `tools/import_heroes.py`; gövde ölçüsü silahsız karakterden (prosedürel kılıç ucu boyu 30→33 şişiriyordu). Prosedürel silah izi AI'lı karakterde kapalı (smear karenin içinde). `tests/test_sprite_override.py`, `tests/test_import_frames.py` |
| GPU shader (moderngl) | Arda: *"moderngl'i de ekle"* | ✅ 16.12.2026 (Codex `gpt-6.3-astra`): `src/core/gpu.py` — tam sayı kat en yakın komşu (2×/3× piksel farkı 0), GPU bloom (yazılım bloom'u o sırada atlanıyor), bitirici/öldürücüde 10 karelik 1 px kromatik nabız (sarsıntı kapalıysa yok), isteğe bağlı CRT. GL hatasında yazılım yoluna dönüş. 1080p'de bloom açık ~0,79 ms/kare. Ayarlar: `gpu`, `gpu_bloom`, `crt`. `tests/test_gpu.py` |
| Ardo yeniden — silüet ayrımı | Arda: *"ardo karakterini daha yakışıklı, havalı ve tarife uygun yap"* | ✅ 17.12.2026: 18 sayfa (Codex), geniş gri kürk omuzluk; Rey/Ardo IoU farkı %17.4 → %32.9, `test_sprites` istisnası kalktı. Kürk tonu içe aktarıcının gri bandında (`import_heroes.GREY_BANDS`) |
| Ekipman menüsü (Tab) | Arda: *"silah seçme ekranını güzel bir menüye koy, tab boşsa tab olur"* | ✅ 17.12.2026: ikonlu liste + canlı zincir önizlemesi + tablodan çubuklar + sarf şeridi; Tab aç/kapa; kol bu ekranda ve oyunda (duraklat/RB) artık çalışıyor. `tests/test_equipment_screen.py` |
| AI kadro — 10 düşman + Kalachev, Cemo, Jet | r6 önerisi 1 | ✅ 17.12.2026: karakter başına tek 4×4 sayfa (14 sayfa, Codex), `tools/import_cast.py`; kullanılan her durum şeritte (`import_cast.USED`, `test_no_half_cast`), Şişmiş Olan / Sönmüş Olan bossları da bu şeritleri kullanıyor. Karakter başına içe aktarma ayarı (köprü, leke, boy sınırı, kendi ayağına oturma) `assets/REGISTRY.md` |
| Bitirici yaldızı (AI karakterler) | r6 önerisi 2 | ✅ 17.12.2026: `src/art/gild.py` — bitirici savuruşta karedeki iz pirince (`white_flash`→`gold`, `bone`→`ember_light`), gövde açılmayla ayıklanıyor, kürk kenarı korunuyor. Prosedürel karakterin altın izinin AI karşılığı. `tests/test_finisher_gild.py` |
| Ara kareler — kahraman saldırıları | r6 önerisi 3 | ✅ 17.12.2026: 12 ara kare sayfası (Codex; önce `rey_armed` pilotu), saldırı ve kaçınma 4 → 8 poz (`ATTACK_POSES`); ilerlemeyle sürüldüğü için kare bütçesi aynı. `import_heroes.TWEEN`, `test_sprite_override._check_tweens` |
| Arayüz ışımaz (GPU) | r6 önerisi 5 | ✅ 17.12.2026: GPU ışımasının kaynağı sahnenin arayüzden önceki karesi (`Game.mark_bloom_source`) — HUD, öğretici yazı, duraklatma menüsü artık hale yapmıyor; ~0,2 ms/kare. `test_gpu.test_bloom_source` |

## FAZ 7 — Kapanış

Tam süit, `tools/reachability.py`, kadro/siluet sayfaları, `DEVIR.md`,
`graphify update .`, Arda isterse exe.
