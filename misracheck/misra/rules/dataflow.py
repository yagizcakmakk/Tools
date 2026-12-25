"""Rules that rely on the value-range analysis."""

from . import check, function_check
from ..typesys import decay


@function_check("9.1")
def uninitialised(ctx, fn):
    seen = set()
    for ev in ctx.flow(fn).events:
        if ev[0] != "uninit":
            continue
        _, n, s, definite = ev
        if (s, n.tok.line) in seen or (not definite and s.type.k == "array"):
            continue
        seen.add((s, n.tok.line))
        ctx.report("9.1", n, "'%s' %s okunuyor" % (s.name, "değer almadan" if definite else
                                                   "bazı yollarda değer almadan"),
                   "'%s' is read before it is set%s" % (s.name, "" if definite else " on some paths"),
                   possible=not definite)


def full_range(ctx, n, rng):
    return rng is None or rng[0] is None or rng == ctx.pf.range(n.type.k)[:2] if n.type.is_int else True


@function_check("18.1", "1.3", "D4.1", "12.2", "18.2", "18.3")
def ranges(ctx, fn):
    alloc = {}
    for ev in ctx.flow(fn).events:
        k, n = ev[0], ev[1]
        if k == "index":
            base, b, i = ev[2:]
            null_use(ctx, n, base, b, alloc)
            if b.tgt is None or b.tgt[1] is None or i.lo is None:
                continue
            size = b.tgt[1]
            lo, hi = i.lo + b.tgt[2], i.hi + b.tgt[3]
            limit = size + 1 if n.up is not None and n.up.kind == "Unary" and n.up.op == "&" else size
            bounds(ctx, n, lo, hi, limit, size, "erişim", "access")
        elif k == "ptradd":
            v = ev[2]
            if v.tgt and v.tgt[1] is not None and v.lo is None:
                lo, hi = v.tgt[2], v.tgt[3]
                bounds(ctx, n, lo, hi, v.tgt[1] + 1, v.tgt[1], "gösterici", "pointer")
        elif k == "deref":
            null_use(ctx, n, ev[2], ev[3], alloc)
            t = ev[3].tgt
            if t and t[1] is not None and (t[2] >= t[1] or t[3] < 0):
                bounds(ctx, n, t[2], t[3], t[1], t[1], "erişim", "access")
        elif k == "div":
            d, v = ev[2], ev[3]
            if v.lo == v.hi == 0:
                for r in ("1.3", "D4.1"):
                    ctx.report(r, n, "sıfıra bölme", "division by zero")
            elif v.lo is not None and v.lo <= 0 <= v.hi and not v.nz:
                ctx.report("D4.1", n, "bölen sıfır olabilir ve önceden denetlenmiyor",
                           "the divisor may be zero and is not checked", possible=True)
        elif k == "shift":
            l, r, v = ev[2:]
            e = ctx.ess.of(l)
            if e is None or v.lo is None:
                continue
            bits = e[1]
            if v.lo >= bits or v.hi < 0:
                if r.cv is None:
                    count = v.lo if v.lo == v.hi else "%d..%d" % (v.lo, v.hi)
                    ctx.report("12.2", n, "kaydırma miktarı %s, temel tip %d bit (0..%d olmalı)" % (
                        count, bits, bits - 1),
                        "shift count %s for an essential type of %d bits (0..%d allowed)" % (count, bits, bits - 1))
                if v.lo >= max(bits, 32) or v.hi < 0:
                    ctx.report("1.3", n, "tanımsız davranış: kaydırma miktarı tip genişliğini aşıyor",
                               "undefined behaviour: shift count exceeds the width of the type")
            elif (v.hi >= bits or v.lo < 0) and not full_range(ctx, r, (v.lo, v.hi)):
                ctx.report("12.2", n, "kaydırma miktarı %d..%d aralığında, temel tip %d bit" % (v.lo, v.hi, bits),
                           "shift count in the range %d..%d for an essential type of %d bits" % (v.lo, v.hi, bits),
                           possible=True)
        elif k == "overflow":
            ctx.report("1.3", n, "tanımsız davranış: işaretli taşma", "undefined behaviour: signed overflow")
        elif k in ("ptrsub", "ptrrel"):
            a, b = ev[2], ev[3]
            if a.tgt and b.tgt and a.tgt[0] is not b.tgt[0] and a.tgt[0] != b.tgt[0]:
                if k == "ptrsub":
                    ctx.report("18.2", n, "farklı dizileri gösteren göstericiler çıkarılıyor",
                               "subtraction of pointers into different arrays")
                else:
                    ctx.report("18.3", n, "farklı nesneleri gösteren göstericiler karşılaştırılıyor",
                               "comparison of pointers into different objects")


VAGUE = 1 << 20     # a bound this far away means "unknown", not "computed"


def bounds(ctx, n, lo, hi, limit, size, tr, en):
    if lo >= limit or hi < 0:
        where = str(lo) if lo == hi else "%d..%d" % (lo, hi)
        ctx.report("18.1", n, "dizi sınırı dışında %s: indis %s, dizi %d elemanlı" % (tr, where, size),
                   "%s out of bounds: index %s, the array has %d elements" % (en, where, size))
    elif limit <= hi < VAGUE and not type_max(ctx, n, hi) or -VAGUE < lo < 0 and not type_max(ctx, n, lo):
        ctx.report("18.1", n, "dizi sınırı aşılabilir: indis %d..%d, dizi %d elemanlı" % (lo, hi, size),
                   "the array bound may be exceeded: index %d..%d, the array has %d elements" % (lo, hi, size),
                   possible=True)


def type_max(ctx, n, v):
    """v is just the limit of the index type, nothing is known about the value."""
    r = n.r if n.kind in ("Index", "Binary") else None
    while r is not None and r.kind == "Cast":
        r = r.e
    return r is not None and r.type.is_int and v in ctx.pf.range(r.type.k)


def null_use(ctx, n, base, v, seen):
    if v.nul == 1:
        ctx.report("1.3", n, "tanımsız davranış: NULL gösterici kullanılıyor",
                   "undefined behaviour: a null pointer is dereferenced")
        ctx.report("D4.1", n, "NULL gösterici kullanılıyor", "a null pointer is dereferenced")
    elif v.nul == 2:
        name = base.name if base.kind == "Id" else ""
        if name in seen:
            return
        seen[name] = 1
        ctx.report("D4.1", n, "NULL olabilecek '%s' denetlenmeden kullanılıyor" % name,
                   "'%s' may be null and is used without a check" % name, possible=True)


@check("12.2")
def constant_shifts(ctx):
    for k in ("Binary", "Assign"):
        for n in ctx.nodes(k):
            if n.op not in ("<<", ">>", "<<=", ">>=") or not isinstance(n.r.cv, int):
                continue
            e = ctx.ess.of(n.l)
            if e is not None and not 0 <= n.r.cv < e[1]:
                ctx.report("12.2", n, "kaydırma miktarı %d, temel tip %d bit (0..%d olmalı)" % (n.r.cv, e[1], e[1] - 1),
                           "shift count %d for an essential type of %d bits (0..%d allowed)" % (n.r.cv, e[1], e[1] - 1))


@function_check("18.6")
def escapes(ctx, fn):
    def auto(v):
        s = v.tgt[0] if v.tgt else None
        if isinstance(s, tuple) and s[0] == "m" and isinstance(s[1], tuple):
            if "->" in s[1][1]:
                return None
            s = s[1][0]
        if hasattr(s, "linkage") and s.linkage == "none" and s.storage != "static" and s.kind in ("var", "param"):
            return s
        return None
    for ev in ctx.flow(fn).events:
        if ev[0] == "return" and ev[1].e is not None and decay(ev[1].e.type).k == "ptr":
            s = auto(ev[2])
            if s is not None:
                ctx.report("18.6", ev[1], "otomatik '%s' nesnesinin adresi döndürülüyor" % s.name,
                           "the address of the automatic object '%s' is returned" % s.name)
        elif ev[0] == "store" and decay(ev[1].r.type).k == "ptr":
            s = auto(ev[3])
            if s is None:
                continue
            l = ev[2]
            through = False
            while l.kind in ("Member", "Index") or (l.kind == "Unary" and l.op == "*"):
                through = through or (l.kind == "Member" and l.arrow) or l.kind == "Unary" or (
                    l.kind == "Index" and l.l.type.k == "ptr")
                l = l.l if l.kind == "Index" else l.e
            t = l.sym if l.kind == "Id" else None
            if t is None:
                continue
            outer = t.scope is not s.scope and t.linkage == "none" and s.scope is not None \
                and t.scope is not None and t.scope.depth < s.scope.depth and not through
            if t.static_storage or (through and t.kind == "param") or outer:
                ctx.report("18.6", ev[1], "otomatik '%s' nesnesinin adresi daha uzun ömürlü '%s' içine yazılıyor" % (
                    s.name, t.name),
                    "the address of the automatic object '%s' is stored in the longer-lived '%s'" % (
                    s.name, t.name))


@function_check("17.5")
def array_arguments(ctx, fn):
    for ev in ctx.flow(fn).events:
        if ev[0] != "call":
            continue
        _, n, _, vals = ev
        ft = n.__dict__.get("ftype")
        for p, a, v in zip(ft.params if ft is not None and ft.params else (), n.args, vals):
            d = p.decl_type
            if d.k != "array" or not isinstance(d.n, int) or not v.tgt or v.tgt[1] is None:
                continue
            have = v.tgt[1] - v.tgt[2]
            if have < d.n:
                ctx.report("17.5", a, "'%s' parametresi %d eleman bekliyor, dizide %d eleman var" % (
                    p.name or "?", d.n, have),
                    "parameter '%s' expects %d elements, the array has %d" % (p.name or "?", d.n, have))
