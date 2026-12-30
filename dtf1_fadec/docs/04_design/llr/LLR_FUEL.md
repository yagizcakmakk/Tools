# DTF-1 EEC Uygulama Yazılımı: FUEL Modülü Alt Seviye Gereksinimleri (LLR)

| Doküman no | Sürüm | Tarih | DO-178C | Kontrol kategorisi |
|---|---|---|---|---|
| DTF1-LLR-FUEL | 1.3 | 2026-12-30 | 11.10 | CC1 |

| Hazırlayan | Bağımsız gözden geçirme | Onay |
|---|---|---|
| Claude (yapay zekâ) | Yapılmadı (açık) | Yapılmadı (açık) |

## 1. MODULE DESCRIPTION

Yakıt debisi komutu: çalıştırma tablosu, N1 kontrolü, N2, ITT ve yakıt/PS3 oranı sınırları, rölanti tabanı, yedek kanalda komutun izlenmesi.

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
| `N2_LIMIT` | `define` | `(100.8F)` | Constant | N2 that the control holds at the limit, %. The engine limit is 101 % |
| `ITT_LIMIT` | `define` | `(858.0F)` | Constant | ITT that the control holds at the limit, degC. The engine limit is 860 degC |
| `N1_FLOOR` | `define` | `(25.0F)` | Constant | N1 that demand and limits must not go below, % |
| `N2_FLOOR` | `define` | `(56.0F)` | Constant | N2 that demand and limits must not go below, % |
| `RATIO_MIN` | `define` | `(0.10F)` | Constant | Smallest ratio of fuel flow and PS3, kg/h per kPa |
| `N1_GAIN` | `define` | `(0.25F)` | Constant | Fuel flow step per cycle for 1 % N1 error, kg/h |
| `N2_GAIN` | `define` | `(1.0F)` | Constant | Fuel flow step per cycle for 1 % N2 error, kg/h |
| `ITT_GAIN` | `define` | `(0.08F)` | Constant | Fuel flow step per cycle for 1 degC ITT error, kg/h |
| `STEP_PS3_LOST` | `define` | `(1.0F)` | Constant | Largest fuel flow step per cycle without a valid PS3, kg/h |
| `N1_DAMPING` | `define` | `(16.0F)` | Constant | Fuel flow reduction for 1 % rise of N1, kg/h |
| `N2_DAMPING` | `define` | `(10.0F)` | Constant | Fuel flow reduction for 1 % rise of N2, kg/h |
| `DEMAND_POINTS` | `define` | `(5U)` | Constant | Points of the N1 demand table |
| `START_POINTS` | `define` | `(3U)` | Constant | Points of the start fuel table |
| `RATIO_POINTS` | `define` | `(4U)` | Constant | Points of the largest fuel/air ratio table |
| `demandTable` | `static const tablePoint_t[DEMAND_POINTS]` | `{ { 0.0F, 28.0F }, { 20.0F, 50.0F }, { 40.0F, 72.0F }, { 60.0F, 88.0F }, { 78.0F, 100.0F } }` | See COMMON LLR | N1 demand (%) over thrust lever angle (deg) |
| `startTable` | `static const tablePoint_t[START_POINTS]` | `{ { 20.0F, 45.0F }, { 40.0F, 65.0F }, { 58.0F, 95.0F } }` | See COMMON LLR | Fuel flow in MODE\_ACCEL (kg/h) over N2 (%) |
| `ratioTable` | `static const tablePoint_t[RATIO_POINTS]` | `{ { 50.0F, 0.34F }, { 70.0F, 0.40F }, { 90.0F, 0.40F }, { 100.0F, 0.36F } }` | See COMMON LLR | Largest ratio of fuel flow and PS3 (kg/h per kPa) over N2 (%) |

### 4.2 MODULE FUNCTIONS DATA DICTIONARY

#### calculateDemand

- **Function Name:** `calculateDemand`
- **Function Description:** Calculates the N1 demand.
- **Linkage:** Internal

**Function Parameters**

| Parameter Name | Parameter Type | Direction | Parameter Valid Range | Parameter Description |
|---|---|---|---|---|
| `signals` | `const sample_t[SIGNAL_COUNT]` | in | SIGNAL\_COUNT elements | selected signals |

**Local Data**

| Local Data Name | Local Data Type | Local Data Valid Range | Local Data Description |
|---|---|---|---|
| `demand` | `float32_t` | 28.0 .. 100.0 | N1 demand, % |

- **Return Value Type:** `float32_t`
- **Return Value Description:** N1 demand, %

#### calculateStep

- **Function Name:** `calculateStep`
- **Function Description:** Calculates the fuel flow step that demand, limits and idle floor ask for. Only the errors are compared. The damping is added later, otherwise the sensor noise would lower the thrust.
- **Linkage:** Internal

**Function Parameters**

| Parameter Name | Parameter Type | Direction | Parameter Valid Range | Parameter Description |
|---|---|---|---|---|
| `signals` | `const sample_t[SIGNAL_COUNT]` | in | SIGNAL\_COUNT elements | selected signals |

**Local Data**

| Local Data Name | Local Data Type | Local Data Valid Range | Local Data Description |
|---|---|---|---|
| `n1` | `const float32_t` | 0.0 .. 130.0 | N1, % |
| `n2` | `const float32_t` | 0.0 .. 130.0 | N2, % |
| `step` | `float32_t` | -29.2 .. 56.0 | Fuel flow step, kg/h |

- **Return Value Type:** `float32_t`
- **Return Value Description:** fuel flow step of this cycle, kg/h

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
| `ps3` | `const float32_t` | 0.0 .. 2500.0 | PS3, kPa |
| `step` | `const float32_t` | -29.2 .. 56.0 | Fuel flow step, kg/h |
| `fuelFlow` | `float32_t` | -3410.0 .. 4040.0 | Fuel flow command, kg/h |

- **Return Value Type:** `float32_t`
- **Return Value Description:** fuel flow command, kg/h

#### storeSpeeds

- **Function Name:** `storeSpeeds`
- **Function Description:** Stores the speeds for the next cycle.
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
- **Requirement Description:** `fuelInit`, `fuelFlow`, `n1` ve `n2` değerlerini 0 yapar.
- **Applies To:** AS (DTF1-AS-0103)
- **Is Derived:** NO
- **Rationale / Justification:** –
- **Is Robustness:** NO
- **Trace Data:** HLR-GEN-002
- **Verification Method:** Test

### LLR-FUEL-002

- **Requirement ID:** `LLR-FUEL-002`
- **Requirement Type:** Functional, Safety
- **Requirement Description:** `fuelUpdate`, `mode` MODE_LIGHT, MODE_ACCEL ve MODE_RUN'dan biri değilse `fuelFlow` değerini 0 yapar. Tanımsız mod değerleri de buna girer.
- **Applies To:** AS (DTF1-AS-0103)
- **Is Derived:** NO
- **Rationale / Justification:** –
- **Is Robustness:** YES
- **Trace Data:** HLR-FUE-001
- **Verification Method:** Test

### LLR-FUEL-003

- **Requirement ID:** `LLR-FUEL-003`
- **Requirement Type:** Functional
- **Requirement Description:** MODE_LIGHT'ta `fuelFlow` 40,0 olur.
- **Applies To:** AS (DTF1-AS-0103)
- **Is Derived:** NO
- **Rationale / Justification:** –
- **Is Robustness:** NO
- **Trace Data:** HLR-FUE-002
- **Verification Method:** Test

### LLR-FUEL-004

- **Requirement ID:** `LLR-FUEL-004`
- **Requirement Type:** Functional
- **Requirement Description:** MODE_ACCEL'de `fuelFlow`, N2'ye göre `startTable` tablosundan hesaplanır (DTF1-SRD Tablo F-1).
- **Applies To:** AS (DTF1-AS-0103)
- **Is Derived:** NO
- **Rationale / Justification:** –
- **Is Robustness:** NO
- **Trace Data:** HLR-FUE-003
- **Verification Method:** Test

### LLR-FUEL-005

- **Requirement ID:** `LLR-FUEL-005`
- **Requirement Type:** Functional
- **Requirement Description:** MODE_RUN'da TLA geçerliyse N1 isteği `demandTable` tablosundan hesaplanır (DTF1-SRD Tablo F-2).
- **Applies To:** AS (DTF1-AS-0103)
- **Is Derived:** NO
- **Rationale / Justification:** –
- **Is Robustness:** NO
- **Trace Data:** HLR-FUE-004
- **Verification Method:** Test

### LLR-FUEL-006

- **Requirement ID:** `LLR-FUEL-006`
- **Requirement Type:** Functional, Safety
- **Requirement Description:** MODE_RUN'da TLA geçersizse N1 isteği 28,0 olur.
- **Applies To:** AS (DTF1-AS-0103)
- **Is Derived:** NO
- **Rationale / Justification:** –
- **Is Robustness:** YES
- **Trace Data:** HLR-FUE-015
- **Verification Method:** Test

### LLR-FUEL-007

- **Requirement ID:** `LLR-FUEL-007`
- **Requirement Type:** Functional, Safety
- **Requirement Description:** MODE_RUN'da ITT geçersizse N1 isteği en çok 85,0 olur.
- **Applies To:** AS (DTF1-AS-0103)
- **Is Derived:** NO
- **Rationale / Justification:** –
- **Is Robustness:** YES
- **Trace Data:** HLR-FUE-013
- **Verification Method:** Test

### LLR-FUEL-008

- **Requirement ID:** `LLR-FUEL-008`
- **Requirement Type:** Functional, Safety
- **Requirement Description:** MODE_RUN'da yakıt adımı şu değerlerin en küçüğüdür: `0,25 * (N1 isteği - N1)`, `1,0 * (100,8 - N2)` ve ITT geçerliyse `0,08 * (858,0 - ITT)`.
- **Applies To:** AS (DTF1-AS-0103)
- **Is Derived:** NO
- **Rationale / Justification:** 100,8 ve 858,0, motorun kararlı sınırlarının (101 ve 860) gürültü ve kontrol hatası kadar altındadır. Yalnızca hatalar karşılaştırılır. Sönüm terimi (LLR-FUEL-009) karşılaştırmaya girseydi, algılayıcı gürültüsü en küçük değerin seçilmesiyle birlikte itkiyi sürekli azaltırdı.
- **Is Robustness:** NO
- **Trace Data:** HLR-FUE-005, HLR-FUE-006, HLR-FUE-007, HLR-FUE-008, HLR-FUE-012, HLR-FUE-013, HLR-FUE-018
- **Verification Method:** Test

### LLR-FUEL-009

- **Requirement ID:** `LLR-FUEL-009`
- **Requirement Type:** Functional
- **Requirement Description:** MODE_RUN'da yeni yakıt komutu şudur: `önceki komut + adım - 16,0 * (N1 - n1) - 10,0 * (N2 - n2)`. `n1` ve `n2` bir önceki çevrimin değerleridir. Adım LLR-FUEL-008, 015 ve 011 ile bu sırayla bulunur.
- **Applies To:** AS (DTF1-AS-0103)
- **Is Derived:** NO
- **Rationale / Justification:** Artımsal PI yapısı. Tek ortak integral vardır, o da yakıt komutunun kendisidir; devrede olmayan bir hedefte hata birikmez. Sönüm hataya değil ölçülen hıza uygulanır, bu yüzden kol hareketi yakıtta sıçrama yapmaz. Kazançlar prototipte, motorun tepkisi %70 – %140 arasında ve valf gecikmesi iki katına çıkarılarak seçildi.
- **Is Robustness:** NO
- **Trace Data:** HLR-FUE-005, HLR-FUE-006, HLR-FUE-007, HLR-FUE-008, HLR-FUE-012, HLR-FUE-018
- **Verification Method:** Test

### LLR-FUEL-010

- **Requirement ID:** `LLR-FUEL-010`
- **Requirement Type:** Functional, Safety
- **Requirement Description:** PS3 geçerliyse LLR-FUEL-009'un sonucu `[0,10 * PS3, oran * PS3]` aralığına sınırlanır. Oran, N2'ye göre `ratioTable` tablosundan hesaplanır (DTF1-SRD Tablo F-3).
- **Applies To:** AS (DTF1-AS-0103)
- **Is Derived:** NO
- **Rationale / Justification:** –
- **Is Robustness:** NO
- **Trace Data:** HLR-FUE-009, HLR-FUE-010, HLR-FUE-012
- **Verification Method:** Test

### LLR-FUEL-011

- **Requirement ID:** `LLR-FUEL-011`
- **Requirement Type:** Functional, Safety
- **Requirement Description:** PS3 geçersizse adım en çok 1,0 olur ve LLR-FUEL-010 uygulanmaz.
- **Applies To:** AS (DTF1-AS-0103)
- **Is Derived:** NO
- **Rationale / Justification:** Hızlanma, sönüm terimi yüzünden kendiliğinden yavaşlar: yakıt / PS3 oranı kapalı çevrimde sınırın %75'ini geçmez.
- **Is Robustness:** YES
- **Trace Data:** HLR-FUE-014
- **Verification Method:** Test

### LLR-FUEL-012

- **Requirement ID:** `LLR-FUEL-012`
- **Requirement Type:** Functional, Safety
- **Requirement Description:** MODE_RUN'da yakıt komutu son olarak `[50,0, 600,0]` aralığına sınırlanır.
- **Applies To:** AS (DTF1-AS-0103)
- **Is Derived:** NO
- **Rationale / Justification:** –
- **Is Robustness:** NO
- **Trace Data:** HLR-FUE-011
- **Verification Method:** Test

### LLR-FUEL-013

- **Requirement ID:** `LLR-FUEL-013`
- **Requirement Type:** Functional
- **Requirement Description:** `fuelUpdate` ve `fuelTrack`, çağrının sonunda o çevrimin N1 ve N2 değerlerini `n1` ve `n2` olarak saklar.
- **Applies To:** AS (DTF1-AS-0103)
- **Is Derived:** NO
- **Rationale / Justification:** Yedek kanal da saklar, böylece kontrolü devraldığı ilk çevrimde sönüm terimi sıçrama yapmaz.
- **Is Robustness:** NO
- **Trace Data:** HLR-FUE-005, HLR-CHN-010
- **Verification Method:** Test

### LLR-FUEL-014

- **Requirement ID:** `LLR-FUEL-014`
- **Requirement Type:** Functional, Safety
- **Requirement Description:** `fuelTrack`, `fuelFlow` durumunu verilen değerin [0, 600,0] aralığına sınırlanmış haline getirir.
- **Applies To:** AS (DTF1-AS-0103)
- **Is Derived:** NO
- **Rationale / Justification:** –
- **Is Robustness:** YES
- **Trace Data:** HLR-CHN-014
- **Verification Method:** Test

### LLR-FUEL-015

- **Requirement ID:** `LLR-FUEL-015`
- **Requirement Type:** Functional, Safety
- **Requirement Description:** LLR-FUEL-008'in adımı `0,25 * (25,0 - N1)` değerinden küçükse bu değere, sonuç `1,0 * (56,0 - N2)` değerinden küçükse bu değere yükseltilir.
- **Applies To:** AS (DTF1-AS-0103)
- **Is Derived:** NO
- **Rationale / Justification:** Yanlış yüksek okuyan tek bir N1, N2 ya da ITT algılayıcısı yakıtı alev sönene kadar azaltmaz. Rölantide N1 %28, N2 %60'tır, bu yüzden normal çalışmada devreye girmez.
- **Is Robustness:** NO
- **Trace Data:** HLR-FUE-016, HLR-FUE-017
- **Verification Method:** Test
