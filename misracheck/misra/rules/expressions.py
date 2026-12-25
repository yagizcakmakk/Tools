"""Essential type model, operators, side effects and constant expressions."""

from . import check
from ..essential import USUAL, describe
from ..parser import PREC
from ..typesys import decay

INTISH = ("signed", "unsigned")


def operand_reason(op, side, e, n):
    """Why operand n with essential type e must not be used with op (Rule 10.1)."""
    cat = e[0]
    if op in ("&&", "||", "!", "?"):
        return None if cat == "bool" else (
            "mantıksal işlenen gereken yerde %s kullanılmış" % describe(e),
            "%s used where a Boolean operand is required" % describe(e))
    if op in ("==", "!="):
        return None
    if cat == "bool":
        return "mantıksal değer sayısal işlenen olarak kullanılmış", "Boolean used as a numeric operand"
    if op in ("<", ">", "<=", ">="):
        return None
    if cat == "float" and op in ("%", "<<", ">>", "~", "&", "|", "^", "[]"):
        return ("kayan noktalı işlenen kullanılamaz", "floating operand is not allowed")
    if op == "[]":
        return None
    if cat == "enum":
        return "enum aritmetik/bit işleminde kullanılmış", "enum used in an arithmetic or bitwise operation"
    if cat == "char" and op not in ("+", "-", "++", "--"):
        return "karakter tipi sayısal işlemde kullanılmış", "character type used as a numeric operand"
    if cat == "char" and side == "unary":
        return "karakter tipi sayısal işlemde kullanılmış", "character type used as a numeric operand"
    if cat == "signed" and op in ("<<", ">>", "~", "&", "|", "^"):
        if op in ("<<", ">>") and side == "right" and n.ice and n.cv is not None and n.cv >= 0:
            return None
        return ("işaretli işlenen bit/kaydırma işleminde kullanılmış",
                "signed operand of a bitwise or shift operator")
    if cat == "unsigned" and op == "-" and side == "unary":
        return "işaretsiz değere tekli '-' uygulanmış", "unary minus applied to an unsigned operand"
    return None


@check("10.1")
def operand_types(ctx):
    E = ctx.ess.of

    def test(node, op, side, x):
        t = decay(x.type)
        if t.k == "ptr" and op in ("&&", "||", "!", "?"):
            ctx.report("10.1", node, "'%s' işleneni gösterici tipinde; NULL ile karşılaştırılmalı" % op,
                       "operand of '%s' has pointer type; compare it with NULL" % op)
            return
        e = E(x)
        if e is None:
            return
        r = operand_reason(op, side, e, x)
        if r:
            ctx.report("10.1", node, "'%s': %s" % (op, r[0]), "'%s': %s" % (op, r[1]))
    for n in ctx.nodes("Binary"):
        if n.op == ",":
            continue
        test(n, n.op, "left", n.l)
        test(n, n.op, "right", n.r)
    for n in ctx.nodes("Assign"):
        if n.op != "=":
            test(n, n.op[:-1], "left", n.l)
            test(n, n.op[:-1], "right", n.r)
    for n in ctx.nodes("Unary"):
        if n.op in ("+", "-", "!", "~"):
            test(n, n.op, "unary", n.e)
    for n in ctx.nodes("IncDec"):
        test(n, n.op, "incdec", n.e)
    for n in ctx.nodes("Cond"):
        test(n, "?", "left", n.c)
    for n in ctx.nodes("Index"):
        for x in (n.l, n.r):
            if x.type.is_arith:
                test(n, "[]", "right", x)


def binary_like(ctx):
    """(node, op, left, right) of binary operators and compound assignments."""
    for n in ctx.nodes("Binary"):
        yield n, n.op, n.l, n.r
    for n in ctx.nodes("Assign"):
        if n.op != "=":
            yield n, n.op[:-1], n.l, n.r


@check("10.2")
def character_arithmetic(ctx):
    E = ctx.ess.of
    for n, op, l, r in binary_like(ctx):
        if op not in ("+", "-"):
            continue
        a, b = E(l), E(r)
        if a is None or b is None or "char" not in (a[0], b[0]):
            continue
        if op == "+":
            ok = {a[0], b[0]} - {"char"} <= set(INTISH) and a[0] != b[0]
        else:
            ok = a[0] == "char" and b[0] in INTISH + ("char",)
        if not ok:
            ctx.report("10.2", n, "karakter tipi '%s' işleminde uygunsuz: %s ve %s" % (op, describe(a), describe(b)),
                       "inappropriate use of a character in '%s': %s and %s" % (op, describe(a), describe(b)))


def assignment_problem(ctx, to, e, expr):
    """Rule 10.3 for a value of essential type e stored in an object of type to."""
    if to is None or e is None:
        return None
    if to[0] != e[0]:
        if to[0] == "unsigned" and e[0] == "signed" and expr is not None and expr.ice \
                and isinstance(expr.cv, int) and 0 <= expr.cv < (1 << to[1]):
            return None
        return ("farklı temel tip kategorisi: %s <- %s" % (describe(to), describe(e)),
                "different essential type category: %s <- %s" % (describe(to), describe(e)))
    if to[0] == "enum":
        if to[2] is not e[2]:
            return ("farklı enum tipi: %s <- %s" % (describe(to), describe(e)),
                    "different enum type: %s <- %s" % (describe(to), describe(e)))
        return None
    if to[0] in ("signed", "unsigned", "float") and e[1] > to[1]:
        return ("daha dar temel tip: %s <- %s" % (describe(to), describe(e)),
                "narrower essential type: %s <- %s" % (describe(to), describe(e)))
    return None


@check("10.3", "10.6")
def assignments(ctx):
    ess = ctx.ess
    for to, e, tok, where in ctx.conversions():
        a, b = ctx.target_type(to, where), ess.of(e)
        zero = where == "init0"
        r = None if zero else assignment_problem(ctx, a, b, e)
        if r:
            ctx.report("10.3", tok, r[0], r[1])
        if a and b and a[0] == b[0] and a[1] > b[1] and ess.composite(e):
            ctx.report("10.6", tok, "bileşik ifade (%s) daha geniş %s tipine atanmış" % (describe(b), describe(a)),
                       "composite expression (%s) assigned to the wider type %s" % (describe(b), describe(a)))
    for n in ctx.nodes("Assign"):
        if n.op == "=" or n.op in ("<<=", ">>="):
            continue
        a, b = ess.of(n.l), ess.of(n.r)
        if a is None or b is None or a[0] != b[0] or a[0] not in ("signed", "unsigned", "float"):
            continue
        if b[1] > a[1]:
            r = assignment_problem(ctx, a, b, None)
            ctx.report("10.3", n, r[0], r[1])
    for s in ctx.nodes("Switch"):
        t = ess.of(s.c)
        for c in s.cases:
            v = ess.of(c.e)
            if t is None or v is None:
                continue
            wide = t if t[0] == "enum" else (t[0], 64, t[2])
            r = assignment_problem(ctx, wide, v, c.e)
            if r:
                ctx.report("10.3", c, "case etiketi: " + r[0], "case label: " + r[1])


@check("10.4", "10.7")
def balanced(ctx):
    ess = ctx.ess

    def test(n, op, l, r):
        a, b = ess.of(l), ess.of(r)
        if a is None or b is None:
            return
        if a[0] != b[0] or (a[0] == "enum" and a[2] is not b[2]):
            chars = op == "+" and "char" in (a[0], b[0]) and {a[0], b[0]} & set(INTISH)
            chars = chars or (op == "-" and a[0] == "char" and b[0] in INTISH)
            if not chars:
                ctx.report("10.4", n, "'%s' işlenenleri farklı temel tipte: %s ve %s" % (op, describe(a), describe(b)),
                           "operands of '%s' have different essential types: %s and %s" % (
                               op, describe(a), describe(b)))
        elif op != "?:":
            for x, y, ex, ey in ((l, r, a, b), (r, l, b, a)):
                if ess.composite(x) and ey[1] > ex[1]:
                    ctx.report("10.7", n, "'%s': bileşik işlenen %s, diğer işlenen daha geniş %s" % (
                        op, describe(ex), describe(ey)),
                        "'%s': composite operand is %s, the other operand is the wider %s" % (
                        op, describe(ex), describe(ey)))
    for n, op, l, r in binary_like(ctx):
        if op in USUAL:
            test(n, op, l, r)
    for n in ctx.nodes("Cond"):
        test(n, "?:", n.a, n.b)


@check("10.5", "10.8")
def casts(ctx):
    ess = ctx.ess
    for n in ctx.nodes("Cast"):
        a, b = ess.of_type(n.type), ess.of(n.e)
        if a is None or b is None:
            continue
        bad = False
        if a[0] == "bool":
            bad = b[0] != "bool" and not (n.e.ice and n.e.cv in (0, 1) and b[0] in INTISH)
        elif a[0] == "enum":
            bad = b[0] != "enum" or a[2] is not b[2]
        elif a[0] == "char":
            bad = b[0] in ("bool", "float")
        elif a[0] == "float":
            bad = b[0] in ("bool", "char")
        else:
            bad = b[0] == "bool"
        if bad:
            ctx.report("10.5", n, "uygunsuz tip dönüşümü: %s -> %s" % (describe(b), describe(a)),
                       "inappropriate cast: %s -> %s" % (describe(b), describe(a)))
        if ess.composite(n.e) and (a[0] != b[0] or a[1] > b[1]):
            ctx.report("10.8", n, "bileşik ifade %s tipinden %s tipine dönüştürülmüş" % (describe(b), describe(a)),
                       "composite expression cast from %s to %s" % (describe(b), describe(a)))


@check("7.4")
def string_literals(ctx):
    for to, e, tok, where in ctx.conversions():
        while e.kind == "Cond":
            e = e.a if e.a.kind == "Str" else e.b
        if e.kind == "Str" and to.k == "ptr" and to.to.k != "void" and "const" not in to.to.q:
            ctx.report("7.4", e, "dizgi sabiti const olmayan '%s' tipine verilmiş" % to,
                       "string literal given to the non-const type '%s'" % to)


@check("12.1")
def precedence(ctx):
    def level(n):
        if n.kind == "Binary":
            return PREC.get(n.op, 1)
        return 3 if n.kind == "Cond" else 16
    for n in ctx.nodes("Binary") + ctx.nodes("Cond"):
        p = level(n)
        if not 3 <= p <= 13:                # comma and assignment are exempt
            continue
        kids = [n.l, n.r] if n.kind == "Binary" else [n.c, n.a, n.b]
        for k in kids:
            if not k.paren and p < level(k) < 14:
                ctx.report("12.1", n, "'%s' ve '%s' önceliği parantezle belirtilmemiş" % (
                    n.op if n.kind == "Binary" else "?:", k.op),
                    "the precedence of '%s' and '%s' is not made explicit" % (
                    n.op if n.kind == "Binary" else "?:", k.op))
                break
    for n in ctx.nodes("SizeofE"):
        if not n.e.paren and n.e.kind != "CompoundLit":
            ctx.report("12.1", n, "sizeof işleneni parantez içinde değil", "operand of sizeof is not in parentheses")


@check("12.3")
def comma(ctx):
    for n in ctx.nodes("Binary"):
        if n.op == "," and not (n.up.kind == "Binary" and n.up.op == ","):
            ctx.report("12.3", n, "virgül işleci kullanılmış", "comma operator used")


@check("12.4")
def wrap(ctx):
    for k in ("Binary", "Unary"):
        for n in ctx.nodes(k):
            if n.__dict__.get("wrap") and n.op != "<<" and live(n):
                ctx.report("12.4", n, "sabit ifadede işaretsiz sarma ('%s')" % n.op,
                           "unsigned wrap-around in a constant expression ('%s')" % n.op)


def live(n):
    """False when n sits in an operand that is never evaluated."""
    while n.up is not None and n.up.type is not None:
        p = n.up
        if p.kind == "SizeofE":
            return False
        if p.kind == "Cond" and p.c.cv is not None and n is (p.b if p.c.cv else p.a):
            return False
        if p.kind == "Binary" and n is p.r and p.l.cv is not None and (
                (p.op == "&&" and not p.l.cv) or (p.op == "||" and p.l.cv)):
            return False
        n = p
    return True


@check("12.5")
def sizeof_param(ctx):
    for n in ctx.nodes("SizeofE"):
        e = n.e
        if e.kind == "Id" and e.sym is not None and e.sym.kind == "param" and e.sym.param.decl_type.k == "array":
            ctx.report("12.5", n, "sizeof, dizi parametresi '%s' için göstericinin boyutunu verir" % e.name,
                       "sizeof yields the size of a pointer for the array parameter '%s'" % e.name)


# -- side effects ---------------------------------------------------------------

def walk_eval(n):
    """Sub-expressions that are evaluated (not inside sizeof)."""
    stack = [n]
    while stack:
        x = stack.pop()
        yield x
        if x.kind != "SizeofE":
            stack.extend(list(x.children())[::-1])


def is_volatile_access(n):
    if n.type is None or "volatile" not in n.type.q or n.kind not in ("Id", "Member", "Index", "Unary"):
        return False
    if n.kind == "Unary" and n.op != "*":
        return False
    if n.type.k in ("array", "func"):
        return False
    u = n.up
    return not (u is not None and ((u.kind == "Unary" and u.op == "&")
                                   or (u.kind == "Member" and not u.arrow) or u.kind == "SizeofE"))


@check("13.1", "13.5")
def persistent(ctx):
    for il in ctx.nodes("InitList"):
        if il.up is not None and il.up.kind == "InitList":
            continue
        ctx.side_effects("13.1", il, "ilk değer listesinde kalıcı yan etki",
                         "persistent side effect in an initialiser list")
    for n in ctx.nodes("Binary"):
        if n.op in ("&&", "||"):
            ctx.side_effects("13.5", n.r, "'%s' sağ işleneninde kalıcı yan etki" % n.op,
                             "persistent side effect in the right operand of '%s'" % n.op)


@check("13.2")
def evaluation_order(ctx):
    for full in ctx.full_exprs():
        reported = []

        def clash(tok, tr, en):
            if not reported:
                reported.append(1)
                ctx.report("13.2", tok, tr, en)

        def target(n):
            return n.sym if n.kind == "Id" and n.sym is not None and n.sym.kind in ("var", "param") else None

        def visit(n):
            """Returns (side-effect writes, reads, volatile reads, volatile writes, called functions)."""
            W, R, vr, vw, F = set(), set(), 0, 0, []
            if n.kind == "SizeofE":
                return W, R, vr, vw, F
            if n.kind == "Binary" and n.op in ("&&", "||", ","):
                visit_all(n.l), visit_all(n.r)
                a, b = visit(n.l), visit(n.r)
                return a[0] | b[0], a[1] | b[1], max(a[2], b[2]), max(a[3], b[3]), a[4] + b[4]
            if n.kind == "Cond":
                c, a, b = visit(n.c), visit(n.a), visit(n.b)
                return c[0] | a[0] | b[0], c[1] | a[1] | b[1], max(c[2], a[2], b[2]), \
                    max(c[3], a[3], b[3]), c[4] + a[4] + b[4]
            kids = list(n.children())
            parts = [visit(k) for k in kids]
            if n.kind in ("Assign", "IncDec"):
                t = target(n.l if n.kind == "Assign" else n.e)
                if n.kind == "Assign" and n.op == "=" and t is not None:
                    parts[0][1].discard(t)
                lv = n.l if n.kind == "Assign" else n.e
                if is_volatile_access(lv):
                    vw += 1
                    if n.kind == "Assign" and n.op == "=":
                        parts[0] = parts[0][:2] + (max(0, parts[0][2] - 1),) + parts[0][3:]
            for i, a in enumerate(parts):
                for b in parts[i + 1:]:
                    for s in a[0] & (b[0] | b[1]) | b[0] & a[1]:
                        clash(n, "'%s' aynı ifadede hem değiştiriliyor hem kullanılıyor; sıra belirsiz" % s.name,
                              "'%s' is modified and accessed in one expression without a defined order" % s.name)
                    for f in a[4]:
                        for g in b[4]:
                            s = ctx.common_effect(f, g)
                            if s:
                                clash(n, "'%s' ve '%s' çağrılarının sırası belirsiz; ikisi de '%s' nesnesini "
                                      "kullanıyor" % (f.name, g.name, s),
                                      "the calls of '%s' and '%s' are unordered and both use '%s'" % (
                                          f.name, g.name, s))
            for p in parts:
                W |= p[0]
                R |= p[1]
                vr += p[2]
                vw += p[3]
                F += p[4]
            if n.kind == "Call":
                if vr > 1:
                    volatile_clash(n, vr)
                vr = vw = 0
                W, R = set(W), set(R)
                if n.fn.kind == "Id" and n.fn.sym is not None:
                    F.append(n.fn.sym)
            elif n.kind in ("Assign", "IncDec"):
                t = target(n.l if n.kind == "Assign" else n.e)
                if t is not None:
                    if t in W:
                        clash(n, "'%s' aynı ifadede birden fazla kez değiştiriliyor" % t.name,
                              "'%s' is modified more than once in one expression" % t.name)
                    W.add(t)
            elif n.kind == "Id" and target(n) is not None:
                R.add(n.sym)
            if is_volatile_access(n):
                vr += 1
            return W, R, vr, vw, F

        def volatile_clash(n, cnt):
            clash(n, "sıra noktaları arasında birden fazla volatile erişim (%d)" % cnt,
                  "more than one volatile access between sequence points (%d)" % cnt)

        def visit_all(n):
            r = visit(n)
            if r[2] > 1 or r[3] > 1:
                volatile_clash(n, max(r[2], r[3]))
        visit_all(full)


@check("13.3")
def increments(ctx):
    for full in ctx.full_exprs():
        nodes = list(walk_eval(full))
        incs = [n for n in nodes if n.kind == "IncDec"]
        if not incs:
            continue
        other = [n for n in nodes if n.kind in ("Assign", "Call") or (
            is_volatile_access(n) and not (n.up.kind == "IncDec"))]
        if len(incs) > 1 or other:
            ctx.report("13.3", incs[0], "'%s' aynı ifadede başka bir yan etkiyle birlikte" % incs[0].op,
                       "'%s' is combined with another side effect in the same expression" % incs[0].op)


@check("13.4")
def assignment_result(ctx):
    for n in ctx.nodes("Assign"):
        u, c = n.up, n
        while u is not None and u.kind == "Binary" and u.op == "," and (c is u.l or u.up.kind in (
                "ExprStmt", "For", "Binary")):
            if c is u.l:
                break
            u, c = u.up, u
        if u is None or u.kind == "ExprStmt" or (u.kind == "For" and c is not u.c) or (
                u.kind == "Binary" and u.op == "," and c is u.l):
            continue
        ctx.report("13.4", n, "atamanın sonucu kullanılıyor", "the result of an assignment is used")


@check("13.6")
def sizeof_effects(ctx):
    for n in ctx.nodes("SizeofE"):
        for x in n.e.walk():
            vol = is_volatile_access(x) and x is not n.e
            if x.kind in ("Assign", "IncDec", "Call") or vol:
                ctx.report("13.6", n, "sizeof işlenenindeki yan etki hiç çalışmaz",
                           "the side effect in the operand of sizeof never happens")
                break


@check("14.4", "16.7")
def conditions(ctx):
    names = {"If": "if", "While": "while", "Do": "do-while", "For": "for"}
    for k in names:
        for s in ctx.nodes(k):
            if s.c is None:
                continue
            t = decay(s.c.type)
            e = ctx.ess.of(s.c)
            if t.k == "ptr" or (e is not None and e[0] != "bool"):
                ctx.report("14.4", s.c, "%s koşulu mantıksal değil: %s" % (names[k], describe(e) if e else t),
                           "the %s condition is not Boolean: %s" % (names[k], describe(e) if e else t))
    for s in ctx.nodes("Switch"):
        e = ctx.ess.of(s.c)
        if e is not None and e[0] == "bool":
            ctx.report("16.7", s, "switch ifadesi mantıksal tipte", "the switch expression is essentially Boolean")


PURE = ("Id", "Num", "Char", "Str", "Member", "Index", "Unary", "Binary", "Cond", "Cast", "SizeofE", "SizeofT",
        "CompoundLit")


@check("2.2")
def no_effect(ctx):
    for s in ctx.nodes("ExprStmt"):
        parts = [s.e]
        while parts and parts[-1].kind == "Binary" and parts[-1].op == ",":
            e = parts.pop()
            parts += [e.r, e.l]
        for e in parts:
            if e.kind == "Cast" and e.type.k == "void":
                continue
            if e.type.k == "unknown":
                continue
            top = e
            if e.kind in PURE and not (e.kind == "Binary" and e.op in ("&&", "||")
                                       and effect_inside(e.r)) and not (
                    e.kind == "Cond" and (effect_inside(e.a) or effect_inside(e.b))) \
                    and not is_volatile_access(top):
                ctx.report("2.2", e, "ifadenin sonucu kullanılmıyor (etkisiz deyim)",
                           "the result of the expression is not used (statement without effect)")
    for n in ctx.nodes("Assign"):
        if n.op == "=" and n.l.kind == "Id" and n.r.kind == "Id" and n.l.sym is n.r.sym \
                and n.l.sym is not None and "volatile" not in n.l.type.q:
            ctx.report("2.2", n, "'%s' kendisine atanıyor" % n.l.name, "'%s' is assigned to itself" % n.l.name)


def effect_inside(e):
    return any(x.kind in ("Assign", "IncDec", "Call") or is_volatile_access(x) for x in walk_eval(e))
