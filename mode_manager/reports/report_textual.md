# Test koşum raporu: textual LLR'ler

**Sonuç: 12 / 12 test geçti.**

| | |
|---|---|
| Test edilen yazılım | `mode_manager.c`, commit `5c04d69`, SHA-256 `9c78bc19fda5fb6d…` |
| Test seti | `test_textual.c` |
| Koşum | 29.12.2026 18:54 (Türkiye saati), 0.11 saniye |
| Ortam | PC, Linux x86_64. Testler: gcc (Ubuntu 13.3.0-6ubuntu2~24.04.2) 13.3.0. Kapsam: Ubuntu clang version 18.1.3 (1ubuntu1) |
| Koşan | Claude, `test/run_tests.py` ile |

## Sonuçlar

Mod, her çağrıdan sonra okunup beklenenle karşılaştırıldı. Sayılar çağrı numarasıdır: 0, `modeManagerInit()` sonrasıdır; 500, 5,00 saniyedir.

| Test | LLR | Amaç | Girdiler (çağrı no: değerler) | Beklenen | Gerçekleşen | Sonuç |
|---|---|---|---|---|---|---|
| TC-MODE_TXT-001 | 001, 008 | Açılış modu | Init | Operational 0 | Operational 0 | Geçti |
| TC-MODE_TXT-002 | 003, 008 | Pencerenin ilk çağrısında geçiş | Init; 1: mesaj var, pin ON | Operational 0, Maintenance 1 | Operational 0, Maintenance 1 | Geçti |
| TC-MODE_TXT-003 | 002, 003 | Pencerenin son çağrısında geçiş (5,00 s) | Init; 1-499: mesaj yok, pin ON; 500: mesaj var, pin ON | Operational 0-499, Maintenance 500 | Operational 0-499, Maintenance 500 | Geçti |
| TC-MODE_TXT-004 | 002, 005 | Pencereden sonraki ilk çağrıda ret (5,01 s) | Init; 1-500: mesaj yok, pin ON; 501: mesaj var, pin ON | Operational 0-501 | Operational 0-501 | Geçti |
| TC-MODE_TXT-005 | 004 | Mesaj var, pin OFF | Init; 1-500: mesaj var, pin OFF | Operational 0-500 | Operational 0-500 | Geçti |
| TC-MODE_TXT-006 | 004 | Mesaj yok, pin ON | Init; 1-500: mesaj yok, pin ON | Operational 0-500 | Operational 0-500 | Geçti |
| TC-MODE_TXT-007 | 004 | Mesaj yok, pin OFF | Init; 1-500: mesaj yok, pin OFF | Operational 0-500 | Operational 0-500 | Geçti |
| TC-MODE_TXT-008 | 006 | Pin, mesajdan sonra ON oluyor | Init; 1-99: mesaj yok, pin OFF; 100: mesaj var, pin OFF; 101-500: mesaj yok, pin ON | Operational 0-500 | Operational 0-500 | Geçti |
| TC-MODE_TXT-009 | 003, 006 | Pin OFF iken gelen mesaj, pin ON iken tekrarlanıyor | Init; 1-99: mesaj yok, pin OFF; 100: mesaj var, pin OFF; 101-199: mesaj yok, pin ON; 200: mesaj var, pin ON | Operational 0-199, Maintenance 200 | Operational 0-199, Maintenance 200 | Geçti |
| TC-MODE_TXT-010 | 007 | Maintenance modda kalma | Init; 1: mesaj var, pin ON; 2-101: mesaj yok, pin OFF; 102-201: mesaj yok, pin ON; 202-301: mesaj var, pin OFF; 302-500: mesaj var, pin ON; 501-600: mesaj yok, pin OFF; 601-700: mesaj yok, pin ON; 701-800: mesaj var, pin OFF; 801-900: mesaj var, pin ON | Operational 0, Maintenance 1-900 | Operational 0, Maintenance 1-900 | Geçti |
| TC-MODE_TXT-011 | 005 | Pencere kapandıktan sonra 24 saat mesaj var, pin ON | Init; 1-500: mesaj yok, pin ON; 501-8640500: mesaj var, pin ON | Operational 0-8640500 | Operational 0-8640500 | Geçti |
| TC-MODE_TXT-012 | 001, 002 | Maintenance moddayken yeniden açılış | Init; 1: mesaj var, pin ON; Init; 1-499: mesaj yok, pin ON; 500: mesaj var, pin ON | Operational 0, Maintenance 1, Operational 0-499, Maintenance 500 | Operational 0, Maintenance 1, Operational 0-499, Maintenance 500 | Geçti |

## Kapsam

| Ölçü (`mode_manager.c`) | Kapsanan |
|---|---|
| LLR | 8 / 8 |
| Satır | 17 / 17 |
| Dal (karar sonuçları) | 6 / 6 |
| MC/DC (birleşik karardaki koşullar) | 2 / 2 |
| `modeManagerUpdate()` çağrısı | 8.645.103 |

## Sınırlar

- Testler PC'de koştu, hedef işlemcide koşmadı.
- LLR'leri, kodu ve testleri aynı kişi (Claude) yazdı. DAL A'nın istediği bağımsızlık sağlanmadı.
