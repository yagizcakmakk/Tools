"""Rules on identifiers, declarations, types and initialisers."""

import re

from . import check
from .macros import RESERVED, reserved
from ..typesys import show

SIG = 63            # significant characters of an internal identifier in C99


def user_symbols(ctx):
    return [s for s in ctx.ps.symbols if s.tok.file.reported]


@check("5.2", "5.4", "5.5")
def distinct(ctx):
    for sc in ctx.ps.scopes:
        for names in (sc.names, sc.tags):
            seen = {}
            for name, s in names.items():
                if len(name) < SIG:
                    continue
                o = seen.setdefault(name[:SIG], s)
                if o is not s and not (getattr(o, "linkage", "") == getattr(s, "linkage", "") == "external"):
                    ctx.report("5.2", s.tok, "'%s' ile '%s' ilk %d karakterde aynı" % (name, o.name, SIG),
                               "'%s' and '%s' are equal in the first %d characters" % (name, o.name, SIG))
    seen, names = {}, {}
    for m in ctx.pp.all_macros:
        names.setdefault(m.name[:SIG], m)
        for n in [m.name] + list(m.params or ()):
            if len(n) >= SIG:
                o = seen.setdefault(n[:SIG], n)
                if o != n:
                    ctx.report("5.4", m.tok, "makro isimleri '%s' ve '%s' ilk %d karakterde aynı" % (n, o, SIG),
                               "macro identifiers '%s' and '%s' are equal in the first %d characters" % (n, o, SIG))
    done = set()

    def clash(name, tok):
        m = names.get(name[:SIG])
        if m is not None and (m.tok.file.reported or tok.file.reported) and name not in done \
                and not (m.tok.file.system and tok.file.system):
            done.add(name)
            at = tok if tok.file.reported else m.tok
            ctx.report("5.5", at, "'%s' aynı zamanda bir makro ismi (%s:%d)" % (name, m.tok.file.rel, m.tok.line),
                       "'%s' is also the name of a macro (%s:%d)" % (name, m.tok.file.rel, m.tok.line))
    for s in ctx.ps.symbols:
        clash(s.name, s.tok)
    for t in ctx.ps.tags:
        if t.name:
            clash(t.name, t.tok)
        for f in t.fields:
            if f.name:
                clash(f.name, f.tok)


@check("5.3")
def hiding(ctx):
    order = {id(s): i for i, s in enumerate(ctx.ps.symbols)}
    for s in user_symbols(ctx):
        sc = s.scope
        if sc is None or sc.kind in ("file", "proto") or s.linkage != "none":
            continue
        o = sc.parent.find(s.name)
        if o is not None and order.get(id(o), -1) < order[id(s)] and o is not s:
            ctx.report("5.3", s.tok, "'%s' dış kapsamdaki aynı isimli bildirimi gizliyor (%s:%d)" % (
                s.name, o.tok.file.rel, o.tok.line),
                "'%s' hides the declaration in an outer scope (%s:%d)" % (
                s.name, o.tok.file.rel, o.tok.line))
    for t in ctx.ps.tags:
        if t.name and t.scope.parent:
            o = t.scope.parent.find_tag(t.name)
            if o is not None and o is not t:
                ctx.report("5.3", t.tok, "'%s' etiketi dış kapsamdaki etiketi gizliyor" % t.name,
                           "tag '%s' hides a tag of an outer scope" % t.name)


@check("6.1", "6.2")
def bitfields(ctx):
    for t in ctx.ps.tags:
        for f in t.fields:
            if f.bits is None:
                continue
            k, a = f.type.k, f.type.alias
            allowed = a is not None and a.name in ctx.cfg.bitfield_types
            bad = k == "enum" or k == "char" or f.plain
            if bad and not allowed and ctx.ess.of_type(f.type) != ("bool", 8, None):
                ctx.report("6.1", f.tok, "bit alanı '%s' için uygunsuz tip: %s" % (f.name or "", f.type),
                           "inappropriate type for bit-field '%s': %s" % (f.name or "", f.type))
            if f.bits == 1 and f.name and k != "bool" and ctx.pf.signed(k) and k != "enum":
                ctx.report("6.2", f.tok, "tek bitlik '%s' alanı işaretli tipte" % f.name,
                           "single-bit field '%s' has a signed type" % f.name)


def written_types(ctx):
    """(type, tok, name) for everything declared with its own declarator."""
    for s in ctx.ps.symbols:
        if s.kind in ("var", "func", "typedef"):
            for d in s.decls:
                yield d.type, d.tok, s.name
    for t in ctx.ps.tags:
        for f in t.fields:
            yield f.type, f.tok, f.name
    for ty, tok in ctx.ps.exprs_types:
        yield ty, tok, None


def func_parts(t, top=True):
    """Function types spelled in t (typedef names are not entered)."""
    while t is not None and not t.alias:
        if t.k == "func":
            yield t
            for p in t.params or ():
                for x in func_parts(p.decl_type):
                    yield x
        t = t.to


@check("8.2")
def prototypes(ctx):
    for ty, tok, name in written_types(ctx):
        what = name or show(ty)
        for f in func_parts(ty):
            if not f.proto:
                ctx.report("8.2", tok, "'%s' prototip biçiminde değil%s" % (
                    what, "; parametre yoksa (void) yazılmalı" if not f.params else ""),
                    "'%s' is not in prototype form%s" % (what, "; write (void) when there are no parameters"
                                                         if not f.params else ""))
            elif any(p.name is None for p in f.params):
                ctx.report("8.2", tok, "'%s' için isimsiz parametre var" % what,
                           "'%s' has an unnamed parameter" % what)


def decl_mismatch(a, b):
    """Reason why two declarations of one entity differ (Rule 8.3), or None."""
    x, y = a.type, b.type
    if x.k == "func" and y.k == "func":
        if show(x.to, "", False) != show(y.to, "", False):
            return "dönüş tipi", "return type"
        for p, q in zip(x.params or (), y.params or ()):
            if p.name != q.name:
                if p.name and q.name:
                    return ("parametre ismi '%s' / '%s'" % (p.name, q.name),
                            "parameter name '%s' / '%s'" % (p.name, q.name))
            if show(p.type, "", False) != show(q.type, "", False):
                return ("parametre tipi '%s' / '%s'" % (p.type, q.type),
                        "parameter type '%s' / '%s'" % (p.type, q.type))
    elif x.k != "array" and show(x, "", False) != show(y, "", False):
        return "tip '%s' / '%s'" % (x, y), "type '%s' / '%s'" % (x, y)
    return None


@check("8.3", "8.4", "8.8", "8.10", "8.11")
def linkage(ctx):
    for s in ctx.ps.symbols:
        if s.kind not in ("var", "func") or s.linkage == "none":
            continue
        first = s.decls[0] if s.decls else None
        for d in s.decls[1:]:
            r = decl_mismatch(first, d)
            if r:
                ctx.report("8.3", d.tok, "'%s' bildirimleri farklı: %s" % (s.name, r[0]),
                           "declarations of '%s' differ: %s" % (s.name, r[1]))
        if s.linkage == "external":
            for i, d in enumerate(s.decls):
                if d.is_def and s.name != "main":
                    if i == 0:
                        ctx.report("8.4", d.tok, "'%s' tanımından önce görünür bir bildirim yok "
                                   "(başlık dosyasında bildirin ya da static yapın)" % s.name,
                                   "no declaration of '%s' is visible at its definition "
                                   "(declare it in a header or make it static)" % s.name)
                    break
        elif s.linkage == "internal":
            for d in s.decls:
                if d.storage != "static" and not d.block:
                    ctx.report("8.8", d.tok, "dahili bağlantılı '%s' bildiriminde 'static' yok" % s.name,
                               "'static' is missing on the declaration of '%s' (internal linkage)" % s.name)
        if s.kind == "func" and s.inline and s.linkage == "external":
            for d in s.decls:
                if d.inline:
                    ctx.report("8.10", d.tok, "inline '%s' fonksiyonu static değil" % s.name,
                               "inline function '%s' is not static" % s.name)
        if s.linkage == "external":
            for d in s.decls:
                if d.type.k == "array" and d.type.n is None and d.storage == "extern":
                    ctx.report("8.11", d.tok, "harici dizi '%s' boyutsuz bildirilmiş" % s.name,
                               "external array '%s' is declared without a size" % s.name)


@check("8.12")
def enums(ctx):
    for t in ctx.ps.tags:
        for e in t.enumerators:
            if not e.implicit_value:
                continue
            o = [x for x in t.enumerators if x is not e and x.value == e.value]
            if o:
                ctx.report("8.12", e.tok, "örtük değerli '%s' (%d), '%s' ile aynı değerde" % (
                    e.name, e.value, o[0].name),
                    "implicit value of '%s' (%d) equals that of '%s'" % (e.name, e.value, o[0].name))


@check("9.2", "9.3", "9.4", "9.5")
def initialisers(ctx):
    for il in ctx.nodes("InitList"):
        info = il.__dict__.get("info")
        t = il.type
        if info is None or t is None or t.k not in ("array", "struct", "union"):
            continue
        if info["elided"]:
            ctx.report("9.2", info["elided"][0], "alt nesnenin ilk değerleri süslü parantez içinde değil",
                       "the initialiser of a sub-object is not enclosed in braces")
        idx = [e[0] for e in info["elems"]]
        seen = set()
        for i, _, tok in info["elems"]:
            if i in seen:
                ctx.report("9.4", tok, "aynı eleman birden fazla kez ilklendirilmiş",
                           "the same element is initialised more than once")
            seen.add(i)
        if t.k == "array" and isinstance(t.n, int) and not info["str"] and not info["zero"] \
                and not info["elided"]:
            designated_only = info["elems"] and all(e[1] for e in info["elems"])
            if len(set(idx)) < t.n and not designated_only:
                ctx.report("9.3", il, "dizi kısmen ilklendirilmiş: %d / %d eleman" % (len(set(idx)), t.n),
                           "array is partially initialised: %d of %d elements" % (len(set(idx)), t.n))
        if any(e[1] for e in info["elems"]) and il.up is not None and (
                (il.up.kind == "Var" and il.up.__dict__.get("deduced"))):
            ctx.report("9.5", il.up, "'%s' dizisinin boyutu açıkça belirtilmemiş" % il.up.sym.name,
                       "the size of array '%s' is not specified explicitly" % il.up.sym.name)
    for v in ctx.nodes("Var"):
        t = v.vtype
        if v.init is not None and v.init.kind not in ("InitList", "Str") and t.k == "array":
            ctx.report("9.2", v, "dizi süslü parantezle ilklendirilmemiş", "array initialiser without braces")


@check("D4.6")
def basic_types(ctx):
    for tok, k, sp, member, words in ctx.ps.basics:
        if k in ("void", "bool", "char") or k[0] == "c" and k.endswith(("float", "double")) and k[1] in "fdl":
            continue
        if sp["storage"] == "typedef" or sp.get("bits"):
            continue
        d = sp.get("decl")
        if d is not None and d.decls and d.decls[0].sym.name == "main":
            continue
        if any(fn.sym.name == "main" and fn.start.file is tok.file
               and (fn.start.line, fn.start.col) <= (tok.line, tok.col)
               <= (fn.body.tok.line, fn.body.tok.col) for fn in ctx.funcs):
            continue
        ctx.report("D4.6", tok, "temel tip '%s' yerine boyutu belirten typedef kullanın (ör. int32_t)" % " ".join(words),
                   "use a sized typedef (e.g. int32_t) instead of the basic type '%s'" % " ".join(words))


AMBIG = [("rn", "m"), ("_", ""), ("O", "0"), ("o", "0"), ("I", "1"), ("l", "1"), ("i", "1"), ("L", "1"),
         ("S", "5"), ("s", "5"), ("Z", "2"), ("z", "2"), ("n", "h"), ("B", "8")]


def normal(name):
    for a, b in AMBIG:
        name = name.replace(a, b)
    return name.lower()


@check("D4.5")
def ambiguous(ctx):
    def scan(items):
        seen = {}
        for name, tok, sc in items:
            for oname, otok, osc in seen.setdefault(normal(name), []):
                if oname != name and (osc is None or sc is None or visible(osc, sc)):
                    at = tok if tok.file.reported else otok
                    ctx.report("D4.5", at, "'%s' ile '%s' (satır %d) kolayca karışabilir" % (name, oname, otok.line),
                               "'%s' and '%s' (line %d) are easily confused" % (name, oname, otok.line))
                    break
            seen[normal(name)].append((name, tok, sc))

    def visible(a, b):
        for x, y in ((a, b), (b, a)):
            while y is not None:
                if x is y:
                    return True
                y = y.parent
        return False
    scan([(s.name, s.tok, s.scope) for s in user_symbols(ctx) if s.scope is not None and s.scope.kind != "proto"])
    scan([(t.name, t.tok, t.scope) for t in ctx.ps.tags if t.name and t.tok.file.reported])
    for t in ctx.ps.tags:
        scan([(f.name, f.tok, None) for f in t.fields if f.name and t.tok.file.reported])


@check("D4.8")
def hidden(ctx):
    used = set()
    pointed = {}

    def visit(t, tok):
        p = False
        while t is not None:
            if t.k == "func":
                for q in t.params or ():
                    visit(q.type, q.tok)
            if t.is_record:
                if p:
                    pointed.setdefault(id(t.tag), (t.tag, tok))
                else:
                    used.add(id(t.tag))
                return
            p = p or t.k == "ptr"
            t = t.to
    for s in ctx.ps.symbols:
        if s.kind in ("var", "param", "func") and not s.tok.file.system:
            visit(s.type, s.tok)
    for t in ctx.ps.tags:
        for f in t.fields:
            visit(f.type, f.tok)
    for n in ctx.nodes("Member"):
        b = n.e.type
        for x in (b, b.to if b.k in ("ptr", "array") else None):
            if x is not None and x.is_record:
                used.add(id(x.tag))
    for k in ("SizeofT", "SizeofE", "Cast", "CompoundLit", "Unary", "Index"):
        for n in ctx.nodes(k):
            t = n.of if k == "SizeofT" else (n.e.type if k == "SizeofE" else n.type)
            while t is not None and t.k == "array":
                t = t.to
            if t is not None and t.is_record:
                used.add(id(t.tag))
    for ident, (tag, tok) in pointed.items():
        if ident not in used and tag.complete and tag.tok.file is not ctx.pp.main and tag.tok.file.reported:
            ctx.report("D4.8", tag.tok, "'%s' içeriği '%s' içinde hiç kullanılmıyor; tanım gizlenebilir" % (
                tag.label, ctx.pp.main.rel),
                "'%s' is never dereferenced in '%s'; its definition could be hidden" % (
                tag.label, ctx.pp.main.rel))


def nesting(t):
    best = n = 0
    while t is not None:
        if t.k == "ptr":
            n += 1
            best = max(best, n)
        elif t.k != "array":
            n = 0
        t = t.to
    return best


@check("18.5")
def pointer_nesting(ctx):
    def rep(tok, t, name):
        if nesting(t) > 2:
            ctx.report("18.5", tok, "'%s' %d düzey gösterici içeriyor" % (name or show(t), nesting(t)),
                       "'%s' has %d levels of pointer nesting" % (name or show(t), nesting(t)))
    for ty, tok, name in written_types(ctx):
        rep(tok, ty, name)
        for f in func_parts(ty):
            for p in f.params or ():
                rep(p.tok, p.type, p.name)


@check("18.7", "19.2")
def records(ctx):
    for t in ctx.ps.tags:
        if t.kind == "struct" and t.fields and t.fields[-1].type.k == "array" and t.fields[-1].type.n is None:
            f = t.fields[-1]
            ctx.report("18.7", f.tok, "esnek dizi üyesi '%s'" % f.name, "flexible array member '%s'" % f.name)
        if t.kind == "union" and t.complete:
            ctx.report("19.2", t.tok, "union '%s' bildirilmiş" % t.label, "union '%s' declared" % t.label)


FUNC_NAMES = {n for n in RESERVED if re.match(r"[a-z]", n) and not n.endswith("_t")
              and n not in ("bool", "true", "false", "complex", "alignas", "alignof", "noreturn", "and", "or",
                            "not", "xor", "bitand", "bitor", "compl", "tm", "lconv")}


@check("21.2")
def reserved_names(ctx):
    def rep(name, tok):
        ctx.report("21.2", tok, "ayrılmış isim '%s' bildirilmiş" % name, "the reserved name '%s' is declared" % name)
    for s in user_symbols(ctx):
        n = s.name
        file_scope = s.scope is ctx.ps.file_scope or s.linkage != "none"
        if re.match(r"_[_A-Z]", n) or (file_scope and reserved(n) and (n[0] == "_" or n in FUNC_NAMES)):
            for d in s.decls or [s]:
                if d.tok.file.reported:
                    rep(n, d.tok)
                    break
    for s in ctx.ps.symbols:
        if s.tok.file.system and s.kind == "func":
            for d in s.decls:
                if d.tok.file.reported:
                    rep(s.name, d.tok)
    for t in ctx.ps.tags:
        if t.name and t.tok.file.reported and t.name[0] == "_":
            rep(t.name, t.tok)


@check("2.6", "2.7")
def unused_locals(ctx):
    for fn in ctx.funcs:
        targets = {g.name for g in fn.gotos}
        for name, l in fn.labels.items():
            if name not in targets:
                ctx.report("2.6", l, "'%s' etiketi kullanılmıyor" % name, "label '%s' is not used" % name)
        for p in fn.params:
            if not p.uses:
                ctx.report("2.7", p.tok, "'%s' parametresi kullanılmıyor" % p.name,
                           "parameter '%s' is not used" % p.name)


@check("17.6")
def static_params(ctx):
    for tok in ctx.ps.fields_static:
        ctx.report("17.6", tok, "dizi parametresinde [static] kullanılmış", "static between the [] of a parameter")
