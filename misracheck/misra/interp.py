"""Executes C functions of one translation unit on an abstract machine.

The machine follows the C99 rules strictly: whatever the standard leaves
undefined (null dereference, access outside an object, signed overflow, use of
an indeterminate value ...) raises UB instead of producing a value. Constructs
that cannot be modelled reliably raise Unsupported, nothing is guessed.
"""

import math
import struct

from . import typesys as T
from .cstdlib import LIBRARY, Sign, Truth

MAX_DEPTH = 150


class UB(Exception):
    """Undefined behaviour; kind is a stable key, node the place."""

    def __init__(self, kind, node, tr, en):
        Exception.__init__(self, en)
        self.kind, self.node, self.tr, self.en = kind, node, tr, en


class Unsupported(Exception):
    def __init__(self, tr, en, node=None):
        Exception.__init__(self, en)
        self.tr, self.en, self.node = tr, en, node


class Stop(Exception):
    """The program ends here: exit(), abort() or a failed assert()."""

    def __init__(self, kind, node):
        Exception.__init__(self, kind)
        self.kind, self.node = kind, node


class Limit(Exception):
    """Step budget exhausted: an endless or a very long loop."""


class Obj(object):
    __slots__ = ("name", "size", "data", "init", "ptrs", "const", "alive", "elem", "tag", "vague")

    def __init__(self, name, size, elem=None, zero=True, const=False, tag=None):
        self.name, self.size, self.elem = name, size, elem
        self.data = bytearray(size)
        self.init = bytearray(b"\1" * size if zero else size)
        self.ptrs = {}
        self.vague = {}             # offset -> value of which only the sign is defined
        self.const, self.alive, self.tag = const, True, tag


class Ptr(object):
    """Address inside an object; lo/hi are the limits of the array it points into."""
    __slots__ = ("obj", "off", "lo", "hi")

    def __init__(self, obj, off=0, lo=0, hi=None):
        self.obj, self.off, self.lo = obj, off, lo
        self.hi = obj.size if hi is None else hi

    def __eq__(self, o):
        return isinstance(o, Ptr) and o.obj is self.obj and o.off == self.off

    def __ne__(self, o):
        return not self == o

    def __hash__(self):
        return hash((id(self.obj), self.off))


class FPtr(object):
    __slots__ = ("sym",)

    def __init__(self, sym):
        self.sym = sym

    def __eq__(self, o):
        return isinstance(o, FPtr) and o.sym is self.sym

    def __ne__(self, o):
        return not self == o

    def __hash__(self):
        return hash(id(self.sym))


class Blob(object):
    """Value of a struct or union."""
    __slots__ = ("data", "init", "ptrs")

    def __init__(self, data, init, ptrs):
        self.data, self.init, self.ptrs = data, init, ptrs


BREAK, CONTINUE, RETURN = 1, 2, 3
CMP = frozenset("== != < > <= >=".split())
NEEDS_BYTES = frozenset(("char", "schar", "uchar"))


def f32(v):
    try:
        return struct.unpack("<f", struct.pack("<f", v))[0]
    except OverflowError:
        return math.copysign(float("inf"), v)


class Stub(object):
    """Replacement of a function that is not part of the translation unit."""

    def __init__(self, name, ret=0, outs=None):
        self.name, self.ret, self.outs = name, ret, outs or {}


class Machine(object):
    def __init__(self, pf, max_steps=60000):
        self.pf, self.max_steps = pf, max_steps
        self.statics = {}           # Symbol -> Obj
        self.initial = {}           # Symbol -> contents right after initialisation
        self.strings = {}
        self.ex = {k[2:]: getattr(self, k) for k in dir(self) if k.startswith("x_")}
        self.st = {k[2:]: getattr(self, k) for k in dir(self) if k.startswith("s_")}
        self.begin()

    def begin(self, keep=False):
        """Start a new run. keep: static locals live on, as between two calls of one program."""
        if not keep:
            self.statics.clear()
            self.initial.clear()
        else:
            for sym, o in self.statics.items():
                if sym.linkage != "none":
                    self.restore(o, self.initial[sym])
        self.ub_obj = None          # object whose limits were crossed last
        self.stubs = {}             # name -> Stub
        self.calls = {}             # name -> [argument list, ...]
        self.cov = set()
        self.steps, self.frames, self.depth = 0, [], 0
        self.returned = self.last_return = None

    @staticmethod
    def restore(o, saved):
        o.data[:], o.init[:], ptrs = saved
        o.ptrs = dict(ptrs)
        o.vague.clear()

    # -- helpers -----------------------------------------------------------------
    def ub(self, kind, node, tr, en):
        raise UB(kind, node, tr, en)

    def size(self, t, node=None):
        if t.k == "array" and t.n == "vla":
            raise Unsupported("değişken uzunluklu dizi (VLA)", "variable-length array", node)
        s = T.sizeof(t, self.pf)
        if s is None:
            raise Unsupported("tamamlanmamış tip", "incomplete type", node)
        return s

    def convert(self, v, to, node=None, frm=None):
        """Value conversion as if by assignment or cast to type ``to``."""
        k = to.k
        if to.is_int:
            if isinstance(v, (Sign, Truth)) and k != "bool":
                if v and (not self.pf.signed(k) or self.pf.size[k] < 4):
                    self.vague_value(node)
                return v
            if isinstance(v, int):
                if k == "bool":
                    return int(v != 0)
                bits = 8 * self.pf.size[k]
                lo = v & ((1 << bits) - 1)
                if self.pf.signed(k) and lo >> (bits - 1):
                    lo -= 1 << bits
                return lo
            if isinstance(v, float):
                if k == "bool":
                    return int(v != 0)
                if v != v or v in (math.inf, -math.inf):
                    self.ub("float-int", node, "NaN/sonsuz değer tamsayıya çevriliyor",
                            "NaN or infinity converted to an integer")
                i = int(v)
                lo, hi = self.pf.range(k)
                if not lo <= i <= hi:
                    self.ub("float-int", node, "kayan noktalı değer '%s' tipine sığmıyor" % to,
                            "floating value does not fit into '%s'" % to)
                return i
            if k == "bool":
                return int(v is not None)
            if v is None:
                return 0
            raise Unsupported("göstericinin tamsayı değeri", "integer value of a pointer", node)
        if to.is_float:
            if k == "float":
                return f32(float(v))
            if k == "double" or (k == "ldouble" and self.pf.size[k] == 8):
                return float(v)
            raise Unsupported("'%s' aritmetiği" % to, "'%s' arithmetic" % to, node)
        if k == "ptr":
            if isinstance(v, int):
                if v == 0:
                    return None
                raise Unsupported("tamsayıdan üretilen adres (donanım yazmacı?)",
                                  "address made from an integer (hardware register?)", node)
            return v
        if k in ("struct", "union", "void"):
            return v
        raise Unsupported("'%s' tipi" % to, "type '%s'" % to, node)

    @staticmethod
    def vague_value(node):
        raise Unsupported("standardın yalnızca işaretini belirlediği bir değer kullanılıyor (strcmp, isdigit ...)",
                          "the standard defines only the sign of this value (strcmp, isdigit ...)", node)

    def truth(self, v, node):
        if isinstance(v, (int, float)):
            return v != 0
        if isinstance(v, Blob):
            raise Unsupported("yapı tipinde koşul", "structure used as a condition", node)
        return v is not None

    # -- memory ----------------------------------------------------------------------
    def check(self, p, n, node, write=False):
        if p is None:
            self.ub("null", node, "NULL gösterici üzerinden erişim", "access through a null pointer")
        if not isinstance(p, Ptr):
            raise Unsupported("fonksiyon adresi üzerinden veri erişimi", "data access through a function", node)
        o = p.obj
        if not o.alive:
            self.ub("dangling", node, "ömrü bitmiş nesneye erişim ('%s')" % o.name,
                    "access to an object after its lifetime ('%s')" % o.name)
        if p.off < p.lo or p.off + n > p.hi:
            self.ub_obj = o
            self.ub("bounds", node, "'%s' sınırlarının dışına erişim" % o.name,
                    "access outside the bounds of '%s'" % o.name)
        if write and o.const:
            self.ub("const-write", node, "değiştirilemez nesneye yazma ('%s')" % o.name,
                    "write to a read-only object ('%s')" % o.name)

    def load(self, p, t, node, bits=None):
        k = t.k
        if k == "array":
            return self.decay(p, t)
        if k == "func":
            return p
        n = self.size(t, node)
        self.check(p, n, node)
        o, a = p.obj, p.off
        if k in ("struct", "union"):
            if o.vague:
                self.vague_value(node)
            return Blob(bytes(o.data[a:a + n]), bytes(o.init[a:a + n]),
                        {i - a: v for i, v in o.ptrs.items() if a <= i < a + n})
        self.punning(o, a, n, node)
        if 0 in o.init[a:a + n]:
            self.ub("uninit", node, "ilk değer verilmemiş nesne okunuyor ('%s')" % o.name,
                    "read of an uninitialised object ('%s')" % o.name)
        if k == "ptr":
            v = o.ptrs.get(a)
            if v is None and any(o.data[a:a + n]):
                raise Unsupported("bayt düzeyinde üretilen gösterici", "pointer built from bytes", node)
            return v
        if o.ptrs and any(a - self.pf.size["ptr"] < i < a + n for i in o.ptrs):
            raise Unsupported("göstericinin baytları okunuyor", "bytes of a pointer are read", node)
        if o.vague:
            for i, x in o.vague.items():
                if i == a and n == 4:
                    return x
                if i < a + n and a < i + 4:
                    self.vague_value(node)
        raw = o.data[a:a + n]
        if k in T.FLOATS:
            if n > 8:
                raise Unsupported("'long double' değer", "'long double' value", node)
            return struct.unpack("<f" if n == 4 else "<d", raw)[0]
        v = int.from_bytes(raw, "little")
        if bits is not None:
            pos, w = bits
            v = (v >> pos) & ((1 << w) - 1)
            if self.pf.signed(k) and k != "enum" and v >> (w - 1):
                v -= 1 << w
            return v
        if self.pf.signed(k) and v >> (8 * n - 1):
            v -= 1 << (8 * n)
        return v

    def punning(self, o, a, n, node):
        if n > 1 and (a % n if n <= 8 else a % 8) and o.tag != "packed":
            self.ub("align", node, "hizasız erişim ('%s')" % o.name, "misaligned access ('%s')" % o.name)
        if n > 1 and o.elem in NEEDS_BYTES:
            raise Unsupported("bayt dizisine başka tiple erişim", "byte array accessed as another type", node)

    def store(self, p, t, v, node, bits=None, force=False):
        k = t.k
        n = self.size(t, node)
        self.check(p, n, node, not force)
        o, a = p.obj, p.off
        if o.ptrs:
            for i in [i for i in o.ptrs if a - self.pf.size["ptr"] < i < a + n]:
                del o.ptrs[i]
        if o.vague:
            for i in [i for i in o.vague if i < a + n and a < i + 4]:
                del o.vague[i]
        if isinstance(v, (Sign, Truth)) and v:
            if n != 4 or bits is not None:
                self.vague_value(node)
            o.vague[a] = v
        if isinstance(v, Blob):
            o.data[a:a + n], o.init[a:a + n] = v.data, v.init
            for i, x in v.ptrs.items():
                o.ptrs[a + i] = x
            return v
        self.punning(o, a, n, node)
        if k == "ptr":
            if v is None:
                o.data[a:a + n] = bytes(n)
            else:
                o.data[a:a + n] = b"\xEE" * n
                o.ptrs[a] = v
        elif k in T.FLOATS:
            if n > 8:
                raise Unsupported("'long double' değer", "'long double' value", node)
            o.data[a:a + n] = struct.pack("<f" if n == 4 else "<d", v)
        else:
            if bits is not None:
                pos, w = bits
                old = int.from_bytes(o.data[a:a + n], "little")
                m = ((1 << w) - 1) << pos
                new = (old & ~m) | ((v << pos) & m)
                o.data[a:a + n] = new.to_bytes(n, "little")
                o.init[a:a + n] = b"\1" * n
                v = (v & ((1 << w) - 1))
                if self.pf.signed(k) and k != "enum" and v >> (w - 1):
                    v -= 1 << w
                return v
            o.data[a:a + n] = (v & ((1 << (8 * n)) - 1)).to_bytes(n, "little")
        o.init[a:a + n] = b"\1" * n
        return v

    def decay(self, p, t):
        """Array lvalue to pointer: remember the limits of this very array."""
        if p is None or t.n in (None, "vla"):
            return p
        n = self.size(t)
        if t.n == 1 and p.off + n < p.obj.size and p.obj.size - p.off - n < 8:
            return Ptr(p.obj, p.off, p.off, p.obj.size)
        return Ptr(p.obj, p.off, p.off, min(p.off + n, p.hi))

    def step_ptr(self, p, n, t, node):
        """p + n elements of type t"""
        if p is None:
            if n == 0:
                return None
            self.ub("null", node, "NULL gösterici üzerinde aritmetik", "arithmetic on a null pointer")
        if not isinstance(p, Ptr):
            raise Unsupported("fonksiyon göstericisi aritmetiği", "arithmetic on a function pointer", node)
        off = p.off + n * self.size(t, node)
        if off < p.lo or off > p.hi:
            self.ub_obj = p.obj
            self.ub("bounds", node, "gösterici '%s' sınırlarının dışına taşıyor" % p.obj.name,
                    "pointer leaves the bounds of '%s'" % p.obj.name)
        return Ptr(p.obj, off, p.lo, p.hi)

    # -- objects -----------------------------------------------------------------------
    @staticmethod
    def elem(t):
        while t.k == "array":
            t = t.to
        return t.k

    def new_obj(self, name, t, zero=True, const=False, node=None):
        tag = "packed" if t.is_record and t.tag.packed else None
        return Obj(name, self.size(t, node), self.elem(t), zero, const, tag)

    def static(self, sym):
        o = self.statics.get(sym)
        if o is None:
            t = sym.type
            if t.k == "array" and t.n is None:
                raise Unsupported("boyutu bilinmeyen harici dizi '%s'" % sym.name,
                                  "extern array '%s' of unknown size" % sym.name, None)
            o = self.statics[sym] = self.new_obj(sym.name, t, True, "const" in self.elem_quals(t))
            init = None
            for d in sym.decls:
                if d.init is not None:
                    init = d.init
            if init is None:
                init = getattr(sym, "static_init", None)
            if init is not None:
                self.init_obj(o, t, init)
            self.initial[sym] = (bytes(o.data), bytes(o.init), dict(o.ptrs))
        return o

    @staticmethod
    def elem_quals(t):
        while t.k == "array":
            t = t.to
        return t.q

    def init_obj(self, o, t, init):
        for path, st, e in init.binds:
            off, bits, cur = 0, None, t
            for step in path:
                if cur.k == "array":
                    off += step * self.size(cur.to)
                    cur = cur.to
                else:
                    a, _, places = T.layout(cur.tag, self.pf)
                    pl = places[id(step)]
                    off += pl[0]
                    bits = (pl[1], pl[2]) if pl[2] is not None else None
                    cur = step.type
            p = Ptr(o, off)
            if st.k == "array":
                self.put_string(o, off, st, e)
            else:
                v = self.convert(self.ev(e), st, e)
                self.store(p, st, v, e, bits, True)

    def put_string(self, o, off, t, e):
        w = self.size(t.to)
        codes = (e.codes + [0])[:t.n]
        for i, c in enumerate(codes):
            self.store(Ptr(o, off + i * w), t.to, self.convert(c, t.to), e, None, True)

    def lookup(self, sym, node):
        if sym.static_storage:
            if getattr(sym, "func_name", None):
                return self.string_obj(sym, [ord(c) for c in sym.func_name], T.CHAR)
            return self.static(sym)
        fr = self.frames[-1]
        o = fr.get(sym)
        if o is None:
            o = fr[sym] = self.new_obj(sym.name, sym.type, False, "const" in self.elem_quals(sym.type), node)
        return o

    def string_obj(self, key, codes, el):
        o = self.strings.get(key)
        if o is None:
            w = self.size(el)
            o = Obj("string literal", w * (len(codes) + 1), el.k, True)
            for i, c in enumerate(codes):
                o.data[i * w:(i + 1) * w] = (c & ((1 << (8 * w)) - 1)).to_bytes(w, "little")
            o.const = True
            self.strings[key] = o
        return o

    # -- lvalues -------------------------------------------------------------------------
    def member(self, n):
        """(offset, bits) of a Member node, looking through anonymous members."""
        got = n.__dict__.get("_place")
        if got is None:
            rec = n.e.type
            if n.arrow:
                rec = T.decay(rec).to
            if n.field is None:
                raise Unsupported("bilinmeyen üye", "unknown member", n)

            def find(tag):
                places = T.layout(tag, self.pf)[2]
                for f in tag.fields:
                    pl = places.get(id(f))
                    if f is n.field:
                        return pl[0], ((pl[1], pl[2]) if pl[2] is not None else None)
                    if f.name is None and f.type.is_record:
                        r = find(f.type.tag)
                        if r is not None:
                            return pl[0] + r[0], r[1]
                return None
            got = n._place = find(rec.tag)
        return got

    def addr(self, n):
        """(pointer, bits) of an lvalue."""
        k = n.kind
        if k == "Id":
            if n.sym is None:
                raise Unsupported("bildirilmemiş '%s'" % n.name, "undeclared '%s'" % n.name, n)
            if n.sym.kind == "func":
                return FPtr(n.sym), None
            return Ptr(self.lookup(n.sym, n)), None
        if k == "Index":
            a, b = self.ev(n.l), self.ev(n.r)
            if isinstance(a, int) and T.decay(n.r.type).is_ptr:
                a, b = b, a
            if a is None:
                self.ub("null", n, "NULL gösterici indisleniyor", "null pointer is subscripted")
            return self.step_ptr(a, b, n.type, n), None
        if k == "Member":
            if n.arrow:
                p = self.ev(n.e)
                if p is None:
                    self.ub("null", n, "NULL gösterici üzerinden '%s' üyesine erişim" % n.name,
                            "member '%s' accessed through a null pointer" % n.name)
            elif n.e.kind in ("Call", "Cond", "Assign", "StmtExpr"):
                o = self.new_obj("temporary", n.e.type)
                self.store(Ptr(o), n.e.type, self.ev(n.e), n)
                p = Ptr(o)
            else:
                p = self.addr(n.e)[0]
            if not isinstance(p, Ptr):
                raise Unsupported("fonksiyon adresi üzerinden veri erişimi", "data access through a function", n)
            off, bits = self.member(n)
            return Ptr(p.obj, p.off + off, p.lo, p.hi), bits
        if k == "Unary" and n.op == "*":
            p = self.ev(n.e)
            if p is None:
                self.ub("null", n, "NULL gösterici çözülüyor", "null pointer is dereferenced")
            return p, None
        if k == "Str":
            el = n.type.to
            return Ptr(self.string_obj(id(n), n.codes, el)), None
        if k == "CompoundLit":
            o = self.new_obj("compound literal", n.type)
            self.init_obj(o, n.type, n.init)
            return Ptr(o), None
        raise Unsupported("desteklenmeyen sol taraf ifadesi", "unsupported lvalue", n)

    # -- expressions -----------------------------------------------------------------------
    def ev(self, n):
        self.steps += 1
        if self.steps > self.max_steps:
            raise Limit()
        v = n.cv
        if v is not None:
            if n.__dict__.get("overflow"):
                self.overflow(n)
            t = n.type
            if t.is_float:
                return self.convert(v, t, n)
            if t.k == "ptr":
                return None if v == 0 else self.convert(v, t, n)
            return v
        f = self.ex.get(n.kind)
        if f is None:
            raise Unsupported("desteklenmeyen ifade (%s)" % n.kind, "unsupported expression (%s)" % n.kind, n)
        return f(n)

    def rvalue(self, n):
        p, bits = self.addr(n)
        return self.load(p, n.type, n, bits)

    x_Id = x_Index = x_Member = x_Str = rvalue

    def x_CompoundLit(self, n):
        return self.rvalue(n)

    def overflow(self, n):
        self.ub("overflow", n, "işaretli tamsayı taşması ('%s')" % getattr(n, "op", ""),
                "signed integer overflow ('%s')" % getattr(n, "op", ""))

    def x_Unary(self, n):
        op = n.op
        if op == "&":
            if n.e.type.k == "func":
                return self.ev(n.e)
            if n.e.kind == "Unary" and n.e.op == "*":
                return self.ev(n.e.e)
            return self.addr(n.e)[0]
        if op == "*":
            return self.rvalue(n)
        v = self.ev(n.e)
        if op == "!":
            return int(not self.truth(v, n))
        if isinstance(v, (Sign, Truth)) and v:
            self.vague_value(n)
        v = self.convert(v, n.type, n)
        if op == "+":
            return v
        if op == "~":
            return self.convert(~v, n.type, n)
        return self.fit(-v, n.type, n)

    def fit(self, v, t, n):
        """Result of an arithmetic operation carried out in type t."""
        if isinstance(v, float):
            return f32(v) if t.k == "float" else v
        lo, hi = self.pf.range(t.k)
        if lo <= v <= hi:
            return v
        if lo < 0:
            self.overflow(n)
        return v & hi

    def cond(self, n):
        """Truth value of a condition; records the outcome."""
        v = self.truth(self.ev(n), n)
        self.cov.add((id(n), v))
        return v

    def x_Binary(self, n):
        op = n.op
        if op == ",":
            self.ev(n.l)
            return self.ev(n.r)
        if op == "&&":
            return int(self.cond(n.l) and self.cond(n.r))
        if op == "||":
            return int(self.cond(n.l) or self.cond(n.r))
        a, b = self.ev(n.l), self.ev(n.r)
        ta, tb = T.decay(n.l.type), T.decay(n.r.type)
        if op in CMP:
            if ta.is_arith and tb.is_arith:
                for x, y in ((a, b), (b, a)):
                    if isinstance(x, (Sign, Truth)) and x and (
                            y != 0 or (isinstance(x, Truth) and op not in ("==", "!="))):
                        self.vague_value(n)
                ct = T.usual(ta, tb, self.pf)
                a, b = self.convert(a, ct, n), self.convert(b, ct, n)
                self.cov.add((id(n), "<" if a < b else ("=" if a == b else ">")))
            else:
                a = None if isinstance(a, int) and a == 0 else a
                b = None if isinstance(b, int) and b == 0 else b
                if op in ("==", "!="):
                    return int((a == b) == (op == "=="))
                if not (isinstance(a, Ptr) and isinstance(b, Ptr) and a.obj is b.obj):
                    self.ub("ptr-compare", n, "farklı nesnelerin adresleri sıralanıyor",
                            "relational comparison of unrelated pointers")
                a, b = a.off, b.off
            return int(a == b if op == "==" else a != b if op == "!=" else a < b if op == "<" else
                       a > b if op == ">" else a <= b if op == "<=" else a >= b)
        return self.arith(n, op, a, b, ta, tb)

    def arith(self, n, op, a, b, ta, tb):
        if ta.is_ptr or tb.is_ptr:
            if op == "-" and ta.is_ptr and tb.is_ptr:
                if a is None and b is None:
                    return 0
                if not (isinstance(a, Ptr) and isinstance(b, Ptr) and a.obj is b.obj):
                    self.ub("ptr-diff", n, "farklı nesnelerin adresleri çıkarılıyor",
                            "difference of unrelated pointers")
                return (a.off - b.off) // self.size(ta.to, n)
            if ta.is_ptr:
                return self.step_ptr(a, b if op == "+" else -b, ta.to, n)
            return self.step_ptr(b, a, tb.to, n)
        if (isinstance(a, (Sign, Truth)) and a) or (isinstance(b, (Sign, Truth)) and b):
            self.vague_value(n)
        if op in ("<<", ">>"):
            ct = T.promote(ta, self.pf)
            a = self.convert(a, ct, n)
            if not 0 <= b < 8 * self.pf.size[ct.k]:
                self.ub("shift", n, "kaydırma miktarı geçersiz (%d)" % b, "invalid shift count (%d)" % b)
            if op == ">>":
                return a >> b
            if a < 0:
                self.ub("shift", n, "negatif değer sola kaydırılıyor", "left shift of a negative value")
            return self.fit(a << b, ct, n)
        ct = T.usual(ta, tb, self.pf)
        a, b = self.convert(a, ct, n), self.convert(b, ct, n)
        if op in ("/", "%") and b == 0:
            self.ub("div0", n, "sıfıra bölme", "division by zero")
        if isinstance(a, float):
            v = a + b if op == "+" else a - b if op == "-" else a * b if op == "*" else a / b
            v = self.fit(v, ct, n)
            if not math.isfinite(v) and math.isfinite(a) and math.isfinite(b):
                self.ub("float-overflow", n, "kayan noktalı taşma", "floating point overflow")
            return v
        if op == "+":
            v = a + b
        elif op == "-":
            v = a - b
        elif op == "*":
            v = a * b
        elif op in ("/", "%"):
            q = abs(a) // abs(b)
            q = q if (a < 0) == (b < 0) else -q
            self.fit(q, ct, n)
            v = q if op == "/" else a - q * b
        else:
            v = a & b if op == "&" else a | b if op == "|" else a ^ b
        return self.fit(v, ct, n)

    def x_Assign(self, n):
        p, bits = self.addr(n.l)
        t = n.l.type
        if n.op == "=":
            v = self.convert(self.ev(n.r), t, n)
            return self.store(p, t, v, n, bits)
        old = self.load(p, t, n, bits)
        r = self.ev(n.r)
        v = self.arith(n, n.op[:-1], old, r, T.decay(t), T.decay(n.r.type))
        return self.store(p, t, self.convert(v, t, n), n, bits)

    def x_IncDec(self, n):
        p, bits = self.addr(n.e)
        t = n.e.type
        old = self.load(p, t, n, bits)
        v = self.arith(n, n.op[0], old, 1, T.decay(t), T.INT)
        new = self.store(p, t, self.convert(v, t, n), n, bits)
        return new if n.prefix else old

    def x_Cond(self, n):
        v = self.ev(n.a if self.cond(n.c) else n.b)
        return self.convert(v, n.type, n) if n.type.is_scalar else v

    def x_Cast(self, n):
        v = self.ev(n.e)
        return None if n.type.k == "void" else self.convert(v, n.type, n)

    def x_SizeofE(self, n):
        raise Unsupported("çalışma zamanında sizeof", "run-time sizeof", n)

    x_SizeofT = x_SizeofE

    def x_StmtExpr(self, n):
        raise Unsupported("deyim ifadesi (GNU)", "statement expression (GNU)", n)

    def x_VaArg(self, n):
        raise Unsupported("değişken sayıda argüman", "variable arguments", n)

    def x_Call(self, n):
        if n.fn.kind == "Id" and n.fn.sym is not None and n.fn.sym.kind == "func":
            f = n.fn.sym
        elif n.fn.kind == "Id" and n.fn.sym is None:
            raise Unsupported("bildirilmemiş fonksiyon '%s'" % n.fn.name, "undeclared function '%s'" % n.fn.name, n)
        else:
            e = n.fn
            while e.kind == "Unary" and e.op == "*":
                e = e.e
            v = self.ev(e)
            if v is None:
                self.ub("null-call", n, "NULL fonksiyon göstericisi çağrılıyor", "call through a null function pointer")
            if not isinstance(v, FPtr):
                raise Unsupported("bilinmeyen fonksiyon adresi", "unknown function address", n)
            f = v.sym
        args = [self.ev(a) for a in n.args]
        ft = f.type
        if ft.proto:
            if len(args) < len(ft.params):
                raise Unsupported("eksik argüman", "missing argument", n)
            args = [self.convert(a, p.type, x) if i < len(ft.params) else a for i, (a, p, x) in enumerate(
                zip(args, list(ft.params) + [None] * len(args), n.args))]
        return self.call(f, args, n)

    def call(self, f, args, node):
        if f.body is not None:
            return self.run(f, args, node)
        if f.tok.file.system:
            lib = LIBRARY.get(f.name)
            if lib is None:
                raise Unsupported("standart kütüphane fonksiyonu '%s'" % f.name,
                                  "standard library function '%s'" % f.name, node)
            return lib(self, args, node)
        s = self.stubs.get(f.name)
        if s is None:
            raise Unsupported("'%s' için vekil (stub) üretilemedi" % f.name,
                              "no stub available for '%s'" % f.name, node)
        if f.noreturn:
            raise Stop(f.name, node)
        self.calls.setdefault(f.name, []).append(args)
        for i, v in s.outs.items():
            if args[i] is not None:
                t = f.type.params[i].type.to
                self.store(args[i], t, v if not isinstance(v, int) else self.convert(v, t), node)
        return s.ret

    def run(self, f, args, node):
        """Call a function of this translation unit."""
        if self.depth >= MAX_DEPTH:
            raise Limit()
        if f.type.variadic:
            raise Unsupported("değişken sayıda argüman alan '%s'" % f.name, "variadic function '%s'" % f.name, node)
        frame = {}
        self.depth += 1
        for p, v in zip(f.body.ftype.params, args):
            if p.sym is None:
                continue
            o = frame[p.sym] = self.new_obj(p.name, p.type, False)
            self.store(Ptr(o), p.type, v, p, None, True)
        self.frames.append(frame)
        self.cov.add((id(f.body), "entry"))
        r = self.exec(f.body.body)
        self.frames.pop()
        self.depth -= 1
        for o in frame.values():
            o.alive = False
        v, ret = (self.returned if r == RETURN else (None, None))
        self.last_return = ret
        if f.type.to.k == "void":
            return None
        if ret is None or ret.e is None:
            if node is None or (node.up is not None and node.up.kind not in ("ExprStmt",)):
                self.ub("no-return", node or f.body, "'%s' değer döndürmeden bitiyor" % f.name,
                        "'%s' ends without returning a value" % f.name)
            return 0
        return v

    # -- statements ----------------------------------------------------------------------------
    def inside(self, n, target):
        got = n.__dict__.get("_labels")
        if got is None:
            got = n._labels = {id(x) for x in n.walk() if x.kind in ("Case", "Default", "Label")}
        return id(target) in got

    def exec(self, n, seek=None):
        """Run a statement; seek: jump target inside n (switch label or goto)."""
        r = self.st[n.kind](n, seek)
        while type(r) is str:                       # goto: look for the label from inside out
            lab = self.label(n, r)
            if lab is None:
                return r
            r = self.st[n.kind](n, lab)
        return r

    def label(self, n, name):
        for x in n.walk():
            if x.kind == "Label" and x.name == name:
                return x
        return None

    def s_Compound(self, n, seek):
        for x in n.items:
            if seek is not None:
                if x.kind == "Decl" or not self.inside(x, seek):
                    continue
            r = self.exec(x, seek)
            seek = None
            if r is not None:
                return r
        return None

    def s_ExprStmt(self, n, seek):
        self.ev(n.e)

    def s_Null(self, n, seek):
        self.steps += 1

    def s_Decl(self, n, seek):
        for v in n.decls:
            s = v.sym
            if s.kind != "var":
                continue
            if v.storage == "static":
                if v.init is not None:
                    s.static_init = v.init
                continue
            if v.storage == "extern":
                continue
            o = self.frames[-1][s] = self.new_obj(s.name, s.type, False, "const" in self.elem_quals(s.type), v)
            if v.init is not None:
                if v.init.kind == "InitList" or s.type.k == "array":
                    o.init[:] = b"\1" * o.size
                self.init_obj(o, s.type, v.init)

    def s_If(self, n, seek):
        if seek is not None:
            c = self.inside(n.t, seek)
        else:
            c = self.cond(n.c)
        if c:
            return self.exec(n.t, seek)
        if n.f is not None:
            return self.exec(n.f, seek)
        return None

    def s_Switch(self, n, seek):
        if seek is None:
            v = self.convert(self.ev(n.c), T.promote(T.decay(n.c.type), self.pf), n)
            for c in n.cases:
                hi = c.e2.cv if c.e2 is not None else c.e.cv
                if c.e.cv <= v <= hi:
                    seek = c
                    break
            else:
                seek = n.default
            self.cov.add((id(n), id(seek) if seek is not None else 0))
            if seek is None:
                return None
        r = self.exec(n.body, seek)
        return None if r == BREAK else r

    def s_Case(self, n, seek):
        return self.exec(n.body, None if seek is n else seek)

    s_Default = s_Label = s_Case

    def loop(self, n, c, step, first, seek):
        count = 0
        while True:
            if not first and c is not None and not self.cond(c):
                break
            first = False
            self.steps += 1
            if self.steps > self.max_steps:
                raise Limit()
            r = self.exec(n.body, seek)
            seek = None
            count += 1
            if r == BREAK:
                break
            if r is not None and r != CONTINUE:
                return r
            if step is not None:
                self.ev(step)
        self.cov.add((id(n), "n", min(count, 2)))
        return None

    def s_While(self, n, seek):
        return self.loop(n, n.c, None, seek is not None, seek)

    def s_Do(self, n, seek):
        return self.loop(n, n.c, None, True, seek)

    def s_For(self, n, seek):
        if seek is None and n.init is not None:
            if n.init.kind == "Decl":
                self.s_Decl(n.init, None)
            else:
                self.ev(n.init)
        return self.loop(n, n.c, n.step, seek is not None, seek)

    def s_Break(self, n, seek):
        return BREAK

    def s_Continue(self, n, seek):
        return CONTINUE

    def s_Goto(self, n, seek):
        self.steps += 1
        if self.steps > self.max_steps:
            raise Limit()
        return n.name

    def s_Return(self, n, seek):
        v = None
        if n.e is not None:
            v = self.ev(n.e)
            to = self.cur_ret(n)
            if to.k != "void":
                v = self.convert(v, to, n)
        self.returned = (v, n)
        return RETURN

    def cur_ret(self, n):
        return n.func.ftype.to

    def s_Asm(self, n, seek):
        raise Unsupported("assembly kodu", "assembly code", n)
