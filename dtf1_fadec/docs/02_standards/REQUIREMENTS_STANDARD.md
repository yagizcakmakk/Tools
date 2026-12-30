# DTF-1 EEC Uygulama Yazılımı: Yazılım Gereksinim Standardı

| Doküman no | Sürüm | Tarih | DO-178C | Kontrol kategorisi |
|---|---|---|---|---|
| DTF1-STD-REQ | 1.0 | 2026-12-30 | 11.6 | CC1 |

| Hazırlayan | Bağımsız gözden geçirme | Onay |
|---|---|---|
| Claude (yapay zekâ) | Yapılmadı (açık) | Yapılmadı (açık) |

## 1. Amaç ve kapsam

Bu standart, üst seviye gereksinimlerin (HLR) nasıl yazılacağını tanımlar. DTF1-SRD'ye uygulanır. LLR'lerin kuralları DTF1-STD-DES'tedir.

"Yapacaktır" zorunluluk bildirir. Gereksinim cümlesi dışındaki açıklama gereksinim değildir.

## 2. Biçim

| Kural | İçerik |
|---|---|
| REQ-STD-01 | Her HLR'nin tek ve değişmeyen numarası vardır: `HLR-<grup>-nnn`. Silinen numara yeniden kullanılmaz. |
| REQ-STD-02 | Her HLR şu nitelikleri taşır: numara, metin, tür, türetilmiş mi, iz, doğrulama yöntemi. Türetilmiş HLR'de gerekçe zorunludur. |
| REQ-STD-03 | Tür şunlardan bir ya da birkaçıdır: Functional, Operational, Performance, Interface, Safety, Constraint. Bir arıza durumunu önleyen HLR'nin türünde *Safety* bulunur. |
| REQ-STD-04 | Doğrulama yöntemi Test, Analysis ya da Review'dur. Test ilk seçenektir, diğerleri yalnızca test yapılamıyorsa kullanılır. |
| REQ-STD-05 | Metin Türkçedir. Kod adları, mod adları ve DO-178C terimleri özgün haliyle yazılır. |

## 3. İçerik

| Kural | İçerik |
|---|---|
| REQ-STD-10 | Bir HLR yazılımın **ne** yapacağını dışarıdan görülebilen davranışla anlatır. Değişken, fonksiyon ya da veri yapısı adı içermez. Arayüzde görünen adlar (mod, arıza biti) kullanılabilir. |
| REQ-STD-11 | Tetikleyen koşul, istenen sonuç ve süre açıkça yazılır. "Uygun şekilde", "yeterince", "gerekirse", "hızlı" gibi sözcükler yasaktır. |
| REQ-STD-12 | Her sayının birimi ve gerekiyorsa toleransı vardır. |
| REQ-STD-13 | Sınırın kendisinin hangi tarafa ait olduğu yazılır: "%106'nın üzerinde" ya da "en az %20". |
| REQ-STD-14 | Yazılımın saydığı süreler hem zaman birimiyle hem 10 ms'lik çevrim sayısıyla verilir, biri parantez içindedir. Motorda ölçülen süreler yalnızca zaman birimiyle verilir. |
| REQ-STD-15 | Aynı anda gerçekleşebilen koşulların önceliği yazılır. |
| REQ-STD-16 | Geçersiz girdi, aralık dışı değer ve kaybolan veri için davranış ayrıca yazılır. |
| REQ-STD-17 | Bir HLR tek bir davranış anlatır. Birlikte anlamlı olan değerler (sınır tablosu gibi) tek HLR'de tabloyla verilebilir. |
| REQ-STD-18 | Gereksinimi olmayan koruma yazılmaz. Bir koruma gerekiyorsa önce HLR'si yazılır ve gerekçelendirilir. |

## 4. İz ve türetilmiş gereksinimler

| Kural | İçerik |
|---|---|
| REQ-STD-20 | Her HLR, karşıladığı bütün SYS maddelerine izlenir. |
| REQ-STD-21 | Bir SYS maddesinden doğrudan çıkmayan ya da ondan fazlasını söyleyen HLR türetilmiştir. |
| REQ-STD-22 | Türetilmiş HLR'ler sistem güvenlik sürecine listeyle bildirilir (DTF1-SDD bölüm 8). |

## 5. Örnek

Gerçek bir motor kontrol projesinin gereksinimlerini biçimsel dile çeviren bir çalışma, özgün metinlerdeki "kontrol hedeflerini sağlayacak" gibi ifadelerin ve yazılmamış tetikleyicilerin doğrulamayı engellediğini göstermiştir (DTF1-RES bölüm 5). Aynı işlevin iki yazımı:

| | Metin |
|---|---|
| Yanlış | Yazılım, aşırı devir durumunda motoru güvenli şekilde ve gecikmeden durduracaktır. |
| Doğru | Yazılım, N1 %107'nin ya da N2 %106'nın üzerinde art arda 3 çevrim (30 ms) kaldığında, aynı çevrimde aşırı devir solenoidinin enerjilenmesini isteyecektir. |

Yanlış yazımda "aşırı devir", "güvenli" ve "gecikmeden" ölçülemez. Doğru yazımdan test durumu doğrudan çıkar: 2 çevrim (istek yok), 3 çevrim (istek var), %107,0 (istek yok).

## 6. Araçlar

HLR'ler Markdown tablosu olarak yazılır. `tools/trace.py` numaraların tekliğini, niteliklerin eksiksiz olduğunu ve izleri denetler. İçerik kuralları (REQ-STD-10 – 18) gözden geçirmede KL-2 ile denetlenir.
