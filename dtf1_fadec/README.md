# DTF-1: DO-178C Seviye A örnek projesi

Hayali bir iş jeti turbofanının (yaklaşık 10 kN itki) iki kanallı motor kontrol yazılımı. Plandan başarım özetine kadar DO-178C'nin istediği bütün veriler, kaynak kod, testler ve sonuçlar bu klasördedir.

> **Uçuş için kullanılamaz.** Bütün veriler bir yapay zekâ tarafından yazıldı. Bağımsız gözden geçirme, gerçek kartta test, araç nitelendirmesi, sistem güvenlik analizi ve otorite onayı yoktur. Yazılım yalnızca deniz seviyesi içindir; gerçek bir motor kontrolünde olup burada bulunmayan işlevler [sistem gereksinimleri bölüm 1.1](docs/03_requirements/SYSTEM_REQUIREMENTS.md)'dedir. Ne tamam, ne açık: [SAS bölüm 1](docs/08_certification/ACCOMPLISHMENT_SUMMARY.md).

## Nereden okumalı

| Sıra | Doküman | Neden |
|---|---|---|
| 1 | [SAS](docs/08_certification/ACCOMPLISHMENT_SUMMARY.md) | Bütün projenin özeti ve açık konular |
| 2 | [Sistem gereksinimleri](docs/03_requirements/SYSTEM_REQUIREMENTS.md) | Motor, arıza durumları, arayüz |
| 3 | [HLR'ler](docs/03_requirements/SOFTWARE_REQUIREMENTS.md) | Yazılımın ne yaptığı |
| 4 | [Tasarım](docs/04_design/DESIGN_DESCRIPTION.md), ardından [LLR'ler](docs/04_design/llr/) | Nasıl yaptığı ve bilinen sınırlar (bölüm 8.2) |
| 5 | [Kaynak kod](source/) | `eec_app.c` ile başlayın |
| 6 | [Doğrulama sonuçları](docs/05_verification/VERIFICATION_RESULTS.md), [iz matrisi](docs/05_verification/TRACE.md) | Neyin nasıl gösterildiği |
| 7 | [71 hedeflik uyum matrisi](docs/08_certification/COMPLIANCE_MATRIX.md) | Hedef hedef kanıt ve durum |

## Klasörler

| Klasör | İçerik |
|---|---|
| `docs/01_plans` | PSAC, SDP, SVP, SCMP, SQAP |
| `docs/02_standards` | Gereksinim, tasarım ve kod standardı |
| `docs/03_requirements` | 23 sistem gereksinimi, 17 varsayım, 75 HLR |
| `docs/04_design` | Mimari (SDD) ve 82 LLR |
| `docs/05_verification` | Test durumları (SVCP), gözden geçirme kayıtları, sonuçlar (SVR), iz matrisi |
| `docs/06_configuration` | Konfigürasyon dizini (SCI), ortam (SECI), problem raporları, kayıtlar (SCMR) |
| `docs/07_quality` | Kalite güvence kayıtları (SQAR) |
| `docs/08_certification` | Başarım özeti (SAS), uyum matrisi, araç yeterliliği |
| `docs/research` | Araştırma raporu: yönetmelikler, gerçek FADEC'ler, kazalar ve bunlardan çıkan kararlar |
| `source` | Uçuş kodu: 7 modül, 856 satır |
| `test` | 184 test durumu, motor modeli, analiz programları |
| `tools` | Yapım, doğrulama, iz ve sürüm betikleri |
| `reports` | Betiklerin yazdığı sonuçlar |
| `delivery` | Teslim edilen kitaplık |

## Çalıştırma

Ubuntu 24.04 gerekir, Windows'ta WSL yeterlidir. Kurulacak paketler [SECI bölüm 7](docs/06_configuration/ENVIRONMENT.md)'dedir.

```sh
python3 tools/verify.py            # yapım ve bütün doğrulama, yaklaşık 1 dakika
python3 tools/verify.py --faults   # ayrıca 664 hata eklenir, yaklaşık 2 dakika daha
python3 tools/verify.py tests      # tek bir adım
```

`static` adımı MISRA aracını Git deposunun geçmişinden alır, `release` adımı dosya listesini Git'ten okur. ZIP'ten açılan kopyada bu iki adım "FAILED" verir, diğerleri çalışır. Araç sürümleri SECI'dekilerden farklıysa `environment` adımı farkı bildirir.
