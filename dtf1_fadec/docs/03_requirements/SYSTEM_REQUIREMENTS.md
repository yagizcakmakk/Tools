# DTF-1 Motor Kontrol Sistemi: Yazılıma Tahsis Edilen Sistem Gereksinimleri

| Doküman no | Sürüm | Tarih | DO-178C | Kontrol kategorisi |
|---|---|---|---|---|
| DTF1-SYS | 1.5 | 2026-12-30 | 2.2.1, 11.9 girdisi | CC1 |

| Hazırlayan | Bağımsız gözden geçirme | Onay |
|---|---|---|
| Claude (yapay zekâ) | Yapılmadı (açık) | Yapılmadı (açık) |

> Motor hayalidir. Sınırlar, benzer büyüklükteki Honda HF120'nin yayımlanmış tip sertifikası verilerine bakılarak seçildi, gerçek bir motorun verisi değildir. Gerçek projede bu doküman ARP4754B sistem sürecinin çıktısıdır.

## 1. Sistem

DTF-1 iki milli, yaklaşık 10 kN itkili bir turbofandır. Pilot itkiyi gaz kolu (TLA) ile, motoru açıp kapatmayı ana anahtar ile ister. EEC'nin iki kanalı vardır. Kontroldeki kanal yakıt ölçme valfini, yakıt kesme valfini, ateşlemeyi ve starteri sürer; yedek kanal aynı hesapları izler ve gerektiğinde devralır.

| Büyüklük | Birim | Kararlı sınır | Geçici sınır |
|---|---|---|---|
| N1, fan mili hızı | % | 101 | 101 |
| N2, çekirdek mili hızı | % | 101 | 102 |
| ITT, türbinler arası sıcaklık | °C | 860 | 885 |
| ITT, çalıştırma sırasında | °C | 600, aşılırsa çalıştırma kesilir (SYS-07) | |
| Aşırı devir koruması | % | N1 107, N2 106 | |
| Yakıt debisi, çalışırken | kg/h | 50 – 600 | |

Rölanti %28 N1, kalkış isteği %100 N1'dir. *Çalışan motor*, çalıştırması (start) tamamlanmış motordur.

### 1.1 Kapsam

Bu örnek, DO-178C sürecini baştan sona göstermeye yetecek işlevleri içerir. Gerçek bir motor kontrolünde bulunan şu işlevler bu sürümde **yoktur**:

| İşlev | DTF-1'deki durum | Sonucu |
|---|---|---|
| İrtifa, uçuş hızı ve dış hava sıcaklığına göre düzeltme | İtki ve yakıt tabloları deniz seviyesi ve standart gün içindir | Yazılım uçuş zarfının geri kalanında kullanılamaz. Yeni girdiler, tablolar ve gereksinimler gerekir |
| Sürekli ateşleme ve sönen motoru otomatik yakma | RUN modunda ateşleme kapalıdır. Alevi sönen motor durdurulur, pilot yeniden çalıştırır (SYS-17, SYS-18) | Buz kristali, yağmur ya da dolu iki motoru aynı anda söndürürse ikisi de durur |
| Gaz koluna yanıt vermeyen yüksek itkiye karşı ayrı koruma | Yakıt ölçme valfi mekanik olarak açık takılırsa itkiyi yalnızca aşırı devir koruması ve ana anahtar sınırlar. Takılı bir N1 algılayıcısından sonra diğeri de kaybolursa itki N2 sınırına kadar çıkar (DTF1-SDD 8.2, madde 18) | Uçak düzeyinde ayrı bir koruma gerekebilir (AC 33.28-3, 6-2h(3)) |
| Ayarlanabilir kompresör kanatçıkları, hava tahliye valfleri, türbin açıklığı kontrolü | Motorun bunlara gerek duymayan sabit geometrili bir motor olduğu kabul edildi | – |
| İtki ters çevirici, otomatik itki, iki motorun eşlenmesi | Yok | Uçağın bu işlevleri kullanmadığı kabul edildi |
| Çalıştırmada ikinci otomatik deneme, yakıtsız döndürme | Her çalıştırma tek denemedir | Yeni deneme için pilot ana anahtarı kapatıp açar |
| Motor sağlığı izleme, çevrim sayacı, arıza belleği | Arızalar her çevrimde bildirilir, saklanmaz | Kaydı uçak tutar |

## 2. Arıza durumları ve yazılım seviyesi

| No | Arıza durumu | Motor etkisi (CS-E 510) | Uçak düzeyinde sınıf |
|---|---|---|---|
| FC-1 | Kontrolsüz aşırı devir, disk parçalanması | Tehlikeli | Catastrophic |
| FC-2 | Ortak yazılım hatasıyla iki motorda birden itki kaybı | Büyük, iki motorda | Catastrophic |
| FC-3 | Tek motorda itki kontrol kaybı (LOTC) | Büyük | Major |
| FC-4 | İstenmeyen yüksek itki ya da motorun kapatılamaması | Tehlikeli | Hazardous |
| FC-5 | Türbinin aşırı ısınması | Büyük | Major |
| FC-6 | Arızanın bildirilmemesi | Küçük | Minor |

Yazılım seviyesi **A**'dır: FC-1 ve FC-2 yazılım hatasıyla ortaya çıkabilir ve iki kanal da, iki motor da aynı yazılımı çalıştırır. Donanım yedekliliği yazılım hatasına karşı koruma sağlamaz.

FC-4'ün sınıfı uçakta kesinleşir: FAA'nın AC 33.28-3'ü, gaz koluna yanıt vermeyen yüksek itkinin bazı uçuş durumlarında Catastrophic olabileceğini belirtir. Yazılım seviyesi bundan etkilenmez, zaten A'dır.

AMC 20-3B'den alınan hedefler: LOTC oranı en çok 1/100 000 uçuş saati; elektronik sistem tek arızaya dayanıklı; kontrolsüz aşırı devir ile koruma arızasının birlikte oluşması saatte 1e-8'den az, korumanın arıza oranı saatte 1e-4'ten az. Bu oranların hesabı sistem güvenlik analizinin işidir ve bu projede yapılmadı.

## 3. Yazılıma tahsis edilen gereksinimler

"G" sütunu güvenlik gereksinimini gösterir. "Kaynak", gereksinimin dayandığı kural ya da olaydır (DTF1-RES).

| No | Gereksinim | G | Arıza durumu | Kaynak |
|---|---|---|---|---|
| SYS-01 | Motor, gaz kolu açısına karşılık gelen N1 değerini kararlı durumda ±%1 N1 içinde sağlayacaktır. SYS-03, 04, 05, 13, 14, 15 ve 23'teki sınırlar önceliklidir. | E | FC-3 | CS-E 50 |
| SYS-02 | Deniz seviyesinde rölantideyken kol 0,5 s içinde sona itildiğinde N1 en geç 5 s sonra %98'e (yaklaşık %95 itki) ulaşacak ve isteği en çok %1 N1 aşacaktır. | E | FC-3 | 14 CFR 33.73(b) |
| SYS-03 | Kontrol sistemi N2 ve ITT değerlerini bölüm 1'deki kararlı ve geçici sınırların içinde tutacaktır. | E | FC-1, FC-5 | CS-E 50 |
| SYS-04 | Çalışan motorda yakıt debisinin PS3'e oranı, kompresör pompajını (surge) ve alev sönmesini önleyen sınırlar içinde kalacaktır. | E | FC-3 | 14 CFR 33.28(c), NASA C-MAPSS40k |
| SYS-05 | Motor çalışırken yakıt debisi 50 – 600 kg/h aralığında kalacaktır. | E | FC-3, FC-4 | CS-E 50 |
| SYS-06 | Ana anahtar açıldığında motor, pilotun başka bir işlemi olmadan rölantiye kadar çalıştırılacak ya da 91 s içinde çalıştırmadan vazgeçilecektir. Bu sırada kontrol diğer kanala geçerse süre en çok 60 s uzar. Motor henüz sıcak ya da hızlıysa çalıştırma, ITT en çok 250 °C ve N2 en çok %50 olunca başlayacak, süre o andan sayılacaktır. | H | | HF120 |
| SYS-07 | Alev alma olmaması, sıcak çalıştırma ve asılı kalma (hung start) durumlarında çalıştırma otomatik olarak kesilecektir. | E | FC-5 | HF120 |
| SYS-08 | Ana anahtar kapatıldığında yakıt, motorun her durumunda, en geç 50 ms içinde kesilecektir. | E | FC-4 | CS-E 510(g) |
| SYS-09 | N1 %107'yi ya da N2 %106'yı aştığında yakıt, normal kontrolden bağımsız bir koruma tarafından en geç 50 ms içinde kesilecektir. Tek bir hız algılayıcısının yanlış yüksek değeri çalışan motoru durdurmayacak, sinyali kesilmiş bir algılayıcı korumayı engellemeyecektir. | E | FC-1 | AMC 20-3B |
| SYS-10 | Her kanalın aşırı devir koruması her motor çalıştırmasında sınanacaktır. Motoru çalıştıran kanalın sınaması başarısızsa motor çalıştırılmayacak, yedek kanalınki başarısızsa bu bildirilecektir. | E | FC-1 | 14 CFR 33.28(f) |
| SYS-11 | Bir algılayıcının saptanabilen arızası (sinyal yok, aralık dışı değer, sıçrama) ya da bir kanalın, bir yakıt valfi sürücüsünün veya kanallar arası hattın tek arızası motoru durdurmayacak ve N1'i %1'den fazla değiştirmeyecektir. Bir kanalın yakıt valfi arızası, diğer kanal valfi sürebiliyor ve N1 ile N2'yi ölçebiliyorsa, itki kontrolünü durdurmayacaktır. | E | FC-3 | 14 CFR 33.28(d), AMC 20-3B |
| SYS-12 | N1 ya da N2'nin iki algılayıcısı da kaybolduğunda yakıt en geç 150 ms içinde kesilecektir. | E | FC-1, FC-4 | Chinook 1989 |
| SYS-13 | ITT ölçümü kaybolduğunda N1 en çok %85'e sınırlanacaktır. | E | FC-5 | AMC 20-3B |
| SYS-14 | PS3 ölçümü kaybolduğunda itki kontrolü bütün aralıkta sürecek, hızlanma oran sınırının (SYS-04) altında kalacak kadar yavaşlatılacaktır. | E | FC-3 | AMC 20-3B |
| SYS-15 | Gaz kolu ölçümü kaybolduğunda motor rölantiye inecektir. | E | FC-4 | AMC 20-3B |
| SYS-16 | Eyleyicileri aynı anda yalnızca bir kanal sürecektir. Kontrolün devri en çok 50 ms sürecek, kanallar arası hat arızalıyken iki kanalın birden sürmesi 50 ms'yi aşmayacaktır. | E | FC-3, FC-4 | HF120 |
| SYS-17 | Çalışan motor yalnızca şu nedenlerle otomatik durdurulacaktır: aşırı devir, alev sönmesi (N2 %50'nin altı), hiçbir kanalın motoru kontrol edememesi, motor modunun bozulması. | E | FC-2, FC-3 | PW1500G |
| SYS-18 | Otomatik durdurulan motor, ana anahtar kapatılıp açılmadan yeniden çalıştırılmayacaktır. | E | FC-4 | AMC 20-3B |
| SYS-19 | Saptanan her arıza ve otomatik durdurmanın nedeni uçağa bildirilecektir. | H | FC-6 | AMC 20-3B |
| SYS-20 | Uçuşta yeniden başlayan bir kanal motoru etkilemeyecek, girdileri doğrulandıktan sonra yeniden göreve hazır olacaktır. | E | FC-3 | CFM56-5C 2002 |
| SYS-21 | Kontrol çevrimi 10 ms olacaktır. Uygulama yazılımı çevrimin en çok %0,5'ini (50 µs), 16 KB program belleğini, 1 KB veri belleğini ve 1 KB yığını kullanacaktır. | H | | Proje kararı |
| SYS-22 | İki algılayıcısı birden geçici olarak bozulan ITT, PS3 ya da TLA ölçümü, algılayıcılar birbiriyle uyumlu hale geldiğinde kendiliğinden geri gelecektir. | E | FC-2, FC-3 | Prototip bulgusu, Eclipse 500 2008 |
| SYS-23 | Aralığının içinde takılı kalan ya da yavaş kayan tek bir algılayıcı çalışan motoru durdurmayacak ve N1'i istenen değerin %2'den fazla üzerine çıkarmayacaktır. Hangi algılayıcının yanlış olduğu bilinemediği için itki bu durumda rölantiye kadar düşebilir. | E | FC-3, FC-4 | AMC 20-3B, arıza taraması |

## 4. Arayüz

Yazılımın bütün girdi ve çıktıları OS tarafından her çevrimde aktarılır. Kod karşılığı `source/eec_types.h` içindeki `eecInputs_t` ve `eecOutputs_t` türleridir.

### 4.1 Girdiler

| Ad | Birim | Aralık | Kaynak |
|---|---|---|---|
| N1, N2 (kendi ve karşı algılayıcı) | % | 0 – 130 | Manyetik hız algılayıcısı |
| ITT (kendi ve karşı) | °C | -60 – 1200 | Isıl çift |
| PS3 (kendi ve karşı) | kPa | 10 – 2500 | Basınç dönüştürücü |
| TLA (kendi ve karşı) | derece | -2 – 82 | Resolver, kullanılan aralık 0 – 78 |
| Örnek geçerliliği | – | geçersiz, geçerli | OS: elektriksel denetim, karşı algılayıcıda ayrıca CCDL |
| Ana anahtar | – | kapalı, açık | Pilot |
| Platform sağlam | – | hayır, evet | OS: BIT, bellek, işlemci, sürümlerin uyuşması |
| Yakıt valfi sağlam | – | hayır, evet | OS: valf konumu komutu izliyor |
| Aşırı devir bobini akımı | – | yok, var | OS: akım ölçümü |
| Karşı kanal kontrolde (kablolu) | – | hayır, evet | Karşı kanal |
| Karşı kanal verisi ve geçerliliği | – | sağlık, mod, yakıt debisi, kontrolde, veri alıyor, durdurma nedeni | CCDL |

### 4.2 Çıktılar

| Ad | Birim | Aralık | Hedef |
|---|---|---|---|
| Yakıt kesme valfi | – | kapalı, açık | Valf bobini |
| Ateşleme, starter | – | kapalı, açık | Röleler |
| Aşırı devir bobini | – | enerjisiz, enerjili (yakıtı keser) | Solenoid |
| Yakıt debisi komutu | kg/h | 0 – 600 | Yakıt ölçme valfi |
| Kanal verisi | – | girdideki karşı kanal verisiyle aynı | CCDL. "Kontrolde" bilgisi ayrıca kablolu bit ve sürücü izni |
| Durdurma nedeni (kanal verisinin içinde) | – | 0 – 9 | Uçak. Kontroldeki kanalınki, kontrolde kanal yoksa ikisinden biri geçerlidir |
| Arıza sözcüğü | – | 24 bit | Uçak, bakım |

## 5. Yazılımın sistemden beklentileri (varsayımlar)

Yazılımın doğruluğu bu maddelere dayanır. Gerçek projede her biri OS'in ya da donanımın gereksinimi olur ve orada doğrulanır.

| No | Varsayım | Sahibi |
|---|---|---|
| ASM-01 | OS, güç geldiğinde ya da kanal yeniden başladığında bir kez `eecAppInit()`, ardından her 10 ms ± 0,1 ms'de bir `eecAppStep()` çağırır. Süre aşılırsa bekçi zamanlayıcı kanalı yeniden başlatır ve sürücüler kapanır. Çağrı anında kanalın kendi girdileri, ölçüm ve süzme dahil, en çok 2 ms eskidir; ana anahtarda bu süre en çok 10 ms'dir. Çıktılar çağrıdan sonra en geç 1 ms içinde sürücülere ulaşır. | OS, donanım |
| ASM-02 | Fonksiyonlara verilen işaretçiler NULL değildir ve birbiriyle örtüşmez. Girdi yapısı aynı çevrimin verisidir. | OS |
| ASM-03 | Bellek ve işlemci hataları donanımda yakalanır (ECC, bekçi zamanlayıcı). Yakalanan hatada platform "sağlam değil" bildirilir ya da kanal yeniden başlar. | Donanım, OS |
| ASM-04 | CCDL verisi CRC-32 ve çevrim sayacı taşır. Yalnızca karşı kanalın bir önceki çevrimine ait, doğru veri "geçerli" bildirilir. Veri geçersizse karşı algılayıcıların örnekleri de geçersizdir. | OS |
| ASM-05 | İki kanalın çevrimleri birbirine göre en çok 1 ms kayar. | OS |
| ASM-06 | Valf sürücüleri yalnızca kanal "kontrolde" bildirirken etkindir. Kontroldeki kanalın kapatma komutu yakıt kesme valfini en geç 15 ms içinde kapatır. Hiçbir kanal sürmediğinde valf konumunu en az 50 ms korur ve en geç 80 ms içinde kapanır. | Donanım |
| ASM-07 | Ana anahtarın konumu birbirinden ayrı iki kontaktan okunur ve gürültüsü süzülür. Tek bir kontak ya da kablo arızası "kapalı" olarak okunmaz. Anahtar ayrıca alçak basınç yakıt valfini EEC'den bağımsız kapatır. | Uçak, OS |
| ASM-08 | Bir sinyalin iki algılayıcısı ayrı kablo, bağlayıcı ve besleme kullanır. Yıldırım ya da HIRF gibi ortak bir olay iki hız algılayıcısını birden art arda 5 çevrim (50 ms) bozmaz. | Donanım |
| ASM-09 | "Yakıt valfi sağlam değil" yalnızca kanal kontroldeyken ve valf komutu izlemediğinde bildirilir. | OS |
| ASM-10 | Aşırı devir solenoidinde kanal başına bir bobin vardır, tek bobin yakıtı keser. Bobin akımı en geç 2 çevrimde geri okunur. | Donanım |
| ASM-11 | Kablolu "kontrolde" biti CCDL'den bağımsızdır. Gücü olmayan ya da yeniden başlayan kanal "kontrolde değil" görünür. | Donanım |
| ASM-12 | Aşırı devir komutundan sonra yakıt en geç 15 ms içinde kesilir. Miller en az %115 hıza dayanır. | Donanım |
| ASM-13 | Kanal kimliği (A ya da B) kablolamadan okunur, iki kanal aynı kimliği alamaz. | Donanım |
| ASM-14 | FPU IEEE 754 kurallarıyla, en yakına yuvarlama kipinde çalışır, kesme (trap) üretmez. | OS |
| ASM-15 | Sağlam bir algılayıcının örneğindeki gürültü en çok şu kadardır: N1 ve N2 okunan değerin ±%0,1'i, ITT ±2 °C, PS3 ±5 kPa, TLA ±0,05 derece. | Donanım, OS |
| ASM-16 | Gaz kolunun mekanik durdurucuları, pilotun uygulayabileceği en büyük kuvvette de ölçülen açıyı -2 ile 82 derece arasında tutar. Kolun uçtan uca hareketi en az 0,3 s sürer. | Uçak |
| ASM-17 | Starter, N2 en çok %50 iken devreye girebilir ve çalıştırma bitene kadar (N2 %58) devrede kalabilir. Kesintisiz 90 s, çalıştırma sırasında kontrol diğer kanala geçerse 150 s çalışmaya dayanır. Ateşleme aynı süre açık kalabilir. | Donanım |

## 6. Yazılımdan sisteme geri bildirim

Türetilmiş yazılım gereksinimleri ve tasarımın bilinen sınırları DTF1-SDD bölüm 8'de listelenir. Sistem güvenlik süreci bunları değerlendirir. Bu projede değerlendirme yapılmadı (açık).
