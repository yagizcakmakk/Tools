# DTF-1 EEC Uygulama Yazılımı: Problem Raporları

| Doküman no | Sürüm | Tarih | DO-178C | Kontrol kategorisi |
|---|---|---|---|---|
| DTF1-PR | 1.6 | 2026-12-30 | 11.17 | CC2 |

| Hazırlayan | Bağımsız gözden geçirme | Onay |
|---|---|---|
| Claude (yapay zekâ) | Yapılmadı (açık) | Yapılmadı (açık) |

Raporun alanları ve sınıfları DTF1-SCMP bölüm 5'tedir. Prototipte bulunan 11 sorun taban çizgilerinden önce olduğu için burada değil, DTF1-SDD bölüm 7'dedir. "Bulan", sorunu ortaya çıkaran etkinliktir; hangi doğrulama adımının işe yaradığını gösterir.

## 1. Özet

| No | Sorun | Sınıf | Bulan | Durum |
|---|---|---|---|---|
| PR-001 | Kod, LLR ve tasarım dokümanı tamamlanmadan yazıldı | Process | Süreç denetimi (KG-4) | Kapalı |
| PR-002 | Aralığında donan ya da kayan tek algılayıcı motoru söndürüyor | Significant | Rastgele arıza taraması | Kapalı |
| PR-003 | Donan PS3 algılayıcısı hızlanmayı engelliyor, kayan PS3 itkiyi düşürüyor | Significant | Arıza taraması | Kapalı |
| PR-004 | Algılayıcı gürültüsü kalkış itkisini düşürüyor | Functional | Modele gürültü eklenmesi | Kapalı |
| PR-005 | SYS-09, çalıştırma sırasında karşılanamayan bir şey söylüyor | Life-cycle data | Arıza taraması | Kapalı |
| PR-006 | TC-HLR-021 yanlış nedenle geçiyor | Life-cycle data | Yalnızca HLR testleriyle MC/DC | Kapalı |
| PR-007 | TC-LOOP-018 asılı kalan çalıştırmayı üretmiyor | Life-cycle data | Test sonucunun incelenmesi | Kapalı |
| PR-008 | TC-LOOP-026'nın girdileri derleyiciye bağlı | Life-cycle data | İki derleyicinin çıktısının karşılaştırılması | Kapalı |
| PR-009 | `modeUpdate` karmaşıklık sınırını aşıyor | Process | `tools/verify.py metrics` | Kapalı |
| PR-010 | Nesne kodunda tek yönlü kalan dallanmalar | Life-cycle data | Nesne kodu analizi | Kapalı |
| PR-011 | Koruma sınaması bozuk bir karşılaştırmayı görmüyor | Significant | Hata ekme | Kapalı |
| PR-012 | Testlerin görmediği hatalar | Life-cycle data | Hata ekme | Kapalı |
| PR-013 | ASM-06 valfin kapanma süresini söylemiyor | Life-cycle data | SDD yazılırken süre bütçesi | Kapalı |
| PR-014 | N2 ve ITT için HLR, sistem gereksiniminden gevşek | Functional | KL-2 gözden geçirmesi | Kapalı |
| PR-015 | Sistem gereksinimi ve HLR metinlerinde belirsizlik ve çelişki | Life-cycle data | KL-2 ve KL-4 gözden geçirmesi | Kapalı |
| PR-016 | Yedek kanal eski durdurma nedenini bildiriyor | Functional | KL-4 gözden geçirmesi | Kapalı |
| PR-017 | Kodda, testlerde ve SVCP'de küçük iz ve metin hataları | Life-cycle data | `tools/trace.py`, KL-5 gözden geçirmesi | Kapalı |
| PR-018 | Bağımsız doğrulama ve kalite denetimi yok | Process | Süreç denetimi (KG-2) | **Açık** |
| PR-019 | Yazılım gerçek EEC kartında çalıştırılmadı | Process | Süreç denetimi (KG-2) | **Açık** |
| PR-020 | Araçlar nitelendirilmedi | Process | Süreç denetimi (KG-2) | **Açık** |
| PR-021 | Sistem güvenlik değerlendirmesi yapılmadı | Process | KL-2 gözden geçirmesi | **Açık** |
| PR-022 | Arşivin ikinci kopyası ve arşivlenmiş araçlar yok, derleyici hatalarının incelemesi eksik | Process | Süreç denetimi (KG-2) | **Açık** |
| PR-023 | İşlemeler problem raporu numarası taşımıyor | Process | Süreç denetimi (KG-2) | Kapalı |
| PR-024 | Planlarda ve standartlarda eksikler | Life-cycle data | KL-1 gözden geçirmesi | Kapalı |
| PR-025 | Varsayımlar girdi ve çıktı gecikmesini söylemiyor | Life-cycle data | DTF1-SVR'nin süre bütçesi | Kapalı |
| PR-026 | Test modeli karşı kanalın algılayıcılarını gecikmesiz veriyor | Life-cycle data | DTF1-SVR'nin süre bütçesi | Kapalı |
| PR-027 | Gereksinimler iyileşme süresini, yedek kanalın sınamasını ve bir önceliği tam söylemiyor | Life-cycle data | KL-2 ve KL-3, ikinci tur | Kapalı |
| PR-028 | Dört HLR birden çok davranış içeriyor, küçük standart aykırılıkları | Life-cycle data | Süreç denetimi (KG-3) | Kapalı |
| PR-029 | Taban çizgileri gözden geçirme kayıtlarından önce alındı | Process | Süreç denetimi (KG-4) | Kapalı |
| PR-030 | Gaz kolunun sonuna kuvvetle itilmesi iki motorun itkisini birden düşürebilir | Significant | Araştırma: Eclipse 500 olayı | Kapalı |
| PR-031 | DTF1-SVR ve DTF1-SDD'de eski bir ölçüm kaldı | Life-cycle data | KL-6 gözden geçirmesi | Kapalı |
| PR-032 | Doğrulama betiği Git deposu dışındaki bir kopyada duruyor | Life-cycle data | Teslim paketinin denenmesi | Kapalı |
| PR-033 | Taban çizgisi adayında DTF1-TRACE'in bir sayısı eski | Life-cycle data | Geri alma denemesi | Kapalı |
| PR-034 | N2 %45 çevresinde asılı kalan çalıştırmada starter sürekli açılıp kapanıyor | Functional | BL-1.0'ın yeniden okunması | Kapalı |
| PR-035 | Örnekte bulunmayan motor kontrol işlevleri yazılı değil | Life-cycle data | BL-1.0'ın yeniden okunması | Kapalı |
| PR-036 | Kapatılıp hemen yeniden açılan motor tutuşuyor, ama 10 s sonra durduruluyor | Functional | BL-1.1'in yeniden okunması (REV-14) | Kapalı |
| PR-037 | Kampanya, sağlam motorda pilotun kullanımını denemiyor | Life-cycle data | PR-036'nın nedeninin incelenmesi (REV-16) | Kapalı |
| PR-038 | Uçuşta yeniden çalıştırmayı engelleyen algılayıcı arızası işletme kısıtlarında yok | Life-cycle data | Arıza ile rastgele kullanımın birlikte denenmesi (REV-17) | Kapalı |
| PR-039 | Bir kanalda algılayıcı, sonra diğerinde yakıt valfi arızası olunca itki gaz koluna yanıt vermiyor | Significant | İki arızanın birlikte denenmesi (REV-18) | Kapalı |
| PR-040 | Bu dokümandaki sınıf sayıları PR-036'dan beri eski | Life-cycle data | PR-039'un yazılması | Kapalı |
| PR-041 | Takılı N1 algılayıcısından sonra diğerinin kaybı itkiyi yükseltiyor, sınırlarda yazılı değil | Life-cycle data | İki arızalı koşularda motor sınırlarının incelenmesi | Kapalı |

| Sınıf | Toplam | Açık |
|---|---|---|
| Significant | 5 | 0 |
| Functional | 5 | 0 |
| Process | 9 | 5 |
| Life-cycle data | 22 | 0 |

## 2. Raporlar

### PR-001 Kod, LLR ve tasarım dokümanı tamamlanmadan yazıldı

- **Etkilenen veri:** Bütün kaynak kod (713ce5b), DTF1-SDD (e031930).
- **Belirti:** DTF1-SDP 3.2'ye göre kodlama, modülün LLR'leri taban çizgisine alındıktan sonra başlar. LLR'ler, düzenlenmiş kod ve testler aynı işlemede depoya girdi. SDD ve SVCP koddan sonra yazıldı.
- **Neden:** Kod, planlardan önce yazılan prototipten (73316ed) taşındı ve LLR'lerle birlikte düzenlendi.
- **Çözüm:** Sıra geriye dönük düzeltilemez. SDD ve SVCP bittikten sonra bütün LLR'ler, kod ve testler DTF1-SVP Ek A'daki listelerle baştan gözden geçirildi.
- **Doğrulama:** DTF1-REV; bütün doğrulama son sürümle yeniden koşuldu. Sapma DTF1-SAS'ta açıklanır.

### PR-002 Aralığında donan ya da kayan tek algılayıcı motoru söndürüyor

- **Etkilenen veri:** DTF1-SYS, DTF1-SRD (bab8e57), DTF1-LLR-FUEL ve `fuel_control.c` (713ce5b).
- **Belirti:** 3000 rastgele arızanın 49'unda motor durdu. Donan N1 algılayıcısında 200 koşunun 101'i, yukarı kayan N1'de ve yukarı kayan ITT'de 200'ünün hepsi, aşağı kayan N1'de 74'ü alev sönmesiyle bitti.
- **Neden:** İki algılayıcıdan büyük olan seçilir (HLR-SIG-007). Yüksek okuyan algılayıcı, kontrolün yakıtı alev sönene kadar azaltmasına yol açıyordu. Gereksinimler yalnızca saptanabilen arızayı ele alıyordu.
- **Çözüm (e439a9b):** SYS-23 eklendi. HLR-FUE-016 ve 017, LLR-FUEL-015: N1 %25'in ya da N2 %56'nın altına inince yakıt artırılır.
- **Doğrulama:** TC-HLR-049, TC-LOOP-027; 3000 koşuluk arıza kampanyasında motor hiç durmadı (`reports/campaign.txt`).

### PR-003 Donan PS3 algılayıcısı hızlanmayı engelliyor, kayan PS3 itkiyi düşürüyor

- **Etkilenen veri:** DTF1-SYS, DTF1-SRD (bab8e57), DTF1-LLR-SIGNAL, DTF1-LLR-FUEL, `signal_select.c`, `fuel_control.c` (713ce5b).
- **Belirti:** Rölanti değerinde donan bir PS3 algılayıcısında N1 istekten %44'e kadar aşağıda kaldı. Aşağı kayan algılayıcı motoru yavaşlattı. İki PS3 algılayıcısı da kaybolunca itki artırılamıyordu.
- **Neden:** İki PS3 algılayıcısından küçük olan seçilir ve yakıtın üst sınırı onunla hesaplanır. PS3 kaybında yakıtın artması yasaktı.
- **Çözüm (e439a9b):** Uyuşmayan PS3 kaybolmuş sayılır (HLR-SIG-010, LLR-SIGNAL-009). Kayıpta artış yasaklanmaz, çevrim başına 1 kg/h ile sınırlanır (HLR-FUE-014, LLR-FUEL-011). SYS-14 değişti.
- **Doğrulama:** TC-HLR-012, TC-HLR-038, TC-LOOP-014, TC-LOOP-028.

### PR-004 Algılayıcı gürültüsü kalkış itkisini düşürüyor

- **Etkilenen veri:** DTF1-SYS, DTF1-LLR-FUEL, `fuel_control.c`, `test/engine_model.c` (713ce5b).
- **Belirti:** Motor modeline gürültü eklenince kalkışta N1 %100 yerine %97,7'de kaldı.
- **Neden:** N1, N2 ve ITT döngüleri kendi sönüm terimleriyle birlikte yarışıyordu. Gürültü altında en küçüğü seçmek ortalamayı sürekli aşağı çeker. Model gürültüsüz olduğu için testler bunu göstermiyordu.
- **Çözüm (e439a9b):** Yalnızca hatalar karşılaştırılır, ortak sönüm sonra eklenir (LLR-FUEL-008, 009). ASM-15 gürültünün büyüklüğünü tanımlar, HLR-FUE-005 gürültü altında da geçerlidir.
- **Doğrulama:** TC-LOOP-002, TC-LOOP-003, TC-LOOP-029. En büyük kararlı hata %0,06, iki kat gürültüde %0,12 N1.

### PR-005 SYS-09, çalıştırma sırasında karşılanamayan bir şey söylüyor

- **Etkilenen veri:** DTF1-SYS (bab8e57).
- **Belirti:** Metne göre tek yanlış yüksek hız algılayıcısı motoru hiçbir zaman durdurmamalıydı. Gerçek hız %20'nin altındayken doğru algılayıcı oylamaya katılmaz (HLR-OSP-002) ve yanlış olan çalıştırmayı keser.
- **Neden:** %20 eşiği, kablosu kopan algılayıcının korumayı engellememesi için gereklidir. İki istek bu bölgede birlikte sağlanamaz.
- **Çözüm (e439a9b):** Metin "çalışan motoru durdurmayacak" oldu. Sınır DTF1-SDD 8.2, madde 6'dadır.
- **Doğrulama:** Gözden geçirme; 3000 çalıştırma koşusunda bu durumların hepsi güvenli vazgeçme ile bitti (`reports/campaign.txt`).

### PR-006 TC-HLR-021 yanlış nedenle geçiyor

- **Etkilenen veri:** `test/test_hlr.c` (713ce5b).
- **Belirti:** ITT kayıpken motorun çalıştırılmadığını gösteren adım geçiyordu, ama kanal o anda kontrolde değildi; mod başka bir koşul yüzünden OFF kalıyordu.
- **Neden:** Karşı kanalın sağlığı GOOD bırakılmıştı, DEGRADED olan bu kanal kontrolü bırakıyordu.
- **Çözüm (e439a9b):** Karşı kanal DEGRADED yapılır ve testte kanalın kontrolde olduğu ayrıca denetlenir.
- **Doğrulama:** Yalnızca HLR testleriyle MC/DC %100 (`reports/coverage.txt`).

### PR-007 TC-LOOP-018 asılı kalan çalıştırmayı üretmiyor

- **Etkilenen veri:** `test/test_loop.c` (713ce5b'den önceki çalışma sürümü).
- **Belirti:** Beklenen neden "asılı kaldı" yerine "dönmedi" çıktı.
- **Neden:** Motoru yavaşlatan fren baştan beri açıktı, motor ACCEL moduna hiç ulaşmıyordu.
- **Çözüm (713ce5b içinde):** Fren, ACCEL moduna girilince uygulanır. Beklenen sonuç değişmedi.
- **Doğrulama:** TC-LOOP-018 geçti.

### PR-008 TC-LOOP-026'nın girdileri derleyiciye bağlı

- **Etkilenen veri:** `test/test_loop.c` (713ce5b).
- **Belirti:** gcc ve clang ile aynı test farklı sayılar yazdı.
- **Neden:** Rastgele sayı üreten çağrılar aynı fonksiyon çağrısının parametreleriydi; C dili bunların sırasını tanımlamaz.
- **Çözüm (e439a9b):** Her sayı kendi satırında çekilir.
- **Doğrulama:** `reports/tests.txt`: iki derleyicinin çıktısı birebir aynı.

### PR-009 `modeUpdate` karmaşıklık sınırını aşıyor

- **Etkilenen veri:** `engine_mode.c` (e439a9b).
- **Belirti:** Döngüsel karmaşıklık 16, CODE-STD-32'nin sınırı 15.
- **Çözüm (0dd0488):** Modun kendi geçişleri `runMode()` fonksiyonuna ayrıldı. Davranış aynı kaldı.
- **Doğrulama:** `reports/metrics.txt`; aynı testler değişmeden geçti.

### PR-010 Nesne kodunda tek yönlü kalan dallanmalar

- **Etkilenen veri:** `test/test_app.c`, `test/test_common.c`, `fuel_control.c` (0dd0488).
- **Belirti:** Kaynakta MC/DC %100 iken nesne kodundaki 116 koşullu dallanmanın 4'ü testlerde yalnızca bir yöne gitti.
- **Neden:** İki test durumu eksikti (iki arıza aynı çevrimde; tek noktalı tablo). Ayrıca PS3'ün geçerliliği iki yerde soruluyordu; derleyicinin ürettiği ikinci dallanmanın bir yönü ulaşılamazdı.
- **Çözüm (bbb5303):** TC-APP-005 genişletildi, TC-COMMON-012 eklendi, PS3 geçerliliği tek yerde sorulur.
- **Doğrulama:** `reports/object.txt`: bütün koşullu dallanmalar iki yöne de gitti.

### PR-011 Koruma sınaması bozuk bir karşılaştırmayı görmüyor

- **Etkilenen veri:** DTF1-SRD (HLR-OSP-006), DTF1-LLR-OVERSPEED (007), `overspeed.c` (bbb5303).
- **Belirti:** N2'nin karşılaştırması bozulduğunda motor çalıştırmadaki koruma sınaması yine de geçti.
- **Neden:** Sınama, iki milden birinin istek üretmesini yeterli sayıyordu. Gizli kalan bir arıza, FC-1 için gereken "her çalıştırmada sınanmış koruma" varsayımını geçersiz kılardı (SYS-10).
- **Çözüm (4a664cb):** Sınama ancak iki mil de üç çevrimdir sınırın üzerindeyken başarılı sayılır.
- **Doğrulama:** TC-OVERSPEED-010, TC-OVERSPEED-011, TC-HLR-017, TC-HLR-018; ekilen hata artık bulunuyor (`reports/faults.txt`).

### PR-012 Testlerin görmediği hatalar

- **Etkilenen veri:** `test/` (bbb5303).
- **Belirti:** Kapsama %100 iken ekilen hataların bir bölümü hiçbir testi başarısız yapmadı.
- **Neden:** Dokuz testte girdi fazla uygundu: başlangıçta bellek 0'dı, iki değer eşitti ya da sonuç bir çevrim geç denetleniyordu.
- **Çözüm (4a664cb):** TC-SIGNAL-001, TC-APP-001, TC-APP-011, TC-OVERSPEED-002, TC-OVERSPEED-009, TC-OVERSPEED-011, TC-HLR-002, TC-HLR-013 ve TC-HLR-047 güçlendirildi, TC-HLR-050 eklendi.
- **Doğrulama:** `reports/faults.txt`: bulunmayan her hatanın davranışı değiştirmediği tek tek gösterildi.

### PR-013 ASM-06 valfin kapanma süresini söylemiyor

- **Etkilenen veri:** DTF1-SYS (bab8e57).
- **Belirti:** Yazılı varsayımla SYS-08'in 50 ms sınırı gösterilemiyordu; yalnızca sürülmeyen valfin 80 ms'de kapandığı yazılıydı.
- **Çözüm (e031930):** ASM-06'ya komutla kapanma süresi (en çok 15 ms) ve sürücülerin yalnızca kontroldeki kanalda etkin olduğu eklendi. Test modeli zaten böyle çalışıyordu.
- **Doğrulama:** Süre bütçesi DTF1-SVR'de; TC-LOOP-012 ve TC-LOOP-016.

### PR-014 N2 ve ITT için HLR, sistem gereksiniminden gevşek

- **Etkilenen veri:** DTF1-SRD (HLR-FUE-007, 008), DTF1-LLR-FUEL (008), `fuel_control.c` (4a664cb).
- **Belirti:** SYS-03 kararlı durumda N2 ≤ %101 ve ITT ≤ 860 °C ister. HLR'ler %101,2 ve 862 °C'ye izin veriyordu, kontrol de tam %101 ve 860 °C'de tutuyordu. Ölçülen değerler sınırın altındaydı, ama yalnızca gürültünün seçim yönü sayesinde.
- **Neden:** Kontrol hatası payı, sistem sınırının altına değil üstüne konmuştu.
- **Çözüm (39c9a6a):** HLR'ler sistem sınırlarıyla aynı oldu. Kontrol %100,8 ve 858 °C'de tutar (LLR-FUEL-008).
- **Doğrulama:** TC-FUEL-008, TC-FUEL-009, TC-LOOP-004 (en çok %100,78), TC-LOOP-005 (en çok 857,8 °C).

### PR-015 Sistem gereksinimi ve HLR metinlerinde belirsizlik ve çelişki

- **Etkilenen veri:** DTF1-SYS, DTF1-SRD (e031930).
- **Belirti ve çözüm (39c9a6a):**
  - SYS-06, 91 s'lik süreyi koşulsuz veriyordu; HLR-CHN-012 kanal değişiminde aşama süresini baştan başlatır. En çok 60 s'lik uzama SYS-06'ya yazıldı.
  - SYS-01 her durumda ±%1 istiyordu; sınırların öncelikli olduğu yazıldı.
  - SYS-04 ve SYS-05'in çalıştırma aşamasında da geçerli olup olmadığı belirsizdi; "çalışan motor" tanımlandı.
  - Sınır tablosunda N1'in kararlı sınırı %100'dü, SYS-01 ise %100 istekte ±%1'e izin verir; sınır %101 oldu.
  - HLR-MOD-002 "aynı çevrimde OFF" der; karşı kanalı izleyen yedek kanal ise bir çevrim geriden gelir. DTF1-SRD bölüm 5'e öncelik yazıldı.
- **Doğrulama:** Gözden geçirme. Yazılımın davranışı değişmedi.

### PR-016 Yedek kanal eski durdurma nedenini bildiriyor

- **Etkilenen veri:** DTF1-SYS, DTF1-SRD (HLR-CHN-008, HLR-STA-004), DTF1-LLR-MODE (015), DTF1-LLR-APP (001, 006, 011), `eec_types.h`, `engine_mode.c`, `eec_app.c` (4a664cb).
- **Belirti:** Yedek kanal karşı kanalın modunu alıyor, durdurma nedenini almıyordu. Kendi yaptığı eski bir durdurmanın nedenini, sonraki çalıştırmayı karşı kanal yapınca da bildirmeye devam ederdi. ABORT modunda kontrolü devralınca da neden "yok" görünürdü. HLR-MOD-015'e aykırıdır.
- **Neden:** Nedenin mod ile birlikte taşınması gerektiği düşünülmemişti; testler nedeni yalnızca kontroldeki kanalda denetliyordu.
- **Çözüm (39c9a6a):** Durdurma nedeni kanal verisine (`channelData_t`) alındı ve modla birlikte izlenir. Ayrı çıktı kaldırıldı. Aynı değişiklikte `eecAppStep` içindeki iki `isInControl` kararı birleştirildi.
- **Doğrulama:** TC-HLR-051 (yeni), TC-LOOP-018, TC-MODE-019, TC-APP-006; DC-35 hatası bulunuyor.

### PR-017 Kodda, testlerde ve SVCP'de küçük iz ve metin hataları

- **Etkilenen veri:** `eec_app.c`, `engine_mode.c`, `test/test_hlr.c`, `test/test_loop.c`, DTF1-SVCP (e031930).
- **Belirti ve çözüm (39c9a6a):**
  - `faultBit`, `enterMode` ve `abortEngine` hangi LLR'ye ait olduğunu söylemiyordu (CODE-STD-22). Etiketler eklendi.
  - SVCP var olmayan bir dosya adı içeriyordu. Ad düzeltildi.
  - `test_hlr.c` içinde üç açıklama testin yaptığından farklıydı. Açıklamalar düzeltildi.
  - Kapalı çevrim testleri, hiçbir kanalın kontrolde olmadığı süre için SYS-16'nın 50 ms'sini kullanıyordu; HLR-CHN-007 20 ms ister. Sınır 2 çevrime indirildi.
- **Doğrulama:** DTF1-TRACE bölüm 1: boşluk yok; iz betiği etiketleri ve dosya adlarını artık her koşuda denetler. Testler dar sınırla geçti. Nesne kodu bu düzeltmelerle değişmedi.

### PR-018 Bağımsız doğrulama ve kalite denetimi yok

- **Etkilenen veri:** Bütün yaşam döngüsü verileri.
- **Belirti:** Tablo A-3 – A-9'da bağımsızlık isteyen 30 hedef vardır. Gereksinimi, tasarımı, kodu, testleri ve denetimleri aynı yapay zekâ yaptı.
- **Etkisi:** Aynı yanlış anlama hem kodda hem testte olabilir ve bulunmaz.
- **Kapanması için:** DTF1-SVP Ek A'daki listelerle bir insanın bağımsız gözden geçirmesi ve bağımsız bir kalite sorumlusunun KG-1 – KG-5 denetimleri.

### PR-019 Yazılım gerçek EEC kartında çalıştırılmadı

- **Etkilenen veri:** Doğrulama sonuçları (Tablo A-6, hedef 1 – 5), HLR-GEN-003.
- **Belirti:** Teslim edilen kitaplık yalnızca QEMU'da çalıştırıldı. Çalışma süresi hesaplandı, ölçülmedi.
- **Etkisi:** Donanım ve OS ile ilgili hatalar (FPU ayarı, önbellek, kesme süresi, arayüz bağlantısı) görülmez.
- **Kapanması için:** HLR testlerinin gerçek kartta koşulması ve en uzun sürenin ölçülmesi.

### PR-020 Araçlar nitelendirilmedi

- **Etkilenen veri:** DTF1-TQ.
- **Belirti:** Test çalıştırıcı, kapsama ölçümü ve betikler, elle yapılacak bir denetimin yerine geçer; DO-178C 12.2 bunlar için araç yeterliliği ister.
- **Etkisi:** Araçtaki bir hata eksik bir testi ya da izi gizleyebilir.
- **Kapanması için:** DTF1-TQ'daki seviyelerde DO-330 nitelendirmesi ya da araç çıktısının elle doğrulanması.

### PR-021 Sistem güvenlik değerlendirmesi yapılmadı

- **Etkilenen veri:** DTF1-SYS, DTF1-SDD bölüm 8.
- **Belirti:** Türetilmiş gereksinimlerin arıza durumlarına etkisi, LOTC ve aşırı devir oranları ve ortak işlemcideki korumanın yeterliliği sistem düzeyinde değerlendirilmedi.
- **Kapanması için:** ARP4754B ve ARP4761A'ya göre güvenlik analizi.

### PR-022 Arşivin ikinci kopyası ve arşivlenmiş araçlar yok, derleyici hatalarının incelemesi eksik

- **Etkilenen veri:** DTF1-SCMR, DTF1-SECI, DTF1-SDP bölüm 7.
- **Belirti:** Depo yalnızca GitHub'dadır. Araçların sürümü kayıtlı, kendileri arşivlenmedi. arm-none-eabi-gcc 13.2.1'in 2024-09-04'ten sonra düzeltilen ve hâlâ açık olan hataları incelenmedi.
- **Etkisi:** Yapımın yıllar sonra tekrarlanması dış kaynaklara bağlıdır. Bilinen bir derleyici hatası gözden kaçabilir. Risk azaltıldı: o tarihe kadarki bütün düzeltmeleri içeren derleyici aynı nesne kodunu üretti (`reports/compiler.txt`), testler teslim edilen nesne koduyla QEMU'da geçti.
- **Kapanması için:** İkinci arşiv, araç paketlerinin saklanması, kalan hata listesinin kullanılan seçeneklerle karşılaştırılması.

### PR-023 İşlemeler problem raporu numarası taşımıyor

- **Etkilenen veri:** Git geçmişi (713ce5b – e031930).
- **Belirti:** DTF1-SCMP bölüm 6, her değişikliğin ayrı işlemede ve rapor numarasıyla yapılmasını ister. Raporlar sonradan yazıldı ve bazı işlemeler birden çok değişiklik içerir.
- **Çözüm:** Her rapora onu çözen işleme yazıldı. Bu rapordan sonraki işlemelerde numara vardır.
- **Doğrulama:** `git log` ile karşılaştırma. Geçmiş yeniden yazılmadı, sapma DTF1-SAS'ta açıklanır.

### PR-024 Planlarda ve standartlarda eksikler

- **Etkilenen veri:** DTF1-PSAC, DTF1-SVP, DTF1-SCMP, DTF1-SQAP, DTF1-STD-REQ, DTF1-SRD, `eec_types.h`, `tools/trace.py`, `tools/verify.py` (39c9a6a).
- **Belirti ve çözüm (4707027):**
  - PSAC'ın veri listesinde DTF1-CM ve DTF1-RES yoktu. Eklendi.
  - SVP, kullanılan bir analizciyi (`gcc -fanalyzer`) ve bölümleme ile önceden geliştirilmiş yazılım konusunu anmıyordu (DO-178C 11.3). Eklendi.
  - SCMP tedarikçi denetimini ve üretilen kayıtları, SQAP geçiş kriterini içermiyordu (DO-178C 11.4, 11.5). Eklendi.
  - REQ-STD-14 sürelerin yazımını HLR'lerin uyguladığından farklı tanımlıyordu, HLR-OSP-006'da süre yalnızca çevrim olarak vardı. İkisi düzeltildi.
  - Gereksinim standardı, iz betiğinin numara tekliğini ve gereksinim niteliklerini denetlediğini söylüyordu; betik denetlemiyordu. Denetimler eklendi.
  - `eec_types.h` içinde bir satır 160 karakterden uzundu (CODE-STD-10). Kısaltıldı, sınırı artık `tools/verify.py metrics` denetler.
- **Doğrulama:** `reports/trace.txt`, `reports/metrics.txt`. Nesne kodu değişmedi (SHA-256 aynı).

### PR-025 Varsayımlar girdi ve çıktı gecikmesini söylemiyor

- **Etkilenen veri:** DTF1-SYS, ASM-01 (39c9a6a).
- **Belirti:** SYS-09'un 50 ms sınırı, komut ancak çevrim sonunda sürücüye yazılırsa aşılır. Varsayımlar örneğin yaşını ve komutun sürücüye ulaşma süresini vermiyordu; ana anahtarın süzgeç gecikmesi de yazılı değildi.
- **Çözüm (4707027):** ASM-01'e üç süre eklendi: girdiler en çok 2 ms, ana anahtar en çok 10 ms eski; çıktılar en geç 1 ms içinde sürücüde.
- **Doğrulama:** Süre bütçesi DTF1-SVR bölüm 3.3'te: SYS-08, 09, 12 ve 16 sağlanıyor. OS'in bu süreleri sağladığı entegrasyonda gösterilir (PR-019).

### PR-026 Test modeli karşı kanalın algılayıcılarını gecikmesiz veriyor

- **Etkilenen veri:** `test/engine_model.c` (39c9a6a).
- **Belirti:** ASM-04'e göre karşı kanalın örnekleri bir çevrim eskidir. Model onları aynı çevrimde veriyordu; hızlı geçişlerde iki algılayıcı arasındaki fark gerçekten küçük görünüyordu.
- **Çözüm (4707027):** Model karşı örnekleri bir çevrim gecikmeyle verir.
- **Doğrulama:** Beklenen sonuçlar değişmeden bütün testler ve 10 000 koşuluk kampanya geçti. En büyük fark: iki N1 algılayıcısı kaybolunca yakıtın kesilmesi 90 ms yerine 100 ms (sınır 150 ms).

### PR-027 Gereksinimler iyileşme süresini, yedek kanalın sınamasını ve bir önceliği tam söylemiyor

- **Etkilenen veri:** DTF1-SYS, DTF1-SRD, DTF1-LLR-COMMON, DTF1-SDD, `test/test_hlr.c`, DTF1-SVCP (39c9a6a).
- **Belirti:**
  - HLR-SIG-005, 006, 011 ve 012 "art arda 100 çevrim" ister. LLR-COMMON-007 ve kodda araya giren hatalı çevrim süreyi baştan başlatmaz, 20 çevrim uzatır. Hiçbir HLR bunu söylemiyordu.
  - SYS-10 ve HLR-MOD-004 hangi kanalın sınamasına bakıldığını söylemiyordu. Kod, çalıştırmayı yapan kanalınkine bakar; yedek kanal yalnızca bildirir.
  - Aynı çevrimdeki koşulların öncelik sırasında HLR-MOD-014 yoktu.
  - SDD 8.2'de dört sınır eksikti: CCDL kesikken aşırı devir oylaması ve yedek kanalın durumu, sıcak motorda hemen yeniden çalıştırma, LIGHT modunda yeniden başlayan kanal.
- **Neden:** İlk turda gereksinimler koddan bağımsız okundu; her cümle LLR'nin sayacıyla tek tek karşılaştırılmadı.
- **Çözüm (4707027):** HLR-SIG-013 eklendi (türetilmiş). SYS-10, HLR-MOD-004, HLR-STA-001'in izi ve öncelik sırası düzeltildi. Sınırlar SDD 8.2'ye yazıldı. Kod değişmedi: davranış doğruydu, eksik olan gereksinimdi.
- **Doğrulama:** TC-HLR-052 ve TC-HLR-053 değişmeyen kodla geçti. Çift arıza durumları motor modeliyle denendi.

### PR-028 Dört HLR birden çok davranış içeriyor, küçük standart aykırılıkları

- **Etkilenen veri:** DTF1-SRD, LLR dokümanlarındaki izler, DTF1-SVCP, DTF1-STD-CODE, `channel_control.c`, DTF1-PR (4707027).
- **Belirti:** Kalite denetimi rastgele seçilen 6 HLR, 6 LLR ve 2 kod dosyasını standartlarla karşılaştırdı (DTF1-SQAR, KG-3):
  - HLR-CHN-009 iki ayrı davranış anlatıyordu (REQ-STD-17): kanalın modu ve yakıt komutu. Aynı soru bütün HLR'lere sorulunca HLR-CHN-006, HLR-CHN-008 ve HLR-FUE-006 da bulundu.
  - TC-HLR-042, karşı kanaldan gelen bozuk yakıt değerinin sınırlanmasını sınıyordu, ama bunu hiçbir HLR istemiyordu.
  - `channelDecide` içindeki `bool` değişkenin adı `is` ile başlamıyordu, kod standardının kısaltma listesi eksikti.
  - LLR-SIGNAL-008 geçersiz girdiyi ele alıyor ama sağlamlık gereksinimi olarak işaretli değildi.
  - PR-024 – 027'de çözümün işleme özeti yoktu.
- **Çözüm (c591147):** HLR'ler bölündü: HLR-CHN-013 (CCDL yokken karar), HLR-CHN-014 (yedek kanalın yakıtı, sınırlarıyla), HLR-FUE-018 (yavaşlama). İzler ve listeler düzeltildi. LLR-COMMON-003 artık türetilmiş değil, HLR-CHN-014'e izlenir.
- **Doğrulama:** İz denetiminde boşluk yok, bütün testler geçti. Nesne kodu değişmedi (SHA-256 aynı).

### PR-029 Taban çizgileri gözden geçirme kayıtlarından önce alındı

- **Etkilenen veri:** BL-PLAN (a27de1a), BL-REQ (bab8e57), BL-DES (e031930), BL-CODE (713ce5b).
- **Belirti:** DTF1-SCMP bölüm 4'e göre bir taban çizgisi, ilgili gözden geçirme bittikten sonra alınır. KL-1 – KL-4 kayıtları bu işlemelerden sonradır (DTF1-REV bölüm 2).
- **Neden:** Bütün proje tek bir gecede yapıldı; gözden geçirmeler, her aşamanın sonunda değil geliştirme bittikten sonra toplu yapıldı.
- **Etkisi:** Erken bulunabilecek hatalar geç bulundu (PR-014 – PR-017, PR-024, PR-027). Teslim edilen sürüme etkisi yoktur, çünkü her gözden geçirme bu işlemelerden sonraki sürümle yapıldı ve bulguları teslimden önce kapandı.
- **Çözüm:** Sıra geriye dönük düzeltilemez. BL-1.0 bütün gözden geçirmelerden ve son tam doğrulamadan sonra alınır.
- **Doğrulama:** DTF1-REV bölüm 2, DTF1-SCMR bölüm 2. Sapma DTF1-SAS'ta açıklanır.

### PR-030 Gaz kolunun sonuna kuvvetle itilmesi iki motorun itkisini birden düşürebilir

- **Etkilenen veri:** DTF1-SYS bölüm 5, DTF1-SDD bölüm 8.2, `test/analysis/fault_campaign.c` (6bc72fc).
- **Belirti:** Kol en çok 78 derecede kullanılır, TLA'nın iyi aralığı 82 derecede biter. Kol durdurucunun ötesine esnerse iki algılayıcı da arızalı sayılır ve itki rölantiye iner (HLR-FUE-015). Pilot iki kolu birlikte iter, bu yüzden iki motor aynı anda etkilenir (FC-2). Hiçbir varsayım bu durumu dışlamıyordu.
- **Neden:** Durum, algılayıcı arızası olarak düşünülmüştü. Sağlam algılayıcının doğru ölçtüğü ama aralığın dışında kalan bir açı düşünülmemişti. Aynı durum 2008'de bir Eclipse 500'de iki motorun kontrolünü kaybettirdi (DTF1-RES bölüm 4).
- **Çözüm (358468f):** ASM-16 eklendi: durdurucular en büyük pilot kuvvetinde de açıyı aralığın içinde tutar. Kalan durum DTF1-SDD 8.2, madde 16'dadır. Kod değişmedi: kol aralığa dönünce itki kendiliğinden geri gelir (SYS-22).
- **Doğrulama:** `reports/campaign.txt`, gaz kolu bölümü: motor her durumda çalışır kalır, itki kol geri geldikten 3 – 5 s sonra döner. ASM-16'nın sağlandığı uçakta gösterilir (PR-019, PR-021).

### PR-031 DTF1-SVR ve DTF1-SDD'de eski bir ölçüm kaldı

- **Etkilenen veri:** DTF1-SVR bölüm 3.2, DTF1-SDD bölüm 9 (358468f).
- **Belirti:** HLR testlerinde görülen en uzun çağrı dokümanlarda 1 750 komut, `reports/object.txt` dosyasında 1 747 komuttur.
- **Neden:** Test modeli PR-026 ile değişti ve ölçüm yeniden üretildi, dokümandaki sayı elle yazıldığı için eski kaldı. Sınırla karşılaştırılan değer bu değil, hesaplanan en uzun yoldur (2 343 komut); o değişmedi.
- **Çözüm (725f46b):** İki sayı düzeltildi. DTF1-SVR'deki bütün sayılar `reports/` ile tek tek karşılaştırıldı, başka fark yok.
- **Doğrulama:** DTF1-REV bölüm 8.

### PR-032 Doğrulama betiği Git deposu dışındaki bir kopyada duruyor

- **Etkilenen veri:** `tools/verify.py`, `tools/release.py` (725f46b).
- **Belirti:** Depodan çıkarılmış bir kopyada `tools/verify.py`, `static` adımında istisna ile durdu ve kalan adımları koşmadı.
- **Neden:** Bu adım MISRA aracını Git geçmişinden okur. Betik yalnızca deponun içinde denenmişti.
- **Çözüm (a6bd3c5):** Git'e bağlı iki adım (`static`, `release`) nedeni yazar ve "FAILED" verir, diğer adımlar koşar.
- **Doğrulama:** Git'siz bir kopyada kalan 15 adım geçti; raporları depodakilerle aynı.

### PR-033 Taban çizgisi adayında DTF1-TRACE'in bir sayısı eski

- **Etkilenen veri:** DTF1-TRACE, `tools/release.py` (7221b80).
- **Belirti:** GitHub'dan alınan temiz kopyada bütün adımlar geçti, ama iz adımı DTF1-TRACE'i değiştirdi: dokümanlarda adı geçen dosya sayısı 83 değil 91.
- **Neden:** Konfigürasyon dizini, iz adımından sonra yazılır ve yeni dosya adları içerir. İz adımı dizinden sonra yeniden koşulmamıştı. Hiçbir iz ya da sonuç yanlış değildi.
- **Çözüm (301b08b):** `tools/release.py` dizini yazdıktan sonra iz adımını kendisi koşar. Aday 7221b80 taban çizgisi olarak kullanılmadı, BL-1.0 bu düzeltmeden sonra alındı.
- **Doğrulama:** Geri alma denemesi yeni taban çizgisiyle tekrarlandı (DTF1-SCMR bölüm 6).

### PR-034 N2 %45 çevresinde asılı kalan çalıştırmada starter sürekli açılıp kapanıyor

- **Etkilenen veri:** DTF1-SRD Tablo M-1, LLR-MODE-017, DTF1-SDD (DC-20), `modeGetCommands`, `eecAppStep`, TC-MODE-020, TC-HLR-019 (60d545e, BL-1.0).
- **Belirti:** Starter ve ateşleme, ACCEL modunda yalnızca N2 %45'in altındayken açıktı. Motor bu hızda asılı kalırsa starter kapanınca N2 düşer, starter yeniden açılır. Motor modelinde 60 s içinde 2 242 komut değişimi sayıldı, en kısası 10 ms sürdü. Normal çalıştırmada da algılayıcı gürültüsü komutu bir kez fazladan açıp kapatabiliyordu.
- **Neden:** Eşik, motorun eşikte bekleyebileceği düşünülmeden yazıldı. TC-LOOP-018 aynı durumu üretiyordu, ama starter komutuna bakmıyordu. Arıza kampanyası da komutların kaç kez değiştiğini saymıyordu.
- **Etki analizi (DTF1-TRACE):** SYS-06 → HLR-MOD-001 → LLR-MODE-017, LLR-APP-009 → `modeGetCommands`, `eecAppStep` → TC-MODE-020, TC-MODE-021, TC-HLR-019, TC-LOOP-001. Sınıfı *Functional*: çalıştırma her durumda en geç 60 s sonra kesiliyordu, ama starter ve rölesi zarar görebilirdi.
- **Çözüm (f72170d):** Komutlar yalnızca moda bağlandı: starter ve ateşleme RUN moduna kadar kesintisiz açık kalır. %45 eşiği, iki karşılaştırma ve `modeGetCommands` fonksiyonunun N2 girdisi kaldırıldı. Starterin bu süreye ve hıza dayanması ASM-17 oldu. Histerezis de sorunu çözerdi, ama yeni bir kalıcı durum ve yeni testler isterdi.
- **Doğrulama:** Yeni test TC-LOOP-030: sekiz farklı asılı kalmada her aç/kapa komutu bir kez açılır, bir kez kapanır. 10 000 koşuluk kampanya da artık komut değişimlerini sayar (e4cb628). BL-1.0'ın koduyla test başarısız olur, kampanya 3 000 çalıştırmanın 246'sında başarısız olur. Bütün doğrulama, eklenen hatalarla birlikte yeniden koşuldu.

### PR-035 Örnekte bulunmayan motor kontrol işlevleri yazılı değil

- **Etkilenen veri:** DTF1-SYS bölüm 1, DTF1-PSAC bölüm 2, DTF1-SDD bölüm 8.2, DTF1-SAS bölüm 9.2 (60d545e, BL-1.0).
- **Belirti:** İtki ve yakıt tabloları yalnızca deniz seviyesi içindir; sönen motor otomatik yakılmaz; açık takılan yakıt valfine karşı ayrı bir koruma yoktur. Dokümanlar bunları söylemiyordu, okuyan yazılımı eksiksiz bir motor kontrolü sanabilirdi.
- **Neden:** Kapsam yalnızca var olan işlevlerle anlatılmıştı.
- **Çözüm (5f16df7):** DTF1-SYS bölüm 1.1 eksik işlevleri ve sonuçlarını listeler. DTF1-PSAC, DTF1-SDD ve DTF1-SAS oraya bağlanır.
- **Doğrulama:** Liste, CFM56-5A'nın eğitim dokümanındaki işlevlerle, AC 33.28-3 ile ve Beechjet 400A olayıyla karşılaştırıldı (DTF1-RES bölüm 3 ve 4).

### PR-036 Kapatılıp hemen yeniden açılan motor tutuşuyor, ama 10 s sonra durduruluyor

- **Etkilenen veri:** DTF1-SYS (SYS-06, ASM-17), HLR-MOD-003, LLR-MODE-003, DTF1-SDD, `modeUpdate`, TC-MODE-003, TC-HLR-021 (b4586e2, BL-1.1).
- **Belirti:** Pilot çalışan motoru yanlışlıkla kapatıp hemen yeniden açarsa motor tutuşur, ama 10 s sonra "alev yok" nedeniyle durdurulur. Yüksek itkide ise çalıştırma "sıcak çalıştırma" nedeniyle hemen kesilir. Motor modelinde bu, anahtar rölantide 0,5 s'ye, kalkış itkisinde 2 s'ye kadar kapalı kalınca oldu. Starter de %73'le dönen çekirdeğe devreye girdi. Çalıştırma yarıda kesilip hemen yeniden başlatılırsa ya da iki kanal aynı anda yeniden başlarsa sonuç aynıdır.
- **Neden:** Alev, ITT'nin yakıt açıldığı andaki değerinden 50 °C yükselmesiyle anlaşılır (HLR-MOD-006). Sıcak motorda ITT, yakıt tutuştuktan sonra da düşer. Bütün çalıştırma testleri soğuk ve yavaş motorla başlıyordu; gereksinimler bunu ne istiyor ne de varsayım olarak yazıyordu. DTF1-SDD 8.2'deki 13. sınır durumun yalnızca 600 °C'nin üzerindeki kısmını anlatıyordu.
- **Etki analizi (DTF1-TRACE):** SYS-06 → HLR-MOD-003 → LLR-MODE-003 → `modeUpdate` → TC-MODE-003, TC-HLR-021. Sınıfı *Functional*: motor her durumda güvenle durdurulur ve pilot yeniden deneyebilir, ama uçuşta yanlışlıkla kapatılan motorun geri gelmesi gecikir.
- **Çözüm (ec9db5d):** Çalıştırma, ITT en çok 250 °C ve N2 en çok %50 olunca başlar; o ana kadar mod OFF kalır. Pilotun başka bir işlemi gerekmez. Yeni durum, süre ya da durdurma nedeni eklenmedi. Sınırların dayanağı DTF1-SDD 5.4'tedir.
- **Doğrulama:** Yeni test TC-LOOP-031, 61 durumun hepsinde motorun 20 s içinde rölantiye geldiğini gösterir. BL-1.1'in koduyla 61 durumun 23'ünde çalıştırma kesilir, üçünde de starter %50'nin üzerinde devreye girer. Bütün doğrulama, eklenen hatalarla birlikte yeniden koşuldu.

### PR-037 Kampanya, sağlam motorda pilotun kullanımını denemiyor

- **Etkilenen veri:** `test/analysis/fault_campaign.c`, DTF1-SVP bölüm 4, DTF1-SYS (ASM-16) (400c24d, BL-1.2).
- **Belirti:** Kampanyanın her koşusunda bir arıza vardı ve ana anahtar yalnızca bir kez açılıyordu. PR-036'daki durum bu yüzden hiç denenmedi.
- **Neden:** Kampanya arıza gereksinimleri için yazılmıştı. Arızasız kullanımın seçilmiş testlerle yeterince denendiği düşünülmüştü.
- **Çözüm (7299d92):** Kampanyaya `pilot` bölümü eklendi: gürültülü algılayıcılarla 112 saat, 10 000 çalıştırma; gaz kolu ve ana anahtar rastgele kullanılır. Bölüm hazırlanırken görüldü: kol uçtan uca 0,28 s'den kısa sürede itilirse iki kanalın örnekleri arasındaki bir çevrimlik fark 3 dereceyi aşar ve uyuşmazlık bildirilir. Kontrol bundan etkilenmez. ASM-16 artık kolun hızını da sınırlar.
- **Doğrulama:** Yeni bölümde başarısızlık yok. BL-1.1'in koduyla 10 000 çalıştırmanın 730'u kesilir. Kaynak kod ve kitaplık değişmedi.

### PR-038 Uçuşta yeniden çalıştırmayı engelleyen algılayıcı arızası işletme kısıtlarında yok

- **Etkilenen veri:** DTF1-SDD bölüm 8.2 (sınır 6 ve 7), DTF1-SAS bölüm 9.2, `test/analysis/fault_campaign.c` (9b51aeb, BL-1.3).
- **Belirti:** N2 algılayıcısı %50'nin ya da ITT algılayıcısı 250 °C'nin üzerinde takılıysa duran motorun çalıştırılması başlamaz; N1 algılayıcısı %107'nin üzerinde takılıysa çalıştırma kesilir. Sınır 6 ve 7 bunu yerdeki motor için yazıyordu, ama uçuştaki sonucunu, yani motorun yeniden çalıştırılamadığını söylemiyordu. DTF1-SAS'ın işletme kısıtlarında hiç yoktu.
- **Neden:** Sınırlar, yerde duran motor düşünülerek yazılmıştı. Kampanya bir arıza ile yeniden çalıştırmayı birlikte denemiyordu.
- **Çözüm (d374fd1):** İki sınır ve işletme kısıtları tamamlandı, kampanyaya `both` bölümü eklendi. Yazılım değiştirilmedi: hangi algılayıcının doğru olduğu bilinemez, yanlış bir N2 ile çalıştırma yakıtı duran motora verebilir. Uçuşta yeniden çalıştırma güvenlik analizinde zorunlu görülürse HLR-MOD-003 ve HLR-OSP-002 değişmelidir (PR-021).
- **Doğrulama:** 10 000 çalıştırmada çalışan motor hiç durmadı. Başlamayan ve kesilen bütün son çalıştırmalar sınır 6 ya da 7 ile açıklandı.

### PR-039 Bir kanalda algılayıcı, sonra diğerinde yakıt valfi arızası olunca itki gaz koluna yanıt vermiyor

- **Etkilenen veri:** DTF1-SYS (SYS-11), DTF1-SRD (Tablo C-1), `source/channel_control.c`, `source/eec_types.h` (277b550, BL-1.4).
- **Belirti:** A kanalının bir algılayıcısı arızalanınca kontrol B'ye geçiyor. Ardından B'nin yakıt valfi sürücüsü de arızalanırsa kontrol B'de kalıyor. Valf sürülemediği için yakıt değişmiyor: gaz kolu 60 dereceden 20, 78 ve 0 dereceye götürüldüğünde N1 %88'de kaldı. Yakıt düşükken donarsa motor sönüyor. Oysa A, eksik örneği B'den alarak motoru kontrol edebilirdi.
- **Neden:** Tablo C-1, algılayıcı arızası ile yakıt valfi arızasını aynı derecede (DEGRADED) sayıyordu. Sağlıklar eşitse kontrol değişmez (HLR-CHN-004). Sistem gereksinimi yalnızca tek arızayı anlatıyordu, testler de öyleydi.
- **Etki analizi (DTF1-TRACE):** SYS-11 → HLR-CHN-001 → LLR-CHANNEL-001 → `channelFindHealth` → TC-CHANNEL-001, 002, TC-HLR-040, 041. Sınıfı *Significant*: iki arıza gerekir ve ana anahtar motoru yine kapatır, ama ilk arıza (tek algılayıcı) uçuşta fark edilmeden taşınabilir ve sonuç FC-3 ya da FC-4'tür.
- **Çözüm (5f84268):** Yakıt valfi arızası, DEGRADED ile FAILED arasında ayrı bir derece oldu (VALVE_FAULT). SYS-11'e bu durum yazıldı.
- **Doğrulama:** TC-LOOP-032 beş sinyali ve iki kanalı dener, BL-1.4'ün koduyla başarısız olur. İki kanalın bütün durumları dört dereceyle yeniden tarandı. Algılayıcı ile yakıt valfinin birlikte arızalandığı 1 644 rastgele koşunun 5'inde motor duruyordu, şimdi hiçbirinde durmuyor.

### PR-040 Bu dokümandaki sınıf sayıları PR-036'dan beri eski

- **Etkilenen veri:** DTF1-PR bölüm 1, ikinci tablo (400c24d, 9b51aeb, 277b550).
- **Belirti:** Tablo 35 raporu sayıyordu, liste ise 36, 37 ve 38 rapor içeriyordu. DTF1-SCMR ve DTF1-SAS'taki sayılar doğruydu.
- **Neden:** Tablo elle yazılır ve hiçbir betik denetlemiyordu.
- **Çözüm (5f84268):** Sayılar düzeltildi. `tools/release.py --check` artık DTF1-PR ve DTF1-SCMR'deki sayıları rapor listesiyle karşılaştırır.
- **Doğrulama:** Yeni denetim, eski tabloyla başarısız olur.

### PR-041 Takılı N1 algılayıcısından sonra diğerinin kaybı itkiyi yükseltiyor, sınırlarda yazılı değil

- **Etkilenen veri:** DTF1-SDD bölüm 8.2, DTF1-SYS bölüm 1.1, DTF1-SAS bölüm 9.2 (7b45794, BL-1.5).
- **Belirti:** N1 %72'de sabitken bir algılayıcı %70'te takıldı, sonra diğeri kayboldu. N1 gaz kolu oynatılmadan %102'ye çıktı. Bilinen sınırlar bunu söylemiyordu.
- **Neden:** Donan bir algılayıcı, hız değişmedikçe sağlamından ayırt edilemez. Diğer örnek kaybolunca yazılım kalan örneği kullanır (HLR-SIG-008). REV-18 yalnızca duran motorlara bakmış, aşılan motor sınırlarını incelememişti.
- **Çözüm (8cd7e55, 7e7e4bc):** Sınır DTF1-SDD 8.2'ye 18. madde olarak, sonucu DTF1-SYS 1.1'e, pilotun yapacağı işlem DTF1-SAS 9.2'ye yazıldı. Yazılım değiştirilmedi: iki arıza gerekir, SYS-11 yalnızca tek arızayı kapsar. Kabul edilip edilemeyeceğine sistem güvenlik analizi karar vermelidir (PR-021).
- **Doğrulama:** Durum üç ayrı ikinci arızayla (algılayıcı, kanal, CCDL) modelde yeniden üretildi. Üçünde de N1 en çok %102, N2 en çok %101,1 oldu ve gaz kolu rölantiye çekilince itki düştü. Aday taban çizgisinde (2218e4e) rölanti de denendi: orada takılan algılayıcıda kolun etkisi olmadı, ana anahtar yakıtı kesti. Metinler buna göre düzeltildi.
