# misracheck: C99 projeleri için MISRA C:2012 denetimi ve unit test üretimi

`misracheck` bir C projesini iki yönden inceler:

- **MISRA C:2012 denetimi.** Belgenin 175 yönergesini (17 direktif, 158 kural; TC1, AMD1 ve AMD2 dahil) tarar. İsterseniz yalnızca seçtiğiniz kurallara bakar.
- **Unit test üretimi.** Projedeki fonksiyonlar için derlenip çalışan C99 test dosyaları yazar. Hata beklenen, hata beklenmeyen ve davranışı tanımsız olan girdileri ayrı ayrı gösterir.

Yalnızca **Python 3.7+ standart kütüphanesini** kullanır. Ek paket ve internet gerekmez, kaynak dosyalarınız değiştirilmez.

![Bulgular ekranı](docs/bulgular.png)

## Başlatma

Windows'ta `misracheck.bat` dosyasına çift tıklayın ya da:

```
python misracheck.py
```

Arayüz tarayıcıda (varsa Edge/Chrome ile ayrı bir pencerede) açılır ama yalnızca kendi bilgisayarınızda çalışır. Proje klasörünü seçin, kuralları işaretleyin, **MISRA analizini başlat** ya da **Unit test üret** düğmesine basın. Denemek için `examples/pompa_kontrol` klasörünü seçebilirsiniz.

## Komut satırı

```
python misracheck.py check PROJE -o CIKTI                         tüm kurallar
python misracheck.py check PROJE --rules "10,15.6,dir-4.6,17-19"  yalnızca seçilenler
python misracheck.py check PROJE --rules mandatory                yalnızca zorunlular
python misracheck.py tests PROJE -o CIKTI --run                   test üret, derle, çalıştır
python misracheck.py all PROJE -o CIKTI                           ikisi birden, ortak rapor
python misracheck.py rules                                        kural listesi ve denetim kapsamı
```

| Seçenek | Açıklama |
|---|---|
| `--rules`, `--exclude-rules` | Kural seçimi: numara, bölüm, aralık, `mandatory`, `required`, `advisory` |
| `--platform` | `ilp32` (varsayılan), `arm32` (char işaretsiz), `lp64`, `llp64` (64 bit Windows) |
| `-I`, `-D`, `--exclude` | Başlık klasörü, makro tanımı, hariç tutulacak desen |
| `--formats` | `html,json,csv,txt` |
| `--lang tr\|en` | Mesaj ve rapor dili |
| `--fail-on` | Çıkış kodunun 1 olacağı en hafif kategori (CI için); "olası" bulgular sayılmaz |

Proje klasöründe `misracheck.json` varsa kendiliğinden okunur; arayüzdeki "Ayarları projeye kaydet" bu dosyayı yazar. Örnek:

```json
{
  "rules": "mandatory,required",
  "platform": "arm32",
  "defines": {"STM32F4": "1"},
  "exclude": ["third_party"],
  "bool_types": ["bool_t"],
  "trace_pattern": "REQ-[0-9]+"
}
```

## Bulguları okuma

- **Kesin** bulgu, kuralın ihlal edildiğini gösterir. **Olası** bulgu, karar verilemeyen bir duruma işaret eder ve elle bakılmalıdır.
- Bilinçli bir sapma için aynı satıra ya da hemen üstüne gerekçeli not yazın: `/* MISRA-DEV 15.5: geçersiz girdide erken dönüş */`. Dosyanın tümü için `MISRA-DEV-FILE` kullanın. Gerekçesiz notlar ve zorunlu (mandatory) kurallar için yazılan notlar uygulanmaz, "Analiz notları" altında bildirilir.
- Bulunamayan başlık dosyaları da notlarda görünür. O dosyada bilinmeyen isimler yüzünden bulgu uydurulmaz ama denetim eksik kalabilir; klasörünü `-I` ile ekleyin.

## Denetimin sınırları

175 yönergenin 128'i tam, 46'sı kısmi denetlenir; Dir 3.1 için gereksinim deseni ayarlanmalıdır. Kısmi olanların çoğu MISRA'nın da "karar verilemez" saydığı kurallardır (ör. 1.3, 2.1, 9.1, 18.1). Her birinde neyin denetlenmediği `rules` komutunda ve raporun Kurallar sekmesinde yazar. Bu kurallarda bulgu olmaması, tümüyle uyulduğunu kanıtlamaz.

Kural açıklamaları bu araç için yazılmış kısa özetlerdir. Bağlayıcı metin MISRA'nın yayımladığı belgedir. C11'e özgü AMD3 ve AMD4 kapsam dışıdır. Araç bir sertifikasyon aracı değildir ve bağımsız olarak nitelendirilmemiştir.

## Üretilen unit testler

![Birim testleri ekranı](docs/testler.png)

Araç her fonksiyonu C99 kurallarını izleyen bir soyut makinede çok sayıda girdiyle çalıştırır: tip sınırları, koddaki sabitler ve komşuları, NULL, enum dışı değerler, çağrılan fonksiyonların başarısız sonuçları. Dalları kapsayan küçük bir küme seçer. Her test dört gruptan birindedir:

| Grup | Anlamı |
|---|---|
| `GECERLI` | Olağan girdi, hata beklenmez |
| `HATA` | Geçersiz girdi ya da başarısız alt çağrı; fonksiyonun bildirmesi gereken hata sınanır |
| `SESSIZ` | Geçersiz girdi ama fonksiyon hata bildirmiyor; gözden geçirin |
| `TANIMSIZ` | Sıfıra bölme, taşma, NULL erişimi gibi: C standardı sonuç tanımlamaz, test **çalıştırılmaz**, yalnızca listelenir |

Grup, dönüş değerinden çıkarılır: `ERR`, `FAIL`, `INVALID` gibi adlar, negatif hata sabitleri, NULL ve çıkış parametresi olan `bool` fonksiyonlarda `false` hata sayılır. Adlandırmanız farklıysa grubu gözden geçirin; beklenen değer bundan etkilenmez.

Bilmeniz gerekenler:

- **Beklenen değerler kodun bugünkü davranışından hesaplanır.** Testler bir değişikliğin davranışı bozduğunu yakalar, ama kodda zaten var olan bir mantık hatasını doğru kabul eder. Gereksinime uygunluğu siz gözden geçirmelisiniz.
- Başka dosyalardaki fonksiyonların yerine vekil (stub) üretilir; `static` fonksiyonlar da sınanır.
- Donanım yazmacına sabit adresle erişen, dosya kullanan, sonlanmayan ya da değişken argümanlı fonksiyonlar gerekçesi yazılarak atlanır.
- `__GNUC__` gibi derleyiciye özel makrolarla değişen kodda analizin gördüğü dal ile derlenen dal farklı olabilir. Gerekirse aynı makroyu `-D` ile verin.
- Gösterici arkasındaki dizi boyutu bilinmediğinden varsayılır; varsayılan boyut raporda yazar.

### Derleyici

Testleri çalıştırmak için bir C derleyicisi gerekir. Yoksa testler yine üretilir. Araç PATH'teki gcc, clang ve `cl` dışında Windows'taki yaygın kurulum klasörlerine (MSYS2, WinLibs, w64devkit, TDM-GCC, Code::Blocks, Dev-C++, Strawberry), Visual Studio'ya ve Python paketi `ziglang`'e de bakar. Hiçbiri yoksa en kolay kurulum:

```
py -3 -m pip install ziglang
```

Bu komut yaklaşık 100 MB indirir ve yönetici yetkisi istemez. Ardından arayüzde **Yeniden ara** düğmesine basın. Başka bir derleyici için komut satırında `--compiler YOL` kullanın. Üretilen testler araç olmadan da `tests/run_tests.bat` ile çalıştırılabilir.

## Örnek proje

- `examples/pompa_kontrol`: C99 ile yazılmış küçük bir pompa denetleyicisi. `ring_buffer.c`, `sensor.c`, `pump.c`, `adc.c` ve `main.c` kurallara uygundur (pump.c'de gerekçeli bir sapma var). `command.c` ve `legacy.c` bilinçli ihlaller içerir; her ihlalin satırında `BEKLENEN: kural` notu vardır.
- `examples/pompa_kontrol_sonuc`: bu projenin sonuçları. `report.html` dosyasını tarayıcıda açın; `tests/` altında üretilen testler vardır.

## Tek dosya .exe

Python kurulu olmayan makineler için:

```
pip install pyinstaller
pyinstaller --onefile --add-data "misra/web;misra/web" --add-data "misra/stdinc;misra/stdinc" misracheck.py
```

## Aracın kendi testleri

```
python -m unittest discover -s tests
```

Her yönergenin `tests/cases/<kural>/bad` klasöründe bildirilmesi gereken satırları (`HATA`), `good` klasöründe benzer ama uygun kodu vardır. Fazla ya da eksik tek bir bildirim testi düşürür. Üretilen unit testler gcc ile derlenip çalıştırılır; "tanımsız" denen girdiler ayrıca AddressSanitizer ve UBSan ile doğrulanır.
