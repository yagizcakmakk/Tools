# Karşılaştırma koşumları

`test/compare.py` ile üretildi. Test numaraları: textual için `TC-MODE_TXT-`, pseudokod için `TC-MODE_PSC-`.

## 1. Koda tek tek eklenen hatalar

33 hatadan textual test seti **32**, pseudokod test seti **32** tanesini yakaladı.

| No | Yer | Hata | Yakalayan textual testler | Yakalayan pseudokod testler |
|---|---|---|---|---|
| 1 | Init | Mod ataması silindi | 012 | 001 |
| 2 | Init | Mod `MODE_MAINTENANCE` yapılıyor | 001, 002, 003, 004, 005, 006, 007, 008, 009, 010, 011, 012 | 001 |
| 3 | Init | Sayaç ataması silindi | 012 | 001 |
| 4 | Init | Sayaç 1'den başlıyor | 003, 012 | 001 |
| 5 | Pencere | `<` yerine `<=` | 004, 011 | 007, 008 |
| 6 | Pencere | `<` yerine `>` | 002, 003, 009, 010, 012 | 002, 003, 004, 005, 006, 009 |
| 7 | Pencere | `<` yerine `>=` | 002, 003, 009, 010, 012 | 002, 003, 004, 005, 006, 007, 008, 009 |
| 8 | Pencere | `<` yerine `==` | 002, 003, 009, 010, 012 | 002, 003, 004, 005, 006, 007, 008 |
| 9 | Pencere | `<` yerine `!=` | **yakalamadı** | 009 |
| 10 | Pencere | Koşul hep TRUE | 004, 011 | 007, 008, 009 |
| 11 | Pencere | Koşul hep FALSE | 002, 003, 009, 010, 012 | 002, 003, 004, 005, 006 |
| 12 | Pencere | Sınır 499 | 003, 012 | 006 |
| 13 | Pencere | Sınır 501 | 004, 011 | 007, 008 |
| 14 | Sayaç | Artırma silindi | 004, 011 | 002, 003, 004, 005, 006 |
| 15 | Sayaç | Artırma yerine azaltma | 003, 009, 012 | 002, 003, 004, 005, 006 |
| 16 | Sayaç | 2 artırılıyor | 003, 012 | 002, 003, 004, 005, 006 |
| 17 | Geçiş | `&&` yerine `\|\|` | 003, 004, 005, 006, 008, 009, 011, 012 | 003, 004 |
| 18 | Geçiş | Mesaj koşulu yok | 003, 004, 006, 008, 009, 011, 012 | 004 |
| 19 | Geçiş | Pin koşulu yok | 005, 008, 009 | 003 |
| 20 | Geçiş | Mesaj koşulu ters | 002, 003, 004, 006, 008, 009, 010, 011, 012 | 002, 004, 006 |
| 21 | Geçiş | Pin koşulu ters | 002, 003, 005, 008, 009, 010, 012 | 002, 003, 006 |
| 22 | Geçiş | Koşul hep TRUE | 003, 004, 005, 006, 007, 008, 009, 011, 012 | 003, 004 |
| 23 | Geçiş | Koşul hep FALSE | 002, 003, 009, 010, 012 | 002, 006 |
| 24 | Geçiş | Mod ataması silindi | 002, 003, 009, 010, 012 | 002, 006 |
| 25 | Geçiş | Mod `MODE_OPERATIONAL` yapılıyor | 002, 003, 009, 010, 012 | 002, 006 |
| 26 | GetMode | Hep `MODE_OPERATIONAL` dönüyor | 002, 003, 009, 010, 012 | 011 |
| 27 | GetMode | Hep `MODE_MAINTENANCE` dönüyor | 001, 002, 003, 004, 005, 006, 007, 008, 009, 010, 011, 012 | 010 |
| 28 | Tasarım | Koşul sağlanmayınca `ELSE` ile Operational'a dönülüyor | 010 | 005 |
| 29 | Tasarım | Pencere kapanınca Operational'a dönülüyor | 010 | 008 |
| 30 | Tasarım | Sayaç pencere kapandıktan sonra da artıyor (65.536 çağrıda başa döner) | 011 | 007, 008, 009 |
| 31 | Tasarım | Sayaç 8 bit (500'e ulaşamaz) | 004, 011 | 006, 007, 008, 009 |
| 32 | Tasarım | Pin OFF iken gelen mesaj pencereyi kapatıyor | 009 | 003 |
| 33 | Tasarım | Mesaj saklanıyor, pin sonradan ON olunca geçiliyor | 008, 009 | **yakalamadı** |

- 9 numaralı hata davranışı değiştirmez: sayaç normal çalışmada 500'ü aşmaz. Pseudokod testi bunu, sayacı elle 65.535 yaparak görür.
- 33 numaralı hata ancak arka arkaya çağrılarda görülür. Pseudokod testleri fonksiyonu bir kez çağırdığı için geçer; bu koddaki kapsamları satır 22/22, dal 8/8, MC/DC 2/2.

## 2. Davranış aynı, kod farklı

Sayaç 0'dan 500'e artmak yerine 500'den 0'a azalıyor.

| Test seti | Kalan test |
|---|---|
| Textual | 0 / 12 |
| Pseudokod | 9 / 11 (001, 002, 003, 004, 005, 006, 007, 008, 009) |

## 3. Hata pseudokod LLR'nin kendisinde

LLR-MODE_PSC-002'ye `ELSE SET currentMode TO MODE_OPERATIONAL` eklendi. Kod ve TC-MODE_PSC-005'in beklenen değeri bu pseudokoda göre yazıldı. Maintenance mod bu kodda tek çağrı (10 ms) sürer.

| Test seti | Kalan test |
|---|---|
| Hatalı pseudokoddan türetilen testler | 0 / 11 (satır 21/21, dal 6/6, MC/DC 2/2) |
| Textual | 1 / 12 (010) |

## 4. Textual LLR muğlak

LLR-MODE_TXT-002'den "500'üncü çağrı dahildir" çıkarıldı, geriye "pencere 5 saniyedir" kaldı. Testler bu yüzden sonucu kesin olan 4 ve 6 saniyede yapıldı.

| Test seti | Son kabul 5,00 s (doğru kod) | Son kabul 5,01 s (`<=`) |
|---|---|---|
| Muğlak LLR'den türetilen textual testler, kalan | 0 / 12 | 0 / 12 |
| Asıl textual testler, kalan | 0 / 12 | 2 / 12 (004, 011) |
| Pseudokod testleri, kalan | 0 / 11 | 2 / 11 (007, 008) |
