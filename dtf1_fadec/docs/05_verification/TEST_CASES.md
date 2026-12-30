# DTF-1 EEC Uygulama Yazılımı: Test Durumları ve Prosedürleri (SVCP)

| Doküman no | Sürüm | Tarih | DO-178C | Kontrol kategorisi |
|---|---|---|---|---|
| DTF1-SVCP | 1.5 | 2026-12-30 | 11.13 | CC1 |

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
| TC-SIGNAL-013 | LLR-SIGNAL-008, LLR-SIGNAL-009 | R | İki N2 algılayıcısı da geçersiz, 10 çevrim | Değer 82'de kalır; 4. çevrime kadar geçerli, 5.'den sonra geçersiz |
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
| TC-MODE-003 | LLR-MODE-003 | N | OFF'ta beş koşul da var; her biri tek tek yok; ITT 250 ve bir üstü, N2 50 ve bir üstü | Beşi varken TEST ve neden silinir; biri eksikken OFF |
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
| TC-MODE-019 | LLR-MODE-015, LLR-MODE-016 | N | `modeTrack`: CRANK 210 °C, LIGHT 230 °C, RUN 480 °C, ABORT (alev söndü); LIGHT'ta 900 çevrimden sonra yeniden izleme | Mod ve neden izlenir, eski neden silinir; saklanan ITT 210, 210, 480; süre baştan başlar (999'da LIGHT, 1000'de ABORT) |
| TC-MODE-020 | LLR-MODE-017 | N | Yedi mod | DTF1-SRD Tablo M-1'deki komutlar |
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
| TC-FUEL-008 | LLR-FUEL-008 | N | N1 hatası %28 (+7); N2 = 93, 95, 100,5, 100,8, 103 | 307; 305,8; 300,3; 300; 297,8 |
| TC-FUEL-009 | LLR-FUEL-008 | N | N1 hatası %28; ITT = 760, 850, 858, 885; üç sınır aynı anda (iki birleşim) | 307; 300,64; 300; 297,84; en küçük adım: 297,5 ve 296,8 |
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
| TC-CHANNEL-001 | LLR-CHANNEL-001 | N | Arıza yok; 24 bitin her biri tek başına | 10, 11, 22 FAILED; 23 VALVE_FAULT; 0, 2, 4, 6, 8 DEGRADED; diğerleri GOOD |
| TC-CHANNEL-002 | LLR-CHANNEL-001 | N | FAILED ile diğer bitler; yakıt valfi ile kendi algılayıcılarının hepsi; yalnızca bu algılayıcılar; etkisiz bütün bitler | FAILED; VALVE_FAULT; DEGRADED; GOOD |
| TC-CHANNEL-003 | LLR-CHANNEL-003 | N | Sağlık FAILED, diğer girdilerin 64 birleşimi | Kontrolde değil |
| TC-CHANNEL-004 | LLR-CHANNEL-003, LLR-CHANNEL-004 | N | Önceki çevrimin sağlığı GOOD, bu çevrimin GOOD ve FAILED | Kontrolde; kontrolde değil |
| TC-CHANNEL-005 | LLR-CHANNEL-004 | N | CCDL sağlam, sağlıklar farklı: 7 çift, kontrol bilgilerinin ve kanalın 8 birleşimi | Sağlığı iyi olan kontrolde |
| TC-CHANNEL-006 | LLR-CHANNEL-005, LLR-CHANNEL-006 | N | CCDL sağlam, sağlıklar aynı: iki kanal için dört kontrol birleşimi | A: kontroldeyse ya da kimse yoksa; B: kontroldeyse ve A değilse |
| TC-CHANNEL-007 | LLR-CHANNEL-002, LLR-CHANNEL-005, LLR-CHANNEL-007 | N | CCDL yok; iki kanal, karşı sağlığın dört değeri, dört kontrol birleşimi | A: kontroldeyse ya da karşı yoksa; B: yalnızca karşı yoksa. Karşı sağlık etkisiz |
| TC-CHANNEL-008 | LLR-CHANNEL-002, LLR-CHANNEL-007 | R | Tek yönlü hat: bu kanal alıyor, karşı kanal alamıyor; kendi sağlığı daha iyi | Daha iyi sağlık kontrol vermez, kablolu bit geçerlidir |

### 3.7 eec_app (`test/test_app.c`)

Başlangıç: istenen kanal, istenen mod, kontrolde ya da yedekte, bütün algılayıcılar sağlam, N1 %88, yakıt 374 kg/h.

| Test durumu | Gereksinim | Tür | Girdiler | Beklenen sonuç |
|---|---|---|---|---|
| TC-APP-001 | LLR-APP-001 | N | Bellek 0 ve 1 ile doldurulur, `eecAppInit`, kanal A ve B | Dört modülün durumu hazır; `ownData` FAILED, OFF, 0, false, false, neden yok; kanal saklanır; valf arızası yok |
| TC-APP-002 | LLR-APP-002 | N | RUN'da ana anahtar kapanırken N1 88'den 50'ye sıçrar; RUN'da iki N2 örneği 93'ten 110'a sıçrar | Sıçrama OFF'un ikinci çevriminde kabul edilir; koruma ham örnekle 3. çevrimde tetikler, mod aynı çevrimde ABORT, seçilen N2 93'te kalır |
| TC-APP-003 | LLR-APP-003 | N | Valf arızası 1 çevrim, 1000 çevrim sağlam, OFF; OFF'ta arıza | Bit 23 OFF'a kadar kalır; OFF'ta yalnızca arıza sürerken |
| TC-APP-004 | LLR-APP-004 | N | Arıza yok; 10 algılayıcının her biri; 5 sinyalin kaybı ve uyuşmazlığı; CCDL; platform | Tablo D-1'deki tam değer. PS3 uyuşmazlığında 13. bit de |
| TC-APP-005 | LLR-APP-004 | N | Sınama geçilmemiş, yedi mod; sınama geçilmemişken valf arızası | Bit 20 yalnızca TEST'ten sonraki modlarda; iki bit birlikte |
| TC-APP-006 | LLR-APP-005, LLR-APP-006, LLR-APP-008 | N | Yedek kanal: karşı kanal LIGHT, 40 kg/h, sonra ACCEL, sonra ABORT (sıcak); kendisi FAILED olur | Mod, neden ve yakıt izlenir; LIGHT'ta saklanan ITT değişmez; FAILED'da kendi modu ABORT, yakıt yine izlenir |
| TC-APP-007 | LLR-APP-005, LLR-APP-008 | R | Yedek kanal: karşı veri geçersiz ve OFF gösteriyor; veri geçerli ama karşı kanal kontrolde değil (yeniden başlamış) | Kendi modu RUN sürer, yakıt 374'te kalır |
| TC-APP-008 | LLR-APP-007, LLR-APP-009 | N | CRANK'te N2 yakıt açma hızının üstünde | Aynı çevrimde LIGHT, üç komut açık, yakıt 40 |
| TC-APP-009 | LLR-APP-009 | N | Yedekte CRANK, LIGHT, ACCEL, RUN; kontrolde RUN | Yedekte bütün komutlar kapalı ve 0; kontrolde valf açık, yakıt 374 |
| TC-APP-010 | LLR-APP-010 | N | Yedek kanalda ve FAILED yedek kanalda aşırı devir | 3. çevrimde bobin komutu |
| TC-APP-011 | LLR-APP-011 | N | Kendi PS3 algılayıcısı arızalı; CCDL kesilir; kontrol alınır; N2 49 | `ownData`: DEGRADED, mod, yakıt, `isReceiving`, kontrol kararı aynı çevrimde; neden yok, sonra alev söndü |

## 4. HLR testleri

Bu testler yalnızca `eecAppInit()`, `eecAppStep()`, girdiler ve çıktıları kullanır; modüllerin içine bakmaz. Gereksinimlerden yazılmıştır ve tasarım değişse de geçerlidir.

### 4.1 Tek kanal (`test/test_hlr.c`)

Başlangıç durumları:

| Ad | Durum |
|---|---|
| Kapalı | A kanalı açılmış, 100 çevrim iyi örnek, ana anahtar kapalı, karşı kanal GOOD ve yedekte |
| Mod adı | Kapalı durumdan normal çalıştırmayla o moda gelinmiş (ABORT'a alev sönmesiyle) |
| Seyir | RUN; N1 %80, N2 %90, PS3 1400 kPa, TLA 50 derece (istek %80), yakıt 290 – 330 kg/h, hiçbir sınır devrede değil |

Her testte bobin akımı, aksi yazılmadıkça komutu bir çevrim sonra izler. Yakıt komutu için izin verilen fark 0,01 kg/h'dir; "tam" yazan sonuçlarda sıfırdır.

| Test durumu | Gereksinim | Tür | Girdiler | Beklenen sonuç |
|---|---|---|---|---|
| TC-HLR-001 | HLR-GEN-001, HLR-MOD-002 | N | Seyir; ana anahtar kapatılır, 1 çevrim | Aynı çağrıda mod OFF, bütün komutlar kapalı |
| TC-HLR-002 | HLR-GEN-002 | N | Motor çalışırken kanal yeniden başlar; bellek 0xFF ve 0x43 ile dolu | İlk çevrimde mod OFF, kontrolde değil, bütün komutlar kapalı, yakıt tam 0, neden yok, sağlık FAILED |
| TC-HLR-003 | HLR-SIG-012, HLR-CHN-003, HLR-CHN-005 | N | Açılıştan sonra 99, 100 ve 101 çevrim iyi örnek | 99'da bütün algılayıcılar arızalı; 100'de arıza yok; 101'de kontrolde |
| TC-HLR-004 | HLR-SIG-002, HLR-SIG-010 | N | Kapalı; her sinyalde aralığın iki ucu, alt ucun bir altı, üst ucun bir üstü, 5 çevrim | Uçlarda arıza yok; dışında o algılayıcı arızalı; ikisi de arızalıyken sinyal kayıp |
| TC-HLR-005 | HLR-SIG-002 | R | ACCEL; her sinyalde NaN ve geçersiz işaretli örnek, 5 çevrim | Yalnızca o algılayıcı arızalı |
| TC-HLR-006 | HLR-SIG-003, HLR-SIG-004 | N | ACCEL; her sinyalde tam en büyük değişim, 10 çevrim; sonra 0,01 fazlası | Tam değişimde arıza yok; fazlasında 4. çevrimde yok, 5. çevrimde arıza |
| TC-HLR-007 | HLR-SIG-004 | N | ACCEL; N2'nin bir algılayıcısı 4 ve 5 çevrim hatalı; 6000 çevrim boyunca 20 ve 22 çevrimde bir hatalı | 4'te arıza yok, 5'te var; 1/20'de arıza bulunur, 1/22'de bulunmaz |
| TC-HLR-008 | HLR-SIG-005 | N | ACCEL; algılayıcı 5 çevrim hatalı, sonra 1000 çevrim iyi; ana anahtar kapalı, 99 ve 100 çevrim | Çalışırken arıza kalır; OFF'ta 100. iyi çevrimde kalkar |
| TC-HLR-009 | HLR-SIG-006 | N | Seyir; ITT, PS3, TLA'nın iki algılayıcısı arızalı; sonra tolerans + 0,01 fark (300 çevrim), tam tolerans (99 ve 100 çevrim) | Tolerans dışında sinyal kayıp kalır; toleransta 100. çevrimde geri gelir |
| TC-HLR-010 | HLR-SIG-001, HLR-SIG-007 | N | Her sinyalde iki algılayıcı farklı; seçilen değer yakıt komutundan ya da moddan okunur | N1, N2, ITT'de büyük; PS3, TLA'da küçük olan kullanılır |
| TC-HLR-011 | HLR-SIG-008, HLR-SIG-009, HLR-SIG-010, HLR-CHN-002, HLR-STA-002 | N | ACCEL; N2'nin yalnızca bir algılayıcısı iyi; sonra ikisi de geçersiz | Aynı çevrimde iyi olan kullanılır; sonra son değer korunur; 5. çevrimde sinyal kayıp, kanal FAILED, komutlar kapalı |
| TC-HLR-012 | HLR-SIG-011, HLR-SIG-010 | N | ACCEL; her sinyalde fark tam tolerans (200 çevrim), 0,01 fazlası (4 ve 5 çevrim), yeniden tolerans (99 ve 100 çevrim) | 5. çevrimde uyuşmazlık, 100. iyi çevrimde kalkar; yalnızca PS3 aynı sürede kayıp |
| TC-HLR-013 | HLR-OSP-001 | N | Seyir; N1 107 ve N2 106 (4 çevrim); her biri için bir üst değer (2 ve 3 çevrim); açılışta N2 110 | Tam sınırda komut yok; üstünde 3. çevrimde bobin komutu; açılışta da 3. çevrimde |
| TC-HLR-014 | HLR-OSP-002 | R | Seyir; bir algılayıcı 129, diğeri doğru (300 çevrim); diğeri 0; 19,9; geçersiz; tam 20; hiçbiri kullanılamıyor | Doğru algılayıcı varken komut yok, motor çalışır; diğeri kullanılamıyorken komut; 20 kullanılabilir; ikisi de yoksa komut yok |
| TC-HLR-015 | HLR-OSP-003, HLR-STA-003 | N | Yedek kanalda ve FAILED kanalda aşırı devir | 3. çevrimde bobin komutu |
| TC-HLR-016 | HLR-OSP-004, HLR-MOD-010, HLR-MOD-012 | N | Seyir; aşırı devir, sonra hız 0 (3000 çevrim), sonra ana anahtar kapalı | Komut ve ABORT (aşırı devir) sürer; OFF'ta kalkar |
| TC-HLR-017 | HLR-OSP-005, HLR-OSP-006, HLR-MOD-004 | N | TEST modu, sağlam bobin | 3. çevrimden 50. çevrime kadar bobin komutu; 50 çevrimden sonra CRANK; komut kalkar, arıza yok |
| TC-HLR-018 | HLR-OSP-006, HLR-MOD-004 | R | Bobin akımı hiç yok; yalnızca komuttan önce var; sürekli var | Üçünde de 50. çevrimde ABORT (sınama başarısız), komutlar kapalı |
| TC-HLR-019 | HLR-MOD-001 | N | Yedi mod; ACCEL'de ayrıca N2 58'in bir altı | Tablo M-1'deki valf, ateşleme ve starter komutları; ateşleme ve starter RUN moduna kadar açık |
| TC-HLR-020 | HLR-MOD-002 | N | OFF dışındaki altı modun her birinde ana anahtar kapatılır | 1 çevrimde OFF, komutlar kapalı |
| TC-HLR-021 | HLR-MOD-003 | N | Kapalı; anahtar kapalı; ITT kayıp (kanal kontrolde); kanal kontrolde değil; ITT 250'nin bir üstü; N2 50'nin bir üstü; her biri 100 çevrim. Sonra ITT 250, N2 50 | Mod OFF kalır; sınır değerlerinde TEST |
| TC-HLR-022 | HLR-MOD-005 | N | CRANK'te N2 20'nin bir altı, 20; 1999 ve 2000 çevrim | Altında CRANK, 20'de LIGHT; 2000. çevrimde ABORT (dönmedi) |
| TC-HLR-023 | HLR-MOD-006 | N | LIGHT'ta ITT artışı 49,9 ve 50 (15 °C'den ve 300 °C'den); 999 ve 1000 çevrim | 50'de ACCEL; 1000. çevrimde ABORT (alev yok), komutlar kapalı |
| TC-HLR-024 | HLR-MOD-007 | N | ACCEL'de N2 58'in bir altı, 58; 5999 ve 6000 çevrim | 58'de RUN; 6000. çevrimde ABORT (asılı kaldı), komutlar kapalı |
| TC-HLR-025 | HLR-MOD-008 | N | TEST, CRANK, LIGHT, ACCEL'de ITT 600, bir üstü; ITT'nin iki algılayıcısı geçersiz (4 ve 5 çevrim) | 600'de mod değişmez; üstünde ve sinyal kaybolunca ABORT (sıcak), komutlar kapalı |
| TC-HLR-026 | HLR-MOD-009 | N | Seyir; N2 50, bir altı | 50'de RUN; altında ABORT (alev söndü), komutlar kapalı |
| TC-HLR-027 | HLR-MOD-010 | N | CRANK, LIGHT, ACCEL, RUN'da aşırı devir | ABORT (aşırı devir) |
| TC-HLR-028 | HLR-MOD-011, HLR-MOD-012 | N | TEST … RUN modlarında platform arızası, karşı kanal da FAILED; sonra arıza kalkar, 1000 çevrim | 1 çevrimde ABORT (kontrol yok); arıza kalkınca da ABORT |
| TC-HLR-029 | HLR-MOD-012, HLR-MOD-015, HLR-STA-005 | N | ABORT'ta 6000 çevrim; anahtar kapalı 500 çevrim; anahtar açık | ABORT kalır; OFF'ta neden saklanır; TEST'e geçince silinir |
| TC-HLR-030 | HLR-MOD-013 | R | Seyir; 9 tek arıza (beş sinyal, yakıt valfi, CCDL, ITT 1190 °C, bobin akımı var), 1000 çevrim | RUN sürer, valf açık, kontrolde |
| TC-HLR-031 | HLR-MOD-014 | R | Yedek kanal karşı kanaldan tanımsız mod (9) alır, sonra kontrolü devralır | ABORT (mod bozuk), komutlar kapalı |
| TC-HLR-032 | HLR-FUE-001, HLR-FUE-002, HLR-FUE-003 | N | TEST, CRANK, LIGHT; ACCEL'de N2 15; 20; 30; 40; 49; 57,9 | Tam 0, 0, 40; Tablo F-1'e göre 45; 45; 55; 65; 80; 94,83 |
| TC-HLR-033 | HLR-FUE-004 | N | RUN; TLA 0 … 82 arasında 9 değer; N1 = istek, istek - 1, istek + 1 | Yakıt değişimi 0; +0,25; -0,25 kg/h: istek Tablo F-2'deki değerdir |
| TC-HLR-034 | HLR-FUE-009, HLR-FUE-010 | N | RUN; N2 50 … 100 arasında 6 değer, PS3 1000; N1 isteğin çok altında, sonra çok üstünde, 500 çevrim | Yakıt, Tablo F-3 oranı × 1000; sonra 100 kg/h |
| TC-HLR-035 | HLR-FUE-011 | N | RUN; PS3 2400 ve 100, yüksek ve düşük istek | Tam 600; tam 50 |
| TC-HLR-036 | HLR-FUE-012 | N | RUN; 10 s oran sınırında, sonra istek her çevrimde azalır | İstek N1'in üstündeyken yakıt sınırda; N1'in altına indiği çevrimde azalır |
| TC-HLR-037 | HLR-FUE-013 | N | RUN; ITT kayıp (son değer 1000), TLA 78; N1 84 ve 86; TLA 50, N1 79 | N1 %85'e göre kontrol edilir; küçük istek normal; ITT sınırı etkisiz |
| TC-HLR-038 | HLR-FUE-014, HLR-SIG-010 | N | RUN; PS3 kayıp: iki algılayıcı geçersiz ya da 51 kPa farklı; istek %100 | Artış 1 kg/h; yakıt PS3 sınırının üstüne çıkar; küçük artış ve azalma etkilenmez |
| TC-HLR-039 | HLR-FUE-015 | N | RUN; TLA kayıp; N1 29 ve 27 | Yakıt azalır; artar: istek %28 |
| TC-HLR-040 | HLR-CHN-001 | N | Seyir; her sinyalde karşı, kendi, iki algılayıcı arızalı; kendi TLA algılayıcısı, sonra yakıt valfi, sonra platform; CCDL | Tablo C-1: GOOD, DEGRADED; valfte VALVE_FAULT; N1 ve N2 kaybında ve platform arızasında FAILED |
| TC-HLR-041 | HLR-CHN-011 | N | Seyir; yakıt valfi arızası 1 çevrim, sonra 1000 çevrim yok; OFF | Arıza OFF'a kadar kalır |
| TC-HLR-042 | HLR-CHN-008, HLR-CHN-009, HLR-CHN-014, HLR-STA-002 | R | Yedek kanal: karşı mod ACCEL, yakıt 77, NaN, 1000; sonra CCDL kesilir | Mod ve yakıt (77, 0, 600) izlenir; komutlar kapalı; CCDL yokken kendi modu RUN ve son yakıt |
| TC-HLR-043 | HLR-STA-004 | N | Seyir; CCDL sağlam, sonra kesik | Gönderilen sağlık, mod, yakıt, kontrol ve alım bilgisi doğru; alım bilgisi false olur |
| TC-HLR-044 | HLR-STA-001 | N | Arızasız; platform arızası; uçuşta yeniden başlama; bütün arızalar birlikte | 0; bit 22; bit 20; 0x00F07FFF (kullanılmayan bitler 0) |
| TC-HLR-045 | HLR-CHN-002, HLR-CHN-005, HLR-CHN-007 | N | İki kanal birlikte; sağlıkları ve CCDL alımları 60 000 çevrim rastgele değişir | CCDL sağlamken ikisi birden kontrolde değil; aksi halde en çok 3 çevrim; hiçbiri en çok 2 çevrim; FAILED kanal kontrolde değil; 96 durumun hepsi görülür |
| TC-HLR-046 | HLR-CHN-003, HLR-CHN-004 | N | Sağlıklar aynı; kanal yeniden başlar; karşı sağlık kötüleşir; sonra bu kanalın sağlığı kötüleşir | Kontroldeki kalır; yeniden başlayan devralmaz; sağlığı iyi olan kontrolde |
| TC-HLR-047 | HLR-CHN-004, HLR-CHN-005, HLR-CHN-006, HLR-CHN-013 | N | CCDL yok, kablolu bit var ve yok, iki kanal; CCDL varken kablolu bit takılı | A: kontroldeyken bırakmaz; B: bırakır; CCDL varken kablolu bit etkisiz |
| TC-HLR-048 | HLR-CHN-012 | N | LIGHT modunun 9. saniyesinde kontrol bu kanala geçer | Yakıt 40 ile sürer; süre yeniden 1000 çevrim, sonra ABORT (alev yok) |
| TC-HLR-049 | HLR-FUE-016 | N | RUN; N1 24 ve 26, N2 55 ve 57; sırayla N1, N2 ve ITT hatası yakıtı azaltmak ister | Tabanın altında yakıt artar (+1; +0,25; +0,25), üstünde azalır; mod RUN |
| TC-HLR-050 | HLR-MOD-006, HLR-CHN-008 | N | Sıcak motor: yakıt 300 °C'de açılır; bu kanal LIGHT'ta devralır; ITT 349 ve 350 | 349'da LIGHT, 350'de ACCEL |
| TC-HLR-051 | HLR-CHN-008, HLR-MOD-015, HLR-STA-005 | N | Yedek kanal: karşı kanal ABORT (aşırı devir); kontrolü devralır; anahtar kapalı; sonraki çalıştırmayı karşı kanal yapar | Neden izlenir, devralınca ve OFF'ta kalır; karşı kanal TEST'e geçince neden yok |
| TC-HLR-052 | HLR-SIG-005, HLR-SIG-011, HLR-SIG-012, HLR-SIG-013 | N | Açılıştan sonra 60, 10 ve 99 iyi çevrim, bir hatalı çevrim, yeniden iyi; TLA uyuşmazlığında 50 iyi çevrim, bir hatalı çevrim, yeniden iyi | Arıza sırayla 60., 100. ve 21. iyi çevrimde, uyuşmazlık 70. iyi çevrimde kalkar; bir önceki çevrimde kalkmaz |
| TC-HLR-053 | HLR-CHN-008, HLR-OSP-006, HLR-MOD-004, HLR-STA-001 | N | Çalıştırmayı karşı kanal yapar; TEST boyunca bu kanalın bobininde akım yok | Mod izlenir (CRANK), sağlık GOOD, durdurma nedeni yok, yalnızca 20. bit 1 |

### 4.2 İki kanal ve motor modeli (`test/test_loop.c`)

İki yazılım örneği, `test/engine_model.c` içindeki motor modeli ve OS davranışıyla kapalı çevrimde çalışır. Algılayıcı gürültüsü ASM-15'teki en büyük değerdedir. "Bozulmadı": 20 s sonra motor çalışıyor, tam bir kanal kontrolde, N1 isteğin ±%1'i içinde kaldı, en çok 1 kanal değişimi, hiçbiri kontrolde değil ≤ 5 çevrim, ikisi birden ≤ 3 çevrim. Ölçülen değerler DTF1-SVR'dedir.

| Test durumu | Gereksinim | Tür | Girdiler | Beklenen sonuç |
|---|---|---|---|---|
| TC-LOOP-001 | HLR-MOD-001, HLR-MOD-004, HLR-MOD-005, HLR-MOD-006, HLR-MOD-007, HLR-FUE-002, HLR-FUE-003 | N | Soğuk motor, ana anahtar açılır | RUN, 91 s'den kısa; ITT < 600; yedek kanal izler; N1 %28 ± 0,5; arıza yok |
| TC-LOOP-002 | HLR-FUE-004, HLR-FUE-005 | N | Kolun 9 konumu, her birinde 15 s sonra 5 s ölçüm | En büyük N1 hatası ≤ %0,5 |
| TC-LOOP-003 | HLR-FUE-006, HLR-FUE-007, HLR-FUE-008, HLR-FUE-018 | N | Kol 0,5 s'de 0'dan 78'e ve geri | %98'e ≤ 5 s; N1 ≤ %101; N2 ≤ %102; ITT ≤ 885; geri dönüşte N1 ≥ %27 |
| TC-LOOP-004 | HLR-FUE-007 | N | Motor aynı N2'de %5 az N1 verir; kalkış isteği | N2 geçişte ≤ %102, kararlı %100,3 – 101 |
| TC-LOOP-005 | HLR-FUE-008 | N | Motor 60 °C sıcak; kalkış isteği | ITT geçişte ≤ 885, kararlı 853 – 860 °C |
| TC-LOOP-006 | HLR-FUE-009, HLR-FUE-010 | N | Gürültüsüz; kol 0,3 s'de 78 ve 5 arasında 10 kez | Yakıt / PS3 oranı sınırların içinde; en az 50 çevrim üst sınırda |
| TC-LOOP-007 | HLR-SIG-002, HLR-SIG-003, HLR-SIG-004, HLR-SIG-008, HLR-CHN-010 | N | 10 algılayıcının her biri: aralığın alt ucu, üst ucu, gerçek değere yakın sabit, NaN (40 koşu) | Bozulmadı |
| TC-LOOP-008 | HLR-CHN-003, HLR-CHN-004, HLR-CHN-008, HLR-CHN-010, HLR-CHN-011, HLR-GEN-002 | N | Her kanal için: güç yok, platform arızası, valf sürücüsü arızası, yeniden başlama | Bozulmadı; kontrol sağlam kanalda; yeniden başlayan kanal RUN'ı devralır |
| TC-LOOP-009 | HLR-CHN-006, HLR-CHN-007, HLR-CHN-010, HLR-CHN-013 | N | CCDL iki yönde, yalnızca bir yönde kesik; sonra A kanalı arızalı | Kesintide kanal değişmez; sonra B kontrolde; bozulmadı |
| TC-LOOP-010 | HLR-CHN-006, HLR-CHN-007, HLR-CHN-013 | N | A kanalı alamıyor ve TLA algılayıcısı arızalı | Motor çalışır; ikisi birden ≤ 3, hiçbiri ≤ 2 çevrim |
| TC-LOOP-011 | HLR-CHN-004, HLR-CHN-011 | N | Yakıt valfi iki kanalda da arıza bildirir, 60 s | Tam 1 kanal değişimi, motor çalışır |
| TC-LOOP-012 | HLR-SIG-004, HLR-SIG-010, HLR-CHN-002, HLR-MOD-011, HLR-MOD-012 | N | N1'in ya da N2'nin iki algılayıcısı kayıp (NaN, 0), kararlı ve hızlanırken; sonra geri gelir, 60 s | Yakıt ≤ 150 ms'de kesik, önce artmaz; ABORT (kontrol yok), motor kapalı kalır |
| TC-LOOP-013 | HLR-FUE-013 | N | Kalkışta ITT kayıp | N1 %85 ± 0,5 |
| TC-LOOP-014 | HLR-FUE-014 | N | PS3 kayıp; kol 0,5 s'de 0'dan 78'e ve geri | %98'e ≤ 30 s; yakıt sınırın ≤ 0,9 katı; N1 %100 ve %28 ± 0,5 |
| TC-LOOP-015 | HLR-FUE-015 | N | Kalkışta TLA kayıp | N1 %28 ± 0,5 |
| TC-LOOP-016 | HLR-MOD-002, HLR-GEN-001 | N | Anahtar, açıldıktan 0,1; 2; 5; 10; 40 s sonra kapatılır | Motorda yakıt ≤ 50 ms'de sıfır; iki kanal OFF |
| TC-LOOP-017 | HLR-OSP-001, HLR-OSP-002, HLR-OSP-003, HLR-OSP-004, HLR-MOD-010 | N | Kalkışta yakıt valfi tam açık kalır; ayrıca A kanalı ölü; ayrıca bir N1 algılayıcısı 0 | N1 ve N2 < %115; motor durur; ABORT |
| TC-LOOP-018 | HLR-MOD-005, HLR-MOD-006, HLR-MOD-007, HLR-MOD-008, HLR-MOD-012 | N | Motor kilitli; alev almaz; asılı kalır; sıcak; sonra anahtar kapalı ve açık | Doğru nedenle ABORT, 60 s sonra iki kanalda da; sonra normal çalıştırma, iki kanalda da neden yok |
| TC-LOOP-019 | HLR-SIG-006 | N | ITT, PS3, TLA'nın iki algılayıcısı 100 ms bozuk, kol hareket ederken | Arıza kalkar; N1 %61 ve %100 ± 0,5 |
| TC-LOOP-020 | HLR-SIG-006 | N | PS3 iki algılayıcıda 0,2 s %60'a düşer (motor kompresörünün tıkanması), kol geri ve ileri | N1 %61 ve %100 ± 0,5, motor çalışır |
| TC-LOOP-021 | HLR-SIG-005 | N | N1 algılayıcısı %50'de takılı; motor 20 s %50'de, sonra rölantide; iki kanal için de | Takılı algılayıcı geri alınmaz; N1 %28 ± 0,5 |
| TC-LOOP-022 | HLR-CHN-004, HLR-CHN-005, HLR-CHN-008 | N | Kanallardan biri yalnız çalıştırır; diğeri sonra güç alır | Kontrol değişmez; sonradan gelen RUN'ı izler |
| TC-LOOP-023 | HLR-CHN-008, HLR-CHN-010, HLR-CHN-012 | N | A kanalı TEST, CRANK, LIGHT, ACCEL'de arızalanır | B çalıştırmayı tamamlar; ITT < 600 |
| TC-LOOP-024 | HLR-CHN-006, HLR-CHN-007, HLR-CHN-009, HLR-CHN-013 | N | CCDL çalıştırmadan önce ya da çalıştırma sırasında kesilir | A kontrolde, motor çalışır; ikisi birden ≤ 3 çevrim; B ABORT'a gitmez |
| TC-LOOP-025 | HLR-CHN-013, HLR-CHN-014 | R | İki arıza: CCDL kesik, büyük kol hareketi, sonra A kanalı ölü | B kontrolde, motor çalışır, N1 < %107 |
| TC-LOOP-026 | HLR-SIG-002, HLR-SIG-004, HLR-SIG-008, HLR-CHN-007, HLR-CHN-010 | N | 60 rastgele, saptanabilir tek arıza; rastgele kol konumu ve hareketi | Motor çalışır; ikisi birden ≤ 3, hiçbiri ≤ 2 çevrim; 20 s sonra N1 hatası ≤ %1; N1 ≤ %101; N2 ≤ %102 |
| TC-LOOP-027 | HLR-FUE-017, HLR-SIG-007 | N | 60 koşu: bir algılayıcı son değerinde kalır ya da aşağı ya da yukarı kayar; rastgele kol | Motor RUN'da; N1, isteği ≤ %2 aşar; N1 ≥ %20 |
| TC-LOOP-028 | HLR-SIG-010, HLR-FUE-014, HLR-FUE-017 | N | Bir PS3 algılayıcısı rölanti değerinde takılı; kalkış isteği; iki kanal için de | %98'e ≤ 30 s; oran sınırın ≤ 1,02 katı |
| TC-LOOP-029 | HLR-FUE-005 | R | ASM-15'teki gürültünün iki katı; rölanti, seyir, kalkış, 30 s | Arıza yok, kanal değişmez, N1 hatası ≤ %0,5 |
| TC-LOOP-030 | HLR-MOD-001, HLR-MOD-007 | R | Motor ACCEL modunda 1,6 – 3,0 %/s'lik ek bir frenle asılı kalır (8 koşu) | ABORT (asılı kaldı); her aç/kapa komutu bir kez açılır, bir kez kapanır |
| TC-LOOP-031 | HLR-MOD-003, HLR-MOD-006 | R | Ana anahtar 10 ms – 10 s kapatılıp açılır: beş gaz kolu açısında çalışan motorda (35 koşu), çalıştırmanın üç anında (21 koşu). Çalışan motorda iki kanal aynı anda yeniden başlar (5 koşu) | 25 s içinde RUN, ABORT yok; starter N2 > %50 iken devreye girmez |
| TC-LOOP-032 | HLR-CHN-001, HLR-CHN-003, HLR-CHN-010 | R | 60 derecede seyir; bir kanalın bir algılayıcısı, 5 s sonra diğer kanalın yakıt valfi sürücüsü arızalanır (5 sinyal, 2 kanal); 20 s sonra kol 20 dereceye çekilir | Algılayıcısı arızalı kanal devralır, tek kanal değişimi, N1 en çok %1 değişir; ardından N1 kolu izler: %50 ±1 |

## 5. Analizle doğrulanan gereksinimler

| Gereksinim | Neden test değil | Kanıt |
|---|---|---|
| HLR-GEN-003 (çalışma süresi) | Gerçek işlemci kartı yok; test yalnızca örnek alır, en uzun yolu göstermez | Nesne kodundaki en uzun yol ve QEMU'da sayılan komutlar: `reports/object.txt`; değerlendirme DTF1-SVR |
| HLR-GEN-004 (bellek) | Bellek kullanımı statiktir; bağlayıcı ve derleyici tam değeri verir | `reports/target.txt` |
| HLR-FUE-017 ve SYS-11 (tek arızada motor çalışır kalır) | Test edilir (TC-LOOP-007 … TC-LOOP-011, TC-LOOP-026, TC-LOOP-027). Ayrıca analiz edilir, çünkü testlerdeki koşu sayısı azdır | 10 000 koşuluk arıza kampanyası: `test/analysis/fault_campaign.c`, `reports/campaign.txt` |
| HLR-MOD-001 (aç/kapa komutları) | Test edilir (TC-HLR-019, TC-LOOP-030). Ayrıca analiz edilir, çünkü tek tek girdilerle yapılan bir test, art arda açılıp kapanan bir komutu göstermez (PR-034) | Aynı kampanya her koşuda komutların kaç kez değiştiğini de sayar |
| HLR-MOD-003 (çalıştırmanın başlaması) | Test edilir (TC-HLR-021, TC-LOOP-031). Ayrıca analiz edilir, çünkü motorun çalıştırma başındaki durumunu pilotun kullanımı belirler, seçilmiş durumlar bunun hepsini kapsamaz (PR-036, PR-037) | Aynı kampanyanın son iki bölümü: gaz kolu ve ana anahtar rastgele kullanılır, önce arızasız, sonra tek arızayla (PR-038) |
| HLR-CHN-007 (iki kanalın birlikte kontrolü) | Test edilir (TC-HLR-045). Ayrıca analiz edilir, çünkü rastgele yürüyüş her geçişi garanti etmez | Bütün durumların ve geçişlerin taranması: `test/analysis/channel_states.c`, `reports/channels.txt` |

## 6. Değiştirilen testler ve nedenleri

SVP 5.4'e göre bir testin beklenen sonucu yalnızca gereksinim değiştiğinde değişir. BL-REQ'den sonra değişen testler:

| Test durumu | Değişiklik | Neden |
|---|---|---|
| TC-HLR-012, TC-SIGNAL-014 | PS3 uyuşmazlığında sinyal kayıp beklenir | HLR-SIG-010 değişti (PR-003) |
| TC-HLR-038, TC-LOOP-014, TC-LOOP-028 | PS3 kaybında artış sınırı 1 kg/h; süre ve oran sınırı | HLR-FUE-014 değişti (PR-003) |
| TC-HLR-034 | En küçük oran N2 ≥ %60'ta denenir | HLR-FUE-016 eklendi: %56'nın altında yakıt artar (PR-002) |
| TC-HLR-049, TC-LOOP-027 | Yeni | HLR-FUE-016 ve 017 eklendi (PR-002) |
| TC-FUEL-007 … TC-FUEL-022 | Yakıt adımı yalnızca hatalar arasında seçilir, sönüm ortaktır | LLR-FUEL-004 … 015 yeniden yazıldı (PR-004) |
| TC-LOOP-006 | Model gürültüsü kapatılır | Model gürültü kazandı (ASM-15); oran gürültüsüz değerle karşılaştırılır (PR-004) |
| TC-LOOP-029 | Yeni | HLR-FUE-005 gürültü altında da geçerli (PR-004) |
| TC-OVERSPEED-010, TC-OVERSPEED-011 | İki milin de 3. çevrime ulaşması beklenir | HLR-OSP-006 ve LLR-OVERSPEED-007 değişti (PR-011) |
| TC-APP-004 | PS3 uyuşmazlığında 13. bit beklenir | HLR-SIG-010 değişti (PR-003) |
| TC-LOOP-004, TC-LOOP-005, TC-FUEL-008, TC-FUEL-009 | Daha dar sınırlar: kararlı N2 en çok %101, ITT en çok 860 °C; hesap %100,8 ve 858 °C ile yapılır | HLR-FUE-007, 008 ve LLR-FUEL-008 değişti (PR-014) |
| TC-HLR-051 | Yeni | HLR-CHN-008 durdurma nedenini de kapsar (PR-016) |
| TC-HLR-052, TC-HLR-053 | Yeni | HLR-SIG-013 eklendi, HLR-MOD-004 ve HLR-STA-001 açıklandı (PR-027) |
| TC-MODE-019, TC-APP-001, TC-APP-006, TC-LOOP-018 | Yedek kanalın bildirdiği durdurma nedeni de denetlenir | LLR-MODE-015, LLR-APP-001, LLR-APP-011 değişti (PR-016) |
| TC-MODE-020, TC-HLR-019 | Starter ve ateşleme %45'te değil, RUN modunda kapanır | Tablo M-1 ve LLR-MODE-017 değişti (PR-034) |
| TC-LOOP-030 | Yeni | Tablo M-1 değişti (PR-034) |
| TC-MODE-003, TC-HLR-021 | ITT ve N2 sınırları da denenir | HLR-MOD-003 ve LLR-MODE-003 değişti (PR-036) |
| TC-LOOP-031 | Yeni | HLR-MOD-003 değişti (PR-036) |
| TC-LOOP-032 | Yeni | Tablo C-1 değişti (PR-039) |
| TC-CHANNEL-001 – 003, 005 – 007, TC-HLR-040, 041 | Beklenen değer ve yeni sağlık değeri | Tablo C-1 değişti (PR-039) |
| TC-HLR-030, TC-HLR-045 | Ön koşul: karşı kanalın sağlığı; rastgele yürüyüşte yakıt valfinin yeri | Yakıt valfi arızası artık ayrı bir derecedir (PR-039) |

Eksik ya da zayıf bulunan ve güçlendirilen testler (gereksinim aynı kaldı, denetim eklendi):

| Test durumu | Ne eklendi | Kayıt |
|---|---|---|
| TC-HLR-021 | ITT koşulu denenirken kanal kontrolde tutulur; önceki hali yanlış nedenle geçiyordu | PR-006 |
| TC-LOOP-018 | Asılı kalan çalıştırmada fren, ACCEL modunda uygulanır; önceki hali başka nedenle duruyordu | PR-007 |
| TC-LOOP-026 | Rastgele sayılar ayrı satırlarda çekilir; önceki hali derleyiciye bağlıydı | PR-008 |
| TC-LOOP-007, TC-LOOP-008, TC-LOOP-009, TC-LOOP-026 | Hiçbir kanalın kontrolde olmadığı süre için sınır 5 çevrimden HLR-CHN-007'deki 2 çevrime indirildi | PR-017 |
| TC-APP-005, TC-COMMON-012 | İki eksik durum (iki arıza birlikte; tek ve sekiz noktalı tablo) | PR-010 |
| TC-SIGNAL-001, TC-APP-001, TC-APP-011, TC-OVERSPEED-002, TC-OVERSPEED-009, TC-OVERSPEED-011, TC-HLR-002, TC-HLR-013, TC-HLR-047, TC-HLR-050 | Eklenen hataların bulamadığı durumlar | PR-012 |

Hiçbir test silinmedi, hiçbir sınır testi geçirmek için gevşetilmedi.
