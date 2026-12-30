# mode_manager: textual ve pseudokod LLR karşılaştırması

Bir ECU'nun Operational ve Maintenance modunu yöneten küçük bir C modülü. ECU, Maintenance mesajı açılıştan sonraki 5 saniye içinde gelirse ve kutunun yerde olduğunu gösteren discrete giriş (weight on wheels, WOW) ON ise Maintenance moda geçer.

![Dört senaryoda ECU modu: mesaj zamanında ve pin ON iken gelirse Maintenance, diğer üç senaryoda Operational](docs/scenarios.png)

Aynı HLR'lerden iki ayrı LLR seti yazıldı: biri textual, biri pseudokod. Her setin kendi testleri ve kendi koşum raporu var, ikisi de aynı kodda koştu.

**Öneri:** LLR'leri textual yazın; her cümlede sınırı, birimi ve hangi anda geçerli olduğunu belirtin. Pseudokodu, hesabın kendisi gereksinim olduğunda (filtre, CRC, kontrol kanunu) textual LLR'nin yanında kullanın.

## Sonuç

| | Textual | Pseudokod |
|---|---|---|
| LLR | 8 | 3 |
| Test | 12 / 12 geçti | 11 / 11 geçti |
| Satır, dal ve MC/DC kapsamı | %100 | %100 |
| Koda eklenen 33 hatadan yakalanan | 32 | 32 |
| Davranış aynı, kod farklı: kalan test | 0 / 12 | 9 / 11 |

## Avantajlar ve dezavantajlar

Örneklerin hepsi bu modülden. Sayılar, iki test setinin bilerek değiştirilmiş kodlarda koşulmasıyla bulundu ([karşılaştırma raporu](reports/comparison.md)).

| Konu | Textual | Pseudokod |
|---|---|---|
| LLR yanlış yazılırsa | **Avantaj.** "Maintenance modda kalma" ayrı bir cümledir (LLR-MODE_TXT-007) ve testi yandaki hatalı kodda kaldı. | **Dezavantaj.** Kod ve test aynı yanlışı izler. Pseudokoda fazladan bir `ELSE` eklenince Maintenance mod 10 ms sürdü, yine de 11 testin 11'i geçti. |
| Kod değişir, davranış aynı kalırsa | **Avantaj.** Sayaç yukarı yerine aşağı sayacak biçimde değiştirildi, 12 testin 12'si geçti. | **Dezavantaj.** Aynı değişiklikte 11 testin 9'u kaldı. LLR'nin ve testlerin yeniden yazılması gerekir. |
| İfadenin kesinliği | **Dezavantaj.** "500'üncü çağrı dahildir" denmeyip yalnızca "5 saniye" yazılınca, 5,01 saniyedeki mesajı da kabul eden hatalı kod bütün testlerden geçti. | **Avantaj.** `callCount < MAINTENANCE_WINDOW_CALLS` tek biçimde okunur. Aynı hatalı kod 2 testte kaldı. |
| Kodlama hatasını yakalama | **Eşit.** Koda tek tek eklenen 33 hatadan 32'sini yakaladı. Kaçırdığı hata davranışı değiştirmiyor. | **Eşit.** 33 hatadan 32'sini yakaladı. Kaçırdığı hatada mesaj saklanıyor ve pin sonradan ON olunca mod değişiyor. Kapsam bu kodda da %100. |
| İzlenebilirlik | **Avantaj.** HLR'den gelen 6 LLR'nin her biri tek bir HLR'ye bağlıdır. HLR'de olmayan iki karar ayrı ve türetilmiş LLR'lerdir. | **Dezavantaj.** LLR-MODE_PSC-002 iki HLR'yi ve HLR'de olmayan iki kararı tek blokta taşır. `Is Derived` alanı için tek bir doğru değer yoktur. |
| Test yazma | **Dezavantaj.** Senaryoları testi yazan bulur. 5 saniye sınırını denemek 500 çağrı ister. | **Avantaj.** Testler `IF`'lerden sırayla çıkar, her biri tek çağrıdır. Karşılığında iç değişkenlere erişmek gerekir. |
| Kodlama ve code review | **Dezavantaj.** Sayacı geliştirici tasarlar, cümle ile kod arasındaki bağı reviewer kurar. | **Avantaj.** Kod satır satır karşılaştırılır. `llrgen` aracının bu koddan çıkardığı pseudokod, LLR'lerle birebir aynıdır. |
| Sertifikasyon | **Avantaj.** Beklenen davranışı koddan bağımsız anlatır. Cümleler kodu satır satır tekrar ederse yandaki eleştiri burada da geçerlidir. | **Dezavantaj.** [Yasak değildir](https://www.easa.europa.eu/sites/default/files/dfu/CRD%20EASA%20Proposed%20CM-SWCEH-002.pdf), ama [FAA raporuna](https://www.faa.gov/sites/faa.gov/files/aircraft/air_cert/design_approvals/air_software/TC-15-27.pdf) göre koda çok yakın LLR'lerin testleri beklenen davranışı değil, yalnızca yazılmış kodu sınar. |

### Fazladan ELSE örneği

LLR-MODE_PSC-002'ye bilerek şu hata eklendi:

```
IF isMaintenanceMessageReceived AND isOnGround THEN
     SET currentMode TO MODE_MAINTENANCE
ELSE
     SET currentMode TO MODE_OPERATIONAL
ENDIF
```

Mesaj girişi tek çağrıda TRUE olduğu için mod bir sonraki çağrıda Operational'a döner. Kod bu pseudokoda uyduğundan, ondan türetilen 11 test geçer ve MC/DC %100 çıkar. Textual sette hatayı yalnızca LLR-MODE_TXT-007'nin testi bulur. O LLR yazılmasaydı textual testler de geçerdi.

## Dosyalar

| Dosya | İçerik |
|---|---|
| [`docs/requirements.md`](docs/requirements.md) | HLR'ler, açık noktaları, iki LLR seti ve data dictionary |
| [`source/`](source) | Modül (C99) |
| [`test/test_textual.c`](test/test_textual.c) | Textual LLR'lerin testleri, yalnızca modülün arayüzünü kullanır |
| [`test/test_pseudocode.c`](test/test_pseudocode.c) | Pseudokod LLR'lerin testleri, modülün iç değişkenlerini ayarlar |
| [`reports/report_textual.md`](reports/report_textual.md), [`reports/report_pseudocode.md`](reports/report_pseudocode.md) | Test case'ler ve koşum raporları |
| [`reports/comparison.md`](reports/comparison.md) | İki setin hatalı ve değiştirilmiş kodlardaki sonuçları |

## Testleri koşmak

Linux'ta veya Windows'ta WSL ile (Ubuntu 24.04):

```
sudo apt install gcc clang llvm libclang-rt-18-dev python3
cd mode_manager
python3 test/run_tests.py    # iki test setini koşar, koşum raporlarını yazar
python3 test/compare.py      # karşılaştırma raporunu yazar
```

Kapsam ölçümü clang 18 veya üstünü ister.

## Sınırlar

- Testler PC'de koştu, hedef işlemcide koşmadı.
- LLR'leri, kodu ve testleri Claude yazdı. DAL A'nın istediği bağımsızlık sağlanmadı.
- HLR'nin yazmadığı iki karar türetilmiş gereksinimdir (LLR-MODE_TXT-006 ve 007) ve onay bekler: pin OFF iken gelen mesaj saklanmaz, Maintenance moddan yalnızca yeniden açılışla çıkılır.

## Kaynaklar

- [FAA, DOT/FAA/TC-15/27](https://www.faa.gov/sites/faa.gov/files/aircraft/air_cert/design_approvals/air_software/TC-15-27.pdf) (2016), bölüm 3.7 ve 5: koda çok yakın LLR eleştirisi. Rapor tersine mühendislik projeleri için yazıldı.
- [EASA CM-SWCEH-002 Issue 01](https://www.easa.europa.eu/sites/default/files/dfu/certification-docs-certification-memorandum-EASA-CM-SWCEH-002-Software-Aspects-of-Certification.pdf) (2011): 24. bölümün başlığı "The Use of Pseudocode as Low-level Requirements".
- [EASA CM-SWCEH-002 Issue 02 önerisi](https://www.easa.europa.eu/en/downloads/5818/en) (2013): 24. bölüm, konu ED-94C/DO-248C FAQ #82'de açıklandığı için çıkarıldı.
- [EASA'nın yorumlara cevabı](https://www.easa.europa.eu/sites/default/files/dfu/CRD%20EASA%20Proposed%20CM-SWCEH-002.pdf): "We have rewritten this section and stated how pseudo-code may be used."
- [SKYbrary, Weight on Wheels](https://skybrary.aero/articles/weight-wheels-wow-systems): yerde discrete'inin yaygın adı

EASA'nın 24. bölümünün ve DO-248C FAQ #82'nin metnine erişilemedi, tablo bunların içeriğine dayanmıyor. Pseudokod LLR kullanmadan önce FAQ #82'ye bakılmalı.
