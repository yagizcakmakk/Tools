# DTF-1 EEC Uygulama Yazılımı: Yazılım Doğrulama Sonuçları (SVR)

| Doküman no | Sürüm | Tarih | DO-178C | Kontrol kategorisi |
|---|---|---|---|---|
| DTF1-SVR | 1.5 | 2026-12-30 | 11.14 | CC2 |

| Hazırlayan | Bağımsız gözden geçirme | Onay |
|---|---|---|
| Claude (yapay zekâ) | Yapılmadı (açık) | Yapılmadı (açık) |

## 1. Doğrulanan yazılım

| Öge | Değer |
|---|---|
| Parça numarası | DTF1-AS-0103, sürüm 1.3.0 |
| Nesne kodu | `delivery/libdtf1_as.a`, SHA-256 değeri DTF1-SCI bölüm 2.1'de |
| Ortam | DTF1-SECI |
| Yöntem | DTF1-SVP |

Bütün sonuçlar aynı sürümden, `python3 tools/verify.py --faults` ile üretildi ve `reports/` klasöründedir. Bir sonuç dosyası yalnızca sonuç değişince değişir, çünkü tarih ve çalışma süresi içermez.

## 2. Özet

| Etkinlik | Sonuç | Kanıt |
|---|---|---|
| Gözden geçirmeler | Bulgular kapandı, bağımsızlık yok (PR-018) | DTF1-REV |
| Derleyici uyarıları, üç derleyici | 0 uyarı | `reports/compile.txt` |
| MISRA C:2012, iki araç | 29 bulgu, hepsi kod standardındaki 5 sapma kaydına bağlı; gerekli ve zorunlu kurallardan sapma yok | `reports/static.txt` |
| Clang Static Analyzer, `gcc -fanalyzer` | 0 bulgu | `reports/static.txt` |
| Karmaşıklık, uzunluk, çağrı yönü | En büyük karmaşıklık 14 (sınır 15), en derin iç içe geçme 3 (4), en uzun fonksiyon 62 satır (100). Modüller arasında çağrı döngüsü ve özyineleme yok | `reports/metrics.txt` |
| LLR testleri | 101 test durumu, 1 111 denetim, 0 hata | `reports/tests_llr.txt` |
| HLR testleri | 85 test durumu, 4 158 denetim, 0 hata | `reports/tests_hlr.txt` |
| Aynı testler, teslim edilen kitaplıkla, QEMU | 186 test durumu, 0 hata, çıktı bilgisayardakiyle birebir aynı | `reports/qemu.txt` |
| Yapısal kapsama | Satır, karar ve MC/DC %100 | `reports/coverage.txt` |
| Nesne kodu | Kaynağa bağlanamayan dallanma yok | `reports/object.txt` |
| Derleyicinin bilinen hataları | Düzeltmeleri içeren derleyici aynı nesne kodunu üretti | `reports/compiler.txt` |
| İki kanalın bütün durumları | 187 durum, 11 968 geçiş, sınırlar aşılmıyor | `reports/channels.txt` |
| Arıza kampanyası | 10 000 arızalı koşu ve rastgele kullanımla 20 000 çalıştırma, 0 başarısızlık | `reports/campaign.txt` |
| Eklenen hatalar | 84 arayüz hatasının hepsi, 591 küçük hatanın 567'si bulundu; kalan 24'ü davranışı değiştirmiyor | `reports/faults.txt` |
| İz | Boşluk yok | DTF1-TRACE |

## 3. Analizler

### 3.1 Bellek ve yığın (HLR-GEN-004)

| Kaynak | Ölçülen | Sınır |
|---|---|---|
| Program belleği | 3 124 bayt | 16 384 bayt |
| Veri belleği (kanal başına) | 356 bayt | 1 024 bayt |
| Yığın | 192 bayt | 1 024 bayt |

Kitaplık başka bir kitaplıktan fonksiyon çağırmaz, `.data` ve `.bss` bölümleri boştur (`reports/target.txt`).

### 3.2 Çalışma süresi (HLR-GEN-003)

| Değer | Sonuç |
|---|---|
| Nesne kodundaki en uzun yol, `eecAppStep()` | 2 338 komut |
| HLR testlerinde görülen en uzun çağrı (5,7 milyon çağrı) | 1 747 komut |
| Tahmin: komut başına 3 çevrim, 996 MHz | 7,0 µs (sınır 50 µs) |

Bu bir **tahmindir**. Komut başına çevrim varsayımı kartta ölçülmedi; HLR-GEN-003 donanım ölçümüne kadar açıktır (PR-019). Sınırı aşmak için ortalamanın komut başına 21 çevrim olması gerekir.

### 3.3 Süre bütçeleri

En kötü durum: olay, örnek alındıktan hemen sonra gerçekleşir. Süreler ms. Çevrim 10,1 (ASM-01), yazılım 0,05 (HLR-GEN-003), çıktının sürücüye ulaşması 1 (ASM-01).

| Gereksinim | Hesap | Toplam | Sınır |
|---|---|---|---|
| SYS-08, ana anahtar kapanınca yakıt kesme | anahtar süzgeci 10 + çevrim 10,1 + 0,05 + 1 + valf 15 (ASM-06) | 36,2 | 50 |
| SYS-09, aşırı devirde yakıt kesme | örneğin yaşı 2 + 3 çevrim 30,3 + 0,05 + 1 + solenoid 15 (ASM-12) | 48,4 | 50 |
| SYS-12, bir milin iki hız algılayıcısı kaybolunca yakıt kesme | 2 + 5 çevrim 50,5 + karşı örneğin gecikmesi 10,1 + kayma 1 + 0,05 + 1 + sürülmeyen valf 80 (ASM-06) | 144,7 | 150 |
| SYS-16, kontrolün devri | 2 çevrim 20,2 + kayma 1 + 0,05 + 1 | 22,3 | 50 |
| SYS-16, CCDL arızasında iki kanal birden | 3 çevrim 30,3 + kayma 1 + 0,05 + 1 | 32,4 | 50 |
| SYS-06, çalıştırma ya da vazgeçme (saniye) | TEST 0,5 + CRANK 20 + LIGHT 10 + ACCEL 60 | 90,5 s | 91 s |

SYS-09'un payı 1,6 ms'dir. OS çıktıyı ancak çevrim sonunda yazarsa sınır aşılır; ASM-01'deki süreler entegrasyonda ölçülmelidir.

### 3.4 İki kanalın kararı (HLR-CHN-007)

İki kanalın açılıştan ulaşılabilen 187 durumunun hepsi, sağlık, CCDL ve yeniden başlama değişimlerinin bütün birleşimleriyle tarandı.

| Durum | Bulunan | Sınır |
|---|---|---|
| CCDL sağlam, iki kanal birden kontrolde | 0 çevrim | 0 |
| Her arıza ve her değişim, iki kanal birden | 3 çevrim | 3 |
| Bir kanal hiç FAILED değil, hiçbiri kontrolde değil | 2 çevrim | 2 |

### 3.5 Arıza kampanyası

| Bölüm | Koşu | Sonuç |
|---|---|---|
| Uçuşta saptanabilen tek arıza (algılayıcı, kanal, platform, CCDL, valf sürücüsü) | 4 000 | Motor her koşuda çalışır kaldı. Kontrolsüz süre en çok 10 ms, iki kanal birden 0 ms |
| Aralığının içinde yanlış okuyan tek algılayıcı | 3 000 | Motor her koşuda çalışır kaldı. N1, isteği en çok %1,70 aştı (sınır %2). En düşük N1 %23,4 |
| Çalıştırma sırasında tek arıza | 3 000 | 2 989 koşu rölantiye ulaştı, 11'i güvenle vazgeçti. ITT en çok 485 °C |
| Tepkisi 0,7 – 1,4 kat, valfi iki kat yavaş motorlar | 6 | Salınım yok, istek en çok %0,34 aşıldı. Anma tepkisinde hızlanma 4,2 – 4,3 s, %30 yavaş motorda 5,0 – 5,2 s |
| Bir saatte toleransının iki katına kayan tek algılayıcı, gürültüyle | 20 | Kanal ve komutlar değişmedi, itki dalgalanmadı (N1 en çok %0,06 geri yükseldi). Uyuşmazlık bildirimi bir saatte en çok yedi kez değişti |
| Kalkışta gaz kolu ölçülen aralığın ötesinde (ASM-16 bunu dışlar) | 5 | Motor çalışır kaldı. 50 ms'lik aşmada N1 %73,1'e, 5 s'lik aşmada %28,1'e indi; kol geri geldikten en geç 5,1 s sonra yeniden %98 |
| Arızasız motor, gürültülü algılayıcılar; gaz kolu ve ana anahtar rastgele kullanılır (112 saat) | 10 000 çalıştırma | Hiçbir çalıştırma kesilmedi, arıza bildirilmedi, kanal değişmedi. En yüksek N1 %100,0, N2 %99,5, ITT 829 °C |
| Aynı kullanım; her 10 çalıştırmada rastgele bir anda başlayan, kalıcı ya da aralıklı bir arıza | 10 000 çalıştırma | Çalışan motor hiç durmadı, motor sınırları aşılmadı. Yeterli süre verilen 1 000 son çalıştırmanın 947'sinde motor çalıştı, 44'ü başlamadı, 9'u kesildi |

Hiçbir aç/kapa komutu art arda açılıp kapanmadı: uçuşta bir komut en çok bir kez (kontrol diğer kanala geçerken yakıt kesme valfi), çalıştırmada en çok üç kez (aşırı devir bobini: sınamada açılıp kapanır, aşırı devirde yeniden açılır) değişti. Bu denetim PR-034'ten sonra eklendi ve BL-1.0'ın koduyla 3 000 çalıştırmanın 246'sında başarısız olur. Arızasız bölüm PR-036'dan sonra eklendi (PR-037); BL-1.1'in koduyla 10 000 çalıştırmanın 730'u kesilir. Son bölüm PR-038 ile eklendi.

Vazgeçilen 11 çalıştırmanın hepsinde tek bir hız algılayıcısı, gerçek hız %20'nin altındayken aşırı devir değeri verdi. Bu bilinen bir sınırdır (DTF1-SDD 8.2, madde 6). Son bölümde kesilen 9 çalıştırmanın nedeni de budur; başlamayan 44 çalıştırmada bir N2 ya da ITT algılayıcısı yanlış yüksekti (madde 7).

### 3.6 Kayan nokta aralıkları

Bütün hesapların girdi ve çıktı aralıkları DTF1-SDD bölüm 6'dadır. Taşma, sıfıra bölme ve NaN'ın hesaba girmesi mümkün değildir. Aynı testler `-fsanitize=undefined` ile de hatasız koşar.

## 4. Test sonuçları

Kapalı çevrim testlerinde ölçülen değerler. Motor modeli hayalidir; bu değerler gerçek bir motorun başarımını göstermez, yazılımın gereksinimi bu modelle karşıladığını gösterir.

| Gereksinim | Ölçülen | Sınır |
|---|---|---|
| HLR-FUE-005, kararlı N1 hatası | %0,054 | %0,5 |
| HLR-FUE-005, iki kat algılayıcı gürültüsüyle | %0,124 | %0,5 |
| HLR-FUE-006, N1 %28'den %98'e | 4,20 s | 5 s |
| HLR-FUE-006, isteğin aşılması | yok (en çok %99,97) | %1 |
| HLR-FUE-018, yavaşlamada en düşük N1 | %27,99 | %27 |
| HLR-FUE-007, N2 kararlı ve geçişte | %100,76 ve %100,78 | %101 ve %102 |
| HLR-FUE-008, ITT kararlı ve geçişte | 857,5 °C ve 857,6 °C | 860 °C ve 885 °C |
| HLR-FUE-009, yakıtın oran sınırına bölümü | 0,996 | 1 |
| HLR-FUE-014, PS3 yokken N1 %28'den %98'e | 19,2 s, oran sınırın 0,75 katı | 30 s (test ölçütü) |
| HLR-FUE-017, aralığında yanlış algılayıcıyla N1 fazlası | %1,70 | %2 |
| HLR-CHN-010, tek algılayıcı arızasında N1 sapması | %0,063 | %1 |
| SYS-06, çalıştırma süresi | 19,5 s | 91 s |
| SYS-06, sıcak ya da hızlı motorda ana anahtarın açılmasından rölantiye | en çok 19,2 s, bekleme dahil | – |
| HLR-MOD-001, asılı kalan çalıştırmada bir komutun değişme sayısı | 2 (bir açılma, bir kapanma) | 2 |
| SYS-07, normal ve sıcak çalıştırmada en yüksek ITT | 482 °C ve 602 °C | 600 °C aşılınca kesilir |
| SYS-09, tam açık kalan yakıt valfinde en yüksek N1 ve N2 | %107,1 ve %105,5 | %115 (ASM-12) |
| SYS-12, iki N1 algılayıcısı kaybolunca yakıtın kesilmesi | 100 ms | 150 ms |

Beklenen ile alınan sonuç arasında açıklanmamış fark yoktur. Geliştirme sırasında başarısız olan testler ve nedenleri DTF1-PR'dedir.

## 5. Kapsama

### 5.1 Gereksinim kapsaması

82 LLR'nin hepsi LLR testiyle, 75 HLR'nin 73'ü HLR testiyle doğrulandı. HLR-GEN-003 ve HLR-GEN-004 analizle doğrulanır (bölüm 3.1, 3.2). Sağlamlık davranışı tanımlayan 17 LLR'nin hepsinin sağlamlık testi vardır.

### 5.2 Yapısal kapsama

| Testler | Araç | Satır | Karar (dal sonucu) | MC/DC koşulu |
|---|---|---|---|---|
| Yalnızca LLR | clang, llvm-cov | 540 / 540 | 248 / 248 | 56 / 56 |
| Yalnızca HLR | clang, llvm-cov | 540 / 540 | 248 / 248 | 56 / 56 |
| Yalnızca LLR | gcc 14, gcov | %100 | %100 | %100 |
| Yalnızca HLR | gcc 14, gcov | %100 | %100 | %100 |

Kapsama eksiği, ulaşılamayan kod ve etkisizleştirilmiş kod yoktur. Yalnızca kapsama için yazılmış test yoktur. İki araç dalları farklı sayar, bu yüzden sayıları karşılaştırılamaz; ikisinde de eksik yoktur.

### 5.3 Veri ve kontrol bağlaşımı

DTF1-SDD bölüm 4'teki 19 kontrol ve 35 veri bağlaşımının her birine en az bir hata eklendi (toplam 84). HLR testleri hepsini buldu. Her hatayı hangi testin bulduğu `reports/faults.txt` dosyasındadır.

### 5.4 Testlerin gücü

591 küçük hatanın 567'sini LLR testleri buldu. Kalan 24'ün davranışı değiştirmediği tek tek gösterildi:

| Neden | Sayı |
|---|---|
| Koruma sınamasının sanal örneği: %0,1 fark ya da tek örnek de sınırın üzerindedir | 12 |
| Sınırda iki değer eşittir, hangi yanın seçildiği sonucu değiştirmez | 7 |
| `switch` içinde son `break` ya da aynı işi yapan sonraki `case` | 5 |

Gerekçeler `tools/accepted_mutations.csv` dosyasındadır.

## 6. Nesne kodu (Tablo A-7, hedef 9)

- 1 000 komutun hepsi LLR testlerinde çalıştı.
- 121 koşullu dallanmanın hepsi iki yöne de gitti. Her biri kaynaktaki bir karara ya da döngüye bağlıdır.
- `switch` tablosunun beş hedefinin hepsine gidildi.
- 7 karşılaştırma sonucu dallanma olmadan saklanır (IT bloğu); bunlar kaynakta da karar değil atamadır.
- Derleyicinin eklediği kitaplık çağrısı, sıfırlama döngüsü ya da denetim yoktur.

**Derleyicinin bilinen hataları.** Teslimde kullanılan derleyici GCC 13.2.1'in 2023-10-09 tarihli halidir. Aynı serinin 13.3.0 paketi, 2024-09-04'e kadar yapılan yaklaşık 450 düzeltmeyi içerir; bunların 140'ı C dilini, ortak iyileştirme aşamalarını ya da Arm hedefini ilgilendirir ([paketin değişiklik kaydı](https://changelogs.ubuntu.com/changelogs/pool/main/g/gcc-13/gcc-13_13.3.0-6ubuntu2~24.04.2/changelog)). Kaynak bu derleyiciyle de derlendi: yedi nesne dosyasında komutlar, sabitler ve bağlama kayıtları birebir aynı çıktı (`reports/compiler.txt`). Yani bu tarihe kadar düzeltilmiş hiçbir hata teslim edilen koda yansımamıştır. Daha sonra düzeltilen ve hâlâ açık olan hatalar incelenmedi (PR-022).

## 7. Hangi hedef hangi ortamda karşılandı

| Hedef | Bilgisayar | QEMU, teslim edilen kitaplık | Gerçek EEC kartı |
|---|---|---|---|
| A-6.1, A-6.2: HLR'ye uygunluk ve sağlamlık | 85 test durumu | 85 test durumu | Yapılmadı |
| A-6.3, A-6.4: LLR'ye uygunluk ve sağlamlık | 101 test durumu | 101 test durumu | Gerekmez |
| A-6.5: hedefle uyum | – | Komut kümesi, FPU sonuçları, bellek, yığın | Süre, OS, kesme, önbellek: yapılmadı |
| A-7.5 – 7: yapısal kapsama | Kaynak düzeyinde ölçüldü | Nesne kodunda komut ve dallanma ölçüldü | Gerekmez |

QEMU, Cortex-M7'nin komut kümesini benzetir; süreyi, önbelleği ve donanım hatalarını benzetmez. Bu yüzden A-6.5 ile A-6.1 ve A-6.2'nin donanım/yazılım entegrasyon testleri açıktır (PR-019).

## 8. Açık konular

| Konu | Kayıt |
|---|---|
| Doğrulamanın bağımsızlığı | PR-018 |
| Gerçek kartta test ve süre ölçümü | PR-019 |
| Doğrulama araçlarının nitelendirilmesi | PR-020 |
