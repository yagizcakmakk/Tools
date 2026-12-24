"""Rules on source text, comments, constants and preprocessing directives."""

import re

from . import check
from ..lexer import ESC_RE, parse_float, parse_int
from ..parser import int_kind

PP_RULES = ("20.1", "20.2", "20.3", "20.5", "20.6", "20.8", "20.9", "20.13", "20.14", "12.1", "1.2")
PARSE_RULES = ("1.2", "1.4", "8.1", "8.14", "17.3", "18.8")


@check(*(PP_RULES + PARSE_RULES))
def recorded(ctx):
    for rule, tok, tr, en in ctx.pp.diags:
        if rule != "21.1u":
            ctx.report(rule, tok, tr, en)
    for rule, tok, tr, en in ctx.ps.diags:
        ctx.report(rule, tok, tr, en)


@check("1.1", "D2.1")
def errors(ctx):
    seen = set()
    for e in ctx.pp.errors + ctx.ps.errors:
        ctx.report("1.1", e.tok, e.tr, e.en, possible=ctx.incomplete)
        if e.tok is not None and e.tok.file not in seen:
            seen.add(e.tok.file)
            ctx.report("D2.1", e.tok, "dosya hatasız derlenmiyor: " + e.tr,
                       "the file does not compile without errors: " + e.en, possible=ctx.incomplete)
    for f in ctx.pp.files:
        for line, col, kind in f.errors:
            ctx.report("1.1", (f, line, col),
                       "kapatılmamış yorum" if kind == "comment" else "geçersiz karakter",
                       "unterminated comment" if kind == "comment" else "invalid character")


@check("1.1")
def limits(ctx):
    def over(tok, what_tr, what_en, n, limit):
        if n > limit:
            ctx.report("1.1", tok, "%s sayısı C99 alt sınırını aşıyor: %d > %d" % (what_tr, n, limit),
                       "%s exceed the C99 minimum limit: %d > %d" % (what_en, n, limit))
    for fn in ctx.funcs:
        over(fn.tok, "parametre", "parameters", len(fn.ftype.params), 127)
    for c in ctx.nodes("Call"):
        over(c.tok, "argüman", "arguments", len(c.args), 127)
    for s in ctx.nodes("Switch"):
        over(s.tok, "case etiketi", "case labels", len(s.cases), 1023)
    for t in ctx.ps.tags:
        over(t.tok, "üye", "members", len(t.fields), 1023)
        over(t.tok, "enum sabiti", "enumerators", len(t.enumerators), 1023)


@check("3.1", "3.2", "4.2")
def comments(ctx):
    for f in ctx.pp.files:
        for line, col, text in f.trigraphs:
            ctx.report("4.2", (f, line, col), "trigraph kullanılmış: %s" % text, "trigraph used: %s" % text)
        for line, col in f.spliced_comments:
            ctx.report("3.2", (f, line, col), "// yorumu satır sonundaki '\\' ile alt satıra taşıyor",
                       "// comment continues on the next line because of a trailing '\\'")
        for c in f.comments:
            body = c.text[2:-2] if c.block and c.text.endswith("*/") else c.text[2:]
            found = "/*" if "/*" in body else ("//" if c.block and "//" in body else None)
            if found:
                line = c.line + body[:body.index(found)].count("\n")
                ctx.report("3.1", (f, line, c.col), "yorum içinde '%s' bulunuyor" % found,
                           "'%s' inside a comment" % found)


@check("4.1", "7.1", "7.2", "7.3")
def tokens(ctx):
    for is_dir, toks in ctx.pp.active:
        kind = toks[1].s if is_dir and len(toks) > 1 else ""
        if kind in ("include", "error", "pragma", "line", "warning"):
            continue
        for t in toks:
            if t.k in ("str", "chr"):
                escapes(ctx, t)
            elif t.k == "num":
                number(ctx, t, kind in ("if", "elif"))


def escapes(ctx, t):
    q = '"' if t.k == "str" else "'"
    body = t.s[t.s.index(q) + 1:-1]
    i = 0
    while i < len(body):
        if body[i] != "\\":
            i += 1
            continue
        m = ESC_RE.match(body, i)
        if m is None:
            return
        i = m.end()
        if (m.group(1) or m.group(2)) and i < len(body) and body[i] != "\\":
            ctx.report("4.1", t, "'%s' kaçış dizisi sonlandırılmamış, ardından '%s' geliyor" % (
                m.group(), body[i]), "escape sequence '%s' is not terminated, it is followed by '%s'" % (
                m.group(), body[i]))
            return


def number(ctx, t, in_if):
    r = parse_int(t.s)
    if r is None:
        f = parse_float(t.s)
        if f is not None and t.s.endswith("l"):
            ctx.report("7.3", t, "son ekte küçük 'l': %s" % t.s, "lowercase 'l' in the suffix of %s" % t.s)
        return
    v, base, suf = r
    if base == 8:
        ctx.report("7.1", t, "sekizlik sabit: %s (= %d)" % (t.s, v), "octal constant %s (= %d)" % (t.s, v))
    if "l" in suf:
        ctx.report("7.3", t, "son ekte küçük 'l': %s" % t.s, "lowercase 'l' in the suffix of %s" % t.s)
    if not in_if and "u" not in suf.lower() and (int_kind(v, base, suf, ctx.pf) or "")[:1] == "u":
        ctx.report("7.2", t, "işaretsiz tipteki %s sabitinde 'U' son eki yok" % t.s,
                   "constant %s has an unsigned type but no 'U' suffix" % t.s)


CODE_LINE = re.compile(r"""^\s*(?:
    [A-Za-z_][\w.\[\]]*(?:->[\w.\[\]]+)*\s*(?:[-+*/%&|^]|<<|>>)?=[^=].*;            # a = b;
  | (?:return|break|continue|goto)\b[^.]*;
  | [A-Za-z_]\w*\s*\([^;]*\)\s*;                                                    # f(x);
  | (?:if|for|while|switch)\s*\(.*\)\s*(?:\{.*|.*;)?
  | (?:static\s+|const\s+|extern\s+|volatile\s+|unsigned\s+|signed\s+)*
    (?:int|char|short|long|float|double|void|bool|u?int\d+_t|unsigned|struct\s+\w+)\b[\s*]+\w+.*[;{]
  | \#\s*(?:define|include|if|ifdef|ifndef|endif|undef)\b.*
  | \}\s*(?:else\s*\{)?
  | (?:static\s+)?(?:int|char|float|double|void|bool|u?int\d+_t)\s*\**\s*\w+\s*\([^;.]*\)\s*\{?  # f(void)
  | [A-Za-z_][\w.]*(?:->\w+)*(?:\+\+|--)\s*;
)\s*$""", re.X)


@check("D4.4")
def commented_code(ctx):
    for f in ctx.pp.files:
        run = []
        for c in f.comments:
            text = c.text[2:-2] if c.block and c.text.endswith("*/") else c.text[2:]
            if "@code" in text or "\\code" in text:
                continue
            for i, ln in enumerate(text.split("\n")):
                ln = re.sub(r"^\s*\*+(?!/)", "", ln) if c.block and i else ln.lstrip("/*!<")
                if CODE_LINE.match(ln) and re.search(r"[;{}#]|\w\s*\(", ln):
                    if c.block or not run or run[-1] != c.line - 1:
                        ctx.report("D4.4", (f, c.line + i, c.col),
                                   "yorum haline getirilmiş kod: %s" % ln.strip()[:60],
                                   "commented-out code: %s" % ln.strip()[:60], possible=True)
                    if not c.block:
                        run.append(c.line)
                    break


def has_comment(f, line, before=1, after=0):
    return any(c.line <= line + after and c.end >= line - before for c in f.comments)


@check("D1.1")
def pragmas(ctx):
    for d in ctx.pp.pragmas:
        if not has_comment(d.file, d.line):
            ctx.report("D1.1", d, "belgelenmemiş gerçeklemeye bağlı davranış: pragma yanında açıklama yok",
                       "undocumented implementation-defined behaviour: no comment next to the pragma")


@check("D4.2", "D4.3")
def assembly(ctx):
    for n in ctx.nodes("Asm"):
        if n.tok.file.reported and not has_comment(n.tok.file, n.tok.line):
            ctx.report("D4.2", n, "assembly kullanımı yorumla belgelenmemiş",
                       "the use of assembly is not documented by a comment")
        fn = n.func
        if fn is None:
            continue
        others = [s for s in fn.body.items if s.kind not in ("Asm", "Null", "Decl", "Return")]
        if others or n.up is not fn.body:
            ctx.report("D4.3", n, "assembly, '%s' içinde C koduyla karışık; ayrı fonksiyona alınmalı" % fn.sym.name,
                       "assembly is mixed with C code in '%s'; isolate it in its own function" % fn.sym.name)


@check("D4.10")
def guards(ctx):
    for f in ctx.pp.files:
        if f is ctx.pp.main or f.system:
            continue
        L = f.lines
        ok = False
        if L and L[0][0]:
            t = [x.s for x in L[0][1]]
            name = None
            if len(t) == 3 and t[1] == "ifndef":
                name = t[2]
            elif t[1:2] == ["if"] and "!" in t and "defined" in t:
                name = [x for x in t[2:] if x not in ("!", "defined", "(", ")")][:1]
                name = name[0] if name else None
            if name and len(L) > 1 and [x.s for x in L[1][1][:3]] == ["#", "define", name]:
                depth = 0
                for i, (d, toks) in enumerate(L):
                    if not d or len(toks) < 2:
                        continue
                    depth += toks[1].s in ("if", "ifdef", "ifndef")
                    depth -= toks[1].s == "endif"
                    if depth == 0:
                        ok = i == len(L) - 1
                        break
        if f.path in ctx.pp.once:
            ok = True
        if not ok:
            tok = L[0][1][0] if L else None
            ctx.report("D4.10", (f, tok.line if tok else 1, 1),
                       "başlık dosyasında tekrar içerme koruması (#ifndef/#define) yok",
                       "the header has no include guard (#ifndef/#define)")


@check("D3.1")
def trace(ctx):
    if not ctx.cfg.trace_pattern:
        return
    rx = re.compile(ctx.cfg.trace_pattern)
    for fn in ctx.funcs:
        f = fn.start.file
        near = [c for c in f.comments if c.line <= fn.end.line and c.end >= fn.start.line - 1]
        first = [c for c in f.comments if c.end < fn.start.line and not any(
            t.line > c.end and t.line < fn.start.line for _, ts in f.lines for t in ts[:1])]
        if not any(rx.search(c.text) for c in near + first):
            ctx.report("D3.1", fn, "'%s' fonksiyonunda gereksinim etiketi yok" % fn.sym.name,
                       "function '%s' has no requirement tag" % fn.sym.name)
