"""C types, target platforms and type arithmetic."""

INT_RANK = {"bool": 0, "char": 1, "schar": 1, "uchar": 1, "short": 2, "ushort": 2, "int": 3,
            "uint": 3, "long": 4, "ulong": 4, "llong": 5, "ullong": 5}
TO_UNSIGNED = {"char": "uchar", "schar": "uchar", "short": "ushort", "int": "uint",
               "long": "ulong", "llong": "ullong"}
FLOATS = {"float": 1, "double": 2, "ldouble": 3}
COMPLEX = {"cfloat": 1, "cdouble": 2, "cldouble": 3}
NAMES = {"void": "void", "bool": "_Bool", "char": "char", "schar": "signed char",
         "uchar": "unsigned char", "short": "short", "ushort": "unsigned short", "int": "int",
         "uint": "unsigned int", "long": "long", "ulong": "unsigned long", "llong": "long long",
         "ullong": "unsigned long long", "float": "float", "double": "double",
         "ldouble": "long double", "cfloat": "float _Complex", "cdouble": "double _Complex",
         "cldouble": "long double _Complex", "va_list": "va_list", "unknown": "<unknown>"}
NOQ = frozenset()


class Platform(object):
    """Implementation-defined sizes. Everything is expressed in bytes."""

    def __init__(self, name, title, long=4, ptr=4, ldouble=8, char_signed=True, align8=8, msvc=False):
        self.name, self.title = name, title
        self.size = {"bool": 1, "char": 1, "schar": 1, "uchar": 1, "short": 2, "ushort": 2,
                     "int": 4, "uint": 4, "long": long, "ulong": long, "llong": 8, "ullong": 8,
                     "float": 4, "double": 8, "ldouble": ldouble, "ptr": ptr, "enum": 4,
                     "va_list": ptr if ptr == 4 else 24, "cfloat": 8, "cdouble": 16,
                     "cldouble": 2 * ldouble, "void": 1, "unknown": 4}
        self.align8 = align8
        self.char_signed = char_signed
        self.size_t = "uint" if ptr == 4 else ("ulong" if long == 8 else "ullong")
        self.ptrdiff_t = {"uint": "int", "ulong": "long", "ullong": "llong"}[self.size_t]
        self.wchar_t = "ushort" if msvc else "int"

    def signed(self, k):
        return k in ("schar", "short", "int", "long", "llong", "enum", "unknown") or (
            k == "char" and self.char_signed)

    def range(self, k):
        if k == "bool":
            return 0, 1
        bits = 8 * self.size[k]
        return (-(1 << (bits - 1)), (1 << (bits - 1)) - 1) if self.signed(k) else (0, (1 << bits) - 1)

    def macros(self):
        s = {"__STDC__": "1", "__STDC_VERSION__": "199901L", "__STDC_HOSTED__": "1",
             "__MISRACHECK__": "1", "__CHAR_BIT__": "8",
             "__SIZE_TYPE__": NAMES[self.size_t], "__PTRDIFF_TYPE__": NAMES[self.ptrdiff_t],
             "__WCHAR_TYPE__": NAMES[self.wchar_t], "__SIZEOF_LONG__": str(self.size["long"]),
             "__SIZEOF_POINTER__": str(self.size["ptr"]),
             "__INT64_TYPE__": "long" if self.size["long"] == 8 else "long long",
             "__INT64_C_SUFFIX__": "L" if self.size["long"] == 8 else "LL"}
        if not self.char_signed:
            s["__CHAR_UNSIGNED__"] = "1"
        return s


PLATFORMS = {
    "ilp32": Platform("ilp32", "32-bit MCU (int 32, long 32, pointer 32)"),
    "arm32": Platform("arm32", "ARM Cortex-M / AAPCS (plain char unsigned)", char_signed=False),
    "lp64": Platform("lp64", "64-bit Linux/macOS (long 64, pointer 64)", 8, 8, 16),
    "llp64": Platform("llp64", "64-bit Windows (long 32, pointer 64)", 4, 8, 8, msvc=True),
}


class TagDef(object):
    """struct / union / enum definition."""

    def __init__(self, kind, name, tok):
        self.kind, self.name, self.tok = kind, name, tok
        self.fields = []            # Field
        self.enumerators = []       # Symbol
        self.complete = False
        self.typedefs = []          # names of typedefs of this very type
        self.packed = False
        self.used = False           # used other than by its own declaration
        self.decl_tok = tok
        self.layout = {}

    @property
    def label(self):
        return self.name or (self.typedefs[0] if self.typedefs else "<anonymous>")


class Field(object):
    __slots__ = ("name", "type", "tok", "bits", "plain")

    def __init__(self, name, type, tok, bits=None):
        self.plain = False
        self.name, self.type, self.tok, self.bits = name, type, tok, bits


class Param(object):
    __slots__ = ("name", "type", "tok", "decl_type", "static_size", "sym")

    def __init__(self, name, type, tok, decl_type=None, static_size=None):
        self.name, self.type, self.tok = name, type, tok
        self.decl_type = decl_type or type      # before array/function adjustment
        self.static_size = static_size
        self.sym = None


class Type(object):
    __slots__ = ("k", "q", "to", "n", "params", "variadic", "proto", "tag", "alias")

    def __init__(self, k, q=NOQ, to=None, n=None, params=None, variadic=False, proto=True,
                 tag=None, alias=None):
        self.k, self.q, self.to, self.n = k, q, to, n
        self.params, self.variadic, self.proto = params, variadic, proto
        self.tag, self.alias = tag, alias

    def copy(self, **kw):
        t = Type(self.k, self.q, self.to, self.n, self.params, self.variadic, self.proto,
                 self.tag, self.alias)
        for a, b in kw.items():
            setattr(t, a, b)
        return t

    def with_q(self, q):
        if not q or q <= self.q:
            return self
        if self.k == "array":
            return self.copy(to=self.to.with_q(q))
        return self.copy(q=self.q | q)

    def unq(self):
        return self.copy(q=NOQ) if self.q else self

    is_int = property(lambda s: s.k in INT_RANK or s.k == "enum")
    is_float = property(lambda s: s.k in FLOATS or s.k in COMPLEX)
    is_arith = property(lambda s: s.k in INT_RANK or s.k == "enum" or s.k in FLOATS or s.k in COMPLEX)
    is_ptr = property(lambda s: s.k == "ptr")
    is_scalar = property(lambda s: s.is_arith or s.k == "ptr")
    is_record = property(lambda s: s.k in ("struct", "union"))
    is_fptr = property(lambda s: s.k == "ptr" and s.to.k == "func")
    is_voidp = property(lambda s: s.k == "ptr" and s.to.k == "void")
    is_objp = property(lambda s: s.k == "ptr" and s.to.k not in ("func", "void"))

    @property
    def complete(self):
        if self.k in ("struct", "union", "enum"):
            return self.tag.complete
        if self.k == "array":
            return self.n is not None and self.to.complete
        return self.k != "void"

    def names(self):
        """Typedef names met on the way down."""
        t = self
        while t is not None:
            if t.alias:
                yield t.alias
            t = t.to

    def __str__(self):
        return show(self)


def show(t, name="", alias=True):
    """C spelling of a declaration of ``name`` with type t."""
    quals = "".join(q + " " for q in ("const", "volatile", "restrict") if q in t.q)
    if alias and t.alias:
        return (quals + t.alias.name + " " + name).rstrip()
    if t.k == "ptr":
        inner = "*" + quals + name
        if t.to.k in ("array", "func") and not (alias and t.to.alias):
            inner = "(" + inner.rstrip() + ")"
        return show(t.to, inner.rstrip(), alias)
    if t.k == "array":
        return show(t.to, "%s[%s]" % (name, t.n if t.n is not None else ""), alias)
    if t.k == "func":
        ps = [show(p.type, "", alias) for p in t.params or []]
        if t.variadic:
            ps.append("...")
        if not ps and t.proto:
            ps = ["void"]
        return show(t.to, "%s(%s)" % (name, ", ".join(ps)), alias)
    if t.k in ("struct", "union", "enum"):
        base = "%s %s" % (t.tag.kind, t.tag.name) if t.tag.name else t.tag.label
    else:
        base = NAMES[t.k]
    return (quals + base + " " + name).rstrip()


def same(a, b, quals=True, top=False):
    """Compatible types (C99 6.2.7), qualifiers of the top level are ignored unless top."""
    if a is b:
        return True
    if a.k == "unknown" or b.k == "unknown":
        return True
    if top and quals and a.q != b.q:
        return False
    if a.k != b.k:
        return False
    if a.k == "ptr":
        return same(a.to, b.to, quals, True)
    if a.k == "array":
        ok = a.n is None or b.n is None or a.n == b.n or "vla" in (a.n, b.n)
        return ok and same(a.to, b.to, quals, True)
    if a.k == "func":
        if not same(a.to, b.to, quals, True):
            return False
        if not a.proto or not b.proto:
            return True
        return (a.variadic == b.variadic and len(a.params) == len(b.params)
                and all(same(x.type, y.type, quals) for x, y in zip(a.params, b.params)))
    if a.k in ("struct", "union", "enum"):
        x, y = a.tag, b.tag
        if x is y:
            return True
        return x.name == y.name and (x.tok.file, x.tok.line, x.tok.col) == (
            y.tok.file, y.tok.line, y.tok.col)
    return True


VOID = Type("void")
INT = Type("int")
UINT = Type("uint")
CHAR = Type("char")
DOUBLE = Type("double")
UNKNOWN = Type("unknown")
BOOL = Type("bool")


def ptr(t):
    return Type("ptr", to=t)


def decay(t):
    if t.k == "array":
        return Type("ptr", to=t.to)
    if t.k == "func":
        return Type("ptr", to=t)
    return t


def promote(t, pf):
    k = t.k
    if k in ("bool", "char", "schar", "uchar", "short", "ushort"):
        return INT              # int is 32 bits wide on every supported platform
    if k == "enum":
        return INT
    return t.unq() if t.q else t


def usual(a, b, pf):
    """Usual arithmetic conversions."""
    if a.k == "unknown" or b.k == "unknown":
        return a if b.k == "unknown" else b
    if a.k in COMPLEX or b.k in COMPLEX:
        r = max(COMPLEX.get(a.k, FLOATS.get(a.k, 0)), COMPLEX.get(b.k, FLOATS.get(b.k, 0)))
        return Type({1: "cfloat", 2: "cdouble", 3: "cldouble"}[r])
    if a.k in FLOATS or b.k in FLOATS:
        return Type(max((x.k for x in (a, b) if x.k in FLOATS), key=FLOATS.get))
    a, b = promote(a, pf), promote(b, pf)
    if a.k == b.k:
        return a
    ra, rb = INT_RANK[a.k], INT_RANK[b.k]
    sa, sb = pf.signed(a.k), pf.signed(b.k)
    if sa == sb:
        return a if ra >= rb else b
    s, u = (a, b) if sa else (b, a)
    if INT_RANK[u.k] >= INT_RANK[s.k]:
        return u
    if pf.size[s.k] > pf.size[u.k]:
        return s
    return Type(TO_UNSIGNED[s.k])


def layout(tag, pf):
    """(size, align, {id(field): (offset, bit_offset, bits)}) of a struct or union."""
    got = tag.layout.get(pf.name)
    if got:
        return got
    off, align, places, bitpos = 0, 1, {}, 0      # bitpos: absolute bit offset
    size = 0
    for f in tag.fields:
        if f.type.k == "array" and f.type.n is None:
            fs, fa = 0, alignof(f.type.to, pf)
        else:
            fs, fa = sizeof(f.type, pf) or 0, alignof(f.type, pf)
        if tag.packed:
            fa = 1
        if tag.kind == "union":
            places[id(f)] = (0, 0, f.bits)
            size = max(size, fs)
            align = max(align, fa)
            continue
        if f.bits is not None:
            unit = 8 * fs
            if f.bits == 0:
                bitpos = -(-bitpos // unit) * unit
                continue
            if bitpos // unit != (bitpos + f.bits - 1) // unit:
                bitpos = -(-bitpos // unit) * unit
            start = bitpos // unit * unit
            places[id(f)] = (start // 8, bitpos - start, f.bits)
            bitpos += f.bits
            if f.name:
                align = max(align, fa)
        else:
            off = -(-bitpos // 8)
            off = -(-off // fa) * fa
            places[id(f)] = (off, 0, None)
            bitpos = 8 * (off + fs)
            align = max(align, fa)
    if tag.kind != "union":
        size = -(-bitpos // 8)
    size = -(-size // align) * align
    tag.layout[pf.name] = (size, align, places)
    return tag.layout[pf.name]


def sizeof(t, pf):
    if t.k == "array":
        if t.n is None or t.n == "vla":
            return None
        s = sizeof(t.to, pf)
        return None if s is None else s * t.n
    if t.k in ("struct", "union"):
        return layout(t.tag, pf)[0] if t.tag.complete else None
    if t.k == "func":
        return 1
    return pf.size[t.k]


def alignof(t, pf):
    if t.k == "array":
        return alignof(t.to, pf)
    if t.k in ("struct", "union"):
        return layout(t.tag, pf)[1] if t.tag.complete else 1
    if t.k in ("llong", "ullong", "double", "cdouble"):
        return pf.align8
    if t.k == "cfloat":
        return 4
    if t.k == "va_list":
        return pf.size["ptr"]
    return pf.size.get(t.k, 1)
