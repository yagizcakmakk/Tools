"""Rules on the use of the Standard Library."""

from . import check, function_check
from ..typesys import decay, same, sizeof

IO = frozenset("""remove rename tmpfile tmpnam fclose fflush fopen freopen setbuf setvbuf fprintf fscanf printf
scanf snprintf sprintf sscanf vfprintf vfscanf vprintf vscanf vsnprintf vsprintf vsscanf fgetc fgets fputc fputs
getc getchar gets putc putchar puts ungetc fread fwrite fgetpos fseek fsetpos ftell rewind clearerr feof ferror
perror fgetwc fgetws fputwc fputws fwide fwprintf fwscanf getwc getwchar putwc putwchar ungetwc vfwprintf vfwscanf
vwprintf vwscanf wprintf wscanf""".split())
TIME = frozenset("clock difftime mktime time asctime ctime gmtime localtime strftime wcsftime CLOCKS_PER_SEC".split())
BANNED = {
    "21.3": (frozenset("malloc calloc realloc free aligned_alloc".split()), "bellek yönetimi", "memory management"),
    "D4.12": (frozenset("malloc calloc realloc free aligned_alloc".split()), "dinamik bellek", "dynamic memory"),
    "21.4": (frozenset("setjmp longjmp jmp_buf".split()), "<setjmp.h>", "<setjmp.h>"),
    "21.5": (frozenset("signal raise sig_atomic_t".split()), "<signal.h>", "<signal.h>"),
    "21.6": (IO, "standart giriş/çıkış", "standard input/output"),
    "21.7": (frozenset("atof atoi atol atoll".split()), "dönüşüm", "conversion"),
    "21.8": (frozenset("abort exit _Exit quick_exit".split()), "sonlandırma", "termination"),
    "21.9": (frozenset("bsearch qsort".split()), "arama/sıralama", "searching/sorting"),
    "21.10": (TIME, "tarih/zaman", "date/time"),
    "21.12": (frozenset("feclearexcept fegetexceptflag feraiseexcept fesetexceptflag fetestexcept".split()),
              "kayan nokta kural dışı durumu", "floating exception"),
    "21.21": (frozenset(["system"]), "system", "system"),
}
HEADERS = {"21.4": "setjmp.h", "21.5": "signal.h", "21.10": "time.h", "21.11": "tgmath.h"}
C11_HEADERS = ("stdatomic.h", "threads.h", "stdalign.h", "stdnoreturn.h")
CTYPE = frozenset("""isalnum isalpha isblank iscntrl isdigit isgraph islower isprint ispunct isspace isupper isxdigit
tolower toupper""".split())
ERRORS = frozenset("""fopen freopen fclose fflush fgets fputs fputc putc fread fwrite fseek fsetpos fgetpos ftell
malloc calloc realloc aligned_alloc remove rename setvbuf scanf fscanf sscanf atexit raise mktime system tmpfile
snprintf strtol strtoul strtoll strtoull strtod strtof strtold setlocale signal""".split())


def lib_call(n, names=None):
    """Name of the standard function called by n, or None."""
    f = n.fn
    if f.kind != "Id" or f.sym is None or not f.sym.tok.file.system:
        return None
    return f.name if names is None or f.name in names else None


@check("1.4", *(list(BANNED) + ["21.11"]))
def banned(ctx):
    for tok, name in ctx.pp.sysheaders:
        for r, h in HEADERS.items():
            if name == h:
                ctx.report(r, tok, "<%s> içerilmiş" % name, "<%s> is included" % name)
        if name in C11_HEADERS:
            ctx.report("1.4", tok, "C11 başlık dosyası <%s> içerilmiş" % name, "C11 header <%s> is included" % name)
    for s in ctx.ps.symbols:
        if not s.tok.file.system:
            continue
        for r, (names, tr, en) in BANNED.items():
            if s.name in names:
                for u, _ in s.uses:
                    t = getattr(u, "tok", u)
                    ctx.report(r, t, "yasak kütüphane öğesi (%s): %s" % (tr, s.name),
                               "forbidden library feature (%s): %s" % (en, s.name), force=s.kind != "typedef"
                               and any(m.name == s.name for m in t.mac))


@check("21.12")
def fenv_macros(ctx):
    for k in ("Num",):
        for n in ctx.nodes(k):
            for m in n.tok.mac:
                if m.system and m.name in ("FE_INEXACT", "FE_DIVBYZERO", "FE_UNDERFLOW", "FE_OVERFLOW", "FE_INVALID",
                                           "FE_ALL_EXCEPT"):
                    ctx.report("21.12", n, "yasak <fenv.h> makrosu: %s" % m.name,
                               "forbidden <fenv.h> macro: %s" % m.name, force=True)
                    break


def strip(e):
    """Look through casts to void pointers."""
    while e.kind == "Cast" and e.type.k == "ptr" and e.type.to.k == "void":
        e = e.e
    return e


@check("21.14", "21.15", "21.16")
def memory_functions(ctx):
    for n in ctx.nodes("Call"):
        name = lib_call(n, ("memcpy", "memmove", "memcmp"))
        if not name or len(n.args) != 3:
            continue
        a, b = strip(n.args[0]), strip(n.args[1])
        ta, tb = decay(a.type), decay(b.type)
        if ta.k != "ptr" or tb.k != "ptr":
            continue
        pa, pb = ta.to, tb.to
        while pa.k == "array":
            pa = pa.to
        while pb.k == "array":
            pb = pb.to
        if "void" not in (pa.k, pb.k) and not same(pa, pb, False):
            ctx.report("21.15", n, "%s argümanları uyumsuz tipleri gösteriyor: '%s' ve '%s'" % (name, ta, tb),
                       "the arguments of %s point to incompatible types: '%s' and '%s'" % (name, ta, tb))
        if name != "memcmp":
            continue
        if a.kind == "Str" or b.kind == "Str" or (pa.k == "char" and pb.k == "char"):
            ctx.report("21.14", n, "memcmp ile dizgi karşılaştırılıyor; strcmp/strncmp kullanın",
                       "memcmp compares strings; use strcmp/strncmp",
                       possible=not (a.kind == "Str" or b.kind == "Str"))
        for p in (pa, pb):
            e = ctx.ess.of_type(p)
            if p.k in ("struct", "union") or (e is not None and e[0] in ("char", "float")):
                ctx.report("21.16", n, "memcmp '%s' tipinde nesneleri karşılaştırıyor" % p,
                           "memcmp compares objects of type '%s'" % p)
                break


@function_check("21.13")
def ctype(ctx, fn):
    for ev in ctx.flow(fn).events:
        if ev[0] != "call" or not lib_call(ev[1], CTYPE) or len(ev[1].args) != 1:
            continue
        a, v = ev[1].args[0], ev[3][0]
        e = ctx.ess.of(a)
        inner = a
        while inner.kind == "Cast":
            inner = inner.e
        if e is None or (e[0] == "unsigned" and e[1] <= 8):
            continue
        if v.lo is not None and -1 <= v.lo and v.hi <= 255:
            continue
        if inner.kind == "Id" and from_input(fn, inner.sym) or inner.kind == "Call" and lib_call(
                inner, ("getchar", "getc", "fgetc")):
            continue
        ctx.report("21.13", a, "%s argümanı unsigned char aralığı dışında olabilir; (unsigned char) dönüşümü ekleyin"
                   % ev[2], "the argument of %s may be outside the range of unsigned char" % ev[2],
                   possible=not (v.lo is not None and (v.lo > 255 or v.hi < -1)))


def from_input(fn, s):
    vals = []
    for n in fn.walk():
        if n.kind == "Assign" and n.l.kind == "Id" and n.l.sym is s:
            vals.append(n.r)
        elif n.kind == "Var" and n.sym is s and n.init is not None:
            vals.append(n.init)
    return bool(vals) and all(v.kind == "Call" and lib_call(v, ("getchar", "getc", "fgetc", "toupper", "tolower"))
                              for v in vals)


def object_size(ctx, e):
    """Bytes available from expression e to the end of its object, or None."""
    while e.kind == "Cast":
        e = e.e
    if e.kind == "Str":
        return e.type.n * sizeof(e.type.to, ctx.pf)
    if e.kind == "Member" and e.type.k == "array" and e.type.n == 1:
        return None                                     # "struct hack"
    if e.type.k == "array" and e.kind in ("Id", "Member", "Index"):
        return sizeof(e.type, ctx.pf)
    if e.kind == "Unary" and e.op == "&":
        x = e.e
        if x.kind == "Index" and x.l.type.k == "array" and isinstance(x.r.cv, int):
            whole, el = sizeof(x.l.type, ctx.pf), sizeof(x.type, ctx.pf)
            return None if whole is None else max(0, whole - x.r.cv * el)
        if x.kind == "Index":
            return None
        return sizeof(x.type, ctx.pf) if x.type.complete else None
    return None


def literal(e):
    while e.kind == "Cast":
        e = e.e
    return e if e.kind == "Str" else None


def unterminated(ctx, e, fn):
    """A char array whose initialiser has no terminating null."""
    if e.kind != "Id" or e.sym is None or e.type.k != "array" or e.type.to.k not in ("char", "schar", "uchar"):
        return False
    for v in ctx.nodes("Var"):
        if v.sym is e.sym and v.init is not None:
            if v.init.kind == "Str":
                return v.init.type.n > e.type.n and "const" in e.type.to.q
            if v.init.kind == "InitList" and isinstance(e.type.n, int):
                vals = [b[2].cv for b in v.init.__dict__.get("binds", ())]
                return ("const" in e.type.to.q and len(vals) == e.type.n
                        and all(isinstance(x, int) and x != 0 for x in vals))
    return False


SIZED = {"memcpy": (0, 1), "memmove": (0, 1), "memcmp": (0, 1), "memset": (0,), "memchr": (0,),
         "strncpy": (0,), "strxfrm": (0,), "strncat": ()}


@function_check("21.17", "21.18")
def string_bounds(ctx, fn):
    for ev in ctx.flow(fn).events:
        if ev[0] != "call":
            continue
        n, vals = ev[1], ev[3]
        name = lib_call(n)
        if name is None or not n.args:
            continue
        A = n.args
        if name in ("strcpy", "strcat") and len(A) == 2:
            d, s = object_size(ctx, A[0]), literal(A[1])
            if d is not None and s is not None and s.type.n > d:
                ctx.report("21.17", n, "%s hedefi %d bayt, kopyalanan dizgi %d bayt" % (name, d, s.type.n),
                           "the destination of %s has %d bytes, the string needs %d" % (name, d, s.type.n))
        if name.startswith("str") and name not in ("strncmp", "strncpy", "strerror", "strxfrm"):
            for a in A:
                if unterminated(ctx, a, fn):
                    ctx.report("21.17", a, "'%s' sonlandırıcı '\\0' içermiyor; %s sınır dışını okur" % (a.name, name),
                               "'%s' has no terminating null; %s reads out of bounds" % (a.name, name))
        if name in SIZED and len(A) == 3:
            v = vals[2]
            if v.lo is None:
                continue
            if A[2].type.is_int and v.hi < 0:
                ctx.report("21.18", n, "%s boyut argümanı negatif" % name, "negative size argument of %s" % name)
                continue
            for i in SIZED[name]:
                size = object_size(ctx, A[i])
                if size is None:
                    continue
                if v.lo > size:
                    ctx.report("21.18", n, "%s boyutu %d bayt, %d. argümandaki nesne %d bayt" % (
                        name, v.lo, i + 1, size),
                        "size %d of %s exceeds the object of argument %d (%d bytes)" % (v.lo, name, i + 1, size))
                    break
            if v.lo == v.hi == 0:
                ctx.report("21.18", n, "%s boyutu sıfır" % name, "size argument of %s is zero" % name)


CONST_RET = ("getenv", "setlocale", "localeconv", "strerror")


@function_check("19.1")
def overlapping_copy(ctx, fn):
    for ev in ctx.flow(fn).events:
        if ev[0] != "call" or not lib_call(ev[1], ("memcpy", "strcpy", "strncpy")) or len(ev[3]) < 2:
            continue
        n, (a, b) = ev[1], ev[3][:2]
        if not a.tgt or not b.tgt or a.tgt[0] is not b.tgt[0] and a.tgt[0] != b.tgt[0] \
                or a.tgt[2] != a.tgt[3] or b.tgt[2] != b.tgt[3]:
            continue
        el = decay(strip(n.args[0]).type)
        size = sizeof(el.to, ctx.pf) if el.k == "ptr" else None
        gap = abs(a.tgt[2] - b.tgt[2])
        if ev[2] == "strcpy" or (size and ev[3][2].lo is not None and gap * size < ev[3][2].lo):
            ctx.report("19.1", n, "%s kaynağı ve hedefi örtüşüyor; memmove kullanın" % ev[2],
                       "source and destination of %s overlap; use memmove" % ev[2])


@check("21.19")
def const_results(ctx):
    for to, e, tok, _ in ctx.conversions():
        x = e
        while x.kind == "Cast":
            x = x.e
        if x.kind == "Call" and lib_call(x, CONST_RET) and to.k == "ptr" and "const" not in to.to.q:
            ctx.report("21.19", tok, "%s sonucu const olmayan göstericiye atanmış" % x.fn.name,
                       "the result of %s is assigned to a pointer to non-const" % x.fn.name)
    for n in ctx.nodes("Assign"):
        l = n.l
        while l.kind in ("Member", "Index") or (l.kind == "Unary" and l.op == "*"):
            l = l.l if l.kind == "Index" else l.e
        while l.kind == "Cast":
            l = l.e
        if l.kind == "Call" and lib_call(l, CONST_RET):
            ctx.report("21.19", n, "%s sonucunun gösterdiği nesne değiştiriliyor" % l.fn.name,
                       "the object returned by %s is modified" % l.fn.name)


NONNULL = {"strlen": (0,), "strcpy": (0, 1), "strncpy": (0, 1), "strcat": (0, 1), "strncat": (0, 1), "strcmp": (0, 1),
           "strncmp": (0, 1), "strchr": (0,), "strrchr": (0,), "strstr": (0, 1), "memcpy": (0, 1), "memmove": (0, 1),
           "memcmp": (0, 1), "memset": (0,), "memchr": (0,), "fclose": (0,), "atoi": (0,), "atol": (0,), "atof": (0,)}


@function_check("D4.11")
def library_values(ctx, fn):
    for ev in ctx.flow(fn).events:
        if ev[0] != "call" or not lib_call(ev[1]):
            continue
        n, name, vals = ev[1], ev[2], ev[3]
        for i in NONNULL.get(name, ()):
            if i < len(vals) and vals[i].nul in (1, 2):
                ctx.report("D4.11", n, "%s fonksiyonunun %d. argümanı NULL %s" % (
                    name, i + 1, "" if vals[i].nul == 1 else "olabilir"),
                    "argument %d of %s %s NULL" % (i + 1, name, "is" if vals[i].nul == 1 else "may be"),
                    possible=vals[i].nul == 2)
        c = [a.cv for a in n.args]
        base = name[:-1] if name[-1:] in "fl" and name not in ("ceil", "labs") else name
        bad = None
        if c and c[0] is not None:
            x = c[0]
            if base == "sqrt" and x < 0 or base in ("log", "log10", "log2", "logb") and x <= 0 \
                    or base in ("acos", "asin", "atanh") and abs(x) > 1 or base == "acosh" and x < 1:
                bad = x
            if name in ("abs", "labs", "llabs") and x == ctx.pf.range(n.type.k)[0]:
                bad = x
        if len(c) > 1 and base in ("fmod", "remainder") and c[1] == 0:
            bad = c[1]
        if name in ("strtol", "strtoul", "strtoll", "strtoull") and len(c) == 3 and isinstance(c[2], int) \
                and c[2] != 0 and not 2 <= c[2] <= 36:
            bad = c[2]
        if bad is not None:
            ctx.report("D4.11", n, "%s için geçersiz argüman: %s" % (name, bad),
                       "invalid argument of %s: %s" % (name, bad))


@check("D4.7")
def tested_errors(ctx):
    for n in ctx.nodes("Call"):
        name = lib_call(n, ERRORS)
        if not name:
            continue
        u, c = n.up, n
        while u.kind == "Cast" and u.type.k != "void":
            u, c = u.up, u
        if u.kind == "ExprStmt" and not name.startswith("strto"):
            ctx.report("D4.7", n, "%s hata bilgisi sınanmıyor" % name, "the error information of %s is not tested" % name)
            continue
        s = None
        if u.kind == "Var":
            s = u.sym
        elif u.kind == "Assign" and u.l.kind == "Id" and u.up.kind == "ExprStmt":
            s = u.l.sym
        if s is None or s.linkage != "none" or name.startswith("strto"):
            continue
        reads = [x for x, _ in s.uses if not (x.up.kind == "Assign" and x.up.l is x)]
        if not any(tested(x) for x in reads):
            ctx.report("D4.7", n, "%s sonucu '%s' içinde tutuluyor ama sınanmıyor" % (name, s.name),
                       "the result of %s is stored in '%s' but never tested" % (name, s.name))


def tested(x):
    """Used in a condition, returned, or handed to the caller."""
    while x is not None and x.kind != "ExprStmt":
        u = x.up
        if u is None:
            return False
        if u.kind in ("If", "While", "For", "Do", "Switch", "Cond") and x is u.c:
            return True
        if u.kind in ("Return", "Var", "Assign"):
            return True
        if u.kind == "Binary" and u.op in ("==", "!=", "<", ">", "<=", ">=", "&&", "||"):
            return True
        if u.kind in ("Call", "Index", "Member") or (u.kind == "Unary" and u.op == "*"):
            return False
        x = u
    return False


@check("22.5")
def file_deref(ctx):
    for k in ("Unary", "Member", "Index"):
        for n in ctx.nodes(k):
            t = n.type if k in ("Unary", "Index") else (n.e.type.to if n.arrow and n.e.type.k == "ptr" else None)
            if k == "Unary" and n.op != "*":
                continue
            if t is not None and t.is_record and t.tag.name == "__mc_FILE":
                ctx.report("22.5", n, "FILE nesnesine doğrudan erişiliyor", "a FILE object is accessed directly")
    for n in ctx.nodes("Call"):
        if lib_call(n, ("memcpy", "memmove", "memcmp", "memset")):
            for a in n.args[:2]:
                t = decay(strip(a).type)
                if t.k == "ptr" and t.to.is_record and t.to.tag.name == "__mc_FILE":
                    ctx.report("22.5", n, "FILE nesnesine dolaylı erişiliyor", "a FILE object is accessed indirectly")
                    break


@check("22.7")
def eof(ctx):
    for n in ctx.nodes("Binary"):
        if n.op not in ("==", "!=", "<", ">", "<=", ">="):
            continue
        for x, y in ((n.l, n.r), (n.r, n.l)):
            if not y.tok.from_macro("EOF") and not (y.kind == "Unary" and y.e.tok.from_macro("EOF")):
                continue
            while x.kind == "Assign":
                x = x.l
            if x.type.k not in ("int", "unknown", "long", "llong", "enum") or x.kind == "Cast":
                ctx.report("22.7", n, "EOF, değiştirilmiş ya da '%s' tipine çevrilmiş değerle karşılaştırılıyor" % x.type,
                           "EOF is compared with a value converted to '%s'" % x.type)
            elif x.kind == "Id" and x.sym is not None and n.func is not None:
                for a in n.func.walk():
                    if a.kind == "Assign" and a.l.kind == "Id" and a.l.sym is x.sym:
                        v = a.r
                    elif a.kind == "Var" and a.sym is x.sym and a.init is not None:
                        v = a.init
                    else:
                        continue
                    if v.kind == "Cast" and v.e.kind == "Call" and v.type.k != "int":
                        ctx.report("22.7", n, "EOF ile karşılaştırılan '%s' daraltılmış bir değer tutuyor" % x.name,
                                   "'%s', compared with EOF, holds a converted value" % x.name)
                        break
