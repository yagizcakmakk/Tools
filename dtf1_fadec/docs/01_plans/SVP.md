# DTF-1 EEC Uygulama Yazılımı: Yazılım Doğrulama Planı (SVP)

| Doküman no | Sürüm | Tarih | DO-178C | Kontrol kategorisi |
|---|---|---|---|---|
| DTF1-SVP | 1.4 | 2026-12-30 | 11.3 | CC1 |

| Hazırlayan | Bağımsız gözden geçirme | Onay |
|---|---|---|
| Claude (yapay zekâ) | Yapılmadı (açık) | Yapılmadı (açık) |

## 1. Amaç

Bu plan, gereksinimlerin, tasarımın, kodun ve nesne kodunun hangi yöntemle, hangi ortamda ve kim tarafından doğrulanacağını tanımlar. Kapsamı DO-178C Tablo A-3 ile A-7 arasındaki 43 hedeftir.

## 2. Organizasyon ve bağımsızlık

Seviye A'da 30 hedef bağımsızlık ister: iş ürününü yazan kişi, onu doğrulayan kişi olamaz.

| Tablo | Bağımsızlık isteyen hedefler |
|---|---|
| A-3 | 1, 2, 7 |
| A-4 | 1, 2, 7, 8, 9, 13 |
| A-5 | 1, 2, 6, 8, 9 |
| A-6 | 3, 4 |
| A-7 | 1 – 9 |
| A-9 | 1 – 5 |

Gerçek bir projede uygulanacak kural: HLR, LLR ve kodu yazan ekip ile bunları gözden geçiren ve testleri yazan ekip ayrıdır. **Bu örnek projede bütün işi aynı yapay zekâ yaptı, bağımsızlık sağlanmadı.** Kayıtlarda bu hedefler "içerik hazır, bağımsızlık açık" olarak işaretlenir.

## 3. Gözden geçirme

Her iş ürünü bu dokümanın Ek A'sındaki denetim listesiyle gözden geçirilir. Sonuç DTF1-REV dokümanına yazılır: hangi sürüm, hangi liste, hangi bulgu, nasıl kapandı. Düzeltme gerektiren her bulgu problem raporu olur.

## 4. Analiz

| Analiz | Yöntem | Araç | Kabul ölçütü |
|---|---|---|---|
| Derleyici uyarıları | Üç derleyici, bütün uyarılar hata sayılır | gcc, clang, arm-none-eabi-gcc | 0 uyarı |
| MISRA C:2012 | İki araçla tarama | misracheck, cppcheck | Açıklanmamış bulgu yok |
| Çalışma zamanı hataları | Yol duyarlı statik analiz, testlerin adres ve tanımsız davranış denetimiyle tekrarı | Clang Static Analyzer, `gcc -fanalyzer`, `-fsanitize` | 0 bulgu |
| Kayan nokta aralıkları | Her hesap için girdi ve çıktı aralığı, sıfıra bölme ve taşma | Elle, DTF1-SDD bölüm 6 | Her işlem gösterilmiş |
| Yığın | Fonksiyon başına yığın ve çağrı ağacı | `-fstack-usage` | HLR-GEN-004 |
| Bellek | Nesne kodu bölümlerinin boyu | `arm-none-eabi-size` | HLR-GEN-004 |
| Çalışma süresi | Nesne kodundaki en uzun yolun komut sayısı ve komut başına süre varsayımı; karşılaştırma için QEMU'da sayılan komutlar | `tools/object_code.py`, QEMU `-icount` | HLR-GEN-003 (tahmin) |
| İki kanalın kararı | İki kanalın bütün durumları ve arıza geçişleri | `test/analysis/channel_states.c` | HLR-CHN-007 |
| Arıza kampanyası | 10 000 kapalı çevrim koşusu, her birinde rastgele bir arıza; ayrıca tepkisi ve valfi farklı motorlar, bir saat boyunca yavaşça kayan algılayıcı, ölçülen aralığın ötesine itilen gaz kolu ve gaz kolu ile ana anahtarın rastgele kullanımı (arızasız ve tek arızayla) | `test/analysis/fault_campaign.c` | Motor çalışır kalır (SYS-11, 23), HLR-CHN-007, HLR-FUE-007 ve HLR-FUE-017 her koşuda sağlanır; çalıştırma ya rölantide ya ABORT modunda biter; bir aç/kapa komutu uçuşta en çok bir, çalıştırmada en çok üç kez değişir; arızasız motorda hiçbir çalıştırma kesilmez ve arıza bildirilmez; tek arızada çalıştırmayı yalnızca DTF1-SDD 8.2'deki 6. ve 7. sınır engeller |
| Nesne kodu | Bölüm 6.6 | objdump, `tools/object_code.py` | Kaynağa bağlanamayan dallanma yok |
| Derleyicinin bilinen hataları | Kaynak, aynı serinin sonraki düzeltmeleri içeren derleyicisiyle de derlenir, iki nesne kodu karşılaştırılır | arm-linux-gnueabihf-gcc-13, `tools/verify.py compiler` | Komutlar ve sabitler aynı |
| İz | İki yönlü | `tools/trace.py` | Eksik yok |

## 5. Test

### 5.1 Seviyeler

| Seviye | Girdi | Arayüz | Dosyalar |
|---|---|---|---|
| LLR testi | LLR dokümanları | Modülün dış fonksiyonları | `test/test_<modül>.c` |
| HLR testi (yazılım entegrasyonu) | DTF1-SRD | Yalnızca `eecAppInit()` ve `eecAppStep()` | `test/test_hlr.c` |
| HLR testi (kapalı çevrim) | DTF1-SRD | İki kanal, motor modeli, arıza enjeksiyonu | `test/test_loop.c`, `test/engine_model.c` |
| Donanım/yazılım entegrasyonu | DTF1-SRD | Gerçek EEC kartı ve OS | **Yapılmadı (açık)** |

Test durumları gereksinimden yazılır, koddan değil. Beklenen değerler testte sayı olarak durur, koddaki sabitlere başvurulmaz. Böylece koddaki yanlış bir sabit testi de yanlış yapmaz.

Static fonksiyonlar doğrudan çağrılmaz, modülün dış fonksiyonları üzerinden sınanır.

### 5.2 Test durumlarının seçimi

| Tür | Teknik |
|---|---|
| Normal | Eşdeğerlik sınıfları, sınırın iki yanı (en yakın temsil edilebilir ya da anlamlı en küçük adım), durum geçişleri, süreler (son çevrimden bir önce, son çevrim), tablo noktaları ve araları, bağımsız koşul çiftleri (MC/DC) |
| Sağlamlık | NaN, sonsuz, aralık dışı değer, geçersiz işaretli örnek, tanımsız mod değeri, izinsiz geçiş denemesi, sürenin aşılması, karşı kanaldan bozuk veri |

### 5.3 Test ortamı

| Ortam | Neden |
|---|---|
| Bilgisayar, gcc ve clang | Hızlı tekrar, yapısal kapsama, bellek denetimi |
| QEMU mps2-an500 (Cortex-M7) | **Teslim edilen kitaplığın aynısı** hedef komut kümesinde çalışır |
| Gerçek EEC kartı | Zamanlama, FPU ayarı, kesmeler, OS ile entegrasyon. Yapılmadı (açık) |

QEMU gerçek işlemcinin yerine geçmez: önbellek, boru hattı süresi ve donanım hataları benzetilmez. DO-178C 6.4.1 uyarınca hangi hedefin hangi ortamda karşılandığı DTF1-SVR'de belirtilir.

### 5.4 Geçme ölçütü

Bir test durumu, bütün denetimleri tutarsa geçer. Kayan nokta sonuçlarında izin verilen fark test durumunda yazılıdır. Başarısız test gevşetilmez: neden bulunur, problem raporu açılır, hatalı iş ürünü düzeltilir. Silinen ya da değiştirilen her test durumunun gerekçesi yazılır.

## 6. Kapsama analizi

### 6.1 Gereksinim kapsaması

Her HLR ve LLR en az bir test durumuna bağlıdır; doğrulama yöntemi Analiz ya da Gözden geçirme olanlar ilgili kayda bağlanır. Her gereksinimin normal, girdisi bozulabilecek her gereksinimin ayrıca sağlamlık testi vardır.

### 6.2 Yapısal kapsama

Seviye A ölçütleri: komut, karar ve MC/DC kapsaması, üçü de %100. Ölçüm gereksinim tabanlı testler çalışırken yapılır, yalnızca kapsama için test yazılmaz.

| Araç | Ölçtüğü |
|---|---|
| Clang 18 (`-fcoverage-mcdc`) ve llvm-cov | Satır, dal, MC/DC |
| GCC 14 (`-fcondition-coverage`) ve gcov | Satır, dal, MC/DC (ikinci, farklı araç) |

### 6.3 Kapsama eksiğinin çözümü

Eksik satır ya da koşul bulunursa nedeni sınıflanır: eksik test, eksik gereksinim, gereksiz kod ya da ulaşılamayan savunma kodu. İlk üçü düzeltilir. Sonuncusu için gerekçe DTF1-SVR'ye yazılır.

### 6.4 Veri ve kontrol bağlaşımı

Modüller arasındaki her çağrı ve aktarılan her veri DTF1-SDD bölüm 4'te listelenir. Listedeki her öge için HLR testlerinin o ögeyi gerçekten kullandığı, arayüze hata ekilerek gösterilir: çağrı kaldırılır ya da veri yanlış değerle değiştirilir ve en az bir HLR testinin başarısız olması beklenir.

### 6.5 Testlerin gücü

Kapsamanın tam olması testlerin hatayı yakaladığını kanıtlamaz. Bu yüzden kaynak koda otomatik olarak küçük hatalar ekilir (`tools/mutate.py`) ve kaçının yakalandığı ölçülür. Yakalanmayan her hata incelenir: ya davranışı değiştirmediği gösterilir ya da test eklenir. DO-178C bunu istemez, Tablo A-7 hedef 1 – 4 için ek kanıttır.

### 6.6 Nesne kodu (Tablo A-7, hedef 9)

`tools/object_code.py` her fonksiyon için:

1. nesne kodundaki koşullu dallanmaları ve kaynak satırlarını listeler,
2. kaynakta kararı olmayan satırdan gelen dallanmaları ayırır,
3. kitaplık çağrılarını (ör. `memcpy`) bulur.

Kaynağa bağlanamayan her dallanma incelenir ve ayrıca test edilir. Ek olarak, testler QEMU'da çalışırken nesne kodundaki her koşullu dallanmanın iki yöne de gittiği ölçülür.

## 7. Geçiş kriterleri ve yeniden doğrulama

Geçiş kriterleri DTF1-SDP bölüm 3.2'dedir. Bir değişiklikten sonra:

1. İz matrisinden etkilenen gereksinim, kod ve testler bulunur.
2. Etkilenen iş ürünleri yeniden gözden geçirilir.
3. Bütün testler yeniden koşulur. Takım kısa sürdüğü için test seçimi yapılmaz.
4. Kod değiştiyse kapsama, statik analiz ve nesne kodu analizi yeniden yapılır.

Hepsini tek komut yapar: `python3 tools/verify.py`.

## 8. Derleyici ve ortam varsayımları

- Bölümleme, önceden geliştirilmiş yazılım ve çok sürümlü benzemez yazılım yoktur; bunlara özgü doğrulama yapılmaz.
- Derleyici IEEE 754 tek duyarlık kurallarına uyar, `-ffast-math` türü seçenekler yasaktır.
- Test, kapsama ölçümü için yeniden derlenmiş kodla da yapılır. Bu nedenle bütün testler ölçümsüz, teslim edilen nesne koduyla ayrıca koşulur ve sonuçlar karşılaştırılır.

## Ek A. Denetim listeleri

### KL-1 Plan ve standartlar (Tablo A-1)

1. DO-178C 11.1 – 11.8'in istediği bölümler var mı?
2. Planlar birbiriyle tutarlı mı (araç, dosya, doküman adları, geçiş kriterleri)?
3. Standartlardaki her kural denetlenebilir mi?

### KL-2 HLR (Tablo A-3)

1. Her HLR bir SYS maddesine izleniyor ya da türetilmiş ve gerekçeli mi?
2. SYS maddesinin söylediği her şey HLR'lerde var mı, sayılar aynı mı?
3. Tetikleyici, sonuç, süre ve tolerans açık mı, ölçülebilir mi?
4. HLR'ler birbiriyle çelişiyor mu, aynı anda birden çok koşul gerçekleşirse öncelik belli mi?
5. Hedef işlemciyle uyumlu mu (süre, bellek, sayı biçimi)?
6. DTF1-STD-REQ kurallarına uyuyor mu?
7. Algoritmalar doğru ve kararlı mı (sıfıra bölme, taşma, NaN)?
8. İşlev, hangi durumdan başlarsa başlasın doğru mu: sıcak ya da dönen motor, eşikte bekleyen değer, yarıda kalan önceki işlem (PR-034, PR-036)?

### KL-3 Mimari ve LLR (Tablo A-4)

1. LLR'ler HLR'yi eksiksiz karşılıyor mu, fazladan davranış var mı?
2. LLR, koda başka bilgi olmadan çevrilebilecek kadar açık mı?
3. LLR'ler ile veri sözlüğü tutarlı mı (ad, birim, aralık)?
4. Mimari HLR'lerle uyumlu mu, veri ve kontrol akışı doğru mu?
5. Algoritma ve sınır davranışı doğru mu?
6. DTF1-STD-DES kurallarına uyuyor mu?
7. Türetilmiş LLR'ler gerekçeli ve sistem sürecine bildirilmiş mi?

### KL-4 Kaynak kod (Tablo A-5)

1. Kod LLR'nin söylediğini yapıyor mu, fazlası var mı?
2. Kod mimariye uyuyor mu (çağrı yönü, veri sahipliği)?
3. LLR etiketi doğru satırda mı?
4. Kod standardına uyuyor mu?
5. Başlatılmamış veri, sıfıra bölme, taşma, NaN yayılması, dizi sınırı, tür dönüşümü sorunları var mı?
6. Yorumlar doğru mu?

### KL-5 Test durumları ve prosedürler (Tablo A-7, hedef 1 – 4)

1. Her test durumu gereksinimin söylediğini sınıyor mu, beklenen sonuç gereksinimden mi geliyor?
2. Sınır değerleri ve sağlamlık durumları var mı?
3. Test kodu, test durumunda yazanı yapıyor mu?
4. Test başarısız olabilir mi (ekilen hata yakalanıyor mu)?

### KL-6 Sonuçlar ve teslim (Tablo A-6, A-7, A-9)

1. Bütün testler teslim edilen nesne koduyla koştu ve geçti mi?
2. Beklenen ile alınan sonuç arasındaki her fark açıklandı mı?
3. Kapsama eksikleri çözüldü mü?
4. SCI'deki dosya özetleri depodakilerle aynı mı, yapım tekrarlanınca aynı nesne kodu çıkıyor mu?
