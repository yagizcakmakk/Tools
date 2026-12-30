# DTF-1 EEC Uygulama Yazılımı: CHANNEL Modülü Alt Seviye Gereksinimleri (LLR)

| Doküman no | Sürüm | Tarih | DO-178C | Kontrol kategorisi |
|---|---|---|---|---|
| DTF1-LLR-CHANNEL | 1.3 | 2026-12-30 | 11.10 | CC1 |

| Hazırlayan | Bağımsız gözden geçirme | Onay |
|---|---|---|
| Claude (yapay zekâ) | Yapılmadı (açık) | Yapılmadı (açık) |

## 1. MODULE DESCRIPTION

Kanalın sağlığı ve hangi kanalın eyleyicileri süreceği kararı. Durum tutmaz.

| Source files | Header files |
|---|---|
| `channel_control.c` | `channel_control.h` |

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

This module does not define any types.

## 4. DATA DICTIONARY

This section describes global data dictionary and module function data dictionary.

### 4.1 GLOBAL DATA DICTIONARY

| Data Name | Data Type | Initial Value | Data Range | Description |
|---|---|---|---|---|
| `FAILED_FAULTS` | `define` | `(0x00400C00U)` | Constant | Faults of HEALTH\_FAILED: platform, N1 lost, N2 lost |
| `VALVE_FAULT` | `define` | `(0x00800000U)` | Constant | Fault of HEALTH\_VALVE\_FAULT: fuel valve |
| `DEGRADED_FAULTS` | `define` | `(0x00000155U)` | Constant | Faults of HEALTH\_DEGRADED: own sensors. The other channel sends the samples of its sensors, so this channel can still control |

### 4.2 MODULE FUNCTIONS DATA DICTIONARY

#### channelFindHealth

- **Function Name:** `channelFindHealth`
- **Function Description:** Derives the health of this channel from its fault word.
- **Linkage:** External

**Function Parameters**

| Parameter Name | Parameter Type | Direction | Parameter Valid Range | Parameter Description |
|---|---|---|---|---|
| `faults` | `uint32_t` | in | 0 .. 0x00FFFFFF | fault word, see FAULT\_BIT\_x |

**Local Data**

| Local Data Name | Local Data Type | Local Data Valid Range | Local Data Description |
|---|---|---|---|
| `health` | `channelHealth_t` | HEALTH\_GOOD .. HEALTH\_FAILED | Health of this channel |

- **Return Value Type:** `channelHealth_t`
- **Return Value Description:** HEALTH\_GOOD, HEALTH\_DEGRADED, HEALTH\_VALVE\_FAULT or HEALTH\_FAILED

#### channelDecide

- **Function Name:** `channelDecide`
- **Function Description:** Decides whether this channel drives the actuators. Both channels compare the same data, those of the last cycle, so their decisions fit together. If the CCDL fails in one or both directions, both channels use only the wired discretes.
- **Linkage:** External

**Function Parameters**

| Parameter Name | Parameter Type | Direction | Parameter Valid Range | Parameter Description |
|---|---|---|---|---|
| `ownData` | `const channelData_t *` | in | Not NULL | data that this channel sent in the last cycle |
| `health` | `channelHealth_t` | in | HEALTH\_GOOD .. HEALTH\_FAILED | health of this channel in this cycle |
| `isChannelA` | `bool` | in | false, true | this is channel A |
| `inputs` | `const eecInputs_t *` | in | Not NULL | inputs of this cycle, the data of the other channel are used |

**Local Data**

| Local Data Name | Local Data Type | Local Data Valid Range | Local Data Description |
|---|---|---|---|
| `isLinkOk` | `const bool` | false, true | CCDL works in both directions |
| `isOtherActive` | `const bool` | false, true | The other channel drives the actuators |
| `isActive` | `bool` | false, true | Decision of this cycle |

- **Return Value Type:** `bool`
- **Return Value Description:** true if this channel drives the actuators

<!-- llrgen: end -->

## 5. MODULE REQUIREMENTS

### LLR-CHANNEL-001

- **Requirement ID:** `LLR-CHANNEL-001`
- **Requirement Type:** Functional, Safety
- **Requirement Description:** `channelFindHealth`, `faults` içinde 10, 11 ya da 22. bitlerden biri 1 ise HEALTH_FAILED döndürür. Değilse 23. bit 1 ise HEALTH_VALVE_FAULT, o da değilse 0, 2, 4, 6 ya da 8. bitlerden biri 1 ise HEALTH_DEGRADED, aksi halde HEALTH_GOOD döndürür.
- **Applies To:** AS (DTF1-AS-0103)
- **Is Derived:** NO
- **Rationale / Justification:** 10 ve 11: N1, N2 kaybolmuş. 22: platform. 0, 2, 4, 6, 8: kendi algılayıcıları. 23: yakıt valfi.
- **Is Robustness:** NO
- **Trace Data:** HLR-CHN-001
- **Verification Method:** Test

### LLR-CHANNEL-002

- **Requirement ID:** `LLR-CHANNEL-002`
- **Requirement Type:** Functional, Safety
- **Requirement Description:** CCDL, `isCrossDataValid` ve `crossData.isReceiving` true ise sağlamdır. Karşı kanalın kontrolde olup olmadığı CCDL sağlamsa `crossData.isInControl`, değilse `isCrossInControl` değerinden alınır.
- **Applies To:** AS (DTF1-AS-0103)
- **Is Derived:** NO
- **Rationale / Justification:** –
- **Is Robustness:** YES
- **Trace Data:** HLR-CHN-006, HLR-CHN-007
- **Verification Method:** Test

### LLR-CHANNEL-003

- **Requirement ID:** `LLR-CHANNEL-003`
- **Requirement Type:** Functional, Safety
- **Requirement Description:** `health` HEALTH_FAILED ise `channelDecide` false döndürür. Bu kural diğerlerinden önceliklidir.
- **Applies To:** AS (DTF1-AS-0103)
- **Is Derived:** NO
- **Rationale / Justification:** –
- **Is Robustness:** NO
- **Trace Data:** HLR-CHN-002
- **Verification Method:** Test

### LLR-CHANNEL-004

- **Requirement ID:** `LLR-CHANNEL-004`
- **Requirement Type:** Functional, Safety
- **Requirement Description:** CCDL sağlamsa ve `ownData->health` ile `crossData.health` farklıysa sonuç, `ownData->health` daha küçükse true, daha büyükse false olur.
- **Applies To:** AS (DTF1-AS-0103)
- **Is Derived:** NO
- **Rationale / Justification:** İki kanal da bir önceki çevrimin aynı iki değerini karşılaştırır, bu yüzden kararları birbirine uyar.
- **Is Robustness:** NO
- **Trace Data:** HLR-CHN-003
- **Verification Method:** Test

### LLR-CHANNEL-005

- **Requirement ID:** `LLR-CHANNEL-005`
- **Requirement Type:** Functional, Safety
- **Requirement Description:** LLR-CHANNEL-003 ve 004 uygulanmıyorsa A kanalında sonuç, `ownData->isInControl` true ise ya da karşı kanal kontrolde değilse true olur.
- **Applies To:** AS (DTF1-AS-0103)
- **Is Derived:** NO
- **Rationale / Justification:** –
- **Is Robustness:** NO
- **Trace Data:** HLR-CHN-004, HLR-CHN-005, HLR-CHN-013
- **Verification Method:** Test

### LLR-CHANNEL-006

- **Requirement ID:** `LLR-CHANNEL-006`
- **Requirement Type:** Functional, Safety
- **Requirement Description:** LLR-CHANNEL-003 ve 004 uygulanmıyorsa ve CCDL sağlamsa B kanalında sonuç, `ownData->isInControl` true ve karşı kanal kontrolde değilse true olur.
- **Applies To:** AS (DTF1-AS-0103)
- **Is Derived:** NO
- **Rationale / Justification:** –
- **Is Robustness:** NO
- **Trace Data:** HLR-CHN-004, HLR-CHN-005
- **Verification Method:** Test

### LLR-CHANNEL-007

- **Requirement ID:** `LLR-CHANNEL-007`
- **Requirement Type:** Functional, Safety
- **Requirement Description:** CCDL sağlam değilse B kanalında sonuç, karşı kanal kontrolde değilse true olur.
- **Applies To:** AS (DTF1-AS-0103)
- **Is Derived:** NO
- **Rationale / Justification:** –
- **Is Robustness:** NO
- **Trace Data:** HLR-CHN-007, HLR-CHN-013
- **Verification Method:** Test
