# DTF-1 EEC Uygulama Yazılımı: Yazılım Geliştirme Planı (SDP)

| Doküman no | Sürüm | Tarih | DO-178C | Kontrol kategorisi |
|---|---|---|---|---|
| DTF1-SDP | 1.0 | 2026-12-30 | 11.2 | CC1 |

| Hazırlayan | Bağımsız gözden geçirme | Onay |
|---|---|---|
| Claude (yapay zekâ) | Yapılmadı (açık) | Yapılmadı (açık) |

## 1. Amaç

Bu plan gereksinim, tasarım, kodlama ve entegrasyon süreçlerinin nasıl yürütüleceğini, hangi ortamın kullanılacağını ve bir süreçten diğerine ne zaman geçileceğini tanımlar.

## 2. Standartlar

| Standart | Doküman | Uygulandığı iş ürünü |
|---|---|---|
| Gereksinim standardı | DTF1-STD-REQ | HLR'ler |
| Tasarım standardı | DTF1-STD-DES | Mimari ve LLR'ler |
| Kod standardı | DTF1-STD-CODE (MISRA C:2012 tabanlı) | Kaynak kod |

## 3. Yaşam döngüsü

```mermaid
flowchart TB
    P[Planlama] --> R[Gereksinim: HLR]
    PT[Prototip<br/>atılır, teslim edilmez] -.->|kazançlar, arıza senaryoları| R
    S[Sistem gereksinimleri] --> R
    R --> D[Tasarım: mimari ve LLR]
    D --> C[Kodlama]
    C --> I[Entegrasyon]
    I --> LT[LLR testleri]
    LT --> HT[HLR testleri]
    R -.->|türetilmiş gereksinimler| S
    D -.->|türetilmiş gereksinimler| S
    LT -.->|problem raporu| R & D & C
    HT -.->|problem raporu| R & D & C
```

### 3.1 Prototip

Yakıt kontrolünün kazançları ve arıza sonrası davranış kâğıt üzerinde güvenle belirlenemez. Bu yüzden gereksinimlerden önce bir kapalı çevrim prototip yazılır. Prototip:

- kazançları ve sınır tablolarını bulmak,
- arıza senaryolarını denemek ve eksik gereksinimleri ortaya çıkarmak

için kullanılır. Prototipten kod taşınabilir, ama taşınan kod bitmiş sayılmaz: onaylanmış HLR ve LLR'lere göre yeniden düzenlenir, gözden geçirilir ve test edilir. Prototipte bulunan tasarım hataları DTF1-SDD bölüm 7'de, onları önleyen gereksinimlerle birlikte listelenir.

### 3.2 Geçiş kriterleri

| Süreç | Başlama koşulu | Bitme koşulu |
|---|---|---|
| Planlama | DTF1-SYS taslağı var | Beş plan ve üç standart gözden geçirildi, taban çizgisine alındı |
| Gereksinim | Planlama bitti, DTF1-SYS taban çizgisinde | Her SYS maddesi en az bir HLR'ye bağlı, gözden geçirme bulguları kapandı, türetilmiş HLR'ler sistem sürecine bildirildi |
| Tasarım | HLR'ler taban çizgisinde | Her HLR en az bir LLR'ye bağlı ya da mimariyle karşılandığı yazılı, bulgular kapandı |
| Kodlama | İlgili modülün LLR'leri taban çizgisinde | Kod uyarısız derleniyor, MISRA bulguları kapalı ya da gerekçeli, kod gözden geçirildi |
| Entegrasyon | Bütün modüller derleniyor | Hedef için nesne kodu üretildi, bağlama uyarısız |
| Test | Test durumları gözden geçirildi, nesne kodu taban çizgisinde | Bütün testler geçti, kapsama tam ya da eksikler gerekçeli |

Kısmi girdi ile başlanabilir: bir modülün kodlaması, yalnızca o modülün LLR'leri bittiğinde de başlar. Sonradan değişen girdi yeniden değerlendirilir ve etkisi problem raporuna yazılır.

## 4. Süreçler

### 4.1 Gereksinim süreci

Girdi DTF1-SYS, çıktı DTF1-SRD'dir. Her HLR ya bir SYS maddesine izlenir ya da türetilmiş olarak işaretlenip gerekçelendirilir. Türetilmiş HLR'ler ile yazılımın sistemden beklentileri (varsayımlar) sistem güvenlik sürecine geri verilir (DTF1-SDD bölüm 8).

### 4.2 Tasarım süreci

Çıktısı DTF1-SDD (mimari) ile modül başına bir LLR dokümanıdır. LLR'ler metin olarak yazılır. Hesabın kendisinin gereksinim olduğu yerde (kontrol yasası, enterpolasyon) formül verilir. Metin LLR seçiminin nedeni şudur: pseudocode LLR'de testin beklenen sonucu kodla aynı yerden gelir, bu yüzden pseudocode'daki bir hata testten geçebilir.

LLR dokümanlarının veri sözlüğü (bölüm 3 ve 4) elle yazılmaz, `tools/build_docs.py` tarafından `llrgen` ile kaynak koddan üretilir. Böylece sözlük ile kod birbirinden ayrılamaz.

### 4.3 Kodlama süreci

Her LLR'nin numarası, onu gerçekleyen kod satırının üstüne yazılır: `/* LLR-SIGNAL-004 */`. İz denetimi bu etiketleri okur. LLR'si olmayan kod yazılmaz.

### 4.4 Entegrasyon süreci

Kaynak dosyalar hedef derleyicisiyle derlenir ve `libdtf1_as.a` kitaplığında toplanır. Teslim edilen nesne kodu budur. OS ile birleştirme ve gerçek kart üzerindeki yükleme bu projenin dışındadır.

Testler, teslim edilen kitaplığın aynısına bağlanır. Test için ayrı seçenek, makro ya da koşullu derleme yoktur.

## 5. Geliştirme ortamı

Araçların kesin sürümleri DTF1-SECI'dedir.

| Araç | Kullanım |
|---|---|
| GCC (arm-none-eabi) | Hedef nesne kodu |
| GCC ve Clang (x86-64) | Geliştirme bilgisayarında derleme ve test |
| misracheck, cppcheck, Clang Static Analyzer | Statik analiz |
| llrgen | LLR dokümanının veri sözlüğü |
| QEMU (mps2-an500, Cortex-M7) | Nesne kodunu hedef komut kümesinde çalıştırma |
| Python 3 | Proje betikleri (`tools/`) |
| Git | Konfigürasyon yönetimi |

Hedef derleyici seçenekleri:

| Seçenek | Neden |
|---|---|
| `-std=c99 -pedantic` | Dil standardı |
| `-mcpu=cortex-m7 -mfpu=fpv5-sp-d16 -mfloat-abi=hard -mthumb` | Hedef işlemci, donanım FPU |
| `-O1` | Kısa çalışma süresi, komutların kaynağa bağlanabilmesi hâlâ kolay |
| `-ffp-contract=off` | Çarpma ve toplama birleştirilmez, sonuçlar bilgisayar ile hedefte aynı kalır |
| `-fno-builtin -fno-tree-loop-distribute-patterns` | Döngüler kitaplık çağrısına çevrilmez |
| `-fno-if-conversion -fno-if-conversion2 -fno-ssa-phiopt` | Kaynaktaki her karar nesne kodunda dallanma olarak kalır. Koşullu komuta çevrilmediği için iki yönünün de çalıştığı ölçülebilir (DTF1-SVP 6.6) |
| `-Wall -Wextra -Wconversion -Wshadow -Wfloat-equal ... -Werror` | Her uyarı hatadır |

## 6. İzlenebilirlik

| İz | Nerede yazılı | Denetleyen |
|---|---|---|
| SYS → HLR | DTF1-SRD, "İz" sütunu | `tools/trace.py` |
| HLR → LLR | LLR dokümanları, "Trace Data" | `tools/trace.py` |
| LLR → kod | Koddaki `LLR-...` etiketleri | `tools/trace.py` |
| Gereksinim → test durumu | DTF1-SVCP, "Gereksinim" sütunu | `tools/trace.py` |
| Test durumu → prosedür → sonuç | Test kodundaki `TC-...` adları ve test çıktısı | `tools/trace.py` |

Betik iki yönde de eksik bulursa hata koduyla biter. Matris DTF1-TRACE olarak üretilir.

## 7. Yazılım gereksinimlerinin, kodun ve ortamın sınırları

- Tek duyarlıklı kayan nokta (IEEE 754) kullanılır. Sabit noktaya göre daha az kod ve ölçek hatası riski vardır. NaN ve sonsuz değerler yalnızca girişte olabilir ve orada elenir.
- Derleyicinin bilinen hatalarının nesne koduna etkisi incelenir: kaynak, aynı serinin sonraki düzeltmeleri içeren derleyicisiyle de derlenir ve iki nesne kodu karşılaştırılır (DTF1-SVP bölüm 4). Bu karşılaştırma, henüz düzeltilmemiş hataları göstermez; onların listesi bu projede incelenmedi (açık).
