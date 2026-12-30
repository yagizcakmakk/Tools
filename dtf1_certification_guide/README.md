# DTF-1 için DAL A analizleri, araçlar ve SOI süreci

2026-12-30. İncelenen sürüm: DTF-1 taban çizgisi BL-1.6, [`dtf1_fadec/`](../dtf1_fadec/README.md). Doküman numaralarının (DTF1-SVP, DTF1-SVR ...) dosyaları [DTF1-SCI bölüm 2.3](../dtf1_fadec/docs/06_configuration/CONFIGURATION_INDEX.md)'tedir.

Seviye A'nın istediği analizlerin çoğu DTF-1'de yapıldı. Gerçek bir projede bunlara üç şey eklenir: kartta ölçüm, nitelendirilmiş araçlar ve işi yazandan ayrı bir doğrulayıcı.

- **Analizler:** 15 analiz gerekir. DTF-1'de 9'u yapıldı, 4'ü yarım, 2'si yapılmadı.
- **Araçlar:** Test, kapsama ve süre için RapiTest, RapiCover ve RapiTime; çalışma zamanı hataları ve yığın için Astrée ve StackAnalyzer; kod standardı için LDRA.
- **TQL:** Bu araçlar bu kullanımda kriter 3'e girer ve TQL-5 ister. Derleyici nitelendirilmez, çünkü çıktısı test ve nesne kodu analiziyle doğrulanır.
- **Teslim:** Her analizin bir raporu olur, hepsinin özeti SVR'ye girer. Otoriteye en az PSAC, SCI ve SAS gönderilir, kalanı SOI'de gösterilir.
- **SECI ve SAS:** SECI'de kart, nitelendirilmiş araç ve araç arşivi eksik. SAS, 71 hedefin 38'i açık olduğu için uyum beyan etmiyor; bu haliyle doğru olan da budur.

## DTF-1'de yapılan ile gerçek projenin farkı

DTF-1 yöntemi ve verileri gösterir, ama uçuşta kullanılamaz: 71 hedefin 30'u karşılandı, 38'i açık, 3'ü bu yazılımda uygulanmaz.

| Konu | DTF-1'de yapılan | Gerçek projede yapılacak | Kayıt |
| --- | --- | --- | --- |
| Bağımsızlık | Yazan ve doğrulayan aynı yapay zekâ. 27 hedef bu yüzden açık | Yazan ile doğrulayan ayrı kişiler | PR-018 |
| Hedef donanım | Teslim edilen kitaplık QEMU'da, Cortex-M7 komut kümesinde koştu | HLR testleri gerçek EEC kartında ve gerçek işletim yazılımıyla | PR-019 |
| Çalışma süresi | Tahmin: en uzun yol 2 338 komut, komut başına 3 çevrim, 7,0 µs | Kartta ölçüm ve en uzun yolun kapsandığının gerekçesi | PR-019 |
| Araçlar | Hiçbiri nitelendirilmedi | Her doğrulama aracı için TQL-5 ya da çıktının elle doğrulanması | PR-020 |
| Sistem güvenliği | 10 türetilmiş HLR ve 17 varsayımı değerlendiren yok | Sistem güvenlik ekibinin yazılı değerlendirmesi | PR-021 |
| Arşiv | Tek Git deposu, araç paketleri arşivlenmedi | İkinci kopya ve araçların kurulum dosyaları | PR-022 |
| Otorite | Hiçbir SOI yapılmadı | SOI#1, #2, #3 ve #4 | DTF1-SAS bölüm 4 |

## Seviye A için analiz haritası

Eksik 6 analizin 4'ü gerçek kartı ve işletim yazılımını bekler.

| Analiz | DO-178C | Hedef | DTF-1'de | Kalan iş |
| --- | --- | --- | --- | --- |
| 1. Türetilmiş gereksinimler | 5.1.1.b, 5.2.1.b | A-2.2, A-2.5 | Yapılmadı | Güvenlik ekibinin değerlendirmesi (PR-021) |
| 2. Algoritma ve sayı aralıkları | 6.3.1.g, 6.3.2.g | A-3.7, A-4.7 | Yapıldı | Bağımsız gözden geçirme (PR-018) |
| 3. Mimaride veri ve kontrol akışı | 6.3.3.b | A-4.9 | Yapıldı | Bağımsız gözden geçirme (PR-018) |
| 4. İz | 6.3.1.f, 6.3.2.f, 6.3.4.e | A-3.6, A-4.6, A-5.5 | Yapıldı | Araç nitelendirme (PR-020) |
| 5. Kod standardı (MISRA C:2012) | 6.3.4.d | A-5.4 | Yapıldı | Araç nitelendirme (PR-020) |
| 6. Çalışma zamanı hataları | 6.3.4.f | A-5.6 | Yapıldı | Bağımsız gözden geçirme, araç nitelendirme (PR-018, PR-020) |
| 7. Çalışma süresi (WCET) | 6.3.4.f | A-5.6 | Kısmen | Kartta ölçüm (PR-019) |
| 8. Yığın | 6.3.4.f | A-5.6 | Kısmen | İşletim yazılımı ve kesmelerin payı (PR-019) |
| 9. Kesme, görev, önbellek ve kaynak çekişmesi | 6.3.4.f | A-5.6 | Yapılmadı | İşletim yazılımıyla birlikte yapılır (PR-019) |
| 10. Bellek ve bağlama haritası | 6.3.5.a | A-5.7 | Kısmen | İşletim yazılımıyla bağlanmış dosya (PR-019) |
| 11. Gereksinim kapsaması | 6.4.4.1 | A-7.3, A-7.4 | Yapıldı | Bağımsız gözden geçirme, araç nitelendirme (PR-018, PR-020) |
| 12. Yapısal kapsama: komut, karar, MC/DC | 6.4.4.2 | A-7.5, A-7.6, A-7.7 | Yapıldı | Aynı iki iş ve MC/DC türünün SVP'ye yazılması |
| 13. Veri ve kontrol bağlaşımı | 6.4.4.2.c | A-7.8 | Yapıldı | Ölçütün otoriteyle kararlaştırılması (PR-018) |
| 14. Kaynağa izlenemeyen nesne kodu | 6.4.4.2.b | A-7.9 | Yapıldı | Bağımsız gözden geçirme, araç nitelendirme (PR-018, PR-020) |
| 15. Derleyicinin bilinen hataları | 4.4.1 | Planlama maddesi | Kısmen | 2024-09-04'ten sonra düzeltilen hatalar (PR-022) |
| Bölümleme ve parametre verisi | 6.3.3.f, 6.6 | A-4.13, A-5.8, A-5.9 | Uygulanmaz | Yok |

DO-178C bu işleri ayrı ayrı adlandırmaz, gözden geçirme ve analiz hedefleri olarak ister. 6. ile 9. satırlar tek bir maddeden, kaynak kodun doğruluğu ve tutarlılığından (6.3.4.f) gelir ([FAA](https://www.faa.gov/sites/faa.gov/files/aircraft/air_cert/design_approvals/air_software/differences_tool.pdf), [Rapita](https://www.rapitasystems.com/blog/do-178b-do-178c-and-worst-case-execution-time)).

## Analizler tek tek

İlk on analiz gereksinimi, tasarımı ve kodu inceler. Son beşi testlerin ve nesne kodunun yeterli olduğunu gösterir.

### 1. Türetilmiş gereksinimler

- **Yöntem:** Sistemden gelmeyen her gereksinim, gerekçesiyle sistem güvenlik ekibine gönderilir. Ekip, arıza durumlarına etkisini yazılı olarak yanıtlar.
- **DTF-1:** 10 türetilmiş HLR, yazılım ekibinin görüşüyle DTF1-SDD bölüm 8.1'de listeli. Değerlendirecek ekip olmadığı için açık (PR-021).
- **Gerçek projede:** Aşırı devir koruması ile yakıt kontrolünün aynı işlemciyi paylaşması da bu ekibe sorulur. Yanıt mimariyi değiştirebilir, bu yüzden SOI#2'den önce alınır.

### 2. Algoritma ve sayı aralıkları

- **Yöntem:** Her işlemin girdi ve çıktı aralığı yazılır; taşma, sıfıra bölme, NaN ve yuvarlama tek tek elenir. Kontrol döngüsünün kararlılığı motor modeliyle gösterilir.
- **DTF-1:** Aralık tablosu DTF1-SDD bölüm 6'da. Tepkisi 0,7 ile 1,4 kat arasında, valfi iki kata kadar yavaş altı motorda salınım olmadı; N1 isteği en çok %0,34 aştı.
- **Gerçek projede:** Hayali model yerine motor üreticisinin doğrulanmış modeli kullanılır. Tabloyu yazılımcı değil, kontrol mühendisi onaylar.

### 3. Mimaride veri ve kontrol akışı

- **Yöntem:** Hangi fonksiyonun hangisini çağırdığı, hangi veriyi kimin yazıp kimin okuduğu ve sırası listelenir. Liste HLR'lerle ve mimari kurallarıyla karşılaştırılır.
- **DTF-1:** DTF1-SDD bölüm 4'te 19 kontrol ve 35 veri bağlaşımı var. Modüller arasında çağrı döngüsü ve özyineleme yok (`reports/metrics.txt`).
- **Gerçek projede:** İşletim yazılımıyla olan arayüz de listeye girer: çağrı sırası, kesmeler, iki kanal arasındaki veri.

### 4. İz

- **Yöntem:** SYS, HLR, LLR, kod ve test iki yönde bağlanır. Boşta kalan gereksinim, kod ve test aranır.
- **DTF-1:** `trace.py` 25 denetimde boşluk bulmadı. Projenin kopyasına 25 hata kondu, betik hepsini buldu.
- **Gerçek projede:** Araç eksik bağı bulur, yanlış bağı bulmaz. Her bağın anlamca doğru olduğunu bağımsız bir kişi okur.

### 5. Kod standardı (MISRA C:2012)

- **Yöntem:** Kural kümesi kod standardında dondurulur. Her bulgu ya düzeltilir ya da onaylı bir sapma kaydına bağlanır.
- **DTF-1:** misracheck ve cppcheck 29 bulgu verdi, hepsi 5 sapma kaydına bağlı. Gerekli bir kuraldaki tek bulgu (10.4) araç hatasıdır.
- **Gerçek projede:** Nitelendirme kiti olan bir araç kullanılır: [LDRA](https://ldra.com/products/tool-qualification-support-packs-tqsp/) ya da [Polyspace](https://www.mathworks.com/products/do-178.html). Sapmayı kodu yazan değil, bağımsız gözden geçiren onaylar.

### 6. Çalışma zamanı hataları

- **Yöntem:** Soyut yorumlama yapan bir araç bütün yollarda sıfıra bölme, taşma, dizi dışı erişim ve ilk değeri verilmemiş veri arar. Kalan her alarm tek tek açıklanır.
- **DTF-1:** Clang Static Analyzer ve `gcc -fanalyzer` 0 bulgu verdi, testler adres ve tanımsız davranış denetimiyle hatasız koştu. Bu araçlar hata arar, hatanın yokluğunu kanıtlamaz.
- **Gerçek projede:** [Astrée](https://www.absint.com/astree) ya da Polyspace Code Prover. Sonuç yalnızca bu hedef için kullanılırsa TQL-5 yeter; sağlamlık testini azaltmak için de kullanılırsa TQL-4 gerekir ([NASA/CR-2017-219371](https://shemesh.larc.nasa.gov/fm/FMinCert/NASA-CR-2017-219371.pdf)).

### 7. Çalışma süresi (WCET)

- **Yöntem:** Süre gerçek kartta, en kötü koşulda ölçülür: önbellek boş, kesmeler açık. En uzun yol ya bir testle koşturulur ya da neden koşamayacağı yazılır.
- **DTF-1:** Nesne kodundaki en uzun yol 2 338 komut, testlerde görülen en uzun çağrı 1 747 komut. En uzun yol hiç koşmadı; 7,0 µs yalnızca bir tahmindir (sınır 50 µs).
- **Gerçek projede:** RapiTime ya da işlemcinin çevrim sayacı kullanılır, yöntemin gerekçesi SAS'a girer ([Rapita](https://www.rapitasystems.com/blog/do-178b-do-178c-and-worst-case-execution-time)). [aiT'nin Arm listesinde](https://www.absint.com/factsheets/factsheet_ait_arm_web.pdf) Cortex-M7 yok; statik WCET istenirse AbsInt'e sorulur ya da listedeki Cortex-R5F gibi bir işlemci seçilir.

### 8. Yığın

- **Yöntem:** Her görev ve kesme için çağrı ağacının en derin yolu toplanır, ayrılan yığınla karşılaştırılır.
- **DTF-1:** `-fstack-usage` ve çağrı ağacıyla 192 bayt bulundu (sınır 1 024). Sonuç yalnızca kitaplığı kapsar.
- **Gerçek projede:** [StackAnalyzer](https://www.absint.com/factsheets/factsheet_stack_arm_web.pdf) bağlanmış programı inceler. Kartta yığın bir desenle doldurulur, ulaşılan en derin yer okunur ve iki sonuç karşılaştırılır.

### 9. Kesme, görev, önbellek ve kaynak çekişmesi

- **Yöntem:** Paylaşılan veri, kesme önceliği, önbellek tutarlılığı ve zaman aşımı için olabilecek çakışmalar listelenir. Her biri için koruma ve testi gösterilir.
- **DTF-1:** Kitaplıkta kesme, görev ve genel değişken yok. Analiz işletim yazılımına kalıyor ve yapılmadı (PR-019).
- **Gerçek projede:** 17 varsayım (ASM-01 – ASM-17) işletim yazılımının gereksinimi olur ve kartta sınanır. İlk bakılacak yer SYS-09'dur: aşırı devirde yakıtın kesilmesi hesaba göre en çok 48,4 ms sürüyor, sınır 50 ms.

### 10. Bellek ve bağlama haritası

- **Yöntem:** Bağlayıcının harita dosyası okunur: her bölüm doğru adreste mi, çakışma var mı, eksik ya da fazla nesne dosyası var mı?
- **DTF-1:** Kod 3 124 / 16 384 bayt, veri 356 / 1 024 bayt. Kitaplık dışarıdan hiçbir fonksiyon çağırmıyor.
- **Gerçek projede:** Aynı inceleme, işletim yazılımıyla bağlanmış dosyada yapılır. Karta yüklenen dosyanın özeti de doğrulanır.

### 11. Gereksinim kapsaması

- **Yöntem:** Her HLR ve LLR için normal test, girdisi bozulabilen her gereksinim için ayrıca sağlamlık testi aranır. Testi olmayan gereksinimin nedeni yazılır.
- **DTF-1:** 82 LLR'nin hepsi, 75 HLR'nin 73'ü testle doğrulandı; kalan 2'si analizle. 186 test durumunda 5 269 denetim var, 0 hata.
- **Gerçek projede:** HLR testleri gerçek kartta tekrarlanır. Testin gereksinimi gerçekten sınadığını bağımsız bir kişi denetler.

### 12. Yapısal kapsama: komut, karar, MC/DC

- **Yöntem:** Yalnızca gereksinim testleri koşarken ölçülür. Açık kalan yer eksik test, eksik gereksinim, ölü kod ya da etkisizleştirilmiş kod olarak sınıflanır ve kapatılır.
- **DTF-1:** Satır 540/540, dal sonucu 248/248, MC/DC koşulu 56/56 (llvm-cov); gcov da %100. Kaynak ölçümü bilgisayarda `-O0` ile yapıldı, teslim edilen `-O1` kodunun dallanmaları ayrıca QEMU'da ölçüldü.
- **Gerçek projede:** RapiCover ile kartta ölçülür. MC/DC türü SVP'ye yazılır, çünkü araçlar farklı ölçer: [Clang](https://clang.llvm.org/docs/SourceBasedCodeCoverage.html) hesaplanan diğer koşulları sabit tutar, [GCC 14](https://arxiv.org/abs/2501.02133v1) masking MC/DC kullanır. DTF-1'de bu seçim yazılı değil.

### 13. Veri ve kontrol bağlaşımı

- **Yöntem:** Mimari listesindeki her arayüzün HLR testlerinde gerçekten kullanıldığı gösterilir. Herkesin kabul ettiği tek bir ölçüt yoktur; proje ölçütünü SVP'de tanımlar ve gerekçelendirir ([Rapita](https://www.rapitasystems.com/dccc)).
- **DTF-1:** 54 bağlaşıma 84 arayüz hatası eklendi: çağrı kaldırıldı ya da veri değiştirildi. HLR testleri hepsini buldu.
- **Gerçek projede:** Bu ölçüt SOI#1'de otoriteye anlatılır ve üzerinde anlaşılır. Sonra değiştirmek bütün analizi tekrarlatır.

### 14. Kaynağa izlenemeyen nesne kodu

- **Yöntem:** Derleyicinin eklediği, kaynakta karşılığı olmayan komutlar aranır. Bulunan her biri ayrıca sınanır ya da doğruluğu gösterilir ([LDRA](https://ldra.com/wp-content/uploads/ldra/Object_Code_Verification_and_Objective_A7-9_v2.1.pdf)).
- **DTF-1:** 1 000 komutun hepsi koştu, 121 koşullu dallanmanın hepsi iki yöne gitti. Dallanmaya çevrilmemiş 7 karşılaştırma tek tek incelendi, derleyicinin eklediği çağrı yok.
- **Gerçek projede:** Aynı yöntem uygulanır. Derleyici, sürüm ya da seçenek değişirse analiz baştan yapılır.

### 15. Derleyicinin bilinen hataları

- **Yöntem:** Sürüm dondurulur, üreticinin hata listesi alınır. Her madde için "kodumuzu etkiler mi" sorusunun yanıtı yazılır.
- **DTF-1:** GCC 13.2.1 ile 13.3.0 aynı nesne kodunu üretti. Yani 2024-09-04'e kadar düzeltilen hatalar bu koda yansımıyor; sonrakiler incelenmedi (PR-022).
- **Gerçek projede:** Hata listesi düzenli yayımlanan, destekli bir derleyici sürümü alınır. Liste her teslimden önce yeniden okunur.

### Standardın istemediği ek kanıtlar

DTF-1'de üç ek kanıt daha var ve gerçek projede de tutulmaya değer. Hiçbiri tek başına bir hedefi kapatmaz.

- İki kanalın açılıştan ulaşılabilen 187 durumu ve 11 968 geçişi tarandı, sınırlar aşılmadı.
- 10 000 arızalı koşuda ve rastgele kullanımla 20 000 çalıştırmada başarısızlık çıkmadı.
- Koda 591 küçük hata kondu; testler 567'sini buldu, kalan 24'ünün davranışı değiştirmediği gösterildi.

## Araçlar ve TQL seviyeleri

DTF-1'deki bütün doğrulama araçları kriter 3'e girer, bu yüzden her biri Seviye A'da TQL-5 ister. TQL-4 ve TQL-1, araca daha çok iş bırakılırsa gündeme gelir.

| Kriter | Araç ne yapabilir | Seviye A'da | Örnek |
| --- | --- | --- | --- |
| 1 | Çıktısı uçuş yazılımına girer, hata ekleyebilir | TQL-1 | Çıktısı ayrıca doğrulanmayan kod üreteci |
| 2 | Hatayı gözden kaçırabilir ve sonucu başka bir işi de azaltır | TQL-4 | Soyut yorumlama sonucuna dayanıp sağlamlık testini azaltmak |
| 3 | Hatayı gözden kaçırabilir | TQL-5 | Kapsama ölçümü, MISRA denetimi, test koşumu |

Seviyeyi aracın markası değil, çıktısına nasıl güvenildiği belirler ([AdaCore](https://www.adacore.com/uploads/books/do-330-ed-215-tool-qualification-document.pdf), s. 19). Çıktısı baştan sona elle doğrulanan araç nitelendirilmez. Kriterler ve seviyeler: [Rapita](https://rapitasystems.com/do-330), [NASA/CR-2017-219371](https://shemesh.larc.nasa.gov/fm/FMinCert/NASA-CR-2017-219371.pdf).

### Araç seçimi

| İş | DTF-1'de kullanılan | Gerçek projede önerilen | TQL |
| --- | --- | --- | --- |
| Derleme | GCC 13.2.1 | Destekli ve sürümü dondurulmuş derleyici. Çıktısını testler ve nesne kodu analizi doğrular | Gerekmez |
| Test koşumu | Kendi test çatısı, QEMU | RapiTest, gerçek kartta. Seçenek: VectorCAST | TQL-5 |
| Yapısal kapsama | llvm-cov, gcov | RapiCover. Seçenek: VectorCAST ya da LDRA | TQL-5 |
| Kod standardı | misracheck, cppcheck | LDRA. Seçenek: Astrée ile gelen RuleChecker ya da Polyspace Bug Finder | TQL-5 |
| Çalışma zamanı hataları | Clang Static Analyzer, `-fanalyzer` | Astrée. Seçenek: Polyspace Code Prover. Test azaltmak için de kullanılırsa TQL-4 | TQL-5 |
| Çalışma süresi | Komut sayımı (`object_code.py`) | RapiTime | TQL-5 |
| Yığın | `-fstack-usage` | StackAnalyzer | TQL-5 |
| Veri ve kontrol bağlaşımı | Arayüz hataları (`mutate.py`) | Aynı betik. Seçenek: LDRA | TQL-5 |
| Nesne kodu | `object_code.py` | Aynı betik | TQL-5 |
| İz | `trace.py` | Gereksinim aracı ve `trace.py` | TQL-5 |
| Konfigürasyon | Git, `sha256sum` | Aynısı. Özet, bağımsız bir komutla denetlenir | Gerekmez |

Önerilen küme üç üreticiden oluşur. Rapita test, kapsama ve süreyi aynı kart bağlantısıyla ölçer; AbsInt çalışma zamanı hatalarını ve yığını, LDRA kod standardını denetler. Yerine RuleChecker seçilirse, nitelendirme kitinin onu kapsayıp kapsamadığı üreticiye sorulmalıdır.

Nitelendirme kitleri: [Rapita](https://www.rapitasystems.com/products/features/do-178bc-qualification-kit), [VectorCAST](https://www.vector.com/en/product/vectorcast/do-178-ed-12-tool-qualification/), [LDRA](https://ldra.com/products/tool-qualification-support-packs-tqsp/), [Polyspace](https://www.mathworks.com/products/do-178.html), [AbsInt](https://www.absint.com/factsheets/factsheet_QSK_web.pdf).

### Bir aracı TQL-5 ile nitelendirme

1. PSAC'a aracın işi, kriteri ve seviyesi yazılır.
2. Araçtan beklenen yazılır (Tool Operational Requirements): hangi hatayı bulmalı, hangi seçeneklerle, hangi sınırlarla.
3. Araç, SECI'deki sürüm ve ayarlarla kurulur, kurulum kaydedilir.
4. Her beklenti, hatası bilinen ve hatasız örneklerle sınanır, sonuç kaydedilir.
5. Aracın bilinen hataları okunur, projeye etkisi yazılır.
6. Araç SECI'ye nitelendirilmiş araç olarak girer, SAS'ta özetlenir.

TQL-5'in 14, TQL-4'ün 38 hedefi vardır; TQL-4 araç geliştiricisinin verisini de ister ([NASA/CR-2017-219371](https://shemesh.larc.nasa.gov/fm/FMinCert/NASA-CR-2017-219371.pdf)). Üreticinin kiti işi kısaltır, ama testler yine projenin kendi ortamında koşulur ([Rapita](https://www.rapitasystems.com/products/features/do-178bc-qualification-kit)).

### DTF-1'in araçlarında dikkat edilecekler

- **Eksik satırlar:** DTF1-TQ, `mutate.py` için "hiçbir hedef için kredi alınmaz" diyor, ama A-7.8'in kanıtı onun çıktısı. `-fstack-usage` ve `arm-none-eabi-size` ise listede hiç yok. Üçü için de ya TQL-5 ya da elle doğrulama yazılmalı.
- **İki farklı araç:** llvm-cov ile gcov'un aynı sonucu vermesi güveni artırır, nitelendirmenin yerine geçmez ([Pothon](https://www.adacore.com/uploads/books/pdf/Dissimilar_Tools_V1.pdf)).
- **Kendi betikleri:** `trace.py` için TQL-5 testinin çoğu hazır: 25 ekilmiş hata. Beklentilerin yazılması ve bağımsız denetim eksik.
- **Yapay zekâ:** Claude'un çıktısına kredi verilmez. İnsan yazmış gibi gözden geçirilir ve test edilir.

## Test raporları

Test raporunu koşum betikleri üretir, insan elle sonuç yazmaz. DTF-1'de bütün adımları verify.py tek komutla koşar. İnsanın işi farkları açıklamak ve sonucu onaylamaktır.

### Üretim sırası

1. `verify.py environment`: kurulu araç sürümleri SECI ile karşılaştırılır, fark varsa adım hata verir.
2. `verify.py target`: kitaplık iki kez derlenir, iki özet aynı çıkmalıdır.
3. `verify.py tests`: 186 test bilgisayarda gcc ve clang ile koşar, iki çıktı birebir aynı olmalıdır.
4. `verify.py qemu`: aynı testler teslim edilen kitaplıkla, Cortex-M7 komut kümesinde koşar. Gerçek projede HLR testleri bu adımdan sonra kartta da koşulur.
5. `verify.py coverage object trace`: kapsama, nesne kodu ve iz raporları çıkar.
6. Sonuç dosyaları `reports/` klasörüne, özetleri DTF1-SVR'ye, ölçülen özellikler DTF1-SAS'a girer.

### DTF-1 kaydında eksik olanlar

DTF-1'in test kaydı `PASS 9 TC-LOOP-017` gibi bir satır ve birkaç ölçüm değeridir. Bir denetçinin arayacağı şu bilgiler yok:

- koşum numarası, tarih ve testi koşan kişi
- test düzeneği: kartın seri numarası, ölçü aletlerinin kalibrasyonu
- her denetim için beklenen değer, ölçülen değer ve izin verilen fark
- test prosedürünün sürümü; bağ yalnızca taban çizgisi üzerinden kuruluyor

DTF-1 sonuç dosyalarına tarihi bilerek yazmaz; böylece dosya yalnızca sonuç değişince değişir. Bu iyi bir özelliktir ve korunabilir: tarih, kişi ve düzenek ayrı bir koşum kaydına yazılır, kayıt da sonuç dosyasının SHA-256 özetini taşır.

### Örnek kayıt

| Alan | TC-LOOP-017 |
| --- | --- |
| Prosedür | `TC_LOOP_017()`, `test/test_loop.c` |
| Gereksinimler | HLR-OSP-001 – HLR-OSP-004, HLR-MOD-010 |
| Yazılım | DTF1-AS-0103, 1.3.0, SHA-256 `f77cb436…` |
| Koşul | Kalkışta yakıt valfi tam açık kalır. Üç koşu: iki kanal sağlam, A kanalı ölü, bir N1 algılayıcısı 0 |
| Beklenen | N1 ve N2 %115'in altında kalır, motor durur, mod ABORT olur |
| Ölçülen en yüksek N1 | %107,056; %107,038; %106,993 |
| Ölçülen en yüksek N2 | %105,505; %105,499; %105,486 |
| Sonuç | Geçti, 9 denetim |
| Koşum no, tarih, koşan, düzenek | DTF-1'de yok, gerçek projede doldurulur |
| Bağımsız gözden geçiren | DTF-1'de yok, gerçek projede doldurulur |

### Test başarısız olursa

Başarısız test gevşetilmez ve kaydı silinmez. Problem raporu açılır, neden bulunur, hatalı iş ürünü düzeltilir ve etkilenen testler yeniden koşulur. SVR ilk sonucu, farkın nedenini ve son sonucu birlikte gösterir ([FAA](https://www.faa.gov/sites/faa.gov/files/aircraft/air_cert/design_approvals/air_software/differences_tool.pdf), 11.14).

## Analizlerin teslim edilme şekli

Her analiz kendi raporuyla taban çizgisine girer. Otoriteye en az PSAC, SCI ve SAS gönderilir (DO-178C 9.3, [AMC 20-115D](https://www.easa.europa.eu/en/document-library/easy-access-rules/online-publications/easy-access-rules-acceptable-means?page=22)); analiz raporları SOI'de açılıp gösterilir.

### Raporun değişmeyen dokuz başlığı

1. Kapsam: hangi hedef, hangi bileşen
2. Yazılımın parça numarası, sürümü ve SHA-256 özeti
3. Yöntem ve kabul ölçütü, SVP maddesiyle
4. Araç, sürüm, ayarlar ve TQL
5. Girdiler ve varsayımlar
6. Sonuç: ölçülen değer ve sınır
7. Bulgular, sapmalar ve açık problem raporları
8. Karar: hedef karşılandı mı, neden
9. Hazırlayan, bağımsız gözden geçiren ve tarih

### Teslim paketi

| Rapor | DTF-1'deki kaynağı | Özetinin yeri |
| --- | --- | --- |
| Statik analiz: kod standardı, çalışma zamanı hataları, karmaşıklık | `compile.txt`, `static.txt`, `metrics.txt` | DTF1-SVR 2 |
| Sayı aralıkları | DTF1-SDD 6 | DTF1-SVR 3.6 |
| Süre, yığın ve bellek | `object.txt`, `target.txt` | DTF1-SVR 3.1 – 3.3, DTF1-SAS 8 |
| Kanal durumları ve arıza kampanyası | `channels.txt`, `campaign.txt` | DTF1-SVR 3.4, 3.5 |
| Test sonuçları | `tests_llr.txt`, `tests_hlr.txt`, `qemu.txt` | DTF1-SVR 4 |
| Gereksinim, yapı ve bağlaşım kapsaması | DTF1-TRACE, `coverage.txt`, `faults.txt` | DTF1-SVR 5 |
| Nesne kodu ve derleyici hataları | `object.txt`, `compiler.txt` | DTF1-SVR 6 |
| Türetilmiş gereksinimler | DTF1-SDD 8.1 | DTF1-SAS 1 (PR-021) |

DTF-1 bu analizleri ayrı raporlara bölmedi, hepsini DTF1-SVR'de topladı. 864 satırlık bir yazılımda tek doküman yeterli olabilir, ama her bölümünde dokuz başlığın yanıtı bulunmalıdır. Bugün eksik olanlar 4. başlıktaki TQL ile 9. başlıktaki bağımsız gözden geçirendir.

## SOI süreci

SOI (Stage of Involvement), otoritenin işi dört noktada örnekleyerek denetlemesidir. Her birine, aynı soruların şirket içinde sorulduğu bir ön denetimden sonra girilir.

![SOI takvimi: planlama, geliştirme, doğrulama ve kapanış aşamaları ile dört SOI kapısının giriş koşulları](soi_timeline.png)

SOI#2 ve SOI#3 için bütün işin bitmesi beklenmez, ama yüzdesi PSAC'ta kararlaştırılır. FAA'nın [eski rehberi](https://www.faa.gov/documentLibrary/media/Order/FAA_Order_8110.49.pdf) genellikle en az %50, [EASA rehberi](https://www.easa.europa.eu/sites/default/files/dfu/certification-docs-certification-memorandum-EASA-CM-SWCEH-002-Software-Aspects-of-Certification.pdf) en az %75 ister.

### Bir SOI nasıl yürür

1. **Plan:** Dört SOI'nin tarihi, yüzdesi ve gösterilecek veriler PSAC'a yazılır.
2. **Ön denetim:** Kalite ekibi otoritenin sorularını önce kendisi sorar. Bulguları kapanmadan otorite çağrılmaz. Hangi verinin isteneceği EASA rehberinin 4-1 – 4-4 tablolarında listelidir.
3. **Veri gönderimi:** Veriler toplantıdan önce iletilir. EASA rehberi, planlar ve SAS için 15 iş günü ister.
4. **Örnekleme:** Otorite bir gereksinim seçer ve zinciri izler. DTF-1'de iyi bir örnek: SYS-09, HLR-OSP-001, LLR-OVERSPEED-003, `overspeed.c`, TC-HLR-013, sonuç ve kapsama. Ekip bu zinciri birkaç dakikada açabilmelidir.
5. **Bulgular:** Her bulgu numara, sahip ve tarih alır. Bir sonraki SOI, önceki bulguların kapanış kanıtıyla başlar.
6. **Tekrar gösterimi:** SOI#4'te otorite, yapımın ve bazı testlerin önünde yeniden yapılmasını isteyebilir ([Rapita](https://www.rapitasystems.com/blog/do-178c-SOI-certification-stage-involvement-4)).

### DTF-1 bugün girse

| SOI | Masadaki veriler | DTF-1'e yazılacak ilk bulgular |
| --- | --- | --- |
| #1 | PSAC, SDP, SVP, SCMP, SQAP, üç standart, DTF1-TQ | MC/DC türü ve kartta süre ölçümünün yöntemi planda yok. Bağımsız doğrulamayı kimin yapacağı belli değil |
| #2 | DTF1-SRD, SDD, LLR'ler, kod, iz, gözden geçirme kayıtları | Kod, LLR taban çizgisinden önce yazılmış (PR-001). Türetilmiş HLR'leri değerlendiren yok (PR-021). Gözden geçirmeler bağımsız değil (PR-018) |
| #3 | Test durumları, prosedürleri ve sonuçları, kapsama, nesne kodu, araç nitelendirme kayıtları | Kartta test yok (PR-019). Araçlar nitelendirilmemiş (PR-020). Test kaydında tarih, koşan ve düzenek yok |
| #4 | SAS, SCI, SECI, SVR, problem raporları, kalite kayıtları | 38 hedef açık, uyum beyan edilemiyor. Araç paketleri arşivde yok (PR-022) |

Güncel [FAA Order 8110.49A](https://www.faa.gov/documentLibrary/media/Order/FAA_Order_8110.49A.pdf) dört SOI'yi artık tarif etmiyor, ama uygulamada bu düzen sürüyor ([Rapita](https://www.rapitasystems.com/blog/do-178c-SOI-planning-stage-involvement-1)). EASA rehberinin bugün geçerli olup olmadığı doğrulanamadı. Hangi düzenin uygulanacağı otoriteyle konuşulup PSAC'a yazılır.

## SECI ve SAS

SECI, yazılımın hangi ortamda üretilip sınandığını yazar. SAS, hangi hedefin neyle karşılandığını ve neyin açık kaldığını yazar. İkisinin de taslağı projenin başında açılır, son hali SOI#4'te incelenir.

### SECI: madde madde durum

| 11.15 | Ne yazılır | DTF1-SECI'de | Gerçek projede eklenecek |
| --- | --- | --- | --- |
| a. Donanım ve işletim sistemi | Yapım bilgisayarı, işletim sistemi ve sürümü | Bölüm 2: x86-64, Ubuntu 24.04 kapsayıcısı | Kapsayıcı görüntüsünün özeti |
| b. Geliştirme araçları | Derleyici, bağlayıcı, betikler ve seçenekleri | Bölüm 3: kesin paket sürümleri | Derleme seçeneklerinin kendisi; bugün yalnızca DTF1-SDP 5'e atıf var |
| c. Test ve doğrulama ortamı | Test araçları, simülatör, test düzeneği | Bölüm 4 ve 5: araç sürümleri, QEMU `mps2-an500` | EEC kartının parça ve seri numarası, işletim yazılımının sürümü, ölçü aletleri |
| d. Nitelendirilmiş araçlar | Araç, sürüm, TQL ve kayıtların numarası | Bölüm 6: "Yoktur" | Her TQL-5 aracı için bir satır |

Madde listesi ikincil bir [özetten](https://imnow.tistory.com/entry/27-SECISoftware-Life-Cycle-Environment-Configuration-Index-Section-1115) alındı.

### SECI'yi üretme ve kanıtlama

1. Sürümler elle yazılmaz, kurulu araçtan okunur ve her koşumda SECI ile karşılaştırılır. DTF-1 bunu `verify.py environment` ile yapıyor.
2. Araçların kurulum dosyaları ve lisansları arşive konur. DTF-1'de yapılmadı (PR-022).
3. Kanıt, temiz bir bilgisayarda yalnızca SECI'ye bakılarak kurulan ortamdır: çıkan nesne kodunun özeti SCI'dekiyle aynı olmalıdır. DTF-1 boş bir klasöre alınan kopyada aynı dosyayı üretti (DTF1-SCMR bölüm 6); araçların sıfırdan kurulduğuna dair kayıt yok.

### SAS: madde madde durum

| 11.20 | DTF1-SAS'ta | Gerçek projede değişecek |
| --- | --- | --- |
| a. Sisteme genel bakış | Bölüm 2 | Yapısı aynı kalır |
| b. Yazılıma genel bakış | Bölüm 3 | İşletim yazılımı da anlatılır |
| c. Sertifikasyon hususları | Bölüm 4: SOI yapılmadı | PSAC onayı, dört SOI'nin tarihi ve kapanışı |
| d. Yazılım yaşam döngüsü | Bölüm 5: üç sapma | Sapmalar otoriteyle önceden konuşulmuş olur |
| e. Yaşam döngüsü verileri | Bölüm 6 | Yapısı aynı kalır |
| f. Ek hususlar | Bölüm 7: nitelendirilmiş araç yok | Her aracın seviyesi ve nitelendirme kaydı |
| g. Tedarikçi gözetimi | Bölüm 7: tedarikçi yok | İşletim yazılımının ve kartın tedarikçisi |
| h. Yazılım kimliği | Bölüm 3 | Yapısı aynı kalır |
| i. Yazılımın özellikleri | Bölüm 8: bellek ve yığın hesaplandı, süre tahmin | Kartta ölçülen süre ve kalan pay, yöntemin gerekçesi |
| j. Değişiklik geçmişi | Bölüm 8 | Yapısı aynı kalır |
| k. Yazılımın durumu | Bölüm 9: 5 açık rapor, 8 işletme kısıtı | Her açık rapor için sınıf, etki, gerekçe ve önlem |
| l. Uyum beyanı | Bölüm 10: uyum tamamlanmadı | Bütün uygulanabilir hedefler kapanınca beyan |

### SAS'ta denetçinin aradığı

- **Sürpriz yok:** PSAC'tan her fark yazılıdır. DTF-1'de üç sapma (PR-001, PR-023, PR-029) nedeni ve kabul gerekçesiyle yazılı.
- **Sayılar tutarlı:** SAS, SVR ve SCI aynı sayıları verir. DTF-1 bunu kısmen betikle denetliyor; yine de BL-1.6'da DTF1-TQ 858 satır, DTF1-SAS 864 satır yazıyor. Doğrusu 864.
- **Açık raporlar gerekçeli:** [AMC 20-189](https://www.easa.europa.eu/en/document-library/easy-access-rules/online-publications/easy-access-rules-acceptable-means?page=28), *Significant* sınıfındaki raporların onaydan önce çözülmesini ya da yeterli önlemle gerekçelendirilmesini ister. DTF-1'in beş açık raporu *Process* sınıfında, ama hepsi sertifikasyonun temel şartı.
- **Beyan açık:** Bütün hedefler kapandığında cümle şöyle olur: "DTF1-AS-0103, DO-178C Seviye A'nın uygulanabilir 68 hedefini DTF1-PSAC'ta anlaşılan yöntemlerle karşılar." Bugün bu cümle kurulamaz.

Seviye A için yazılmış, herkese açık gerçek bir örnek: [NASA GCS projesinin SAS'ı ve içinde SECI bulunan SCI'si](https://ntrs.nasa.gov/api/citations/20090006964/downloads/20090006964.pdf) (DO-178B, Ek A ve Ek B).

## Eksikleri kapatma sırası

Önce planlar ve güvenlik değerlendirmesi, sonra kart ve resmi koşum gelir. İlk ikisi mimariyi ve testleri değiştirebilir.

1. **Planları tamamla:** MC/DC türü, süre ölçümünün yöntemi, bağlaşım ölçütü, test kaydının alanları ve bağımsız doğrulayıcı yazılır. Sonunda SOI#1.
2. **Sistem güvenlik değerlendirmesi (PR-021):** 10 türetilmiş HLR, 17 varsayım ve aynı işlemcideki aşırı devir koruması.
3. **Bağımsız gözden geçirme (PR-018):** Gereksinim, tasarım, kod ve testler. Bağımsızlık bekleyen 27 hedefin 22'si buraya, 5'i bağımsız kalite denetimine bağlı. Sonunda SOI#2.
4. **Araç nitelendirme (PR-020):** Önce proje betikleri, sonra ticari araçlar. Resmi koşumdan önce biter.
5. **Kart ve işletim yazılımı (PR-019):** Entegrasyon, HLR testleri, süre, yığın ve bağlama haritası. 6 hedef buna bağlı. Sonunda SOI#3.
6. **Kapanış (PR-022):** İkinci arşiv, araç paketleri, temiz bir bilgisayarda yapım ve uygunluk gözden geçirmesi. SCI, SECI ve SAS son halini alır. Sonunda SOI#4; otoriteye bağlı 3 hedef de SOI'lerle kapanır.

DTF1-SAS bölüm 10 bağımsız gözden geçirmeyi ilk sıraya, araçları kart testlerinden sonraya koyar. Burada güvenlik değerlendirmesi öne alındı, çünkü yanıtı gözden geçirilecek tasarımı değiştirebilir. Araçlar da öne alındı, çünkü nitelendirilmemiş araçla yapılan resmi koşumun çıktısı elle doğrulanmadan sayılmaz.

## Kaynaklar

DO-178C ve DO-330'un ücretli metni elde değildi. Madde ve hedef numaraları açık kaynaklardan ve DTF1-CM'den alındı; kullanmadan önce özgün metinle karşılaştırılmalıdır. DTF-1 sayıları BL-1.6'nın (`8d49971`) doküman ve raporlarından okundu, bu doküman için yeniden koşulmadı. Gerçek proje için yazılan araç seçimi ve sıra birer öneridir.

- **Otorite dokümanları:** [AMC 20-115D](https://www.easa.europa.eu/en/document-library/easy-access-rules/online-publications/easy-access-rules-acceptable-means?page=22), [AMC 20-189](https://www.easa.europa.eu/en/document-library/easy-access-rules/online-publications/easy-access-rules-acceptable-means?page=28), [FAA Order 8110.49](https://www.faa.gov/documentLibrary/media/Order/FAA_Order_8110.49.pdf), [FAA Order 8110.49A](https://www.faa.gov/documentLibrary/media/Order/FAA_Order_8110.49A.pdf), [EASA CM-SWCEH-002](https://www.easa.europa.eu/sites/default/files/dfu/certification-docs-certification-memorandum-EASA-CM-SWCEH-002-Software-Aspects-of-Certification.pdf), [FAA, DO-178B ile C arasındaki farklar](https://www.faa.gov/sites/faa.gov/files/aircraft/air_cert/design_approvals/air_software/differences_tool.pdf)
- **Araç nitelendirme:** [NASA/CR-2017-219371](https://shemesh.larc.nasa.gov/fm/FMinCert/NASA-CR-2017-219371.pdf), [AdaCore, DO-330](https://www.adacore.com/uploads/books/do-330-ed-215-tool-qualification-document.pdf), [Pothon, iki farklı araç](https://www.adacore.com/uploads/books/pdf/Dissimilar_Tools_V1.pdf), [Rapita, DO-330](https://rapitasystems.com/do-330)
- **SOI:** [Rapita, SOI#1](https://www.rapitasystems.com/blog/do-178c-SOI-planning-stage-involvement-1), [SOI#2](https://www.rapitasystems.com/blog/do-178c-SOI-development-stage-involvement-2), [SOI#3](https://www.rapitasystems.com/blog/do-178c-SOI-verification-stage-involvement-3), [SOI#4](https://www.rapitasystems.com/blog/do-178c-SOI-certification-stage-involvement-4)
- **Süre ve yığın:** [Rapita, WCET](https://www.rapitasystems.com/blog/do-178b-do-178c-and-worst-case-execution-time), [aiT, Arm listesi](https://www.absint.com/factsheets/factsheet_ait_arm_web.pdf), [StackAnalyzer](https://www.absint.com/factsheets/factsheet_stack_arm_web.pdf)
- **Kapsama, bağlaşım, nesne kodu:** [Clang, MC/DC](https://clang.llvm.org/docs/SourceBasedCodeCoverage.html), [GCC 14, MC/DC](https://arxiv.org/abs/2501.02133v1), [Rapita, bağlaşım](https://www.rapitasystems.com/dccc), [LDRA, hedef A-7.9](https://ldra.com/wp-content/uploads/ldra/Object_Code_Verification_and_Objective_A7-9_v2.1.pdf)
- **SECI, SCI ve SAS:** [NASA/TM-2008-215553, GCS](https://ntrs.nasa.gov/api/citations/20090006964/downloads/20090006964.pdf), [NASA/CR-2003-212806](https://ntrs.nasa.gov/api/citations/20040014965/downloads/20040014965_Update.pdf)
