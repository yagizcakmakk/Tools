# DTF-1 EEC Uygulama Yazılımı: MODE Modülü Alt Seviye Gereksinimleri (LLR)

| Doküman no | Sürüm | Tarih | DO-178C | Kontrol kategorisi |
|---|---|---|---|---|
| DTF1-LLR-MODE | 1.2 | 2026-12-30 | 11.10 | CC1 |

| Hazırlayan | Bağımsız gözden geçirme | Onay |
|---|---|---|
| Claude (yapay zekâ) | Yapılmadı (açık) | Yapılmadı (açık) |

## 1. MODULE DESCRIPTION

Motorun modu: çalıştırma sırası, çalışma, koruma amaçlı durdurma ve moda bağlı açma kapama komutları.

| Source files | Header files |
|---|---|
| `engine_mode.c` | `engine_mode.h` |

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

### startPhase\_t

- **Type Name:** `startPhase_t (struct)`
- **Type Description:** End conditions of a start phase
- **File:** `engine_mode.c`

**Data Members**

| Data Member Name | Data Member Type | Data Member Valid Range | Data Member Description |
|---|---|---|---|
| `nextMode` | `engineMode_t` | MODE\_CRANK .. MODE\_RUN | Mode after the phase |
| `cyclesMax` | `uint32_t` | 1 .. 6000 | Longest duration in cycles |
| `timeoutReason` | `abortReason_t` | ABORT\_TEST .. ABORT\_HUNG | Abort reason if the phase takes longer |

### modeState\_t

- **Type Name:** `modeState_t (struct)`
- **Type Description:** Memory of the engine mode
- **File:** `engine_mode.h`

**Data Members**

| Data Member Name | Data Member Type | Data Member Valid Range | Data Member Description |
|---|---|---|---|
| `mode` | `engineMode_t` | MODE\_OFF .. MODE\_ABORT | Current mode |
| `abortReason` | `abortReason_t` | ABORT\_NONE .. ABORT\_BAD\_MODE | Reason of the last abort, cleared by the next start |
| `cycles` | `uint32_t` | 0 .. 6000 | Cycles in the current start phase |
| `ittAtLight` | `float32_t` | -60.0 .. 1200.0 | ITT when the fuel was opened, degC |

### modeInputs\_t

- **Type Name:** `modeInputs_t (struct)`
- **Type Description:** Conditions for the mode transitions of one cycle, in addition to the signals
- **File:** `engine_mode.h`

**Data Members**

| Data Member Name | Data Member Type | Data Member Valid Range | Data Member Description |
|---|---|---|---|
| `isMasterOn` | `bool` | false, true | Engine master switch |
| `isInControl` | `bool` | false, true | This channel drives the actuators |
| `isChannelFailed` | `bool` | false, true | This channel is not able to control the engine |
| `isOverspeedTripped` | `bool` | false, true | Trip command of the overspeed protection |
| `isTestPassed` | `bool` | false, true | The overspeed protection test was passed |

### modeCommands\_t

- **Type Name:** `modeCommands_t (struct)`
- **Type Description:** On/off commands that belong to a mode
- **File:** `engine_mode.h`

**Data Members**

| Data Member Name | Data Member Type | Data Member Valid Range | Data Member Description |
|---|---|---|---|
| `isFuelValveOpen` | `bool` | false, true | Shut-off valve |
| `isIgnitionOn` | `bool` | false, true | Ignition exciter |
| `isStarterOn` | `bool` | false, true | Starter |

## 4. DATA DICTIONARY

This section describes global data dictionary and module function data dictionary.

### 4.1 GLOBAL DATA DICTIONARY

| Data Name | Data Type | Initial Value | Data Range | Description |
|---|---|---|---|---|
| `TEST_CYCLES_MAX` | `define` | `(50U)` | Constant | Longest overspeed protection test: 0.5 s |
| `CRANK_CYCLES_MAX` | `define` | `(2000U)` | Constant | Longest cranking until the light-off speed: 20 s |
| `LIGHT_CYCLES_MAX` | `define` | `(1000U)` | Constant | Longest wait for light-off: 10 s |
| `ACCEL_CYCLES_MAX` | `define` | `(6000U)` | Constant | Longest acceleration to idle: 60 s |
| `N2_BEGIN_MAX` | `define` | `(50.0F)` | Constant | N2 up to which a start begins, %. The starter must not engage at a higher speed |
| `ITT_BEGIN_MAX` | `define` | `(250.0F)` | Constant | ITT up to which a start begins, degC. The light-off cannot be seen in a hotter engine |
| `N2_LIGHT` | `define` | `(20.0F)` | Constant | N2 that is needed for light-off, % |
| `N2_RUN` | `define` | `(58.0F)` | Constant | N2 at which the start is complete, starter and ignition are switched off, % |
| `N2_FLAMEOUT` | `define` | `(50.0F)` | Constant | N2 below which the engine does not sustain itself, % |
| `ITT_LIGHT_RISE` | `define` | `(50.0F)` | Constant | ITT rise that shows light-off, degC |
| `ITT_START_LIMIT` | `define` | `(600.0F)` | Constant | Largest ITT during a start, degC |
| `testPhase` | `static const startPhase_t` | `{ MODE_CRANK, TEST_CYCLES_MAX, ABORT_TEST }` | Defined in the type description | MODE\_TEST |
| `crankPhase` | `static const startPhase_t` | `{ MODE_LIGHT, CRANK_CYCLES_MAX, ABORT_CRANK }` | Defined in the type description | MODE\_CRANK |
| `lightPhase` | `static const startPhase_t` | `{ MODE_ACCEL, LIGHT_CYCLES_MAX, ABORT_LIGHT }` | Defined in the type description | MODE\_LIGHT |
| `accelPhase` | `static const startPhase_t` | `{ MODE_RUN, ACCEL_CYCLES_MAX, ABORT_HUNG }` | Defined in the type description | MODE\_ACCEL |

### 4.2 MODULE FUNCTIONS DATA DICTIONARY

#### enterMode

- **Function Name:** `enterMode`
- **Function Description:** Changes the mode and restarts the cycle count.
- **Linkage:** Internal

**Function Parameters**

| Parameter Name | Parameter Type | Direction | Parameter Valid Range | Parameter Description |
|---|---|---|---|---|
| `state` | `modeState_t *` | in/out | Not NULL | memory of the engine mode |
| `mode` | `engineMode_t` | in | MODE\_OFF .. MODE\_ABORT | new mode |

- **Local Data:** None

- **Return Value:** None

#### abortEngine

- **Function Name:** `abortEngine`
- **Function Description:** Goes to MODE\_ABORT and stores the reason.
- **Linkage:** Internal

**Function Parameters**

| Parameter Name | Parameter Type | Direction | Parameter Valid Range | Parameter Description |
|---|---|---|---|---|
| `state` | `modeState_t *` | in/out | Not NULL | memory of the engine mode |
| `reason` | `abortReason_t` | in | ABORT\_TEST .. ABORT\_BAD\_MODE | reason of the abort |

- **Local Data:** None

- **Return Value:** None

#### runStartPhase

- **Function Name:** `runStartPhase`
- **Function Description:** Does one cycle of a start phase: goes on, ends or aborts it.
- **Linkage:** Internal

**Function Parameters**

| Parameter Name | Parameter Type | Direction | Parameter Valid Range | Parameter Description |
|---|---|---|---|---|
| `state` | `modeState_t *` | in/out | Not NULL | memory of the engine mode |
| `itt` | `const sample_t *` | in | See sample\_t | selected ITT |
| `phase` | `const startPhase_t *` | in | Not NULL | end conditions of the phase |
| `isDone` | `bool` | in | false, true | the aim of the phase is reached |

- **Local Data:** None

- **Return Value:** None

#### runMode

- **Function Name:** `runMode`
- **Function Description:** Does one cycle of a start phase or of MODE\_RUN.
- **Linkage:** Internal

**Function Parameters**

| Parameter Name | Parameter Type | Direction | Parameter Valid Range | Parameter Description |
|---|---|---|---|---|
| `state` | `modeState_t *` | in/out | Not NULL | memory of the engine mode |
| `itt` | `const sample_t *` | in | See sample\_t | selected ITT |
| `n2` | `float32_t` | in | 0.0 .. 130.0 | selected N2, % |
| `isTestPassed` | `bool` | in | false, true | the overspeed protection passed its test in this start |

- **Local Data:** None

- **Return Value:** None

#### modeInit

- **Function Name:** `modeInit`
- **Function Description:** Sets MODE\_OFF.
- **Linkage:** External

**Function Parameters**

| Parameter Name | Parameter Type | Direction | Parameter Valid Range | Parameter Description |
|---|---|---|---|---|
| `state` | `modeState_t *` | out | Not NULL | memory of the engine mode |

- **Local Data:** None

- **Return Value:** None

#### modeUpdate

- **Function Name:** `modeUpdate`
- **Function Description:** Does the mode transitions of one cycle.
- **Linkage:** External

**Function Parameters**

| Parameter Name | Parameter Type | Direction | Parameter Valid Range | Parameter Description |
|---|---|---|---|---|
| `state` | `modeState_t *` | in/out | Not NULL | memory of the engine mode |
| `signals` | `const sample_t[SIGNAL_COUNT]` | in | SIGNAL\_COUNT elements | selected signals |
| `inputs` | `const modeInputs_t *` | in | Not NULL | other conditions |

**Local Data**

| Local Data Name | Local Data Type | Local Data Valid Range | Local Data Description |
|---|---|---|---|
| `itt` | `const sample_t *` | See sample\_t | Selected ITT |

- **Return Value:** None

#### modeTrack

- **Function Name:** `modeTrack`
- **Function Description:** Follows the channel in control.
- **Linkage:** External

**Function Parameters**

| Parameter Name | Parameter Type | Direction | Parameter Valid Range | Parameter Description |
|---|---|---|---|---|
| `state` | `modeState_t *` | in/out | Not NULL | memory of the engine mode |
| `crossData` | `const channelData_t *` | in | Not NULL | data of the channel in control, mode and abort reason are taken over |
| `itt` | `float32_t` | in | -60.0 .. 1200.0 | selected ITT, degC |

- **Local Data:** None

- **Return Value:** None

#### modeGetCommands

- **Function Name:** `modeGetCommands`
- **Function Description:** Returns the on/off commands of a mode.
- **Linkage:** External

**Function Parameters**

| Parameter Name | Parameter Type | Direction | Parameter Valid Range | Parameter Description |
|---|---|---|---|---|
| `mode` | `engineMode_t` | in | MODE\_OFF .. MODE\_ABORT | current engine mode |

**Local Data**

| Local Data Name | Local Data Type | Local Data Valid Range | Local Data Description |
|---|---|---|---|
| `commands` | `modeCommands_t` | See modeCommands\_t | Commands of the mode |

- **Return Value Type:** `modeCommands_t`
- **Return Value Description:** commands of shut-off valve, ignition and starter

<!-- llrgen: end -->

## 5. MODULE REQUIREMENTS

### LLR-MODE-001

- **Requirement ID:** `LLR-MODE-001`
- **Requirement Type:** Functional, Safety
- **Requirement Description:** `modeInit`, modu MODE_OFF, `abortReason` değerini ABORT_NONE, `cycles` ve `ittAtLight` değerlerini 0 yapar.
- **Applies To:** AS (DTF1-AS-0102)
- **Is Derived:** NO
- **Rationale / Justification:** –
- **Is Robustness:** NO
- **Trace Data:** HLR-GEN-002
- **Verification Method:** Test

### LLR-MODE-002

- **Requirement ID:** `LLR-MODE-002`
- **Requirement Type:** Functional, Safety
- **Requirement Description:** `isMasterOn` false ise yeni mod, önceki modun ne olduğuna bakılmadan MODE_OFF olur. `abortReason` değişmez.
- **Applies To:** AS (DTF1-AS-0102)
- **Is Derived:** NO
- **Rationale / Justification:** –
- **Is Robustness:** NO
- **Trace Data:** HLR-MOD-002, HLR-MOD-015
- **Verification Method:** Test

### LLR-MODE-003

- **Requirement ID:** `LLR-MODE-003`
- **Requirement Type:** Functional
- **Requirement Description:** MODE_OFF'ta `isMasterOn`, `isInControl` ve ITT'nin `isValid` değeri true, ITT en çok ITT_BEGIN_MAX ve N2 en çok N2_BEGIN_MAX ise mod MODE_TEST, `abortReason` ABORT_NONE olur. Aksi halde mod MODE_OFF kalır.
- **Applies To:** AS (DTF1-AS-0102)
- **Is Derived:** NO
- **Rationale / Justification:** –
- **Is Robustness:** NO
- **Trace Data:** HLR-MOD-003, HLR-MOD-015
- **Verification Method:** Test

### LLR-MODE-004

- **Requirement ID:** `LLR-MODE-004`
- **Requirement Type:** Functional, Safety
- **Requirement Description:** MODE_OFF ve MODE_ABORT dışında `isChannelFailed` true ise mod MODE_ABORT, `abortReason` ABORT_NO_CONTROL olur.
- **Applies To:** AS (DTF1-AS-0102)
- **Is Derived:** NO
- **Rationale / Justification:** –
- **Is Robustness:** NO
- **Trace Data:** HLR-MOD-011
- **Verification Method:** Test

### LLR-MODE-005

- **Requirement ID:** `LLR-MODE-005`
- **Requirement Type:** Functional, Safety
- **Requirement Description:** MODE_OFF, MODE_TEST ve MODE_ABORT dışında `isOverspeedTripped` true ise mod MODE_ABORT, `abortReason` ABORT_OVERSPEED olur.
- **Applies To:** AS (DTF1-AS-0102)
- **Is Derived:** NO
- **Rationale / Justification:** –
- **Is Robustness:** NO
- **Trace Data:** HLR-MOD-010
- **Verification Method:** Test

### LLR-MODE-006

- **Requirement ID:** `LLR-MODE-006`
- **Requirement Type:** Functional, Safety
- **Requirement Description:** MODE_TEST'e girildikten sonraki 50. çağrıda `isTestPassed` true ise mod MODE_CRANK olur. `isTestPassed` daha önce true olsa da mod erken değişmez.
- **Applies To:** AS (DTF1-AS-0102)
- **Is Derived:** NO
- **Rationale / Justification:** Sınama süresi sabittir. Yedek kanal da kendi bobinini bu süre içinde sınar.
- **Is Robustness:** NO
- **Trace Data:** HLR-MOD-004
- **Verification Method:** Test

### LLR-MODE-007

- **Requirement ID:** `LLR-MODE-007`
- **Requirement Type:** Functional
- **Requirement Description:** MODE_CRANK'te her çağrıda `ittAtLight`, o çevrimin ITT değeri olur. N2 en az 20,0 ise mod MODE_LIGHT olur.
- **Applies To:** AS (DTF1-AS-0102)
- **Is Derived:** NO
- **Rationale / Justification:** –
- **Is Robustness:** NO
- **Trace Data:** HLR-MOD-005, HLR-MOD-006
- **Verification Method:** Test

### LLR-MODE-008

- **Requirement ID:** `LLR-MODE-008`
- **Requirement Type:** Functional, Safety
- **Requirement Description:** MODE_LIGHT'ta ITT en az `ittAtLight` + 50,0 ise mod MODE_ACCEL olur.
- **Applies To:** AS (DTF1-AS-0102)
- **Is Derived:** NO
- **Rationale / Justification:** –
- **Is Robustness:** NO
- **Trace Data:** HLR-MOD-006
- **Verification Method:** Test

### LLR-MODE-009

- **Requirement ID:** `LLR-MODE-009`
- **Requirement Type:** Functional
- **Requirement Description:** MODE_ACCEL'de N2 en az 58,0 ise mod MODE_RUN olur.
- **Applies To:** AS (DTF1-AS-0102)
- **Is Derived:** NO
- **Rationale / Justification:** –
- **Is Robustness:** NO
- **Trace Data:** HLR-MOD-007
- **Verification Method:** Test

### LLR-MODE-010

- **Requirement ID:** `LLR-MODE-010`
- **Requirement Type:** Functional, Safety
- **Requirement Description:** MODE_TEST, MODE_CRANK, MODE_LIGHT ve MODE_ACCEL'de ITT'nin `isValid` değeri false ya da `value` değeri 600,0'dan büyükse mod MODE_ABORT, `abortReason` ABORT_HOT olur.
- **Applies To:** AS (DTF1-AS-0102)
- **Is Derived:** NO
- **Rationale / Justification:** –
- **Is Robustness:** YES
- **Trace Data:** HLR-MOD-008
- **Verification Method:** Test

### LLR-MODE-011

- **Requirement ID:** `LLR-MODE-011`
- **Requirement Type:** Functional, Safety
- **Requirement Description:** Bir çalıştırma modu, girildikten sonraki n. çağrıda sona ermezse mod MODE_ABORT olur. MODE_TEST: n = 50, ABORT_TEST. MODE_CRANK: n = 2000, ABORT_CRANK. MODE_LIGHT: n = 1000, ABORT_LIGHT. MODE_ACCEL: n = 6000, ABORT_HUNG.
- **Applies To:** AS (DTF1-AS-0102)
- **Is Derived:** NO
- **Rationale / Justification:** –
- **Is Robustness:** NO
- **Trace Data:** HLR-MOD-004, HLR-MOD-005, HLR-MOD-006, HLR-MOD-007
- **Verification Method:** Test

### LLR-MODE-012

- **Requirement ID:** `LLR-MODE-012`
- **Requirement Type:** Functional, Safety
- **Requirement Description:** MODE_RUN'da N2 50,0'dan küçükse mod MODE_ABORT, `abortReason` ABORT_FLAMEOUT olur. MODE_RUN'dan bunun, LLR-MODE-002, 004 ve 005'in dışında bir çıkış yoktur.
- **Applies To:** AS (DTF1-AS-0102)
- **Is Derived:** NO
- **Rationale / Justification:** –
- **Is Robustness:** NO
- **Trace Data:** HLR-MOD-009, HLR-MOD-013
- **Verification Method:** Test

### LLR-MODE-013

- **Requirement ID:** `LLR-MODE-013`
- **Requirement Type:** Safety
- **Requirement Description:** `mode` tanımlı yedi değerden biri değilse mod MODE_ABORT, `abortReason` ABORT_BAD_MODE olur.
- **Applies To:** AS (DTF1-AS-0102)
- **Is Derived:** NO
- **Rationale / Justification:** –
- **Is Robustness:** YES
- **Trace Data:** HLR-MOD-014
- **Verification Method:** Test

### LLR-MODE-014

- **Requirement ID:** `LLR-MODE-014`
- **Requirement Type:** Functional, Safety
- **Requirement Description:** MODE_ABORT'ta `isMasterOn` true iken `modeUpdate` ne modu ne de `abortReason` değerini değiştirir.
- **Applies To:** AS (DTF1-AS-0102)
- **Is Derived:** NO
- **Rationale / Justification:** –
- **Is Robustness:** NO
- **Trace Data:** HLR-MOD-012
- **Verification Method:** Test

### LLR-MODE-015

- **Requirement ID:** `LLR-MODE-015`
- **Requirement Type:** Functional, Safety
- **Requirement Description:** `modeTrack`, modu `crossData->mode`, `abortReason` değerini `crossData->abortReason` ve `cycles` değerini 0 yapar.
- **Applies To:** AS (DTF1-AS-0102)
- **Is Derived:** NO
- **Rationale / Justification:** –
- **Is Robustness:** NO
- **Trace Data:** HLR-CHN-008, HLR-CHN-012, HLR-MOD-015
- **Verification Method:** Test

### LLR-MODE-016

- **Requirement ID:** `LLR-MODE-016`
- **Requirement Type:** Functional, Safety
- **Requirement Description:** `modeTrack`, alınan mod MODE_LIGHT değilse `ittAtLight` değerini `itt` yapar; MODE_LIGHT ise değiştirmez.
- **Applies To:** AS (DTF1-AS-0102)
- **Is Derived:** NO
- **Rationale / Justification:** Kontrolü LIGHT modunda devralan kanal, yakıtın açıldığı andaki sıcaklığı bilmelidir.
- **Is Robustness:** NO
- **Trace Data:** HLR-CHN-008, HLR-MOD-006
- **Verification Method:** Test

### LLR-MODE-017

- **Requirement ID:** `LLR-MODE-017`
- **Requirement Type:** Functional, Safety
- **Requirement Description:** `modeGetCommands`, mod başına şu komutları verir. Tabloda olmayan her değerde üç komut da false olur.

| `mode` | `isFuelValveOpen` | `isIgnitionOn` | `isStarterOn` |
|---|---|---|---|
| MODE_CRANK | false | false | true |
| MODE_LIGHT | true | true | true |
| MODE_ACCEL | true | true | true |
| MODE_RUN | true | false | false |

- **Applies To:** AS (DTF1-AS-0102)
- **Is Derived:** NO
- **Rationale / Justification:** –
- **Is Robustness:** YES
- **Trace Data:** HLR-MOD-001
- **Verification Method:** Test

### LLR-MODE-018

- **Requirement ID:** `LLR-MODE-018`
- **Requirement Type:** Functional, Safety
- **Requirement Description:** `modeUpdate` bir çağrıda en çok bir mod değişikliği yapar. Birden çok koşul sağlanıyorsa sıradaki ilk LLR uygulanır: 002, 004, 005, 010, sonra modun kendi geçişi (003, 006 – 009, 012, 013), en son 011.
- **Applies To:** AS (DTF1-AS-0102)
- **Is Derived:** NO
- **Rationale / Justification:** –
- **Is Robustness:** NO
- **Trace Data:** HLR-MOD-002, HLR-MOD-008, HLR-MOD-010, HLR-MOD-011
- **Verification Method:** Test
