# Test koşum raporu: pseudokod LLR'ler

**Sonuç: 11 / 11 test geçti.**

| | |
|---|---|
| Test edilen yazılım | `mode_manager.c`, commit `5c04d69`, SHA-256 `9c78bc19fda5fb6d…` |
| Test seti | `test_pseudocode.c` |
| Koşum | 29.12.2026 18:54 (Türkiye saati), 0.01 saniye |
| Ortam | PC, Linux x86_64. Testler: gcc (Ubuntu 13.3.0-6ubuntu2~24.04.2) 13.3.0. Kapsam: Ubuntu clang version 18.1.3 (1ubuntu1) |
| Koşan | Claude, `test/run_tests.py` ile |

## Sonuçlar

Her testte `callCount` ve `currentMode` ayarlandı, fonksiyon bir kez çağrıldı, ikisi yeniden okundu.

| Test | LLR | Amaç | Başlangıç ve girdiler | Beklenen | Gerçekleşen | Sonuç |
|---|---|---|---|---|---|---|
| TC-MODE_PSC-001 | 001 | İki atama | callCount 500, currentMode Maintenance | callCount 0, currentMode Operational | callCount 0, currentMode Operational | Geçti |
| TC-MODE_PSC-002 | 002 | İki IF de TRUE | callCount 0, currentMode Operational; mesaj var, pin ON | callCount 1, currentMode Maintenance | callCount 1, currentMode Maintenance | Geçti |
| TC-MODE_PSC-003 | 002 | MC/DC: pin tek başına FALSE | callCount 0, currentMode Operational; mesaj var, pin OFF | callCount 1, currentMode Operational | callCount 1, currentMode Operational | Geçti |
| TC-MODE_PSC-004 | 002 | MC/DC: mesaj tek başına FALSE | callCount 0, currentMode Operational; mesaj yok, pin ON | callCount 1, currentMode Operational | callCount 1, currentMode Operational | Geçti |
| TC-MODE_PSC-005 | 002 | İkinci IF FALSE: mod atanmaz | callCount 0, currentMode Maintenance; mesaj yok, pin OFF | callCount 1, currentMode Maintenance | callCount 1, currentMode Maintenance | Geçti |
| TC-MODE_PSC-006 | 002 | Sınır: birinci IF'in TRUE olduğu son değer | callCount 499, currentMode Operational; mesaj var, pin ON | callCount 500, currentMode Maintenance | callCount 500, currentMode Maintenance | Geçti |
| TC-MODE_PSC-007 | 002 | Sınır: birinci IF'in FALSE olduğu ilk değer | callCount 500, currentMode Operational; mesaj var, pin ON | callCount 500, currentMode Operational | callCount 500, currentMode Operational | Geçti |
| TC-MODE_PSC-008 | 002 | Birinci IF FALSE: mod atanmaz | callCount 500, currentMode Maintenance; mesaj yok, pin OFF | callCount 500, currentMode Maintenance | callCount 500, currentMode Maintenance | Geçti |
| TC-MODE_PSC-009 | 002 | Sayacın en büyük değeri | callCount 65535, currentMode Operational; mesaj var, pin ON | callCount 65535, currentMode Operational | callCount 65535, currentMode Operational | Geçti |
| TC-MODE_PSC-010 | 003 | Dönüş değeri Operational | callCount 0, currentMode Operational | dönüş Operational, callCount 0, currentMode Operational | dönüş Operational, callCount 0, currentMode Operational | Geçti |
| TC-MODE_PSC-011 | 003 | Dönüş değeri Maintenance | callCount 0, currentMode Maintenance | dönüş Maintenance, callCount 0, currentMode Maintenance | dönüş Maintenance, callCount 0, currentMode Maintenance | Geçti |

## Kapsam

| Ölçü (`mode_manager.c`) | Kapsanan |
|---|---|
| LLR | 3 / 3 |
| Satır | 17 / 17 |
| Dal (karar sonuçları) | 6 / 6 |
| MC/DC (birleşik karardaki koşullar) | 2 / 2 |
| `modeManagerUpdate()` çağrısı | 8 |

## Sınırlar

- Testler PC'de koştu, hedef işlemcide koşmadı.
- LLR'leri, kodu ve testleri aynı kişi (Claude) yazdı. DAL A'nın istediği bağımsızlık sağlanmadı.
