"""Phases 1-3 of translation: trigraphs, line splices, comments, pp-tokens."""

import bisect
import re

KEYWORDS = frozenset("""auto break case char const continue default do double else enum extern
float for goto if inline int long register restrict return short signed sizeof static struct
switch typedef union unsigned void volatile while _Bool _Complex _Imaginary""".split())

TRIGRAPHS = {"=": "#", "(": "[", "/": "\\", ")": "]", "'": "^", "<": "{",
             "!": "|", ">": "}", "-": "~"}
DIGRAPHS = {"<:": "[", ":>": "]", "<%": "{", "%>": "}", "%:": "#", "%:%:": "##"}

TOKEN_RE = re.compile(r"""
  (?P<ws>[ \t\f\v\r]+)
 |(?P<nl>\n)
 |(?P<lc>//[^\n]*)
 |(?P<bc>/\*.*?(?:\*/|\Z))
 |(?P<str>(?:u8|[LuU])?"(?:\\.|[^"\\\n])*")
 |(?P<chr>[LuU]?'(?:\\.|[^'\\\n])*')
 |(?P<id>(?:[^\W\d]|\$|\\u[0-9a-fA-F]{4}|\\U[0-9a-fA-F]{8})(?:\w|\$|\\u[0-9a-fA-F]{4}|\\U[0-9a-fA-F]{8})*)
 |(?P<num>\.?[0-9](?:[eEpP][+-]|[\w.])*)
 |(?P<op>%:%:|\.\.\.|<<=|>>=|->|\+\+|--|<<|>>|<=|>=|==|!=|&&|\|\||\*=|/=|%=|\+=|-=|&=|\^=|\|=
        |\#\#|<:|:>|<%|%>|%:|[\[\](){}.&*+\-~!/%<>^|?:;=,\#])
 |(?P<bad>.)
""", re.X | re.S)
HEADER_RE = re.compile(r'<[^>\n]*>|"[^"\n]*"')


class Tok(object):
    """A preprocessing token.

    ``mac`` is the chain of macros (outermost first) the token was produced by;
    ``arg`` is true when the token was spelled at the call site as an argument.
    """
    __slots__ = ("k", "s", "file", "line", "col", "sp", "hide", "mac", "arg")

    def __init__(self, k, s, file, line, col, sp=False, hide=None, mac=(), arg=False):
        self.k = k          # id num chr str op hdr bad eof pragma
        self.s = s
        self.file = file
        self.line = line
        self.col = col
        self.sp = sp        # preceded by white space
        self.hide = hide
        self.mac = mac
        self.arg = arg

    def __repr__(self):
        return "<%s %r %s:%d>" % (self.k, self.s, self.file and self.file.rel, self.line)

    def from_macro(self, *names):
        return any(m.name in names for m in self.mac)


class Comment(object):
    __slots__ = ("text", "line", "end", "col", "block", "alone")

    def __init__(self, text, line, end, col, block, alone):
        self.text, self.line, self.end = text, line, end
        self.col, self.block, self.alone = col, block, alone


class SourceFile(object):
    """A file split into logical lines of tokens. Reusable by several TUs."""

    def __init__(self, path, rel, text, system=False, reported=True):
        self.path, self.rel, self.system = path, rel, system
        self.reported = reported and not system
        text = text.replace("\r\n", "\n").replace("\r", "\n")
        if text.startswith("\ufeff"):
            text = text[1:]
        self.src_lines = text.split("\n")
        self.raw = text
        self.trigraphs = []         # (line, col, text)
        self.spliced_comments = []  # (line, col)
        self.comments = []
        self.errors = []            # (line, col, kind)
        self.lines = []             # [(is_directive, [Tok])]
        self._clean(text)
        self._scan()

    # -- phases 1 and 2 ----------------------------------------------------
    def _clean(self, text):
        starts = [0]
        for m in re.finditer("\n", text):
            starts.append(m.end())
        self._starts = starts
        if "??" not in text and "\\\n" not in text and not re.search(r"\\[ \t]+\n", text):
            self.text, self._map = text, None
            return
        out, omap, pos, size = [], [], 0, 0     # size == length of the joined output
        self._splice_at = set()
        for m in re.finditer(r"\?\?[=(/)'<!>\-]|\\[ \t]*\n", text):
            if m.start() < pos:
                continue
            omap.append((size, pos))
            out.append(text[pos:m.start()])
            size += m.start() - pos
            pos = m.end()
            if m.group().startswith("??"):
                line, col = self._orig(m.start())
                self.trigraphs.append((line, col, m.group()))
                ch = TRIGRAPHS[m.group()[2]]
                if ch == "\\" and text[pos:pos + 1] == "\n":
                    self._splice_at.add(size)
                    pos += 1
                else:
                    omap.append((size, m.start()))
                    out.append(ch)
                    size += 1
            else:
                self._splice_at.add(size)
        omap.append((size, pos))
        out.append(text[pos:])
        self.text = "".join(out)
        self._map = omap
        self._keys = [a for a, _ in omap]

    def _orig(self, off):
        i = bisect.bisect_right(self._starts, off) - 1
        return i + 1, off - self._starts[i] + 1

    def pos(self, off):
        if self._map is not None:
            i = bisect.bisect_right(self._keys, off) - 1
            base, orig = self._map[i]
            off = orig + (off - base)
        return self._orig(off)

    # -- phase 3 -----------------------------------------------------------
    def _scan(self):
        text, n, i = self.text, len(self.text), 0
        cur, sp = [], False
        match = TOKEN_RE.match
        while i < n:
            if len(cur) == 2 and cur[0].s == "#" and cur[1].s in ("include", "include_next"):
                m = re.compile(r"[ \t]*").match(text, i)
                h = HEADER_RE.match(text, m.end())
                if h:
                    ln, col = self.pos(h.start())
                    cur.append(Tok("hdr", h.group(), self, ln, col, True))
                    i = h.end()
                    continue
            m = match(text, i)
            kind, s = m.lastgroup, m.group()
            j = m.end()
            if kind == "ws":
                sp = True
            elif kind == "nl":
                if cur:
                    self.lines.append((cur[0].s == "#" and cur[0].k == "op", cur))
                cur, sp = [], False
            elif kind in ("lc", "bc"):
                ln, col = self.pos(i)
                end = self.pos(max(i, j - 1))[0]
                self.comments.append(Comment(s, ln, end, col, kind == "bc", not cur))
                if kind == "bc" and (len(s) < 4 or not s.endswith("*/")):
                    self.errors.append((ln, col, "comment"))
                if kind == "lc" and self._map is not None:
                    if any(i < a <= j for a in self._splice_at):
                        self.spliced_comments.append((ln, col))
                sp = True
            else:
                ln, col = self.pos(i)
                if kind == "op":
                    s = DIGRAPHS.get(s, s)
                elif kind == "bad":
                    self.errors.append((ln, col, "char"))
                cur.append(Tok(kind, s, self, ln, col, sp))
                sp = False
            i = j
        if cur:
            self.lines.append((cur[0].s == "#" and cur[0].k == "op", cur))


ESC_RE = re.compile(r"\\(?:([0-7]{1,3})|x([0-9a-fA-F]+)|u([0-9a-fA-F]{4})|U([0-9a-fA-F]{8})|(.))", re.S)
SIMPLE = {"n": 10, "t": 9, "r": 13, "a": 7, "b": 8, "f": 12, "v": 11, "\\": 92,
          "'": 39, '"': 34, "?": 63, "e": 27}


def decode(body):
    """Decode the inside of a literal to a list of character codes."""
    out, i = [], 0
    while i < len(body):
        if body[i] == "\\":
            m = ESC_RE.match(body, i)
            if m is None:
                break
            if m.group(1):
                out.append(int(m.group(1), 8))
            elif m.group(2):
                out.append(int(m.group(2), 16))
            elif m.group(3) or m.group(4):
                out.extend(chr(min(int(m.group(3) or m.group(4), 16), 0x10FFFF))
                           .encode("utf-8", "replace"))
            else:
                out.append(SIMPLE.get(m.group(5), ord(m.group(5)[0])))
            i = m.end()
        else:
            out.extend(body[i].encode("utf-8", "replace"))
            i += 1
    return out


INT_RE = re.compile(r"(0[xX][0-9a-fA-F]+|0[bB][01]+|0[0-7]*|[1-9][0-9]*)([uUlL]*)$")
FLT_RE = re.compile(r"((?:[0-9]+\.?[0-9]*|\.[0-9]+)(?:[eE][+-]?[0-9]+)?"
                    r"|0[xX](?:[0-9a-fA-F]+\.?[0-9a-fA-F]*|\.[0-9a-fA-F]+)[pP][+-]?[0-9]+)([fFlL]?)$")
SUFFIXES = {"", "u", "l", "ul", "lu", "ll", "ull", "llu"}


def parse_int(s):
    """Return (value, base, suffix-as-written) or None."""
    m = INT_RE.match(s)
    if not m or m.group(2).lower() not in SUFFIXES or "lL" in m.group(2) or "Ll" in m.group(2):
        return None
    d = m.group(1)
    if d[:2] in ("0x", "0X"):
        return int(d, 16), 16, m.group(2)
    if d[:2] in ("0b", "0B"):
        return int(d[2:], 2), 2, m.group(2)
    if d[0] == "0" and len(d) > 1:
        return int(d, 8), 8, m.group(2)
    return int(d), 10, m.group(2)


def parse_float(s):
    m = FLT_RE.match(s)
    if not m:
        return None
    d = m.group(1)
    try:
        return (float.fromhex(d) if d[:2] in ("0x", "0X") else float(d)), m.group(2).lower()
    except OverflowError:
        return float("inf"), m.group(2).lower()
