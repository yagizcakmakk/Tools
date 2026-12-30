# DTF-1 EEC Uygulama Yazılımı: Araç Yeterliliği Değerlendirmesi

| Doküman no | Sürüm | Tarih | DO-178C | Kontrol kategorisi |
|---|---|---|---|---|
| DTF1-TQ | 1.0 | 2026-12-30 | 12.2 | CC2 |

| Hazırlayan | Bağımsız gözden geçirme | Onay |
|---|---|---|
| Claude (yapay zekâ) | Yapılmadı (açık) | Yapılmadı (açık) |

> **Hiçbir araç nitelendirilmedi (PR-020).** Bu doküman hangi aracın hangi seviyede nitelendirme gerektirdiğini belirler ve araçların doğru çalıştığına ilişkin eldeki kanıtı listeler. Bu kanıt nitelendirmenin yerine geçmez.

## 1. Kural

Bir araç, çıktısı ayrıca doğrulanmadan DO-178C'nin istediği bir işi kaldırıyor, azaltıyor ya da kendisi yapıyorsa nitelendirilir (12.2.1). Gereken seviye, aracın ne yapabileceğine bağlıdır (12.2.2):

| Kriter | Aracın yapabileceği | Seviye A'da TQL |
|---|---|---|
| 1 | Çıktısı uçuş yazılımının parçasıdır, yazılıma hata ekleyebilir | TQL-1 |
| 2 | Doğrulama aracıdır ve sonucu, kendi yaptığı işin dışındaki bir etkinliği kaldırmak ya da azaltmak için de kullanılır | TQL-4 |
| 3 | Doğrulama aracıdır, bir hatayı gözden kaçırabilir | TQL-5 |

## 2. Geliştirme araçları

| Araç | İş | Çıktısı nasıl doğrulanıyor | Nitelendirme |
|---|---|---|---|
| arm-none-eabi-gcc, `as`, `ar` | Teslim edilen nesne kodu | Bütün testler bu nesne koduyla koşar, her dallanması incelenir (DTF1-SVR bölüm 6) | Gerekmez |
| `tools/llrgen.py`, `tools/build_docs.py` | LLR dokümanlarının veri sözlüğü | KL-3 gözden geçirmesi. Uçuş yazılımına girmez | Gerekmez |
| Claude (yapay zekâ) | Bütün iş ürünlerini yazdı | Bir insanın yazdığı iş ürünü gibi: gözden geçirme ve test. Bağımsız gözden geçirme açık (PR-018) | Araç sayılmaz, hiçbir çıktısına kredi verilmez |

## 3. Doğrulama araçları

Bu projede hiçbir aracın sonucu, başka bir etkinliği kaldırmak için kullanılmadı. Kriter 2 bu yüzden yoktur.

| Araç | Yaptığı iş | Hedef | Kriter | TQL |
|---|---|---|---|---|
| Test çatısı (`test/test.h`, `test/main.c`) | Beklenen ile alınan sonucu karşılaştırır | A-6.1 – A-6.4 | 3 | TQL-5 |
| QEMU `mps2-an500` | Nesne kodunu çalıştırır | A-6.1 – A-6.4 | 3 | TQL-5 |
| `llvm-cov`, `gcov-14` | Komut, karar, MC/DC kapsamasını ölçer | A-7.5 – A-7.7 | 3 | TQL-5 |
| `tools/object_code.py` | Nesne kodundaki dallanmaları kaynağa bağlar, çalışanları sayar | A-7.9 | 3 | TQL-5 |
| misracheck, cppcheck, Clang Static Analyzer, `gcc -fanalyzer`, derleyici uyarıları | Kod standardını ve çalışma zamanı hatalarını denetler | A-5.4, A-5.6 | 3 | TQL-5 |
| `tools/trace.py` | İzleri iki yönde denetler | A-3.6, A-4.6, A-5.5, A-7.3, A-7.4 | 3 | TQL-5 |
| `tools/verify.py` | Adımları koşar, karmaşıklığı ve çağrı yönünü ölçer, geçti/kaldı kararını verir | Yukarıdakilerin hepsi | 3 | TQL-5 |

| Araç | Neden nitelendirme gerekmez |
|---|---|
| `test/analysis/`, `test/engine_model.c` | Test prosedürüdür, KL-5 ile gözden geçirilir. Motor modelinin gerçek motora uygunluğu ayrıca gösterilmelidir |
| `tools/mutate.py`, `tools/trace_test.py` | Ek kanıt üretir, hiçbir hedef için kredi alınmaz |
| `tools/release.py`, `sha256sum`, Git | Sonuç bağımsız bir komutla denetlenir: `sha256sum -c docs/06_configuration/SHA256SUMS` |

## 4. Araçların hatayı bulabildiğine ilişkin kanıt

TQL-5'in özü, aracın bulması gereken hatayı bulduğunu kendi ortamında göstermektir. Eldeki kanıt:

| Araç | Kanıt | Kayıt |
|---|---|---|
| Test çatısı | Kaynağa 673 hata eklendi. 649'unda en az bir test başarısız oldu, kalan 24'ünün davranışı değiştirmediği gösterildi | `reports/faults.txt` |
| QEMU | 183 testin çıktısı, iki derleyicinin bilgisayardaki çıktısıyla birebir aynı | `reports/qemu.txt` |
| Kapsama araçları | Birbirinden bağımsız iki araç aynı sonuca ulaştı. Üçüncü bir ölçüm (nesne kodu dallanmaları) aynı sonucu verdi | `reports/coverage.txt`, `reports/object.txt` |
| `tools/object_code.py` | Geliştirme sırasında tek yönlü dallanmaları buldu (PR-010). Listedeki her satır elle denetlenebilir | `reports/object.txt` |
| MISRA araçları | İki farklı araç, farklı bulgular; açıklanmayan her bulgu adımı durdurur | `reports/static.txt` |
| `tools/trace.py` | 25 denetimin her biri için projenin kopyasına bir hata kondu, hepsi bulundu | `reports/tracetest.txt` |

## 5. Kalan iş

DO-330'a göre her TQL-5 aracı için gerekenler:

1. Aracın bu projede ne için kullanıldığı ve hangi hatayı bulması gerektiği (Tool Operational Requirements).
2. Bu gereksinimlerin DTF1-SECI'deki ortamda sınanması ve sonuçları.
3. Aracın sürümünün konfigürasyon denetimi altında olması (DTF1-SECI bunu sağlar).
4. Bağımsız kalite denetimi.

Ticari araçların (kapsama, MISRA) üreticilerinden hazır nitelendirme paketi alınabilir. Proje betikleri için en küçük iş, bölüm 4'teki hata denemelerini gereksinimlerle eşleştirip test durumu olarak yazmaktır. Diğer yol, betik çıktısının bir insan tarafından denetlenmesidir; bu yazılımın boyunda (861 satır kod, 82 LLR) bu da mümkündür.
