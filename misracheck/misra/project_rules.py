"""Rules with system scope: they need the facts of every translation unit."""

from .rules.declarations import decl_mismatch
from .rules.macros import unprotected

EXT_SIG = 31        # significant characters of an external identifier in C99


def loc(t):
    return t.file.path, t.line, t.col


class Facts(object):
    """What is remembered about one translation unit once its AST is dropped."""

    def __init__(self, ctx):
        self.main = ctx.pp.main
        self.idents = []            # (name, kind, tok, linkage, tag name of a typedef)
        self.linked = []            # dicts of objects/functions with linkage
        self.typedefs, self.tags, self.macros = [], [], []
        self.calls = {}             # function key -> set of callee keys
        self.dirty = {}             # function key -> has persistent side effects itself
        self.pending = ctx.pending
        for s in ctx.ps.symbols:
            user = not s.tok.file.system
            if not user:
                continue
            self.idents.append((s.name, s.kind, s.tok, s.linkage, getattr(s, "tag_name", None)))
            if s.kind == "typedef":
                self.typedefs.append((s.name, s.tok, bool(s.uses)))
            if s.linkage != "none" and s.kind in ("var", "func"):
                self.linked.append({
                    "name": s.name, "kind": s.kind, "linkage": s.linkage,
                    "decls": [(d, d.tok) for d in s.decls],
                    "funcs": {f.name if f is not None else None for _, f in s.uses},
                    "used": bool(s.uses), "asm": any(True for _ in ctx.nodes("Asm"))})
        for t in ctx.ps.tags:
            if t.name and not t.tok.file.system:
                self.tags.append((t.name, t.tok, t.used, t.complete, t.typedefs[:]))
                if t.complete:
                    self.idents.append((t.name, "tag", t.tok, "none", None))
        for m in ctx.pp.all_macros:
            if not m.system:
                used = m.used or m.name in ctx.pp.tested or m.name in ctx.pp.used_names
                self.macros.append((m, used))
        for fn in ctx.funcs:
            k = ctx.key(fn.sym)
            self.calls[k] = (fn.sym.name, fn.tok, set(ctx.callees(fn)))
            self.dirty[k] = ctx.direct_effects(fn)


def finish(project, facts):
    R = project.report
    sel = project.selected
    if sel & {"5.1", "5.6", "5.7", "5.8", "5.9"}:
        identifiers(R, facts)
    if sel & {"8.3", "8.5", "8.6", "8.7", "8.9"}:
        linkage(R, facts)
    if sel & {"2.3", "2.4", "2.5", "20.7"}:
        unused(R, facts)
    if "17.2" in sel:
        recursion(R, facts)
    if sel & {"13.1", "13.5"}:
        effects(R, facts)


def at(t):
    return "%s:%d" % (t.file.rel, t.line)


def identifiers(R, facts):
    names, ext = {}, {}
    for f in facts:
        for name, kind, tok, link, tag in f.idents:
            names.setdefault(name, {})[loc(tok)] = (kind, tok, link, tag)
            if link == "external":
                ext.setdefault(name[:EXT_SIG], {}).setdefault(name, tok)
    for group in ext.values():
        ks = sorted(group)
        for k in ks[1:]:
            R("5.1", group[k], "harici isimler '%s' ve '%s' ilk %d karakterde aynı" % (k, ks[0], EXT_SIG),
              "external identifiers '%s' and '%s' are equal in the first %d characters" % (k, ks[0], EXT_SIG))
    for name, places in names.items():
        if len(places) < 2:
            continue
        items = [places[k] for k in sorted(places)]
        tds = [x for x in items if x[0] == "typedef"]
        tags = [x for x in items if x[0] == "tag"]
        if tds:
            o = [x for x in items if x is not tds[0] and not (x[0] == "tag" and tds[0][3] == name)]
            if o:
                R("5.6", o[-1][1], "typedef ismi '%s' başka yerde de kullanılmış (%s)" % (name, at(tds[0][1])),
                  "typedef name '%s' is reused (%s)" % (name, at(tds[0][1])))
        if tags:
            o = [x for x in items if x is not tags[0] and not (x[0] == "typedef" and x[3] == name)]
            if o:
                R("5.7", o[-1][1], "etiket ismi '%s' başka yerde de kullanılmış (%s)" % (name, at(tags[0][1])),
                  "tag name '%s' is reused (%s)" % (name, at(tags[0][1])))
        others = [x for x in items if x[0] != "tag"]
        e = [x for x in others if x[2] == "external"]
        i = [x for x in others if x[2] == "internal"]
        n = [x for x in others if x[2] == "none"]
        if e and (i or n):
            for x in i + n:
                R("5.8", x[1], "'%s' harici bağlantılı bir isimle aynı (%s)" % (name, at(e[0][1])),
                  "'%s' reuses the name of an identifier with external linkage (%s)" % (name, at(e[0][1])))
        elif i:
            files = {}
            for x in i:
                files.setdefault(x[1].file.path, x)
            rest = [files[k] for k in sorted(files)][1:] + n
            for x in rest:
                R("5.9", x[1], "'%s' dahili bağlantılı bir isimle aynı (%s)" % (name, at(i[0][1])),
                  "'%s' reuses the name of an identifier with internal linkage (%s)" % (name, at(i[0][1])))


def linkage(R, facts):
    single = len(facts) == 1
    ents = {}
    for f in facts:
        for e in f.linked:
            if e["linkage"] == "external":
                ents.setdefault(e["name"], []).append((f, e))
            elif e["kind"] == "var" and e["used"] and len(e["funcs"]) == 1 and None not in e["funcs"]:
                d = [t for x, t in e["decls"] if x.is_def and not x.block]
                if d:
                    R("8.9", d[0], "'%s' yalnızca '%s' içinde kullanılıyor; orada tanımlanabilir" % (
                        e["name"], list(e["funcs"])[0]), "'%s' is only used in '%s' and could be defined there" % (
                        e["name"], list(e["funcs"])[0]))
    for name, uses in ents.items():
        decls, defs, tent = {}, {}, {}
        for f, e in uses:
            for d, t in e["decls"]:
                if d.is_def and not (d.tentative and d.storage != "static" and any(
                        x.is_def and not x.tentative for x, _ in e["decls"])):
                    defs[loc(t)] = (d, t)
                    if t.file is not f.main:
                        tent.setdefault(loc(t), set()).add(f.main.path)
                elif not d.is_def:
                    decls[loc(t)] = (d, t)
        ds = [decls[k] for k in sorted(decls)]
        if len(ds) > 1:
            for d, t in ds[1:]:
                R("8.5", t, "'%s' birden fazla yerde bildirilmiş (ilk: %s)" % (name, at(ds[0][1])),
                  "'%s' is declared in more than one place (first: %s)" % (name, at(ds[0][1])))
        full = ds + [defs[k] for k in sorted(defs)]
        for d, t in full[1:]:
            r = decl_mismatch(full[0][0], d)
            if r and t.file is not full[0][1].file:
                R("8.3", t, "'%s' bildirimleri farklı: %s (%s)" % (name, r[0], at(full[0][1])),
                  "declarations of '%s' differ: %s (%s)" % (name, r[1], at(full[0][1])))
        dl = [defs[k] for k in sorted(defs)]
        files = {t.file.path for _, t in dl}
        if len(files) > 1:
            for d, t in dl[1:]:
                R("8.6", t, "'%s' birden fazla kez tanımlanmış (ilk: %s)" % (name, at(dl[0][1])),
                  "'%s' has more than one definition (first: %s)" % (name, at(dl[0][1])))
        elif any(len(v) > 1 for v in tent.values()):
            R("8.6", dl[0][1], "'%s' başlık dosyasında tanımlanmış; onu içeren her dosyada tekrar tanımlanır" % name,
              "'%s' is defined in a header and hence in every file that includes it" % name)
        if not dl:
            if ds and any(e["used"] for _, e in uses):
                R("8.6", ds[0][1], "'%s' kullanılıyor ama analiz edilen dosyalarda tanımı yok" % name,
                  "'%s' is used but not defined in the analysed files" % name, possible=True)
            continue
        if name == "main":
            continue
        home = dl[0][1].file
        users = {f.main.path for f, e in uses if e["used"]}
        definers = {f.main.path for f, e in uses if any(d.is_def for d, _ in e["decls"])}
        if not users - definers and home.reported:
            R("8.7", dl[0][1], "'%s' yalnızca tanımlandığı birimde kullanılıyor; static olabilir" % name,
              "'%s' is only used in the unit that defines it and could be static" % name, possible=single or not users)


def unused(R, facts):
    tds, tags, macros = {}, {}, {}
    for f in facts:
        for name, tok, used in f.typedefs:
            o = tds.setdefault(loc(tok), [name, tok, False])
            o[2] = o[2] or used
        for name, tok, used, complete, tdn in f.tags:
            o = tags.setdefault(loc(tok), [name, tok, False])
            o[2] = o[2] or used or not complete
        for m, used in f.macros:
            o = macros.setdefault(loc(m.tok), [m, m.tok, False, set(), False])
            o[2] = o[2] or used
            if m.used and m.params:
                o[3] |= m.bare
                o[4] = True
    for name, tok, used in tds.values():
        if not used:
            R("2.3", tok, "'%s' tipi kullanılmıyor" % name, "type '%s' is not used" % name)
    for name, tok, used in tags.values():
        if not used:
            R("2.4", tok, "'%s' etiketi kullanılmıyor" % name, "tag '%s' is not used" % name)
    for m, tok, used, bare, called in macros.values():
        if not used:
            R("2.5", tok, "'%s' makrosu kullanılmıyor" % m.name, "macro '%s' is not used" % m.name)
        for p in unprotected(m):
            if not called or p in bare:
                R("20.7", tok, "'%s' makrosunda '%s' parametresi parantez içinde değil" % (m.name, p),
                  "parameter '%s' of macro '%s' is not enclosed in parentheses" % (p, m.name))


def recursion(R, facts):
    graph, info = {}, {}
    for f in facts:
        for k, (name, tok, callees) in f.calls.items():
            graph[k], info[k] = callees, (name, tok)
    index, low, stack, on, comps = {}, {}, [], set(), []
    for root in graph:
        if root in index:
            continue
        work = [(root, iter(sorted(graph[root], key=str)))]
        index[root] = low[root] = len(index)
        stack.append(root)
        on.add(root)
        while work:
            v, it = work[-1]
            for w in it:
                if w not in graph:
                    continue
                if w not in index:
                    index[w] = low[w] = len(index)
                    stack.append(w)
                    on.add(w)
                    work.append((w, iter(sorted(graph[w], key=str))))
                    break
                if w in on:
                    low[v] = min(low[v], index[w])
            else:
                work.pop()
                if work:
                    low[work[-1][0]] = min(low[work[-1][0]], low[v])
                if low[v] == index[v]:
                    c = []
                    while True:
                        w = stack.pop()
                        on.discard(w)
                        c.append(w)
                        if w == v:
                            break
                    comps.append(c)
    for c in comps:
        if len(c) > 1 or c[0] in graph[c[0]]:
            names = sorted(info[k][0] for k in c)
            for k in c:
                R("17.2", info[k][1], "'%s' kendisini %s çağırıyor" % (
                    info[k][0], "doğrudan" if len(c) == 1 else "dolaylı olarak (%s)" % ", ".join(names)),
                  "'%s' calls itself %s" % (info[k][0], "directly" if len(c) == 1 else
                                            "indirectly (%s)" % ", ".join(names)))


def effects(R, facts):
    dirty, calls = {}, {}
    for f in facts:
        dirty.update(f.dirty)
        calls.update({k: v[2] for k, v in f.calls.items()})

    def status(k, seen):
        """True: has effects, False: none, None: unknown."""
        if k in seen:
            return False
        if k not in dirty:
            return None
        if dirty[k]:
            return True
        res = False
        for c in calls[k]:
            r = status(c, seen | {k})
            if r:
                return True
            if r is None:
                res = None
        return res
    for f in facts:
        for rule, tok, key, name, tr, en in f.pending:
            r = status(key, frozenset())
            if r is not False:
                R(rule, tok, "%s: '%s' çağrısı" % (tr, name), "%s: call of '%s'" % (en, name), possible=r is None)
