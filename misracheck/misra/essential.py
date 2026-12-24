"""The essential type model (MISRA C:2012 section 8.10 / appendix D).

An essential type is a tuple (category, bits, tag) where category is one of
'bool' 'char' 'enum' 'signed' 'unsigned' 'float'; None means "not arithmetic".
"""

from . import typesys as T

NAMES = {"bool": "Boolean", "char": "character", "enum": "enum", "signed": "signed",
         "unsigned": "unsigned", "float": "floating"}
BOOL = ("bool", 8, None)
COMPOSITE = frozenset("* / % + - & | ^ << >>".split())
COMPARE = frozenset("== != < > <= >=".split())
USUAL = frozenset("* / % + - & | ^ == != < > <= >=".split())


def describe(e):
    if e is None:
        return "?"
    cat, bits, tag = e
    if cat == "enum":
        return "enum<%s>" % tag.label
    if cat in ("bool", "char"):
        return NAMES[cat]
    return "%s<%d>" % (cat, bits)


class Essential(object):
    def __init__(self, pf, cfg):
        self.pf = pf
        self.bool_types = set(cfg.bool_types)
        self.bool_macros = set(cfg.bool_macros)

    def of_type(self, t):
        for a in self._aliases(t):
            if a in self.bool_types:
                return BOOL
        k = t.k
        if k == "bool":
            return BOOL
        if k == "char":
            return ("char", 8, None)
        if k == "enum":
            tag = t.tag
            if not tag.name and not tag.typedefs and not getattr(tag, "has_object", False):
                return ("signed", 32, None)
            return ("enum", 32, tag)
        if k in T.INT_RANK:
            return ("signed" if self.pf.signed(k) else "unsigned", 8 * self.pf.size[k], None)
        if k in T.FLOATS:
            return ("float", 8 * self.pf.size[k], None)
        return None

    @staticmethod
    def _aliases(t):
        a = t.alias
        while a is not None:
            yield a.name
            a = a.type.alias

    @staticmethod
    def lowest(v, signed=None):
        """Essential type of the lowest rank able to hold constant v (STLR / UTLR)."""
        if signed:
            for b in (8, 16, 32):
                if -(1 << (b - 1)) <= v < (1 << (b - 1)):
                    return ("signed", b, None)
            return ("signed", 64, None)
        for b in (8, 16, 32):
            if 0 <= v < (1 << b):
                return ("unsigned", b, None)
        return ("unsigned", 64, None)

    def constant(self, n):
        """n is an integer constant expression whose type is int or unsigned int."""
        if n.type.k in ("int", "uint"):
            return self.lowest(n.cv, n.type.k == "int")
        return self.of_type(n.type)

    def of(self, n):
        if n.et is None:
            n.et = (self._of(n),)
        return n.et[0]

    def _of(self, n):
        k = n.kind
        if k == "Num":
            if any(m.name in self.bool_macros for m in n.tok.mac):
                return BOOL
            return self.of_type(n.type) if n.type.is_float else self.constant(n)
        if k == "Char":
            return ("char", 8, None)
        if k == "Id":
            if n.sym is not None and n.sym.kind == "enumconst":
                e = self.of_type(n.type)
                return e if e[0] == "enum" else self.lowest(n.cv, True)
            return self.of_type(n.type)
        if k == "Member" and n.field is not None and n.field.bits:
            e = self.of_type(n.type)
            if e and e[0] in ("signed", "unsigned"):
                b = next(x for x in (8, 16, 32, 64) if n.field.bits <= x)
                return (e[0], b, None)
            return e
        if k == "Unary":
            if n.op == "!":
                return BOOL
            if n.op in ("+", "-", "~"):
                a = self.of(n.e)
                if a is None:
                    return None
                if n.op == "~":
                    if a[0] == "unsigned":
                        return self.constant(n) if n.ice else a
                    return self.of_type(n.type)
                if a[0] == "float" or a[0] == "signed" or (n.op == "+" and a[0] == "unsigned"):
                    return self.constant(n) if n.ice and a[0] != "float" else a
                return self.of_type(n.type)
            return self.of_type(n.type)
        if k == "Binary":
            if n.op in COMPARE or n.op in ("&&", "||"):
                return BOOL
            if n.op == ",":
                return self.of(n.r)
            return self.combine(n.op, self.of(n.l), self.of(n.r), n)
        if k == "Cond":
            a, b = self.of(n.a), self.of(n.b)
            if a is None or b is None:
                return self.of_type(n.type)
            if a == b:
                return a
            if a[0] == b[0] and a[0] in ("signed", "unsigned", "float"):
                return a if a[1] >= b[1] else b
            return self.of_type(n.type)
        return self.of_type(n.type)

    def combine(self, op, a, b, n):
        """Essential type of ``a op b``; n supplies the standard type and constness."""
        if a is None or b is None:
            return self.of_type(n.type)
        const = n.ice and n.cv is not None
        if op in ("<<", ">>"):
            if a[0] == "unsigned":
                return self.constant(n) if const else a
            return self.of_type(n.type)
        if a[0] == b[0] and a[0] in ("signed", "unsigned"):
            if const:
                return self.constant(n)
            return a if a[1] >= b[1] else b
        if a[0] == b[0] == "float":
            return a if a[1] >= b[1] else b
        if op == "+" and "char" in (a[0], b[0]) and {a[0], b[0]} & {"signed", "unsigned"}:
            return ("char", 8, None)
        if op == "-" and a[0] == "char" and b[0] in ("signed", "unsigned"):
            return ("char", 8, None)
        return self.of_type(n.type)

    def composite(self, n):
        """Composite expression (8.10.3): non-constant result of a composite operator."""
        if n.ice or (n.cv is not None and n.type.is_float):
            return False
        if n.kind == "Binary":
            return n.op in COMPOSITE and n.type.is_arith
        if n.kind == "Cond":
            return self.composite(n.a) or self.composite(n.b)
        return False
