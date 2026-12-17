# Kıyafetler: mağazadan alınan görünüşler

**Ardeko Studios · 17.12.2026 · İPTAL — Arda vazgeçti: *"vazgeçtim çok uzun sürermiş"*. Kod yazılmadı; belge, ileride dönülürse diye maliyet dökümü olarak duruyor.**

Arda'nın isteği (17.12.2026, Ardo denemelerine cevap):

> *"1 ile başlasın. ama diğerlerini de zırh olarak mağaza'dan alabilsin.
> bu çok mu zor olur? rey'e de böyle seçenekler sunalım. mağazada da
> resimle gösteririz zırhı."*

## 1. Kısa cevap: kod zor değil, görsel çok

Sistem birkaç saatlik kod işi. Asıl yük **görsel üretim**.

Silah sprite'ın içine çizili, ayrı bir katman değil. Bu yüzden bir
kıyafetin **her silahla ayrı ayrı** çizilmesi gerekiyor:

    1 kıyafet = 6 silah (yumruk, kılıç, hançer, balta, mızrak/fısıltı, orak)
              × 4 sayfa (A hareket, B dövüş, C tepki, T ara kare)
              = 24 sayfa

| İş | Sayfa |
|---|---|
| Ardo'nun yeni varsayılan görünüşü (deneme 1, palto) | 23 (üretiliyor) |
| Ardo'nun 3 satılık kıyafeti (deneme 2, 3, 4) | 72 |
| Rey için 3 deneme sayfası (Arda seçsin diye) | 3 |
| Rey'in 3 satılık kıyafeti | 72 |
| **Toplam** | **~170** |

**Darboğaz Codex kotası.** 17.12 sabahki pencerede ~48 sayfa
üretilebildi, öğleden sonraki pencerede ise yalnızca 9. Bu hızla
yukarıdaki iş **4 ile 18 kota penceresi** arası sürüyor, yani birkaç
gün. Neon'un kotası ayrı ama o da dolu (~25 saat).

**Yarım karakter kuralı (`CLAUDE.md` §6) kıyafete de uyuyor.**
Kıyafet, 6 silahın 6'sıyla hazır olmadan mağazada görünmüyor. Bunu
kodun kendisi denetliyor. Böylece görseller kota açıldıkça gelebilir:
setini tamamlayan kıyafet o anda tezgâha çıkıyor. "Baltayla kıyafetim
kayboldu" durumu hiç oluşmuyor.

## 2. Oyuncunun gördüğü

- **Tezgâh:** Mum Bekçisi kıyafet satıyor. Seçili satırın ayrıntı
  alanında kıyafet **canlı bekleme animasyonuyla** dönüyor. Animasyon
  64 px boyunda (2×, en yakın komşu ölçekleme) ve oyuncunun o anki
  silahıyla. Satır ikonu, aynı karenin baş-omuz kesiti (16 px).
- **Satın alınca** kıyafet hemen giyiliyor ve bir bildirim çıkıyor:
  *"Kıyafet Tab menüsünden değiştirilebilir."*
- **Tab (ekipman) menüsü:** yeni bir **Kıyafet** satırı ekleniyor.
  Sahip olunan kıyafetler sağ/sol ile değiştiriliyor. Önizleme kıyafet
  ve silahı birlikte gösteriyor.
- **Ara sahneler** giyilen kıyafeti gösteriyor (B1, Jet, Kalachev ve
  sahneleme). Yoldaş karakter her zaman kendi varsayılan görünüşünde.
- **Portre (isteğe bağlı):** kıyafet başına 1 portre, yani 1 görsel
  daha. Konuşmada üst gövde kıyafete uyuyor.

## 3. Kod

| Parça | Ne |
|---|---|
| `src/systems/outfits.py` (yeni) | Kayıt: anahtar (`ardo.plate`), karakter, klasör, ad, fiyat. `complete(key)`: 6 varyantın 16 durumu diskte mi |
| `SaveData` | `owned_outfits: list[str]`, `outfit: str = ""` (boş = varsayılan). Eski kayıtlar etkilenmiyor |
| Sprite yolu | `assets/sprites/outfits/<kıyafet>/<varyant>/<durum>.png` |
| `Animator(name, outfit="")` | Önbellek anahtarına kıyafet de giriyor; `sprite_override` alt klasörü okuyor |
| `player._apply_weapon_sprite` | Silah son ekini ve kıyafeti birlikte uyguluyor |
| Ara sahneler | `outfits.sprite_key(save, ad)` tek yardımcı fonksiyon. Sahnelerin hepsi bunu kullanıyor |
| `merchant` | Kıyafet teklifleri yalnız oynanan karakter için çıkıyor, sahip olunanlar gösterilmiyor |
| `ui/shop.py` | Ayrıntı alanında 2× animasyonlu önizleme |
| `ui/equipment.py` | Kıyafet satırı |
| `tools/import_heroes.py` | `--kiyafet <ad>`: kaynak `assets/source/sprites/heroes/outfits/<ad>/` |

**Dövüş değerleri değişmiyor.** Kare bütçesi, hücre boyu ve hitbox
aynı kalıyor, çünkü kıyafet yalnızca görüntü.

## 4. Testler

- `test_no_half_outfit`: listelenen her kıyafet 6 varyantın 6'sıyla tam.
- Siluet: her kıyafet Rey'den ≥ %22 ayrışıyor (`tests/test_sprites.py`).
- Kayıt gidiş-dönüş: eski kayıtta kıyafet alanı yokken açılıyor.
- Tezgâh: alım, altın düşümü, tekrar satılmama, önizleme ekran görüntüsü.
- Tab: değiştirince oyuncu ve ara sahne aynı kıyafeti gösteriyor.

## 5. Denemelerden kıyafete giderken gereken düzeltmeler

| Deneme | Sorun | Düzeltme |
|---|---|---|
| 2 · mat siyah zırh | Pelerin mor, mor Yankı'nın rengi | Koyu çelik-gri pelerin |
| 3 · kurt kürkü | Kırmızı pelerin Rey referansından sızdı | Koyu kahve pelerin |
| 4 · deri ceket | Siluet farkı %21,2, eşik %22 | Turuncu kuşak kısalsın, omuz genişlesin |

Bu yüzden üçünün de A sayfası yeniden üretilecek.

## 6. Arda'nın kararı gereken noktalar

1. **Yalnız görünüş mü, istatistik de var mı?** Önerim: **yalnız
   görünüş.** İstatistik verirse zorluk eğrisi (`ekonomi-uretim.md`)
   ve "en iyi zırh" baskısı devreye girer. Ayrıca dövüş değerlerine
   (§7) dokunmadan anlamlı bir fark yaratmak zor.
2. **Fiyat.** Önerim **250 / 400 / 600** altın. Bir bölümün geliri ~240,
   tılsımlar 300–800 arası. Tılsımlar alındıktan sonra altın birikiyor;
   kıyafet bu birikmiş altını harcatıyor.
3. **Rey için hangi fikirler?** Önerim, önce tek sayfalık 3 deneme:
   (a) kukuletalı koyu yol pelerini, (b) zincir zırh ve tabard,
   (c) avcı derisi ve kürk yaka. Arda seçer, seçilenler tam sete gider.
4. **Kaç kıyafet?** Ardo 3 + Rey 3 = ~150 sayfa. 2 + 2 olursa ~100.
5. **Portre:** kıyafet başına 1 portre yapılsın mı? (Önerim: evet, ucuz.)
