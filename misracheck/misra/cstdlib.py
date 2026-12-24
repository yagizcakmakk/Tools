"""Models of the standard library functions the abstract machine can run.

Only functions whose result is fixed by the C standard are modelled. Everything
that depends on the outside world (files, time, rand ...) is left out, the
machine then reports the function as not executable.
"""

import math
import re

LIBRARY = {}


def lib(*names):
    def add(f):
        for n in names:
            LIBRARY[n] = f
        return f
    return add


def P(p, off):
    from .interp import Ptr
    return Ptr(p.obj, p.off + off, p.lo, p.hi)


def need(m, p, n, node, write=False):
    from .interp import Ptr, Unsupported
    if p is None:
        m.ub("null-lib", node, "kütüphane fonksiyonuna NULL verildi", "null pointer passed to a library function")
    if not isinstance(p, Ptr):
        raise Unsupported("fonksiyon adresi üzerinden veri erişimi", "data access through a function", node)
    m.check(p, n, node, write)


def get(m, p, i, node):
    q = P(p, i) if p is not None else None
    need(m, q, 1, node)
    if not q.obj.init[q.off]:
        m.ub("uninit", node, "ilk değer verilmemiş bayt okunuyor ('%s')" % q.obj.name,
             "read of an uninitialised byte ('%s')" % q.obj.name)
    m.steps += 1
    return q.obj.data[q.off]


def put(m, p, i, v, node):
    q = P(p, i) if p is not None else None
    need(m, q, 1, node, True)
    o = q.obj
    if o.ptrs:
        for k in [k for k in o.ptrs if k <= q.off < k + m.pf.size["ptr"]]:
            del o.ptrs[k]
    o.data[q.off], o.init[q.off] = v & 255, 1
    m.steps += 1


def cstr(m, p, node, limit=None):
    out, i = bytearray(), 0
    while limit is None or i < limit:
        c = get(m, p, i, node)
        if c == 0:
            break
        out.append(c)
        i += 1
    if limit == 0 and p is None:
        need(m, p, 0, node)
    return bytes(out)


def overlap(m, a, n, b, k, node):
    if a.obj is b.obj and n and k and a.off < b.off + k and b.off < a.off + n:
        m.ub("overlap", node, "kaynak ve hedef örtüşüyor", "source and destination overlap")


def copy(m, d, s, n, node):
    need(m, d, n, node, True)
    need(m, s, n, node)
    o, q = s.obj, d.obj
    if o.vague or q.vague:
        m.vague_value(node)
    a, b, w = s.off, d.off, m.pf.size["ptr"]
    ptrs = {i - a: v for i, v in o.ptrs.items() if a <= i and i + w <= a + n}
    data, init = bytes(o.data[a:a + n]), bytes(o.init[a:a + n])
    for k in [k for k in q.ptrs if b - w < k < b + n]:
        del q.ptrs[k]
    q.data[b:b + n], q.init[b:b + n] = data, init
    for i, v in ptrs.items():
        q.ptrs[b + i] = v
    m.steps += n


@lib("memcpy")
def memcpy(m, a, node):
    d, s, n = a
    need(m, d, n, node, True)
    need(m, s, n, node)
    overlap(m, d, n, s, n, node)
    copy(m, d, s, n, node)
    return d


@lib("memmove")
def memmove(m, a, node):
    copy(m, a[0], a[1], a[2], node)
    return a[0]


@lib("memset")
def memset(m, a, node):
    d, c, n = a
    need(m, d, n, node, True)
    o, b, w = d.obj, d.off, m.pf.size["ptr"]
    for k in [k for k in o.ptrs if b - w < k < b + n]:
        del o.ptrs[k]
    o.data[b:b + n], o.init[b:b + n] = bytes([c & 255]) * n, b"\1" * n
    m.steps += n
    return d


def sign(x, y):
    return (x > y) - (x < y)


class Sign(int):
    """Only the sign of the value is defined by the standard."""


@lib("memcmp")
def memcmp(m, a, node):
    p, q, n = a
    need(m, p, n, node)
    need(m, q, n, node)
    for i in range(n):
        x, y = get(m, p, i, node), get(m, q, i, node)
        if x != y:
            return Sign(sign(x, y))
    return 0


@lib("memchr")
def memchr(m, a, node):
    p, c, n = a
    need(m, p, 0, node)
    for i in range(n):
        if get(m, p, i, node) == c & 255:
            return P(p, i)
    return None


@lib("strlen")
def strlen(m, a, node):
    return len(cstr(m, a[0], node))


def compare(m, p, q, n, node):
    i = 0
    while n is None or i < n:
        x, y = get(m, p, i, node), get(m, q, i, node)
        if x != y:
            return Sign(sign(x, y))
        if x == 0:
            return 0
        i += 1
    return 0


@lib("strcmp")
def strcmp(m, a, node):
    return compare(m, a[0], a[1], None, node)


@lib("strncmp")
def strncmp(m, a, node):
    need(m, a[0], 0, node)
    need(m, a[1], 0, node)
    return compare(m, a[0], a[1], a[2], node)


def write(m, d, at, data, node):
    for i, c in enumerate(data):
        put(m, d, at + i, c, node)


@lib("strcpy")
def strcpy(m, a, node):
    s = cstr(m, a[1], node) + b"\0"
    need(m, a[0], 0, node)
    write(m, a[0], 0, s, node)
    overlap(m, a[0], len(s), a[1], len(s), node)
    return a[0]


@lib("strncpy")
def strncpy(m, a, node):
    d, s, n = a
    need(m, d, n, node, True)
    need(m, s, 0, node)
    x = cstr(m, s, node, n)
    overlap(m, d, n, s, len(x), node)
    write(m, d, 0, x + bytes(n - len(x)), node)
    return d


@lib("strcat")
def strcat(m, a, node):
    at, s = len(cstr(m, a[0], node)), cstr(m, a[1], node) + b"\0"
    write(m, a[0], at, s, node)
    return a[0]


@lib("strncat")
def strncat(m, a, node):
    at, s = len(cstr(m, a[0], node)), cstr(m, a[1], node, a[2]) + b"\0"
    write(m, a[0], at, s, node)
    return a[0]


@lib("strchr", "strrchr")
def strchr(m, a, node):
    s = cstr(m, a[0], node) + b"\0"
    name = node.fn.name if node.fn.kind == "Id" else ""
    i = (s.rfind if name == "strrchr" else s.find)(bytes([a[1] & 255]))
    return None if i < 0 else P(a[0], i)


@lib("strstr")
def strstr(m, a, node):
    i = cstr(m, a[0], node).find(cstr(m, a[1], node))
    return None if i < 0 else P(a[0], i)


@lib("strspn")
def strspn(m, a, node):
    s, k = cstr(m, a[0], node), cstr(m, a[1], node)
    return next((i for i, c in enumerate(s) if c not in k), len(s))


@lib("strcspn")
def strcspn(m, a, node):
    s, k = cstr(m, a[0], node), cstr(m, a[1], node)
    return next((i for i, c in enumerate(s) if c in k), len(s))


@lib("strpbrk")
def strpbrk(m, a, node):
    i = strcspn(m, a, node)
    return P(a[0], i) if get(m, a[0], i, node) else None


# -- <ctype.h>, "C" locale ----------------------------------------------------------
class Truth(int):
    """Zero or an unspecified non-zero value."""


CTYPE = {
    "isdigit": lambda c: 48 <= c <= 57,
    "isxdigit": lambda c: chr(c) in "0123456789abcdefABCDEF",
    "isupper": lambda c: 65 <= c <= 90,
    "islower": lambda c: 97 <= c <= 122,
    "isalpha": lambda c: 65 <= c <= 90 or 97 <= c <= 122,
    "isalnum": lambda c: 48 <= c <= 57 or 65 <= c <= 90 or 97 <= c <= 122,
    "isspace": lambda c: c == 32 or 9 <= c <= 13,
    "isblank": lambda c: c in (32, 9),
    "isprint": lambda c: 32 <= c <= 126,
    "isgraph": lambda c: 33 <= c <= 126,
    "iscntrl": lambda c: c < 32 or c == 127,
    "ispunct": lambda c: 33 <= c <= 126 and not chr(c).isalnum(),
}


def _ctype(name, test):
    def f(m, a, node):
        c = a[0]
        if not -1 <= c <= 255:
            m.ub("ctype", node, "%s argümanı geçersiz (%d)" % (name, c), "invalid argument of %s (%d)" % (name, c))
        return Truth(c >= 0 and test(c))
    LIBRARY[name] = f


for _n, _t in CTYPE.items():
    _ctype(_n, _t)


@lib("toupper", "tolower")
def toupper(m, a, node):
    c = a[0]
    if not -1 <= c <= 255:
        m.ub("ctype", node, "toupper/tolower argümanı geçersiz (%d)" % c, "invalid argument of toupper/tolower (%d)" % c)
    if node.fn.name == "toupper":
        return c - 32 if 97 <= c <= 122 else c
    return c + 32 if 65 <= c <= 90 else c


# -- <stdlib.h> ----------------------------------------------------------------------------
@lib("abs", "labs", "llabs")
def c_abs(m, a, node):
    return m.fit(abs(a[0]), node.type, node)


def number(s, base):
    """(value or None, characters consumed) in the way of strtol."""
    r = re.match(rb"[ \t\n\v\f\r]*([+-]?)", s)
    i = r.end()
    if base in (0, 16) and re.match(rb"0[xX][0-9a-fA-F]", s[i:]):
        i, base = i + 2, 16
    elif base == 0:
        base = 8 if s[i:i + 1] == b"0" else 10
    j, v = i, 0
    while j < len(s):
        c = chr(s[j]).lower()
        d = ord(c) - 48 if c.isdigit() and ord(c) < 58 else ord(c) - 87 if "a" <= c <= "z" else 99
        if d >= base:
            break
        v, j = v * base + d, j + 1
    if j == i:
        return None, 0
    return (-v if r.group(1) == b"-" else v), j


@lib("atoi", "atol", "atoll")
def atoi(m, a, node):
    v = number(cstr(m, a[0], node), 10)[0] or 0
    lo, hi = m.pf.range(node.type.k)
    if not lo <= v <= hi:
        m.ub("atoi", node, "sonuç dönüş tipine sığmıyor", "the result does not fit into the return type")
    return v


@lib("strtol", "strtoll", "strtoul", "strtoull")
def strtol(m, a, node):
    s, end, base = a
    from . import typesys as T
    from .interp import Unsupported
    if base != 0 and not 2 <= base <= 36:
        raise Unsupported("strtol tabanı geçersiz", "invalid base of strtol", node)
    v, n = number(cstr(m, s, node), base)
    if end is not None:
        m.store(end, T.ptr(T.CHAR), P(s, n), node)
    lo, hi = m.pf.range(node.type.k)
    v = v or 0
    if lo == 0:
        neg, v = v < 0, abs(v)
        v = hi if v > hi else (-v & hi if neg else v)
        return v
    return min(max(v, lo), hi)


@lib("malloc", "calloc")
def malloc(m, a, node):
    from .interp import Obj, Ptr, Unsupported
    n = a[0] * (a[1] if len(a) > 1 else 1)
    if n == 0:
        raise Unsupported("0 baytlık bellek isteği", "allocation of 0 bytes", node)
    if n > 1 << 20:
        raise Unsupported("çok büyük bellek isteği", "very large allocation", node)
    o = Obj("malloc", n, None, len(a) > 1)
    o.tag = "heap"
    return Ptr(o)


@lib("free")
def free(m, a, node):
    p = a[0]
    if p is None:
        return None
    need(m, p, 0, node)
    if p.obj.tag != "heap" or p.off != 0:
        m.ub("free", node, "malloc ile alınmamış adres serbest bırakılıyor", "free of an address not returned by malloc")
    p.obj.alive = False
    return None


@lib("exit", "abort", "_Exit")
def c_exit(m, a, node):
    from .interp import Stop
    raise Stop(node.fn.name if node.fn.kind == "Id" else "exit", node)


@lib("__mc_assert")
def c_assert(m, a, node):
    from .interp import Stop
    if a[0] == 0:
        raise Stop("assert", node)
    return None


# -- <math.h> -----------------------------------------------------------------------------------
def c_round(x):
    return math.copysign(math.floor(abs(x) + 0.5), x) if abs(x) < 2 ** 52 else x


def keep(f):
    return lambda x: f(x) if math.isfinite(x) else x


def c_fmax(x, y):
    return y if x != x else x if y != y else max(x, y)


def c_fmin(x, y):
    return y if x != x else x if y != y else min(x, y)


MATH = {
    "fabs": abs, "sqrt": math.sqrt, "sin": math.sin, "cos": math.cos, "tan": math.tan, "asin": math.asin,
    "acos": math.acos, "atan": math.atan, "atan2": math.atan2, "sinh": math.sinh, "cosh": math.cosh,
    "tanh": math.tanh, "exp": math.exp, "log": math.log, "log10": math.log10, "pow": math.pow,
    "fmod": math.fmod, "hypot": math.hypot, "copysign": math.copysign, "fmax": c_fmax, "fmin": c_fmin,
    "ceil": keep(lambda x: math.copysign(math.ceil(x), x)), "floor": keep(lambda x: math.copysign(math.floor(x), x)),
    "trunc": keep(lambda x: math.copysign(math.trunc(x), x)), "round": keep(c_round),
    "__mc_isnan": lambda x: Truth(x != x), "__mc_isinf": lambda x: Truth(x in (math.inf, -math.inf)),
    "__mc_isfinite": lambda x: Truth(math.isfinite(x)), "__mc_signbit": lambda x: Truth(math.copysign(1, x) < 0),
}


def _math(name, f):
    def run(m, a, node):
        try:
            v = f(*a)
        except ValueError:
            if name == "log" or name == "log10":
                v = -math.inf if a[0] == 0 else math.nan
            else:
                v = math.nan
        except OverflowError:
            v = math.inf
        if isinstance(v, Truth):
            return v
        return m.convert(float(v), node.type, node)
    LIBRARY[name] = run
    if not name.startswith("__mc"):
        LIBRARY[name + "f"] = run


for _n, _t in MATH.items():
    _math(_n, _t)


# -- <stdio.h>: formatting only ---------------------------------------------------------------------
SPEC = re.compile(rb"%([-+ #0]*)(\*|\d+)?(?:\.(\*|\d*))?(hh|h|ll|l|j|z|t|L)?(.)", re.S)


def formatted(m, fmt, args, node):
    from .interp import Unsupported
    out, pos, args = bytearray(), 0, list(args)

    def arg():
        if not args:
            m.ub("format", node, "biçim dizgisi için argüman eksik", "missing argument for the format string")
        return args.pop(0)
    while True:
        r = SPEC.search(fmt, pos)
        if not r:
            break
        out += fmt[pos:r.start()]
        pos = r.end()
        flags, width, prec, length, conv = r.groups()
        conv = chr(conv[0])
        if conv == "%":
            out += b"%"
            continue
        flags = flags.decode()
        w = arg() if width == b"*" else int(width or 0)
        if w < 0:
            flags, w = flags + "-", -w
        p = None if prec is None else (arg() if prec == b"*" else int(prec or 0))
        if p is not None and p < 0:
            p = None
        if conv in "diuxXoc":
            v = arg()
            if not isinstance(v, int):
                m.ub("format", node, "biçim ve argüman tipi uyuşmuyor", "format and argument type do not match")
            size = {None: 4, b"hh": 1, b"h": 2, b"l": m.pf.size["long"], b"ll": 8, b"j": 8,
                    b"z": m.pf.size["ptr"], b"t": m.pf.size["ptr"]}.get(length, 4)
            if conv == "c":
                s = bytes([v & 255])
                out += s.ljust(w) if "-" in flags else s.rjust(w)
                continue
            v &= (1 << (8 * size)) - 1
            if conv in "di" and v >> (8 * size - 1):
                v -= 1 << (8 * size)
            d = {"d": "%d", "i": "%d", "u": "%d", "x": "%x", "X": "%X", "o": "%o"}[conv] % abs(v)
            if p is not None:
                d = "" if p == 0 and v == 0 else d.rjust(p, "0")
            pre = "-" if v < 0 else "+" if "+" in flags and conv in "di" else " " if " " in flags and conv in "di" else ""
            if "#" in flags and v and conv in "xX":
                pre += "0" + conv
            elif "#" in flags and conv == "o" and not d.startswith("0"):
                d = "0" + d
        elif conv in "fFeEgG":
            v = arg()
            if not isinstance(v, float):
                m.ub("format", node, "biçim ve argüman tipi uyuşmuyor", "format and argument type do not match")
            if length == b"L":
                raise Unsupported("'long double' değer", "'long double' value", node)
            pre = "-" if math.copysign(1, v) < 0 else "+" if "+" in flags else " " if " " in flags else ""
            d = ("%" + ("#" if "#" in flags else "") + "." + str(6 if p is None else p) + conv) % abs(v)
            if not math.isfinite(v):
                flags = flags.replace("0", "")
            p = None
        elif conv == "s":
            s = cstr(m, arg(), node, p)
            out += s.ljust(w) if "-" in flags else s.rjust(w)
            continue
        else:
            raise Unsupported("printf biçimi '%%%s'" % conv, "printf conversion '%%%s'" % conv, node)
        if "-" in flags:
            t = (pre + d).ljust(w)
        elif "0" in flags and p is None:
            t = pre + d.rjust(w - len(pre), "0")
        else:
            t = (pre + d).rjust(w)
        out += t.encode("latin-1")
    return bytes(out + fmt[pos:])


@lib("sprintf")
def sprintf(m, a, node):
    s = formatted(m, cstr(m, a[1], node), a[2:], node)
    need(m, a[0], 0, node)
    write(m, a[0], 0, s + b"\0", node)
    return len(s)


@lib("snprintf")
def snprintf(m, a, node):
    if a[1] > 0x7FFFFFFF:
        from .interp import Unsupported         # POSIX libraries refuse such sizes, ISO C does not
        raise Unsupported("INT_MAX'tan büyük snprintf boyutu", "snprintf size above INT_MAX", node)
    s = formatted(m, cstr(m, a[2], node), a[3:], node)
    if a[1]:
        write(m, a[0], 0, s[:a[1] - 1] + b"\0", node)
    return len(s)


@lib("printf")
def printf(m, a, node):
    return len(formatted(m, cstr(m, a[0], node), a[1:], node))


@lib("puts")
def puts(m, a, node):
    cstr(m, a[0], node)
    return Truth(1)


@lib("putchar")
def putchar(m, a, node):
    return a[0] & 255
