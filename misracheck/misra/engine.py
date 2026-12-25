"""Runs the checks over a project and collects the findings."""

import fnmatch
import os
import re
import sys
import time

from . import project_rules, rules
from .catalog import RULES, SelectionError, select, sort_key
from .cpp import CppError, FileCache, Preprocessor
from .essential import Essential
from .flow import Flow
from .lexer import Tok
from .parser import CHILDREN, Parser
from .typesys import PLATFORMS

SKIP_DIRS = {".git", ".svn", ".hg", "build", "dist", "node_modules", "__pycache__", "CMakeFiles", ".vs", ".vscode"}
PURE_STD = frozenset("""strlen strcmp strncmp strchr strrchr strstr strspn strcspn strpbrk memcmp memchr abs labs llabs
isalnum isalpha isblank iscntrl isdigit isgraph islower isprint ispunct isspace isupper isxdigit tolower toupper
sqrt sqrtf sin cos tan asin acos atan atan2 exp log log10 pow fabs fabsf fmod ceil floor round trunc div ldiv
sinf cosf tanf powf expf logf floorf ceilf roundf fmax fmin fmaxf fminf __mc_isnan __mc_isinf __mc_isfinite""".split())
DEV_RE = re.compile(r"MISRA-DEV(-FILE)?\s+([^:]+?)\s*:\s*(.*)", re.S)


class Finding(object):
    __slots__ = ("rule", "file", "line", "col", "tr", "en", "possible", "macro", "deviation")

    def __init__(self, rule, file, line, col, tr, en, possible, macro):
        self.rule, self.file, self.line, self.col = rule, file, line, col
        self.tr, self.en, self.possible, self.macro = tr, en, possible, macro
        self.deviation = None

    @property
    def category(self):
        return RULES[self.rule].category

    def message(self, lang):
        return self.tr if lang == "tr" else self.en

    def order(self):
        return (self.file, self.line, self.col, sort_key(self.rule), self.en)


class Context(object):
    """One translation unit together with the indexes the checks need."""

    def __init__(self, project, path):
        self.project, self.cfg, self.pf = project, project.cfg, project.pf
        self.selected = project.selected
        self.ess = Essential(self.pf, self.cfg)
        self.pp = Preprocessor(project.cache, project.include_dirs, self.cfg.defines, self.pf.macros())
        try:
            toks = self.pp.run(path)
        except CppError as e:
            self.pp.errors.append(e)
            toks = self.pp.out + [Tok("eof", "", self.pp.main, 1, 1)]
        self.incomplete = bool(self.pp.missing)
        self.ps = Parser(toks, self.pf, self.incomplete)
        self.ps.parse()
        self.pending = []
        self._flows, self._conv, self._full, self._glob = {}, None, None, {}
        self.index()

    # -- AST index ---------------------------------------------------------------
    def index(self):
        self.by_kind, self.funcs, self._order = {}, [], {}
        for u in self.ps.units:
            fn = u if u.kind == "Func" else None
            if fn is not None:
                self.funcs.append(fn)
            stack = [(u, None)]
            while stack:
                n, up = stack.pop()
                n.up, n.func = up, fn
                self._order[id(n)] = len(self._order)
                self.by_kind.setdefault(n.kind, []).append(n)
                kids = list(n.children()) if n.kind in CHILDREN else ()
                stack.extend((k, n) for k in kids[::-1])
        for s in self.ps.symbols:
            t = s.type
            while t.k in ("array", "ptr"):
                t = t.to
            if t.k == "enum" and s.kind in ("var", "param"):
                t.tag.has_object = True

    def nodes(self, kind):
        return self.by_kind.get(kind, [])

    def order(self, n):
        return self._order[id(n)]

    def flow(self, fn):
        f = self._flows.get(id(fn))
        if f is None:
            f = self._flows[id(fn)] = Flow(fn, self.pf)
        return f

    # -- implicit conversions ------------------------------------------------------
    def conversions(self):
        """[(target type, expression, token, context)] for every simple assignment."""
        if self._conv is not None:
            return self._conv
        out = self._conv = []
        for n in self.nodes("Assign"):
            if n.op == "=":
                bits = n.l.kind == "Member" and n.l.field is not None and n.l.field.bits
                out.append((n.l.type, n.r, n, self.ess.of(n.l) if bits else "assign"))
        for k in ("Var", "CompoundLit"):
            for n in self.nodes(k):
                if n.init is None:
                    continue
                for path, t, e in n.init.__dict__.get("binds", ()):
                    if t.k in ("array", "struct", "union"):
                        continue
                    up = e.up
                    where = "init"
                    if up is not None and up.kind == "InitList" and up.info["zero"]:
                        where = "init0"
                    out.append((t, e, e, where))
        for n in self.nodes("Call"):
            ft = n.__dict__.get("ftype")
            if ft is not None and ft.proto:
                for p, a in zip(ft.params, n.args):
                    out.append((p.type, a, a, "arg"))
        for n in self.nodes("Return"):
            if n.e is not None and n.func.ftype.to.k != "void":
                out.append((n.func.ftype.to, n.e, n.e, "return"))
        return out

    def target_type(self, t, where):
        return where if isinstance(where, tuple) else self.ess.of_type(t)

    def full_exprs(self):
        if self._full is None:
            out = self._full = []
            for k, fields in (("ExprStmt", "e"), ("If", "c"), ("While", "c"), ("Do", "c"), ("Switch", "c"),
                              ("Return", "e"), ("Var", "init")):
                for n in self.nodes(k):
                    e = n.__dict__.get(fields)
                    if e is not None:
                        out.append(e)
            for n in self.nodes("For"):
                for e in (n.init, n.c, n.step):
                    if e is not None and e.kind != "Decl":
                        out.append(e)
        return self._full

    # -- functions and side effects ------------------------------------------------
    def key(self, sym):
        return sym.name if sym.linkage == "external" else (self.pp.main.path, sym.name)

    def callees(self, fn):
        for n in fn.walk():
            if n.kind == "Call" and n.fn.kind == "Id" and n.fn.sym is not None and n.fn.sym.kind == "func" \
                    and n.fn.name not in PURE_STD:
                yield self.key(n.fn.sym)

    def direct_effects(self, fn):
        from .rules.expressions import is_volatile_access
        for n in fn.walk():
            if n.kind == "Asm":
                return True
            if n.kind in ("Assign", "IncDec"):
                l = n.l if n.kind == "Assign" else n.e
                while (l.kind == "Member" and not l.arrow) or (l.kind == "Index" and l.l.type.k == "array"):
                    l = l.e if l.kind == "Member" else l.l
                if l.kind != "Id" or l.sym is None or l.sym.static_storage:
                    return True
            if n.kind == "Call" and not (n.fn.kind == "Id" and n.fn.sym is not None and n.fn.sym.kind == "func"):
                return True
            if is_volatile_access(n):
                return True
        return False

    def side_effects(self, rule, expr, tr, en):
        """Report persistent side effects inside expr, callees are resolved at the end."""
        from .rules.expressions import is_volatile_access, walk_eval
        for x in walk_eval(expr):
            if x.kind in ("Assign", "IncDec") or is_volatile_access(x):
                self.report(rule, x, tr, en)
                return
        for x in walk_eval(expr):
            if x.kind != "Call":
                continue
            s = x.fn.sym if x.fn.kind == "Id" else None
            if s is not None and s.kind == "func" and s.tok.file.system:
                if s.name not in PURE_STD:
                    self.report(rule, x, "%s: '%s' çağrısı" % (tr, s.name), "%s: call of '%s'" % (en, s.name))
            elif s is not None and s.kind == "func":
                if rule in self.selected and x.tok.file.reported:
                    self.pending.append((rule, x.tok, self.key(s), s.name, tr, en))
            else:
                self.report(rule, x, tr + ": bilinmeyen fonksiyon", en + ": unknown function", possible=True)

    def globals_of(self, sym, seen=()):
        """(written, read) objects with static storage, following calls inside this unit."""
        got = self._glob.get(sym)
        if got is not None:
            return got
        w, r = set(), set()
        if sym.body is None or sym in seen:
            return w, r
        for n in sym.body.walk():
            if n.kind == "Id" and n.sym is not None and n.sym.kind == "var" and n.sym.static_storage:
                u, c = n.up, n
                while u is not None and ((u.kind == "Member" and not u.arrow) or (u.kind == "Index" and c is u.l)):
                    u, c = u.up, u
                if (u.kind == "Assign" and u.l is c) or u.kind == "IncDec":
                    w.add(n.sym)
                else:
                    r.add(n.sym)
            elif n.kind == "Call" and n.fn.kind == "Id" and n.fn.sym is not None and n.fn.sym.kind == "func":
                a, b = self.globals_of(n.fn.sym, tuple(seen) + (sym,))
                w |= a
                r |= b
        if not seen:
            self._glob[sym] = (w, r)
        return w, r

    def common_effect(self, f, g):
        a, b = self.globals_of(f), self.globals_of(g)
        c = (a[0] & (b[0] | b[1])) | (b[0] & a[1])
        return sorted(s.name for s in c)[0] if c else None

    # -- reporting -----------------------------------------------------------------
    def report(self, rule, where, tr, en, possible=False, force=False):
        self.project.report(rule, where, tr, en, possible, force)


class Project(object):
    def __init__(self, paths, cfg, root=None):
        """paths: files and directories to analyse."""
        rules.load()
        self.cfg = cfg
        self.selected = select(cfg.rules, cfg.exclude_rules)
        if cfg.platform not in PLATFORMS:
            raise ValueError("unknown platform '%s'" % cfg.platform)
        self.pf = PLATFORMS[cfg.platform]
        paths = [os.path.abspath(p) for p in paths]
        for p in paths:
            if not os.path.exists(p):
                raise ValueError("no such file or directory: %s" % p)
        if root is None:
            root = os.path.commonpath([p if os.path.isdir(p) else os.path.dirname(p) for p in paths])
        self.root = os.path.abspath(root)
        self.cache = FileCache(self.root, lambda rel: not self.excluded(rel))
        self.sources = self._sources(paths)
        self.include_dirs = [d if os.path.isabs(d) else os.path.join(self.root, d) for d in cfg.include_dirs]
        self.include_dirs += [d for d in self._header_dirs(paths) if d not in self.include_dirs]
        self.found, self.config, self.units, self.failed = {}, {}, [], []
        self.files = {}
        self.seconds = 0.0

    def excluded(self, rel):
        parts = rel.split("/")
        for pat in self.cfg.exclude:
            p = pat.replace("\\", "/").strip("/")
            if fnmatch.fnmatch(rel, p) or any(fnmatch.fnmatch(x, p) for x in parts) or rel.startswith(p + "/"):
                return True
        return False

    def _walk(self, paths):
        for p in paths:
            if os.path.isfile(p):
                yield p
                continue
            for d, dirs, files in os.walk(p):
                dirs[:] = sorted(x for x in dirs if x not in SKIP_DIRS and not x.startswith("."))
                for f in sorted(files):
                    yield os.path.join(d, f)

    def _sources(self, paths):
        out = []
        for f in self._walk(paths):
            if f.lower().endswith(".c") and f not in out and not self.excluded(self.cache.rel(f)):
                out.append(f)
        return out

    def _header_dirs(self, paths):
        dirs = []
        for f in self._walk([self.root] if any(os.path.isfile(p) for p in paths) else paths):
            d = os.path.dirname(f)
            if f.lower().endswith(".h") and d not in dirs:
                dirs.append(d)
        return dirs

    # -- run --------------------------------------------------------------------------
    def run(self, progress=None, cancelled=None):
        sys.setrecursionlimit(max(sys.getrecursionlimit(), 12000))
        t0 = time.time()
        facts = []
        for i, path in enumerate(self.sources):
            if cancelled and cancelled():
                return self
            if progress:
                progress(i, len(self.sources), self.cache.rel(path))
            f = self.unit(path)
            if f is not None:
                facts.append(f)
        project_rules.finish(self, facts)
        self._deviations()
        self.seconds = time.time() - t0
        if progress:
            progress(len(self.sources), len(self.sources), "")
        return self

    def unit(self, path):
        rel = self.cache.rel(path)
        try:
            ctx = Context(self, path)
        except (OSError, RecursionError) as e:
            self.failed.append((rel, str(e) or type(e).__name__))
            return None
        for tok, name in ctx.pp.missing:
            self.config.setdefault(("missing", name), (tok.file.rel, tok.line,
                                   "başlık dosyası bulunamadı: %s" % name, "header not found: %s" % name))
        for tok, tr, en in ctx.ps.config:
            self.config.setdefault(("unknown", en), (tok.file.rel, tok.line, tr, en))
        for ids, f in rules.TU_CHECKS:
            if ids & self.selected:
                f(ctx)
        for ids, f in rules.FN_CHECKS:
            if ids & self.selected:
                for fn in ctx.funcs:
                    if fn.tok.file.reported:
                        f(ctx, fn)
        self.units.append(rel)
        for f in ctx.pp.files:
            if f.reported:
                self.files[f.rel] = f
        return project_rules.Facts(ctx)

    def report(self, rule, where, tr, en, possible=False, force=False):
        if rule not in self.selected:
            return
        tok = getattr(where, "tok", where)
        macro = ""
        if tok is None:
            return
        if isinstance(tok, tuple):
            file, line, col = tok
        else:
            file, line, col = tok.file, tok.line, tok.col
            if tok.mac:
                if tok.mac[-1].system and not tok.arg and not force:
                    return
                macro = tok.mac[0].name
        if not file.reported:
            return
        k = (rule, file.path, line, col, en)
        old = self.found.get(k)
        if old is None or (old.possible and not possible):
            self.found[k] = Finding(rule, file.rel, line, col, tr, en, possible, macro)

    def _deviations(self):
        """/* MISRA-DEV 11.4, Dir 4.9: justification */ on the line or the line above."""
        table = {}
        for rel, f in self.files.items():
            for c in f.comments:
                text = c.text[2:-2] if c.block else c.text[2:]
                m = DEV_RE.search(text)
                if not m:
                    continue
                reason = " ".join(m.group(3).split())
                try:
                    ids = select(m.group(2))
                except SelectionError as e:
                    self.config[("dev", rel, c.line)] = (rel, c.line, "MISRA-DEV: bilinmeyen kural '%s'" % e,
                                                         "MISRA-DEV: unknown rule '%s'" % e)
                    continue
                if not reason:
                    self.config[("dev", rel, c.line)] = (rel, c.line, "MISRA-DEV gerekçesiz, uygulanmadı",
                                                         "MISRA-DEV without a justification was ignored")
                    continue
                for r in ids:
                    if RULES[r].cat == "M":
                        self.config[("dev", rel, c.line)] = (
                            rel, c.line, "%s zorunlu (mandatory); sapma uygulanamaz" % RULES[r].label,
                            "%s is mandatory and cannot be deviated" % RULES[r].label)
                        continue
                    if m.group(1):
                        table[(rel, None, r)] = reason
                    else:
                        for ln in range(c.line, c.end + (2 if c.alone else 1)):
                            table[(rel, ln, r)] = reason
        for f in self.found.values():
            f.deviation = table.get((f.file, f.line, f.rule)) or table.get((f.file, None, f.rule))

    @property
    def findings(self):
        return sorted(self.found.values(), key=Finding.order)
