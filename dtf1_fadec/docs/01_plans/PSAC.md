# DTF-1 EEC Uygulama Yazılımı: Yazılım Sertifikasyon Planı (PSAC)

| Doküman no | Sürüm | Tarih | DO-178C | Kontrol kategorisi |
|---|---|---|---|---|
| DTF1-PSAC | 1.1 | 2026-12-30 | 11.1 | CC1 |

| Hazırlayan | Bağımsız gözden geçirme | Onay |
|---|---|---|
| Claude (yapay zekâ) | Yapılmadı (açık) | Yapılmadı (açık) |

> Bu bir örnek projedir. Motor hayalidir, plan hiçbir otoriteye sunulmadı ve kabul edilmedi. Gerçek bir projede SOI gözden geçirmeleri otorite ile birlikte yapılır.

## 1. Amaç

Bu plan, DTF-1 motor kontrol yazılımının DO-178C Seviye A hedeflerini hangi yolla karşılayacağını otoriteye anlatır. Ayrıntılar diğer dört plandadır: DTF1-SDP (geliştirme), DTF1-SVP (doğrulama), DTF1-SCMP (konfigürasyon yönetimi), DTF1-SQAP (kalite güvencesi).

## 2. Sisteme genel bakış

DTF-1, çift motorlu bir iş jeti için yaklaşık 10 kN itkili, iki milli küçük bir turbofandır. Motoru FADEC sistemi yönetir. Sistemin elektronik kısmı EEC'dir ve birbirinin aynı iki kanaldan (A ve B) oluşur.

```mermaid
flowchart LR
    TLA[Gaz kolu ve ana anahtar] --> A & B
    SA[Algılayıcı takımı A<br/>N1 N2 ITT PS3] --> A[EEC kanal A]
    SB[Algılayıcı takımı B<br/>N1 N2 ITT PS3] --> B[EEC kanal B]
    A <-->|CCDL ve kontrol bitleri| B
    A & B --> FMV[Yakıt ölçme valfi]
    A & B --> SOV[Yakıt kesme valfi]
    A & B --> OSS[Aşırı devir solenoidi<br/>kanal başına bir bobin]
    A & B --> IGN[Ateşleme ve starter]
```

Her kanalın kendi işlemcisi, beslemesi, algılayıcıları ve sürücüleri vardır. Aynı anda yalnızca bir kanal eyleyicileri sürer, diğeri yedekte bekler. Aşırı devir koruması bunun dışındadır: her iki kanalda da sürekli çalışır.

Sistem işlevleri, arıza durumları ve yazılıma tahsis edilen gereksinimler DTF1-SYS dokümanındadır. Gerçek bir motor kontrolünde olup bu sürümde bulunmayan işlevler orada, bölüm 1.1'dedir; en önemlisi, yazılım yalnızca deniz seviyesi için yazılmıştır.

## 3. Yazılıma genel bakış

Bir kanaldaki yazılım iki ayrı bileşendir. Bu ayrım gerçek bir örneğe dayanır: Honda HF120'nin tip sertifikasında işletim yazılımı ve uygulama yazılımı ayrı parça numarası taşır.

| Bileşen | İşi | Yaşam döngüsü verileri |
|---|---|---|
| İşletim yazılımı (OS) | Sürücüler, zamanlama, BIT, CCDL çerçeveleri ve CRC, bekçi zamanlayıcı | Bu projenin **dışında**. OS'ten beklenenler DTF1-SYS bölüm 5'te varsayım olarak yazılıdır |
| Uygulama yazılımı (AS) | Sinyal seçimi, motor modu, yakıt kontrolü, aşırı devir koruması, kanal kararı | Bu planın konusu |

AS, C99 ile yazılmış yedi modüldür. Kesme, görev, dinamik bellek ve özyineleme içermez. OS her 10 ms'de bir `eecAppStep()` fonksiyonunu çağırır.

| Özellik | Değer |
|---|---|
| Parça numarası | DTF1-AS-0101, sürüm 1.1.0 |
| Hedef işlemci | Arm Cortex-M7 (tek duyarlıklı FPU, ECC'li bellek) |
| Bölümleme (partitioning) | Yok, OS ve AS aynı seviyededir (Seviye A) |
| Parametre verisi (PDI) | Yok, bütün tablolar çalıştırılabilir kodun içindedir |
| Etkisizleştirilmiş kod, kullanıcının değiştirebileceği yazılım, COTS, seçilebilir seçenek | Yok |

## 4. Sertifikasyon hususları

### 4.1 Sertifikasyon temeli

| Belge | Kullanımı |
|---|---|
| CS-E 50, CS-E 510 (EASA) ve 14 CFR 33.28, 33.75 (FAA) | Motor kontrol sistemi ve motor güvenlik analizi |
| AMC 20-3B | Elektronik motor kontrol sistemlerinin sertifikasyonu |
| AMC 20-115D / AC 20-115D | DO-178C'nin uyum yöntemi olarak kabulü |
| AMC 20-189 | Açık problem raporlarının yönetimi |

### 4.2 Yazılım seviyesi

Yazılım seviyesi **A**'dır. Gerekçe (DTF1-SYS bölüm 2):

- Aynı yazılım iki motorun dört kanalında çalışır. Ortak bir yazılım hatası iki motorun itkisini aynı anda etkileyebilir; çift motorlu uçakta bunun sınıfı *Catastrophic*'tir.
- Kontrolsüz aşırı devir ve kapatılamayan motor, CS-E 510'a göre tehlikeli motor etkileridir.
- Kanallar arasında yazılım çeşitliliği yoktur, bu yüzden seviye düşürülemez.

### 4.3 Uyum yöntemi

Uyum DO-178C ile gösterilir. Teknoloji eklerinden yararlanılmaz: nesne yönelimli teknoloji (DO-332), model tabanlı geliştirme (DO-331) ve biçimsel yöntem (DO-333) yoktur. Testlerdeki motor modeli bir test aracıdır; ondan gereksinim ya da kod türetilmez.

Seviye A'nın 71 hedefi ve her birinin kanıtı DTF1-CM (uyum matrisi) dokümanında izlenir.

## 5. Yazılım yaşam döngüsü

V modeli uygulanır. Ayrıntı ve geçiş kriterleri DTF1-SDP'dedir.

| Süreç | Ana çıktılar | Kapsadığı tablolar |
|---|---|---|
| Planlama | Beş plan, üç standart | A-1 |
| Gereksinim | HLR'ler | A-2, A-3 |
| Tasarım | Mimari, LLR'ler | A-2, A-4 |
| Kodlama ve entegrasyon | Kaynak kod, nesne kodu | A-2, A-5 |
| Test | Test durumları, sonuçlar, kapsama | A-6, A-7 |
| Destek süreçleri | Konfigürasyon, kalite, sertifikasyon kayıtları | A-8, A-9, A-10 |

Planlanan otorite gözden geçirmeleri: SOI#1 (planlar), SOI#2 (geliştirme), SOI#3 (doğrulama), SOI#4 (son). Bu örnek projede hiçbiri yapılmadı.

## 6. Yazılım yaşam döngüsü verileri

| DO-178C | Veri | Doküman | CC | Otoriteye |
|---|---|---|---|---|
| 11.1 | PSAC | DTF1-PSAC | CC1 | Sunulur |
| 11.2 | Geliştirme planı | DTF1-SDP | CC1 | |
| 11.3 | Doğrulama planı | DTF1-SVP | CC1 | |
| 11.4 | Konfigürasyon yönetim planı | DTF1-SCMP | CC1 | |
| 11.5 | Kalite güvence planı | DTF1-SQAP | CC1 | |
| 11.6 | Gereksinim standardı | DTF1-STD-REQ | CC1 | |
| 11.7 | Tasarım standardı | DTF1-STD-DES | CC1 | |
| 11.8 | Kod standardı | DTF1-STD-CODE | CC1 | |
| 11.9 | Yazılım gereksinimleri | DTF1-SRD | CC1 | |
| 11.10 | Tasarım tanımı | DTF1-SDD, DTF1-LLR-* | CC1 | |
| 11.11 | Kaynak kod | `source/` | CC1 | |
| 11.12 | Çalıştırılabilir nesne kodu | `libdtf1_as.a` (DTF1-AS-0101) | CC1 | |
| 11.13 | Test durumları ve prosedürleri | DTF1-SVCP, `test/`, `tools/` | CC1 | |
| 11.14 | Doğrulama sonuçları | DTF1-SVR, DTF1-REV, `reports/` | CC2 | |
| 11.15 | Yaşam döngüsü ortamı | DTF1-SECI | CC1 | |
| 11.16 | Konfigürasyon dizini | DTF1-SCI | CC1 | Sunulur |
| 11.17 | Problem raporları | DTF1-PR | CC2 | |
| 11.18 | Konfigürasyon yönetim kayıtları | DTF1-SCMR | CC2 | |
| 11.19 | Kalite güvence kayıtları | DTF1-SQAR | CC2 | |
| 11.20 | Başarım özeti | DTF1-SAS | CC1 | Sunulur |
| 11.21 | İz verisi | DTF1-TRACE | CC1 | |
| 11.22 | Parametre verisi | Yok | | |

Bunlara ek olarak sistem sürecinden gelen DTF1-SYS, araç değerlendirmesi DTF1-TQ, uyum matrisi DTF1-CM ve araştırma raporu DTF1-RES vardır.

## 7. Takvim

| Aşama | Koşul |
|---|---|
| SOI#1 | Planlar ve standartlar bağımsız olarak gözden geçirilmiş |
| SOI#2 | Gereksinim, tasarım ve kodun en az yarısı doğrulanmış |
| SOI#3 | Testler, kapsama ve iz analizi tamam |
| SOI#4 | SAS ve SCI hazır, açık problem raporları sınıflandırılmış |

Bu örnek projede bütün geliştirme tek bir gecede yapıldı, tarihler DTF1-SCMR'dedir.

## 8. Ek hususlar

### 8.1 Araç yeterliliği

Hiçbir araç nitelendirilmedi. Çıktısı başka bir yolla doğrulanmayan her araç için gereken yeterlilik seviyesi (TQL) DTF1-TQ'da belirlenmiştir. Kapsama ölçümü iki farklı derleyicinin aracıyla tekrarlanır; bu, güveni artırır ama yeterliliğin yerine geçmez.

### 8.2 Yapay zekâ kullanımı

Gereksinim, tasarım, kod, test ve dokümanları bir yapay zekâ yazdı. Yapay zekâ çıktısına hiçbir doğrulama kredisi verilmez: çıktı, bir insanın yazdığı iş ürünü gibi baştan sona gözden geçirilmelidir. Yazan ile gözden geçiren aynı olduğu için bağımsızlık isteyen 30 hedefin hiçbiri kapanmış sayılmaz.

### 8.3 Nesne kodunun kaynak koda izlenebilirliği

Seviye A'da derleyicinin kaynakta karşılığı olmayan nesne kodu üretip üretmediği incelenir (Tablo A-7, hedef 9). Yöntem DTF1-SVP bölüm 6.6'dadır.

### 8.4 Çok sürümlü benzemez yazılım, hizmet geçmişi, alternatif yöntem

Kullanılmaz.

### 8.5 Tek olay bozulması (SEU)

Yazılımda bellek aynası ya da kopya karşılaştırması yoktur. Bellek ve işlemci hatalarını donanımın yakalaması beklenir (ECC, bekçi zamanlayıcı; DTF1-SYS, ASM-03). Yazılımdaki tek önlem, tanımsız mod değerinin motoru güvenli biçimde kapatmasıdır.

## 9. Tedarikçi gözetimi

Tedarikçi yoktur. OS ayrı bir ekip tarafından geliştirilecek olursa, DTF1-SYS bölüm 5'teki varsayımlar o ekibin gereksinimi olur ve entegrasyonda doğrulanır.
