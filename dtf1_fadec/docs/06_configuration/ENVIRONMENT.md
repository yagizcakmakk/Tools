# DTF-1 EEC Uygulama Yazılımı: Yazılım Yaşam Döngüsü Ortamı Konfigürasyon Dizini (SECI)

| Doküman no | Sürüm | Tarih | DO-178C | Kontrol kategorisi |
|---|---|---|---|---|
| DTF1-SECI | 1.0 | 2026-12-30 | 11.15 | CC1 |

| Hazırlayan | Bağımsız gözden geçirme | Onay |
|---|---|---|
| Claude (yapay zekâ) | Yapılmadı (açık) | Yapılmadı (açık) |

## 1. Amaç

Bu dizin, teslim edilen nesne kodunu üretmek ve doğrulamak için kullanılan ortamı tanımlar. Aynı ortam kurulduğunda aynı nesne kodu çıkar; SHA-256 özeti DTF1-SCI'dedir.

## 2. Bilgisayar

| Öge | Değer |
|---|---|
| İşlemci mimarisi | x86-64 |
| İşletim sistemi | Ubuntu 24.04 LTS (bulutta çalışan kapsayıcı) |
| Hedef donanım | Yok. EEC kartı bu projede kullanılmadı (PR-019) |

## 3. Geliştirme ve yapım araçları

Sürümler paket yöneticisinden okunur. `tools/verify.py environment` kurulu sürümleri bu tablolarla karşılaştırır, fark varsa hata verir.

| Paket | Sürüm | Kullanım |
|---|---|---|
| `gcc-arm-none-eabi` | `15:13.2.rel1-2` | Teslim edilen nesne kodunun derleyicisi (GCC 13.2.1) |
| `binutils-arm-none-eabi` | `2.42-1ubuntu1+23` | Assembler, `ar`, `objdump`, `size`, `nm`; testler için bağlayıcı |
| `git` | `1:2.43.0-1ubuntu7.5` | Konfigürasyon yönetimi |
| `python3` | `3.13.18` | `tools/` altındaki betikler |

Teslim edilen kitaplık standart C kitaplığından hiçbir şey kullanmaz.

Betikler aynı deponun iki aracını da çağırır:

| Araç | Sürüm | Kullanım |
|---|---|---|
| `tools/llrgen.py` | `f105179` işlemesindeki dosyanın kopyası | LLR dokümanlarının veri sözlüğü |
| misracheck | `7703e5a` işlemesinden `git archive` ile alınır | MISRA C:2012 taraması |

## 4. Doğrulama araçları

| Paket | Sürüm | Kullanım |
|---|---|---|
| `gcc-13` | `13.3.0-6ubuntu2~24.04.2` | Bilgisayarda test, bellek denetimi, `-fanalyzer` |
| `clang-18` | `1:18.1.3-1ubuntu1` | Bilgisayarda test, statik analiz, kapsama |
| `llvm-18` | `1:18.1.3-1ubuntu1` | `llvm-cov`, `llvm-profdata` |
| `gcc-14` | `14.2.0-4ubuntu2~24.04.2` | İkinci kapsama ölçümü (`gcov-14`) |
| `cppcheck` | `2.13.0-2ubuntu3` | MISRA C:2012 taraması |
| `qemu-system-arm` | `1:8.2.2+ds-0ubuntu1.20` | Teslim edilen kitaplığı Cortex-M7 komut kümesinde çalıştırma |
| `libnewlib-arm-none-eabi` | `4.4.0.20231231-2` | Hedefteki test programının `printf` ve matematik kitaplığı, teslim edilmez |
| `gcc-13-arm-linux-gnueabihf` | `13.3.0-6ubuntu2~24.04.2cross1` | Aynı derleyici serisinin düzeltilmiş hali; yalnızca nesne kodunu karşılaştırmak için, teslimde kullanılmaz |

## 5. Test ortamı

| Ortam | İçerik | Çalıştırdığı kod |
|---|---|---|
| Bilgisayar, gcc | `-O1`, adres ve tanımsız davranış denetimi açık | Aynı kaynaktan derlenmiş test programı |
| Bilgisayar, clang | `-O2` | Aynı kaynaktan derlenmiş test programı |
| Bilgisayar, kapsama | clang ve gcc 14, `-O0` | Ölçüm eklenmiş kaynak |
| QEMU | Makine `mps2-an500`, semihosting | **Teslim edilen kitaplığın kendisi** |

Derleme seçenekleri `tools/verify.py` dosyasındadır, teslimde kullanılanlar DTF1-SDP bölüm 5'te gerekçesiyle yazılıdır.

## 6. Nitelendirilmiş araçlar

Yoktur. Gereken seviyeler DTF1-TQ'dadır (PR-020).

## 7. Ortamı kurma

```sh
sudo apt-get install gcc-arm-none-eabi libnewlib-arm-none-eabi gcc-13-arm-linux-gnueabihf gcc-14 clang-18 llvm-18 cppcheck qemu-system-arm git
python3 tools/verify.py environment
```

Araç paketleri bu projede arşivlenmedi (PR-022). Dağıtımın deposu bir paketi yenilerse `environment` adımı farkı gösterir; o durumda DTF1-SCMP bölüm 10 uygulanır.
