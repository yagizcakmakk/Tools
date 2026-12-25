"""Phase 4 of translation: the preprocessor, with the bookkeeping MISRA needs."""

import os

from .lexer import KEYWORDS, SourceFile, Tok, parse_int, decode, TOKEN_RE

DIRECTIVES = frozenset("""if ifdef ifndef elif else endif include define undef line error
pragma""".split())
STDINC = os.path.join(os.path.dirname(os.path.abspath(__file__)), "stdinc")
BINPREC = {"||": 4, "&&": 5, "|": 6, "^": 7, "&": 8, "==": 9, "!=": 9, "<": 10, ">": 10,
           "<=": 10, ">=": 10, "<<": 11, ">>": 11, "+": 12, "-": 12, "*": 13, "/": 13, "%": 13}


class CppError(Exception):
    def __init__(self, tok, tr, en):
        Exception.__init__(self, en)
        self.tok, self.tr, self.en = tok, tr, en


class Macro(object):
    __slots__ = ("name", "params", "variadic", "body", "tok", "system", "used", "bare", "nested")

    def __init__(self, name, params, variadic, body, tok, system):
        self.name, self.params, self.variadic = name, params, variadic
        self.body, self.tok, self.system = body, tok, system
        self.used = False
        self.bare = set()     # parameters that received an unparenthesised expression
        self.nested = set()   # parameters whose argument contained an expandable macro

    def same(self, other):
        return (self.params == other.params and self.variadic == other.variadic
                and [(t.s, bool(i and t.sp)) for i, t in enumerate(self.body)]
                == [(t.s, bool(i and t.sp)) for i, t in enumerate(other.body)])


class FileCache(object):
    """Tokenised files shared by all translation units of a run."""

    def __init__(self, root, reported=None):
        self.root = root
        self.reported = reported or (lambda rel: True)
        self.files = {}

    def rel(self, path):
        try:
            r = os.path.relpath(path, self.root)
        except ValueError:          # other drive on Windows
            r = path
        return r.replace(os.sep, "/")

    def get(self, path):
        path = os.path.normpath(os.path.abspath(path))
        f = self.files.get(path)
        if f is None:
            with open(path, "rb") as fh:
                data = fh.read()
            try:
                text = data.decode("utf-8")
            except UnicodeDecodeError:
                text = data.decode("cp1254", "replace")
            system = path.startswith(STDINC + os.sep)
            rel = "<%s>" % os.path.basename(path) if system else self.rel(path)
            f = SourceFile(path, rel, text, system, not system and self.reported(rel))
            self.files[path] = f
        return f


class Preprocessor(object):
    def __init__(self, cache, include_dirs, defines, platform_macros):
        self.cache = cache
        self.include_dirs = list(include_dirs)
        self.macros = {}
        self.all_macros = []        # every Macro defined in this TU
        self.diags = []             # (rule, tok, tr, en)
        self.missing = []           # (tok, header name)
        self.errors = []            # CppError
        self.files = []             # SourceFiles in inclusion order
        self.sysheaders = []        # (tok, name)
        self.once = set()
        self.pragmas = []
        self.tested = set()         # macro names used by #ifdef / defined
        self.used_names = set()
        self.out = []
        self.depth = 0
        self.in_args = []           # directives met while reading macro arguments
        self.active = []            # (is_directive, tokens) of every processed line
        dummy = SourceFile("<predefined>", "<predefined>", "", True)
        for name, val in list(platform_macros.items()) + list(defines.items()):
            toks = lex_fragment(str(val), dummy)
            params = None
            if "(" in name:
                name, rest = name.split("(", 1)
                params = [p.strip() for p in rest.rstrip(")").split(",") if p.strip()]
            t = Tok("id", name, dummy, 0, 0)
            self.macros[name] = Macro(name, params, False, toks, t, True)

    def diag(self, rule, tok, tr, en):
        self.diags.append((rule, tok, tr, en))

    # -- driver --------------------------------------------------------------
    def run(self, path):
        self.main = self.cache.get(path)
        self._file(self.main)
        last = self.out[-1] if self.out else Tok("eof", "", self.main, 1, 1)
        self.out.append(Tok("eof", "", last.file, last.line, last.col))
        return self.out

    def _file(self, src):
        if src not in self.files:
            self.files.append(src)
        self.depth += 1
        if self.depth > 100:
            raise CppError(None, "#include derinliği çok fazla", "#include nested too deeply")
        lines, st = src.lines, []
        state = {"i": 0, "code": False}

        def next_line():
            """Next line of text tokens (directives are executed), or None."""
            while state["i"] < len(lines):
                is_dir, toks = lines[state["i"]]
                state["i"] += 1
                if is_dir:
                    self._directive(src, toks, st, state)
                elif all(c[0] for c in st):
                    state["code"] = True
                    self.active.append((False, toks))
                    return toks
            return None

        def more():
            """Continuation of a macro call: 20.6 applies to directives in here."""
            while state["i"] < len(lines):
                is_dir, toks = lines[state["i"]]
                state["i"] += 1
                if is_dir:
                    outer = st[:-1] if len(toks) > 1 and toks[1].s in ("else", "elif", "endif") else st
                    if all(c[0] for c in outer):
                        self.in_args.append(toks[0])
                    self._directive(src, toks, st, state)
                elif all(c[0] for c in st):
                    self.active.append((False, toks))
                    return toks
            return None

        while True:
            toks = next_line()
            if toks is None:
                break
            for t in toks:
                if t.k == "id" and (t.s in self.macros or t.s[0] == "_"):
                    self.expand(toks, more, self.out)
                    break
            else:
                self.out.extend(toks)
        for c in st:
            self.errors.append(CppError(c[2], "#if kapatılmamış (#endif yok)",
                                        "unterminated #if (missing #endif)"))
            self.diag("20.14", c[2], "'#%s' için aynı dosyada #endif yok" % c[2].s,
                      "'#%s' has no matching #endif in the same file" % c[2].s)
        self.depth -= 1

    # -- directives ------------------------------------------------------------
    def _directive(self, src, toks, st, state):
        """st: stack of [active, taken, token, parent_active, seen_else]"""
        active = all(c[0] for c in st)
        if len(toks) == 1:
            return                                      # null directive
        d, rest = toks[1], toks[2:]
        name = d.s
        if active:
            self.active.append((True, toks))
        if name not in DIRECTIVES or d.k != "id":
            if not (name in ("warning", "include_next", "ident") and active):
                self.diag("20.13", d, "'#%s' geçerli bir ön işlemci direktifi değil" % name,
                          "'#%s' is not a valid preprocessing directive" % name)
            if not active:
                return
            if name == "warning":
                self.diag("1.2", d, "#warning bir dil uzantısıdır", "#warning is a language extension")
                return
            if name == "include_next":
                name = "include"
            elif name == "ident":
                return
            else:
                self.errors.append(CppError(d, "geçersiz ön işlemci direktifi '#%s'" % name,
                                            "invalid preprocessing directive '#%s'" % name))
                return
        if name in ("if", "ifdef", "ifndef"):
            val = False
            if active:
                if name == "if":
                    val = self._cond(d, rest)
                elif not rest or rest[0].k != "id":
                    self.diag("20.13", d, "#%s bir makro adı bekler" % name,
                              "#%s expects a macro name" % name)
                else:
                    self.tested.add(rest[0].s)
                    self._mark(rest[0].s)
                    val = (rest[0].s in self.macros) == (name == "ifdef")
                    self._extra(d, rest[1:])
            elif name != "if" and (not rest or rest[0].k != "id"):
                self.diag("20.13", d, "#%s bir makro adı bekler" % name,
                          "#%s expects a macro name" % name)
            st.append([val, val, d, active, False])
            return
        if name in ("elif", "else", "endif"):
            if not st:
                self.diag("20.14", d, "'#%s' için aynı dosyada #if yok" % name,
                          "'#%s' has no matching #if in the same file" % name)
                self.errors.append(CppError(d, "eşi olmayan #%s" % name, "unmatched #%s" % name))
                return
            c = st[-1]
            if name == "endif":
                st.pop()
                self._extra(d, rest)
            elif c[4]:
                self.errors.append(CppError(d, "#else sonrasında #%s" % name,
                                            "#%s after #else" % name))
            elif name == "else":
                c[0], c[1], c[4] = not c[1], True, True
                self._extra(d, rest)
            else:
                if c[1] or not c[3]:
                    c[0] = False
                else:
                    c[0] = False        # the condition itself is evaluated while inactive
                    c[0] = c[1] = self._cond(d, rest)
            return
        if not active:
            return
        getattr(self, "_do_" + name)(src, d, rest, state)

    def _extra(self, d, rest):
        if rest:
            self.diag("20.13", d, "#%s sonrasında fazladan belirteç" % d.s,
                      "extra tokens after #%s" % d.s)

    def _mark(self, name):
        self.used_names.add(name)
        m = self.macros.get(name)
        if m:
            m.used = True

    def _do_line(self, src, d, rest, state):
        pass

    def _do_error(self, src, d, rest, state):
        msg = " ".join(t.s for t in rest)
        self.errors.append(CppError(d, "#error: " + msg, "#error: " + msg))

    def _do_pragma(self, src, d, rest, state):
        self.pragmas.append(d)
        if rest and rest[0].s == "once":
            self.once.add(src.path)

    def _do_undef(self, src, d, rest, state):
        if not rest or rest[0].k != "id":
            self.diag("20.13", d, "#undef bir makro adı bekler", "#undef expects a macro name")
            return
        self.diag("20.5", d, "#undef %s kullanılmış" % rest[0].s, "#undef %s used" % rest[0].s)
        self.diag("21.1u", rest[0], "", "")
        self.macros.pop(rest[0].s, None)

    def _do_define(self, src, d, rest, state):
        if not rest or rest[0].k != "id":
            self.diag("20.13", d, "#define bir makro adı bekler", "#define expects a macro name")
            return
        nt, body = rest[0], rest[1:]
        params, variadic = None, False
        if body and body[0].s == "(" and not body[0].sp:
            params, i, ok = [], 1, False
            while i < len(body):
                t = body[i]
                if t.s == ")" and (not params or body[i - 1].s != ","):
                    ok = True
                    break
                if t.s == "...":
                    variadic = True
                    params.append("__VA_ARGS__")
                elif t.k == "id":
                    params.append(t.s)
                elif t.s != "," or body[i - 1].k != "id":
                    break
                i += 1
            if not ok:
                self.errors.append(CppError(d, "hatalı makro parametre listesi",
                                            "malformed macro parameter list"))
                return
            body = body[i + 1:]
        if body and (body[0].s == "##" or body[-1].s == "##"):
            self.errors.append(CppError(d, "'##' makronun başında/sonunda olamaz",
                                        "'##' at either end of a macro"))
            return
        m = Macro(nt.s, params, variadic, body, nt, src.system)
        old = self.macros.get(nt.s)
        if old and not old.system and not old.same(m):
            self.errors.append(CppError(nt, "'%s' makrosu farklı içerikle yeniden tanımlanmış" % nt.s,
                                        "macro '%s' redefined with a different body" % nt.s))
        if nt.s == "defined":
            self.errors.append(CppError(nt, "'defined' makro adı olamaz",
                                        "'defined' cannot be a macro name"))
            return
        self.macros[nt.s] = m
        if old and old.used and old.same(m):
            m.used = True
        self.all_macros.append(m)

    def _do_include(self, src, d, rest, state):
        if state["code"]:
            self.diag("20.1", d, "#include kod satırından sonra geliyor",
                      "#include appears after code")
        raw = rest
        if rest and rest[0].k not in ("hdr", "str"):
            out = []
            self.expand(rest, None, out)
            rest = out
        if rest and rest[0].k in ("hdr", "str") and rest[0].s[0] in '<"':
            spec = rest[0].s
            if len(rest) > 1:
                self._extra(d, rest[1:])
        elif rest and rest[0].s == "<" and rest[-1].s == ">":
            spec = "".join(t.s for t in rest)
        else:
            self.diag("20.3", d, "#include sonrasında <dosya> ya da \"dosya\" yok",
                      "#include is not followed by <file> or \"file\"")
            self.errors.append(CppError(d, "hatalı #include", "malformed #include"))
            return
        name = spec[1:-1]
        bad = [c for c in ("'", '"', "\\", "/*", "//") if c in name]
        if bad:
            self.diag("20.2", (raw or [d])[0],
                      "başlık adında izin verilmeyen karakter: %s" % " ".join(bad),
                      "forbidden characters in header name: %s" % " ".join(bad))
        path = self._find(src, name.replace("\\", "/"), spec[0] == '"')
        if path is None:
            self.missing.append((d, name))
            return
        f = self.cache.get(path)
        if f.system and not src.system:
            self.sysheaders.append((d, name))
        if f.path not in self.once:
            self._file(f)

    def _find(self, src, name, quoted):
        dirs = ([os.path.dirname(src.path)] if quoted else []) + self.include_dirs + [STDINC]
        for base in dirs:
            p = os.path.join(base, name)
            if os.path.isfile(p):
                return p
        return None

    # -- macro expansion -----------------------------------------------------
    def expand(self, toks, more, out):
        stack = toks[::-1]
        macros = self.macros
        while stack:
            t = stack.pop()
            if t.k != "id":
                out.append(t)
                continue
            m = macros.get(t.s)
            if m is None:
                if t.s == "__LINE__":
                    t = clone(t, "num", str(t.line))
                elif t.s == "__FILE__":
                    t = clone(t, "str", '"%s"' % t.file.rel.replace("\\", "/"))
                elif t.s in ("__DATE__", "__TIME__"):
                    t = clone(t, "str", '"Jan  1 2000"' if t.s == "__DATE__" else '"00:00:00"')
                elif t.s == "_Pragma":
                    self._pragma_op(t, stack, more)
                    continue
                out.append(t)
                continue
            if t.hide and t.s in t.hide:
                out.append(t)
                continue
            if m.params is None:
                m.used = True
                self.used_names.add(m.name)
                hide = (t.hide or frozenset()) | {m.name}
                self._push(stack, self._paste_only(m), t, m, hide)
                continue
            while not stack and more:
                nxt = more()
                if nxt is None:
                    more = None
                    break
                stack.extend(nxt[::-1])
            if not stack or stack[-1].s != "(" or stack[-1].k != "op":
                out.append(t)
                continue
            stack.pop()
            m.used = True
            self.used_names.add(m.name)
            self.in_args = []
            args, cur, depth, end = [], [], 0, None
            while True:
                if not stack:
                    nxt = more() if more else None
                    if nxt is None:
                        break
                    nxt = nxt[:]
                    nxt[0] = clone(nxt[0], sp=True)
                    stack.extend(nxt[::-1])
                a = stack.pop()
                if a.k == "op":
                    if a.s in "([{" and a.s != "":
                        depth += a.s == "("
                    elif a.s == ")":
                        if depth == 0:
                            end = a
                            break
                        depth -= 1
                    elif a.s == "," and depth == 0 and not (
                            m.variadic and len(args) >= len(m.params) - 1):
                        args.append(cur)
                        cur = []
                        continue
                cur.append(a)
            if end is None:
                self.errors.append(CppError(t, "'%s' makro çağrısı kapatılmamış" % t.s,
                                            "unterminated call of macro '%s'" % t.s))
                return
            for d in self.in_args:
                self.diag("20.6", d, "makro argümanı içinde direktif gibi görünen satır",
                          "directive-like line inside a macro argument")
            self.in_args = []
            if cur or args or m.params:
                args.append(cur)
            if m.variadic and len(args) == len(m.params) - 1:
                args.append([])
            if len(args) != len(m.params):
                self.errors.append(CppError(
                    t, "'%s' makrosu %d argüman bekliyor, %d verilmiş" % (t.s, len(m.params), len(args)),
                    "macro '%s' expects %d arguments, got %d" % (t.s, len(m.params), len(args))))
                out.append(clone(t, "num", "0"))
                continue
            hide = ((t.hide or frozenset()) & (end.hide or frozenset())) | {m.name}
            self._push(stack, self._subst(m, args, t), t, m, hide)

    def _pragma_op(self, t, stack, more):
        self.pragmas.append(t)
        depth = 0
        while stack:
            a = stack.pop()
            depth += (a.s == "(") - (a.s == ")")
            if depth == 0:
                break

    def _push(self, stack, body, site, m, hide):
        mac = site.mac + (m,)
        for b, is_arg in reversed(body):
            stack.append(Tok(b.k, b.s, site.file, site.line, site.col, b.sp,
                             hide | b.hide if b.hide else hide,
                             mac + b.mac if is_arg else mac,
                             is_arg and (b.arg or not b.mac)))
            if is_arg and not site.mac:
                stack[-1].line, stack[-1].col, stack[-1].file = b.line, b.col, b.file

    def _paste_only(self, m):
        if not any(b.s == "##" for b in m.body):
            return [(b, False) for b in m.body]
        return self._subst(m, [], m.tok)

    def _subst(self, m, args, site):
        index = {p: i for i, p in enumerate(m.params or ())}
        body, res, full = m.body, [], {}
        i = 0
        for p, a in zip(m.params or (), args):
            if a and not (a[0].s == "(" and a[-1].s == ")") and a[0].k != "str":
                m.bare.add(p)
            if any(x.k == "id" and x.s in self.macros and x.s not in (x.hide or ()) for x in a):
                m.nested.add(p)

        def expanded(idx):
            if idx not in full:
                full[idx] = []
                self.expand(args[idx], None, full[idx])
            return full[idx]

        while i < len(body):
            b = body[i]
            nxt = body[i + 1] if i + 1 < len(body) else None
            if b.s == "#" and m.params is not None:
                if nxt is not None and nxt.s in index:
                    res.append((clone(b, "str", stringize(args[index[nxt.s]])), False))
                    i += 2
                    continue
                if b.k == "op":
                    self.errors.append(CppError(site, "'#' sonrasında makro parametresi yok",
                                                "'#' is not followed by a macro parameter"))
            if nxt is not None and nxt.s == "##" and nxt.k == "op":
                left = ([(x, True) for x in args[index[b.s]]] if b.s in index else [(b, False)])
                i += 1
                while i < len(body) and body[i].s == "##" and i + 1 < len(body):
                    r = body[i + 1]
                    if r.s == "#" and i + 2 < len(body) and body[i + 2].s in index:
                        right = [(clone(r, "str", stringize(args[index[body[i + 2].s]])), False)]
                        i += 1
                    else:
                        right = ([(x, True) for x in args[index[r.s]]] if r.s in index
                                 else [(r, False)])
                    if left and right:
                        l, r0 = left.pop(), right.pop(0)
                        left.append((self._paste(l[0], r0[0], site), False))
                    left += right
                    i += 2
                res += left
                continue
            if b.s in index and b.k == "id":
                part = [(x, True) for x in expanded(index[b.s])]
                if part:
                    part[0] = (clone(part[0][0], sp=b.sp), True)
                res += part
            else:
                res.append((b, False))
            i += 1
        return res

    def _paste(self, a, b, site):
        s = a.s + b.s
        toks = lex_fragment(s, a.file) if s else []
        if len(toks) != 1:
            if s != "":
                self.errors.append(CppError(site, "'##' geçerli bir belirteç üretmiyor: %s" % s,
                                            "'##' does not form a valid token: %s" % s))
            return clone(a, "id" if a.k == "id" else a.k, s)
        return clone(a, toks[0].k, toks[0].s)

    # -- #if expressions -------------------------------------------------------
    def _cond(self, d, rest):
        toks, i = [], 0
        while i < len(rest):
            t = rest[i]
            if t.s == "defined":
                j = i + 1
                par = j < len(rest) and rest[j].s == "("
                j += par
                if j >= len(rest) or rest[j].k != "id":
                    self.errors.append(CppError(t, "hatalı 'defined'", "malformed 'defined'"))
                    return False
                nm = rest[j].s
                self.tested.add(nm)
                self._mark(nm)
                toks.append(clone(t, "num", "1" if nm in self.macros else "0"))
                i = j + 1 + par
                continue
            toks.append(t)
            i += 1
        out = []
        self.expand(toks, None, out)
        try:
            ev = CondEval(self, out, d)
            v = ev.run()
        except CppError as e:
            self.errors.append(e)
            return False
        if v not in (0, 1):
            self.diag("20.8", d, "#%s ifadesinin değeri 0 ya da 1 değil (%d)" % (d.s, v),
                      "the #%s expression evaluates to %d, not 0 or 1" % (d.s, v))
        return v != 0


class CondEval(object):
    """Integer constant expression of #if / #elif. Undefined names count as 0."""

    def __init__(self, pp, toks, d):
        self.pp, self.t, self.i, self.d = pp, toks, 0, d
        self.reported = set()

    def peek(self):
        return self.t[self.i].s if self.i < len(self.t) else None

    def err(self):
        raise CppError(self.d, "#%s ifadesi hatalı" % self.d.s, "malformed #%s expression" % self.d.s)

    def run(self):
        if not self.t:
            self.err()
        v, _, _ = self.ternary(True)
        if self.i < len(self.t):
            self.err()
        return v

    def ternary(self, live):
        c, u, p = self.binary(4, live)
        if self.peek() == "?":
            self.prec(p, 3)
            self.i += 1
            a, ua, _ = self.ternary(live and c != 0)
            if self.peek() != ":":
                self.err()
            self.i += 1
            b, ub, _ = self.ternary(live and c == 0)
            return (a if c else b), ua or ub, 3
        return c, u, p

    def prec(self, child, parent):
        if parent < child < 14 and "12.1" not in self.reported:
            self.reported.add("12.1")
            self.pp.diag("12.1", self.d, "#%s ifadesinde işlem önceliği parantezle belirtilmemiş" % self.d.s,
                         "operator precedence in the #%s expression is not made explicit" % self.d.s)

    def binary(self, lo, live):
        a, ua, pa = self.unary(live)
        while True:
            op = self.peek()
            p = BINPREC.get(op)
            if p is None or p < lo:
                return a, ua, pa
            self.prec(pa, p)
            self.i += 1
            sub = live and not ((op == "&&" and a == 0) or (op == "||" and a != 0))
            b, ub, pb = self.binary(p + 1, sub)
            self.prec(pb, p)
            u = ua or ub
            a, ua = self.apply(op, a, b, u, sub), u and op not in (
                "&&", "||", "==", "!=", "<", ">", "<=", ">=")
            pa = p

    def apply(self, op, a, b, u, live):
        if u and op not in ("&&", "||", "<<", ">>"):
            a, b = a & M64, b & M64
        if op in ("/", "%"):
            if b == 0:
                if live:
                    raise CppError(self.d, "#%s içinde sıfıra bölme" % self.d.s,
                                   "division by zero in #%s" % self.d.s)
                return 0
            q = abs(a) // abs(b) * (1 if (a < 0) == (b < 0) else -1)
            r = q if op == "/" else a - q * b
        else:
            r = int({"||": lambda: bool(a or b), "&&": lambda: bool(a and b), "|": lambda: a | b,
                     "^": lambda: a ^ b, "&": lambda: a & b, "==": lambda: a == b,
                     "!=": lambda: a != b, "<": lambda: a < b, ">": lambda: a > b,
                     "<=": lambda: a <= b, ">=": lambda: a >= b, "<<": lambda: a << (b & 63),
                     ">>": lambda: a >> (b & 63), "+": lambda: a + b, "-": lambda: a - b,
                     "*": lambda: a * b}[op]())
        return r & M64 if u else ((r + 2 ** 63) & M64) - 2 ** 63

    def unary(self, live):
        if self.i >= len(self.t):
            self.err()
        t = self.t[self.i]
        self.i += 1
        if t.s in ("+", "-", "~", "!") and t.k == "op":
            v, u, _ = self.unary(live)
            v = {"+": v, "-": -v, "~": ~v, "!": int(not v)}[t.s]
            return (v & M64 if u and t.s != "!" else v), u and t.s != "!", 15
        if t.s == "(" and t.k == "op":
            v, u, _ = self.ternary(live)
            if self.peek() != ")":
                self.err()
            self.i += 1
            return v, u, 16
        if t.k == "num":
            r = parse_int(t.s)
            if r is None:
                self.err()
            v, _, suf = r
            u = "u" in suf.lower() or v >= 2 ** 63
            return v, u, 16
        if t.k == "chr":
            codes = decode(t.s[t.s.index("'") + 1:-1])
            return (codes[-1] if codes else 0), False, 16
        if t.k == "id":
            if live and t.s not in self.reported:
                self.reported.add(t.s)
                self.pp.diag("20.9", t, "'%s' #%s içinde kullanılıyor ama tanımlı değil" % (t.s, self.d.s),
                             "'%s' is used in #%s but is not defined" % (t.s, self.d.s))
            return 0, False, 16
        self.err()


M64 = 2 ** 64 - 1


def clone(t, k=None, s=None, sp=None):
    return Tok(k or t.k, t.s if s is None else s, t.file, t.line, t.col,
               t.sp if sp is None else sp, t.hide, t.mac, t.arg)


def stringize(toks):
    parts = []
    for i, t in enumerate(toks):
        if i and t.sp:
            parts.append(" ")
        s = t.s
        if t.k in ("str", "chr"):
            s = s.replace("\\", "\\\\").replace('"', '\\"')
        parts.append(s)
    return '"%s"' % "".join(parts)


def lex_fragment(text, src):
    out, i, sp = [], 0, False
    while i < len(text):
        m = TOKEN_RE.match(text, i)
        i = m.end()
        if m.lastgroup in ("ws", "nl", "lc", "bc"):
            sp = True
            continue
        out.append(Tok(m.lastgroup, m.group(), src, 0, 0, sp))
        sp = False
    return out


def is_keyword(s):
    return s in KEYWORDS
