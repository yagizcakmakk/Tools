"""<stdarg.h> and const-correctness of pointers."""

from . import check, function_check
from ..typesys import decay

VA = {"__mc_va_start": "va_start", "__mc_va_end": "va_end", "__mc_va_copy": "va_copy"}


@check("17.1")
def stdarg(ctx):
    def rep(tok, what):
        ctx.report("17.1", tok, "<stdarg.h> özelliği kullanılmış: %s" % what, "<stdarg.h> feature used: %s" % what,
                   force=True)
    for n in ctx.nodes("Call"):
        if n.fn.kind == "Id" and n.fn.name in VA:
            rep(n.tok, VA[n.fn.name])
    for n in ctx.nodes("VaArg"):
        rep(n.tok, "va_arg")
    for s in ctx.ps.symbols:
        if s.kind == "typedef" and s.name == "va_list":
            for tok, _ in s.uses:
                rep(tok, "va_list")


@function_check("8.13")
def const_pointers(ctx, fn):
    """Pointers that are never used to modify what they point to."""
    cand = {}
    if fn.sym.name != "main":
        for p in fn.params:
            cand[p] = p.tok
    for v in ctx.nodes("Var"):
        if v.func is fn and v.sym.linkage == "none" and v.sym.kind == "var":
            cand[v.sym] = v.tok
    for s, tok in cand.items():
        t = s.type
        if t.k != "ptr" or t.to.k in ("func", "unknown") or "const" in t.to.q or s.addr or not s.uses:
            continue
        if t.to.k in ("struct", "union") and t.to.tag.label in ("__mc_FILE", "FILE"):
            continue
        if all(read_only(n) for n, _ in s.uses) and (s.kind == "param" or sources_const(s, fn)):
            ctx.report("8.13", tok, "'%s' yalnızca okuma için kullanılıyor; 'const' nitelikli tipi gösterebilir" % s.name,
                       "'%s' is only used for reading; it could point to a const-qualified type" % s.name)


def sources_const(s, fn):
    """A local pointer is reported only when it really receives a value."""
    return any(n.kind == "Var" and n.sym is s and n.init is not None
               or n.kind == "Assign" and n.l.kind == "Id" and n.l.sym is s for n in fn.walk())


def read_only(n):
    """Is this use of a pointer compatible with pointing to const?"""
    u, c = n.up, n
    while True:
        k = u.kind
        if k == "SizeofE":
            return True
        if k == "Index" and c is u.r:
            return True
        if (k == "Unary" and u.op == "*") or (k == "Index" and c is u.l) or (k == "Member" and u.arrow):
            return reads_value(u)
        if k == "Unary":
            return u.op == "!"
        if k == "Binary":
            if u.op in ("+", "-") and decay(u.type).k == "ptr":
                u, c = u.up, u
                continue
            if u.op == ",":
                if c is u.l:
                    return True
                u, c = u.up, u
                continue
            return True
        if k == "Cast":
            if u.type.k == "void":
                return True
            if u.type.k == "ptr" and "const" in u.type.to.q:
                return True
            return False
        if k == "IncDec":
            return u.up.kind in ("ExprStmt", "For") or (u.up.kind == "Unary" and u.up.op == "*" and reads_value(u.up))
        if k == "Assign":
            if c is u.l:
                return u.up.kind in ("ExprStmt", "For")
            t = u.l.type
            return t.k == "ptr" and "const" in t.to.q and u.op == "="
        if k == "Var":
            return u.vtype.k == "ptr" and "const" in u.vtype.to.q
        if k == "Call":
            if c is u.fn:
                return True
            ft = u.__dict__.get("ftype")
            i = [x is c for x in u.args].index(True)
            if ft is None or not ft.params or i >= len(ft.params):
                return False
            p = ft.params[i].type
            return p.k == "ptr" and "const" in p.to.q
        if k == "Cond":
            if c is u.c:
                return True
            u, c = u.up, u
            continue
        if k in ("If", "While", "Do", "For", "ExprStmt"):
            return True
        return False


def reads_value(n):
    """n designates (part of) the pointed-to object."""
    while True:
        u = n.up
        if n.type.k == "array":
            if u.kind == "Index" and n is u.l:
                n = u
                continue
            if u.kind == "Call" and n in u.args:
                ft = u.__dict__.get("ftype")
                i = [x is n for x in u.args].index(True)
                if ft is not None and ft.params and i < len(ft.params):
                    p = ft.params[i].type
                    return p.k == "ptr" and "const" in p.to.q
            return u.kind == "SizeofE"
        if u.kind == "Member" and not u.arrow:
            n = u
            continue
        if u.kind == "Assign":
            return n is u.r
        if u.kind == "IncDec":
            return False
        if u.kind == "Unary" and u.op == "&":
            return False
        return True
