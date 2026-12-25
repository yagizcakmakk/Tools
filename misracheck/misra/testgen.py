"""Unit test generation for the functions of a C project.

Every function is executed on the abstract machine (interp.py) with many input
vectors: limits of the types, the constants the code compares with and their
neighbours, NULL pointers, enumerators and values outside the enumeration, and
results of the functions it calls. A small set that covers all branches and
input classes is kept. Each kept vector belongs to one of four groups:

valid      ordinary input, the function does its job
error      invalid input (or a failing callee): the function must answer with
           an error, and that very error is checked
silent     invalid input, but the function reports nothing; worth a review
undefined  the function has undefined behaviour for this input. The C standard
           promises nothing, so no expected value exists: the case is listed,
           never executed
"""

import math
import random
import re

from . import typesys as T
from .cstdlib import Sign, Truth
from .inputs import KEEP, NOK_RE, OK_RE, InObj, Obj_quals, Space, first, is_error_name, leaves, strip_const
from .interp import FPtr, Limit, Machine, Ptr, Stop, UB, Unsupported

MAX_RUNS, MAX_STEPS = 2000, 1000000
MAX_TESTS = 40


# -- C text -------------------------------------------------------------------------------
def c_int(v, t, pf):
    if t.k == "bool":
        return str(v)
    if t.k == "enum":
        for e in t.tag.enumerators:
            if e.value == v:
                return e.name
        return "(%s)%d" % (T.show(t.unq()), v)
    size = pf.size[t.k]
    if not pf.signed(t.k):
        return "%dU" % v if v <= 0xFFFFFFFF else "%dULL" % v
    if t.k == "char" and 32 <= v < 127 and v not in (39, 92):
        return "'%s'" % chr(v)
    lo = -(1 << (8 * size - 1))
    if v == lo and size >= 4:
        return "(%d%s - 1)" % (v + 1, "LL" if size == 8 else "")
    return "%d%s" % (v, "LL" if abs(v) > 0x7FFFFFFF else "")


def c_float(v, t):
    if v != v:
        return "mct_nan()"
    if math.isinf(v):
        return "mct_inf()" if v > 0 else "-mct_inf()"
    s = "%.9g" % v if t.k == "float" else repr(v)
    if "." not in s and "e" not in s:
        s += ".0"
    return s + ("F" if t.k == "float" else "")


def c_string(b):
    out = ""
    for c in b:
        ch = chr(c)
        out += "\\" + ch if ch in "\"\\" else ch if 32 <= c < 127 and ch != "?" else "\\%03o" % c
    return '"%s"' % out


ASCII = str.maketrans("çğıöşüÇĞİÖŞÜâîû–—’“”", "cgiosuCGIOSUaiu--'\"\"")


def ascii_text(s):
    return s.translate(ASCII).encode("ascii", "replace").decode("ascii")


def readable(check, lang):
    """The check without the prefixes of the generated names."""
    s = re.sub(r"\bmct_ret\b", "dönüş" if lang == "tr" else "return", check)
    s = re.sub(r"\bmct_arg_(\w+)_(\d+)\b", lambda m: "%s(): %s %d" % (
        m.group(1), "argüman" if lang == "tr" else "argument", int(m.group(2)) + 1), s)
    return re.sub(r"\bmct_(?!nan|inf)", "", s)


class Case(object):
    """One generated test."""

    def __init__(self, fn, vec, group):
        self.fn, self.vec, self.group = fn, vec, group
        self.id = self.title = ""
        self.setup, self.checks = [], []
        self.call = ""
        self.why = None             # UB, for the undefined group
        self.result = None          # filled by the runner

    def data(self, lang):
        d = {"id": self.id, "function": self.fn.sym.name, "group": self.group, "inputs": self.title,
             "checks": [readable(c[1], lang) for c in self.checks]}
        if self.why is not None:
            d["reason"] = self.why.tr if lang == "tr" else self.why.en
            if self.why.node is not None and self.why.node.tok is not None:
                d["line"] = self.why.node.tok.line
                d["file"] = self.why.node.tok.file.rel
        if self.result is not None:
            d["result"] = self.result
        return d


class FuncTests(object):
    def __init__(self, fn):
        self.fn, self.name, self.line = fn, fn.sym.name, fn.tok.line
        self.cases, self.undefined, self.skip = [], [], None
        self.notes = []
        self.hit = self.total = 0
        self.missed = []


# -- search ----------------------------------------------------------------------------------
class Explorer(object):
    def __init__(self, fn, machine, cfg):
        self.fn, self.m, self.cfg, self.pf = fn, machine, cfg, machine.pf
        self.counts = {}
        self.fresh()

    def fresh(self):
        self.space = Space(self.fn, self.pf, self.cfg, self.counts)
        self.seen, self.runs, self.steps = {}, 0, 0
        self.stops = {}

    def run(self, vec):
        """(status, keys, exception)"""
        vec = self.normal(vec)
        got = self.seen.get(vec)
        if got is not None:
            return got
        m = self.m
        m.begin()
        self.runs += 1
        try:
            args = self.space.build(m, vec)
            v = m.run(self.fn.sym, args, None)
            keys = set(m.cov)
            keys |= self.input_keys(vec)
            t = self.fn.ftype.to
            if t.is_int and (t.k == "enum" or self.space.is_bool(t) or v in (0, 1) or is_error_return(m, v, t)):
                keys.add(("ret", v))
            elif t.is_ptr:
                keys.add(("ret", v is None))
            for name, calls in m.calls.items():
                keys.add(("calls", name, min(len(calls), 2)))
            got = ("ok", keys, None)
        except UB as e:
            e.where = next((x.name for x in self.space.objs if x.obj is m.ub_obj), None)
            got = ("ub", {("ub", e.kind, id(e.node))}, e)
        except Unsupported as e:
            got = ("unsupported", (), e)
        except Limit as e:
            got = ("limit", (), e)
        except Stop as e:
            got = ("stop", {("stop", id(e.node))}, e)
        self.steps += m.steps + 50
        self.seen[vec] = got
        return got

    def normal(self, vec):
        """Choices without effect get index 0, so equal inputs are run once."""
        sp = self.space
        return tuple(c if c == 0 or sp.active(vec, i) else 0 for i, c in enumerate(vec))

    def input_keys(self, vec):
        out = set()
        for i, (d, c) in enumerate(zip(self.space.dims, vec)):
            if c == 0 and d.where != "arg" or not self.space.active(vec, i):
                continue
            cand = d.cands[c]
            if cand.bad:
                out.add(("bad", i, c))
            elif d.where == "arg" and d.type.is_int and d.type.k != "bool" and cand.v in self.pf.range(d.type.k):
                out.add(("limit", i, cand.v))
            elif d.where == "arg" and d.type.k == "enum":
                out.add(("enum", i, cand.v))
        return out

    def base(self):
        """An input vector that runs, preferably the first choice everywhere."""
        n = len(self.space.dims)
        rnd = random.Random(1)
        tries = [(0,) * n]
        tries.append(tuple(1 if d.where in ("arg", "glob") and not d.type.is_ptr and len(d.cands) > 1 else 0
                           for d in self.space.dims))
        for _ in range(120):
            tries.append(tuple(rnd.randrange(len(d.cands)) if rnd.random() < 0.5 else 0 for d in self.space.dims))
        err = None
        for v in tries:
            r = self.run(v)
            if r[0] == "ok":
                return self.normal(v), None
            if err is None or (err[0] == "ub" and r[0] != "ub"):
                err = r
        return None, err

    def explore(self):
        """Search with growing buffers until the accepted lengths fit, else with the smallest that works."""
        start = None
        for level in range(4):
            err = self.search()
            if err is not None and err[0] == "unsupported":
                return err
            short = self.too_small()
            if not short:
                return err
            if start is None and err is None:
                start = dict(self.counts)
            for k in short:
                self.counts[k] = min(self.counts.get(k, 0) + 1, 3)
        self.counts = start or {}
        return self.search()

    def too_small(self):
        """Assumed objects some input runs past."""
        out = set()
        for v, r in self.seen.items():
            if r[0] == "ub" and r[2].kind == "bounds" and r[2].where in self.space.assumed:
                out.add(r[2].where[4:])
        return out

    def search(self):
        self.fresh()
        base, err = self.base()
        self.first = base
        self.found = {}                         # key -> [vectors]
        if base is None:
            return err
        queue, known = [base], set(self.run(base)[1])
        while queue and self.runs < MAX_RUNS and self.steps < MAX_STEPS:
            v = queue.pop(0)
            for i, d in enumerate(self.space.dims):
                if not self.space.active(v, i):
                    continue
                for c in range(len(d.cands)):
                    if c == v[i]:
                        continue
                    w = v[:i] + (c,) + v[i + 1:]
                    st, keys, _ = self.run(w)
                    if st == "ok" and keys - known:
                        known |= keys
                        queue.append(self.normal(w))
                    if self.runs >= MAX_RUNS or self.steps >= MAX_STEPS:
                        break
        rnd = random.Random(7)
        good = [v for v, r in self.seen.items() if r[0] == "ok"]
        for _ in range(400):
            if self.runs >= MAX_RUNS or self.steps >= MAX_STEPS or not self.space.dims:
                break
            v = list(rnd.choice(good))
            for _ in range(2):
                i = rnd.randrange(len(v))
                v[i] = rnd.randrange(len(self.space.dims[i].cands))
            st, keys, _ = self.run(tuple(v))
            if st == "ok" and keys - known:
                known |= keys
                good.append(self.normal(tuple(v)))
        return None

    def weight(self, v):
        return sum(1 for a, b in zip(v, self.first or (0,) * len(v)) if a != b)

    def shrink(self, v, keys):
        """Set as many choices as possible back to the plain value."""
        for i in range(len(v)):
            if v[i] == self.first[i]:
                continue
            w = self.normal(v[:i] + (self.first[i],) + v[i + 1:])
            r = self.run(w)
            if r[0] == self.run(v)[0] and keys <= set(r[1]):
                v = w
        return v

    def select(self):
        ok = [(v, set(r[1])) for v, r in self.seen.items() if r[0] == "ok"]
        ok.sort(key=lambda x: (self.weight(x[0]), x[0]))
        left = set().union(*[k for _, k in ok]) if ok else set()
        out = []
        while left and len(out) < MAX_TESTS:
            best = max(ok, key=lambda x: (min(len(x[1] & left), 4 if out else 99), -self.weight(x[0])))
            new = best[1] & left
            if not new:
                break
            v = self.shrink(best[0], new)
            out.append(v)
            left -= self.run(v)[1]
        return list(dict.fromkeys(out))

    def undefined(self):
        """One input per place of undefined behaviour, as simple as possible."""
        by = {}
        for v, r in self.seen.items():
            if r[0] in ("ub", "stop"):
                k = next(iter(r[1]))
                if k not in by or self.weight(v) < self.weight(by[k]):
                    by[k] = v
        out = []
        for k, v in by.items():
            if self.first is not None:
                v = self.shrink(v, {k})
                # states a caller cannot produce prove nothing
                if any(d.state and d.cands[c].v is not KEEP for d, c in zip(self.space.dims, v)):
                    continue
            out.append((v, self.run(v)[2]))
        out.sort(key=lambda x: (x[1].node.tok.line if x[1].node is not None else 0, x[0]))
        return out[:12]


def error_constant(e):
    """Is e a constant that reads like an error code (negative, or named so)?"""
    while e.kind == "Cast":
        e = e.e
    if e.cv is None:
        return False
    names = [x.name for x in e.tok.mac or ()] + ([e.name] if e.kind == "Id" else [])
    if any(OK_RE.search(x) and not NOK_RE.search(x) for x in names):
        return False
    return e.cv < 0 or any(is_error_name(x) for x in names)


def error_values(fn):
    """Error codes a function returns, directly or through a variable."""
    got = fn.__dict__.get("_errors")
    if got is None:
        got = fn._errors = set()
        names, exprs = set(), []

        def arms(e):
            if e.kind == "Cond":
                arms(e.a)
                arms(e.b)
            else:
                exprs.append(e)
                if e.kind == "Id" and e.sym is not None:
                    names.add(e.sym)
        for n in fn.walk():
            if n.kind == "Return" and n.e is not None:
                arms(n.e)
        for n in fn.walk():
            if n.kind == "Assign" and n.op == "=" and n.l.kind == "Id" and n.l.sym in names:
                exprs.append(n.r)
            elif n.kind == "Var" and n.sym in names and n.init is not None:
                exprs.append(n.init)
        for e in exprs:
            if error_constant(e):
                got.add(e.cv)
    return got


def is_error_return(m, v, t):
    """Does the value returned last look like an error code?"""
    n = m.last_return
    if n is None or n.e is None or not isinstance(v, (int, float)):
        return False
    if t.k == "enum":
        return any(e.value == v and is_error_name(e.name) for e in t.tag.enumerators)
    return any(m.convert(x, t) == v for x in error_values(n.func))


# -- one source file ---------------------------------------------------------------------------
class FileTests(object):
    """Generates the tests of one translation unit."""

    def __init__(self, ctx, progress=None, cancelled=None):
        self.ctx, self.cfg, self.pf = ctx, ctx.cfg, ctx.pf
        self.rel = ctx.pp.main.rel
        self.lang = ctx.cfg.lang
        self.functions, self.skip = [], None
        self.m = Machine(self.pf)
        problem = self.problem()
        mine = [f for f in ctx.funcs if f.tok.file is ctx.pp.main]
        if problem:
            self.skip = problem
            return
        self.explorers = {}
        for i, fn in enumerate(mine):
            if cancelled and cancelled():
                return
            if progress:
                progress(i, len(mine), fn.sym.name)
            self.functions.append(self.function(fn))
        self.finish()

    def tr(self, tr, en):
        return tr if self.lang == "tr" else en

    def problem(self):
        c = self.ctx
        if c.pp.missing:
            return self.tr("başlık dosyası bulunamadı: %s", "header not found: %s") % c.pp.missing[0][1]
        errs = list(c.pp.errors) + list(c.ps.errors)
        if errs:
            e = errs[0]
            return self.tr("kaynakta hata var (satır %d): %s" % (e.tok.line, e.tr),
                           "the source has an error (line %d): %s" % (e.tok.line, e.en))
        return None

    def function(self, fn):
        ft = FuncTests(fn)
        if fn.sym.name == "main":
            ft.skip = self.tr("main programın giriş noktasıdır, birim testi yapılmaz",
                              "main is the entry point of the program and is not unit tested")
            return ft
        if fn.ftype.variadic:
            ft.skip = self.tr("değişken sayıda argüman alıyor", "takes a variable number of arguments")
            return ft
        ex = self.explorers[fn] = Explorer(fn, self.m, self.cfg)
        try:
            err = ex.explore()
        except Unsupported as e:
            ft.skip = self.tr(e.tr, e.en)
            return ft
        if err is not None:
            if err[0] == "unsupported":
                line = err[2].node.tok.line if err[2].node is not None else fn.tok.line
                ft.skip = self.tr("çalıştırılamıyor (satır %d): %s" % (line, err[2].tr),
                                  "cannot be executed (line %d): %s" % (line, err[2].en))
                return ft
            if err[0] == "limit":
                ft.skip = self.tr("sonlanmıyor ya da çok uzun sürüyor (sonsuz döngü?)",
                                  "does not end or takes very long (endless loop?)")
                return ft
            ex.first = None
        else:
            for v in ex.select():
                ft.cases.append(Case(fn, v, "valid"))
        for v, e in ex.undefined():
            c = Case(fn, v, "undefined")
            if isinstance(e, Stop):
                c.why = UB("stop", e.node, "program sonlandırılıyor (%s)" % e.kind,
                           "the program is terminated (%s)" % e.kind)
            else:
                c.why = e
                o = next((x for x in ex.space.objs if x.name == e.where), None) if e.kind == "bounds" else None
                if o is not None and o.name in ex.space.assumed:
                    n = o.count or 1
                    c.why = UB(e.kind, e.node, "%s; testte %d eleman var" % (e.tr, n),
                               "%s; the test provides %d elements" % (e.en, n))
            ft.undefined.append(c)
        if err is not None and not ft.undefined:
            ft.skip = self.tr("çalışan bir girdi bulunamadı", "no input was found that runs")
        return ft

    # -- final pass: the tests run one after the other, as in the test program ----------------------
    def finish(self):
        for ft in self.functions:
            if ft.cases and self.has_memory(ft.fn):
                self.repeat(ft)
        while True:
            self.m.begin()
            dropped = False
            n = 0
            for ft in self.functions:
                cov = set()
                for c in list(ft.cases):
                    n += 1
                    c.id = "%03d" % n
                    if not self.replay(c):
                        ft.cases.remove(c)
                        dropped = True
                        break
                    cov |= self.m.cov
                if dropped:
                    break
                self.coverage(ft, cov)
            if not dropped:
                break
        n = 0
        for ft in self.functions:
            for c in ft.undefined:
                n += 1
                c.id = "U%03d" % n
                self.describe(c)
                sp = self.explorers[c.fn].space
                self.m.begin()
                sp.build(self.m, c.vec)
                self.write_setup(c, sp)

    def has_memory(self, fn):
        """Static local variables: the result depends on earlier calls."""
        return any(n.kind == "Var" and n.storage == "static" and "const" not in Obj_quals(n.sym.type)
                   for s in self.explorers[fn].space.h.funcs for n in s.body.walk())

    def repeat(self, ft):
        """Repeat the calls as long as the static local variables lead to new behaviour."""
        self.m.begin()
        known, more, keep = set(), [], 0
        plain = list(ft.cases)
        for i in range(len(plain) + 12):
            c = plain[i] if i < len(plain) else Case(ft.fn, plain[i % len(plain)].vec, "valid")
            if not self.replay(c):
                continue
            if i >= len(plain):
                more.append(c)
                if self.m.cov - known:
                    keep = len(more)
            known |= self.m.cov
        ft.cases = plain + more[:keep]

    def coverage(self, ft, cov):
        want = []
        for n in ft.fn.walk():
            if n.kind in ("If", "While", "Do", "For", "Cond") and n.c is not None and n.c.cv is None:
                want += [((id(n.c), True), n), ((id(n.c), False), n)]
            elif n.kind == "Switch":
                want += [((id(n), id(c)), c) for c in n.cases]
                want.append(((id(n), id(n.default) if n.default is not None else 0), n.default or n))
        ft.total, ft.hit = len(want), sum(k in cov for k, _ in want)
        ft.missed = []
        for k, n in want:
            if k in cov:
                continue
            if n.kind in ("Case", "Default", "Switch"):
                ft.missed.append((n.tok.line, "case/default"))
            else:
                ft.missed.append((n.tok.line, "true" if k[1] else "false"))

    def replay(self, c):
        m, sp = self.m, self.explorers[c.fn].space
        m.begin(True)
        try:
            args = sp.build(m, c.vec)
            before = {s: (bytes(m.static(s).data), dict(m.static(s).ptrs)) for s in sp.h.globals
                      if "const" not in Obj_quals(s.type)}
            value = m.run(c.fn.sym, args, None)
        except (UB, Unsupported, Limit, Stop):
            return False
        bad = [d.cands[i].bad for k, (d, i) in enumerate(zip(sp.dims, c.vec)) if sp.active(c.vec, k)]
        rt = c.fn.ftype.to
        # bool f(..., T *out): false tells that nothing was delivered
        status = sp.is_bool(rt) and any(p.type.is_objp and "const" not in p.type.to.q for p in c.fn.ftype.params)
        if is_error_return(m, value, rt) or (status and value == 0):
            c.group = "error"
        elif any(bad):
            refused = (rt.is_ptr and value is None) or (sp.is_bool(rt) and value == 0)
            c.group = "error" if refused else "silent"
        else:
            c.group = "valid"
        self.describe(c)
        self.write_setup(c, sp)
        self.write_checks(c, sp, value, before)
        return True

    # -- text of one test ----------------------------------------------------------------------------
    def value_text(self, v, t, short=False):
        if v is None:
            return "NULL"
        if isinstance(v, InObj):
            if short:
                return self.tr("geçerli", "valid")
            s = v.name if v.array else "&" + v.name
            if t.is_ptr and not T.same(strip_const(t.to), v.type if v.array else v.type):
                s = "(void *)" + s
            return s
        if isinstance(v, FPtr):
            return v.sym.name
        if isinstance(v, float):
            return ("NaN" if v != v else "INFINITY" if v > 0 else "-INFINITY") if short and not math.isfinite(v) \
                else c_float(v, t)
        if t.is_float:
            return c_float(float(v), t)
        if short and t.is_int and t.k not in ("enum", "bool", "char"):
            return str(v)
        return c_int(v, t, self.pf)

    def describe(self, c):
        sp = self.explorers[c.fn].space
        base = self.explorers[c.fn].first
        parts = []
        for i, (d, k) in enumerate(zip(sp.dims, c.vec)):
            if not sp.active(c.vec, i):
                continue
            cand = d.cands[k]
            if d.where != "arg" and (cand.v is KEEP or (base is not None and k == base[i] and d.where != "ret"
                                                               and not (d.where == "fill" and d.type.k == "char"))):
                continue
            if d.type.is_record:
                continue
            if d.where == "fill":
                v = c_string(bytes(cand.v)) if d.type.k == "char" else "{%s%s}" % (
                    ", ".join(self.value_text(x, d.type, True) for x in cand.v[:4]), ", ..." if len(cand.v) > 4 else "")
            else:
                v = self.value_text(cand.v, d.type, True)
            parts.append("%s = %s" % (d.label, v))
        c.title = ", ".join(parts)

    def write_setup(self, c, sp):
        out, decl, late = [], [], []
        used = set()
        args = [""] * len(c.fn.ftype.params)
        for i, (d, k) in enumerate(zip(sp.dims, c.vec)):
            if not sp.active(c.vec, i):
                continue
            v = d.cands[k].v
            if v is KEEP:
                continue
            if isinstance(v, InObj):
                used.add(v)
            if d.where == "arg":
                args[d.target] = v.name if d.type.is_record else self.value_text(v, d.type)
            elif d.where == "leaf":
                o, _, _, suf = d.target
                used.add(o)
                if isinstance(v, (int, float)) and v == 0 and math.copysign(1, v) > 0 and suf != "[0]" or v is None:
                    continue
                out.append("%s%s = %s;" % (o.name, suf, self.value_text(v, d.type)))
            elif d.where == "fill":
                used.add(d.target)
                out += self.fill(d.target, d.type, d.cands[k])
            elif d.where == "glob":
                s, _, _, suf = d.target
                out.append("%s%s = %s;" % (s.name, suf, self.value_text(v, d.type)))
            else:
                s, k2 = d.target
                name = "mct_ret_%s" % s.name if k2 is None else "mct_out_%s_%d" % (s.name, k2)
                late.append("%s = %s;" % (name, v.name if d.type.is_record else self.value_text(v, d.type)))
        for o in sp.objs:
            if o in used:
                decl.append("static %s;" % T.show(o.ctype, o.name))
        c.used = used
        c.setup = decl + out + late
        c.args = args

    def fill(self, o, t, cand):
        v = cand.v
        if t.k == "char":
            return ["(void)memcpy(%s, %s, %dU);" % (o.name, c_string(bytes(v)), len(v) + 1)] if v else []
        if not any(v):
            return []
        cast = T.show(t)
        if len(v) > 16 and (cand.text or len(set(v)) == 1):
            ex = cand.text or self.value_text(v[0], t)
            tgt = o.name if o.type.k != "array" else "((%s *)(void *)%s)" % (cast, o.name)
            return ["{", "    int mct_i;", "    for (mct_i = 0; mct_i < %d; mct_i++)" % len(v), "    {",
                    "        %s[mct_i] = (%s)%s;" % (tgt, cast, ex), "    }", "}"]
        vals = ", ".join(self.value_text(x, t) for x in v)
        return ["{", "    static const %s = {%s};" % (T.show(T.Type("array", to=t, n=len(v)), "mct_init"), vals),
                "    (void)memcpy(%s, mct_init, sizeof(mct_init));" % o.name, "}"]

    def write_checks(self, c, sp, value, before):
        m, rt = self.m, c.fn.ftype.to
        call = "%s(%s)" % (c.fn.sym.name, ", ".join(c.args))
        checks = c.checks = []
        c.body = []
        if rt.k == "void":
            c.body.append(call + ";")
        else:
            c.body.append("mct_ret = %s;" % call)
            if rt.is_record:
                for lt, off, bits, suf, _ in first(leaves(rt, self.pf), 16):
                    n = self.pf.size[lt.k]
                    if all(value.init[off:off + n]):
                        o = m.new_obj("ret", rt)
                        m.store(Ptr(o), rt, value, None)
                        self.check(checks, "mct_ret" + suf, lt, m.load(Ptr(o, off), lt, None, bits), sp)
            else:
                self.check(checks, "mct_ret", rt, value, sp)
        c.returns = rt
        for o in sp.objs:
            if o not in c.used or o.const:
                continue
            self.memory(checks, o.obj, o.before, o.ctype, o.name, sp, 2 if o.array else 10)
        for s, b in before.items():
            self.memory(checks, m.static(s), b, s.type, s.name, sp, 4)
        for s in sp.h.external + [x for x in sp.callbacks if any(
                isinstance(d.cands[k].v, FPtr) and d.cands[k].v.sym is x and sp.active(c.vec, i)
                for i, (d, k) in enumerate(zip(sp.dims, c.vec)))]:
            calls = m.calls.get(s.name, [])
            checks.append(("MCT_INT(mct_calls_%s, %d);" % (s.name, len(calls)),
                           "%s: %d %s" % (s.name, len(calls), self.tr("çağrı", "calls"))))
            if calls:
                for i, p in enumerate(s.type.params or []):
                    if p.type.is_arith:
                        self.check(checks, "mct_arg_%s_%d" % (s.name, i), p.type, calls[-1][i], sp)

    def memory(self, checks, obj, before, t, name, sp, few):
        """Every changed scalar is checked, unchanged ones as long as there are only a few."""
        m = self.m
        same = 0
        for lt, off, bits, suf, _ in leaves(t, self.pf):
            n = self.pf.size[lt.k]
            changed = bytes(obj.data[off:off + n]) != before[0][off:off + n] or \
                obj.ptrs.get(off) != before[1].get(off)
            if not changed:
                same += 1
                if same > few:
                    continue
            try:
                v = m.load(Ptr(obj, off), lt, None, bits)
            except (UB, Unsupported):
                continue
            self.check(checks, name + suf, lt, v, sp)
            if len(checks) > 80:
                return

    def check(self, out, expr, t, v, sp):
        if t.k == "bool" or (isinstance(v, int) and t.is_int):
            if isinstance(v, Truth) and v:
                out.append(("MCT_TRUE(%s != 0);" % expr, "%s != 0" % expr))
                return
            if isinstance(v, Sign) and v:
                out.append(("MCT_TRUE(%s %s 0);" % (expr, "<" if v < 0 else ">"), "%s %s 0" % (expr, "<" if v < 0 else ">")))
                return
            x = c_int(v, t, self.pf)
            macro = "MCT_INT" if t.k in ("bool", "enum") or self.pf.signed(t.k) else "MCT_UINT"
            out.append(("%s(%s, %s);" % (macro, expr, x), "%s == %s" % (expr, x)))
        elif isinstance(v, float):
            x = c_float(v, t)
            out.append(("MCT_%s(%s, %s);" % ("FLT" if t.k == "float" else "DBL", expr, x), "%s == %s" % (expr, x)))
        elif t.is_ptr:
            self.check_ptr(out, expr, v, sp)

    def check_ptr(self, out, expr, v, sp):
        if v is None:
            out.append(("MCT_TRUE(%s == NULL);" % expr, "%s == NULL" % expr))
            return
        if isinstance(v, FPtr):
            out.append(("MCT_TRUE(%s == &%s);" % (expr, v.sym.name), "%s == %s" % (expr, v.sym.name)))
            return
        name = None
        for o in sp.objs:
            if o.obj is v.obj:
                name = o.name
        for s, o in self.m.statics.items():
            if o is v.obj and s.linkage != "none":
                name = s.name
        if name is None:
            if v.obj.name == "string literal" and v.obj.elem == "char":
                s = c_string(v.obj.data[v.off:-1])
                out.append(("MCT_STR(%s, %s);" % (expr, s), "%s == %s" % (expr, s)))
            else:
                out.append(("MCT_TRUE(%s != NULL);" % expr, "%s != NULL" % expr))
            return
        out.append(("MCT_TRUE((const void *)%s == (const void *)((const char *)&%s + %d));" % (expr, name, v.off),
                    "%s == &%s + %d %s" % (expr, name, v.off, self.tr("bayt", "bytes"))))
