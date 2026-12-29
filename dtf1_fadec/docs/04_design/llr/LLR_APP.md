# DTF-1 EEC Uygulama Yazılımı: APP Modülü Alt Seviye Gereksinimleri (LLR)

| Doküman no | Sürüm | Tarih | DO-178C | Kontrol kategorisi |
|---|---|---|---|---|
| DTF1-LLR-APP | 1.0 | 2026-12-30 | 11.10 | CC1 |

| Hazırlayan | Bağımsız gözden geçirme | Onay |
|---|---|---|
| Claude (yapay zekâ) | Yapılmadı (açık) | Yapılmadı (açık) |

## 1. MODULE DESCRIPTION

Uygulama yazılımının giriş noktaları. Diğer modülleri sırayla çağırır, arıza sözcüğünü oluşturur ve çıktıları yazar.

| Source files | Header files |
|---|---|
| `eec_app.c` | `eec_app.h` |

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

### eecApp\_t

- **Type Name:** `eecApp_t (struct)`
- **Type Description:** Memory of the whole application software of one channel
- **File:** `eec_app.h`

**Data Members**

| Data Member Name | Data Member Type | Data Member Valid Range | Data Member Description |
|---|---|---|---|
| `signals` | `signalState_t[SIGNAL_COUNT]` | See signalState\_t | Signal selection |
| `overspeed` | `overspeed_t` | See overspeed\_t | Overspeed protection |
| `mode` | `modeState_t` | See modeState\_t | Engine mode |
| `fuel` | `fuelState_t` | See fuelState\_t | Fuel control |
| `ownData` | `channelData_t` | See channelData\_t | Data sent to the other channel in the last cycle |
| `isChannelA` | `bool` | false, true | This is channel A |
| `isFuelValveFaulty` | `bool` | false, true | The fuel valve did not follow since the last MODE\_OFF |

## 4. DATA DICTIONARY

This section describes global data dictionary and module function data dictionary.

### 4.1 GLOBAL DATA DICTIONARY

This module does not define any global data.

### 4.2 MODULE FUNCTIONS DATA DICTIONARY

#### faultBit

- **Function Name:** `faultBit`
- **Function Description:** Returns one bit of the fault word.
- **Linkage:** Internal

**Function Parameters**

| Parameter Name | Parameter Type | Direction | Parameter Valid Range | Parameter Description |
|---|---|---|---|---|
| `bit` | `uint32_t` | in | 0 .. 23 | number of the bit |
| `isFaulty` | `bool` | in | false, true | the fault is present |

- **Local Data:** None

- **Return Value Type:** `uint32_t`
- **Return Value Description:** 0 if the fault is not present, otherwise a word in which only this bit is set

#### collectFaults

- **Function Name:** `collectFaults`
- **Function Description:** Collects the faults of this cycle.
- **Linkage:** Internal

**Function Parameters**

| Parameter Name | Parameter Type | Direction | Parameter Valid Range | Parameter Description |
|---|---|---|---|---|
| `app` | `eecApp_t *` | in/out | Not NULL | memory of the application software |
| `inputs` | `const eecInputs_t *` | in | Not NULL | inputs of this cycle |
| `signals` | `const sample_t[SIGNAL_COUNT]` | in | SIGNAL\_COUNT elements | selected signals |

**Local Data**

| Local Data Name | Local Data Type | Local Data Valid Range | Local Data Description |
|---|---|---|---|
| `isTestMissing` | `const bool` | false, true | The protection was not tested |
| `faults` | `uint32_t` | 0 .. 0x00FFFFFF | Fault word |
| `i` | `uint32_t` | 0 .. SIGNAL\_COUNT | Loop counter |
| `j` | `uint32_t` | 0 .. SENSOR\_COUNT | Loop counter |

- **Return Value Type:** `uint32_t`
- **Return Value Description:** fault word, see FAULT\_BIT\_x

#### eecAppInit

- **Function Name:** `eecAppInit`
- **Function Description:** Prepares the application software. Is called once after power-up.
- **Linkage:** External

**Function Parameters**

| Parameter Name | Parameter Type | Direction | Parameter Valid Range | Parameter Description |
|---|---|---|---|---|
| `app` | `eecApp_t *` | out | Not NULL | memory of the application software |
| `isChannelA` | `bool` | in | false, true | channel identification from the wiring |

- **Local Data:** None

- **Return Value:** None

#### eecAppStep

- **Function Name:** `eecAppStep`
- **Function Description:** Does one cycle of the application software. Is called every 10 ms.
- **Linkage:** External

**Function Parameters**

| Parameter Name | Parameter Type | Direction | Parameter Valid Range | Parameter Description |
|---|---|---|---|---|
| `app` | `eecApp_t *` | in/out | Not NULL | memory of the application software |
| `inputs` | `const eecInputs_t *` | in | Not NULL | inputs of this cycle |
| `outputs` | `eecOutputs_t *` | out | Not NULL | outputs of this cycle |

**Local Data**

| Local Data Name | Local Data Type | Local Data Valid Range | Local Data Description |
|---|---|---|---|
| `signals` | `sample_t[SIGNAL_COUNT]` | See sample\_t | Selected signals |
| `commands` | `modeCommands_t` | See modeCommands\_t | On/off commands |
| `fuelFlow` | `float32_t` | 0.0 .. 600.0 | Fuel metering valve command, kg/h |
| `health` | `channelHealth_t` | HEALTH\_GOOD .. HEALTH\_FAILED | Health of this channel |
| `isInControl` | `bool` | false, true | This channel drives the actuators |
| `isFollowing` | `bool` | false, true | The other channel is in control and its data are valid |
| `isTripped` | `bool` | false, true | Trip of the overspeed protection |
| `modeInputs` | `const modeInputs_t` | See modeInputs\_t | Conditions of the mode transitions |

- **Return Value:** None

<!-- llrgen: end -->

## 5. MODULE REQUIREMENTS

### LLR-APP-001

- **Requirement ID:** `LLR-APP-001`
- **Requirement Type:** Functional, Safety
- **Requirement Description:** `eecAppInit` dört modülün durumunu hazırlar (`signalInit`, `overspeedInit`, `modeInit`, `fuelInit`), `ownData` değerlerini HEALTH_FAILED, MODE_OFF, 0, false, false, ABORT_NONE yapar, `isChannelA` değerini saklar ve `isFuelValveFaulty` değerini false yapar.
- **Applies To:** AS (DTF1-AS-0100)
- **Is Derived:** NO
- **Rationale / Justification:** –
- **Is Robustness:** NO
- **Trace Data:** HLR-GEN-002, HLR-SIG-012
- **Verification Method:** Test

### LLR-APP-002

- **Requirement ID:** `LLR-APP-002`
- **Requirement Type:** Functional, Safety
- **Requirement Description:** `eecAppStep` şu sırayı uygular: sinyal seçimi, aşırı devir koruması (ham `sensors` ile), arıza sözcüğü, sağlık, kanal kararı, mod, yakıt, çıktılar. Sinyal seçiminin `isEngineOff` ve korumanın `mode` girdisi bir önceki çevrimin modudur.
- **Applies To:** AS (DTF1-AS-0100)
- **Is Derived:** NO
- **Rationale / Justification:** Yeni mod, sinyaller seçilmeden hesaplanamaz.
- **Is Robustness:** NO
- **Trace Data:** HLR-GEN-001, HLR-SIG-001, HLR-OSP-003
- **Verification Method:** Test

### LLR-APP-003

- **Requirement ID:** `LLR-APP-003`
- **Requirement Type:** Functional, Safety
- **Requirement Description:** `isFuelValveFaulty`, bir önceki çevrimin modu MODE_OFF ise önce false yapılır. Ardından `isFuelValveOk` false ise true yapılır.
- **Applies To:** AS (DTF1-AS-0100)
- **Is Derived:** NO
- **Rationale / Justification:** –
- **Is Robustness:** NO
- **Trace Data:** HLR-CHN-011
- **Verification Method:** Test

### LLR-APP-004

- **Requirement ID:** `LLR-APP-004`
- **Requirement Type:** Functional
- **Requirement Description:** `faults`, her çevrimde DTF1-SRD Tablo D-1'e göre yeniden oluşturulur. 20. bit, bir önceki çevrimin modu MODE_TEST'ten büyük ve `isTestPassed` false ise 1 olur.
- **Applies To:** AS (DTF1-AS-0100)
- **Is Derived:** NO
- **Rationale / Justification:** –
- **Is Robustness:** NO
- **Trace Data:** HLR-STA-001
- **Verification Method:** Test

### LLR-APP-005

- **Requirement ID:** `LLR-APP-005`
- **Requirement Type:** Functional, Safety
- **Requirement Description:** LLR-APP-006 uygulanmıyorsa mod `modeUpdate` ile hesaplanır. `isChannelFailed`, sağlık HEALTH_FAILED ise true olur.
- **Applies To:** AS (DTF1-AS-0100)
- **Is Derived:** NO
- **Rationale / Justification:** –
- **Is Robustness:** NO
- **Trace Data:** HLR-CHN-009, HLR-MOD-011
- **Verification Method:** Test

### LLR-APP-006

- **Requirement ID:** `LLR-APP-006`
- **Requirement Type:** Functional, Safety
- **Requirement Description:** Kanal kontrolde değil, `isCrossDataValid` ve `crossData.isInControl` true ve sağlık HEALTH_FAILED değilse mod ve durdurma nedeni `modeTrack` ile `crossData` değerlerine getirilir.
- **Applies To:** AS (DTF1-AS-0100)
- **Is Derived:** NO
- **Rationale / Justification:** –
- **Is Robustness:** NO
- **Trace Data:** HLR-CHN-008, HLR-MOD-012
- **Verification Method:** Test

### LLR-APP-007

- **Requirement ID:** `LLR-APP-007`
- **Requirement Type:** Functional
- **Requirement Description:** Kanal kontroldeyse yakıt komutu `fuelUpdate` ile, bu çevrimde hesaplanan mod kullanılarak hesaplanır.
- **Applies To:** AS (DTF1-AS-0100)
- **Is Derived:** NO
- **Rationale / Justification:** –
- **Is Robustness:** NO
- **Trace Data:** HLR-GEN-001, HLR-FUE-004
- **Verification Method:** Test

### LLR-APP-008

- **Requirement ID:** `LLR-APP-008`
- **Requirement Type:** Functional, Safety
- **Requirement Description:** Kanal kontrolde değilse `fuelTrack` çağrılır. Değer, `isCrossDataValid` ve `crossData.isInControl` true ise `crossData.fuelFlow`, değilse kanalın kendi son yakıt komutudur.
- **Applies To:** AS (DTF1-AS-0100)
- **Is Derived:** NO
- **Rationale / Justification:** –
- **Is Robustness:** NO
- **Trace Data:** HLR-CHN-008, HLR-CHN-009
- **Verification Method:** Test

### LLR-APP-009

- **Requirement ID:** `LLR-APP-009`
- **Requirement Type:** Functional, Safety
- **Requirement Description:** Kanal kontroldeyse yakıt kesme valfi, ateşleme ve starter komutları `modeGetCommands` ile, yakıt debisi yakıt kontrolünün komutuyla verilir. Kontrolde değilse üç komut false, yakıt debisi 0 olur.
- **Applies To:** AS (DTF1-AS-0100)
- **Is Derived:** NO
- **Rationale / Justification:** –
- **Is Robustness:** NO
- **Trace Data:** HLR-STA-002, HLR-MOD-001
- **Verification Method:** Test

### LLR-APP-010

- **Requirement ID:** `LLR-APP-010`
- **Requirement Type:** Functional, Safety
- **Requirement Description:** `isOverspeedCoilOn`, `overspeedUpdate` fonksiyonunun sonucudur ve kanalın kontrolde olmasına bağlı değildir.
- **Applies To:** AS (DTF1-AS-0100)
- **Is Derived:** NO
- **Rationale / Justification:** –
- **Is Robustness:** NO
- **Trace Data:** HLR-STA-003, HLR-OSP-003
- **Verification Method:** Test

### LLR-APP-011

- **Requirement ID:** `LLR-APP-011`
- **Requirement Type:** Interface
- **Requirement Description:** `ownData` bu çevrimin sağlığını, modunu, durdurma nedenini, yakıt komutunu, kontrol kararını ve `isReceiving` olarak `isCrossDataValid` değerini taşır.
- **Applies To:** AS (DTF1-AS-0100)
- **Is Derived:** NO
- **Rationale / Justification:** –
- **Is Robustness:** NO
- **Trace Data:** HLR-STA-004, HLR-STA-005
- **Verification Method:** Test
