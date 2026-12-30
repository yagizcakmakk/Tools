# Turbofan motor kontrol yazılımı: araştırma ve DTF-1 tasarımına etkisi

| Doküman no | Sürüm | Tarih | DO-178C | Kontrol kategorisi |
|---|---|---|---|---|
| DTF1-RES | 1.3 | 2026-12-30 | – | CC2 |

| Hazırlayan | Bağımsız gözden geçirme | Onay |
|---|---|---|
| Claude (yapay zekâ) | Yapılmadı (açık) | Yapılmadı (açık) |

## 1. Sonuç

İncelenen altı olayın dördünde motoru durduran ya da itkiyi bozan şey, yazılımın bir arızaya verdiği tepkiydi. Bu yüzden DTF-1 örnek projesinde emeğin çoğu arıza davranışına ayrıldı.

Araştırma tasarımı dört noktada belirledi:

1. **Motor yalnızca dört nedenle otomatik durur:** aşırı devir, alev sönmesi, motoru kontrol edebilen kanal kalmaması, motor modunun bozulması. Uçağın yerde olması bir durdurma koşulu değildir (PW1500G).
2. **Kaybolan bir ölçüm itkiyi artırmaz.** İki hız algılayıcısı kaybolursa yakıt kesilir, gaz kolu kaybolursa motor rölantiye iner. Geçici bozulan sinyal kendiliğinden geri gelir (Chinook, Eclipse 500).
3. **Uçuş kodunun dışında motor verisi yoktur.** Eksik yüklenmiş bir tablo bu yüzden oluşamaz (A400M).
4. **Kod kısa tutuldu:** 864 satır, 7 modül. Seviye A'da maliyetin en az yarısı doğrulamadır; en ucuz satır, yazılmayan satırdır.

Araştırma bir sınırı da gösterdi: gerçek bir motor kontrolü çok daha fazla işlev taşır. DTF-1 yalnızca deniz seviyesi için yazıldı; eksik işlevler DTF1-SYS bölüm 1.1'dedir.

## 2. Yönetmelikler ve kabul edilen yöntemler

Motor kontrol sistemi için en ağır iki istek şudur: tek arıza motoru durdurmamalı ve aşırı devir koruması her çalıştırmada sınanabilmelidir. İkisi de DTF-1'in mimarisini doğrudan belirledi.

| Kaynak | Ne istiyor | DTF-1'deki karşılığı |
|---|---|---|
| [AMC 20-3B](https://www.easa.europa.eu/en/document-library/easy-access-rules/online-publications/easy-access-rules-acceptable-means?page=7) | İtki kontrolünün kaybı (LOTC) en çok 100 000 uçuş saatinde 1. Elektronik sistem tek arızaya dayanıklı. Kontrolsüz aşırı devir ile koruma arızası birlikte saatte 1e-8'den az, korumanın arızası saatte 1e-4'ten az | İki kanal (SYS-11, SYS-16). Koruma normal kontrolden ayrı hesap ve veriyle çalışır (SYS-09). Oranların hesabı yapılmadı (PR-021) |
| [CS-E Amdt 4](https://easa.europa.eu/cs/downloads/18330/en), CS-E 510 | Tehlikeli motor etkisi uçuş saatinde 1e-7'den az. Motorun kapatılamaması tehlikeli etki sayılır | Ana anahtar yakıtı her durumda 50 ms içinde keser (SYS-08) |
| [14 CFR 33.28](https://www.ecfr.gov/current/title-14/chapter-I/subchapter-C/part-33) | Kontrol devri güvenli, tek arızaya dayanıklılık, her çalıştırma ve durdurma çevriminde en az bir kez sınanabilen aşırı devir koruması, yazılım güvencesi | Koruma her çalıştırmada, solenoidin bobin akımı okunarak sınanır (SYS-10, HLR-OSP-006). Kontrol 50 ms içinde devredilir (SYS-16) |
| 14 CFR 33.73(b) | Rölantiden %95 itkiye en çok 5 s | N1 %28'den %98'e 5 s (SYS-02); modelde ölçülen 4,20 s |
| [AMC 20-115D](https://www.easa.europa.eu/en/document-library/easy-access-rules/online-publications/easy-access-rules-acceptable-means?page=22) | DO-178C, yazılım için kabul edilen uyum yöntemidir | Bütün plan yapısı (DTF1-PSAC) |
| [AMC 20-189](https://www.easa.europa.eu/en/document-library/easy-access-rules/online-publications/easy-access-rules-acceptable-means?page=28) | Açık problem raporları sınıflandırılır, etkisi gerekçelendirilir | Dört sınıf; *Significant* açıkken teslim yapılmaz (DTF1-SCMP bölüm 5) |
| [AC 33.28-3](https://www.faa.gov/documentLibrary/media/Advisory_Circular/AC_33.28-3.pdf) | Kontrol, uçuş zarfı içinde değişen hava koşullarında da motoru sınırlarında tutar (3-1). Gaz koluna yanıt vermeyen yüksek itki, bazı uçuş durumlarında Catastrophic olabilir (6-2h(3)) | İkisi de bu sürümün kapsamı dışındadır (DTF1-SYS bölüm 1.1) |

Sayılar CS-E'nin 4. değişikliğinden okundu. Yürürlükteki metin [8. değişikliktir](https://easa.europa.eu/bg/downloads/141877/en); gerçek bir projede oradan denetlenmelidir.

## 3. Gerçek motor kontrol projeleri

DTF-1'in itki sınıfı ve sınır değerleri Honda HF120'ye, kontrol yapısı NASA'nın açık yayımladığı C-MAPSS40k motor modeline dayanır.

| Proje | Öğrenilen | DTF-1'deki karar |
|---|---|---|
| [Honda HF120](https://global.honda/en/technical-review/PDF/026-2/026-2_37e.pdf) | Kanallar arası veri hattı olan iki kanal, V modeli, DO-178B. Gereksinimlerin tamamı testle kapsanmış, motorsuz test düzeneğindeki testlerin %90'ı otomatik, arıza enjeksiyonu yapılmış | Aynı mimari ve yaşam döngüsü. Bütün testler betikle koşar, arıza enjeksiyonu HLR testlerinin parçasıdır |
| [HF120 tip sertifikası](https://www.easa.europa.eu/en/downloads/20724/en) | Kalkış itkisi 932 daN, N2 en çok %100,9, ITT kalkışta 860 °C, iki dakikalık geçişte 885 °C. İşletim yazılımı ile uygulama yazılımı ayrı parça numarası taşır | Aynı büyüklükte sınırlar (SYS bölüm 1). Teslim edilen ürün yalnızca uygulama yazılımıdır (DTF1-AS-0103) |
| [NASA C-MAPSS40k](https://ntrs.nasa.gov/api/citations/20100037768/downloads/20100037768.pdf) | En küçük/en büyük seçimli PI kontrol, yakıt/basınç oranı sınırı, integral birikmesine karşı önlem, 15 ms çevrim, 4,07 s hızlanma | Tek integratörlü en küçük/en büyük seçim (HLR-FUE-012, LLR-FUEL-008 – 010), 10 ms çevrim |
| [RM12 denemesi](https://www.cse.chalmers.se/~johan/publications/Vinter_DSN05.pdf) (Gripen'in motoru) | 5275 bit hatasının %1,6'sı kritik sonuç verdi; çoğu durum değişkenlerindeydi | Bellek hatalarını donanım yakalar (ASM-03). Yazılımda kopya bellek yoktur; tanımsız mod motoru güvenle kapatır |
| [Hutchesson tezi](https://etheses.whiterose.ac.uk/3941/1/Stuart_Hutchesson_PhD_Thesis_-_Trusted_Product_Lines_-_Final_Verison.pdf) | Bir ürün ailesinde Seviye A kodu 300 000 satırı aşıyor, doğrulama maliyetin en az yarısı | Ölçüt en az doğrulama işi oldu: az karar, az durum, gereksinimi olmayan koruma yok |
| [TEI-PD170](https://tuba.gov.tr/files/yayinlar/bilim-ve-dusun/TUBA-978-625-8352-16-0_ch26.pdf) | Yedekli motor kontrol sisteminin yazılımı TEI'de geliştirildi; döngüde donanım düzeneğinde, ARP 4761, ARP 4754, DO-178 ve DO-254 dikkate alınarak olgunlaştırıldı | Eksik olan adımı gösterir: DTF-1'de döngüde donanım testi yoktur (PR-019) |
| [CFM56-5A eğitim dokümanı](https://sti.eduscol.education.fr/sites/eduscol.education.fr.sti/files/ressources/pedagogiques/11659/11659-ctc-045-engine-systems.pdf) (A320) | Çalıştırmada N2 %16'da ateşleme, %22'de yakıt açılır, %50'de starter ve ateşleme kapanır. Starter o hıza kadar her an yeniden devreye girebilir. Kontrol ayrıca kompresör hava akışını, türbin açıklığını ve ters çeviriciyi yönetir; itkiyi irtifa, Mach ve sıcaklığa göre hesaplar | Starter en çok %50 hızda devreye girer (PR-036) ve çalıştırma bitene kadar (N2 %58) kesintisiz açıktır. BL-1.0'daki %45 eşiği, motor o hızda asılı kalınca starteri 60 s içinde 2 242 kez açıp kapatıyordu (PR-034). Diğer işlevler yoktur (PR-035) |

DTF-1, bu motorlardan herhangi birinin yazılımının kopyası değildir. Alınan şeyler mimari, sınır değerlerinin büyüklüğü ve doğrulama yöntemidir; kod, gereksinim ve kazançlar baştan yazıldı.

## 4. Kazalar ve olaylar

Altı olayın ortak yanı, tek bir nedenin motorun tamamını etkilemesidir; dördünde birden çok motor etkilendi. İki motor aynı yazılımı çalıştırdığı için yedeklilik böyle bir hataya karşı korumaz. DTF-1'in Seviye A olmasının gerekçesi de budur (DTF1-SYS bölüm 2).

| Olay | Ne oldu | DTF-1'deki karar |
|---|---|---|
| [PW1500G, AD 2022-27-04](https://www.govinfo.gov/content/pkg/FR-2022-12-27/pdf/2022-28091.pdf) (2022) | Yanlış bir arıza saptaması hafızada kaldı. Uçak yere değince bu bilgi "yerde" koşuluyla birleşti ve inişte iki motor da durdu | Otomatik durdurma yalnızca SYS-17'deki dört nedenle yapılır. "Yerde" bilgisi yazılıma hiç girmez, hafızada kalan arıza sayısı en azda tutulur |
| A400M, Sevilla ([AIN](https://www.ainonline.com/aviation-news/defense/2015-06-08/faulty-engine-control-software-caused-a400m-crash), [Yahoo Finance](https://uk.finance.yahoo.com/news/airbus-knew-software-vulnerability-a400m-105143911.html)) (2015) | Motor verisi yükleme sırasında silinmişti. Eksiklik ancak havalandıktan sonra ortaya çıktı, üç motor gaz koluna yanıt vermedi | Ayrı parametre dosyası yoktur, bütün tablolar kodun içindedir. Yükleme ve sürüm hatası motor çalışmadan önce yakalanır (HLR-CHN-001, DTF1-SCMP bölüm 9) |
| [Eclipse 500, AD 2008-16-15](https://www.govinfo.gov/content/pkg/FR-2008-08-07/html/E8-17786.htm) (2008) | Pilot gaz kollarını sona kuvvetle itti, kol sinyali ölçüm aralığını aştı. İki motor son bilinen değerde, en yüksek itkide kaldı. Biri kapatılınca diğeri rölantiye indi ve kola yanıt vermedi | Kaybolan kol sinyalinde motor rölantiye iner, sinyal aralığa dönünce itki kendiliğinden geri gelir (SYS-15, SYS-22). Bu inceleme eksik bir varsayımı da ortaya çıkardı: ASM-16 (PR-030) |
| [CFM56-5C, A02P0261](https://bst-tsb.gc.ca/eng/rapports-reports/aviation/2002/a02p0261/a02p0261.html) (2002) | Kontrol ünitesinin kendi jeneratörü arızalanınca yazılım bir döngüye girdi ve motor durdu. Düzeltmesi "kritik değil" diye sınıflandığı için filoya uygulanması 2 – 3 yıl gecikti | Kanallar arasında sürekli geçiş önlenir (HLR-CHN-004, 011). Motoru durdurabilen her hata *Significant* sınıfındadır ve açıkken teslim yapılmaz |
| Chinook Mk 2 ([olay](https://www.computerweekly.com/feature/The-Chinook-accident-in-1989-the-facts), [yazılım incelemesi](https://www.computerweekly.com/feature/EDS-report-on-dangerous-Chinook-software-published-for-the-first-time)) (1989) | Yerdeki bir denemede hız sinyali kesildi ve motor kontrolsüz hızlandı. Sonraki bağımsız inceleme, kodun yalnızca %17,8'ine bakıp 485 aykırılık buldu; birçoğu izlenebilirlikle ilgiliydi | İki hız algılayıcısı da kaybolursa yakıt kesilir (SYS-12). İzlenebilirlik her koşuda betikle denetlenir (25 denetim) |
| Beechjet 400A, N691TA ([olay](https://aviation-safety.net/wikibase/147095), [NTSB önerisi](https://avweb.com/news/ntsb-takes-on-beechjet-flameouts/)) (2005) | 38 000 ft'te alçalmak için gaz çekilince, kompresörde biriken buz kristalleri iki motoru birden söndürdü. NTSB, benzer dört olaydan sonra gaz çekilmeden önce ateşlemenin ve buz önlemenin açılmasını önerdi | DTF-1'de karşılığı yoktur: çalışırken ateşleme kapalıdır ve sönen motor otomatik yakılmaz. Kapsam sınırı olarak yazıldı (DTF1-SYS bölüm 1.1) |

Eclipse 500 senaryosu DTF-1'in motor modelinde denendi: kalkışta kol sinyali 0,05 s aralık dışında kalınca N1 %73'e, 5 s kalınca %28'e indi. İki durumda da motor çalışır kaldı ve kol geri geldikten 3 – 5 s sonra %98'e döndü. İki motorun itkisi aynı anda düşeceği için bu yine de kabul edilebilir bir davranış değildir. Kolun mekanik durdurucusu sinyali aralığın içinde tutmalıdır; ASM-16 bunu uçağın gereksinimi yapar.

## 5. Gereksinim yazımı: FRET çalışması

Bir gereksinimi doğrulanamaz yapan iki kusur vardır: ölçülemeyen ifade ve yazılmamış tetikleyici ya da süre. Gerçek bir motor kontrol projesinin gereksinimlerini biçimsel dile çeviren [FRET çalışması](https://arxiv.org/pdf/2112.04251) ikisini de özgün metinlerde buldu; "kontrol hedeflerini sağlayacak" bunun örneğidir. DTF-1'in gereksinim standardı her HLR'de sayı, süre ve tetikleyici ister. Aynı işlevin yanlış ve doğru yazımı DTF1-STD-REQ bölüm 5'tedir.

Standart tek başına yetmedi. Gözden geçirmeler beş metinde belirsizlik ya da çelişki (PR-015), kalite denetimi dört HLR'de birden çok davranış (PR-028) buldu; hepsi düzeltildi.

## 6. Seviye A doğrulaması ve derleyici

Seviye A'nın [71 hedefinden 30'u](https://en.wikipedia.org/wiki/DO-178) bağımsızlık ister. Onu Seviye B'den ayıran iki teknik iş MC/DC kapsaması ve nesne kodunun kaynağa izlenmesidir.

| Konu | Öğrenilen | DTF-1'deki uygulama |
|---|---|---|
| [Kaynağa izlenemeyen nesne kodu](https://ldra.com/wp-content/uploads/ldra/Object_Code_Verification_and_Objective_A7-9_v2.1.pdf) (Tablo A-7, hedef 9) | Kapsama kaynakta ölçülürse, derleyicinin kaynakta karşılığı olmayan kod ekleyip eklemediği ayrıca gösterilir | Dallanma yapısını değiştiren iyileştirmeler kapalıdır. 121 koşullu dallanmanın hepsi kaynaktaki bir karara bağlıdır ve testlerde iki yöne de gitti |
| Derleyicinin bilinen hataları ([GCC 13](https://gcc.gnu.org/gcc-13/changes.html), [paket değişiklik kaydı](https://changelogs.ubuntu.com/changelogs/pool/main/g/gcc-13/gcc-13_13.3.0-6ubuntu2~24.04.2/changelog)) | Kullanılan sürümden sonra 2024-09-04'e kadar yaklaşık 450 hata düzeltildi, 140 kadarı bu projeyi ilgilendirebilir | Kaynak, düzeltilmiş derleyiciyle de derlendi: yedi nesne dosyasının komutları ve sabitleri birebir aynı |

Kapsama %100 olsa da test zayıf olabilir. Bu projede MC/DC tamamlandıktan sonra koda küçük hatalar eklendi ve testlerin görmediği dokuz zayıf nokta bulundu (PR-012). Aynı çalışma, aşırı devir korumasının sınamasında gerçek bir tasarım eksiğini de gösterdi (PR-011).

## 7. Doğrulanamayanlar

- **DO-178C'nin metni elde değildi** (ücretli). Hedef listesi ve bağımsızlık sütunu, kullanılmadan önce özgün Ek A ile karşılaştırılmalıdır.
- **CS-E'nin yürürlükteki 8. değişikliği** madde madde okunmadı. CS-E 745'in (hızlanma) metni bulunamadı; 5 s şartı 14 CFR 33.73'ten alındı.
- **A400M, Chinook ve Beechjet** için resmî raporlar değil, haberler ve kaza veri tabanı okundu. PW1500G ve Eclipse 500'ün kaynağı FAA, CFM56-5C'ninki TSB'dir.
- **Derleyicinin 2024-09-04'ten sonra düzeltilen ve hâlâ açık hataları** incelenmedi (PR-022).
- **Motor modeli hayalidir.** 4,20 s gibi değerler gerçek bir motorun başarımını değil, yazılımın bu modelle gereksinimi karşıladığını gösterir.

## 8. Diğer kaynaklar

Tablolardaki sayılar, yanında bağlantısı olan sayfadan okundu. Genel bilgi için açılan diğer sayfalar:

- [AECC, elektronik motor kontrol sistemi makalesi](https://www.icas.org/icas_archive/ICAS2020/data/papers/ICAS2020_0268_paper.pdf)
- [DRDO, AFADEC](https://drdo.gov.in/drdo/advanced-full-authority-digital-electronic-controller)
- [Scrum ile DO-178C](https://arxiv.org/pdf/2511.14215v1)
