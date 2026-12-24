"""Input space of one function: which values can go where."""

import math
import re

from . import typesys as T
from .interp import Blob, FPtr, Obj, Ptr, Stub
from .parser import Symbol

MAX_LEAVES = 48
SIZES = (8, 32, 128, 1024)          # elements assumed behind a pointer to scalars
SIZES_REC = (1, 4, 16, 64)          # ... and behind a pointer to structures
CHARS = ("char", "schar", "uchar")
CMP = frozenset("== != < > <= >=".split())


OK_RE = re.compile(r"(?i)(^|_)(ok|okay|success|succeeded|none|no_?err(or)?)($|_)")
NOK_RE = re.compile(r"(?i)(^|_)(not_?ok|nok|no_success)($|_)")
ERR_RE = re.compile(r"(?i)(err|fail|inval|null|bad|range|timeout|time_out|fault|busy|full|empty|overflow|"
                    r"denied|illegal|unknown|not_?found|corrupt|mismatch|abort|reject|hata|gecersiz)")


def is_error_name(s):
    return bool(NOK_RE.search(s) or (ERR_RE.search(s) and not OK_RE.search(s)))


class InObj(object):
    """An object the generated test creates."""

    def __init__(self, name, type, count, label):
        self.name, self.type, self.count, self.label = name, type, count, label
        self.array = count is not None
        self.obj = None

    @property
    def ctype(self):
        return T.Type("array", to=self.type, n=self.count) if self.array else self.type


class Cand(object):
    __slots__ = ("v", "bad", "text", "raw")

    def __init__(self, v, bad="", text=None):
        self.v, self.bad, self.text = v, bad, text      # bad: null, enum, nan, callee
        self.raw = None             # bytes of an array


class Dim(object):
    """One independent choice. where: arg, leaf, fill, glob, ret, out"""

    def __init__(self, where, target, type, cands, label, needs=None, state=False):
        self.where, self.target, self.type, self.cands = where, target, type, cands
        self.label, self.needs, self.state = label, needs, state


KEEP = object()                     # leave a global variable at its initial value


def strip_const(t):
    t = t.unq()
    if t.alias is not None and t.alias.type.q:
        t = t.copy(alias=None)
    return t


def leaves(t, pf, off=0, suffix="", bits=None, name=""):
    """Scalar parts of an object: (type, offset, bits, C suffix, last member name)."""
    if t.k == "array":
        if isinstance(t.n, int):
            w = T.sizeof(t.to, pf)
            for i in range(min(t.n, 1025)):
                for x in leaves(t.to, pf, off + i * w, "%s[%d]" % (suffix, i), None, name):
                    yield x
    elif t.is_record:
        if not t.tag.complete:
            return
        places = T.layout(t.tag, pf)[2]
        for f in t.tag.fields[:1] if t.k == "union" else t.tag.fields:
            pl = places.get(id(f))
            if pl is None or (f.name is None and not f.type.is_record):
                continue
            b = (pl[1], pl[2]) if pl[2] is not None else None
            for x in leaves(f.type, pf, off + pl[0], suffix + ("." + f.name if f.name else ""), b, f.name or name):
                yield x
    elif t.is_scalar:
        yield t, off, bits, suffix, name


def first(it, n):
    out = []
    for x in it:
        out.append(x)
        if len(out) == n:
            break
    return out


class Harvest(object):
    """Everything interesting found in the code reachable from a function."""

    def __init__(self, fn):
        self.funcs, self.globals, self.external = [], [], []
        self.named, self.pool, self.fpool, self.strings, self.members = {}, [], [], [], set()
        self.casts, self.filled = {}, set()
        todo, seen = [fn.sym], {fn.sym}
        while todo:
            s = todo.pop(0)
            self.funcs.append(s)
            for n in s.body.walk():
                k = n.kind
                if k == "Id" and n.sym is not None:
                    x = n.sym
                    if x.kind == "func" and x not in seen:
                        seen.add(x)
                        if x.body is not None:
                            todo.append(x)
                        elif not x.tok.file.system:
                            self.external.append(x)
                    elif x.kind == "var" and x.linkage != "none" and x not in seen and not x.tok.file.system:
                        seen.add(x)
                        self.globals.append(x)
                elif k == "Call" and n.fn.kind == "Id" and n.fn.sym is not None:
                    # f(&local): the callee is expected to fill the structure
                    for i, a in enumerate(n.args):
                        if a.kind == "Unary" and a.op == "&" and a.e.kind == "Id" and a.e.sym is not None \
                                and a.e.sym.kind == "var" and not a.e.sym.static_storage:
                            self.filled.add((n.fn.sym, i))
                elif k == "Member":
                    self.members.add(n.name)
                elif k == "Binary" and n.op in CMP:
                    for a, b in ((n.l, n.r), (n.r, n.l)):
                        if b.cv is not None and a.cv is None:
                            self.const(b.cv, self.names(a))
                elif k == "Switch":
                    for c in n.cases:
                        self.const(c.e.cv, self.names(n.c))
                elif k == "Str":
                    self.strings.append(bytes(c & 255 for c in n.codes))
                elif k == "Cast" and n.type.is_objp and n.e.kind == "Id" and n.e.sym is not None:
                    self.casts.setdefault(n.e.sym, n.type.to)
                elif k == "Var" and n.vtype.is_objp and n.init is not None and n.init.kind == "Id":
                    self.casts.setdefault(n.init.sym, n.vtype.to)

    @staticmethod
    def names(e):
        out = set()
        for x in e.walk():
            if x.kind == "Id":
                out.add(x.name)
            elif x.kind == "Member":
                out.add(x.name)
        return out

    def const(self, v, names):
        if isinstance(v, float) or v not in self.pool:
            (self.fpool if isinstance(v, float) else self.pool).append(v)
        for n in names:
            self.named.setdefault(n, [])
            if v not in self.named[n]:
                self.named[n].append(v)


class Space(object):
    """The dimensions of a function's input and how to build one input vector."""

    def __init__(self, fn, pf, cfg, counts):
        self.fn, self.pf, self.cfg, self.counts = fn, pf, cfg, counts
        self.h = Harvest(fn)
        self.dims, self.objs, self.callbacks = [], [], []
        self.assumed = set()        # objects whose size is a guess
        for i, p in enumerate(fn.ftype.params):
            self.param(i, p)
        for s in self.h.globals:
            self.glob(s)
        for s in self.h.external:
            self.stub(s)

    # -- candidate values -----------------------------------------------------------------
    def is_bool(self, t):
        a = t.alias
        while a is not None:
            if a.name in self.cfg.bool_types:
                return True
            a = a.type.alias
        return t.k == "bool"

    def scalar(self, t, names, limit=26, bits=None):
        h = self.h
        if self.is_bool(t):
            return [Cand(1), Cand(0)]
        named = []
        for n in names:
            named += h.named.get(n, [])
        if t.k == "enum":
            vals = []
            for e in t.tag.enumerators:
                if e.value not in vals:
                    vals.append(e.value)
            keep = vals if len(vals) <= 16 else vals[:8] + vals[-4:] + [v for v in named if v in vals]
            out = [Cand(v) for v in dict.fromkeys(keep)]
            bad = max(vals + [0]) + 1
            if bits is None:
                out.append(Cand(bad, "enum"))
            return out
        if t.is_float:
            vals = [1.0, 0.0]
            for v in named + h.fpool[:4]:
                step = 0.5 if abs(v) >= 1 else 0.125
                vals += [float(v), float(v) - step, float(v) + step]
            vals += [-1.0, 1000000.0]
            out = [Cand(v) for v in dict.fromkeys(vals)][:limit]
            return out + [Cand(math.nan, "nan"), Cand(math.inf, "nan")]
        lo, hi = self.pf.range(t.k)
        if bits is not None:
            lo, hi = (0, (1 << bits[1]) - 1) if lo == 0 else (-(1 << (bits[1] - 1)), (1 << (bits[1] - 1)) - 1)
        vals = [1, 0]
        near = []
        for v in named:
            v = int(v)
            near += [v, v - 1, v + 1]
        vals += near[:limit - 6]
        vals += [hi, lo] + ([-1] if lo < 0 else [])
        for v in h.pool[:12]:
            vals += [v, v - 1, v + 1]
        vals += [2, 5, hi - 1]
        return [Cand(v) for v in dict.fromkeys(vals) if lo <= v <= hi][:limit]

    def fills(self, t, n, names):
        """Contents of an array of n scalars."""
        if t.k in CHARS and (t.k == "char" or self.h.strings):
            chars = [v for x in names for v in self.h.named.get(x, []) if isinstance(v, int)]
            chars += [v for v in self.h.pool if isinstance(v, int)]
            text = "".join(dict.fromkeys(chr(v) for v in chars if 32 <= v < 127))
            strs = ["a", "", "abc", "123", "-45", " 7 ", "A1b2"] + [s.decode("latin-1") for s in self.h.strings[:8]]
            if text:
                strs += [text[:n - 1], text[0], text[0] * 3] + [c + "12" for c in text[:4]] + ["12" + c for c in text[:4]]
            strs.append("x" * (n - 1))
            return [Cand([ord(c) for c in s], text=s) for s in dict.fromkeys(strs)
                    if len(s) < n and all(ord(c) < 128 for c in s)]
        if t.is_float:
            base = [[float(i + 1) for i in range(n)], [0.0] * n, [float(-i) for i in range(n)]]
            return [Cand(x, text=c) for x, c in zip(base, ("(mct_i + 1)", "0", "-mct_i"))]
        if t.k == "enum" or self.is_bool(t):
            return [Cand([0] * n, text="0"), Cand([1] * n, text="1")]
        lo, hi = self.pf.range(t.k)
        mod = " % " + str(hi + 1) if hi < n * 37 + 11 else ""
        base = [((lambda i: i + 1), "(mct_i + 1)"), ((lambda i: 0), "0"), ((lambda i: hi), None),
                ((lambda i: n - i), "(%d - mct_i)" % n)]
        if lo < 0:
            base += [((lambda i: lo), None), ((lambda i: -(i % 100) if i % 2 else i % 100),
                                              "((mct_i % 2) ? -(mct_i % 100) : (mct_i % 100))")]
        base.append(((lambda i: i * 37 + 11), "(mct_i * 37 + 11)"))
        out = []
        for f, text in base:
            vals = [f(i) if text is None or "?" in text else f(i) % (hi + 1) for i in range(n)]
            if vals not in [c.v for c in out]:
                out.append(Cand(vals, text=text and text + ("" if "?" in text else mod)))
        return out

    # -- objects behind pointers ---------------------------------------------------------------
    def behind(self, name, t, label, needs, depth=0, count=None, names=()):
        """Create the object a pointer of element type t refers to; returns a Cand or None."""
        const = "const" in t.q
        if t.k == "func":
            s = Symbol("mct_cb_" + name, "func", t, self.fn.tok, linkage="internal")
            self.callbacks.append(s)
            self.stub(s, needs)
            return Cand(FPtr(s), text=s.name)
        opaque = t.k == "void" or not t.complete
        if opaque:
            t = T.Type("uchar")
        t = strip_const(t)
        flat = 1
        el = t
        while el.k == "array" and isinstance(el.n, int):
            flat, el = flat * el.n, strip_const(el.to)
        if el.k == "array" or (el is not t and not el.is_arith):
            return None
        if count is None:
            sizes = SIZES_REC if t.is_record or t.is_ptr else SIZES
            self.assumed.add("mct_" + name)
            count = sizes[min(self.counts.get(name, 0), len(sizes) - 1)]
        o = InObj("mct_" + name, t, None if t.is_record and count == 1 else count, label)
        o.const = const
        self.objs.append(o)
        if t.is_record:
            self.record(o, t, label, needs, depth, count)
        elif not t.is_ptr:
            self.dims.append(Dim("fill", o, el, self.fills(el, count * flat, names), label + "[]", needs))
            if t.k != "char" and not opaque and el is t:
                self.dims.append(Dim("leaf", (o, 0, None, "[0]"), t, [Cand(KEEP)] + self.scalar(t, names, 14),
                                     label + "[0]", needs))
        return Cand(Ptr, text=o.name)

    def record(self, o, t, label, needs, depth, count):
        size = T.sizeof(t, self.pf)
        for i in range(min(count, 2)):
            pre = "[%d]" % i if o.array else ""
            for lt, off, bits, suf, nm in first(leaves(t, self.pf), MAX_LEAVES):
                if nm not in self.h.members or "const" in lt.q:
                    continue
                target = (o, i * size + off, bits, pre + suf)
                lab = label + (pre + suf if o.array else suf.replace(".", "->", 1))
                if lt.is_ptr:
                    c = [Cand(None)]              # often legitimate, e.g. the end of a list
                    if depth < 1 and i == 0:
                        inner = re.sub(r"\W+", "_", o.name[4:] + suf)
                        d = len(self.dims)
                        self.dims.append(Dim("leaf", target, lt, c, lab, needs))
                        x = self.behind(inner, lt.to, lab, (d, 0), depth + 1, names=(nm,))
                        if x is not None:
                            c.insert(0, self.link(x))
                    continue
                self.dims.append(Dim("leaf", target, lt, self.scalar(lt, (nm,), 18, bits), lab, needs))

    def link(self, cand):
        return Cand(self.objs_by_name(cand.text), text=cand.text) if cand.v is Ptr else cand

    def objs_by_name(self, name):
        return next(o for o in self.objs if o.name == name)

    def param(self, i, p):
        t = p.type
        name = p.name
        if t.is_ptr:
            d = len(self.dims)
            cands = [Cand(None, "null")]
            self.dims.append(Dim("arg", i, t, cands, name))
            count = None
            if p.decl_type.k == "array" and isinstance(p.decl_type.n, int):
                count = p.decl_type.n
            to = t.to
            if to.k == "void" and p.sym in self.h.casts:
                to = self.h.casts[p.sym].with_q(to.q)
            x = self.behind(name, to, name, (d, 0), 0, count, (name,))
            if x is not None:
                cands.insert(0, self.link(x))
        elif t.is_record:
            o = InObj("mct_" + name, strip_const(t), None, name)
            o.const = False
            self.objs.append(o)
            self.dims.append(Dim("arg", i, t, [Cand(o, text=o.name)], name))
            self.record(o, o.type, name, None, 0, 1)
            for dim in self.dims:
                dim.label = dim.label.replace(name + "->", name + ".")
        else:
            self.dims.append(Dim("arg", i, t, self.scalar(t, (name,)), name))

    def glob(self, s):
        t = s.type
        if "const" in Obj_quals(t) or (t.k == "array" and not isinstance(t.n, int)):
            return
        state = s.linkage == "internal"
        for lt, off, bits, suf, nm in first(leaves(t, self.pf), 24 if t.is_record else 2 if t.k == "array" else 1):
            if lt.is_ptr or "const" in lt.q or (nm and nm not in self.h.members):
                continue
            c = self.scalar(lt, (nm or s.name,), 16, bits)
            self.dims.append(Dim("glob", (s, off, bits, suf), lt, [Cand(KEEP)] + c, s.name + suf, None, state))

    def stub(self, s, needs=None):
        t = s.type.to
        if t.k != "void":
            self.returns(s, "ret", None, t, "from_" + s.name, s.name + "()", needs)
        for i, p in enumerate(s.type.params or []):
            pt = p.type
            if pt.is_objp and "const" not in pt.to.q and pt.to.complete and pt.to.k != "array" and (
                    not pt.to.is_record or (s, i) in self.h.filled):
                self.returns(s, "out", i, pt.to, "via_%s_%d" % (s.name, i),
                             "%s():*%s" % (s.name, p.name or "arg%d" % i), needs)

    def returns(self, s, where, i, t, name, label, needs):
        target = (s, i)
        if t.is_record:
            o = InObj("mct_" + name, strip_const(t), None, label)
            o.const = True
            self.objs.append(o)
            self.dims.append(Dim(where, target, t, [Cand(o, text=o.name)], label, needs))
            self.record(o, o.type, label, needs, 1, 1)
        elif t.is_ptr:
            d = len(self.dims)
            c = [Cand(None)]
            self.dims.append(Dim(where, target, t, c, label, needs))
            if t.to.k != "func" and where == "ret":
                x = self.behind(name, t.to, label, (d, 0), 1)
                if x is not None:
                    c.insert(0, self.link(x))
        else:
            cands = [c for c in self.scalar(t, (s.name,), 14) if c.bad != "enum"]   # callees keep their contract
            if where == "ret" and t.k == "enum":
                for c in cands:
                    if any(e.value == c.v and is_error_name(e.name) for e in t.tag.enumerators):
                        c.bad = "callee"
            self.dims.append(Dim(where, target, t, cands, label, needs))

    # -- one input vector --------------------------------------------------------------------------
    def active(self, vec, i):
        d = self.dims[i]
        while d.needs is not None:
            j, c = d.needs
            if vec[j] != c:
                return False
            d = self.dims[j]
        return True

    def build(self, m, vec):
        """Create the objects in machine m and return the argument values."""
        for o in self.objs:
            tag = "packed" if o.type.is_record and o.type.tag.packed else None
            size = T.sizeof(o.ctype, self.pf)
            o.obj = Obj(o.label, size, None if o.type.k == "va_list" else m.elem(o.type), True, False, tag)

        def value(v):
            if isinstance(v, InObj):
                if v.type.is_record and not v.array:
                    return Ptr(v.obj)
                return Ptr(v.obj)
            return v

        args = [None] * len(self.fn.ftype.params)
        late = []
        for i, d in enumerate(self.dims):
            if not self.active(vec, i):
                continue
            v = d.cands[vec[i]].v
            if v is KEEP:
                continue
            if d.where == "leaf":
                o, off, bits, _ = d.target
                m.store(Ptr(o.obj, off), d.type, self.conv(m, value(v), d.type), None, bits, True)
            elif d.where == "fill":
                c = d.cands[vec[i]]
                if c.raw is None:
                    w = self.pf.size[d.type.k]
                    o = Obj("", w * len(v))
                    for j, x in enumerate(v):
                        m.store(Ptr(o, j * w), d.type, self.conv(m, x, d.type), None, None, True)
                    c.raw = bytes(o.data)
                d.target.obj.data[:len(c.raw)] = c.raw
            elif d.where == "glob":
                s, off, bits, _ = d.target
                m.store(Ptr(m.static(s), off), d.type, self.conv(m, v, d.type), None, bits, True)
            else:
                late.append((d, v))
        for d, v in late:
            t = d.type
            if t.is_record:
                n = v.obj.size
                x = Blob(bytes(v.obj.data), b"\1" * n, dict(v.obj.ptrs))
            else:
                x = self.conv(m, value(v), t)
            if d.where == "arg":
                args[d.target] = x
            else:
                s, k = d.target
                st = m.stubs.setdefault(s.name, Stub(s.name))
                if k is None:
                    st.ret = x
                else:
                    st.outs[k] = x
        for s in self.h.external + self.callbacks:
            m.stubs.setdefault(s.name, Stub(s.name, None))
        for o in self.objs:
            o.before = bytes(o.obj.data), dict(o.obj.ptrs)
        return args

    @staticmethod
    def conv(m, v, t):
        return m.convert(v, t) if isinstance(v, (int, float)) else v


def Obj_quals(t):
    while t.k == "array":
        t = t.to
    return t.q
