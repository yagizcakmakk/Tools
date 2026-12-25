"""Flow rules on resources, streams, errno and external values."""

import re

from . import function_check
from .library import lib_call
from .statements import walk_eval
from ..flow import dataflow

ALLOC = ("malloc", "calloc", "realloc", "aligned_alloc")
WRITERS = {"fprintf": 0, "vfprintf": 0, "fputc": 1, "putc": 1, "fputs": 1, "fwrite": 3}
STREAM = dict(WRITERS, fscanf=0, fgetc=0, getc=0, fgets=2, fread=3, fflush=0, fseek=0, ftell=0, rewind=0, feof=0,
              ferror=0, clearerr=0, ungetc=1, fclose=0, setbuf=0, setvbuf=0, fgetpos=0, fsetpos=0)
ERRNO_SETTERS = frozenset("""ftell fgetpos fsetpos fgetwc fputwc strtoimax strtoumax strtol strtoul strtoll strtoull
strtof strtod strtold wcstoimax wcstoumax wcstol wcstoul wcstoll wcstoull wcstof wcstod wcstold wcrtomb wcsrtombs
mbrtowc""".split())
SHARED = {"localeconv": "l", "getenv": "getenv", "setlocale": "l", "strerror": "strerror",
          "asctime": "a", "ctime": "a", "gmtime": "g", "localtime": "g"}


def exprs(n):
    """Expressions evaluated by a CFG node, in order."""
    a = n.ast
    if n.kind in ("cond", "expr"):
        return [a]
    if n.kind == "switch":
        return [a.c]
    if n.kind == "var" and a.init is not None:
        return [a.init]
    if n.kind == "stmt" and a.__dict__.get("e") is not None:
        return [a.e]
    return []


def post(e):
    """Evaluated sub-expressions, operands before operators."""
    if e.kind != "SizeofE":
        for c in e.children():
            for x in post(c):
                yield x
    yield e


def bare(e):
    while e.kind == "Cast":
        e = e.e
    return e


def var(e):
    e = bare(e)
    if e.kind == "Id" and e.sym is not None and e.sym.kind in ("var", "param"):
        return e.sym
    return None


def null_edge(n, label, st):
    """Drop facts about pointers known to be NULL on this branch."""
    if n.kind != "cond":
        return st
    e, truth = n.ast, label
    s, isnull = None, None
    if e.kind == "Binary" and e.op in ("==", "!="):
        for x, y in ((e.l, e.r), (e.r, e.l)):
            b = bare(y)
            if b.cv == 0:
                v = x.l if x.kind == "Assign" else x
                s, isnull = var(v), (e.op == "==") == truth
    elif e.type.k == "ptr":
        s, isnull = var(e), not truth
    if s is not None and isnull:
        st[s] = frozenset(f for f in st.get(s, ()) if f[0] not in ("mem", "file"))
    return st


@function_check("22.1", "22.2", "22.4", "22.6", "1.3")
def resources(ctx, fn):
    """Facts per variable: ('mem', tok) ('file', tok) ('freed', tok) ('closed', tok) ('ro', tok) ('other', tok)."""
    fl = ctx.flow(fn)
    if not any(n.kind == "Call" and lib_call(n, ALLOC + ("free", "fopen", "fclose", "freopen", "tmpfile"))
               for n in fn.walk()):
        return
    leaks = {}

    def kind_of(call):
        nm = lib_call(call)
        if nm in ALLOC:
            return frozenset([("mem", call.tok)])
        if nm in ("fopen", "tmpfile", "freopen"):
            f = {("file", call.tok)}
            if nm == "fopen" and len(call.args) == 2 and bare(call.args[1]).kind == "Str":
                mode = "".join(map(chr, bare(call.args[1]).codes))
                if mode.startswith("r") and "+" not in mode:
                    f.add(("ro", call.tok))
            return frozenset(f)
        return None

    def value(e, st):
        e = bare(e)
        if e.kind == "Call":
            k = kind_of(e)
            if k is not None:
                return k
        s = var(e)
        if s is not None:
            if e.type.k == "array":
                return frozenset([("other", s.tok)])
            return st.get(s, frozenset())
        if e.kind == "Unary" and e.op == "&" or e.kind in ("Str", "CompoundLit") or e.type.k == "array":
            return frozenset([("other", e.tok)])
        return frozenset()

    def assign(s, e, st, emit, tok):
        old = st.get(s, frozenset())
        v = value(e, st)
        if emit and s.linkage == "none":
            for f in old:
                src = var(e)
                if f[0] in ("mem", "file") and src is not s and not any(
                        c.kind == "Call" and any(var(a) is s for a in c.args) for c in e.walk()):
                    leaks.setdefault(f[1], (s, tok))
        src = var(e)
        if src is not None and src is not s:            # ownership moves
            st[src] = frozenset(f for f in st.get(src, ()) if f[0] not in ("mem", "file"))
        st[s] = v

    def transfer(n, st, emit):
        if n.kind == "var" and n.ast.sym.linkage == "none":
            for e in exprs(n):
                visit(e, st, emit)
                assign(n.ast.sym, e, st, emit, n.ast.tok)
            return st
        for e in exprs(n):
            visit(e, st, emit)
        if n.kind == "stmt" and n.ast.kind == "Return" and n.ast.e is not None:
            for x in walk_eval(n.ast.e):
                s = var(x)
                if s is not None and not (x.up is not None and x.up.kind in ("Binary", "Index", "Member")):
                    st[s] = frozenset(f for f in st.get(s, ()) if f[0] not in ("mem", "file"))
        if n.succ and any(t.kind == "exit" for t, _ in n.succ) and emit:
            for s, facts in st.items():
                if s.linkage == "none" and s.storage != "static":
                    for f in facts:
                        if f[0] in ("mem", "file"):
                            leaks.setdefault(f[1], (s, None))
        return st

    def visit(e, st, emit):
        for x in post(e):
            if x.kind == "Call":
                call(x, st, emit)
            elif x.kind == "Assign" and x.op == "=":
                s = x.l.sym if x.l.kind == "Id" else None
                if s is not None:
                    assign(s, x.r, st, emit, x.tok)
                else:
                    r = var(x.r)
                    if r is not None:
                        st[r] = frozenset(f for f in st.get(r, ()) if f[0] not in ("mem", "file"))
            elif x.kind == "Id" and emit and x.sym in st:
                u = x.up
                target = u is not None and (u.kind == "Assign" and u.l is x and u.op == "=")
                if not target:
                    for f in st[x.sym]:
                        if f[0] == "freed":
                            ctx.report("1.3", x, "serbest bırakılmış bellek kullanılıyor: '%s'" % x.name,
                                       "memory is used after free: '%s'" % x.name)
                        elif f[0] == "closed":
                            ctx.report("22.6", x, "kapatılmış akış kullanılıyor: '%s'" % x.name,
                                       "the stream is used after it was closed: '%s'" % x.name)

    def call(c, st, emit):
        name = lib_call(c)
        if name in ("free", "realloc") and c.args:
            v = value(c.args[0], st)
            if emit:
                for f in v:
                    if f[0] == "other":
                        ctx.report("22.2", c, "dinamik olarak ayrılmamış bellek %s'e verilmiş" % name,
                                   "%s is given memory that was not allocated dynamically" % name)
                    elif f[0] == "freed":
                        ctx.report("22.2", c, "bellek ikinci kez serbest bırakılıyor", "memory is freed twice")
            s = var(c.args[0])
            if s is not None:
                st[s] = frozenset(("freed", f[1]) if f[0] == "mem" else f for f in v) if v else frozenset(
                    [("freed", c.tok)])
            return
        if name in STREAM and len(c.args) > STREAM[name]:
            s = var(c.args[STREAM[name]])
            if s is not None:
                facts = st.get(s, frozenset())
                if emit and name in WRITERS and any(f[0] == "ro" for f in facts):
                    ctx.report("22.4", c, "yalnızca okuma için açılmış '%s' akışına yazılıyor" % s.name,
                               "write to '%s', which was opened for reading only" % s.name)
                if name == "fclose":
                    st[s] = frozenset([("closed", c.tok)])
            return
        if name is None:                                # may take ownership
            for a in c.args:
                for x in walk_eval(a):
                    s = var(x)
                    if s is not None and s in st:
                        st[s] = frozenset(f for f in st[s] if f[0] not in ("mem", "file"))
    dataflow(fl.cfg, transfer, edge=null_edge)
    for tok, (s, over) in leaks.items():
        if over is None:
            ctx.report("22.1", tok, "'%s' ile alınan kaynak bazı yollarda serbest bırakılmıyor" % s.name,
                       "the resource held by '%s' is not released on some paths" % s.name)
        else:
            ctx.report("22.1", tok, "'%s' ile alınan kaynak, üzerine yazıldığı için kayboluyor (satır %d)" % (
                s.name, over.line), "the resource held by '%s' is lost when it is overwritten (line %d)" % (
                s.name, over.line))


@function_check("22.3")
def same_file(ctx, fn):
    """The same literal file name open for writing and in another stream."""
    fl = ctx.flow(fn)

    def transfer(n, st, emit):
        for e in exprs(n):
            for c in post(e):
                if c.kind != "Call":
                    continue
                if lib_call(c, ("fclose",)) and c.args:
                    st.pop(var(c.args[0]), None)
                if lib_call(c, ("fopen",)) and len(c.args) == 2 and all(bare(a).kind == "Str" for a in c.args):
                    name = bytes(b & 255 for b in bare(c.args[0]).codes).decode("latin-1")
                    mode = "".join(map(chr, bare(c.args[1]).codes))
                    wr = mode[:1] in ("w", "a") or "+" in mode
                    if emit:
                        for facts in st.values():
                            for f in facts:
                                if f[0] == name and f[1] is not c.tok and (wr or f[2]):
                                    ctx.report("22.3", c, "\"%s\" zaten açık (satır %d) ve en az biri yazma için" % (
                                        name, f[1].line), "\"%s\" is already open (line %d) and one stream writes" % (
                                        name, f[1].line))
                    u = c.up
                    while u.kind == "Cast":
                        u = u.up
                    s = u.sym if u.kind == "Var" else (var(u.l) if u.kind == "Assign" else None)
                    if s is not None:
                        st[s] = frozenset([(name, c.tok, wr)])
        return st
    if any(n.kind == "Call" and lib_call(n, ("fopen",)) for n in fn.walk()):
        dataflow(fl.cfg, transfer)


@function_check("22.8", "22.9", "22.10")
def errno_rules(ctx, fn):
    fl = ctx.flow(fn)

    def is_errno(e):
        return e.kind == "Id" and e.name == "errno" and e.sym is not None and e.sym.tok.file.system
    if not any(is_errno(n) or (n.kind == "Call" and lib_call(n, ERRNO_SETTERS)) for n in fn.walk()):
        return
    missing = {}

    def untested(st, emit):
        if emit:
            for f in st.get("last", ()):
                if f[0] == "setter":
                    missing[f[1]] = f[2]

    def transfer(n, st, emit):
        for e in exprs(n):
            for x in post(e):
                if x.kind == "Call":
                    if lib_call(x, ERRNO_SETTERS):
                        if emit and "other" in st.get("errno", frozenset(["other"])):
                            ctx.report("22.8", x, "%s çağrısından önce errno sıfırlanmamış" % x.fn.name,
                                       "errno is not set to zero before calling %s" % x.fn.name)
                        untested(st, emit)
                        st["last"] = frozenset([("setter", x.tok, x.fn.name)])
                    else:
                        untested(st, emit)
                        st["last"] = frozenset([("other",)])
                    st["errno"] = frozenset(["other"])
                elif is_errno(x):
                    u = x.up
                    if u.kind == "Assign" and u.l is x:
                        continue
                    if emit and ("other",) in st.get("last", frozenset([("other",)])):
                        ctx.report("22.10", x, "errno, onu ayarlayan bir fonksiyondan hemen sonra sınanmıyor",
                                   "errno is tested although the last call was not an errno-setting function",
                                   force=True)
                    st["last"] = frozenset([("tested",)])
                elif x.kind == "Assign" and is_errno(x.l):
                    untested(st, emit)
                    st["last"] = frozenset([("other",)])
                    st["errno"] = frozenset(["zero" if x.op == "=" and x.r.cv == 0 else "other"])
        if any(t.kind == "exit" for t, _ in n.succ):
            untested(st, emit)
        return st
    dataflow(fl.cfg, transfer, init={"errno": frozenset(["other"]), "last": frozenset([("other",)])})
    for tok, name in missing.items():
        ctx.report("22.9", tok, "%s sonrasında errno sınanmıyor" % name, "errno is not tested after %s" % name)


@function_check("21.20")
def stale_results(ctx, fn):
    if not any(n.kind == "Call" and lib_call(n, SHARED) for n in fn.walk()):
        return
    fl = ctx.flow(fn)

    def transfer(n, st, emit):
        for e in exprs(n):
            for x in post(e):
                if x.kind == "Call" and lib_call(x, SHARED):
                    g = SHARED[x.fn.name]
                    for s in list(st):
                        st[s] = frozenset(("stale", f[1], f[2]) if f[1] == g else f for f in st[s])
                elif x.kind == "Id" and emit and x.sym in st and not (
                        x.up.kind == "Assign" and x.up.l is x):
                    for f in st[x.sym]:
                        if f[0] == "stale":
                            ctx.report("21.20", x, "'%s', %s yeniden çağrıldıktan sonra kullanılıyor" % (x.name, f[2]),
                                       "'%s' is used after %s was called again" % (x.name, f[2]))
                elif x.kind == "Assign" and x.op == "=" and x.l.kind == "Id":
                    put(x.l.sym, x.r, st)
        if n.kind == "var" and n.ast.init is not None:
            put(n.ast.sym, n.ast.init, st)
        return st

    def put(s, e, st):
        e = bare(e)
        if e.kind == "Call" and lib_call(e, SHARED):
            st[s] = frozenset([("fresh", SHARED[e.fn.name], e.fn.name)])
        else:
            st[s] = st.get(var(e), frozenset())
    dataflow(fl.cfg, transfer)


PAIRS = (("unlock", "lock"), ("release", "acquire"), ("close", "open"), ("give", "take"), ("exit", "enter"),
         ("free", "alloc"), ("enable", "disable"))


def pair_name(name):
    """('open'|'close', key) for names such as mutex_lock / MutexUnlock."""
    low = name.lower()
    for c, o in PAIRS[:-1]:
        m = re.search(r"(?:^|_|[a-z](?=[A-Z]))%s" % c, name, re.I)
        if m and c in low:
            return "close", low.replace(c, "#")
        if re.search(r"(?:^|_|(?<=[a-z])(?=[A-Z]))%s(?:$|_|[A-Z])" % o, name, 0) or low == o \
                or re.search(r"[a-z]%s(?:$|[A-Z_])" % o.capitalize(), name):
            return "open", low.replace(o, "#")
    return None


@function_check("D4.13")
def paired_calls(ctx, fn):
    calls = {}
    for n in fn.walk():
        if n.kind == "Call" and n.fn.kind == "Id" and not (n.fn.sym is not None and n.fn.sym.tok.file.system):
            p = pair_name(n.fn.name)
            if p:
                calls[id(n)] = p
    keys = {k for w, k in calls.values() if w == "open"} & {k for w, k in calls.values() if w == "close"}
    if not keys:
        return
    late = {}

    def transfer(n, st, emit):
        for e in exprs(n):
            for x in post(e):
                w, k = calls.get(id(x), (None, None))
                if k not in keys:
                    continue
                if w == "open":
                    if emit and any(f != "closed" for f in st.get(k, ())):
                        ctx.report("D4.13", x, "'%s' önceki çağrı kapatılmadan yeniden çağrılıyor olabilir" % x.fn.name,
                                   "'%s' may be called again before it was closed" % x.fn.name, possible=True)
                    st[k] = frozenset([(x.tok, x.fn.name)])
                else:
                    if emit and st.get(k) in (None, frozenset(), frozenset(["closed"])):
                        ctx.report("D4.13", x, "'%s' eşi çağrılmadan kullanılıyor" % x.fn.name,
                                   "'%s' is called without its counterpart" % x.fn.name, possible=True)
                    st[k] = frozenset(["closed"])
        if emit and any(t.kind == "exit" for t, _ in n.succ):
            for k in keys:
                for f in st.get(k, ()):
                    if f != "closed":
                        late[f[0]] = f[1]
        return st
    dataflow(ctx.flow(fn).cfg, transfer, init={k: frozenset(["closed"]) for k in keys})
    for tok, name in late.items():
        ctx.report("D4.13", tok, "'%s' sonrası bazı çıkışlarda eş fonksiyon çağrılmıyor" % name,
                   "the counterpart of '%s' is not called on every exit" % name, possible=True)


SOURCES = {"scanf": 1, "fscanf": 2, "sscanf": 2, "fgets": 0, "fread": 0, "gets": 0, "recv": 1, "read": 1}
RETURNS = ("getenv", "getchar", "getc", "fgetc", "atoi", "atol", "strtol", "strtoul", "recv", "read")
SINKS = {"malloc": 0, "calloc": 0, "memcpy": 2, "memmove": 2, "memset": 2, "strncpy": 2, "system": 0, "strcpy": 1,
         "strcat": 1, "printf": 0}


@function_check("D4.14")
def external_values(ctx, fn):
    """Taint analysis: a value is trusted once it took part in a comparison."""
    fl = ctx.flow(fn)
    T = frozenset(["tainted"])
    init = {}
    if fn.sym.name == "main":
        for p in fn.params[1:2]:
            init[p] = T

    def cname(c):
        return c.fn.name if c.fn.kind == "Id" else None
    if not init and not any(n.kind == "Call" and (cname(n) in SOURCES or cname(n) in RETURNS) for n in fn.walk()):
        return

    def root(e):
        e = bare(e)
        while e.kind in ("Member", "Index") or (e.kind == "Unary" and e.op in ("&", "*")):
            e = bare(e.l if e.kind == "Index" else e.e)
        return e.sym if e.kind == "Id" else None

    def dirty(e, st):
        for x in walk_eval(e):
            if x.kind == "Id" and "tainted" in st.get(x.sym, ()):
                return x.name
            if x.kind == "Call":
                if cname(x) in RETURNS and cname(x) not in ("strtol", "strtoul", "atoi", "atol"):
                    return cname(x)
        return None

    def rep(n, what, tr, en):
        ctx.report("D4.14", n, "dış kaynaklı '%s' doğrulanmadan %s" % (what, tr),
                   "external value '%s' is used %s without validation" % (what, en))

    def transfer(n, st, emit):
        for e in exprs(n):
            for x in post(e):
                if x.kind == "Index" and emit:
                    d = dirty(x.r, st)
                    if d:
                        rep(x, d, "dizi indisi olarak kullanılıyor", "as an array index")
                elif x.kind == "Binary" and x.op in ("/", "%") and emit:
                    d = dirty(x.r, st)
                    if d:
                        rep(x, d, "bölen olarak kullanılıyor", "as a divisor")
                elif x.kind == "Call":
                    nm = cname(x)
                    if emit and nm in SINKS and len(x.args) > SINKS[nm]:
                        d = dirty(x.args[SINKS[nm]], st)
                        if d:
                            rep(x, d, "%s fonksiyonuna veriliyor" % nm, "as an argument of %s" % nm)
                    if nm in SOURCES:
                        for a in x.args[SOURCES[nm]:] if "scanf" in nm else x.args[SOURCES[nm]:SOURCES[nm] + 1]:
                            s = root(a)
                            if s is not None:
                                st[s] = T
                elif x.kind == "Assign" and x.l.kind == "Id":
                    if dirty(x.r, st) or (x.op != "=" and "tainted" in st.get(x.l.sym, ())):
                        st[x.l.sym] = T
                    else:
                        st.pop(x.l.sym, None)
        if n.kind == "var" and n.ast.init is not None and dirty(n.ast.init, st):
            st[n.ast.sym] = T
        return st

    def edge(n, label, st):
        e = n.ast if n.kind == "cond" else (n.ast.c if n.kind == "switch" else None)
        if e is not None and (n.kind == "switch" or (e.kind == "Binary" and e.op in ("<", ">", "<=", ">=", "==", "!="))):
            ends = [e] if n.kind == "switch" else [e.l, e.r]
            for x in ends:
                y = bare(x)
                if y.kind == "Call":                    # strcmp(argv[1], "...") == 0
                    for a in y.args:
                        st.pop(root(a), None)
                s = y.sym if y.kind == "Id" else None
                other = [z for z in ends if z is not x]
                if s is not None and not (other and bare(other[0]).cv == 0 and y.type.k == "ptr"):
                    st.pop(s, None)
        elif e is not None and e.kind == "Call":
            for a in e.args:
                s = root(a)
                if s is not None and lib_call(e) not in SOURCES:
                    st.pop(s, None)
        return st
    dataflow(fl.cfg, transfer, init=init, edge=edge)
