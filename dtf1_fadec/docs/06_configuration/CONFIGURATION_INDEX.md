# DTF-1 EEC Uygulama Yazılımı: Yazılım Konfigürasyon Dizini (SCI)

| Doküman no | Sürüm | Tarih | DO-178C | Kontrol kategorisi |
|---|---|---|---|---|
| DTF1-SCI | 1.4 | 2026-12-30 | 11.16 | CC1 |

| Hazırlayan | Bağımsız gözden geçirme | Onay |
|---|---|---|
| Claude (yapay zekâ) | Yapılmadı (açık) | Yapılmadı (açık) |

## 1. Ürün

| Öge | Değer |
|---|---|
| Ad | DTF-1 EEC Uygulama Yazılımı (AS) |
| Parça numarası | DTF1-AS-0102 |
| Sürüm | 1.2.0 |
| Yazılım seviyesi | A |
| Taban çizgisi | BL-1.4, işleme özeti DTF1-SCMR'de |
| Önceden geliştirilmiş yazılım, COTS | Yok |
| Parametre verisi (PDI) | Yok |
| Etkisizleştirilmiş kod | Yok |

## 2. Konfigürasyon ögeleri

Tabloları `tools/release.py` yazar. Bütün dosyaların SHA-256 değeri `docs/06_configuration/SHA256SUMS` dosyasındadır; DTF1-SCMR taban çizgisinden sonra da büyüdüğü için orada değildir.

<!-- release: begin -->

### 2.1 Teslim edilen nesne kodu

| Dosya | Boy (bayt) | SHA-256 |
|---|---|---|
| `delivery/libdtf1_as.a` | 11666 | `98f75aa745d79c59902aeff7b5445dede73ea0eee7e725ca66196c11046d1e54` |

### 2.2 Kaynak kod

| Dosya | SHA-256 |
|---|---|
| `source/channel_control.c` | `4991c58e1512dc98ab402d0e9da2f428697caf2384d33c3cd5407e0015ad5784` |
| `source/channel_control.h` | `ca11443363c13611dfcc7587e9a0f3e98f49f6308b7c0d3d9e5c0da4c4e15426` |
| `source/eec_app.c` | `93efe1d90a50d09d463bfc5abb8bdc0bf827ede2ab47bc7075c47377f86e6016` |
| `source/eec_app.h` | `3ec79a3898e68f759c48543c541f02b50b9472005ddaca87542f59496cc166cd` |
| `source/eec_types.h` | `94241b4448e56758e320bb7098249bfe414931e0cc49b4a9373dcd3e1e0c7610` |
| `source/eec_util.c` | `1499dbccb7f761a0d2489292b60e6d0b44767fca3e66072337d9e27dd82560ed` |
| `source/eec_util.h` | `85b880a2272d89319b563cc264c17e62da33a2d660c9945ccf3f2a5755fcc5bb` |
| `source/engine_mode.c` | `dc128ab4ef617a1d550f9f3432e42d9967ea9af3677957088be5fdc8ec1b4e0b` |
| `source/engine_mode.h` | `d73c30186499abe7ef5050777be68a02b8ef8cb1b68f170d8288c66e522e341c` |
| `source/fuel_control.c` | `042132c7c9c95d4e85393bd3e9cd6af37be8c1f29367f9528732442411d888f2` |
| `source/fuel_control.h` | `a8b91f3e12131374cd61e32ad2c66f12e1f4dcb283ee0b680b123c4d19fa83b7` |
| `source/overspeed.c` | `7749e76a91cf406277f310c36e756fb25e0ae3545d5ad02b301236f6b6d96668` |
| `source/overspeed.h` | `2b48021e06e9900f764cbbc40ae70fe71fdace119501a4b26c83450d741ba4d0` |
| `source/signal_select.c` | `6b5185264dbaa06cbb58119fab073c65dd9986bdbf8aa54b8dc16050490d2638` |
| `source/signal_select.h` | `2836a263b5e6fd67de8034b6d6878025eae2da1ce66b6c28af803fedc7a70f9b` |

### 2.3 Dokümanlar

| Doküman | Sürüm | DO-178C | Kategori | Dosya |
|---|---|---|---|---|
| DTF1-PSAC | 1.2 | 11.1 | CC1 | `docs/01_plans/PSAC.md` |
| DTF1-SCMP | 1.1 | 11.4 | CC1 | `docs/01_plans/SCMP.md` |
| DTF1-SDP | 1.0 | 11.2 | CC1 | `docs/01_plans/SDP.md` |
| DTF1-SQAP | 1.0 | 11.5 | CC1 | `docs/01_plans/SQAP.md` |
| DTF1-SVP | 1.3 | 11.3 | CC1 | `docs/01_plans/SVP.md` |
| DTF1-STD-CODE | 1.0 | 11.8 | CC1 | `docs/02_standards/CODE_STANDARD.md` |
| DTF1-STD-DES | 1.0 | 11.7 | CC1 | `docs/02_standards/DESIGN_STANDARD.md` |
| DTF1-STD-REQ | 1.0 | 11.6 | CC1 | `docs/02_standards/REQUIREMENTS_STANDARD.md` |
| DTF1-SRD | 1.2 | 11.9 | CC1 | `docs/03_requirements/SOFTWARE_REQUIREMENTS.md` |
| DTF1-SYS | 1.3 | 2.2.1, 11.9 girdisi | CC1 | `docs/03_requirements/SYSTEM_REQUIREMENTS.md` |
| DTF1-SDD | 1.2 | 11.10 | CC1 | `docs/04_design/DESIGN_DESCRIPTION.md` |
| DTF1-LLR-APP | 1.2 | 11.10 | CC1 | `docs/04_design/llr/LLR_APP.md` |
| DTF1-LLR-CHANNEL | 1.2 | 11.10 | CC1 | `docs/04_design/llr/LLR_CHANNEL.md` |
| DTF1-LLR-COMMON | 1.2 | 11.10 | CC1 | `docs/04_design/llr/LLR_COMMON.md` |
| DTF1-LLR-FUEL | 1.2 | 11.10 | CC1 | `docs/04_design/llr/LLR_FUEL.md` |
| DTF1-LLR-MODE | 1.2 | 11.10 | CC1 | `docs/04_design/llr/LLR_MODE.md` |
| DTF1-LLR-OVERSPEED | 1.2 | 11.10 | CC1 | `docs/04_design/llr/LLR_OVERSPEED.md` |
| DTF1-LLR-SIGNAL | 1.2 | 11.10 | CC1 | `docs/04_design/llr/LLR_SIGNAL.md` |
| DTF1-REV | 1.3 | 11.14 | CC2 | `docs/05_verification/REVIEW_RECORDS.md` |
| DTF1-SVCP | 1.3 | 11.13 | CC1 | `docs/05_verification/TEST_CASES.md` |
| DTF1-TRACE | 1.2 | 11.21 | CC1 | `docs/05_verification/TRACE.md` |
| DTF1-SVR | 1.3 | 11.14 | CC2 | `docs/05_verification/VERIFICATION_RESULTS.md` |
| DTF1-SCI | 1.3 | 11.16 | CC1 | `docs/06_configuration/CONFIGURATION_INDEX.md` |
| DTF1-SECI | 1.0 | 11.15 | CC1 | `docs/06_configuration/ENVIRONMENT.md` |
| DTF1-PR | 1.3 | 11.17 | CC2 | `docs/06_configuration/PROBLEM_REPORTS.md` |
| DTF1-SQAR | 1.3 | 11.19 | CC2 | `docs/07_quality/QUALITY_RECORDS.md` |
| DTF1-SAS | 1.3 | 11.20 | CC1 | `docs/08_certification/ACCOMPLISHMENT_SUMMARY.md` |
| DTF1-CM | 1.2 | 9.3, Ek A | CC2 | `docs/08_certification/COMPLIANCE_MATRIX.md` |
| DTF1-TQ | 1.2 | 12.2 | CC2 | `docs/08_certification/TOOL_QUALIFICATION.md` |
| DTF1-RES | 1.2 | – | CC2 | `docs/research/RESEARCH_REPORT.md` |
| DTF1-SCMR | 1.3 | 11.18 | CC2 | `docs/06_configuration/CM_RECORDS.md` |

### 2.4 Diğer ögeler

| Klasör | Dosya sayısı | İçerik |
|---|---|---|
| `test/` | 18 | Test prosedürleri, motor modeli, analiz programları, hedef başlangıç kodu (11.13) |
| `tools/` | 11 | Yapım ve doğrulama betikleri, kabul edilen bulgu ve hata listeleri (11.13) |
| `reports/` | 19 | Doğrulama adımlarının çıktıları (11.14) |

<!-- release: end -->

## 3. Yapım yönergesi

Ortam DTF1-SECI'dedir. Depo klasöründe:

```sh
cd dtf1_fadec
python3 tools/verify.py target      # derler, iki kez derleyip karşılaştırır
sha256sum build/target/libdtf1_as.a # bölüm 2.1'deki değer çıkmalıdır
```

Betiğin yaptığı iş, her kaynak dosya için şu komuttur; sonra nesne dosyaları ad sırasıyla `arm-none-eabi-ar rcsD` ile kitaplığa konur:

```sh
arm-none-eabi-gcc -std=c99 -mcpu=cortex-m7 -mfpu=fpv5-sp-d16 -mfloat-abi=hard -mthumb -O1 \
  -ffp-contract=off -fno-builtin -fno-tree-loop-distribute-patterns \
  -fno-if-conversion -fno-if-conversion2 -fno-ssa-phiopt -c source/<dosya>.c -o <dosya>.o
```

Uyarı seçenekleri nesne kodunu değiştirmez, listesi `tools/verify.py` içindedir.

## 4. Bütünlük denetimi

| Denetim | Komut |
|---|---|
| Bütün dosyalar | `sha256sum -c docs/06_configuration/SHA256SUMS` |
| Dizin, teslim klasörü ve yapım birbirini tutuyor | `python3 tools/release.py --check` |
| Yüklenen nesne kodu | Yükleyici, kitaplığın girdiği yükleme dosyasının özetini denetler (DTF1-SCMP bölüm 9) |

## 5. Arşiv ve sürüm ortamı

Arşiv, projenin Git deposudur (`claude/project-thread-u07xfb` dalı, `dtf1_fadec/` klasörü). İkinci kopya yoktur (PR-022). Teslim ortamı aynı depodaki `delivery/` klasörüdür.

## 6. Teslimde açık olan problem raporları

PR-018, PR-019, PR-020, PR-021, PR-022. Hepsi *Process* sınıfındadır; etkileri DTF1-SAS'tadır.
