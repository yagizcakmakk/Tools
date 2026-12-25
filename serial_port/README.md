# Seri port: C sürücüsü, RT1170 projesi ve PC aracı

Aynı paket yapısını konuşan üç parça:

- **C sürücüsü** (`source/serial_port…`): UART üzerinden paket gönderen, alan ve kontrol eden durum makinesi. C99, MISRA C:2012, DO-178C DAL A hedefiyle yazıldı.
- **MIMXRT1170-EVKB projesi** (bu klasörün kendisi): sürücüyü kartta çalıştıran MCUXpresso IDE projesi.
- **PC aracı** (`gui/`): COM port ve baud rate seçip aynı paketleri gönderen, alan ve bilerek bozuk paket üretebilen program.

Mimari, durum makinesi, gereksinimler, zaman bütçesi, sınırlamalar, izlenebilirlik ve eski-yeni ad tablosu [tasarım tanımlamasındadır](docs/design_description.md).

## Kartta çalıştırma

Ön koşul: MCUXpresso IDE'de **MIMXRT1170-EVKB** SDK'sı kurulu olmalı, IDE işlemci ve flash bilgisini oradan alır. Kaynak dosyaların hepsi projenin içindedir, SDK'dan dosya kopyalamak gerekmez.

1. IDE'nin sol altındaki **Quickstart Panel**'de **Import project(s) from file system…** seçin. Bu klasörü veya zip halini gösterin, **Next** ve **Finish**'e basın.
2. `serial_port` projesini seçip **Build**'e basın.
3. Kartı besleyin ve hata ayıklama USB'sini (**J86**) PC'ye bağlayın. SW1'in yalnızca 3 numaralı anahtarı açık olmalı (flash'tan açılış).
4. **Debug** ile programı yükleyin, `main()` başında durunca **Resume** (F8) ile devam ettirin. Kullanıcı LED'i saniyede bir değişir.
5. `gui/baslat.bat` dosyasına çift tıklayın. Port listesinden adında **MCU-Link VCom Port** geçen COM portu seçip **Bağlan**'a basın. Diğer ayarlar hazır gelir.
6. Listede her saniye `RT1170 00001` gibi bir paket görünür. **Gönder**'e basınca kart aynı datayı geri yollar.

Program flash'ta kalır: sonraki açılışlarda IDE gerekmez, kartı beslemek yeterlidir.

| Ne olunca | Kart ne gönderir |
|---|---|
| Geçerli paket gelince | Aynı datayı geri |
| 10 ms içinde birden fazla geçerli paket gelince | Yalnızca son paketin datasını, arkasından `overrunError` |
| Bir hata flag'i oluşunca | Flag'in adını, örneğin `crcError` |
| 0,5 s geçerli paket gelmeyince (yalnızca UART0) | `timeoutError`. Elle gönderdiğiniz her paketin arkasından bu yüzden bir kez gelir |
| Her saniye | Saniye sayacını, örneğin `RT1170 00001` |

Flag'leri denemek için araçta **Hata üret** listesinden bir hata seçip **Gönder**'e basın: araç hangi flag'i beklediğini yazar, kart hangisini gördüğünü bildirir.

| Belirti | Olası neden |
|---|---|
| LED hiç değişmiyor | Program `main()` başında bekliyor (**Resume**) veya SW1 ayarı farklı |
| LED sürekli yanıyor | Port ayarları geçersiz. Hata ayıklayıcı ile durdurup `main()` içindeki ilk dört değişkene bakın |
| LED değişiyor, araca paket gelmiyor | Yanlış COM port seçili veya JP2 takılı (boş olmalı) |

**İkinci UART:** UART1 objesi J25 konnektörünü kullanır. 3,3 V seviyeli bir USB-seri çeviricinin TX ucunu 13 numaralı pine, RX ucunu 15'e, GND ucunu 14'e bağlayın. Araçta gönderilen header'ı `10 20 30`, beklenen header'ı `10 20 31`, bayt sırasını **LSB önce** yapın ve 16 bayt data gönderin.

**VS Code kullanıyorsanız:** NXP'nin MCUXpresso eklentisi bu projeyi ancak IDE'de bir kez derlendikten sonra [dönüştürebiliyor](https://docs.mcuxpresso.nxp.com/mcux-vscode/26.08/MCUXpresso-IDE-Project-Converter.html).

## Dosyalar

| Dosya | İçerik | Projeye göre değişir mi? |
|---|---|---|
| `source/serial_port.c/.h` | Paket kurma, alma durum makinesi, datayı okuma, flag'ler | Hayır |
| `source/serial_port_config.c/.h` | Port ID'leri, ayarlar, gönderme, alma ve CRC fonksiyonları | Evet |
| `source/uart_driver.c/.h` | EVKB'nin kesmeyle çalışan UART sürücüsü (LPUART1 ve LPUART7) | Kart değişirse |
| `source/timing_test.c/.h` | Kartta süre ölçümü, yalnızca `TIMING_TEST` tanımlıysa derlenir | Hayır |
| `source/main.c` | Örnek uygulama, 10 ms'de bir çalışır | Yerine kendi uygulamanız gelir |
| `board/` | Pin, saat ve MPU ayarları (NXP dosyalarından uyarlandı) | Kart değişirse |
| `drivers/`, `device/`, `CMSIS/`, `startup/`, `xip/` | MCUXpresso SDK 2.16.100 dosyaları, değiştirilmedi | Kart değişirse |
| `test/` | Birim testleri ve benzetilmiş UART'lar, karta derlenmez | |
| `gui/` | PC aracı | |
| `docs/design_description.md` | Tasarım tanımlaması (DO-178C 11.10) | Kodla birlikte |

## Paket

| Header | Length | Data | CRC |
|---|---|---|---|
| 3 bayt | 2 bayt | length kadar bayt | 4 bayt |

- Header'ın 3 baytı her obje için serbestçe seçilir, gönderme ve alma header'ı ayrıdır.
- Length yalnızca data baytlarını sayar.
- CRC; header, length ve data üzerinden hesaplanır. Örnekte CRC-32 (IEEE 802.3) kullanılır.
- Length ve CRC'nin bayt sırası (MSB veya LSB önce) obje ayarıdır.

## Kendi uygulamanızda kullanma

1. `source/serial_port.c/.h` ve `source/serial_port_config.c/.h` dosyalarını projenize ekleyin. RT1170 EVKB'de `source/uart_driver.c/.h` de hazırdır, pinleri `board/pin_mux.c`, saatleri `board/clock_config.c` kurar.
2. `serial_port_config.h` içinde port ID'lerini ve data boyutlarını, `serial_port_config.c` içinde `serialPortConfigTable` satırlarını kendi portlarınıza göre düzenleyin. Her port üç buffer ister: gönderme, alma ve data. `SERIAL_PORT_DATA_SIZE_MAX` en büyük data boyutudur.
3. Başka bir kartta `uart_driver.c` yerine o kartın sürücüsünü yazın ve `uartWrite()` ve `uartRead()` fonksiyonlarını aynı bırakın.

Her port bir `serialPort_t` objesidir. Kullanımı:

```c
static serialPort_t uart0;

void appInit(void)
{
    const serialPortStatus_t status      = serialPortInit(&uart0, &serialPortConfigTable[SERIAL_PORT_ID_UART0]);
    const uartFlag_t         isUartReady = uartInit(UART_CHANNEL_0, 115200U);

    if ((status != SERIAL_PORT_OK) || (isUartReady != UART_TRUE))
    {
        /* Ayarlar hatalı: status hangi ayarın hatalı olduğunu söyler */
    }
}

void appStep10ms(void)
{
    uint8_t           data[SERIAL_PORT_UART0_RX_DATA_SIZE];
    uint16_t          length;
    serialPortFlags_t flags;

    (void)serialPortReceive(&uart0);
    (void)serialPortGetFlags(&uart0, &flags);

    if (serialPortReadData(&uart0, data, (uint32_t)sizeof(data), &length) == SERIAL_PORT_OK)
    {
        /* Yeni data: data[0] .. data[length - 1] */
    }

    modelInput.dataValid    = (flags.dataValid == SERIAL_PORT_TRUE);
    modelInput.commError    = (flags.commError != SERIAL_PORT_FALSE);
    modelInput.overrunError = (flags.overrunError != SERIAL_PORT_FALSE);

    if (serialPortSend(&uart0, modelOutput.data, (uint16_t)sizeof(modelOutput.data)) != SERIAL_PORT_OK)
    {
        /* Gönderilemedi */
    }
}
```

## Flag'ler

`serialPortReceive()` flag'leri her çağrıda yeniler, `serialPortGetFlags()` onları mirror'larıyla karşılaştırıp verir. Objenin içindeki flag'leri doğrudan okumayın. Flag'ler boolean değildir: `SERIAL_PORT_TRUE` `0xAA55`, `SERIAL_PORT_FALSE` `0x55AA` değerindedir. İkisi de 0'dan farklı olduğu için **`if (flag)` yazmayın**, her zaman karşılaştırın:

- `dataValid == SERIAL_PORT_TRUE` ise geçerli paket geldi.
- Hata flag'i `!= SERIAL_PORT_FALSE` ise hata var.

Böylece biti bozulan bir flag hiçbir zaman "her şey yolunda" anlamına gelmez.

| Flag | Anlamı |
|---|---|
| `dataValid` | Bu çağrıda geçerli bir paket alındı, sonuncusunun datası `serialPortReadData()` ile okunur |
| `commError` | Aşağıdaki hatalardan en az biri var |
| `noiseError` | Pakete ait olmayan baytlar geldi |
| `lengthError` | Length alanı izin verilen aralığın dışında |
| `crcError` | CRC uyuşmuyor |
| `timeoutError` | `rxTimeoutCalls` çağrıdır geçerli paket gelmedi. Bir sonraki geçerli pakete kadar kalır |
| `overrunError` | Bu çağrıda birden fazla geçerli paket geldi, yalnızca sonuncusu saklandı. `SERIAL_PORT_READ_LIMIT` dolunca da verilir: kalan baytlar bir sonraki çağrıda işlenir |
| `hardwareError` | UART sürücüsü hata bildirdi (framing, parite, noise, taşma) |
| `stateError` | Portun belleğinde bir bit hatası bulundu veya obje kurulmamış |

Bir çağrıda hem geçerli paket hem hata olabilir. İki geçerli paket üst üste geldiyse `dataValid` ve `overrunError`, paketten önce gürültü geldiyse `dataValid` ve `noiseError` birlikte görülür. Hatalı paketin datası hiçbir zaman verilmez, ondan önceki geçerli data okunabilir kalır.

## Datayı okuma

`serialPortReadData()` son geçerli paketin datasını ve uzunluğunu verdiğiniz alana kopyalar. Her paket bir kez okunur. Okunmayan data, bir sonraki geçerli paket gelince onunla değişir.

| Sonuç | Anlamı |
|---|---|
| `SERIAL_PORT_OK` | Yeni data kopyalandı |
| `SERIAL_PORT_NO_DATA` | Son okumadan beri geçerli paket gelmedi, alanınız değişmedi |
| `SERIAL_PORT_ERROR_READ_SIZE` | Data alanınızdan uzun. Alanınız değişmedi, data daha büyük bir alanla okunabilir |
| `SERIAL_PORT_ERROR_STATE` | Datanın uzunluğu bellekte bozulmuş. Data atıldı, alanınız değişmedi |

## Bellekteki bit hataları (SEU)

| Bozulan | Sonuç |
|---|---|
| Flag'ler, ayarların adresi, okunmamış datanın uzunluğu | Mirror ile bulunur ve bildirilir |
| Alma durumu, sayaçlar, length, CRC | Sınır kontrolü ve paketin CRC'si yakalar. Alınmakta olan paket ve ondan sonraki en çok bir `rxBuffer` boyu bayt kaybolabilir |
| **Data, CRC'ye girdikten sonra** | **Yakalanmaz.** Uygulama bir biti yanlış datayı hatasız alır |
| **Gönderilen data, CRC hesabından önce** | **Yakalanmaz.** Paket yanlış datayla ama doğru CRC ile gider |

Hiçbir durumda buffer dışına yazılmaz. Gerekçeler ve bütün sınırlamalar: [tasarım tanımlaması, Bölüm 7](docs/design_description.md#7-hata-yönetimi-ve-sınırlamalar).

`serialPortReceive()` `SERIAL_PORT_ERROR_NOT_INITIALIZED` dönerse veya `hardwareError` kalıcı olursa `uartInit()` ve `serialPortInit()` fonksiyonlarını yeniden çağırın. Örnek `main.c` bunu yapmaz.

## Kullanım koşulları

- `serialPortReceive()` periyodik çağrılmalı ve periyodu karşı tarafın gönderme periyodundan kısa olmalı. Uzun olursa paketler üst üste gelir ve `overrunError` oluşur.
- Timeout süresi, `rxTimeoutCalls` ile çağrı periyodunun çarpımıdır.
- İki çağrı arasında `SERIAL_PORT_READ_LIMIT` (128) bayttan az gelmeli. 115200 baud'da 10 ms'de 116 bayt gelir. Daha hızlı hatta fonksiyonu daha sık çağırın veya sınırı büyütüp süreyi yeniden ölçün.
- UART sürücüsü, iki çağrı arasında gelen baytları saklayabilmeli. EVKB sürücüsü 1024 bayt saklar, bu 115200 baud'da 88 ms eder.
- Ayarlar `const` olmalı ve obje kullanıldığı sürece yerinde kalmalı, çünkü obje yalnızca adreslerini saklar.
- UART sürücüsü arka planda gönderiyorsa (kesme, DMA) baytları kopyalamalı, çünkü `txBuffer` bir sonraki pakette yeniden kullanılır. EVKB sürücüsü kopyalar.
- Buffer'lar statik olmalı. `serialPortInit()` obje ve bütün portların buffer'ları arasındaki çakışmayı yakalar, ama ayarda yazan boyutun gerçek dizi boyutu olduğunu bilemez: `sizeof` kullanın.
- Bir objenin bütün fonksiyonlarını aynı görev (task) çağırmalı. Farklı objeler farklı görevlerde kullanılabilir.
- Yarım kalan bir paketin eksik baytları, hemen arkasından gelen paketlerden tamamlanır ve hepsi birlikte `crcError` ile atılır. Sonraki paketler sağlam alınır.

## Süre ölçümü

`source/timing_test.c`, runtime fonksiyonlarının ve UART kesmesinin en kötü süresini kartta DWT CYCCNT ile ölçer. Sınır 50 µs, yani 49.800 çevrimdir. Kablo gerekmez: UART1, gönderdiğini çipin içinde kendisi alır (loopback).

1. **Release** yapılandırmasını seçin: projeye sağ tıklayın, **Build Configurations → Set Active → Release**.
2. **Properties → C/C++ Build → Settings → MCU C Compiler → Preprocessor** içinde **Defined symbols** listesine `TIMING_TEST` ekleyin.
3. Projeyi derleyip karta yükleyin ve çalıştırın. PC aracını her zamanki gibi UART0'a bağlayın (115200 baud).
4. Her saniye fonksiyon başına bir paket gelir. İlk sayı cache boşken, ikincisi doluyken görülen en uzun süredir, birimi çevrimdir. 996'ya bölünce µs çıkar:

   `serialPortReceive, long packets: 012345 / 012345 cycles` (biçim örneği, ölçüm değil)

   Aynı değerler hata ayıklayıcıda `testResults` dizisinde de görünür.
5. İş bitince `TIMING_TEST` satırını silin. Tanımlı değilken bu dosyadan üretim koduna hiçbir şey girmez.

`Init` yazan iki satır 50 µs sınırının dışındadır. Sonuçları [zaman bütçesindeki](docs/design_description.md#zaman) tahminlerin yerine yazın.

## Doğrulama

Testleri çalıştırma (bu klasörde, gcc ile):

```
mkdir build
gcc -std=c99 -Isource -Itest source/serial_port.c source/serial_port_config.c test/uart_driver_sim.c test/test_serial_port.c -o build/test_serial_port
build/test_serial_port
gcc -std=c99 -Itest/stub -Isource test/test_uart_driver.c -o build/test_uart_driver
build/test_uart_driver
python test/test_packet.py
```

Son komut, PC aracı ile C sürücüsüne aynı baytları verip ikisinin aynı paketleri kurduğunu, kabul ve reddettiğini karşılaştırır.

MC/DC ölçümü (clang 18 veya üstü):

```
clang -std=c99 -fprofile-instr-generate -fcoverage-mapping -fcoverage-mcdc -Isource -Itest source/serial_port.c source/serial_port_config.c test/uart_driver_sim.c test/test_serial_port.c -o build/test_mcdc
build/test_mcdc
llvm-profdata merge default.profraw -o build/test_mcdc.profdata
llvm-cov report build/test_mcdc -instr-profile=build/test_mcdc.profdata --show-mcdc-summary source/serial_port.c source/serial_port_config.c
```

`uart_driver.c` için aynı adımlar `-Itest/stub -Isource test/test_uart_driver.c` ile yapılır.

| Kontrol | Sonuç |
|---|---|
| Gereksinim tabanlı birim testleri | Paket sürücüsünde 69 testin 69'u, UART sürücüsünde 20 testin 20'u geçti. SP-50 (süre) dışında her gereksinimin en az bir testi var |
| PC aracı uyum testi (`test_packet.py`) | 7 testin 7'si geçti |
| Satır, dallanma ve MC/DC kapsamı (PC'de, kaynak kod düzeyinde) | `serial_port.c`, `serial_port_config.c` ve `uart_driver.c` için %100; clang 18 ve gcc 14 ile ayrı ayrı ölçüldü |
| Tek bit hataları, birim testlerinde | Objenin her biti, gelen her baytta tek tek bozuldu. Yanlış data verilmedi, her kayıp bildirildi, alma yeniden çalıştı |
| Tek bit hataları, ARM makine kodunda (-Os, -O0) | 50.000 denemede rastgele bir komuttan sonra obje veya buffer'larda rastgele bir bit bozuldu. Buffer dışına yazılmadı, program durmadı, objedeki hiçbir hata yanlış data verdirmedi. **Korunmayan yer:** buffer'lardaki hataların 2.300'ünde bir biti yanlış data alındı, 579'unda bir biti yanlış data doğru CRC ile gönderildi |
| Adres ve tanımsız davranış denetimi (ASan, UBSan) | Bulgu yok |
| MISRA C:2012 (misracheck ve cppcheck, NXP dosyaları hariç) | Yalnızca aşağıdaki sapmalar |
| Derleyici uyarıları (gcc, clang, arm-none-eabi-gcc) | Yok |
| Proje dosyasındaki ayarlarla derleme (arm-none-eabi-gcc 13.2) | Debug, Release ve `TIMING_TEST` ile Release uyarısız. Release: 24 KB flash, 15 KB RAM (8 KB'ı stack ve heap) |
| Benzetilmiş RT1176'da çalıştırma (Renode 1.17.1) | Flash'tan açılış, 996 MHz ve 115200 baud doğru. Noise, parite, framing, taşma ve timeout doğru flag'lerle bildirildi. İki UART'a aynı anda tam hızda gönderilen 1000 pakette bayt kaybı olmadı, kart her 10 ms'nin son paketini cevapladı ve `overrunError` bildirdi. |
| Tek bit hataları, benzetilmiş kartta program çalışırken | 1.758 bit değiştirildi. Sessiz paket kaybı olmadı, alma her seferinde kendiliğinden toparlandı, bir hatada en çok 4 paket kayboldu. Kurulum bilgisi, ayar adresi veya UART'ın hazır bilgisi bozulunca port kapandı (yeniden init gerekir). **Korunmayan yer:** buffer'lardaki 66 hatada bir biti yanlış data hatasız göründü |
| PC aracı benzetilmiş karta bağlıyken | **Hata üret** listesindeki bütün seçenekler beklenen flag'i verdi. 20 ms aralıkla 501 paketin 500'ü geri geldi, ikisi aynı 10 ms'lik adıma düşen bir pakette kart `overrunError` bildirdi. İki UART da denendi |
| Mutasyon testi | Koda tek tek 678 hata eklendi, testler 668'ini yakaladı. Kalan 10'u incelendi: etkisiz veya PC testinde görülemeyen değişiklikler (örneğin kesme sonundaki bariyer) |
| Süre (SP-50) | **Kartta ölçülmedi.** Makine kodundan tahmin: `serialPortReceive()` en kötü 14 µs, cache boşken 40 µs |

**Proje gerçek kartta çalıştırılmadı ve MCUXpresso IDE'nin kendisinde açılmadı.** Proje dosyası, NXP'nin aynı kart için yayımladığı projelerdeki ayarlarla hazırlandı.

MISRA sapmaları:

- **Dir 4.8** (tavsiye): `serialPort_t` yapısının içi uygulamaya açık. Objeleri uygulama tanımlar, böylece dinamik bellek gerekmez.
- **Rule 11.4** (tavsiye): Çakışma kontrolü (`checkMemory`, `setAreas`) adresleri karşılaştırmak için `uintptr_t` tipine çevirir; farklı dizilerin göstericilerini doğrudan karşılaştırmak tanımsız davranıştır. Register adresleri NXP'nin makrolarıyla (`LPUART1`, `GPIO9`) tamsayıdan göstericiye çevrilir.
- **Rule 8.7** (tavsiye): Kesme fonksiyonları tek dosyada kullanılıyor görünür, ama onları `startup/` içindeki kesme tablosu çağırır.
- **Dir 3.1** (gerekli, yalnızca `main.c`): Örnek uygulamanın gereksinimi yoktur.

Bu paket tek başına DAL A uygunluğu sağlamaz: hedef işlemcide test, WCET ve stack analizi, bağımsız gözden geçirme, kullanılan araçların kalifikasyonu ve object code kapsamı sizin sürecinizde yapılmalıdır. WCET için başlangıç noktası [zaman bütçesi](docs/design_description.md#zaman) ve [süre ölçümüdür](#süre-ölçümü).

## PC aracı

![PC aracı](docs/arac.png)

`gui/baslat.bat` dosyasına çift tıklayın veya `python gui/app.py` yazın. Python 3.8 veya üstü yeterlidir, ek paket gerekmez.

**İlk deneme (kart gerekmez):** Port listesinden **DEMO**'yu seçip **Bağlan**'a, sonra **Gönder**'e basın. Benzetilmiş kart sağlam paketi aynı datayla cevaplar, bozuk pakette hangi flag'in oluşacağını yazar.

**Kartla kullanım:** Örnek proje için yukarıdaki [Kartta çalıştırma](#kartta-çalıştırma) adımları yeterlidir. Kendi uygulamanızda portu, baud rate'i ve diğer hat ayarlarını kartla aynı seçin. Paket ayarlarını karttaki obje ile eşleştirin; ilk açılıştaki değerler örnekteki UART0 objesine uyar.

| Araçta | Karttaki objede |
|---|---|
| Gönderilen header | `rxHeader` |
| Beklenen header | `txHeader` |
| Bayt sırası | `byteOrder` |
| Alınan data (en az, en çok) | Kartın gönderdiği data boyutu |
| CRC ve CRC kapsamı | `serialPortConfigCalculateCrc()` |

- **Tekrarla** paketi verilen aralıkla gönderir. Data değişirse yeni değer hemen kullanılır.
- **Hata üret** paketi bilerek bozar ve kartta hangi flag'in beklendiğini gösterir. Flag'leri kart üzerinde böyle deneyebilirsiniz.
- **Arka arkaya 4 paket** seçeneğinde ilk üç paketin datası ters çevrilmiştir. Kart son paketi, yani yazdığınız datayı geri yollar ve `overrunError` bildirir. Paketler kartın iki 10 ms'lik adımına bölünürse öncesinde ters çevrilmiş bir data da gelir.
- **Paketsiz gönder** yalnızca yazdığınız baytları gönderir.
- Listede bir satıra tıklayınca paketin alanları altta ayrı ayrı görünür. **CSV kaydet** listeyi Excel'in açtığı biçimde yazar (en çok son 20.000 satır).
- Yalnızca kabloyu denemek için adaptörün TX ve RX uçlarını birleştirin ve iki header'ı aynı yapın: gönderilen her paket geri gelir.

| Belirti | Olası neden |
|---|---|
| Hep "Gürültü" veya "Hat hatası" | Baud rate, veri biti, parite, dur biti veya header farklı |
| Hep "Length hatası" | Bayt sırası veya alınan data sınırları farklı |
| Hep "CRC hatası" | CRC türü veya kapsamı farklı |
| "Başka bir programda açık" | Portu başka bir terminal programı kullanıyor |

## Lisanslar

NXP dosyaları BSD-3-Clause, `CMSIS/` dosyaları Apache-2.0 lisanslıdır, metinleri `licenses/` içindedir.
