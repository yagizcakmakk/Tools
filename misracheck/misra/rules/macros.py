"""Rules on macro definitions and reserved names."""

import os
import re

from . import check
from ..cpp import STDINC
from ..lexer import KEYWORDS

ASSIGN_OPS = frozenset("= += -= *= /= %= <<= >>= &= ^= |= ++ --".split())


def _reserved():
    names = set()
    for f in os.listdir(STDINC):
        with open(os.path.join(STDINC, f), encoding="utf-8") as fh:
            text = fh.read()
        names |= set(re.findall(r"^#define (\w+)", text, re.M))
        names |= set(re.findall(r"\b(\w+)\((?=[^()]*(?:\([^()]*\)[^()]*)*\);)", text))
        names |= set(re.findall(r"^typedef [^;]*?(\w+);", text, re.M))
        names |= set(re.findall(r"^extern .*?(\w+);", text, re.M))
    names = {n for n in names if not n.startswith("__") and n not in KEYWORDS}
    return names | {"signal", "assert", "va_start", "va_arg", "va_end", "va_copy", "setjmp"}


RESERVED = _reserved()


def reserved(name):
    return name.startswith("_") or name in RESERVED or name == "defined"


def user_macros(ctx):
    return [m for m in ctx.pp.all_macros if m.tok.file.reported]


@check("20.4", "20.10", "20.11", "20.12", "21.1", "D4.9")
def definitions(ctx):
    for rule, tok, _, _ in ctx.pp.diags:
        if rule == "21.1u" and reserved(tok.s):
            ctx.report("21.1", tok, "ayrılmış isim '%s' için #undef" % tok.s, "#undef of the reserved name '%s'" % tok.s)
    for m in user_macros(ctx):
        t, b = m.tok, m.body
        if m.name in KEYWORDS:
            ctx.report("20.4", t, "makro ismi '%s' bir anahtar sözcük" % m.name,
                       "macro '%s' has the name of a keyword" % m.name)
        elif reserved(m.name):
            ctx.report("21.1", t, "ayrılmış isim '%s' makro olarak tanımlanmış" % m.name,
                       "#define of the reserved name '%s'" % m.name)
        hashes = [x for x in b if x.k == "op" and (x.s == "##" or (x.s == "#" and m.params is not None))]
        if hashes:
            ctx.report("20.10", t, "'%s' makrosunda '%s' işleci kullanılmış" % (m.name, hashes[0].s),
                       "macro '%s' uses the '%s' operator" % (m.name, hashes[0].s))
        for i in range(len(b) - 2):
            if m.params and b[i].s == "#" and b[i + 1].s in m.params and b[i + 2].s == "##":
                ctx.report("20.11", t, "'#%s' hemen ardından '##' ile birleştirilmiş" % b[i + 1].s,
                           "'#%s' is immediately followed by '##'" % b[i + 1].s)
        for p in m.params or ():
            if p not in m.nested:
                continue
            op = plain = False
            for i, x in enumerate(b):
                if x.s != p:
                    continue
                if (i and b[i - 1].s in ("#", "##")) or (i + 1 < len(b) and b[i + 1].s == "##"):
                    op = True
                else:
                    plain = True
            if op and plain:
                ctx.report("20.12", t, "'%s' parametresi hem #/## işleneni hem de normal kullanılmış ve "
                           "makro içeren argümanla çağrılmış" % p,
                           "parameter '%s' is used both with #/## and normally, and its argument "
                           "contains a macro" % p)
        if m.params is not None and not hashes and replaceable(m):
            ctx.report("D4.9", t, "'%s' makrosu yerine fonksiyon kullanılabilir" % m.name,
                       "macro '%s' could be a function" % m.name)


def replaceable(m):
    """Could a function be used instead of this function-like macro?"""
    b = m.body
    if not b:
        return False
    for i, x in enumerate(b):
        prev = b[i - 1].s if i else ""
        nxt = b[i + 1].s if i + 1 < len(b) else ""
        if x.s in ("__FILE__", "__LINE__", "__func__", "offsetof", "__attribute__", "return",
                   "break", "continue", "goto", "case", "asm", "__asm", "__asm__"):
            return False
        if x.s in (m.params or ()):
            if nxt in ASSIGN_OPS or prev in ("++", "--", "&") and (i < 2 or b[i - 2].s in "(,;="):
                return False
            if prev == "sizeof" or (prev == "(" and i > 1 and b[i - 2].s == "sizeof"):
                return False
            if nxt == ")" and prev == "(" and nxt and i + 2 < len(b) and nxt == ")" and b[i + 2].s in ASSIGN_OPS:
                return False
            if b[i + 1].k == "id" if i + 1 < len(b) else False:
                return False                    # used as a type
            if prev == "(" and nxt == "*":      # cast to a pointer to the parameter
                return False
            if prev in (".", "->"):
                return False
    return True


def unprotected(m):
    """Parameters whose expansion is not protected by parentheses (Rule 20.7)."""
    out, b = [], m.body
    for i, x in enumerate(b):
        if x.k != "id" or x.s not in (m.params or ()) or x.s in out or x.s == "__VA_ARGS__":
            continue
        prev = b[i - 1] if i else None
        nxt = b[i + 1] if i + 1 < len(b) else None
        ps, ns = prev.s if prev else "", nxt.s if nxt else ""
        if ps in ("#", "##", ".", "->") or ns in ("##", "("):
            continue
        if (prev is not None and prev.k in ("id", "str") and ps not in ("return", "case", "sizeof", "else")) \
                or (nxt is not None and nxt.k in ("id", "str")):
            continue                            # a type, a name or a string fragment
        if ps in ("(", "[", ",") and ns in (")", "]", ","):
            continue
        out.append(x.s)
    return out
