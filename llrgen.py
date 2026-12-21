#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
llrgen.py - Pseudocode and LLR (Low-Level Requirement) generator for C/C++ source code.

* Uses only the Python 3 standard library (no internet access or extra packages needed).
* Given a project folder, scans every .c/.h/.cpp/.hpp file and produces
  pseudocode and a list of LLRs for each function.
* Outputs: HTML report, CSV (Excel/DOORS import), Markdown (can be added to
  Doxygen as a page), plain-text pseudocode.

Usage:
    python llrgen.py PROJECT_DIR -o OUTPUT_DIR [--lang en|tr]
    python llrgen.py                      (no arguments: opens a small GUI)
"""

import argparse
import csv
import datetime
import fnmatch
import html
import os
import re
import sys

VERSION = "1.0"
sys.setrecursionlimit(20000)

# ===========================================================================
# 1. Tokenizer
# ===========================================================================


class Tok(object):
    __slots__ = ("k", "v", "line")

    def __init__(self, k, v, line=0):
        self.k = k      # id | num | str | op
        self.v = v
        self.line = line

    def __repr__(self):
        return "Tok(%s,%r,%d)" % (self.k, self.v, self.line)


def mkop(v):
    return Tok("op", v)


ALL_OPS = (">>=", "<<=", "<=>", "->*", "...",
           "::", "->", "++", "--", "<<", ">>", "<=", ">=", "==", "!=", "&&", "||",
           "+=", "-=", "*=", "/=", "%=", "&=", "|=", "^=", ".*", "##")
ID_RE = re.compile(r"[A-Za-z_$][A-Za-z0-9_$]*")
STR_PREFIXES = ("u8R", "LR", "uR", "UR", "u8", "R", "L", "u", "U")
DIRECTIVE_RE = re.compile(r"#\s*(\w+)\s*(.*)$", re.S)


def _lex_string(src, i, raw):
    n = len(src)
    q = src[i]
    if raw:
        p = src.find("(", i + 1)
        if p < 0:
            return i + 1
        delim = src[i + 1:p]
        e = src.find(")" + delim + '"', p)
        return n if e < 0 else e + len(delim) + 2
    j = i + 1
    while j < n:
        ch = src[j]
        if ch == "\\":
            j += 2
            continue
        if ch == q:
            return j + 1
        if ch == "\n":
            return j
        j += 1
    return n


def _directive(d, pp):
    m = DIRECTIVE_RE.match(d.strip())
    if not m:
        return
    name, rest = m.group(1), m.group(2).strip()
    zero = rest in ("0", "(0)", "false")
    if name in ("if", "ifdef", "ifndef"):
        # Only the first branch is kept (or the next one after "#if 0"); other branches are skipped.
        if name == "if" and zero:
            pp.append([False, False])
        else:
            pp.append([True, True])
    elif name in ("elif", "elifdef", "elifndef"):
        if pp:
            e = pp[-1]
            if e[1] or zero:
                e[0] = False
            else:
                e[0] = True
                e[1] = True
    elif name == "else":
        if pp:
            e = pp[-1]
            e[0] = not e[1]
            e[1] = True
    elif name == "endif":
        if pp:
            pp.pop()


def tokenize(src):
    """Splits source into code tokens and comments. Preprocessor lines are skipped."""
    code = []
    comments = []
    n = len(src)
    i = 0
    line = 1
    bol = True
    pp = []

    def active():
        for e in pp:
            if not e[0]:
                return False
        return True

    def add_comment(text, l1, l2):
        comments.append({"text": text, "line": l1, "end": l2, "next": len(code),
                         "prev_line": code[-1].line if code else 0})

    while i < n:
        c = src[i]
        if c == "\n":
            line += 1
            i += 1
            bol = True
            continue
        if c in " \t\r\f\v":
            i += 1
            continue
        if c == "\\" and i + 1 < n and src[i + 1] in "\r\n":
            i += 1
            if src[i] == "\r":
                i += 1
            if i < n and src[i] == "\n":
                i += 1
            line += 1
            continue
        if c == "#" and bol:
            j = i
            buf = []
            while j < n:
                ch = src[j]
                if ch == "\\" and j + 1 < n and src[j + 1] in "\r\n":
                    j += 1
                    if src[j] == "\r":
                        j += 1
                    if j < n and src[j] == "\n":
                        j += 1
                    line += 1
                    buf.append(" ")
                    continue
                if ch == "\n":
                    break
                if src.startswith("/*", j):
                    k = src.find("*/", j + 2)
                    k = n if k < 0 else k + 2
                    line += src.count("\n", j, k)
                    j = k
                    buf.append(" ")
                    continue
                if src.startswith("//", j):
                    while j < n and src[j] != "\n":
                        j += 1
                    break
                buf.append(ch)
                j += 1
            _directive("".join(buf), pp)
            i = j
            continue
        bol = False
        if src.startswith("//", i):
            j = src.find("\n", i)
            j = n if j < 0 else j
            if active():
                add_comment(src[i:j], line, line)
            i = j
            continue
        if src.startswith("/*", i):
            j = src.find("*/", i + 2)
            j = n if j < 0 else j + 2
            text = src[i:j]
            nl = text.count("\n")
            if active():
                add_comment(text, line, line + nl)
            line += nl
            i = j
            continue
        start_line = line
        m = ID_RE.match(src, i)
        if m:
            word = m.group(0)
            j = m.end()
            if j < n and src[j] in "\"'" and word in STR_PREFIXES:
                j2 = _lex_string(src, j, word.endswith("R") and src[j] == '"')
                line += src.count("\n", i, j2)
                if active():
                    code.append(Tok("str", src[i:j2], start_line))
                i = j2
                continue
            if active():
                code.append(Tok("id", word, start_line))
            i = j
            continue
        if c in "\"'":
            j = _lex_string(src, i, False)
            line += src.count("\n", i, j)
            if active():
                code.append(Tok("str", src[i:j], start_line))
            i = j
            continue
        if c.isdigit() or (c == "." and i + 1 < n and src[i + 1].isdigit()):
            j = i + 1
            hexnum = src.startswith(("0x", "0X"), i)
            while j < n:
                ch = src[j]
                if ch.isalnum() or ch in "._":
                    j += 1
                elif ch == "'" and j + 1 < n and src[j + 1].isalnum():
                    j += 1
                elif ch in "+-" and src[j - 1] in ("pP" if hexnum else "eE"):
                    j += 1
                else:
                    break
            if active():
                code.append(Tok("num", src[i:j], start_line))
            i = j
            continue
        o = c
        for cand in ALL_OPS:
            if src.startswith(cand, i):
                o = cand
                break
        if active():
            code.append(Tok("op", o, start_line))
        i += len(o)
    return code, comments


# ===========================================================================
# 2. Token helpers
# ===========================================================================

OPEN = {"(": ")", "[": "]", "{": "}"}
CLOSE = {")", "]", "}"}
ASSIGN_OPS = {"=", "+=", "-=", "*=", "/=", "%=", "&=", "|=", "^=", "<<=", ">>="}
CMP_INV = {"==": "!=", "!=": "==", "<": ">=", ">": "<=", "<=": ">", ">=": "<"}
HIGHER_THAN_CMP = {"+", "-", "*", "/", "%", "<<", ">>", ".", "->", "::", ".*", "->*"}
UNARY_AFTER_WORDS = {"return", "case", "throw", "sizeof", "new", "delete", "co_return", "co_yield", "else"}
SPACE_BEFORE_PAREN = {"return", "case", "throw", "if", "while", "for", "switch", "new", "delete"}
WORDS = {"en": {"&&": "AND", "||": "OR", "!": "NOT"},
         "tr": {"&&": "VE", "||": "VEYA", "!": "DEĞİL"}}


def is_op(t, v):
    return t is not None and t.k == "op" and t.v == v


def match(toks, i):
    o = toks[i].v
    c = OPEN[o]
    d = 0
    for j in range(i, len(toks)):
        t = toks[j]
        if t.k != "op":
            continue
        if t.v == o:
            d += 1
        elif t.v == c:
            d -= 1
            if d == 0:
                return j
    return len(toks) - 1


def match_back(toks, j):
    c = toks[j].v
    o = {")": "(", "]": "[", "}": "{"}[c]
    d = 0
    for i in range(j, -1, -1):
        t = toks[i]
        if t.k != "op":
            continue
        if t.v == c:
            d += 1
        elif t.v == o:
            d -= 1
            if d == 0:
                return i
    return -1


def split_top(toks, sep):
    parts = [[]]
    d = 0
    for t in toks:
        if t.k == "op":
            if t.v in OPEN:
                d += 1
            elif t.v in CLOSE:
                d -= 1
            elif t.v == sep and d == 0:
                parts.append([])
                continue
        parts[-1].append(t)
    return parts


def template_brackets(toks):
    """Indexes of '<' '>' tokens that are probably template brackets."""
    res = set()
    n = len(toks)
    for i, t in enumerate(toks):
        if t.k != "op" or t.v != "<" or i == 0 or toks[i - 1].k != "id" or i in res:
            continue
        depth = 1
        pd = 0
        inner = []
        ok = False
        j = i + 1
        while j < n and j - i <= 32:
            u = toks[j]
            if u.k == "op":
                if u.v == "<":
                    depth += 1
                    inner.append(j)
                elif u.v == ">":
                    depth -= 1
                    inner.append(j)
                elif u.v == ">>":
                    depth -= 2
                    inner.append(j)
                elif u.v == "(":
                    pd += 1
                elif u.v == ")":
                    pd -= 1
                    if pd < 0:
                        break
                elif u.v in ("::", ",", "*", "&", "&&", "..."):
                    pass
                else:
                    break
            elif u.k not in ("id", "num"):
                break
            if depth <= 0:
                ok = True
                break
            j += 1
        if ok:
            res.add(i)
            res.update(inner)
    return res


def is_unary_pos(prev):
    if prev is None:
        return True
    if prev.k == "op":
        return prev.v not in (")", "]", "}", "++", "--")
    if prev.k == "id":
        return prev.v in UNARY_AFTER_WORDS
    return False


def etext(toks, lang=None):
    """Turns a token list into readable text. With lang, && || ! become words."""
    if not toks:
        return ""
    tb = template_brackets(toks)
    out = []
    prev = None
    prev_tight = False
    for idx, t in enumerate(toks):
        v = t.v
        unary = t.k == "op" and v in ("-", "+", "*", "&", "!", "~", "++", "--", "&&") and is_unary_pos(prev)
        disp = v
        word = False
        if lang and t.k == "op":
            if v in ("&&", "||") and not unary:
                disp = WORDS[lang][v]
            elif v == "!" and unary:
                disp = WORDS[lang]["!"]
                word = True
        if prev is None:
            sp = False
        elif t.k == "op" and v in (",", ";", ")", "]", ".", "->", "::", ".*", "->*"):
            sp = False
        elif t.k == "op" and v in ("++", "--") and not unary:
            sp = False
        elif t.k == "op" and v in ("(", "[") and (
                (prev.k == "id" and prev.v not in SPACE_BEFORE_PAREN) or
                (prev.k == "op" and prev.v in (")", "]")) or (idx - 1) in tb):
            sp = False
        elif prev.k == "op" and prev.v in ("(", "[", ".", "->", "::", ".*", "->*"):
            sp = False
        elif idx in tb and v == "<":
            sp = False
        elif (idx - 1) in tb and prev.v == "<":
            sp = False
        elif idx in tb and v in (">", ">>"):
            sp = False
        elif prev_tight:
            sp = False
        else:
            sp = True
        if sp:
            out.append(" ")
        out.append(disp)
        prev = t
        prev_tight = unary and not word
    return "".join(out)


def compact(toks):
    out = []
    prev = None
    for t in toks:
        if prev is not None and prev.k == "id" and t.k == "id":
            out.append(" ")
        out.append(t.v)
        prev = t
    return "".join(out)


def strip_parens(toks):
    toks = list(toks)
    while len(toks) >= 2 and is_op(toks[0], "(") and match(toks, 0) == len(toks) - 1:
        toks = toks[1:-1]
    return toks


def top_binops(toks):
    tb = template_brackets(toks)
    res = []
    d = 0
    prev = None
    for i, t in enumerate(toks):
        if t.k == "op":
            if t.v in OPEN:
                d += 1
            elif t.v in CLOSE:
                d -= 1
            elif d == 0 and i not in tb and t.v not in ("++", "--") and not is_unary_pos(prev):
                res.append((i, t.v))
        prev = t
    return res


def paren_wrap(toks):
    if top_binops(toks):
        return [mkop("(")] + list(toks) + [mkop(")")]
    return list(toks)


def neg_tokens(toks):
    """Negates a condition (by inverting the comparison operator when possible)."""
    toks = strip_parens(toks)
    if not toks:
        return toks
    ops = top_binops(toks)
    if not ops:
        if is_op(toks[0], "!"):
            return strip_parens(toks[1:])
        return [mkop("!")] + toks
    cmps = [(i, v) for i, v in ops if v in CMP_INV]
    others = [v for _, v in ops if v not in CMP_INV]
    if len(cmps) == 1 and all(v in HIGHER_THAN_CMP for v in others):
        i, v = cmps[0]
        t2 = list(toks)
        t2[i] = Tok("op", CMP_INV[v], toks[i].line)
        return t2
    return [mkop("!"), mkop("(")] + toks + [mkop(")")]


def split_and(toks):
    toks = strip_parens(toks)
    ops = top_binops(toks)
    if not ops or any(v in ("||", "?", ":") or v in ASSIGN_OPS for _, v in ops):
        return [toks] if toks else []
    parts = []
    last = 0
    for i, v in ops:
        if v == "&&":
            parts.append(strip_parens(toks[last:i]))
            last = i + 1
    parts.append(strip_parens(toks[last:]))
    return [p for p in parts if p]


def neg_conds(toks):
    """Negation as a list of conditions: !(a || b) -> [!a, !b] (De Morgan)."""
    toks = strip_parens(toks)
    ops = top_binops(toks)
    if ops and all(v == "||" for _, v in ops if v in ("||", "&&", "?", ":") or v in ASSIGN_OPS) \
            and any(v == "||" for _, v in ops):
        parts = []
        last = 0
        for i, v in ops:
            if v == "||":
                parts.append(toks[last:i])
                last = i + 1
        parts.append(toks[last:])
        res = []
        for p in parts:
            res.extend(split_and(neg_tokens(p)))
        return res
    return split_and(neg_tokens(toks))


def join_ops(parts, o):
    res = []
    for i, p in enumerate(parts):
        if i:
            res.append(mkop(o))
        res.extend(p)
    return res


# ===========================================================================
# 3. Finding functions at file scope
# ===========================================================================

CTRL_WORDS = {"if", "while", "for", "switch", "return", "sizeof", "alignof", "_Alignof", "decltype",
              "__attribute__", "__declspec", "alignas", "_Alignas", "defined", "catch", "static_assert",
              "_Static_assert", "typeof", "__typeof__", "noexcept", "throw", "new", "delete", "__asm__",
              "asm", "__asm", "__pragma", "_Pragma", "do", "else", "case", "struct", "union", "enum",
              "class", "typedef", "using", "namespace", "template"}
QUAL_CALLS = {"noexcept", "throw", "__attribute__", "__declspec", "alignas", "decltype", "requires"}
SPECIFIERS = {"static", "inline", "extern", "virtual", "explicit", "constexpr", "consteval", "friend",
              "__inline", "__inline__", "__forceinline", "register", "thread_local", "_Noreturn"}
ACCESS = {"public", "private", "protected", "signals", "slots", "Q_SIGNALS", "Q_SLOTS"}
BUILTIN_TYPES = {"void", "char", "short", "int", "long", "float", "double", "signed", "unsigned",
                 "bool", "_Bool", "auto", "const", "volatile"}


def strip_template_prefix(seg):
    k = 0
    while k + 1 < len(seg) and seg[k].v == "template" and is_op(seg[k + 1], "<"):
        d = 0
        j = k + 1
        while j < len(seg):
            v = seg[j].v if seg[j].k == "op" else None
            if v == "<":
                d += 1
            elif v == ">":
                d -= 1
            elif v == ">>":
                d -= 2
            j += 1
            if d <= 0:
                break
        k = j
    return seg[k:]


def strip_access(seg):
    while True:
        if len(seg) >= 2 and seg[0].v in ACCESS and is_op(seg[1], ":"):
            seg = seg[2:]
        elif len(seg) >= 3 and seg[0].v in ACCESS and seg[1].v in ACCESS and is_op(seg[2], ":"):
            seg = seg[3:]
        else:
            return seg


def strip_attrs(toks):
    """Removes [[...]] attributes."""
    out = []
    i = 0
    while i < len(toks):
        if is_op(toks[i], "[") and i + 1 < len(toks) and is_op(toks[i + 1], "["):
            j = match(toks, i)
            i = j + 1
            continue
        out.append(toks[i])
        i += 1
    return out


def _try_sig(seg, idx):
    n = len(seg)
    op_idx = None
    for b in range(max(0, idx - 4), idx):
        if seg[b].k == "id" and seg[b].v == "operator":
            op_idx = b
    if op_idx is not None:
        ns = op_idx
        ps = idx
        if idx == op_idx + 1 and idx + 2 < n and is_op(seg[idx + 1], ")") and is_op(seg[idx + 2], "("):
            ps = idx + 2
    else:
        p = seg[idx - 1] if idx > 0 else None
        if p is None or p.k != "id" or p.v in CTRL_WORDS or p.v in SPECIFIERS or p.v in BUILTIN_TYPES:
            return None
        ns = idx - 1
        ps = idx
    while True:
        if ns >= 1 and is_op(seg[ns - 1], "~"):
            ns -= 1
            continue
        if ns >= 2 and is_op(seg[ns - 1], "::") and seg[ns - 2].k == "id":
            ns -= 2
            continue
        if ns >= 1 and is_op(seg[ns - 1], "::"):
            ns -= 1
            continue
        break
    pe = match(seg, ps)
    if pe >= n or not is_op(seg[pe], ")"):
        return None
    rest = seg[pe + 1:]
    if not (rest and is_op(rest[0], ":")):
        d = 0
        for r, u in enumerate(rest):
            if u.k != "op":
                continue
            if u.v == "(":
                macro_like = re.match(r"^[A-Z0-9_]+$", seg[ns:ps][-1].v or "") is not None
                if d == 0 and (r >= 2 or (r == 1 and macro_like)) and rest[r - 1].k == "id" \
                        and rest[r - 1].v not in QUAL_CALLS and not is_op(rest[0], "->"):
                    return None    # the real function name comes later (e.g. MACRO(x) int f(void))
                d += 1
            elif u.v in ("[", "{"):
                d += 1
            elif u.v in CLOSE:
                d -= 1
    ret = [t for t in strip_attrs(seg[:ns]) if t.v not in SPECIFIERS]
    return {"name": compact(seg[ns:ps]), "ret": ret, "params": seg[ps + 1:pe], "rest": rest,
            "line": seg[ns].line}


def find_signature(seg):
    d = 0
    for idx, t in enumerate(seg):
        if t.k != "op":
            continue
        if t.v == "(":
            if d == 0:
                res = _try_sig(seg, idx)
                if res:
                    return res
            d += 1
        elif t.v in ("[", "{"):
            d += 1
        elif t.v in CLOSE:
            d -= 1
    return None


def classify(seg):
    seg = strip_access(strip_template_prefix(seg))
    if not seg:
        return "other", None
    v0 = seg[0].v
    if v0 == "extern" and len(seg) == 2 and seg[1].k == "str":
        return "scope", None
    if v0 == "namespace" or (v0 == "inline" and len(seg) > 1 and seg[1].v == "namespace"):
        return "scope", None
    if v0 == "typedef":
        for t in seg:
            if t.v in ("struct", "union", "class"):
                return "scope", None
        return "other", None
    d = 0
    for k, t in enumerate(seg):
        if t.k != "op":
            continue
        if t.v in OPEN:
            d += 1
        elif t.v in CLOSE:
            d -= 1
        elif t.v == "=" and d == 0 and not (k > 0 and seg[k - 1].v == "operator"):
            return "other", None
    sig = find_signature(seg)
    if sig:
        rest = sig["rest"]
        if rest and is_op(rest[0], ":") and seg[-1].k == "id":
            return "pending", None   # a brace-init such as a{1} in a constructor initializer list
        return "func", sig
    for k, t in enumerate(seg):
        if t.k == "id" and t.v in ("class", "struct", "union"):
            ids = []
            for u in seg[k + 1:]:
                if u.k == "op" and u.v == ":":
                    break
                if u.k == "id" and u.v not in ("final",):
                    ids.append(u.v)
            return "scope", (ids[-1] if ids else None)
        if t.k == "id" and t.v == "enum":
            return "other", None
    return "other", None


def is_doc_comment(text):
    return text.startswith(("/**", "/*!", "///", "//!")) and not text.startswith("/***/")


def get_doc(cmap, start_idx, first_line):
    cs = cmap.get(start_idx, [])
    cs = [c for c in cs if c["line"] > c["prev_line"] or c["prev_line"] == 0]
    cs = [c for c in cs if not re.search(r"[@\\]file\b", c["text"])]
    docs = [c for c in cs if is_doc_comment(c["text"])]
    pick = docs if docs else cs
    result = []
    expect = first_line
    for c in reversed(pick):
        if expect - c["end"] > 2:
            break
        result.insert(0, c)
        expect = c["line"]
    return "\n".join(c["text"] for c in result)


def find_functions(code, comments):
    cmap = {}
    for c in comments:
        cmap.setdefault(c["next"], []).append(c)
    funcs = []
    protos = {}
    scope = []
    i = 0
    n = len(code)
    start = 0

    def qualify(name):
        cls = [s for s in scope if s]
        if cls and "::" not in name:
            return "::".join(cls + [name])
        return name

    while i < n:
        t = code[i]
        if t.k == "op":
            if t.v == ";":
                seg = code[start:i]
                if seg and seg[0].v not in ("typedef", "using", "return"):
                    s2 = strip_access(strip_template_prefix(seg))
                    # drop trailing "= 0", "= default", "= delete"
                    if len(s2) >= 2 and is_op(s2[-2], "=") and s2[-1].v in ("0", "default", "delete"):
                        s2 = s2[:-2]
                    if s2 and not any(is_op(x, "=") for x in s2):
                        sig = find_signature(s2)
                        if sig and is_op(s2[-1], ")") or (sig and sig["rest"] and all(
                                x.k == "id" for x in sig["rest"])):
                            doc = get_doc(cmap, start, code[start].line)
                            if doc:
                                qn = qualify(sig["name"])
                                protos.setdefault(qn, doc)
                                protos.setdefault(sig["name"].split("::")[-1], doc)
                start = i + 1
            elif t.v == "}":
                if scope:
                    scope.pop()
                start = i + 1
            elif t.v == "{":
                kind, info = classify(code[start:i])
                if kind == "func":
                    j = match(code, i)
                    info["name"] = qualify(info["name"])
                    info["sig_start"] = start
                    info["body_start"] = i + 1
                    info["body_end"] = j
                    info["end_line"] = code[j].line
                    info["first_line"] = code[start].line
                    info["doc"] = get_doc(cmap, start, code[start].line)
                    funcs.append(info)
                    i = j + 1
                    start = i
                    continue
                elif kind == "scope":
                    scope.append(info)
                    start = i + 1
                else:
                    j = match(code, i)
                    i = j + 1
                    continue
            elif t.v == ":" and i > start and code[i - 1].v in ACCESS:
                start = i + 1
        i += 1
    return funcs, protos


# ===========================================================================
# 4. Doxygen comment parsing
# ===========================================================================

def clean_comment(text):
    lines = []
    for raw in text.split("\n"):
        s = raw.strip()
        if s.startswith("//"):
            s = re.sub(r"^//[/!]*<?", "", s)
        else:
            s = re.sub(r"^/\*[*!]*<?", "", s)
            s = re.sub(r"\*+/$", "", s)
            s = re.sub(r"^\*+(?!/)", "", s)
        s = s.strip()
        if re.match(r"^[-=*_#/]{4,}$", s):
            s = ""
        lines.append(s)
    return lines


def parse_doc(text):
    doc = {"brief": "", "details": "", "params": {}, "ret": ""}
    if not text:
        return doc
    brief, details, ret = [], [], []
    cur = None
    cur_param = None
    for s in clean_comment(text):
        m = re.match(r"^[@\\](\w+)\s*(\[[^\]]*\])?\s*(.*)$", s)
        if m:
            cmd = m.group(1).lower()
            rest = m.group(3).strip()
            if cmd in ("brief", "short"):
                cur = "brief"
                brief.append(rest)
            elif cmd in ("param", "tparam"):
                pm = re.match(r"^(\S+)\s*(.*)$", rest)
                if pm:
                    nm = pm.group(1)
                    dirn = (m.group(2) or "").strip("[]").replace(" ", "").lower()
                    doc["params"][nm] = {"dir": dirn, "desc": pm.group(2)}
                    cur_param = nm
                    cur = "param"
            elif cmd in ("return", "returns", "result"):
                cur = "ret"
                ret.append(rest)
            elif cmd == "retval":
                cur = "ret"
                ret.append(rest)
            elif cmd in ("details", "note", "pre", "post", "remark", "remarks", "warning", "attention"):
                cur = "details"
                details.append(rest)
            else:
                cur = None
            continue
        if not s:
            if cur == "brief" and brief:
                cur = "details"
            continue
        if cur is None:
            if not brief:
                cur = "brief"
                brief.append(s)
            else:
                cur = "details"
                details.append(s)
        elif cur == "brief":
            brief.append(s)
        elif cur == "details":
            details.append(s)
        elif cur == "ret":
            ret.append(s)
        elif cur == "param" and cur_param:
            doc["params"][cur_param]["desc"] += " " + s
    doc["brief"] = " ".join(x for x in brief if x).strip()
    doc["details"] = " ".join(x for x in details if x).strip()
    doc["ret"] = "; ".join(x for x in ret if x).strip()
    return doc


def parse_params(toks):
    res = []
    if not toks:
        return res
    tb = template_brackets(toks)
    parts = [[]]
    d = 0
    td = 0
    for i, t in enumerate(toks):
        if t.k == "op":
            if i in tb:
                td += {"<": 1, ">": -1, ">>": -2}.get(t.v, 0)
            elif t.v in OPEN:
                d += 1
            elif t.v in CLOSE:
                d -= 1
            elif t.v == "," and d == 0 and td <= 0:
                parts.append([])
                continue
        parts[-1].append(t)
    for p in parts:
        p = strip_attrs(p)
        if not p:
            continue
        if len(p) == 1 and p[0].v == "void":
            continue
        if p[0].v == "...":
            res.append({"name": "...", "type": "", "dir": ""})
            continue
        d = 0
        for i, t in enumerate(p):
            if t.k == "op":
                if t.v in OPEN:
                    d += 1
                elif t.v in CLOSE:
                    d -= 1
                elif t.v == "=" and d == 0:
                    p = p[:i]
                    break
        name = ""
        typ = etext(p)
        fp = None
        for i in range(len(p) - 3):
            if is_op(p[i], "(") and p[i + 1].v in ("*", "&", "^") and p[i + 2].k == "id" and is_op(p[i + 3], ")"):
                fp = i + 2
                break
        if fp is not None:
            name = p[fp].v
            typ = etext(p[:fp] + p[fp + 1:])
        else:
            arr = []
            q = list(p)
            while q and is_op(q[-1], "]"):
                j = match_back(q, len(q) - 1)
                if j <= 0:
                    break
                arr = q[j:] + arr
                q = q[:j]
            if len(q) >= 2 and q[-1].k == "id" and q[-1].v not in BUILTIN_TYPES:
                name = q[-1].v
                typ = etext(q[:-1]) + etext(arr)
            else:
                typ = etext(p)
        res.append({"name": name, "type": typ, "dir": ""})
    return res


# ===========================================================================
# 5. Function body parser (AST)
# ===========================================================================

class Node(object):
    def __init__(self, kind, line, **kw):
        self.kind = kind
        self.line = line
        self.__dict__.update(kw)


class BodyParser(object):
    def __init__(self, toks):
        self.t = toks
        self.n = len(toks)

    def items(self, i, end):
        out = []
        while i < end:
            node, j = self.stmt(i, end)
            if j <= i:
                j = i + 1
            if node is not None:
                out.append(node)
            i = j
        return out

    def semi(self, i, end):
        d = 0
        j = i
        while j < end:
            t = self.t[j]
            if t.k == "op":
                if t.v in OPEN:
                    d += 1
                elif t.v in CLOSE:
                    d -= 1
                    if d < 0:
                        return j
                elif t.v == ";" and d == 0:
                    return j
            j += 1
        return end

    def sub(self, i, end):
        if i >= end:
            return Node("empty", 0), i
        node, j = self.stmt(i, end)
        if j <= i:
            j = i + 1
        if node is None:
            node = Node("empty", self.t[i].line)
        return node, j

    def paren(self, i, end):
        if i < end and is_op(self.t[i], "("):
            k = min(match(self.t, i), end - 1)
            return self.t[i + 1:k], k + 1
        return [], i

    def stmt(self, i, end):
        t = self.t[i]
        v = t.v
        L = t.line
        if t.k == "op":
            if v == "{":
                k = min(match(self.t, i), end)
                return Node("block", L, stmts=self.items(i + 1, k)), k + 1
            if v == ";":
                return None, i + 1
        elif t.k == "id":
            nxt = self.t[i + 1] if i + 1 < end else None
            if v == "if":
                j = i + 1
                while j < end and self.t[j].v in ("constexpr", "consteval"):
                    j += 1
                cond, j = self.paren(j, end)
                cond = split_top(cond, ";")[-1]
                then, j = self.sub(j, end)
                els = None
                if j < end and self.t[j].v == "else":
                    els, j = self.sub(j + 1, end)
                return Node("if", L, cond=cond, then=then, els=els), j
            if v == "for":
                inner, j = self.paren(i + 1, end)
                body, j = self.sub(j, end)
                parts = split_top(inner, ";")
                if len(parts) >= 3:
                    return Node("for", L, init=parts[0], cond=parts[1], step=parts[2], body=body), j
                rp = split_top(inner, ":")
                if len(rp) >= 2:
                    k = len(rp[0])
                    return Node("forrange", L, decl=rp[0], rng=inner[k + 1:], body=body), j
                return Node("for", L, init=[], cond=inner, step=[], body=body), j
            if v == "while":
                cond, j = self.paren(i + 1, end)
                body, j = self.sub(j, end)
                return Node("while", L, cond=cond, body=body), j
            if v == "do":
                body, j = self.sub(i + 1, end)
                cond = []
                if j < end and self.t[j].v == "while":
                    cond, j = self.paren(j + 1, end)
                    if j < end and is_op(self.t[j], ";"):
                        j += 1
                return Node("do", L, cond=cond, body=body), j
            if v == "switch":
                cond, j = self.paren(i + 1, end)
                body, j = self.sub(j, end)
                return Node("switch", L, expr=cond, body=body), j
            if v == "case":
                j = i + 1
                d = 0
                q = 0
                while j < end:
                    u = self.t[j]
                    if u.k == "op":
                        if u.v in OPEN:
                            d += 1
                        elif u.v in CLOSE:
                            d -= 1
                        elif u.v == "?":
                            q += 1
                        elif u.v == ":" and d == 0:
                            if q == 0:
                                break
                            q -= 1
                    j += 1
                return Node("case", L, values=self.t[i + 1:j]), j + 1
            if v == "default" and is_op(nxt, ":"):
                return Node("case", L, values=None), i + 2
            if v in ("return", "co_return"):
                j = self.semi(i + 1, end)
                return Node("return", L, expr=self.t[i + 1:j]), j + 1
            if v == "throw":
                j = self.semi(i + 1, end)
                return Node("throw", L, expr=self.t[i + 1:j]), j + 1
            if v in ("break", "continue"):
                j = self.semi(i + 1, end)
                return Node(v, L), j + 1
            if v == "goto":
                j = self.semi(i + 1, end)
                return Node("goto", L, label=etext(self.t[i + 1:j])), j + 1
            if v == "try":
                body, j = self.sub(i + 1, end)
                handlers = []
                while j < end and self.t[j].v == "catch":
                    param, j = self.paren(j + 1, end)
                    hb, j = self.sub(j, end)
                    handlers.append((param, hb))
                return Node("try", L, body=body, handlers=handlers), j
            if v == "else":
                return None, i + 1
            if is_op(nxt, ":") and v not in ACCESS:
                return Node("label", L, name=v), i + 2
        j = self.semi(i, end)
        if j == i:
            return None, i + 1
        return Node("expr", L, toks=self.t[i:j]), j + 1


def as_list(node):
    if node is None or node.kind == "empty":
        return []
    if node.kind == "block":
        return node.stmts
    return [node]


def flatten(stmts):
    for s in stmts:
        if s.kind == "block":
            for x in flatten(s.stmts):
                yield x
        else:
            yield s


# ===========================================================================
# 6. Statement analysis -> actions
# ===========================================================================

DECL_OK_OPS = {"*", "&", "&&", "::", "<", ">", ">>", ","}
NOT_DECL_START = {"delete", "return", "throw", "goto", "new", "co_await", "co_return", "typedef",
                  "using", "case", "sizeof"}
EXIT_CALLS = {"exit", "abort", "_exit", "_Exit", "quick_exit", "std::exit", "std::abort",
              "std::terminate", "longjmp"}


def split_decl(lhs):
    t = list(lhs)
    arr = []
    while t and is_op(t[-1], "]"):
        j = match_back(t, len(t) - 1)
        if j <= 0:
            return None
        arr = t[j:] + arr
        t = t[:j]
    if len(t) < 2 or t[-1].k != "id" or t[0].k != "id" or t[0].v in NOT_DECL_START:
        return None
    for u in t:
        if u.k == "op" and u.v not in DECL_OK_OPS:
            return None
        if u.k not in ("id", "op"):
            return None
    prev = t[-2]
    if not (prev.k == "id" or prev.v in ("*", "&", "&&", ">", ">>")):
        return None
    return t[:-1], [t[-1]] + arr


def is_call(toks):
    if not toks or not is_op(toks[-1], ")"):
        return False
    p = match_back(toks, len(toks) - 1)
    if p <= 0:
        return False
    chain = toks[:p]
    tb = template_brackets(toks)
    d = 0
    td = 0
    prev_operand = False
    for i, t in enumerate(chain):
        if t.k == "op":
            if i in tb:
                td += {"<": 1, ">": -1, ">>": -2}.get(t.v, 0)
                if td <= 0:
                    prev_operand = True
                continue
            if t.v in OPEN:
                d += 1
                continue
            if t.v in CLOSE:
                d -= 1
                if d == 0:
                    prev_operand = True
                continue
            if d > 0 or td > 0:
                continue
            if t.v in (".", "->", "::", "~") or (t.v == "*" and i == 0):
                prev_operand = False
                continue
            return False
        else:
            if d > 0 or td > 0:
                continue
            if prev_operand:
                return False
            prev_operand = True
    return prev_operand


def callee_name(toks):
    p = match_back(toks, len(toks) - 1)
    return compact(toks[:p])


def analyze_expr(toks, line):
    toks = list(toks)
    if len(toks) >= 3 and is_op(toks[0], "(") and toks[1].v == "void" and is_op(toks[2], ")"):
        toks = toks[3:]
    if not toks:
        return []
    tb = template_brackets(toks)
    d = 0
    ai = None
    for i, t in enumerate(toks):
        if t.k != "op":
            continue
        if t.v in OPEN:
            d += 1
        elif t.v in CLOSE:
            d -= 1
        elif d == 0 and t.v in ASSIGN_OPS and i not in tb:
            ai = i
            break
    if ai is not None:
        lhs = toks[:ai]
        rhs = toks[ai + 1:]
        o = toks[ai].v
        dec = split_decl(lhs) if o == "=" else None
        if dec:
            typ, name = dec
            parts = split_top(rhs, ",")
            acts = [{"k": "decl_init", "type": typ, "name": name, "rhs": parts[0], "line": line}]
            base = [x for x in typ if x.v not in ("*", "&", "&&")]
            for p in parts[1:]:
                eq = None
                for k, x in enumerate(p):
                    if is_op(x, "="):
                        eq = k
                        break
                if eq is not None and eq > 0:
                    acts.append({"k": "decl_init", "type": base, "name": [p[eq - 1]],
                                 "rhs": p[eq + 1:], "line": line})
            return acts
        if o == "=":
            inner_has_assign = any(op_v == "=" for _, op_v in top_binops(rhs))
            if inner_has_assign:
                inner = analyze_expr(rhs, line)
                if inner and inner[-1]["k"] == "assign":
                    return inner + [{"k": "assign", "lhs": lhs, "rhs": inner[-1]["lhs"], "line": line}]
            return [{"k": "assign", "lhs": lhs, "rhs": rhs, "line": line}]
        if o == "+=":
            return [{"k": "add", "lhs": lhs, "rhs": rhs, "line": line}]
        if o == "-=":
            return [{"k": "sub", "lhs": lhs, "rhs": rhs, "line": line}]
        return [{"k": "opassign", "lhs": lhs, "op": o[:-1], "rhs": rhs, "line": line}]
    if len(toks) >= 2:
        if toks[-1].k == "op" and toks[-1].v in ("++", "--") and not top_binops(toks[:-1]):
            return [{"k": "inc" if toks[-1].v == "++" else "dec", "x": toks[:-1], "line": line}]
        if toks[0].k == "op" and toks[0].v in ("++", "--") and not top_binops(toks[1:]):
            return [{"k": "inc" if toks[0].v == "++" else "dec", "x": toks[1:], "line": line}]
    if is_call(toks):
        return [{"k": "call", "expr": toks, "line": line}]
    if toks[0].k == "id" and toks[0].v not in NOT_DECL_START:
        dec = split_decl(toks)
        if dec:
            return [{"k": "decl", "type": dec[0], "name": dec[1], "line": line}]
        parts = split_top(toks, ",")
        if len(parts) > 1:
            dec = split_decl(parts[0])
            if dec:
                return [{"k": "decl", "type": dec[0], "name": dec[1], "line": line}]
        if is_op(toks[-1], ")"):
            p = match_back(toks, len(toks) - 1)
            if p >= 2:
                dec = split_decl(toks[:p])
                if dec:
                    return [{"k": "construct", "type": dec[0], "name": dec[1],
                             "args": toks[p + 1:-1], "line": line}]
    return [{"k": "eval", "expr": toks, "line": line}]


def actions_of(s, brk):
    k = s.kind
    if k == "expr":
        return [a for a in analyze_expr(s.toks, s.line) if a["k"] != "decl"]
    if k == "return":
        return [{"k": "return", "expr": s.expr, "line": s.line}]
    if k == "break":
        return [{"k": "break", "line": s.line}] if brk == "loop" else []
    if k == "continue":
        return [{"k": "continue", "line": s.line}]
    if k == "goto":
        return [{"k": "goto", "label": s.label, "line": s.line}]
    if k == "throw":
        return [{"k": "throw", "expr": s.expr, "line": s.line}]
    return []


def terminates(s):
    if s is None:
        return False
    k = s.kind
    if k in ("return", "throw", "goto", "break", "continue"):
        return True
    if k == "block":
        return any(terminates(x) for x in s.stmts)
    if k == "if":
        return s.els is not None and terminates(s.then) and terminates(s.els)
    if k == "expr" and is_call(s.toks):
        return callee_name(s.toks) in EXIT_CALLS
    return False


def canonical_for(init, cond, step):
    """Recognises for (i = a; i < b; i++) -> (var, a, b, down)"""
    acts = analyze_expr(init, 0) if init else []
    if len(acts) != 1:
        return None
    a = acts[0]
    if a["k"] == "decl_init":
        var_t = a["name"]
        start = a["rhs"]
    elif a["k"] == "assign":
        var_t = a["lhs"]
        start = a["rhs"]
    else:
        return None
    if len(var_t) != 1 or var_t[0].k != "id":
        return None
    var = var_t[0].v
    cond = strip_parens(cond)
    ops = top_binops(cond)
    if len(ops) != 1 or ops[0][1] not in ("<", "<=", ">", ">=", "!="):
        return None
    i, o = ops[0]
    left, right = cond[:i], cond[i + 1:]
    if len(left) != 1 or left[0].v != var:
        return None
    sv = [t.v for t in step]
    inc = sv in ([var, "++"], ["++", var], [var, "+=", "1"], [var, "=", var, "+", "1"])
    dec = sv in ([var, "--"], ["--", var], [var, "-=", "1"], [var, "=", var, "-", "1"])

    def adj(toks, delta):
        if len(toks) == 1 and toks[0].k == "num" and re.match(r"^\d+[uUlL]*$", toks[0].v):
            return [Tok("num", str(int(re.sub(r"[uUlL]", "", toks[0].v)) + delta))]
        w = paren_wrap(toks) if any(v not in ("+", "-", "*", "/", "%") for _, v in top_binops(toks)) else list(toks)
        return w + [mkop("-" if delta < 0 else "+"), Tok("num", str(abs(delta)))]

    if inc and o in ("<", "<=", "!="):
        return var, start, (right if o == "<=" else adj(right, -1)), False
    if dec and o in (">", ">="):
        return var, start, (right if o == ">=" else adj(right, +1)), True
    return None


def is_forever(cond):
    c = [t.v for t in strip_parens(cond)]
    return c in ([], ["1"], ["true"], ["TRUE"])


def loop_desc(s):
    if s.kind == "for":
        if not s.init and not s.step and is_forever(s.cond):
            return {"t": "forever"}
        c = canonical_for(s.init, s.cond, s.step)
        if c:
            return {"t": "count", "v": c[0], "a": c[1], "b": c[2], "down": c[3]}
        return {"t": "for", "init": s.init, "cond": s.cond, "step": s.step}
    if s.kind == "forrange":
        ids = [t.v for t in s.decl if t.k == "id"]
        return {"t": "range", "v": ids[-1] if ids else etext(s.decl), "r": s.rng}
    if s.kind == "while":
        if is_forever(s.cond):
            return {"t": "forever"}
        return {"t": "while", "c": s.cond}
    return {"t": "do", "c": s.cond}


# ===========================================================================
# 7. LLR generation
# ===========================================================================

CS, CE = u"\u27e6", u"\u27e7"     # code fragment markers (formatted per output type)


def C(s):
    return CS + s + CE


def join_en(items, conj="and"):
    if len(items) <= 1:
        return "".join(items)
    if len(items) == 2:
        return items[0] + " " + conj + " " + items[1]
    return ", ".join(items[:-1]) + ", " + conj + " " + items[-1]


def join_tr(items, conj="ve"):
    if len(items) <= 1:
        return "".join(items)
    return ", ".join(items[:-1]) + " " + conj + " " + items[-1]


def collect(stmts, ctx, out, brk):
    """Walks the body and collects (context, actions) groups."""
    base_ctx = list(ctx)
    ctx = list(ctx)
    cur = []
    state = {"dead": False}

    def flush():
        if cur:
            out.append((list(ctx), list(cur)))
            del cur[:]

    for s in flatten(stmts):
        k = s.kind
        if k == "label":
            flush()
            state["dead"] = False
            ctx[:] = base_ctx      # a label can be reached via goto: earlier conditions no longer hold
            continue
        if state["dead"]:
            continue
        if k in ("expr", "return", "break", "continue", "goto", "throw"):
            cur.extend(actions_of(s, brk))
            if terminates(s):
                flush()
                state["dead"] = True
            continue
        if k in ("empty", "case"):
            continue
        flush()
        if k == "if":
            conds = split_and(s.cond)
            collect(as_list(s.then), ctx + [("cond", c) for c in conds], out, brk)
            if s.els is not None:
                collect(as_list(s.els), ctx + [("cond", c) for c in neg_conds(s.cond)], out, brk)
            tt = terminates(s.then)
            et = s.els is not None and terminates(s.els)
            if tt and et:
                state["dead"] = True
            elif tt:
                ctx.extend(("cond", c) for c in neg_conds(s.cond))
            elif et:
                ctx.extend(("cond", c) for c in conds)
        elif k in ("for", "forrange", "while", "do"):
            collect(as_list(s.body), ctx + [("loop", loop_desc(s))], out, "loop")
        elif k == "switch":
            collect_switch(s, ctx, out)
        elif k == "try":
            collect(as_list(s.body), ctx, out, brk)
            for param, hb in s.handlers:
                collect(as_list(hb), ctx + [("catch", param)], out, brk)
    flush()


def collect_switch(s, ctx, out):
    items = list(flatten(as_list(s.body)))
    groups = []
    for st in items:
        if st.kind == "case":
            if groups and not groups[-1][1]:
                groups[-1][0].append(st.values)
            else:
                groups.append([[st.values], []])
        elif groups:
            groups[-1][1].append(st)
    explicit = [v for g in groups for v in g[0] if v is not None]
    x = paren_wrap(strip_parens(s.expr))
    for gi, (labels, _) in enumerate(groups):
        combined = []
        stop = False
        for gj in range(gi, len(groups)):
            for st in groups[gj][1]:
                if st.kind == "break":
                    stop = True
                    break
                combined.append(st)
                if terminates(st):
                    stop = True
                    break
            if stop:
                break
        cond = None
        if any(v is None for v in labels):
            others = [v for v in explicit if not any(v is w for w in labels)]
            if others:
                cond = join_ops([x + [mkop("!=")] + paren_wrap(v) for v in others], "&&")
        else:
            cond = join_ops([x + [mkop("==")] + paren_wrap(v) for v in labels], "||")
        collect(combined, ctx + ([("cond", cond)] if cond else []), out, "switch")


def act_phrase(a, lang):
    """en: str  |  tr: (short verb form, suffix)"""
    k = a["k"]

    def e(t):
        return C(etext(t, lang))

    if k in ("assign", "decl_init"):
        lhs = a["lhs"] if k == "assign" else a["name"]
        if lang == "en":
            return "set %s to %s" % (e(lhs), e(a["rhs"]))
        return ("%s değişkenine %s değerini atamalı" % (e(lhs), e(a["rhs"])), "dır")
    if k == "add":
        if lang == "en":
            return "add %s to %s" % (e(a["rhs"]), e(a["lhs"]))
        return ("%s değişkenine %s değerini eklemeli" % (e(a["lhs"]), e(a["rhs"])), "dir")
    if k == "sub":
        if lang == "en":
            return "subtract %s from %s" % (e(a["rhs"]), e(a["lhs"]))
        return ("%s değişkeninden %s değerini çıkarmalı" % (e(a["lhs"]), e(a["rhs"])), "dır")
    if k == "opassign":
        expr = C(etext(a["lhs"], lang) + " " + a["op"] + " " + etext(paren_wrap(a["rhs"]), lang))
        if lang == "en":
            return "set %s to %s" % (e(a["lhs"]), expr)
        return ("%s değişkenini %s olarak güncellemeli" % (e(a["lhs"]), expr), "dir")
    if k in ("inc", "dec"):
        if lang == "en":
            return "%s %s by 1" % ("increment" if k == "inc" else "decrement", e(a["x"]))
        return ("%s değerini 1 %s" % (e(a["x"]), "artırmalı" if k == "inc" else "azaltmalı"), "dır")
    if k == "call":
        if lang == "en":
            return "call %s" % e(a["expr"])
        return ("%s fonksiyonunu çağırmalı" % e(a["expr"]), "dır")
    if k == "construct":
        args = etext(a["args"], lang)
        if lang == "en":
            return "create %s of type %s%s" % (e(a["name"]), e(a["type"]),
                                               (" from " + C(args)) if args else "")
        return ("%s tipinde %s nesnesini %soluşturmalı" % (e(a["type"]), e(a["name"]),
                                                          (C(args) + " ile ") if args else ""), "dır")
    if k == "return":
        if a["expr"]:
            if lang == "en":
                return "return %s" % e(a["expr"])
            return ("%s değerini döndürmeli" % e(a["expr"]), "dir")
        if lang == "en":
            return "return to the caller"
        return ("çağırana dönmeli", "dir")
    if k == "break":
        return "exit the loop" if lang == "en" else ("döngüden çıkmalı", "dır")
    if k == "continue":
        if lang == "en":
            return "continue with the next iteration of the loop"
        return ("döngünün bir sonraki adımına geçmeli", "dir")
    if k == "goto":
        if lang == "en":
            return "jump to label %s" % C(a["label"])
        return ("%s etiketine atlamalı" % C(a["label"]), "dır")
    if k == "throw":
        if a["expr"]:
            if lang == "en":
                return "throw %s" % e(a["expr"])
            return ("%s istisnasını fırlatmalı" % e(a["expr"]), "dır")
        if lang == "en":
            return "rethrow the current exception"
        return ("yakalanan istisnayı yeniden fırlatmalı", "dır")
    if lang == "en":
        return "evaluate %s" % e(a["expr"])
    return ("%s ifadesini işletmeli" % e(a["expr"]), "dir")


def loop_clause(d, lang):
    t = d["t"]
    if t == "count":
        if lang == "en":
            return "for each value of %s from %s %sto %s" % (
                C(d["v"]), C(etext(d["a"], lang)), "down " if d["down"] else "", C(etext(d["b"], lang)))
        return "%s değişkeninin %s ile %s arasındaki her değeri için" % (
            C(d["v"]), C(etext(d["a"], lang)), C(etext(d["b"], lang)))
    if t == "for":
        txt = C("for (%s; %s; %s)" % (etext(d["init"], lang), etext(d["cond"], lang), etext(d["step"], lang)))
        if lang == "en":
            return "in each iteration of the loop %s" % txt
        return "%s döngüsünün her adımında" % txt
    if t == "range":
        if lang == "en":
            return "for each element %s of %s" % (C(d["v"]), C(etext(d["r"], lang)))
        return "%s içindeki her %s elemanı için" % (C(etext(d["r"], lang)), C(d["v"]))
    if t == "while":
        if lang == "en":
            return "while %s holds" % C(etext(d["c"], lang))
        return "%s koşulu sağlandığı sürece" % C(etext(d["c"], lang))
    if t == "do":
        if lang == "en":
            return "in each iteration of the loop that runs at least once and repeats while %s holds" % \
                   C(etext(d["c"], lang))
        return "en az bir kez çalışan ve %s koşulu sağlandığı sürece tekrarlanan döngünün her adımında" % \
               C(etext(d["c"], lang))
    if lang == "en":
        return "in each iteration of the endless loop"
    return "sonsuz döngünün her adımında"


def catch_clause(param, lang):
    p = etext(param, lang)
    if p == "...":
        return "when any exception is caught" if lang == "en" else "herhangi bir istisna yakalandığında"
    if lang == "en":
        return "when an exception %s is caught" % C(p)
    return "%s istisnası yakalandığında" % C(p)


def ctx_clauses(ctx, lang):
    clauses = []
    conds = []

    def flush():
        if conds:
            items = [C(etext(c, lang)) for c in conds]
            if lang == "en":
                clauses.append("when " + join_en(items))
            else:
                clauses.append(join_tr(items) + (" koşulları" if len(items) > 1 else " koşulu") + " sağlandığında")
            del conds[:]

    for kind, val in ctx:
        if kind == "cond":
            conds.append(val)
        else:
            flush()
            clauses.append(loop_clause(val, lang) if kind == "loop" else catch_clause(val, lang))
    flush()
    return clauses


def req_sentence(fn, ctx, acts, lang):
    clauses = ctx_clauses(ctx, lang)
    if lang == "en":
        phrases = [act_phrase(a, lang) for a in acts]
        main = "the %s function shall %s." % (C(fn), join_en(phrases))
        if clauses:
            s = ", ".join(clauses)
            return s[0].upper() + s[1:] + ", " + main
        return main[0].upper() + main[1:]
    phrases = [act_phrase(a, lang) for a in acts]
    shorts = [p[0] for p in phrases]
    shorts[-1] = shorts[-1] + phrases[-1][1]
    s = C(fn) + " fonksiyonu"
    if clauses:
        s += ", " + ", ".join(clauses) + ","
    return s + " " + join_tr(shorts) + "."


DIR_WORDS = {"en": {"in": "input", "out": "output", "in,out": "input/output", "inout": "input/output"},
             "tr": {"in": "giriş", "out": "çıkış", "in,out": "giriş/çıkış", "inout": "giriş/çıkış"}}


def interface_sentence(fi, lang):
    items = []
    for p in fi["params"]:
        if p["name"] == "...":
            items.append(C("..."))
            continue
        extra = C(p["type"]) if p["type"] else ""
        if p.get("dir"):
            extra += ", " + DIR_WORDS[lang].get(p["dir"], p["dir"])
        if p["name"]:
            items.append(C(p["name"]) + (" (" + extra + ")" if extra else ""))
        else:
            items.append(extra)
    ret = fi["ret_text"]
    ctor = not ret
    void = ret == "void"
    fn = C(fi["name"])
    if lang == "en":
        s = "The %s function shall " % fn
        if not items:
            s += "take no parameters"
        elif len(items) == 1:
            s += "accept the parameter " + items[0]
        else:
            s += "accept the parameters " + join_en(items)
        if ctor:
            return s + "."
        if void:
            return s + " and shall not return a value."
        return s + " and shall return a value of type %s." % C(ret)
    s = fn + " fonksiyonu "
    if not items:
        s += "parametre almamalı"
    elif len(items) == 1:
        s += items[0] + " parametresini almalı"
    else:
        s += join_tr(items) + " parametrelerini almalı"
    if ctor:
        return s + "dır."
    if void:
        return s + " ve değer döndürmemelidir."
    return s + " ve %s tipinde bir değer döndürmelidir." % C(ret)


def id_part(s):
    return re.sub(r"[^A-Za-z0-9]+", "_", s).strip("_").upper() or "X"


def make_llrs(fi, ast, opts, counters):
    lang = opts.lang
    ui = UI[lang]
    mod = id_part(os.path.splitext(os.path.basename(fi["file"]))[0])
    fnid = id_part(fi["name"])
    recs = []

    def new_id():
        key = (mod, fnid)
        counters[key] = counters.get(key, 0) + 1
        return "%s-%s-%s-%03d" % (opts.prefix, mod, fnid, counters[key])

    if not opts.no_interface:
        recs.append({"id": new_id(), "type": ui["interface"], "text": interface_sentence(fi, lang),
                     "lines": str(fi["line"])})
    groups = []
    collect(ast, [], groups, None)
    for ctx, acts in groups:
        chunks = [[a] for a in acts] if opts.granularity == "statement" else [acts]
        for ch in chunks:
            if not ch:
                continue
            lines = [a["line"] for a in ch if a.get("line")]
            if lines:
                lo, hi = min(lines), max(lines)
                ltxt = str(lo) if lo == hi else "%d-%d" % (lo, hi)
            else:
                ltxt = ""
            recs.append({"id": new_id(), "type": ui["functional"], "text": req_sentence(fi["name"], ctx, ch, lang),
                         "lines": ltxt})
    return recs


# ===========================================================================
# 8. Pseudocode generation
# ===========================================================================

PSEUDO = {
    "en": {
        "func": "FUNCTION {name}({params})", "returns": " RETURNS {ret}", "endfunc": "END FUNCTION",
        "if": "IF {c} THEN", "elseif": "ELSE IF {c} THEN", "else": "ELSE", "endif": "END IF",
        "count": "FOR {v} FROM {a} TO {b}", "countdown": "FOR {v} FROM {a} DOWN TO {b}",
        "forgen": "FOR ({init}; {cond}; {step})", "range": "FOR EACH {v} IN {r}", "endfor": "END FOR",
        "forever": "LOOP FOREVER", "endforever": "END LOOP",
        "while": "WHILE {c} DO", "endwhile": "END WHILE", "do": "DO", "dowhile": "LOOP WHILE {c}",
        "switch": "SELECT {e}", "case": "CASE {v}:", "default": "OTHERWISE:", "endswitch": "END SELECT",
        "return": "RETURN {e}", "returnv": "RETURN", "break": "BREAK", "continue": "CONTINUE",
        "goto": "GO TO {l}", "label": "{l}:", "throw": "THROW {e}", "rethrow": "RETHROW",
        "try": "TRY", "catch": "CATCH {p}", "endtry": "END TRY",
        "assign": "{l} := {r}", "decl_init": "DECLARE {n} := {r}", "decl": "DECLARE {n} : {t}",
        "inc": "INCREMENT {x}", "dec": "DECREMENT {x}", "call": "CALL {c}",
        "construct": "CREATE {n} : {t}({a})", "eval": "EVALUATE {e}",
    },
    "tr": {
        "func": "FONKSİYON {name}({params})", "returns": " DÖNDÜRÜR {ret}", "endfunc": "FONKSİYON SONU",
        "if": "EĞER {c} İSE", "elseif": "DEĞİLSE EĞER {c} İSE", "else": "DEĞİLSE", "endif": "EĞER SONU",
        "count": "DÖNGÜ {v} = {a} .. {b}", "countdown": "DÖNGÜ {v} = {a} .. {b} (AZALAN)",
        "forgen": "DÖNGÜ ({init}; {cond}; {step})", "range": "HER {v} İÇİN ({r} İÇİNDE)",
        "endfor": "DÖNGÜ SONU", "forever": "SONSUZ DÖNGÜ", "endforever": "DÖNGÜ SONU",
        "while": "İKEN {c} YAP", "endwhile": "İKEN SONU", "do": "TEKRARLA", "dowhile": "İKEN {c}",
        "switch": "SEÇ {e}", "case": "DURUM {v}:", "default": "DİĞER DURUMLAR:", "endswitch": "SEÇ SONU",
        "return": "DÖNDÜR {e}", "returnv": "DÖN", "break": "ÇIK", "continue": "DEVAM ET",
        "goto": "GİT {l}", "label": "{l}:", "throw": "FIRLAT {e}", "rethrow": "YENİDEN FIRLAT",
        "try": "DENE", "catch": "YAKALA {p}", "endtry": "DENE SONU",
        "assign": "{l} := {r}", "decl_init": "TANIMLA {n} := {r}", "decl": "TANIMLA {n} : {t}",
        "inc": "ARTIR {x}", "dec": "AZALT {x}", "call": "ÇAĞIR {c}",
        "construct": "OLUŞTUR {n} : {t}({a})", "eval": "İŞLET {e}",
    },
}


class Pseudo(object):
    def __init__(self, lang):
        self.lang = lang
        self.P = PSEUDO[lang]
        self.lines = []

    def e(self, toks):
        return etext(toks, self.lang)

    def emit(self, depth, text):
        self.lines.append("    " * max(depth, 0) + text)

    def function(self, fi, ast):
        params = []
        for p in fi["params"]:
            if p["name"] and p["type"]:
                params.append("%s: %s" % (p["name"], p["type"]))
            else:
                params.append(p["name"] or p["type"])
        head = self.P["func"].format(name=fi["name"], params=", ".join(params))
        if fi["ret_text"] and fi["ret_text"] != "void":
            head += self.P["returns"].format(ret=fi["ret_text"])
        self.emit(0, head)
        for s in ast:
            self.stmt(s, 1)
        self.emit(0, self.P["endfunc"])
        return self.lines

    def body(self, node, depth):
        for s in as_list(node):
            self.stmt(s, depth)

    def action(self, a, depth):
        P = self.P
        k = a["k"]
        e = self.e
        if k == "assign":
            t = P["assign"].format(l=e(a["lhs"]), r=e(a["rhs"]))
        elif k == "decl_init":
            t = P["decl_init"].format(n=e(a["name"]), r=e(a["rhs"]))
        elif k == "decl":
            t = P["decl"].format(n=e(a["name"]), t=e(a["type"]))
        elif k in ("add", "sub", "opassign"):
            o = {"add": "+", "sub": "-"}.get(k) or a["op"]
            t = P["assign"].format(l=e(a["lhs"]), r="%s %s %s" % (e(a["lhs"]), o, e(paren_wrap(a["rhs"]))))
        elif k == "inc":
            t = P["inc"].format(x=e(a["x"]))
        elif k == "dec":
            t = P["dec"].format(x=e(a["x"]))
        elif k == "call":
            t = P["call"].format(c=e(a["expr"]))
        elif k == "construct":
            t = P["construct"].format(n=e(a["name"]), t=e(a["type"]), a=e(a["args"]))
        else:
            t = P["eval"].format(e=e(a["expr"]))
        self.emit(depth, t)

    def stmt(self, s, depth):
        P = self.P
        k = s.kind
        if k == "block":
            for x in s.stmts:
                self.stmt(x, depth)
        elif k == "if":
            self.emit(depth, P["if"].format(c=self.e(s.cond)))
            self.body(s.then, depth + 1)
            els = s.els
            while els is not None and els.kind != "empty":
                if els.kind == "if":
                    self.emit(depth, P["elseif"].format(c=self.e(els.cond)))
                    self.body(els.then, depth + 1)
                    els = els.els
                else:
                    self.emit(depth, P["else"])
                    self.body(els, depth + 1)
                    els = None
            self.emit(depth, P["endif"])
        elif k in ("for", "forrange", "while", "do"):
            d = loop_desc(s)
            t = d["t"]
            if k == "do":
                self.emit(depth, P["do"])
                self.body(s.body, depth + 1)
                self.emit(depth, P["dowhile"].format(c=self.e(s.cond)))
                return
            if t == "forever":
                head, tail = P["forever"], P["endforever"]
            elif t == "count":
                head = P["countdown" if d["down"] else "count"].format(v=d["v"], a=self.e(d["a"]), b=self.e(d["b"]))
                tail = P["endfor"]
            elif t == "for":
                head = P["forgen"].format(init=self.e(d["init"]), cond=self.e(d["cond"]), step=self.e(d["step"]))
                tail = P["endfor"]
            elif t == "range":
                head = P["range"].format(v=d["v"], r=self.e(d["r"]))
                tail = P["endfor"]
            else:
                head = P["while"].format(c=self.e(d["c"]))
                tail = P["endwhile"]
            self.emit(depth, head)
            self.body(s.body, depth + 1)
            self.emit(depth, tail)
        elif k == "switch":
            self.emit(depth, P["switch"].format(e=self.e(strip_parens(s.expr))))
            for x in flatten(as_list(s.body)):
                if x.kind == "case":
                    if x.values is None:
                        self.emit(depth + 1, P["default"])
                    else:
                        self.emit(depth + 1, P["case"].format(v=self.e(x.values)))
                else:
                    self.stmt(x, depth + 2)
            self.emit(depth, P["endswitch"])
        elif k == "case":
            self.emit(depth, P["default"] if s.values is None else P["case"].format(v=self.e(s.values)))
        elif k == "return":
            self.emit(depth, P["return"].format(e=self.e(s.expr)) if s.expr else P["returnv"])
        elif k == "break":
            self.emit(depth, P["break"])
        elif k == "continue":
            self.emit(depth, P["continue"])
        elif k == "goto":
            self.emit(depth, P["goto"].format(l=s.label))
        elif k == "label":
            self.emit(depth - 1, P["label"].format(l=s.name))
        elif k == "throw":
            self.emit(depth, P["throw"].format(e=self.e(s.expr)) if s.expr else P["rethrow"])
        elif k == "try":
            self.emit(depth, P["try"])
            self.body(s.body, depth + 1)
            for param, hb in s.handlers:
                self.emit(depth, P["catch"].format(p=self.e(param)))
                self.body(hb, depth + 1)
            self.emit(depth, P["endtry"])
        elif k == "expr":
            for a in analyze_expr(s.toks, s.line):
                self.action(a, depth)


# ===========================================================================
# 9. Outputs
# ===========================================================================

UI = {
    "tr": {
        "title": "LLR Raporu (Düşük Seviye Gereksinimler)", "project": "Proje", "date": "Tarih",
        "files": "Dosya", "functions": "Fonksiyon", "llrs": "LLR", "search": "Ara: fonksiyon, ID, metin...",
        "signature": "İmza", "desc": "Açıklama", "pseudo": "Pseudocode", "id": "ID", "req": "Gereksinim",
        "type": "Tür", "lines": "Satır", "interface": "Arayüz", "functional": "Fonksiyonel",
        "params": "Parametreler", "returns": "Dönüş", "nodesc": "Kaynak kodda açıklama yok.",
        "file": "Dosya", "function": "Fonksiyon", "toc": "İçindekiler",
        "note": "Bu rapor llrgen ile kaynak koddan otomatik üretilmiştir. Gereksinimler mühendislik "
                "incelemesinden geçirilmeli ve gerektiğinde düzenlenmelidir.",
        "error": "Bu fonksiyon ayrıştırılamadı", "source": "Kaynak",
    },
    "en": {
        "title": "LLR Report (Low-Level Requirements)", "project": "Project", "date": "Date",
        "files": "Files", "functions": "Functions", "llrs": "LLRs", "search": "Search: function, ID, text...",
        "signature": "Signature", "desc": "Description", "pseudo": "Pseudocode", "id": "ID",
        "req": "Requirement", "type": "Type", "lines": "Lines", "interface": "Interface",
        "functional": "Functional", "params": "Parameters", "returns": "Returns",
        "nodesc": "No description in source code.", "file": "File", "function": "Function",
        "toc": "Contents",
        "note": "This report was generated automatically from source code by llrgen. The requirements "
                "must be reviewed by engineering and edited where necessary.",
        "error": "This function could not be parsed", "source": "Source",
    },
}

CODE_RE = re.compile(CS + "(.*?)" + CE, re.S)


def r_html(text):
    out = []
    pos = 0
    for m in CODE_RE.finditer(text):
        out.append(html.escape(text[pos:m.start()]))
        out.append("<code>" + html.escape(m.group(1)) + "</code>")
        pos = m.end()
    out.append(html.escape(text[pos:]))
    return "".join(out)


def r_md(text):
    def code(m):
        s = m.group(1)
        return "`` " + s + " ``" if "`" in s else "`" + s + "`"
    return CODE_RE.sub(code, text)


def r_plain(text):
    return CODE_RE.sub(lambda m: "'" + m.group(1) + "'", text)


CSS = """
*{box-sizing:border-box}body{margin:0;font:14px/1.5 -apple-system,Segoe UI,Roboto,Arial,sans-serif;color:#1f2328;background:#f6f8fa}
header{background:#24292f;color:#fff;padding:16px 24px}header h1{margin:0 0 4px;font-size:20px}
header .meta{opacity:.8;font-size:13px}header input{margin-top:10px;width:100%;max-width:480px;padding:7px 10px;border-radius:6px;border:0;font-size:14px}
.wrap{display:flex;align-items:flex-start}
nav{position:sticky;top:0;width:280px;max-height:100vh;overflow:auto;padding:12px 16px;background:#fff;border-right:1px solid #d0d7de;font-size:13px;flex-shrink:0}
nav b{display:block;margin:10px 0 4px;word-break:break-all}nav a{display:block;color:#0969da;text-decoration:none;padding:1px 0 1px 8px;word-break:break-all}
nav a:hover{text-decoration:underline}
main{flex:1;padding:16px 24px;min-width:0}
.note{background:#fff8c5;border:1px solid #d4a72c66;padding:8px 12px;border-radius:6px;margin-bottom:16px}
h2.file{font-size:16px;margin:24px 0 8px;padding-bottom:4px;border-bottom:2px solid #d0d7de;word-break:break-all}
article{background:#fff;border:1px solid #d0d7de;border-radius:8px;padding:14px 18px;margin:0 0 16px}
article h3{margin:0;font-size:16px;font-family:Consolas,Menlo,monospace}
.loc{color:#57606a;font-size:12px;margin-bottom:8px}
pre{background:#f6f8fa;border:1px solid #d0d7de;border-radius:6px;padding:10px 12px;overflow:auto;font:12.5px/1.45 Consolas,Menlo,monospace;margin:6px 0 10px}
.sig{background:#eef4ff}
code{background:#eff1f3;border-radius:4px;padding:1px 4px;font:12.5px Consolas,Menlo,monospace}
table{border-collapse:collapse;width:100%;margin-top:6px}th,td{border:1px solid #d0d7de;padding:6px 8px;text-align:left;vertical-align:top}
th{background:#f6f8fa;font-size:12px}td.id{white-space:nowrap;font:12px Consolas,Menlo,monospace}td.ln{white-space:nowrap;color:#57606a}
.err{color:#cf222e}summary{cursor:pointer;font-weight:600;margin-top:6px}ul.params{margin:4px 0 8px;padding-left:20px}
@media print{nav,header input{display:none}body{background:#fff}article{break-inside:avoid-page}}
"""

JS = """
document.getElementById('q').addEventListener('input',function(){var q=this.value.toLowerCase();
document.querySelectorAll('article').forEach(function(a){a.style.display=a.textContent.toLowerCase().indexOf(q)>=0?'':'none';});});
"""


def write_html(path, funcs, opts, stats):
    ui = UI[opts.lang]
    o = []
    o.append("<!DOCTYPE html><html lang='%s'><head><meta charset='utf-8'><title>%s</title><style>%s</style></head><body>"
             % (opts.lang, html.escape(ui["title"]), CSS))
    o.append("<header><h1>%s</h1><div class='meta'>%s: %s &middot; %s: %s &middot; %s: %d &middot; %s: %d &middot; %s: %d</div>"
             "<input id='q' placeholder='%s'></header>" % (
                 html.escape(ui["title"]), ui["project"], html.escape(stats["project"]), ui["date"], stats["date"],
                 ui["files"], stats["files"], ui["functions"], stats["functions"], ui["llrs"], stats["llrs"],
                 html.escape(ui["search"])))
    o.append("<div class='wrap'><nav><b>%s</b>" % ui["toc"])
    cur = None
    for i, f in enumerate(funcs):
        if f["file"] != cur:
            cur = f["file"]
            o.append("<b>%s</b>" % html.escape(cur))
        o.append("<a href='#f%d'>%s</a>" % (i, html.escape(f["name"])))
    o.append("</nav><main><div class='note'>%s</div>" % html.escape(ui["note"]))
    cur = None
    for i, f in enumerate(funcs):
        if f["file"] != cur:
            cur = f["file"]
            o.append("<h2 class='file'>%s</h2>" % html.escape(cur))
        o.append("<article id='f%d'><h3>%s</h3><div class='loc'>%s:%d-%d</div>" % (
            i, html.escape(f["name"]), html.escape(f["file"]), f["line"], f["end_line"]))
        o.append("<pre class='sig'>%s</pre>" % html.escape(f["signature"]))
        doc = f["doc"]
        desc = " ".join(x for x in (doc["brief"], doc["details"]) if x)
        o.append("<div><b>%s:</b> %s</div>" % (ui["desc"], html.escape(desc) if desc else "<i>%s</i>" % ui["nodesc"]))
        if doc["params"] or doc["ret"]:
            o.append("<ul class='params'>")
            for nm, pd in doc["params"].items():
                o.append("<li><code>%s</code>%s %s</li>" % (html.escape(nm),
                         (" [" + html.escape(pd["dir"]) + "]") if pd["dir"] else "", html.escape(pd["desc"])))
            if doc["ret"]:
                o.append("<li><b>%s:</b> %s</li>" % (ui["returns"], html.escape(doc["ret"])))
            o.append("</ul>")
        if f.get("error"):
            o.append("<p class='err'>%s: %s</p>" % (ui["error"], html.escape(f["error"])))
        o.append("<details open><summary>%s</summary><pre>%s</pre></details>" % (
            ui["pseudo"], html.escape("\n".join(f["pseudo"]))))
        o.append("<table><tr><th>%s</th><th>%s</th><th>%s</th><th>%s</th></tr>" % (
            ui["id"], ui["type"], ui["req"], ui["lines"]))
        for r in f["llrs"]:
            o.append("<tr><td class='id'>%s</td><td>%s</td><td>%s</td><td class='ln'>%s</td></tr>" % (
                html.escape(r["id"]), html.escape(r["type"]), r_html(r["text"]), html.escape(r["lines"])))
        o.append("</table></article>")
    o.append("</main></div><script>%s</script></body></html>" % JS)
    with open(path, "w", encoding="utf-8") as fh:
        fh.write("\n".join(o))


def write_md(path, funcs, opts, stats):
    ui = UI[opts.lang]
    o = ["# %s {#llr_report}" % ui["title"], "",
         "%s: %s | %s: %s | %s: %d | %s: %d" % (ui["project"], stats["project"], ui["date"], stats["date"],
                                                ui["functions"], stats["functions"], ui["llrs"], stats["llrs"]),
         "", "> " + ui["note"], ""]
    cur = None
    for f in funcs:
        if f["file"] != cur:
            cur = f["file"]
            o += ["## %s: `%s`" % (ui["file"], cur), ""]
        o += ["### `%s`" % f["name"], "",
              "*%s: `%s:%d-%d`*" % (ui["source"], f["file"], f["line"], f["end_line"]), ""]
        doc = f["doc"]
        desc = " ".join(x for x in (doc["brief"], doc["details"]) if x)
        o += ["**%s:** %s" % (ui["desc"], desc.replace("@", "\\@") if desc else "*" + ui["nodesc"] + "*"), ""]
        o += ["**%s:**" % ui["pseudo"], "", "~~~", ] + f["pseudo"] + ["~~~", ""]
        for r in f["llrs"]:
            o.append("- **%s** (%s, %s %s): %s" % (r["id"], r["type"], ui["lines"], r["lines"] or "-", r_md(r["text"])))
        o.append("")
    with open(path, "w", encoding="utf-8") as fh:
        fh.write("\n".join(o))


def write_csv(path, funcs, opts):
    ui = UI[opts.lang]
    delim = opts.csv_delimiter or (";" if opts.lang == "tr" else ",")
    with open(path, "w", encoding="utf-8-sig", newline="") as fh:
        w = csv.writer(fh, delimiter=delim)
        w.writerow([ui["id"], ui["file"], ui["function"], ui["lines"], ui["type"], ui["req"]])
        for f in funcs:
            for r in f["llrs"]:
                w.writerow([r["id"], f["file"], f["name"], r["lines"], r["type"], r_plain(r["text"])])


def write_txt(path, funcs, opts):
    ui = UI[opts.lang]
    o = []
    for f in funcs:
        o.append("=" * 78)
        o.append("%s:%d  %s" % (f["file"], f["line"], f["name"]))
        o.append("=" * 78)
        o.extend(f["pseudo"])
        o.append("")
        for r in f["llrs"]:
            o.append("[%s] (%s) %s" % (r["id"], r["type"], r_plain(r["text"])))
        o.append("")
    with open(path, "w", encoding="utf-8") as fh:
        fh.write("\n".join(o))


# ===========================================================================
# 10. Main flow
# ===========================================================================

DEFAULT_EXTS = [".c", ".h", ".cc", ".cpp", ".cxx", ".c++", ".hh", ".hpp", ".hxx", ".h++", ".inl", ".ipp"]
DEFAULT_EXCLUDES = [".git", ".svn", ".hg", ".vs", ".vscode", ".idea", "__pycache__"]


def read_text(path):
    with open(path, "rb") as fh:
        data = fh.read()
    if data.startswith(b"\xef\xbb\xbf"):
        data = data[3:]
    for enc in ("utf-8", "cp1254", "latin-1"):
        try:
            return data.decode(enc)
        except UnicodeDecodeError:
            continue
    return data.decode("utf-8", "replace")


def discover(root, opts):
    exts = set(e.lower() if e.startswith(".") else "." + e.lower() for e in opts.ext)
    excl = DEFAULT_EXCLUDES + (opts.exclude or [])
    if os.path.isfile(root):
        return [root]
    out = []
    for dp, dns, fns in os.walk(root):
        rel_dir = os.path.relpath(dp, root).replace("\\", "/")
        dns[:] = sorted(d for d in dns if not any(
            fnmatch.fnmatch(d, p) or fnmatch.fnmatch((rel_dir + "/" + d).lstrip("./"), p) for p in excl))
        for fn in sorted(fns):
            if os.path.splitext(fn)[1].lower() not in exts:
                continue
            relf = (rel_dir + "/" + fn).lstrip("./") if rel_dir != "." else fn
            if any(fnmatch.fnmatch(fn, p) or fnmatch.fnmatch(relf, p) for p in excl):
                continue
            out.append(os.path.join(dp, fn))
    return out


def generate(opts, log=print):
    root = os.path.abspath(opts.source)
    if not os.path.exists(root):
        raise SystemExit("Source not found: %s" % root)
    base = root if os.path.isdir(root) else os.path.dirname(root)
    files = discover(root, opts)
    log("Found %d source files." % len(files))
    parsed = []
    proto_docs = {}
    for path in files:
        rel = os.path.relpath(path, base).replace("\\", "/")
        try:
            code, comments = tokenize(read_text(path))
            funcs, protos = find_functions(code, comments)
        except Exception as ex:   # noqa
            log("WARNING: could not read %s: %s" % (rel, ex))
            continue
        for k, v in protos.items():
            proto_docs.setdefault(k, v)
        parsed.append((rel, code, funcs))

    counters = {}
    all_funcs = []
    for rel, code, funcs in parsed:
        for f in funcs:
            doc_text = f["doc"] or proto_docs.get(f["name"]) or proto_docs.get(f["name"].split("::")[-1], "")
            doc = parse_doc(doc_text)
            params = parse_params(f["params"])
            for p in params:
                pd = doc["params"].get(p["name"])
                if pd:
                    p["dir"] = pd["dir"]
            ret_text = etext(f["ret"])
            fi = {"file": rel, "name": f["name"], "line": f["line"], "end_line": f["end_line"],
                  "params": params, "ret_text": ret_text, "doc": doc,
                  "signature": ((ret_text + " ") if ret_text else "") + f["name"] + "(" + etext(f["params"]) + ")"
                               + ((" " + etext(f["rest"])) if f["rest"] else ""),
                  "pseudo": [], "llrs": []}
            body = code[f["body_start"]:f["body_end"]]
            try:
                ast = BodyParser(body).items(0, len(body))
                fi["pseudo"] = Pseudo(opts.lang).function(fi, ast)
                fi["llrs"] = make_llrs(fi, ast, opts, counters)
            except Exception as ex:   # noqa
                fi["error"] = "%s: %s" % (type(ex).__name__, ex)
                log("WARNING: %s:%d %s could not be parsed (%s)" % (rel, f["line"], f["name"], fi["error"]))
            all_funcs.append(fi)

    os.makedirs(opts.output, exist_ok=True)
    stats = {"project": os.path.basename(root.rstrip("/\\")) or root,
             "date": datetime.datetime.now().strftime("%Y-%m-%d %H:%M"),
             "files": len(parsed), "functions": len(all_funcs),
             "llrs": sum(len(f["llrs"]) for f in all_funcs)}
    formats = [x.strip().lower() for x in opts.formats.split(",") if x.strip()]
    written = []
    if "html" in formats:
        p = os.path.join(opts.output, "llr_report.html")
        write_html(p, all_funcs, opts, stats)
        written.append(p)
    if "csv" in formats:
        p = os.path.join(opts.output, "llr.csv")
        write_csv(p, all_funcs, opts)
        written.append(p)
    if "md" in formats:
        p = os.path.join(opts.output, "llr.md")
        write_md(p, all_funcs, opts, stats)
        written.append(p)
    if "txt" in formats:
        p = os.path.join(opts.output, "pseudocode.txt")
        write_txt(p, all_funcs, opts)
        written.append(p)
    log("Generated: %d files, %d functions, %d LLRs." % (stats["files"], stats["functions"], stats["llrs"]))
    for p in written:
        log("  -> " + p)
    return stats, written


def build_parser():
    ap = argparse.ArgumentParser(
        prog="llrgen",
        description="Generates pseudocode and LLRs (Low-Level Requirements) from C/C++ source code.")
    ap.add_argument("source", help="Project folder (or a single source file)")
    ap.add_argument("-o", "--output", default="llr_out", help="Output folder (default: llr_out)")
    ap.add_argument("--lang", choices=["en", "tr"], default="en", help="Language of requirements and pseudocode (default: en)")
    ap.add_argument("--prefix", default="LLR", help="Requirement ID prefix (default: LLR)")
    ap.add_argument("--granularity", choices=["block", "statement"], default="block",
                    help="block: consecutive actions under the same condition form one LLR; statement: one LLR per action")
    ap.add_argument("--no-interface", action="store_true", help="Do not generate interface (parameter/return) LLRs")
    ap.add_argument("--formats", default="html,csv,md,txt", help="Output formats (default: html,csv,md,txt)")
    ap.add_argument("--ext", nargs="+", default=DEFAULT_EXTS, help="File extensions to scan")
    ap.add_argument("--exclude", action="append", help="Folder/file pattern to exclude (repeatable), e.g. --exclude test*")
    ap.add_argument("--csv-delimiter", default=None, help="CSV delimiter (default: ',' for en, ';' for tr)")
    ap.add_argument("--version", action="version", version="llrgen " + VERSION)
    return ap


def run_gui():
    import tkinter as tk
    from tkinter import filedialog, messagebox, ttk

    root = tk.Tk()
    root.title("LLR Generator (llrgen %s)" % VERSION)
    src = tk.StringVar()
    out = tk.StringVar()
    lang = tk.StringVar(value="en")
    gran = tk.StringVar(value="block")
    prefix = tk.StringVar(value="LLR")
    frm = ttk.Frame(root, padding=10)
    frm.grid(sticky="nsew")
    root.columnconfigure(0, weight=1)
    frm.columnconfigure(1, weight=1)

    def pick_src():
        d = filedialog.askdirectory(title="Project folder")
        if d:
            src.set(d)
            if not out.get():
                out.set(os.path.join(d, "llr_out"))

    def pick_out():
        d = filedialog.askdirectory(title="Output folder")
        if d:
            out.set(d)

    ttk.Label(frm, text="Project folder:").grid(row=0, column=0, sticky="w")
    ttk.Entry(frm, textvariable=src, width=60).grid(row=0, column=1, sticky="ew", padx=4)
    ttk.Button(frm, text="Browse...", command=pick_src).grid(row=0, column=2)
    ttk.Label(frm, text="Output folder:").grid(row=1, column=0, sticky="w")
    ttk.Entry(frm, textvariable=out, width=60).grid(row=1, column=1, sticky="ew", padx=4)
    ttk.Button(frm, text="Browse...", command=pick_out).grid(row=1, column=2)
    row = ttk.Frame(frm)
    row.grid(row=2, column=0, columnspan=3, sticky="w", pady=6)
    ttk.Label(row, text="Language:").pack(side="left")
    ttk.Combobox(row, textvariable=lang, values=["en", "tr"], width=4, state="readonly").pack(side="left", padx=(2, 12))
    ttk.Label(row, text="Granularity:").pack(side="left")
    ttk.Combobox(row, textvariable=gran, values=["block", "statement"], width=10, state="readonly").pack(side="left", padx=(2, 12))
    ttk.Label(row, text="ID prefix:").pack(side="left")
    ttk.Entry(row, textvariable=prefix, width=8).pack(side="left", padx=2)
    logbox = tk.Text(frm, height=14, width=90)
    logbox.grid(row=4, column=0, columnspan=3, sticky="nsew", pady=6)
    frm.rowconfigure(4, weight=1)

    def log(msg):
        logbox.insert("end", msg + "\n")
        logbox.see("end")
        root.update_idletasks()

    def open_out():
        p = out.get()
        if p and os.path.isdir(p):
            if sys.platform.startswith("win"):
                os.startfile(p)   # noqa
            else:
                import subprocess
                subprocess.Popen(["open" if sys.platform == "darwin" else "xdg-open", p])

    def run():
        if not src.get():
            messagebox.showwarning("llrgen", "Please select a project folder.")
            return
        args = build_parser().parse_args([src.get(), "-o", out.get() or os.path.join(src.get(), "llr_out"),
                                          "--lang", lang.get(), "--granularity", gran.get(),
                                          "--prefix", prefix.get() or "LLR"])
        logbox.delete("1.0", "end")
        try:
            generate(args, log)
            log("Done.")
        except BaseException as ex:   # noqa
            log("ERROR: %s" % ex)

    btns = ttk.Frame(frm)
    btns.grid(row=3, column=0, columnspan=3, sticky="w")
    ttk.Button(btns, text="Generate LLRs", command=run).pack(side="left")
    ttk.Button(btns, text="Open output folder", command=open_out).pack(side="left", padx=6)
    root.mainloop()


def main(argv=None):
    argv = sys.argv[1:] if argv is None else argv
    if not argv:
        try:
            run_gui()
            return
        except Exception:   # noqa  (no tkinter / no display)
            build_parser().print_help()
            return
    opts = build_parser().parse_args(argv)
    generate(opts)


if __name__ == "__main__":
    main()
