# DTF-1 EEC Uygulama Yazılımı: Gözden Geçirme Kayıtları

| Doküman no | Sürüm | Tarih | DO-178C | Kontrol kategorisi |
|---|---|---|---|---|
| DTF1-REV | 1.6 | 2026-12-30 | 11.14 | CC2 |

| Hazırlayan | Bağımsız gözden geçirme | Onay |
|---|---|---|
| Claude (yapay zekâ) | Yapılmadı (açık) | Yapılmadı (açık) |

> **Bağımsızlık yoktur.** Gözden geçiren, iş ürünlerini yazan yapay zekânın kendisidir (PR-018). Bu kayıtlar bağımsız gözden geçirmenin yerine geçmez; onu yapacak kişiye neyin, hangi soruyla ve hangi sonuçla incelendiğini gösterir.

## 1. Yöntem

- Sorular DTF1-SVP Ek A'daki denetim listeleridir. Bu dokümandaki soru numaraları oradaki sırayı izler.
- Her iş ürünü baştan sona okundu. Gereksinimler, LLR'ler ve kod iki kez okundu; ikinci okuma, ilk turun bulguları düzeltildikten sonra yapıldı.
- Düzeltme gerektiren her bulgu problem raporu oldu. Raporun içeriği DTF1-PR'dedir, burada yalnızca numarası vardır.
- Bütün gözden geçirmeler 2026-12-30 tarihindedir.

## 2. Özet

| Kayıt | Liste | İncelenen | Sürüm | Bulgular | Durum |
|---|---|---|---|---|---|
| REV-01 | – | Prototip (gereksinimlerden önce) | 73316ed | 11 tasarım sorunu, DTF1-SDD bölüm 7 | Gereksinimlere işlendi |
| REV-02 | KL-1 | 5 plan, 3 standart | 39c9a6a | PR-024 | Kapandı (4707027) |
| REV-03 | KL-2 | DTF1-SYS, DTF1-SRD, birinci tur | e031930 | PR-014, PR-015 | Kapandı (39c9a6a) |
| REV-04 | KL-2 | DTF1-SYS, DTF1-SRD, ikinci tur | 39c9a6a | PR-027 | Kapandı (4707027) |
| REV-05 | KL-3 | DTF1-SDD, 7 LLR dokümanı, birinci tur | e031930 | PR-021 (açık), SDD 8.2 madde 12 | Sınır yazıldı |
| REV-06 | KL-3 | DTF1-SDD, 7 LLR dokümanı, ikinci tur | 39c9a6a | PR-027 | Kapandı (4707027) |
| REV-07 | KL-4 | `source/`, 7 modül, 15 dosya, birinci tur | e031930 | PR-016, PR-017 | Kapandı (39c9a6a) |
| REV-08 | KL-4 | `source/`, ikinci tur | 39c9a6a | Bulgu yok | Kapandı |
| REV-09 | KL-5 | DTF1-SVCP, `test/` | e031930, 39c9a6a | PR-017, PR-026 ve aşağıdaki kampanya bulgusu | Kapandı (39c9a6a, 4707027) |
| REV-10 | KL-2 – KL-5 | PR-027, PR-028 ve PR-030 ile değişen ögeler | 358468f | Bulgu yok | Kapandı |
| REV-11 | KL-6 | Sonuçlar ve teslim | 725f46b | PR-031 | Kapandı (725f46b) |
| REV-12 | – | BL-1.0'ın tamamı, projeyi ilk kez gören bir uzmanın soracağı sorularla | 60d545e | PR-034, PR-035 | Kapandı (f72170d, 5f16df7) |
| REV-13 | KL-2 – KL-6 | PR-034 ve PR-035 ile değişen ögeler, 1.1.0'ın sonuçları ve teslimi | 5f16df7 | Bulgu yok | Kapandı |
| REV-14 | KL-2, soru 8 | Bütün HLR'ler: işlev, testlerdekinden başka bir durumdan başlarsa | b4586e2 | PR-036; SDD 8.2, madde 10 | Kapandı (ec9db5d) |
| REV-15 | KL-1 – KL-6 | PR-036 ile değişen ögeler, 1.2.0'ın sonuçları ve teslimi | ec9db5d | Bulgu yok | Kapandı |
| REV-16 | KL-1, KL-2, KL-5 | PR-037 ile değişen ögeler: ASM-16, DTF1-SVP, DTF1-SVCP, kampanya | 7299d92 | Bulgu yok | Kapandı |
| REV-17 | KL-1, KL-3, KL-5 | Bir arıza ile rastgele kullanım birlikte; DTF1-SDD 8.2, DTF1-SAS 9.2, DTF1-SVP, kampanya | 9b51aeb | PR-038 | Kapandı (d374fd1) |
| REV-18 | KL-2, soru 8 | Kanalların ortak davranışı: iki farklı arıza birlikte | 277b550 | PR-039, PR-040 | Kapandı (5f84268) |
| REV-19 | KL-2 – KL-6 | PR-039 ile değişen ögeler, 1.3.0'ın sonuçları ve teslimi | 5f84268 | Bulgu yok | Kapandı |
| REV-20 | KL-3 | İki arızayla motor sınırlarının aşılması: DTF1-SDD 8.2, DTF1-SYS 1.1, DTF1-SAS 9.2 | 7b45794 | PR-041 | Kapandı (7e7e4bc) |

Gözden geçirme dışındaki etkinliklerin (rastgele arıza taraması, kapsama, hata ekme, nesne kodu analizi) bulduğu sorunlar PR-002 – PR-013 ve PR-025'tir. PR-030'u araştırma, PR-032 ve PR-033'ü teslim paketinin ve geri almanın denenmesi buldu. Kalite denetiminin bulguları DTF1-SQAR'dedir.

## 3. KL-1: plan ve standartlar (REV-02)

| Soru | Sonuç | Dayanak |
|---|---|---|
| 1. DO-178C 11.1 – 11.8'in istediği bölümler | Beş eksik bulundu, eklendi | PR-024. PSAC'ın veri listesi, SVP'nin bölümleme satırı, SCMP'nin kayıt ve tedarikçi bölümü, SQAP'nin geçiş kriteri |
| 2. Planların birbiriyle tutarlılığı | Araç, dosya ve doküman adları aynı | `tools/trace.py` dokümanlarda geçen her dosya ve doküman adının var olduğunu her koşuda denetler |
| 3. Kuralların denetlenebilirliği | Her kuralın denetleyeni yazılı; iki kuralın denetimi yalnızca kâğıt üzerindeydi | PR-024: numara tekliği ve satır uzunluğu artık betikle ölçülür |

## 4. KL-2: üst seviye gereksinimler (REV-03, REV-04, REV-10)

| Soru | Sonuç | Dayanak |
|---|---|---|
| 1. İz ya da türetilmiş ve gerekçeli | Uygun: 75 HLR'nin hepsi SYS'ye izlenir, 10'u türetilmiş ve gerekçelidir | DTF1-TRACE bölüm 1 |
| 2. SYS'nin söylediği her şey var, sayılar aynı | İlk turda N2 ve ITT sınırları SYS-03'ten gevşekti (PR-014). İkinci turda SYS-10'un kanalı belirsizdi (PR-027) | Aşağıdaki karşılaştırma |
| 3. Tetikleyici, sonuç, süre, tolerans | Beş metin belirsiz ya da çelişkiliydi (PR-015), iyileşme süresinin tanımı eksikti (PR-027) | HLR-SIG-013 |
| 4. Çelişki ve öncelik | Mod önceliğinde HLR-MOD-014 eksikti (PR-027) | DTF1-SRD bölüm 5, 6, 7'deki öncelik cümleleri |
| 5. Hedef işlemci | Uygun: tek duyarlıklı kayan nokta, tahmini süre sınırın %14'ü | DTF1-SVR 3.1, 3.2 |
| 6. DTF1-STD-REQ | Dört HLR birden çok davranış içeriyordu (PR-028) | REQ-STD-17; bölündüler |
| 7. Algoritmalar | Uygun: sıfıra bölme ve taşma yok, NaN girişte elenir | DTF1-SDD bölüm 6; altı farklı motor tepkisinde salınım yok (`reports/campaign.txt`) |
| 8. Her başlangıç durumunda doğruluk | Bu soru PR-036 ile eklendi; çalıştırma yalnızca soğuk ve duran motorda doğruydu | Bölüm 9, REV-14 |

**Sayıların karşılaştırılması.** Her SYS sınırı, onu karşılayan HLR'nin sınırından gevşek ya da ona eşit olmalıdır.

| SYS | Sistem gereksinimi | HLR | Yazılım gereksinimi |
|---|---|---|---|
| SYS-01 | N1 ±%1 | HLR-FUE-005 | ±%0,5 |
| SYS-02 | 5 s'de %98, aşma en çok %1 | HLR-FUE-006 | Aynı |
| SYS-03 | N2 %101 ve %102, ITT 860 °C ve 885 °C, çalıştırmada 600 °C | HLR-FUE-007, 008, HLR-MOD-008 | Aynı |
| SYS-05 | 50 – 600 kg/h | HLR-FUE-011 | Aynı |
| SYS-06 | 91 s; kontrol devrinde en çok 60 s uzama; ITT 250 °C ve N2 %50 olunca başlama | HLR-MOD-003 – 007, HLR-CHN-012 | 0,5 + 20 + 10 + 60 = 90,5 s; en uzun aşama 60 s; başlama koşulu aynı |
| SYS-08 | 50 ms | HLR-MOD-002, HLR-GEN-001 | Aynı çevrim; bütçe 36,2 ms |
| SYS-09 | N1 %107, N2 %106, 50 ms | HLR-OSP-001 | Aynı sınırlar, 3 çevrim; bütçe 48,4 ms |
| SYS-11 | N1 değişimi en çok %1 | HLR-CHN-010 | Aynı |
| SYS-12 | 150 ms | HLR-SIG-004, HLR-CHN-002 | 5 çevrim; bütçe 144,7 ms |
| SYS-13 | N1 en çok %85 | HLR-FUE-013 | Aynı |
| SYS-14 | Oran sınırının altında kalacak kadar yavaş | HLR-FUE-014 | Çevrim başına en çok 1 kg/h; ölçülen oran sınırın 0,75 katı |
| SYS-15 | Rölanti | HLR-FUE-015 | N1 isteği %28 |
| SYS-16 | 50 ms | HLR-CHN-007 | 30 ms ve 20 ms |
| SYS-17 | N2 %50'nin altı | HLR-MOD-009 | Aynı |
| SYS-21 | 10 ms, 50 µs, 16 KB, 1 KB, 1 KB | HLR-GEN-001, 003, 004 | Aynı |
| SYS-23 | N1 en çok %2 fazla | HLR-FUE-017 | Aynı |

SYS-04, 07, 10, 18, 19, 20 ve 22 sayı içermez ya da sayısı HLR'de tanımlanır; içerikleri karşılaştırıldı, fark yoktur.

## 5. KL-3: mimari ve alt seviye gereksinimler (REV-05, REV-06, REV-10)

| Soru | Sonuç | Dayanak |
|---|---|---|
| 1. HLR'yi eksiksiz karşılama, fazladan davranış | Fazladan iki davranış bulundu: iyileşme sayacı (PR-027) ve alınan yakıtın sınırlanması (PR-028). İkisine de HLR yazıldı | HLR-SIG-013, HLR-CHN-014 |
| 2. Koda çevrilebilecek açıklık | Uygun: her sayı, karşılaştırma yönü ve öncelik LLR'dedir | LLR-MODE-018, LLR-FUEL-009 öncelik ve sırayı verir |
| 3. Veri sözlüğü | Uygun: LLR metnindeki 263 kod adının hepsi kaynak kodda vardır, sözlük koddan üretilir | DTF1-TRACE bölüm 1, `reports/documents.txt` |
| 4. Mimari, veri ve kontrol akışı | Uygun. Aşırı devir koruması aynı işlemci ve yazılımı paylaşır; bunun yeterliliği sistem analizinin konusudur (PR-021) | DTF1-SDD bölüm 2 – 4, 8.2; çağrı yönü `reports/metrics.txt` |
| 5. Algoritma ve sınır davranışı | Uygun | DTF1-SDD bölüm 6'daki her işlem için aralık |
| 6. DTF1-STD-DES | LLR-SIGNAL-008'in sağlamlık işareti eksikti (PR-028) | DES-STD-105 |
| 7. Türetilmiş LLR | Yok. LLR-COMMON-003, HLR-CHN-014 yazılınca türetilmiş olmaktan çıktı | DTF1-SDD 8.1 |

| Modül | LLR | Kapanan bulgular |
|---|---|---|
| COMMON | 11 | PR-027 (007, 009), PR-028 (003) |
| SIGNAL | 11 | PR-003 (009), PR-028 (008) |
| OVERSPEED | 9 | PR-011 (007) |
| MODE | 18 | PR-009 (yapı), PR-016 (015) |
| FUEL | 15 | PR-002 (015), PR-004 (008, 009), PR-014 (008) |
| CHANNEL | 7 | – |
| APP | 11 | PR-016 (001, 011) |

## 6. KL-4: kaynak kod (REV-07, REV-08, REV-10)

| Soru | Sonuç | Dayanak |
|---|---|---|
| 1. LLR'ye uygunluk, fazlalık | Yedek kanal eski durdurma nedenini bildiriyordu (PR-016). Fazla kod yok | Her fonksiyon LLR'leriyle yan yana okundu; eklenen 591 hatadan davranışı değiştirenlerin hepsini testler buldu |
| 2. Mimari | Uygun: çağrılar yalnızca SDD bölüm 2'deki yönde, veri sahipliği tabloda yazıldığı gibi | `reports/metrics.txt`, DTF1-SDD bölüm 4 |
| 3. LLR etiketleri | Üç yardımcı fonksiyonda etiket yoktu (PR-017) | DTF1-TRACE bölüm 1 |
| 4. DTF1-STD-CODE | Bir satır uzundu (PR-024), bir değişken adı kurala uymuyordu (PR-028) | `reports/static.txt`: açıklanmamış bulgu yok |
| 5. Başlatma, sıfıra bölme, taşma, NaN, dizi sınırı, dönüşüm | Uygun | İki analizcide 0 bulgu; testler adres ve tanımsız davranış denetimiyle koştu |
| 6. Yorumlar | Uygun | Aralık yorumları veri sözlüğüne üretilir ve DTF1-SDD bölüm 6 ile karşılaştırıldı |

| Dosya | Fonksiyon | En büyük karmaşıklık | İkinci turda bulgu |
|---|---|---|---|
| `channel_control.c` | 2 | 10 | Yok |
| `eec_app.c` | 4 | 7 | Yok |
| `eec_util.c` | 6 | 4 | Yok |
| `engine_mode.c` | 8 | 9 | Yok |
| `fuel_control.c` | 7 | 4 | Yok |
| `overspeed.c` | 3 | 13 | Yok |
| `signal_select.c` | 5 | 14 | Yok |

`channel_control.c` içindeki ad sorunu iki turda da görülmedi, kalite denetimi buldu. Bu, aynı kişinin ikinci okumasının bağımsız bir gözün yerini tutmadığına somut bir örnektir.

## 7. KL-5: test durumları ve prosedürler (REV-09, REV-10)

| Soru | Sonuç | Dayanak |
|---|---|---|
| 1. Beklenen sonuç gereksinimden mi | Bir test, HLR'de yazmayan bir davranışı bekliyordu (PR-028). HLR-CHN-014 ile giderildi | Beklenen değerler testte sayı olarak durur, koddaki sabitlere başvurulmaz |
| 2. Sınır değerleri ve sağlamlık | Uygun: 17 sağlamlık LLR'sinin hepsinin R türünde testi var | DTF1-TRACE bölüm 1 |
| 3. Test kodu ile test durumu | Üç açıklama testin yaptığından farklıydı (PR-017); model karşı örnekleri gecikmesiz veriyordu (PR-026) | DTF1-SVCP satırları test fonksiyonlarıyla yan yana okundu |
| 4. Test başarısız olabilir mi | Uygun: eklenen hatalardan davranışı değiştirenlerin hepsi bulundu | `reports/faults.txt` |

**Kampanya bulgusu.** Arıza kampanyasının ilk sürümünde rastgele sayı üreteci her koşuda yeniden başlatılıyordu ve bazı birleşimleri (A kanalı ile donan algılayıcı, B kanalı ile sıçrayan algılayıcı) hiç üretmiyordu. Program depoya girmeden düzeltildi. Artık her arıza türünün ve kanalın kaç kez denendiğini yazar; uçuşta hiçbiri 195'in, çalıştırmada 140'ın altında değildir.

## 8. KL-6: sonuçlar ve teslim (REV-11)

| Soru | Sonuç | Dayanak |
|---|---|---|
| 1. Testler teslim edilen nesne koduyla koştu ve geçti | Uygun: 186 test durumu, teslim edilen kitaplıkla QEMU'da geçti. Gerçek kartta koşulmadı (PR-019) | `reports/qemu.txt`, kitaplığın özeti DTF1-SCI bölüm 2.1 |
| 2. Beklenen ile alınan arasındaki farklar | Açıklanmamış fark yok. DTF1-SVR'deki bütün sayılar `reports/` ile karşılaştırıldı, biri eskiydi (PR-031) | DTF1-SVR bölüm 2 – 6 |
| 3. Kapsama eksikleri | Yok: satır, karar ve MC/DC iki araçla %100 | `reports/coverage.txt` |
| 4. Özetler ve yapımın tekrarı | Uygun: depodan alınan ayrı bir kopyada bütün özetler tuttu, yeniden yapım aynı nesne kodunu verdi | DTF1-SCMR bölüm 6 |

## 9. Teslimden sonraki gözden geçirmeler (REV-12 – REV-19)

REV-12'de denetim listesi kullanılmadı. Bütün dokümanlar ve kod, taban çizgisinden sonra bir kez daha, dışarıdan bakan bir uzmanın soracağı sorularla okundu. Sonucu belirleyen üç soru:

| Soru | Sonuç |
|---|---|
| Ölçülen değer bir eşikte beklerse komutlar ne yapar? | Starter ve ateşleme sürekli açılıp kapanıyordu (PR-034). Başka komut bunu yapmaz: aşırı devir komutu kilitlenir, mod geri dönmez, yakıt sınırları süreklidir, arıza ve kanal kararları süreyle süzülür. Bir saatte toleransını yavaşça aşan algılayıcı kampanyaya eklendi: kanal değişmedi, itki dalgalanmadı (DTF1-SVR 3.5) |
| Gerçek bir motor kontrolünde olup burada olmayan ne var? | Yedi işlev; dokümanlar bunları söylemiyordu (PR-035) |
| Dokümanlardaki sayılar raporlarla aynı mı? | Evet |

Aynı dokümanlar daha önce iki kez okunmuştu, kapsama %100'dü ve davranışı değiştiren bütün eklenen hatalar bulunuyordu. PR-034'ü bunların hiçbiri göstermedi, çünkü kod gereksinimi doğru uyguluyordu; yanlış olan gereksinimdi.

REV-13, yalnızca değişen satırlara bakan bir gözden geçirmedir (`git diff 60d545e`):

| Liste | İncelenen | Sonuç |
|---|---|---|
| KL-2 | DTF1-SRD Tablo M-1, DTF1-SYS bölüm 1.1, 2 ve ASM-17 | Uygun. ASM-17'nin süreleri 20 + 10 + 60 = 90 s ve SYS-06'daki 60 s uzama ile 150 s'dir |
| KL-3 | LLR-MODE-017, DTF1-SDD DC-20, 5.4, 7, 8.2, 9 | Uygun. LLR tablosu DTF1-SRD Tablo M-1 ile aynıdır, sözlük koddan yeniden üretildi |
| KL-4 | `engine_mode.c`, `engine_mode.h`, `eec_app.c` | Uygun. Bir sabit, iki karşılaştırma ve bir girdi silindi, yeni karar yok |
| KL-5 | TC-MODE-020, TC-MODE-021, TC-HLR-019, TC-LOOP-030, kampanyadaki komut sayımı ve yavaş kayma | Uygun. TC-LOOP-030 ve kampanya eski kodla başarısız olur |
| KL-6 | 1.1.0'ın sonuçları | Uygun. Aynı dört soru yukarıdaki bölüm 8'dedir; geri alma denemesi DTF1-SCMR bölüm 6'dadır |

REV-14'te bütün işlevlere tek bir soru soruldu: işlev, testlerdekinden başka bir durumdan başlarsa ne olur? PR-034 ile PR-036'nın ortak yanı budur: kod gereksinimi doğru uyguluyordu, gereksinim ise yalnızca beklenen durumu anlatıyordu. Soru bu yüzden DTF1-SVP'nin KL-2 listesine de eklendi.

| İşlev | Başlangıç durumu | Sonuç |
|---|---|---|
| Çalıştırma | Kapatılıp hemen açılan ya da çalıştırması yarıda kesilen sıcak motor; iki kanalın aynı anda yeniden başlaması | Yanan motor "alev yok" diye durduruluyordu (PR-036, TC-LOOP-031) |
| Açılış | Güç geldiğinde ana anahtar açık; otomatik durdurmadan sonra iki kanal aynı anda yeniden başlıyor | Motor kendiliğinden çalışır. Yerde tehlikelidir, uçuşta itkiyi geri getirir; hangisinin isteneceği sistem kararıdır. Sınır ve işletme kısıtı olarak yazıldı (DTF1-SDD 8.2, madde 10; DTF1-SAS 9.2) |
| Koruma sınaması | Sınama sırasında ana anahtar tek çevrim (10 ms) kapanıp açılır | Bobin akımı henüz kesilmediği için sınama başarısız sayılır ve çalıştırma kesilir (HLR-OSP-006). Sonuç güvenli yöndedir; anahtar girişi süzüldüğü için beklenmez (ASM-07). İki çevrim ve daha uzun kesilmede sorun yok |
| Kanal kararı | Her sağlık ve kontrol durumu | Bütün durumlar taranır (`reports/channels.txt`) |
| Algılayıcı seçimi, yakıt kontrolü | Çalışan motorda yeniden başlayan ya da kontrolü devralan kanal | TC-HLR-046 ve TC-LOOP-008 bunu dener, bulgu yok |

Ayrıca şu durumlar motor modelinde elle denendi (kayıtlı test değildir), hepsi rölantiyle sonuçlandı: alevi sönen ve aşırı devirden sonra durdurulan motorun hemen yeniden çalıştırılması, tek kanalla yeniden çalıştırma, beklerken bir kanalın yeniden başlaması.

REV-15, REV-13 gibi yalnızca değişen satırlara bakar (`git diff b4586e2`):

| Liste | İncelenen | Sonuç |
|---|---|---|
| KL-1 | DTF1-SVP Ek A | Uygun. KL-2'ye 8. soru eklendi, planın geri kalanı değişmedi |
| KL-2 | SYS-06, ASM-17, HLR-MOD-003 | Uygun. Sınırlar üç yerde de aynı: ITT 250 °C, N2 %50. Süre, bekleme bittikten sonra sayılır |
| KL-3 | LLR-MODE-003, DTF1-SDD 5.4, 7, 8.2 | Uygun. Yeni durum ya da saklanan veri yok; 7, 10 ve 13. sınırlar yeniden yazıldı |
| KL-4 | `engine_mode.c` | Uygun. İki sabit ve var olan karara iki koşul eklendi |
| KL-5 | TC-MODE-003, TC-HLR-021, TC-LOOP-031 | Uygun. İki sınırın da değeri ve bir üstü denenir. Üç test de BL-1.1'in koduyla başarısız olur |
| KL-6 | 1.2.0'ın sonuçları | Uygun. Aynı dört soru bölüm 8'dedir; geri alma denemesi DTF1-SCMR bölüm 6'dadır |

REV-16'nın konusu, PR-036'yı kampanyanın neden bulmadığıdır: her koşuda bir arıza vardı, sağlam motorda sıradan kullanım denenmiyordu (PR-037). Yeni bölümün denetimleri gereksinimlerle karşılaştırıldı: hiçbir çalıştırma kesilmez (HLR-MOD-003 – 007), anahtar kapandıktan 50 ms sonra yakıt yoktur (SYS-08), motor sınırları aşılmaz (SYS-03) ve sağlam algılayıcı arızalı bildirilmez (SYS-19).

REV-17'de aynı kullanım bir arızayla birlikte denendi. Çalışan motor hiç durmadı. Başlamayan ve kesilen çalıştırmalar bilinen sınırlarla açıklandı, ama 6. ve 7. sınırın uçuştaki sonucu ne DTF1-SDD'de ne de DTF1-SAS'ın işletme kısıtlarında yazılıydı (PR-038).

REV-18'de iki farklı arıza birlikte denendi (12 000 rastgele koşu, kayıtlı test değildir). Farklı sinyallerin iki algılayıcısı arızalanınca motor hiç durmadı (3 391 koşu). Motorun durduğu birleşimlerin üçü beklenir: kontrol edebilecek kanal kalmaması, kalan kanalın N1 ya da N2 ölçümünün kaybolması (SYS-12) ve yanlış yüksek hız algılayıcısı ile CCDL kesintisi (DTF1-SDD 8.2, madde 8). Dördüncüsü, algılayıcı ile yakıt valfi, beklenmiyordu (PR-039).

REV-19 yalnızca değişen satırlara bakar (`git diff 277b550`):

| Liste | İncelenen | Sonuç |
|---|---|---|
| KL-2 | SYS-11, Tablo C-1 | Uygun. Dört derece birbirini dışlar ve bütün durumları kapsar. HLR-CHN-003 – 007 değişmeden doğru kalır, çünkü yalnızca sıralamayı kullanır |
| KL-3 | LLR-CHANNEL-001, DTF1-SDD 3, 7, 8.1 | Uygun. Bitler Tablo C-1 ile aynıdır |
| KL-4 | `channel_control.c`, `eec_types.h` | Uygun. Bir enum üyesi, bir sabit ve bir koşul eklendi; `channelDecide` değişmedi |
| KL-5 | TC-CHANNEL-001 – 007, TC-HLR-030, 040, 041, 045, TC-LOOP-032 | Uygun. Hiçbir beklenen sonuç gevşetilmedi: valf arızasının derecesi ve buna bağlı ön koşullar değişti |
| KL-6 | 1.3.0'ın sonuçları | Uygun. Aynı dört soru bölüm 8'dedir; geri alma denemesi DTF1-SCMR bölüm 6'dadır |

REV-20'de, REV-18'deki 12 000 koşudan motor sınırını aşan 5'i incelendi (N1 en çok %102,6, N2 en çok %102,5). Dördünde bir N1 algılayıcısı takılıydı ve diğer N1 örneği de kaybolmuştu; bu sınır hiçbir dokümanda yazılı değildi (PR-041). Beşincisinde valfi sürebilen kanal kalmamıştı. Yazılan sınır aday taban çizgisinde (2218e4e) yeniden denendi; gaz kolunun rölantide yetmediği görüldü ve metin düzeltildi.

## 10. Bağımsız gözden geçirene öneri

Zaman sınırlıysa şu sırayla bakılması önerilir; en çok hata bu konularda bulundu:

1. Yazılmamış gereksinimler: aralığının içinde yanlış okuyan algılayıcı, yedek kanalın davranışı, beklenmeyen bir durumdan başlayan işlev, iki arıza birden (DTF1-SDD 8.2).
2. Kanal kararı (`channelDecide`) ve kontrol devrinin süreleri.
3. Aşırı devir koruması ile yakıt kontrolünün aynı işlemciyi paylaşması (PR-021).
4. OS varsayımları ASM-01 – ASM-17: yazılımın doğruluğu bunlara dayanır ve hiçbiri donanımda gösterilmedi.
