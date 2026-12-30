# DTF-1 EEC Uygulama Yazılımı: Yazılım Gereksinimleri (HLR)

| Doküman no | Sürüm | Tarih | DO-178C | Kontrol kategorisi |
|---|---|---|---|---|
| DTF1-SRD | 1.3 | 2026-12-30 | 11.9 | CC1 |

| Hazırlayan | Bağımsız gözden geçirme | Onay |
|---|---|---|
| Claude (yapay zekâ) | Yapılmadı (açık) | Yapılmadı (açık) |

## 1. Okuma kılavuzu

- "Yazılım", bir kanaldaki uygulama yazılımıdır (AS). İki kanal aynı yazılımı çalıştırır.
- Sütunlar: **T** türetilmiş mi (E/H), **İz** karşılanan sistem gereksinimi, **D** doğrulama yöntemi (Test, Analysis, Review).
- Çevrim 10 ms'dir. "Art arda n çevrim" n. çevrimin sonucunu da içerir.
- *Kaybolmuş* sinyal HLR-SIG-010'da tanımlıdır.
- Girdi ve çıktı adları DTF1-SYS bölüm 4'tedir.

## 2. Genel (GEN)

| No | Gereksinim | Tür | T | İz | D | Gerekçe |
|---|---|---|---|---|---|---|
| HLR-GEN-001 | Yazılım her 10 ms'lik çevrimde bir kez çağrılacak, girdileri okuyup aynı çağrıda bütün çıktıları hesaplayacaktır. | Performance, Interface | H | SYS-21, SYS-08 | Test | |
| HLR-GEN-002 | Yazılım, açılıştan ya da kanalın yeniden başlamasından sonra şu durumda olacaktır: mod OFF, kanal kontrolde değil, bütün eyleyici komutları kapalı, yakıt komutu 0 kg/h, durdurma nedeni yok. | Functional, Safety | H | SYS-16, SYS-20 | Test | |
| HLR-GEN-003 | Bir çağrı, 996 MHz Cortex-M7 işlemcide en çok 50 µs sürecektir. | Performance | H | SYS-21 | Analysis | |
| HLR-GEN-004 | Yazılım en çok 16 KB program belleği, 1 KB veri belleği ve 1 KB yığın kullanacaktır. | Constraint | H | SYS-21 | Analysis | |

## 3. Sinyal seçimi (SIG)

Her sinyalin iki algılayıcısı vardır: kanalın kendi algılayıcısı ve CCDL ile gelen karşı algılayıcı.

**Tablo S-1. Sinyal sınırları**

| Sinyal | Birim | En küçük | En büyük | Bir çevrimde en büyük değişim | İki algılayıcı arasındaki tolerans | İki algılayıcı da iyiyse seçilen |
|---|---|---|---|---|---|---|
| N1 | % | 0 | 130 | 3 | 3 | büyük olan |
| N2 | % | 0 | 130 | 3 | 3 | büyük olan |
| ITT | °C | -60 | 1200 | 20 | 40 | büyük olan |
| PS3 | kPa | 10 | 2500 | 100 | 50 | küçük olan |
| TLA | derece | -2 | 82 | 10 | 3 | küçük olan |

| No | Gereksinim | Tür | T | İz | D | Gerekçe |
|---|---|---|---|---|---|---|
| HLR-SIG-001 | Yazılım her çevrimde beş sinyalin her biri için iki algılayıcının örneğini denetleyecek ve kontrolün kullanacağı tek bir değer seçecektir. | Functional | H | SYS-11 | Test | |
| HLR-SIG-002 | OS'in geçersiz işaretlediği, sayı olmayan (NaN) ya da Tablo S-1'deki en küçük – en büyük aralığının dışındaki örnek hatalı sayılacaktır. Aralığın uçları geçerlidir. | Functional, Safety | H | SYS-11, SYS-12 | Test | |
| HLR-SIG-003 | OFF dışındaki modlarda, algılayıcının son iyi örneğinden Tablo S-1'deki en büyük değişimden fazla farklı olan örnek hatalı sayılacaktır. | Functional, Safety | H | SYS-11 | Test | |
| HLR-SIG-004 | Bir algılayıcı, art arda 5 çevrim (50 ms) hatalı örnek verdiğinde arızalı sayılacaktır. Aralıklı hatada arıza, hatalı çevrimlerin payı uzun süre 1/21'i aşarsa kesinleşecek, 1/21'in altında kalırsa kesinleşmeyecektir. | Functional, Safety | H | SYS-11, SYS-12 | Test | |
| HLR-SIG-005 | Arızalı sayılan algılayıcının örnekleri motor durana kadar kullanılmayacaktır. OFF modunda art arda 100 çevrim (1 s) iyi örnek veren algılayıcı yeniden sağlam sayılacaktır. | Functional, Safety | E | SYS-11 | Test | Tek arızalı algılayıcı sabit bir değerde takılı kalabilir. Motor hızı o değerden geçerken 1 s uyuşma, arızalı algılayıcıyı sağlam gösterirdi; prototipte bu durum motoru durdurdu. |
| HLR-SIG-006 | Bir sinyalin iki algılayıcısı da arızalıyken iki örnek de iyi aralıkta ve birbirinden en çok Tablo S-1'deki tolerans kadar farklıysa ve bu art arda 100 çevrim (1 s) sürerse iki algılayıcı da yeniden sağlam sayılacaktır. | Functional, Safety | H | SYS-22 | Test | |
| HLR-SIG-007 | İki algılayıcının örneği de kullanılabilirse Tablo S-1'in son sütunundaki değer seçilecektir. | Functional, Safety | E | SYS-03, SYS-23 | Test | Seçim yönü, algılayıcılar ayrıştığında itkiyi artırmayan yöndür. |
| HLR-SIG-008 | Yalnızca bir algılayıcının örneği kullanılabilirse o örnek seçilecektir. | Functional, Safety | H | SYS-11 | Test | |
| HLR-SIG-009 | Hiçbir örnek kullanılamıyorsa son seçilen değer korunacaktır. | Functional, Safety | H | SYS-11 | Test | |
| HLR-SIG-010 | İki algılayıcısı da arızalı olan sinyal kaybolmuş sayılacaktır. PS3, iki algılayıcısının uyuşmazlığı bildirildiği sürece de (HLR-SIG-011) kaybolmuş sayılacaktır. | Functional, Safety | H | SYS-12, SYS-13, SYS-14, SYS-15, SYS-23 | Test | |
| HLR-SIG-011 | Kullanılabilir iki örnek arasındaki fark art arda 5 çevrim (50 ms) Tablo S-1'deki toleransı aşarsa uyuşmazlık bildirilecek, art arda 100 çevrim (1 s) toleransın içinde kalırsa bildirim kalkacaktır. | Functional | H | SYS-19 | Test | |
| HLR-SIG-012 | Açılıştan sonra bütün algılayıcılar, art arda 100 çevrim (1 s) iyi örnek verene kadar arızalı sayılacaktır. | Functional, Safety | H | SYS-20 | Test | |
| HLR-SIG-013 | HLR-SIG-005, 006, 011 ve 012'deki 100 çevrimlik (1 s) süre dolmadan araya giren her hatalı çevrim, kalan süreyi 20 çevrim (0,2 s) uzatacak, kalan süre 100 çevrimi (1 s) aşmayacaktır. HLR-SIG-011'de hatalı çevrim, farkın toleransı aştığı çevrimdir. | Functional | E | SYS-20, SYS-22 | Test | Arıza ve iyileşme aynı sayaçla izlenir. Tek bozuk çevrimin süreyi baştan başlatması için ayrı bir karar gerekirdi, kazancı yoktur. |

"İyi örnek", hatalı sayılmayan örnektir. "Kullanılabilir örnek", sağlam bir algılayıcının iyi örneğidir.

## 4. Aşırı devir koruması (OSP)

| No | Gereksinim | Tür | T | İz | D | Gerekçe |
|---|---|---|---|---|---|---|
| HLR-OSP-001 | N1 %107'nin ya da N2 %106'nın üzerinde art arda 3 çevrim (30 ms) kaldığında yazılım aynı çevrimde aşırı devir bobininin enerjilenmesini isteyecektir. | Functional, Safety | H | SYS-09 | Test | |
| HLR-OSP-002 | Bir mil, kullanılabilir bütün hız algılayıcıları sınırın üzerindeyse sınırın üzerinde sayılacaktır. OS'in geçerli işaretlediği ve en az %20 okuyan algılayıcı kullanılabilir. Kullanılabilir algılayıcı yoksa mil sınırın üzerinde sayılmayacaktır. | Functional, Safety | H | SYS-09, SYS-11 | Test | |
| HLR-OSP-003 | Koruma ham hız örnekleriyle çalışacak; sinyal seçiminin sonucundan, motor kontrolünün hangi kanalda olduğundan ve kanalın sağlığından etkilenmeyecektir. | Safety, Constraint | H | SYS-09 | Test | |
| HLR-OSP-004 | OFF ve TEST dışındaki bir modda oluşan aşırı devir isteği, hız düşse bile OFF moduna kadar sürecektir. | Functional, Safety | H | SYS-09, SYS-18 | Test | |
| HLR-OSP-005 | TEST modunda koruma, gerçek örnekler yerine her mil için sınırın %1 üzerindeki sanal örneklerle çalıştırılacaktır. | Functional, Safety | H | SYS-10 | Test | |
| HLR-OSP-006 | Koruma sınaması, bobin akımı sınamadan hemen önceki OFF çevriminde yok ve sınama sırasında iki milin de 3 çevrimdir (30 ms) sınırın üzerinde olduğu saptanmışken var ise başarılı sayılacaktır. | Functional, Safety | H | SYS-10 | Test | |

## 5. Motor modu (MOD)

**Tablo M-1. Modlar ve komutlar**

| Mod | Anlamı | Yakıt kesme valfi | Ateşleme | Starter |
|---|---|---|---|---|
| OFF | Motor kapalı | kapalı | kapalı | kapalı |
| TEST | Aşırı devir korumasının sınanması | kapalı | kapalı | kapalı |
| CRANK | Starter motoru döndürür | kapalı | kapalı | açık |
| LIGHT | Yakıt verildi, alev bekleniyor | açık | açık | açık |
| ACCEL | Rölantiye hızlanma | açık | açık | açık |
| RUN | İtki kontrolü | açık | kapalı | kapalı |
| ABORT | Koruma motoru durdurdu | kapalı | kapalı | kapalı |

Bu bölümün mod geçişleri, karşı kanalı izlemeyen kanal içindir. İzleyen yedek kanalın modu HLR-CHN-008 ile belirlenir ve kontroldeki kanalın modunu bir çevrim geriden izler.

Aynı çevrimde birden çok koşul gerçekleşirse öncelik sırası: HLR-MOD-002, 011, 010, 014, 008, ardından mod geçişi (003 – 007, 009), en son süre aşımı.

| No | Gereksinim | Tür | T | İz | D | Gerekçe |
|---|---|---|---|---|---|---|
| HLR-MOD-001 | Yazılım, kontroldeyken motorun moduna göre Tablo M-1'deki komutları verecektir. | Functional, Safety | H | SYS-06 | Test | |
| HLR-MOD-002 | Ana anahtar kapalıyken mod, önceki mod ne olursa olsun aynı çevrimde OFF olacaktır. | Functional, Safety | H | SYS-08 | Test | |
| HLR-MOD-003 | OFF modunda ana anahtar açık, kanal kontrolde, ITT kaybolmamış ve en çok 250 °C, N2 de en çok %50 ise mod TEST olacak ve önceki durdurma nedeni silinecektir. | Functional | H | SYS-06, SYS-10 | Test | |
| HLR-MOD-004 | TEST modu 0,5 s (50 çevrim) sürecektir. Sonunda bu kanalın koruma sınaması başarılıysa mod CRANK, değilse ABORT (neden 1, sınama başarısız) olacaktır. | Functional, Safety | H | SYS-10 | Test | |
| HLR-MOD-005 | CRANK modunda N2 en az %20 olduğunda mod LIGHT olacaktır. Bu 20 s (2000 çevrim) içinde olmazsa mod ABORT (neden 2, dönmedi) olacaktır. | Functional | H | SYS-06, SYS-07 | Test | |
| HLR-MOD-006 | LIGHT modunda ITT, yakıtın açıldığı andaki değerinden en az 50 °C yükseldiğinde mod ACCEL olacaktır. Bu 10 s (1000 çevrim) içinde olmazsa mod ABORT (neden 3, alev yok) olacaktır. | Functional, Safety | H | SYS-06, SYS-07 | Test | |
| HLR-MOD-007 | ACCEL modunda N2 en az %58 olduğunda mod RUN olacaktır. Bu 60 s (6000 çevrim) içinde olmazsa mod ABORT (neden 4, asılı kaldı) olacaktır. | Functional, Safety | H | SYS-06, SYS-07 | Test | |
| HLR-MOD-008 | TEST, CRANK, LIGHT ve ACCEL modlarında ITT 600 °C'yi aşarsa ya da kaybolursa mod ABORT (neden 5, sıcak çalıştırma) olacaktır. | Functional, Safety | H | SYS-03, SYS-07 | Test | |
| HLR-MOD-009 | RUN modunda N2 %50'nin altına düşerse mod ABORT (neden 8, alev söndü) olacaktır. | Functional, Safety | H | SYS-17 | Test | |
| HLR-MOD-010 | OFF, TEST ve ABORT dışındaki modlarda bu kanalın aşırı devir isteği varsa mod ABORT (neden 7, aşırı devir) olacaktır. | Functional, Safety | H | SYS-09, SYS-17 | Test | |
| HLR-MOD-011 | OFF ve ABORT dışındaki modlarda kanalın sağlığı FAILED ise kanalın modu ABORT (neden 6, kontrol yok) olacaktır. | Functional, Safety | H | SYS-12, SYS-17, SYS-18 | Test | |
| HLR-MOD-012 | ABORT modundan yalnızca ana anahtarın kapatılmasıyla ya da kontroldeki kanalın modunu izleyerek (HLR-CHN-008) çıkılacaktır. | Functional, Safety | H | SYS-18 | Test | |
| HLR-MOD-013 | RUN modundaki motor, HLR-MOD-002, 009, 010, 011 ve 014 dışında hiçbir nedenle durdurulmayacaktır. | Safety, Constraint | H | SYS-17 | Test | |
| HLR-MOD-014 | Tanımlı yedi değerden biri olmayan mod, ABORT (neden 9, mod bozuk) ile değiştirilecektir. | Safety | H | SYS-17 | Test | |
| HLR-MOD-015 | Son durdurmanın nedeni bir sonraki çalıştırmaya kadar saklanacaktır. | Functional | H | SYS-19 | Test | |

## 6. Yakıt kontrolü (FUE)

**Tablo F-1. ACCEL modunda yakıt debisi**

| N2 (%) | 20 | 40 | 58 |
|---|---|---|---|
| Yakıt (kg/h) | 45 | 65 | 95 |

**Tablo F-2. N1 isteği**

| TLA (derece) | 0 | 20 | 40 | 60 | 78 |
|---|---|---|---|---|---|
| N1 (%) | 28 | 50 | 72 | 88 | 100 |

**Tablo F-3. RUN modunda en büyük yakıt / PS3 oranı**

| N2 (%) | 50 | 70 | 90 | 100 |
|---|---|---|---|---|
| Oran (kg/h / kPa) | 0,34 | 0,40 | 0,40 | 0,36 |

Tablolarda noktalar arasında doğrusal enterpolasyon yapılır, tablonun dışında en yakın uç değer kullanılır.

Bu bölüm kontroldeki kanal içindir. Yedek kanalın yakıt komutu HLR-CHN-014 ile belirlenir.

| No | Gereksinim | Tür | T | İz | D | Gerekçe |
|---|---|---|---|---|---|---|
| HLR-FUE-001 | OFF, TEST, CRANK ve ABORT modlarında yakıt komutu 0 kg/h olacaktır. | Functional, Safety | H | SYS-08, SYS-18 | Test | |
| HLR-FUE-002 | LIGHT modunda yakıt komutu 40 kg/h olacaktır. | Functional | H | SYS-06 | Test | |
| HLR-FUE-003 | ACCEL modunda yakıt komutu N2'ye göre Tablo F-1'den alınacaktır. | Functional | H | SYS-06, SYS-07 | Test | |
| HLR-FUE-004 | RUN modunda N1 isteği gaz kolu açısına göre Tablo F-2'den alınacaktır. | Functional | H | SYS-01 | Test | |
| HLR-FUE-005 | RUN modunda, hiçbir sınır devrede değilken, N1 kararlı durumda isteğin ±%0,5 N1 yakınında olacaktır. Bu, ASM-15'teki algılayıcı gürültüsü altında da geçerlidir. | Performance | H | SYS-01 | Test | |
| HLR-FUE-006 | Rölantideyken kol 0,5 s içinde 78 dereceye itildiğinde N1 en geç 5 s sonra %98'e ulaşacak, isteği en çok %1 N1 aşacaktır. | Performance | H | SYS-02 | Test | |
| HLR-FUE-007 | RUN modunda N2, kararlı durumda %101'i, geçişlerde %102'yi aşmayacaktır. | Performance, Safety | H | SYS-03 | Test | |
| HLR-FUE-008 | RUN modunda ITT, kararlı durumda 860 °C'yi, geçişlerde 885 °C'yi aşmayacaktır. | Performance, Safety | H | SYS-03 | Test | |
| HLR-FUE-009 | RUN modunda yakıt komutu, N2'ye göre Tablo F-3'ten alınan oran ile PS3'ün çarpımını aşmayacaktır. | Functional, Safety | H | SYS-04 | Test | |
| HLR-FUE-010 | RUN modunda yakıt komutu 0,10 kg/h / kPa ile PS3'ün çarpımından küçük olmayacaktır. | Functional, Safety | H | SYS-04 | Test | |
| HLR-FUE-011 | RUN modunda yakıt komutu 50 – 600 kg/h aralığında kalacaktır. Bu gereksinim HLR-FUE-009, 010, 014 ve 016'dan önceliklidir. | Functional, Safety | H | SYS-05 | Test | |
| HLR-FUE-012 | Bir sınır devredeyken diğer kontrol hedeflerinin hatası birikmeyecektir: N1 düşmüyorken N1 isteği ölçülen N1'in altına indiği çevrimde yakıt komutu azalacaktır. | Functional, Safety | E | SYS-02, SYS-03 | Test | Biriken hata, sınırdan çıkışta itkiyi istek dışı yüksek tutardı. |
| HLR-FUE-013 | RUN modunda ITT kaybolmuşsa N1 isteği %85 ile sınırlanacak ve ITT sınırı kullanılmayacaktır. | Functional, Safety | H | SYS-13 | Test | |
| HLR-FUE-014 | RUN modunda PS3 kaybolmuşsa HLR-FUE-009 ve 010 uygulanmayacak, yakıt komutu N1 ve N2 düşmüyorken bir çevrimde en çok 1 kg/h artacaktır. | Functional, Safety | H | SYS-14 | Test | |
| HLR-FUE-015 | RUN modunda TLA kaybolmuşsa N1 isteği %28 olacaktır. | Functional, Safety | H | SYS-15 | Test | |
| HLR-FUE-016 | RUN modunda N1 %25'in ya da N2 %56'nın altındayken ve hızlar yükselmiyorken yakıt komutu; N1 isteği, N2 sınırı ve ITT sınırı ne isterse istesin, her çevrimde artırılacaktır. HLR-FUE-009, 011 ve 014 bu gereksinimden önceliklidir. | Functional, Safety | H | SYS-23 | Test | Aralığının içinde yüksek okuyan tek bir N1, N2 ya da ITT algılayıcısı, yakıtı alev sönene kadar azaltırdı. |
| HLR-FUE-017 | RUN modunda tek bir algılayıcı aralığının içinde takılı kaldığında ya da kaydığında motor RUN modunda kalacak ve N1, isteği en çok %2 aşacaktır. | Performance, Safety | H | SYS-23 | Test | |
| HLR-FUE-018 | Kol 78 dereceden 0,5 s içinde rölantiye çekildiğinde N1, isteğin en çok %1 N1 altına inecektir. | Performance | E | SYS-01, SYS-17 | Test | SYS-01 yalnızca kararlı durumu kapsar. Yavaşlamada çok düşen N1, motoru alev sönmesine yaklaştırır. |

## 7. Kanal kontrolü (CHN)

**Tablo C-1. Kanal sağlığı**

| Sağlık | Koşul |
|---|---|
| FAILED | Platform sağlam değil ya da N1 kaybolmuş ya da N2 kaybolmuş |
| VALVE_FAULT | FAILED değil ve yakıt valfi arızası var |
| DEGRADED | Yukarıdakiler değil ve kanalın kendi algılayıcılarından biri arızalı |
| GOOD | Diğer bütün durumlar |

Sağlık sıralaması iyiden kötüye GOOD, DEGRADED, VALVE_FAULT, FAILED'dır. Yakıt valfi arızası algılayıcı arızasından kötüdür: eksik örnek karşı kanaldan alınabilir, ama sürülemeyen valfte yakıt son değerinde kalır (PR-039).

*CCDL sağlam*: bu kanalın aldığı veri geçerlidir ve karşı kanal da bu kanalın verisini aldığını bildirmektedir. Hat tek yönde bile kopsa iki kanal da CCDL'i sağlam saymaz.

HLR-CHN-002 diğerlerinden önceliklidir.

| No | Gereksinim | Tür | T | İz | D | Gerekçe |
|---|---|---|---|---|---|---|
| HLR-CHN-001 | Yazılım her çevrimde kanalın sağlığını Tablo C-1'e göre belirleyecektir. | Functional, Safety | H | SYS-11, SYS-12, SYS-16 | Test | |
| HLR-CHN-002 | Sağlığı FAILED olan kanal kontrolde olmayacaktır. | Functional, Safety | H | SYS-12, SYS-16 | Test | |
| HLR-CHN-003 | CCDL sağlamken iki kanalın bir önceki çevrimdeki sağlığı farklıysa sağlığı iyi olan kanal kontrolde olacaktır. | Functional, Safety | H | SYS-11, SYS-16 | Test | |
| HLR-CHN-004 | CCDL sağlamken iki kanalın sağlığı aynıysa kontroldeki kanal kontrolde kalacaktır. | Functional, Safety | E | SYS-16 | Test | Aynı arızayı gören iki kanal arasında kontrolün sürekli gidip gelmesini önler (CFM56-5C olayı). |
| HLR-CHN-005 | CCDL sağlamken sağlıkları aynı olan kanalların ikisi de ya da hiçbiri kontrolde değilse A kanalı kontrole geçecek, B kanalı bırakacaktır. | Functional, Safety | H | SYS-16 | Test | |
| HLR-CHN-006 | Karşı kanalın kontrolde olup olmadığı CCDL sağlamken CCDL verisinden, değilken kablolu bitten okunacaktır. | Functional, Safety | H | SYS-11, SYS-16 | Test | |
| HLR-CHN-007 | CCDL sağlamken iki kanal aynı çevrimde kontrolde olmayacaktır. CCDL'in arızası ne olursa olsun ikisinin birden kontrolde olması 3 çevrimi (30 ms) aşmayacaktır. Kanallardan biri sürekli FAILED dışındaysa hiçbirinin kontrolde olmaması 2 çevrimi (20 ms) aşmayacaktır. | Performance, Safety | H | SYS-16 | Test | |
| HLR-CHN-008 | Yedek kanal, sağlığı FAILED değilse, CCDL verisi geçerliyse ve karşı kanal kontroldeyse karşı kanalın modunu ve durdurma nedenini kendi değerleri olarak alacaktır. | Functional, Safety | H | SYS-11, SYS-16 | Test | |
| HLR-CHN-009 | Yedek kanal, HLR-CHN-008'in koşulları sağlanmıyorsa modunu kendi girdileriyle sürdürecektir. | Functional, Safety | E | SYS-11, SYS-18 | Test | Kontrolde olmayan karşı kanalın modu motorun durumunu göstermez; yeniden başlayan kanal OFF bildirir. |
| HLR-CHN-010 | Kontrol diğer kanala geçtiğinde N1 en çok %1 değişecektir. | Performance, Safety | H | SYS-11 | Test | |
| HLR-CHN-011 | Yakıt valfi arızası, görüldüğü çevrimden OFF moduna kadar saklanacaktır. | Functional, Safety | E | SYS-11 | Test | Valf arızası yalnızca kontroldeki kanalda görülür. Saklanmazsa kanal yedeğe geçince sağlam görünür ve kontrol sürekli gidip gelir. |
| HLR-CHN-012 | Bir çalıştırma aşamasında kontrolü devralan kanalda o aşamanın süresi baştan başlayacaktır. | Functional | E | SYS-07 | Test | Geçen sürenin aktarılması ek veri ve ek doğrulama gerektirir. Aşama en çok bir kat uzar, ITT koruması devrededir. |
| HLR-CHN-013 | CCDL sağlam değilken A kanalı kontroldeyse kontrolde kalacak, değilse karşı kanal kontrolde olmadığında kontrole geçecektir. B kanalı yalnızca karşı kanal kontrolde değilken kontrolde olacaktır. | Functional, Safety | H | SYS-11, SYS-16 | Test | |
| HLR-CHN-014 | Yedek kanalın yakıt komutu, CCDL verisi geçerliyse ve karşı kanal kontroldeyse karşı kanalın yakıt komutu, değilse kendi son değeri olacaktır. Alınan değer 0 – 600 kg/h aralığına sınırlanacak, sayı olmayan (NaN) değer 0 kg/h sayılacaktır. | Functional, Safety | E | SYS-11, SYS-16 | Test | Yeniden başlayan bir kanalın 0 kg/h yakıtı, kontrole geçmek üzere olan diğer kanala aktarılmamalıdır. Anlamsız bir değer, kontrol devrinde valfe gitmemelidir. |

## 8. Durum ve çıktılar (STA)

**Tablo D-1. Arıza sözcüğü**

| Bit | Anlamı |
|---|---|
| 0 – 9 | Algılayıcı arızalı. Bit = 2 × sinyal + algılayıcı. Sinyal: 0 N1, 1 N2, 2 ITT, 3 PS3, 4 TLA. Algılayıcı: 0 kendi, 1 karşı |
| 10 – 14 | Sinyal kaybolmuş. Bit = 10 + sinyal |
| 15 – 19 | İki algılayıcı uyuşmuyor. Bit = 15 + sinyal |
| 20 | Bu kanalın aşırı devir koruması, motor TEST'ten sonraki bir moddayken, başarıyla sınanmamış |
| 21 | CCDL verisi geçersiz |
| 22 | Platform sağlam değil |
| 23 | Yakıt valfi arızalı |

| No | Gereksinim | Tür | T | İz | D | Gerekçe |
|---|---|---|---|---|---|---|
| HLR-STA-001 | Yazılım her çevrimde arızaları Tablo D-1'e göre bildirecektir. Kullanılmayan bitler 0 olacaktır. | Functional, Interface | H | SYS-10, SYS-19 | Test | |
| HLR-STA-002 | Kanal kontrolde değilken yakıt kesme valfi, ateşleme ve starter komutları kapalı, yakıt debisi komutu 0 olacaktır. | Functional, Safety | H | SYS-16 | Test | |
| HLR-STA-003 | Aşırı devir bobini komutu, kanal kontrolde olsun olmasın verilecektir. | Functional, Safety | H | SYS-09 | Test | |
| HLR-STA-004 | Yazılım her çevrimde kanalın sağlığını, modunu, durdurma nedenini, yakıt komutunu, kontrolde olup olmadığını ve karşı kanaldan geçerli veri alıp almadığını karşı kanala gönderecektir. | Interface | H | SYS-16 | Test | |
| HLR-STA-005 | Yazılım her çevrimde son otomatik durdurmanın nedenini bildirecektir. | Interface | H | SYS-19 | Test | |
