# DTF-1 EEC Uygulama Yazılımı: DO-178C Seviye A Uyum Matrisi

| Doküman no | Sürüm | Tarih | DO-178C | Kontrol kategorisi |
|---|---|---|---|---|
| DTF1-CM | 1.3 | 2026-12-30 | 9.3, Ek A | CC2 |

| Hazırlayan | Bağımsız gözden geçirme | Onay |
|---|---|---|
| Claude (yapay zekâ) | Yapılmadı (açık) | Yapılmadı (açık) |

Seviye A'nın 71 hedefi, her birinin kanıtı ve durumu. Hedefler kısaltılmış Türkçe özetlerdir. Standardın ücretli metni bu projede elde değildi; liste ve "B" sütunu kullanılmadan önce özgün Ek A ile karşılaştırılmalıdır.

## 1. Özet

| Durum | Anlamı | Hedef sayısı |
|---|---|---|
| **Karşılandı** | Kanıt tamam, hedef bağımsızlık istemiyor | 30 |
| **Bağımsızlık açık** | Kanıt tamam, ama hazırlayan ile doğrulayan aynı (PR-018) | 27 |
| **Donanım açık** | Gerçek EEC kartı ya da OS gerekiyor (PR-019) | 6 |
| **Dışarıya bağlı** | Sistem süreci ya da otorite gerekiyor | 4 |
| **Kısmen** | Bir bölümü eksik | 1 |
| **Uygulanmaz** | Bu yazılımda karşılığı yok | 3 |
| Toplam | | 71 |

**Sonuç: yazılım, Seviye A'nın bütün hedeflerini karşılamış sayılmaz.** Bağımsızlık isteyen 30 hedefin 3'ü uygulanmaz, 27'sinin kanıtı bağımsız bir gözden geçirmeyi bekler. "PR-020" yazan satırlarda kanıtı bir araç üretti ve araç nitelendirilmedi; bu hedefler için ya araç nitelendirilir ya da çıktısı elle doğrulanır.

"B" sütunu, Seviye A'da bağımsızlık istenen hedefleri gösterir.

## 2. Tablo A-1: planlama

| No | Hedef | Bölüm | B | Kanıt | Durum |
|---|---|---|---|---|---|
| A-1.1 | Süreçlerin faaliyetleri tanımlı | 4.1.a | | DTF1-PSAC, SDP, SVP, SCMP, SQAP | Karşılandı |
| A-1.2 | Yaşam döngüsü, süreçler arası ilişki ve geçiş kriterleri tanımlı | 4.1.b | | DTF1-SDP bölüm 3 | Karşılandı |
| A-1.3 | Yaşam döngüsü ortamı seçili ve tanımlı | 4.1.c | | DTF1-SDP bölüm 5, DTF1-SECI | Karşılandı |
| A-1.4 | Ek hususlar ele alınmış | 4.1.d | | DTF1-PSAC bölüm 8, DTF1-TQ | Karşılandı |
| A-1.5 | Geliştirme standartları tanımlı | 4.1.e | | DTF1-STD-REQ, STD-DES, STD-CODE | Karşılandı |
| A-1.6 | Planlar DO-178C'ye uygun | 4.1.f | | DTF1-REV bölüm 3 | Karşılandı |
| A-1.7 | Planların hazırlanması ve değişikliği eşgüdümlü | 4.1.g | | DTF1-REV bölüm 3, DTF1-SCMR | Karşılandı |

## 3. Tablo A-2: geliştirme

| No | Hedef | Bölüm | B | Kanıt | Durum |
|---|---|---|---|---|---|
| A-2.1 | Üst seviye gereksinimler yazılmış | 5.1.1.a | | DTF1-SRD: 75 HLR | Karşılandı |
| A-2.2 | Türetilmiş HLR'ler sistem süreçlerine bildirilmiş | 5.1.1.b | | DTF1-SDD bölüm 8.1: 10 türetilmiş HLR | Dışarıya bağlı: değerlendirecek sistem süreci yok (PR-021) |
| A-2.3 | Yazılım mimarisi yazılmış | 5.2.1.a | | DTF1-SDD bölüm 2 – 6 | Karşılandı |
| A-2.4 | Alt seviye gereksinimler yazılmış | 5.2.1.a | | 7 LLR dokümanı: 82 LLR | Karşılandı |
| A-2.5 | Türetilmiş LLR'ler sistem süreçlerine bildirilmiş | 5.2.1.b | | Türetilmiş LLR yok | Karşılandı |
| A-2.6 | Kaynak kod yazılmış | 5.3.1.a | | `source/` | Karşılandı |
| A-2.7 | Çalıştırılabilir nesne kodu üretilmiş ve hedefe yüklenmiş | 5.4.1.a | | `delivery/libdtf1_as.a`, `reports/target.txt` | Donanım açık: EEC kartına yüklenmedi |

## 4. Tablo A-3: gereksinimlerin doğrulanması

| No | Hedef | Bölüm | B | Kanıt | Durum |
|---|---|---|---|---|---|
| A-3.1 | HLR'ler sistem gereksinimlerine uygun | 6.3.1.a | B | DTF1-REV bölüm 4 | Bağımsızlık açık |
| A-3.2 | HLR'ler doğru ve tutarlı | 6.3.1.b | B | DTF1-REV bölüm 4 | Bağımsızlık açık |
| A-3.3 | HLR'ler hedef işlemciyle uyumlu | 6.3.1.c | | DTF1-REV bölüm 4, DTF1-SVR 3.1, 3.2 | Karşılandı |
| A-3.4 | HLR'ler doğrulanabilir | 6.3.1.d | | DTF1-REV bölüm 4; 73'ü testle, 2'si analizle doğrulandı | Karşılandı |
| A-3.5 | HLR'ler standarda uygun | 6.3.1.e | | DTF1-REV bölüm 4, DTF1-SQAR bölüm 4 | Karşılandı |
| A-3.6 | HLR'ler sistem gereksinimlerine izlenebilir | 6.3.1.f | | DTF1-TRACE | Karşılandı (PR-020) |
| A-3.7 | Algoritmalar doğru | 6.3.1.g | B | DTF1-REV bölüm 4, `reports/campaign.txt` | Bağımsızlık açık |

## 5. Tablo A-4: tasarımın doğrulanması

| No | Hedef | Bölüm | B | Kanıt | Durum |
|---|---|---|---|---|---|
| A-4.1 | LLR'ler HLR'lere uygun | 6.3.2.a | B | DTF1-REV bölüm 5 | Bağımsızlık açık |
| A-4.2 | LLR'ler doğru ve tutarlı | 6.3.2.b | B | DTF1-REV bölüm 5 | Bağımsızlık açık |
| A-4.3 | LLR'ler hedef işlemciyle uyumlu | 6.3.2.c | | DTF1-SDD bölüm 6, 9 | Karşılandı |
| A-4.4 | LLR'ler doğrulanabilir | 6.3.2.d | | Hepsi testle doğrulandı | Karşılandı |
| A-4.5 | LLR'ler standarda uygun | 6.3.2.e | | DTF1-REV bölüm 5, DTF1-SQAR bölüm 4 | Karşılandı |
| A-4.6 | LLR'ler HLR'lere izlenebilir | 6.3.2.f | | DTF1-TRACE | Karşılandı (PR-020) |
| A-4.7 | Algoritmalar doğru | 6.3.2.g | B | DTF1-SDD bölüm 5, 6, DTF1-REV bölüm 5 | Bağımsızlık açık |
| A-4.8 | Mimari HLR'lerle uyumlu | 6.3.3.a | B | DTF1-REV bölüm 5 | Bağımsızlık açık |
| A-4.9 | Mimari tutarlı: veri ve kontrol akışı | 6.3.3.b | B | DTF1-SDD bölüm 3, 4, `reports/metrics.txt` | Bağımsızlık açık |
| A-4.10 | Mimari hedef işlemciyle uyumlu | 6.3.3.c | | DTF1-SDD bölüm 3, 9 | Karşılandı |
| A-4.11 | Mimari doğrulanabilir | 6.3.3.d | | Özyineleme yok, döngüler sınırlı: `reports/object.txt` | Karşılandı |
| A-4.12 | Mimari standarda uygun | 6.3.3.e | | DTF1-REV bölüm 5 | Karşılandı |
| A-4.13 | Bölümlemenin bütünlüğü | 6.3.3.f | B | Bölümleme yok, iddia da edilmiyor | Uygulanmaz |

## 6. Tablo A-5: kod ve entegrasyonun doğrulanması

| No | Hedef | Bölüm | B | Kanıt | Durum |
|---|---|---|---|---|---|
| A-5.1 | Kod LLR'lere uygun | 6.3.4.a | B | DTF1-REV bölüm 6 | Bağımsızlık açık |
| A-5.2 | Kod mimariye uygun | 6.3.4.b | B | DTF1-REV bölüm 6, `reports/metrics.txt` | Bağımsızlık açık |
| A-5.3 | Kod doğrulanabilir | 6.3.4.c | | Test için değiştirilmedi; ulaşılamayan kod yok | Karşılandı |
| A-5.4 | Kod standarda uygun | 6.3.4.d | | `reports/static.txt`, DTF1-REV bölüm 6 | Karşılandı (PR-020) |
| A-5.5 | Kod LLR'lere izlenebilir | 6.3.4.e | | DTF1-TRACE | Karşılandı (PR-020) |
| A-5.6 | Kod doğru ve tutarlı | 6.3.4.f | B | DTF1-REV bölüm 6, DTF1-SVR 3.1, 3.2, 3.6 | Bağımsızlık açık |
| A-5.7 | Entegrasyonun çıktısı tam ve doğru | 6.3.5.a | | `reports/target.txt`; OS ile bağlama yapılmadı | Donanım açık |
| A-5.8 | Parametre verisi doğru ve tam | 6.6.a | B | Parametre verisi yok | Uygulanmaz |
| A-5.9 | Parametre verisinin doğrulanması tamam | 6.6.b | B | Parametre verisi yok | Uygulanmaz |

## 7. Tablo A-6: test

| No | Hedef | Bölüm | B | Kanıt | Durum |
|---|---|---|---|---|---|
| A-6.1 | Nesne kodu HLR'lere uygun | 6.4.a | | 85 test durumu, teslim edilen kitaplık QEMU'da | Donanım açık (PR-020) |
| A-6.2 | Nesne kodu HLR'lere göre sağlam | 6.4.b | | R türündeki HLR testleri, arıza kampanyası | Donanım açık (PR-020) |
| A-6.3 | Nesne kodu LLR'lere uygun | 6.4.c | B | 101 test durumu, teslim edilen kitaplık QEMU'da | Bağımsızlık açık (PR-020) |
| A-6.4 | Nesne kodu LLR'lere göre sağlam | 6.4.d | B | R türündeki LLR testleri | Bağımsızlık açık (PR-020) |
| A-6.5 | Nesne kodu hedef işlemciyle uyumlu | 6.4.e | | Komut kümesi, bellek ve yığın gösterildi; süre tahmin | Donanım açık |

## 8. Tablo A-7: doğrulamanın doğrulanması

| No | Hedef | Bölüm | B | Kanıt | Durum |
|---|---|---|---|---|---|
| A-7.1 | Test prosedürleri doğru | 6.4.5.b | B | DTF1-REV bölüm 7 | Bağımsızlık açık |
| A-7.2 | Test sonuçları doğru, farklar açıklanmış | 6.4.5.c | B | DTF1-SVR bölüm 4, DTF1-REV bölüm 8 | Bağımsızlık açık |
| A-7.3 | HLR'lerin test kapsaması | 6.4.4.a | B | DTF1-TRACE, DTF1-SVR 5.1 | Bağımsızlık açık (PR-020) |
| A-7.4 | LLR'lerin test kapsaması | 6.4.4.b | B | DTF1-TRACE, DTF1-SVR 5.1 | Bağımsızlık açık (PR-020) |
| A-7.5 | MC/DC kapsaması | 6.4.4.c | B | `reports/coverage.txt`: %100, iki araç | Bağımsızlık açık (PR-020) |
| A-7.6 | Karar kapsaması | 6.4.4.c | B | `reports/coverage.txt`: %100, iki araç | Bağımsızlık açık (PR-020) |
| A-7.7 | Komut kapsaması | 6.4.4.c | B | `reports/coverage.txt`: %100, iki araç | Bağımsızlık açık (PR-020) |
| A-7.8 | Veri ve kontrol bağlaşımı kapsaması | 6.4.4.d | B | DTF1-SDD bölüm 4, `reports/faults.txt` | Bağımsızlık açık |
| A-7.9 | Kaynağa izlenemeyen nesne kodunun doğrulanması | 6.4.4.c | B | DTF1-SVR bölüm 6, `reports/object.txt` | Bağımsızlık açık (PR-020) |

## 9. Tablo A-8: konfigürasyon yönetimi

| No | Hedef | Bölüm | B | Kanıt | Durum |
|---|---|---|---|---|---|
| A-8.1 | Konfigürasyon ögeleri tanımlı | 7.1.a | | DTF1-SCI | Karşılandı |
| A-8.2 | Taban çizgileri ve izlenebilirlik | 7.1.b | | DTF1-SCMR bölüm 2, 4 | Karşılandı |
| A-8.3 | Problem raporu, değişiklik denetimi, gözden geçirmesi ve durum izleme | 7.1.c – f | | DTF1-PR, DTF1-SCMR bölüm 3, 5 | Karşılandı |
| A-8.4 | Arşivleme, geri alma ve sürüm | 7.1.g | | DTF1-SCMR bölüm 6 | Kısmen: ikinci kopya ve araç arşivi yok (PR-022) |
| A-8.5 | Yazılım yükleme denetimi | 7.1.h | | DTF1-SCMP bölüm 9: parça numarası ve özet hazır | Donanım açık: yükleme yapılmadı |
| A-8.6 | Yaşam döngüsü ortamının denetimi | 7.1.i | | DTF1-SECI, `reports/environment.txt` | Karşılandı |

## 10. Tablo A-9: kalite güvence

| No | Hedef | Bölüm | B | Kanıt | Durum |
|---|---|---|---|---|---|
| A-9.1 | Planlar ve standartlar DO-178C'ye göre hazırlanmış ve gözden geçirilmiş | 8.1.a | B | DTF1-SQAR bölüm 2 | Bağımsızlık açık |
| A-9.2 | Süreçler planlara uygun | 8.1.b | B | DTF1-SQAR bölüm 3 | Bağımsızlık açık |
| A-9.3 | Süreçler standartlara uygun | 8.1.b | B | DTF1-SQAR bölüm 4 | Bağımsızlık açık |
| A-9.4 | Geçiş kriterleri sağlanmış | 8.1.c | B | DTF1-SQAR bölüm 5: iki sapma | Bağımsızlık açık |
| A-9.5 | Uygunluk gözden geçirmesi yapılmış | 8.1.d | B | DTF1-SQAR bölüm 6 | Bağımsızlık açık |

## 11. Tablo A-10: sertifikasyon ilişkisi

| No | Hedef | Bölüm | B | Kanıt | Durum |
|---|---|---|---|---|---|
| A-10.1 | Otorite ile iletişim ve ortak anlayış | 9.a | | – | Dışarıya bağlı: otorite yok |
| A-10.2 | Uyum yöntemi önerilmiş, PSAC üzerinde anlaşılmış | 9.b | | DTF1-PSAC hazır | Dışarıya bağlı: sunulmadı |
| A-10.3 | Uyum gösterilmiş | 9.c | | DTF1-SAS, DTF1-SCI hazır | Dışarıya bağlı: sunulmadı |
