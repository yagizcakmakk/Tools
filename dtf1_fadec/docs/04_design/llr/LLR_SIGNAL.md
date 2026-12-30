# DTF-1 EEC Uygulama Yazılımı: SIGNAL Modülü Alt Seviye Gereksinimleri (LLR)

| Doküman no | Sürüm | Tarih | DO-178C | Kontrol kategorisi |
|---|---|---|---|---|
| DTF1-LLR-SIGNAL | 1.1 | 2026-12-30 | 11.10 | CC1 |

| Hazırlayan | Bağımsız gözden geçirme | Onay |
|---|---|---|
| Claude (yapay zekâ) | Yapılmadı (açık) | Yapılmadı (açık) |

## 1. MODULE DESCRIPTION

Beş sinyalin iki algılayıcısını denetler, arızalı algılayıcıyı ayırır ve kontrolün kullanacağı tek değeri seçer.

| Source files | Header files |
|---|---|
| `signal_select.c` | `signal_select.h` |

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

### signalLimits\_t

- **Type Name:** `signalLimits_t (struct)`
- **Type Description:** Limits of one signal
- **File:** `signal_select.c`

**Data Members**

| Data Member Name | Data Member Type | Data Member Valid Range | Data Member Description |
|---|---|---|---|
| `min` | `float32_t` | Unit of the signal | Smallest possible value |
| `max` | `float32_t` | Unit of the signal | Largest possible value |
| `stepMax` | `float32_t` | Unit of the signal | Largest possible change between two cycles |
| `tolerance` | `float32_t` | Unit of the signal | Largest normal difference of the two sensors |
| `isHighSelected` | `bool` | false, true | true: the higher sensor is used, false: the lower one |
| `isLostOnDisagreement` | `bool` | false, true | true: the signal is lost while the sensors disagree |

### sensorState\_t

- **Type Name:** `sensorState_t (struct)`
- **Type Description:** Memory of one sensor
- **File:** `signal_select.h`

**Data Members**

| Data Member Name | Data Member Type | Data Member Valid Range | Data Member Description |
|---|---|---|---|
| `lastSample` | `float32_t` | Unit of the signal | Last accepted sample |
| `fault` | `faultCounter_t` | See faultCounter\_t | Sensor fault |

### signalState\_t

- **Type Name:** `signalState_t (struct)`
- **Type Description:** Memory of one signal
- **File:** `signal_select.h`

**Data Members**

| Data Member Name | Data Member Type | Data Member Valid Range | Data Member Description |
|---|---|---|---|
| `sensors` | `sensorState_t[SENSOR_COUNT]` | See sensorState\_t | Own and cross sensor |
| `disagreement` | `faultCounter_t` | See faultCounter\_t | The sensors differ by more than the tolerance |
| `value` | `float32_t` | Unit of the signal | Last selected value |

## 4. DATA DICTIONARY

This section describes global data dictionary and module function data dictionary.

### 4.1 GLOBAL DATA DICTIONARY

| Data Name | Data Type | Initial Value | Data Range | Description |
|---|---|---|---|---|
| `signalLimits` | `static const signalLimits_t[SIGNAL_COUNT]` | `{ { 0.0F, 130.0F, 3.0F, 3.0F, true, false }, { 0.0F, 130.0F, 3.0F, 3.0F, true, false }, { -60.0F, 1200.0F, 20.0F, 40.0F, true, false }, { 10.0F, 2500.0F, 100.0F, 50.0F, false, true }, { -2.0F, 82.0F, 10.0F, 3.0F, false, false } }` | Defined in the type description | Limits of all signals, in the order of SIGNAL\_x |

### 4.2 MODULE FUNCTIONS DATA DICTIONARY

#### isPlausible

- **Function Name:** `isPlausible`
- **Function Description:** Tells whether a sample could come from a healthy sensor.
- **Linkage:** Internal

**Function Parameters**

| Parameter Name | Parameter Type | Direction | Parameter Valid Range | Parameter Description |
|---|---|---|---|---|
| `sample` | `const sample_t *` | in | Any value, also NaN | sample of this cycle |
| `limits` | `const signalLimits_t *` | in | Element of signalLimits | limits of the signal |

- **Local Data:** None

- **Return Value Type:** `bool`
- **Return Value Description:** true if the sample is valid and in the range of the signal

#### updateSensor

- **Function Name:** `updateSensor`
- **Function Description:** Updates the fault of one sensor.
- **Linkage:** Internal

**Function Parameters**

| Parameter Name | Parameter Type | Direction | Parameter Valid Range | Parameter Description |
|---|---|---|---|---|
| `sensor` | `sensorState_t *` | in/out | Not NULL | memory of the sensor |
| `value` | `float32_t` | in | Any value, also NaN | sample of this cycle |
| `isSamplePlausible` | `bool` | in | false, true | result of isPlausible for this sample |
| `stepMax` | `float32_t` | in | Unit of the signal | largest possible change between two cycles |
| `isRequalifying` | `bool` | in | false, true | the last sample and an earlier fault do not count |

**Local Data**

| Local Data Name | Local Data Type | Local Data Valid Range | Local Data Description |
|---|---|---|---|
| `last` | `const float32_t` | Unit of the signal | Last accepted sample |
| `isStepOk` | `const bool` | false, true | The change is possible |
| `isAccepted` | `const bool` | false, true | This is a good cycle |

- **Return Value Type:** `bool`
- **Return Value Description:** true if the sample may be used in this cycle

#### updateSignal

- **Function Name:** `updateSignal`
- **Function Description:** Updates one signal.
- **Linkage:** Internal

**Function Parameters**

| Parameter Name | Parameter Type | Direction | Parameter Valid Range | Parameter Description |
|---|---|---|---|---|
| `state` | `signalState_t *` | in/out | Not NULL | memory of the signal |
| `samples` | `const sample_t[SENSOR_COUNT]` | in | SENSOR\_COUNT elements | samples of this cycle |
| `limits` | `const signalLimits_t *` | in | Element of signalLimits | limits of the signal |
| `isEngineOff` | `bool` | in | false, true | the engine is in MODE\_OFF |
| `signal` | `sample_t *` | out | Not NULL | selected signal |

**Local Data**

| Local Data Name | Local Data Type | Local Data Valid Range | Local Data Description |
|---|---|---|---|
| `ownSensor` | `sensorState_t *` | Not NULL | Own sensor |
| `crossSensor` | `sensorState_t *` | Not NULL | Cross sensor |
| `own` | `const float32_t` | Any value, also NaN | Own sample |
| `cross` | `const float32_t` | Any value, also NaN | Cross sample |
| `isOwnPlausible` | `const bool` | false, true | The own sample is plausible |
| `isCrossPlausible` | `const bool` | false, true | The cross sample is plausible |
| `isMatching` | `const bool` | false, true | The samples are close |
| `isRequalifying` | `bool` | false, true | Faulty sensors may become good again |
| `isOwnUsable` | `bool` | false, true | The own sample may be used |
| `isCrossUsable` | `bool` | false, true | The cross sample may be used |
| `isDifferent` | `bool` | false, true | Both sensors are usable and too far apart |

- **Return Value:** None

#### signalInit

- **Function Name:** `signalInit`
- **Function Description:** Treats all sensors as faulty until each has delivered good samples for 1 s.
- **Linkage:** External

**Function Parameters**

| Parameter Name | Parameter Type | Direction | Parameter Valid Range | Parameter Description |
|---|---|---|---|---|
| `states` | `signalState_t[SIGNAL_COUNT]` | out | SIGNAL\_COUNT elements | memory of all signals |

**Local Data**

| Local Data Name | Local Data Type | Local Data Valid Range | Local Data Description |
|---|---|---|---|
| `i` | `uint32_t` | 0 .. SIGNAL\_COUNT | Loop counter |
| `j` | `uint32_t` | 0 .. SENSOR\_COUNT | Loop counter |

- **Return Value:** None

#### signalUpdate

- **Function Name:** `signalUpdate`
- **Function Description:** Checks all sensor samples of one cycle and selects the signals.
- **Linkage:** External

**Function Parameters**

| Parameter Name | Parameter Type | Direction | Parameter Valid Range | Parameter Description |
|---|---|---|---|---|
| `states` | `signalState_t[SIGNAL_COUNT]` | in/out | SIGNAL\_COUNT elements | memory of all signals |
| `sensors` | `const sample_t[SIGNAL_COUNT][SENSOR_COUNT]` | in | Any value, also NaN | samples of this cycle |
| `isEngineOff` | `bool` | in | false, true | the engine is in MODE\_OFF, sensors may qualify without a comparison |
| `signals` | `sample_t[SIGNAL_COUNT]` | out | SIGNAL\_COUNT elements | selected signals |

**Local Data**

| Local Data Name | Local Data Type | Local Data Valid Range | Local Data Description |
|---|---|---|---|
| `i` | `uint32_t` | 0 .. SIGNAL\_COUNT | Loop counter |

- **Return Value:** None

<!-- llrgen: end -->

## 5. MODULE REQUIREMENTS

### LLR-SIGNAL-001

- **Requirement ID:** `LLR-SIGNAL-001`
- **Requirement Type:** Functional, Safety
- **Requirement Description:** `signalInit`, bütün algılayıcıları arızalı duruma getirir (`count` = 100, `isConfirmed` = true). `lastSample`, `value` ve uyuşmazlık sayacı 0, uyuşmazlık `isConfirmed` false olur.
- **Applies To:** AS (DTF1-AS-0101)
- **Is Derived:** NO
- **Rationale / Justification:** Kanal yeniden başladığında algılayıcıların sağlam olduğu bilinmez.
- **Is Robustness:** NO
- **Trace Data:** HLR-SIG-012
- **Verification Method:** Test

### LLR-SIGNAL-002

- **Requirement ID:** `LLR-SIGNAL-002`
- **Requirement Type:** Functional, Safety
- **Requirement Description:** Bir örnek, `isValid` true ve `value` sinyalin [`min`, `max`] aralığındaysa **makul** sayılır. Sınırlar `signalLimits` tablosundadır (DTF1-SRD Tablo S-1).
- **Applies To:** AS (DTF1-AS-0101)
- **Is Derived:** NO
- **Rationale / Justification:** –
- **Is Robustness:** YES
- **Trace Data:** HLR-SIG-002
- **Verification Method:** Test

### LLR-SIGNAL-003

- **Requirement ID:** `LLR-SIGNAL-003`
- **Requirement Type:** Functional, Safety
- **Requirement Description:** Yeniden değerlendirme yoksa (LLR-SIGNAL-004) bir örnek şu üç koşulun hepsi sağlanınca kabul edilir: örnek makuldür, algılayıcının arızası kesinleşmemiştir, `value` ile `lastSample` arasındaki fark `stepMax`'ı aşmaz. Kabul edilen her örnek `lastSample` olur.
- **Applies To:** AS (DTF1-AS-0101)
- **Is Derived:** NO
- **Rationale / Justification:** –
- **Is Robustness:** YES
- **Trace Data:** HLR-SIG-003, HLR-SIG-005
- **Verification Method:** Test

### LLR-SIGNAL-004

- **Requirement ID:** `LLR-SIGNAL-004`
- **Requirement Type:** Functional, Safety
- **Requirement Description:** Şu iki durumda **yeniden değerlendirme** yapılır ve makul her örnek, `lastSample` ve kesinleşmiş arıza dikkate alınmadan kabul edilir: (a) `isEngineOff` true; (b) çevrimin başında iki algılayıcının da arızası kesinleşmiş, iki örnek de makul ve aralarındaki fark `tolerance`'ı aşmıyor.
- **Applies To:** AS (DTF1-AS-0101)
- **Is Derived:** NO
- **Rationale / Justification:** (b) koşulu çevrimin başındaki durumla bir kez hesaplanır. Böylece iki algılayıcı aynı çevrimde sağlam olur.
- **Is Robustness:** YES
- **Trace Data:** HLR-SIG-005, HLR-SIG-006, HLR-SIG-012
- **Verification Method:** Test

### LLR-SIGNAL-005

- **Requirement ID:** `LLR-SIGNAL-005`
- **Requirement Type:** Functional, Safety
- **Requirement Description:** Her çevrimde her algılayıcının arıza sayacı bir kez güncellenir; kabul edilmeyen örnek hatalı çevrim sayılır. Örnek, kabul edilmişse ve güncellemeden sonra algılayıcının arızası kesin değilse **kullanılabilir**.
- **Applies To:** AS (DTF1-AS-0101)
- **Is Derived:** NO
- **Rationale / Justification:** –
- **Is Robustness:** NO
- **Trace Data:** HLR-SIG-004, HLR-SIG-005
- **Verification Method:** Test

### LLR-SIGNAL-006

- **Requirement ID:** `LLR-SIGNAL-006`
- **Requirement Type:** Functional, Safety
- **Requirement Description:** İki örnek de kullanılabilirse `state->value`, `isHighSelected` true ise büyük, false ise küçük örnek olur.
- **Applies To:** AS (DTF1-AS-0101)
- **Is Derived:** NO
- **Rationale / Justification:** –
- **Is Robustness:** NO
- **Trace Data:** HLR-SIG-007
- **Verification Method:** Test

### LLR-SIGNAL-007

- **Requirement ID:** `LLR-SIGNAL-007`
- **Requirement Type:** Functional, Safety
- **Requirement Description:** Yalnızca bir örnek kullanılabilirse `state->value` o örnek olur.
- **Applies To:** AS (DTF1-AS-0101)
- **Is Derived:** NO
- **Rationale / Justification:** –
- **Is Robustness:** NO
- **Trace Data:** HLR-SIG-008
- **Verification Method:** Test

### LLR-SIGNAL-008

- **Requirement ID:** `LLR-SIGNAL-008`
- **Requirement Type:** Functional, Safety
- **Requirement Description:** Hiçbir örnek kullanılamazsa `state->value` değişmez.
- **Applies To:** AS (DTF1-AS-0101)
- **Is Derived:** NO
- **Rationale / Justification:** –
- **Is Robustness:** YES
- **Trace Data:** HLR-SIG-009
- **Verification Method:** Test

### LLR-SIGNAL-009

- **Requirement ID:** `LLR-SIGNAL-009`
- **Requirement Type:** Functional, Safety
- **Requirement Description:** `signal->value`, `state->value` değeridir. `signal->isValid` şu iki durumda false, diğer bütün durumlarda true olur: iki algılayıcının arızası da kesin ya da `isLostOnDisagreement` true ve uyuşmazlık kesin.
- **Applies To:** AS (DTF1-AS-0101)
- **Is Derived:** NO
- **Rationale / Justification:** `isLostOnDisagreement` yalnızca PS3 için true'dur. Takılı kalan bir PS3 algılayıcısı, küçük olan seçildiği için hızlanmayı tümüyle engellerdi.
- **Is Robustness:** NO
- **Trace Data:** HLR-SIG-010
- **Verification Method:** Test

### LLR-SIGNAL-010

- **Requirement ID:** `LLR-SIGNAL-010`
- **Requirement Type:** Functional
- **Requirement Description:** Uyuşmazlık sayacı her çevrimde bir kez güncellenir. İki örnek de kullanılabilir ve aralarındaki fark `tolerance`'tan büyükse hatalı çevrim, aksi halde iyi çevrim sayılır.
- **Applies To:** AS (DTF1-AS-0101)
- **Is Derived:** NO
- **Rationale / Justification:** –
- **Is Robustness:** NO
- **Trace Data:** HLR-SIG-011
- **Verification Method:** Test

### LLR-SIGNAL-011

- **Requirement ID:** `LLR-SIGNAL-011`
- **Requirement Type:** Functional
- **Requirement Description:** `signalUpdate`, LLR-SIGNAL-002 ile 010 arasını beş sinyalin her birine, `signalLimits` tablosundaki kendi satırıyla ayrı ayrı uygular.
- **Applies To:** AS (DTF1-AS-0101)
- **Is Derived:** NO
- **Rationale / Justification:** –
- **Is Robustness:** NO
- **Trace Data:** HLR-SIG-001
- **Verification Method:** Test
