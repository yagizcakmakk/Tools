# DTF-1 EEC Uygulama Yazılımı: Konfigürasyon Yönetim Kayıtları

| Doküman no | Sürüm | Tarih | DO-178C | Kontrol kategorisi |
|---|---|---|---|---|
| DTF1-SCMR | 1.6 | 2026-12-30 | 11.18 | CC2 |

| Hazırlayan | Bağımsız gözden geçirme | Onay |
|---|---|---|
| Claude (yapay zekâ) | Yapılmadı (açık) | Yapılmadı (açık) |

## 1. Konfigürasyon ögeleri

Bütün ögelerin listesi, sürümleri ve SHA-256 özetleri DTF1-SCI'dedir. Bu doküman taban çizgilerinin işleme özetini taşıdığı için her taban çizgisinden sonra tamamlanır ve özet listesinin dışındadır.

## 2. Taban çizgileri

| Taban çizgisi | İşleme | İçerik | Gözden geçirme | Not |
|---|---|---|---|---|
| BL-PLAN | a27de1a | 5 plan, 3 standart | REV-02 | Gözden geçirme sonradır (PR-029). Sonraki değişiklikler: PR-022, 024, 028, 030, 034 – 038 |
| BL-REQ | bab8e57 | DTF1-SYS, DTF1-SRD | REV-03, REV-04 | Sonraki değişiklikler: PR-002 – 005, 011, 013 – 016, 025, 027, 028, 030, 034 – 037, 039, 041 |
| BL-DES | e031930 | DTF1-SDD, 7 LLR dokümanı (LLR'ler 713ce5b) | REV-05, REV-06 | SDD koddan sonradır (PR-001). Sonraki değişiklikler: PR-014, 016, 027, 028, 030, 031, 034 – 036, 038, 039, 041 |
| BL-CODE | 713ce5b | `source/` | REV-07, REV-08 | BL-1.0'daki hali c591147, BL-1.1'deki hali f72170d, BL-1.2 – BL-1.4'teki hali ec9db5d, BL-1.5 ve BL-1.6'daki hali 5f84268'dir |
| BL-1.0 | 60d545e | Teslim: bütün veriler ve kanıtlar | REV-11, KG-5 | DTF1-AS-0100, sürüm 1.0.0. Yerini BL-1.1 aldı |
| BL-1.1 | b4586e2 | Teslim: bütün veriler ve kanıtlar | REV-12, REV-13, KG-5 | DTF1-AS-0101, sürüm 1.1.0. Yerini BL-1.2 aldı |
| BL-1.2 | 400c24d | Teslim: bütün veriler ve kanıtlar | REV-14, REV-15, KG-5 | DTF1-AS-0102, sürüm 1.2.0. Yerini BL-1.3 aldı |
| BL-1.3 | 9b51aeb | Teslim: bütün veriler ve kanıtlar | REV-16, KG-5 | Yazılım BL-1.2 ile aynı: DTF1-AS-0102, sürüm 1.2.0. Yerini BL-1.4 aldı |
| BL-1.4 | 277b550 | Teslim: bütün veriler ve kanıtlar | REV-17, KG-5 | Yazılım BL-1.2 ile aynı: DTF1-AS-0102, sürüm 1.2.0. Yerini BL-1.5 aldı |
| BL-1.5 | 7b45794 | Teslim: bütün veriler ve kanıtlar | REV-18, REV-19, KG-5 | DTF1-AS-0103, sürüm 1.3.0. Yerini BL-1.6 aldı |
| **BL-1.6** | 8d49971 | Teslim: bütün veriler ve kanıtlar | REV-20, KG-5 | Yazılım BL-1.5 ile aynı: DTF1-AS-0103, sürüm 1.3.0 |

Taban çizgileri Git'te işleme özetiyle tanımlıdır, ayrı etiket konmadı.

## 3. Problem raporlarının durumu (BL-1.6)

| Sınıf | Toplam | Kapalı | Açık |
|---|---|---|---|
| Significant | 5 | 5 | 0 |
| Functional | 5 | 5 | 0 |
| Process | 9 | 4 | 5 (PR-018 – PR-022) |
| Life-cycle data | 22 | 22 | 0 |
| **Toplam** | **41** | **36** | **5** |

BL-1.0'da 33 rapor vardı, 28'i kapalıydı; BL-1.1'de 35 ve 30, BL-1.2'de 36 ve 31, BL-1.3'te 37 ve 32, BL-1.4'te 38 ve 33, BL-1.5'te 40 ve 35. Problem raporu kaydı 39c9a6a'da başladı; önceki taban çizgilerinde rapor sayısı yoktur (PR-023). Açık raporların etkisi ve gerekçesi DTF1-SAS bölüm 9'dadır.

## 4. Sürüm geçmişi

`git log --reverse --date=iso -- dtf1_fadec` kaydından. Saatler İstanbul saatidir, hepsi 2026-12-30.

| İşleme | Saat | İçerik | Problem raporları |
|---|---|---|---|
| 73316ed | 01:00 | Prototip | – |
| 4682ca8 | 01:11 | Prototipin gözden geçirilmesi | – |
| a27de1a | 01:11 | BL-PLAN: planlar ve standartlar | – |
| bab8e57 | 01:11 | BL-REQ: sistem gereksinimleri ve HLR'ler | – |
| 713ce5b | 01:28 | BL-CODE: LLR'ler, kod, testler | PR-007 |
| e439a9b | 01:45 | Yakıt kontrolü ve arıza davranışı | PR-002 – PR-006, PR-008 |
| 0dd0488 | 01:51 | Doğrulama betiği, hedefte test | PR-009 |
| bbb5303 | 01:55 | Nesne kodu analizi | PR-010 |
| 4a664cb | 02:07 | Hata ekme | PR-011, PR-012 |
| e031930 | 02:15 | BL-DES: tasarım ve test dokümanları, kanal durumlarının analizi | PR-013 |
| 39c9a6a | 02:35 | İlk gözden geçirmenin bulguları, iz matrisi, problem raporları | PR-014 – PR-017 |
| 4707027 | 02:48 | İkinci gözden geçirme, sonuçlar ve dizinler | PR-024 – PR-027 |
| c591147 | 02:55 | Kalite denetiminin bulguları | PR-028 |
| 6bc72fc | 05:24 | Kayıtlar, araç değerlendirmesi, uyum matrisi | PR-022 (kısmen), PR-029 |
| 358468f | 05:29 | Başarım özeti, gaz kolu varsayımı | PR-030 |
| 725f46b | 05:36 | Araştırma raporu, sonuçların raporlarla karşılaştırılması | PR-031 |
| a6bd3c5 | 05:42 | Git'siz kopyada doğrulama | PR-032 |
| 7221b80 | 05:44 | Taban çizgisi adayı, kullanılmadı | – |
| 301b08b | 05:45 | Sürüm betiği dizinden sonra izi yeniler | PR-033 |
| 60d545e | 05:45 | BL-1.0 | – |
| 58842d5 | 05:47 | BL-1.0'ın kayıtları (bu doküman) | – |
| f72170d | 06:01 | Starter ve ateşleme yalnızca moda bağlı | PR-034 |
| e4cb628 | 06:10 | Arıza kampanyası komut değişimlerini sayar | PR-034 |
| 5f16df7 | 06:15 | Kapsam sınırları, 1.1.0'ın dokümanları, kampanyada yavaş kayma | PR-035 |
| b4586e2 | 06:15 | BL-1.1 | – |
| 9d9747f | 06:18 | BL-1.1'in kayıtları | – |
| ec9db5d | 06:32 | Çalıştırma, motor soğuyup yavaşlayınca başlar | PR-036 |
| 400c24d | 06:32 | BL-1.2 | – |
| 5b02c69 | 06:35 | BL-1.2'nin kayıtları | – |
| 7299d92 | 06:41 | Kampanyada arızasız motorun rastgele kullanımı | PR-037 |
| 9b51aeb | 06:41 | BL-1.3 | – |
| 9a350f5 | 06:45 | BL-1.3'ün kayıtları | – |
| d374fd1 | 06:56 | Kampanyada bir arıza ile rastgele kullanım birlikte | PR-038 |
| 277b550 | 06:56 | BL-1.4 | – |
| c00cbf2 | 07:00 | BL-1.4'ün kayıtları | – |
| 5f84268 | 07:13 | Yakıt valfi arızası ayrı bir sağlık derecesi | PR-039, PR-040 |
| 7b45794 | 07:13 | BL-1.5 | – |
| bc22f0f | 07:17 | BL-1.5'in kayıtları | – |
| 8cd7e55 | 07:22 | İki arızayla yükselen itki, bilinen sınır olarak yazıldı | PR-041 |
| 2218e4e | 07:23 | BL-1.6 adayı | – |
| 7e7e4bc | 07:24 | Aynı sınırın rölantideki hali | PR-041 |
| 8d49971 | 07:24 | BL-1.6 | – |

## 5. Değişiklik denetimi

- BL-1.4'ten sonra kaynak kodda tek değişiklik 5f84268'dir. Nesne kodu değiştiği için parça numarası DTF1-AS-0103 oldu; BL-1.6'da ikisi de aynıdır. BL-1.2 – BL-1.4'ün kaynak kodu ve parça numarası aynıdır.
- BL-1.1'den sonra BL-1.2'ye kadar tek değişiklik ec9db5d'dir (PR-036); parça numarası DTF1-AS-0102 olmuştu.
- BL-1.0'dan sonra BL-1.1'e kadar tek değişiklik f72170d'dir (PR-034); parça numarası DTF1-AS-0101 olmuştu.
- BL-1.0'dan önceki son davranış değişikliği 39c9a6a'dadır (PR-014, PR-016). Sonraki iki değişiklik bir yorum satırı (PR-024) ve bir yerel değişken adıdır (PR-028); ikisinde de kitaplığın SHA-256 özeti aynı kaldı.
- Her değişiklikten sonra bütün doğrulama yeniden koşuldu (`python3 tools/verify.py`). Test seçimi yapılmadı.
- Geçmiş yeniden yazılmadı, `git push --force` kullanılmadı.

## 6. Arşiv, geri alma ve sürüm

| Konu | Durum |
|---|---|
| Depo | GitHub, `yagizcakmakk/special`, dal `claude/project-thread-u07xfb`, klasör `dtf1_fadec/` |
| İkinci kopya | Yok (PR-022) |
| Geri alma denemesi | 8d49971 (BL-1.6), GitHub'dan boş bir klasöre alındı. 96 dosyanın özeti tuttu, yeniden yapılan kitaplık teslim edilenle bayt bayt aynı çıktı, hata ekleme dışındaki 16 doğrulama adımının hepsi geçti ve hiçbir dosyayı değiştirmedi. Yazılımı ve testleri aynı olan BL-1.5, hata ekleme dahil 17 adımın hepsinden geçmişti; BL-1.3 ve BL-1.4 de 17 adımdan, BL-1.0, BL-1.1 ve BL-1.2 16 adımdan geçmişti. BL-1.0'dan önceki adayda (7221b80) deneme PR-033'ü bulmuştu |
| Teslim edilen dosya | `delivery/libdtf1_as.a`, özeti DTF1-SCI bölüm 2'de |

## 7. Yükleme denetimi

Yükleme OS'in işidir ve bu projede yapılmadı. AS'nin sağladığı bilgi parça numarası ve SHA-256 özetidir (DTF1-SCMP bölüm 9).

## 8. Yaşam döngüsü ortamı

Araçların sürümleri DTF1-SECI'dedir. `tools/verify.py environment` kurulu sürümleri bu tabloyla karşılaştırır; proje boyunca araç sürümü değişmedi.
