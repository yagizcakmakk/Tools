# DTF-1 EEC Uygulama Yazılımı: Kalite Güvence Kayıtları

| Doküman no | Sürüm | Tarih | DO-178C | Kontrol kategorisi |
|---|---|---|---|---|
| DTF1-SQAR | 1.6 | 2026-12-30 | 11.19 | CC2 |

| Hazırlayan | Bağımsız gözden geçirme | Onay |
|---|---|---|
| Claude (yapay zekâ) | Yapılmadı (açık) | Yapılmadı (açık) |

> **Bu denetimler bağımsız değildir.** Denetleyen, yazılımı geliştiren yapay zekânın kendisidir. Tablo A-9'un beş hedefi bu yüzden açıktır (PR-018). Kayıtlar, bağımsız kalite sorumlusunun hangi örneği nasıl inceleyeceğini göstermek için tutuldu.

## 1. Özet

| No | Faaliyet | Kapsam | Sonuç | Bulgular |
|---|---|---|---|---|
| KG-1 | Planların ve standartların bütünlüğü | 5 plan, 3 standart (39c9a6a) | Eksikler giderildi | PR-024 |
| KG-2 | Süreçlerin planlara uygunluğu | Her süreçten örnek (39c9a6a – c591147) | Beş konu açık | PR-018, 019, 020, 022, 023 |
| KG-3 | Standartlara uygunluk | Rastgele 6 HLR, 6 LLR, 2 kod dosyası (4707027) | Bulgular giderildi | PR-028 |
| KG-4 | Geçiş kriterleri | Altı süreç | İki sapma | PR-001, PR-029 |
| KG-5 | Yazılım uygunluk gözden geçirmesi, 1.0.0 | 725f46b | 7 sorunun hepsi olumlu, beş konu açık | Yeni bulgu yok |
| KG-5 | Aynı gözden geçirme, 1.1.0 | 5f16df7 | 7 sorunun hepsi olumlu, aynı beş konu açık | Yeni bulgu yok |
| KG-5 | Aynı gözden geçirme, 1.2.0 | ec9db5d | 7 sorunun hepsi olumlu, aynı beş konu açık | Yeni bulgu yok |
| KG-5 | Aynı gözden geçirme, 1.2.0'ın BL-1.3'teki verileri | 7299d92 | 7 sorunun hepsi olumlu, aynı beş konu açık | Yeni bulgu yok |
| KG-5 | Aynı gözden geçirme, 1.2.0'ın BL-1.4'teki verileri | d374fd1 | 7 sorunun hepsi olumlu, aynı beş konu açık | Yeni bulgu yok |
| KG-5 | Aynı gözden geçirme, 1.3.0 | 5f84268 | 7 sorunun hepsi olumlu, aynı beş konu açık | Yeni bulgu yok |
| KG-5 | Aynı gözden geçirme, 1.3.0'ın BL-1.6'daki verileri | PR-041'in işlemesi | 7 sorunun hepsi olumlu, aynı beş konu açık | Yeni bulgu yok |

Bütün denetimler 2026-12-30 tarihindedir.

**Örneklerin seçimi.** Denetleyen kendi işini denetlediği için örnekleri kendisi seçmedi. Python'un `random.Random('DTF1-SQAR')` üreteci, numaraların dokümanlardaki sıralı listesinden seçti; aynı liste ve aynı tohumla aynı örnekler çıkar.

Sayılar denetimin yapıldığı andaki listelerindir.

| Tür | Listedeki sayı | Seçilen |
|---|---|---|
| HLR | 72 | HLR-CHN-001, HLR-CHN-009, HLR-MOD-004, HLR-SIG-003, HLR-SIG-006, HLR-SIG-012 |
| LLR | 82 | LLR-CHANNEL-004, LLR-FUEL-011, LLR-MODE-010, LLR-OVERSPEED-004, LLR-SIGNAL-009, LLR-SIGNAL-011 |
| Kod dosyası | 7 | `channel_control.c`, `fuel_control.c` |
| Test durumu | 183 | TC-APP-011, TC-FUEL-012, TC-HLR-049, TC-HLR-052, TC-LOOP-025, TC-SIGNAL-016 |
| Problem raporu | 27 | PR-011, PR-017, PR-024, PR-026 |

## 2. KG-1: planlar ve standartlar

Planların DO-178C 11.1 – 11.8'e göre içeriği ve birbiriyle tutarlılığı DTF1-REV bölüm 3'teki KL-1 kaydından doğrulandı. Denetim, kayıttaki beş eksiğin dokümanlarda gerçekten giderildiğine tek tek baktı: PSAC bölüm 6, SVP bölüm 4 ve 8, SCMP bölüm 12, SQAP bölüm 3. Giderilmiş.

## 3. KG-2: süreçlerin planlara uygunluğu

| Süreç | Plan maddesi | Örnek | Sonuç |
|---|---|---|---|
| Gereksinim | SDP 4.1: her HLR izlenir ya da türetilmiş ve gerekçelidir | 6 HLR | Uygun |
| Tasarım | SDP 4.2: LLR metin olarak yazılır, sözlük koddan üretilir | 6 LLR, `reports/documents.txt` | Uygun |
| Kodlama | SDP 4.3: LLR numarası kodun üstünde | `channel_control.c`, `fuel_control.c` | Uygun |
| Entegrasyon | SDP 4.4, 5: seçenekler, tek kitaplık, test için ayrı derleme yok | `reports/target.txt` | Uygun; ikinci yapım aynı dosyayı verdi |
| Test | SVP 5.1: test durumu gereksinimden, beklenen değer sayı olarak | 6 test durumu: SVCP satırı, test fonksiyonu ve sonuç yan yana | Uygun |
| Analiz | SVP 4: 12 analiz | DTF1-SVR bölüm 2, 3 ve 6 | 12'sinin de sonucu var |
| Gözden geçirme | SVP 3: sürüm, liste, bulgu, kapanış | DTF1-REV bölüm 2 | Uygun, bağımsızlık yok (PR-018) |
| Hedefte doğrulama | SVP 5.3: gerçek EEC kartı | – | Yapılmadı (PR-019) |
| Araçlar | PSAC 8.1 | DTF1-TQ | Nitelendirme yok (PR-020) |
| Değişiklik denetimi | SCMP 6: rapor numarası, ayrı işleme, doğrulama | 4 problem raporu: anlatılan değişiklik, yazılan işlemede var mı | Dördünde de var. İlk işlemelerde numara yoktu (PR-023), PR-024 ve PR-026'da işleme özeti eksikti (PR-028) |
| Arşiv | SCMP 8: iki kopya, araçların arşivi | GitHub deposu | Tek kopya (PR-022) |

## 4. KG-3: standartlara uygunluk

| Örnek | Bakılan kurallar | Sonuç |
|---|---|---|
| HLR-CHN-001 | REQ-STD-02, 03, 04, 10 – 18 | Uygun |
| HLR-CHN-009 | aynı | **REQ-STD-17'ye aykırı:** iki davranış. PR-028 ile bölündü |
| HLR-MOD-004 | aynı | Uygun |
| HLR-SIG-003 | aynı | Uygun |
| HLR-SIG-006 | aynı | Uygun |
| HLR-SIG-012 | aynı | Uygun |
| LLR-CHANNEL-004 | DES-STD-44 – 47, 101 – 106 | Uygun |
| LLR-FUEL-011 | aynı | Uygun |
| LLR-MODE-010 | aynı | Uygun |
| LLR-OVERSPEED-004 | aynı | Uygun |
| LLR-SIGNAL-009 | aynı | Uygun. Yanındaki LLR-SIGNAL-008'in sağlamlık işareti eksikti (DES-STD-105, PR-028) |
| LLR-SIGNAL-011 | aynı | Uygun |
| `channel_control.c` | CODE-STD-01 – 39 | **Adlandırma kuralına aykırı:** `bool` değişkenin adı `is` ile başlamıyordu. PR-028 |
| `fuel_control.c` | aynı | Uygun. Kullanılan `Init`, `Min`, `Max` kısaltmaları standardın listesinde yoktu; liste düzeltildi (PR-028) |

Örnekte bulunan her sorun için aynı soru bütün ögelere soruldu: 72 HLR, 82 LLR ve koddaki bütün adlar tarandı. Üç HLR daha bulundu ve düzeltildi.

## 5. KG-4: geçiş kriterleri

Kriterler DTF1-SDP bölüm 3.2'dedir.

| Süreç | Başlama koşulu | Bitme koşulu |
|---|---|---|
| Planlama | Sağlandı | **Sapma:** BL-PLAN, KL-1'den önce alındı (PR-029) |
| Gereksinim | Sağlandı | **Sapma:** BL-REQ, KL-2'den önce alındı (PR-029). Türetilmiş HLR'lerin listesi hazır, ama değerlendirecek bir sistem süreci yok (PR-021) |
| Tasarım | Sağlandı: HLR'ler bab8e57, LLR'ler 713ce5b | **Sapma:** SDD koddan sonra yazıldı (PR-001) |
| Kodlama | **Sapma:** LLR'ler ve kod aynı işlemede (PR-001) | Sağlandı |
| Entegrasyon | Sağlandı | Sağlandı |
| Test | Son koşu için sağlandı: gözden geçirilmiş test durumları, son nesne kodu | Sağlandı |

Sapmaların ortak nedeni bütün projenin tek bir gecede yapılmasıdır. Teslim edilen sürümde her iş ürünü gözden geçirilmiş, bulgular kapanmış ve bütün doğrulama son sürümle yeniden koşulmuştur.

## 6. KG-5: yazılım uygunluk gözden geçirmesi

Sorular DTF1-SQAP bölüm 4'tedir.

### 6.1 Sürüm 1.0.0

| No | Soru | Sonuç |
|---|---|---|
| 1 | Planlanan bütün veriler var ve listeli | Evet. DTF1-PSAC bölüm 6'daki her doküman DTF1-SCI bölüm 2.3'tedir; parametre verisi (11.22) yoktur |
| 2 | HLR'den koda ve test sonucuna iz tamam | Evet. 25 denetim, boşluk yok (`reports/trace.txt`). İz betiğinin kendisi 25 hata ile sınandı (`reports/tracetest.txt`) |
| 3 | Nesne kodu arşivlenen kaynaktan yeniden üretildi | Evet. Depodan alınan ayrı bir kopyada, DTF1-SECI'deki araçlarla yapıldı; SHA-256 özeti teslim edilenle aynı |
| 4 | Testler bu nesne koduyla koştu | Evet, QEMU'da. Gerçek kartta koşmadı (PR-019) |
| 5 | Problem raporları kapalı ya da sınıflandırılmış | Evet. 33 raporun 28'i kapalı, açık 5'i *Process* sınıfında. *Significant* sınıfında açık rapor yok |
| 6 | Sapmalar kaydedilmiş ve açıklanmış | Evet. PR-001, PR-023 ve PR-029, DTF1-SAS bölüm 5'te |
| 7 | Önceki açık konular yeniden değerlendirildi | Evet. PR-018 – PR-022 hâlâ açık; etkileri ve gerekçeleri DTF1-SAS bölüm 9.1'de |

**Karar:** Sürüm 1.0.0 taban çizgisine alınabilir. Açık beş rapor kapanmadan uçuşta kullanılamaz.

### 6.2 Sürüm 1.1.0

PR-034 ve PR-035'ten sonra aynı yedi soru yeniden soruldu.

| No | Sonuç |
|---|---|
| 1 | Evet. Doküman listesi aynıdır, değişen dokümanların sürümü 1.1'dir |
| 2 | Evet. 25 denetim, boşluk yok. Yeni test TC-LOOP-030, HLR-MOD-001 ve HLR-MOD-007'ye bağlıdır |
| 3 | Evet. Depodan alınan ayrı bir kopyada yeniden yapıldı; SHA-256 özeti teslim edilenle aynı |
| 4 | Evet, 184 test durumunun hepsi QEMU'da. Gerçek kartta koşmadı (PR-019) |
| 5 | Evet. 35 raporun 30'u kapalı, açık 5'i *Process* sınıfında |
| 6 | Evet. Yeni sapma yok. PR-034, DTF1-SCMP bölüm 6'daki sırayla ele alındı: rapor, etki analizi, değişiklik, bütün doğrulama |
| 7 | Evet. PR-018 – PR-022 hâlâ açık, etkileri değişmedi (DTF1-SAS bölüm 9.1) |

**Karar:** Sürüm 1.1.0 taban çizgisine alınabilir ve 1.0.0'ın yerini alır. Uçuş kısıtı aynıdır.

### 6.3 Sürüm 1.2.0

PR-036'dan sonra aynı yedi soru yeniden soruldu.

| No | Sonuç |
|---|---|
| 1 | Evet. Doküman listesi aynıdır, değişen dokümanların sürümü 1.2'dir |
| 2 | Evet. 25 denetim, boşluk yok. Yeni test TC-LOOP-031, HLR-MOD-003 ve HLR-MOD-006'ya bağlıdır |
| 3 | Evet. Depodan alınan ayrı bir kopyada yeniden yapıldı; SHA-256 özeti teslim edilenle aynı |
| 4 | Evet, 185 test durumunun hepsi QEMU'da. Gerçek kartta koşmadı (PR-019) |
| 5 | Evet. 36 raporun 31'i kapalı, açık 5'i *Process* sınıfında |
| 6 | Evet. Yeni sapma yok. Aynı türden iki hata (PR-034, PR-036) arka arkaya bulunduğu için önleyici bir değişiklik de yapıldı: DTF1-SVP'nin KL-2 listesine 8. soru eklendi |
| 7 | Evet. PR-018 – PR-022 hâlâ açık, etkileri değişmedi (DTF1-SAS bölüm 9.1) |

**Karar:** Sürüm 1.2.0 taban çizgisine alınabilir ve 1.1.0'ın yerini alır. Uçuş kısıtı aynıdır.

### 6.4 Sürüm 1.2.0, taban çizgisi BL-1.3

PR-037 yazılımı değiştirmedi: kaynak kod, testler ve kitaplığın SHA-256 özeti BL-1.2 ile aynıdır. Kampanya genişletildi, ASM-16 tamamlandı. Yedi sorunun sonucu 6.3'teki gibidir, yalnızca sayı değişti: 37 raporun 32'si kapalı, açık 5'i *Process* sınıfında.

**Karar:** BL-1.3, BL-1.2'nin yerini alır.

### 6.5 Sürüm 1.2.0, taban çizgisi BL-1.4

PR-038 de yazılımı değiştirmedi. Kampanyaya bir bölüm, işletme kısıtlarına bir satır eklendi. 38 raporun 33'ü kapalı, açık 5'i *Process* sınıfında.

**Karar:** BL-1.4, BL-1.3'ün yerini alır.

### 6.6 Sürüm 1.3.0

| No | Sonuç |
|---|---|
| 1 | Evet. Doküman listesi aynıdır, sürümler DTF1-SCI bölüm 3'tedir |
| 2 | Evet. 25 denetim, boşluk yok. Yeni test TC-LOOP-032, HLR-CHN-001, 003 ve 010'a bağlıdır |
| 3 | Evet. Depodan alınan ayrı bir kopyada yeniden yapıldı; SHA-256 özeti teslim edilenle aynı |
| 4 | Evet, 186 test durumunun hepsi QEMU'da. Gerçek kartta koşmadı (PR-019) |
| 5 | Evet. 40 raporun 35'i kapalı, açık 5'i *Process* sınıfında. *Significant* sınıfındaki PR-039 teslimden önce kapatıldı |
| 6 | Evet. PR-040, elle yazılan bir sayının denetlenmediğini gösterdi; denetim `tools/release.py`'ye eklendi |
| 7 | Evet. PR-018 – PR-022 hâlâ açık, etkileri değişmedi (DTF1-SAS bölüm 9.1) |

**Karar:** Sürüm 1.3.0 taban çizgisine alınabilir ve 1.2.0'ın yerini alır. Uçuş kısıtı aynıdır.

### 6.7 Sürüm 1.3.0, taban çizgisi BL-1.6

PR-041 yazılımı değiştirmedi. Bilinen sınırlara bir madde, işletme kısıtlarına bir satır eklendi. 41 raporun 36'sı kapalı, açık 5'i *Process* sınıfında.

**Karar:** BL-1.6, BL-1.5'in yerini alır.
