# AI ile görsel üretimi — promptlar ve yerleşim

Bu belge Arda'nın 31.08.2026'daki sorusunun cevabı: *"bana ihtiyacın
olan promptları yolla ve nereye hangi formatta koyacağımı söyle."*

---

## 0. Önce: her görselin izleyeceği yol

AI üreticileri **gerçek piksel sanatı üretmez** — yüksek çözünürlükte,
anti-aliasing'li, binlerce renkli "piksel görünümlü" bir görsel verir.
Doğrudan oyuna koyulamaz.

Aradaki üç adımı `tools/import_art.py` yapıyor: kırp → küçült →
37 renge çek.

```
python tools/import_art.py indirdigin.png --tur portre --ad rey
python tools/import_art.py indirdigin.png --tur panel  --ad chapter14_source_cevap
```

Araç ortalama renk kaymasını yazar. **26/255 altındaysa iyi**, üstünde
uyarır (kaynakta paletin karşılayamadığı ton var demektir).

Ölçtüm: referans olarak gönderdiğin Rey portresi bu yoldan geçince
kayma **7.2/255** çıktı — palet AI çıktısını rahat karşılıyor.

---

## 1. Palet — prompta yapıştır

Üretici paleti tam tutturmaz ama yaklaştırırsa quantize sonrası daha
temiz olur. 37 renk:

```
#06050B #100E1A #1E1B2C #282C3C #3A4054 #565E74 #7E869E
#0E1A30 #183256 #285888
#3A261C #68462C
#5C2014 #B0461C #EC8230 #FFC660
#3E0E14 #8A1A22 #D43836
#623C2C #9A664A #CA9876
#163E4A #368E9A #82DEE4
#2E144A #6A34A0 #B47EEA
#D84C22 #FF863C
#E4DECC #FCFAF6
#12221C #223E2A #406C3A #6E9E52 #B0C86E
```

**Her promptun sonuna eklenecek ortak kuyruk:**

```
Pixel art, limited palette, hard-edged pixel clusters, NO anti-aliasing,
NO blur, NO gradients, NO text, NO watermark, NO signature.
Light source strictly from the UPPER LEFT.
Dark fantasy dungeon, muted and desaturated, cold stone and torchlight.
Palette limited to: #06050B #100E1A #1E1B2C #282C3C #3A4054 #565E74
#7E869E #0E1A30 #183256 #285888 #3A261C #68462C #5C2014 #B0461C
#EC8230 #FFC660 #3E0E14 #8A1A22 #D43836 #623C2C #9A664A #CA9876
#163E4A #368E9A #82DEE4 #2E144A #6A34A0 #B47EEA #D84C22 #FF863C
#E4DECC #FCFAF6 #12221C #223E2A #406C3A #6E9E52 #B0C86E
```

---

## 2. ÖNCELİK 1 — Portreler (3 dosya) ★★★

**En yüksek getiri.** Yüz, diyalog kutusunda, karakter seçiminde,
prologda ve **14 sinematik yakın çekiminde** görünüyor. Yani üç dosya
çizersen oyunun her duygusal anı birden yükseliyor.

| Nereye | `assets/portraits/rey.png` · `ardo.png` · `cemo.png` |
|---|---|
| **Boyut** | 64 × 96 (araç küçültüyor — sen 512×768 üret) |
| **Kadraj** | Baş ve omuzlar. Kafa üstte, tepede 4-5 piksel boşluk |
| **Arka plan** | **Düz tek renk** (`#100E1A`) — kesmesi kolay olsun |

### REY

```
Head-and-shoulders portrait of a young woman, late teens, pixel art.
Wavy dark brown hair falling past the shoulders, loose strands framing
the face, visible hair volume and direction — not a flat block.
Warm tan skin. Large expressive dark eyes with THREE tones: sclera,
iris, pupil, plus one small highlight in the upper left of each iris.
Clear facial bone structure: cheekbones catching light, a defined nose
bridge with a distinct tip, a soft jawline. Upper and lower lip
readable as separate shapes. Calm, tired, determined expression —
someone who has not slept.
Wearing a deep blue hooded tunic (#183256) with a small red mark on
the chest. Fabric shows two tones, not one flat colour.
Centered, facing slightly to the left, plain dark background #100E1A.
[ORTAK KUYRUK]
```

### ARDO

```
Head-and-shoulders portrait of a young man, early twenties, pixel art.
Short messy dark hair, a few strands falling over the forehead.
Warm brown skin. Sharp, mature, confident expression — a tracker who
reads the ground. Heavy brows, deep-set eyes with THREE tones and a
small highlight. Strong jawline and cheekbones with HIGH light-shadow
contrast — more contrast than a soft face would have. Faint stubble
along the jaw, subtle, not a beard.
Wearing dark grey-blue cloth (#3A4054) with a rounded steel pauldron
on each shoulder (#565E74) — cloth and metal must read as DIFFERENT
materials, metal harder and brighter.
Centered, facing slightly to the left, plain dark background #100E1A.
[ORTAK KUYRUK]
```

### CEMO

```
Head-and-shoulders portrait of a young boy, about ten years old,
pixel art. CHILD proportions: larger head relative to shoulders,
rounder cheeks, softer jaw — must not look like a small adult.
Curly dark brown hair. Warm tan skin, same family as Rey — they are
siblings and it should show in the eyes and nose.
Big frightened but stubborn eyes with three tones and a highlight.
Wearing a simple brown tunic (#68462C), plain, worn.
Centered, facing slightly to the left, plain dark background #100E1A.
[ORTAK KUYRUK]
```

Bitince:

```
python tools/import_art.py rey_ai.png --tur portre --ad rey
python tools/import_art.py ardo_ai.png --tur portre --ad ardo
python tools/import_art.py cemo_ai.png --tur portre --ad cemo
```

Beğenmezsen dosyayı sil — oyun prosedürel portreye geri döner.

---

## 3. ÖNCELİK 2 — Sinematik panelleri

Toplam **91 arka plan paneli** var (14 tanesi yakın çekim; onlar
portre kullanıyor, panel istemiyor). Hepsini üretmek gerçekçi değil.

| Nereye | `assets/panels/<dosya>.png` |
|---|---|
| **Boyut** | 480 × 270 (16:9 — sen 1920×1080 üret) |
| **Ad** | `<bolum>_<sahne>_<panel>.png` — tam liste aşağıda |

Dosya adı yanlışsa **sessizce yok sayılır** ve prosedürel arka plan
çizilir. Adları `python tools/panel_list.py` ile dökebilirsin.

### En çok kazandıran 8 panel

Bunlar oyunun dönüm noktaları. Sekiz dosya, sekiz an:

| Dosya | Ne |
|---|---|
| `chapter14_source_cevap.png` | ★ Twist anı — sesin dışarıdan geldiği kare |
| `chapter13_cage_gorus.png` | ★ Cemo kafeste, Rey'e bakıyor |
| `chapter06_ardo_entrance_bakisma.png` | Ardo'nun girişi, ilk bakışma |
| `chapter03_purple_beliris.png` | Mor Alev'in belirişi |
| `chapter07_hand_temas.png` | İlk temas — el ele |
| `chapter08_fireside_sarma.png` | Ateş başı, yara sarma |
| `chapter10_parting_gidis.png` | Ayrılık |
| `chapter12_camp_duzenek.png` | Ardo'nun kurduğu düzenek |

**Örnek prompt — `chapter14_source_cevap.png`:**

```
Wide cinematic scene, 16:9, pixel art. Deep underground dungeon
chamber of dark carved stone. In the FOREGROUND LEFT, small, the
silhouette of a lone figure with a sword, seen from behind, dwarfed
by the space. In the BACKGROUND RIGHT, a vast bottomless opening in
the rock, and out of it a violet glow (#6A34A0, #B47EEA) pouring
toward the figure — the light comes FROM the pit, not from the
figure. The violet must clearly be the strongest light in the frame.
Oppressive, vertical, the chamber taller than it is wide.
No characters' faces visible. Atmospheric dust in the air.
[ORTAK KUYRUK]
```

**Örnek prompt — `chapter13_cage_gorus.png`:**

```
Wide cinematic scene, 16:9, pixel art. A prison block of dark stone
with iron bars. On a RAISED LEDGE in the upper right, an iron cage
lit by a single warm lantern (#EC8230). Below and to the left, on the
floor of the chamber, a small lone figure looking UP at the cage —
the vertical distance between them is the subject of the image.
Everything else in cold shadow (#1E1B2C, #282C3C); the cage is the
only warm thing in the frame.
No readable faces. Bars, chains, wet stone.
[ORTAK KUYRUK]
```

Kalan panellerde de aynı kalıp işe yarıyor:
**mekân + kamera + ışığın nereden geldiği + tek bir duygu.**
Yüz detayı isteme — 480×270'te yüz zaten okunmuyor, o iş portrenin.

---

## 4. ÜRETME — bunlar koddan geliyor

Zaman kaybetme, bunları AI'ya çizdirme:

- **Karakter/düşman sprite'ları** — `src/art/spritegen.py` üretiyor.
  `CLAUDE.md` §6 elle PNG çizmeyi açıkça yasaklıyor; tutarlılık
  garantisi buna dayanıyor.
  **16.12.2026 güncellemesi:** istisna açıldı (`CLAUDE.md` §6 "AI sprite
  istisnası"). Bir karakterin bütün durumları **tek seferde, tek
  referanstan** 4×4 şerit olarak üretilirse `tools/import_frames.py` ile
  oyuna girer. Kalıp aşağıda (§6).
- **Tile setleri, parçacıklar, ışık maskeleri** — hepsi kod.
- **UI, font, menü** — kod.

---

## 5. Özet

| Öncelik | Adet | Nereye | Etki |
|---|---|---|---|
| 1 | **3 portre** | `assets/portraits/` | Her diyalog + 14 yakın çekim |
| 2 | **8 panel** | `assets/panels/` | Oyunun 8 dönüm noktası |
| 3 | 83 panel daha | `assets/panels/` | Kalan sinematikler |

Üçünü de tek tek ekleyebilirsin — dosya yoksa oyun çalışmaya devam
ediyor, dosya varsa daha iyi görünüyor. Hepsini birden bitirmek
gerekmiyor.

---

## 6. AI sprite şeridi — kalıp (16.12.2026)

Araştırmanın ortak dersi: kareleri **tek tek** üretmek karakteri
kaydırıyor; tek referanstan **tek seferde** ızgara istemek tutarlı
kalıyor. Kaynak/Çağıran şeridi bu kalıpla üretildi
(`assets/source/sprites/source_sheet.jpg`).

1. **Tasarım görseli** — tek büyük kare görsel, düz `#100E1A` zemin
   (`source_boss.jpg`).
2. **Şerit** — üreticiye tasarım görselini *aç ve bak* de, sonra
   4×4 ızgara iste: her hücrede aynı ölçek, aynı zemin çizgisi, ızgara
   çizgisi yok, yüz SAĞA. Satır satır durum yaz (Kaynak: bosta 4,
   pençe 4, çığlık 4, hasar 1 + ölüm 3).
3. **32 piksel karakterler için ek kural** (Rey pilotundan): koyu
   pantolon/çizme kontura karışıyor. Promptta açıkça *açık renk
   pantolon, belirgin çizme, profil, tek net göz, düz renk blokları*
   iste. İlk Rey şeridi (`rey_sheet.jpg`) bu yüzden okunmadı, ikincisi
   (`rey_sheet2.jpg`) okundu.
4. **İçe aktar:**

```
python tools/import_frames.py serit.jpg --izgara 4x4 \
    --durumlar idle:4,attack1:4,attack3:4,hurt:1,death:3 \
    --esle source --ad source --olcu maske
```

`--esle` prosedürel karakterin adı: ayak satırı, gövde çapası ve boy
ondan **ölçülür** (`--govde rey`: boy/ayak silahsız karakterden).
Küçültme varsayılanı kontrasta duyarlı mod (`--yontem mod`), koyu ton
kaldırma `--aydinlat 0.85`. `--olcu maske` eski ölçü yöntemi (bütün
figür) — Kaynak şeridi onunla üretildi; yeni işlerde varsayılan
`govde` (silah/iz ayıklanmış, koyu saç dahil, kopuk sap köprülenir).


### 6.1 Kahramanlar: ana sayfa + varyant (16.12.2026)

Rey ve Ardo'nun 12 silah varyantı 36 sayfa — hepsi aynı karakteri
taşımalı. Kalıp:

1. **Ana sayfalar** (`rey_armed_A/B/C`, `ardo_armed_A/B/C`): portre +
   (B ve C için) karakterin kendi A sayfası referans. A = bosta 4 · koşu
   8 · zıplama 2 · düşüş 2; B = üç saldırı × 4 · kaçınma 4 (Rey: yatay
   kesik / tepeden / saplama; Ardo: yükselen kesik / ağır yatay /
   yere vuruş); C = hasar 3 · ölüm 5 · iniş 2 · fren 2 · dönüş 2 ·
   uzanma 2.
2. **Varyantlar**: ana sayfanın **kendisi** referans — *"bu sayfayı
   aynen yeniden çiz, aynı 16 poz, aynı hücre, aynı ölçek; yalnız kılıç
   yerine X"*. Yumruk B sayfası ayrı ana prompt (yumruk / çekiç yumruk /
   uçan tekme).
3. Karakter tarifinde: *açık pantolon, profil, tek net göz, yaklaşık 5
   baş boy, kalın koyu kontur, düz renk blokları*; Ardo'da *geniş, ağır,
   kısa bacak, kürk omuzluk*.
4. **İçe aktar:** `python tools/import_heroes.py [varyant ...]` — üç
   sayfa A'nın bosta boyuyla tek ölçekte; gövde ölçüsü **silahsız**
   karakterden (prosedürel kılıç ucu bostaki boyu 30 → 33 şişiriyordu)
   ve kaynakta **gövde maskesinden** (kalkık mızrak, savurma izi ve
   zincir ölçüye girmez; koyu saç duyarlı eşikle girer). Önce
   `--cikti build/...` ile bak, sonra oyuna.

### 6.2 Ardo yeniden — siluet ve tarif (17.12.2026)

Arda: *"ardo karakterini daha yakışıklı, havalı ve tarife uygun yap"*.
Kanon (`DEVIR.md` §7): iri savaşçı, geniş omuz, **koyu kısa saç**, gri
kürk omuzluk, koyu zırh, büyük kılıç, kukulete yok. Eski tarif "grim
frowning brows" diyordu ve tam sakallı, dağınık saçlı bir Ardo çıkmıştı.
Ana sayfa tarifi (İngilizce, Codex'e olduğu gibi):

> Ardo: a HANDSOME, cool, confident young warrior in his late twenties
> (heroic, NOT old, NOT grim, NOT wild-looking): a strong clean jawline,
> SHORT dark wavy hair neatly swept back (short and tidy, NOT long, NOT
> messy, NOT spiky), a short neat dark stubble beard, calm sharp eyes,
> warm tan skin - keep the face and hair from the portrait. Big, powerful,
> heavy build: a large pale-grey FUR mantle over BOTH shoulders that makes
> his shoulders VERY WIDE (… about three head-widths across), dark
> charcoal steel plate armor …, a dark scarf at the neck, … a short
> dark-brown cape that ends at the waist. Wide, grounded stance. His
> silhouette must read as MUCH WIDER and heavier than a lean hero, even as
> a flat black shape.

- **Silüet cümlesi** ("even as a flat black shape") işe yaradı: A sayfası
  iki kez üretildi, geniş omuzlu aday seçildi (IoU farkı %34 / %24).
- Ana A sayfası Rey'in A sayfasıyla **yalnız stil** referansı (`--stil`):
  "copy ONLY its pixel-art style … NOT the character". B/C ve varyantlar
  ise yeni Ardo'nun kendi sayfasından.
- Kürk kaynakta soluk gri, palette kemiğe düşüyor → içe aktarıcının gri
  bandı (`import_heroes.GREY_BANDS`, `import_frames._grey_band`). Prompt'u
  koyulaştırmak yerine bu seçildi: kürkün sol-üst ışık kenarı ancak kemikle
  okunuyor, bant yalnız gövdesini açık griye indiriyor.

### 6.3 Menü ikon sayfası C (17.12.2026)

Codex, Sayfa A referans ("match its style … do NOT copy its items"),
**3×3**: yumruk (deri sargılı), zincir (üç paralel kesik), hasar (patlama
yıldızı), hız (pirinç kum saati), itiş (sağa iten kalın ok), menzil (mızrak
ucu + çift yönlü ok), kese, bitirici (dört köşeli altın kıvılcım),
cephanelik amblemi (kalkan üstünde çapraz kılıç-balta). İçe aktarma:

    python tools/import_sheet.py assets/source/icons/sheet_c.png --izgara 3x3 \
        --adlar fists,stat_hits,stat_damage,stat_speed,stat_knockback,stat_reach,pouch,finisher,armory

### 6.4 Kadro — 10 düşman + Kalachev, Cemo, Jet (17.12.2026)

Codex imagegen, karakter başına **tek 4×4 sayfa**, üçer paralel. Üç
referans, prompt'ta açıkça rolüyle:

1. **Portre** (yalnız Kalachev, Cemo, Jet) — "THIS character's portrait - draw this person"
2. **Prosedürel sayfanın 4× hâli** — "current low-resolution design - keep its colours, outfit and shape"
3. **Yeni Ardo A sayfası** — "a sprite sheet of a DIFFERENT character - copy ONLY its pixel-art
   style, outline, shading and sprite scale, NOT the character"

Prompt = giriş + tarif + ızgara paragrafı + satırlar + §6 kuyruğu (palet,
ışık, yazısız). Izgara paragrafı:

> Square image, a 4x4 GRID of 16 equal cells, every cell the same size, the character at the SAME scale with the feet on the SAME baseline near the bottom of every cell, side view facing RIGHT, no grid lines, no borders, no text. Big simple shapes, flat colour blocks with one shadow tone each, a clean dark outline around the whole figure, light from the UPPER LEFT, no tiny details, no noise: this sprite is shown only about 30 pixels tall on very dark backgrounds, so it must stay readable as a flat silhouette. Keep the character IDENTICAL in all 16 frames. Plain FLAT solid background #100E1A in every cell.

Tarifler ve satırlar (`tools/import_cast.CAST` ile birebir aynı düzen):

| Ad | Tarif | Satırlar |
|---|---|---|
| `shambler` | a SHAMBLER (rotting dungeon ghoul): hunched and slow, sickly green skin, a torn brown tunic, a dark cap, long thin arms ending in big bony WHITE claws, dragging one foot | idle 4 / run 4 / tell 2, attack1 2 / attack3 1, hurt 1, death 2 |
| `climber` | a CLIMBER (wiry dungeon ghoul): lean and spidery, crouched low, green skin, big pointed ears, dark ragged clothes, long arms with WHITE bone claws, ready to leap | idle 4 / run 4 / tell 2, attack1 2 / fall 1, hurt 1, death 2 |
| `bloated` | a BLOATED ONE (swollen dungeon ghoul): short and round-bellied, green skin, a tight RED vest, a dark cap, one arm wreathed in bright ORANGE FIRE | idle 4 / run 4 / tell 2, attack1 2 / hurt 1, death 3 |
| `shieldbearer` | a CURSED SHIELD GUARD: green-skinned goblin warrior in dark leather armor and a dark cap, holding a big tall grey iron TOWER SHIELD in front of him (covering his whole front) and a short blade | idle 4 / run 4 / tell 2, attack1 2 / turn 1, hurt 1, death 2 |
| `spearman` | a CURSED SPEARMAN: a tall thin green-skinned goblin guard with a bright ORANGE crested helmet and dark armor, holding a very LONG spear horizontally forward (the spear is longer than his body) | idle 4 / run 4 / tell 4 / attack1 2, hurt 1, death 1 |
| `archer` | a CURSED ARCHER: a lean green-skinned goblin with big pointed ears, a green hooded tunic, holding a tall wooden LONGBOW | idle 4 / run 4 / tell 4 / attack1 2, hurt 1, death 1 |
| `commander` | a CURSED COMMANDER: a stout armored green-skinned goblin officer with a tall ORANGE-RED plume, ornate orange and gold shoulder plates, a dark tabard and a curved war horn on the belt | idle 4 / run 4 / tell 4 / attack1 2, hurt 1, death 1 |
| `silent` | a SILENT ONE: a hooded figure of deep shadow in dark VIOLET robes, no face except two small pale eyes in the hood, holding a pale WHITE curved blade low | idle 4 / run 4 / tell 4 / attack1 2, hurt 1, death 1 |
| `echoing` | an ECHOING ONE: a glowing pale-VIOLET smooth humanoid shaped like a living echo (featureless body, faint ripple lines around it), holding a short blade with an ORANGE hilt | idle 4 / run 4 / tell 4 / attack1 2, hurt 1, death 1 |
| `splitter` | a SPLITTER: a hunched creature split down its middle - one half pale VIOLET, the other half sickly GREEN - with a bright crack of light along the center line and two bony WHITE claws | idle 4 / run 4 / tell 4 / attack1 2, hurt 1, death 1 |
| `kalachev` | KALACHEV, a charming, stylish rogue with a trickster's grin: a lean, agile man, short swept-back dark hair, a small goatee, a scar on the cheek, a mischievous wide grin; a long fitted deep wine-red coat (#8A1A22, shadow #5C2014) with a thin gold trim that flares behind him, a plain dark charcoal waistcoat, an off-white shirt, one plain muted gold scarf trailing behind, dark trousers, tan-brown boots, a short bright steel sword. Stylish but grounded - NO patchwork, NO harlequin diamonds, NO stripes, NO purple, NO teal. *(17.12 yeniden, §6.4.1)* | idle 4 / run 4 / attack1 4 / hurt 1, fall 1, death 2 |
| `cemo` | CEMO: a small boy (CHILD proportions, about 4 heads tall, clearly shorter than an adult), dark curly hair, warm brown skin, a simple torn brown shirt, dark trousers, small boots - keep the face and hair from the portrait | idle 4 / run 4 / hurt 2, fall 1, land 1 / turn 2, reach 2 |
| `jet` | JET, a calm philosopher-scholar: a man in his thirties, short dark CURLY hair, a short dark beard, thick dark round SPECTACLES, a long loose moss-green (#406C3A, shadow #223E2A) scholar's ROBE reaching below the knees and split at the front so the legs read clearly when walking, a simple rope belt, an off-white (#E4DECC) linen stole over one shoulder, a thick brown leather-bound book on a strap at the back of his hip, a quill behind the ear, brown trousers, tan-brown boots, a short sword in a scabbard on the hip. Calm, upright, thoughtful posture - NOT a warrior. *(17.12 yeniden, §6.4.1)* | idle 4 / run 4 / hurt 2, fall 1, land 1 / turn 2, reach 2 |

Durum cümleleri (`attack1`, `tell` gibi) karaktere özel: mızrakçı mızrağı
geri çekiyor, okçu yayı her karede biraz daha geriyor, komutan boru
çalıyor, kalkancı kalkanı yana açıyor — hazırlık (tell) **siluetle**
okunsun diye (CLAUDE.md §7: renk + şekil).

**`jet_unarmed`** — Jet sayfasının yeniden çizimi (varyant kalıbı, §6.1):

> Redraw this EXACT sheet: the same character, the same 16 poses in the same cells, the same
> scale, the same feet baseline, the same colours, face, glasses, robe, stole and outline style -
> but WITHOUT ANY WEAPON: remove the short sword AND its scabbard from the hip completely (the book
> stays). The hands stay empty in every cell (in the REACH frames the open hand is empty). Nothing
> else changes.

*(17.12.2026'dan beri filozof Jet için; ilk sürüm "beard, scarf" ve "a small pouch" diyordu.)*

Notlar:
- Goblin görünümü tarif kaynaklı ve prosedürel kadroyla tutarlı (yeşil
  ten `moss` zinciri).
- Codex tek hücreyi büyük çizebiliyor (Şişen'in 3. boşta karesi %17).
  İçe aktarıcı bunu kendi ayak satırına oturtarak düzeltiyor; prompt
  "SAME scale" diyor ama garanti değil.
- İnce yatay sap (mızrak) 32 piksele inince kopuyor; prompt yerine içe
  aktarıcı köprüsü çözüyor (`import_cast.OPTIONS`).

İçe aktarma:

    python tools/import_cast.py --cikti build/cast   # önce bak
    python tools/import_cast.py                      # sayfası olan herkes

### 6.4.1 Kalachev ve Jet yeniden — karakter ayrışması (17.12.2026)

Arda: *"bütün karakterler birbirine benzemesin, kalachev joker gibi, renkli
biri, jet zeki nerd bir tip"*, sonra *"bu kadar da olmasın biraz daha
normalleştir"* (Kalachev) ve *"emre de filozof tarzı olsun"* (Jet). Eski
Kalachev, Jet ve Ardo'nun üçü de koyu atkı, deri kayış ve sakal
taşıyordu; tek renkte ayırt edilmiyorlardı.

**Sıra:** önce portre, sayfa o portreden. Portre değişince sayfa da
değişmek zorunda; tersi yarım karakter olurdu.

1. **Portre** — ilk portre denemesinin yeniden çizimi; yüz, gülüş, saç ve
   sakal korunuyor, yalnız kıyafet değişiyor:
   - Kalachev: > Redraw this portrait as the SAME man - the same face, the same mischievous wide grin, the same short swept-back dark hair, goatee, cheek scar and earring, the same pose and framing - but with a much more NORMAL, toned-down outfit: he is a charming, stylish rogue, NOT a jester. A long fitted coat in deep wine red (#8A1A22, shadow #5C2014) with a thin gold (#FFC660) trim along the lapels and a few brass buttons; a plain dark charcoal waistcoat (#282C3C) with NO pattern; an off-white shirt (#E4DECC) with an open collar; one plain muted gold scarf loosely knotted - a single colour, NO stripes. NO patchwork, NO harlequin diamonds, NO playing card, NO purple, NO teal. Still the most stylish man in the dungeon, but believable and grounded. Cleaner shading with larger flat colour areas and less pixel noise.
   - Jet: > Redraw this portrait as the SAME man - the same face, the same short dark CURLY hair and beard, the same eyes, the same framing - but restyled as a calm, wise PHILOSOPHER-SCHOLAR: (1) BOLD spectacles: thick DARK round frames, two to three times thicker than now, clearly visible even when the image is shrunk to 64 pixels wide; (2) instead of the pocketed field coat he wears a long loose scholar's ROBE in deep moss green (#223E2A, light #406C3A) closed with a simple rope belt, with an off-white linen STOLE (#E4DECC) draped over one shoulder and across the chest; (3) one hand holds a thick leather-bound book against his chest; a quill tucked behind the ear instead of the pencil; NO satchel full of gadgets, NO magnifying lens, NO pockets; (4) a thoughtful, serene, slightly amused look - a thinker, not a tinkerer. Cleaner shading on the face with larger flat colour areas and less pixel noise.
2. **Sayfa** — üç referans: yeni portre ("draw this person with exactly
   this outfit and these colours"), **eski sayfa** ("keep its 16 poses,
   its cell layout, its scale and its feet baseline EXACTLY, but NOT its
   old dark outfit") ve Ardo A sayfası (yalnız stil). Tarifler tabloda.
3. **`jet_unarmed`** — yeni Jet sayfasının silahsız yeniden çizimi
   (aşağıdaki kalıp; "the book stays").

İlk renkli Kalachev denemesi (yamalı palto, arlequin yelek, çizgili atkı,
oyun kartı) Arda'nın ikinci cümlesiyle bırakıldı; yüz boyası hiç yoktu.

**Portre içe aktarma — leke temizliği.** Codex portresinde sol üstten
vuran sıcak ışık yüzün kenarında doygun bir şerit bırakıyor; 64 piksele
inince paletin altın, safra ve parlak kanına düşüp yüzde renkli leke gibi
okunuyordu. İki aşamada çözüldü (`tools/import_art._quantize`,
`tests/test_import_art.py`):

    python tools/import_art.py assets/portraits/kaynak/kalachev.png --tur portre --ad kalachev --zemin-sil --soldur 0.3 --leke 8
    python tools/import_art.py assets/portraits/kaynak/jet.png --tur portre --ad jet --zemin-sil --soldur 0.3 --leke 8

- `--soldur` tek başına (bütün görüntü) lekeleri siliyordu ama paletin
  altınla turuncu arasında soluk bir hardal tonu yok: %10'da bile
  Kalachev'in atkısı ten rengine atlıyor, boğaz çıplak göğüs gibi
  okunuyordu (`build/testshots/cast/kalachev_desat.png`). Jet'te krem
  şal mavi-gri çizgilere boğuluyordu (`jet_desat.png`).
- `--leke 8`: görüntü iki kez palete iniyor; yalnız **8 pikselden küçük,
  doygun** (`LOUD_COLOURS`) ve soldurunca rengi değişen parçalar soluk
  sonuçtan alınıyor. Atkı büyük parça, yerinde kalıyor; ten ve kumaş
  dokusu listede değil, dokunulmuyor (`portrait_spots.png`).

### 6.5 Ara kare sayfaları — kahramanların dövüş satırları (17.12.2026)

r6 önerisi 3. AI saldırısı vuruş başına 4 poz, prosedürel 8
(`animation.ATTACK_POSES`). Her varyantın **B** sayfası (üç saldırı +
kaçınma) referans; Codex aynı düzende **ara pozları** çiziyor ve
`<varyant>_T.png` olarak kaydediliyor. İçe aktarıcı iç içe geçiriyor:
anahtar, ara, anahtar, ara… (`import_heroes.interleave`).

> Each ROW is one action played left to right: rows 1-3 are the three
> attacks of a combo, row 4 is a dodge roll. Draw a NEW 4x4 sheet of
> IN-BETWEEN frames: the cell in row R, column C shows the pose exactly
> HALFWAY between cell (R, C) and cell (R, C+1) of the original sheet. For
> the last column (C = 4) draw the pose halfway between original cell
> (R, 4) and a calm ready stance (the action settling back). Keep
> EVERYTHING else identical to the original: the same character, face,
> hair, clothes, colours, the same weapon (or bare fists) held the same
> way, the same scale, the same feet baseline, the same outline style and
> pixel size. Where a white smear arc is drawn, draw the arc at its halfway
> position too (shorter at the start of a swing, fading at the end).

- Önce tek pilot (`rey_armed`) üretildi ve oyun ölçeğinde bakıldı
  (`build/testshots/ardo2/tween_pilot.png`, `tween_ingame.png`); sonra
  kalan 11 sayfa.
- Pilotta satırlar silah adıyla tarif edilmişti ("horizontal slash,
  overhead chop…"); kalanlarda genel ("three attacks of a combo"), çünkü
  balta, orak ve yumruğun hareketleri farklı.
- Saldırı ve kaçınma ilerlemeyle sürülüyor: poz eklemek kare bütçesini
  değiştirmiyor (`CLAUDE.md` §6).
