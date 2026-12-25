"""Control flow graph and value-range analysis of one function."""

from collections import namedtuple

from . import typesys as T

NORETURN = frozenset("exit _Exit quick_exit abort longjmp".split())
ALLOC = frozenset("malloc calloc realloc aligned_alloc fopen freopen tmpfile".split())
BIG = 10 ** 40

# init: 0 never set, 1 set, 2 set on some paths.  lo/hi: integer range or None.
# nz: known to be non-zero.  tgt: (object, elements, lowest, highest offset) or None.
# nul: 0 not null, 1 null, 2 null on some path / unchecked allocation, 3 unknown.
V = namedtuple("V", "init lo hi nz tgt nul")
TOP = V(1, None, None, False, None, 3)


class CNode(object):
    __slots__ = ("id", "kind", "ast", "succ", "pred", "root", "env", "visits", "feasible")

    def __init__(self, id, kind, ast):
        self.id, self.kind, self.ast = id, kind, ast
        self.succ, self.pred = [], []       # [(node, label)], [(node, index)]
        self.root = None
        self.env = None
        self.visits = 0
        self.feasible = False


class Decision(object):
    """A complete controlling expression."""

    def __init__(self, stmt, expr):
        self.stmt, self.expr = stmt, expr
        self.true, self.false = [], []      # [(CNode, label)]


class CFG(object):
    def __init__(self, fn):
        self.fn = fn
        self.nodes, self.decisions, self.labels, self.gotos = [], [], {}, []
        self.loops, self.breaks, self.switches = [], [], []
        self.cur = []
        self.entry = self.add("entry", fn)
        self.exit = CNode(-1, "exit", fn)
        self.stmt(fn.body)
        self.falloff = self.add("falloff", fn)
        self.link(self.cur, self.exit)
        for node, name in self.gotos:
            if name in self.labels:
                self.link([(node, None)], self.labels[name])
        self.exit.id = len(self.nodes)
        self.nodes.append(self.exit)

    def add(self, kind, ast):
        n = CNode(len(self.nodes), kind, ast)
        self.nodes.append(n)
        self.link(self.cur, n)
        self.cur = [(n, None)]
        return n

    @staticmethod
    def link(edges, to):
        for n, label in edges:
            to.pred.append((n, len(n.succ)))
            n.succ.append((to, label))

    def cond(self, e, d):
        if e.kind == "Binary" and e.op in ("&&", "||"):
            t1, f1 = self.cond(e.l, d)
            self.cur = t1 if e.op == "&&" else f1
            t2, f2 = self.cond(e.r, d)
            return (t2, f1 + f2) if e.op == "&&" else (t1 + t2, f2)
        if e.kind == "Unary" and e.op == "!":
            t, f = self.cond(e.e, d)
            return f, t
        n = self.add("cond", e)
        n.root = d
        self.cur = []
        return [(n, True)], [(n, False)]

    def decide(self, s, e):
        d = Decision(s, e)
        self.decisions.append(d)
        t, f = self.cond(e, d)
        d.true, d.false = t, f
        return t, f

    def stmt(self, s):
        if s is None:
            return
        getattr(self, "s_" + s.kind, self.s_other)(s)

    def s_other(self, s):
        self.add("stmt", s)

    def s_Null(self, s):
        self.add("stmt", s)

    def s_Compound(self, s):
        for x in s.items:
            self.stmt(x)

    def s_Decl(self, s):
        for v in s.decls:
            self.add("var", v)

    def s_ExprStmt(self, s):
        self.add("stmt", s)
        for c in s.e.walk():
            if c.kind == "Call" and c.fn.kind == "Id" and (
                    c.fn.name in NORETURN or (c.fn.sym is not None and c.fn.sym.noreturn)):
                self.cur = []

    def s_If(self, s):
        t, f = self.decide(s, s.c)
        self.cur = t
        self.stmt(s.t)
        end = self.cur
        self.cur = f
        self.stmt(s.f)
        self.cur = end + self.cur

    def loop(self, body, cont):
        self.loops.append(cont)
        self.breaks.append([])
        self.stmt(body)
        self.loops.pop()
        return self.breaks.pop()

    def s_While(self, s):
        self.rotated(s, None)

    def s_Do(self, s):
        head = self.add("join", None)
        cont = CNode(0, "join", None)
        br = self.loop(s.body, cont)
        cont.id = len(self.nodes)
        self.nodes.append(cont)
        self.link(self.cur, cont)
        self.cur = [(cont, None)]
        t, f = self.decide(s, s.c)
        self.link(t, head)
        self.cur = f + br

    def s_For(self, s):
        if s.init is not None:
            if s.init.kind == "Decl":
                self.stmt(s.init)
            else:
                self.add("expr", s.init)
        self.rotated(s, s.step)

    def rotated(self, s, step):
        """if (c) { do { body; step; } while (c); } -- the first test of the
        condition is kept apart so that loops that always run once are seen."""
        d = None
        f = []
        if s.c is not None:
            self.cur, f = self.decide(s, s.c)
            d = self.decisions[-1]
        head = self.add("join", None)
        cont = CNode(0, "join", None)
        br = self.loop(s.body, cont)
        cont.id = len(self.nodes)
        self.nodes.append(cont)
        self.link(self.cur, cont)
        self.cur = [(cont, None)]
        if step is not None:
            self.add("expr", step)
        if d is not None:
            t2, f2 = self.cond(s.c, d)
            d.true, d.false = d.true + t2, d.false + f2
            self.cur, f = t2, f + f2
        self.link(self.cur, head)
        self.cur = f + br

    def s_Switch(self, s):
        n = self.add("switch", s)
        self.switches.append(n)
        self.breaks.append([])
        self.cur = []
        self.stmt(s.body)
        self.switches.pop()
        if s.default is None:
            self.cur = self.cur + [(n, "none")]
        self.cur = self.cur + self.breaks.pop()

    def s_Case(self, s):
        if self.switches:
            self.cur = self.cur + [(self.switches[-1], s)]
        self.add("join", None)
        self.stmt(s.body)

    s_Default = s_Case

    def s_Label(self, s):
        self.labels[s.name] = self.add("join", None)
        self.stmt(s.body)

    def s_Goto(self, s):
        n = self.add("stmt", s)
        self.gotos.append((n, s.name))
        self.cur = []

    def s_Break(self, s):
        self.add("stmt", s)
        if self.breaks:
            self.breaks[-1] += self.cur
        self.cur = []

    def s_Continue(self, s):
        self.add("stmt", s)
        if self.loops:
            self.link(self.cur, self.loops[-1])
        self.cur = []

    def s_Return(self, s):
        self.add("stmt", s)
        self.link(self.cur, self.exit)
        self.cur = []

    def order(self):
        """Reverse post-order from the entry."""
        seen, out = set(), []
        stack = [(self.entry, iter(self.entry.succ))]
        seen.add(self.entry.id)
        while stack:
            n, it = stack[-1]
            for s, _ in it:
                if s.id not in seen:
                    seen.add(s.id)
                    stack.append((s, iter(s.succ)))
                    break
            else:
                out.append(n)
                stack.pop()
        return out[::-1]


def join(a, b):
    if a is None:
        return b
    if b is None or a is b:
        return a
    out = {}
    for k, x in a.items():
        y = b.get(k)
        if y is None:
            if x.init != 1 and not isinstance(k, tuple):
                out[k] = TOP._replace(init=2)
            continue
        out[k] = x if x is y or x == y else joinv(x, y)
    for k, y in b.items():
        if k not in a and y.init != 1 and not isinstance(k, tuple):
            out[k] = TOP._replace(init=2)
    return out


def joinv(x, y):
    init = x.init if x.init == y.init else 2
    if x.init == 0:
        return y._replace(init=init)
    if y.init == 0:
        return x._replace(init=init)
    lo = None if x.lo is None or y.lo is None else min(x.lo, y.lo)
    hi = None if x.hi is None or y.hi is None else max(x.hi, y.hi)
    if lo is None or hi is None:
        lo = hi = None
    tgt = x.tgt
    if x.tgt != y.tgt:
        if x.tgt and y.tgt and x.tgt[:2] == y.tgt[:2]:
            tgt = x.tgt[:2] + (min(x.tgt[2], y.tgt[2]), max(x.tgt[3], y.tgt[3]))
        else:
            tgt = None
    nul = x.nul if x.nul == y.nul else (3 if 3 in (x.nul, y.nul) else 2)
    return V(init, lo, hi, (x.nz or lo_pos(x)) and (y.nz or lo_pos(y)), tgt, nul)


def lo_pos(v):
    return v.lo is not None and (v.lo > 0 or v.hi < 0)


class Flow(object):
    """Runs the analysis; results are ``events`` and node.feasible."""

    def __init__(self, fn, pf):
        self.fn, self.pf = fn, pf
        self.cfg = CFG(fn)
        self.events = []
        self.chk = False
        consts = {0, 1, -1}
        for n in fn.walk():
            if isinstance(n.cv, int):
                consts |= {n.cv, n.cv - 1, n.cv + 1}
        self.thr = sorted(consts)
        self.run()

    # -- fixpoint --------------------------------------------------------------
    def run(self):
        order = self.cfg.order()
        rank = {n.id: i for i, n in enumerate(order)}
        edge = {}
        self.cfg.entry.env = {}
        self.edge = edge
        work = {0}
        guard = 0
        while work and guard < 60 * len(order) + 200:
            guard += 1
            i = min(work)
            work.discard(i)
            n = order[i]
            env = self.incoming(n)
            if env is None:
                continue
            if n.visits and n.kind == "join":
                env = join(n.env, env)
                if n.visits > 3:
                    env = self.widen(n.env, env)
            if n.visits and env == n.env:
                continue
            n.visits += 1
            n.env = env
            for j, out in enumerate(self.transfer(n, env)):
                if out is None and (n.id, j) not in edge:
                    continue
                edge[(n.id, j)] = out if out is not None else edge[(n.id, j)]
                work.add(rank[n.succ[j][0].id])
        if work:                                    # no fixpoint: claim nothing
            for n in order:
                n.feasible = True
            for d in self.cfg.decisions:
                d.true = d.false = None
            return
        for _ in range(2):                          # narrowing
            for n in order:
                env = self.incoming(n)
                n.env = env
                outs = self.transfer(n, env) if env is not None else [None] * len(n.succ)
                for j, out in enumerate(outs):
                    edge[(n.id, j)] = out
        self.chk = True
        for n in order:
            n.feasible = n.env is not None
            if n.feasible:
                self.transfer(n, n.env)
        self.chk = False

    def incoming(self, n):
        if n is self.cfg.entry:
            return {}
        env = None
        for p, j in n.pred:
            e = self.edge.get((p.id, j))
            if e is not None:
                env = join(env, e)
        return env

    def widen(self, old, new):
        out = dict(new)
        for k, v in new.items():
            o = old.get(k)
            if o is None or o == v:
                continue
            if v.lo is not None and o.lo is not None:
                lo, hi = v.lo, v.hi
                if lo < o.lo:
                    lo = max([t for t in self.thr if t <= lo] or [-BIG])
                if hi > o.hi:
                    hi = min([t for t in self.thr if t >= hi] or [BIG])
                out[k] = v = v._replace(lo=lo, hi=hi) if abs(lo) < BIG and abs(hi) < BIG else \
                    v._replace(lo=None, hi=None)
            if v.tgt and o.tgt and v.tgt != o.tgt:
                out[k] = v._replace(tgt=None)
        return out

    # -- transfer --------------------------------------------------------------
    def transfer(self, n, env):
        env = dict(env)
        a = n.ast
        if n.kind == "cond":
            v = self.ev(a, env)
            t, f = self.refine(a, True, env, v), self.refine(a, False, env, v)
            return [t if label else f for _, label in n.succ]
        if n.kind == "switch":
            v = self.ev(a.c, env)
            outs = []
            for _, label in n.succ:
                if label == "none" or label.kind == "Default":
                    outs.append(env)
                    continue
                c, e = label.e.cv, dict(env)
                if isinstance(c, int) and v.lo is not None and label.e2 is None and not (
                        v.lo <= c <= v.hi):
                    outs.append(None)
                    continue
                k = self.key(a.c)
                if k is not None and isinstance(c, int) and label.e2 is None:
                    e[k] = V(1, c, c, c != 0, None, 3)
                outs.append(e)
            return outs
        if n.kind == "var":
            s = a.sym
            for d in a.dims or ():
                self.ev(d, env)
            if a.init is not None:
                v = self.ev(a.init, env)
                if s.linkage == "none" and s.storage != "static":
                    self.store(s, s.type, v, env)
            elif s.linkage == "none" and s.storage != "static" and s.kind == "var":
                env[s] = V(0, None, None, False, None, 3)
        elif n.kind in ("stmt", "expr"):
            e = a if n.kind == "expr" else a.__dict__.get("e")
            if e is not None:
                v = self.ev(e, env)
                if a.kind == "Return" and self.chk:
                    self.events.append(("return", a, v))
        return [env] * len(n.succ)

    # -- helpers ---------------------------------------------------------------
    def rng(self, t):
        if t.is_int:
            return self.pf.range(t.k)
        return None, None

    def top(self, t):
        lo, hi = self.rng(t)
        return V(1, lo, hi, False, None, 3)

    def fit(self, t, lo, hi, nz=False):
        a, b = self.rng(t)
        if a is None or lo is None or hi is None or lo < a or hi > b:
            return V(1, a, b, False, None, 3)
        return V(1, lo, hi, nz, None, 3)

    def key(self, n):
        """Environment key of a trackable lvalue, or None."""
        if "volatile" in n.type.q:
            return None
        if n.kind == "Id" and n.sym is not None and n.sym.kind in ("var", "param"):
            return n.sym
        if n.kind == "Member" and n.field is not None:
            b = self.key(n.e)
            if b is None:
                return None
            root, path = b if isinstance(b, tuple) else (b, "")
            return root, path + ("->" if n.arrow else ".") + n.name
        return None

    @staticmethod
    def local(s):
        return s.linkage == "none" and s.storage != "static"

    def kill_mem(self, env):
        """Something unknown was written."""
        for k in list(env):
            if isinstance(k, tuple):
                if k[0].addr or not self.local(k[0]) or "->" in k[1]:
                    del env[k]
            elif not self.local(k):
                del env[k]
            elif k.addr:
                env[k] = self.top(k.type)._replace(init=env[k].init)

    def store(self, k, t, v, env):
        if v.lo is not None and t.is_int:
            v = self.fit(t, v.lo, v.hi, v.nz)
        elif t.is_int:
            v = self.top(t)
        elif t.k != "ptr":
            v = TOP
        root = k[0] if isinstance(k, tuple) else k
        if isinstance(k, tuple):
            if "->" in k[1] or root.addr or not self.local(root):
                for o in [o for o in env if isinstance(o, tuple) and o[1].split(".")[-1].split(">")[-1]
                          == k[1].split(".")[-1].split(">")[-1]]:
                    del env[o]
            if self.local(root) and "->" not in k[1] and env.get(root, TOP).init != 1:
                env[root] = TOP
        else:
            for o in [o for o in env if isinstance(o, tuple) and o[0] is k]:
                del env[o]
        if root.addr and not isinstance(k, tuple) and self.local(root):
            v = self.top(t) if t.k != "ptr" else TOP
        env[k] = v._replace(init=1)

    def emit(self, *ev):
        if self.chk:
            self.events.append(ev)

    # -- expression evaluation ---------------------------------------------------
    def ev(self, n, env):
        if n.cv is not None and n.kind not in ("Assign", "IncDec", "Call"):
            for d in n.__dict__.get("dims") or ():
                self.ev(d, env)
            if isinstance(n.cv, int):
                nul = 1 if n.cv == 0 else 0
                return V(1, n.cv, n.cv, n.cv != 0, None, nul)
            return TOP
        m = getattr(self, "e_" + n.kind, None)
        if m is None:
            for c in n.children():
                if c.kind not in ("Compound",):
                    self.ev(c, env)
            return self.top(n.type) if n.type else TOP
        return m(n, env)

    def e_SizeofE(self, n, env):
        return self.top(n.type)

    def e_Str(self, n, env):
        return V(1, None, None, True, (n, n.type.n, 0, 0), 0)

    def e_InitList(self, n, env):
        for v in n.vals:
            self.ev(v, env)
        return TOP

    def e_CompoundLit(self, n, env):
        self.ev(n.init, env)
        if n.type.k == "array":
            return V(1, None, None, True, (n, n.type.n, 0, 0), 0)
        return TOP

    def e_StmtExpr(self, n, env):
        self.kill_mem(env)
        return self.top(n.type)

    def e_Id(self, n, env):
        s = n.sym
        if s is None:
            return TOP
        if s.kind == "func":
            return V(1, None, None, True, None, 0)
        if n.type.k == "array":
            cnt = n.type.n if isinstance(n.type.n, int) else None
            return V(1, None, None, True, (s, cnt, 0, 0), 0)
        v = env.get(s)
        if v is None or "volatile" in n.type.q:
            if v is not None and v.init != 1:
                self.emit("uninit", n, s, v.init == 0)
                env[s] = self.top(n.type)
            return self.top(n.type)
        if v.init != 1:
            self.emit("uninit", n, s, v.init == 0)
            env[s] = self.top(n.type)       # report once per path
            return env[s]
        return v

    def base_read(self, n, env):
        """Reading a part of n: was the enclosing local object ever set?"""
        while (n.kind == "Member" and not n.arrow) or (n.kind == "Index" and n.l.type.k == "array"):
            n = n.e if n.kind == "Member" else n.l
        if n.kind == "Id" and n.sym is not None:
            v = env.get(n.sym)
            if v is not None and v.init != 1 and n.type.k in ("array", "struct", "union"):
                self.emit("uninit", n, n.sym, v.init == 0)
                env[n.sym] = TOP

    def place(self, n, env):
        """Evaluate the operands of an lvalue without reading the object itself."""
        if n.kind == "Id":
            return None
        if n.kind == "Member":
            if n.arrow:
                p = self.ev(n.e, env)
                self.emit("deref", n, n.e, p, 0, 0)
            else:
                self.place(n.e, env)
        elif n.kind == "Index":
            b = self.ev(n.l, env)
            i = self.ev(n.r, env)
            if not n.l.type.k == "array" and n.r.type.k == "array":
                b, i = i, b
            self.emit("index", n, n.l, b, i)
        elif n.kind == "Unary" and n.op == "*":
            p = self.ev(n.e, env)
            self.emit("deref", n, n.e, p, 0, 0)
        else:
            self.ev(n, env)
        return None

    def e_Member(self, n, env):
        self.place(n, env)
        k = self.key(n)
        if not n.arrow:
            self.base_read(n, env)
        if n.type.k == "array":
            cnt = n.type.n if isinstance(n.type.n, int) and n.type.n > 1 else None  # [1]: "struct hack"
            return V(1, None, None, True, (("m", k or id(n)), cnt, 0, 0) if cnt else None, 0)
        if k is not None and k in env:
            return env[k]
        if n.field is not None and n.field.bits and n.type.is_int and n.type.k != "bool":
            b = n.field.bits
            return self.fit(n.type, *((-(1 << (b - 1)), (1 << (b - 1)) - 1)
                                      if self.pf.signed(n.type.k) else (0, (1 << b) - 1)))
        return self.top(n.type)

    def e_Index(self, n, env):
        self.place(n, env)
        if n.type.k == "array":
            cnt = n.type.n if isinstance(n.type.n, int) else None
            return V(1, None, None, True, (("i", id(n)), cnt, 0, 0) if cnt else None, 0)
        self.base_read(n, env)
        return self.top(n.type)

    def e_Unary(self, n, env):
        if n.op == "*":
            self.place(n, env)
            if n.e.kind == "Unary" and n.e.op == "&":
                return self.ev(n.e.e, env)
            return self.top(n.type)
        if n.op == "&":
            e = n.e
            self.place(e, env)
            b = e
            while (b.kind == "Member" and not b.arrow) or (b.kind == "Index" and b.l.type.k == "array"):
                b = b.e if b.kind == "Member" else b.l
            if b.kind == "Id" and b.sym is not None and b.sym in env and env[b.sym].init != 1:
                env[b.sym] = self.top(b.type)
            if e.kind == "Id" and e.sym is not None and e.sym.kind != "func":
                return V(1, None, None, True, (e.sym, 1, 0, 0), 0)
            if e.kind == "Index" and e.l.type.k == "array":
                v = self.ev(e.l, env)
                i = self.ev(e.r, env)
                if v.tgt and i.lo is not None:
                    return V(1, None, None, True, (v.tgt[0], v.tgt[1], i.lo, i.hi), 0)
            return V(1, None, None, True, None, 0)
        v = self.ev(n.e, env)
        if n.op == "!":
            z = self.truth(v)
            return V(1, 0, 1, False, None, 3) if z is None else self.fit(T.INT, int(not z), int(not z))
        if v.lo is None or not n.type.is_int:
            return self.top(n.type)
        c = self.fit(n.type, v.lo, v.hi, v.nz)
        if n.op == "-":
            return self.fit(n.type, -c.hi, -c.lo, c.nz)
        if n.op == "~":
            if self.pf.signed(n.type.k):
                return self.fit(n.type, ~c.hi, ~c.lo)
            m = self.rng(n.type)[1]
            return self.fit(n.type, m - c.hi, m - c.lo)
        return c

    @staticmethod
    def truth(v):
        if v.nz or lo_pos(v) or v.nul == 0 and v.lo is None:
            return True
        if v.lo == 0 and v.hi == 0 or v.nul == 1 and v.lo is None:
            return False
        return None

    def write(self, l, v, env):
        k = self.key(l)
        if l.kind == "Id" and l.sym is not None:
            self.store(l.sym, l.type, v if k is not None else self.top(l.type), env)
            return
        b = l
        while (b.kind == "Member" and not b.arrow) or (b.kind == "Index" and b.l.type.k == "array"):
            b = b.e if b.kind == "Member" else b.l
        direct = b.kind == "Id"
        if direct and b.sym is not None:
            if env.get(b.sym, TOP).init != 1:
                env[b.sym] = TOP
        if k is not None:
            self.store(k, l.type, v, env)
        elif direct:
            for o in [o for o in env if isinstance(o, tuple) and o[0] is b.sym]:
                del env[o]
        else:
            self.kill_mem(env)

    def e_Assign(self, n, env):
        if n.op == "=":
            self.place(n.l, env)
            v = self.ev(n.r, env)
            self.emit("store", n, n.l, v)
        else:
            a = self.ev(n.l, env)
            b = self.ev(n.r, env)
            v = self.arith(n, n.op[:-1], n.l, n.r, a, b, T.usual(n.l.type, n.r.type, self.pf)
                           if n.l.type.is_arith and n.r.type.is_arith and n.op not in ("<<=", ">>=")
                           else T.promote(n.l.type, self.pf))
        self.write(n.l, v, env)
        if n.l.type.is_int and v.lo is not None:
            return self.fit(n.l.type, v.lo, v.hi, v.nz)
        return v if n.l.type.k == "ptr" else self.top(n.type)

    def e_IncDec(self, n, env):
        v = self.ev(n.e, env)
        d = 1 if n.op == "++" else -1
        if n.type.k == "ptr":
            w = self.move(v, d, d)
            self.emit("ptradd", n, w)
        elif v.lo is not None:
            w = self.fit(n.type, v.lo + d, v.hi + d)
            if w.lo is not None and self.rng(n.type) == (w.lo, w.hi) and not self.pf.signed(n.type.k):
                w = self.top(n.type)
        else:
            w = self.top(n.type)
        self.write(n.e, w, env)
        return w if n.prefix else v

    @staticmethod
    def move(p, lo, hi):
        if p.tgt is None or lo is None:
            return p._replace(tgt=None)
        o, c, a, b = p.tgt
        return p._replace(tgt=(o, c, a + lo, b + hi))

    def e_Cast(self, n, env):
        v = self.ev(n.e, env)
        if n.type.k == "ptr":
            if n.e.type.k in ("ptr", "array"):
                same = n.e.type.to.k == n.type.to.k or n.type.to.k == "void"
                keep = v.tgt if same or (v.tgt and v.tgt[1] is None) else None
                return v._replace(tgt=keep)
            return TOP._replace(nul=v.nul if v.nul == 1 else 3)
        if n.type.is_int:
            if v.lo is None:
                return self.top(n.type)
            if n.type.k == "bool":
                z = self.truth(v)
                return V(1, 0, 1, False, None, 3) if z is None else V(1, int(z), int(z), z, None, 3)
            return self.fit(n.type, v.lo, v.hi, v.nz)
        return TOP

    def e_Cond(self, n, env):
        v = self.ev(n.c, env)
        t, f = self.refine(n.c, True, env, v), self.refine(n.c, False, env, v)
        self.emit("ternary", n, t is not None, f is not None)
        a = self.ev(n.a, t) if t is not None else None
        b = self.ev(n.b, f) if f is not None else None
        j = join(t, f)
        env.clear()
        env.update(j or {})
        if a is None or b is None:
            r = a or b or TOP
        else:
            r = joinv(a, b)
        if n.type.is_int:
            return self.fit(n.type, r.lo, r.hi, r.nz) if r.lo is not None else self.top(n.type)
        return r

    def e_Binary(self, n, env):
        op = n.op
        if op == ",":
            self.ev(n.l, env)
            return self.ev(n.r, env)
        if op in ("&&", "||"):
            v = self.ev(n.l, env)
            go = self.refine(n.l, op == "&&", env, v)
            skip = self.refine(n.l, op != "&&", env, v)
            w = self.ev(n.r, go) if go is not None else None
            j = join(go, skip)
            env.clear()
            env.update(j or {})
            x, y = self.truth(v), self.truth(w) if w is not None else None
            if op == "&&":
                r = False if x is False or (go is not None and y is False) else (
                    True if x and y else None)
            else:
                r = True if x or (go is not None and y) else (
                    False if x is False and y is False else None)
            return V(1, 0, 1, False, None, 3) if r is None else V(1, int(r), int(r), r, None, 3)
        a, b = self.ev(n.l, env), self.ev(n.r, env)
        if op in ("==", "!=", "<", ">", "<=", ">="):
            r = self.compare(n, op, a, b)
            return V(1, 0, 1, False, None, 3) if r is None else V(1, int(r), int(r), r, None, 3)
        return self.arith(n, op, n.l, n.r, a, b, n.type)

    def common(self, n, a, b):
        """Ranges of both operands after the usual conversions, None when values change."""
        lt, rt = n.l.type, n.r.type
        if not (lt.is_int and rt.is_int) or a.lo is None or b.lo is None:
            return None
        lo, hi = self.rng(T.usual(lt, rt, self.pf))
        if a.lo < lo or b.lo < lo or a.hi > hi or b.hi > hi:
            return None
        return a.lo, a.hi, b.lo, b.hi

    def compare(self, n, op, a, b):
        if n.l.type.k in ("ptr", "array") or n.r.type.k in ("ptr", "array"):
            if op not in ("==", "!="):
                self.emit("ptrrel", n, a, b)
                return None
            x, y = a.nul, b.nul
            if {x, y} == {0, 1}:
                return op == "!="
            if x == y == 1:
                return op == "=="
            return None
        c = self.common(n, a, b)
        if c is None:
            return None
        al, ah, bl, bh = c
        if op in ("==", "!="):
            r = None
            if al == ah == bl == bh:
                r = True
            elif ah < bl or bh < al:
                r = False
            elif (a.nz and bl == bh == 0) or (b.nz and al == ah == 0):
                r = False
            return r if r is None or op == "==" else not r
        if op in (">", ">="):
            al, ah, bl, bh = bl, bh, al, ah
            op = "<" if op == ">" else "<="
        if op == "<":
            return True if ah < bl else (False if al >= bh else None)
        return True if ah <= bl else (False if al > bh else None)

    def arith(self, n, op, l, r, a, b, t):
        lp, rp = l.type.k in ("ptr", "array"), r.type.k in ("ptr", "array")
        if lp or rp:
            if lp and rp:
                self.emit("ptrsub", n, a, b)
                return self.top(n.type)
            p, i = (a, b) if lp else (b, a)
            if op == "-":
                i = i._replace(lo=-i.hi, hi=-i.lo) if i.lo is not None else i
            v = self.move(p, i.lo, i.hi)._replace(nz=False)
            self.emit("ptradd", n, v)
            return v._replace(nul=p.nul)
        if op in ("/", "%") and t.is_int:
            self.emit("div", n, r, b)
        if op in ("<<", ">>"):
            self.emit("shift", n, l, r, b)
        if not t.is_int or a.lo is None or b.lo is None:
            return self.top(t)
        if op in ("<<", ">>"):
            a = self.fit(t, a.lo, a.hi)
            if a.lo < 0 or b.lo < 0 or b.hi > 63:
                return self.top(t)
            if op == "<<":
                return self.fit(t, a.lo << b.lo, a.hi << b.hi)
            return self.fit(t, a.lo >> b.hi, a.hi >> b.lo)
        a, b = self.fit(t, a.lo, a.hi, a.nz), self.fit(t, b.lo, b.hi, b.nz)
        if op == "+":
            v = self.fit(t, a.lo + b.lo, a.hi + b.hi)
        elif op == "-":
            v = self.fit(t, a.lo - b.hi, a.hi - b.lo)
        elif op == "*":
            c = [a.lo * b.lo, a.lo * b.hi, a.hi * b.lo, a.hi * b.hi]
            v = self.fit(t, min(c), max(c))
        elif op == "/":
            if b.lo <= 0:
                if a.lo >= 0 and b.lo == 0 and b.hi > 0:
                    return self.fit(t, 0, a.hi)
                return self.top(t)
            c = [quot(x, y) for x in (a.lo, a.hi) for y in (b.lo, b.hi)]
            v = self.fit(t, min(c + ([0] if a.lo < 0 < a.hi else [])), max(c))
        elif op == "%":
            m = max(abs(b.lo), abs(b.hi)) - 1
            if m < 0:
                return self.top(t)
            v = self.fit(t, 0 if a.lo >= 0 else -min(m, -a.lo), min(m, max(a.hi, 0)))
        elif a.lo >= 0 and b.lo >= 0:
            if op == "&":
                v = self.fit(t, 0, min(a.hi, b.hi))
            else:
                bits = max(a.hi, b.hi).bit_length()
                v = self.fit(t, max(a.lo, b.lo) if op == "|" else 0, (1 << bits) - 1)
        elif op == "&" and (a.lo >= 0 or b.lo >= 0):
            v = self.fit(t, 0, a.hi if a.lo >= 0 else b.hi)
        else:
            v = self.top(t)
        if self.chk and self.pf.signed(t.k):
            rg = self.rng(t)
            if a.lo == a.hi and b.lo == b.hi and op in ("+", "-", "*"):
                x = {"+": a.lo + b.lo, "-": a.lo - b.lo, "*": a.lo * b.lo}[op]
                if not rg[0] <= x <= rg[1]:
                    self.emit("overflow", n)
        return v

    def e_Call(self, n, env):
        name = None
        if n.fn.kind == "Id" and n.fn.sym is not None and n.fn.sym.kind == "func":
            name = n.fn.name
        elif not (n.fn.kind == "Id" and n.fn.sym is None):
            self.ev(n.fn, env)
        vals = []
        if name and name.startswith("__mc_va_") and n.args and n.args[0].kind == "Id":
            env[n.args[0].sym] = TOP
        for a in n.args:
            vals.append(self.ev(a, env))
            b = a
            while b.kind == "Cast":
                b = b.e
            while b.kind in ("Member", "Index") and b.type.k == "array":
                b = b.e if b.kind == "Member" else b.l
            if b.kind == "Id" and b.sym in env and env[b.sym].init != 1 and b.type.k in (
                    "array", "va_list"):
                env[b.sym] = TOP
        self.emit("call", n, name, vals)
        self.kill_mem(env)
        if name in ALLOC and n.fn.sym.tok.file.system:
            return V(1, None, None, False, None, 2)
        return self.top(n.type)

    def e_VaArg(self, n, env):
        self.ev(n.e, env)
        return self.top(n.type)

    # -- branch refinement -------------------------------------------------------
    def refine(self, e, truth, env, v=None):
        """Environment after e evaluated to ``truth``; None when impossible."""
        if v is not None:
            t = self.truth(v)
            if t is not None and t != truth:
                return None
        env = dict(env)
        if e.kind == "Unary" and e.op == "!":
            return self.refine(e.e, not truth, env)
        if e.kind == "Binary" and e.op in ("&&", "||"):
            if truth == (e.op == "&&"):
                x = self.refine(e.l, truth, env)
                return None if x is None else self.refine(e.r, truth, x)
            return env
        if e.kind == "Binary" and e.op in ("==", "!=", "<", ">", "<=", ">="):
            op = e.op
            if not truth:
                op = {"==": "!=", "!=": "==", "<": ">=", ">=": "<", ">": "<=", "<=": ">"}[op]
            for a, b, o in ((e.l, e.r, op), (e.r, e.l, {"<": ">", ">": "<", "<=": ">=",
                                                        ">=": "<="}.get(op, op))):
                if not self.narrow(a, o, b, e, env):
                    return None
            return env
        t = self.target(e)
        if t is not None:
            k = self.key(t)
            cur = env.get(k) or self.top(t.type)
            if t.type.k == "ptr":
                env[k] = cur._replace(nul=0 if truth else 1, nz=truth, init=1)
            elif t.type.is_int:
                if truth:
                    lo, hi = cur.lo, cur.hi
                    if lo == 0 and hi is not None:
                        lo = 1
                    env[k] = cur._replace(lo=lo, hi=hi, nz=True, init=1)
                else:
                    env[k] = cur._replace(lo=0, hi=0, nz=False, init=1)
        return env

    def target(self, e):
        if e.kind == "Assign" and e.op == "=":
            e = e.l
        elif e.kind == "Cast" and e.type.is_int and e.e.type.is_int:
            a, b = self.rng(e.type), self.rng(e.e.type)
            if a[0] <= b[0] and a[1] >= b[1]:
                e = e.e
        return e if e.type is not None and self.key(e) is not None else None

    def narrow(self, a, op, b, whole, env):
        t = self.target(a)
        if t is None:
            return True
        k = self.key(t)
        cur = env.get(k) or self.top(t.type)
        saved, self.chk = self.chk, False
        o = self.ev(b, dict(env))
        self.chk = saved
        if t.type.k == "ptr":
            if op in ("==", "!=") and (o.nul == 1):
                env[k] = cur._replace(nul=1 if op == "==" else 0, nz=op == "!=", init=1)
            return True
        if cur.lo is None or o.lo is None:
            return True
        lt, rt = whole.l.type, whole.r.type
        if not (lt.is_int and rt.is_int):
            return True
        lo, hi = self.rng(T.usual(lt, rt, self.pf))
        if cur.lo < lo or o.lo < lo or cur.hi > hi or o.hi > hi:
            return True
        l, h, nz = cur.lo, cur.hi, cur.nz
        if op == "<":
            h = min(h, o.hi - 1)
        elif op == "<=":
            h = min(h, o.hi)
        elif op == ">":
            l = max(l, o.lo + 1)
        elif op == ">=":
            l = max(l, o.lo)
        elif op == "==":
            l, h = max(l, o.lo), min(h, o.hi)
        elif o.lo == o.hi:
            if o.lo == 0:
                nz = True
            if l == o.lo:
                l += 1
            if h == o.lo:
                h -= 1
        if l > h:
            return False
        env[k] = cur._replace(lo=l, hi=h, nz=nz, init=1)
        return True


def quot(a, b):
    q = abs(a) // abs(b)
    return q if (a < 0) == (b < 0) else -q


def dataflow(cfg, transfer, init=None, edge=None):
    """Forward may-analysis on feasible paths.

    State: dict name -> frozenset of facts, joined by union. ``transfer(node,
    state, emit)`` returns the new state; emit is False until the fixpoint.
    ``edge(node, label, state)`` may refine the state along a labelled edge.
    """
    states = {cfg.entry.id: dict(init or {})}
    work, guard = [cfg.entry], 0
    while work and guard < 200 * len(cfg.nodes) + 200:
        guard += 1
        n = work.pop(0)
        out = transfer(n, dict(states[n.id]), False)
        for s, label in n.succ:
            if not s.feasible and s.kind != "exit":
                continue
            o = edge(n, label, dict(out)) if edge else out
            if o is None:
                continue
            old = states.get(s.id)
            new = dict(old or {})
            for k, v in o.items():
                new[k] = new.get(k, frozenset()) | v
            if old is None or new != old:
                states[s.id] = new
                if s not in work:
                    work.append(s)
    for n in cfg.nodes:
        if n.id in states:
            transfer(n, dict(states[n.id]), True)
    return states
