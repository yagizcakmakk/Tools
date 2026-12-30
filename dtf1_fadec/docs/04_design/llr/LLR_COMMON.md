# DTF-1 EEC Uygulama Yazılımı: COMMON Modülü Alt Seviye Gereksinimleri (LLR)

| Doküman no | Sürüm | Tarih | DO-178C | Kontrol kategorisi |
|---|---|---|---|---|
| DTF1-LLR-COMMON | 1.3 | 2026-12-30 | 11.10 | CC1 |

| Hazırlayan | Bağımsız gözden geçirme | Onay |
|---|---|---|
| Claude (yapay zekâ) | Yapılmadı (açık) | Yapılmadı (açık) |

## 1. MODULE DESCRIPTION

Bütün modüllerin kullandığı ortak türler ve hesaplar: aralık denetimi, sınırlama, en küçük değer, tablo enterpolasyonu ve arıza sayacı. Durum tutmaz.

| Source files | Header files |
|---|---|
| `eec_util.c` | `eec_types.h`, `eec_util.h` |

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

### sample\_t

- **Type Name:** `sample_t (struct)`
- **Type Description:** Value with its validity
- **File:** `eec_types.h`

**Data Members**

| Data Member Name | Data Member Type | Data Member Valid Range | Data Member Description |
|---|---|---|---|
| `value` | `float32_t` | See the signal limits | Value in the unit of the signal |
| `isValid` | `bool` | false, true | false: the value must not be used |

### engineMode\_t

- **Type Name:** `engineMode_t (enum)`
- **Type Description:** Mode of the engine
- **File:** `eec_types.h`

**Data Members**

| Data Member Name | Data Member Type | Data Member Valid Range | Data Member Description |
|---|---|---|---|
| `MODE_OFF` | `enumerator` | 0 | Master switch OFF, fuel closed |
| `MODE_TEST` | `enumerator` | 1 | Test of the overspeed protection |
| `MODE_CRANK` | `enumerator` | 2 | The starter turns the engine |
| `MODE_LIGHT` | `enumerator` | 3 | Fuel and ignition are on, light-off is expected |
| `MODE_ACCEL` | `enumerator` | 4 | Acceleration to idle |
| `MODE_RUN` | `enumerator` | 5 | Closed loop thrust control |
| `MODE_ABORT` | `enumerator` | 6 | Fuel closed by a protection until the master switch is OFF |

### abortReason\_t

- **Type Name:** `abortReason_t (enum)`
- **Type Description:** Reason of the last transition to MODE\_ABORT
- **File:** `eec_types.h`

**Data Members**

| Data Member Name | Data Member Type | Data Member Valid Range | Data Member Description |
|---|---|---|---|
| `ABORT_NONE` | `enumerator` | 0 | No abort since the last start command |
| `ABORT_TEST` | `enumerator` | 1 | Overspeed protection test not passed in time |
| `ABORT_CRANK` | `enumerator` | 2 | Light-off speed not reached in time |
| `ABORT_LIGHT` | `enumerator` | 3 | No light-off in time |
| `ABORT_HUNG` | `enumerator` | 4 | Idle speed not reached in time |
| `ABORT_HOT` | `enumerator` | 5 | ITT start limit exceeded or ITT lost during a start |
| `ABORT_NO_CONTROL` | `enumerator` | 6 | No channel is able to control the engine |
| `ABORT_OVERSPEED` | `enumerator` | 7 | Overspeed protection tripped |
| `ABORT_FLAMEOUT` | `enumerator` | 8 | N2 below the self-sustaining speed |
| `ABORT_BAD_MODE` | `enumerator` | 9 | Mode variable had no defined value |

### channelHealth\_t

- **Type Name:** `channelHealth_t (enum)`
- **Type Description:** Health of a channel. A smaller value is better
- **File:** `eec_types.h`

**Data Members**

| Data Member Name | Data Member Type | Data Member Valid Range | Data Member Description |
|---|---|---|---|
| `HEALTH_GOOD` | `enumerator` | 0 | No fault that affects control |
| `HEALTH_DEGRADED` | `enumerator` | 1 | Able to control, but less redundant than a good channel |
| `HEALTH_VALVE_FAULT` | `enumerator` | 2 | The fuel flow keeps its last value, better than an engine without control |
| `HEALTH_FAILED` | `enumerator` | 3 | Not able to control the engine |

### channelData\_t

- **Type Name:** `channelData_t (struct)`
- **Type Description:** Data that the channels exchange over the CCDL in every cycle
- **File:** `eec_types.h`

**Data Members**

| Data Member Name | Data Member Type | Data Member Valid Range | Data Member Description |
|---|---|---|---|
| `health` | `channelHealth_t` | HEALTH\_GOOD .. HEALTH\_FAILED | Health of the sending channel |
| `mode` | `engineMode_t` | MODE\_OFF .. MODE\_ABORT | Engine mode of the sending channel |
| `fuelFlow` | `float32_t` | 0.0 .. 600.0 | Fuel flow command of the sending channel, kg/h |
| `isInControl` | `bool` | false, true | true: the sending channel drives the actuators |
| `isReceiving` | `bool` | false, true | true: the sending channel receives valid data from the other channel |
| `abortReason` | `abortReason_t` | ABORT\_NONE .. ABORT\_BAD\_MODE | Reason of the last abort |

### eecInputs\_t

- **Type Name:** `eecInputs_t (struct)`
- **Type Description:** Inputs of one cycle, written by the operating software
- **File:** `eec_types.h`

**Data Members**

| Data Member Name | Data Member Type | Data Member Valid Range | Data Member Description |
|---|---|---|---|
| `sensors` | `sample_t[SIGNAL_COUNT][SENSOR_COUNT]` | See sample\_t | Sensor samples |
| `isMasterOn` | `bool` | false, true | Engine master switch |
| `isPlatformOk` | `bool` | false, true | Built-in test of the channel hardware and operating software passed |
| `isFuelValveOk` | `bool` | false, true | Fuel metering valve follows the command of this channel |
| `isOverspeedCoilOn` | `bool` | false, true | Current flows in the overspeed solenoid coil of this channel |
| `isCrossInControl` | `bool` | false, true | Wired discrete: the other channel drives the actuators |
| `isCrossDataValid` | `bool` | false, true | crossData is new and its CRC is right |
| `crossData` | `channelData_t` | See channelData\_t | Data of the other channel |

### eecOutputs\_t

- **Type Name:** `eecOutputs_t (struct)`
- **Type Description:** Outputs of one cycle, read by the operating software
- **File:** `eec_types.h`

**Data Members**

| Data Member Name | Data Member Type | Data Member Valid Range | Data Member Description |
|---|---|---|---|
| `isFuelValveOpen` | `bool` | false, true | Shut-off valve: true opens |
| `isIgnitionOn` | `bool` | false, true | Ignition exciter |
| `isStarterOn` | `bool` | false, true | Starter |
| `isOverspeedCoilOn` | `bool` | false, true | Overspeed solenoid coil of this channel: true shuts off the fuel |
| `fuelFlow` | `float32_t` | 0.0 .. 600.0 | Fuel metering valve command, kg/h |
| `ownData` | `channelData_t` | See channelData\_t | For the other channel, abortReason also for the aircraft, isInControl also as discrete |
| `faults` | `uint32_t` | 0 .. 0x00FFFFFF | Fault word, one bit per fault, see FAULT\_BIT\_x |

### float32\_t

- **Type Name:** `float32_t (typedef float)`
- **Type Description:** IEEE 754 single precision number
- **File:** `eec_types.h`

### tablePoint\_t

- **Type Name:** `tablePoint_t (struct)`
- **Type Description:** Point of an interpolation table
- **File:** `eec_util.h`

**Data Members**

| Data Member Name | Data Member Type | Data Member Valid Range | Data Member Description |
|---|---|---|---|
| `x` | `float32_t` | Any finite number | Input, rising strictly from point to point |
| `y` | `float32_t` | Any finite number | Output at x |

### faultCounter\_t

- **Type Name:** `faultCounter_t (struct)`
- **Type Description:** Fault confirmation with hysteresis
- **File:** `eec_util.h`

**Data Members**

| Data Member Name | Data Member Type | Data Member Valid Range | Data Member Description |
|---|---|---|---|
| `count` | `uint32_t` | 0 .. FAULT\_COUNT\_MAX | Rises with faulty and falls with good cycles |
| `isConfirmed` | `bool` | false, true | true from count = FAULT\_COUNT\_MAX until count = 0 |

## 4. DATA DICTIONARY

This section describes global data dictionary and module function data dictionary.

### 4.1 GLOBAL DATA DICTIONARY

| Data Name | Data Type | Initial Value | Data Range | Description |
|---|---|---|---|---|
| `SENSOR_OWN` | `define` | `(0U)` | Constant | Sensor wired to this channel |
| `SENSOR_CROSS` | `define` | `(1U)` | Constant | Sensor of the other channel, received over the cross channel data link (CCDL) |
| `SENSOR_COUNT` | `define` | `(2U)` | Constant | Number of sensors per signal |
| `SIGNAL_N1` | `define` | `(0U)` | Constant | Fan speed, % |
| `SIGNAL_N2` | `define` | `(1U)` | Constant | Core speed, % |
| `SIGNAL_ITT` | `define` | `(2U)` | Constant | Interturbine temperature, degC |
| `SIGNAL_PS3` | `define` | `(3U)` | Constant | Compressor discharge pressure, kPa |
| `SIGNAL_TLA` | `define` | `(4U)` | Constant | Thrust lever angle, deg |
| `SIGNAL_COUNT` | `define` | `(5U)` | Constant | Number of signals |
| `SPOOL_COUNT` | `define` | `(2U)` | Constant | Number of spools. SIGNAL\_N1 and SIGNAL\_N2 are the spool numbers, too |
| `FAULT_BIT_SENSOR` | `define` | `(0U)` | Constant | Fault word: first bit of the sensor faults, bit = 2 \* signal + sensor |
| `FAULT_BIT_LOST` | `define` | `(10U)` | Constant | Fault word: first bit of the lost signals, bit = FAULT\_BIT\_LOST + signal |
| `FAULT_BIT_DISAGREEMENT` | `define` | `(15U)` | Constant | Fault word: first bit of the sensor disagreements, bit = FAULT\_BIT\_DISAGREEMENT + signal |
| `FAULT_BIT_OVERSPEED_TEST` | `define` | `(20U)` | Constant | Fault word: the engine starts or runs without a passed overspeed protection test |
| `FAULT_BIT_CROSS_DATA` | `define` | `(21U)` | Constant | Fault word: no valid data from the other channel |
| `FAULT_BIT_PLATFORM` | `define` | `(22U)` | Constant | Fault word: channel hardware or operating software faulty |
| `FAULT_BIT_FUEL_VALVE` | `define` | `(23U)` | Constant | Fault word: the fuel metering valve did not follow since the last MODE\_OFF |
| `FAULT_COUNT_STEP` | `define` | `(20U)` | Constant | Added to the fault counter by a faulty cycle: 5 faulty cycles in a row confirm a fault |
| `FAULT_COUNT_MAX` | `define` | `(100U)` | Constant | Count that confirms a fault. 100 good cycles bring it back to 0 |

### 4.2 MODULE FUNCTIONS DATA DICTIONARY

#### isInRange

- **Function Name:** `isInRange`
- **Function Description:** Tells whether a value lies in a closed range.
- **Linkage:** External

**Function Parameters**

| Parameter Name | Parameter Type | Direction | Parameter Valid Range | Parameter Description |
|---|---|---|---|---|
| `value` | `float32_t` | in | Any, also NaN and infinity | value to check |
| `min` | `float32_t` | in | Any finite number | lower limit |
| `max` | `float32_t` | in | Any finite number | upper limit |

- **Local Data:** None

- **Return Value Type:** `bool`
- **Return Value Description:** true if min \<= value \<= max, false otherwise and for NaN

#### clampValue

- **Function Name:** `clampValue`
- **Function Description:** Limits a value to a closed range.
- **Linkage:** External

**Function Parameters**

| Parameter Name | Parameter Type | Direction | Parameter Valid Range | Parameter Description |
|---|---|---|---|---|
| `value` | `float32_t` | in | Any, also NaN and infinity | value to limit |
| `min` | `float32_t` | in | Any finite number | lower limit, result for NaN |
| `max` | `float32_t` | in | min .. FLT\_MAX | upper limit |

**Local Data**

| Local Data Name | Local Data Type | Local Data Valid Range | Local Data Description |
|---|---|---|---|
| `result` | `float32_t` | -3.4028235E+38 .. 3.4028235E+38 | Limited value |

- **Return Value Type:** `float32_t`
- **Return Value Description:** limited value

#### minValue

- **Function Name:** `minValue`
- **Function Description:** Returns the smaller of two values.
- **Linkage:** External

**Function Parameters**

| Parameter Name | Parameter Type | Direction | Parameter Valid Range | Parameter Description |
|---|---|---|---|---|
| `a` | `float32_t` | in | Any finite number | first value |
| `b` | `float32_t` | in | Any finite number | second value |

**Local Data**

| Local Data Name | Local Data Type | Local Data Valid Range | Local Data Description |
|---|---|---|---|
| `result` | `float32_t` | -3.4028235E+38 .. 3.4028235E+38 | Smaller value |

- **Return Value Type:** `float32_t`
- **Return Value Description:** smaller value

#### maxValue

- **Function Name:** `maxValue`
- **Function Description:** Returns the larger of two values.
- **Linkage:** External

**Function Parameters**

| Parameter Name | Parameter Type | Direction | Parameter Valid Range | Parameter Description |
|---|---|---|---|---|
| `a` | `float32_t` | in | Any finite number | first value |
| `b` | `float32_t` | in | Any finite number | second value |

**Local Data**

| Local Data Name | Local Data Type | Local Data Valid Range | Local Data Description |
|---|---|---|---|
| `result` | `float32_t` | -3.4028235E+38 .. 3.4028235E+38 | Larger value |

- **Return Value Type:** `float32_t`
- **Return Value Description:** larger value

#### interpolate

- **Function Name:** `interpolate`
- **Function Description:** Interpolates linearly in a table. Outside the table the value of the nearest end point is used.
- **Linkage:** External

**Function Parameters**

| Parameter Name | Parameter Type | Direction | Parameter Valid Range | Parameter Description |
|---|---|---|---|---|
| `table` | `const tablePoint_t[]` | in | count points | points with rising x |
| `count` | `uint32_t` | in | 1 .. 8 | number of points |
| `x` | `float32_t` | in | Any, NaN gives the first point | input |

**Local Data**

| Local Data Name | Local Data Type | Local Data Valid Range | Local Data Description |
|---|---|---|---|
| `y` | `float32_t` | -3.4028235E+38 .. 3.4028235E+38 | Result, final after the last section that starts below x |
| `i` | `uint32_t` | 1 .. count | Loop counter |
| `start` | `const tablePoint_t *` | Defined in the type description | Start of the section |
| `end` | `const tablePoint_t *` | Defined in the type description | End of the section |
| `part` | `const float32_t` | 0.0 .. 1.0 | Position in the section |

- **Return Value Type:** `float32_t`
- **Return Value Description:** interpolated y

#### faultCounterUpdate

- **Function Name:** `faultCounterUpdate`
- **Function Description:** Counts faulty and good cycles, confirms and clears the fault.
- **Linkage:** External

**Function Parameters**

| Parameter Name | Parameter Type | Direction | Parameter Valid Range | Parameter Description |
|---|---|---|---|---|
| `counter` | `faultCounter_t *` | in/out | Not NULL | fault counter |
| `isFaulty` | `bool` | in | false, true | true: this cycle is faulty |

- **Local Data:** None

- **Return Value:** None

<!-- llrgen: end -->

## 5. MODULE REQUIREMENTS

### LLR-COMMON-001

- **Requirement ID:** `LLR-COMMON-001`
- **Requirement Type:** Functional, Safety
- **Requirement Description:** `isInRange`, `min <= value` ve `value <= max` koşullarının ikisi de sağlanıyorsa true, aksi halde false döndürür. `value` NaN ise sonuç false olur.
- **Applies To:** AS (DTF1-AS-0103)
- **Is Derived:** NO
- **Rationale / Justification:** IEEE 754 karşılaştırmaları NaN için her zaman yanlıştır. Karşılaştırma yönü bu yüzden önemlidir.
- **Is Robustness:** YES
- **Trace Data:** HLR-SIG-002, HLR-SIG-003, HLR-SIG-006, HLR-SIG-011
- **Verification Method:** Test

### LLR-COMMON-002

- **Requirement ID:** `LLR-COMMON-002`
- **Requirement Type:** Functional, Safety
- **Requirement Description:** `clampValue`, `value` değerini [`min`, `max`] aralığına sınırlar: `value > max` ise `max`, `value < min` ise `min`, aksi halde `value` döndürür.
- **Applies To:** AS (DTF1-AS-0103)
- **Is Derived:** NO
- **Rationale / Justification:** –
- **Is Robustness:** NO
- **Trace Data:** HLR-FUE-009, HLR-FUE-010, HLR-FUE-011
- **Verification Method:** Test

### LLR-COMMON-003

- **Requirement ID:** `LLR-COMMON-003`
- **Requirement Type:** Functional, Safety
- **Requirement Description:** `clampValue`, `value` NaN ise `min` döndürür.
- **Applies To:** AS (DTF1-AS-0103)
- **Is Derived:** NO
- **Rationale / Justification:** NaN yakıt hesabında bir kez yer alırsa sonraki bütün çevrimlere yayılır. En küçük değer en az yakıt demektir.
- **Is Robustness:** YES
- **Trace Data:** HLR-CHN-014
- **Verification Method:** Test

### LLR-COMMON-004

- **Requirement ID:** `LLR-COMMON-004`
- **Requirement Type:** Functional
- **Requirement Description:** `minValue`, `a` ve `b` değerlerinden küçük olanı döndürür.
- **Applies To:** AS (DTF1-AS-0103)
- **Is Derived:** NO
- **Rationale / Justification:** –
- **Is Robustness:** NO
- **Trace Data:** HLR-FUE-007, HLR-FUE-008, HLR-FUE-013, HLR-FUE-014
- **Verification Method:** Test

### LLR-COMMON-005

- **Requirement ID:** `LLR-COMMON-005`
- **Requirement Type:** Functional
- **Requirement Description:** `interpolate`, `x` tablonun ilk ve son noktası arasındaysa komşu iki nokta arasında doğrusal enterpolasyon yapar: `y = y1 + (x - x1) / (x2 - x1) * (y2 - y1)`. Tam nokta üzerinde o noktanın `y` değerini verir.
- **Applies To:** AS (DTF1-AS-0103)
- **Is Derived:** NO
- **Rationale / Justification:** Tablolarda `x` kesin artandır, bu yüzden bölen sıfır olamaz.
- **Is Robustness:** NO
- **Trace Data:** HLR-FUE-003, HLR-FUE-004, HLR-FUE-009
- **Verification Method:** Test

### LLR-COMMON-006

- **Requirement ID:** `LLR-COMMON-006`
- **Requirement Type:** Functional, Safety
- **Requirement Description:** `interpolate`, `x` ilk noktanın altındaysa ya da NaN ise ilk noktanın, son noktanın üstündeyse son noktanın `y` değerini döndürür.
- **Applies To:** AS (DTF1-AS-0103)
- **Is Derived:** NO
- **Rationale / Justification:** –
- **Is Robustness:** YES
- **Trace Data:** HLR-FUE-003, HLR-FUE-004, HLR-FUE-009
- **Verification Method:** Test

### LLR-COMMON-007

- **Requirement ID:** `LLR-COMMON-007`
- **Requirement Type:** Functional, Safety
- **Requirement Description:** `faultCounterUpdate`, `isFaulty` true ise `count` değerini 20 artırır; sonuç 100'ü aşamaz.
- **Applies To:** AS (DTF1-AS-0103)
- **Is Derived:** NO
- **Rationale / Justification:** Art arda 5 hatalı çevrim 100 eder. Bir hatalı çevrim 20 iyi çevrime denktir.
- **Is Robustness:** NO
- **Trace Data:** HLR-SIG-004, HLR-SIG-011, HLR-SIG-013
- **Verification Method:** Test

### LLR-COMMON-008

- **Requirement ID:** `LLR-COMMON-008`
- **Requirement Type:** Functional, Safety
- **Requirement Description:** `count` 100'e ulaştığı çağrıda `isConfirmed` true olur.
- **Applies To:** AS (DTF1-AS-0103)
- **Is Derived:** NO
- **Rationale / Justification:** –
- **Is Robustness:** NO
- **Trace Data:** HLR-SIG-004, HLR-SIG-011
- **Verification Method:** Test

### LLR-COMMON-009

- **Requirement ID:** `LLR-COMMON-009`
- **Requirement Type:** Functional, Safety
- **Requirement Description:** `faultCounterUpdate`, `isFaulty` false ise `count` değerini 1 azaltır; sonuç 0'ın altına inemez.
- **Applies To:** AS (DTF1-AS-0103)
- **Is Derived:** NO
- **Rationale / Justification:** –
- **Is Robustness:** NO
- **Trace Data:** HLR-SIG-004, HLR-SIG-005, HLR-SIG-006, HLR-SIG-011, HLR-SIG-013
- **Verification Method:** Test

### LLR-COMMON-010

- **Requirement ID:** `LLR-COMMON-010`
- **Requirement Type:** Functional, Safety
- **Requirement Description:** `isFaulty` false iken `count` 0 olduğunda `isConfirmed` false olur. `count` 0 ile 100 arasındayken `isConfirmed` değişmez.
- **Applies To:** AS (DTF1-AS-0103)
- **Is Derived:** NO
- **Rationale / Justification:** 100'den 0'a inmek 100 iyi çevrim (1 s) sürer.
- **Is Robustness:** NO
- **Trace Data:** HLR-SIG-005, HLR-SIG-006, HLR-SIG-011
- **Verification Method:** Test

### LLR-COMMON-011

- **Requirement ID:** `LLR-COMMON-011`
- **Requirement Type:** Functional
- **Requirement Description:** `maxValue`, `a` ve `b` değerlerinden büyük olanı döndürür.
- **Applies To:** AS (DTF1-AS-0103)
- **Is Derived:** NO
- **Rationale / Justification:** –
- **Is Robustness:** NO
- **Trace Data:** HLR-FUE-016
- **Verification Method:** Test
