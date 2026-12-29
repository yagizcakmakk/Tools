#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
llrgen.py - Pseudocode and LLR (Low-Level Requirement) generator for C/C++ source code.

* Uses only the Python 3 standard library (no internet access or extra packages needed).
* Given a project folder, produces one document per LLR module: module description,
  related documents, module specific types, data dictionary and module requirements.
  The requirement of a function is its pseudocode.
* Outputs: HTML, CSV (Excel/DOORS import), Markdown (can be added to Doxygen as a
  page) and plain text.

Usage:
    python llrgen.py PROJECT_DIR -o OUTPUT_DIR [--lang en|tr]
    python llrgen.py                      (no arguments: opens a small GUI)

The settings are kept in the output folder, never in the project folder:
    .llrignore      files that get no LLRs          (GUI: "Select files...")
    .llrmodules     LLR modules and their files     (GUI: "LLR modules...")
    .llrinfo.json   texts, document tables and requirement attributes ("Module info...")
    .llrsoftware    software that is processed together (list in the main window)
    .llrpolarion.json   Polarion settings and links to work items ("Polarion...")
"""

import argparse
import csv
import datetime
import fnmatch
import glob
import hashlib
import html
import json
import os
import re
import shutil
import sys
import time
import unicodedata
import urllib.error
import urllib.parse
import urllib.request

VERSION = "3.2"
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


DEFINE_RE = re.compile(r"#\s*define\s+(\w+)(\([^)]*\))?\s*(.*)$", re.S)


def _define(d, note, line, pp, code, comments, defines):
    """Records a #define. Branches that are not selected are included too, except '#if 0' code."""
    m = DEFINE_RE.match(d.strip())
    if not m or any(e[3] for e in pp):
        return
    name, args, value = m.group(1), m.group(2), re.sub(r"\s+", " ", m.group(3)).strip()
    if not args and not value and not code and len(pp) == 1 and pp[0][2] == "#ifndef " + name:
        pp[0][2] = ""       # include guard
        return
    if not note and comments:
        c = comments[-1]
        banner = re.search(r"[-=*#]{4,}", c["text"]) and not is_doc_comment(c["text"])
        if c["end"] == line - 1 and c["prev_line"] != c["line"] and not banner \
                and not re.search(r"[@\\]file\b", c["text"]):
            note = c["text"]
    desc = doc_text(note)
    cond = ", ".join(e[2] for e in pp if e[2])
    if cond:
        desc = "[" + cond + "]" + (" " + desc if desc else "")
    defines.append({"name": name + (re.sub(r"\s*,\s*", ", ", args) if args else ""),
                    "kind": "fmacro" if args else "macro", "type": "", "dir": "", "init": value, "desc": desc})


def _directive(d, pp):
    # pp entry: [branch selected, a branch was already selected, condition text, "#if 0" branch]
    m = DIRECTIVE_RE.match(d.strip())
    if not m:
        return
    name, rest = m.group(1), m.group(2).strip()
    zero = rest in ("0", "(0)", "false")
    if name in ("if", "ifdef", "ifndef"):
        # Only the first branch is kept (or the next one after "#if 0"); other branches are skipped.
        if name == "if" and zero:
            pp.append([False, False, "", True])
        else:
            pp.append([True, True, ("#%s %s" % (name, rest)).strip(), False])
    elif name in ("elif", "elifdef", "elifndef"):
        if pp:
            e = pp[-1]
            e[2], e[3] = ("#%s %s" % (name, rest)).strip(), zero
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
            e[2] = "" if e[3] else "#else of " + e[2] if e[2] else ""
            e[3] = False
    elif name == "endif":
        if pp:
            pp.pop()


def tokenize(src, defines=None, includes=None):
    """Splits source into code tokens and comments. #define lines are added to defines, other
    preprocessor lines are skipped."""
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
            note = ""
            first_line = line
            while j < n:
                ch = src[j]
                if ch in "\"'":
                    k = _lex_string(src, j, False)
                    line += src.count("\n", j, k)
                    buf.append(src[j:k])
                    j = k
                    continue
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
                    note = src[j:k]
                    j = k
                    buf.append(" ")
                    continue
                if src.startswith("//", j):
                    k = j
                    while j < n and src[j] != "\n":
                        j += 1
                    note = src[k:j]
                    break
                buf.append(ch)
                j += 1
            _directive("".join(buf), pp)
            inc = re.match(r'#\s*include\s*["<]([^">]+)', "".join(buf))
            if inc and includes is not None and active():
                includes.append(inc.group(1))
            if defines is not None:
                _define("".join(buf), note, first_line, pp, code, comments, defines)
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
    """Turns a token list into readable text. With lang, && || ! become words; lang "pseudo" replaces all
    C specific notation."""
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
        if lang == "pseudo":
            if t.k == "op" and idx not in tb:
                if unary:
                    word = v in PSEUDO_UNARY
                    disp = PSEUDO_UNARY.get(v, v)
                else:
                    disp = PSEUDO_BINARY.get(v, v)
            elif t.k == "num":
                disp = plain_number(v)
            elif t.k == "id":
                disp = PSEUDO_IDS.get(v, v)
        elif lang and t.k == "op":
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


def prototype_text(sig, name):
    ret = etext(sig["ret"])
    quals = split_top(sig["rest"], ":")[0] if sig["rest"] else []
    return ((ret + " ") if ret else "") + name + "(" + etext(sig["params"]) + ")" + \
        ((" " + etext(quals)) if quals else "")


def find_functions(code, comments):
    cmap = {}
    for c in comments:
        cmap.setdefault(c["next"], []).append(c)
    funcs = []
    protos = {}
    globs = []
    decls = []
    trailing = trailing_comments(comments)
    scope = []
    heads = []          # tokens that opened each scope (parallel to scope)
    tail = None         # (start index, head) right after a struct/class/union body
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
                head = tail[1] if tail and tail[0] == start else []
                globs.extend(find_globals(seg, head, heads, qualify, trailing,
                                          get_doc(cmap, start, code[start].line) if seg and not head else ""))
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
                            decls.append({"static": any(x.v == "static" for x in seg),
                                          "extern": seg[0].v == "extern", "name": qualify(sig["name"]), "kind": "fdecl", "dir": "", "init": "",
                                          "sig": sig, "type": prototype_text(sig, qualify(sig["name"])),
                                          "comment": doc})
                            if doc:
                                qn = qualify(sig["name"])
                                protos.setdefault(qn, doc)
                                protos.setdefault(sig["name"].split("::")[-1], doc)
                start = i + 1
            elif t.v == "}":
                start = i + 1
                tail = None
                if scope:
                    scope.pop()
                    tail = (start, heads.pop())
            elif t.v == "{":
                kind, info = classify(code[start:i])
                if kind == "func":
                    j = match(code, i)
                    info["name"] = qualify(info["name"])
                    in_type = any(x.k == "id" and x.v in ("struct", "class", "union") for h in heads for x in h)
                    anon = any(h and h[-1].v == "namespace" for h in heads)
                    info["internal"] = anon or (not in_type and any(x.v == "static" for x in code[start:i]))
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
                    heads.append(code[start:i])
                    start = i + 1
                else:
                    j = match(code, i)
                    i = j + 1
                    continue
            elif t.v == ":" and i > start and code[i - 1].v in ACCESS:
                start = i + 1
        i += 1
    return funcs, protos, merge_globals(globs), decls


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
    rng = ""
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
            elif cmd == "range":
                if cur == "param" and cur_param:
                    doc["params"][cur_param]["desc"] += " @range " + rest
                else:
                    rng = rest
                    cur = None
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
    doc["range"] = rng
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
                cparts = split_top(cond, ";")
                cond = cparts[-1]
                then, j = self.sub(j, end)
                els = None
                if j < end and self.t[j].v == "else":
                    els, j = self.sub(j + 1, end)
                return Node("if", L, init=cparts[0] if len(cparts) > 1 else [], cond=cond, then=then, els=els), j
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


def switch_groups(s):
    """[(labels, statements)] of a switch. Statements reached by falling through are repeated; the 'break' that
    ends a case is left out. The label of default is None."""
    groups = []
    for st in flatten(as_list(s.body)):
        if st.kind == "case":
            if groups and not groups[-1][1]:
                groups[-1][0].append(st.values)
            else:
                groups.append([[st.values], []])
        elif groups:
            groups[-1][1].append(st)
    res = []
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
        res.append((labels, combined))
    return res


def collect_switch(s, ctx, out):
    groups = switch_groups(s)
    explicit = [v for g in groups for v in g[0] if v is not None]
    x = paren_wrap(strip_parens(s.expr))
    for labels, combined in groups:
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
    # letters such as "ü" or "ş" become "u" and "s"
    s = unicodedata.normalize("NFKD", s.replace(u"\u0131", "i"))
    s = "".join(c for c in s if not unicodedata.combining(c))
    return re.sub(r"[^A-Za-z0-9]+", "_", s).strip("_").upper() or "X"


def make_llrs(fi, ast, opts):
    """Requirements of a function, without ID (see number_llrs)."""
    lang = opts.lang
    recs = []
    if opts.requirements == "pseudocode":
        return [{"type": "Functional", "text": "\n".join(fi["pseudo"])}]
    if not opts.no_interface:
        recs.append({"type": "Interface", "text": interface_sentence(fi, lang)})
    groups = []
    collect(ast, [], groups, None)
    for ctx, acts in groups:
        chunks = [[a] for a in acts] if opts.granularity == "statement" else [acts]
        for ch in chunks:
            if not ch:
                continue
            recs.append({"type": "Functional", "text": req_sentence(fi["name"], ctx, ch, lang)})
    return recs


# ===========================================================================
# 8. Pseudocode generation
# ===========================================================================

PSEUDO_BINARY = {"==": "=", "!=": u"\u2260", "<=": u"\u2264", ">=": u"\u2265", "&&": "AND", "||": "OR", "=": ":=",
                 "%": "MOD", "&": "BITAND", "|": "BITOR", "^": "BITXOR", "<<": "SHIFTED LEFT BY",
                 ">>": "SHIFTED RIGHT BY", "->": "."}
PSEUDO_UNARY = {"!": "NOT", "*": "value at", "&": "address of", "~": "BITNOT"}
PSEUDO_IDS = {"true": "TRUE", "false": "FALSE", "nullptr": "NULL"}
ARITHMETIC = {"+", "-", "*", "/", "%", "<<", ">>", "&", "|", "^"}
INDENT = " " * 5


def ptext(toks):
    """Expression in language independent notation."""
    return etext(toks, "pseudo")


def plain_number(v):
    """Number without C type suffix: 4U -> 4, 1.5f -> 1.5"""
    return re.sub(r"[uUlL]+$" if v[:2] in ("0x", "0X") else r"[uUlLfF]+$", "", v)


def split_ternary(toks):
    """'c ? a : b' -> (c, a, b), else None"""
    toks = strip_parens(toks)
    d = nested = 0
    q = None
    for i, t in enumerate(toks):
        if t.k != "op":
            continue
        if t.v in OPEN:
            d += 1
        elif t.v in CLOSE:
            d -= 1
        elif d == 0 and t.v == "?":
            if q is None:
                q = i
            else:
                nested += 1
        elif d == 0 and t.v == ":" and q is not None:
            if nested == 0:
                return toks[:q], toks[q + 1:i], toks[i + 1:]
            nested -= 1
    return None


def split_steps(toks):
    """Takes i++ / --i out of a larger statement: (tokens, [(op, name) before], [(op, name) after]).
    Left alone where it is not certain to be executed exactly once."""
    if len(toks) < 3 or any(t.k == "op" and t.v in ("&&", "||", "?") for t in toks):
        return toks, [], []
    res, before, after = [], [], []
    i = 0
    while i < len(toks):
        t = toks[i]
        prev = toks[i - 1] if i else None
        nxt = toks[i + 1] if i + 1 < len(toks) else None
        nxt2 = toks[i + 2] if i + 2 < len(toks) else None
        member = prev is not None and prev.k == "op" and prev.v in (".", "->", "::")
        if t.k == "id" and not member and nxt is not None and nxt.k == "op" and nxt.v in ("++", "--"):
            after.append((nxt.v, t.v))
            res.append(t)
            i += 2
        elif t.k == "op" and t.v in ("++", "--") and nxt is not None and nxt.k == "id" and not (
                nxt2 is not None and nxt2.k == "op" and nxt2.v in (".", "->", "::", "[", "(")):
            before.append((t.v, nxt.v))
            res.append(nxt)
            i += 2
        else:
            res.append(t)
            i += 1
    names = [n for _, n in before + after]
    if any(sum(1 for t in toks if t.k == "id" and t.v == n) > 1 for n in names):
        return toks, [], []
    return res, before, after


class Pseudo(object):
    """Pseudocode in the notation of the design standard (DES-STD-48 to DES-STD-53)."""

    def __init__(self):
        self.lines = []
        self.steps = []         # per open loop: step statements to run before CONTINUE

    def emit(self, depth, text):
        self.lines.append(INDENT * depth + text)

    def function(self, fi, ast):
        params = [r for r in fi["data"] if r["kind"] == "param" and r["name"] != "-"]
        given = [r["name"] for r in params if r["dir"] != "out"]
        returns = any(r["kind"] == "ret" for r in fi["data"])
        self.emit(0, "FUNCTION " + fi["name"])
        self.emit(1, "PASS IN: " + (", ".join(given) or "nothing"))
        start = len(self.lines)
        for part in fi["inits"]:                # constructor initializer list
            k = next((i for i, t in enumerate(part) if t.k == "op" and t.v in ("(", "{")), None)
            if k:
                self.emit(2, "INIT %s TO %s" % (ptext(part[:k]), ptext(part[k + 1:-1]) or "default value"))
        self.sequence(ast, 2)
        if len(self.lines) == start:
            self.emit(2, "// no action")
        self.emit(1, "PASS OUT: " + ("return value" if returns else "nothing"))
        self.emit(0, "ENDFUNCTION")
        return self.lines

    def sequence(self, stmts, depth):
        for s in stmts:
            self.stmt(s, depth)

    def body(self, stmts, depth):
        start = len(self.lines)
        self.sequence(stmts, depth)
        if len(self.lines) == start:
            self.emit(depth, "// no action")

    def value(self, toks, depth, write):
        """Emits write(value) once, or in both branches of a conditional expression."""
        t = split_ternary(toks)
        if not t:
            self.emit(depth, write(strip_parens(toks)))
            return
        self.emit(depth, "IF %s THEN" % ptext(strip_parens(t[0])))
        self.value(t[1], depth + 1, write)
        self.emit(depth, "ELSE")
        self.value(t[2], depth + 1, write)
        self.emit(depth, "ENDIF")

    def expression(self, toks, line, depth):
        """Declarations, assignments, calls."""
        names = parse_var_decl(toks)
        if names:
            for v in names:
                if v["init_toks"] is None:
                    continue                    # listed under local data
                init, before, after = v["init_toks"], [], []
                if len(init) == 2:              # int k = i++;
                    init, before, after = split_steps([mkop("(")] + list(init) + [mkop(")")])
                    init = init[1:-1]
                for op, name in before:
                    self.emit(depth, "%s %s" % ("INCREMENT" if op == "++" else "DECREMENT", name))
                args = ptext(init)
                if v["constructed"]:
                    self.emit(depth, "INIT %s TO %s(%s)" % (v["name"], v["type"], args))
                else:
                    self.value(init, depth, lambda x, n=v["name"]: "INIT %s TO %s" % (n, ptext(x)))
                for op, name in after:
                    self.emit(depth, "%s %s" % ("INCREMENT" if op == "++" else "DECREMENT", name))
            return
        parts = split_commas(toks)
        if len(parts) > 1:                      # i = 0, j = 5
            for p in parts:
                self.expression(p, line, depth)
            return
        toks, before, after = split_steps(toks)
        if before or after:
            for op, name in before:
                self.emit(depth, "%s %s" % ("INCREMENT" if op == "++" else "DECREMENT", name))
            self.expression(toks, line, depth)
            for op, name in after:
                self.emit(depth, "%s %s" % ("INCREMENT" if op == "++" else "DECREMENT", name))
            return
        for a in analyze_expr(toks, line):
            k = a["k"]
            if k == "assign":
                def write(x, lhs=ptext(a["lhs"])):
                    if any(v in ARITHMETIC for _, v in top_binops(x)):
                        return "COMPUTE %s as %s" % (lhs, ptext(x))
                    return "SET %s TO %s" % (lhs, ptext(x))
                self.value(a["rhs"], depth, write)
            elif k == "add":
                self.value(a["rhs"], depth, lambda x, a=a: "ADD %s TO %s" % (ptext(x), ptext(a["lhs"])))
            elif k == "sub":
                self.value(a["rhs"], depth, lambda x, a=a: "SUBTRACT %s FROM %s" % (ptext(x), ptext(a["lhs"])))
            elif k == "opassign":
                full = list(a["lhs"]) + [mkop(a["op"])] + paren_wrap(a["rhs"])
                self.emit(depth, "COMPUTE %s as %s" % (ptext(a["lhs"]), ptext(full)))
            elif k in ("inc", "dec"):
                self.emit(depth, "%s %s" % ("INCREMENT" if k == "inc" else "DECREMENT", ptext(a["x"])))
            elif k == "call":
                self.call(a["expr"], depth)
            elif k == "eval":
                ternary = split_ternary(a["expr"])
                if ternary:
                    self.emit(depth, "IF %s THEN" % ptext(strip_parens(ternary[0])))
                    self.expression(ternary[1], line, depth + 1)
                    self.emit(depth, "ELSE")
                    self.expression(ternary[2], line, depth + 1)
                    self.emit(depth, "ENDIF")
                elif len(a["expr"]) > 1:
                    self.emit(depth, "COMPUTE " + ptext(a["expr"]))

    def call(self, toks, depth):
        name = callee_name(toks)
        args = split_commas(toks[match_back(toks, len(toks) - 1) + 1:-1])
        if name in ("printf", "std::printf", "puts", "std::puts"):
            self.emit(depth, "PRINT " + ", ".join(ptext(x) for x in args))
        elif name in ("scanf", "std::scanf") and len(args) > 1:
            self.emit(depth, "INPUT " + ", ".join(ptext(x[1:] if is_op(x[0], "&") else x) for x in args[1:]))
        else:
            self.emit(depth, "CALL " + ptext(toks))

    def loop(self, s, depth):
        d = loop_desc(s)
        t = d["t"]
        step = []
        if t == "count":
            head, tail = "FOR %s FROM %s %sTO %s" % (d["v"], ptext(d["a"]), "DOWN " if d["down"] else "",
                                                     ptext(d["b"])), "ENDFOR"
        elif t == "range":
            head, tail = "FOR each %s in %s" % (d["v"], ptext(d["r"])), "ENDFOR"
        elif t == "do":
            head, tail = "REPEAT", "UNTIL " + ptext(neg_tokens(s.cond))
        elif t == "forever":
            head, tail = "WHILE TRUE", "ENDWHILE"
        elif t == "while":
            head, tail = "WHILE " + ptext(strip_parens(d["c"])), "ENDWHILE"
        else:                                   # any other for loop
            if d["init"]:
                self.expression(d["init"], s.line, depth)
            head, tail = "WHILE " + (ptext(strip_parens(d["cond"])) or "TRUE"), "ENDWHILE"
            step = d["step"]
        self.emit(depth, head)
        self.steps.append((step, s.line))
        self.body(as_list(s.body), depth + 1)
        self.steps.pop()
        if step and not any(terminates(x) for x in as_list(s.body)):
            self.expression(step, s.line, depth + 1)
        self.emit(depth, tail)

    def switch(self, s, depth):
        self.emit(depth, "CASE %s OF" % ptext(strip_parens(s.expr)))
        groups = switch_groups(s)
        for labels, stmts in groups:
            if any(v is None for v in labels):
                continue
            head = INDENT * (depth + 1) + ", ".join(ptext(v) for v in labels) + ":"
            start = len(self.lines)
            self.body(stmts, depth + 2)
            if len(self.lines) == start + 1:    # condition 1: sequence 1
                self.lines[start] = head + " " + self.lines[start].strip()
            else:
                self.lines.insert(start, head)
        for labels, stmts in groups:
            if any(v is None for v in labels):
                self.emit(depth, "OTHERS:")
                self.body(stmts, depth + 1)
        self.emit(depth, "ENDCASE")

    def stmt(self, s, depth):
        k = s.kind
        if k == "block":
            self.sequence(s.stmts, depth)
        elif k == "if":
            if s.init:
                self.expression(s.init, s.line, depth)
            self.emit(depth, "IF %s THEN" % ptext(strip_parens(s.cond)))
            self.body(as_list(s.then), depth + 1)
            els = s.els
            while els is not None and els.kind == "if" and not els.init:
                self.emit(depth, "ELSE IF %s THEN" % ptext(strip_parens(els.cond)))
                self.body(as_list(els.then), depth + 1)
                els = els.els
            if as_list(els):
                self.emit(depth, "ELSE")
                self.body(as_list(els), depth + 1)
            self.emit(depth, "ENDIF")
        elif k in ("for", "forrange", "while", "do"):
            self.loop(s, depth)
        elif k == "switch":
            self.switch(s, depth)
        elif k == "return":
            if s.expr:
                self.value(s.expr, depth, lambda x: "RETURN " + ptext(x))
            else:
                self.emit(depth, "RETURN")
        elif k == "break":
            self.emit(depth, "BREAK")
        elif k == "continue":
            if self.steps and self.steps[-1][0]:
                self.expression(self.steps[-1][0], self.steps[-1][1], depth)
            self.emit(depth, "CONTINUE")
        elif k == "goto":
            self.emit(depth, "GO TO " + s.label)
        elif k == "label":
            self.emit(max(depth - 1, 0), s.name + ":")
        elif k == "throw":
            self.emit(depth, "THROW " + ptext(s.expr) if s.expr else "RETHROW")
        elif k == "try":
            self.emit(depth, "TRY")
            self.body(as_list(s.body), depth + 1)
            for param, hb in s.handlers:
                self.emit(depth, "CATCH " + etext(param))
                self.body(as_list(hb), depth + 1)
            self.emit(depth, "ENDTRY")
        elif k == "expr":
            self.expression(s.toks, s.line, depth)


# ===========================================================================
# 9. Data dictionary
# ===========================================================================

STORAGE_WORDS = SPECIFIERS | {"_Thread_local", "__thread", "mutable", "constinit"}
TAG_WORDS = {"struct", "union", "class", "enum"}
ATTR_CALLS = {"__attribute__", "__declspec", "alignas", "_Alignas"}
NOT_VAR_START = NOT_DECL_START | {"friend", "namespace", "static_assert", "_Static_assert", "asm", "__asm",
                                  "__asm__", "goto", "template", "else", "if", "public", "private", "protected"}
PTR_OPS = ("*", "&", "&&")
ANON_TYPE = "{...}"     # stands for the body of an unnamed struct/union/enum


def trailing_comments(comments):
    """line -> comment that follows code on the same line."""
    res = {}
    for c in comments:
        if c["prev_line"] == c["line"]:
            res.setdefault(c["line"], c["text"])
    return res


def doc_text(text):
    doc = parse_doc(text)
    text = " ".join(x for x in (doc["brief"], doc["details"]) if x)
    return text + (" @range " + doc["range"] if doc.get("range") else "")


def strip_decl_noise(toks):
    """Removes attributes, struct/enum bodies and macro calls in front of a declaration."""
    toks = strip_attrs(toks)
    out = []
    i = 0
    tag = False
    while i < len(toks):
        t = toks[i]
        nxt = toks[i + 1] if i + 1 < len(toks) else None
        if t.k == "id" and t.v in ATTR_CALLS and is_op(nxt, "("):
            i = match(toks, i + 1) + 1
            continue
        if t.k == "id" and not out and is_op(nxt, "(") and t.v not in ("decltype", "typeof", "__typeof__"):
            j = match(toks, i + 1)
            if j + 1 < len(toks) and toks[j + 1].k == "id":
                i = j + 1
                continue
        if t.k == "id" and t.v in TAG_WORDS:
            tag = True
        elif is_op(t, "="):
            tag = False
        elif is_op(t, "{") and tag:
            tag = False
            if out[-1].v in TAG_WORDS:
                out.append(Tok("id", ANON_TYPE, t.line))
            i = match(toks, i) + 1
            continue
        out.append(t)
        i += 1
    return out


def split_commas(toks):
    """Splits at commas that are outside of brackets and template arguments."""
    tb = template_brackets(toks)
    parts = [[]]
    d = td = 0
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
    return parts


def split_init(part):
    """'x = 5' / 'x{5}' -> (declarator, initial value tokens or None)"""
    d = 0
    for i, t in enumerate(part):
        if t.k != "op":
            continue
        if d == 0 and t.v == "=":
            return part[:i], part[i + 1:]
        if d == 0 and t.v == "{" and i:
            return part[:i], part[i:]
        if t.v in OPEN:
            d += 1
        elif t.v in CLOSE:
            d -= 1
    return part, None


def valid_type(typ):
    if not typ or not (typ[0].k == "id" or is_op(typ[0], "::")) or typ[0].v in NOT_VAR_START:
        return False
    if all(t.v in TAG_WORDS for t in typ):
        return False
    tb = template_brackets(typ)
    for i, t in enumerate(typ):
        if t.k == "op" and i not in tb and t.v not in PTR_OPS and t.v not in ("::", ","):
            return False
        if t.k not in ("id", "op") and not tb:
            return False
    last = typ[-1]
    return last.k == "id" or last.v in PTR_OPS or (len(typ) - 1) in tb


def parse_var_decl(toks):
    """Parses a variable declaration -> list of {name, type, init, storage, line} ([] if it is not one)."""
    toks = strip_decl_noise(toks)
    storage = set()
    while toks and (toks[0].v in STORAGE_WORDS or (toks[0].k == "str" and "extern" in storage)):
        storage.add(toks[0].v)
        toks = toks[1:]
    # e.g. "const static int x"
    parts = split_commas(toks)
    first, init = split_init(parts[0])
    storage.update(t.v for t in first if t.v in STORAGE_WORDS)
    first = [t for t in first if t.v not in STORAGE_WORDS]
    if len(first) < 2:
        return []
    res = []
    built = False

    def add(name_toks, typ, suffix, value):
        # an unnamed type is called after its first variable, as in find_types
        unnamed = "(unnamed: %s)" % (res[0]["name"] if res else compact(name_toks))
        res.append({"name": compact(name_toks), "type": etext(typ).replace(ANON_TYPE, unnamed) + suffix,
                    "init": etext(value) if value else "", "init_toks": value, "constructed": built, "storage": storage, "line": name_toks[-1].line})

    # structured binding: auto [a, b] = ...
    if is_op(first[-1], "]"):
        j = match_back(first, len(first) - 1)
        k = j - 1
        while k > 0 and first[k].v in PTR_OPS:
            k -= 1
        if j > 0 and first[k].v == "auto":
            for t in first[j + 1:-1]:
                if t.k == "id":
                    add([t], first[:j], "", None)
            return res

    # pointer to function or array: type (*name)(args)
    for i in range(1, len(first) - 2):
        if is_op(first[i], "(") and is_op(first[i + 1], "*"):
            e = match(first, i)
            ids = [t for t in first[i + 2:e] if t.k == "id" and t.v not in ("const", "volatile")]
            if ids and e + 1 < len(first) and first[e + 1].v in ("(", "[") and valid_type(first[:i]):
                rest = [t for t in first if t is not ids[0]]
                add([ids[0]], rest, "", init)
                return res

    # object created with constructor arguments: type name(args)
    if init is None and is_op(first[-1], ")"):
        p = match_back(first, len(first) - 1)
        init = first[p + 1:-1]
        first = first[:max(p, 0)]
        built = True

    def declarator(d):
        arr = []
        while d and is_op(d[-1], "]"):
            j = match_back(d, len(d) - 1)
            if j < 0:
                return None
            arr = d[j:] + arr
            d = d[:j]
        if not d or d[-1].k != "id" or d[-1].v in BUILTIN_TYPES or d[-1].v in TAG_WORDS or d[-1].v == ANON_TYPE:
            return None
        k = len(d) - 1
        while k >= 2 and is_op(d[k - 1], "::") and d[k - 2].k == "id" and k >= 3 and not is_op(d[k - 3], "::"):
            k -= 2
        return d[:k], d[k:], arr

    dec = declarator(first)
    if not dec or not valid_type(dec[0]):
        return []
    typ, name, arr = dec
    add(name, typ, etext(arr), init)
    base = list(typ)
    for i, t in enumerate(typ):
        if t.v in PTR_OPS and i not in template_brackets(typ) and not any(
                is_op(u, ">") or is_op(u, ">>") for u in typ[i:]):
            base = typ[:i]
            break
    for part in parts[1:]:
        d, value = split_init(part)
        dec = declarator(d)
        if dec:
            add(dec[1], base + dec[0], etext(dec[2]), value)
    return res


def find_globals(seg, head, heads, qualify, trailing, doc):
    """Variables declared by one file-scope statement. head: preceding 'struct x' whose body was just closed."""
    seg = strip_access(seg)
    if not seg or seg[0].v in ("typedef", "using", "template") or (head and head[0].v in ("typedef", "template")):
        return []
    # "= 0" after a parameter list is a pure virtual function, not a variable
    decl, _ = split_init(seg)
    sig = find_signature(strip_decl_noise(decl)) if not head else None
    if sig:
        args = sig["params"]
        literal = args and (args[0].k in ("num", "str") or is_op(args[0], "&"))
        if not literal or any(is_op(t, "=") for t in seg):
            return []
    in_type = any(t.k == "id" and t.v in ("struct", "class", "union") for h in heads for t in h)
    anon = any(h and h[-1].v == "namespace" for h in heads)
    if head and not any(t.v in ("struct", "class", "union") for t in head):
        return []
    if head and head[-1].v in TAG_WORDS:
        head = head + [Tok("id", ANON_TYPE, head[-1].line)]
    res = parse_var_decl(head + seg)
    if in_type:
        res = [v for v in res if "static" in v["storage"]]
    for v in res:
        if in_type:
            v["kind"] = "member"
            v["name"] = qualify(v["name"])
        elif "extern" in v["storage"] and not v["init"]:
            v["kind"] = "extern"
        elif "static" in v["storage"] or anon:
            v["kind"] = "static"
        else:
            v["kind"] = "global"
        v["dir"] = ""
        # a banner such as "/* Private variables ------ */" is not a description
        d = "" if re.search(r"[-=*#]{4,}", doc) and not is_doc_comment(doc) else doc
        v["desc"] = doc_text(trailing.get(v["line"], "") or d)
    return res


def merge_globals(globs):
    """A static class member that is also defined in the same file is listed once."""
    res = []
    members = {}
    for v in globs:
        m = members.get(v["name"])
        if m is not None and v["kind"] != "member":
            m["init"] = m["init"] or v["init"]
            m["desc"] = m["desc"] or v["desc"]
            continue
        if v["kind"] == "member":
            members[v["name"]] = v
        res.append(v)
    return res


def find_locals(ast, trailing):
    """Variables declared inside a function body."""
    res = []

    def add(toks, need_init=False, comment=False):
        for v in parse_var_decl(toks):
            if need_init and not v["init"]:
                continue
            v["kind"] = "slocal" if "static" in v["storage"] else "local"
            v["dir"] = ""
            v["desc"] = doc_text(trailing.get(v["line"], "")) if comment else ""
            res.append(v)

    def walk(node):
        if node is None:
            return
        k = node.kind
        if k == "block":
            for x in node.stmts:
                walk(x)
        elif k == "expr":
            add(node.toks, comment=True)
        elif k == "if":
            add(node.init)
            add(node.cond, True)
            walk(node.then)
            walk(node.els)
        elif k in ("for", "forrange", "while", "do"):
            if k == "for":
                add(node.init)
            elif k == "forrange":
                add(node.decl)
            elif k == "while":
                add(node.cond, True)
            walk(node.body)
        elif k == "switch":
            walk(node.body)
        elif k == "try":
            walk(node.body)
            for param, hb in node.handlers:
                add(param)
                walk(hb)

    for s in ast:
        walk(s)
    return res


def is_writable_ref(type_text):
    """(is pointer/array, is reference) of a parameter whose target can be modified; (False, False) otherwise."""
    toks = tokenize(type_text)[0]
    tb = template_brackets(toks)
    flat = []
    depth = 0
    for i, t in enumerate(toks):
        if i in tb:
            depth += {"<": 1, ">": -1, ">>": -2}.get(t.v, 0)
        elif depth <= 0:
            flat.append(t)
    if any(is_op(t, "(") for t in flat):
        return False, False         # pointer to function
    array = any(is_op(t, "[") for t in flat)
    ptrs = [i for i, t in enumerate(flat) if t.k == "op" and t.v in PTR_OPS]
    if array:
        target = flat[ptrs[-1] + 1:] if ptrs else flat
    elif ptrs:
        target = flat[(ptrs[-2] + 1 if len(ptrs) > 1 else 0):ptrs[-1]]
    else:
        return False, False
    if any(t.v in ("const", "constexpr") for t in target):
        return False, False
    ref = not array and flat[ptrs[-1]].v != "*"
    return not ref, ref


def infer_dir(param, body):
    """Direction of a parameter, derived from its type and from how the body uses it."""
    ptr, ref = is_writable_ref(param["type"])
    if not ptr and not ref:
        return "in"
    rd = wr = False
    n = len(body)

    def at(i):
        return body[i] if 0 <= i < n else None

    def starts_statement(i):
        """True for the '*' in '} *p = 1;' and 'if (x) *p = 1;', which is not a multiplication."""
        if is_op(at(i - 1), "}"):
            return True
        if not is_op(at(i - 1), ")"):
            return False
        k = match_back(body, i - 1)
        return k > 0 and body[k - 1].v in ("if", "while", "for", "switch")

    for i, t in enumerate(body):
        if t.k != "id" or t.v != param["name"]:
            continue
        prev = at(i - 1)
        if prev is not None and prev.k == "op" and prev.v in (".", "->", "::"):
            continue
        a, b = i - 1, i + 1         # tokens around the accessed object
        deref = False
        if is_op(prev, "*") and (is_unary_pos(at(i - 2)) or starts_statement(i - 1)) and not (at(b) is not None and at(b).v in ("[", "->")):
            deref = True
            a -= 1
            if is_op(at(a), "(") and is_op(at(b), ")"):
                a -= 1
                b += 1
        while at(b) is not None and body[b].k == "op" and body[b].v in ("[", "->", "."):
            deref = True
            b = match(body, b) + 1 if body[b].v == "[" else b + 2
        before, after = at(a), at(b)
        av = after.v if after is not None and after.k == "op" else ""
        bv = before.v if before is not None and before.k == "op" else ""
        if deref or ref:
            if av == "=":
                wr = True
            elif av in ASSIGN_OPS or av in ("++", "--") or bv in ("++", "--"):
                rd = wr = True
            elif av == "(" or bv == "&":
                rd = wr = True      # method call or address taken: may be modified
            elif ref and not deref and bv in ("(", ",") and av in (")", ","):
                rd = wr = True      # may be passed on by reference
            else:
                rd = True
        else:
            null_check = av in ("==", "!=", "&&", "||", "?") or bv in ("==", "!=", "&&", "||", "!") or (
                bv == "(" and av == ")" and at(a - 1) is not None and at(a - 1).v in ("if", "while"))
            moved = av in ("=", "+=", "-=", "++", "--") or bv in ("++", "--")
            if not null_check and not moved:
                rd = wr = True      # the pointer is handed to other code: may be read and written
            elif is_op(before, "*") or (moved and is_op(at(a - 1), "*")):
                rd = wr = True      # *p++ and similar
    if wr:
        return "in,out" if rd else "out"
    return "in"


def function_dictionary(fi, body, ast, trailing):
    """Parameters, return value and internal data of a function."""
    rows = []
    for p in fi["params"]:
        if p["name"] == "...":
            rows.append({"name": "...", "kind": "param", "type": "", "dir": "in", "init": "", "desc": ""})
            continue
        pd = fi["doc"]["params"].get(p["name"]) or {}
        given = {"in": "in", "out": "out"}.get(p["dir"], "in,out" if p["dir"] else "")
        rows.append({"name": p["name"] or "-", "kind": "param", "type": p["type"],
                     "dir": given or infer_dir(p, body),
                     "inferred": not given and any(is_writable_ref(p["type"])), "init": "",
                     "desc": re.sub(r"\s+", " ", pd.get("desc", "")).strip()})
    if fi["ret_text"] and fi["ret_text"] != "void":
        rows.append({"name": "return", "kind": "ret", "type": fi["ret_text"], "dir": "out", "init": "",
                     "desc": fi["doc"]["ret"]})
    return rows + find_locals(ast, trailing)


def dir_text(row):
    """in, out or in/out; '*' if it was derived from the function body instead of @param[in/out]."""
    d = {"in": "in", "out": "out", "in,out": "in/out"}.get(row["dir"], "")
    return d + "*" if d and row.get("inferred") else d


INT_RE = re.compile(r"^(0[xX][0-9a-fA-F]+|0[bB][01]+|[1-9]\d*|0)[uUlL]*$")


def stmt_end(code, i):
    """Index of the ';' that ends the statement at i (or of the bracket that closes the enclosing block)."""
    d = 0
    for j in range(i, len(code)):
        t = code[j]
        if t.k != "op":
            continue
        if t.v in OPEN:
            d += 1
        elif t.v in CLOSE:
            d -= 1
            if d < 0:
                return j
        elif t.v == ";" and d == 0:
            return j
    return len(code)


def type_body_start(code, i):
    """For a struct/union/class/enum keyword at i: index of the '{' of its definition, or None."""
    angle = 0
    j = i + 1
    while j < len(code):
        t = code[j]
        if t.k == "id" and t.v in ATTR_CALLS and j + 1 < len(code) and is_op(code[j + 1], "("):
            j = match(code, j + 1) + 1
            continue
        if t.k == "op":
            if t.v == "{":
                return j
            if t.v == "[":
                j = match(code, j) + 1
                continue
            if t.v in ("<", ">", ">>"):
                angle += {"<": 1, ">": -1, ">>": -2}[t.v]
                if angle < 0:
                    return None
            elif t.v not in ("::", ":", ","):
                return None
        j += 1
    return None


def enum_rows(code, lo, hi):
    rows = []
    base, count = None, -1      # value of the previous enumerator: number, or expression + offset
    i = lo
    while i < hi:
        j = i
        d = 0
        while j < hi and not (d == 0 and is_op(code[j], ",")):
            if code[j].k == "op":
                d += 1 if code[j].v in OPEN else -1 if code[j].v in CLOSE else 0
            j += 1
        part = code[i:j]
        if part and part[0].k == "id":
            count += 1
            eq = next((k for k, t in enumerate(part) if is_op(t, "=")), None)
            if eq is not None:
                expr = part[eq + 1:]
                value = etext(expr)
                m = INT_RE.match(value)
                base, count = (None, int(m.group(1), 0)) if m else (etext(paren_wrap(expr)), 0)
            else:
                value = str(count) if base is None else "%s + %d" % (base, count)
            rows.append({"name": part[0].v, "kind": "enumval", "type": "", "dir": "", "init": value,
                         "idx": i, "line": part[0].line})
        i = j + 1
    return rows


def field_rows(code, lo, hi):
    rows = []
    start = i = lo
    while i < hi:
        t = code[i]
        if is_op(t, "{"):
            kind, _ = classify(code[start:i])
            i = match(code, i) + 1
            if kind == "func":
                start = i
            continue
        if is_op(t, ":") and i > start and code[i - 1].v in ACCESS:
            start = i + 1
        elif is_op(t, ";"):
            seg = strip_access(code[start:i])
            if seg and seg[0].v not in ("typedef", "using", "friend", "template"):
                clean = strip_decl_noise(seg)
                parts = []
                bits = {}
                for part in split_commas(clean):    # bit fields: name : width
                    decl, _ = split_init(part)
                    k = next((x for x, u in enumerate(decl) if is_op(u, ":")), None)
                    if k:
                        bits[decl[k - 1].v] = etext(decl[k + 1:])
                        part = part[:k]
                    parts.append(part)
                decl, init = split_init(clean)
                if not (find_signature(decl) and not any(is_op(u, "*") and is_op(decl[x - 1], "(")
                                                         for x, u in enumerate(decl) if x)):
                    for v in parse_var_decl(join_ops(parts, ",")):
                        if "static" in v["storage"]:
                            continue            # listed with the global and static variables
                        width = bits.get(v["name"])
                        rows.append({"name": v["name"], "kind": "field", "dir": "", "init": v["init"],
                                     "type": v["type"] + (" : " + width if width else ""),
                                     "idx": start, "line": v["line"]})
            start = i + 1
        i += 1
    return rows


def find_types(code, comments):
    """struct/union/class/enum definitions with their members, and typedef/using aliases."""
    cmap = {}
    for c in comments:
        cmap.setdefault(c["next"], []).append(c)
    trailing = trailing_comments(comments)
    types = []
    aliases = []
    enclosing = []      # (end index, name)

    def before(idx):
        text = get_doc(cmap, idx, code[idx].line)
        banner = re.search(r"[-=*#]{4,}", text) and not is_doc_comment(text)
        return "" if banner else doc_text(text)

    def qualified(name):
        return "::".join([x[1] for x in enclosing] + [name])

    def alias(name, typ, idx, end):
        line = code[min(end, len(code) - 1)].line
        aliases.append({"name": qualified(name), "kind": "alias", "type": typ, "dir": "", "init": "",
                        "desc": doc_text(trailing.get(line, "")) or before(idx)})

    i = 0
    n = len(code)
    while i < n:
        while enclosing and i >= enclosing[-1][0]:
            enclosing.pop()
        t = code[i]
        if t.k == "id" and t.v in ("typedef", "using"):
            e = stmt_end(code, i)
            seg = code[i + 1:e]
            if t.v == "using":
                if len(seg) > 2 and is_op(seg[1], "="):
                    alias(seg[0].v, etext(seg[2:]), i, e)
                i = e
            elif not any(is_op(x, "{") for x in seg):
                for v in parse_var_decl(seg):
                    func = seg and is_op(seg[-1], ")") and "(" not in v["type"]
                    alias(v["name"], v["type"] + ("(%s)" % v["init"] if func else ""), i, e)
                i = e
        elif t.k == "id" and t.v in TAG_WORDS and not (i and code[i - 1].v == "enum"):
            b = type_body_start(code, i)
            if b is not None:
                e = min(match(code, b), n - 1)
                first = i
                while first and code[first - 1].k == "id" and code[first - 1].v in (
                        STORAGE_WORDS | {"typedef", "const", "volatile"}):
                    first -= 1
                is_typedef = any(x.v == "typedef" for x in code[first:i])
                if first and is_op(code[first - 1], ">"):
                    k = first - 1
                    while k >= 0 and code[k].v not in ("template", ";", "{", "}"):
                        k -= 1
                    if k >= 0 and code[k].v == "template":
                        first = k
                head = strip_decl_noise(code[i:b])
                tag = ""
                for x in head[1:]:
                    if is_op(x, ":"):
                        break
                    if x.k == "id" and x.v not in ("final", "class", "struct"):
                        tag = x.v
                semi = stmt_end(code, e + 1)
                name = tag
                extra = []
                declared = ""
                for part in split_commas(strip_decl_noise(code[e + 1:semi])):
                    decl, _ = split_init(part)
                    ids = [x.v for x in decl if x.k == "id"]
                    if not ids:
                        continue
                    if not is_typedef:
                        declared = declared or next((x.v for x in decl if x.k == "id"), "")
                    elif any(x.k == "op" for x in decl):
                        extra.append((ids[-1], etext([x for x in decl if x.v != ids[-1]])))
                    elif not declared:
                        name = declared = ids[-1]
                    else:
                        extra.append((ids[-1], ""))
                if not name:
                    name = "(unnamed: %s)" % declared if declared else "(unnamed)"
                full = qualified(name)
                rows = enum_rows(code, b + 1, e) if t.v == "enum" else field_rows(code, b + 1, e)
                per_line = {}
                for r in rows:
                    per_line[r["line"]] = per_line.get(r["line"], 0) + 1
                for r in rows:
                    note = trailing.get(r["line"], "") if per_line[r["line"]] == 1 else ""
                    r["desc"] = doc_text(note) or (before(r["idx"]) if code[r["idx"]].line == r["line"] else "")
                types.append({"name": full, "tag": tag, "kind": t.v, "rows": rows,
                              "text": ("typedef " if is_typedef else "") + etext(head)
                                      + (" " + name if is_typedef and declared else ""),
                              "desc": before(first) or (doc_text(trailing.get(code[e].line, ""))
                                                        if code[e].line not in per_line or len(per_line) == 1
                                                        and code[b].line == code[e].line else "")})
                for nm, ops in extra:
                    alias(nm, (full + " " + ops).strip(), first, semi)
                enclosing.append((e, name))
                i = b
        i += 1
    return types, aliases


TBD = "TBD"         # information that only the user can give
TYPE_LIMITS = {"bool": "false, true", "_Bool": "false, true",
               "float": "-3.4028235E+38 .. 3.4028235E+38", "float32_t": "-3.4028235E+38 .. 3.4028235E+38",
               "double": "-1.7976931E+308 .. 1.7976931E+308", "float64_t": "-1.7976931E+308 .. 1.7976931E+308",
               "unsigned char": "0 .. 255", "signed char": "-128 .. 127"}
for _bits in (8, 16, 32, 64):
    TYPE_LIMITS["uint%d_t" % _bits] = "0 .. %d" % (2 ** _bits - 1)
    TYPE_LIMITS["int%d_t" % _bits] = "%d .. %d" % (-2 ** (_bits - 1), 2 ** (_bits - 1) - 1)


def split_range(text):
    """'Speed @range 0..100' -> ('Speed', '0..100')"""
    m = re.search(r"\s*[@\\]range\s+(.*)$", text or "", re.S)
    return (text[:m.start()].strip(), m.group(1).strip()) if m else ((text or "").strip(), "")


SAME_MODULE = "Defined in the type description"


def llr_title(module):
    return module if module.upper().endswith("LLR") else module + " LLR"


def type_table(entries, mods):
    """Types of the project: name -> [{module, name, alias of, enumerators}]"""
    known = {}
    for e in entries:
        module = module_of(e["file"], mods)
        for t in e["types"]:
            d = {"module": module, "name": t["name"], "alias": "",
                 "values": ", ".join(r["name"] for r in t["rows"]) if t["kind"] == "enum" else ""}
            for nm in sorted(set((t["name"], t["name"].split("::")[-1], t["tag"]))):
                if nm:
                    known.setdefault(nm, []).append(d)
        for a in e["aliases"]:
            known.setdefault(a["name"], []).append({"module": module, "name": a["name"], "alias": a["type"], "values": ""})
    return known


def type_range(type_text, known, module):
    """(valid range, other LLR module that defines the type). The range is '' when the type does not tell it
    (pointers, int, long, ...)."""
    text = re.sub(r"\[[^\]]*\]", "", type_text)
    unnamed = re.search(r"\(unnamed: \w+\)", text)
    if unnamed:
        return SAME_MODULE, ""
    bits = re.match(r"^(.*?) : (\d+)$", text)
    if bits:
        text = bits.group(1)
    pointer = False
    for _ in range(8):
        if "(" in text or "<" in text:
            return "", ""
        pointer = pointer or "*" in text
        words = [w for w in re.findall(r"[\w:]+", text) if w not in (
            "const", "volatile", "static", "extern", "struct", "union", "class", "enum", "std", "::")]
        name = " ".join(words)
        name = name[5:] if name.startswith("std::") else name
        if name in TYPE_LIMITS or name not in known:
            break
        found = sorted(known[name], key=lambda d: (d["module"] != module, not d["module"]))[0]
        if found["module"] != module and found["module"]:
            return "See " + llr_title(found["module"]), found["module"]
        if not found["alias"]:
            return SAME_MODULE if found["module"] == module else "" if pointer else found["values"], ""
        text = found["alias"]
    if pointer:
        return "", ""
    if bits and name not in ("bool", "_Bool"):
        n = int(bits.group(2))
        if n and name.startswith(("uint", "unsigned")):
            return "0 .. %d" % (2 ** n - 1), ""
        if n and re.match(r"^int\d+_t$", name):
            return "%d .. %d" % (-2 ** (n - 1), 2 ** (n - 1) - 1), ""
        return "", ""
    return TYPE_LIMITS.get(name, ""), ""


def finish_rows(rows, known, module, refs):
    """Fills in 'range' and 'desc' of data rows. refs collects the other LLR modules that are referred to."""
    for r in rows:
        r["desc"], given = split_range(r["desc"])
        if given:
            r["range"] = given
        elif r["kind"] in ("macro", "fmacro"):
            r["range"] = "Constant"
        elif r["kind"] == "enumval":
            r["range"] = r["init"]
        elif r["kind"] != "ret":
            rng, other = type_range(r["type"], known, module)
            r["range"] = rng or TBD
            if other and other not in refs:
                refs.append(other)


def used_modules(parsed, mods):
    """module -> other LLR modules that it uses: types, macros, enumerators, variables, functions, headers."""
    owner = {}          # name -> modules that define it for others
    headers = []
    for entry, _, funcs, _ in parsed:
        module = module_of(entry["file"], mods)
        if not module:
            continue
        headers.append((entry["file"], module))
        names = [m["name"].split("(")[0] for m in entry["macros"]] + [a["name"] for a in entry["aliases"]]
        for t in entry["types"]:
            names += [t["name"], t["tag"]] + ([r["name"] for r in t["rows"]] if t["kind"] == "enum" else [])
        names += [g["name"] for g in entry["globals"] if g["kind"] in ("global", "member")]
        names += [f["name"] for f in funcs if not f["internal"]]
        for nm in names:
            owner.setdefault(nm.split("::")[-1], set()).add(module)
    res = {}
    for entry, code, funcs, _ in parsed:
        module = module_of(entry["file"], mods)
        if not module:
            continue
        used = res.setdefault(module, set())
        own = set()     # parameters and local variables hide names of other modules
        for f in funcs:
            own.update(p["name"] for p in parse_params(f["params"]))
            body = code[f["body_start"]:f["body_end"]]
            try:
                own.update(v["name"] for v in find_locals(BodyParser(body).items(0, len(body)), {}))
            except Exception:   # noqa  (reported when the function itself is processed)
                pass
        for m in entry["macros"]:
            code = code + [mkop(";")] + tokenize(m["init"])[0]
        for i, t in enumerate(code):
            if t.k != "id" or t.v in own or (i and code[i - 1].k == "op" and code[i - 1].v in (".", "->")):
                continue
            where = owner.get(t.v)
            if where and module not in where:
                used.add(sorted(where)[0])
        for inc in entry["includes"]:
            name = inc.replace("\\", "/").split("../")[-1].lstrip("./")
            where = [m for path, m in headers if path == name or path.endswith("/" + name)]
            if where and module not in where:
                used.add(sorted(where)[0])
    return res


def llr_document(info, module):
    """Row of another LLR module for the table of internal documents."""
    d = info["llr_documents"].get(module, {})
    return {"id": d.get("id", ""), "title": d.get("title") or llr_title(module), "source": d.get("source", "")}


# --- document model: a list of blocks that every output format renders
#   ("h", level, text)            heading
#   ("p", text)                   paragraph written by the tool
#   ("user", text)                text written by the user
#   ("attrs", [(label, text, style)])   attributes of an item; style: "" | "code" | "pre" | "marked"
#   ("table", title, headers, rows, code column indexes)
#   ("item", level, title, [blocks])

SEC_TYPES = "This section describes module specific types to be used for software coding process from low level " \
            "requirements."
SEC_DATA = "This section describes global data dictionary and module function data dictionary."
HEADER_EXTS = (".h", ".hh", ".hpp", ".hxx", ".h++", ".inl", ".ipp")
DOC_COLUMNS = {"internal": [("id", "IDENTIFICATION NO"), ("title", "TITLE"), ("source", "SOURCE")],
               "external": [("id", "IDENTIFICATION NO"), ("title", "TITLE"), ("source", "SOURCE"),
                            ("rev", "REV/DATE")]}
REQ_ATTRS = [("type", "Requirement Type"), ("derived", "Is Derived"), ("rationale", "Rationale / Justification"),
             ("robustness", "Is Robustness"), ("trace", "Trace Data"), ("verification", "Verification Method")]
REQ_CHOICES = {"type": ["Functional", "Operational", "Performance", "Interface", "Safety", "Constraint"],
               "derived": ["YES", "NO"], "robustness": ["YES", "NO"],
               "verification": ["Test", "Analysis", "Review"]}


def storage_type(row):
    """Data type as in the code, including static/extern; 'define' for macros."""
    if row["kind"] == "macro":
        return "define"
    if row["kind"] == "fmacro":
        return "define (function-like)"
    prefix = {"static": "static ", "member": "static ", "slocal": "static "}.get(row["kind"], "")
    return prefix + row["type"]


def global_rows(entries):
    return [r for e in entries for r in e["macros"] + e["globals"]]


def drop_externs(entries):
    """extern declarations are not listed; their comment is used if the variable itself has none."""
    notes = {}
    for e in entries:
        for r in e["globals"]:
            if r["kind"] == "extern" and r["desc"]:
                notes.setdefault(r["name"], r["desc"])
        e["globals"] = [r for r in e["globals"] if r["kind"] != "extern"]
    for e in entries:
        for r in e["globals"]:
            if r["kind"] == "global" and not r["desc"]:
                r["desc"] = notes.get(r["name"], "")


def req_values(rec):
    """Attributes of a requirement: what the user entered, else a default."""
    res = {k: rec["info"].get(k) or TBD for k, _ in REQ_ATTRS}
    res["type"] = rec["info"].get("type") or rec["type"]
    if not rec["info"].get("rationale"):
        res["rationale"] = {"NO": "N/A", "YES": TBD}.get(res["derived"], TBD)
    return res


def applies_to(r):
    """The software that a requirement is valid for."""
    return ", ".join(r["applies"])


def build_document(mod, opts):
    entries, info = mod["entries"], mod["info"]
    funcs = [f for e in entries for f in e["funcs"]]
    o = [("h", 1, "1. MODULE DESCRIPTION"), ("user", info["description"] or TBD)]
    headers = [f for f in mod["files"] if f.lower().endswith(HEADER_EXTS)]
    sources = [f for f in mod["files"] if f not in headers]
    notes = mod["file_notes"]
    o.append(("table", "", ["Source files", "Header files"],
              [["\n".join(f + notes[f] for f in sources) or "-", "\n".join(f + notes[f] for f in headers) or "-"]],
              (0, 1)))
    o.append(("h", 1, "2. RELATED DOCUMENTS"))
    for key, title in (("internal", "2.1 INTERNAL DOCUMENTS"), ("external", "2.2 EXTERNAL DOCUMENTS")):
        part = info[key]
        cols = DOC_COLUMNS[key]
        blank = "-" if part["text"] else TBD
        docs = part["documents"] + (mod["llr_docs"] if key == "internal" else [])
        rows = [[d.get(k) or TBD for k, _ in cols] for d in docs] or [[blank] * len(cols)]
        o += [("h", 2, title), ("user", part["text"] or TBD), ("table", "", [c for _, c in cols], rows, ())]

    o += [("h", 1, "3. MODULE SPECIFIC TYPES"), ("p", SEC_TYPES)]
    count = len(o)
    for e in entries:
        for t in e["types"]:
            members = [[r["name"], "enumerator" if t["kind"] == "enum" else r["type"], r["range"],
                        with_init(r) if t["kind"] != "enum" else r["desc"] or TBD] for r in t["rows"]]
            blocks = [("attrs", [("Type Name", "%s (%s)" % (t["name"], t["kind"]), "code"),
                                 ("Type Description", t["desc"] or TBD, ""), ("File", e["file"], "code")])]
            if members:
                blocks.append(("table", "Data Members", ["Data Member Name", "Data Member Type",
                                                         "Data Member Valid Range", "Data Member Description"],
                               members, (0, 1)))
            o.append(("item", 2, t.get("title") or t["name"], blocks))
        for a in e["aliases"]:
            o.append(("item", 2, a.get("title") or a["name"], [("attrs", [
                ("Type Name", "%s (typedef %s)" % (a["name"], a["type"]), "code"),
                ("Type Description", a["desc"] or TBD, ""), ("File", e["file"], "code")])]))
    if len(o) == count:
        o.append(("p", "This module does not define any types."))

    o += [("h", 1, "4. DATA DICTIONARY"), ("p", SEC_DATA),
          ("h", 2, "4.1 GLOBAL DATA DICTIONARY")]
    rows = [[r["name"], storage_type(r), r["init"] or "-", r["range"], r["desc"] or TBD]
            for r in global_rows(entries)]
    o.append(("table", "", ["Data Name", "Data Type", "Initial Value", "Data Range", "Description"], rows, (0, 1, 2))
             if rows else ("p", "This module does not define any global data."))
    o.append(("h", 2, "4.2 MODULE FUNCTIONS DATA DICTIONARY"))
    listed = [f for e in entries for f in e["funcs"] + e["decls"]]
    for f in listed:
        desc = " ".join(x for x in (f["doc"]["brief"], f["doc"]["details"]) if x)
        ret = [r for r in f["data"] if r["kind"] == "ret"]
        params = [[r["name"], r["type"] or "-", dir_text(r), r["range"], r["desc"] or TBD]
                  for r in f["data"] if r["kind"] == "param"]
        local = [[r["name"], storage_type(r), r["range"], r["desc"] or TBD]
                 for r in f["data"] if r["kind"] in ("local", "slocal")]
        blocks = [("attrs", [("Function Name", f["name"], "code"),
                             ("Function Description", desc or TBD, ""), ("Linkage", f["linkage"], "")])]
        if params:
            blocks.append(("table", "Function Parameters", ["Parameter Name", "Parameter Type", "Direction",
                                                            "Parameter Valid Range", "Parameter Description"],
                           params, (0, 1)))
        else:
            blocks.append(("attrs", [("Function Parameters", "None", "")]))
        if local:
            blocks.append(("table", "Local Data", ["Local Data Name", "Local Data Type", "Local Data Valid Range",
                                                   "Local Data Description"], local, (0, 1)))
        else:
            blocks.append(("attrs", [("Local Data", "None", "")]))
        blocks.append(("attrs", [("Return Value Type", ret[0]["type"], "code"),
                                 ("Return Value Description", ret[0]["desc"] or TBD, "")]
                       if ret else [("Return Value", "None", "")]))
        o.append(("item", 3, f.get("title") or f["name"], blocks))
    if not listed:
        o.append(("p", "This module does not define any functions."))

    o.append(("h", 1, "5. MODULE REQUIREMENTS"))
    for f in funcs:
        if f.get("error"):
            o.append(("p", "%s: this function could not be parsed (%s)" % (f["name"], f["error"])))
        for r in f["llrs"]:
            v = req_values(r)
            style = "pre" if opts.requirements == "pseudocode" else "marked"
            o.append(("item", 2, r["id"], [("attrs", [
                ("Requirement ID", r["id"], "code"), ("Requirement Type", v["type"], ""),
                ("Requirement Description", r["text"], style), ("Applies To", applies_to(r), "")]
                + [(label, v[k], "") for k, label in REQ_ATTRS if k != "type"])]))
    if not funcs:
        o.append(("p", "This module does not contain any functions."))
    return o


def with_init(row):
    """Description of a data member; C++ default values are added."""
    return (row["desc"] or TBD) + (" (initial value: %s)" % row["init"] if row["init"] else "")


# ===========================================================================
# 10. Outputs
# ===========================================================================

UI = {
    "tr": {
        "project": "Proje", "date": "Tarih", "files": "Dosya", "functions": "Fonksiyon", "llrs": "LLR",
        "search": "Ara: ad, ID, metin...", "toc": "İçindekiler",
        "note": "Bu belge llrgen ile kaynak koddan otomatik üretilmiştir. Mühendislik incelemesinden geçirilmeli "
                "ve gerektiğinde düzenlenmelidir. TBD: kullanıcı tarafından doldurulacak.",
    },
    "en": {
        "project": "Project", "date": "Date", "files": "Files", "functions": "Functions", "llrs": "LLRs",
        "search": "Search: name, ID, text...", "toc": "Contents",
        "note": "This document was generated automatically from source code by llrgen. It must be reviewed by "
                "engineering and edited where necessary. TBD: to be completed by the user.",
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
nav{position:sticky;top:0;width:300px;max-height:100vh;overflow:auto;padding:12px 16px;background:#fff;border-right:1px solid #d0d7de;font-size:13px;flex-shrink:0}
nav a{display:block;color:#0969da;text-decoration:none;padding:1px 0 1px 20px;word-break:break-all}
nav a.l1{color:#1f2328;font-weight:700;padding-left:0;margin-top:10px}nav a.l2{color:#1f2328;font-weight:600;padding-left:8px;margin-top:4px}
nav a:hover{text-decoration:underline}
main{flex:1;padding:16px 24px;min-width:0}
.note{background:#fff8c5;border:1px solid #d4a72c66;padding:8px 12px;border-radius:6px;margin-bottom:16px}
h2{font-size:18px;margin:28px 0 8px;padding-bottom:4px;border-bottom:2px solid #d0d7de}h3{font-size:15px;margin:20px 0 6px}
article{background:#fff;border:1px solid #d0d7de;border-radius:8px;padding:14px 18px;margin:0 0 16px}
article h4{margin:0 0 6px;font:600 15px Consolas,Menlo,monospace;word-break:break-all}.cap{margin:12px 0 2px;font-weight:600;font-size:13px}
pre{background:#f6f8fa;border:1px solid #d0d7de;border-radius:6px;padding:10px 12px;overflow:auto;font:12.5px/1.45 Consolas,Menlo,monospace;margin:0}
code{background:#eff1f3;border-radius:4px;padding:1px 4px;font:12.5px Consolas,Menlo,monospace}
table{border-collapse:collapse;width:100%;margin-top:6px;background:#fff}th,td{border:1px solid #d0d7de;padding:6px 8px;text-align:left;vertical-align:top}
th{background:#f6f8fa;font-size:12px}table.a th{width:190px}td.c{font:12.5px Consolas,Menlo,monospace;word-break:break-word}
.tbd{color:#9a6700;background:#fff8c5;padding:0 4px;border-radius:4px}
@media print{nav,header input{display:none}body{background:#fff}article{break-inside:avoid-page}}
"""

JS = """
document.getElementById('q').addEventListener('input',function(){var q=this.value.toLowerCase();
document.querySelectorAll('article').forEach(function(a){a.style.display=a.textContent.toLowerCase().indexOf(q)>=0?'':'none';});});
"""


def html_text(text):
    out = html.escape(text).replace("\n", "<br>")
    return re.sub(r"\bTBD\b", "<span class='tbd'>TBD</span>", out)


def html_blocks(blocks, o, nav):
    for b in blocks:
        if b[0] in ("h", "item"):
            nav.append((b[1] if b[0] == "h" else 3, b[2]))
            ident = "s%d" % len(nav)
        if b[0] == "h":
            o.append("<h%d id='%s'>%s</h%d>" % (b[1] + 1, ident, html.escape(b[2]), b[1] + 1))
        elif b[0] in ("p", "user"):
            o.append("<p>%s</p>" % html_text(b[1]))
        elif b[0] == "attrs":
            o.append("<table class='a'>")
            for label, text, style in b[1]:
                cell = {"pre": "<td><pre>%s</pre></td>" % html.escape(text), "marked": "<td>%s</td>" % r_html(text),
                        "code": "<td class='c'>%s</td>" % html.escape(text)}.get(style) or "<td>%s</td>" % html_text(text)
                o.append("<tr><th>%s</th>%s</tr>" % (html.escape(label), cell))
            o.append("</table>")
        elif b[0] == "table":
            if b[1]:
                o.append("<div class='cap'>%s</div>" % html.escape(b[1]))
            o.append("<table><tr>%s</tr>" % "".join("<th>%s</th>" % html.escape(h) for h in b[2]))
            for row in b[3]:
                o.append("<tr>%s</tr>" % "".join("<td%s>%s</td>" % (" class='c'" if i in b[4] else "", html_text(c))
                                                 for i, c in enumerate(row)))
            o.append("</table>")
        else:
            o.append("<article id='%s'><h4>%s</h4>" % (ident, html.escape(b[2])))
            html_blocks(b[3], o, nav)
            o.append("</article>")


def write_html(path, mod, blocks, opts, stats):
    ui = UI[opts.lang]
    body = []
    nav = []
    html_blocks(blocks, body, nav)
    title = html.escape(mod["title"])
    o = ["<!DOCTYPE html><html lang='%s'><head><meta charset='utf-8'><title>%s</title><style>%s</style></head><body>"
         % (opts.lang, title, CSS),
         "<header><h1>%s</h1><div class='meta'>%s</div><input id='q' placeholder='%s'></header>" % (
             title, " &middot; ".join(html.escape(x) for x in meta(ui, stats)), html.escape(ui["search"])),
         "<div class='wrap'><nav><b>%s</b>" % html.escape(ui["toc"])]
    o += ["<a class='l%d' href='#s%d'>%s</a>" % (level, i + 1, html.escape(text)) for i, (level, text) in enumerate(nav)]
    o.append("</nav><main><div class='note'>%s</div>" % html.escape(ui["note"]))
    o += body
    o.append("</main></div><script>%s</script></body></html>" % JS)
    with open(path, "w", encoding="utf-8") as fh:
        fh.write("\n".join(o))


def meta(ui, stats):
    return ["%s: %s" % (ui[k], stats[k]) for k in ("project", "date", "files", "functions", "llrs")]


def md_text(text):
    return re.sub(r"([*@<>_])", r"\\\1", text)


def md_blocks(blocks, o):
    def cell(text, code):
        text = text.replace("|", "\\|")
        parts = [(r_md(C(x)) if code and x not in ("-", TBD) else md_text(x)) for x in text.split("\n")]
        return "<br>".join(parts) or "-"

    for b in blocks:
        if b[0] == "h":
            o += ["#" * (b[1] + 1) + " " + b[2], ""]
        elif b[0] == "p":
            o += [md_text(b[1]), ""]
        elif b[0] == "user":
            o += [b[1], ""]         # may contain Markdown
        elif b[0] == "attrs":
            for label, text, style in b[1]:
                if style == "pre":
                    o += ["- **%s:**" % label, "", "~~~", text, "~~~", ""]
                else:
                    o.append("- **%s:** %s" % (label, r_md(text) if style == "marked" else cell(text, style == "code")))
            o.append("")
        elif b[0] == "table":
            if b[1]:
                o += ["**%s**" % b[1], ""]
            o += ["| " + " | ".join(b[2]) + " |", "|" + "---|" * len(b[2])]
            o += ["| " + " | ".join(cell(c, i in b[4]) for i, c in enumerate(row)) + " |" for row in b[3]] + [""]
        else:
            o += ["#" * (b[1] + 1) + " " + md_text(b[2]), ""]
            md_blocks(b[3], o)


def write_md(path, mod, blocks, opts, stats):
    ui = UI[opts.lang]
    o = ["# %s {#llr_%s}" % (mod["title"], id_part(mod["name"]).lower() if mod["name"] else "report"), "",
         " | ".join(meta(ui, stats)), "", "> " + ui["note"], ""]
    md_blocks(blocks, o)
    with open(path, "w", encoding="utf-8") as fh:
        fh.write("\n".join(o))


def txt_blocks(blocks, o, pad=""):
    for b in blocks:
        if b[0] == "h":
            o += ["", b[2], ("=" if b[1] == 1 else "-") * len(b[2]), ""]
        elif b[0] in ("p", "user"):
            o += [b[1], ""]
        elif b[0] == "attrs":
            for label, text, style in b[1]:
                if style == "pre":
                    o += [pad + label + ":"] + [pad + "    " + x for x in text.split("\n")]
                else:
                    o.append(pad + label + ": " + r_plain(text))
        elif b[0] == "table":
            if b[1]:
                o.append(pad + b[1] + ":")
            for row in b[3]:
                o.append(pad + "  * " + "; ".join("%s: %s" % (h, c.replace("\n", ", ")) for h, c in zip(b[2], row)))
            if not pad:
                o.append("")
        else:
            o.append("[%s]" % b[2])
            txt_blocks(b[3], o, "    ")
            o.append("")


def write_txt(path, mod, blocks, opts, stats):
    ui = UI[opts.lang]
    o = [mod["title"], "#" * len(mod["title"]), " | ".join(meta(ui, stats)), ui["note"]]
    txt_blocks(blocks, o)
    with open(path, "w", encoding="utf-8") as fh:
        fh.write("\n".join(o))


def write_rows(path, opts, rows):
    with open(path, "w", encoding="utf-8-sig", newline="") as fh:
        csv.writer(fh, delimiter=opts.csv_delimiter or (";" if opts.lang == "tr" else ",")).writerows(rows)


def write_csv(path, mod, blocks, opts, stats):
    """Requirements with all their attributes."""
    keys = [k for k, _ in REQ_ATTRS if k != "type"]
    rows = [["Requirement ID", "Requirement Type", "Requirement Description", "Applies To"]
            + [label for k, label in REQ_ATTRS if k != "type"]]
    for e in mod["entries"]:
        for f in e["funcs"]:
            for r in f["llrs"]:
                v = req_values(r)
                rows.append([r["id"], v["type"], r_plain(r["text"]), applies_to(r)] + [v[k] for k in keys])
    write_rows(path, opts, rows)


def write_dd_csv(path, mod, blocks, opts, stats):
    """Types, global data and function data as one flat table."""
    rows = [["Section", "Belongs To", "Name", "Category", "Data Type", "Direction", "Initial Value", "Valid Range",
             "Linkage", "File", "Description"]]
    types, glob, func = "MODULE SPECIFIC TYPES", "GLOBAL DATA DICTIONARY", "MODULE FUNCTIONS DATA DICTIONARY"
    for e in mod["entries"]:
        for t in e["types"]:
            rows.append([types, "", t["name"], t["kind"], t["text"], "", "", "", "", e["file"], t["desc"] or TBD])
            for r in t["rows"]:
                enum = t["kind"] == "enum"
                rows.append([types, t["name"], r["name"], "enumerator" if enum else "data member", r["type"], "",
                             r["init"], r["range"], "", e["file"], r["desc"] or TBD])
        for a in e["aliases"]:
            rows.append([types, "", a["name"], "typedef", a["type"], "", "", "", "", e["file"], a["desc"] or TBD])
    for e in mod["entries"]:
        for r in e["macros"] + e["globals"]:
            rows.append([glob, "", r["name"], "define" if "macro" in r["kind"] else "variable", storage_type(r), "",
                         r["init"], r["range"], "", e["file"], r["desc"] or TBD])
    for e in mod["entries"]:
        for f in e["funcs"] + e["decls"]:
            desc = " ".join(x for x in (f["doc"]["brief"], f["doc"]["details"]) if x)
            rows.append([func, "", f["name"], "function", f["prototype"], "", "", "", f["linkage"], f["file"], desc or TBD])
            for r in f["data"]:
                kind = {"param": "parameter", "ret": "return value"}.get(r["kind"], "local data")
                rows.append([func, f["name"], r["name"], kind, storage_type(r), dir_text(r), r["init"],
                             "" if r["kind"] == "ret" else r["range"], "", f["file"], r["desc"] or TBD])
    write_rows(path, opts, rows)


# ===========================================================================
# 11. Main flow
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


IGNORE_FILE = ".llrignore"
MODULES_FILE = ".llrmodules"
INFO_FILE = ".llrinfo.json"
SOFTWARE_FILE = ".llrsoftware"


def copy_settings(root, out, log):
    """Settings live in the output folder. Files that older versions left in the project folder are taken over."""
    if not os.path.isdir(root) or os.path.abspath(root) == os.path.abspath(out):
        return
    for name in (IGNORE_FILE, MODULES_FILE, INFO_FILE):
        old, new = os.path.join(root, name), os.path.join(out, name)
        if os.path.isfile(old) and not os.path.isfile(new):
            os.makedirs(out, exist_ok=True)
            shutil.copyfile(old, new)
            log("%s was copied from the project folder to %s. You can delete the one in the project folder." % (name, out))


def list_files(root, exts):
    """All source files under root as sorted-by-folder relative paths with '/' separators."""
    exts = set(e.lower() if e.startswith(".") else "." + e.lower() for e in exts)
    out = []
    for dp, dns, fns in os.walk(root):
        dns[:] = sorted(d for d in dns if d not in DEFAULT_EXCLUDES)
        for fn in sorted(fns):
            if os.path.splitext(fn)[1].lower() in exts:
                out.append(os.path.relpath(os.path.join(dp, fn), root).replace("\\", "/"))
    return out


def matches(rel, patterns):
    """True if a pattern (.llrignore, .llrmodules, --exclude) matches the file or one of its folders. A leading '/' ties a pattern to the
    project folder; other patterns also match a plain file or folder name at any depth."""
    parts = rel.split("/")
    for pat in patterns:
        p = pat.replace("\\", "/")
        anchored = p.startswith("/")
        p = p.strip("/")
        if p.startswith("./"):
            p = p[2:]
        for i in range(1, len(parts) + 1):
            if fnmatch.fnmatch("/".join(parts[:i]), p) or (not anchored and fnmatch.fnmatch(parts[i - 1], p)):
                return True
    return False


def read_ignore(out):
    """Patterns in OUTPUT_DIR/.llrignore: one per line, '#' starts a comment line."""
    path = os.path.join(out, IGNORE_FILE)
    if not os.path.isfile(path):
        return []
    lines = [x.strip() for x in read_text(path).splitlines()]
    return [x for x in lines if x and not x.startswith("#")]


def update_patterns(old, files, excluded):
    """Patterns that match exactly the files in excluded. Old patterns are kept unless they hit another file."""
    excluded = set(excluded)
    selected = [f for f in files if f not in excluded]
    res = [p for p in old if not any(matches(f, [p]) for f in selected)]
    for f in files:
        if f not in excluded or matches(f, res):
            continue
        parts = f.split("/")
        for i in range(1, len(parts) + 1):      # the topmost folder without any selected file, else the file
            pat = "/" + glob.escape("/".join(parts[:i]))
            if not any(matches(x, [pat]) for x in selected):
                res.append(pat)
                break
    return res


def write_ignore(out, patterns):
    os.makedirs(out, exist_ok=True)
    with open(os.path.join(out, IGNORE_FILE), "w", encoding="utf-8") as fh:
        fh.write("# Files and folders for which llrgen does not generate LLRs (one pattern per line).\n"
                 "# Examples:  test_*.c   third_party   /src/old/driver.c\n")
        fh.write("".join(p + "\n" for p in patterns))


def check_module_name(name, what="module name"):
    """Error text if the name cannot be used as a file name, else ''."""
    if not name or name != name.strip() or name.endswith("."):
        return "The %s '%s' is empty or starts/ends with a space or a dot." % (what, name)
    if re.search(r'[\\/:*?"<>|\x00-\x1f]', name):
        return "The %s '%s' contains a character that is not allowed in file names: \\ / : * ? \" < > |" % (what, name)
    if re.match(r"^(con|prn|aux|nul|com\d|lpt\d)(\.|$)", name, re.I):
        return "The %s '%s' is reserved by Windows." % (what, name)
    return ""


def read_modules(out):
    """OUTPUT_DIR/.llrmodules -> [(module name, patterns)]. '[name]' starts a module, then one pattern per line."""
    path = os.path.join(out, MODULES_FILE)
    mods = []
    if not os.path.isfile(path):
        return mods
    for line in read_text(path).splitlines():
        line = line.strip()
        if not line or line.startswith("#"):
            continue
        if line.startswith("[") and line.endswith("]"):
            name = line[1:-1].strip()
            err = check_module_name(name)
            same = [m for m in mods if m[0].lower() == name.lower()]
            if same and same[0][0] != name:
                err = "The module names '%s' and '%s' differ only in upper/lower case." % (same[0][0], name)
            if err:
                raise SystemExit("%s: %s" % (MODULES_FILE, err))
            if same:
                mods.append(mods.pop(mods.index(same[0])))
            else:
                mods.append((name, []))
        elif not mods:
            raise SystemExit("%s: '%s' comes before the first [module name] line." % (MODULES_FILE, line))
        else:
            mods[-1][1].append(line)
    return mods


def module_of(rel, mods):
    """Name of the first module with a pattern for the file, or ''."""
    for name, patterns in mods:
        if matches(rel, patterns):
            return name
    return ""


def write_modules(out, old, files, assigned):
    """assigned: file -> module name. Patterns written by hand are kept as long as they fit the assignment."""
    names = [name for name, _ in old]
    for f in files:
        if assigned.get(f) and assigned[f] not in names:
            names.append(assigned[f])
    lines = ["# LLR modules: each [name] gets its own output files with exactly that name.",
             "# Below it: the .c/.h files or folders of the module, one pattern per line (as in .llrignore)."]
    for name in names:
        patterns = update_patterns(dict(old).get(name, []), files, [f for f in files if assigned.get(f) == name])
        if patterns:
            lines += ["", "[%s]" % name] + patterns
    os.makedirs(out, exist_ok=True)
    with open(os.path.join(out, MODULES_FILE), "w", encoding="utf-8") as fh:
        fh.write("\n".join(lines) + "\n")


def discover(root, opts):
    """(files to process, excluded files), as relative paths."""
    if os.path.isfile(root):
        return [os.path.basename(root)], []
    patterns = (opts.exclude or []) + read_ignore(opts.output)
    files = list_files(root, opts.ext)
    skipped = [f for f in files if matches(f, patterns)]
    return [f for f in files if f not in set(skipped)], skipped


def empty_info():
    return {"description": "", "internal": {"text": "", "documents": []}, "external": {"text": "", "documents": []}}


def read_info(out):
    """OUTPUT_DIR/.llrinfo.json: what the user wrote about the modules (section 1 and 2) and requirements."""
    info = {"modules": {}, "requirements": {}, "llr_documents": {}, "numbers": {}, "software": []}
    path = os.path.join(out or "", INFO_FILE)
    if out is None or not os.path.isfile(path):
        return info
    try:
        data = json.loads(read_text(path))
        for name, m in data.get("modules", {}).items():
            res = empty_info()
            res["description"] = str(m.get("description", ""))
            for key in ("internal", "external"):
                part = m.get(key, {})
                res[key] = {"text": str(part.get("text", "")),
                            "documents": [{k: str(d.get(k, "")) for k, _ in DOC_COLUMNS[key]}
                                          for d in part.get("documents", [])]}
            info["modules"][name] = res
        info["software"] = [str(x) for x in data.get("software", [])]
        for name, d in data.get("numbers", {}).items():
            info["numbers"][name] = {k: int(v) for k, v in d.items()}
        for name, d in data.get("llr_documents", {}).items():
            info["llr_documents"][name] = {k: str(d.get(k, "")) for k, _ in DOC_COLUMNS["internal"]}
        for key, r in data.get("requirements", {}).items():
            info["requirements"][key] = {k: ", ".join(r[k]) if isinstance(r[k], list) else str(r[k])
                                         for k, _ in REQ_ATTRS if r.get(k)}
    except (ValueError, AttributeError, TypeError) as ex:
        raise SystemExit("%s is not valid: %s" % (INFO_FILE, ex))
    for key, r in info["requirements"].items():
        for k, allowed in REQ_CHOICES.items():
            values = [x.strip() for x in r.get(k, "").split(",")] if k == "type" else [r.get(k, "")]
            if r.get(k) and any(x not in allowed for x in values):
                raise SystemExit("%s: '%s' of %s must be %s: %s" % (
                    INFO_FILE, k, key, "one or more of" if k == "type" else "one of", ", ".join(allowed)))
    return info


def write_info(out, info):
    text = json.dumps(info, ensure_ascii=False, indent=2, sort_keys=True)
    os.makedirs(out, exist_ok=True)
    with open(os.path.join(out, INFO_FILE), "w", encoding="utf-8") as fh:
        fh.write(text + "\n")


def software_list(opts):
    """[(name, folder)] of the software to process. The name is what 'Applies To' shows."""
    res = []
    for s in opts.source or []:
        m = re.match(r"^([^=/\\]+)=(.+)$", s)
        named = m and not os.path.exists(s)
        path = os.path.abspath(m.group(2) if named else s)
        res.append((m.group(1).strip() if named else os.path.basename(path.rstrip("/\\")) or path, path))
    if not res:
        res = read_software(opts.output)
        if not res:
            raise SystemExit("No project folder given.")
    for name, path in res:
        if not os.path.exists(path):
            raise SystemExit("Source not found: %s" % path)
        if len(res) > 1 and not os.path.isdir(path):
            raise SystemExit("With more than one software, each source must be a folder: %s" % path)
        if [n for n, _ in res].count(name) > 1:
            raise SystemExit("Two software have the name '%s'. Give names: A=folder1 B=folder2" % name)
        if "," in name or not name:
            raise SystemExit("Not a valid software name: '%s'" % name)
    return res


def read_software(out):
    """OUTPUT_DIR/.llrsoftware, written by the GUI: one 'name = folder' per line."""
    path = os.path.join(out, SOFTWARE_FILE)
    if not os.path.isfile(path):
        return []
    lines = [x.strip() for x in read_text(path).splitlines()]
    return [tuple(p.strip() for p in x.split("=", 1)) for x in lines if "=" in x and not x.startswith("#")]


def write_software(out, items):
    os.makedirs(out, exist_ok=True)
    with open(os.path.join(out, SOFTWARE_FILE), "w", encoding="utf-8") as fh:
        fh.write("# Software that is processed together: name (shown in 'Applies To') = project folder\n")
        fh.write("".join("%s = %s\n" % x for x in items))


def all_files(opts, exts):
    """Relative paths of the files of all software, each path once."""
    seen = {}
    for _, root in software_list(opts):
        for f in list_files(root, exts):
            seen.setdefault(f, True)
    return list(seen)


ITEM_KINDS = ("types", "aliases", "macros", "globals", "decls", "funcs")


def item_signature(kind, x):
    """What must be equal for two software to share an entry of the data dictionary. Comments may differ."""
    def row(r):
        return tuple(r.get(k, "") for k in ("kind", "name", "type", "dir", "init", "range"))
    if kind == "types":
        return (x["kind"], x["text"], tuple(row(r) for r in x["rows"]))
    if kind == "aliases":
        return x["type"]
    if kind in ("macros", "globals"):
        return row(x)
    return (x["prototype"], x["linkage"], x.get("error"), tuple(row(r) for r in x["data"]))


def take_comments(kind, mine, other):
    """Fills empty descriptions of a shared entry from the other software."""
    if kind in ("decls", "funcs"):
        if not mine["doc"]["brief"]:
            mine["doc"] = other["doc"]
    elif not mine["desc"]:
        mine["desc"] = other["desc"]
    key = {"types": "rows", "decls": "data", "funcs": "data"}.get(kind)
    for a, b in zip(mine[key], other[key]) if key else ():
        a["desc"] = a["desc"] or b["desc"]


def merge_software(parts, mods, numbers):
    """[(software name, entries)] -> entries. What is the same in several software becomes one item that applies to
    all of them; what differs stays separate. Requirements are compared by their text, within an LLR module."""
    result = {}
    keys = set()
    for sw, entries in parts:
        pool = {}               # what the software before this one have
        for e in result.values():
            for kind in ITEM_KINDS:
                for x in e[kind]:
                    pool.setdefault((module_of(e["file"], mods), kind, x["name"]), []).append((e["file"], x))
        fresh = {}              # id of an item of this software -> the item that stands for it
        for same_file in (True, False):
            for e in entries:
                module = module_of(e["file"], mods)
                for kind in ITEM_KINDS:
                    for x in e[kind]:
                        if id(x) in fresh:
                            continue
                        for path, old in pool.get((module, kind, x["name"]), []):
                            if (path == e["file"]) == same_file and sw not in old["soft"] \
                                    and item_signature(kind, old) == item_signature(kind, x):
                                old["soft"].append(sw)
                                take_comments(kind, old, x)
                                fresh[id(x)] = old
                                break
        taken = set()
        for same_file in (True, False):
            for e in entries:
                for f in e["funcs"]:
                    for r in f["llrs"]:
                        if id(r) in taken:
                            continue
                        old = next((r0 for path, f0 in pool.get((module_of(e["file"], mods), "funcs", f["name"]), [])
                                    if (path == e["file"]) == same_file for r0 in f0["llrs"]
                                    if r0["text"] == r["text"] and sw not in r0["applies"]), None)
                        if old:
                            old["applies"].append(sw)
                            taken.add(id(r))
        added = []
        for e in entries:
            target = result.get(e["file"])
            if target is None:
                target = result[e["file"]] = dict(e, **{k: [] for k in ITEM_KINDS})
            for f in e["funcs"]:
                rest = [r for r in f["llrs"] if id(r) not in taken]
                for r in rest:
                    r["applies"] = [sw]
                    if r["key"] in keys or r["key"] + "@" + sw in numbers:
                        r["key"] += "@" + sw
                    added.append(r["key"])
                if id(f) in fresh:
                    fresh[id(f)]["llrs"] += rest
                else:
                    f["llrs"] = rest
            for kind in ITEM_KINDS:
                for x in e[kind]:
                    if id(x) not in fresh:
                        x["soft"] = [sw]
                        target[kind].append(x)
        keys.update(added)
    names = [n for n, _ in parts]
    for e in result.values():
        for kind in ITEM_KINDS:
            for x in e[kind]:
                if x["soft"] == names:
                    continue
                soft = ", ".join(x["soft"])
                note = " (only in %s)" % soft
                x["title"] = "%s (%s)" % (x["name"], soft)
                if kind in ("decls", "funcs"):
                    x["doc"] = dict(x["doc"], brief=(x["doc"]["brief"] or TBD) + note)
                else:
                    x["desc"] = (x["desc"] or TBD) + note
    return list(result.values())


def warn_different_data(modules, log):
    """A requirement that is shared by several software may use a name whose definition differs between them."""
    versions = {}
    for mod in modules:
        for e in mod["entries"]:
            for kind in ("types", "aliases", "macros", "globals"):
                for x in e[kind]:
                    versions.setdefault(x["name"].split("(")[0], []).append(x["soft"])
    for name, softs in sorted(versions.items()):
        if len(softs) < 2 or len(set(tuple(s) for s in softs)) < 2:
            continue
        ids = [r["id"] for mod in modules for e in mod["entries"] for f in e["funcs"] for r in f["llrs"]
               if len(r["applies"]) > 1 and re.search(r"(?<!\w)%s(?!\w)" % re.escape(name), r["text"])]
        if ids:
            log("WARNING: '%s' is defined differently in the software that share these requirements: %s" % (
                name, ", ".join(ids)))


def analyze_software(root, files, opts, mods, log):
    """Reads one software -> (entries of the files that belong to an LLR module, other modules each module uses)."""
    base = root if os.path.isdir(root) else os.path.dirname(root)
    parsed = []
    proto_docs = {}
    for rel in files:
        path = os.path.join(base, rel)
        try:
            macros = []
            includes = []
            code, comments = tokenize(read_text(path), macros, includes)
            funcs, protos, globs, decls = find_functions(code, comments)
            types, aliases = find_types(code, comments)
        except Exception as ex:   # noqa
            log("WARNING: could not read %s: %s" % (rel, ex))
            continue
        for k, v in protos.items():
            proto_docs.setdefault(k, v)
        entry = {"file": rel, "macros": macros, "types": types, "aliases": aliases,
                 "globals": globs, "decls": decls, "funcs": [], "includes": includes}
        parsed.append((entry, code, funcs, trailing_comments(comments)))

    order = {}
    entries = []
    defined = set(f["name"] for _, _, funcs, _ in parsed for f in funcs)
    defined |= set(nm.split("::")[-1] for nm in defined)
    drop_externs([p[0] for p in parsed])
    known = type_table([p[0] for p in parsed], mods)
    refs = {m: sorted(x) for m, x in used_modules(parsed, mods).items()}
    for entry, code, funcs, trailing in parsed:
        rel = entry["file"]
        module = module_of(rel, mods)
        if mods and not module:
            continue
        entries.append(entry)
        static_decls = set(d["name"] for d in entry["decls"] if d["static"])
        # prototypes of functions that have a body are covered by the function itself
        entry["decls"] = [d for d in entry["decls"] if d["name"] not in defined and not d["extern"]]
        for d in entry["decls"]:        # functions without a body: same data as the others, but no requirement
            doc = parse_doc(d["comment"])
            d.update(file=rel, doc=doc, params=parse_params(d["sig"]["params"]), ret_text=etext(d["sig"]["ret"]),
                     prototype=d["type"], linkage="External", line=d["sig"]["line"])
            for p in d["params"]:
                p["dir"] = doc["params"].get(p["name"], {}).get("dir", "")
            d["data"] = function_dictionary(d, [], [], {})
            finish_rows(d["data"], known, module, refs.setdefault(module, []))
        for f in funcs:
            comment = f["doc"] or proto_docs.get(f["name"]) or proto_docs.get(f["name"].split("::")[-1], "")
            doc = parse_doc(comment)
            params = parse_params(f["params"])
            for p in params:
                pd = doc["params"].get(p["name"])
                if pd:
                    p["dir"] = pd["dir"]
            ret_text = etext(f["ret"])
            fi = {"file": rel, "module": module, "name": f["name"], "line": f["line"],
                  "params": params, "ret_text": ret_text, "doc": doc,
                  "prototype": prototype_text(f, f["name"]),
                  "linkage": "Internal" if f["internal"] or f["name"] in static_decls else "External",
                  "inits": [], "pseudo": [], "llrs": [], "data": []}
            colon = next((k for k, t in enumerate(f["rest"]) if is_op(t, ":")), None)
            if colon is not None and not ret_text:
                fi["inits"] = split_commas(f["rest"][colon + 1:])
            body = code[f["body_start"]:f["body_end"]]
            try:
                ast = BodyParser(body).items(0, len(body))
                fi["data"] = function_dictionary(fi, body, ast, trailing)
                fi["pseudo"] = Pseudo().function(fi, ast)
                fi["llrs"] = make_llrs(fi, ast, opts)
            except Exception as ex:   # noqa
                fi["error"] = "%s: %s" % (type(ex).__name__, ex)
                log("WARNING: %s:%d %s could not be parsed (%s)" % (rel, f["line"], f["name"], fi["error"]))
            finish_rows(fi["data"], known, module, refs.setdefault(module, []))
            for r in fi["llrs"]:
                # the key does not contain the module, so that it survives moving or renaming modules
                key = "%s%s:%s" % ("" if opts.requirements == "pseudocode" else "sentences:", rel, f["name"])
                order[key] = order.get(key, 0) + 1
                r["key"] = key + ("#%d" % order[key] if order[key] > 1 else "")
            entry["funcs"].append(fi)
        for rows in [entry["macros"], entry["globals"]] + [t["rows"] for t in entry["types"]]:
            finish_rows(rows, known, module, refs.setdefault(module, []))
        for x in entry["types"] + entry["aliases"]:
            x["desc"] = split_range(x["desc"])[0]

    return entries, refs


def analyze(opts, log):
    """Reads all software -> (modules, files without a module). Each module: name, title, info, files, entries."""
    software = software_list(opts)
    folder = os.path.isdir(software[0][1])
    if folder:
        for _, root in software:
            copy_settings(root, opts.output, log)
    mods = read_modules(opts.output) if folder else []
    info = read_info(opts.output if folder else None)
    parts = []
    refs = {}
    where = {}          # file -> software that have it
    for name, root in software:
        files, skipped = discover(root, opts)
        log("%sFound %d source files%s." % (name + ": " if len(software) > 1 else "", len(files),
                                            ", %d excluded" % len(skipped) if skipped else ""))
        for f in files:
            where.setdefault(f, []).append(name)
        entries, found = analyze_software(root, files, opts, mods, log)
        parts.append((name, entries))
        for m, x in found.items():
            refs.setdefault(m, set()).update(x)
    # always the same order, so that a requirement keeps its number when the software are listed differently
    known = info["software"]
    parts.sort(key=lambda x: known.index(x[0]) if x[0] in known else len(known))
    names = [n for n, _ in parts]
    new = [n for n in names if n not in known]
    known += new
    entries = merge_software(parts, mods, set(k for d in info["numbers"].values() for k in d))
    used = set()
    for e in entries:
        for f in e["funcs"]:
            for r in f["llrs"]:
                r["info"] = info["requirements"].get(r["key"], {})
                used.add(r["key"])
    files = list(where)
    project = ", ".join(names)
    modules = []
    for name in [m[0] for m in mods] or [""]:
        modules.append({"name": name, "title": name or " ".join(names), "project": project,
                        "info": info["modules"].get(name) or empty_info(), "refs": sorted(refs.get(name, [])),
                        "llr_docs": [llr_document(info, m) for m in sorted(refs.get(name, []))],
                        "files": [f for f in files if module_of(f, mods) == name],
                        "file_notes": {f: "" if len(x) == len(names) else " (%s)" % ", ".join(x) for f, x in where.items()},
                        "entries": [e for e in entries if module_of(e["file"], mods) == name]})
    if (number_llrs(modules, info, opts.prefix) or new) and folder:
        write_info(opts.output, info)
    warn_different_data(modules, log)
    names = [m["name"] for m in modules]
    for name in info["modules"]:
        if name not in names:
            log("WARNING: %s describes the LLR module '%s', which does not exist (renamed?)." % (
                INFO_FILE, name or "(project without modules)"))
    lost = [k for k in info["requirements"] if k not in used
            and k.startswith("sentences:") == (opts.requirements == "sentences")]
    if lost:
        log("WARNING: %s has attributes for requirements that were not generated: %s" % (INFO_FILE, ", ".join(sorted(lost))))
    return modules, [f for f in files if mods and not module_of(f, mods)]


def number_llrs(modules, info, prefix):
    """IDs: <prefix>-<MODULE>-<number>. Numbers are kept in .llrinfo.json, so that an ID never changes or gets
    reused when functions are added or removed. Returns True if there are new numbers."""
    taken = set()
    new = False
    for mod in modules:
        base = part = id_part(mod["title"])
        n = 1
        while part in taken:            # e.g. modules "A B" and "A-B"
            n += 1
            part = "%s_%d" % (base, n)
        taken.add(part)
        numbers = info["numbers"].setdefault(mod["name"], {})
        for e in mod["entries"]:
            for f in e["funcs"]:
                for r in f["llrs"]:
                    if r["key"] not in numbers:
                        kind = r["key"].startswith("sentences:")
                        numbers[r["key"]] = 1 + max([v for k, v in numbers.items()
                                                     if k.startswith("sentences:") == kind] or [0])
                        new = True
                    r["id"] = "%s-%s-%03d" % (prefix, part, numbers[r["key"]])
    return new


def show_files(opts, log):
    software = software_list(opts)
    for name, root in software:
        copy_settings(root, opts.output, log)
        files, skipped = discover(root, opts)
        mods = read_modules(opts.output) if os.path.isdir(root) else []
        if len(software) > 1:
            log("%s: %s" % (name, root))
        for f in files:
            log("  " + f + ("  [%s]" % (module_of(f, mods) or "no LLR module") if mods else ""))
        for f in skipped:
            log("- " + f)
        log("%d files selected, %d excluded (-)." % (len(files), len(skipped)))


def generate(opts, log=print):
    modules, unassigned = analyze(opts, log)
    os.makedirs(opts.output, exist_ok=True)
    formats = [x.strip().lower() for x in opts.formats.split(",") if x.strip()]
    date = datetime.datetime.now().strftime("%Y-%m-%d %H:%M")
    written = []
    for mod in modules:
        name = mod["name"]
        if name and not mod["files"]:
            log("WARNING: LLR module '%s' has no files; nothing generated for it." % name)
            continue
        funcs = [f for e in mod["entries"] for f in e["funcs"]]
        stats = {"project": mod["project"], "date": date, "files": len(mod["files"]), "functions": len(funcs),
                 "llrs": sum(len(f["llrs"]) for f in funcs)}
        log("%s: %d files, %d functions, %d LLRs." % (mod["title"], stats["files"], stats["functions"], stats["llrs"]))
        blocks = build_document(mod, opts)
        names = [name, name, name + "_data_dictionary", name, name] if name else \
            ["llr_report", "llr", "data_dictionary", "llr", "pseudocode"]
        for fmt, writer, stem in zip(("html", "csv", "csv", "md", "txt"),
                                     (write_html, write_csv, write_dd_csv, write_md, write_txt), names):
            if fmt in formats:
                path = os.path.join(opts.output, stem + "." + fmt)
                writer(path, mod, blocks, opts, stats)
                written.append(path)
    for p in written:
        log("  -> " + p)
    if unassigned:
        log("WARNING: %d files belong to no LLR module, so no LLRs were generated for them:" % len(unassigned))
        for f in unassigned:
            log("  " + f)
    return written


def build_parser():
    ap = argparse.ArgumentParser(
        prog="llrgen",
        description="Generates pseudocode and LLRs (Low-Level Requirements) from C/C++ source code.")
    ap.add_argument("source", nargs="*", help="Project folder (or a single source file). For several software give "
                         "NAME=FOLDER for each; the names are used in 'Applies To'. Default: OUTPUT_DIR/.llrsoftware")
    ap.add_argument("--config", metavar="NAME", help="Use a configuration that was saved in the GUI (its name or the path "
                         "of its .json file). Options on the command line take precedence")
    ap.add_argument("-o", "--output", default="llr_out", help="Output folder (default: llr_out)")
    ap.add_argument("--lang", choices=["en", "tr"], default="en", help="Language of requirements and pseudocode (default: en)")
    ap.add_argument("--prefix", default="LLR", help="Requirement ID prefix (default: LLR)")
    ap.add_argument("--requirements", choices=["pseudocode", "sentences"], default="pseudocode",
                    help="pseudocode: one LLR per function, its text is the pseudocode (default); "
                         "sentences: 'shall' sentences per condition, loop and branch")
    ap.add_argument("--granularity", choices=["block", "statement"], default="block",
                    help="with --requirements sentences: block: consecutive actions under the same condition form one LLR; statement: one LLR per action")
    ap.add_argument("--no-interface", action="store_true", help="with --requirements sentences: no interface (parameter/return) LLRs")
    ap.add_argument("--formats", default="html,csv,md,txt", help="Output formats (default: html,csv,md,txt)")
    ap.add_argument("--ext", nargs="+", default=DEFAULT_EXTS, help="File extensions to scan")
    ap.add_argument("--exclude", action="append", help="Folder/file pattern to exclude (repeatable), e.g. --exclude \"test*\". "
                         "Patterns in OUTPUT_DIR/.llrignore are always applied")
    ap.add_argument("--list-files", action="store_true", help="Only show which files are selected and excluded")
    ap.add_argument("--polarion", choices=["preview", "send"], help="Compare with / transfer to Polarion instead of "
                         "writing files. Settings: OUTPUT_DIR/.llrpolarion.json; access token: environment variable "
                         "POLARION_TOKEN")
    ap.add_argument("--polarion-overwrite", action="store_true", help="also update work items that were edited in Polarion")
    ap.add_argument("--csv-delimiter", default=None, help="CSV delimiter (default: ',' for en, ';' for tr)")
    ap.add_argument("--version", action="version", version="llrgen " + VERSION)
    return ap


def fill_tree(tree, files):
    """Adds folders and files to a tree view -> item: label, file: item, folder: item, item: files below it."""
    label = {"": ""}
    item_of = {}
    folders = {"": ""}
    below = {}
    # folders first, then files, on every level
    for f in sorted(files, key=lambda x: [(0, p) for p in x.split("/")[:-1]] + [(1, x.split("/")[-1])]):
        parts = f.split("/")
        above = []
        for i in range(1, len(parts)):
            d = "/".join(parts[:i])
            if d not in folders:
                folders[d] = tree.insert(folders["/".join(parts[:i - 1])], "end", open=True)
                label[folders[d]] = parts[i - 1] + "/"
            above.append(folders[d])
        item = tree.insert(folders["/".join(parts[:-1])], "end")
        label[item] = parts[-1]
        item_of[f] = item
        for x in above + [item]:
            tree.item(x, text=label[x])
            below.setdefault(x, []).append(f)
    return label, item_of, folders, below


def edit_modules(parent, opts, log):
    """Window that assigns files to LLR modules. The result is saved to OUTPUT_DIR/.llrmodules."""
    import tkinter as tk
    from tkinter import messagebox, ttk

    out_dir = opts.output
    ignored = read_ignore(out_dir)
    files = [f for f in all_files(opts, DEFAULT_EXTS) if not matches(f, ignored)]
    if not files:
        messagebox.showinfo("llrgen", "No C/C++ files are selected in this folder.")
        return None
    try:
        old = read_modules(out_dir)
    except SystemExit as ex:
        messagebox.showerror("llrgen", str(ex))
        return None
    assigned = {f: module_of(f, old) for f in files}
    win = tk.Toplevel(parent)
    win.title("LLR modules - each module gets its own output files")
    win.geometry("720x540")
    win.transient(parent)
    win.columnconfigure(0, weight=1)
    win.rowconfigure(1, weight=1)
    ttk.Label(win, padding=(8, 8, 8, 0), text="1. Select .c/.h files or folders (Ctrl/Shift for several).   "
              "2. Type or pick a module name.   3. Assign.").grid(row=0, column=0, columnspan=2, sticky="w")
    tree = ttk.Treeview(win, columns=("module",), selectmode="extended")
    tree.heading("#0", text="File", anchor="w")
    tree.heading("module", text="LLR module", anchor="w")
    tree.column("#0", width=400)
    tree.column("module", width=260)
    bar = ttk.Scrollbar(win, orient="vertical", command=tree.yview)
    tree.configure(yscrollcommand=bar.set)
    tree.grid(row=1, column=0, sticky="nsew", padx=(8, 0), pady=8)
    bar.grid(row=1, column=1, sticky="ns", padx=(0, 8), pady=8)
    _, item_of, folders, below = fill_tree(tree, files)
    name = tk.StringVar()
    count = tk.StringVar()

    row = ttk.Frame(win, padding=(8, 0, 8, 4))
    row.grid(row=2, column=0, columnspan=2, sticky="ew")
    ttk.Label(row, text="Module name:").pack(side="left")
    box = ttk.Combobox(row, textvariable=name, width=34)
    box.pack(side="left", padx=6)

    def refresh():
        for x, fs in below.items():
            mods = set(assigned[f] for f in fs)
            tree.set(x, "module", mods.pop() if len(mods) == 1 else "(several)")
        used = sorted(set(m for m in assigned.values() if m), key=lambda m: m.lower())
        box["values"] = used
        count.set("%d modules, %d files without a module" % (len(used), sum(not m for m in assigned.values())))

    def assign(module):
        picked = [f for x in tree.selection() for f in below[x]]
        if not picked:
            messagebox.showinfo("llrgen", "Select files or folders in the list first.", parent=win)
            return
        for f in picked:
            assigned[f] = module
        refresh()

    def on_assign():
        module = name.get().strip()
        err = check_module_name(module) if module else "Type a module name first."
        if err:
            messagebox.showwarning("llrgen", err, parent=win)
            return
        # names that differ only in case would overwrite each other's files on Windows
        known = [m for m in list(assigned.values()) + [m for m, _ in old] if m.lower() == module.lower()]
        assign(known[0] if known else module)

    def save():
        try:
            write_modules(out_dir, old, files, assigned)
        except OSError as ex:
            messagebox.showerror("llrgen", "Could not save the modules: %s" % ex, parent=win)
            return
        log("%s. Saved to %s" % (count.get(), os.path.join(out_dir, MODULES_FILE)))
        win.destroy()

    box.bind("<Return>", lambda e: on_assign())
    ttk.Button(row, text="Assign", command=on_assign).pack(side="left")
    ttk.Button(row, text="Remove from module", command=lambda: assign("")).pack(side="left", padx=6)
    row2 = ttk.Frame(win, padding=(8, 4, 8, 8))
    row2.grid(row=3, column=0, columnspan=2, sticky="ew")
    ttk.Label(row2, textvariable=count).pack(side="left")
    ttk.Button(row2, text="Cancel", command=win.destroy).pack(side="right")
    ttk.Button(row2, text="Save", command=save).pack(side="right", padx=6)
    refresh()
    win.grab_set()
    return {"win": win, "tree": tree, "items": item_of, "folders": folders, "name": name, "box": box,
            "assign": on_assign, "save": save}


def type_menu(parent, var):
    """Button with a menu of check boxes; var holds the selected requirement types, separated by commas."""
    import tkinter as tk
    from tkinter import ttk
    button = ttk.Menubutton(parent, textvariable=var)
    menu = tk.Menu(button, tearoff=False)
    button["menu"] = menu
    ticks = {t: tk.BooleanVar(value=False) for t in REQ_CHOICES["type"]}
    for t, v in ticks.items():
        menu.add_checkbutton(label=t, variable=v, command=lambda: var.set(", ".join(
            x for x in REQ_CHOICES["type"] if ticks[x].get())))

    def follow(*_):
        for x, v in ticks.items():
            v.set(x in var.get().split(", "))
    var.trace_add("write", follow)
    button.ticks, button.menu = ticks, menu
    return button


def edit_info(parent, opts, log):
    """Window for what only the user can write: section 1 and 2 of each module and the requirement attributes.
    Saved to OUTPUT_DIR/.llrinfo.json."""
    import tkinter as tk
    from tkinter import messagebox, ttk

    out_dir = opts.output
    try:
        modules, _ = analyze(opts, log)
        info = read_info(out_dir)
    except SystemExit as ex:
        messagebox.showerror("llrgen", str(ex))
        return None
    titles = [m["title"] for m in modules]
    win = tk.Toplevel(parent)
    win.title("Module information")
    win.geometry("860x600")
    win.transient(parent)
    win.columnconfigure(0, weight=1)
    win.rowconfigure(1, weight=1)
    top = ttk.Frame(win, padding=8)
    top.grid(row=0, column=0, sticky="ew")
    ttk.Label(top, text="LLR module:").pack(side="left")
    chosen = tk.StringVar(value=titles[0])
    box = ttk.Combobox(top, textvariable=chosen, values=titles, state="readonly", width=40)
    box.pack(side="left", padx=6)
    book = ttk.Notebook(win)
    book.grid(row=1, column=0, sticky="nsew", padx=8)
    state = {"module": modules[0]}

    def text_box(frame, title, height):
        ttk.Label(frame, text=title).pack(anchor="w")
        t = tk.Text(frame, height=height, wrap="word", undo=True)
        t.pack(fill="both", expand=height > 6, pady=(2, 8))
        return t

    page = ttk.Frame(book, padding=8)
    book.add(page, text="1. Module description")
    description = text_box(page, "Description (the source and header files are added automatically):", 20)

    def documents_page(key, title):
        frame = ttk.Frame(book, padding=8)
        book.add(frame, text=title)
        text = text_box(frame, "Description:", 5)
        cols = DOC_COLUMNS[key]
        table = ttk.Treeview(frame, columns=[k for k, _ in cols], show="headings", height=8, selectmode="browse")
        for k, label in cols:
            table.heading(k, text=label, anchor="w")
            table.column(k, width=320 if k == "title" else 160)
        table.pack(fill="both", expand=True)
        table.tag_configure("llr", foreground="#0550ae")
        if key == "internal":
            ttk.Label(frame, text="Blue: LLR modules that this module refers to (added automatically). "
                                  "Changes apply to all modules.").pack(anchor="w")
        form = ttk.Frame(frame)
        form.pack(fill="x", pady=8)
        fields = {}
        for i, (k, label) in enumerate(cols):
            ttk.Label(form, text=label).grid(row=0, column=i, sticky="w")
            fields[k] = tk.StringVar()
            ttk.Entry(form, textvariable=fields[k]).grid(row=1, column=i, sticky="ew", padx=(0, 6))
            form.columnconfigure(i, weight=2 if k == "title" else 1)

        def values():
            return [fields[k].get().strip() for k, _ in cols]

        def clear():
            for v in fields.values():
                v.set("")

        def add():
            if not all(values()):
                messagebox.showwarning("llrgen", "Fill in all fields of the document.", parent=win)
                return
            table.insert("", "end", values=values())
            clear()

        def update():
            if table.selection() and all(values()):
                table.item(table.selection()[0], values=values())
                clear()
            else:
                messagebox.showinfo("llrgen", "Select a document and fill in all fields.", parent=win)

        def remove():
            for x in table.selection():
                if table.item(x, "tags"):
                    messagebox.showinfo("llrgen", "This LLR module is referred to in the data dictionary, so it "
                                                  "cannot be removed.", parent=win)
                else:
                    table.delete(x)

        def pick(_event):
            if table.selection():
                for (k, _), v in zip(cols, table.item(table.selection()[0], "values")):
                    fields[k].set(v)

        table.bind("<<TreeviewSelect>>", pick)
        row = ttk.Frame(frame)
        row.pack(fill="x")
        for label, cmd in (("Add document", add), ("Update selected", update), ("Remove selected", remove)):
            ttk.Button(row, text=label, command=cmd).pack(side="left", padx=(0, 6))
        return {"text": text, "table": table, "fields": fields, "add": add, "update": update}

    docs = {"internal": documents_page("internal", "2.1 Internal documents"),
            "external": documents_page("external", "2.2 External documents")}

    page = ttk.Frame(book, padding=8)
    book.add(page, text="5. Requirement attributes")
    ttk.Label(page, text="Select one or more requirements (Ctrl/Shift), fill in the attributes, click Apply. "
                         "Empty fields are left unchanged.").pack(anchor="w")
    area = ttk.Frame(page)
    area.pack(fill="both", expand=True, pady=6)
    reqs = ttk.Treeview(area, columns=[k for k, _ in REQ_ATTRS], selectmode="extended")
    reqs.heading("#0", text="Requirement", anchor="w")
    reqs.column("#0", width=300)
    for k, label in REQ_ATTRS:
        reqs.heading(k, text=label.split(" / ")[0], anchor="w")
        reqs.column(k, width=90)
    bar = ttk.Scrollbar(area, orient="vertical", command=reqs.yview)
    reqs.configure(yscrollcommand=bar.set)
    bar.pack(side="right", fill="y")
    reqs.pack(side="left", fill="both", expand=True)
    form = ttk.Frame(page)
    form.pack(fill="x")
    attrs = {}
    for i, (k, label) in enumerate(REQ_ATTRS):
        attrs[k] = tk.StringVar()
        ttk.Label(form, text=label).grid(row=i // 3 * 2, column=i % 3, sticky="w")
        if k == "type":
            w = type_menu(form, attrs[k])
        elif k in REQ_CHOICES:
            w = ttk.Combobox(form, textvariable=attrs[k], values=[""] + REQ_CHOICES[k], state="readonly")
        else:
            w = ttk.Entry(form, textvariable=attrs[k])
        w.grid(row=i // 3 * 2 + 1, column=i % 3, sticky="ew", padx=(0, 6), pady=(0, 4))
        form.columnconfigure(i % 3, weight=1)
    ttk.Label(form, text="Several types can be selected.").grid(row=4, column=0, sticky="w")
    recs = {}

    def show_req(item):
        v = req_values(recs[item])
        for k, _ in REQ_ATTRS:
            reqs.set(item, k, v[k])

    def apply():
        new = {k: v.get().strip() for k, v in attrs.items() if v.get().strip()}
        if not reqs.selection() or not new:
            messagebox.showinfo("llrgen", "Select requirements and fill in at least one attribute.", parent=win)
            return
        for x in reqs.selection():
            r = recs[x]
            r["info"] = dict(r["info"], **new)
            info["requirements"][r["key"]] = r["info"]
            show_req(x)
        for v in attrs.values():
            v.set("")

    def reset():
        for x in reqs.selection():
            recs[x]["info"] = {}
            info["requirements"].pop(recs[x]["key"], None)
            show_req(x)

    row = ttk.Frame(page)
    row.pack(fill="x", pady=(4, 0))
    ttk.Button(row, text="Apply to selected", command=apply).pack(side="left")
    ttk.Button(row, text="Reset selected", command=reset).pack(side="left", padx=6)

    def load(mod):
        state["module"] = mod
        m = info["modules"].get(mod["name"]) or empty_info()
        description.delete("1.0", "end")
        description.insert("1.0", m["description"])
        for key, d in docs.items():
            d["text"].delete("1.0", "end")
            d["text"].insert("1.0", m[key]["text"])
            d["table"].delete(*d["table"].get_children())
            for doc in m[key]["documents"]:
                d["table"].insert("", "end", values=[doc[k] for k, _ in DOC_COLUMNS[key]])
            if key == "internal":
                for other in mod["refs"]:
                    doc = llr_document(info, other)
                    d["table"].insert("", "end", tags=("llr",),
                                      values=[doc[k] or TBD for k, _ in DOC_COLUMNS[key]])
            for v in d["fields"].values():
                v.set("")
        reqs.delete(*reqs.get_children())
        recs.clear()
        for e in mod["entries"]:
            for f in e["funcs"]:
                for r in f["llrs"]:
                    x = reqs.insert("", "end", text=r["id"])
                    recs[x] = r
                    show_req(x)

    def refs_index(table, item):
        rows = [x for x in table.get_children() if table.item(x, "tags")]
        return rows.index(item)

    def store():
        """Takes over the pages of the current module."""
        m = empty_info()
        m["description"] = description.get("1.0", "end").strip()
        for key, d in docs.items():
            m[key]["text"] = d["text"].get("1.0", "end").strip()
            for x in d["table"].get_children():
                doc = dict(zip([k for k, _ in DOC_COLUMNS[key]], [str(v) for v in d["table"].item(x, "values")]))
                tags = d["table"].item(x, "tags")
                if tags:
                    other = state["module"]["refs"][refs_index(d["table"], x)]
                    doc = {k: "" if v == TBD else v for k, v in doc.items()}
                    if doc != llr_document(info, other):
                        info["llr_documents"][other] = doc
                else:
                    m[key]["documents"].append(doc)
        name = state["module"]["name"]
        if m != empty_info() or name in info["modules"]:
            info["modules"][name] = m

    def switch(_event=None):
        store()
        load(modules[titles.index(chosen.get())])

    def save():
        if any(v.get().strip() for d in docs.values() for v in d["fields"].values()) and not any(
                d["table"].selection() for d in docs.values()):
            if not messagebox.askyesno("llrgen", "A document was typed in but not added to its table. Save without it?",
                                       parent=win):
                return
        store()
        try:
            write_info(out_dir, info)
        except OSError as ex:
            messagebox.showerror("llrgen", "Could not save: %s" % ex, parent=win)
            return
        log("Module information saved to %s" % os.path.join(out_dir, INFO_FILE))
        win.destroy()

    box.bind("<<ComboboxSelected>>", switch)
    row = ttk.Frame(win, padding=8)
    row.grid(row=2, column=0, sticky="ew")
    ttk.Button(row, text="Cancel", command=win.destroy).pack(side="right")
    ttk.Button(row, text="Save", command=save).pack(side="right", padx=6)
    load(modules[0])
    win.grab_set()
    return {"win": win, "book": book, "chosen": chosen, "switch": switch, "description": description, "docs": docs,
            "reqs": reqs, "attrs": attrs, "form": form, "apply": apply, "save": save}


def select_files(parent, opts, log):
    """Window with a check mark per file and folder. The result is saved to OUTPUT_DIR/.llrignore."""
    import tkinter as tk
    from tkinter import messagebox, ttk

    out_dir = opts.output
    files = all_files(opts, DEFAULT_EXTS)
    if not files:
        messagebox.showinfo("llrgen", "No C/C++ files found in this folder.")
        return None
    old = read_ignore(out_dir)
    win = tk.Toplevel(parent)
    win.title("Select files - unchecked files get no LLRs")
    win.geometry("640x520")
    win.transient(parent)
    win.columnconfigure(0, weight=1)
    win.rowconfigure(0, weight=1)
    tree = ttk.Treeview(win, show="tree", selectmode="browse")
    bar = ttk.Scrollbar(win, orient="vertical", command=tree.yview)
    tree.configure(yscrollcommand=bar.set)
    tree.grid(row=0, column=0, sticky="nsew", padx=(8, 0), pady=8)
    bar.grid(row=0, column=1, sticky="ns", padx=(0, 8), pady=8)

    label, item_of, folders, below = fill_tree(tree, files)
    checked = {f: not matches(f, old) for f in files}
    count = tk.StringVar()

    def refresh():
        for x, fs in below.items():
            n = sum(checked[f] for f in fs)
            mark = u"\u2611" if n == len(fs) else u"\u2610" if n == 0 else u"\u25a3"
            tree.item(x, text=mark + " " + label[x])
        count.set("%d of %d files selected" % (sum(checked.values()), len(files)))

    def toggle(item):
        if item in below:
            value = not all(checked[f] for f in below[item])
            for f in below[item]:
                checked[f] = value
            refresh()

    def on_click(event):
        if "indicator" not in str(tree.identify_element(event.x, event.y)):
            toggle(tree.identify_row(event.y))

    def set_all(value):
        for f in files:
            checked[f] = value
        refresh()

    def save():
        excluded = [f for f in files if not checked[f]]
        try:
            write_ignore(out_dir, update_patterns(old, files, excluded))
        except OSError as ex:
            messagebox.showerror("llrgen", "Could not save the selection: %s" % ex, parent=win)
            return
        log("%d files selected, %d excluded. Saved to %s" % (
            len(files) - len(excluded), len(excluded), os.path.join(out_dir, IGNORE_FILE)))
        win.destroy()

    tree.bind("<Button-1>", on_click)
    tree.bind("<space>", lambda e: toggle(tree.focus()))
    row = ttk.Frame(win, padding=(8, 0, 8, 8))
    row.grid(row=1, column=0, columnspan=2, sticky="ew")
    ttk.Button(row, text="Select all", command=lambda: set_all(True)).pack(side="left")
    ttk.Button(row, text="Clear all", command=lambda: set_all(False)).pack(side="left", padx=6)
    ttk.Label(row, textvariable=count).pack(side="left", padx=6)
    ttk.Button(row, text="Cancel", command=win.destroy).pack(side="right")
    ttk.Button(row, text="Save", command=save).pack(side="right", padx=6)
    refresh()
    win.grab_set()
    return {"win": win, "tree": tree, "items": item_of, "folders": folders, "toggle": toggle, "save": save}


# ===========================================================================
# 12. Polarion (REST API, Polarion 22 R1 or later)
# ===========================================================================

POLARION_FILE = ".llrpolarion.json"
POLARION_KINDS = ["text", "rich text", "enum", "multi enum", "yes/no"]
# attribute, label, usual kind of the custom field
POLARION_ATTRS = [("llr_id", "Requirement ID", "text"), ("module", "LLR Module", "text"),
                  ("function", "Function Name", "text"), ("type", "Requirement Type", "multi enum"),
                  ("applies", "Applies To", "text"), ("derived", "Is Derived", "enum"),
                  ("rationale", "Rationale / Justification", "text"), ("robustness", "Is Robustness", "enum"),
                  ("trace", "Trace Data", "text"), ("verification", "Verification Method", "enum")]


class PolarionError(Exception):
    def __init__(self, text, status=0):
        Exception.__init__(self, text)
        self.status = status


def read_polarion(out):
    """Settings and the link between requirements and work items. The access token is never stored."""
    conf = {"server": "", "project": "", "type": "", "fields": {}, "items": {}}
    path = os.path.join(out, POLARION_FILE)
    if os.path.isfile(path):
        try:
            data = json.loads(read_text(path))
            conf.update({k: data[k] for k in conf if k in data})
            for k, f in conf["fields"].items():
                if k not in [a for a, _, _ in POLARION_ATTRS] or f["kind"] not in POLARION_KINDS or not f["id"]:
                    raise ValueError("field '%s'" % k)
        except (ValueError, AttributeError, TypeError, KeyError) as ex:
            raise SystemExit("%s is not valid: %s" % (POLARION_FILE, ex))
    return conf


def write_polarion(out, conf):
    os.makedirs(out, exist_ok=True)
    path = os.path.join(out, POLARION_FILE)
    with open(path + ".tmp", "w", encoding="utf-8") as fh:
        fh.write(json.dumps(conf, ensure_ascii=False, indent=2, sort_keys=True) + "\n")
    os.replace(path + ".tmp", path)     # never leaves a half written file: it holds the links


class Polarion(object):
    def __init__(self, conf, token):
        for k, label in (("server", "server address"), ("project", "project ID"), ("type", "work item type ID")):
            if not conf[k]:
                raise PolarionError("The Polarion %s is missing." % label)
        if not token:
            raise PolarionError("The Polarion access token is missing (environment variable POLARION_TOKEN).")
        server = re.sub(r"/polarion(/.*)?$", "", conf["server"].strip().rstrip("/"))
        if not re.match(r"^https?://", server):
            server = "https://" + server
        self.base = server + "/polarion/rest/v1"
        self.project = conf["project"]
        self.token = token

    def call(self, method, path, params=None, body=None):
        url = self.base + "/projects/" + urllib.parse.quote(self.project, safe="") + path
        if params:
            url += "?" + urllib.parse.urlencode(params)
        req = urllib.request.Request(url, method=method, data=None if body is None else json.dumps(body).encode("utf-8"))
        req.add_header("Accept", "application/json")
        if body is not None:
            req.add_header("Content-Type", "application/json")
        # unredirected: the token is not passed on if the server redirects somewhere else
        req.add_unredirected_header("Authorization", "Bearer " + self.token)
        for attempt in range(4):
            try:
                with urllib.request.urlopen(req, timeout=60) as resp:
                    text = resp.read().decode("utf-8")
                return json.loads(text) if text.strip() else {}
            except urllib.error.HTTPError as ex:
                if ex.code == 429 and attempt < 3:      # too many requests
                    time.sleep(2 ** attempt)
                    continue
                raise PolarionError(self.explain(ex), ex.code)
            except (OSError, ValueError) as ex:         # no connection, certificate, not a JSON answer
                raise PolarionError("No usable answer from %s: %s" % (self.base, getattr(ex, "reason", ex)))

    @staticmethod
    def explain(ex):
        try:
            errors = json.loads(ex.read().decode("utf-8"))["errors"]
            detail = "; ".join(str(e.get("detail") or e.get("title")) for e in errors)
        except Exception:   # noqa
            detail = ex.reason
        hint = {401: " (is the access token valid?)", 403: " (no permission)"}.get(ex.code, "")
        return "HTTP %d%s: %s" % (ex.code, hint, detail)

    def get(self, item, fields):
        data = self.call("GET", "/workitems/" + urllib.parse.quote(item, safe=""),
                         {"fields[workitems]": ",".join(fields)})
        return data.get("data", {}).get("attributes", {})

    def find(self, wtype, fields):
        """All work items of the type: [(id, attributes)]"""
        res = []
        page = 1
        while True:
            data = self.call("GET", "/workitems", {"query": "type:" + wtype, "fields[workitems]": ",".join(fields),
                                                   "page[size]": 100, "page[number]": page}).get("data", [])
            res += [(d["id"].split("/")[-1], d.get("attributes", {})) for d in data]
            if len(data) < 100:
                return res
            page += 1

    def create(self, attrs):
        data = self.call("POST", "/workitems", body={"data": [{"type": "workitems", "attributes": attrs}]})
        return data["data"][0]["id"].split("/")[-1]

    def update(self, item, attrs):
        self.call("PATCH", "/workitems/" + urllib.parse.quote(item, safe=""),
                  body={"data": {"type": "workitems", "id": self.project + "/" + item, "attributes": attrs}})


def enum_id(field, value):
    """ID of an enumeration option: from 'values' in the settings, else 'Functional' -> 'functional'."""
    return field.get("values", {}).get(value) or value.replace(" ", "_").lower()


def polarion_attributes(mod, f, r, fields):
    """Attributes of the work item of a requirement. What is still TBD is not sent."""
    v = req_values(r)
    v.update(llr_id=r["id"], module=mod["title"], function=f["name"], applies=applies_to(r))
    lines = [html.escape(x) for x in r_plain(r["text"]).split("\n")]
    lines = [re.sub(r"^ +", lambda m: "&nbsp;" * len(m.group(0)), x) for x in lines]
    text = "<br/>".join(lines)
    if "\n" in r["text"]:
        text = '<span style="font-family: monospace;">%s</span>' % text
    res = {"title": "%s %s" % (r["id"], f["name"]), "description": {"type": "text/html", "value": text}}
    for k, _, _ in POLARION_ATTRS:
        field = fields.get(k)
        if not field or v[k] == TBD:
            continue
        kind = field["kind"]
        parts = [x.strip() for x in v[k].split(",")]
        res[field["id"]] = {"text": lambda: v[k], "rich text": lambda: {"type": "text/html", "value": html.escape(v[k])},
                            "enum": lambda: enum_id(field, v[k]), "multi enum": lambda: [enum_id(field, x) for x in parts],
                            "yes/no": lambda: v[k] == "YES"}[kind]()
    return res


def fingerprint(attrs):
    return hashlib.sha256(json.dumps(attrs, sort_keys=True, ensure_ascii=False).encode("utf-8")).hexdigest()[:16]


def polarion_sync(opts, token, log, send=False, overwrite=False):
    """Creates and updates one work item per requirement. Nothing is ever deleted in Polarion. A work item whose
    fields were edited in Polarion after the last transfer is left alone unless overwrite is set."""
    conf = read_polarion(opts.output)
    server = Polarion(conf, token)
    if server.base.startswith("http:"):
        log("WARNING: the connection is not encrypted (http); the access token can be read in the network.")
    modules, _ = analyze(opts, log)
    links = conf["items"]
    count = {k: 0 for k in ("new", "updated", "unchanged", "conflicts", "errors")}
    seen = set()
    todo = []
    for mod in modules:
        for e in mod["entries"]:
            for f in e["funcs"]:
                for r in f["llrs"]:
                    seen.add(r["key"])
                    todo.append((r, polarion_attributes(mod, f, r, conf["fields"])))
    if any(r["key"] not in links for r, _ in todo):
        # e.g. the settings file was lost: never create a requirement a second time
        id_field = conf["fields"].get("llr_id", {}).get("id")
        linked = set(x["id"] for x in links.values())
        there = {}
        for item, attrs in server.find(conf["type"], ["title"] + ([id_field] if id_field else [])):
            if item not in linked:
                there.setdefault(str(attrs.get(id_field) or "") if id_field else "", item)
                there.setdefault(str(attrs.get("title") or "").split(" ")[0], item)
        there.pop("", None)
        for r, _ in todo:
            if r["key"] not in links and r["id"] in there:
                links[r["key"]] = {"id": there[r["id"]], "sent": "", "server": ""}
    for r, attrs in todo:
        link = links.get(r["key"])
        sent = fingerprint(attrs)
        names = sorted(attrs)
        try:
            if link is None:
                if not send:
                    count["new"] += 1
                    log("%s: would be created" % r["id"])
                    continue
                link = links[r["key"]] = {"id": server.create(dict(attrs, type=conf["type"])), "sent": sent, "server": ""}
                write_polarion(opts.output, conf)
                count["new"] += 1
                log("%s: %s created" % (r["id"], link["id"]))
            elif link["sent"] == sent:
                count["unchanged"] += 1
                continue
            else:
                now = server.get(link["id"], link.get("fields") or names)
                if fingerprint(now) != link["server"] and not overwrite:
                    count["conflicts"] += 1
                    log("%s: SKIPPED, %s %s" % (r["id"], link["id"], "was edited in Polarion" if link["server"]
                                                else "already exists in Polarion, but was not sent from this output folder"))
                    continue
                if send:
                    server.update(link["id"], attrs)
                    link["sent"] = sent
                count["updated"] += 1
                log("%s: %s %s" % (r["id"], link["id"], "updated" if send else "would be updated"))
                if not send:
                    continue
            link["fields"] = names
            link["server"] = fingerprint(server.get(link["id"], names))
            write_polarion(opts.output, conf)
        except PolarionError as ex:
            if ex.status in (0, 401):           # nothing else will work either
                raise
            count["errors"] += 1
            log("%s: ERROR, %s" % (r["id"], ex))
    prefix = "sentences:"
    gone = [x["id"] for k, x in sorted(links.items()) if k not in seen
            and k.startswith(prefix) == (opts.requirements == "sentences")]
    if gone:
        log("No longer in the code (left as they are in Polarion): " + ", ".join(gone))
    log("%s: %s" % ("Sent to Polarion" if send else "Preview, nothing was sent",
                    ", ".join("%d %s" % (count[k], k) for k in ("new", "updated", "unchanged", "conflicts", "errors"))))
    return count


def edit_polarion(parent, opts, log):
    """Window with the Polarion settings, preview and transfer."""
    import tkinter as tk
    from tkinter import messagebox, ttk
    try:
        conf = read_polarion(opts.output)
    except SystemExit as ex:
        messagebox.showerror("llrgen", str(ex))
        return None
    win = tk.Toplevel(parent)
    win.title("Polarion")
    win.transient(parent)
    win.columnconfigure(0, weight=1)
    frm = ttk.Frame(win, padding=10)
    frm.grid(sticky="nsew")
    frm.columnconfigure(1, weight=1)
    fields = {}
    for i, (k, label) in enumerate((("server", "Server address (https://...):"), ("project", "Project ID:"),
                                    ("type", "Work item type ID:"), ("token", "Access token (not saved):"))):
        fields[k] = tk.StringVar(value=conf.get(k, "") if k != "token" else os.environ.get("POLARION_TOKEN", ""))
        ttk.Label(frm, text=label).grid(row=i, column=0, sticky="w", pady=1)
        ttk.Entry(frm, textvariable=fields[k], width=56, show="*" if k == "token" else "").grid(
            row=i, column=1, columnspan=2, sticky="ew", pady=1)
    ttk.Label(frm, text="Title and Description are always sent. Enter the ID of the Polarion custom field for the "
                        "attributes\nto be sent as well; leave the others empty.", justify="left").grid(
        row=5, column=0, columnspan=3, sticky="w", pady=(10, 4))
    custom = {}
    for i, (k, label, kind) in enumerate(POLARION_ATTRS):
        f = conf["fields"].get(k, {})
        custom[k] = (tk.StringVar(value=f.get("id", "")), tk.StringVar(value=f.get("kind", kind)))
        ttk.Label(frm, text=label).grid(row=6 + i, column=0, sticky="w")
        ttk.Entry(frm, textvariable=custom[k][0]).grid(row=6 + i, column=1, sticky="ew", pady=1)
        ttk.Combobox(frm, textvariable=custom[k][1], values=POLARION_KINDS, state="readonly", width=12).grid(
            row=6 + i, column=2, padx=(4, 0))
    overwrite = tk.BooleanVar(value=False)
    ttk.Checkbutton(frm, text="Overwrite work items that were edited in Polarion", variable=overwrite).grid(
        row=20, column=0, columnspan=3, sticky="w", pady=(8, 0))

    def store():
        new = read_polarion(opts.output)
        for k in ("server", "project", "type"):
            new[k] = fields[k].get().strip()
        for k, (fid, kind) in custom.items():
            if fid.get().strip():
                new["fields"][k] = dict(new["fields"].get(k, {}), id=fid.get().strip(), kind=kind.get())
            else:
                new["fields"].pop(k, None)
        write_polarion(opts.output, new)

    def run(send):
        try:
            store()
            if send and not messagebox.askyesno("llrgen", "Create and update work items in the Polarion project '%s'?"
                                                % fields["project"].get().strip(), parent=win):
                return
            log("--- Polarion ---")
            polarion_sync(opts, fields["token"].get().strip(), log, send, overwrite.get())
        except (PolarionError, SystemExit, OSError) as ex:
            log("ERROR: %s" % ex)
            messagebox.showerror("llrgen", str(ex), parent=win)

    def save():
        store()
        log("Polarion settings saved to %s" % os.path.join(opts.output, POLARION_FILE))
        win.destroy()

    row = ttk.Frame(frm)
    row.grid(row=21, column=0, columnspan=3, sticky="ew", pady=(10, 0))
    ttk.Button(row, text="Preview", command=lambda: run(False)).pack(side="left")
    ttk.Button(row, text="Send to Polarion...", command=lambda: run(True)).pack(side="left", padx=6)
    ttk.Button(row, text="Close", command=win.destroy).pack(side="right")
    ttk.Button(row, text="Save", command=save).pack(side="right", padx=6)
    win.grab_set()
    return {"win": win, "fields": fields, "custom": custom, "run": run, "save": save, "overwrite": overwrite}


# ===========================================================================
# 13. Configurations: what was set in the main window, saved under a name
# ===========================================================================

CONFIG_KEYS = ("output", "lang", "requirements", "prefix")
LAST_FILE = "last_used.txt"


def config_dir():
    """Folder 'configurations' next to the script (or the .exe)."""
    program = sys.executable if getattr(sys, "frozen", False) else os.path.abspath(__file__)
    return os.path.join(os.path.dirname(program), "configurations")


def config_path(name):
    return os.path.join(config_dir(), name + ".json")


def list_configs():
    d = config_dir()
    return sorted((f[:-5] for f in os.listdir(d) if f.lower().endswith(".json")), key=str.lower) if os.path.isdir(d) else []


def read_config(path):
    try:
        data = json.loads(read_text(path))
        conf = {k: str(data[k]) for k in CONFIG_KEYS}
        conf["software"] = [(str(n), str(d)) for n, d in data["software"]]
    except (ValueError, KeyError, TypeError, AttributeError) as ex:
        raise SystemExit("%s is not a valid configuration: %s" % (path, ex))
    except OSError as ex:
        raise SystemExit("Could not read the configuration %s: %s" % (path, ex.strerror or ex))
    return conf


def batch_text():
    """Windows batch file that runs the configuration of the same name in the same folder, without the GUI."""
    def quoted(x):
        return x.replace("%", "%%")
    lines = ["@echo off", "rem Runs the llrgen configuration that has the same name as this file, without the GUI.",
             "rem Options can be added, e.g. --polarion preview. Set LLRGEN_NOPAUSE=1 to close without waiting for a key.",
             "chcp 65001 >nul", "set PYTHONIOENCODING=utf-8"]
    if getattr(sys, "frozen", False):
        program = '"%%~dp0..\\%s"' % quoted(os.path.basename(sys.executable))
    else:
        python = re.sub(r"(?i)pythonw(\.exe)?$", r"python\1", sys.executable or "python")
        lines += ['set "LLRGEN_PYTHON=%s"' % quoted(python),
                  'if not exist "%LLRGEN_PYTHON%" set "LLRGEN_PYTHON=python"']
        program = '"%%LLRGEN_PYTHON%%" "%%~dp0..\\%s"' % quoted(os.path.basename(os.path.abspath(__file__)))
    lines += [program + ' --config "%~dpn0.json" %*', 'set "LLRGEN_RESULT=%ERRORLEVEL%"', "echo.",
              'if not "%LLRGEN_RESULT%"=="0" echo llrgen reported a problem, see above.',
              "if not defined LLRGEN_NOPAUSE pause", "exit /b %LLRGEN_RESULT%"]
    return "\r\n".join(lines) + "\r\n"


def write_config(name, conf):
    """Saves the configuration and its batch file -> path of the batch file."""
    os.makedirs(config_dir(), exist_ok=True)
    with open(config_path(name), "w", encoding="utf-8") as fh:
        fh.write(json.dumps(conf, ensure_ascii=False, indent=2, sort_keys=True) + "\n")
    bat = os.path.join(config_dir(), name + ".bat")
    with open(bat, "w", encoding="utf-8", newline="") as fh:
        fh.write(batch_text())
    return bat


def parse_options(argv):
    """Command line -> options. With --config, the configuration gives the values that are not on the command line."""
    ap = build_parser()
    opts = ap.parse_args(argv)
    if opts.config:
        path = opts.config if os.path.isfile(opts.config) else config_path(opts.config)
        if not os.path.isfile(path):
            raise SystemExit("Configuration not found: %s. Available: %s" % (opts.config, ", ".join(list_configs()) or "none"))
        conf = read_config(path)
        for k, allowed in (("lang", ("en", "tr")), ("requirements", ("pseudocode", "sentences"))):
            if conf[k] not in allowed:
                raise SystemExit("%s: '%s' must be one of: %s" % (path, k, ", ".join(allowed)))
        ap.set_defaults(source=["%s=%s" % x for x in conf["software"]], **{k: conf[k] for k in CONFIG_KEYS})
        opts = ap.parse_args(argv)
    return opts


def run_gui():
    import tkinter as tk
    from tkinter import filedialog, messagebox, simpledialog, ttk

    root = tk.Tk()
    root.title("LLR Generator (llrgen %s)" % VERSION)
    out = tk.StringVar()
    lang = tk.StringVar(value="en")
    reqs = tk.StringVar(value="pseudocode")
    prefix = tk.StringVar(value="LLR")
    config = tk.StringVar()
    bar = ttk.Frame(root, padding=(10, 10, 10, 0))
    bar.grid(row=0, column=0, sticky="ew")
    frm = ttk.Frame(root, padding=10)
    frm.grid(row=1, column=0, sticky="nsew")
    root.columnconfigure(0, weight=1)
    root.rowconfigure(1, weight=1)
    frm.columnconfigure(1, weight=1)

    def software():
        return [tuple(str(v) for v in table.item(x, "values")) for x in table.get_children()]

    def add_src():
        d = filedialog.askdirectory(title="Project folder")
        if d:
            add_software(d)

    def add_software(d, name=""):
        base = name or os.path.basename(d.rstrip("/\\")) or d
        name = base
        n = 1
        while name in [x for x, _ in software()]:       # both folders may be called "src"
            n += 1
            name = "%s_%d" % (base, n)
        table.insert("", "end", values=(name, d))
        if not out.get():
            out.set(os.path.join(d, "llr_out"))

    def rename_src():
        if not table.selection():
            messagebox.showinfo("llrgen", "Select a software in the list.")
            return
        x = table.selection()[0]
        old, d = table.item(x, "values")
        new = (simpledialog.askstring("llrgen", "Software name (shown in 'Applies To'):", initialvalue=old) or "").strip()
        if not new or new == str(old):
            return
        if "," in new or "=" in new or "/" in new or "\\" in new or new in [n for n, _ in software()]:
            messagebox.showwarning("llrgen", "The name must be new and must not contain , = / \\")
            return
        table.item(x, values=(new, d))

    def remove_src():
        for x in table.selection():
            table.delete(x)

    def pick_out():
        d = filedialog.askdirectory(title="Output folder")
        if d:
            out.set(d)
            if not software():
                for name, folder in read_software(d):
                    add_software(folder, name)

    ttk.Label(frm, text="Software:").grid(row=0, column=0, sticky="nw")
    table = ttk.Treeview(frm, columns=("name", "folder"), show="headings", height=3, selectmode="browse")
    table.heading("name", text="Name (Applies To)", anchor="w")
    table.heading("folder", text="Project folder", anchor="w")
    table.column("name", width=140, stretch=False)
    table.column("folder", width=380)
    table.grid(row=0, column=1, sticky="ew", padx=4, pady=(0, 4))
    side = ttk.Frame(frm)
    side.grid(row=0, column=2, sticky="n")
    for label, cmd in (("Add...", add_src), ("Rename...", rename_src), ("Remove", remove_src)):
        ttk.Button(side, text=label, command=cmd).pack(fill="x")
    ttk.Label(frm, text="Output folder:").grid(row=1, column=0, sticky="w")
    ttk.Entry(frm, textvariable=out, width=60).grid(row=1, column=1, sticky="ew", padx=4)
    ttk.Button(frm, text="Browse...", command=pick_out).grid(row=1, column=2)
    row = ttk.Frame(frm)
    row.grid(row=2, column=0, columnspan=3, sticky="w", pady=6)
    ttk.Label(row, text="Language:").pack(side="left")
    ttk.Combobox(row, textvariable=lang, values=["en", "tr"], width=4, state="readonly").pack(side="left", padx=(2, 12))
    ttk.Label(row, text="Requirements:").pack(side="left")
    ttk.Combobox(row, textvariable=reqs, values=["pseudocode", "sentences"], width=12, state="readonly").pack(side="left", padx=(2, 12))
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

    def options():
        items = software()
        if not items:
            messagebox.showwarning("llrgen", "Please add a project folder.")
            return None
        opts = build_parser().parse_args(["-o", out.get() or os.path.join(items[0][1], "llr_out"), "--lang", lang.get(),
                                          "--requirements", reqs.get(), "--prefix", prefix.get() or "LLR"])
        try:
            opts.source = ["%s=%s" % x for x in items]
            software_list(opts)
            for _, d in items:
                copy_settings(d, opts.output, log)
            write_software(opts.output, items)
        except (SystemExit, OSError) as ex:
            messagebox.showerror("llrgen", str(ex))
            return None
        return opts

    def run():
        logbox.delete("1.0", "end")
        args = options()
        if not args:
            return
        try:
            generate(args, log)
            log("Done.")
        except BaseException as ex:   # noqa
            log("ERROR: %s" % ex)

    def show(window):
        opts = options()
        if opts:
            window(root, opts, log)

    btns = ttk.Frame(frm)
    btns.grid(row=3, column=0, columnspan=3, sticky="w")
    for label, cmd in (("Select files...", lambda: show(select_files)), ("LLR modules...", lambda: show(edit_modules)),
                       ("Module info...", lambda: show(edit_info)), ("Generate LLRs", run),
                       ("Polarion...", lambda: show(edit_polarion)), ("Open output folder", open_out)):
        ttk.Button(btns, text=label, command=cmd).pack(side="left", padx=(0, 6))

    def remember(name):
        """The configuration that is opened at the next start."""
        try:
            with open(os.path.join(config_dir(), LAST_FILE), "w", encoding="utf-8") as fh:
                fh.write(name)
        except OSError:
            pass        # only a convenience

    def load_config(_event=None):
        name = config.get()
        try:
            conf = read_config(config_path(name))
        except SystemExit as ex:
            messagebox.showerror("llrgen", str(ex))
            return
        table.delete(*table.get_children())
        for x in conf["software"]:
            table.insert("", "end", values=x)
        for k, var in (("output", out), ("lang", lang), ("requirements", reqs), ("prefix", prefix)):
            var.set(conf[k])
        remember(name)
        log("Configuration '%s' loaded." % name)

    def save_config():
        if config.get():
            store_config(config.get())
        else:
            save_config_as()

    def save_config_as():
        name = (simpledialog.askstring("llrgen", "Name of the configuration:", initialvalue=config.get()) or "").strip()
        if not name:
            return
        problem = check_module_name(name, "configuration name")
        if problem:
            messagebox.showwarning("llrgen", problem)
            return
        same = [n for n in list_configs() if n.lower() == name.lower()]     # Windows ignores upper/lower case
        if same and same[0] != config.get() and not messagebox.askyesno("llrgen", "Replace the configuration '%s'?" % same[0]):
            return
        store_config(same[0] if same else name)

    def store_config(name):
        opts = options()
        if not opts:
            return
        out.set(os.path.abspath(opts.output))       # a batch file may be started from any folder
        try:
            bat = write_config(name, {"software": software_list(opts), "output": out.get(), "lang": opts.lang,
                                      "requirements": opts.requirements, "prefix": opts.prefix})
        except OSError as ex:
            messagebox.showerror("llrgen", "Could not save the configuration: %s" % ex)
            return
        names["values"] = list_configs()
        config.set(name)
        remember(name)
        log("Configuration '%s' saved. To run it without this window: %s" % (name, bat))

    def delete_config():
        name = config.get()
        if not name or not messagebox.askyesno("llrgen", "Delete the configuration '%s' and its .bat file?\n"
                                               "The output folder is not touched." % name):
            return
        for path in (config_path(name), os.path.join(config_dir(), name + ".bat")):
            if os.path.isfile(path):
                os.remove(path)
        names["values"] = list_configs()
        config.set("")
        log("Configuration '%s' deleted." % name)

    ttk.Label(bar, text="Configuration:").pack(side="left")
    names = ttk.Combobox(bar, textvariable=config, values=list_configs(), state="readonly", width=36)
    names.pack(side="left", padx=6)
    names.bind("<<ComboboxSelected>>", load_config)
    for label, cmd in (("Save", save_config), ("Save as...", save_config_as), ("Delete", delete_config)):
        ttk.Button(bar, text=label, command=cmd).pack(side="left", padx=(0, 6))
    last = os.path.join(config_dir(), LAST_FILE)
    last = read_text(last).strip() if os.path.isfile(last) else ""
    if last in list_configs():
        config.set(last)
        load_config()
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
    opts = parse_options(argv)
    if opts.list_files:
        show_files(opts, print)
    elif opts.polarion:
        try:
            count = polarion_sync(opts, os.environ.get("POLARION_TOKEN", ""), print, opts.polarion == "send",
                                  opts.polarion_overwrite)
        except PolarionError as ex:
            raise SystemExit("ERROR: %s" % ex)
        if count["errors"] or count["conflicts"]:
            raise SystemExit(1)
    else:
        generate(opts)


if __name__ == "__main__":
    main()
