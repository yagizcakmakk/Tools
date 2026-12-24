"""C99 parser with integrated semantic analysis (scopes, types, constants).

The parser is tolerant: every syntax/constraint problem is recorded and parsing
resumes at the next declaration. Common GNU/ARM extensions are understood so
that they can be reported (Rule 1.2) instead of breaking the analysis.
"""

from . import typesys as T
from .lexer import KEYWORDS, decode, parse_float, parse_int
from .typesys import Field, Param, TagDef, Type, decay, ptr, sizeof

CHILDREN = {
    "Unary": ("e",), "IncDec": ("e",), "Binary": ("l", "r"), "Assign": ("l", "r"),
    "Cond": ("c", "a", "b"), "Cast": ("e",), "Call": ("fn", "args"), "Index": ("l", "r"),
    "Member": ("e",), "SizeofE": ("e",), "SizeofT": ("dims",), "CompoundLit": ("init",),
    "InitList": ("vals",), "StmtExpr": ("body",), "VaArg": ("e",), "Generic": ("e", "alts"),
    "Compound": ("items",), "ExprStmt": ("e",), "If": ("c", "t", "f"), "Switch": ("c", "body"),
    "Case": ("e", "e2", "body"), "Default": ("body",), "Label": ("body",), "While": ("c", "body"),
    "Do": ("body", "c"), "For": ("init", "c", "step", "body"), "Return": ("e",),
    "Decl": ("decls",), "Var": ("dims", "init"), "Func": ("body",),
}
STMTS = frozenset("""Compound ExprStmt Null If Switch Case Default Label While Do For Goto Break
Continue Return Asm Decl Func""".split())
PREC = {"*": 13, "/": 13, "%": 13, "+": 12, "-": 12, "<<": 11, ">>": 11, "<": 10, ">": 10,
        "<=": 10, ">=": 10, "==": 9, "!=": 9, "&": 8, "^": 7, "|": 6, "&&": 5, "||": 4}
ASSIGN = frozenset("= += -= *= /= %= <<= >>= &= ^= |=".split())
QUALS = {"const": "const", "volatile": "volatile", "restrict": "restrict", "__const": "const",
         "__const__": "const", "__volatile": "volatile", "__volatile__": "volatile",
         "__restrict": "restrict", "__restrict__": "restrict"}
STORAGE = frozenset("typedef extern static auto register".split())
BASIC = frozenset("void char short int long float double signed unsigned _Bool _Complex".split())
EXT_SKIP = frozenset("""__extension__ __packed __irq __interrupt __near __far __huge __weak
__noinline __forceinline __cdecl __stdcall __fastcall __thiscall __ptr64 __w64""".split())
ATTR = frozenset("__attribute__ __attribute __declspec __alignas__".split())
ASM = frozenset("asm __asm __asm__".split())
INLINE = frozenset("inline __inline __inline__".split())
TYPEOF = frozenset("typeof __typeof__ __typeof".split())
SIGNED_ALT = {"__signed__": "signed", "__signed": "signed"}
C11 = {"_Generic", "_Noreturn", "_Atomic", "_Thread_local", "_Alignas", "_Alignof"}


def int_kind(v, base, suf, pf):
    """Type of an integer constant (C99 6.4.4.1), None when it fits nowhere."""
    low = suf.lower()
    kinds = ["int", "uint", "long", "ulong", "llong", "ullong"][2 * low.count("l"):]
    if "u" in low:
        kinds = [k for k in kinds if k[0] == "u"]
    elif base == 10:
        kinds = [k for k in kinds if k[0] != "u"]
    for k in kinds:
        if v <= pf.range(k)[1]:
            return k
    return None


class ParseError(Exception):
    def __init__(self, tok, tr, en):
        Exception.__init__(self, en)
        self.tok, self.tr, self.en = tok, tr, en


class Node(object):
    paren = 0
    cv = None           # constant value
    ice = False         # integer constant expression
    type = None
    et = None           # cached essential type

    def __init__(self, kind, tok, **kw):
        self.kind, self.tok = kind, tok
        self.__dict__.update(kw)

    def children(self):
        for f in CHILDREN.get(self.kind, ()):
            c = self.__dict__.get(f)
            if c is None:
                continue
            if isinstance(c, list):
                for x in c:
                    if x is not None:
                        yield x
            else:
                yield c

    def walk(self):
        """Pre-order traversal including self."""
        stack = [self]
        while stack:
            n = stack.pop()
            yield n
            stack.extend(list(n.children())[::-1])

    def __repr__(self):
        return "<%s:%s>" % (self.kind, self.tok.line if self.tok else "?")


class Decln(object):
    """One declaration of a symbol."""
    __slots__ = ("tok", "type", "storage", "inline", "is_def", "tentative", "block", "init")

    def __init__(self, tok, type, storage, inline, is_def, tentative, block, init=None):
        self.tok, self.type, self.storage, self.inline = tok, type, storage, inline
        self.is_def, self.tentative, self.block, self.init = is_def, tentative, block, init


class Symbol(object):
    def __init__(self, name, kind, type, tok, storage=None, linkage="none", scope=None):
        self.name, self.kind, self.type, self.tok = name, kind, type, tok
        self.storage, self.linkage, self.scope = storage, linkage, scope
        self.decls = []
        self.uses = []              # (Id node, enclosing function Symbol or None)
        self.func = None            # function a local belongs to
        self.value = None           # enumeration constants
        self.implicit_value = False
        self.body = None            # Func node
        self.addr = False           # address taken
        self.noreturn = False
        self.inline = False
        self.plain = False          # typedef of an int without signed/unsigned

    @property
    def static_storage(self):
        return self.linkage != "none" or self.storage == "static"

    def __repr__(self):
        return "<Sym %s %s>" % (self.kind, self.name)


class Scope(object):
    def __init__(self, parent, kind, tok=None):
        self.parent, self.kind, self.tok = parent, kind, tok
        self.names, self.tags = {}, {}
        self.depth = parent.depth + 1 if parent else 0

    def find(self, name):
        s = self
        while s:
            r = s.names.get(name)
            if r is not None:
                return r
            s = s.parent
        return None

    def find_tag(self, name):
        s = self
        while s:
            r = s.tags.get(name)
            if r is not None:
                return r
            s = s.parent
        return None


class Parser(object):
    def __init__(self, toks, platform, missing_headers=False):
        self.t, self.i, self.pf = toks, 0, platform
        self.missing_headers = missing_headers
        self.diags = []             # (rule, tok, tr, en)
        self.errors = []            # ParseError: syntax and constraint violations
        self.config = []            # (tok, tr, en) analysis configuration problems
        self.file_scope = self.scope = Scope(None, "file")
        self.func = None
        self.units = []             # external declarations (Decl / Func nodes)
        self.symbols = []           # every Symbol created
        self.tags = []              # every TagDef created
        self.exprs_types = []       # (type, tok) mentioned in casts, sizeof ...
        self.vlas = []              # (tok, name)
        self.fields_static = []     # [static n] parameters
        self.scopes = [self.scope]
        self.labels = None
        self.open_tags = []
        self.unknown = set()
        self.loop = self.switch = 0
        self.basics = []            # (tok, kind, specifiers, is_member, words) of basic types

    # -- token helpers -------------------------------------------------------
    @property
    def cur(self):
        return self.t[self.i]

    def at(self, s):
        t = self.t[self.i]
        return t.s == s and t.k != "eof"

    def peek(self, n=1):
        j = self.i + n
        return self.t[j] if j < len(self.t) else self.t[-1]

    def next(self):
        t = self.t[self.i]
        if t.k != "eof":
            self.i += 1
        return t

    def accept(self, s):
        if self.at(s):
            return self.next()
        return None

    def expect(self, s):
        if self.at(s):
            return self.next()
        t = self.cur
        got = "dosya sonu" if t.k == "eof" else "'%s'" % t.s
        got_en = "end of file" if t.k == "eof" else "'%s'" % t.s
        raise ParseError(t, "'%s' bekleniyordu, %s bulundu" % (s, got),
                         "expected '%s' but found %s" % (s, got_en))

    def diag(self, rule, tok, tr, en):
        self.diags.append((rule, tok, tr, en))

    def error(self, tok, tr, en):
        self.errors.append(ParseError(tok, tr, en))

    def ext(self, tok, what):
        self.diag("1.2", tok, "dil uzantısı kullanılıyor: %s" % what, "language extension used: %s" % what)

    def ident(self):
        t = self.cur
        if t.k != "id" or t.s in KEYWORDS:
            got = t.s if t.k != "eof" else "EOF"
            raise ParseError(t, "tanımlayıcı bekleniyordu, '%s' bulundu" % got,
                             "expected an identifier but found '%s'" % got)
        return self.next()

    def skip_parens(self):
        self.expect("(")
        depth = 1
        while depth:
            t = self.next()
            if t.k == "eof":
                raise ParseError(t, "kapanmamış parantez", "unbalanced parenthesis")
            if t.k == "op":
                depth += (t.s == "(") - (t.s == ")")

    def push(self, kind, tok=None):
        self.scope = Scope(self.scope, kind, tok)
        self.scopes.append(self.scope)
        return self.scope

    def pop(self):
        self.scope = self.scope.parent

    # -- translation unit ------------------------------------------------------
    def parse(self):
        while self.cur.k != "eof":
            start = self.i
            try:
                n = self.external()
                if n is not None:
                    self.units.append(n)
            except ParseError as e:
                self.errors.append(e)
                self.recover(start)
            except RecursionError:
                self.error(self.t[start], "ifade çok derin iç içe geçmiş", "expression nested too deeply")
                self.recover(start)
        return self.units

    def recover(self, start):
        self.scope, self.func, self.labels = self.file_scope, None, None
        self.loop = self.switch = 0
        self.i, depth = start, 0
        while self.cur.k != "eof":
            t = self.next()
            if t.k != "op":
                continue
            if t.s == "{":
                depth += 1
            elif t.s == "}":
                depth -= 1
                if depth <= 0:
                    self.accept(";")
                    return
            elif t.s == ";" and depth <= 0:
                return

    def external(self):
        t = self.cur
        if t.s == ";" and t.k == "op":
            self.next()
            self.ext(t, "';' outside a function")
            return None
        if t.s in ASM:
            return self.asm()
        if t.s == "_Static_assert":
            return self.static_assert()
        return self.declaration(True)

    def static_assert(self):
        t = self.next()
        self.ext(t, "_Static_assert")
        self.skip_parens()
        self.accept(";")
        return None

    def asm(self):
        t = self.next()
        self.ext(t, t.s)
        while self.cur.s in QUALS or self.at("goto") or self.cur.s in INLINE:
            self.next()
        if self.at("("):
            self.skip_parens()
            if not self.at("}"):
                self.accept(";")
        elif self.at("{"):
            depth = 0
            while self.cur.k != "eof":
                x = self.next()
                depth += (x.s == "{") - (x.s == "}")
                if depth == 0:
                    break
            self.accept(";")
        elif self.func is None or self.cur.k == "id":       # armcc: __asm int f(..) { .. }
            while self.cur.k != "eof" and not self.at("{") and not self.at(";"):
                self.next()
            if self.at("{"):
                depth = 0
                while self.cur.k != "eof":
                    x = self.next()
                    depth += (x.s == "{") - (x.s == "}")
                    if depth == 0:
                        break
            else:
                self.accept(";")
        return Node("Asm", t)

    # -- declarations ------------------------------------------------------------
    def is_typename(self, t=None, nxt=None):
        t = t or self.cur
        if t.k != "id":
            return False
        s = t.s
        if (s in BASIC or s in QUALS or s in ("struct", "union", "enum") or s in TYPEOF
                or s in SIGNED_ALT or s in ("_Atomic", "__builtin_va_list")):
            return True
        if s in KEYWORDS:
            return False
        sym = self.scope.find(s)
        return sym is not None and sym.kind == "typedef"

    def is_decl_start(self):
        t = self.cur
        if t.k != "id":
            return False
        if t.s in STORAGE or t.s in INLINE or t.s in C11 - {"_Generic", "_Alignof"}:
            return True
        if t.s in ATTR or t.s in EXT_SKIP:
            j = self.i
            while self.t[j].s in EXT_SKIP:
                j += 1
            if self.t[j].s in ATTR:
                return True
            save, self.i = self.i, j
            r = self.is_decl_start() if j != save else False
            self.i = save
            return r
        if self.is_typename():
            # a label may reuse a typedef name
            return not (self.peek().s == ":" and self.func is not None)
        return self.looks_unknown_type()

    def looks_unknown_type(self):
        """foo_t x;  foo_t *p =  -- foo_t probably comes from a missing header."""
        t, n = self.cur, self.peek()
        if t.k != "id" or t.s in KEYWORDS or self.scope.find(t.s) is not None:
            return False
        if n.k == "id" and n.s not in KEYWORDS and n.s not in ASM:
            return True
        if n.s in ("const", "volatile"):
            return True
        j = self.i + 1
        while self.t[j].s == "*" or self.t[j].s in QUALS:
            j += 1
        return (j > self.i + 1 and self.t[j].k == "id" and self.t[j].s not in KEYWORDS
                and self.t[j + 1].s in (";", "=", ",", ")", "[", "(")
                and self.scope.find(self.t[j].s) is None)

    def attribute(self, spec=None):
        t = self.next()
        self.ext(t, t.s)
        start = self.i
        self.skip_parens()
        words = {x.s.strip("_") for x in self.t[start:self.i] if x.k == "id"}
        if spec is not None:
            spec["packed"] = spec.get("packed") or "packed" in words
            spec["noreturn"] = spec.get("noreturn") or "noreturn" in words
        return words

    def specifiers(self, member=False):
        """declaration-specifiers. Returns a dict."""
        sp = {"storage": None, "inline": False, "q": set(), "tok": self.cur, "tagdecl": None,
              "implicit": False, "unknown": False, "typedef": None}
        words, base = [], None
        while True:
            t = self.cur
            s = t.s
            if t.k != "id":
                break
            if s in STORAGE:
                if sp["storage"]:
                    self.error(t, "birden fazla saklama sınıfı belirteci",
                               "more than one storage class specifier")
                sp["storage"] = s
                sp["storage_tok"] = t
                self.next()
            elif s in QUALS:
                if s not in KEYWORDS:
                    self.ext(t, s)
                sp["q"].add(QUALS[s])
                self.next()
            elif s in INLINE:
                if s != "inline":
                    self.ext(t, s)
                sp["inline"] = True
                self.next()
            elif s in ATTR:
                self.attribute(sp)
            elif s in EXT_SKIP:
                self.ext(t, s)
                if s == "__packed":
                    sp["packed"] = True
                self.next()
            elif s in ("_Noreturn", "_Thread_local"):
                self.diag("1.4", t, "C11 özelliği: %s" % s, "emergent C11 feature: %s" % s)
                self.ext(t, s)
                sp["noreturn"] = s == "_Noreturn"
                self.next()
            elif s in ("_Alignas", "_Atomic"):
                self.diag("1.4", t, "C11 özelliği: %s" % s, "emergent C11 feature: %s" % s)
                self.ext(t, s)
                self.next()
                if self.at("("):
                    if s == "_Atomic":
                        self.next()
                        base = self.type_name()
                        self.expect(")")
                    else:
                        self.skip_parens()
            elif s in BASIC or s in SIGNED_ALT:
                if base is not None:
                    break
                words.append(SIGNED_ALT.get(s, s))
                sp.setdefault("type_tok", t)
                self.next()
            elif s in ("struct", "union"):
                if base is not None or words:
                    break
                sp.setdefault("type_tok", t)
                base = self.record(sp)
            elif s == "enum":
                if base is not None or words:
                    break
                sp.setdefault("type_tok", t)
                base = self.enum(sp)
            elif s in TYPEOF:
                self.ext(t, s)
                self.next()
                self.expect("(")
                if self.is_typename():
                    base = self.type_name()
                else:
                    base = self.expr().type.unq()
                self.expect(")")
            elif s == "__builtin_va_list":
                self.next()
                base = Type("va_list")
            elif base is None and not words and s not in KEYWORDS:
                sym = self.scope.find(s)
                if sym is not None and sym.kind == "typedef":
                    n = self.peek()
                    sp.setdefault("type_tok", t)
                    self.next()
                    base = sym.type.copy(alias=sym)
                    sym.uses.append((t, self.func))
                    sp["typedef"] = sym
                elif sym is None and self.looks_unknown_type():
                    sp.setdefault("type_tok", t)
                    self.next()
                    base = Type("unknown")
                    if s not in self.unknown:
                        self.unknown.add(s)
                        self.config.append((t, "bilinmeyen tip '%s' (eksik başlık dosyası?)" % s,
                                            "unknown type '%s' (missing header?)" % s))
                else:
                    break
            else:
                break
        if base is None:
            if not words:
                sp["implicit"] = True
                base = T.INT
            else:
                base = self.basic(words, sp["type_tok"])
                self.basics.append((sp["type_tok"], base.k, sp, member, words))
        sp["plain"] = (sp["typedef"].plain if sp["typedef"] is not None else
                       bool(words) and "signed" not in words and "unsigned" not in words)
        if sp["q"]:
            if "restrict" in sp["q"]:
                self.diag("8.14", sp["tok"], "'restrict' niteleyicisi kullanılmış",
                          "the 'restrict' qualifier is used")
            base = base.with_q(frozenset(sp["q"]))
        if sp.get("packed") and base.is_record:
            base.tag.packed = True
            base.tag.layout.clear()
        sp["type"] = base
        return sp

    def basic(self, words, tok):
        c = {w: words.count(w) for w in words}
        rest = [w for w in words if w not in ("signed", "unsigned")]
        uns, sgn = c.get("unsigned", 0), c.get("signed", 0)
        key = " ".join(sorted(rest))
        table = {"": "int", "int": "int", "char": "char", "short": "short", "int short": "short",
                 "long": "long", "int long": "long", "long long": "llong", "int long long": "llong",
                 "float": "float", "double": "double", "double long": "ldouble", "void": "void",
                 "_Bool": "bool", "_Complex float": "cfloat", "_Complex double": "cdouble",
                 "_Complex double long": "cldouble"}
        k = table.get(key)
        if k is None or uns + sgn > 1 or (uns + sgn and k in (
                "float", "double", "ldouble", "void", "bool", "cfloat", "cdouble", "cldouble")):
            self.error(tok, "geçersiz tip belirteci: %s" % " ".join(words),
                       "invalid type specifier: %s" % " ".join(words))
            return T.INT
        if uns:
            k = T.TO_UNSIGNED[k]
        elif sgn and k == "char":
            k = "schar"
        t = Type(k)
        return t

    def record(self, sp):
        kt = self.next()
        attrs = {}
        while self.cur.s in ATTR:
            self.attribute(attrs)
        while self.cur.s in EXT_SKIP:
            self.ext(self.cur, self.cur.s)
            attrs["packed"] = attrs.get("packed") or self.next().s == "__packed"
        name = self.ident() if self.cur.k == "id" and self.cur.s not in KEYWORDS else None
        while self.cur.s in ATTR:
            self.attribute(attrs)
        if self.at("{"):
            tag = self.scope.tags.get(name.s) if name else None
            if tag is not None and (tag.complete or tag.kind != kt.s):
                self.error(name, "'%s' etiketi yeniden tanımlanmış" % name.s,
                           "redefinition of tag '%s'" % name.s)
                tag = None
            if tag is None:
                tag = self.new_tag(kt.s, name, kt)
            tag.tok = name or kt
            sp["tagdecl"] = tag
            self.next()
            self.open_tags.append(tag)          # references from inside are no "use"
            self.members(tag)
            self.open_tags.pop()
            self.expect("}")
            while self.cur.s in ATTR:
                self.attribute(attrs)
            tag.packed = bool(attrs.get("packed"))
            tag.complete = True
        else:
            if name is None:
                raise ParseError(self.cur, "struct/union adı bekleniyordu", "expected a struct/union tag")
            tag = self.scope.find_tag(name.s)
            fwd = self.at(";")
            if tag is None or (fwd and name.s not in self.scope.tags):
                tag = self.new_tag(kt.s, name, kt)
                sp["tagdecl"] = tag
            elif tag.kind != kt.s:
                self.error(name, "'%s' farklı türde bir etiket olarak bildirilmiş" % name.s,
                           "'%s' was declared as a different kind of tag" % name.s)
            if not fwd and tag not in self.open_tags:
                tag.used = True
        return Type(kt.s, tag=tag)

    def new_tag(self, kind, name, kt):
        tag = TagDef(kind, name.s if name else None, name or kt)
        tag.scope = self.scope
        tag.func = self.func
        self.tags.append(tag)
        if name:
            self.scope.tags[name.s] = tag
        return tag

    def members(self, tag):
        seen = {}
        while not self.at("}"):
            if self.cur.k == "eof":
                self.expect("}")
            if self.at(";"):
                self.ext(self.next(), "empty member declaration")
                continue
            if self.at("_Static_assert"):
                self.static_assert()
                continue
            sp = self.specifiers(True)
            if sp["implicit"]:
                raise ParseError(self.cur, "üye tipi bekleniyordu, '%s' bulundu" % self.cur.s,
                                 "expected a member type but found '%s'" % self.cur.s)
            base = sp["type"]
            if self.at(";"):
                if base.is_record and sp["tagdecl"] is not None and not base.tag.name:
                    self.ext(sp["tok"], "anonymous struct/union member")
                    f = Field(None, base, sp["tok"])
                    f_anon = f
                    tag.fields.append(f_anon)
                self.next()
                continue
            while True:
                bits, tok = None, self.cur
                if self.at(":"):
                    ty, nm = base, None
                else:
                    ty, nm, _ = self.declarator(base)
                if self.accept(":"):
                    e = self.conditional()
                    bits = e.cv if isinstance(e.cv, int) else 1
                    if e.cv is None:
                        self.error(e.tok, "bit alanı genişliği sabit değil",
                                   "bit-field width is not a constant")
                    elif not 0 <= bits <= 8 * (sizeof(ty, self.pf) or 4) or (bits == 0 and nm):
                        self.error(e.tok, "bit alanı genişliği geçersiz: %d" % bits,
                                   "invalid bit-field width: %d" % bits)
                        bits = 1
                while self.cur.s in ATTR:
                    self.attribute()
                if nm is not None and nm.s in seen:
                    self.error(nm, "'%s' üyesi tekrar bildirilmiş" % nm.s, "duplicate member '%s'" % nm.s)
                if nm is not None:
                    seen[nm.s] = 1
                if ty.k == "func":
                    self.error(nm or tok, "üye fonksiyon tipinde olamaz", "a member cannot have function type")
                    ty = ptr(ty)
                elif not ty.complete and not (ty.k == "array" and ty.n is None) and ty.k != "enum":
                    self.error(nm or tok, "üyenin tipi tamamlanmamış", "member has incomplete type")
                    ty = T.INT
                f = Field(nm.s if nm else None, ty, nm or tok, bits)
                f.plain = sp["plain"]
                sp["bits"] = bits is not None
                tag.fields.append(f)
                if not self.accept(","):
                    break
            self.expect(";")

    def enum(self, sp):
        kt = self.next()
        while self.cur.s in ATTR:
            self.attribute()
        name = self.ident() if self.cur.k == "id" and self.cur.s not in KEYWORDS else None
        if self.at("{"):
            if name and name.s in self.scope.tags and self.scope.tags[name.s].complete:
                self.error(name, "'%s' etiketi yeniden tanımlanmış" % name.s,
                           "redefinition of tag '%s'" % name.s)
            tag = self.new_tag("enum", name, kt)
            sp["tagdecl"] = tag
            self.next()
            val = -1
            while not self.at("}"):
                nt = self.ident()
                while self.cur.s in ATTR:
                    self.attribute()
                implicit = True
                if self.accept("="):
                    e = self.conditional()
                    implicit = False
                    if not isinstance(e.cv, int):
                        self.error(e.tok, "enum değeri tamsayı sabiti değil",
                                   "enumerator value is not an integer constant")
                        val += 1
                    else:
                        val = e.cv
                else:
                    val += 1
                s = Symbol(nt.s, "enumconst", Type("enum", tag=tag), nt, scope=self.scope)
                s.value, s.implicit_value, s.func = val, implicit, self.func
                self.declare(s, nt)
                tag.enumerators.append(s)
                if not self.accept(","):
                    break
            self.expect("}")
            while self.cur.s in ATTR:
                self.attribute()
            tag.complete = True
        else:
            if name is None:
                raise ParseError(self.cur, "enum adı bekleniyordu", "expected an enum tag")
            tag = self.scope.find_tag(name.s)
            if tag is None:
                tag = self.new_tag("enum", name, kt)
                self.error(name, "'enum %s' tanımlanmadan kullanılmış" % name.s,
                           "'enum %s' used before its definition" % name.s)
            tag.used = True
        return Type("enum", tag=tag)

    def declare(self, sym, tok):
        """Insert into the current scope, reporting invalid redeclarations."""
        old = self.scope.names.get(sym.name)
        if old is not None:
            self.error(tok, "'%s' aynı kapsamda yeniden tanımlanmış" % sym.name,
                       "redefinition of '%s' in the same scope" % sym.name)
        self.scope.names[sym.name] = sym
        self.symbols.append(sym)

    def pointer(self, base):
        while self.at("*") or self.at("^"):
            self.next()
            q = set()
            while self.cur.s in QUALS or self.cur.s in ATTR or self.cur.s in EXT_SKIP:
                if self.cur.s in ATTR:
                    self.attribute()
                    continue
                t = self.next()
                if t.s in QUALS:
                    q.add(QUALS[t.s])
                    if QUALS[t.s] == "restrict":
                        self.diag("8.14", t, "'restrict' niteleyicisi kullanılmış",
                                  "the 'restrict' qualifier is used")
                if t.s not in KEYWORDS:
                    self.ext(t, t.s)
            base = Type("ptr", frozenset(q), to=base)
        return base

    def declarator(self, base, abstract=False):
        """Returns (type, name token or None, prototype scope or None)."""
        while self.cur.s in ATTR or self.cur.s in EXT_SKIP:
            if self.cur.s in ATTR:
                self.attribute()
            else:
                self.ext(self.next(), "calling convention")
        base = self.pointer(base)
        while self.cur.s in ATTR:
            self.attribute()
        if self.at("(") and self.nested_declarator(abstract):
            self.next()
            inner = self.i
            depth = 1
            while depth:
                t = self.next()
                if t.k == "eof":
                    raise ParseError(t, "kapanmamış parantez", "unbalanced parenthesis")
                if t.k == "op":
                    depth += (t.s == "(") - (t.s == ")")
            ty, _ = self.suffix(base)
            end = self.i
            self.i = inner
            ty, nm, sc = self.declarator(ty, abstract)
            self.expect(")")
            self.i = end
            return ty, nm, sc
        nm = None
        if self.cur.k == "id" and self.cur.s not in KEYWORDS:
            nm = self.next()
        elif not abstract:
            self.ident()
        ty, sc = self.suffix(base, nm)
        return ty, nm, sc

    def nested_declarator(self, abstract):
        n = self.peek()
        if n.s in ("*", "(", "^", "[") or n.s in ATTR or n.s in EXT_SKIP:
            return True
        if n.k == "id":
            if n.s in KEYWORDS:
                return False
            return not (abstract and self.is_typename(n))
        return False

    def suffix(self, base, nm=None):
        if self.at("["):
            br = self.next()
            static, q = None, set()
            while self.at("static") or self.cur.s in QUALS:
                t = self.next()
                if t.s == "static":
                    static = t
                else:
                    q.add(QUALS[t.s])
            n, dim = None, None
            if self.at("*") and self.peek().s == "]":
                self.next()
                n = "vla"
            elif not self.at("]"):
                dim = self.assignment()
                if isinstance(dim.cv, int) and dim.ice:
                    n = dim.cv
                    if n < 0 or (n == 0 and self.scope.kind != "x"):
                        if n < 0:
                            self.error(dim.tok, "dizi boyutu negatif", "negative array size")
                            n = 1
                        else:
                            self.ext(dim.tok, "zero-length array")
                else:
                    n = "vla"
                    if self.scope.kind == "file":
                        self.error(dim.tok, "dosya kapsamında dizi boyutu sabit olmalı",
                                   "array size at file scope is not constant")
            self.expect("]")
            inner, _ = self.suffix(base)
            if inner.k == "func":
                self.error(br, "fonksiyon dizisi bildirilemez", "array of functions")
                inner = ptr(inner)
            elif inner.k == "void":
                self.error(br, "void dizisi bildirilemez", "array of void")
                inner = T.INT
            ty = Type("array", to=inner, n=n)
            if n == "vla":
                self.vlas.append((br, self.scope.kind, dim))
            ty_info = (static, frozenset(q), dim)
            self.last_dim = ty_info
            if static is not None:
                self.fields_static.append(static)
            return ty, None
        if self.at("("):
            op = self.next()
            sc = self.push("proto", op)
            params, variadic, proto = self.params()
            self.expect(")")
            self.pop()
            while self.cur.s in ATTR:
                self.attribute(self.fattr)
            ret, _ = self.suffix(base)
            if ret.k in ("func", "array"):
                self.error(op, "fonksiyon dizi/fonksiyon döndüremez",
                           "function returning a function or an array")
                ret = T.INT
            ty = Type("func", to=ret, params=params, variadic=variadic, proto=proto)
            return ty, sc
        return base, None

    fattr = {}

    def params(self):
        if self.at(")"):
            return [], False, False
        if self.at("void") and self.peek().s == ")":
            self.next()
            return [], False, True
        if self.cur.k == "id" and not self.is_decl_start() and self.cur.s not in KEYWORDS \
                and self.peek().s in (",", ")"):
            ps = []                                     # K&R identifier list
            while True:
                t = self.ident()
                p = Param(t.s, T.INT, t)
                p.sym = self.param_symbol(p)
                ps.append(p)
                if not self.accept(","):
                    break
            return ps, False, False
        ps = []
        while True:
            if self.accept("..."):
                return ps, True, True
            sp = self.specifiers()
            if sp["implicit"]:
                self.diag("8.1", self.cur, "parametre tipi açıkça belirtilmemiş",
                          "the type of the parameter is not explicit")
            self.last_dim = (None, frozenset(), None)
            tok = self.cur
            ty, nm, _ = self.declarator(sp["type"], True)
            while self.cur.s in ATTR:
                self.attribute()
            decl, static = ty, None
            if ty.k == "array":
                static = self.last_dim[0]
                ty = Type("ptr", self.last_dim[1], to=ty.to)
            elif ty.k == "func":
                ty = ptr(ty)
            p = Param(nm.s if nm else None, ty, nm or sp["tok"], decl, static)
            if ty.k == "void":
                self.error(p.tok, "parametre 'void' tipinde olamaz", "a parameter cannot have type void")
                p.type = T.INT
            if nm:
                p.sym = self.param_symbol(p)
            ps.append(p)
            if not self.accept(","):
                return ps, False, True

    def param_symbol(self, p):
        s = Symbol(p.name, "param", p.type, p.tok, scope=self.scope)
        s.param = p
        if p.name in self.scope.names:
            self.error(p.tok, "'%s' parametresi tekrar bildirilmiş" % p.name,
                       "duplicate parameter '%s'" % p.name)
        self.scope.names[p.name] = s
        self.symbols.append(s)
        return s

    def type_name(self):
        sp = self.specifiers()
        if sp["implicit"]:
            raise ParseError(self.cur, "tip adı bekleniyordu, '%s' bulundu" % self.cur.s,
                             "expected a type name but found '%s'" % self.cur.s)
        n = len(self.vlas)
        ty, nm, _ = self.declarator(sp["type"], True)
        if nm:
            raise ParseError(nm, "tip adında tanımlayıcı olamaz", "unexpected identifier in a type name")
        self.exprs_types.append((ty, sp["tok"]))
        self.type_dims = [v[2] for v in self.vlas[n:] if v[2] is not None]
        return ty

    def declaration(self, external=False):
        self.fattr = {}
        start = self.cur
        sp = self.specifiers()
        base = sp["type"]
        node = Node("Decl", start, decls=[], sp=sp)
        sp["decl"] = node
        if self.at(";"):
            self.next()
            if sp["implicit"]:
                raise ParseError(start, "beklenmeyen '%s'" % start.s, "unexpected '%s'" % start.s)
            if sp["tagdecl"] is None and not base.is_record and base.k != "enum":
                self.error(start, "bildirim hiçbir şey bildirmiyor", "declaration does not declare anything")
            return node
        if sp["implicit"] and sp["storage"] is None and not sp["q"]:
            nx = self.peek()
            if not external or not (self.cur.k == "id" and nx.s == "(") and not (
                    self.cur.s == "*" or nx.s in ("=", ";", "[")):
                got = self.cur.s or "EOF"
                raise ParseError(self.cur, "bildirim bekleniyordu, '%s' bulundu" % got,
                                 "expected a declaration but found '%s'" % got)
        first = True
        while True:
            nv = len(self.vlas)
            tok0 = self.cur
            ty, nm, psc = self.declarator(base)
            dims = [v[2] for v in self.vlas[nv:] if v[2] is not None and v[1] != "proto"]
            if sp["implicit"]:
                self.diag("8.1", nm, "'%s' için tip açıkça belirtilmemiş (örtük int)" % nm.s,
                          "the type of '%s' is not explicit (implicit int)" % nm.s)
            for v in self.vlas[nv:]:
                if ty.k == "array" and v[1] in ("block", "func"):
                    self.diag("18.8", nm, "'%s' değişken uzunluklu dizi (VLA)" % nm.s,
                              "'%s' is a variable-length array" % nm.s)
                    break
            while self.cur.s in ASM or self.cur.s in ATTR:
                if self.cur.s in ASM:
                    self.ext(self.next(), "asm label")
                    self.skip_parens()
                else:
                    self.attribute(self.fattr)
            if first and external and ty.k == "func" and sp["storage"] != "typedef" and (
                    self.at("{") or (not ty.proto and ty.params and self.is_decl_start())):
                return self.function(sp, ty, nm, psc, start)
            first = False
            if sp["storage"] == "typedef":
                self.typedef(ty, nm, sp)
                if self.at("="):
                    raise ParseError(self.cur, "typedef ilklendirilemez", "a typedef cannot be initialised")
            else:
                node.decls.append(self.variable(ty, nm, sp, external, dims))
            if not self.accept(","):
                break
        self.expect(";")
        return node

    def typedef(self, ty, nm, sp):
        old = self.scope.names.get(nm.s)
        ty0 = ty
        s = Symbol(nm.s, "typedef", ty0, nm, storage="typedef", scope=self.scope)
        s.func = self.func
        s.plain = sp["plain"] and not nm.file.system
        if ty.k in ("struct", "union", "enum") and not ty.alias:
            ty.tag.typedefs.append(nm.s)
            s.tag_name = ty.tag.name
        if old is not None and old.kind == "typedef" and T.same(old.type, ty, True, True):
            self.ext(nm, "typedef '%s' redefinition" % nm.s)
            old.decls.append(Decln(nm, ty, "typedef", False, False, False, self.func is not None))
            self.symbols.append(s)
            return
        self.declare(s, nm)
        s.decls.append(Decln(nm, ty, "typedef", False, True, False, self.func is not None))

    def variable(self, ty, nm, sp, external, dims):
        st = sp["storage"]
        name = nm.s
        prev = self.scope.find(name)
        isf = ty.k == "func"
        if external:
            linkage = "internal" if st == "static" else "external"
            if (st == "extern" or (isf and st is None)) and prev and prev.linkage == "internal":
                linkage = "internal"
        elif st == "extern" or isf:
            linkage = prev.linkage if prev and prev.linkage != "none" else "external"
        else:
            linkage = "none"
        if external and st in ("auto", "register"):
            self.error(sp["storage_tok"], "dosya kapsamında '%s' kullanılamaz" % st,
                       "'%s' is not allowed at file scope" % st)
        if ty.k == "void":
            self.error(nm, "'%s' void tipinde bildirilemez" % name, "'%s' declared with type void" % name)
            ty = T.INT
        sym = self.scope.names.get(name)
        if sym is None and linkage != "none":
            # an inner extern declaration denotes the same entity
            fs = self.file_scope.names.get(name)
            if fs is not None and fs.linkage != "none":
                sym = fs
                self.scope.names[name] = fs
        new = sym is None or sym.linkage == "none" or linkage == "none" or sym.kind not in ("var", "func")
        if new:
            sym = Symbol(name, "func" if isf else "var", ty, nm, st, linkage, self.scope)
            sym.func = None if external else self.func
            self.declare(sym, nm)
        else:
            if not T.same(sym.type, ty, True, True):
                self.error(nm, "'%s' için çelişen tipler: '%s' ve '%s'" % (name, sym.type, ty),
                           "conflicting types for '%s': '%s' and '%s'" % (name, sym.type, ty))
            elif st == "static" and sym.linkage == "external":
                self.error(nm, "'%s' önce harici bağlantılı bildirilmiş, sonra static" % name,
                           "static declaration of '%s' follows a non-static one" % name)
            if sym.type.k == "array" and sym.type.n is None and ty.k == "array":
                sym.type = ty
            elif isf and not sym.type.proto and ty.proto:
                sym.type = ty
        sym.noreturn = sym.noreturn or bool(sp.get("noreturn") or self.fattr.get("noreturn"))
        sym.inline = sym.inline or sp["inline"]
        node = Node("Var", nm, sym=sym, vtype=ty, init=None, dims=dims, storage=st, external=external)
        if self.at("="):
            self.next()
            node.init = init = self.initializer(ty)
            if st == "extern" and not external:
                self.error(nm, "blok kapsamındaki extern bildirim ilklendirilemez",
                           "a block-scope extern declaration cannot be initialised")
            if ty.k == "array" and ty.n is None:
                n = self.init_len(ty, init)
                ty = ty.copy(n=n, alias=None)
                sym.type = node.vtype = ty
                node.deduced = True
            self.bind_top(ty, init)
            if external or st == "static":
                self.check_static_init(init)
        elif not isf and st != "extern":
            incomplete = not ty.complete and ty.k != "enum"
            if incomplete and not (external and ty.k == "array"):
                if not (external and ty.is_record):
                    self.error(nm, "'%s' tamamlanmamış tipte" % name, "'%s' has an incomplete type" % name)
        is_def = not isf and (node.init is not None or (st != "extern"))
        tentative = external and not isf and node.init is None and st != "extern"
        d = Decln(nm, ty, st, sp["inline"], is_def, tentative, not external, node.init)
        d_prev = any(x.is_def and not x.tentative for x in sym.decls)
        if is_def and not tentative and d_prev and linkage != "none":
            self.error(nm, "'%s' birden fazla kez tanımlanmış" % name, "redefinition of '%s'" % name)
        sym.decls.append(d)
        node.decln = d
        return node

    def check_static_init(self, init):
        for n in init.walk():
            if n.kind in ("Call", "Assign", "IncDec") and not self._in_sizeof(init, n):
                self.error(n.tok, "statik nesnenin ilk değeri sabit değil",
                           "initialiser of a static object is not constant")
                return
            if n.kind == "Id" and n.sym is not None and n.sym.kind in ("var", "param") \
                    and n.type.is_scalar and n.type.k != "unknown" and not self._address_ctx(init, n):
                self.error(n.tok, "statik nesnenin ilk değeri sabit değil",
                           "initialiser of a static object is not constant")
                return

    def _in_sizeof(self, root, node):
        return any(s.kind == "SizeofE" and any(x is node for x in s.walk()) for s in root.walk())

    def _address_ctx(self, root, node):
        for s in root.walk():
            if (s.kind == "SizeofE" or (s.kind == "Unary" and s.op == "&")) and any(
                    x is node for x in s.walk()):
                return True
        return False

    def function(self, sp, ty, nm, psc, start):
        st = sp["storage"]
        if not ty.proto and ty.params:                      # K&R parameter declarations
            byname = {p.name: p for p in ty.params}
            self.scope = psc
            while not self.at("{"):
                dsp = self.specifiers()
                while True:
                    dt, dn, _ = self.declarator(dsp["type"])
                    p = byname.get(dn.s)
                    if p is None:
                        self.error(dn, "'%s' bir parametre değil" % dn.s, "'%s' is not a parameter" % dn.s)
                    else:
                        p.decl_type = dt
                        p.type = p.sym.type = decay(dt)
                    if not self.accept(","):
                        break
                self.expect(";")
            self.scope = self.file_scope
        prev = self.file_scope.names.get(nm.s)
        linkage = "internal" if st == "static" or (prev and prev.linkage == "internal") else "external"
        if prev is not None and prev.kind == "func":
            sym = prev
            if not T.same(prev.type, ty):
                self.error(nm, "'%s' tanımı önceki bildirimle uyuşmuyor" % nm.s,
                           "definition of '%s' conflicts with its declaration" % nm.s)
            if sym.body is not None:
                self.error(nm, "'%s' birden fazla kez tanımlanmış" % nm.s, "redefinition of '%s'" % nm.s)
            if ty.proto or not sym.type.proto:
                sym.type = ty
        else:
            sym = Symbol(nm.s, "func", ty, nm, st, linkage, self.file_scope)
            self.declare(sym, nm)
        sym.noreturn = sym.noreturn or bool(sp.get("noreturn") or self.fattr.get("noreturn"))
        sym.inline = sym.inline or sp["inline"]
        sym.linkage = linkage
        sym.def_tok = nm
        sym.decls.append(Decln(nm, ty, st, sp["inline"], True, False, False))
        fn = Node("Func", nm, sym=sym, ftype=ty, body=None, labels={}, gotos=[], start=start,
                  params=[p.sym for p in ty.params if p.sym], returns=[])
        for p in ty.params:
            if p.sym:
                p.sym.func = sym
            elif ty.proto:
                self.error(p.tok, "fonksiyon tanımında parametre adı eksik",
                           "parameter name omitted in a function definition")
            if not p.type.complete and p.type.k != "enum":
                self.error(p.tok, "parametrenin tipi tamamlanmamış", "parameter has incomplete type")
        self.func, self.labels = sym, fn
        psc.kind = "func"
        self.scope = psc
        name_obj = Symbol("__func__", "var", Type("array", to=T.CHAR.with_q(frozenset(["const"])),
                                                 n=len(nm.s) + 1), nm, "static", "none", psc)
        name_obj.func_name = nm.s
        psc.names.setdefault("__func__", name_obj)
        fn.body = self.compound(False)
        fn.end = self.t[self.i - 1]
        for g in fn.gotos:
            if g.name not in fn.labels:
                self.error(g.tok, "'%s' etiketi tanımlı değil" % g.name, "label '%s' is not defined" % g.name)
        sym.body = fn
        self.scope, self.func, self.labels = self.file_scope, None, None
        return fn

    # -- initialisers --------------------------------------------------------------
    def initializer(self, ty):
        if not self.at("{"):
            return self.assignment()
        t = self.next()
        node = Node("InitList", t, items=[], vals=[], type=ty)
        while not self.at("}"):
            des = []
            while self.at("[") or self.at("."):
                x = self.next()
                if x.s == "[":
                    e = self.conditional()
                    if self.at("..."):
                        self.ext(self.next(), "range designator")
                        self.conditional()
                    self.expect("]")
                    if not isinstance(e.cv, int):
                        self.error(e.tok, "dizi belirteci sabit değil", "array designator is not constant")
                    des.append(e.cv if isinstance(e.cv, int) else 0)
                else:
                    des.append(self.ident().s)
            if des:
                self.expect("=")
            v = self.initializer(None)
            node.items.append((des, v))
            node.vals.append(v)
            if not self.accept(","):
                break
        if not node.items:
            self.ext(t, "empty initialiser braces")
        self.expect("}")
        return node

    @staticmethod
    def is_str_array(t):
        return t.k == "array" and t.to.k in ("char", "schar", "uchar", "int", "ushort")

    def init_len(self, ty, init):
        if init.kind == "Str":
            return init.type.n
        if init.kind != "InitList":
            return 1
        if len(init.items) == 1 and init.items[0][1].kind == "Str" and self.is_str_array(ty):
            return init.items[0][1].type.n
        # count top-level elements, taking brace elision into account
        big = ty.copy(n=1 << 40, alias=None)
        saved = self.errors[:]
        self.bind_top(big, init, True)
        self.errors = saved
        idx = [b[0] for b in init.info["elems"]]
        return max(idx) + 1 if idx else 0

    def bind_top(self, ty, init, dry=False):
        """Associate every initialiser expression with the sub-object it initialises."""
        self.binds = []
        if init.kind == "InitList":
            self.fill(ty, init, ())
        else:
            if ty.k == "array" and not (init.kind == "Str" and self.is_str_array(ty)):
                self.error(init.tok, "dizi, süslü parantezli liste ile ilklendirilmeli",
                           "an array must be initialised with a brace-enclosed list")
            self.bind((), ty, init)
        if not dry:
            for _, t, e in self.binds:
                self.check_assign(t, e, e.tok, "init")
        init.binds = self.binds

    def bind(self, path, ty, e):
        self.binds.append((path, ty, e))

    def child(self, t, idx):
        if t.k == "array":
            if t.n not in (None, "vla") and idx >= t.n:
                return None
            return t.to
        fs = [f for f in t.tag.fields if f.name or f.type.is_record]
        if t.k == "union" and idx > 0 and not self.union_any:
            return None
        return fs[idx].type if idx < len(fs) else None

    union_any = False

    def key(self, t, idx):
        if t.k == "array":
            return idx
        return [f for f in t.tag.fields if f.name or f.type.is_record][idx]

    def fill(self, t, il, path):
        il.type = t
        il.info = info = {"elems": [], "elided": [], "zero": False, "str": False}
        if t.k == "unknown":
            return
        if t.k not in ("array", "struct", "union"):
            if len(il.items) != 1:
                self.error(il.tok, "skaler nesne tek bir değerle ilklendirilmeli",
                           "a scalar needs exactly one initialiser")
            if il.items:
                v = il.items[0][1]
                if v.kind == "InitList":
                    self.fill(t, v, path)
                else:
                    self.bind(path, t, v)
            return
        if self.is_str_array(t) and len(il.items) == 1 and il.items[0][1].kind == "Str" \
                and not il.items[0][0]:
            info["str"] = True
            self.bind(path, t, il.items[0][1])
            return
        if len(il.items) == 1 and not il.items[0][0]:
            v = il.items[0][1]
            if v.kind == "Num" and v.cv == 0 and isinstance(v.cv, int):
                info["zero"] = True
        idx, i, items = 0, 0, il.items
        while i < len(items):
            des, v = items[i]
            sub, p = None, path
            if des:
                d = des[0]
                if isinstance(d, int) != (t.k == "array"):
                    self.error(v.tok, "belirteç nesnenin tipiyle uyuşmuyor",
                               "designator does not match the object type")
                    return
                if t.k != "array":
                    names = [f.name for f in t.tag.fields if f.name or f.type.is_record]
                    if d not in names:
                        self.error(v.tok, "'%s' adlı üye yok" % d, "no member named '%s'" % d)
                        return
                    d = names.index(d)
                idx = d
            self.union_any = bool(des)
            sub = self.child(t, idx)
            self.union_any = False
            if sub is None:
                self.error(v.tok, "fazla ilk değer verilmiş", "too many initialisers")
                return
            p = path + (self.key(t, idx),)
            info["elems"].append((idx, bool(des), v.tok))
            if len(des) > 1:
                for d in des[1:]:
                    if sub.k == "array" and isinstance(d, int):
                        p, sub = p + (d,), sub.to
                    elif sub.is_record and isinstance(d, str):
                        f = self.field(sub, d)
                        if f is None:
                            return
                        p, sub = p + (f,), f.type
            i = self.consume(sub, p, items, i, info)
            idx += 1

    def consume(self, sub, path, items, i, info):
        v = items[i][1]
        if v.kind == "InitList":
            self.fill(sub, v, path)
            return i + 1
        if self.is_str_array(sub) and v.kind == "Str":
            self.bind(path, sub, v)
            return i + 1
        if sub.k in ("array", "struct", "union") and not (v.type.is_record and T.same(v.type, sub)):
            if not info["zero"]:
                info["elided"].append(v.tok)
            k, first = 0, True
            while i < len(items) and (first or not items[i][0]):
                c = self.child(sub, k)
                if c is None or k > 1 << 20:
                    break
                i = self.consume(c, path + (self.key(sub, k),), items, i, info)
                k, first = k + 1, False
            return max(i, i + (1 if first else 0))
        self.bind(path, sub, v)
        return i + 1

    # -- statements ------------------------------------------------------------------
    def compound(self, scoped=True):
        t = self.expect("{")
        if scoped:
            self.push("block", t)
        node = Node("Compound", t, items=[])
        while not self.at("}"):
            if self.cur.k == "eof":
                self.expect("}")
            node.items.append(self.block_item())
        node.end = self.next()
        node.items = [x for x in node.items if x is not None]
        if scoped:
            self.pop()
        return node

    def block_item(self):
        if self.at("_Static_assert"):
            return self.static_assert()
        if self.is_decl_start():
            return self.declaration()
        return self.statement()

    def cond_expr(self):
        self.expect("(")
        e = self.expr()
        self.scalar(e)
        self.expect(")")
        return e

    def statement(self):
        t = self.cur
        s = t.s
        if t.k == "op":
            if s == "{":
                return self.compound()
            if s == ";":
                self.next()
                return Node("Null", t)
        elif t.k == "id":
            m = getattr(self, "st_" + s, None) if s in KEYWORDS else None
            if m:
                return m(self.next())
            if s in ASM:
                return self.asm()
            if self.peek().s == ":" and s not in KEYWORDS:
                self.next()
                self.next()
                if s in self.labels.labels:
                    self.error(t, "'%s' etiketi tekrar tanımlanmış" % s, "duplicate label '%s'" % s)
                node = Node("Label", t, name=s, body=None)
                self.labels.labels[s] = node
                while self.cur.s in ATTR:
                    self.attribute()
                node.body = self.after_label()
                return node
        e = self.expr()
        self.expect(";")
        return Node("ExprStmt", e.tok, e=e, first=t)

    def after_label(self):
        if self.at("}"):
            self.error(self.cur, "etiketten sonra deyim gerekli", "a label must be followed by a statement")
            return Node("Null", self.cur)
        if self.is_decl_start():
            self.error(self.cur, "etiketten sonra bildirim gelemez (C99)",
                       "a label cannot be followed by a declaration (C99)")
            return self.declaration()
        return self.statement()

    def scoped(self, f, *a):
        self.push("block", self.cur)
        try:
            return f(*a)
        finally:
            self.pop()

    def st_if(self, t):
        n = Node("If", t, c=self.cond_expr(), t=None, f=None, els=None)
        n.t = self.scoped(self.statement)
        if self.at("else"):
            n.els = self.next()
            n.f = self.scoped(self.statement)
        return n

    def st_switch(self, t):
        n = Node("Switch", t, c=self.cond_expr(), body=None, cases=[], default=None)
        if not n.c.type.is_int and n.c.type.k != "unknown":
            self.error(n.c.tok, "switch ifadesi tamsayı tipinde olmalı",
                       "the switch expression must have integer type")
        old, self.cur_switch = getattr(self, "cur_switch", None), n
        self.switch += 1
        n.body = self.scoped(self.statement)
        self.switch -= 1
        self.cur_switch = old
        return n

    def st_case(self, t):
        e = self.conditional()
        e2 = None
        if self.at("..."):
            self.ext(self.next(), "case range")
            e2 = self.conditional()
        self.expect(":")
        n = Node("Case", t, e=e, e2=e2, body=None)
        if not self.switch:
            self.error(t, "'case' switch dışında", "'case' outside a switch")
        else:
            if e.type.k == "unknown":
                pass
            elif not isinstance(e.cv, int):
                self.error(e.tok, "case etiketi tamsayı sabiti değil",
                           "the case label is not an integer constant")
            elif any(c.e.cv == e.cv for c in self.cur_switch.cases):
                self.error(e.tok, "aynı case değeri tekrarlanmış: %s" % e.cv,
                           "duplicate case value %s" % e.cv)
            self.cur_switch.cases.append(n)
        n.body = self.after_label()
        return n

    def st_default(self, t):
        self.expect(":")
        n = Node("Default", t, body=None)
        if not self.switch:
            self.error(t, "'default' switch dışında", "'default' outside a switch")
        else:
            if self.cur_switch.default is not None:
                self.error(t, "birden fazla 'default' etiketi", "multiple 'default' labels")
            self.cur_switch.default = n
        n.body = self.after_label()
        return n

    def body(self):
        self.loop += 1
        try:
            return self.scoped(self.statement)
        finally:
            self.loop -= 1

    def st_while(self, t):
        n = Node("While", t, c=self.cond_expr(), body=None)
        n.body = self.body()
        return n

    def st_do(self, t):
        n = Node("Do", t, body=self.body(), c=None)
        n.while_tok = self.expect("while")
        n.c = self.cond_expr()
        self.expect(";")
        return n

    def st_for(self, t):
        self.expect("(")
        self.push("block", t)
        n = Node("For", t, init=None, c=None, step=None, body=None)
        if self.is_decl_start():
            n.init = self.declaration()
        elif not self.accept(";"):
            n.init = self.expr()
            self.expect(";")
        if not self.at(";"):
            n.c = self.expr()
            self.scalar(n.c)
        self.expect(";")
        if not self.at(")"):
            n.step = self.expr()
        self.expect(")")
        n.body = self.body()
        self.pop()
        return n

    def st_goto(self, t):
        if self.at("*"):
            self.ext(t, "computed goto")
            self.next()
            self.expr()
            self.expect(";")
            return Node("Null", t)
        nm = self.ident()
        self.expect(";")
        n = Node("Goto", t, name=nm.s)
        self.labels.gotos.append(n)
        return n

    def st_break(self, t):
        self.expect(";")
        if not self.loop and not self.switch:
            self.error(t, "'break' döngü ya da switch dışında", "'break' outside a loop or switch")
        return Node("Break", t)

    def st_continue(self, t):
        self.expect(";")
        if not self.loop:
            self.error(t, "'continue' döngü dışında", "'continue' outside a loop")
        return Node("Continue", t)

    def st_return(self, t):
        n = Node("Return", t, e=None)
        ret = self.func.type.to
        if not self.at(";"):
            n.e = self.expr()
            if ret.k == "void":
                self.error(n.e.tok, "void fonksiyon değer döndürüyor", "a void function returns a value")
            else:
                self.check_assign(ret, n.e, n.e.tok, "return")
        self.expect(";")
        self.labels.returns.append(n)
        return n

    # -- expressions ---------------------------------------------------------------------
    def expr(self):
        e = self.assignment()
        while self.at(","):
            t = self.next()
            r = self.assignment()
            e = Node("Binary", t, op=",", l=e, r=r, type=decay(r.type))
        return e

    def assignment(self):
        l = self.conditional()
        t = self.cur
        if t.k == "op" and t.s in ASSIGN:
            self.next()
            r = self.assignment()
            n = Node("Assign", t, op=t.s, l=l, r=r, type=l.type.unq())
            self.modifiable(l, t)
            if t.s == "=":
                self.check_assign(l.type, r, t, "assign")
            elif l.type.k == "ptr":
                if t.s not in ("+=", "-=") or not (r.type.is_int or r.type.k == "unknown"):
                    self.error(t, "'%s' işleci gösterici için geçersiz" % t.s,
                               "invalid pointer operand of '%s'" % t.s)
            elif not self.arith(l, r):
                self.error(t, "'%s' işlecinin işlenenleri geçersiz" % t.s,
                           "invalid operands of '%s'" % t.s)
            return n
        return l

    @staticmethod
    def arith(*es):
        return all(decay(e.type).is_arith or e.type.k == "unknown" for e in es)

    def lvalue(self, e):
        return (e.kind in ("Index", "Str", "CompoundLit") or (e.kind == "Unary" and e.op == "*")
                or (e.kind == "Id" and (e.sym is None or e.sym.kind in ("var", "param")))
                or (e.kind == "Member" and (e.arrow or self.lvalue(e.e))))

    def modifiable(self, e, tok):
        if not self.lvalue(e) or e.type.k in ("array", "func"):
            self.error(tok, "atamanın sol tarafı değiştirilebilir bir nesne değil",
                       "the assigned expression is not a modifiable lvalue")
        elif "const" in e.type.q or (e.type.is_record and any(
                "const" in f.type.q for f in e.type.tag.fields)):
            self.error(tok, "const nitelikli nesne değiştiriliyor", "a const-qualified object is modified")

    def scalar(self, e):
        t = decay(e.type)
        if not t.is_scalar and t.k != "unknown":
            self.error(e.tok, "skaler tipte bir ifade gerekli", "an expression of scalar type is required")

    @staticmethod
    def null_const(e):
        """Integer constant expression 0, or such an expression cast to void *."""
        if e.kind == "Cast" and e.type.k == "ptr" and e.type.to.k == "void" and not e.type.to.q:
            return e.e.ice and e.e.cv == 0
        return bool(e.ice and e.cv == 0 and e.type.is_int)

    def check_assign(self, to, e, tok, ctx):
        """Constraints of simple assignment (C99 6.5.16.1)."""
        ft = decay(e.type)
        if to.k == "unknown" or ft.k == "unknown" or to.k == "va_list":
            return
        if to.k == "array":
            if e.kind == "Str" and to.n not in (None, "vla") and to.n < e.type.n - 1:
                self.error(tok, "dizgi dizi için çok uzun", "string literal is too long for the array")
            return
        bad = False
        if to.is_arith:
            bad = not ft.is_arith and not (to.k == "bool" and ft.is_ptr)
        elif to.is_record:
            bad = not T.same(to, ft)
        elif to.is_ptr:
            if ft.is_ptr:
                a, b = to.to, ft.to
                if self.null_const(e):
                    return
                if a.k == "void" or b.k == "void":
                    if (a.k == "func") or (b.k == "func"):
                        bad = True
                elif not T.same(a, b):
                    bad = True
                if not bad and b.q - a.q and a.k != "func":
                    self.error(tok, "gösterici dönüşümü '%s' niteleyicisini düşürüyor"
                               % " ".join(sorted(b.q - a.q)),
                               "implicit pointer conversion discards '%s'" % " ".join(sorted(b.q - a.q)))
                    return
            else:
                bad = not self.null_const(e)
        if bad:
            self.error(tok, "uyumsuz tipler: '%s' <- '%s'" % (to, ft),
                       "incompatible types: '%s' <- '%s'" % (to, ft))

    def conditional(self):
        c = self.binary(4)
        if not self.at("?"):
            return c
        t = self.next()
        self.scalar(c)
        if self.at(":"):
            self.ext(t, "?: with omitted operand")
            a = c
        else:
            a = self.expr()
        self.expect(":")
        b = self.conditional()
        ta, tb = decay(a.type), decay(b.type)
        if ta.is_arith and tb.is_arith:
            ty = T.usual(ta, tb, self.pf)
        elif ta.is_ptr and (self.null_const(b) or tb.k == "unknown"):
            ty = ta
        elif tb.is_ptr and (self.null_const(a) or ta.k == "unknown"):
            ty = tb
        elif ta.is_ptr and tb.is_ptr:
            q = ta.to.q | tb.to.q
            if ta.to.k == "void" or tb.to.k == "void":
                ty = ptr(T.VOID.with_q(q))
            else:
                ty = ptr(ta.to.with_q(q)) if ta.to.k != "func" else ta
                if not T.same(ta.to, tb.to):
                    self.error(t, "?: işlenenlerinin tipleri uyumsuz", "incompatible operands of ?:")
        else:
            ty = ta
            if ta.k != tb.k and "unknown" not in (ta.k, tb.k) or (ta.is_record and not T.same(ta, tb)):
                self.error(t, "?: işlenenlerinin tipleri uyumsuz", "incompatible operands of ?:")
        n = Node("Cond", t, c=c, a=a, b=b, type=ty.unq())
        if c.cv is not None:
            v = a if c.cv else b
            if v.cv is not None:
                n.cv = self.conv(v.cv, n.type)
                n.ice = c.ice and a.ice and b.ice
        return n

    def binary(self, lo):
        l = self.cast()
        while True:
            t = self.cur
            p = PREC.get(t.s) if t.k == "op" else None
            if p is None or p < lo:
                return l
            self.next()
            r = self.binary(p + 1)
            l = self.mk_binary(t, t.s, l, r)

    def mk_binary(self, t, op, l, r):
        a, b = decay(l.type), decay(r.type)
        n = Node("Binary", t, op=op, l=l, r=r)
        bad = False
        unk = "unknown" in (a.k, b.k)
        if op in ("&&", "||"):
            n.type = T.INT
            bad = not (a.is_scalar and b.is_scalar)
        elif op in ("==", "!=", "<", ">", "<=", ">="):
            n.type = T.INT
            if a.is_arith and b.is_arith:
                pass
            elif a.is_ptr and b.is_ptr:
                bad = not (T.same(a.to, b.to, False) or (op in ("==", "!=") and (
                    a.to.k == "void" or b.to.k == "void")))
                bad = bad and not (self.null_const(l) or self.null_const(r))
            else:
                bad = not ((a.is_ptr and self.null_const(r)) or (b.is_ptr and self.null_const(l)))
        elif op in ("<<", ">>"):
            n.type = T.promote(a, self.pf)
            bad = not (a.is_int and b.is_int)
        elif op in ("&", "|", "^", "%"):
            bad = not (a.is_int and b.is_int)
            n.type = T.usual(a, b, self.pf) if not bad else T.INT
        elif a.is_arith and b.is_arith:
            n.type = T.usual(a, b, self.pf)
        elif op == "+" and ((a.is_ptr and b.is_int) or (a.is_int and b.is_ptr)):
            n.type = (a if a.is_ptr else b).unq()
        elif op == "-" and a.is_ptr and b.is_int:
            n.type = a.unq()
        elif op == "-" and a.is_ptr and b.is_ptr:
            n.type = Type(self.pf.ptrdiff_t)
            bad = not T.same(a.to, b.to, False)
        else:
            bad, n.type = True, T.INT
        if unk:
            if op not in ("&&", "||", "==", "!=", "<", ">", "<=", ">="):
                n.type = T.UNKNOWN
            return n
        if bad:
            self.error(t, "'%s' işlecinin işlenenleri geçersiz ('%s' ve '%s')" % (op, a, b),
                       "invalid operands of '%s' ('%s' and '%s')" % (op, a, b))
            return n
        self.fold(n, op, l, r, a, b)
        return n

    def conv(self, v, t):
        """Convert constant v to type t."""
        if t.is_float:
            return float(v)
        if t.k == "bool":
            return int(v != 0)
        if t.is_int:
            if isinstance(v, float):
                if v != v or v in (float("inf"), float("-inf")):
                    return 0
                v = int(v)
            bits = 8 * self.pf.size[t.k]
            v &= (1 << bits) - 1
            if self.pf.signed(t.k) and v >> (bits - 1):
                v -= 1 << bits
        return v

    def fold(self, n, op, l, r, a, b):
        x, y = l.cv, r.cv
        if op in ("&&", "||") and x is not None:
            if bool(x) == (op == "||"):
                n.cv, n.ice = int(bool(x)), l.ice and r.ice
                return
        if x is None or y is None or not (a.is_arith and b.is_arith):
            return
        n.ice = l.ice and r.ice
        if op in ("&&", "||"):
            n.cv = int(bool(y))
            return
        ct = T.usual(a, b, self.pf) if op not in ("<<", ">>") else n.type
        x = self.conv(x, ct)
        if op not in ("<<", ">>"):
            y = self.conv(y, ct)
        try:
            if op in ("==", "!=", "<", ">", "<=", ">="):
                n.cv = int({"==": x == y, "!=": x != y, "<": x < y, ">": x > y,
                            "<=": x <= y, ">=": x >= y}[op])
                return
            if op == "+":
                v = x + y
            elif op == "-":
                v = x - y
            elif op == "*":
                v = x * y
            elif op in ("/", "%"):
                if y == 0:
                    n.ice = False
                    n.div0 = True
                    return
                if isinstance(x, float):
                    v = x / y
                else:
                    q = abs(x) // abs(y) * (1 if (x < 0) == (y < 0) else -1)
                    v = q if op == "/" else x - q * y
            elif op in ("<<", ">>"):
                if not 0 <= y < 8 * self.pf.size[ct.k]:
                    n.ice = False
                    return
                v = x << y if op == "<<" else x >> y
            else:
                v = {"&": x & y, "|": x | y, "^": x ^ y}[op]
        except (OverflowError, ZeroDivisionError):
            return
        n.cv = self.conv(v, n.type)
        if n.cv != v and not isinstance(v, float):
            if self.pf.signed(n.type.k):
                n.overflow = True
            elif op in ("+", "-", "*", "<<"):
                n.wrap = True
        n.val_type = ct

    def cast(self):
        if self.at("(") and self.is_typename(self.peek()):
            t = self.next()
            ty = self.type_name()
            dims = self.type_dims
            self.expect(")")
            if self.at("{"):
                return self.postfix_rest(self.compound_literal(t, ty))
            e = self.cast()
            n = Node("Cast", t, e=e, type=ty.unq() if not ty.alias else ty.copy(q=T.NOQ), dims=dims)
            s = decay(e.type)
            if ty.k not in ("void", "unknown") and s.k != "unknown":
                if not (ty.is_scalar and s.is_scalar) or (ty.is_ptr and s.is_float) or (
                        ty.is_float and s.is_ptr):
                    self.error(t, "'%s' tipinden '%s' tipine dönüşüm geçersiz" % (s, ty),
                               "invalid cast from '%s' to '%s'" % (s, ty))
            if e.cv is not None and ty.is_arith and s.is_arith:
                n.cv = self.conv(e.cv, ty)
                n.ice = ty.is_int and (e.ice or e.kind == "Num")
            return n
        return self.unary()

    def compound_literal(self, t, ty):
        init = self.initializer(ty)
        if ty.k == "array" and ty.n is None:
            ty = ty.copy(n=self.init_len(ty, init), alias=None)
        self.bind_top(ty, init)
        return Node("CompoundLit", t, init=init, type=ty, static=self.scope.kind == "file")

    def unary(self):
        t = self.cur
        if t.k == "op":
            if t.s in ("++", "--"):
                self.next()
                e = self.unary()
                self.modifiable(e, t)
                return Node("IncDec", t, op=t.s, prefix=True, e=e, type=e.type.unq())
            if t.s in ("+", "-", "!", "~", "*", "&"):
                self.next()
                return self.mk_unary(t, self.cast())
            if t.s == "&&" and self.peek().k == "id":
                self.next()
                self.ident()
                self.ext(t, "address of label")
                return Node("Num", t, cv=1, type=ptr(T.VOID), text="1")
        elif t.k == "id":
            if t.s == "sizeof" or t.s in ("_Alignof", "__alignof__", "__alignof"):
                self.next()
                if t.s != "sizeof":
                    self.ext(t, t.s)
                    if t.s == "_Alignof":
                        self.diag("1.4", t, "C11 özelliği: _Alignof", "emergent C11 feature: _Alignof")
                st = Type(self.pf.size_t)
                if self.at("(") and self.is_typename(self.peek()):
                    self.next()
                    ty = self.type_name()
                    dims = self.type_dims
                    self.expect(")")
                    if self.at("{"):
                        e = self.postfix_rest(self.compound_literal(t, ty))
                        n = Node("SizeofE", t, e=e, type=st)
                        ty = e.type
                    else:
                        n = Node("SizeofT", t, of=ty, dims=dims, type=st)
                else:
                    e = self.unary()
                    ty = e.type
                    n = Node("SizeofE", t, e=e, type=st)
                if ty.k == "func" or (not ty.complete and ty.k not in ("enum", "unknown")
                                      and not (ty.k == "array" and ty.n == "vla")):
                    self.error(t, "sizeof tamamlanmamış tipe uygulanmış",
                               "sizeof applied to an incomplete type")
                    return n
                v = sizeof(ty, self.pf) if t.s == "sizeof" else T.alignof(ty, self.pf)
                if v is not None and ty.k != "unknown":
                    n.cv, n.ice = v, True
                return n
            if t.s in EXT_SKIP:
                self.ext(self.next(), t.s)
                return self.cast()
        return self.postfix()

    def mk_unary(self, t, e):
        op = t.s
        a = decay(e.type)
        n = Node("Unary", t, op=op, e=e)
        if a.k == "unknown":
            n.type = {"!": T.INT, "&": ptr(T.UNKNOWN)}.get(op, T.UNKNOWN)
            return n
        if op == "*":
            if not a.is_ptr:
                self.error(t, "gösterici olmayan ifadeye '*' uygulanmış",
                           "'*' applied to a non-pointer")
                n.type = T.UNKNOWN
            else:
                n.type = a.to
                if a.to.k == "void":
                    self.error(t, "'void *' doğrudan kullanılamaz", "dereferencing 'void *'")
                    n.type = T.UNKNOWN
        elif op == "&":
            if not self.lvalue(e) and e.type.k != "func":
                self.error(t, "'&' için bir nesne gerekli", "'&' needs an lvalue")
            if e.kind == "Member" and e.field is not None and e.field.bits is not None:
                self.error(t, "bit alanının adresi alınamaz", "cannot take the address of a bit-field")
            b = e
            while b.kind in ("Member", "Index"):
                if b.kind == "Member" and b.arrow or b.kind == "Index" and b.l.type.k != "array":
                    break
                b = b.e if b.kind == "Member" else b.l
            if b.kind == "Id" and b.sym is not None:
                b.sym.addr = True
                if b.sym.storage == "register":
                    self.error(t, "register nesnesinin adresi alınamaz",
                               "cannot take the address of a register object")
            n.type = ptr(e.type)
        elif op == "!":
            n.type = T.INT
            if not a.is_scalar:
                self.error(t, "'!' için skaler işlenen gerekli", "'!' needs a scalar operand")
            elif e.cv is not None:
                n.cv, n.ice = int(not e.cv), e.ice
        else:
            if not (a.is_int if op == "~" else a.is_arith):
                self.error(t, "'%s' işlecinin işleneni geçersiz" % op, "invalid operand of '%s'" % op)
                n.type = T.INT
                return n
            n.type = T.promote(a, self.pf)
            if e.cv is not None:
                v = self.conv(e.cv, n.type)
                w = {"+": v, "-": -v, "~": ~v if isinstance(v, int) else v}[op]
                n.cv, n.ice = self.conv(w, n.type), e.ice
                if n.cv != w and op == "-":
                    if self.pf.signed(n.type.k):
                        n.overflow = True
                    else:
                        n.wrap = True
        return n

    def postfix(self):
        return self.postfix_rest(self.primary())

    def field(self, ty, name):
        for f in ty.tag.fields:
            if f.name == name:
                return f
            if f.name is None and f.type.is_record:
                r = self.field(f.type, name)
                if r is not None:
                    return r
        return None

    def postfix_rest(self, e):
        while True:
            t = self.cur
            if t.k != "op":
                return e
            if t.s == "[":
                self.next()
                i = self.expr()
                self.expect("]")
                a, b = decay(e.type), decay(i.type)
                n = Node("Index", t, l=e, r=i)
                p = a if a.is_ptr else b
                if "unknown" in (a.k, b.k) and not p.is_ptr:
                    n.type = T.UNKNOWN
                elif not p.is_ptr or not (b if p is a else a).k in tuple(T.INT_RANK) + ("enum", "unknown"):
                    self.error(t, "indis işlenenleri geçersiz", "invalid operands of a subscript")
                    n.type = T.UNKNOWN
                else:
                    n.type = p.to
                e = n
            elif t.s == "(":
                e = self.call(e, self.next())
            elif t.s in (".", "->"):
                self.next()
                nm = self.ident()
                a = decay(e.type)
                n = Node("Member", nm, e=e, name=nm.s, arrow=t.s == "->", field=None, type=T.UNKNOWN)
                rec = a.to if t.s == "->" and a.is_ptr else (a if t.s == "." else None)
                if a.k == "unknown" or (rec is not None and rec.k == "unknown"):
                    pass
                elif rec is None or not rec.is_record:
                    self.error(nm, "'%s' için struct/union gerekli" % t.s, "'%s' needs a struct/union" % t.s)
                elif not rec.tag.complete:
                    self.error(nm, "'%s' tipi tamamlanmamış" % rec, "'%s' is incomplete" % rec)
                else:
                    f = self.field(rec, nm.s)
                    if f is None:
                        self.error(nm, "'%s' içinde '%s' üyesi yok" % (rec, nm.s),
                                   "'%s' has no member '%s'" % (rec, nm.s))
                    else:
                        n.field = f
                        n.type = f.type.with_q(rec.q)
                e = n
            elif t.s in ("++", "--"):
                self.next()
                self.modifiable(e, t)
                e = Node("IncDec", t, op=t.s, prefix=False, e=e, type=e.type.unq())
            else:
                return e

    def call(self, fn, t):
        args = []
        if not self.at(")"):
            while True:
                args.append(self.assignment())
                if not self.accept(","):
                    break
        self.expect(")")
        tok = fn.tok if fn.kind in ("Id", "Member") else t
        n = Node("Call", tok, fn=fn, args=args, type=T.UNKNOWN)
        if fn.kind == "Id" and fn.sym is None:
            if fn.name.startswith("__builtin_"):
                self.ext(fn.tok, fn.name)
            else:
                self.diag("17.3", fn.tok, "'%s' fonksiyonu bildirilmeden çağrılmış" % fn.name,
                          "function '%s' is called without a declaration" % fn.name)
            n.type = T.INT if not self.missing_headers else T.UNKNOWN
            fn.implicit = True
            return n
        ft = fn.type
        if ft.k == "ptr" and ft.to.k == "func":
            ft = ft.to
        if ft.k == "unknown":
            return n
        if ft.k != "func":
            self.error(tok, "fonksiyon olmayan ifade çağrılıyor", "called object is not a function")
            return n
        n.type = ft.to.unq() if not ft.to.alias else ft.to
        n.ftype = ft
        if ft.proto:
            np = len(ft.params)
            if len(args) < np or (len(args) > np and not ft.variadic):
                self.error(tok, "fonksiyon %d argüman bekliyor, %d verilmiş" % (np, len(args)),
                           "the function expects %d arguments, got %d" % (np, len(args)))
            for p, a in zip(ft.params, args):
                self.check_assign(p.type, a, a.tok, "arg")
        return n

    def primary(self):
        t = self.cur
        if t.k == "num":
            return self.number(self.next())
        if t.k == "chr":
            self.next()
            wide = t.s[0] != "'"
            codes = decode(t.s[t.s.index("'") + 1:-1])
            if not codes:
                self.error(t, "boş karakter sabiti", "empty character constant")
                codes = [0]
            v = 0
            for c in codes:
                v = c if wide else (v << 8 | (c & 255)) & 0xFFFFFFFF
            if not wide:
                if len(codes) == 1 and self.pf.char_signed and v > 127:
                    v -= 256
                elif len(codes) > 3 and v >> 31:
                    v -= 1 << 32
            return Node("Char", t, cv=v, ice=True, type=T.INT, wide=wide, codes=codes)
        if t.k == "str":
            codes, wide, toks = [], False, []
            while self.cur.k == "str":
                x = self.next()
                q = x.s.index('"')
                wide = wide or x.s[:q] in ("L", "U", "u")
                codes += decode(x.s[q + 1:-1])
                toks.append(x)
            el = Type(self.pf.wchar_t) if wide else T.CHAR
            return Node("Str", t, codes=codes, wide=wide, toks=toks,
                        type=Type("array", to=el, n=len(codes) + 1))
        if t.k == "op" and t.s == "(":
            self.next()
            if self.at("{") and self.func is not None:
                self.ext(t, "statement expression")
                b = self.compound()
                self.expect(")")
                last = b.items[-1] if b.items else None
                ty = decay(last.e.type) if last is not None and last.kind == "ExprStmt" else T.VOID
                return Node("StmtExpr", t, body=b, type=ty)
            e = self.expr()
            self.expect(")")
            e.paren += 1
            if e.paren == 1:
                e.lpar = t
            return e
        if t.k == "id":
            if t.s == "_Generic":
                return self.generic(self.next())
            if t.s in ("__builtin_va_arg", "__builtin_offsetof", "__builtin_types_compatible_p"):
                return self.builtin(self.next())
            if t.s not in KEYWORDS:
                self.next()
                return self.identifier(t)
        got = t.s if t.k != "eof" else "EOF"
        raise ParseError(t, "ifade bekleniyordu, '%s' bulundu" % got,
                         "expected an expression but found '%s'" % got)

    def identifier(self, t):
        s = self.scope.find(t.s)
        n = Node("Id", t, name=t.s, sym=s, type=T.UNKNOWN)
        if s is None:
            if not self.at("("):
                if self.missing_headers or t.s in self.unknown:
                    if t.s not in self.unknown:
                        self.unknown.add(t.s)
                        self.config.append((t, "bilinmeyen tanımlayıcı '%s' (eksik başlık dosyası?)" % t.s,
                                            "unknown identifier '%s' (missing header?)" % t.s))
                else:
                    self.error(t, "'%s' bildirilmemiş" % t.s, "'%s' is not declared" % t.s)
            return n
        s.uses.append((n, self.func))
        n.type = s.type
        if s.kind == "enumconst":
            n.cv, n.ice = s.value, True
        elif s.kind == "typedef":
            raise ParseError(t, "beklenmeyen tip adı '%s'" % t.s, "unexpected type name '%s'" % t.s)
        return n

    def number(self, t):
        r = parse_int(t.s)
        if r is not None:
            v, base, suf = r
            if base == 2:
                self.ext(t, "binary constant")
            k = int_kind(v, base, suf, self.pf)
            if k is None:
                k = "ullong"
                self.error(t, "tamsayı sabiti çok büyük", "integer constant is too large")
                v &= 2 ** 64 - 1
            return Node("Num", t, cv=v, ice=True, type=Type(k), base=base, suffix=suf, text=t.s)
        f = parse_float(t.s)
        if f is None:
            self.error(t, "geçersiz sayı sabiti '%s'" % t.s, "invalid numeric constant '%s'" % t.s)
            return Node("Num", t, cv=0, ice=True, type=T.INT, base=10, suffix="", text=t.s)
        k = {"f": "float", "l": "ldouble", "": "double"}[f[1]]
        return Node("Num", t, cv=f[0], type=Type(k), base=10, suffix=f[1], text=t.s)

    def builtin(self, t):
        if t.s == "__builtin_va_arg":
            self.expect("(")
            e = self.assignment()
            self.expect(",")
            ty = self.type_name()
            self.expect(")")
            return Node("VaArg", t, e=e, type=ty)
        if t.s == "__builtin_offsetof":
            self.expect("(")
            ty = self.type_name()
            self.expect(",")
            cur, off = ty, 0
            f = self.field(cur, self.ident().s) if cur.is_record and cur.tag.complete else None
            while f is not None:
                off += T.layout(cur.tag, self.pf)[2].get(id(f), (0,))[0]
                cur = f.type
                if self.accept("."):
                    f = self.field(cur, self.ident().s) if cur.is_record else None
                elif self.accept("["):
                    e = self.expr()
                    self.expect("]")
                    off += (e.cv or 0) * (sizeof(cur.to, self.pf) or 0)
                    cur = cur.to
                    f = None
                else:
                    break
            while not self.at(")"):
                self.next()
            self.next()
            return Node("Num", t, cv=off, ice=True, type=Type(self.pf.size_t), base=10,
                        suffix="u", text=str(off), offsetof=True)
        self.skip_parens()
        return Node("Num", t, cv=0, ice=True, type=T.INT, base=10, suffix="", text="0")

    def generic(self, t):
        self.ext(t, "_Generic")
        self.diag("1.4", t, "C11 özelliği: _Generic", "emergent C11 feature: _Generic")
        self.expect("(")
        e = self.assignment()
        pick = dflt = None
        want = decay(e.type).unq()
        while self.accept(","):
            if self.accept("default"):
                self.expect(":")
                dflt = self.assignment()
            else:
                ty = self.type_name()
                self.expect(":")
                x = self.assignment()
                if T.same(ty, want, True, True):
                    pick = x
        self.expect(")")
        r = pick or dflt
        if r is None:
            self.error(t, "_Generic için eşleşen seçenek yok", "no matching _Generic association")
            return Node("Num", t, cv=0, ice=True, type=T.INT, base=10, suffix="", text="0")
        return r

