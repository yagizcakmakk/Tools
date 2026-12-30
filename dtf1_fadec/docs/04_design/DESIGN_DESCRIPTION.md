# DTF-1 EEC Uygulama Yazılımı: Yazılım Tasarım Tanımı (SDD)

| Doküman no | Sürüm | Tarih | DO-178C | Kontrol kategorisi |
|---|---|---|---|---|
| DTF1-SDD | 1.5 | 2026-12-30 | 11.10 | CC1 |

| Hazırlayan | Bağımsız gözden geçirme | Onay |
|---|---|---|
| Claude (yapay zekâ) | Yapılmadı (açık) | Yapılmadı (açık) |

Tasarım tanımı iki parçadır: bu doküman mimariyi ve tasarım kararlarını, `llr/LLR_<MODÜL>.md` dosyaları ise düşük seviyeli gereksinimleri (LLR) ve veri sözlüğünü içerir.

## 1. Yazılımın yeri

Uygulama yazılımı (AS), her kanalın işlemcisinde işletim yazılımının (OS) çağırdığı bir kitaplıktır. OS örnekleri okur, AS'yi 10 ms'de bir çağırır ve komutları sürücülere yazar. AS donanıma erişmez, OS servisi çağırmaz, zaman okumaz ve bellek ayırmaz. Bütün durumu, OS'in verdiği `eecApp_t` yapısındadır.

```mermaid
flowchart LR
    subgraph A["Kanal A"]
        OSA["OS A"] -- "eecInputs_t" --> ASA["AS (libdtf1_as)"]
        ASA -- "eecOutputs_t" --> OSA
    end
    subgraph B["Kanal B"]
        OSB["OS B"] -- "eecInputs_t" --> ASB["AS (libdtf1_as)"]
        ASB -- "eecOutputs_t" --> OSB
    end
    OSA <-- "CCDL: channelData_t, algılayıcı örnekleri" --> OSB
    OSA -- "kablolu 'kontrolde' biti" --> OSB
    OSB -- "kablolu 'kontrolde' biti" --> OSA
    OSA --> ACT["Yakıt valfleri, ateşleme, starter, aşırı devir solenoidi"]
    OSB --> ACT
```

Bu yapının nedeni doğrulama kolaylığıdır: AS yalnızca girdilerine ve kendi durumuna bağlı olduğu için aynı girdi dizisi bilgisayarda da hedefte de aynı sonucu verir.

## 2. Modüller

| Modül | Görevi | Durumu |
|---|---|---|
| `eec_app` | Çevrimin sırası, arıza sözcüğü, çıktılar | `eecApp_t` (diğer modüllerin durumları içinde) |
| `signal_select` | Algılayıcı denetimi, iki algılayıcıdan seçim | `signalState_t[5]` |
| `overspeed` | Aşırı devir koruması ve sınaması | `overspeed_t` |
| `channel_control` | Kanal sağlığı, hangi kanalın kontrolde olduğu | yok (önceki çevrimin `channelData_t` verisini okur) |
| `engine_mode` | Mod makinesi, aç/kapa komutları | `modeState_t` |
| `fuel_control` | Yakıt komutu | `fuelState_t` |
| `eec_util` | Aralık denetimi, sınırlama, enterpolasyon, arıza sayacı | yok (sayaç çağıranındır) |

Modüllerin hepsi bu proje için yazıldı. Hazır ya da önceden geliştirilmiş yazılım yoktur. Devre dışı bırakılmış kod, kullanıcının değiştirebileceği yazılım, seçilebilir özellik ve ayrı yüklenen parametre dosyası yoktur. Bütün sabitler nesne kodunun parçasıdır.

```mermaid
flowchart TD
    APP["eec_app"] --> SIG["signal_select"]
    APP --> OSP["overspeed"]
    APP --> CHN["channel_control"]
    APP --> MOD["engine_mode"]
    APP --> FUE["fuel_control"]
    SIG --> UTL["eec_util"]
    FUE --> UTL
```

Oklar çağrı yönüdür. Çağrı yalnızca yukarıdan aşağıya gider, aynı düzeydeki modüller birbirini çağırmaz. Özyineleme, fonksiyon işaretçisi ve geri çağırma yoktur.

## 3. Bir çevrimin akışı

```mermaid
flowchart TD
    S1["1. signalUpdate: 10 örnek → 5 sinyal"] --> S2["2. overspeedUpdate: ham N1, N2 → aşırı devir isteği"]
    S2 --> S3["3. collectFaults: arıza sözcüğü"]
    S3 --> S4["4. channelFindHealth: GOOD, DEGRADED, VALVE_FAULT, FAILED"]
    S4 --> S5["5. channelDecide: kontrolde mi?"]
    S5 --> S6{"Yedek ve karşı kanalı izliyor mu?"}
    S6 -- "evet" --> S7["6a. modeTrack: karşı kanalın modu ve nedeni"]
    S6 -- "hayır" --> S8["6b. modeUpdate: kendi mod geçişi"]
    S7 --> S9{"Kontrolde mi?"}
    S8 --> S9
    S9 -- "evet" --> S10["7a. fuelUpdate"]
    S9 -- "hayır" --> S11["7b. fuelTrack"]
    S10 --> S12["8. Çıktılar ve ownData"]
    S11 --> S12
```

Sıranın gerekçesi:

- Koruma (2), sağlık ve mod kararından önce çalışır. Böylece aşırı devir, saptandığı çevrimde hem bobini enerjiler hem modu ABORT yapar.
- Mod (6), yakıttan (7) önce gelir. Yakıt komutu bu çevrimin moduna göre hesaplanır; durdurma kararı ile 0 kg/h komutu aynı çevrimde çıkar.
- Sinyal seçimi ve koruma bir önceki çevrimin modunu kullanır, çünkü bu çevrimin modu onların sonucuna bağlıdır. OFF moduna girişte algılayıcıların yeniden değerlendirilmesi bir çevrim geç başlar, etkisi yoktur.
- `channelDecide` iki kanalın **bir önceki** çevrimdeki sağlığını karşılaştırır (`ownData`, `crossData`). İki kanal böylece aynı iki sayıya bakar ve ters karar vermez. Yalnızca FAILED kuralı bu çevrimin sağlığını kullanır.

**Zamanlama.** Tek görev vardır, OS onu 10 ms'de bir baştan sona çalıştırır. AS içinde kesme, öncelik ya da eş zamanlılık yoktur. Kanallar arasında eşleme (senkronizasyon) yoktur; en çok 1 ms kayma ve bir çevrimlik veri gecikmesi tasarımda dikkate alınmıştır (ASM-04, ASM-05).

**Bölümleme.** AS içinde bölümleme yoktur, bütün kod Seviye A'dır. AS'yi daha düşük seviyeli yazılımdan ayırmak OS'in görevidir.

## 4. Veri ve kontrol bağlaşımı

Bu bölüm, modüller arasındaki bütün çağrıları ve verileri listeler. `tools/interface_faults.csv` her ögeye en az bir hata eker; HLR testlerinin hepsini bulması beklenir (DTF1-SVP 6.4, sonuç: `reports/faults.txt`).

**Tablo 4-1. Kontrol bağlaşımı (çağrılar)**

| No | Çağıran | Çağrılan | Ne zaman |
|---|---|---|---|
| CC-01 | `eecAppInit` | `signalInit` | Açılışta |
| CC-02 | `eecAppInit` | `overspeedInit` | Açılışta |
| CC-03 | `eecAppInit` | `modeInit` | Açılışta |
| CC-04 | `eecAppInit` | `fuelInit` | Açılışta |
| CC-05 | `eecAppStep` | `signalUpdate` | Her çevrim |
| CC-06 | `eecAppStep` | `overspeedUpdate` | Her çevrim |
| CC-07 | `eecAppStep` | `channelFindHealth` | Her çevrim |
| CC-08 | `eecAppStep` | `channelDecide` | Her çevrim |
| CC-09 | `eecAppStep` | `modeTrack` | Yedek kanal karşı kanalı izlerken |
| CC-10 | `eecAppStep` | `modeUpdate` | `modeTrack` çağrılmadığında |
| CC-11 | `eecAppStep` | `modeGetCommands` | Kontroldeyken |
| CC-12 | `eecAppStep` | `fuelUpdate` | Kontroldeyken |
| CC-13 | `eecAppStep` | `fuelTrack` | Kontrolde değilken |
| CC-14 | `signal_select` | `isInRange` | Her örnekte: aralık, adım, iki algılayıcının farkı |
| CC-15 | `signal_select` | `faultCounterUpdate` | Her algılayıcı ve her uyuşmazlık için her çevrim |
| CC-16 | `fuel_control` | `interpolate` | ACCEL: Tablo F-1. RUN: Tablo F-2, F-3 |
| CC-17 | `fuel_control` | `minValue` | RUN: en küçük adım, %85 sınırı, PS3 kaybı |
| CC-18 | `fuel_control` | `maxValue` | RUN: rölanti tabanı |
| CC-19 | `fuel_control` | `clampValue` | RUN: oran ve 50 – 600 kg/h. Yedekte: 0 – 600 kg/h |

**Tablo 4-2. Veri bağlaşımı**

| No | Veri | Üreten | Kullanan | Birim, aralık |
|---|---|---|---|---|
| DC-01 | `sensors` (kendi, karşı) | OS | `signal_select` | sinyalin birimi, her değer olabilir |
| DC-02 | `isEngineOff` | `engine_mode` (önceki çevrim) | `signal_select` | false, true |
| DC-03 | `signals` (değer, geçerlilik) | `signal_select` | `engine_mode`, `fuel_control` | DTF1-SRD Tablo S-1 |
| DC-04 | `mode` (önceki çevrim) | `engine_mode` | `overspeed` | MODE_OFF – MODE_ABORT |
| DC-05 | `isOverspeedCoilOn` (akım) | OS | `overspeed` | false, true |
| DC-06 | Aşırı devir isteği | `overspeed` | `engine_mode` | false, true |
| DC-07 | `isTestPassed` | `overspeed` | `engine_mode`, arıza sözcüğü | false, true |
| DC-08 | Algılayıcı arızası, kayıp sinyal, uyuşmazlık | `signal_select` | arıza sözcüğü | false, true |
| DC-09 | `faults` | `eec_app` | `channel_control` | 24 bit, Tablo D-1 |
| DC-10 | `ownData` (önceki çevrim), bu çevrimin sağlığı | `eec_app`, `channel_control` | `channel_control` | `channelData_t` |
| DC-11 | `isChannelA` | OS (açılışta) | `channel_control` | false, true |
| DC-12 | `isCrossDataValid`, `crossData.isReceiving` | OS, karşı kanal | `channel_control` | false, true |
| DC-13 | `isCrossInControl` (kablolu) | karşı kanal | `channel_control` | false, true |
| DC-14 | `crossData.isInControl`, `crossData.health` | karşı kanal | `channel_control` | false, true; GOOD – FAILED |
| DC-15 | `crossData.mode` | karşı kanal | `engine_mode` (`modeTrack`) | MODE_OFF – MODE_ABORT |
| DC-16 | Seçilen ITT | `signal_select` | `engine_mode` (`modeTrack`) | -60 – 1200 °C |
| DC-17 | `isMasterOn` | OS | `engine_mode` | false, true |
| DC-18 | `isInControl` | `channel_control` | `engine_mode` | false, true |
| DC-19 | `isChannelFailed` | `channel_control` | `engine_mode` | false, true |
| DC-20 | Bu çevrimin modu | `engine_mode` | `engine_mode` (`modeGetCommands`) | MODE_OFF – MODE_ABORT |
| DC-21 | Bu çevrimin modu | `engine_mode` | `fuel_control` | MODE_OFF – MODE_ABORT |
| DC-22 | `crossData.fuelFlow` ya da kendi son komutu | karşı kanal, `fuel_control` | `fuel_control` (`fuelTrack`) | 0 – 600 kg/h |
| DC-23 | Yakıt debisi komutu | `fuel_control` | OS | 0, 50 – 600 kg/h (LIGHT 40, ACCEL 45 – 95) |
| DC-24 | Yakıt kesme valfi, ateşleme, starter | `engine_mode` | OS | false, true |
| DC-25 | Aşırı devir bobini komutu | `overspeed` | OS | false, true |
| DC-26 | `ownData.health` | `channel_control` | karşı kanal | GOOD – FAILED |
| DC-27 | `ownData.mode` | `engine_mode` | karşı kanal | MODE_OFF – MODE_ABORT |
| DC-28 | `ownData.fuelFlow` | `fuel_control` | karşı kanal | 0 – 600 kg/h |
| DC-29 | `ownData.isInControl` | `channel_control` | karşı kanal (CCDL ve kablo), sürücü izni | false, true |
| DC-30 | `ownData.isReceiving` | `eec_app` | karşı kanal | false, true |
| DC-31 | `ownData.abortReason` | `engine_mode` | karşı kanal, uçak | 0 – 9 |
| DC-32 | `isPlatformOk` | OS | arıza sözcüğü | false, true |
| DC-33 | `isFuelValveOk` | OS | arıza sözcüğü | false, true |
| DC-34 | `isCrossDataValid` | OS | arıza sözcüğü | false, true |
| DC-35 | `crossData.abortReason` | karşı kanal | `engine_mode` (`modeTrack`) | 0 – 9 |

Genel (global) değişken yoktur, bütün veriler parametreyle geçer. Bu yüzden tablodakilerin dışında gizli bir bağlaşım olamaz; `.data` ve `.bss` bölümlerinin boş olması bunu nesne kodunda gösterir.

## 5. Tasarım kararları

### 5.1 Sinyal seçimi

Bir örnek üç denetimden geçer: OS'in geçerlilik işareti, aralık, bir önceki çevrime göre değişim. Hatalı örnek arıza sayacını 20 artırır, iyi örnek 1 azaltır; 100'de arıza kesinleşir, 0'da kalkar. Aynı sayaç algılayıcı arızası ve uyuşmazlık için kullanılır, bu yüzden tek kez doğrulanır.

- **İyi algılayıcı nasıl seçiliyor?** İki örnek de iyiyse hızlarda ve ITT'de büyük, PS3 ve TLA'da küçük olan. Bu yön itkiyi artırmaz (HLR-SIG-007). İki algılayıcıyla hangisinin yanlış olduğu bilinemez.
- **Motor çalışırken arızalı algılayıcı geri alınmaz** (HLR-SIG-005). Tek istisna, iki algılayıcının birden arızalı olup sonra birbirini doğrulamasıdır (HLR-SIG-006): ortak bir bozulma iki algılayıcıyı birden susturabilir ve o zaman motoru kalıcı olarak kısıtlamak yanlıştır.
- **PS3 uyuşmazlığı kayıp sayılır** (HLR-SIG-010). PS3 yakıtın üst sınırını belirler. Rölanti değerinde donan bir PS3 algılayıcısı hızlanmayı, aşağı kayan bir algılayıcı motorun kendisini durdururdu.

Seçenek: modelden hesaplanan değerle üçüncü bir görüş oluşturmak. Daha iyi teşhis sağlar, ama bütün uçuş zarfı için doğrulanmış bir motor modeli ister ve yanlış modelde itkiyi artırabilir. Bu projede reddedildi.

### 5.2 Aşırı devir koruması

Koruma normal kontrolden yalnızca kod olarak değil, veri olarak da ayrıdır: ham örnekleri kullanır, sinyal seçiminin sonucunu kullanmaz ve kanal kontrolde olmasa da çalışır (HLR-OSP-003, HLR-STA-003). Tetik için kullanılabilir **bütün** algılayıcılar sınırı aşmalıdır: tek yanlış algılayıcı motoru durdurmaz. %20'nin altını okuyan algılayıcı oylamaya katılmaz: kablosu kopan algılayıcı korumayı engellemez.

Sınama her çalıştırmada bütün zinciri dener: sanal örnek → karşılaştırma → sayaç → komut → bobin akımı. Akımın sınamadan önce **yok** olması da aranır, yoksa sürekli "var" okuyan bir ölçüm devresi sınamayı geçerdi. İki milin de sınırı aşması aranır; yalnızca birine bakılsaydı diğer milin karşılaştırması bozuk olduğunda da sınama geçerdi.

Sınamanın görmediği: solenoidin mekanik kısmı ve yakıtın gerçekten kesildiği. Bu, bakım sınamasının ya da motoru aşırı devir solenoidiyle durdurmanın konusudur ve sisteme bildirilir (bölüm 8).

### 5.3 Kanal kararı

| | CCDL sağlam, sağlıklar farklı | CCDL sağlam, sağlıklar aynı | CCDL sağlam değil |
|---|---|---|---|
| **FAILED kanal** | kontrolde değil | kontrolde değil | kontrolde değil |
| **A kanalı** | daha iyiyse kontrolde | kontroldeyse kalır, kimse yoksa alır | kontroldeyse kalır, B yoksa alır |
| **B kanalı** | daha iyiyse kontrolde | kontroldeyse ve A değilse kalır | yalnızca A yokken |

- Aynı sağlıkta kontrol el değiştirmez (HLR-CHN-004). Sıkışan bir yakıt valfini iki kanal da görür; kontrol sürekli gidip gelseydi motor her geçişte bozulurdu.
- "CCDL sağlam" iki yönü birden ister (`isReceiving`). Tek yönlü kopmada bir kanal hattı sağlam, diğeri kopuk sanar ve iki kanal birden kontrolde kalabilirdi.
- Bu kararlar iki kanal için birlikte, ulaşılabilen 187 durumun ve 11 968 geçişin hepsinde denetlendi (`test/analysis/channel_states.c`, sonuç: `reports/channels.txt`). CCDL sağlamken iki kanal hiçbir zaman birlikte kontrolde değildir. Her arıza ve her değişim altında birlikte kontrol en çok 3, kontrolsüzlük en çok 2 çevrim sürer.

### 5.4 Mod makinesi

```mermaid
stateDiagram-v2
    [*] --> OFF
    OFF --> TEST: ana anahtar açık, kontrolde, ITT ≤ 250 °C, N2 ≤ %50
    TEST --> CRANK: 0,5 s, sınama başarılı
    CRANK --> LIGHT: N2 ≥ %20
    LIGHT --> ACCEL: ITT 50 °C yükseldi
    ACCEL --> RUN: N2 ≥ %58
    TEST --> ABORT: süre, ITT, kanal FAILED
    CRANK --> ABORT: süre, ITT, FAILED, aşırı devir
    LIGHT --> ABORT: süre, ITT, FAILED, aşırı devir
    ACCEL --> ABORT: süre, ITT, FAILED, aşırı devir
    RUN --> ABORT: N2 < %50, FAILED, aşırı devir
    ABORT --> OFF: ana anahtar kapalı
```

Ana anahtar kapatıldığında her moddan OFF'a geçilir (çizimde yalnızca ABORT için gösterildi).

- Çalışan motoru durduran koşulların listesi kapalıdır (HLR-MOD-013). PW1500G'de bir yanlış saptama, kilitlenerek inişte iki motoru birden durdurmuştu; bu yüzden "tekerlek yerde" gibi uçak bilgileri motor kapatma mantığında kullanılmaz.
- Çalıştırma aşamalarının dördü de aynı kalıptadır: aşamanın sonu, en uzun süresi, zaman aşımının nedeni. Tek fonksiyon (`runStartPhase`) dört tablo satırıyla çalışır.
- Çalıştırma, motor yeterince soğuyup yavaşlayınca başlar (PR-036). Alev, ITT'nin yakıt açıldıktan sonra 50 °C yükselmesiyle anlaşılır; daha sıcak bir motorda ITT, yakıt tutuşsa da düşer ve yanan motor "alev yok" diye durdurulur. 250 °C sınırı pay bırakır: LIGHT modundaki yakıtla yanan motor, modelde N2 %20'de 376 °C'ye çıkar. %50 sınırı starteri korur (ASM-17).
- Yakıt kesme valfi, ateşleme ve starter komutları yalnızca moda bağlıdır. Ölçülen hıza bağlı bir komut, hız eşikte beklediğinde sürekli açılıp kapanır (PR-034); mod ise geri dönmez.
- Yedek kanal kontroldeki kanalın modunu ve durdurma nedenini izler. Karşı kanal artık kontrolde değilse kendi mod makinesi çalışır; motor yeniden başlatılmadan devam eder.
- Tanımsız mod değeri ABORT'a gider. Bellek hatalarına karşı başka yazılım önlemi yoktur, koruma donanımındır (ASM-03).

### 5.5 Yakıt kontrolü

```mermaid
flowchart LR
    TLA["TLA → Tablo F-2 (ITT yoksa en çok %85)"] --> E1["0,25 · (istek − N1)"]
    N2["N2"] --> E2["1,0 · (100,8 − N2)"]
    ITT["ITT"] --> E3["0,08 · (858 − ITT)"]
    E1 --> MIN["en küçük"]
    E2 --> MIN
    E3 --> MIN
    MIN --> MAX["en büyük"]
    F1["0,25 · (25 − N1)"] --> MAX
    F2["1,0 · (56 − N2)"] --> MAX
    MAX --> SUM["son komut + adım − 16 · ΔN1 − 10 · ΔN2"]
    SUM --> R["0,10 · PS3 … oran(N2) · PS3"]
    R --> L["50 … 600 kg/h"]
    L --> OUT["yakıt komutu"]
    OUT -. "bir sonraki çevrim" .-> SUM
```

- **Tek toplayıcı.** N1, N2 ve ITT döngülerinin ayrı integratörleri yoktur; hepsi aynı komutu değiştirir. Sınırdan çıkışta birikmiş hata olmaz (HLR-FUE-012), ayrı bir yığılma önleme (anti wind-up) mantığı gerekmez.
- **Seçim yalnızca hatalar arasında yapılır, sönümleme sonra eklenir.** İlk tasarımda her döngü kendi sönümüyle birlikte yarışıyordu. Algılayıcı gürültüsü altında en küçüğü seçmek ortalamayı aşağı çekti ve kalkışta N1 %97,7'de kaldı.
- **Rölanti tabanı.** Aralığının içinde yüksek okuyan tek algılayıcı, seçim kuralı gereği yakıtı azaltır. Taban, N1 %25'in ya da N2 %56'nın altına inince yakıtı artırır; motor sönmez, rölantinin biraz altında kalır (HLR-FUE-016, 017).
- **PS3 yokken** oran sınırı uygulanamaz. Adım 1 kg/h ile sınırlanır: rölantiden %98'e 19 s sürer, yakıt oranı normal sınırın %75'inde kalır.
- **Kazançlar** prototip motor modeliyle seçildi. Motorun tepkisi 0,7 – 1,4 kat, valf gecikmesi 40 ve 80 ms yapıldığında salınım görülmedi; N1 isteği en çok %0,34 aştı, en çok %0,42 altına indi. Hızlanma 3,9 – 4,3 s sürdü, %30 yavaş motorda 5,0 – 5,2 s (`reports/campaign.txt`); süreyi kazanç değil, yakıtın oran sınırı belirler. Gerçek motorda bu değerler motor deneyiyle doğrulanır.

## 6. Kayan nokta aralıkları

Bütün hesaplar tek duyarlıktır (IEEE 754). Denetlenmemiş değer yalnızca `isInRange` ve karşılaştırmaya girer.

| İşlem | Yer | Girdi aralığı | Sonuç aralığı | Sıfıra bölme, taşma, NaN |
|---|---|---|---|---|
| `own - cross` | `updateSignal` | her değer | her değer, ±sonsuz ve NaN olabilir | Sonuç yalnızca `isInRange`'e girer; NaN ve sonsuz "uyuşmuyor" demektir |
| `last ± stepMax` | `updateSensor` | `last`: sinyalin aralığı ya da 0; `stepMax` ≤ 100 | -80 … 2600 | `last` yalnızca makul örneği saklar, sonlu |
| `(min(x, x2) - x1) / (x2 - x1)` | `interpolate` | `x` sonlu, x1 < x | 0 … 1 | Bölen tablo aralığıdır: en küçük 10 (F-3), sıfır olamaz |
| `y1 + part · (y2 - y1)` | `interpolate` | tablo değerleri | tablonun en küçük ve en büyük değeri arası | Yok |
| `0,25 · (istek - N1)` | `calculateStep` | istek 28 … 100, N1 0 … 130 | -25,5 … 25 | Yok |
| `1,0 · (100,8 - N2)` | `calculateStep` | N2 0 … 130 | -29,2 … 100,8 | Yok |
| `0,08 · (858 - ITT)` | `calculateStep` | ITT -60 … 1200 | -27,4 … 73,4 | Yok |
| `0,25 · (25 - N1)`, `1,0 · (56 - N2)` | `calculateStep` | yukarıdaki | -26,3 … 6,3 ve -74 … 56 | Yok |
| adım | `calculateStep` | yukarıdakiler | -29,2 … 56 | Yok |
| `son - 16·ΔN1 - 10·ΔN2 + adım` | `controlThrust` | son 0 … 600, ΔN1 ve ΔN2 ±130 | -3410 … 4040 | Yok, hemen sınırlanır |
| `0,10 · PS3`, `oran · PS3` | `controlThrust` | PS3 0 … 2500, oran 0,34 … 0,40 | 0 … 250 ve 0 … 1000 | Alt sınır üst sınırdan büyük olamaz (0,10 < 0,34) |
| `ittAtLight + 50` | `runMode` | -60 … 1200 | -10 … 1250 | Yok |
| `clampValue(crossData.fuelFlow)` | `fuelTrack` | her değer | 0 … 600 | NaN 0 olur (LLR-COMMON-003) |

**Yuvarlama.** Yakıt komutunun 512 – 600 kg/h arasındaki çözünürlüğü 6,1e-5 kg/h'dir. %0,0002'den küçük N1 hatası komutu değiştirmez; istenen ±%0,5'in yanında önemsizdir. Bilgisayar ve hedefte aynı sonucu almak için çarpma-toplama birleştirmesi kapalıdır (`-ffp-contract=off`); iki ortamın test çıktısı birebir aynıdır (`reports/qemu.txt`).

**Tamsayılar.** Sayaçlar `uint32_t`'dir. Aşama sayacı en çok 6000'e, arıza sayacı 100'e, aşırı devir sayacı 3'e çıkar; hiçbiri taşamaz. Çıkarma yapılan tek yer `count--`, yalnızca `count > 1` iken çalışır.

## 7. Prototip ve tasarım bulguları

Gereksinimlerin bir bölümü, prototipte ya da arıza taramasında görülen bir hatadan doğdu. Tablo, aynı hatanın yeniden yapılmaması için hangi gereksinimin onu önlediğini gösterir. Taban çizgisinden sonra bulunanların kaydı DTF1-PR'dedir.

| No | Bulgu | Nasıl bulundu | Önleyen gereksinim | Kayıt |
|---|---|---|---|---|
| 1 | Gaz kolunun bir çevrimde yaptığı hızlı hareket algılayıcı arızası sayıldı | Kapalı çevrim denemesi | HLR-SIG-003 (TLA için 10 derece) | prototip |
| 2 | Hızlanma 5 s'yi aştı, N2 kazancı yetersizdi | Kapalı çevrim denemesi | HLR-FUE-006 | prototip |
| 3 | Aralığında takılı algılayıcı, motor o hızdan geçerken yeniden sağlam sayıldı | Arıza enjeksiyonu | HLR-SIG-005 | prototip |
| 4 | İki hız algılayıcısı kaybolduktan sonra motor kendiliğinden yeniden çalıştı | Arıza enjeksiyonu | HLR-MOD-011, 012 | prototip |
| 5 | Yedek kanal, kontrolde olmayan bir kanalı izledi ve modunu OFF yaptı | Gözden geçirme | HLR-CHN-008, 009, 014 | prototip |
| 6 | Sıkışan valfte kontrol her çevrimde el değiştirdi | Arıza enjeksiyonu | HLR-CHN-004, 011 | prototip |
| 7 | 0 okuyan algılayıcı aşırı devir korumasını engelledi | Gözden geçirme | HLR-OSP-002 | prototip |
| 8 | %50'de takılı N1 algılayıcısı yeniden kabul edildi | Kapalı çevrim denemesi | HLR-SIG-005 | prototip |
| 9 | 100 ms'lik ortak bozulmadan sonra sinyaller hiç geri gelmedi | Arıza enjeksiyonu | HLR-SIG-006 | prototip |
| 10 | Sınanmamış koruma, sağlam kanalı DEGRADED yaptı | Gözden geçirme | HLR-CHN-001 (Tablo C-1), 20. bit yalnızca bildirim | prototip |
| 11 | Tek yönlü CCDL kopması ve A'da algılayıcı arızasıyla iki kanal birden kontrolde kaldı | Bütün durumların taranması | HLR-CHN-006, 007, 013 (`isReceiving`) | prototip |
| 12 | Aralığında donan ya da kayan tek algılayıcı motoru söndürdü | 3000 rastgele arıza | HLR-FUE-016, 017 | PR-002 |
| 13 | Donan PS3 algılayıcısı hızlanmayı engelledi, PS3 kaybında itki artırılamadı | Arıza taraması | HLR-SIG-010, HLR-FUE-014 | PR-003 |
| 14 | Algılayıcı gürültüsü kalkışta N1'i %2,3 düşürdü | Modele gürültü eklenmesi | HLR-FUE-005 (ASM-15 ile) | PR-004 |
| 15 | Tek yanlış yüksek hız algılayıcısı, gerçek hız %20'nin altındayken çalıştırmayı kesti | Arıza taraması | SYS-09'un metni düzeltildi, sınır bölüm 8'de | PR-005 |
| 16 | Koruma sınaması yalnızca bir milin karşılaştırması çalışsa da geçiyordu | Hata ekme | HLR-OSP-006 | PR-011 |
| 17 | N2 ve ITT tam sınırda tutuluyordu, kontrol hatası için pay yoktu | Gözden geçirme | HLR-FUE-007, 008 | PR-014 |
| 18 | Yedek kanal, karşı kanalın yaptığı çalıştırmadan sonra kendi eski durdurma nedenini bildiriyordu | Gözden geçirme | HLR-CHN-008 | PR-016 |
| 19 | Gaz kolu durdurucunun ötesine itilirse iki motorun itkisi birden düşer | Eclipse 500 olayının incelenmesi (DTF1-RES bölüm 4) | ASM-16, sınır bölüm 8.2'de | PR-030 |
| 20 | N2 %45 çevresinde asılı kalan çalıştırmada starter ve ateşleme 60 s içinde 2 242 kez açılıp kapandı | BL-1.0'ın yeniden okunması, ardından kapalı çevrim denemesi | HLR-MOD-001 (Tablo M-1), ASM-17 | PR-034 |
| 21 | Çalışırken kapatılıp hemen yeniden açılan motor tutuştu, ama 10 s sonra "alev yok" diye durduruldu; starter %73'le dönen çekirdeğe devreye girdi | BL-1.1'in yeniden okunması, ardından kapalı çevrim denemesi | HLR-MOD-003, ASM-17 | PR-036 |
| 22 | Bir kanalda algılayıcı, ardından kontroldeki diğer kanalda yakıt valfi arızası olunca kontrol değişmedi, itki gaz koluna yanıt vermedi | İki arızanın birlikte denenmesi (12 000 rastgele koşu) | SYS-11, HLR-CHN-001 (Tablo C-1) | PR-039 |

## 8. Sistem sürecine geri bildirim

### 8.1 Türetilmiş gereksinimler

Sistem güvenlik süreci bu gereksinimlerin arıza durumlarına etkisini değerlendirmelidir. Bu projede değerlendirme yapılmadı (açık).

| Gereksinim | İçerik | Güvenliğe etkisi (yazılım ekibinin görüşü) |
|---|---|---|
| HLR-SIG-005 | Arızalı algılayıcı motor durana kadar kullanılmaz | Yedeklilik o uçuş için azalır, yanlış geri alma önlenir |
| HLR-SIG-007 | İki sağlam algılayıcıda seçim yönü | Yanlış seçim itkiyi düşürür, artırmaz (FC-4 yerine FC-3) |
| HLR-SIG-013 | İyileşme sırasında bozuk çevrim süreyi 20 çevrim uzatır | Ara sıra bozulan algılayıcı, son hatalı çevrimden en erken 21 iyi çevrim sonra geri alınabilir. Geri alma yalnızca motor dururken ya da iki algılayıcı uyuşurken olur |
| HLR-FUE-012 | Sınırdayken hata birikmez | İtkinin istek dışı artmasını önler |
| HLR-FUE-018 | Yavaşlamada N1 isteğin en çok %1 altına iner | Alev sönme sınırına uzaklığı korur |
| HLR-CHN-004 | Aynı sağlıkta kontrol el değiştirmez | Sürekli geçişi önler |
| HLR-CHN-009 | Yedek kanal, izleyecek kanal yokken kendi moduyla sürer | Kontrol devrinde motor durmaz |
| HLR-CHN-011 | Valf arızası OFF'a kadar saklanır | Kanal o uçuşta VALVE_FAULT kalır, kontrolü yalnızca diğer kanal FAILED olursa geri alır |
| HLR-CHN-012 | Devralan kanalda aşama süresi baştan başlar | Çalıştırma en çok bir aşama kadar uzar, ITT sınırı geçerlidir |
| HLR-CHN-014 | Yedek kanal, izleyecek kanal yokken son yakıt değerini korur; anlamsız değeri sınırlar | Çift arızada kısa süreli itki değişimi (8.2, 9) |

### 8.2 Bilinen sınırlar

1. N1 algılayıcısı aralığının içinde yüksek okursa itki rölantiye kadar düşebilir (benzetimde en az %24,9 N1). Arıza, uyuşmazlık olarak bildirilir.
2. N2 ya da ITT algılayıcısı yukarı kayarsa itki aynı şekilde düşebilir (en az %23,4 N1).
3. TLA algılayıcısı düşük bir açıda takılırsa düşük açı geçerli olur, itki artırılamaz.
4. ITT'nin iki algılayıcısı aynı anda aynı yanlış değere giderse arıza fark edilmez (ASM-08 bunu dışlar).
5. Aralığında takılı bir hız algılayıcısı (en az %20) o milin aşırı devir korumasını engeller. Arıza, uyuşmazlık olarak bildirilir; motor böyle bir bildirimle çalıştırılmamalıdır.
6. Gerçek hız %20'nin altındayken tek bir yanlış yüksek hız algılayıcısı çalıştırmayı keser. Arıza geçiciyse motor yeniden çalıştırılabilir; kalıcıysa, uçuşta da çalıştırılamaz.
7. Motor dururken N2 algılayıcısı %20 ile %50 arasında bir değerde takılırsa yakıt erken açılır; ITT çalıştırma sınırı korur. N2 algılayıcısı %50'nin ya da ITT algılayıcısı 250 °C'nin üzerinde takılırsa çalıştırma başlamaz; uçuşta duran motor da bu arızayla yeniden çalıştırılamaz. İki durumda da uyuşmazlık bildirilir.
8. CCDL 50 ms'den uzun kesilirse karşı algılayıcılar motor durana kadar arızalı kalır. Aşırı devir oylaması da her kanalda tek algılayıcıya iner; bu sırada yanlış yüksek okuyan bir hız algılayıcısı motoru durdurur (çift arıza).
9. CCDL kesildikten sonra kontroldeki kanal da arızalanırsa (çift arıza) yedek kanal son bildiği yakıtla başlar; N1 1 – 2 s boyunca %9'a kadar değişebilir. CCDL çalıştırmadan önce kesikse yedek kanal motorun çalıştığını bilmez ve aynı çift arızada motor durur. Bu yüzden 21. bit varken kalkış yapılmamalıdır.
10. İki kanalın aynı anda yeniden başlaması motoru durdurur. Ana anahtar açık olduğu için motor, soğuyup yavaşlayınca kendiliğinden yeniden çalıştırılır (TC-LOOP-031) ve gaz kolunun açısına hızlanır. Motor daha önce otomatik durdurulduysa bu bilgi de kaybolur; SYS-18 bu çift arızada sağlanmaz. Aynı nedenle yerde, ana anahtar açıkken EEC'ye güç verilirse motor kendiliğinden çalışır.
11. Aşırı devir sınaması solenoidin mekanik kısmını ve yakıtın gerçekten kesildiğini göstermez.
12. Aşırı devir koruması, motor kontrolüyle aynı işlemcide ve aynı yazılımda çalışır; yalnızca verisi ve hesabı ayrıdır. Ortak bir yazılım ya da işlemci hatası ikisini birden etkileyebilir. AMC 20-3B'nin aşırı devir için istediği oranların bu mimariyle sağlandığı sistem düzeyinde gösterilmelidir (PR-021). Yetmezse koruma ayrı bir donanıma alınır.
13. Sıcak ya da hızlı dönen motorda ana anahtar açılınca çalıştırma hemen başlamaz: ITT 250 °C'ye, N2 %50'ye inene kadar beklenir. Bu süre modelde rölantiden 2,6 s, kalkış itkisinden 5,0 s'dir. Beklerken uçağa bildirilen mod OFF'tur, ayrı bir bekleme bildirimi yoktur.
14. LIGHT modunda yeniden başlayan kanal, hemen ardından kontrolü devralırsa (çift arıza) yakıtın açıldığı andaki sıcaklığı bilmez; sıcak motorda alev almamayı 10 s yerine en geç 60 s'de fark eder.
15. 5 s'lik hızlanma süresi (HLR-FUE-006) anma motoru için gösterildi. Tepkisi %30 yavaş olan bir motor bu süreyi aşabilir (5.5).
16. Gaz kolu ölçülen aralığın (82 derece) ötesine itilirse iki motorun itkisi birden rölantiye doğru iner. Kol aralığa döndükten 3 – 5 s sonra itki kendiliğinden geri gelir (`reports/campaign.txt`). ASM-16 bunu dışlar.
17. Yazılım yalnızca deniz seviyesi ve standart gün için yazıldı. Bu ve bulunmayan diğer işlevler DTF1-SYS bölüm 1.1'dedir.
18. Bir N1 algılayıcısı o andaki değerinde takılırsa arıza, hız değişene kadar fark edilmez. Bu sırada diğer N1 örneği de kaybolursa (çift arıza: algılayıcı, kanal ya da CCDL) kontrol takılı değeri kullanır. Değer istekten düşükse N1, N2 sınırı tutana kadar yükselir; modelde istek %72 iken N1 %102'ye, N2 %101'e çıktı. Gaz kolu geri çekilince itki, istek takılı değerin altına inerse düşer. Algılayıcı rölantide takıldıysa kolun etkisi olmaz: modelde %1 düşük takılan algılayıcıyla N1 bir dakikada %28'den %102'ye çıktı. Ana anahtar motoru her durumda kapatır. Bu durum sistem güvenlik analizinde değerlendirilmelidir (PR-021).

## 9. Kaynak bütçesi

| Kaynak | Sınır (HLR-GEN-003, 004) | Bu sürüm | Yöntem |
|---|---|---|---|
| Program belleği | 16 384 bayt | 3 124 bayt | `arm-none-eabi-size` |
| Veri belleği (kanal başına) | 1 024 bayt | 356 bayt | Yapıların boyu: durum 232, girdi 100, çıktı 24 |
| Yığın | 1 024 bayt | 192 bayt | `-fstack-usage` ve çağrı ağacı |
| Süre | 50 µs | en çok 2 338 komut, yaklaşık 7 µs (**tahmin**) | Nesne kodundan hesaplanan en uzun yol |

Süre tahmini komut başına ortalama 3 işlemci çevrimi ve 996 MHz varsayar: 2 338 × 3 / 996 MHz = 7,0 µs. Kartta ölçülmedi (açık). Testlerde görülen en büyük değer 1 747 komuttur. Döngülerin hepsi sabit sınırlıdır; en uzun yol bu sınırlarla hesaplanır (`reports/object.txt`).

## 10. Mimariyle karşılanan üst seviye gereksinimler

Bu iki HLR'nin LLR karşılığı yoktur, bütün tasarımın özelliğidir ve analizle doğrulanır.

| HLR | Nasıl karşılanıyor | Kanıt |
|---|---|---|
| HLR-GEN-003 | Tek görev, sabit sınırlı döngüler, bölme en çok 7 kez, OS çağrısı yok | `reports/object.txt`, bölüm 9 |
| HLR-GEN-004 | Dinamik bellek ve genel değişken yok, özyineleme yok | `reports/target.txt`, bölüm 9 |

## 11. DO-178C 11.10 ile karşılaştırma

| 11.10'un istediği | Yer |
|---|---|
| Algoritmalar, veri yapıları | Bölüm 5, LLR dokümanları |
| Yazılım mimarisi | Bölüm 2 |
| Girdi, çıktı ve iç veriler | DTF1-SYS bölüm 4, LLR veri sözlüğü |
| Veri ve kontrol akışı | Bölüm 3, 4 |
| Kaynak sınırları, paylar, ölçüm yöntemi | Bölüm 9 |
| Zamanlama, görevler arası iletişim, kesmeler | Bölüm 3 |
| Yükleme, kullanıcının değiştirebileceği yazılım, çok sürümlü yazılım | Yükleme OS'in görevidir (DTF1-SCMP bölüm 9). Diğerleri yok (bölüm 2) |
| Bölümleme | Bölüm 3 |
| Yeni ya da önceden geliştirilmiş bileşenler | Bölüm 2: hepsi yeni |
| Türetilmiş gereksinimler | Bölüm 8.1 |
| Devre dışı kod | Yok (bölüm 2) |
| Güvenlikle ilgili kararların gerekçesi | Bölüm 5, 7 |
