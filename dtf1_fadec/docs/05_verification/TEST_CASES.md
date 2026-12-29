# DTF-1 EEC Uygulama Yazılımı: Test Durumları ve Prosedürleri (SVCP)

| Doküman no | Sürüm | Tarih | DO-178C | Kontrol kategorisi |
|---|---|---|---|---|
| DTF1-SVCP | 1.0 | 2026-12-30 | 11.13 | CC1 |

| Hazırlayan | Bağımsız gözden geçirme | Onay |
|---|---|---|
| Claude (yapay zekâ) | Yapılmadı (açık) | Yapılmadı (açık) |

## 1. Okuma kılavuzu

- Test durumu bu dokümandaki satırdır. Test prosedürü, aynı adı taşıyan test fonksiyonudur: TC-FUEL-007, `test/test_fuel.c` içindeki `TC_FUEL_007()`.
- **Tür**: N normal, R sağlamlık (DTF1-SVP 5.2).
- Beklenen sonuçlar gereksinimden alınır ve testte sayı olarak durur. Kayan nokta sonuçlarında izin verilen fark, aksi yazılmadıkça sıfırdır (birebir eşit).
- "Bir alt" ve "bir üst" değer, en yakın temsil edilebilir sayıdır.
- Çevrim 10 ms'dir.

## 2. Prosedür

```
python3 tools/verify.py tests       bilgisayar: gcc (adres ve tanımsız davranış denetimiyle) ve clang
python3 tools/verify.py target qemu  teslim edilen kitaplık, QEMU Cortex-M7
```

Program her test durumu için bir satır yazar: `PASS` ya da `FAIL`, denetim sayısı, test durumunun adı. Bir durum, bütün denetimleri tutarsa geçer. Denetimsiz test durumu başarısız sayılır. Sonuçlar `reports/tests_llr.txt` ve `reports/tests_hlr.txt` dosyalarındadır.

## 3. LLR testleri

### 3.1 eec_util (`test/test_common.c`)

| Test durumu | Gereksinim | Tür | Girdiler | Beklenen sonuç |
|---|---|---|---|---|
| TC-COMMON-001 | LLR-COMMON-001 | N | Aralık -2 … 82; değerler: iki uç, 40, alt ucun bir altı, üst ucun bir üstü | Uçlar ve 40 için true, diğerleri için false |
| TC-COMMON-002 | LLR-COMMON-001 | R | NaN, +sonsuz, -sonsuz | false |
| TC-COMMON-003 | LLR-COMMON-002 | N | Aralık 50 … 600; değerler 49, 50, 300, 600, 601 | 50, 50, 300, 600, 600 |
| TC-COMMON-004 | LLR-COMMON-003, LLR-COMMON-002 | R | NaN, +sonsuz, -sonsuz | 50, 600, 50 |
| TC-COMMON-005 | LLR-COMMON-004 | N | (1, 2), (2, 1), (3, 3), (-5, 4) | 1, 1, 3, -5 |
| TC-COMMON-006 | LLR-COMMON-005 | N | Noktalar (10, 100), (20, 200), (40, 100); x = 10; 12,5; 20; 35; 40 | 100; 125; 200; 125; 100 |
| TC-COMMON-007 | LLR-COMMON-006 | R | Aynı tablo; x ilk noktanın altında, son noktanın üstünde, ±sonsuz, NaN | Altında, -sonsuz ve NaN'da ilk y; üstünde ve +sonsuzda son y |
| TC-COMMON-008 | LLR-COMMON-007, LLR-COMMON-008 | N | Sayaç 0, art arda 6 hatalı çevrim | 20, 40, 60, 80 (kesin değil), 100 (kesin), 100 (kesin) |
| TC-COMMON-009 | LLR-COMMON-009, LLR-COMMON-010 | N | Sayaç 100 ve kesin, art arda 101 iyi çevrim | Her çevrimde 1 azalır, 99. çevrimde hâlâ kesin, 100. çevrimde 0 ve kesin değil, sonra 0 |
| TC-COMMON-010 | LLR-COMMON-007, LLR-COMMON-008, LLR-COMMON-009, LLR-COMMON-010 | N | Sayaç 79, hatalı ve iyi çevrimler karışık; sayaç 80'den bir hatalı çevrim | 99 (kesin değil), 98, 100 (kesin), 99, 100; 80'den 100 (kesin) |
| TC-COMMON-011 | LLR-COMMON-011 | N | (1, 2), (2, 1), (3, 3), (-5, -4) | 2, 2, 3, -4 |
| TC-COMMON-012 | LLR-COMMON-005, LLR-COMMON-006 | N | Tek noktalı tablo (en az nokta), x altında, üzerinde ve tam noktada; sekiz noktalı tablo (en çok nokta), x = 3,5; 7; 9 | Tek noktada hep y; sekiz noktada 13; 70; 80 (fark ≤ 1e-4) |

### 3.2 signal_select (`test/test_signal.c`)

Başlangıç: bütün algılayıcılar sağlam, değerler N1 64, N2 80, ITT 640, PS3 1024, TLA 32.

| Test durumu | Gereksinim | Tür | Girdiler | Beklenen sonuç |
|---|---|---|---|---|
| TC-SIGNAL-001 | LLR-SIGNAL-001 | N | Bellek 0 ve 1 ile doldurulur, `signalInit` | Bütün arıza sayaçları 100 ve kesin; son örnek, değer ve uyuşmazlık 0, uyuşmazlık kesin değil |
| TC-SIGNAL-002 | LLR-SIGNAL-004, LLR-SIGNAL-005, LLR-SIGNAL-009 | N | Açılıştan sonra iyi örnekler, motor kapalı, 99 ve 100 çevrim | 99. çevrimde sinyaller geçersiz ve 0; 100. çevrimde geçerli ve ölçülen değerde |
| TC-SIGNAL-003 | LLR-SIGNAL-002, LLR-SIGNAL-011 | N | Her sinyalde iki algılayıcı: alt uç, üst uç, alt ucun bir altı, üst ucun bir üstü | Uçlar kabul; dışındakiler ret, son değer korunur; 5. hatalı çevrimde sinyal geçersiz |
| TC-SIGNAL-004 | LLR-SIGNAL-002, LLR-SIGNAL-005 | R | N1'in kendi algılayıcısı: geçersiz işaretli, NaN, ±sonsuz; 4 ve 5 çevrim | 4 çevrimde arıza yok, 5. çevrimde yalnızca o algılayıcı arızalı; sinyal geçerli ve 64 |
| TC-SIGNAL-005 | LLR-SIGNAL-003 | N | Her sinyalde: tam en büyük adım, 0,01 fazlası, iki yönde; reddedilenin ardından iki adım uzak ve bir adım uzak örnek | Tam adım kabul, fazlası ret; reddedilen örnek referans olmaz |
| TC-SIGNAL-006 | LLR-SIGNAL-005, LLR-SIGNAL-007 | N | N1 66 (kendi) ve 64 (karşı); kendi algılayıcı geçersiz olur, 10 çevrim | İlk çevrimden itibaren 64; arıza 5. çevrimde; sinyal hep geçerli |
| TC-SIGNAL-007 | LLR-SIGNAL-003, LLR-SIGNAL-005 | R | Bir N1 algılayıcısı 5 çevrim geçersiz, sonra 64'te takılı; diğeri 63'ten 30'a iner (iki algılayıcı için de) | Takılı algılayıcı arızalı kalır ve kullanılmaz; sinyal sağlam algılayıcıyı izler; uyuşmazlık yok |
| TC-SIGNAL-008 | LLR-SIGNAL-004 | N | Motor kapalıyken arızalı algılayıcı yeniden iyi, 99 ve 100 çevrim | 99'da arızalı ve kullanılmaz, 100'de sağlam ve seçilir |
| TC-SIGNAL-009 | LLR-SIGNAL-004, LLR-SIGNAL-009 | N | Motor çalışırken bütün algılayıcılar arızalı; sonra eski değerden uzak, aralarında tam tolerans kadar fark olan iyi örnekler | 99. çevrimde geçersiz ve eski değer; 100. çevrimde geçerli ve yeni değer |
| TC-SIGNAL-010 | LLR-SIGNAL-004 | R | İki N1 algılayıcısı da arızalı; fark 3,01 (iki yönde); yalnızca biri geçerli; 99 iyi çevrimden sonra bir çevrim kesinti | Hiçbirinde sinyal geri gelmez |
| TC-SIGNAL-011 | LLR-SIGNAL-006 | N | Her sinyalde iki örnek arasında 2 birim fark, iki yönde; eşit örnekler | N1, N2, ITT'de büyük, PS3, TLA'da küçük olan |
| TC-SIGNAL-012 | LLR-SIGNAL-007 | N | N1 ve TLA'da yalnızca bir algılayıcı geçerli; geçerli olan, seçim kuralına göre seçilmeyecek olan | Geçerli olanın değeri |
| TC-SIGNAL-013 | LLR-SIGNAL-008, LLR-SIGNAL-009 | N | İki N2 algılayıcısı da geçersiz, 10 çevrim | Değer 82'de kalır; 4. çevrime kadar geçerli, 5.'den sonra geçersiz |
| TC-SIGNAL-014 | LLR-SIGNAL-010, LLR-SIGNAL-009 | N | Her sinyalde fark tam tolerans (200 çevrim), 0,01 fazlası (4 ve 5 çevrim), yeniden tolerans (99 ve 100 çevrim) | Toleransta uyuşmazlık yok; 5. çevrimde kesin; 100 iyi çevrimden sonra kalkar. Bu sürede yalnızca PS3 geçersiz |
| TC-SIGNAL-015 | LLR-SIGNAL-010 | R | Bir ITT algılayıcısı 700'e sıçrar (izin verilen adımdan büyük), 20 çevrim | O algılayıcı arızalı, uyuşmazlık yok |
| TC-SIGNAL-016 | LLR-SIGNAL-011 | N | Sırayla her sinyalin iki algılayıcısı geçersiz, 5 çevrim | Yalnızca o sinyal geçersiz |

### 3.3 overspeed (`test/test_overspeed.c`)

Başlangıç: N1 %88, N2 %93, iki algılayıcı eşit.

| Test durumu | Gereksinim | Tür | Girdiler | Beklenen sonuç |
|---|---|---|---|---|
| TC-OVERSPEED-001 | LLR-OVERSPEED-001 | N | Bellek 1 ile doldurulur, `overspeedInit` | Sayaçlar 0, üç bayrak false |
| TC-OVERSPEED-002 | LLR-OVERSPEED-003, LLR-OVERSPEED-005, LLR-OVERSPEED-009 | N | Her mil için: tam sınırda 10 çevrim; sınırın bir üstünde 2, 3 ve 13 çevrim | Tam sınırda ve 2 çevrimde istek yok; 3. çevrimde istek; o milin sayacı 3'te kalır, diğerininki 0 |
| TC-OVERSPEED-003 | LLR-OVERSPEED-005 | N | Beş kez 2 çevrim üstünde, 1 çevrim sınırda; 2 çevrim N1, ardından 2 çevrim N2 üstünde | İstek yok; mil sayaçları toplanmaz |
| TC-OVERSPEED-004 | LLR-OVERSPEED-003 | N | Her milde yalnızca bir algılayıcı 130, diğeri 90 (iki yönde), 10 çevrim | İstek yok |
| TC-OVERSPEED-005 | LLR-OVERSPEED-002 | N | Bir algılayıcı 110; diğeri tam 20, 20'nin bir altı, 0 | 20'de istek yok; altında ve 0'da 3. çevrimde istek |
| TC-OVERSPEED-006 | LLR-OVERSPEED-002, LLR-OVERSPEED-003 | R | Bir algılayıcı geçersiz ya da NaN, diğeri 110; hiçbiri kullanılamıyor | İlk iki durumda istek, sonuncuda yok |
| TC-OVERSPEED-007 | LLR-OVERSPEED-006, LLR-OVERSPEED-008, LLR-OVERSPEED-009 | N | CRANK, LIGHT, ACCEL, RUN, ABORT modlarında aşırı devir; ardından hız 0, 1000 çevrim; sonra OFF | İstek kilitlenir ve sürer; OFF'ta kalkar |
| TC-OVERSPEED-008 | LLR-OVERSPEED-006, LLR-OVERSPEED-009 | N | OFF modunda aşırı devir, sonra normal hız | İstek var ama kilitlenmez; hız düşünce kalkar |
| TC-OVERSPEED-009 | LLR-OVERSPEED-004, LLR-OVERSPEED-005, LLR-OVERSPEED-009 | N | TEST modunda gerçek hız 0; sonra CRANK | 3. çevrimde istek, iki sayaç da 3, kilitlenme yok; CRANK'te istek yok, sayaçlar 0 |
| TC-OVERSPEED-010 | LLR-OVERSPEED-006, LLR-OVERSPEED-007 | N | OFF'ta akım yok; TEST'te 3 çevrim akımsız, sonra akım var; RUN; OFF | Akım görülünce sınama başarılı; OFF'a kadar öyle kalır |
| TC-OVERSPEED-011 | LLR-OVERSPEED-006, LLR-OVERSPEED-007 | R | Sınamadan önce akım var; sınamada akım hiç yok; akım yalnızca istekten önce var; yalnızca bir mil 3. çevrimine ulaşmış; başka modda gerçek aşırı devir | Hiçbirinde sınama başarılı sayılmaz; iki mil de 3'e ulaşınca başarılı |

### 3.4 engine_mode (`test/test_mode.c`)

Başlangıç: istenen mod, hiçbir geçiş koşulu sağlanmıyor, yakıt açılışındaki ITT 100 °C.

| Test durumu | Gereksinim | Tür | Girdiler | Beklenen sonuç |
|---|---|---|---|---|
| TC-MODE-001 | LLR-MODE-001 | N | Bellek doldurulur, `modeInit` | OFF, neden yok, sayaç 0, ITT 0 |
| TC-MODE-002 | LLR-MODE-002 | N | Yedi modun her birinde ana anahtar kapalı | OFF, neden değişmez |
| TC-MODE-003 | LLR-MODE-003 | N | OFF'ta üç koşul da var; koşulların her biri tek tek yok | Üçü varken TEST ve neden silinir; biri eksikken OFF |
| TC-MODE-004 | LLR-MODE-006 | N | TEST'te sınama ilk çevrimden itibaren başarılı; 49 ve 50 çevrim | 49'da TEST, 50'de CRANK |
| TC-MODE-005 | LLR-MODE-006, LLR-MODE-011 | N | TEST'te sınama başarısız; 49 ve 50 çevrim | 49'da TEST, 50'de ABORT (sınama) |
| TC-MODE-006 | LLR-MODE-007 | N | CRANK'te N2 20'nin bir altı, sonra 20; ITT 150, sonra 140 | Altında CRANK; 20'de LIGHT, saklanan ITT 140 |
| TC-MODE-007 | LLR-MODE-011 | N | CRANK, LIGHT, ACCEL'de amaç gerçekleşmiyor; 1999/2000, 999/1000, 5999/6000 çevrim | Son çevrimden önce aynı mod, son çevrimde ABORT (dönmedi, alev yok, asılı kaldı) |
| TC-MODE-008 | LLR-MODE-008 | N | LIGHT'ta ITT 150'nin bir altı, sonra 150 | LIGHT, sonra ACCEL |
| TC-MODE-009 | LLR-MODE-009 | N | ACCEL'de N2 58'in bir altı, sonra 58 | ACCEL, sonra RUN |
| TC-MODE-010 | LLR-MODE-010 | N | TEST, CRANK, LIGHT, ACCEL'de ITT 600, sonra bir üstü | 600'de mod değişmez, üstünde ABORT (sıcak) |
| TC-MODE-011 | LLR-MODE-010 | R | Aynı dört modda ITT geçersiz | ABORT (sıcak) |
| TC-MODE-012 | LLR-MODE-012 | N | RUN'da N2 50, sonra bir altı | RUN, sonra ABORT (alev söndü) |
| TC-MODE-013 | LLR-MODE-012 | R | RUN'da ITT 1200 ve geçersiz, PS3 ve TLA geçersiz, kanal yedekte; 10 000 çevrim | RUN sürer |
| TC-MODE-014 | LLR-MODE-004 | N | Yedi modun her birinde kanal FAILED | OFF ve ABORT değişmez, diğerlerinde ABORT (kontrol yok) |
| TC-MODE-015 | LLR-MODE-005 | N | Yedi modun her birinde aşırı devir isteği | OFF, TEST ve ABORT değişmez, diğerlerinde ABORT (aşırı devir) |
| TC-MODE-016 | LLR-MODE-013 | R | Mod değeri 7 ve 127 | ABORT (mod bozuk) |
| TC-MODE-017 | LLR-MODE-014 | N | ABORT'ta diğer bütün geçiş koşulları var, 10 000 çevrim; sonra ana anahtar kapalı | ABORT ve neden değişmez; anahtarla OFF |
| TC-MODE-018 | LLR-MODE-018 | N | ACCEL'de bütün koşullar aynı anda, sonra ilk koşul birer birer kaldırılır; son izinli çevrimde amaç gerçekleşir; CRANK'te sonraki modun koşulu da var | Sırayla OFF, ABORT (kontrol yok), ABORT (aşırı devir), ABORT (sıcak); süre aşımı yerine RUN; bir çağrıda tek geçiş |
| TC-MODE-019 | LLR-MODE-015, LLR-MODE-016 | N | `modeTrack`: CRANK 210 °C, LIGHT 230 °C, RUN 480 °C; LIGHT'ta 900 çevrimden sonra yeniden izleme | Mod izlenir; saklanan ITT 210, 210, 480; süre baştan başlar (999'da LIGHT, 1000'de ABORT) |
| TC-MODE-020 | LLR-MODE-017 | N | Yedi mod; ACCEL'de N2 45'in bir altı ve 45 | DTF1-SRD Tablo M-1'deki komutlar |
| TC-MODE-021 | LLR-MODE-017 | R | Mod değeri 7 ve 127 | Üç komut da kapalı |

### 3.5 fuel_control (`test/test_fuel.c`)

Başlangıç: yakıt 300 kg/h, hızlar sabit, N1 %87, N2 %90, ITT 700 °C, PS3 1500 kPa, TLA 60 derece (istek %88). İzin verilen fark 0,001 kg/h.

| Test durumu | Gereksinim | Tür | Girdiler | Beklenen sonuç |
|---|---|---|---|---|
| TC-FUEL-001 | LLR-FUEL-001 | N | Bellek doldurulur, `fuelInit` | Yakıt ve hızlar 0 |
| TC-FUEL-002 | LLR-FUEL-002 | N | OFF, TEST, CRANK, ABORT | 0 |
| TC-FUEL-003 | LLR-FUEL-002 | R | Mod değeri 7 ve 127 | 0 |
| TC-FUEL-004 | LLR-FUEL-003 | N | LIGHT | 40 |
| TC-FUEL-005 | LLR-FUEL-004 | N | ACCEL; N2 = 10, 20, 30, 40, 49, 58, 70 | 45, 45, 55, 65, 80, 95, 95 |
| TC-FUEL-006 | LLR-FUEL-005 | N | 11 kol açısı (-2 … 82); N1 isteğin %1 altında ve üstünde | Yakıt 0,25 artar ve 0,25 azalır |
| TC-FUEL-007 | LLR-FUEL-009 | N | N1 ±0,1 ve N2 ±0,2 değişir | 300,25 ∓ 1,6 ve 300,25 ∓ 2,0 |
| TC-FUEL-008 | LLR-FUEL-008 | N | N1 hatası %28 (+7); N2 = 93, 95, 100,5, 101, 103 | 307; 306; 300,5; 300; 298 |
| TC-FUEL-009 | LLR-FUEL-008 | N | N1 hatası %28; ITT = 760, 850, 860, 885; üç sınır aynı anda (iki birleşim) | 307; 300,8; 300; 298; en küçük adım: 297,5 ve 297 |
| TC-FUEL-010 | LLR-FUEL-007, LLR-FUEL-008 | R | ITT geçersiz ve 1100; istek 100 (N1 84), istek 72 (N1 73) | İstek 85'e iner: 300,25; küçük istek değişmez: 299,75; ITT sınırı uygulanmaz |
| TC-FUEL-011 | LLR-FUEL-006 | R | TLA geçersiz, N1 29 | İstek 28: 299,75 |
| TC-FUEL-012 | LLR-FUEL-010 | N | PS3 800; N2 = 45 … 100,5 arasında 9 nokta; yakıt üst oranın hemen altında | En çok oran × 800 (Tablo F-3); oranın altındayken adım geçerli |
| TC-FUEL-013 | LLR-FUEL-010 | N | Kol rölantide, PS3 1500; yakıt 151 ve 170 | En az 150; üstündeyken adım geçerli |
| TC-FUEL-014 | LLR-FUEL-011 | R | PS3 geçersiz ve 10 kPa; N1 isteğin %28, %4, %1 altında ve %2 üstünde; hız değişimi; yakıt 52 iken kol rölantide | Artış en çok 1; azalma sınırsız; sönümleme sürer; en az 50 |
| TC-FUEL-015 | LLR-FUEL-012 | N | Yakıt 599,9; PS3 100 kPa (oran sınırı 40 kg/h) | 600; 50 (50 kg/h oran sınırından önceliklidir) |
| TC-FUEL-016 | LLR-FUEL-008, LLR-FUEL-010 | N | Oran sınırında 500 çevrim, N1 hatası büyük; sonra kol geri çekilir | 320'de kalır; ilk çevrimde azalır (320 - 0,55) |
| TC-FUEL-017 | LLR-FUEL-013 | N | OFF, LIGHT, ACCEL, RUN'da `fuelUpdate`; `fuelTrack` | O çevrimin N1 ve N2 değerleri saklanır |
| TC-FUEL-018 | LLR-FUEL-014 | N | `fuelTrack` ile 0, 40, 600 | Aynı değerler |
| TC-FUEL-019 | LLR-FUEL-014 | R | -1, 601, NaN, ±sonsuz | 0, 600, 0, 600, 0 |
| TC-FUEL-020 | LLR-FUEL-015 | N | N1 90'da (yanlış yüksek), istek 28; N2 = 95, 57, 56, 55, 52 | 284,5; 299; 300; 301; 304 |
| TC-FUEL-021 | LLR-FUEL-015 | N | N2 125 ya da ITT 1200 (yanlış yüksek); N1 = 26, 25, 24, 23 | 299,75; 300; 300,25; 300,5 |
| TC-FUEL-022 | LLR-FUEL-015, LLR-FUEL-010, LLR-FUEL-011 | R | Taban +6 isterken oran sınırı 272; taban +6 isterken PS3 geçersiz | 272; 301 |

### 3.6 channel_control (`test/test_channel.c`)

Kullanılmaması gereken bilgi kaynağı (CCDL ya da kablolu bit) her durumda ters değeri verir.

| Test durumu | Gereksinim | Tür | Girdiler | Beklenen sonuç |
|---|---|---|---|---|
| TC-CHANNEL-001 | LLR-CHANNEL-001 | N | Arıza yok; 24 bitin her biri tek başına | 10, 11, 22 FAILED; 0, 2, 4, 6, 8, 23 DEGRADED; diğerleri GOOD |
| TC-CHANNEL-002 | LLR-CHANNEL-001 | N | FAILED ve DEGRADED bitleri birlikte; etkisiz bütün bitler | FAILED; GOOD |
| TC-CHANNEL-003 | LLR-CHANNEL-003 | N | Sağlık FAILED, diğer girdilerin 48 birleşimi | Kontrolde değil |
| TC-CHANNEL-004 | LLR-CHANNEL-003, LLR-CHANNEL-004 | N | Önceki çevrimin sağlığı GOOD, bu çevrimin GOOD ve FAILED | Kontrolde; kontrolde değil |
| TC-CHANNEL-005 | LLR-CHANNEL-004 | N | CCDL sağlam, sağlıklar farklı: 4 çift, kontrol bilgilerinin ve kanalın 8 birleşimi | Sağlığı iyi olan kontrolde |
| TC-CHANNEL-006 | LLR-CHANNEL-005, LLR-CHANNEL-006 | N | CCDL sağlam, sağlıklar aynı: iki kanal için dört kontrol birleşimi | A: kontroldeyse ya da kimse yoksa; B: kontroldeyse ve A değilse |
| TC-CHANNEL-007 | LLR-CHANNEL-002, LLR-CHANNEL-005, LLR-CHANNEL-007 | N | CCDL yok; iki kanal, karşı sağlığın üç değeri, dört kontrol birleşimi | A: kontroldeyse ya da karşı yoksa; B: yalnızca karşı yoksa. Karşı sağlık etkisiz |
| TC-CHANNEL-008 | LLR-CHANNEL-002, LLR-CHANNEL-007 | R | Tek yönlü hat: bu kanal alıyor, karşı kanal alamıyor; kendi sağlığı daha iyi | Daha iyi sağlık kontrol vermez, kablolu bit geçerlidir |

### 3.7 eec_app (`test/test_app.c`)

Başlangıç: istenen kanal, istenen mod, kontrolde ya da yedekte, bütün algılayıcılar sağlam, N1 %88, yakıt 374 kg/h.

| Test durumu | Gereksinim | Tür | Girdiler | Beklenen sonuç |
|---|---|---|---|---|
| TC-APP-001 | LLR-APP-001 | N | Bellek 0 ve 1 ile doldurulur, `eecAppInit`, kanal A ve B | Dört modülün durumu hazır; `ownData` FAILED, OFF, 0, false, false; kanal saklanır; valf arızası yok |
| TC-APP-002 | LLR-APP-002 | N | RUN'da ana anahtar kapanırken N1 88'den 50'ye sıçrar; RUN'da iki N2 örneği 93'ten 110'a sıçrar | Sıçrama OFF'un ikinci çevriminde kabul edilir; koruma ham örnekle 3. çevrimde tetikler, mod aynı çevrimde ABORT, seçilen N2 93'te kalır |
| TC-APP-003 | LLR-APP-003 | N | Valf arızası 1 çevrim, 1000 çevrim sağlam, OFF; OFF'ta arıza | Bit 23 OFF'a kadar kalır; OFF'ta yalnızca arıza sürerken |
| TC-APP-004 | LLR-APP-004 | N | Arıza yok; 10 algılayıcının her biri; 5 sinyalin kaybı ve uyuşmazlığı; CCDL; platform | Tablo D-1'deki tam değer. PS3 uyuşmazlığında 13. bit de |
| TC-APP-005 | LLR-APP-004 | N | Sınama geçilmemiş, yedi mod; sınama geçilmemişken valf arızası | Bit 20 yalnızca TEST'ten sonraki modlarda; iki bit birlikte |
| TC-APP-006 | LLR-APP-005, LLR-APP-006, LLR-APP-008 | N | Yedek kanal: karşı kanal LIGHT, 40 kg/h, sonra ACCEL; kendisi FAILED olur | Mod ve yakıt izlenir; LIGHT'ta saklanan ITT değişmez; FAILED'da kendi modu ABORT, yakıt yine izlenir |
| TC-APP-007 | LLR-APP-005, LLR-APP-008 | R | Yedek kanal: karşı veri geçersiz ve OFF gösteriyor; veri geçerli ama karşı kanal kontrolde değil (yeniden başlamış) | Kendi modu RUN sürer, yakıt 374'te kalır |
| TC-APP-008 | LLR-APP-007, LLR-APP-009 | N | CRANK'te N2 yakıt açma hızının üstünde | Aynı çevrimde LIGHT, üç komut açık, yakıt 40 |
| TC-APP-009 | LLR-APP-009 | N | Yedekte CRANK, LIGHT, ACCEL, RUN; kontrolde RUN | Yedekte bütün komutlar kapalı ve 0; kontrolde valf açık, yakıt 374 |
| TC-APP-010 | LLR-APP-010 | N | Yedek kanalda ve FAILED yedek kanalda aşırı devir | 3. çevrimde bobin komutu |
| TC-APP-011 | LLR-APP-011 | N | Kendi PS3 algılayıcısı arızalı; CCDL kesilir; kontrol alınır; N2 49 | `ownData`: DEGRADED, mod, yakıt, `isReceiving`, kontrol kararı aynı çevrimde; neden yok, sonra alev söndü |
