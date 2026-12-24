"""Pointer conversions and pointer arithmetic (syntactic part)."""

from . import check
from ..essential import describe
from ..parser import Parser
from ..typesys import decay, same

null_const = Parser.null_const
CHARS = ("char", "schar", "uchar")


def conversions(ctx):
    """(to, from, expression, token, explicit) of all casts and implicit conversions."""
    for n in ctx.nodes("Cast"):
        yield n.type, decay(n.e.type), n.e, n, True
    for to, e, tok, _ in ctx.conversions():
        yield to, decay(e.type), e, tok, False


def base(t):
    while t.k == "array":
        t = t.to
    return t


@check("11.1", "11.2", "11.3", "11.4", "11.5", "11.6", "11.7", "11.8")
def pointer_casts(ctx):
    for to, fr, e, tok, explicit in conversions(ctx):
        if "ptr" not in (to.k, fr.k) or to.k in ("void", "unknown") or fr.k == "unknown":
            continue
        null = null_const(e) or (e.kind == "Cast" and null_const(e))
        a, b = to.to if to.k == "ptr" else None, fr.to if fr.k == "ptr" else None
        if explicit and a is not None and b is not None and "func" not in (a.k, b.k):
            lost = base(b).q - base(a).q - {"restrict"}
            if lost:
                ctx.report("11.8", tok, "tip dönüşümü '%s' niteleyicisini kaldırıyor" % " ".join(sorted(lost)),
                           "the cast removes '%s'" % " ".join(sorted(lost)))
        if null:
            continue
        if (a is not None and a.k == "func") or (b is not None and b.k == "func"):
            if not (a is not None and b is not None and a.k == b.k == "func" and same(a, b)):
                ctx.report("11.1", tok, "fonksiyon göstericisi dönüşümü: '%s' -> '%s'" % (fr, to),
                           "conversion of a function pointer: '%s' -> '%s'" % (fr, to))
            continue
        if a is not None and b is not None:
            if a.k == "void" or b.k == "void":
                if b.k == "void" and a.k != "void":
                    ctx.report("11.5", tok, "'void *' nesne göstericisine dönüştürülmüş: '%s'" % to,
                               "conversion from 'void *' to '%s'" % to)
                continue
            if same(a, b, False):
                continue
            x, y = base(a), base(b)
            if (x.is_record and not x.tag.complete) or (y.is_record and not y.tag.complete):
                ctx.report("11.2", tok, "tamamlanmamış tip göstericisi dönüşümü: '%s' -> '%s'" % (fr, to),
                           "conversion of a pointer to an incomplete type: '%s' -> '%s'" % (fr, to))
            elif explicit and a.k not in CHARS:
                ctx.report("11.3", tok, "farklı nesne tipi göstericileri arasında dönüşüm: '%s' -> '%s'" % (fr, to),
                           "cast between pointers to different object types: '%s' -> '%s'" % (fr, to))
            continue
        p = a if a is not None else b                       # pointer <-> arithmetic
        other = ctx.ess.of(e) if a is not None else ctx.ess.of_type(to)
        if other is None:
            continue
        if p.k == "void":
            ctx.report("11.6", tok, "'void *' ile %s arasında dönüşüm" % describe(other),
                       "conversion between 'void *' and %s" % describe(other))
        elif p.is_record and not p.tag.complete:
            ctx.report("11.2", tok, "tamamlanmamış tip göstericisi dönüşümü: '%s' -> '%s'" % (fr, to),
                       "conversion of a pointer to an incomplete type: '%s' -> '%s'" % (fr, to))
        elif other[0] in ("signed", "unsigned"):
            ctx.report("11.4", tok, "gösterici ile tamsayı arasında dönüşüm: '%s' -> '%s'" % (fr, to),
                       "conversion between a pointer and an integer: '%s' -> '%s'" % (fr, to))
        elif other[0] != "bool" or explicit:
            ctx.report("11.7", tok, "gösterici ile %s arasında dönüşüm" % describe(other),
                       "conversion between a pointer and %s" % describe(other))


@check("11.9")
def null_macro(ctx):
    def zero(e):
        return e.ice and e.cv == 0 and e.type.is_int and not e.tok.from_macro("NULL")

    def rep(e):
        ctx.report("11.9", e, "boş gösterici için NULL yerine tamsayı 0 kullanılmış",
                   "integer 0 used as a null pointer instead of NULL")
    for to, e, _, where in ctx.conversions():
        if to.k == "ptr" and zero(e) and where != "init0":
            rep(e)
    for n in ctx.nodes("Binary"):
        if n.op in ("==", "!="):
            for x, y in ((n.l, n.r), (n.r, n.l)):
                if decay(x.type).k == "ptr" and zero(y):
                    rep(y)
    for n in ctx.nodes("Cond"):
        for x, y in ((n.a, n.b), (n.b, n.a)):
            if decay(x.type).k == "ptr" and zero(y):
                rep(y)


@check("18.4")
def arithmetic(ctx):
    for k in ("Binary", "Assign"):
        for n in ctx.nodes(k):
            if n.op in ("+", "-", "+=", "-=") and "ptr" in (decay(n.l.type).k, decay(n.r.type).k):
                ctx.report("18.4", n, "göstericiye '%s' uygulanmış; dizi indisi kullanın" % n.op,
                           "'%s' applied to a pointer; use array indexing" % n.op)


@check("19.1")
def overlap(ctx):
    def member_path(e):
        path = []
        while e.kind in ("Member", "Index"):
            path.append(e)
            e = e.e if e.kind == "Member" else e.l
        return e, path[::-1]
    for n in ctx.nodes("Assign"):
        if n.op != "=":
            continue
        r = n.r
        while r.kind == "Cast":
            r = r.e
        (b1, p1), (b2, p2) = member_path(n.l), member_path(r)
        if b1.kind != "Id" or b2.kind != "Id" or b1.sym is None or b1.sym is not b2.sym:
            continue
        for x, y in zip(p1, p2):
            if x.kind != "Member" or y.kind != "Member" or x.arrow != y.arrow:
                break
            if x.field is not y.field:
                rec = x.e.type.to if x.arrow else x.e.type
                if rec.k == "union" and x.field is not None and y.field is not None:
                    ctx.report("19.1", n, "aynı union'ın '%s' ve '%s' üyeleri örtüşüyor" % (x.name, y.name),
                               "members '%s' and '%s' of the same union overlap" % (x.name, y.name))
                break
