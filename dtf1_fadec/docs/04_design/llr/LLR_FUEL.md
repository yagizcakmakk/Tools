# DTF-1 EEC Uygulama Yazılımı: FUEL Modülü Alt Seviye Gereksinimleri (LLR)

| Doküman no | Sürüm | Tarih | DO-178C | Kontrol kategorisi |
|---|---|---|---|---|
| DTF1-LLR-FUEL | 1.0 | 2026-12-30 | 11.10 | CC1 |

| Hazırlayan | Bağımsız gözden geçirme | Onay |
|---|---|---|
| Claude (yapay zekâ) | Yapılmadı (açık) | Yapılmadı (açık) |

## 1. MODULE DESCRIPTION

Yakıt debisi komutu: çalıştırma tablosu, N1 kontrolü, N2, ITT ve yakıt/PS3 oranı sınırları, yedek kanalda komutun izlenmesi.

| Source files | Header files |
|---|---|
| `fuel_control.c` | `fuel_control.h` |

## 2. RELATED DOCUMENTS

### 2.1 INTERNAL DOCUMENTS

| IDENTIFICATION NO | TITLE | SOURCE |
|---|---|---|
| DTF1-SRD | Yazılım gereksinimleri (HLR) | `docs/03_requirements/SOFTWARE_REQUIREMENTS.md` |
| DTF1-SDD | Yazılım mimarisi | `docs/04_design/DESIGN_DESCRIPTION.md` |
| DTF1-STD-DES | Tasarım standardı | `docs/02_standards/DESIGN_STANDARD.md` |
| DTF1-STD-CODE | Kod standardı | `docs/02_standards/CODE_STANDARD.md` |

### 2.2 EXTERNAL DOCUMENTS

| IDENTIFICATION NO | TITLE | SOURCE | REV/DATE |
|---|---|---|---|
| DO-178C | Software Considerations in Airborne Systems and Equipment Certification | RTCA | 2011 |
| MISRA C:2012 | Guidelines for the use of the C language in critical systems | MISRA | 2013, AMD2 |

<!-- llrgen: begin -->

## 3. MODULE SPECIFIC TYPES

This section describes module specific types to be used for software coding process from low level requirements.

### loopGains\_t

- **Type Name:** `loopGains_t (struct)`
- **Type Description:** Gains of one control loop, per cycle of 10 ms
- **File:** `fuel_control.c`

**Data Members**

| Data Member Name | Data Member Type | Data Member Valid Range | Data Member Description |
|---|---|---|---|
| `integral` | `float32_t` | \> 0.0 | Fuel flow change per cycle and unit of control error |
| `proportional` | `float32_t` | \> 0.0 | Fuel flow change per unit of signal change |

### fuelState\_t

- **Type Name:** `fuelState_t (struct)`
- **Type Description:** Memory of the fuel control
- **File:** `fuel_control.h`

**Data Members**

| Data Member Name | Data Member Type | Data Member Valid Range | Data Member Description |
|---|---|---|---|
| `fuelFlow` | `float32_t` | 0.0 .. 600.0 | Command of the last cycle, kg/h |
| `n1` | `float32_t` | 0.0 .. 130.0 | N1 of the last cycle, % |
| `n2` | `float32_t` | 0.0 .. 130.0 | N2 of the last cycle, % |
| `itt` | `float32_t` | -60.0 .. 1200.0 | ITT of the last cycle, degC |

## 4. DATA DICTIONARY

This section describes global data dictionary and module function data dictionary.

### 4.1 GLOBAL DATA DICTIONARY

| Data Name | Data Type | Initial Value | Data Range | Description |
|---|---|---|---|---|
| `FUEL_LIGHT` | `define` | `(40.0F)` | Constant | Fuel flow until light-off, kg/h |
| `FUEL_MIN` | `define` | `(50.0F)` | Constant | Smallest fuel flow in MODE\_RUN, kg/h |
| `FUEL_MAX` | `define` | `(600.0F)` | Constant | Largest fuel flow, kg/h |
| `N1_IDLE` | `define` | `(28.0F)` | Constant | N1 demand without a valid thrust lever angle, % |
| `N1_ITT_LOST_MAX` | `define` | `(85.0F)` | Constant | Largest N1 demand without a valid ITT, % |
| `N2_LIMIT` | `define` | `(101.0F)` | Constant | Largest N2 in MODE\_RUN, % |
| `ITT_LIMIT` | `define` | `(860.0F)` | Constant | Largest ITT in MODE\_RUN, degC |
| `RATIO_MIN` | `define` | `(0.10F)` | Constant | Smallest ratio of fuel flow and PS3, kg/h per kPa |
| `DEMAND_POINTS` | `define` | `(5U)` | Constant | Points of the N1 demand table |
| `START_POINTS` | `define` | `(3U)` | Constant | Points of the start fuel table |
| `RATIO_POINTS` | `define` | `(4U)` | Constant | Points of the largest fuel/air ratio table |
| `n1Gains` | `static const loopGains_t` | `{ 0.25F, 18.0F }` | Defined in the type description | N1 control, kg/h per % |
| `n2Gains` | `static const loopGains_t` | `{ 0.50F, 20.0F }` | Defined in the type description | N2 limit, kg/h per % |
| `ittGains` | `static const loopGains_t` | `{ 0.03F, 0.8F }` | Defined in the type description | ITT limit, kg/h per degC |
| `demandTable` | `static const tablePoint_t[DEMAND_POINTS]` | `{ { 0.0F, 28.0F }, { 20.0F, 50.0F }, { 40.0F, 72.0F }, { 60.0F, 88.0F }, { 78.0F, 100.0F } }` | See COMMON LLR | N1 demand (%) over thrust lever angle (deg) |
| `startTable` | `static const tablePoint_t[START_POINTS]` | `{ { 20.0F, 45.0F }, { 40.0F, 65.0F }, { 58.0F, 95.0F } }` | See COMMON LLR | Fuel flow in MODE\_ACCEL (kg/h) over N2 (%) |
| `ratioTable` | `static const tablePoint_t[RATIO_POINTS]` | `{ { 50.0F, 0.34F }, { 70.0F, 0.40F }, { 90.0F, 0.40F }, { 100.0F, 0.36F } }` | See COMMON LLR | Largest ratio of fuel flow and PS3 (kg/h per kPa) over N2 (%) |

### 4.2 MODULE FUNCTIONS DATA DICTIONARY

#### calculateChange

- **Function Name:** `calculateChange`
- **Function Description:** Calculates the fuel flow change that one control loop asks for.
- **Linkage:** Internal

**Function Parameters**

| Parameter Name | Parameter Type | Direction | Parameter Valid Range | Parameter Description |
|---|---|---|---|---|
| `setpoint` | `float32_t` | in | Unit of the signal | set point or limit of the signal |
| `value` | `float32_t` | in | Unit of the signal | signal in this cycle |
| `lastValue` | `float32_t` | in | Unit of the signal | signal in the last cycle |
| `gains` | `const loopGains_t *` | in | Not NULL | gains of the loop |

- **Local Data:** None

- **Return Value Type:** `float32_t`
- **Return Value Description:** fuel flow change, kg/h

#### controlThrust

- **Function Name:** `controlThrust`
- **Function Description:** Calculates the fuel flow command in MODE\_RUN.
- **Linkage:** Internal

**Function Parameters**

| Parameter Name | Parameter Type | Direction | Parameter Valid Range | Parameter Description |
|---|---|---|---|---|
| `state` | `const fuelState_t *` | in | Not NULL | memory of the fuel control with the values of the last cycle |
| `signals` | `const sample_t[SIGNAL_COUNT]` | in | SIGNAL\_COUNT elements | selected signals |

**Local Data**

| Local Data Name | Local Data Type | Local Data Valid Range | Local Data Description |
|---|---|---|---|
| `n1` | `const float32_t` | 0.0 .. 130.0 | N1, % |
| `n2` | `const float32_t` | 0.0 .. 130.0 | N2, % |
| `itt` | `const float32_t` | -60.0 .. 1200.0 | ITT, degC |
| `ps3` | `const float32_t` | 10.0 .. 2500.0 | PS3, kPa |
| `demand` | `float32_t` | 28.0 .. 100.0 | N1 demand, % |
| `change` | `float32_t` | Any finite number | Fuel flow change, kg/h |
| `lower` | `float32_t` | 1.0 .. 250.0 | Smallest allowed fuel flow, kg/h |
| `upper` | `float32_t` | 0.0 .. 850.0 | Largest allowed fuel flow, kg/h |

- **Return Value Type:** `float32_t`
- **Return Value Description:** fuel flow command, kg/h

#### storeSignals

- **Function Name:** `storeSignals`
- **Function Description:** Stores the signals for the next cycle.
- **Linkage:** Internal

**Function Parameters**

| Parameter Name | Parameter Type | Direction | Parameter Valid Range | Parameter Description |
|---|---|---|---|---|
| `state` | `fuelState_t *` | in/out | Not NULL | memory of the fuel control |
| `signals` | `const sample_t[SIGNAL_COUNT]` | in | SIGNAL\_COUNT elements | selected signals |

- **Local Data:** None

- **Return Value:** None

#### fuelInit

- **Function Name:** `fuelInit`
- **Function Description:** Sets the fuel flow command to zero.
- **Linkage:** External

**Function Parameters**

| Parameter Name | Parameter Type | Direction | Parameter Valid Range | Parameter Description |
|---|---|---|---|---|
| `state` | `fuelState_t *` | out | Not NULL | memory of the fuel control |

- **Local Data:** None

- **Return Value:** None

#### fuelUpdate

- **Function Name:** `fuelUpdate`
- **Function Description:** Calculates the fuel flow command of one cycle.
- **Linkage:** External

**Function Parameters**

| Parameter Name | Parameter Type | Direction | Parameter Valid Range | Parameter Description |
|---|---|---|---|---|
| `state` | `fuelState_t *` | in/out | Not NULL | memory of the fuel control, holds the new command |
| `signals` | `const sample_t[SIGNAL_COUNT]` | in | SIGNAL\_COUNT elements | selected signals |
| `mode` | `engineMode_t` | in | MODE\_OFF .. MODE\_ABORT | current engine mode |

- **Local Data:** None

- **Return Value:** None

#### fuelTrack

- **Function Name:** `fuelTrack`
- **Function Description:** Takes over the fuel flow command of the channel in control.
- **Linkage:** External

**Function Parameters**

| Parameter Name | Parameter Type | Direction | Parameter Valid Range | Parameter Description |
|---|---|---|---|---|
| `state` | `fuelState_t *` | in/out | Not NULL | memory of the fuel control |
| `signals` | `const sample_t[SIGNAL_COUNT]` | in | SIGNAL\_COUNT elements | selected signals |
| `fuelFlow` | `float32_t` | in | Any value, also NaN | command of the other channel, kg/h |

- **Local Data:** None

- **Return Value:** None

<!-- llrgen: end -->

## 5. MODULE REQUIREMENTS

### LLR-FUEL-001

- **Requirement ID:** `LLR-FUEL-001`
- **Requirement Type:** Functional, Safety
- **Requirement Description:** `fuelInit`, `fuelFlow`, `n1`, `n2` ve `itt` değerlerini 0 yapar.
- **Applies To:** AS (DTF1-AS-0100)
- **Is Derived:** NO
- **Rationale / Justification:** –
- **Is Robustness:** NO
- **Trace Data:** HLR-GEN-002
- **Verification Method:** Test

### LLR-FUEL-002

- **Requirement ID:** `LLR-FUEL-002`
- **Requirement Type:** Functional, Safety
- **Requirement Description:** `fuelUpdate`, `mode` MODE_LIGHT, MODE_ACCEL ve MODE_RUN'dan biri değilse `fuelFlow` değerini 0 yapar. Tanımsız mod değerleri de buna girer.
- **Applies To:** AS (DTF1-AS-0100)
- **Is Derived:** NO
- **Rationale / Justification:** –
- **Is Robustness:** YES
- **Trace Data:** HLR-FUE-001
- **Verification Method:** Test

### LLR-FUEL-003

- **Requirement ID:** `LLR-FUEL-003`
- **Requirement Type:** Functional
- **Requirement Description:** MODE_LIGHT'ta `fuelFlow` 40,0 olur.
- **Applies To:** AS (DTF1-AS-0100)
- **Is Derived:** NO
- **Rationale / Justification:** –
- **Is Robustness:** NO
- **Trace Data:** HLR-FUE-002
- **Verification Method:** Test

### LLR-FUEL-004

- **Requirement ID:** `LLR-FUEL-004`
- **Requirement Type:** Functional
- **Requirement Description:** MODE_ACCEL'de `fuelFlow`, N2'ye göre `startTable` tablosundan hesaplanır (DTF1-SRD Tablo F-1).
- **Applies To:** AS (DTF1-AS-0100)
- **Is Derived:** NO
- **Rationale / Justification:** –
- **Is Robustness:** NO
- **Trace Data:** HLR-FUE-003
- **Verification Method:** Test

### LLR-FUEL-005

- **Requirement ID:** `LLR-FUEL-005`
- **Requirement Type:** Functional
- **Requirement Description:** MODE_RUN'da TLA geçerliyse N1 isteği `demandTable` tablosundan hesaplanır (DTF1-SRD Tablo F-2).
- **Applies To:** AS (DTF1-AS-0100)
- **Is Derived:** NO
- **Rationale / Justification:** –
- **Is Robustness:** NO
- **Trace Data:** HLR-FUE-004
- **Verification Method:** Test

### LLR-FUEL-006

- **Requirement ID:** `LLR-FUEL-006`
- **Requirement Type:** Functional, Safety
- **Requirement Description:** MODE_RUN'da TLA geçersizse N1 isteği 28,0 olur.
- **Applies To:** AS (DTF1-AS-0100)
- **Is Derived:** NO
- **Rationale / Justification:** –
- **Is Robustness:** YES
- **Trace Data:** HLR-FUE-015
- **Verification Method:** Test

### LLR-FUEL-007

- **Requirement ID:** `LLR-FUEL-007`
- **Requirement Type:** Functional, Safety
- **Requirement Description:** MODE_RUN'da ITT geçersizse N1 isteği en çok 85,0 olur.
- **Applies To:** AS (DTF1-AS-0100)
- **Is Derived:** NO
- **Rationale / Justification:** –
- **Is Robustness:** YES
- **Trace Data:** HLR-FUE-013
- **Verification Method:** Test

### LLR-FUEL-008

- **Requirement ID:** `LLR-FUEL-008`
- **Requirement Type:** Functional
- **Requirement Description:** Bir kontrol döngüsünün istediği yakıt değişimi şudur: `change = integral * (setpoint - value) - proportional * (value - lastValue)`. `lastValue` bir önceki çevrimin değeridir. Kazançlar: N1 0,25 ve 18,0; N2 0,50 ve 20,0; ITT 0,03 ve 0,8.
- **Applies To:** AS (DTF1-AS-0100)
- **Is Derived:** NO
- **Rationale / Justification:** Artımsal PI yapısı. Orantılı kısım hataya değil ölçülen değere uygulanır, bu yüzden kol hareketi yakıtta sıçrama yapmaz. Kazançlar prototipte bulundu.
- **Is Robustness:** NO
- **Trace Data:** HLR-FUE-005, HLR-FUE-006, HLR-FUE-007, HLR-FUE-008
- **Verification Method:** Test

### LLR-FUEL-009

- **Requirement ID:** `LLR-FUEL-009`
- **Requirement Type:** Functional, Safety
- **Requirement Description:** Uygulanan değişim şu döngülerin en küçüğüdür: N1 (ayar değeri N1 isteği), N2 (101,0) ve ITT geçerliyse ITT (860,0).
- **Applies To:** AS (DTF1-AS-0100)
- **Is Derived:** NO
- **Rationale / Justification:** Tek ortak integral vardır, o da yakıt komutunun kendisidir. Bu yüzden devrede olmayan döngüde hata birikmez.
- **Is Robustness:** NO
- **Trace Data:** HLR-FUE-007, HLR-FUE-008, HLR-FUE-012, HLR-FUE-013
- **Verification Method:** Test

### LLR-FUEL-010

- **Requirement ID:** `LLR-FUEL-010`
- **Requirement Type:** Functional, Safety
- **Requirement Description:** PS3 geçerliyse yeni yakıt komutu, önceki komut ile değişimin toplamının [0,10 * PS3, oran * PS3] aralığına sınırlanmış halidir. Oran, N2'ye göre `ratioTable` tablosundan hesaplanır (DTF1-SRD Tablo F-3).
- **Applies To:** AS (DTF1-AS-0100)
- **Is Derived:** NO
- **Rationale / Justification:** –
- **Is Robustness:** NO
- **Trace Data:** HLR-FUE-009, HLR-FUE-010, HLR-FUE-012
- **Verification Method:** Test

### LLR-FUEL-011

- **Requirement ID:** `LLR-FUEL-011`
- **Requirement Type:** Functional, Safety
- **Requirement Description:** PS3 geçersizse yeni yakıt komutu, önceki komut ile değişimin toplamının [50,0, önceki komut] aralığına sınırlanmış halidir.
- **Applies To:** AS (DTF1-AS-0100)
- **Is Derived:** NO
- **Rationale / Justification:** –
- **Is Robustness:** YES
- **Trace Data:** HLR-FUE-014
- **Verification Method:** Test

### LLR-FUEL-012

- **Requirement ID:** `LLR-FUEL-012`
- **Requirement Type:** Functional, Safety
- **Requirement Description:** LLR-FUEL-010 ya da 011'in sonucu son olarak [50,0, 600,0] aralığına sınırlanır.
- **Applies To:** AS (DTF1-AS-0100)
- **Is Derived:** NO
- **Rationale / Justification:** –
- **Is Robustness:** NO
- **Trace Data:** HLR-FUE-011
- **Verification Method:** Test

### LLR-FUEL-013

- **Requirement ID:** `LLR-FUEL-013`
- **Requirement Type:** Functional
- **Requirement Description:** `fuelUpdate` ve `fuelTrack`, çağrının sonunda o çevrimin N1, N2 ve ITT değerlerini `n1`, `n2` ve `itt` olarak saklar.
- **Applies To:** AS (DTF1-AS-0100)
- **Is Derived:** NO
- **Rationale / Justification:** Yedek kanal da saklar, böylece kontrolü devraldığı ilk çevrimde orantılı kısım sıçrama yapmaz.
- **Is Robustness:** NO
- **Trace Data:** HLR-FUE-005, HLR-CHN-010
- **Verification Method:** Test

### LLR-FUEL-014

- **Requirement ID:** `LLR-FUEL-014`
- **Requirement Type:** Functional, Safety
- **Requirement Description:** `fuelTrack`, `fuelFlow` durumunu verilen değerin [0, 600,0] aralığına sınırlanmış haline getirir.
- **Applies To:** AS (DTF1-AS-0100)
- **Is Derived:** NO
- **Rationale / Justification:** –
- **Is Robustness:** YES
- **Trace Data:** HLR-CHN-008
- **Verification Method:** Test
