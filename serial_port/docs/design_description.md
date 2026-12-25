# Tasarım tanımlaması: seri port paket sürücüsü

Bu doküman `source/` altındaki üç modülün tasarımını DO-178C Bölüm 11.10'daki başlıklara göre anlatır: `serial_port`, `serial_port_config` ve `uart_driver`. Kod değişince aynı commit'te güncellenir. Koddaki ve testlerdeki SP-xx ve UD-xx numaraları [Gereksinimler](#5-düşük-seviyeli-gereksinimler) bölümündeki tabloları gösterir.

Kapsam dışı: `main.c` (örnek uygulama), `timing_test.c` (yalnızca ölçüm derlemesi) ve NXP dosyaları.

| DO-178C 11.10 maddesi | Bölüm |
|---|---|
| Yazılım mimarisi, arayüzler | 1, 2 |
| Algoritmalar, durum makinesi | 3 |
| Veri akışı, kontrol akışı, zamanlama, kesmeler | 4 |
| Düşük seviyeli ve türetilmiş gereksinimler | 5 |
| Kaynak sınırları: bellek, stack, zaman | 6 |
| Hata yönetimi, koruma, sınırlamalar | 7 |
| İzlenebilirlik | 8 |

Bölümleme (partitioning), kullanıcı tarafından değiştirilebilen yazılım ve devre dışı bırakılmış kod yoktur. `timing_test.c` üretim derlemesinde boş bir derleme birimidir.

## 1. Mimari

```mermaid
flowchart TD
    app["Uygulama (main.c)"] -->|"serialPortInit, Send, Receive, GetFlags, ReadData"| sp["serial_port<br/>paket kurma, alma durum makinesi, flag'ler"]
    app -->|uartInit| ud
    sp -->|"serialPortConfigSend, Receive, CalculateCrc"| cfg["serial_port_config<br/>port ayarları, buffer'lar, CRC"]
    cfg -->|"uartWrite, uartRead"| ud["uart_driver<br/>kesmeli UART sürücüsü"]
    ud --> hw["LPUART1, LPUART7"]
    hw -->|kesme| ud
```

| Modül | Görevi | Projeye göre değişir mi? |
|---|---|---|
| `serial_port` | Paketi kurar, gelen baytlardan paketi çıkarır, hataları flag olarak verir | Hayır |
| `serial_port_config` | Port ID'leri, ayar tablosu, buffer'lar, CRC, ID'den UART kanalına geçiş | Evet |
| `uart_driver` | Baytları kesmeyle alır ve gönderir | Kart değişirse |

Her port bir `serialPort_t` objesidir. Objeler veri paylaşmaz. Dinamik bellek, özyineleme ve fonksiyon göstericisi yoktur.

## 2. Arayüzler

| Fonksiyon | Ne zaman | Görevi |
|---|---|---|
| `serialPortInit(port, config)` | Açılışta bir kez | Ayarların ve belleğin tek kontrolü, objeyi hazırlar |
| `serialPortReceive(port)` | Periyodik (örnekte 10 ms) | Bekleyen en çok `SERIAL_PORT_READ_LIMIT` baytı işler, flag'leri yeniler |
| `serialPortGetFlags(port, flags)` | `serialPortReceive()` sonrası | Flag'leri mirror'larıyla karşılaştırıp verir |
| `serialPortReadData(port, data, dataSize, length)` | `serialPortReceive()` sonrası | Son geçerli paketin datasını bir kez verir |
| `serialPortSend(port, data, length)` | İstenince | Paketi kurar ve UART sürücüsüne verir |
| `serialPortConfigSend / Receive / CalculateCrc` | `serial_port.c` çağırır | Projeye özel gönderme, alma ve CRC |
| `uartInit(channel, baudRate)` | Açılışta | UART'ı kurar |
| `uartWrite`, `uartRead` | `serial_port_config.c` çağırır | Baytları kopyalar, beklemez |

Parametre aralıkları header dosyalarındaki `@param … @range` satırlarındadır.

**Paket**

| Header | Length | Data | CRC |
|---|---|---|---|
| 3 bayt | 2 bayt | length kadar bayt | 4 bayt |

Length ve CRC'nin bayt sırası `byteOrder` ayarıdır. CRC; header, length ve data üzerindendir: CRC-32 (IEEE 802.3).

**Derleme zamanındaki sınırlar** (`serial_port_config.h`)

| Makro | Değer | Neyi sınırlar |
|---|---|---|
| `SERIAL_PORT_DATA_SIZE_MAX` | 64 | Data üzerindeki bütün döngüleri |
| `SERIAL_PORT_READ_LIMIT` | 128 | Bir `serialPortReceive()` çağrısının işlediği bayt ve hata sayısını |
| `SERIAL_PORT_ID_COUNT` | 2 | Init'teki çakışma kontrolünün döngülerini |

`SERIAL_PORT_READ_LIMIT`, iki çağrı arasında gelebilecek bayt sayısından büyük olmalıdır: 115200 baud'da 10 ms'de 116 bayt gelir. Baud rate yükselirse çağrı periyodu kısaltılır ya da sınır büyütülüp Bölüm 6'daki süre yeniden doğrulanır.

## 3. Alma durum makinesi

```mermaid
stateDiagram-v2
    [*] --> HEADER : serialPortInit
    HEADER --> HEADER : header değil (noiseError)
    HEADER --> LENGTH : son 3 bayt rxHeader
    LENGTH --> DATA : length aralıkta
    LENGTH --> HEADER : length aralık dışı (lengthError)
    DATA --> CRC : bütün data geldi
    CRC --> HEADER : CRC doğru (dataValid)
    CRC --> HEADER : CRC yanlış (crcError)
```

Her durumdan `HEADER`'a dönüşler (diyagramda gösterilmedi): UART hatası, paketin zaman aşımı, bit hatası.

| Durum | Olay | Koşul | Eylem | Yeni durum |
|---|---|---|---|---|
| Hepsi | Bayt | `rxCount >= rxBufferSize` veya durum tanımsız | Yazma yok, `stateError`, baştan başla | HEADER |
| Hepsi | UART hatası | | `hardwareError`, paketi at | HEADER |
| Hepsi | Çağrı sonu | Durum HEADER değil ve header'dan beri `rxTimeoutCalls` çağrı geçti | Paketi at | HEADER |
| HEADER | Bayt | 3 bayttan az var | Sakla | HEADER |
| HEADER | Bayt | Son 3 bayt `rxHeader` | CRC'yi header ile başlat | LENGTH |
| HEADER | Bayt | Son 3 bayt farklı | En eski baytı at, `noiseError` | HEADER |
| LENGTH | 1. bayt | | Sakla, CRC'ye kat | LENGTH |
| LENGTH | 2. bayt | `rxLengthMin <= length <= rxLengthMax` | CRC'ye kat, length'i sakla | DATA |
| LENGTH | 2. bayt | Aralık dışı | `lengthError` | HEADER |
| DATA | Bayt | Son data baytı değil | Sakla, CRC'ye kat | DATA |
| DATA | Bayt | Son data baytı | Sakla, CRC'ye kat | CRC |
| CRC | 1. – 3. bayt | | Sakla | CRC |
| CRC | 4. bayt | CRC eşit | Datayı `rxData`'ya kopyala, `dataValid`; bu çağrıda ikinci geçerli paketse `overrunError` | HEADER |
| CRC | 4. bayt | CRC farklı | `crcError` | HEADER |

Durum değerleri (`0x55AA`, `0xAA55`, `0x5AA5`, `0xA55A`) birbirinden en az 8 bit farklıdır. Bu yüzden tek bit hatası bir durumu başka bir duruma çevirmez.

**CRC:** 4 bitlik tablo (16 girdi, 64 bayt, flash'ta) her bayt için iki kez kullanılır. 256 girdili tablo yerine bu seçildi: 1 KB yerine 64 bayt doğrulanır ve cache boşken flash'tan 32 yerine 2 satır okunur. Alınan paketin CRC'si baytlar geldikçe hesaplanır, bu yüzden paket sonunda ek bir iş birikmez.

## 4. Veri akışı ve kontrol akışı

**Alma:** UART FIFO → kesme (`addEvent`) → `rxEvents` halkası → `uartRead` → `events` (stack) → `parseByte` → `rxBuffer` → CRC doğruysa `rxData` → `serialPortReadData` → uygulama.

**Gönderme:** uygulama → `serialPortSend` → `txBuffer` → `uartWrite` → `txBytes` halkası → kesme (`sendNextByte`) → UART FIFO.

**Kontrol akışı:** Uygulama bütün fonksiyonları tek bir görevden çağırır. Hiçbir fonksiyon beklemez. `serial_port` ve `serial_port_config` kesmede çalışmaz.

**Kesme ile uygulama arasındaki paylaşılan veri** (`channel_t`)

| Veri | Yazan | Okuyan | Neden kilit gerekmez |
|---|---|---|---|
| `rxWritten` | Kesme | İkisi | 32 bitlik tek yazma, tek yazar |
| `rxRead` | Uygulama | İkisi | 32 bitlik tek yazma, tek yazar |
| `txWritten` | Uygulama | İkisi | 32 bitlik tek yazma, tek yazar |
| `txRead` | Kesme | İkisi | 32 bitlik tek yazma, tek yazar |
| `rxEvents[]` | Kesme yazar; uygulama okuyup hata kaydıyla değiştirir | İkisi | Bir girdiyi aynı anda tek taraf kullanır, sıra sayaçla devredilir |
| `txBytes[]` | Uygulama yazar; kesme okuyup sıfırlar | İkisi | Aynı |
| `isReady` | Uygulama, kesme kapalıyken | Uygulama | Kesme kullanmaz |

Paylaşılan alanlar `volatile` tanımlıdır ve sayaç her zaman girdiden sonra yazılır. `CTRL` register'ındaki kesme bitleri NXP fonksiyonlarında kesmeler kapatılarak değiştirilir. Sayaçlar durmadan artar, konum buffer boyutuna bölümünden kalandır. Boyutlar 2'nin kuvveti olduğu için 32 bit taşması sorun çıkarmaz.

## 5. Düşük seviyeli gereksinimler

**Kaynak** sütunu: **İ** gereksinimin projenin isteklerinden ve kod incelemesi maddelerinden geldiğini, **T** türetilmiş olduğunu gösterir (tasarım kararından doğdu, gerekçesi aşağıda). **Durum** sütunu, kod incelemesinin bir önceki sürüme göre etkisidir.

| No | Kaynak | Gereksinim | Durum |
|---|---|---|---|
| SP-01 | İ | Paket sırasıyla 3 bayt header, 2 bayt length, data ve 4 bayt CRC'den oluşur. | kalıyor |
| SP-02 | İ | Length alanı data baytlarının sayısıdır. | kalıyor |
| SP-03 | İ | Length ve CRC alanlarının bayt sırası `byteOrder` ayarına uyar. | kalıyor |
| SP-04 | İ | CRC, `serialPortConfigCalculateCrc()` ile CRC'den önceki bütün baytlar üzerinden, port ID'si verilerek hesaplanır. Alırken baytlar geldikçe, gönderirken bir kerede hesaplanır. | değişiyor |
| SP-05 | İ | Ayarlar geçerliyse `serialPortInit()` ayarların adresini objede saklar, durum makinesini, okunmamış datayı ve flag'leri sıfırlar, `SERIAL_PORT_OK` döner. | kalıyor |
| SP-06 | İ | `serialPortInit()` obje veya ayar adresi NULL ise `ERROR_NULL_POINTER` döner. | kalıyor |
| SP-07 | İ | `serialPortInit()` üç buffer adresinden biri NULL ise `ERROR_NULL_POINTER` döner. | değişiyor |
| SP-08 | İ | `serialPortInit()` ID, `SERIAL_PORT_ID_COUNT` değerinden küçük değilse `ERROR_ID` döner. | kalıyor |
| SP-09 | İ | `serialPortInit()` obje, objenin buffer'ları ve `serialPortConfigTable` içindeki diğer portların buffer'larından ikisinin `[adres, adres + boyut)` aralığı bir bayt bile çakışıyorsa veya `adres + boyut` taşıyorsa `ERROR_BUFFER_OVERLAP` döner. | değişiyor |
| SP-10 | İ | `serialPortInit()` `byteOrder` tanımlı bir değer değilse `ERROR_BYTE_ORDER` döner. | kalıyor |
| SP-11 | İ | `serialPortInit()` `txBufferSize`, 1 bayt datalı paketten küçük veya `SERIAL_PORT_DATA_SIZE_MAX + 9` değerinden büyükse `ERROR_TX_BUFFER_SIZE` döner. | değişiyor |
| SP-12 | İ | `serialPortInit()` `rxLengthMin` 0 ise veya `rxLengthMax` değerinden büyükse `ERROR_RX_LENGTH_RANGE` döner. | kalıyor |
| SP-13 | İ | `serialPortInit()` `rxBufferSize`, en uzun paketten küçük veya `SERIAL_PORT_DATA_SIZE_MAX + 9` değerinden büyükse `ERROR_RX_BUFFER_SIZE` döner. | değişiyor |
| SP-14 | T | `serialPortInit()` `rxDataSize`, `rxBufferSize - 9` değerinden küçükse `ERROR_RX_DATA_SIZE` döner. | değişiyor |
| SP-15 | İ | `serialPortInit()` başarılı olmadan çağrılan `serialPortSend()`, `serialPortReceive()` ve `serialPortReadData()` UART'a erişmeden `ERROR_NOT_INITIALIZED` döner. `serialPortReceive()` ayrıca `stateError` verir. Bu, fonksiyonun girişinde bir kez kontrol edilir; ayarların geçerliliği yalnızca init'te kontrol edilir. | değişiyor |
| SP-16 | İ | `serialPortSend()` paketi `txBuffer` içinde kurar; port ID'si, adres ve boyutla `serialPortConfigSend()` fonksiyonuna verir. | kalıyor |
| SP-17 | İ | `serialPortSend()` obje veya data adresi NULL ise `ERROR_NULL_POINTER` döner. | kalıyor |
| SP-18 | İ | `serialPortSend()` length 0 ise veya paket `txBuffer`'a sığmıyorsa hiçbir şey göndermeden `ERROR_TX_LENGTH` döner. | kalıyor |
| SP-19 | İ | `serialPortSend()`, `serialPortConfigSend()` hata bildirirse `ERROR_TX_HARDWARE` döner. | kalıyor |
| SP-20 | İ | `serialPortReceive()` obje adresi NULL ise `ERROR_NULL_POINTER` döner. | kalıyor |
| SP-21 | İ | `serialPortReceive()` her çağrının başında bütün flag'leri `SERIAL_PORT_FALSE` yapar. | kalıyor |
| SP-22 | İ | Bir çağrı, bekleyen baytların ve hataların hepsini, ama en çok `SERIAL_PORT_READ_LIMIT` tanesini işler. Kalanlar sonraki çağrıda işlenir. | değişiyor |
| SP-23 | İ | Durum makinesi alanları header, length, data, CRC sırasıyla alır ve paket bitince yeniden header arar. | kalıyor |
| SP-24 | İ | Son 3 bayt `rxHeader` ile aynıysa paket başlar. Değilse en eski bayt atılır ve `noiseError` verilir. | kalıyor |
| SP-25 | İ | Length alanı `rxLengthMin` ile `rxLengthMax` arasında değilse `lengthError` verilir ve paket atılır. | kalıyor |
| SP-26 | İ | CRC farklıysa `crcError` verilir ve paket atılır, `rxData` değişmez. | kalıyor |
| SP-27 | İ | CRC doğruysa data `rxData` içine yazılır ve `dataValid` verilir. | kalıyor |
| SP-28 | İ | `serialPortConfigReceive()` hata bildirirse `hardwareError` verilir ve alınmakta olan paket atılır. | kalıyor |
| SP-29 | İ | `rxTimeoutCalls` çağrı boyunca geçerli paket gelmezse `timeoutError` verilir ve bir sonraki geçerli pakete kadar kalır. 0 ise bu denetim kapalıdır. | kalıyor |
| SP-30 | T | Durum tanımsız bir değerdeyse veya bayt sayacı `rxBuffer` dışını gösteriyorsa `stateError` verilir, `rxBuffer` dışına yazılmaz ve durum makinesi baştan başlar. | kalıyor |
| SP-31 | İ | `commError`, diğer hata flag'lerinden en az biri varsa verilir. | kalıyor |
| SP-32 | İ | Gönderme ve alma fonksiyonları UART'ı port ID'sine göre seçer. ID yalnızca init'te kontrol edilir (SP-08). | değişiyor |
| SP-33 | İ | Alma fonksiyonu beklemeden, bekleyen baytları ve hataları geliş sırasıyla ve sayılarıyla verir. | değişiyor |
| SP-34 | İ | Örnek CRC fonksiyonu CRC-32 (IEEE 802.3) hesaplar: `"123456789"` için `0xCBF43926`. Hesap, sonucu değiştirmeden parçalara bölünebilir. | değişiyor |
| SP-35 | T | Header'ı alınan paket, o çağrı dahil `rxTimeoutCalls` çağrı içinde tamamlanmazsa atılır. 0 ise bu denetim kapalıdır. | kalıyor |
| SP-37 | İ | Bir çağrıda birden fazla geçerli paket gelirse sonuncusunun datası saklanır ve `overrunError` verilir. | kalıyor |
| SP-38 | İ | Bir çağrıda `SERIAL_PORT_READ_LIMIT` sınırına gelinirse `overrunError` verilir. | değişiyor |
| SP-39 | İ | `serialPortReadData()` son geçerli paketin datasını ve uzunluğunu kopyalar, `SERIAL_PORT_OK` döner. Her paket bir kez okunur. | kalıyor |
| SP-40 | İ | `serialPortReadData()` adreslerden biri NULL ise `ERROR_NULL_POINTER` döner. | kalıyor |
| SP-41 | İ | `serialPortReadData()` okunmamış data yoksa `NO_DATA`, data verilen alandan uzunsa `ERROR_READ_SIZE` döner. İkisinde de hiçbir şey kopyalamaz, sığmayan data okunmamış kalır. | kalıyor |
| SP-42 | İ | `SERIAL_PORT_TRUE` ile `SERIAL_PORT_FALSE` 16 bitin hepsinde farklıdır. `SERIAL_PORT_OK` diğer dönüş değerlerinden en az 6 bit farklıdır. | değişiyor |
| SP-43 | T | Ayarların adresi iki kopya halinde saklanır ve fonksiyonun girişinde bir kez karşılaştırılır. Farklıysa obje kurulmamış sayılır (SP-15). Onarım yapılmaz. | değişiyor |
| SP-44 | T | Alma değişkenlerindeki (durum, sayaç, length, CRC, zaman sayaçları) tek bit hatası yanlış data verdirmez ve buffer dışına yazdırmaz. Alma, `rxBufferSize` bayt içinde kendiliğinden toparlanır ve kaybolan paket bir hata flag'i ile bildirilir. | değişiyor |
| SP-45 | T | Okunmamış datanın uzunluğu ters çevrilmiş mirror'ı ile saklanır. `serialPortReadData()` fark bulursa datayı atar ve `ERROR_STATE` döner. | değişiyor |
| SP-48 | İ | `serialPortReceive()` flag'lerin ters çevrilmiş mirror'ını yazar. `serialPortGetFlags()` flag'leri kopyalar; mirror ile fark varsa `dataValid` `FALSE`, `commError` ve `stateError` `TRUE` olur. Adreslerden biri NULL ise `ERROR_NULL_POINTER` döner. | yeni |
| SP-49 | T | `rxBuffer` veya `rxData` içindeki tek bit hatası en çok o paketin o bitini etkiler. Data uzunluğu ve sonraki paketler etkilenmez. | yeni |
| SP-50 | İ | RT1176 CM7, 996 MHz ve Release'te, runtime'da çağrılan her public fonksiyon ve UART kesmesi en kötü durumda en çok 50 µs sürer. Bütün döngülerin üst sınırı derleme zamanında bellidir. | yeni |

| No | Kaynak | Gereksinim | Durum |
|---|---|---|---|
| UD-01 | İ | `uartInit()` UART'ı istenen baud rate, 8 veri biti, paritesiz ve 1 dur biti ile kurar, bekleyen baytları siler, almayı başlatır ve `UART_TRUE` döner. | kalıyor |
| UD-02 | İ | `uartInit()` kanal yoksa veya baud rate elde edilemiyorsa (0 dahil) `UART_FALSE` döner, kanal kapalı kalır. | kalıyor |
| UD-03 | T | Olmayan veya kurulmamış kanalda hiçbir fonksiyon donanıma erişmez: `uartWrite()` `UART_FALSE` döner, `uartRead()` bir hata verir. | değişiyor |
| UD-04 | İ | `uartWrite()` baytları kopyalar ve `UART_TRUE` döner. Baytlar arka planda sırayla gönderilir, bitince gönderme kesmesi kapanır. | kalıyor |
| UD-05 | İ | `uartWrite()` adres NULL ise veya baytların hepsi buffer'a sığmıyorsa hiçbirini almadan `UART_FALSE` döner. | kalıyor |
| UD-06 | İ | Alınan baytlar geliş sırasıyla verilir. | kalıyor |
| UD-07 | İ | Framing, parite veya noise hatalı bayt verilmez, onun yerinde hata bildirilir. | kalıyor |
| UD-08 | İ | Donanımın alma FIFO'su taşarsa hata, kayıptan önceki son baytın arkasından bildirilir ve alma devam eder. | kalıyor |
| UD-09 | İ | Alma buffer'ı dolarsa son yerine hata yazılır, yer açılana kadar gelen baytlar atılır. | kalıyor |
| UD-10 | İ | `uartRead()` bir çağrıda bekleyen baytları ve hataları verir, ama istenen sayıdan fazlasını vermez. Kalanlar sürücüde bekler. | değişiyor |
| UD-11 | T | Bir kesme en çok bir alınan baytı (veya taşmayı) ve bir gönderilecek baytı işler. | kalıyor |
| UD-12 | T | İki sayacın farkı buffer boyutundan büyükse sayaçlardan biri bozuktur: bekleyen kayıtlar atılır, alma tarafında bir hata verilir ve kanal çalışmaya devam eder. Buffer dışına erişilmez. | değişiyor |
| UD-14 | T | Alma buffer'ında bozulan bir bit yalnızca o baytı etkiler: bayt değişir veya yerinde hata bildirilir. Hata kaydı bayta dönüşmez. | kalıyor |
| UD-15 | T | Okunan alma kayıtlarının yerine hata kaydı, gönderilen baytların yerine 0 yazılır. Böylece bozulan bir sayaç eski bir paketi tekrarlatamaz. | yeni |

**Silinenler**

| No | Neydi | Neden silindi |
|---|---|---|
| SP-36 | `rxReadLimit` ayarının init kontrolü | Ayar kaldırıldı, sınır artık derleme zamanında sabit (`SERIAL_PORT_READ_LIMIT`) |
| SP-46 | Paketin CRC hesabından sonra ikinci kez yazılması | Yalnızca SEU için yapılan tekrardı. Sınırlamalar, madde 2 |
| SP-47 | Kopyalamadan sonra ikinci CRC kontrolü | Yalnızca SEU için yapılan tekrardı. Sınırlamalar, madde 1 |
| UD-13 | Hazır bilgisinin iki kopyası ve onarımı | Onarım kaldırıldı. Değer tek bit hatasıyla `UART_TRUE` olamaz, bozulursa kanal kapanır ve bildirilir (UD-03) |

SP-45'in "datanın mirror'ı" ve SP-43'ün "üçlü oylama ve onarım" kısımları da silindi.

**Türetilmiş gereksinimlerin gerekçeleri** (sistem güvenlik değerlendirmesine iletilmelidir)

| No | Gerekçe |
|---|---|
| SP-14 | Kopyalanan uzunluk `rxBufferSize` ile sınırlı olduğu için, `rxData` bu kadarını alabilirse runtime'da ikinci bir kontrol gerekmez. |
| SP-30, SP-44 | Alma değişkenlerinde mirror yerine sınır kontrolü kullanılır. Bunun yeterli olduğu ayrıca doğrulanmalıdır. |
| SP-35 | Yarım kalan bir paket durum makinesini süresiz meşgul etmemelidir. |
| SP-43 | Bozuk bir ayar adresi rastgele bir belleğe yazdırır. |
| SP-45 | Bozuk bir uzunluk eski datayı yeni gösterebilir veya `rxData` dışından okutabilir. |
| SP-49 | Data korumasının sınırını belirler: hata o paketin bir bitinde kalır, yayılmaz. |
| UD-03 | Kurulmamış bir UART'ın register'larına erişmek işlemciyi durdurabilir (saati kapalıdır). |
| UD-11 | Kesme süresini sabit tutar (SP-50). |
| UD-12, UD-15 | Sayaçlarda mirror yoktur. Bozuk bir sayacın etkisi böyle sınırlanır. |
| UD-14 | Bozulan bir kaydın etkisi bir baytla sınırlı kalır, onu da paketin CRC'si yakalar. |

## 6. Bellek, stack ve zaman bütçesi

### Bellek (Release, arm-none-eabi-gcc 13.2, `-Os`)

| | Flash | RAM |
|---|---|---|
| `serial_port` | 1.570 bayt | Obje başına 80 bayt (uygulamada) |
| `serial_port_config` | 254 bayt | 292 bayt (iki portun buffer'ları) |
| `uart_driver` | 764 bayt | 6.184 bayt (kanal başına 1024 kayıt alma, 1024 bayt gönderme) |
| Bütün proje | 24.000 bayt | 14.944 bayt (8.192'si stack ve heap) |

Bir portun buffer ihtiyacı: en uzun gönderilen data + 9, en uzun alınan data + 9, en uzun alınan data.

### Stack (Release, `-fstack-usage`)

| Çağrı zinciri | Bayt |
|---|---|
| `serialPortReceive` → `serialPortConfigReceive` → `uartRead` | 316 (256'sı `events` dizisi) |
| `serialPortSend` → `serialPortConfigSend` → `uartWrite` → `LPUART_EnableInterrupts` | 72 |
| `serialPortReadData` → `copyBytes` | 24 |
| `serialPortGetFlags` | 28 |
| `serialPortInit` | 80 |
| UART kesmesi, işlemcinin sakladığı 104 bayt dahil | 144 |
| Örnek uygulama, `main` ile en derin zincir ve bir kesme | yaklaşık 620 (ayrılan 4.096) |

Kesmelerin önceliği aynıdır, iç içe geçmezler.

### Zaman

Sınır (SP-50): runtime'da çağrılan her public fonksiyon ve UART kesmesi en çok **50 µs**, yani 996 MHz'de 49.800 çevrim. Init fonksiyonları bu sınırın dışındadır.

**Aşağıdaki sürelerin hepsi tahmindir, kartta ölçülmemiştir.** Release programının makine kodu Unicorn'da komut komut çalıştırılıp şu kötümser modelle hesaplandı: komut başına 1 çevrim, alınan dallanma başına 3 çevrim, çevre birimi erişimi başına 60 çevrim. "Cache boş" sütununda kullanılan her 32 baytlık flash satırı için 700 çevrim eklenir.

| Fonksiyon | En kötü durum | Cache dolu | Cache boş | 50 µs'ye kalan pay |
|---|---|---|---|---|
| `serialPortReceive` | 128 bayt bekliyor, 64 bayt datalı paketler | 14,2 µs | 39,5 µs | 10,5 µs |
| `serialPortSend` | 64 bayt data | 3,6 µs | 21,9 µs | 28,1 µs |
| `serialPortReadData` | 64 bayt data | 0,8 µs | 5,7 µs | 44,3 µs |
| `serialPortGetFlags` | | 0,1 µs | 5,0 µs | 45,0 µs |
| UART kesmesi | Bir bayt alma ve bir bayt gönderme | 0,3 µs | 7,4 µs | 42,6 µs |
| `serialPortInit` (sınır dışı) | Geçerli ayarlar | 0,6 µs | 13,3 µs | |
| `uartInit` (sınır dışı) | | tahmin yok | tahmin yok | Kartta ölçülmeli |

Süreler, araya giren kesmeleri içermez. Paketlerin arasına her tür hata karıştırıldığında `serialPortReceive` için 39,1 µs bulundu. Debug derlemesi `-O0` olduğu için sınırı aşar (cache boşken yaklaşık 90 µs), sınır Release içindir.

Bu değişiklikten önceki `serialPortReceive` aynı modelle 634 µs (cache dolu) ve 668 µs (cache boş) tutuyordu. Aradaki farkın nedenleri: CRC'nin bit bit ve paket başına iki kez hesaplanması, bayt başına fonksiyon çağrıları ve mirror karşılaştırmaları, bir çağrıda 1024 bayta kadar okuma.

**Döngü sınırları:** Bütün döngülerin üst sınırı derleme zamanında bellidir.

| Döngü | Üst sınır |
|---|---|
| `readBytes`, `uartRead` | `SERIAL_PORT_READ_LIMIT` = 128 |
| `copyBytes` | `SERIAL_PORT_DATA_SIZE_MAX` = 64 |
| `serialPortConfigCalculateCrc` | `SERIAL_PORT_DATA_SIZE_MAX` + 5 = 69 |
| `uartWrite` | `SERIAL_PORT_DATA_SIZE_MAX` + 9 = 73 |
| `writeField`, `readField` | 4 |
| `checkMemory` | 7 alan, 21 çift |

**Kartta ölçüm:** `timing_test.c` bu süreleri DWT CYCCNT ile ölçer. Çalıştırma adımları [README](../README.md#süre-ölçümü) içindedir. Renode çevrim doğruluğunda olmadığı için süre kanıtı olarak kullanılmadı; orada yalnızca ölçüm programının çalıştığı görüldü.

## 7. Hata yönetimi ve sınırlamalar

### Hatalar

| Hata | Tepki |
|---|---|
| Geçersiz ayar, çakışan bellek | `serialPortInit()` hatanın nedenini döner, obje kullanılamaz |
| Init yapılmadan kullanım | `ERROR_NOT_INITIALIZED`. UART'a erişilmez, `stateError` görülür |
| Hat hataları, bozuk paket | İlgili flag ve `commError`. Bozuk paketin datası verilmez, önceki okunmamış data kalır |
| Birden fazla geçerli paket | Sonuncusu verilir, `overrunError` |
| Okuma sınırına gelinmesi | `overrunError`. Kalan baytlar UART sürücüsünde bekler ve sonraki çağrıda işlenir |
| Paket gelmemesi | `timeoutError` |

`SERIAL_PORT_READ_LIMIT` kadar bayt bekliyorsa, hepsi okunmuş olsa bile `overrunError` verilir. Sürücü geride kalmışsa her çağrıda yalnızca 12 bayt (128 − 116) kapatılabilir; bu süre boyunca `overrunError` verilmeye devam eder.

### Tek bit hataları (SEU): mirror'ı olanlar

| Değişken | Mirror'ın gerekçesi |
|---|---|
| `flags` | Kontrol modelinin girdisidir ve bozulduğunu yakalayacak başka bir kontrol yoktur. |
| `config` (ayarların adresi) | Bozuk bir adres, buffer yerine rastgele bir belleğe yazılmasına yol açar; sınır kontrolü bunu yakalayamaz. |
| `unreadLength` | Tek karşılaştırma hem eski datanın yeni sanılmasını hem de `rxData` dışından okumayı önler. |

Flag'ler ve durumlar ayrıca `0xAA55 / 0x55AA` gibi çok biti farklı değerler taşır. Flag değeri hiçbir zaman 0 veya 1 değildir.

### Mirror'ı olmayanlar

| Değişken | Yerine ne var |
|---|---|
| `isInitialized` | Tek bir bit hatası `SERIAL_PORT_TRUE` değerini üretemez. Bozulursa port kapanır ve bunu bildirir. |
| `rxState` | Tanımsız değer `default` dalında yakalanır: `stateError`, baştan başlama. |
| `rxCount` | Her yazmadan önce `rxBufferSize` ile karşılaştırılır. |
| `rxLength` | Paket ancak `rxCount` ile tamamlanabilir ve CRC'den geçmelidir. Kopyalanan uzunluk bu yüzden `rxBufferSize - 9` değerini aşamaz, `rxData` da init'te buna göre kontrol edilir. |
| `rxCrc` | Bozulursa paket `crcError` ile atılır. |
| `callsWithoutPacket`, `callsInPacket` | Sınırla karşılaştırılır. Bozulursa timeout erken veya geç gelir. |
| UART sayaçları | Farkları buffer boyutuyla karşılaştırılır. |

UART sayaçlarına ters mirror konmadı, çünkü kesme sayaç ile mirror'ın okunması arasına girince sağlam bir sayaç bozuk görünür. Üç kopyalı oylama ise her sayaç okumasına karar eklerdi. Bunun yerine kullanılmış kayıtlar silinir (UD-15): bozulan bir sayaç eski bir paketi yeniden verdiremez.

### Sınırlamalar

Aşağıdakiler bu tasarımda **korunmaz**:

1. **CRC'ye girdikten sonra bozulan data.** `rxBuffer` içindeki bir bayt CRC hesabına katıldıktan sonra veya `rxData` okunmadan önce bozulursa, uygulama bir biti yanlış datayı hatasız olarak alır.
2. **Gönderilen data.** Uygulamanın verdiği data `txBuffer`'a kopyalandıktan sonra, CRC hesaplanmadan önce bozulursa paket yanlış datayla ama doğru CRC ile gider.
3. **UART halkasındaki baytlar.** Bozulan bayt paketin CRC'sinde yakalanır. Sayaç bozulursa halkadaki baytlar kaybolabilir; içlerinde bütün bir paket varsa bu kayıp yalnızca `timeoutError` ile veya hiç görülmeyebilir.
4. **Kalıcı kapanma.** `isInitialized`, `config`, mirror'ı veya UART'ın `isReady` bilgisi bozulursa port kapanır, kendiliğinden açılmaz. Uygulama `ERROR_NOT_INITIALIZED` veya sürekli `hardwareError` görünce `uartInit()` ve `serialPortInit()` fonksiyonlarını yeniden çağırmalıdır. Örnek `main.c` bunu yapmaz.
5. **Alma değişkenlerindeki hata** alınmakta olan paketi ve ardından gelen en çok `rxBufferSize` baytı kaybettirebilir. Kayıp, en geç sonraki baytlarla veya timeout ile bildirilir. `rxCount` için `>=` karşılaştırması toparlanmayı hızlandırırdı, ama paketin CRC'si gelmeden kabul edilmesine yol açtığı için kullanılmadı.
6. **Stack, işlemci ve UART register'ları, flash ve cache.** RT1176'nın RAM'i için donanımda ECC (FlexRAM) vardır, proje onu açmaz.
7. **Init'in göremedikleri.** Aynı objenin iki port için kullanılması ve ayarda yazan boyutun gerçek dizi boyutundan büyük olması yakalanmaz.

1. ve 2. maddeler için data ile birlikte bir sıra numarası ve uygulama düzeyinde bir CRC göndermek veya FlexRAM ECC'yi açmak uygun önlemlerdir. Hangisinin gerektiği sistem güvenlik değerlendirmesinin kararıdır.

## 8. İzlenebilirlik

Kod ve test sütunları, kaynak dosyalardaki ve test tablolarındaki numaralardan üretildi.

| Gereksinim | Tasarım (bölüm) | Kod | Test |
|---|---|---|---|
| SP-01 | 2 | `buildPacket` | `sendBuildsPacketMsbFirst`, `receiveDeliversPacketMsbFirst`, `portsExampleSettingsWork` |
| SP-02 | 2 | `buildPacket` | `sendBuildsPacketMsbFirst`, `receiveDeliversPacketMsbFirst` |
| SP-03 | 2 | `writeField`, `readField`, `buildPacket` | `sendBuildsPacketMsbFirst`, `sendBuildsPacketLsbFirst`, `receiveDeliversPacketMsbFirst`, `receiveDeliversPacketLsbFirst` |
| SP-04 | 3 | `buildPacket`, `parseByte` | `sendBuildsPacketMsbFirst`, `sendBuildsPacketLsbFirst`, `receiveDeliversPacketMsbFirst`, `configCrcCanBeCalculatedInParts` |
| SP-05 | 2 | `serialPortInit`, `clearFlags` | `initAcceptsValidSettings`, `initDiscardsUnfinishedPacket`, `initDiscardsUnreadData`, `initRestartsTimeout` |
| SP-06 | 2 | `serialPortInit` | `initRejectsNullArguments` |
| SP-07 | 2 | `checkConfig` | `initRejectsNullBuffers` |
| SP-08 | 2 | `checkConfig` | `initAcceptsLimits`, `initRejectsUnknownId` |
| SP-09 | 2 | `checkMemory`, `setAreas` | `initRejectsOverlappingBuffers`, `initAcceptsAdjacentBuffers`, `initRejectsBufferInTheObject`, `initRejectsBufferOfAnotherPort`, `initRejectsAddressOverflow` |
| SP-10 | 2 | `checkConfig` | `initRejectsUnknownByteOrder` |
| SP-11 | 2 | `checkSizes` | `initAcceptsLimits`, `initRejectsWrongTxBufferSize` |
| SP-12 | 2 | `checkSizes` | `initAcceptsLimits`, `initRejectsWrongLengthRange` |
| SP-13 | 2 | `checkSizes` | `initAcceptsLimits`, `initRejectsWrongRxBufferSize` |
| SP-14 | 2 | `checkSizes` | `initAcceptsLimits`, `initRejectsSmallRxData` |
| SP-15 | 7 | `serialPortInit`, `serialPortSend`, `serialPortReceive`, `serialPortReadData`, `getConfig` | `initRejectsOverlappingBuffers`, `initFailureDisablesObject`, `seuInitFlagAndAddressOfTheSettings` |
| SP-16 | 2 | `copyBytes`, `buildPacket` | `sendBuildsPacketMsbFirst`, `portsExampleSettingsWork` |
| SP-17 | 2 | `serialPortSend` | `sendRejectsNullArguments` |
| SP-18 | 2 | `serialPortSend` | `sendChecksLength`, `portsExampleSettingsFitTheirBuffers` |
| SP-19 | 2 | `serialPortSend` | `sendReportsHardwareError` |
| SP-20 | 2 | `serialPortReceive` | `receiveRejectsNullArgument` |
| SP-21 | 2 | `serialPortReceive`, `clearFlags` | `receiveClearsFlagsOfLastCall` |
| SP-22 | 2, 4 | `readBytes` | `receiveKeepsLastOfSeveralPackets`, `receiveLimitsBytesPerCall`, `receiveContinuesInTheNextCall`, `receiveLimitsHardwareErrorsPerCall`, `configReceiveReportsBytesAndErrors`, `configSizesFitTogether` |
| SP-23 | 3 | `restartParser`, `parseByte`, `parseData` | `receiveAcceptsPacketInPieces` |
| SP-24 | 3 | `parseHeader` | `receiveReportsNoise`, `receiveFindsPacketAfterNoise`, `receiveFindsHeaderWithRepeatedBytes`, `receiveNeverAcceptsPacketWithWrongBit` |
| SP-25 | 3 | `parseLength` | `receiveAcceptsLengthLimits`, `receiveReportsWrongLength`, `receiveReportsWrongLengthOfFixedSizePacket`, `receiveNeverAcceptsPacketWithWrongBit` |
| SP-26 | 3 | `parseCrc` | `receiveKeepsLastValidPacketNextToDamagedOnes`, `receiveReportsWrongCrc`, `receiveNeverAcceptsPacketWithWrongBit` |
| SP-27 | 3 | `copyBytes`, `parseCrc`, `keepData` | `receiveDeliversPacketMsbFirst`, `receiveDeliversPacketLsbFirst`, `receiveAcceptsPacketInPieces`, `receiveAcceptsLengthLimits`, `portsExampleSettingsFitTheirBuffers` |
| SP-28 | 3 | `readBytes` | `receiveReportsHardwareError`, `receiveLimitsHardwareErrorsPerCall` |
| SP-29 | 3 | `updateTimeout` | `receiveReportsTimeout`, `receiveTimeoutAfterOneCall`, `receiveTimeoutCanBeSwitchedOff` |
| SP-30 | 7 | `parseByte` | `seuWrongStateOfTheReceiver`, `seuEveryBitOfTheObject`, `seuEveryBitOfTheObjectDuringACall` |
| SP-31 | 7 | `updateCommError` | `receiveKeepsLastOfSeveralPackets`, `receiveReportsWrongLength`, `receiveReportsNoise`, `receiveReportsWrongCrc`, `receiveReportsHardwareError`, `receiveReportsTimeout`, `receiveReportsSeveralErrorsTogether` |
| SP-32 | 2 | `serialPortConfigSend`, `serialPortConfigReceive` | `portsExampleSettingsWork`, `portsExampleSettingsFitTheirBuffers`, `configUsesTheUartOfThePort`, `configSizesFitTogether` |
| SP-33 | 2 | `serialPortConfigReceive` | `configReceiveReportsBytesAndErrors` |
| SP-34 | 3 | `serialPortConfigCalculateCrc` | `configCrcIsCrc32`, `configCrcCanBeCalculatedInParts` |
| SP-35 | 3 | `updateTimeout` | `receiveTimeoutDropsUnfinishedPacket`, `receiveAcceptsSlowPacketAtAnyTime`, `receiveTimeoutCanBeSwitchedOff` |
| SP-37 | 7 | `keepData` | `receiveKeepsLastOfSeveralPackets`, `receiveKeepsLastValidPacketNextToDamagedOnes`, `receiveContinuesInTheNextCall` |
| SP-38 | 7 | `readBytes` | `receiveLimitsBytesPerCall`, `receiveContinuesInTheNextCall`, `receiveLimitsHardwareErrorsPerCall` |
| SP-39 | 2 | `copyBytes`, `setUnreadLength`, `takeData` | `receiveDeliversPacketMsbFirst`, `readDataDeliversEveryPacketOnce` |
| SP-40 | 2 | `serialPortReadData` | `readDataRejectsNullArguments` |
| SP-41 | 2 | `takeData` | `readDataDeliversEveryPacketOnce`, `readDataChecksDestinationSize` |
| SP-42 | 7 | `SERIAL_PORT_TRUE`, `SERIAL_PORT_FALSE`, `serialPortStatus_t` | `seuValuesDifferInManyBits` |
| SP-43 | 7 | `getConfig` | `seuInitFlagAndAddressOfTheSettings`, `seuEveryBitOfTheObject`, `seuEveryBitOfTheObjectDuringACall` |
| SP-44 | 7 | `parseByte`, `parseCrc` | `seuEveryBitOfTheObject`, `seuEveryBitOfTheObjectDuringACall` |
| SP-45 | 7 | `setUnreadLength`, `takeData` | `seuLengthOfTheData`, `seuEveryBitOfTheObject`, `seuEveryBitOfTheObjectDuringACall` |
| SP-48 | 7 | `serialPortGetFlags`, `mirrorFlags`, `getWrongFlagBits` | `getFlagsRejectsNullArguments`, `getFlagsWithoutInitReportsAnError`, `seuFlags`, `seuEveryBitOfTheObject`, `seuEveryBitOfTheObjectDuringACall` |
| SP-49 | 7 | `keepData` | `seuBuffers` |
| SP-50 | 6 | `SERIAL_PORT_READ_LIMIT`, `SERIAL_PORT_DATA_SIZE_MAX` | **Kartta ölçülmedi.** `timing_test.c`, süre tahmini (Bölüm 6) |
| UD-01 | 4 | `uartInit` | `initStartsBothChannels`, `initEmptiesTheBuffers` |
| UD-02 | 4 | `uartInit` | `initRejectsUnknownChannel`, `initFailureSwitchesTheChannelOff` |
| UD-03 | 7 | `uartWrite`, `uartRead`, `isChannelReady` | `initFailureSwitchesTheChannelOff`, `notReadyDoesNotAccessTheHardware`, `seuReadyFlag` |
| UD-04 | 4 | `uartWrite`, `sendNextByte` | `writeSendsInTheBackground`, `countersCanWrapAround` |
| UD-05 | 4 | `uartWrite` | `writeTakesAllOrNothing`, `countersCanWrapAround` |
| UD-06 | 4 | `uartRead`, `handleInterrupt` | `receiveKeepsTheOrder`, `receiveReadsSeveralEvents`, `countersCanWrapAround` |
| UD-07 | 4 | `handleInterrupt` | `receiveReportsDamagedByteAtItsPlace` |
| UD-08 | 4 | `handleInterrupt` | `receiveReportsOverrunAfterTheBytesBefore` |
| UD-09 | 4 | `addEvent` | `receiveReportsLossWhenTheBufferIsFull`, `countersCanWrapAround` |
| UD-10 | 4 | `uartRead` | `receiveReadsSeveralEvents` |
| UD-11 | 4 | `LPUART1_IRQHandler`, `LPUART7_IRQHandler`, `handleInterrupt` | `interruptHandlesOneByteInEachDirection` |
| UD-12 | 7 | `uartWrite`, `uartRead`, `sendNextByte` | `seuCounters`, `seuCounterWhileTheBufferIsUsed` |
| UD-14 | 7 | `UART_EVENT_ERROR`, `UART_EVENT_BYTE_MAX` | `seuReceivedEvents`, `seuBytesToSend` |
| UD-15 | 7 | `uartRead`, `sendNextByte` | `seuCounters`, `seuCounterAfterReadingSeveralEvents` |

Her gereksinimin en az bir testi vardır; tek istisna, kartta ölçülmesi gereken SP-50'dir. Her fonksiyon en az bir gereksinime bağlıdır.

### Silinen ve değişen testler

| Önceki test | Ne oldu | Gerekçe |
|---|---|---|
| `Init_RejectsSharedBuffers` | Yerine 5 test: kısmi, iç içe, aynı adres, bitişik, obje, portlar arası, adres taşması | SP-09 artık aralık kontrolü |
| `Init_RejectsSmallReadLimit` | Silindi | SP-36 silindi |
| `Receive_StopsWhenNoByteIsWaiting` | Silindi | Sürücünün bayt bayt kaç kez sorulduğunu sayıyordu, artık tek çağrıda okunuyor. SP-22'yi `receiveLimitsBytesPerCall` ve `receiveContinuesInTheNextCall` doğrular |
| `Seu_AddressOfTheSettings` | Yerine `seuInitFlagAndAddressOfTheSettings` | Oylama ve onarım kaldırıldı, bozuk adres portu kapatır |
| `Seu_VariablesOfTheReceiver` | Silindi | Bu değişkenlerin mirror'ı kaldırıldı. Yeni davranışı `seuEveryBitOfTheObject` doğrular |
| `Seu_ReceivedData` | Yerine `seuBuffers` | Datanın mirror'ı kaldırıldı. Yeni test hatanın o bitte kaldığını gösterir |
| `Seu_PacketThatChangesWhileItIsSent` | Silindi | SP-46 silindi |
| `Seu_PacketThatChangesWhileItIsCopied` | Silindi | SP-47 silindi |
| `Seu_OverwrittenVariables` | `seuWrongStateOfTheReceiver` oldu ve her durumun her bitiyle genişledi | Mirror olmadığı için değer doğrudan bozuluyor |
| `Seu_EveryBitBetweenTheCalls` | `seuEveryBitOfTheObject` oldu | Buffer'lar `seuBuffers` testine ayrıldı. **Beklenti değişti:** mirror olmadığı için paketle birlikte bir sonraki paket de kaybolabilir ve kayıp sonraki baytlarda bildirilebilir |
| `Seu_EveryBitDuringACall` | `seuEveryBitOfTheObjectDuringACall` oldu | Baytlar tek seferde okunuyor, bit bu okumada bozuluyor. Her komuttan sonra bozma, ARM kodu üzerindeki denemede yapıldı |
| `Ports_LongPacket` | Silindi | 260 bayt data artık `SERIAL_PORT_DATA_SIZE_MAX` sınırının üstünde. En uzun data `initAcceptsLimits` ve `portsExampleSettingsFitTheirBuffers` ile, length'in üst baytı `receiveReportsWrongLength` ile deneniyor |
| `Config_UnknownIdIsReported` | Silindi | ID yalnızca init'te kontrol ediliyor (`initRejectsUnknownId`) |
| `Config_ReceiveReportsResult` | Yerine `configReceiveReportsBytesAndErrors` | Arayüz artık birden fazla kayıt veriyor |
| `Seu_CountersAndReadyFlag` | Yerine `seuCounters`, `seuCounterWhileTheBufferIsUsed` ve `seuReadyFlag` | Üç kopya ve onarım kaldırıldı. **Beklenti değişti:** bekleyen baytlar kaybolabilir, ama eski bayt tekrar gelmez ve kanal çalışmaya devam eder |
| `Seu_CounterThatIsBeingChanged` | Silindi | Üç kopyanın yazılma sırasını deniyordu |

Diğer testlerin beklentileri aynıdır, yalnızca adlar değişti.

## 9. Eski ve yeni adlar

| Eski | Yeni |
|---|---|
| `SerialPort_Init`, `_Send`, `_Receive`, `_ReadData` | `serialPortInit`, `serialPortSend`, `serialPortReceive`, `serialPortReadData` |
| `port->flags` (doğrudan okuma) | `serialPortGetFlags(port, &flags)` |
| `SerialPort_t`, `_Config_t`, `_Flags_t`, `_Flag_t`, `_Status_t`, `_ByteOrder_t`, `_Id_t` | `serialPort_t`, `serialPortConfig_t`, `serialPortFlags_t`, `serialPortFlag_t`, `serialPortStatus_t`, `serialPortByteOrder_t`, `serialPortId_t` |
| `SerialPort_RxResult_t`, `SERIAL_PORT_RX_EMPTY / BYTE / ERROR` | Kaldırıldı. `SERIAL_PORT_BYTE_MAX` üstündeki kayıtlar hatadır |
| `SerialPort_Variable_t` | Kaldırıldı |
| `SerialPortConfig_Table` | `serialPortConfigTable` |
| `SerialPortConfig_Send(id, data, length)` | `serialPortConfigSend(id, data, length)` |
| `SerialPortConfig_Receive(id, data)`: bir bayt | `serialPortConfigReceive(id, events)`: bekleyen bütün baytlar |
| `SerialPortConfig_CalculateCrc(id, data, length)` | `serialPortConfigCalculateCrc(id, previousCrc, data, length)` |
| `rxDataMirror`, `rxReadLimit` ayarları | Kaldırıldı |
| `SERIAL_PORT_ERROR_SHARED_BUFFER` | `SERIAL_PORT_ERROR_BUFFER_OVERLAP` |
| `SERIAL_PORT_ERROR_DATA_CORRUPTED` | Kaldırıldı. Uzunluk bozuksa `SERIAL_PORT_ERROR_STATE` |
| `SERIAL_PORT_ERROR_RX_READ_LIMIT` | Kaldırıldı |
| `Uart_Init`, `Uart_Write`, `Uart_Flag_t` | `uartInit`, `uartWrite`, `uartFlag_t` |
| `Uart_ReadAndClearError`, `Uart_IsByteWaiting`, `Uart_ReadByte` | `uartRead(channel, events, size)` |
| `s_uart0TxBuffer`, `s_uart0RxBuffer`, `s_uart0RxData` (ve `uart1`) | `uart0TxBuffer`, `uart0RxBuffer`, `uart0RxData` |
| `s_uart0`, `s_uart1`, `s_tickCount` (`main.c`) | `uart0`, `uart1`, `timerTicks` |
| `s_channel`, `s_hardware` (`uart_driver.c`) | `channels`, `hardwareTable` |

Struct alanları zaten lowerCamelCase idi ve aynı kaldı. Makrolar, enum sabitleri, NXP, CMSIS ve startup dosyaları ile `LPUART1_IRQHandler` gibi kesme adları değişmedi.
