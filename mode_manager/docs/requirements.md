# Gereksinimler: ECU mod yönetimi

Aynı HLR'lerden iki ayrı LLR seti yazıldı. İkisi de aynı davranışı tanımlar ve aynı kodla karşılanır.

`modeManagerInit()` açılışta bir kez, `modeManagerUpdate()` her 10 ms'de bir çağrılır.

## HLR

| Requirement ID | Requirement Description |
|---|---|
| HLR-MODE-001 | ECU yazılımının Operational ve Maintenance olmak üzere iki modu olmalıdır. |
| HLR-MODE-002 | ECU yazılımı, açılıştan sonraki 5 saniye içinde Maintenance mesajını alırsa ve kutunun yerde olduğunu gösteren discrete giriş (weight on wheels, WOW) ON ise Maintenance moda geçmelidir. |
| HLR-MODE-003 | ECU yazılımı, HLR-MODE-002'deki iki koşul birlikte sağlanmazsa Operational modda çalışmaya devam etmelidir. |

## HLR'nin açık bıraktığı noktalar

LLR yazmak için aşağıdaki kararlar gerekti. HLR'de yazmadıkları için onay bekliyorlar.

| Konu | LLR'lerde seçilen |
|---|---|
| Pinin okunduğu an | Mesajın geldiği çağrı. Pin o anda OFF ise mesaj saklanmaz; pin sonradan ON olursa mesajın yeniden gönderilmesi gerekir. |
| Maintenance moddan çıkış | Yalnızca yeniden açılış. Pin OFF olsa bile mod değişmez. |
| 5 saniyenin başlangıcı | `modeManagerInit()` çağrısı. Enerji verildikten bu ana kadar geçen boot ve test süresi sayılmaz. |
| Çağrı periyodu | 10 ms. 5 saniye 500 çağrıdır, çözünürlük bir çağrıdır. |
| Mesajın ve pinin doğrulanması | Bu modülün dışında. Mesajın kimliği, içeriği ve pinin filtrelenmesi başka modüllerin işidir, bu modül hazır TRUE/FALSE bilgisi alır. |
| Bit hatası (SEU) koruması | Yok, çünkü HLR istemiyor. |

İlk iki karar türetilmiş gereksinim oldu (LLR-MODE_TXT-006 ve 007) ve sistem güvenlik değerlendirmesine iletilmelidir. Özellikle ikincisi önemli: kutu Maintenance moddayken uçak havalanırsa mod Maintenance kalır.

## Textual LLR

Bütün LLR'lerde: Requirement Type Functional, Applies To ECU yazılımı, Is Robustness NO, Verification Method Test.

| Requirement ID | Requirement Description | Is Derived | Trace Data |
|---|---|---|---|
| LLR-MODE_TXT-001 | `modeManagerInit()` fonksiyonu modu `MODE_OPERATIONAL` yapmalıdır. | NO | HLR-MODE-003 |
| LLR-MODE_TXT-002 | `modeManagerInit()` fonksiyonu kabul penceresini açmalıdır. Kabul penceresi, bu fonksiyondan sonraki ilk `MAINTENANCE_WINDOW_CALLS` (500) `modeManagerUpdate()` çağrısıdır; 500'üncü çağrı dahildir. | NO | HLR-MODE-002 |
| LLR-MODE_TXT-003 | Mod `MODE_OPERATIONAL` ve kabul penceresi açıkken, `modeManagerUpdate()` fonksiyonu Maintenance mesajı alındığında `isOnGround` TRUE ise modu `MODE_MAINTENANCE` yapmalıdır. | NO | HLR-MODE-002 |
| LLR-MODE_TXT-004 | Mod `MODE_OPERATIONAL` ve kabul penceresi açıkken, Maintenance mesajı alınmadıysa veya `isOnGround` FALSE ise `modeManagerUpdate()` fonksiyonu modu değiştirmemelidir. | NO | HLR-MODE-003 |
| LLR-MODE_TXT-005 | Mod `MODE_OPERATIONAL` iken kabul penceresi kapandıysa, `modeManagerUpdate()` fonksiyonu girişler ne olursa olsun modu değiştirmemelidir. | NO | HLR-MODE-003 |
| LLR-MODE_TXT-006 | `modeManagerUpdate()` fonksiyonu Maintenance mesajını yalnızca `isMaintenanceMessageReceived` girişinin TRUE olduğu çağrıda değerlendirmeli, sonraki çağrılar için saklamamalıdır. | YES | Yok |
| LLR-MODE_TXT-007 | Mod `MODE_MAINTENANCE` iken `modeManagerUpdate()` fonksiyonu girişler ne olursa olsun modu değiştirmemelidir. | YES | Yok |
| LLR-MODE_TXT-008 | `modeManagerGetMode()` fonksiyonu geçerli modu döndürmelidir. | NO | HLR-MODE-001 |

Rationale / Justification:

- **LLR-MODE_TXT-006:** HLR, pinin hangi anda okunacağını yazmıyor. Saklanan bir mesaj, pin sonradan ON olduğunda beklenmeyen bir geçiş yapabilir.
- **LLR-MODE_TXT-007:** HLR, Maintenance moddan çıkışı tanımlamıyor. Mesaj girişi tek çağrıda TRUE olduğu için mod tutulmazsa Maintenance 10 ms sürer.

## Pseudokod LLR

Bütün LLR'lerde: Requirement Type Functional, Applies To ECU yazılımı, Is Robustness NO, Verification Method Test.

### LLR-MODE_PSC-001

Is Derived: NO. Trace Data: HLR-MODE-002, HLR-MODE-003.

```
FUNCTION modeManagerInit
     PASS IN: nothing
          SET currentMode TO MODE_OPERATIONAL
          SET callCount TO 0
     PASS OUT: nothing
ENDFUNCTION
```

### LLR-MODE_PSC-002

Is Derived: NO. Trace Data: HLR-MODE-002, HLR-MODE-003.

```
FUNCTION modeManagerUpdate
     PASS IN: isMaintenanceMessageReceived, isOnGround
          IF callCount < MAINTENANCE_WINDOW_CALLS THEN
               INCREMENT callCount
               IF isMaintenanceMessageReceived AND isOnGround THEN
                    SET currentMode TO MODE_MAINTENANCE
               ENDIF
          ENDIF
     PASS OUT: nothing
ENDFUNCTION
```

Rationale / Justification: Mesajın saklanmaması ve Maintenance modda kalınması HLR'de yazmaz. Pseudokodda bunlar ayrı bir satır değildir, bir atamanın ve bir `ELSE`'in olmamasından anlaşılır.

### LLR-MODE_PSC-003

Is Derived: NO. Trace Data: HLR-MODE-001.

```
FUNCTION modeManagerGetMode
     PASS IN: nothing
          RETURN currentMode
     PASS OUT: return value
ENDFUNCTION
```

## Data dictionary

İki LLR seti de aynı tipleri, dataları ve fonksiyonları kullanır. Textual LLR'ler `callCount` değişkeninden söz etmez, sayma yöntemini koda bırakır.

`ecuMode_t` (enum), ECU'nun modu, `mode_manager.h`:

| Data Member Name | Data Member Type | Data Member Valid Range | Data Member Description |
|---|---|---|---|
| `MODE_OPERATIONAL` | enumerator | 0 | Normal çalışma, açılıştaki mod |
| `MODE_MAINTENANCE` | enumerator | 1 | Yerde bakım |

Global data:

| Data Name | Data Type | Initial Value | Data Range | Description |
|---|---|---|---|---|
| `MAINTENANCE_WINDOW_CALLS` | define | 500 | Constant | Mesajın kabul edildiği çağrı sayısı: 10 ms'de bir çağrıyla 5 saniye |
| `currentMode` | static `ecuMode_t` | `modeManagerInit()` atar | Defined in the type description | Geçerli mod |
| `callCount` | static `uint16_t` | `modeManagerInit()` atar | 0 .. `MAINTENANCE_WINDOW_CALLS` | `modeManagerInit()` sonrasındaki çağrı sayısı, pencere kapanınca artmaz |

Fonksiyonlar:

| Function Name | Linkage | Function Parameters | Return Value | Function Description |
|---|---|---|---|---|
| `modeManagerInit` | External | Yok | Yok | Modu Operational yapar, kabul penceresini açar |
| `modeManagerUpdate` | External | `isMaintenanceMessageReceived`, `isOnGround` | Yok | Mesaj zamanında gelir ve kutu yerdeyse Maintenance moda geçer |
| `modeManagerGetMode` | External | Yok | `ecuMode_t` | Geçerli modu verir |

| Function Parameter Name | Function Parameter Type | Valid Range | Function Parameter Description |
|---|---|---|---|
| `isMaintenanceMessageReceived` | `bool`, in | false, true | Son çağrıdan beri geçerli bir Maintenance mesajı alındıysa true |
| `isOnGround` | `bool`, in | false, true | Yerde discrete'i (WOW) ON ise true |
