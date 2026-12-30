# DTF-1 EEC Uygulama Yazılımı: Yazılım Konfigürasyon Yönetim Planı (SCMP)

| Doküman no | Sürüm | Tarih | DO-178C | Kontrol kategorisi |
|---|---|---|---|---|
| DTF1-SCMP | 1.1 | 2026-12-30 | 11.4 | CC1 |

| Hazırlayan | Bağımsız gözden geçirme | Onay |
|---|---|---|
| Claude (yapay zekâ) | Yapılmadı (açık) | Yapılmadı (açık) |

## 1. Amaç

Bu plan, yaşam döngüsü verilerinin nasıl tanımlanacağını, değişikliklerin nasıl denetleneceğini ve teslim edilen yazılımın yıllar sonra bile nasıl aynen yeniden üretilebileceğini tanımlar.

## 2. Ortam

Bütün veriler tek bir Git deposundadır. Git her dosyanın içeriğini özetiyle saklar, bu yüzden bir sürümün sonradan fark edilmeden değişmesi mümkün değildir. Üretilen kanıtlar (`reports/`) da depoya konur.

## 3. Konfigürasyon tanımlama

| Öge | Biçim | Örnek |
|---|---|---|
| Doküman | `DTF1-<kısaltma>`, sürüm `ana.alt` | DTF1-SRD 1.0 |
| Sistem gereksinimi, varsayım | `SYS-nn`, `ASM-nn` | SYS-09 |
| HLR | `HLR-<grup>-nnn` | HLR-OSP-001 |
| LLR | `LLR-<MODÜL>-nnn` | LLR-OVERSPEED-004 |
| Test durumu | `TC-<modül>-nnn`, HLR testlerinde `TC-HLR-nnn`, `TC-LOOP-nnn` | TC-FUEL-007 |
| Problem raporu | `PR-nnn` | PR-003 |
| Yazılım parçası | `DTF1-AS-<iki hane ana><iki hane değişiklik>` | DTF1-AS-0101 (sürüm 1.1.0) |
| Taban çizgisi | Git etiketi `dtf1/BL-<ad>` ya da kayıttaki işleme (commit) özeti | dtf1/BL-1.0 |

Silinen bir gereksinimin numarası yeniden kullanılmaz. Teslim edilen nesne kodu değişirse parça numarasının değişiklik hanesi, taban çizgisindeki bir doküman değişirse onun alt sürümü artar.

## 4. Taban çizgileri

| Taban çizgisi | İçerik | Koşul |
|---|---|---|
| BL-PLAN | Planlar, standartlar | A-1 gözden geçirmesi |
| BL-REQ | DTF1-SYS, DTF1-SRD | A-3 gözden geçirmesi |
| BL-DES | DTF1-SDD, LLR'ler | A-4 gözden geçirmesi |
| BL-CODE | Kaynak kod | A-5 gözden geçirmesi |
| BL-1.0 | Teslim: bütün veriler ve kanıtlar | SQA uygunluk gözden geçirmesi |
| BL-1.1 ve sonrası | Değişiklikten sonraki teslim | Etki analizi, yeniden doğrulama, SQA uygunluk gözden geçirmesi |

Her taban çizgisinin işleme özeti DTF1-SCMR'ye yazılır. Bir taban çizgisi değiştirilmez; değişiklik yeni bir işleme ile yapılır.

## 5. Problem raporu

Taban çizgisine alınmış bir veride bulunan her sorun, plan ya da standarttan her sapma ve yazılımın her beklenmeyen davranışı problem raporu olur. Rapor şunları içerir: etkilenen veri ve sürümü, belirti, neden, sınıf, çözüm, çözümün doğrulanması, durum.

Sınıflar AMC 20-189'a göredir:

| Sınıf | Anlamı |
|---|---|
| Significant | Güvenliği ya da uçuşa elverişlilik gereksinimini etkileyebilir |
| Functional | İşlevi etkiler, güvenliği etkilemez |
| Process | Süreç uygulanmadı, yazılım davranışı etkilenmedi |
| Life-cycle data | Yalnızca dokümanda ya da kayıtta hata |

*Significant* sınıfında açık raporla teslim yapılamaz. Açık bırakılan diğer her raporun etkisi ve gerekçesi DTF1-SAS'a yazılır.

Bu kuralın nedeni yaşanmış bir olaydır: CFM56-5C motorunun kontrol yazılımındaki, motoru durdurabilen bir hatanın düzeltmesi "kritik değil" diye sınıflanmış ve yıllarca filoya uygulanmamıştı (DTF1-RES, bölüm 4).

## 6. Değişiklik denetimi

1. Problem raporu açılır, etki analizi iz matrisiyle yapılır.
2. Değişiklik ayrı bir işlemede yapılır, mesajında rapor numarası yer alır.
3. Etkilenen her veri yeniden doğrulanır (DTF1-SVP bölüm 7).
4. Rapor, doğrulama kanıtı gösterildikten sonra kapatılır.

CC1 verilerinde bu adımların hepsi uygulanır. CC2 verilerinde (sonuçlar, kayıtlar, raporlar) yalnızca tanımlama, bütünlük ve saklama uygulanır; değişiklik gözden geçirmesi gerekmez.

## 7. Durum izleme

DTF1-SCMR her taban çizgisinin içeriğini, açık ve kapalı problem raporlarının sayısını ve sürüm geçmişini gösterir. Git kaydından üretilir.

## 8. Arşivleme, geri alma ve sürüm

- Depo en az iki ayrı yerde saklanır. Örnek projede yalnızca GitHub kopyası vardır (açık).
- Teslim edilen her dosyanın SHA-256 özeti DTF1-SCI'dedir. Geri alınan veri bu özetlerle karşılaştırılır.
- Yapım araçlarının kendisi de arşivlenir (DTF1-SECI). Örnek projede yalnızca sürümleri kayıtlıdır (açık).

## 9. Yazılım yükleme denetimi

Yükleme OS'in işidir. AS'nin sağladıkları: parça numarası ve nesne kodunun SHA-256 özeti. Yükleyici, yüklemeden sonra özeti doğrular ve iki kanalın aynı parça numarasını taşıdığını denetler. Uyuşmazlıkta `isPlatformOk` yanlış verilir ve motor çalıştırılamaz.

Buradaki ders A400M kazasından gelir: eksik yüklenen motor verisi ancak uçuşta fark edilmişti. Bu yüzden yükleme hatası motor çalışmadan önce yakalanmalıdır.

## 10. Yaşam döngüsü ortamının denetimi

Derleyici, statik analiz araçları, QEMU ve betikler DTF1-SECI'de sürümleriyle tanımlıdır. Bir aracın sürümü değişirse bütün yapım ve doğrulama yeniden koşulur ve nesne kodunun özeti karşılaştırılır.

## 11. Geçiş kriterleri

Konfigürasyon yönetimi, planlar gözden geçirmeye hazır olduğunda başlar ve yazılım hizmette kaldığı sürece devam eder.

## 12. Kayıtlar ve tedarikçiler

Bu sürecin ürettiği veriler DTF1-SCI, DTF1-SECI, DTF1-SCMR ve DTF1-PR'dir. Tedarikçi yoktur. OS dış bir ekipten gelirse o ekibin teslimleri de parça numarası ve SHA-256 özetiyle kabul edilir.
