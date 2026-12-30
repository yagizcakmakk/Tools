# DTF-1 EEC Uygulama Yazılımı: Yazılım Kod Standardı

| Doküman no | Sürüm | Tarih | DO-178C | Kontrol kategorisi |
|---|---|---|---|---|
| DTF1-STD-CODE | 1.0 | 2026-12-30 | 11.8 | CC1 |

| Hazırlayan | Bağımsız gözden geçirme | Onay |
|---|---|---|
| Claude (yapay zekâ) | Yapılmadı (açık) | Yapılmadı (açık) |

## 1. Amaç ve kapsam

Bu standart `source/` altındaki C koduna uygulanır. `test/` ve `tools/` altındaki kod teslim edilmez; orada yalnızca bölüm 3 ve 4 geçerlidir.

## 2. Dil

| Kural | İçerik | Denetim |
|---|---|---|
| CODE-STD-01 | Dil ISO/IEC 9899:1999'dur (C99). Derleyici eklentisi, satır içi assembler ve `#pragma` yoktur. | `-std=c99 -pedantic` |
| CODE-STD-02 | MISRA C:2012 (TC1, AMD1, AMD2) bütün zorunlu ve gerekli kurallarıyla uygulanır. Öneri (advisory) kuralları da uygulanır; sapma bölüm 7'de gerekçelendirilir. | misracheck, cppcheck |
| CODE-STD-03 | Yalnızca `<stdbool.h>` ve `<stdint.h>` kullanılır. Standart kitaplıktan fonksiyon çağrılmaz. | misracheck, objdump |
| CODE-STD-04 | `goto`, `union`, bit alanı, fonksiyon işaretçisi, değişken uzunluklu dizi ve özyineleme yoktur. | MISRA, gözden geçirme |
| CODE-STD-05 | Koşullu derleme yalnızca başlık dosyası korumasında kullanılır. Test için özel kod yolu yoktur. | Gözden geçirme |

## 3. Adlandırma

| Öge | Biçim | Örnek |
|---|---|---|
| Fonksiyon | lowerCamelCase, dış fonksiyon modül adıyla başlar | `overspeedUpdate` |
| Değişken, üye, parametre | lowerCamelCase | `fuelFlow` |
| `bool` | `is` ile başlar | `isLatched` |
| Tür | lowerCamelCase ve `_t` | `signalState_t` |
| Makro, enum üyesi | BÜYÜK_HARF, enum üyesi türün önekiyle | `MODE_RUN` |
| Dosya | küçük harf ve alt çizgi | `fuel_control.c` |

Adlar İngilizce ve açıktır. Yalnızca bu kısaltmalar kullanılır: N1, N2, ITT, PS3, TLA, CCDL, EEC, Accel, App, Util, Init, Min, Max, Ok. Tek harfli ad yalnızca döngü sayacında (`i`, `j`) ve genel matematik işlevlerinde (`a`, `b`, `x`, `y`) kullanılır.

## 4. Yazım

| Kural | İçerik |
|---|---|
| CODE-STD-10 | Girinti 4 boşluk, satır en çok 160 karakter (`tools/verify.py metrics` denetler), süslü parantez kendi satırında. |
| CODE-STD-11 | Satır başına bir bildirim. |
| CODE-STD-12 | `if`, `else`, `for`, `switch` gövdesi her zaman süslü parantez içindedir. |
| CODE-STD-13 | Koşullardaki alt ifadeler parantez içindedir: `(a > b) && (!isTest)`. |

## 5. Yorumlar

| Kural | İçerik |
|---|---|
| CODE-STD-20 | Yorumlar İngilizcedir. Her dosya, tür, üye, makro, global sabit ve fonksiyonun Doxygen açıklaması vardır. |
| CODE-STD-21 | Parametre ve verilerin geçerli aralığı `@range` ile yazılır. LLR dokümanının veri sözlüğü bu etiketlerden üretilir. |
| CODE-STD-22 | LLR'yi gerçekleyen kodun başında LLR numarası yazılır. |
| CODE-STD-23 | Yorum kodu tekrar etmez, nedenini anlatır. |

## 6. Yapı ve hesap

| Kural | İçerik | Denetim |
|---|---|---|
| CODE-STD-30 | Bir fonksiyonun tek çıkışı vardır (`return` en sonda). | MISRA 15.5 |
| CODE-STD-31 | `if ... else if` zinciri `else` ile biter; `switch` içinde her `case` `break` ile biter ve `default` vardır. Boş `else` ya da `default` neden boş olduğunu yazar. | MISRA 15.7, 16.x |
| CODE-STD-32 | Döngüsel karmaşıklık en çok 15, iç içe geçme en çok 4, fonksiyon en çok 100 satır. | `tools/verify.py metrics` |
| CODE-STD-33 | Döngü sayacı `uint32_t`'dir, sınırı sabittir, gövdede değiştirilmez. | MISRA 14.2, gözden geçirme |
| CODE-STD-34 | Yazılabilir statik ya da global veri yoktur. Dosya düzeyindeki tablolar `static const`'tır. | objdump (`.data` ve `.bss` boş) |
| CODE-STD-35 | Bütün değişkenler kullanılmadan önce yazılmış olur. | Clang Static Analyzer |
| CODE-STD-36 | Örtük tür dönüşümü yoktur. Kayan nokta sabitleri `F` ile biter. | `-Wconversion`, MISRA 10.x |
| CODE-STD-37 | Kayan nokta karşılaştırmasında `==` ve `!=` kullanılmaz. Aralık denetimi NaN için yanlış sonucunu verir. | `-Wfloat-equal`, gözden geçirme |
| CODE-STD-38 | Gereksinimi olmayan denetim yazılmaz. Örneğin işaretçilerin NULL olmaması arayüz varsayımıdır (ASM-02) ve kodda ayrıca denetlenmez. | KL-4 |
| CODE-STD-39 | Her uyarı hatadır. Uyarı, kodla değil seçenekle kapatılmaz. | `-Werror` |

## 7. MISRA sapmaları

Sapmanın kaydı bu tablodadır. Koda ayrıca `MISRA-DEV` notu yazılmaz, çünkü sapmalar tek tek satırlara değil tasarım kararlarına aittir. `tools/deviations.csv`, araçların bulgularını bu tablodaki numaralara bağlar. Tabloda karşılığı olmayan bulgu ve bulgusu kalmamış sapma, `tools/verify.py` adımını başarısız yapar.

| No | Kural (tür) | Nerede | Sapma ya da araç hatası | Gerekçe |
|---|---|---|---|---|
| DEV-1 | Rule 8.7 (öneri), cppcheck `unusedFunction` | `eecAppInit`, `eecAppStep` | Dış bağlantılı fonksiyon bu kitaplığın içinde kullanılmıyor | İkisi teslim edilen kitaplığın arayüzüdür, OS çağırır |
| DEV-2 | Rule 8.9 (öneri) | `static const` tablolar: `engine_mode.c`, `fuel_control.c`, `overspeed.c`, `signal_select.c` | Tek fonksiyonun kullandığı tablo dosya düzeyinde duruyor | Tablolar gereksinimlerdeki tabloların karşılığıdır. Dosyanın başında durunca veri sözlüğüne girer ve tek yerde gözden geçirilir. Bellek yeri ve ömrü aynıdır |
| DEV-3 | Dir 4.8 (öneri) | `tablePoint_t`, `faultCounter_t` | Yalnızca işaretçisi kullanılan yapının içi görünüyor | Araç dosya başına bakar. İki yapı başka yapıların ve dizilerin içinde değer olarak kullanılır, bu yüzden içi bilinmek zorundadır |
| DEV-4 | Rule 8.13 (öneri) | `sensors`, `signalUpdate` | Araç hatası: "`const` olabilir" | Parametre zaten `const`'tır. misracheck dizi parametresindeki `const`'u görmüyor |
| DEV-5 | Rule 10.4 (gerekli) | `signal_select.c`, `isHighSelected` | Araç hatası: farklı temel türler | cppcheck sistem başlıkları olmadan çalışır ve `bool` türünü tanımaz. İki işlenen de `bool`'dur; misracheck bulgu vermez |

Gerekli ve zorunlu kurallardan sapma yoktur.
