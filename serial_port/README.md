# Seri port: C sürücüsü, RT1170 projesi ve PC aracı

Aynı paket yapısını konuşan üç parça:

- **C sürücüsü** (`source/serial_port…`): UART üzerinden paket gönderen, alan ve kontrol eden durum makinesi. C99, MISRA C:2012, DO-178C DAL A hedefiyle yazıldı.
- **MIMXRT1170-EVKB projesi** (bu klasörün kendisi): sürücüyü kartta çalıştıran MCUXpresso IDE projesi.
- **PC aracı** (`gui/`): COM port ve baud rate seçip aynı paketleri gönderen, alan ve bilerek bozuk paket üretebilen program.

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
| `source/main.c` | Örnek uygulama, 10 ms'de bir çalışır | Yerine kendi uygulamanız gelir |
| `board/` | Pin, saat ve MPU ayarları (NXP dosyalarından uyarlandı) | Kart değişirse |
| `drivers/`, `device/`, `CMSIS/`, `startup/`, `xip/` | MCUXpresso SDK 2.16.100 dosyaları, değiştirilmedi | Kart değişirse |
| `test/` | Birim testleri ve benzetilmiş UART'lar, karta derlenmez | |
| `gui/` | PC aracı | |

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
2. `serial_port_config.h` içinde port ID'lerini ve data boyutlarını, `serial_port_config.c` içinde `SerialPortConfig_Table` satırlarını kendi portlarınıza göre düzenleyin. Her port dört buffer ister: gönderme, alma, data ve datanın mirror'ı.
3. Başka bir kartta `uart_driver.c` yerine o kartın sürücüsünü yazın ve `Uart_...` fonksiyonlarını aynı bırakın.

Her port bir `SerialPort_t` objesidir. Kullanımı:

```c
static SerialPort_t s_uart0;

void App_Init(void)
{
    const SerialPort_Status_t status      = SerialPort_Init(&s_uart0, &SerialPortConfig_Table[SERIAL_PORT_ID_UART0]);
    const Uart_Flag_t         isUartReady = Uart_Init(UART_CHANNEL_0, 115200U);

    if ((status != SERIAL_PORT_OK) || (isUartReady != UART_TRUE))
    {
        /* Ayarlar hatalı: status hangi ayarın hatalı olduğunu söyler */
    }
}

void App_Step10ms(void)
{
    uint8_t  data[SERIAL_PORT_UART0_RX_DATA_SIZE];
    uint16_t length;

    (void)SerialPort_Receive(&s_uart0);

    if (SerialPort_ReadData(&s_uart0, data, (uint32_t)sizeof(data), &length) == SERIAL_PORT_OK)
    {
        /* Yeni data: data[0] .. data[length - 1] */
    }

    g_modelInput.dataValid    = (s_uart0.flags.dataValid == SERIAL_PORT_TRUE);
    g_modelInput.commError    = (s_uart0.flags.commError != SERIAL_PORT_FALSE);
    g_modelInput.overrunError = (s_uart0.flags.overrunError != SERIAL_PORT_FALSE);

    if (SerialPort_Send(&s_uart0, g_modelOutput.data, (uint16_t)sizeof(g_modelOutput.data)) != SERIAL_PORT_OK)
    {
        /* Gönderilemedi */
    }
}
```

## Flag'ler

`SerialPort_Receive()` her çağrıda `port->flags` içindeki flag'leri yeniler. Flag'ler boolean değildir: `SERIAL_PORT_TRUE` `0xAA55`, `SERIAL_PORT_FALSE` `0x55AA` değerindedir. İkisi de 0'dan farklı olduğu için **`if (flag)` yazmayın**, her zaman karşılaştırın:

- `dataValid == SERIAL_PORT_TRUE` ise geçerli paket geldi.
- Hata flag'i `!= SERIAL_PORT_FALSE` ise hata var.

Böylece biti bozulan bir flag hiçbir zaman "her şey yolunda" anlamına gelmez.

| Flag | Anlamı |
|---|---|
| `dataValid` | Bu çağrıda geçerli bir paket alındı, sonuncusunun datası `SerialPort_ReadData()` ile okunur |
| `commError` | Aşağıdaki hatalardan en az biri var |
| `noiseError` | Pakete ait olmayan baytlar geldi |
| `lengthError` | Length alanı izin verilen aralığın dışında |
| `crcError` | CRC uyuşmuyor |
| `timeoutError` | `rxTimeoutCalls` çağrıdır geçerli paket gelmedi. Bir sonraki geçerli pakete kadar kalır |
| `overrunError` | Bu çağrıda birden fazla geçerli paket geldi, yalnızca sonuncusu saklandı. `rxReadLimit` dolunca da verilir, çünkü sürücüde daha yeni bir paket kalmış olabilir |
| `hardwareError` | UART sürücüsü hata bildirdi (framing, parite, noise, taşma) |
| `stateError` | Portun belleğinde bir bit hatası bulundu veya obje kurulmamış |

Bir çağrıda hem geçerli paket hem hata olabilir. İki geçerli paket üst üste geldiyse `dataValid` ve `overrunError`, paketten önce gürültü geldiyse `dataValid` ve `noiseError` birlikte görülür. Hatalı paketin datası hiçbir zaman verilmez, ondan önceki geçerli data okunabilir kalır.

## Datayı okuma

`SerialPort_ReadData()` son geçerli paketin datasını ve uzunluğunu verdiğiniz alana kopyalar. Her paket bir kez okunur. Okunmayan data, bir sonraki geçerli paket gelince onunla değişir.

| Sonuç | Anlamı |
|---|---|
| `SERIAL_PORT_OK` | Yeni data kopyalandı |
| `SERIAL_PORT_NO_DATA` | Son okumadan beri geçerli paket gelmedi, alanınız değişmedi |
| `SERIAL_PORT_ERROR_READ_SIZE` | Data alanınızdan uzun. Alanınız değişmedi, data daha büyük bir alanla okunabilir |
| `SERIAL_PORT_ERROR_DATA_CORRUPTED` | Data alındıktan sonra bellekte bozulmuş. Data atıldı, alanınızdaki değerler geçersiz |

## Bellekteki bit hataları (SEU)

| Ne | Nasıl korunuyor | Bir biti bozulursa |
|---|---|---|
| Flag'ler ve dönüş değerleri | Birçok biti farklı değerler: `0xAA55`, `0x55AA` | Hata var veya data geçersiz olarak okunur |
| Port ayarları | `const`, yani flash'ta. Objede yalnızca adresi, üç kopya halinde durur | Sağlam iki kopya kullanılır, bozuk olan onarılır, `stateError` |
| Alma değişkenleri (durum, sayaçlar, length) | Her birinin bitleri ters çevrilmiş bir mirror'ı var, kullanmadan önce karşılaştırılır | Alınmakta olan paket atılır, alma baştan başlar, `stateError` |
| Alınan data ve uzunluğu | Mirror. Okurken karşılaştırılır | Data atılır, `ERROR_DATA_CORRUPTED` |
| `rxBuffer` | CRC. Data kopyalandıktan sonra bir kez daha kontrol edilir | Paket atılır, `crcError` veya `stateError` |
| `txBuffer` | CRC. Paket, CRC hesabından sonra yeniden yazılır | Karşı taraf paketi atar |
| UART sürücüsü | Sayaçlar üç kopya, hazır bilgisi iki kopya. Bekleyen baytları paketin CRC'si korur | Sayaçta etkisi olmaz, baytta paket atılır |

Bu yüzden tek bir bit hatası yanlış datanın geçerli sayılmasına yol açmaz ve portu durdurmaz. Kaybolan paket bildirilir, sonraki paketler alınmaya devam eder.

Kapsam dışında kalanlar: stack, işlemci ve UART register'ları, flash ve cache. RT1170'in RAM'i için donanımda ECC vardır (FlexRAM), bu proje onu açmaz. `timeoutError` kalıcı olursa `Uart_Init()` ve `SerialPort_Init()` fonksiyonlarını yeniden çağırın, bozulan UART register'ları da böyle düzelir.

## Kullanım koşulları

- `SerialPort_Receive()` periyodik çağrılmalı ve periyodu karşı tarafın gönderme periyodundan kısa olmalı. Uzun olursa paketler üst üste gelir ve `overrunError` oluşur.
- Timeout süresi, `rxTimeoutCalls` ile çağrı periyodunun çarpımıdır.
- UART sürücüsü, iki çağrı arasında gelen baytları saklayabilmeli. EVKB sürücüsü 1024 bayt saklar, bu 115200 baud'da 88 ms eder.
- `rxReadLimit`, UART sürücüsünün saklayabildiği bayttan büyük olmalı (örnekte 1024 + 1). Küçük olursa son paket sürücüde kalabilir.
- Ayarlar `const` olmalı ve obje kullanıldığı sürece yerinde kalmalı, çünkü obje yalnızca adreslerini saklar.
- UART sürücüsü arka planda gönderiyorsa (kesme, DMA) baytları kopyalamalı, çünkü `txBuffer` bir sonraki pakette yeniden kullanılır. EVKB sürücüsü kopyalar.
- Buffer'lar statik olmalı ve hiçbir parçaları başka bir alanla ortak olmamalı. Sürücü yalnızca aynı adresin iki kez verildiğini yakalar.
- Bir objenin bütün fonksiyonlarını aynı görev (task) çağırmalı. Farklı objeler farklı görevlerde kullanılabilir.
- Yarım kalan bir paketin eksik baytları, hemen arkasından gelen paketlerden tamamlanır ve hepsi birlikte `crcError` ile atılır. Sonraki paketler sağlam alınır.

## Gereksinimler

Kaynak koddaki ve testlerdeki numaralar bu tabloları gösterir. SP paket sürücüsünün, UD EVKB'nin UART sürücüsünün gereksinimleridir. `main.c` örnek uygulamadır, gereksinimi yoktur.

| No | Gereksinim |
|---|---|
| SP-01 | Paket sırasıyla 3 bayt header, 2 bayt length, data ve 4 bayt CRC'den oluşur. |
| SP-02 | Length alanı data baytlarının sayısıdır. |
| SP-03 | Length ve CRC alanlarının bayt sırası `byteOrder` ayarına uyar. |
| SP-04 | CRC, `SerialPortConfig_CalculateCrc()` ile CRC'den önceki bütün baytlar üzerinden, port ID'si verilerek hesaplanır. |
| SP-05 | Ayarlar geçerliyse `SerialPort_Init()` ayarların adresini objede saklar, durum makinesini, okunmamış datayı ve flag'leri sıfırlar, `SERIAL_PORT_OK` döner. |
| SP-06 | `SerialPort_Init()` obje veya ayar adresi NULL ise `ERROR_NULL_POINTER` döner. |
| SP-07 | `SerialPort_Init()` dört buffer adresinden biri NULL ise `ERROR_NULL_POINTER` döner. |
| SP-08 | `SerialPort_Init()` ID, `SERIAL_PORT_ID_COUNT` değerinden küçük değilse `ERROR_ID` döner. |
| SP-09 | `SerialPort_Init()` buffer'lardan ikisi aynı adresteyse `ERROR_SHARED_BUFFER` döner. |
| SP-10 | `SerialPort_Init()` `byteOrder` tanımlı bir değer değilse `ERROR_BYTE_ORDER` döner. |
| SP-11 | `SerialPort_Init()` `txBuffer` 1 bayt datalı paketi alamıyorsa `ERROR_TX_BUFFER_SIZE` döner. |
| SP-12 | `SerialPort_Init()` `rxLengthMin` 0 ise veya `rxLengthMax` değerinden büyükse `ERROR_RX_LENGTH_RANGE` döner. |
| SP-13 | `SerialPort_Init()` `rxBuffer` en uzun paketi alamıyorsa `ERROR_RX_BUFFER_SIZE` döner. |
| SP-14 | `SerialPort_Init()` `rxData` en uzun datayı alamıyorsa `ERROR_RX_DATA_SIZE` döner. |
| SP-15 | `SerialPort_Init()` başarılı olmadan çağrılan `SerialPort_Send()`, `SerialPort_Receive()` ve `SerialPort_ReadData()` UART'a erişmeden `ERROR_NOT_INITIALIZED` döner. `SerialPort_Receive()` ayrıca `stateError` verir. |
| SP-16 | `SerialPort_Send()` paketi `txBuffer` içinde kurar; port ID'si, adres ve boyutla `SerialPortConfig_Send()` fonksiyonuna verir. |
| SP-17 | `SerialPort_Send()` obje veya data adresi NULL ise `ERROR_NULL_POINTER` döner. |
| SP-18 | `SerialPort_Send()` length 0 ise veya paket `txBuffer`'a sığmıyorsa hiçbir şey göndermeden `ERROR_TX_LENGTH` döner. |
| SP-19 | `SerialPort_Send()`, `SerialPortConfig_Send()` hata bildirirse `ERROR_TX_HARDWARE` döner. |
| SP-20 | `SerialPort_Receive()` obje adresi NULL ise `ERROR_NULL_POINTER` döner. |
| SP-21 | `SerialPort_Receive()` her çağrının başında bütün flag'leri `SERIAL_PORT_FALSE` yapar. |
| SP-22 | Bir çağrı, bekleyen bayt kalmayınca veya `rxReadLimit` okuma yapılınca biter. |
| SP-23 | Durum makinesi alanları header, length, data, CRC sırasıyla alır ve paket bitince yeniden header arar. |
| SP-24 | Son 3 bayt `rxHeader` ile aynıysa paket başlar. Değilse en eski bayt atılır ve `noiseError` verilir. |
| SP-25 | Length alanı `rxLengthMin` ile `rxLengthMax` arasında değilse `lengthError` verilir ve paket atılır. |
| SP-26 | CRC farklıysa `crcError` verilir ve paket atılır, `rxData` değişmez. |
| SP-27 | CRC doğruysa data `rxData` içine yazılır ve `dataValid` verilir. |
| SP-28 | `SerialPortConfig_Receive()` hata bildirirse `hardwareError` verilir ve alınmakta olan paket atılır. |
| SP-29 | `rxTimeoutCalls` çağrı boyunca geçerli paket gelmezse `timeoutError` verilir ve bir sonraki geçerli pakete kadar kalır. 0 ise bu denetim kapalıdır. |
| SP-30 | Durum tanımsız bir değerdeyse veya bayt sayacı `rxBuffer` dışını gösteriyorsa `stateError` verilir, `rxBuffer` dışına yazılmaz ve durum makinesi baştan başlar. |
| SP-31 | `commError`, diğer hata flag'lerinden en az biri varsa verilir. |
| SP-32 | Gönderme ve alma fonksiyonları UART'ı port ID'sine göre seçer. Bilinmeyen ID hata döndürür. |
| SP-33 | Alma fonksiyonu beklemeden hata, bir bayt veya bayt yok sonucunu döndürür. |
| SP-34 | Örnek CRC fonksiyonu CRC-32 (IEEE 802.3) hesaplar: `"123456789"` için `0xCBF43926`. |
| SP-35 | Header'ı alınan paket, o çağrı dahil `rxTimeoutCalls` çağrı içinde tamamlanmazsa atılır. 0 ise bu denetim kapalıdır. |
| SP-36 | `SerialPort_Init()` `rxReadLimit` en uzun iki paketten küçükse `ERROR_RX_READ_LIMIT` döner. |
| SP-37 | Bir çağrıda birden fazla geçerli paket gelirse sonuncusunun datası saklanır ve `overrunError` verilir. |
| SP-38 | Bir çağrıda `rxReadLimit` okuma yapılırsa ve bekleyen bayt kalmadığı görülmezse `overrunError` verilir. |
| SP-39 | `SerialPort_ReadData()` son geçerli paketin datasını ve uzunluğunu kopyalar, `SERIAL_PORT_OK` döner. Her paket bir kez okunur. |
| SP-40 | `SerialPort_ReadData()` adreslerden biri NULL ise `ERROR_NULL_POINTER` döner. |
| SP-41 | `SerialPort_ReadData()` okunmamış data yoksa `NO_DATA`, data verilen alandan uzunsa `ERROR_READ_SIZE` döner. İkisinde de hiçbir şey kopyalamaz, sığmayan data okunmamış kalır. |
| SP-42 | `SERIAL_PORT_TRUE` ile `SERIAL_PORT_FALSE` 16 bitin hepsinde farklıdır. `SERIAL_PORT_OK` diğer dönüş değerlerinden en az 6 bit, alma sonuçları birbirinden 8 bit farklıdır. |
| SP-43 | Ayarların adresi üç kopya halinde saklanır. Biri bozulursa diğer ikisi kullanılır, `SerialPort_Receive()` bozuk olanı onarır ve `stateError` verir. Üçü de farklıysa obje kurulmamış sayılır. |
| SP-44 | Alma değişkenleri kullanılmadan önce mirror'larıyla karşılaştırılır. Fark varsa `stateError` verilir, alınmakta olan paket atılır ve durum makinesi baştan başlar. |
| SP-45 | `SerialPort_ReadData()` datayı ve uzunluğunu mirror'larıyla karşılaştırır. Fark varsa data atılır ve `ERROR_DATA_CORRUPTED` döner. |
| SP-46 | `txBuffer` CRC hesabından önce veya hesap sırasında bozulursa paketin CRC'si uymaz, böylece karşı taraf paketi atar. |
| SP-47 | `rxBuffer` CRC kontrolünden sonra, data kopyalanırken bozulursa data verilmez ve `stateError` verilir. |

| No | Gereksinim |
|---|---|
| UD-01 | `Uart_Init()` UART'ı istenen baud rate, 8 veri biti, paritesiz ve 1 dur biti ile kurar, bekleyen baytları siler, almayı başlatır ve `UART_TRUE` döner. |
| UD-02 | `Uart_Init()` kanal yoksa veya baud rate elde edilemiyorsa (0 dahil) `UART_FALSE` döner, kanal kapalı kalır. |
| UD-03 | Olmayan veya kurulmamış kanalda hiçbir fonksiyon donanıma erişmez. `Uart_Write()` ve `Uart_IsByteWaiting()` `UART_FALSE`, `Uart_ReadAndClearError()` `UART_TRUE`, `Uart_ReadByte()` 0 döner. |
| UD-04 | `Uart_Write()` baytları kopyalar ve `UART_TRUE` döner. Baytlar arka planda sırayla gönderilir, bitince gönderme kesmesi kapanır. |
| UD-05 | `Uart_Write()` adres NULL ise veya baytların hepsi buffer'a sığmıyorsa hiçbirini almadan `UART_FALSE` döner. |
| UD-06 | Alınan baytlar geliş sırasıyla verilir. |
| UD-07 | Framing, parite veya noise hatalı bayt verilmez, onun yerinde hata bildirilir. |
| UD-08 | Donanımın alma FIFO'su taşarsa hata, kayıptan önceki son baytın arkasından bildirilir ve alma devam eder. |
| UD-09 | Alma buffer'ı dolarsa son yerine hata yazılır, yer açılana kadar gelen baytlar atılır. |
| UD-10 | En eski kayıt hataysa `Uart_ReadAndClearError()` onu siler ve `UART_TRUE` döner. |
| UD-11 | Bir kesme en çok bir alınan baytı (veya taşmayı) ve bir gönderilecek baytı işler. |
| UD-12 | Alma ve gönderme sayaçları üç kopya halinde saklanır. Bir kopyadaki bit hatasının etkisi olmaz. |
| UD-13 | Kanalın hazır bilgisi iki kopya halinde saklanır. Biri bozulursa kanal çalışmaya devam eder ve bozuk olan onarılır. |
| UD-14 | Alma buffer'ında bozulan bir bit yalnızca o baytı etkiler: bayt değişir veya yerinde hata bildirilir. Hata kaydı bayta dönüşmez. |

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
| Gereksinim tabanlı birim testleri | Paket sürücüsünde 65 testin 65'i, UART sürücüsünde 17 testin 17'si geçti. Her gereksinimin en az bir testi var |
| Satır, dallanma ve MC/DC kapsamı (PC'de, kaynak kod düzeyinde) | `serial_port.c`, `serial_port_config.c` ve `uart_driver.c` için %100; clang 18 ve gcc 14 ile ayrı ayrı ölçüldü |
| Tek bit hataları, birim testlerinde | Portun belleğindeki her bit, gelen her baytta tek tek bozuldu. Yanlış data verilmedi, yalnızca o anda gelen paket kaybolabildi ve bu bildirildi |
| Tek bit hataları, ARM makine kodunda (-Os, -O0, -O3) | 300.000 denemede rastgele bir komuttan sonra rastgele bir bit bozuldu. Yanlış data verilmedi, gönderilirken bozulan paketlerin CRC'si uymadı, buffer dışına yazılmadı, program durmadı, her kayıp bildirildi |
| Adres ve tanımsız davranış denetimi (ASan, UBSan) | Bulgu yok |
| MISRA C:2012 (misracheck ve cppcheck, NXP dosyaları hariç) | Yalnızca aşağıdaki sapmalar |
| Derleyici uyarıları (gcc, clang, arm-none-eabi-gcc) | Yok |
| Proje dosyasındaki ayarlarla derleme (arm-none-eabi-gcc 13.2) | Debug ve Release uyarısız. Debug: 37 KB flash, 15 KB RAM (8 KB'ı stack ve heap) |
| Benzetilmiş RT1176'da çalıştırma (Renode 1.17.1) | Flash'tan açılış, 996 MHz ve 115200 baud doğru. Noise, parite, framing, taşma ve timeout doğru flag'lerle bildirildi. İki UART'a aynı anda tam hızda gönderilen 1000 pakette bayt kaybı olmadı, kart her 10 ms'nin son paketini cevapladı ve `overrunError` bildirdi. Çalışırken bozulan 9.616 bit yanlış cevaba yol açmadı, kart her seferinde çalışmaya devam etti |
| PC aracı benzetilmiş karta bağlıyken | **Hata üret** listesindeki her hatada kart beklenen flag'i bildirdi, 20 ms arayla gönderilen 501 paketin hepsi geri geldi |

**Proje gerçek kartta çalıştırılmadı ve MCUXpresso IDE'nin kendisinde açılmadı.** Proje dosyası, NXP'nin aynı kart için yayımladığı projelerdeki ayarlarla hazırlandı.

MISRA sapmaları:

- **Dir 4.8** (tavsiye): `SerialPort_t` yapısının içi uygulamaya açık. Objeleri uygulama tanımlar, böylece dinamik bellek gerekmez.
- **Rule 11.4** (tavsiye): Register adresleri NXP'nin makrolarıyla (`LPUART1`, `GPIO9`) tamsayıdan göstericiye çevrilir.
- **Rule 8.7** (tavsiye): Kesme fonksiyonları tek dosyada kullanılıyor görünür, ama onları `startup/` içindeki kesme tablosu çağırır.
- **Dir 3.1** (gerekli, yalnızca `main.c`): Örnek uygulamanın gereksinimi yoktur.

Bu paket tek başına DAL A uygunluğu sağlamaz: hedef işlemcide test, WCET ve stack analizi, bağımsız gözden geçirme, kullanılan araçların kalifikasyonu ve object code kapsamı sizin sürecinizde yapılmalıdır. WCET için: `SerialPort_Receive()` en çok `rxReadLimit` bayt okur. CRC, en çok `rxReadLimit` artı en uzun bir paket kadar bayt üzerinden ikişer kez hesaplanır.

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
| CRC ve CRC kapsamı | `SerialPortConfig_CalculateCrc()` |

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
