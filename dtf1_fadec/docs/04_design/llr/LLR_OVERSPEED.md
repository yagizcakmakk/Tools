# DTF-1 EEC Uygulama Yazılımı: OVERSPEED Modülü Alt Seviye Gereksinimleri (LLR)

| Doküman no | Sürüm | Tarih | DO-178C | Kontrol kategorisi |
|---|---|---|---|---|
| DTF1-LLR-OVERSPEED | 1.3 | 2026-12-30 | 11.10 | CC1 |

| Hazırlayan | Bağımsız gözden geçirme | Onay |
|---|---|---|
| Claude (yapay zekâ) | Yapılmadı (açık) | Yapılmadı (açık) |

## 1. MODULE DESCRIPTION

Aşırı devir koruması ve korumanın motor çalıştırılırken sınanması. Ham hız örnekleriyle çalışır; sinyal seçiminin ve yakıt kontrolünün hiçbir sonucunu kullanmaz.

| Source files | Header files |
|---|---|
| `overspeed.c` | `overspeed.h` |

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

### overspeed\_t

- **Type Name:** `overspeed_t (struct)`
- **Type Description:** Memory of the overspeed protection
- **File:** `overspeed.h`

**Data Members**

| Data Member Name | Data Member Type | Data Member Valid Range | Data Member Description |
|---|---|---|---|
| `cycles` | `uint32_t[SPOOL_COUNT]` | 0 .. OVERSPEED\_CYCLES | Consecutive cycles above the limit |
| `isLatched` | `bool` | false, true | An overspeed was confirmed since the last MODE\_OFF |
| `isCoilOffSeen` | `bool` | false, true | The coil current was off in the last cycle of MODE\_OFF |
| `isTestPassed` | `bool` | false, true | The test was passed since the last MODE\_OFF |

## 4. DATA DICTIONARY

This section describes global data dictionary and module function data dictionary.

### 4.1 GLOBAL DATA DICTIONARY

| Data Name | Data Type | Initial Value | Data Range | Description |
|---|---|---|---|---|
| `SPEED_USABLE_MIN` | `define` | `(20.0F)` | Constant | Smallest speed of a usable sensor, %. A broken sensor reads 0 % and must not block the trip |
| `speedLimits` | `static const float32_t[SPOOL_COUNT]` | `{ 107.0F, 106.0F }` | -3.4028235E+38 .. 3.4028235E+38 | Overspeed limits of N1 and N2, % |
| `testSamples` | `static const sample_t[SPOOL_COUNT][SENSOR_COUNT]` | `{ { { 108.0F, true }, { 108.0F, true } }, { { 107.0F, true }, { 107.0F, true } } }` | See COMMON LLR | Simulated samples of N1 and N2 for the test, 1 % above the limits |
| `OVERSPEED_CYCLES` | `define` | `(3U)` | Constant | Consecutive cycles above the limit that trip the protection |

### 4.2 MODULE FUNCTIONS DATA DICTIONARY

#### isSpoolAboveLimit

- **Function Name:** `isSpoolAboveLimit`
- **Function Description:** Tells whether all usable sensors of a spool are above the limit.
- **Linkage:** Internal

**Function Parameters**

| Parameter Name | Parameter Type | Direction | Parameter Valid Range | Parameter Description |
|---|---|---|---|---|
| `samples` | `const sample_t[SENSOR_COUNT]` | in | SENSOR\_COUNT elements | samples of the spool |
| `limit` | `float32_t` | in | Element of speedLimits | overspeed limit, % |

**Local Data**

| Local Data Name | Local Data Type | Local Data Valid Range | Local Data Description |
|---|---|---|---|
| `usableCount` | `uint32_t` | 0 .. SENSOR\_COUNT | Usable sensors |
| `aboveCount` | `uint32_t` | 0 .. SENSOR\_COUNT | Usable sensors above the limit |
| `i` | `uint32_t` | 0 .. SENSOR\_COUNT | Loop counter |

- **Return Value Type:** `bool`
- **Return Value Description:** true if at least one sensor is usable and all usable sensors are above the limit

#### overspeedInit

- **Function Name:** `overspeedInit`
- **Function Description:** Clears the trip and the test result.
- **Linkage:** External

**Function Parameters**

| Parameter Name | Parameter Type | Direction | Parameter Valid Range | Parameter Description |
|---|---|---|---|---|
| `state` | `overspeed_t *` | out | Not NULL | memory of the overspeed protection |

**Local Data**

| Local Data Name | Local Data Type | Local Data Valid Range | Local Data Description |
|---|---|---|---|
| `i` | `uint32_t` | 0 .. SENSOR\_COUNT | Loop counter |

- **Return Value:** None

#### overspeedUpdate

- **Function Name:** `overspeedUpdate`
- **Function Description:** Checks both spools for overspeed. In MODE\_TEST it tests the protection up to the solenoid coil.
- **Linkage:** External

**Function Parameters**

| Parameter Name | Parameter Type | Direction | Parameter Valid Range | Parameter Description |
|---|---|---|---|---|
| `state` | `overspeed_t *` | in/out | Not NULL | memory of the overspeed protection |
| `sensors` | `const sample_t[SIGNAL_COUNT][SENSOR_COUNT]` | in | Any value, also NaN | raw samples, SIGNAL\_N1 and SIGNAL\_N2 are used |
| `mode` | `engineMode_t` | in | MODE\_OFF .. MODE\_ABORT | engine mode at the start of the cycle |
| `isCoilOn` | `bool` | in | false, true | current flows in the solenoid coil of this channel |

**Local Data**

| Local Data Name | Local Data Type | Local Data Valid Range | Local Data Description |
|---|---|---|---|
| `isTest` | `const bool` | false, true | The test is running |
| `count` | `uint32_t` | 0 .. SPOOL\_COUNT | Spools that were above their limits for OVERSPEED\_CYCLES |
| `i` | `uint32_t` | 0 .. SENSOR\_COUNT | Loop counter |

- **Return Value Type:** `bool`
- **Return Value Description:** true if the overspeed solenoid has to shut off the fuel

<!-- llrgen: end -->

## 5. MODULE REQUIREMENTS

### LLR-OVERSPEED-001

- **Requirement ID:** `LLR-OVERSPEED-001`
- **Requirement Type:** Functional, Safety
- **Requirement Description:** `overspeedInit`, `cycles` dizisini 0, `isLatched`, `isCoilOffSeen` ve `isTestPassed` değerlerini false yapar.
- **Applies To:** AS (DTF1-AS-0103)
- **Is Derived:** NO
- **Rationale / Justification:** –
- **Is Robustness:** NO
- **Trace Data:** HLR-GEN-002
- **Verification Method:** Test

### LLR-OVERSPEED-002

- **Requirement ID:** `LLR-OVERSPEED-002`
- **Requirement Type:** Functional, Safety
- **Requirement Description:** Bir hız örneği, `isValid` true ve `value` en az 20,0 ise kullanılabilir. NaN kullanılamaz.
- **Applies To:** AS (DTF1-AS-0103)
- **Is Derived:** NO
- **Rationale / Justification:** Bağlantısı kopan algılayıcı 0 okur ve korumayı engellememelidir.
- **Is Robustness:** YES
- **Trace Data:** HLR-OSP-002
- **Verification Method:** Test

### LLR-OVERSPEED-003

- **Requirement ID:** `LLR-OVERSPEED-003`
- **Requirement Type:** Functional, Safety
- **Requirement Description:** Bir mil, en az bir örneği kullanılabilir ve kullanılabilir örneklerinin hepsi sınırdan büyükse sınırın üzerindedir. Sınırlar: N1 107,0, N2 106,0.
- **Applies To:** AS (DTF1-AS-0103)
- **Is Derived:** NO
- **Rationale / Justification:** –
- **Is Robustness:** NO
- **Trace Data:** HLR-OSP-001, HLR-OSP-002
- **Verification Method:** Test

### LLR-OVERSPEED-004

- **Requirement ID:** `LLR-OVERSPEED-004`
- **Requirement Type:** Functional, Safety
- **Requirement Description:** `mode`, MODE_TEST ise `sensors` yerine sanal örnekler kullanılır: iki algılayıcı da geçerli, N1 108,0, N2 107,0. Diğer bütün modlarda `sensors` kullanılır.
- **Applies To:** AS (DTF1-AS-0103)
- **Is Derived:** NO
- **Rationale / Justification:** –
- **Is Robustness:** NO
- **Trace Data:** HLR-OSP-003, HLR-OSP-005
- **Verification Method:** Test

### LLR-OVERSPEED-005

- **Requirement ID:** `LLR-OVERSPEED-005`
- **Requirement Type:** Functional, Safety
- **Requirement Description:** Her mil için `cycles`, mil sınırın üzerindeyse 1 artar ve 3'te kalır; değilse 0 olur. Millerden birinin `cycles` değeri 3 ise o çevrimde aşırı devir vardır.
- **Applies To:** AS (DTF1-AS-0103)
- **Is Derived:** NO
- **Rationale / Justification:** –
- **Is Robustness:** NO
- **Trace Data:** HLR-OSP-001
- **Verification Method:** Test

### LLR-OVERSPEED-006

- **Requirement ID:** `LLR-OVERSPEED-006`
- **Requirement Type:** Functional, Safety
- **Requirement Description:** MODE_OFF'ta `isLatched` ve `isTestPassed` false olur, `isCoilOffSeen` ise `isCoilOn` değerinin tersi olur.
- **Applies To:** AS (DTF1-AS-0103)
- **Is Derived:** NO
- **Rationale / Justification:** –
- **Is Robustness:** NO
- **Trace Data:** HLR-OSP-004, HLR-OSP-006
- **Verification Method:** Test

### LLR-OVERSPEED-007

- **Requirement ID:** `LLR-OVERSPEED-007`
- **Requirement Type:** Functional, Safety
- **Requirement Description:** MODE_TEST'te iki milin de `cycles` değeri 3 iken `isCoilOn` ve `isCoilOffSeen` true ise `isTestPassed` true olur ve MODE_OFF'a kadar öyle kalır.
- **Applies To:** AS (DTF1-AS-0103)
- **Is Derived:** NO
- **Rationale / Justification:** Bobin akımı sınamadan önce de varsa ölçüm ya da sürücü arızalıdır.
- **Is Robustness:** NO
- **Trace Data:** HLR-OSP-006
- **Verification Method:** Test

### LLR-OVERSPEED-008

- **Requirement ID:** `LLR-OVERSPEED-008`
- **Requirement Type:** Functional, Safety
- **Requirement Description:** MODE_OFF ve MODE_TEST dışındaki modlarda aşırı devir varsa `isLatched` true olur ve MODE_OFF'a kadar öyle kalır.
- **Applies To:** AS (DTF1-AS-0103)
- **Is Derived:** NO
- **Rationale / Justification:** –
- **Is Robustness:** NO
- **Trace Data:** HLR-OSP-004
- **Verification Method:** Test

### LLR-OVERSPEED-009

- **Requirement ID:** `LLR-OVERSPEED-009`
- **Requirement Type:** Functional, Safety
- **Requirement Description:** `overspeedUpdate`, bu çevrimde aşırı devir varsa ya da `isLatched` true ise true döndürür.
- **Applies To:** AS (DTF1-AS-0103)
- **Is Derived:** NO
- **Rationale / Justification:** –
- **Is Robustness:** NO
- **Trace Data:** HLR-OSP-001, HLR-OSP-004
- **Verification Method:** Test
