"""Rules on control flow statements."""

from . import check, function_check
from .expressions import walk_eval
from ..parser import STMTS

LOOPS = ("For", "While", "Do")


def assigned(e):
    """Lvalue nodes modified inside e."""
    for n in walk_eval(e):
        if n.kind == "Assign":
            yield n.l
        elif n.kind == "IncDec":
            yield n.e


def syms(e):
    return {n.sym for n in walk_eval(e) if n.kind == "Id" and n.sym is not None and n.sym.kind in ("var", "param")}


def base_sym(e):
    while e.kind in ("Member", "Index") or (e.kind == "Unary" and e.op == "*"):
        e = e.l if e.kind == "Index" else e.e
    return e.sym if e.kind == "Id" else None


@check("14.1")
def float_counter(ctx):
    for n in ctx.nodes("For"):
        if n.step is not None and n.c is not None:
            for l in assigned(n.step):
                if l.kind == "Id" and l.type.is_float and l.sym in syms(n.c):
                    ctx.report("14.1", n, "döngü sayacı '%s' kayan noktalı" % l.name,
                               "loop counter '%s' has floating type" % l.name)
    for k in ("While", "Do", "For"):
        for n in ctx.nodes(k):
            if n.c is None or (k == "For" and n.step is not None):
                continue
            used = {s for s in syms(n.c) if s.type.is_float}
            for x in n.body.walk():
                hit = None
                if x.kind == "Assign" and x.l.kind == "Id" and x.l.sym in used and (
                        x.op in ("+=", "-=") or (x.op == "=" and x.r.kind == "Binary" and x.r.op in "+-"
                                                 and x.l.sym in syms(x.r))):
                    hit = x.l
                elif x.kind == "IncDec" and x.e.kind == "Id" and x.e.sym in used:
                    hit = x.e
                if hit is not None:
                    ctx.report("14.1", n, "döngü sayacı '%s' kayan noktalı" % hit.name,
                               "loop counter '%s' has floating type" % hit.name)
                    break


@check("14.2")
def well_formed_for(ctx):
    for n in ctx.nodes("For"):
        if n.init is None and n.c is None and n.step is None:
            continue

        def rep(tr, en, at=n):
            ctx.report("14.2", at, "for döngüsü: " + tr, "for loop: " + en)
        if n.c is None or n.step is None:
            rep("koşul ve artırma ifadesi birlikte bulunmalı", "the condition and the step must both be present")
            continue
        mods = list(assigned(n.step))
        counters = {base_sym(l) for l in mods}
        if len(mods) != 1 or None in counters or mods[0].kind != "Id":
            rep("üçüncü ifade tek bir döngü sayacını değiştirmeli",
                "the third clause must modify a single loop counter")
            continue
        cnt = mods[0].sym
        if any(x.kind == "Call" for x in walk_eval(n.step)):
            rep("üçüncü ifadede fonksiyon çağrısı var", "function call in the third clause")
        if n.init is not None:
            if n.init.kind == "Decl":
                ok = len(n.init.decls) == 1 and n.init.decls[0].sym is cnt and n.init.decls[0].init is not None
            else:
                ok = n.init.kind == "Assign" and n.init.op == "=" and n.init.l.kind == "Id" and n.init.l.sym is cnt
            if not ok:
                rep("ilk ifade yalnızca '%s' sayacına değer vermeli" % cnt.name,
                    "the first clause must only set the counter '%s'" % cnt.name)
        if cnt not in syms(n.c):
            rep("koşul '%s' sayacını kullanmıyor" % cnt.name, "the condition does not use the counter '%s'" % cnt.name)
        if list(assigned(n.c)):
            rep("koşulda yan etki var", "side effect in the condition")
        changed = {}
        for x in n.body.walk():
            if x.kind in ("Assign", "IncDec"):
                l = x.l if x.kind == "Assign" else x.e
                s = base_sym(l)
                if s is not None and not (l.kind != "Id" and s.type.k == "ptr"):
                    changed.setdefault(s, x)
            elif x.kind == "Unary" and x.op == "&" and x.e.kind == "Id" and x.e.sym is cnt \
                    and x.up.kind == "Call":
                changed.setdefault(cnt, x)
        if cnt in changed:
            rep("'%s' sayacı gövdede değiştiriliyor" % cnt.name,
                "the counter '%s' is modified in the body" % cnt.name, changed[cnt])
        for s in syms(n.c) - {cnt}:
            if s in changed and ctx.ess.of_type(s.type) != ("bool", 8, None):
                rep("koşulda kullanılan '%s' gövdede değiştiriliyor" % s.name,
                    "'%s' is used in the condition and modified in the body" % s.name, changed[s])
        for s in syms(n.step) - {cnt}:
            if s in changed:
                rep("artırma ifadesindeki '%s' gövdede değiştiriliyor" % s.name,
                    "'%s' is used in the step and modified in the body" % s.name, changed[s])


@check("15.1", "15.2", "15.3")
def gotos(ctx):
    for fn in ctx.funcs:
        for g in fn.gotos:
            ctx.report("15.1", g, "goto kullanılmış (%s)" % g.name, "goto used (%s)" % g.name)
            l = fn.labels.get(g.name)
            if l is None:
                continue
            if ctx.order(l) < ctx.order(g):
                ctx.report("15.2", g, "goto geriye atlıyor (satır %d)" % l.tok.line,
                           "goto jumps backwards (line %d)" % l.tok.line)
            block = l.up
            while block.kind in ("Label", "Case", "Default"):
                block = block.up
            p = g
            while p is not None and p is not block:
                p = p.up
            if p is None or (block.up is not None and block.up.kind == "Switch"
                             and clause_of(block, l) is not clause_of(block, g)):
                ctx.report("15.3", g, "'%s' etiketi goto'yu kapsayan bir blokta değil" % g.name,
                           "label '%s' is not in a block that encloses the goto" % g.name)


def clause_of(body, n):
    """The label opening the switch clause that contains n."""
    while n.up is not body:
        n = n.up
    last = None
    for x in body.items:
        if x.kind in ("Case", "Default"):
            last = x
        if x is n:
            return last
    return last


@check("15.4")
def loop_exits(ctx):
    for k in LOOPS:
        for n in ctx.nodes(k):
            exits = []

            def scan(x, depth):
                for c in x.children():
                    if c.kind == "Break" and depth == 0:
                        exits.append(c)
                    elif c.kind == "Goto":
                        l = n.func.labels.get(c.name)
                        p = l
                        while p is not None and p is not n:
                            p = p.up
                        if l is not None and p is None:
                            exits.append(c)
                    if c.kind in STMTS:
                        scan(c, depth + (c.kind in LOOPS or c.kind == "Switch"))
            scan(n, 0)
            if len(exits) > 1:
                ctx.report("15.4", exits[1], "döngü %d ayrı break/goto ile sonlandırılıyor (döngü satırı %d)" % (
                    len(exits), n.tok.line),
                    "the loop is left by %d break/goto statements (loop at line %d)" % (len(exits), n.tok.line))


@check("15.5")
def single_exit(ctx):
    for fn in ctx.funcs:
        last = fn.body.items[-1] if fn.body.items else None
        while last is not None and last.kind == "Label":
            last = last.body
        for r in fn.returns:
            if r is not last:
                ctx.report("15.5", r, "'%s' fonksiyonunun sonunda olmayan return" % fn.sym.name,
                           "return that is not at the end of '%s'" % fn.sym.name)


@check("15.6", "15.7")
def bodies(ctx):
    def need(b, what):
        if b is not None and b.kind != "Compound":
            ctx.report("15.6", b, "%s gövdesi süslü parantez içinde değil" % what,
                       "the body of %s is not a compound statement" % what)
    for k, name in (("For", "for"), ("While", "while"), ("Do", "do-while"), ("Switch", "switch")):
        for n in ctx.nodes(k):
            need(n.body, name)
    for n in ctx.nodes("If"):
        need(n.t, "if")
        if n.f is not None and n.f.kind != "If":
            need(n.f, "else")
        is_elseif = n.up.kind == "If" and n.up.f is n
        if is_elseif:
            if n.f is None:
                ctx.report("15.7", n, "if ... else if zinciri else ile bitmiyor",
                           "if ... else if chain without a final else")
            elif n.f.kind == "Compound" and not n.f.items and not comment_in(n.f):
                ctx.report("15.7", n.els, "son else boş; yorum ya da deyim içermeli",
                           "the final else is empty; it needs a comment or a statement")


def comment_in(block):
    a, b = block.tok, block.end
    return any((c.line, c.col) >= (a.line, a.col) and c.line <= b.line for c in a.file.comments)


def flatten(body):
    """Top-level items of a switch body as (labels, statement or None)."""
    out = []
    for x in body.items:
        labels = []
        while x is not None and x.kind in ("Case", "Default"):
            labels.append(x)
            x = x.body
        out.append((labels, x))
    return out


@check("16.1", "16.2", "16.3", "16.4", "16.5", "16.6")
def switches(ctx):
    for s in ctx.nodes("Switch"):
        labels = s.cases + ([s.default] if s.default is not None else [])
        body = s.body
        if s.default is None:
            ctx.report("16.4", s, "switch içinde default etiketi yok", "the switch has no default label")
        nested = []
        if body.kind == "Compound":
            for l in labels:
                p = l.up
                while p.kind in ("Case", "Default"):
                    p = p.up
                if p is not body:
                    nested.append(l)
                    ctx.report("16.2", l, "case/default etiketi switch gövdesinin dış bloğunda değil",
                               "the label is not in the outermost block of the switch body")
        if body.kind != "Compound":
            ctx.report("16.1", s, "switch gövdesi süslü parantez içinde değil", "the switch body is not compound")
            continue
        items = flatten(body)
        clauses = []                    # [labels, statements]
        bad = None
        for labs, st in items:
            if labs:
                clauses.append([labs, []])
            elif not clauses:
                bad = bad or st
            if st is not None and clauses:
                clauses[-1][1].append(st)
                if st.kind == "Decl":
                    bad = bad or st
        if bad is not None:
            ctx.report("16.1", bad, "switch gövdesinde etiketten önce deyim ya da blok dışında bildirim var",
                       "statement before the first label or declaration outside a block in the switch body")
        if nested:
            continue
        for labs, sts in clauses:
            last = sts[-1] if sts else None
            if last is not None and last.kind == "Compound":
                last = last.items[-1] if last.items else None
            if last is None or last.kind != "Break":
                ctx.report("16.3", labs[0], "switch dalı koşulsuz break ile bitmiyor",
                           "the switch-clause does not end with an unconditional break")
            if s.default in labs:
                inner = sts
                if len(sts) == 1 and sts[0].kind == "Compound":
                    inner = sts[0].items
                real = [x for x in inner if x.kind not in ("Break", "Null")]
                if not real and sts:
                    end = sts[-1].__dict__.get("end") or sts[-1].tok
                    if not any(c.line >= s.default.tok.line and c.line <= end.line
                               for c in s.tok.file.comments):
                        ctx.report("16.4", s.default, "default dalında deyim ya da açıklama yok",
                                   "the default clause has neither a statement nor a comment")
        order = []
        for labs, _ in items:
            order += labs
        if s.default is not None and order and s.default not in (order[0], order[-1]):
            ctx.report("16.5", s.default, "default ilk ya da son etiket değil", "default is neither first nor last")
        if len(clauses) < 2:
            ctx.report("16.6", s, "switch ikiden az dal içeriyor (%d)" % len(clauses),
                       "the switch has fewer than two clauses (%d)" % len(clauses))


@function_check("14.3", "2.1", "17.4")
def flow_rules(ctx, fn):
    fl = ctx.flow(fn)
    cfg = fl.cfg
    for d in cfg.decisions:
        if d.true is None:
            continue
        reach = [n for n in cfg.nodes if n.root is d and n.feasible]
        if not reach:
            continue
        t = any(feasible_edge(fl, e) for e in d.true)
        f = any(feasible_edge(fl, e) for e in d.false)
        if t and f:
            continue
        const = d.expr.cv is not None
        if const and t and d.stmt.kind in ("While", "For", "Do"):
            continue                                    # deliberate endless loop
        if const and not t and d.stmt.kind == "Do":
            continue                                    # do { } while (0)
        ctx.report("14.3", d.expr, "denetim ifadesi her zaman %s" % ("doğru" if t else "yanlış"),
                   "the controlling expression is always %s" % ("true" if t else "false"))
    for n in cfg.nodes:
        if n.kind == "switch" and n.feasible and n.ast.c.cv is not None:
            ctx.report("14.3", n.ast.c, "switch ifadesi sabit", "the switch expression is constant")
    for ev in fl.events:
        if ev[0] == "ternary" and ev[2] != ev[3]:
            ctx.report("14.3", ev[1].c, "?: koşulu her zaman %s" % ("doğru" if ev[2] else "yanlış"),
                       "the condition of ?: is always %s" % ("true" if ev[2] else "false"))
    for n in cfg.nodes:
        if n.kind in ("stmt", "expr", "cond", "switch") and not n.feasible and not (
                n.kind == "stmt" and n.ast.kind == "Null") and first_dead(fl, n):
            a = n.root.stmt if n.kind == "cond" else n.ast
            ctx.report("2.1", a if a.kind != "ExprStmt" else a.first, "erişilemeyen kod", "unreachable code")
    ret = fn.ftype.to
    if ret.k != "void":
        if cfg.falloff.feasible:
            ctx.report("17.4", fn, "'%s' bazı yollarda return olmadan bitiyor" % fn.sym.name,
                       "some paths leave '%s' without a return statement" % fn.sym.name)
        for r in fn.returns:
            if r.e is None:
                ctx.report("17.4", r, "'%s' değer döndürmeden dönüyor" % fn.sym.name,
                           "'%s' returns without a value" % fn.sym.name)


def feasible_edge(fl, edge):
    n, label = edge
    for j, (_, l) in enumerate(n.succ):
        if l is label and fl.edge.get((n.id, j)) is not None:
            return True
    return False


def first_dead(fl, n):
    """Only the entry of a dead region is reported."""
    if n.kind == "cond" and any(m.root is n.root and (m.feasible or m.id < n.id)
                                for m in fl.cfg.nodes if m.kind == "cond" and m is not n):
        return False
    seen, todo = set(), [p for p, _ in n.pred]
    while todo:
        p = todo.pop()
        if p.id in seen or p.feasible or p.id > n.id:
            continue
        seen.add(p.id)
        if p.kind in ("join", "falloff"):
            todo += [q for q, _ in p.pred]
        else:
            return False
    return True


@check("17.7", "17.8")
def calls_and_params(ctx):
    for s in ctx.nodes("ExprStmt"):
        parts = [s.e]
        while parts:
            e = parts.pop()
            if e.kind == "Binary" and e.op == ",":
                parts += [e.r, e.l]
            elif e.kind == "Call" and e.type.k not in ("void", "unknown") and not (
                    e.fn.kind == "Id" and e.fn.sym is None):
                nm = e.fn.name if e.fn.kind in ("Id", "Member") else "?"
                ctx.report("17.7", e, "'%s' dönüş değeri kullanılmıyor; bilinçliyse (void) yazın" % nm,
                           "the value returned by '%s' is not used; cast to (void) if intended" % nm)
    for k in ("Assign", "IncDec"):
        for n in ctx.nodes(k):
            l = n.l if k == "Assign" else n.e
            while l.kind == "Member" and not l.arrow or (l.kind == "Index" and l.l.type.k == "array"):
                l = l.e if l.kind == "Member" else l.l
            if l.kind == "Id" and l.sym is not None and l.sym.kind == "param":
                ctx.report("17.8", n, "'%s' parametresi değiştiriliyor" % l.name,
                           "parameter '%s' is modified" % l.name)


@function_check("2.2")
def dead_stores(ctx, fn):
    """Backward liveness of locals: assignments whose value is never read."""
    fl = ctx.flow(fn)
    nodes = fl.cfg.nodes
    track = set()
    for n in fn.walk():
        if n.kind == "Assign" and n.l.kind == "Id" and n.l.sym is not None:
            s = n.l.sym
            if s.kind in ("var", "param") and s.linkage == "none" and s.storage != "static" and not s.addr \
                    and s.type.is_scalar and "volatile" not in s.type.q:
                track.add(s)
    if not track:
        return
    live = {n.id: frozenset() for n in nodes}

    def exprs(n):
        a = n.ast
        if n.kind == "cond" or n.kind == "expr":
            return [a]
        if n.kind == "switch":
            return [a.c]
        if n.kind == "var":
            return list(a.dims or []) + ([a.init] if a.init is not None else [])
        if n.kind == "stmt" and a.__dict__.get("e") is not None:
            return [a.e]
        return []
    ex = {n.id: exprs(n) for n in nodes}

    def back(n, out, emit):
        cur = set(out)
        for e in ex[n.id]:
            top = e
            if top.kind == "Assign" and top.op == "=" and top.l.kind == "Id" and top.l.sym in track:
                s = top.l.sym
                if emit and s not in cur and n.feasible:
                    emit(top, s)
                cur.discard(s)
                e = top.r
            elif top.kind == "Assign" and top.l.kind == "Id" and top.l.sym in track and n.kind == "stmt":
                if emit and top.l.sym not in cur and n.feasible:
                    emit(top, top.l.sym)
            cur |= {x.sym for x in e.walk() if x.kind == "Id" and x.sym in track}
        return frozenset(cur)
    changed = True
    while changed:
        changed = False
        for n in reversed(nodes):
            out = frozenset().union(*[live[s.id] for s, _ in n.succ]) if n.succ else frozenset()
            new = back(n, out, None)
            if new != live[n.id]:
                live[n.id] = new
                changed = True
    for n in nodes:
        out = frozenset().union(*[live[s.id] for s, _ in n.succ]) if n.succ else frozenset()
        back(n, out, lambda a, s: ctx.report(
            "2.2", a, "'%s' değişkenine atanan değer hiç okunmuyor" % s.name,
            "the value assigned to '%s' is never read" % s.name))


