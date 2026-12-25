"""The guidelines: MISRA C:2012 + Technical Corrigendum 1 + Amendments 1 and 2.

The descriptions are short paraphrases written for this tool, not the official
text: the wording that counts is in the document published by MISRA.

cat   M(andatory) R(equired) A(dvisory)
cov   full     decidable, every occurrence is searched for
      partial  undecidable or only partly checkable, see the note
      config   needs project specific configuration
"""

CATEGORY = {"M": "mandatory", "R": "required", "A": "advisory"}

_TABLE = """
D1.1|R|partial|Gerçeklemeye bağlı davranışlar belgelenmeli|Implementation-defined behaviour must be documented|#pragma ve _Pragma satırlarında açıklama aranır; diğer davranışlar elle incelenmeli|looks for a comment next to #pragma and _Pragma; other behaviour needs a manual review
D2.1|R|partial|Tüm kaynak dosyalar hatasız derlenmeli|All source files must compile without errors|sözdizimi ve kısıt hataları aranır; asıl derleyicinin yerini tutmaz|reports syntax and constraint errors; does not replace the real compiler
D3.1|R|config|Kod, belgelenmiş gereksinimlere izlenebilir olmalı|Code must be traceable to documented requirements|yalnızca ayarlardaki 'trace_pattern' tanımlıysa fonksiyon açıklamaları denetlenir|function comments are checked only when 'trace_pattern' is configured
D4.1|R|partial|Çalışma zamanı hataları en aza indirilmeli|Run-time failures must be minimised|denetlenmemiş bölen ve denetlenmemiş ayırma/fopen sonucu aranır|looks for unchecked divisors and unchecked allocation/fopen results
D4.2|A|partial|Assembly kullanımı belgelenmeli|All use of assembly should be documented|assembly satırının yanında yorum aranır|looks for a comment next to the assembly code
D4.3|R|full|Assembly kodu ayrı fonksiyonlarda yalıtılmalı|Assembly must be encapsulated and isolated|
D4.4|A|partial|Kod parçaları yorum haline getirilmemeli|Code should not be commented out|yorumun C koduna benzeyip benzemediği sezgisel olarak belirlenir|whether a comment looks like C code is decided heuristically
D4.5|A|full|Aynı isim alanındaki isimler görsel olarak karışmamalı|Identifiers should be typographically unambiguous|
D4.6|A|full|Temel tipler yerine boyut ve işaret belirten typedef kullanılmalı|Sized typedefs should be used instead of basic types|
D4.7|R|partial|Fonksiyonların döndürdüğü hata bilgisi sınanmalı|Returned error information must be tested|hata döndüren standart kütüphane fonksiyonları denetlenir|covers the error-returning standard library functions
D4.8|A|full|İçeriği kullanılmayan struct/union tanımı gizlenmeli|Unused structure details should be hidden|
D4.9|A|full|Fonksiyon benzeri makro yerine fonksiyon tercih edilmeli|Prefer functions to function-like macros|
D4.10|R|full|Başlık dosyaları tekrar içerilmeye karşı korunmalı|Headers must be protected against repeated inclusion|
D4.11|R|partial|Kütüphane fonksiyonlarına verilen değerlerin geçerliliği denetlenmeli|Values passed to library functions must be valid|NULL ve değer aralığı bilinen argümanlar denetlenir|checks NULL and arguments whose value range is known
D4.12|R|full|Dinamik bellek kullanılmamalı|Dynamic memory must not be used|
D4.13|A|partial|Kaynak fonksiyonları doğru sırada çağrılmalı|Resource functions should be called in a proper sequence|aynı fonksiyon içindeki lock/unlock, open/close gibi isim çiftleri izlenir|follows name pairs such as lock/unlock or open/close inside one function
D4.14|R|partial|Dış kaynaklı değerler doğrulanmalı|External values must be validated|fonksiyon içi veri akışı izlenir (scanf, getenv, fgets, argv ...)|data flow inside one function (scanf, getenv, fgets, argv ...)
1.1|R|partial|Standart C sözdizimi ve kısıtlarına uyulmalı, çeviri sınırları aşılmamalı|No syntax or constraint violations, translation limits respected|sözdizimi, tip ve bildirim kısıtları ile başlıca çeviri sınırları denetlenir|syntax, type and declaration constraints and the main translation limits
1.2|A|partial|Dil uzantıları kullanılmamalı|Language extensions should not be used|yaygın GNU/ARM/C11 uzantıları tanınır|the common GNU/ARM/C11 extensions are recognised
1.3|R|partial|Tanımsız ya da kritik belirsiz davranış olmamalı|No undefined or critical unspecified behaviour|sabit ifadelerde ve değer aralığı bilinen işlemlerde aranır|found in constant expressions and where value ranges are known
1.4|R|full|Yeni (C11) dil özellikleri kullanılmamalı|Emergent (C11) language features must not be used|
2.1|R|partial|Erişilemeyen kod olmamalı|No unreachable code|fonksiyon içi akış analizi; çağrılmayan fonksiyonlar bildirilmez|flow analysis inside functions; uncalled functions are not reported
2.2|R|partial|Etkisiz (ölü) kod olmamalı|No dead code|sonucu kullanılmayan işlemler ve okunmayan yerel atamalar|operations without effect and local assignments that are never read
2.3|A|full|Kullanılmayan tip bildirimi olmamalı|No unused type declarations|
2.4|A|full|Kullanılmayan etiket (tag) bildirimi olmamalı|No unused tag declarations|
2.5|A|full|Kullanılmayan makro olmamalı|No unused macro declarations|
2.6|A|full|Kullanılmayan etiket (label) olmamalı|No unused labels|
2.7|A|full|Kullanılmayan parametre olmamalı|No unused parameters|
3.1|R|full|Yorum içinde /* ya da // bulunmamalı|No /* or // inside a comment|
3.2|R|full|// yorumu satır birleştirme ile sürmemeli|No line splicing in // comments|
4.1|R|full|Sekizlik ve onaltılık kaçış dizileri sonlandırılmalı|Octal and hexadecimal escapes must be terminated|
4.2|A|full|Trigraph kullanılmamalı|No trigraphs|
5.1|R|full|Harici isimler ilk 31 karakterde ayrışmalı|External identifiers must be distinct in 31 characters|
5.2|R|full|Aynı kapsamdaki isimler ilk 63 karakterde ayrışmalı|Identifiers of one scope must be distinct in 63 characters|
5.3|R|full|İç kapsamdaki isim dıştakini gizlememeli|An inner identifier must not hide an outer one|
5.4|R|full|Makro isimleri ilk 63 karakterde ayrışmalı|Macro identifiers must be distinct|
5.5|R|full|İsimler makro isimlerinden farklı olmalı|Identifiers must be distinct from macro names|
5.6|R|full|typedef ismi tekil olmalı|A typedef name must be unique|
5.7|R|full|Etiket (tag) ismi tekil olmalı|A tag name must be unique|
5.8|R|full|Harici bağlantılı isimler tekil olmalı|Identifiers with external linkage must be unique|
5.9|A|full|Dahili bağlantılı isimler tekil olmalı|Identifiers with internal linkage should be unique|
6.1|R|full|Bit alanları uygun tipte bildirilmeli|Bit-fields must have an appropriate type|
6.2|R|full|Tek bitlik isimli bit alanı işaretli olmamalı|Single-bit named bit-fields must not be signed|
7.1|R|full|Sekizlik sabit kullanılmamalı|No octal constants|
7.2|R|full|İşaretsiz tipteki tamsayı sabitlerinde u/U son eki olmalı|Unsigned integer constants need a u or U suffix|
7.3|R|full|Sabit son ekinde küçük l kullanılmamalı|No lowercase l in a literal suffix|
7.4|R|full|Dizgi sabiti yalnızca const char göstericisine atanmalı|String literals only to pointers to const char|
8.1|R|full|Tipler açıkça belirtilmeli|Types must be explicit|
8.2|R|full|Fonksiyon tipleri isimli parametreli prototip olmalı|Function types need prototypes with named parameters|
8.3|R|full|Tüm bildirimlerde aynı isim ve niteleyiciler kullanılmalı|All declarations must use the same names and qualifiers|
8.4|R|full|Harici bağlantılı tanımın görünür bir bildirimi olmalı|External definitions need a visible declaration|
8.5|R|full|Harici nesne/fonksiyon tek bir dosyada bir kez bildirilmeli|An external entity is declared once in one file|
8.6|R|full|Harici ismin tam olarak bir tanımı olmalı|Exactly one external definition|
8.7|A|full|Tek birimde kullanılan isim harici bağlantılı olmamalı|No external linkage for names used in one unit|
8.8|R|full|Dahili bağlantılı tüm bildirimlerde static bulunmalı|static on every declaration with internal linkage|
8.9|A|full|Tek fonksiyonda kullanılan nesne blok kapsamında tanımlanmalı|Objects used in one function belong at block scope|
8.10|R|full|inline fonksiyon static olmalı|inline functions must be static|
8.11|A|full|Harici dizinin boyutu açıkça belirtilmeli|External arrays should have an explicit size|
8.12|R|full|Örtük enum değeri başka bir değerle çakışmamalı|Implicit enumerator values must be unique|
8.13|A|partial|Gösterici mümkünse const nitelikli tipi göstermeli|Pointers should point to const where possible|göstericinin fonksiyon içindeki kullanımları incelenir|looks at how the pointer is used inside the function
8.14|R|full|restrict kullanılmamalı|restrict must not be used|
9.1|M|partial|Otomatik nesne değer almadan okunmamalı|No read of an automatic object before it is set|dizi ve struct nesneleri tek parça olarak izlenir|arrays and structures are followed as one object
9.2|R|full|Bileşik nesnelerin ilk değerleri süslü parantezle yazılmalı|Aggregate initialisers need braces|
9.3|R|full|Diziler kısmen ilklendirilmemeli|No partially initialised arrays|
9.4|R|full|Bir eleman birden fazla kez ilklendirilmemeli|No element initialised more than once|
9.5|R|full|Belirteçle ilklendirilen dizinin boyutu açık olmalı|Array size must be explicit with designated initialisers|
10.1|R|full|İşlenenler uygun temel (essential) tipte olmalı|Operands must have an appropriate essential type|
10.2|R|full|Karakter tipleri toplama/çıkarmada uygunsuz kullanılmamalı|No inappropriate character arithmetic|
10.3|R|full|Daha dar ya da farklı kategorideki temel tipe atama yapılmamalı|No assignment to a narrower or different essential type|
10.4|R|full|İki işlenen aynı temel tip kategorisinde olmalı|Both operands need the same essential type category|
10.5|A|full|Uygunsuz temel tipe dönüştürme yapılmamalı|No cast to an inappropriate essential type|
10.6|R|full|Bileşik ifade daha geniş temel tipe atanmamalı|No composite expression assigned to a wider type|
10.7|R|full|Bileşik ifadenin diğer işleneni daha geniş olmamalı|No wider operand next to a composite expression|
10.8|R|full|Bileşik ifade farklı kategoriye ya da geniş tipe dönüştürülmemeli|No cast of a composite expression to a wider or different type|
11.1|R|full|Fonksiyon göstericisi başka tipe dönüştürülmemeli|No conversion of function pointers|
11.2|R|full|Tamamlanmamış tip göstericisi başka tipe dönüştürülmemeli|No conversion of pointers to incomplete types|
11.3|R|full|Farklı nesne tiplerinin göstericileri arasında dönüşüm yapılmamalı|No cast between pointers to different object types|
11.4|A|full|Nesne göstericisi ile tamsayı arasında dönüşüm yapılmamalı|No conversion between object pointers and integers|
11.5|A|full|void * nesne göstericisine dönüştürülmemeli|No conversion from void * to an object pointer|
11.6|R|full|void * ile aritmetik tip arasında dönüşüm yapılmamalı|No cast between void * and an arithmetic type|
11.7|R|full|Nesne göstericisi ile tamsayı olmayan tip arasında dönüşüm yapılmamalı|No cast between object pointers and non-integer types|
11.8|R|full|Dönüşüm const ya da volatile niteliğini kaldırmamalı|A cast must not remove const or volatile|
11.9|R|full|Boş gösterici sabiti olarak yalnızca NULL kullanılmalı|NULL is the only integer null pointer constant|
12.1|A|full|İşlem önceliği parantezle açıkça gösterilmeli|Operator precedence should be explicit|
12.2|R|partial|Kaydırma miktarı temel tipin bit genişliği içinde olmalı|Shift counts must be within the essential width|sabitler ve değer aralığı bilinen yerel değişkenler denetlenir|checks constants and local variables with a known value range
12.3|A|full|Virgül işleci kullanılmamalı|No comma operator|
12.4|A|full|Sabit ifadede işaretsiz sarma olmamalı|No unsigned wrap-around in constant expressions|
12.5|M|full|sizeof, dizi olarak bildirilen parametreye uygulanmamalı|No sizeof on an array parameter|
13.1|R|partial|İlk değer listesinde kalıcı yan etki olmamalı|No persistent side effects in initialiser lists|kaynağı olmayan fonksiyonlar 'olası' olarak bildirilir|functions without source are reported as possible
13.2|R|partial|İfadenin değeri değerlendirme sırasına bağlı olmamalı|The value must not depend on the evaluation order|takma isimler (gösterici üzerinden aynı nesne) izlenmez|aliases through pointers are not followed
13.3|A|full|++/-- içeren ifadede başka yan etki olmamalı|No other side effect next to ++ or --|
13.4|A|full|Atamanın sonucu kullanılmamalı|The result of an assignment should not be used|
13.5|R|partial|&& ve \\|\\| sağ işleneninde kalıcı yan etki olmamalı|No persistent side effects right of && and \\|\\||kaynağı olmayan fonksiyonlar 'olası' olarak bildirilir|functions without source are reported as possible
13.6|M|full|sizeof işleneninde yan etki olmamalı|No side effects in the operand of sizeof|
14.1|R|partial|Döngü sayacı kayan noktalı olmamalı|No floating loop counters|for sayaçları ve kendini güncelleyen while/do sayaçları|for counters and self-updating while/do counters
14.2|R|partial|for döngüsü düzgün biçimli olmalı|for loops must be well-formed|sayacın gösterici üzerinden değişmesi izlenmez|changes of the counter through pointers are not followed
14.3|R|partial|Denetim ifadesi değişmez olmamalı|Controlling expressions must not be invariant|sabitler ve yerel tamsayıların değer aralıkları kullanılır|uses constants and value ranges of local integers
14.4|R|full|if ve döngü koşulları mantıksal (Boolean) tipte olmalı|Conditions must be essentially Boolean|
15.1|A|full|goto kullanılmamalı|goto should not be used|
15.2|R|full|goto yalnızca ileriye atlamalı|goto may only jump forward|
15.3|R|full|goto etiketi aynı ya da kapsayan blokta olmalı|The label must be in the same or an enclosing block|
15.4|A|full|Döngü en fazla bir break/goto ile sonlandırılmalı|At most one break or goto to leave a loop|
15.5|A|full|Fonksiyonun sonunda tek bir çıkış noktası olmalı|A single point of exit at the end|
15.6|R|full|Döngü ve seçim gövdeleri süslü parantezli olmalı|Loop and selection bodies must be compound|
15.7|R|full|if ... else if zinciri else ile bitmeli|if ... else if chains must end with else|
16.1|R|full|switch düzgün biçimli olmalı|switch statements must be well-formed|
16.2|R|full|case/default yalnızca switch gövdesinin en dış bloğunda olmalı|Labels only in the outermost switch block|
16.3|R|full|Her switch dalı koşulsuz break ile bitmeli|Every switch-clause ends with an unconditional break|
16.4|R|full|Her switch içinde default bulunmalı|Every switch has a default label|
16.5|R|full|default ilk ya da son etiket olmalı|default is the first or last label|
16.6|R|full|switch en az iki dal içermeli|At least two switch-clauses|
16.7|R|full|switch ifadesi mantıksal tipte olmamalı|The switch expression must not be Boolean|
17.1|R|full|<stdarg.h> özellikleri kullanılmamalı|<stdarg.h> must not be used|
17.2|R|partial|Özyineleme olmamalı|No recursion|fonksiyon göstericisi üzerinden çağrılar izlenmez|calls through function pointers are not followed
17.3|M|full|Fonksiyon bildirilmeden çağrılmamalı|No implicit function declarations|
17.4|M|full|void olmayan fonksiyonun tüm çıkışları değer döndürmeli|All exits of a non-void function return a value|
17.5|A|partial|Dizi parametresine yeterli elemanlı dizi verilmeli|Array arguments need enough elements|boyutu bilinen dizi argümanları denetlenir|checks array arguments of known size
17.6|M|full|Dizi parametresinde [static] kullanılmamalı|No static between the [] of a parameter|
17.7|R|full|Dönen değer kullanılmalı|Returned values must be used|
17.8|A|partial|Parametre değiştirilmemeli|Parameters should not be modified|adresi üzerinden yapılan değişiklik izlenmez|changes through the address are not followed
18.1|R|partial|Gösterici aritmetiği dizi sınırları içinde kalmalı|Pointer arithmetic must stay inside the array|boyutu ve indis aralığı bilinen erişimler denetlenir|checks accesses with a known array size and index range
18.2|R|partial|Yalnızca aynı dizinin göstericileri çıkarılmalı|Subtract only pointers into the same array|gösterdiği nesne fonksiyon içinde bilinen göstericiler|pointers whose target is known inside the function
18.3|R|partial|Yalnızca aynı nesnenin göstericileri büyüklükçe karşılaştırılmalı|Compare only pointers into the same object|gösterdiği nesne fonksiyon içinde bilinen göstericiler|pointers whose target is known inside the function
18.4|A|full|Göstericilere + - += -= uygulanmamalı|No + - += -= on pointers|
18.5|A|full|Bildirimde ikiden fazla gösterici düzeyi olmamalı|At most two levels of pointer nesting|
18.6|R|partial|Otomatik nesnenin adresi ömründen uzun yaşayan yere kopyalanmamalı|The address of an automatic object must not outlive it|return, statik nesne ve çıkış parametresi üzerinden kaçışlar|escapes through return, static objects and output parameters
18.7|R|full|Esnek dizi üyesi kullanılmamalı|No flexible array members|
18.8|R|full|Değişken uzunluklu dizi kullanılmamalı|No variable-length arrays|
19.1|M|partial|Nesne, örtüşen bir nesneye kopyalanmamalı|No copy to an overlapping object|union üyeleri ve aynı dizi içindeki memcpy denetlenir|checks union members and memcpy inside one array
19.2|A|full|union kullanılmamalı|No union|
20.1|A|full|#include öncesinde yalnızca direktif ve yorum olmalı|Only directives and comments before #include|
20.2|R|full|Başlık adında ' " \\ /* // bulunmamalı|No ' " \\ /* // in a header name|
20.3|R|full|#include sonrasında <dosya> ya da "dosya" gelmeli|#include must be followed by <file> or "file"|
20.4|R|full|Makro ismi anahtar sözcük olmamalı|No macro named like a keyword|
20.5|A|full|#undef kullanılmamalı|No #undef|
20.6|R|full|Makro argümanında direktif benzeri satır olmamalı|No directive-like line inside a macro argument|
20.7|R|full|Makro parametreleri açılımda parantezli olmalı|Macro parameters must be parenthesised|
20.8|R|full|#if/#elif ifadesi 0 ya da 1 olmalı|#if and #elif must evaluate to 0 or 1|
20.9|R|full|#if/#elif içindeki isimler tanımlı olmalı|Identifiers in #if must be defined|
20.10|A|full|# ve ## işleçleri kullanılmamalı|No # and ## operators|
20.11|R|full|# işleneninden sonra ## gelmemeli|A # operand must not be followed by ##|
20.12|R|full|# / ## işleneni olan parametre ayrıca açılmamalı|Operands of # and ## must not also be expanded|
20.13|R|full|# ile başlayan satır geçerli bir direktif olmalı|Lines starting with # must be valid directives|
20.14|R|full|#else, #elif, #endif ilgili #if ile aynı dosyada olmalı|#else, #elif, #endif in the file of their #if|
21.1|R|full|Ayrılmış isimlere #define/#undef uygulanmamalı|No #define or #undef on reserved names|
21.2|R|full|Ayrılmış isimler bildirilmemeli|No declaration of reserved names|
21.3|R|full|<stdlib.h> bellek yönetimi kullanılmamalı|No <stdlib.h> memory management|
21.4|R|full|<setjmp.h> kullanılmamalı|No <setjmp.h>|
21.5|R|full|<signal.h> kullanılmamalı|No <signal.h>|
21.6|R|full|Standart giriş/çıkış fonksiyonları kullanılmamalı|No standard input/output functions|
21.7|R|full|atof, atoi, atol, atoll kullanılmamalı|No atof, atoi, atol, atoll|
21.8|R|full|abort, exit, _Exit, quick_exit kullanılmamalı|No abort, exit, _Exit, quick_exit|
21.9|R|full|bsearch ve qsort kullanılmamalı|No bsearch and qsort|
21.10|R|full|Tarih ve zaman fonksiyonları kullanılmamalı|No date and time functions|
21.11|R|full|<tgmath.h> kullanılmamalı|No <tgmath.h>|
21.12|A|full|<fenv.h> kural dışı durum özellikleri kullanılmamalı|No <fenv.h> exception features|
21.13|M|partial|<ctype.h> argümanı unsigned char aralığında ya da EOF olmalı|<ctype.h> arguments must fit unsigned char or be EOF|argümanın temel tipi ve bilinen değer aralığı kullanılır|uses the essential type and known value range of the argument
21.14|R|partial|memcmp ile dizgi karşılaştırılmamalı|No memcmp on strings|dizgi sabitleri ve char dizileri/göstericileri|string literals and char arrays/pointers
21.15|R|full|memcpy, memmove, memcmp argümanları uyumlu tipleri göstermeli|memcpy, memmove, memcmp need compatible pointers|
21.16|R|full|memcmp argümanları uygun tipleri göstermeli|memcmp arguments must point to an appropriate type|
21.17|M|partial|<string.h> dizgi fonksiyonları sınır dışına erişmemeli|String functions must stay in bounds|boyutu bilinen diziler ve dizgi sabitleri|arrays of known size and string literals
21.18|M|partial|<string.h> boyut argümanı geçerli olmalı|<string.h> size arguments must be valid|sabit boyutlar ve boyutu bilinen nesneler|constant sizes and objects of known size
21.19|M|partial|getenv, setlocale, localeconv, strerror sonucu const gibi kullanılmalı|Results of getenv, setlocale, ... are treated as const|doğrudan atama ve doğrudan yazma denetlenir|checks direct assignment and direct writes
21.20|M|partial|asctime, ctime, ... sonucu yeni çağrıdan sonra kullanılmamalı|Results of asctime, ctime, ... not used after a new call|fonksiyon içi akış izlenir|flow inside one function
21.21|R|full|system kullanılmamalı|No system|
22.1|R|partial|Dinamik kaynaklar açıkça serbest bırakılmalı|Dynamic resources must be released|fonksiyon içi akış; başka yere verilen kaynak izlenmez|flow inside one function; resources handed over are not followed
22.2|M|partial|Yalnızca kütüphanenin ayırdığı bellek serbest bırakılmalı|Free only memory allocated by the library|fonksiyon içi akış izlenir|flow inside one function
22.3|R|partial|Aynı dosya aynı anda okuma ve yazma için açılmamalı|A file must not be open for reading and writing at once|dosya adı sabit olan fopen çağrıları|fopen calls with a literal file name
22.4|M|partial|Salt okunur akışa yazılmamalı|No write to a read-only stream|fonksiyon içi akış izlenir|flow inside one function
22.5|M|full|FILE göstericisi doğrudan ya da dolaylı kullanılmamalı|No dereference of a pointer to FILE|
22.6|M|partial|Kapatılan akış kullanılmamalı|No use of a stream after it is closed|fonksiyon içi akış izlenir|flow inside one function
22.7|R|partial|EOF yalnızca değiştirilmemiş dönüş değeriyle karşılaştırılmalı|EOF is compared only with an unmodified return value|dar tipe çevrilmiş ya da dar değişkende tutulan değerler|values cast to or stored in a narrower type
22.8|R|partial|errno, onu ayarlayan fonksiyondan önce sıfırlanmalı|errno must be zero before an errno-setting call|fonksiyon içi akış izlenir|flow inside one function
22.9|R|partial|errno, onu ayarlayan fonksiyondan sonra sınanmalı|errno must be tested after an errno-setting call|fonksiyon içi akış izlenir|flow inside one function
22.10|R|partial|errno yalnızca onu ayarlayan fonksiyondan sonra sınanmalı|errno is tested only after an errno-setting function|fonksiyon içi akış izlenir|flow inside one function
"""


class Rule(object):
    __slots__ = ("id", "cat", "cov", "tr", "en", "note_tr", "note_en")

    def __init__(self, id, cat, cov, tr, en, note_tr, note_en):
        self.id, self.cat, self.cov, self.tr, self.en = id, cat, cov, tr, en
        self.note_tr, self.note_en = note_tr, note_en

    @property
    def category(self):
        return CATEGORY[self.cat]

    @property
    def label(self):
        return "Dir " + self.id[1:] if self.id[0] == "D" else "Rule " + self.id

    @property
    def chapter(self):
        return self.id.split(".")[0]


def _load():
    rules = {}
    for line in _TABLE.strip().splitlines():
        p = [x.replace("\0", "|") for x in line.replace("\\|", "\0").replace("\\\\", "\\").split("|")]
        p += [""] * (7 - len(p))
        rules[p[0]] = Rule(*p[:7])
    return rules


RULES = _load()


def sort_key(rid):
    a, b = rid.lstrip("D").split(".")
    return (rid[0] != "D", int(a), int(b))


class SelectionError(ValueError):
    pass


def _expand(token):
    t = token.strip().lower()
    for p in ("rule", "misra-c2012-", "misra"):
        if t.startswith(p):
            t = t[len(p):].strip(" -_:")
    isdir = False
    if t.startswith("dir"):
        t = t[3:].lstrip("ective").strip(" -_:")
        isdir = True
    elif t[:1] == "d" and t[1:2].isdigit():
        t, isdir = t[1:], True
    if t in ("all", "*"):
        return set(RULES) if not isdir else {r for r in RULES if r[0] == "D"}
    if isdir and t == "":
        return {r for r in RULES if r[0] == "D"}
    if not isdir and t in ("mandatory", "required", "advisory"):
        return {r.id for r in RULES.values() if r.category == t}
    if t in ("rules",):
        return {r for r in RULES if r[0] != "D"}
    pre = "D" if isdir else ""
    if "-" in t:
        a, b = t.split("-", 1)
        lo, hi = _bounds(a), _bounds(b)
        if lo and hi:
            got = {r for r in RULES if (r[0] == "D") == isdir and lo[0] <= _num(r) <= hi[1]}
            if got:
                return got
    else:
        x = t[:-2] if t.endswith(".*") else t
        if pre + x in RULES:
            return {pre + x}
        got = {r for r in RULES if r.split(".")[0] == pre + x}
        if got:
            return got
    raise SelectionError(token)


def _num(rid):
    a, b = rid.lstrip("D").split(".")
    return int(a), int(b)


def _bounds(s):
    p = s.strip().split(".")
    if not all(x.isdigit() for x in p) or len(p) > 2:
        return None
    a = int(p[0])
    return ((a, int(p[1])), (a, int(p[1]))) if len(p) == 2 else ((a, 0), (a, 999))


def select(include=None, exclude=None):
    """Resolve selections such as "10.1,15,dir-4.6,17-19,mandatory"."""
    def many(spec):
        if isinstance(spec, str):
            spec = spec.split(",")
        out = set()
        for s in spec or []:
            if s.strip():
                out |= _expand(s)
        return out
    chosen = many(include) if include else set(RULES)
    return chosen - many(exclude)
