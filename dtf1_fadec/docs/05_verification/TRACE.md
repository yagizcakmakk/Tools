# DTF-1 EEC Uygulama Yazılımı: İz Verisi

| Doküman no | Sürüm | Tarih | DO-178C | Kontrol kategorisi |
|---|---|---|---|---|
| DTF1-TRACE | 1.3 | 2026-12-30 | 11.21 | CC1 |

| Hazırlayan | Bağımsız gözden geçirme | Onay |
|---|---|---|
| `tools/trace.py` (Claude'un yazdığı betik) | Yapılmadı (açık) | Yapılmadı (açık) |

Bu doküman elle değiştirilmez. `python3 tools/verify.py trace` onu gereksinim dokümanlarından, koddaki LLR etiketlerinden, SVCP'den ve test sonuçlarından üretir ve boşluk bulursa hata koduyla biter. Betik nitelendirilmiş bir araç değildir (DTF1-TQ); izin doğruluğu, yani bir gereksinimin gerçekten karşılanıp karşılanmadığı, gözden geçirmeyle değerlendirilir (DTF1-REV).

## 1. Denetim sonuçları

| Denetim | Sayı | Sonuç |
|---|---|---|
| Her numara (SYS, ASM, HLR, LLR, TC) tektir | 383 | Boşluk yok |
| Her HLR ve LLR'nin türü ve doğrulama yöntemi standartta tanımlı | 157 | Boşluk yok |
| Her SYS en az bir HLR'ye iner | 23 | Boşluk yok |
| Her HLR'nin izi var olan bir SYS'yi gösterir | 75 | Boşluk yok |
| Türetilmiş HLR'lerin gerekçesi yazılı | 10 | Boşluk yok |
| Her HLR en az bir LLR'ye iner ya da SDD bölüm 10'da mimariyle karşılanır | 75 | Boşluk yok |
| Her LLR var olan bir HLR'yi gösterir ya da türetilmiştir | 82 | Boşluk yok |
| Türetilmiş LLR'lerin gerekçesi yazılı | 0 | Boşluk yok |
| LLR başlığı, numarası ve modülü birbirini tutar, numaralar atlamaz | 82 | Boşluk yok |
| LLR metnindeki her kod adı kaynak kodda var (DES-STD-44) | 264 | Boşluk yok |
| Her LLR kendi modülünün kodunda etiketli | 82 | Boşluk yok |
| Koddaki her etiket var olan bir LLR'dir | 104 | Boşluk yok |
| Her fonksiyonda en az bir LLR etiketi var, fonksiyon dışında etiket yok | 35 | Boşluk yok |
| Yöntemi Test olan her HLR'nin HLR testi var | 73 | Boşluk yok |
| Yöntemi Test olan her LLR'nin LLR testi var | 82 | Boşluk yok |
| Sağlamlık gereksinimi olan her LLR'nin R türünde testi var | 17 | Boşluk yok |
| Her test durumu kendi düzeyinde var olan bir gereksinimi gösterir | 186 | Boşluk yok |
| Her test durumunun prosedürü (test fonksiyonu) var ve çağrılıyor | 186 | Boşluk yok |
| Her test fonksiyonu SVCP'de tanımlı | 186 | Boşluk yok |
| Her test durumunun sonucu PASS | 186 | Boşluk yok |
| SVCP'de olmayan sonuç yok | 186 | Boşluk yok |
| SDD bölüm 4'teki her bağlaşım için arayüz hatası denenmiş | 54 | Boşluk yok |
| Dokümanlarda adı geçen her doküman var | 32 | Boşluk yok |
| Adı geçen her problem raporu DTF1-PR'de var | 41 | Boşluk yok |
| Dokümanlarda adı geçen her dosya var | 91 | Boşluk yok |

## 2. Sistem gereksinimi – HLR

| SYS | HLR |
|---|---|
| SYS-01 | HLR-FUE-004, HLR-FUE-005, HLR-FUE-018 |
| SYS-02 | HLR-FUE-006, HLR-FUE-012 |
| SYS-03 | HLR-FUE-007, HLR-FUE-008, HLR-FUE-012, HLR-MOD-008, HLR-SIG-007 |
| SYS-04 | HLR-FUE-009, HLR-FUE-010 |
| SYS-05 | HLR-FUE-011 |
| SYS-06 | HLR-FUE-002, HLR-FUE-003, HLR-MOD-001, HLR-MOD-003, HLR-MOD-005, HLR-MOD-006, HLR-MOD-007 |
| SYS-07 | HLR-CHN-012, HLR-FUE-003, HLR-MOD-005, HLR-MOD-006, HLR-MOD-007, HLR-MOD-008 |
| SYS-08 | HLR-FUE-001, HLR-GEN-001, HLR-MOD-002 |
| SYS-09 | HLR-MOD-010, HLR-OSP-001, HLR-OSP-002, HLR-OSP-003, HLR-OSP-004, HLR-STA-003 |
| SYS-10 | HLR-MOD-003, HLR-MOD-004, HLR-OSP-005, HLR-OSP-006, HLR-STA-001 |
| SYS-11 | HLR-CHN-001, HLR-CHN-003, HLR-CHN-006, HLR-CHN-008, HLR-CHN-009, HLR-CHN-010, HLR-CHN-011, HLR-CHN-013, HLR-CHN-014, HLR-OSP-002, HLR-SIG-001, HLR-SIG-002, HLR-SIG-003, HLR-SIG-004, HLR-SIG-005, HLR-SIG-008, HLR-SIG-009 |
| SYS-12 | HLR-CHN-001, HLR-CHN-002, HLR-MOD-011, HLR-SIG-002, HLR-SIG-004, HLR-SIG-010 |
| SYS-13 | HLR-FUE-013, HLR-SIG-010 |
| SYS-14 | HLR-FUE-014, HLR-SIG-010 |
| SYS-15 | HLR-FUE-015, HLR-SIG-010 |
| SYS-16 | HLR-CHN-001, HLR-CHN-002, HLR-CHN-003, HLR-CHN-004, HLR-CHN-005, HLR-CHN-006, HLR-CHN-007, HLR-CHN-008, HLR-CHN-013, HLR-CHN-014, HLR-GEN-002, HLR-STA-002, HLR-STA-004 |
| SYS-17 | HLR-FUE-018, HLR-MOD-009, HLR-MOD-010, HLR-MOD-011, HLR-MOD-013, HLR-MOD-014 |
| SYS-18 | HLR-CHN-009, HLR-FUE-001, HLR-MOD-011, HLR-MOD-012, HLR-OSP-004 |
| SYS-19 | HLR-MOD-015, HLR-SIG-011, HLR-STA-001, HLR-STA-005 |
| SYS-20 | HLR-GEN-002, HLR-SIG-012, HLR-SIG-013 |
| SYS-21 | HLR-GEN-001, HLR-GEN-003, HLR-GEN-004 |
| SYS-22 | HLR-SIG-006, HLR-SIG-013 |
| SYS-23 | HLR-FUE-016, HLR-FUE-017, HLR-SIG-007, HLR-SIG-010 |

## 3. HLR – SYS, LLR, HLR testi

"T": türetilmiş gereksinim. Sonuçlar bölüm 6'dadır.

| HLR | T | SYS | LLR | Test durumu |
|---|---|---|---|---|
| HLR-GEN-001 |  | SYS-21, SYS-08 | LLR-APP-002, LLR-APP-007 | TC-HLR-001, TC-LOOP-016 |
| HLR-GEN-002 |  | SYS-16, SYS-20 | LLR-APP-001, LLR-FUEL-001, LLR-MODE-001, LLR-OVERSPEED-001 | TC-HLR-002, TC-LOOP-008 |
| HLR-GEN-003 |  | SYS-21 | Mimari (SDD bölüm 10) | Analiz (SVCP bölüm 5) |
| HLR-GEN-004 |  | SYS-21 | Mimari (SDD bölüm 10) | Analiz (SVCP bölüm 5) |
| HLR-SIG-001 |  | SYS-11 | LLR-APP-002, LLR-SIGNAL-011 | TC-HLR-010 |
| HLR-SIG-002 |  | SYS-11, SYS-12 | LLR-COMMON-001, LLR-SIGNAL-002 | TC-HLR-004, TC-HLR-005, TC-LOOP-007, TC-LOOP-026 |
| HLR-SIG-003 |  | SYS-11 | LLR-COMMON-001, LLR-SIGNAL-003 | TC-HLR-006, TC-LOOP-007 |
| HLR-SIG-004 |  | SYS-11, SYS-12 | LLR-COMMON-007, LLR-COMMON-008, LLR-COMMON-009, LLR-SIGNAL-005 | TC-HLR-006, TC-HLR-007, TC-LOOP-007, TC-LOOP-012, TC-LOOP-026 |
| HLR-SIG-005 | E | SYS-11 | LLR-COMMON-009, LLR-COMMON-010, LLR-SIGNAL-003, LLR-SIGNAL-004, LLR-SIGNAL-005 | TC-HLR-008, TC-HLR-052, TC-LOOP-021 |
| HLR-SIG-006 |  | SYS-22 | LLR-COMMON-001, LLR-COMMON-009, LLR-COMMON-010, LLR-SIGNAL-004 | TC-HLR-009, TC-LOOP-019, TC-LOOP-020 |
| HLR-SIG-007 | E | SYS-03, SYS-23 | LLR-SIGNAL-006 | TC-HLR-010, TC-LOOP-027 |
| HLR-SIG-008 |  | SYS-11 | LLR-SIGNAL-007 | TC-HLR-011, TC-LOOP-007, TC-LOOP-026 |
| HLR-SIG-009 |  | SYS-11 | LLR-SIGNAL-008 | TC-HLR-011 |
| HLR-SIG-010 |  | SYS-12, SYS-13, SYS-14, SYS-15, SYS-23 | LLR-SIGNAL-009 | TC-HLR-004, TC-HLR-011, TC-HLR-012, TC-HLR-038, TC-LOOP-012, TC-LOOP-028 |
| HLR-SIG-011 |  | SYS-19 | LLR-COMMON-001, LLR-COMMON-007, LLR-COMMON-008, LLR-COMMON-009, LLR-COMMON-010, LLR-SIGNAL-010 | TC-HLR-012, TC-HLR-052 |
| HLR-SIG-012 |  | SYS-20 | LLR-APP-001, LLR-SIGNAL-001, LLR-SIGNAL-004 | TC-HLR-003, TC-HLR-052 |
| HLR-SIG-013 | E | SYS-20, SYS-22 | LLR-COMMON-007, LLR-COMMON-009 | TC-HLR-052 |
| HLR-OSP-001 |  | SYS-09 | LLR-OVERSPEED-003, LLR-OVERSPEED-005, LLR-OVERSPEED-009 | TC-HLR-013, TC-LOOP-017 |
| HLR-OSP-002 |  | SYS-09, SYS-11 | LLR-OVERSPEED-002, LLR-OVERSPEED-003 | TC-HLR-014, TC-LOOP-017 |
| HLR-OSP-003 |  | SYS-09 | LLR-APP-002, LLR-APP-010, LLR-OVERSPEED-004 | TC-HLR-015, TC-LOOP-017 |
| HLR-OSP-004 |  | SYS-09, SYS-18 | LLR-OVERSPEED-006, LLR-OVERSPEED-008, LLR-OVERSPEED-009 | TC-HLR-016, TC-LOOP-017 |
| HLR-OSP-005 |  | SYS-10 | LLR-OVERSPEED-004 | TC-HLR-017 |
| HLR-OSP-006 |  | SYS-10 | LLR-OVERSPEED-006, LLR-OVERSPEED-007 | TC-HLR-017, TC-HLR-018, TC-HLR-053 |
| HLR-MOD-001 |  | SYS-06 | LLR-APP-009, LLR-MODE-017 | TC-HLR-019, TC-LOOP-001, TC-LOOP-030 |
| HLR-MOD-002 |  | SYS-08 | LLR-MODE-002, LLR-MODE-018 | TC-HLR-001, TC-HLR-020, TC-LOOP-016 |
| HLR-MOD-003 |  | SYS-06, SYS-10 | LLR-MODE-003 | TC-HLR-021, TC-LOOP-031 |
| HLR-MOD-004 |  | SYS-10 | LLR-MODE-006, LLR-MODE-011 | TC-HLR-017, TC-HLR-018, TC-HLR-053, TC-LOOP-001 |
| HLR-MOD-005 |  | SYS-06, SYS-07 | LLR-MODE-007, LLR-MODE-011 | TC-HLR-022, TC-LOOP-001, TC-LOOP-018 |
| HLR-MOD-006 |  | SYS-06, SYS-07 | LLR-MODE-007, LLR-MODE-008, LLR-MODE-011, LLR-MODE-016 | TC-HLR-023, TC-HLR-050, TC-LOOP-001, TC-LOOP-018, TC-LOOP-031 |
| HLR-MOD-007 |  | SYS-06, SYS-07 | LLR-MODE-009, LLR-MODE-011 | TC-HLR-024, TC-LOOP-001, TC-LOOP-018, TC-LOOP-030 |
| HLR-MOD-008 |  | SYS-03, SYS-07 | LLR-MODE-010, LLR-MODE-018 | TC-HLR-025, TC-LOOP-018 |
| HLR-MOD-009 |  | SYS-17 | LLR-MODE-012 | TC-HLR-026 |
| HLR-MOD-010 |  | SYS-09, SYS-17 | LLR-MODE-005, LLR-MODE-018 | TC-HLR-016, TC-HLR-027, TC-LOOP-017 |
| HLR-MOD-011 |  | SYS-12, SYS-17, SYS-18 | LLR-APP-005, LLR-MODE-004, LLR-MODE-018 | TC-HLR-028, TC-LOOP-012 |
| HLR-MOD-012 |  | SYS-18 | LLR-APP-006, LLR-MODE-014 | TC-HLR-016, TC-HLR-028, TC-HLR-029, TC-LOOP-012, TC-LOOP-018 |
| HLR-MOD-013 |  | SYS-17 | LLR-MODE-012 | TC-HLR-030 |
| HLR-MOD-014 |  | SYS-17 | LLR-MODE-013 | TC-HLR-031 |
| HLR-MOD-015 |  | SYS-19 | LLR-MODE-002, LLR-MODE-003, LLR-MODE-015 | TC-HLR-029, TC-HLR-051 |
| HLR-FUE-001 |  | SYS-08, SYS-18 | LLR-FUEL-002 | TC-HLR-032 |
| HLR-FUE-002 |  | SYS-06 | LLR-FUEL-003 | TC-HLR-032, TC-LOOP-001 |
| HLR-FUE-003 |  | SYS-06, SYS-07 | LLR-COMMON-005, LLR-COMMON-006, LLR-FUEL-004 | TC-HLR-032, TC-LOOP-001 |
| HLR-FUE-004 |  | SYS-01 | LLR-APP-007, LLR-COMMON-005, LLR-COMMON-006, LLR-FUEL-005 | TC-HLR-033, TC-LOOP-002 |
| HLR-FUE-005 |  | SYS-01 | LLR-FUEL-008, LLR-FUEL-009, LLR-FUEL-013 | TC-LOOP-002, TC-LOOP-029 |
| HLR-FUE-006 |  | SYS-02 | LLR-FUEL-008, LLR-FUEL-009 | TC-LOOP-003 |
| HLR-FUE-007 |  | SYS-03 | LLR-COMMON-004, LLR-FUEL-008, LLR-FUEL-009 | TC-LOOP-003, TC-LOOP-004 |
| HLR-FUE-008 |  | SYS-03 | LLR-COMMON-004, LLR-FUEL-008, LLR-FUEL-009 | TC-LOOP-003, TC-LOOP-005 |
| HLR-FUE-009 |  | SYS-04 | LLR-COMMON-002, LLR-COMMON-005, LLR-COMMON-006, LLR-FUEL-010 | TC-HLR-034, TC-LOOP-006 |
| HLR-FUE-010 |  | SYS-04 | LLR-COMMON-002, LLR-FUEL-010 | TC-HLR-034, TC-LOOP-006 |
| HLR-FUE-011 |  | SYS-05 | LLR-COMMON-002, LLR-FUEL-012 | TC-HLR-035 |
| HLR-FUE-012 | E | SYS-02, SYS-03 | LLR-FUEL-008, LLR-FUEL-009, LLR-FUEL-010 | TC-HLR-036 |
| HLR-FUE-013 |  | SYS-13 | LLR-COMMON-004, LLR-FUEL-007, LLR-FUEL-008 | TC-HLR-037, TC-LOOP-013 |
| HLR-FUE-014 |  | SYS-14 | LLR-COMMON-004, LLR-FUEL-011 | TC-HLR-038, TC-LOOP-014, TC-LOOP-028 |
| HLR-FUE-015 |  | SYS-15 | LLR-FUEL-006 | TC-HLR-039, TC-LOOP-015 |
| HLR-FUE-016 |  | SYS-23 | LLR-COMMON-011, LLR-FUEL-015 | TC-HLR-049 |
| HLR-FUE-017 |  | SYS-23 | LLR-FUEL-015 | TC-LOOP-027, TC-LOOP-028 |
| HLR-FUE-018 | E | SYS-01, SYS-17 | LLR-FUEL-008, LLR-FUEL-009 | TC-LOOP-003 |
| HLR-CHN-001 |  | SYS-11, SYS-12, SYS-16 | LLR-CHANNEL-001 | TC-HLR-040, TC-LOOP-032 |
| HLR-CHN-002 |  | SYS-12, SYS-16 | LLR-CHANNEL-003 | TC-HLR-011, TC-HLR-045, TC-LOOP-012 |
| HLR-CHN-003 |  | SYS-11, SYS-16 | LLR-CHANNEL-004 | TC-HLR-003, TC-HLR-046, TC-LOOP-008, TC-LOOP-032 |
| HLR-CHN-004 | E | SYS-16 | LLR-CHANNEL-005, LLR-CHANNEL-006 | TC-HLR-046, TC-HLR-047, TC-LOOP-008, TC-LOOP-011, TC-LOOP-022 |
| HLR-CHN-005 |  | SYS-16 | LLR-CHANNEL-005, LLR-CHANNEL-006 | TC-HLR-003, TC-HLR-045, TC-HLR-047, TC-LOOP-022 |
| HLR-CHN-006 |  | SYS-11, SYS-16 | LLR-CHANNEL-002 | TC-HLR-047, TC-LOOP-009, TC-LOOP-010, TC-LOOP-024 |
| HLR-CHN-007 |  | SYS-16 | LLR-CHANNEL-002, LLR-CHANNEL-007 | TC-HLR-045, TC-LOOP-009, TC-LOOP-010, TC-LOOP-024, TC-LOOP-026 |
| HLR-CHN-008 |  | SYS-11, SYS-16 | LLR-APP-006, LLR-MODE-015, LLR-MODE-016 | TC-HLR-042, TC-HLR-050, TC-HLR-051, TC-HLR-053, TC-LOOP-008, TC-LOOP-022, TC-LOOP-023 |
| HLR-CHN-009 | E | SYS-11, SYS-18 | LLR-APP-005 | TC-HLR-042, TC-LOOP-024 |
| HLR-CHN-010 |  | SYS-11 | LLR-FUEL-013 | TC-LOOP-007, TC-LOOP-008, TC-LOOP-009, TC-LOOP-023, TC-LOOP-026, TC-LOOP-032 |
| HLR-CHN-011 | E | SYS-11 | LLR-APP-003 | TC-HLR-041, TC-LOOP-008, TC-LOOP-011 |
| HLR-CHN-012 | E | SYS-07 | LLR-MODE-015 | TC-HLR-048, TC-LOOP-023 |
| HLR-CHN-013 |  | SYS-11, SYS-16 | LLR-CHANNEL-005, LLR-CHANNEL-007 | TC-HLR-047, TC-LOOP-009, TC-LOOP-010, TC-LOOP-024, TC-LOOP-025 |
| HLR-CHN-014 | E | SYS-11, SYS-16 | LLR-APP-008, LLR-COMMON-003, LLR-FUEL-014 | TC-HLR-042, TC-LOOP-025 |
| HLR-STA-001 |  | SYS-10, SYS-19 | LLR-APP-004 | TC-HLR-044, TC-HLR-053 |
| HLR-STA-002 |  | SYS-16 | LLR-APP-009 | TC-HLR-011, TC-HLR-042 |
| HLR-STA-003 |  | SYS-09 | LLR-APP-010 | TC-HLR-015 |
| HLR-STA-004 |  | SYS-16 | LLR-APP-011 | TC-HLR-043 |
| HLR-STA-005 |  | SYS-19 | LLR-APP-011 | TC-HLR-029, TC-HLR-051 |

## 4. LLR – HLR, kod, LLR testi

| LLR | T | HLR | Fonksiyon | Test durumu |
|---|---|---|---|---|
| LLR-APP-001 |  | HLR-GEN-002, HLR-SIG-012 | `eecAppInit` | TC-APP-001 |
| LLR-APP-002 |  | HLR-GEN-001, HLR-SIG-001, HLR-OSP-003 | `eecAppStep` | TC-APP-002 |
| LLR-APP-003 |  | HLR-CHN-011 | `collectFaults` | TC-APP-003 |
| LLR-APP-004 |  | HLR-STA-001 | `faultBit`, `collectFaults` | TC-APP-004, TC-APP-005 |
| LLR-APP-005 |  | HLR-CHN-009, HLR-MOD-011 | `eecAppStep` | TC-APP-006, TC-APP-007 |
| LLR-APP-006 |  | HLR-CHN-008, HLR-MOD-012 | `eecAppStep` | TC-APP-006 |
| LLR-APP-007 |  | HLR-GEN-001, HLR-FUE-004 | `eecAppStep` | TC-APP-008 |
| LLR-APP-008 |  | HLR-CHN-014 | `eecAppStep` | TC-APP-006, TC-APP-007 |
| LLR-APP-009 |  | HLR-STA-002, HLR-MOD-001 | `eecAppStep` | TC-APP-008, TC-APP-009 |
| LLR-APP-010 |  | HLR-STA-003, HLR-OSP-003 | `eecAppStep` | TC-APP-010 |
| LLR-APP-011 |  | HLR-STA-004, HLR-STA-005 | `eecAppStep` | TC-APP-011 |
| LLR-CHANNEL-001 |  | HLR-CHN-001 | `channelFindHealth` | TC-CHANNEL-001, TC-CHANNEL-002 |
| LLR-CHANNEL-002 |  | HLR-CHN-006, HLR-CHN-007 | `channelDecide` | TC-CHANNEL-007, TC-CHANNEL-008 |
| LLR-CHANNEL-003 |  | HLR-CHN-002 | `channelDecide` | TC-CHANNEL-003, TC-CHANNEL-004 |
| LLR-CHANNEL-004 |  | HLR-CHN-003 | `channelDecide` | TC-CHANNEL-004, TC-CHANNEL-005 |
| LLR-CHANNEL-005 |  | HLR-CHN-004, HLR-CHN-005, HLR-CHN-013 | `channelDecide` | TC-CHANNEL-006, TC-CHANNEL-007 |
| LLR-CHANNEL-006 |  | HLR-CHN-004, HLR-CHN-005 | `channelDecide` | TC-CHANNEL-006 |
| LLR-CHANNEL-007 |  | HLR-CHN-007, HLR-CHN-013 | `channelDecide` | TC-CHANNEL-007, TC-CHANNEL-008 |
| LLR-COMMON-001 |  | HLR-SIG-002, HLR-SIG-003, HLR-SIG-006, HLR-SIG-011 | `isInRange` | TC-COMMON-001, TC-COMMON-002 |
| LLR-COMMON-002 |  | HLR-FUE-009, HLR-FUE-010, HLR-FUE-011 | `clampValue` | TC-COMMON-003, TC-COMMON-004 |
| LLR-COMMON-003 |  | HLR-CHN-014 | `clampValue` | TC-COMMON-004 |
| LLR-COMMON-004 |  | HLR-FUE-007, HLR-FUE-008, HLR-FUE-013, HLR-FUE-014 | `minValue` | TC-COMMON-005 |
| LLR-COMMON-005 |  | HLR-FUE-003, HLR-FUE-004, HLR-FUE-009 | `interpolate` | TC-COMMON-006, TC-COMMON-012 |
| LLR-COMMON-006 |  | HLR-FUE-003, HLR-FUE-004, HLR-FUE-009 | `interpolate` | TC-COMMON-007, TC-COMMON-012 |
| LLR-COMMON-007 |  | HLR-SIG-004, HLR-SIG-011, HLR-SIG-013 | `faultCounterUpdate` | TC-COMMON-008, TC-COMMON-010 |
| LLR-COMMON-008 |  | HLR-SIG-004, HLR-SIG-011 | `faultCounterUpdate` | TC-COMMON-008, TC-COMMON-010 |
| LLR-COMMON-009 |  | HLR-SIG-004, HLR-SIG-005, HLR-SIG-006, HLR-SIG-011, HLR-SIG-013 | `faultCounterUpdate` | TC-COMMON-009, TC-COMMON-010 |
| LLR-COMMON-010 |  | HLR-SIG-005, HLR-SIG-006, HLR-SIG-011 | `faultCounterUpdate` | TC-COMMON-009, TC-COMMON-010 |
| LLR-COMMON-011 |  | HLR-FUE-016 | `maxValue` | TC-COMMON-011 |
| LLR-FUEL-001 |  | HLR-GEN-002 | `fuelInit` | TC-FUEL-001 |
| LLR-FUEL-002 |  | HLR-FUE-001 | `fuelUpdate` | TC-FUEL-002, TC-FUEL-003 |
| LLR-FUEL-003 |  | HLR-FUE-002 | `fuelUpdate` | TC-FUEL-004 |
| LLR-FUEL-004 |  | HLR-FUE-003 | `fuelUpdate` | TC-FUEL-005 |
| LLR-FUEL-005 |  | HLR-FUE-004 | `calculateDemand`, `fuelUpdate` | TC-FUEL-006 |
| LLR-FUEL-006 |  | HLR-FUE-015 | `calculateDemand`, `fuelUpdate` | TC-FUEL-011 |
| LLR-FUEL-007 |  | HLR-FUE-013 | `calculateDemand`, `fuelUpdate` | TC-FUEL-010 |
| LLR-FUEL-008 |  | HLR-FUE-005, HLR-FUE-006, HLR-FUE-007, HLR-FUE-008, HLR-FUE-012, HLR-FUE-013, HLR-FUE-018 | `calculateStep`, `fuelUpdate` | TC-FUEL-008, TC-FUEL-009, TC-FUEL-010, TC-FUEL-016 |
| LLR-FUEL-009 |  | HLR-FUE-005, HLR-FUE-006, HLR-FUE-007, HLR-FUE-008, HLR-FUE-012, HLR-FUE-018 | `controlThrust`, `fuelUpdate` | TC-FUEL-007 |
| LLR-FUEL-010 |  | HLR-FUE-009, HLR-FUE-010, HLR-FUE-012 | `controlThrust`, `fuelUpdate` | TC-FUEL-012, TC-FUEL-013, TC-FUEL-016, TC-FUEL-022 |
| LLR-FUEL-011 |  | HLR-FUE-014 | `controlThrust`, `fuelUpdate` | TC-FUEL-014, TC-FUEL-022 |
| LLR-FUEL-012 |  | HLR-FUE-011 | `controlThrust`, `fuelUpdate` | TC-FUEL-015 |
| LLR-FUEL-013 |  | HLR-FUE-005, HLR-CHN-010 | `storeSpeeds` | TC-FUEL-017 |
| LLR-FUEL-014 |  | HLR-CHN-014 | `fuelTrack` | TC-FUEL-018, TC-FUEL-019 |
| LLR-FUEL-015 |  | HLR-FUE-016, HLR-FUE-017 | `calculateStep` | TC-FUEL-020, TC-FUEL-021, TC-FUEL-022 |
| LLR-MODE-001 |  | HLR-GEN-002 | `modeInit` | TC-MODE-001 |
| LLR-MODE-002 |  | HLR-MOD-002, HLR-MOD-015 | `modeUpdate` | TC-MODE-002 |
| LLR-MODE-003 |  | HLR-MOD-003, HLR-MOD-015 | `modeUpdate` | TC-MODE-003 |
| LLR-MODE-004 |  | HLR-MOD-011 | `abortEngine`, `modeUpdate` | TC-MODE-014 |
| LLR-MODE-005 |  | HLR-MOD-010 | `abortEngine`, `modeUpdate` | TC-MODE-015 |
| LLR-MODE-006 |  | HLR-MOD-004 | `runStartPhase`, `runMode` | TC-MODE-004, TC-MODE-005 |
| LLR-MODE-007 |  | HLR-MOD-005, HLR-MOD-006 | `runStartPhase`, `runMode` | TC-MODE-006 |
| LLR-MODE-008 |  | HLR-MOD-006 | `runStartPhase`, `runMode` | TC-MODE-008 |
| LLR-MODE-009 |  | HLR-MOD-007 | `runStartPhase`, `runMode` | TC-MODE-009 |
| LLR-MODE-010 |  | HLR-MOD-008 | `abortEngine`, `runStartPhase` | TC-MODE-010, TC-MODE-011 |
| LLR-MODE-011 |  | HLR-MOD-004, HLR-MOD-005, HLR-MOD-006, HLR-MOD-007 | `enterMode`, `abortEngine`, `runStartPhase` | TC-MODE-005, TC-MODE-007 |
| LLR-MODE-012 |  | HLR-MOD-009, HLR-MOD-013 | `abortEngine`, `runMode` | TC-MODE-012, TC-MODE-013 |
| LLR-MODE-013 |  | HLR-MOD-014 | `abortEngine`, `runMode` | TC-MODE-016 |
| LLR-MODE-014 |  | HLR-MOD-012 | `modeUpdate` | TC-MODE-017 |
| LLR-MODE-015 |  | HLR-CHN-008, HLR-CHN-012, HLR-MOD-015 | `modeTrack` | TC-MODE-019 |
| LLR-MODE-016 |  | HLR-CHN-008, HLR-MOD-006 | `modeTrack` | TC-MODE-019 |
| LLR-MODE-017 |  | HLR-MOD-001 | `modeGetCommands` | TC-MODE-020, TC-MODE-021 |
| LLR-MODE-018 |  | HLR-MOD-002, HLR-MOD-008, HLR-MOD-010, HLR-MOD-011 | `modeUpdate` | TC-MODE-018 |
| LLR-OVERSPEED-001 |  | HLR-GEN-002 | `overspeedInit` | TC-OVERSPEED-001 |
| LLR-OVERSPEED-002 |  | HLR-OSP-002 | `isSpoolAboveLimit` | TC-OVERSPEED-005, TC-OVERSPEED-006 |
| LLR-OVERSPEED-003 |  | HLR-OSP-001, HLR-OSP-002 | `isSpoolAboveLimit` | TC-OVERSPEED-002, TC-OVERSPEED-004, TC-OVERSPEED-006 |
| LLR-OVERSPEED-004 |  | HLR-OSP-003, HLR-OSP-005 | `overspeedUpdate` | TC-OVERSPEED-009 |
| LLR-OVERSPEED-005 |  | HLR-OSP-001 | `overspeedUpdate` | TC-OVERSPEED-002, TC-OVERSPEED-003, TC-OVERSPEED-009 |
| LLR-OVERSPEED-006 |  | HLR-OSP-004, HLR-OSP-006 | `overspeedUpdate` | TC-OVERSPEED-007, TC-OVERSPEED-008, TC-OVERSPEED-010, TC-OVERSPEED-011 |
| LLR-OVERSPEED-007 |  | HLR-OSP-006 | `overspeedUpdate` | TC-OVERSPEED-010, TC-OVERSPEED-011 |
| LLR-OVERSPEED-008 |  | HLR-OSP-004 | `overspeedUpdate` | TC-OVERSPEED-007 |
| LLR-OVERSPEED-009 |  | HLR-OSP-001, HLR-OSP-004 | `overspeedUpdate` | TC-OVERSPEED-002, TC-OVERSPEED-007, TC-OVERSPEED-008, TC-OVERSPEED-009 |
| LLR-SIGNAL-001 |  | HLR-SIG-012 | `signalInit` | TC-SIGNAL-001 |
| LLR-SIGNAL-002 |  | HLR-SIG-002 | `isPlausible` | TC-SIGNAL-003, TC-SIGNAL-004 |
| LLR-SIGNAL-003 |  | HLR-SIG-003, HLR-SIG-005 | `updateSensor` | TC-SIGNAL-005, TC-SIGNAL-007 |
| LLR-SIGNAL-004 |  | HLR-SIG-005, HLR-SIG-006, HLR-SIG-012 | `updateSensor`, `updateSignal` | TC-SIGNAL-002, TC-SIGNAL-008, TC-SIGNAL-009, TC-SIGNAL-010 |
| LLR-SIGNAL-005 |  | HLR-SIG-004, HLR-SIG-005 | `updateSensor` | TC-SIGNAL-002, TC-SIGNAL-004, TC-SIGNAL-006, TC-SIGNAL-007 |
| LLR-SIGNAL-006 |  | HLR-SIG-007 | `updateSignal` | TC-SIGNAL-011 |
| LLR-SIGNAL-007 |  | HLR-SIG-008 | `updateSignal` | TC-SIGNAL-006, TC-SIGNAL-012 |
| LLR-SIGNAL-008 |  | HLR-SIG-009 | `updateSignal` | TC-SIGNAL-013 |
| LLR-SIGNAL-009 |  | HLR-SIG-010 | `updateSignal` | TC-SIGNAL-002, TC-SIGNAL-009, TC-SIGNAL-013, TC-SIGNAL-014 |
| LLR-SIGNAL-010 |  | HLR-SIG-011 | `updateSignal` | TC-SIGNAL-014, TC-SIGNAL-015 |
| LLR-SIGNAL-011 |  | HLR-SIG-001 | `signalUpdate` | TC-SIGNAL-003, TC-SIGNAL-016 |

## 5. Kod – LLR

| Dosya | Fonksiyon | LLR |
|---|---|---|
| `channel_control.c` | `channelFindHealth` | LLR-CHANNEL-001 |
| `channel_control.c` | `channelDecide` | LLR-CHANNEL-002, LLR-CHANNEL-003, LLR-CHANNEL-004, LLR-CHANNEL-005, LLR-CHANNEL-006, LLR-CHANNEL-007 |
| `eec_app.c` | `faultBit` | LLR-APP-004 |
| `eec_app.c` | `collectFaults` | LLR-APP-003, LLR-APP-004 |
| `eec_app.c` | `eecAppInit` | LLR-APP-001 |
| `eec_app.c` | `eecAppStep` | LLR-APP-002, LLR-APP-005, LLR-APP-006, LLR-APP-007, LLR-APP-008, LLR-APP-009, LLR-APP-010, LLR-APP-011 |
| `eec_util.c` | `isInRange` | LLR-COMMON-001 |
| `eec_util.c` | `clampValue` | LLR-COMMON-002, LLR-COMMON-003 |
| `eec_util.c` | `minValue` | LLR-COMMON-004 |
| `eec_util.c` | `maxValue` | LLR-COMMON-011 |
| `eec_util.c` | `interpolate` | LLR-COMMON-005, LLR-COMMON-006 |
| `eec_util.c` | `faultCounterUpdate` | LLR-COMMON-007, LLR-COMMON-008, LLR-COMMON-009, LLR-COMMON-010 |
| `engine_mode.c` | `enterMode` | LLR-MODE-011 |
| `engine_mode.c` | `abortEngine` | LLR-MODE-004, LLR-MODE-005, LLR-MODE-010, LLR-MODE-011, LLR-MODE-012, LLR-MODE-013 |
| `engine_mode.c` | `runStartPhase` | LLR-MODE-006, LLR-MODE-007, LLR-MODE-008, LLR-MODE-009, LLR-MODE-010, LLR-MODE-011 |
| `engine_mode.c` | `runMode` | LLR-MODE-006, LLR-MODE-007, LLR-MODE-008, LLR-MODE-009, LLR-MODE-012, LLR-MODE-013 |
| `engine_mode.c` | `modeInit` | LLR-MODE-001 |
| `engine_mode.c` | `modeUpdate` | LLR-MODE-002, LLR-MODE-003, LLR-MODE-004, LLR-MODE-005, LLR-MODE-014, LLR-MODE-018 |
| `engine_mode.c` | `modeTrack` | LLR-MODE-015, LLR-MODE-016 |
| `engine_mode.c` | `modeGetCommands` | LLR-MODE-017 |
| `fuel_control.c` | `calculateDemand` | LLR-FUEL-005, LLR-FUEL-006, LLR-FUEL-007 |
| `fuel_control.c` | `calculateStep` | LLR-FUEL-008, LLR-FUEL-015 |
| `fuel_control.c` | `controlThrust` | LLR-FUEL-009, LLR-FUEL-010, LLR-FUEL-011, LLR-FUEL-012 |
| `fuel_control.c` | `storeSpeeds` | LLR-FUEL-013 |
| `fuel_control.c` | `fuelInit` | LLR-FUEL-001 |
| `fuel_control.c` | `fuelUpdate` | LLR-FUEL-002, LLR-FUEL-003, LLR-FUEL-004, LLR-FUEL-005, LLR-FUEL-006, LLR-FUEL-007, LLR-FUEL-008, LLR-FUEL-009, LLR-FUEL-010, LLR-FUEL-011, LLR-FUEL-012 |
| `fuel_control.c` | `fuelTrack` | LLR-FUEL-014 |
| `overspeed.c` | `isSpoolAboveLimit` | LLR-OVERSPEED-002, LLR-OVERSPEED-003 |
| `overspeed.c` | `overspeedInit` | LLR-OVERSPEED-001 |
| `overspeed.c` | `overspeedUpdate` | LLR-OVERSPEED-004, LLR-OVERSPEED-005, LLR-OVERSPEED-006, LLR-OVERSPEED-007, LLR-OVERSPEED-008, LLR-OVERSPEED-009 |
| `signal_select.c` | `isPlausible` | LLR-SIGNAL-002 |
| `signal_select.c` | `updateSensor` | LLR-SIGNAL-003, LLR-SIGNAL-004, LLR-SIGNAL-005 |
| `signal_select.c` | `updateSignal` | LLR-SIGNAL-004, LLR-SIGNAL-006, LLR-SIGNAL-007, LLR-SIGNAL-008, LLR-SIGNAL-009, LLR-SIGNAL-010 |
| `signal_select.c` | `signalInit` | LLR-SIGNAL-001 |
| `signal_select.c` | `signalUpdate` | LLR-SIGNAL-011 |

## 6. Test durumu – gereksinim, prosedür, sonuç

Sonuçlar `reports/tests_llr.txt` ve `reports/tests_hlr.txt` dosyalarından okunur.

| Test durumu | Gereksinim | Prosedür | Denetim | Sonuç |
|---|---|---|---|---|
| TC-COMMON-001 | LLR-COMMON-001 | `test_common.c` | 5 | PASS |
| TC-COMMON-002 | LLR-COMMON-001 | `test_common.c` | 3 | PASS |
| TC-COMMON-003 | LLR-COMMON-002 | `test_common.c` | 5 | PASS |
| TC-COMMON-004 | LLR-COMMON-003, LLR-COMMON-002 | `test_common.c` | 3 | PASS |
| TC-COMMON-005 | LLR-COMMON-004 | `test_common.c` | 4 | PASS |
| TC-COMMON-006 | LLR-COMMON-005 | `test_common.c` | 5 | PASS |
| TC-COMMON-007 | LLR-COMMON-006 | `test_common.c` | 5 | PASS |
| TC-COMMON-008 | LLR-COMMON-007, LLR-COMMON-008 | `test_common.c` | 10 | PASS |
| TC-COMMON-009 | LLR-COMMON-009, LLR-COMMON-010 | `test_common.c` | 101 | PASS |
| TC-COMMON-010 | LLR-COMMON-007, LLR-COMMON-008, LLR-COMMON-009, LLR-COMMON-010 | `test_common.c` | 5 | PASS |
| TC-COMMON-011 | LLR-COMMON-011 | `test_common.c` | 4 | PASS |
| TC-COMMON-012 | LLR-COMMON-005, LLR-COMMON-006 | `test_common.c` | 6 | PASS |
| TC-SIGNAL-001 | LLR-SIGNAL-001 | `test_signal.c` | 60 | PASS |
| TC-SIGNAL-002 | LLR-SIGNAL-004, LLR-SIGNAL-005, LLR-SIGNAL-009 | `test_signal.c` | 20 | PASS |
| TC-SIGNAL-003 | LLR-SIGNAL-002, LLR-SIGNAL-011 | `test_signal.c` | 20 | PASS |
| TC-SIGNAL-004 | LLR-SIGNAL-002, LLR-SIGNAL-005 | `test_signal.c` | 16 | PASS |
| TC-SIGNAL-005 | LLR-SIGNAL-003 | `test_signal.c` | 30 | PASS |
| TC-SIGNAL-006 | LLR-SIGNAL-005, LLR-SIGNAL-007 | `test_signal.c` | 31 | PASS |
| TC-SIGNAL-007 | LLR-SIGNAL-003, LLR-SIGNAL-005 | `test_signal.c` | 72 | PASS |
| TC-SIGNAL-008 | LLR-SIGNAL-004 | `test_signal.c` | 4 | PASS |
| TC-SIGNAL-009 | LLR-SIGNAL-004, LLR-SIGNAL-009 | `test_signal.c` | 25 | PASS |
| TC-SIGNAL-010 | LLR-SIGNAL-004 | `test_signal.c` | 5 | PASS |
| TC-SIGNAL-011 | LLR-SIGNAL-006 | `test_signal.c` | 15 | PASS |
| TC-SIGNAL-012 | LLR-SIGNAL-007 | `test_signal.c` | 4 | PASS |
| TC-SIGNAL-013 | LLR-SIGNAL-008, LLR-SIGNAL-009 | `test_signal.c` | 20 | PASS |
| TC-SIGNAL-014 | LLR-SIGNAL-010, LLR-SIGNAL-009 | `test_signal.c` | 25 | PASS |
| TC-SIGNAL-015 | LLR-SIGNAL-010 | `test_signal.c` | 4 | PASS |
| TC-SIGNAL-016 | LLR-SIGNAL-011 | `test_signal.c` | 25 | PASS |
| TC-OVERSPEED-001 | LLR-OVERSPEED-001 | `test_overspeed.c` | 2 | PASS |
| TC-OVERSPEED-002 | LLR-OVERSPEED-003, LLR-OVERSPEED-005, LLR-OVERSPEED-009 | `test_overspeed.c` | 8 | PASS |
| TC-OVERSPEED-003 | LLR-OVERSPEED-005 | `test_overspeed.c` | 11 | PASS |
| TC-OVERSPEED-004 | LLR-OVERSPEED-003 | `test_overspeed.c` | 4 | PASS |
| TC-OVERSPEED-005 | LLR-OVERSPEED-002 | `test_overspeed.c` | 3 | PASS |
| TC-OVERSPEED-006 | LLR-OVERSPEED-002, LLR-OVERSPEED-003 | `test_overspeed.c` | 3 | PASS |
| TC-OVERSPEED-007 | LLR-OVERSPEED-006, LLR-OVERSPEED-008, LLR-OVERSPEED-009 | `test_overspeed.c` | 15 | PASS |
| TC-OVERSPEED-008 | LLR-OVERSPEED-006, LLR-OVERSPEED-009 | `test_overspeed.c` | 2 | PASS |
| TC-OVERSPEED-009 | LLR-OVERSPEED-004, LLR-OVERSPEED-005, LLR-OVERSPEED-009 | `test_overspeed.c` | 6 | PASS |
| TC-OVERSPEED-010 | LLR-OVERSPEED-006, LLR-OVERSPEED-007 | `test_overspeed.c` | 5 | PASS |
| TC-OVERSPEED-011 | LLR-OVERSPEED-006, LLR-OVERSPEED-007 | `test_overspeed.c` | 11 | PASS |
| TC-MODE-001 | LLR-MODE-001 | `test_mode.c` | 2 | PASS |
| TC-MODE-002 | LLR-MODE-002 | `test_mode.c` | 7 | PASS |
| TC-MODE-003 | LLR-MODE-003 | `test_mode.c` | 7 | PASS |
| TC-MODE-004 | LLR-MODE-006 | `test_mode.c` | 2 | PASS |
| TC-MODE-005 | LLR-MODE-006, LLR-MODE-011 | `test_mode.c` | 2 | PASS |
| TC-MODE-006 | LLR-MODE-007 | `test_mode.c` | 3 | PASS |
| TC-MODE-007 | LLR-MODE-011 | `test_mode.c` | 6 | PASS |
| TC-MODE-008 | LLR-MODE-008 | `test_mode.c` | 2 | PASS |
| TC-MODE-009 | LLR-MODE-009 | `test_mode.c` | 2 | PASS |
| TC-MODE-010 | LLR-MODE-010 | `test_mode.c` | 8 | PASS |
| TC-MODE-011 | LLR-MODE-010 | `test_mode.c` | 4 | PASS |
| TC-MODE-012 | LLR-MODE-012 | `test_mode.c` | 2 | PASS |
| TC-MODE-013 | LLR-MODE-012 | `test_mode.c` | 1 | PASS |
| TC-MODE-014 | LLR-MODE-004 | `test_mode.c` | 7 | PASS |
| TC-MODE-015 | LLR-MODE-005 | `test_mode.c` | 7 | PASS |
| TC-MODE-016 | LLR-MODE-013 | `test_mode.c` | 2 | PASS |
| TC-MODE-017 | LLR-MODE-014 | `test_mode.c` | 2 | PASS |
| TC-MODE-018 | LLR-MODE-018 | `test_mode.c` | 6 | PASS |
| TC-MODE-019 | LLR-MODE-015, LLR-MODE-016 | `test_mode.c` | 9 | PASS |
| TC-MODE-020 | LLR-MODE-017 | `test_mode.c` | 7 | PASS |
| TC-MODE-021 | LLR-MODE-017 | `test_mode.c` | 2 | PASS |
| TC-FUEL-001 | LLR-FUEL-001 | `test_fuel.c` | 3 | PASS |
| TC-FUEL-002 | LLR-FUEL-002 | `test_fuel.c` | 4 | PASS |
| TC-FUEL-003 | LLR-FUEL-002 | `test_fuel.c` | 2 | PASS |
| TC-FUEL-004 | LLR-FUEL-003 | `test_fuel.c` | 1 | PASS |
| TC-FUEL-005 | LLR-FUEL-004 | `test_fuel.c` | 7 | PASS |
| TC-FUEL-006 | LLR-FUEL-005 | `test_fuel.c` | 22 | PASS |
| TC-FUEL-007 | LLR-FUEL-009 | `test_fuel.c` | 4 | PASS |
| TC-FUEL-008 | LLR-FUEL-008 | `test_fuel.c` | 5 | PASS |
| TC-FUEL-009 | LLR-FUEL-008 | `test_fuel.c` | 6 | PASS |
| TC-FUEL-010 | LLR-FUEL-007, LLR-FUEL-008 | `test_fuel.c` | 2 | PASS |
| TC-FUEL-011 | LLR-FUEL-006 | `test_fuel.c` | 1 | PASS |
| TC-FUEL-012 | LLR-FUEL-010 | `test_fuel.c` | 16 | PASS |
| TC-FUEL-013 | LLR-FUEL-010 | `test_fuel.c` | 2 | PASS |
| TC-FUEL-014 | LLR-FUEL-011 | `test_fuel.c` | 6 | PASS |
| TC-FUEL-015 | LLR-FUEL-012 | `test_fuel.c` | 2 | PASS |
| TC-FUEL-016 | LLR-FUEL-008, LLR-FUEL-010 | `test_fuel.c` | 2 | PASS |
| TC-FUEL-017 | LLR-FUEL-013 | `test_fuel.c` | 10 | PASS |
| TC-FUEL-018 | LLR-FUEL-014 | `test_fuel.c` | 3 | PASS |
| TC-FUEL-019 | LLR-FUEL-014 | `test_fuel.c` | 5 | PASS |
| TC-FUEL-020 | LLR-FUEL-015 | `test_fuel.c` | 5 | PASS |
| TC-FUEL-021 | LLR-FUEL-015 | `test_fuel.c` | 4 | PASS |
| TC-FUEL-022 | LLR-FUEL-015, LLR-FUEL-010, LLR-FUEL-011 | `test_fuel.c` | 2 | PASS |
| TC-CHANNEL-001 | LLR-CHANNEL-001 | `test_channel.c` | 25 | PASS |
| TC-CHANNEL-002 | LLR-CHANNEL-001 | `test_channel.c` | 5 | PASS |
| TC-CHANNEL-003 | LLR-CHANNEL-003 | `test_channel.c` | 64 | PASS |
| TC-CHANNEL-004 | LLR-CHANNEL-003, LLR-CHANNEL-004 | `test_channel.c` | 2 | PASS |
| TC-CHANNEL-005 | LLR-CHANNEL-004 | `test_channel.c` | 56 | PASS |
| TC-CHANNEL-006 | LLR-CHANNEL-005, LLR-CHANNEL-006 | `test_channel.c` | 10 | PASS |
| TC-CHANNEL-007 | LLR-CHANNEL-002, LLR-CHANNEL-005, LLR-CHANNEL-007 | `test_channel.c` | 32 | PASS |
| TC-CHANNEL-008 | LLR-CHANNEL-002, LLR-CHANNEL-007 | `test_channel.c` | 4 | PASS |
| TC-APP-001 | LLR-APP-001 | `test_app.c` | 18 | PASS |
| TC-APP-002 | LLR-APP-002 | `test_app.c` | 6 | PASS |
| TC-APP-003 | LLR-APP-003 | `test_app.c` | 6 | PASS |
| TC-APP-004 | LLR-APP-004 | `test_app.c` | 23 | PASS |
| TC-APP-005 | LLR-APP-004 | `test_app.c` | 15 | PASS |
| TC-APP-006 | LLR-APP-005, LLR-APP-006, LLR-APP-008 | `test_app.c` | 7 | PASS |
| TC-APP-007 | LLR-APP-005, LLR-APP-008 | `test_app.c` | 4 | PASS |
| TC-APP-008 | LLR-APP-007, LLR-APP-009 | `test_app.c` | 3 | PASS |
| TC-APP-009 | LLR-APP-009 | `test_app.c` | 14 | PASS |
| TC-APP-010 | LLR-APP-010 | `test_app.c` | 4 | PASS |
| TC-APP-011 | LLR-APP-011 | `test_app.c` | 7 | PASS |
| TC-HLR-001 | HLR-GEN-001, HLR-MOD-002 | `test_hlr.c` | 4 | PASS |
| TC-HLR-002 | HLR-GEN-002 | `test_hlr.c` | 10 | PASS |
| TC-HLR-003 | HLR-SIG-012, HLR-CHN-003, HLR-CHN-005 | `test_hlr.c` | 5 | PASS |
| TC-HLR-004 | HLR-SIG-002, HLR-SIG-010 | `test_hlr.c` | 20 | PASS |
| TC-HLR-005 | HLR-SIG-002 | `test_hlr.c` | 20 | PASS |
| TC-HLR-006 | HLR-SIG-003, HLR-SIG-004 | `test_hlr.c` | 25 | PASS |
| TC-HLR-007 | HLR-SIG-004 | `test_hlr.c` | 7 | PASS |
| TC-HLR-008 | HLR-SIG-005 | `test_hlr.c` | 4 | PASS |
| TC-HLR-009 | HLR-SIG-006 | `test_hlr.c` | 18 | PASS |
| TC-HLR-010 | HLR-SIG-001, HLR-SIG-007 | `test_hlr.c` | 16 | PASS |
| TC-HLR-011 | HLR-SIG-008, HLR-SIG-009, HLR-SIG-010, HLR-CHN-002, HLR-STA-002 | `test_hlr.c` | 11 | PASS |
| TC-HLR-012 | HLR-SIG-011, HLR-SIG-010 | `test_hlr.c` | 30 | PASS |
| TC-HLR-013 | HLR-OSP-001 | `test_hlr.c` | 13 | PASS |
| TC-HLR-014 | HLR-OSP-002 | `test_hlr.c` | 21 | PASS |
| TC-HLR-015 | HLR-OSP-003, HLR-STA-003 | `test_hlr.c` | 8 | PASS |
| TC-HLR-016 | HLR-OSP-004, HLR-MOD-010, HLR-MOD-012 | `test_hlr.c` | 5 | PASS |
| TC-HLR-017 | HLR-OSP-005, HLR-OSP-006, HLR-MOD-004 | `test_hlr.c` | 6 | PASS |
| TC-HLR-018 | HLR-OSP-006, HLR-MOD-004 | `test_hlr.c` | 6 | PASS |
| TC-HLR-019 | HLR-MOD-001 | `test_hlr.c` | 15 | PASS |
| TC-HLR-020 | HLR-MOD-002 | `test_hlr.c` | 12 | PASS |
| TC-HLR-021 | HLR-MOD-003 | `test_hlr.c` | 10 | PASS |
| TC-HLR-022 | HLR-MOD-005 | `test_hlr.c` | 7 | PASS |
| TC-HLR-023 | HLR-MOD-006 | `test_hlr.c` | 9 | PASS |
| TC-HLR-024 | HLR-MOD-007 | `test_hlr.c` | 7 | PASS |
| TC-HLR-025 | HLR-MOD-008 | `test_hlr.c` | 26 | PASS |
| TC-HLR-026 | HLR-MOD-009 | `test_hlr.c` | 4 | PASS |
| TC-HLR-027 | HLR-MOD-010 | `test_hlr.c` | 8 | PASS |
| TC-HLR-028 | HLR-MOD-011, HLR-MOD-012 | `test_hlr.c` | 15 | PASS |
| TC-HLR-029 | HLR-MOD-012, HLR-MOD-015, HLR-STA-005 | `test_hlr.c` | 5 | PASS |
| TC-HLR-030 | HLR-MOD-013 | `test_hlr.c` | 27 | PASS |
| TC-HLR-031 | HLR-MOD-014 | `test_hlr.c` | 4 | PASS |
| TC-HLR-032 | HLR-FUE-001, HLR-FUE-002, HLR-FUE-003 | `test_hlr.c` | 13 | PASS |
| TC-HLR-033 | HLR-FUE-004 | `test_hlr.c` | 45 | PASS |
| TC-HLR-034 | HLR-FUE-009, HLR-FUE-010 | `test_hlr.c` | 24 | PASS |
| TC-HLR-035 | HLR-FUE-011 | `test_hlr.c` | 5 | PASS |
| TC-HLR-036 | HLR-FUE-012 | `test_hlr.c` | 10 | PASS |
| TC-HLR-037 | HLR-FUE-013 | `test_hlr.c` | 5 | PASS |
| TC-HLR-038 | HLR-FUE-014, HLR-SIG-010 | `test_hlr.c` | 14 | PASS |
| TC-HLR-039 | HLR-FUE-015 | `test_hlr.c` | 4 | PASS |
| TC-HLR-040 | HLR-CHN-001 | `test_hlr.c` | 48 | PASS |
| TC-HLR-041 | HLR-CHN-011 | `test_hlr.c` | 4 | PASS |
| TC-HLR-042 | HLR-CHN-008, HLR-CHN-009, HLR-CHN-014, HLR-STA-002 | `test_hlr.c` | 8 | PASS |
| TC-HLR-043 | HLR-STA-004 | `test_hlr.c` | 6 | PASS |
| TC-HLR-044 | HLR-STA-001 | `test_hlr.c` | 6 | PASS |
| TC-HLR-045 | HLR-CHN-002, HLR-CHN-005, HLR-CHN-007 | `test_hlr.c` | 5 | PASS |
| TC-HLR-046 | HLR-CHN-003, HLR-CHN-004 | `test_hlr.c` | 7 | PASS |
| TC-HLR-047 | HLR-CHN-004, HLR-CHN-005, HLR-CHN-006, HLR-CHN-013 | `test_hlr.c` | 10 | PASS |
| TC-HLR-048 | HLR-CHN-012 | `test_hlr.c` | 6 | PASS |
| TC-HLR-049 | HLR-FUE-016 | `test_hlr.c` | 24 | PASS |
| TC-HLR-050 | HLR-MOD-006, HLR-CHN-008 | `test_hlr.c` | 4 | PASS |
| TC-HLR-051 | HLR-CHN-008, HLR-MOD-015, HLR-STA-005 | `test_hlr.c` | 6 | PASS |
| TC-HLR-052 | HLR-SIG-005, HLR-SIG-011, HLR-SIG-012, HLR-SIG-013 | `test_hlr.c` | 10 | PASS |
| TC-HLR-053 | HLR-CHN-008, HLR-OSP-006, HLR-MOD-004, HLR-STA-001 | `test_hlr.c` | 3 | PASS |
| TC-LOOP-001 | HLR-MOD-001, HLR-MOD-004, HLR-MOD-005, HLR-MOD-006, HLR-MOD-007, HLR-FUE-002, HLR-FUE-003 | `test_loop.c` | 5 | PASS |
| TC-LOOP-002 | HLR-FUE-004, HLR-FUE-005 | `test_loop.c` | 11 | PASS |
| TC-LOOP-003 | HLR-FUE-006, HLR-FUE-007, HLR-FUE-008, HLR-FUE-018 | `test_loop.c` | 7 | PASS |
| TC-LOOP-004 | HLR-FUE-007 | `test_loop.c` | 4 | PASS |
| TC-LOOP-005 | HLR-FUE-008 | `test_loop.c` | 4 | PASS |
| TC-LOOP-006 | HLR-FUE-009, HLR-FUE-010 | `test_loop.c` | 2504 | PASS |
| TC-LOOP-007 | HLR-SIG-002, HLR-SIG-003, HLR-SIG-004, HLR-SIG-008, HLR-CHN-010 | `test_loop.c` | 200 | PASS |
| TC-LOOP-008 | HLR-CHN-003, HLR-CHN-004, HLR-CHN-008, HLR-CHN-010, HLR-CHN-011, HLR-GEN-002 | `test_loop.c` | 50 | PASS |
| TC-LOOP-009 | HLR-CHN-006, HLR-CHN-007, HLR-CHN-010, HLR-CHN-013 | `test_loop.c` | 33 | PASS |
| TC-LOOP-010 | HLR-CHN-006, HLR-CHN-007, HLR-CHN-013 | `test_loop.c` | 3 | PASS |
| TC-LOOP-011 | HLR-CHN-004, HLR-CHN-011 | `test_loop.c` | 3 | PASS |
| TC-LOOP-012 | HLR-SIG-004, HLR-SIG-010, HLR-CHN-002, HLR-MOD-011, HLR-MOD-012 | `test_loop.c` | 36 | PASS |
| TC-LOOP-013 | HLR-FUE-013 | `test_loop.c` | 3 | PASS |
| TC-LOOP-014 | HLR-FUE-014 | `test_loop.c` | 6 | PASS |
| TC-LOOP-015 | HLR-FUE-015 | `test_loop.c` | 3 | PASS |
| TC-LOOP-016 | HLR-MOD-002, HLR-GEN-001 | `test_loop.c` | 6 | PASS |
| TC-LOOP-017 | HLR-OSP-001, HLR-OSP-002, HLR-OSP-003, HLR-OSP-004, HLR-MOD-010 | `test_loop.c` | 9 | PASS |
| TC-LOOP-018 | HLR-MOD-005, HLR-MOD-006, HLR-MOD-007, HLR-MOD-008, HLR-MOD-012 | `test_loop.c` | 24 | PASS |
| TC-LOOP-019 | HLR-SIG-006 | `test_loop.c` | 12 | PASS |
| TC-LOOP-020 | HLR-SIG-006 | `test_loop.c` | 4 | PASS |
| TC-LOOP-021 | HLR-SIG-005 | `test_loop.c` | 8 | PASS |
| TC-LOOP-022 | HLR-CHN-004, HLR-CHN-005, HLR-CHN-008 | `test_loop.c` | 6 | PASS |
| TC-LOOP-023 | HLR-CHN-008, HLR-CHN-010, HLR-CHN-012 | `test_loop.c` | 12 | PASS |
| TC-LOOP-024 | HLR-CHN-006, HLR-CHN-007, HLR-CHN-009, HLR-CHN-013 | `test_loop.c` | 6 | PASS |
| TC-LOOP-025 | HLR-CHN-013, HLR-CHN-014 | `test_loop.c` | 6 | PASS |
| TC-LOOP-026 | HLR-SIG-002, HLR-SIG-004, HLR-SIG-008, HLR-CHN-007, HLR-CHN-010 | `test_loop.c` | 241 | PASS |
| TC-LOOP-027 | HLR-FUE-017, HLR-SIG-007 | `test_loop.c` | 122 | PASS |
| TC-LOOP-028 | HLR-SIG-010, HLR-FUE-014, HLR-FUE-017 | `test_loop.c` | 8 | PASS |
| TC-LOOP-029 | HLR-FUE-005 | `test_loop.c` | 10 | PASS |
| TC-LOOP-030 | HLR-MOD-001, HLR-MOD-007 | `test_loop.c` | 16 | PASS |
| TC-LOOP-031 | HLR-MOD-003, HLR-MOD-006 | `test_loop.c` | 61 | PASS |
| TC-LOOP-032 | HLR-CHN-001, HLR-CHN-003, HLR-CHN-010 | `test_loop.c` | 90 | PASS |
