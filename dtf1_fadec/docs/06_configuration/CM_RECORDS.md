# DTF-1 EEC Uygulama Yazılımı: Konfigürasyon Yönetim Kayıtları

| Doküman no | Sürüm | Tarih | DO-178C | Kontrol kategorisi |
|---|---|---|---|---|
| DTF1-SCMR | 1.0 | 2026-12-30 | 11.18 | CC2 |

| Hazırlayan | Bağımsız gözden geçirme | Onay |
|---|---|---|
| Claude (yapay zekâ) | Yapılmadı (açık) | Yapılmadı (açık) |

## 1. Konfigürasyon ögeleri

Bütün ögelerin listesi, sürümleri ve SHA-256 özetleri DTF1-SCI'dedir. Bu doküman, son işlemenin özetini taşıdığı için o listenin dışındadır.

## 2. Taban çizgileri

| Taban çizgisi | İşleme | İçerik | Gözden geçirme | Not |
|---|---|---|---|---|
| BL-PLAN | a27de1a | 5 plan, 3 standart | REV-02 | Gözden geçirme sonradır (PR-029). Sonraki değişiklikler: PR-022, 024, 028, 030 |
| BL-REQ | bab8e57 | DTF1-SYS, DTF1-SRD | REV-03, REV-04 | Sonraki değişiklikler: PR-002 – 005, 011, 013 – 016, 025, 027, 028, 030 |
| BL-DES | e031930 | DTF1-SDD, 7 LLR dokümanı (LLR'ler 713ce5b) | REV-05, REV-06 | SDD koddan sonradır (PR-001). Sonraki değişiklikler: PR-014, 016, 027, 028, 030, 031 |
| BL-CODE | 713ce5b | `source/` | REV-07, REV-08 | Son hali c591147'dedir; nesne kodu 39c9a6a'dan beri aynıdır |
| BL-1.0 | @@BL10@@ | Teslim: bütün veriler ve kanıtlar | REV-11, KG-5 | DTF1-AS-0100, sürüm 1.0.0 |

Taban çizgileri Git'te işleme özetiyle tanımlıdır, ayrı etiket konmadı.

## 3. Problem raporlarının durumu (BL-1.0)

| Sınıf | Toplam | Kapalı | Açık |
|---|---|---|---|
| Significant | 4 | 4 | 0 |
| Functional | 3 | 3 | 0 |
| Process | 9 | 4 | 5 (PR-018 – PR-022) |
| Life-cycle data | 17 | 17 | 0 |
| **Toplam** | **33** | **28** | **5** |

Problem raporu kaydı 39c9a6a'da başladı; önceki taban çizgilerinde rapor sayısı yoktur (PR-023). Açık raporların etkisi ve gerekçesi DTF1-SAS bölüm 9'dadır.

## 4. Sürüm geçmişi

`git log --reverse --date=iso -- dtf1_fadec` kaydından. Saatler İstanbul saatidir, hepsi 2026-12-30.

@@LOG@@

## 5. Değişiklik denetimi

- Kaynak kodda teslimden önceki son davranış değişikliği 39c9a6a'dadır (PR-014, PR-016). Sonraki iki değişiklik bir yorum satırı (PR-024) ve bir yerel değişken adıdır (PR-028); ikisinde de kitaplığın SHA-256 özeti aynı kaldı.
- Her değişiklikten sonra bütün doğrulama yeniden koşuldu (`python3 tools/verify.py`). Test seçimi yapılmadı.
- Geçmiş yeniden yazılmadı, `git push --force` kullanılmadı.

## 6. Arşiv, geri alma ve sürüm

| Konu | Durum |
|---|---|
| Depo | GitHub, `yagizcakmakk/special`, dal `claude/project-thread-u07xfb`, klasör `dtf1_fadec/` |
| İkinci kopya | Yok (PR-022) |
| Geri alma denemesi | @@RETRIEVE@@ |
| Teslim edilen dosya | `delivery/libdtf1_as.a`, özeti DTF1-SCI bölüm 2'de |

## 7. Yükleme denetimi

Yükleme OS'in işidir ve bu projede yapılmadı. AS'nin sağladığı bilgi parça numarası ve SHA-256 özetidir (DTF1-SCMP bölüm 9).

## 8. Yaşam döngüsü ortamı

Araçların sürümleri DTF1-SECI'dedir. `tools/verify.py environment` kurulu sürümleri bu tabloyla karşılaştırır; proje boyunca araç sürümü değişmedi.
