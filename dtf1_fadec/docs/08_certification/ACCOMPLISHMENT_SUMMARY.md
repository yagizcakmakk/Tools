# DTF-1 EEC Uygulama Yazılımı: Yazılım Başarım Özeti (SAS)

| Doküman no | Sürüm | Tarih | DO-178C | Kontrol kategorisi |
|---|---|---|---|---|
| DTF1-SAS | 1.6 | 2026-12-30 | 11.20 | CC1 |

| Hazırlayan | Bağımsız gözden geçirme | Onay |
|---|---|---|
| Claude (yapay zekâ) | Yapılmadı (açık) | Yapılmadı (açık) |

> Bu bir örnek projedir. Motor hayalidir, bu özet hiçbir otoriteye sunulmadı.

## 1. Sonuç

**Bu yazılım için DO-178C Seviye A uyumu beyan edilmez.** Seviye A'nın istediği bütün veriler üretildi ve teslim edilen nesne kodu bütün testlerden geçti. 71 hedefin 30'u karşılandı, 3'ü bu yazılımda uygulanmaz, 38'i açıktır (DTF1-CM). Açık hedeflerin hepsi beş nedene dayanır:

| Neden | Açık hedef | Kayıt |
|---|---|---|
| Doğrulama ve kalite denetimi bağımsız değil | 27 | PR-018 |
| Yazılım gerçek EEC kartında çalıştırılmadı | 6 | PR-019 |
| Otorite ile çalışılmadı | 3 | Bölüm 4 |
| Sistem güvenlik değerlendirmesi yapılmadı | 1 | PR-021 |
| İkinci arşiv yok | 1 | PR-022 |

Bunlara ek olarak doğrulama araçları nitelendirilmedi (PR-020). *Significant* ve *Functional* sınıfında açık problem raporu yoktur.

## 2. Sisteme genel bakış (11.20.a)

DTF-1, çift motorlu bir iş jeti için yaklaşık 10 kN itkili, iki milli bir turbofandır. EEC'nin birbirinin aynı iki kanalı vardır. Kontroldeki kanal yakıtı, ateşlemeyi ve starteri sürer; yedek kanal izler ve arızada devralır. Aşırı devir koruması iki kanalda da sürekli çalışır. Ayrıntı DTF1-PSAC bölüm 2 ve DTF1-SYS'tedir. PSAC'a göre fark yoktur.

## 3. Yazılıma genel bakış ve kimlik (11.20.b, 11.20.h)

| Öge | Değer |
|---|---|
| Ad, parça numarası, sürüm | DTF-1 EEC Uygulama Yazılımı, DTF1-AS-0103, 1.3.0 |
| Nesne kodu | `delivery/libdtf1_as.a`, SHA-256 özeti DTF1-SCI bölüm 2.1'de |
| Hedef işlemci | Arm Cortex-M7, tek duyarlıklı FPU |
| İşlevler | Sinyal seçimi, motor modu, yakıt kontrolü, aşırı devir koruması, kanal kararı |
| Yapı | C99, 7 modül, 35 fonksiyon. Kesme, görev, dinamik bellek, genel değişken ve özyineleme yok |
| Bölümleme, parametre verisi, etkisizleştirilmiş kod, COTS | Yok |

Güvenlikle ilgili ana kararlar: aşırı devir korumasının verisi ve hesabı normal kontrolden ayrıdır; motor yalnızca SYS-17'deki dört nedenle otomatik durdurulur; bir milin iki hız algılayıcısı da kaybolursa yakıt kesilir. PSAC'a göre fark yoktur.

## 4. Sertifikasyon hususları (11.20.c)

Sertifikasyon temeli ve Seviye A'nın gerekçesi DTF1-PSAC bölüm 4'teki gibidir. Planlanan dört otorite gözden geçirmesinin (SOI#1 – SOI#4) hiçbiri yapılmadı, PSAC üzerinde anlaşma yoktur. Tablo A-10'un üç hedefi bu yüzden açıktır.

## 5. Yazılım yaşam döngüsü (11.20.d)

V modeli uygulandı. Planlardan üç sapma oldu; hiçbiri teslim edilen sürümün davranışını etkilemez:

| Sapma | Kayıt | Neden kabul edildi |
|---|---|---|
| Kod, LLR'ler taban çizgisine alınmadan; SDD ve SVCP koddan sonra yazıldı | PR-001 | LLR'ler, kod ve testler sonradan baştan sona iki kez gözden geçirildi, bütün doğrulama son sürümle yeniden koşuldu |
| İlk işlemelerde problem raporu numarası yok | PR-023 | Her rapora onu çözen işleme yazıldı, geçmiş değiştirilmedi |
| Taban çizgileri gözden geçirmelerden önce alındı | PR-029 | Teslim edilen BL-1.6 bütün gözden geçirmelerden sonra alındı, bulgular kapalı |

Ortak neden, bütün projenin tek bir gecede yapılmasıdır. Gerçek projede bu sıra uygulanmamalıdır: gözden geçirme her aşamanın sonunda yapılsaydı PR-014 – PR-017, PR-024 ve PR-027 daha erken bulunurdu.

## 6. Yaşam döngüsü verileri (11.20.e)

Bütün veriler, sürümleri ve özetleri DTF1-SCI'dedir; ortam DTF1-SECI'dedir. Veriler `dtf1_fadec/` klasöründeki Git deposundan okunur.

| Veri | Miktar |
|---|---|
| Sistem gereksinimi, varsayım | 23, 17 |
| Üst seviye gereksinim | 75 (10'u türetilmiş) |
| Alt seviye gereksinim | 82 (türetilmiş yok, 17'si sağlamlık) |
| Kaynak kod | 864 satır (yorum ve boş satır hariç), 7 modül |
| Test durumu | 186: LLR için 101, HLR için 85 |
| Problem raporu | 41: 36'sı kapalı, 5'i açık |

DTF1-PSAC bölüm 6'daki listenin hepsi üretildi. Parametre verisi (11.22) yoktur.

## 7. Ek hususlar ve tedarikçi (11.20.f, 11.20.g)

- **Araç yeterliliği:** Hiçbir araç nitelendirilmedi. Gereken seviyeler ve eldeki kanıt DTF1-TQ'dadır.
- **Yapay zekâ:** Bütün veriler yapay zekâ tarafından yazıldı. Çıktısına kredi verilmez, bir insanın yazdığı iş ürünü gibi doğrulanır.
- **Kaynağa izlenemeyen nesne kodu:** Yoktur (DTF1-SVR bölüm 6).
- **Tedarikçi:** Yoktur. OS bu projenin dışındadır; ondan beklenenler ASM-01 – ASM-17'dir ve hiçbiri donanımda gösterilmedi (PR-019).

## 8. Yazılımın özellikleri ve değişiklik geçmişi (11.20.i, 11.20.j)

| Özellik | Değer | Sınır | Nasıl bulundu |
|---|---|---|---|
| Program belleği | 3 124 bayt | 16 384 bayt | `arm-none-eabi-size` |
| Veri belleği, kanal başına | 356 bayt | 1 024 bayt | Yapıların boyu |
| Yığın | 192 bayt | 1 024 bayt | `-fstack-usage` ve çağrı ağacı |
| En uzun çalışma süresi | yaklaşık 7 µs (**tahmin**) | 50 µs | Nesne kodundaki en uzun yol, 2 338 komut |

Süre payı %86 görünür, ama komut başına 3 çevrim varsayımına dayanır. Kartta ölçülünceye kadar kanıt sayılmaz.

Onaylanmış bir önceki sürüm yoktur. Değişiklik geçmişi:

| Sürüm | Parça numarası | Taban çizgisi | Değişiklik |
|---|---|---|---|
| 1.0.0 | DTF1-AS-0100 | BL-1.0 | İlk sürüm, teslim edilmedi |
| 1.1.0 | DTF1-AS-0101 | BL-1.1 | Starter ve ateşleme RUN moduna kadar kesintisiz açık (PR-034). Kapsam sınırları yazıldı (PR-035) |
| 1.2.0 | DTF1-AS-0102 | BL-1.2 – BL-1.4 | Çalıştırma, sıcak ya da hızlı dönen motor soğuyup yavaşlayınca başlar (PR-036). BL-1.3 ve BL-1.4'te yazılım aynıdır; kampanya genişletildi (PR-037), bir işletme kısıtı eklendi (PR-038) |
| 1.3.0 | DTF1-AS-0103 | BL-1.5, BL-1.6 | Yakıt valfi arızası, algılayıcı arızasından kötü sayılır; valfi sürebilen kanal devralır (PR-039). BL-1.6'da yazılım aynıdır; bir bilinen sınır ve bir işletme kısıtı eklendi (PR-041) |

Taban çizgilerinden önceki değişiklikler DTF1-SCMR bölüm 4 ve DTF1-PR'dedir.

## 9. Yazılımın durumu (11.20.k)

### 9.1 Açık problem raporları

Beşi de *Process* sınıfındadır: yazılımın bilinen bir hatasını değil, tamamlanmamış bir işi gösterir.

| No | Açık konu | Olası etkisi | Neden açık | Riski azaltan |
|---|---|---|---|---|
| PR-018 | Bağımsız doğrulama ve kalite denetimi yok | Aynı yanlış anlama hem kodda hem testte olabilir | İkinci bir kişi gerekiyor | Beklenen değerler gereksinimden sayı olarak yazıldı, 675 hata eklendi, 10 000 rastgele arıza ve rastgele kullanımla 20 000 çalıştırma denendi |
| PR-019 | Gerçek kartta test yok | FPU ayarı, önbellek, kesme ve arayüz hataları; süre sınırının aşılması | EEC kartı ve OS yok | Testler teslim edilen kitaplıkla QEMU'da geçti, en uzun yol sınırın yedide birinde |
| PR-020 | Araçlar nitelendirilmedi | Araçtaki bir hata eksik testi ya da izi gizleyebilir | DO-330 paketi gerekiyor | İki bağımsız kapsama aracı aynı sonucu verdi, iz betiği 25 hata ile sınandı |
| PR-021 | Sistem güvenlik değerlendirmesi yok | Aşırı devir korumasının aynı işlemcide olması yetmeyebilir | Sistem süreci bu projenin dışında | Korumanın verisi ve hesabı ayrı, her çalıştırmada sınanıyor |
| PR-022 | İkinci arşiv yok, derleyici hatalarının incelemesi eksik | Yapım yıllar sonra tekrarlanamayabilir | Kurumun arşivi gerekiyor | Yapım bayt bayt tekrarlanabiliyor, daha yeni derleyici aynı nesne kodunu üretiyor |

**Bu beş rapor kapanmadan yazılım uçuşta kullanılamaz.** AMC 20-189 açısından *Process* sınıfı teslimi tek başına engellemez, ama burada açık kalan işler sertifikasyonun temel şartlarıdır.

### 9.2 İşletme kısıtları

Bilinen 18 sınır DTF1-SDD bölüm 8.2'dedir. Uçuş ve bakım el kitabına girmesi gerekenler:

| Kısıt | Neden | SDD 8.2 |
|---|---|---|
| Yazılım yalnızca deniz seviyesinde ve standart günde kullanılabilir | İrtifa ve sıcaklık düzeltmesi yok (DTF1-SYS bölüm 1.1) | 17 |
| EEC'ye ana anahtar açıkken güç verilmez | Güç gelince motor kendiliğinden çalışır ve gaz kolunun açısına hızlanır | 10 |
| N1 ya da N2 uyuşmazlığı (15. ya da 16. bit) bildirilirken motor çalıştırılmaz | Takılı bir hız algılayıcısı o milin aşırı devir korumasını engelleyebilir | 5 |
| CCDL arızası (21. bit) bildirilirken kalkış yapılmaz | Ardından kontroldeki kanal da arızalanırsa motor durabilir | 8, 9 |
| Çalışırken kapatılıp hemen yeniden açılan motorda çalıştırma birkaç saniye sonra başlar (modelde en çok 5 s); bu sırada anahtar yeniden kapatılmaz | ITT'nin 250 °C'ye, N2'nin %50'ye inmesi beklenir | 13 |
| N1, N2 ya da ITT uyuşmazlığı (15 – 17. bit) varken motor durursa uçuşta da yeniden çalıştırılamayabilir | Yüksek okuyan algılayıcı geçerlidir: N2 %50'nin ya da ITT 250 °C'nin üzerindeyse çalıştırma başlamaz, N1 %107'nin üzerindeyse kesilir | 6, 7 |
| N1, N2, ITT ya da TLA uyuşmazlığında itki rölantiye kadar düşebilir | Hangi algılayıcının yanlış olduğu bilinemez | 1, 2, 3 |
| İtki gaz kolu oynatılmadan yükselirse kol rölantiye çekilir; itki düşmezse motor ana anahtarla kapatılır | Takılı bir N1 algılayıcısından sonra diğerinin kaybı (çift arıza) itkiyi N2 sınırına kadar çıkarır | 18 |

## 10. Uyum beyanı (11.20.l)

DTF1-AS-0103 1.3.0'ın yaşam döngüsü verileri DO-178C Seviye A hedeflerine göre hazırlandı ve DTF1-PSAC'taki yöntemlerle (gözden geçirme, analiz, test) doğrulandı. Uyum, bölüm 1'deki 38 açık hedef nedeniyle **tamamlanmış değildir**.

Tamamlanması için önerilen sıra:

1. Bir insanın bağımsız gözden geçirmesi. Öncelikli konular DTF1-REV bölüm 10'dadır.
2. Sistem güvenlik değerlendirmesi: 10 türetilmiş HLR, 17 varsayım ve ortak işlemcideki aşırı devir koruması. Bu adım mimariyi değiştirebilir, bu yüzden kart testlerinden önce gelir.
3. OS ile entegrasyon, HLR testlerinin gerçek kartta koşulması ve en uzun sürenin ölçülmesi.
4. Araçların nitelendirilmesi ya da çıktılarının elle doğrulanması.
5. Bağımsız kalite denetimi, ikinci arşiv ve otorite gözden geçirmeleri.
