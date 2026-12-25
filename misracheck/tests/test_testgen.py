"""Unit test generation: classes of inputs, expected values and the generated programs."""

import os
import re
import shutil
import subprocess
import sys
import tempfile
import time
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))

from misra.config import Config                                 # noqa: E402
from misra.cc import find_compiler  # noqa: E402
from misra.testwrite import TestSuite            # noqa: E402

CC = find_compiler()
GNU = CC is not None and not CC.msvc

# name -> source; every predicted undefined input is given with its line
DEFINED = r'''
#include <ctype.h>
#include <stdbool.h>
#include <stddef.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
typedef enum { R_OK, R_ERR_NULL, R_ERR_RANGE } res_t;
typedef enum { M_OFF, M_ON, M_AUTO } mode_t2;
typedef struct { uint8_t id; mode_t2 mode; int16_t v[4]; unsigned int fl : 3; signed int sf : 5; } dev_t2;
typedef union { uint32_t w; uint8_t b[4]; } word_t;
struct node { int val; struct node *next; };
extern bool io_read(uint8_t ch, uint16_t *out);
extern uint32_t ext_value;
static uint32_t count;
static int table[2][3] = {{1, 2, 3}, {4, 5, 6}};

int32_t wrap8(uint8_t a, uint8_t b) { uint8_t c = (uint8_t)(a + b); return c; }
int32_t divide(int32_t a, int32_t b) { if ((b == 0) || (b == -1)) { return 0; } return ((a / b) % 7) * 1000; }
uint32_t shifts(uint32_t a, uint8_t n) { return (n < 32U) ? ((a << n) ^ (a >> n) ^ ~a) : 0U; }
int64_t mul64(int32_t a, uint32_t b) { return (int64_t)a * (int64_t)b; }
int mixed(int a, unsigned int b) { return (a < b) ? 1 : 0; }
res_t average(const int16_t *d, size_t n, int16_t *out)
{
    int32_t s = 0;
    size_t i;
    if ((d == NULL) || (out == NULL)) { return R_ERR_NULL; }
    if ((n == 0U) || (n > 16U)) { return R_ERR_RANGE; }
    for (i = 0; i < n; i++) { s += d[i]; }
    *out = (int16_t)(s / (int32_t)n);
    return R_OK;
}
res_t set_mode(dev_t2 *p, mode_t2 m)
{
    if (p == NULL) { return R_ERR_NULL; }
    switch (m)
    {
        case M_OFF: p->fl = 0U; break;
        case M_ON: p->fl = 5U; p->sf = -9; p->mode = m; break;
        case M_AUTO: p->v[1] = -7; break;
        default: return R_ERR_RANGE;
    }
    count++;
    return R_OK;
}
float volts(uint8_t ch) { uint16_t raw = 0U; if (!io_read(ch, &raw)) { return -1.0F; } return ((float)raw * 3.3F) / 4095.0F; }
int sequence(void) { static int n; n++; if (n > 3) { n = 0; } return n; }
int sum_list(const struct node *n) { int s = 0; while (n != NULL) { s ^= n->val; n = n->next; } return s; }
int cell(uint8_t r, uint8_t c) { return ((r < 2U) && (c < 3U)) ? table[r][c] : -1; }
uint8_t low_byte(uint32_t x) { word_t u; u.w = x; return u.b[0]; }
int skip(int n) { int i; int s = 0; for (i = 0; i < 10; i++) { if (i == n) { continue; } if (i > 7) { break; } s += i; } return s; }
int jump(int n) { int k = 0; again: k++; if ((k < n) && (k < 5)) { goto again; } return k; }
int fall(int n) { int r = 0; switch (n) { case 1: r++; case 2: r += 10; break; default: r = -1; break; case 7: r = 7; } return r; }
void text(char *out, size_t n, int v) { if (out != NULL) { (void)snprintf(out, n, "[%05d|%-4x|%s]", v, 10U, "ok"); } }
int digits(const char *s) { int n = 0; if (s != NULL) { while (*s != '\0') { if (isdigit((unsigned char)*s) != 0) { n++; } s++; } } return n; }
long number(const char *s) { return (s != NULL) ? strtol(s, NULL, 0) : 0L; }
int order(const char *a, const char *b) { return ((a != NULL) && (b != NULL)) ? strcmp(a, b) : 0; }
uint32_t globals(void) { ext_value += 2U; return ext_value * count; }
int call(int (*f)(int x), int v) { return (f != NULL) ? (f(v) / 2) : -1; }
dev_t2 make(uint8_t id) { dev_t2 d = {0}; d.id = id; d.v[3] = -1; return d; }
double half(double x) { return x / 2.0; }
bool same(const uint8_t *a, const uint8_t *b) { return (a != NULL) && (b != NULL) && (memcmp(a, b, 4U) == 0); }
'''

UNDEFINED = r'''
#include <ctype.h>
#include <stddef.h>
#include <stdint.h>
#include <stdlib.h>
#include <string.h>
int deref(const int *p) { return *p; }                          /* null */
int divide(int a, int b) { return a / b; }                      /* div0 overflow */
int add(int a, int b) { return a + b; }                         /* overflow */
int negate(int a) { return -a; }                                /* overflow */
int absolute(int a) { return abs(a); }                          /* overflow */
uint32_t shift(uint32_t a, uint32_t n) { return a << n; }       /* shift */
int sshift(int a) { return a << 4; }                            /* shift overflow */
int pick(uint32_t i) { static const int t[4] = {1, 2, 3, 4}; return t[i]; } /* bounds */
int fill(uint8_t n) { uint8_t b[8]; uint8_t i; for (i = 0; i <= n; i++) { b[i] = i; } return b[0]; } /* bounds */
size_t length(const char *s) { return strlen(s); }              /* null-lib */
int maybe(int a) { int r; if (a > 5) { r = 1; } return r; }     /* uninit */
int whole(double d) { return (int)d; }                          /* float-int */
int stale(int a) { int *p = malloc(sizeof(int)); int r = 0; if (p != NULL) { *p = a; free(p); r = (a == 3) ? *p : a; } return r; } /* dangling */
int callit(int (*f)(void)) { return f(); }                      /* null-call */
int noret(int a) { if (a > 0) { return 1; } }                   /* no-return */
void small(char *d) { char b[4]; if (d != NULL) { strcpy(b, d); d[0] = b[0]; } } /* bounds */
int upper(int c) { return toupper(c); }                         /* ctype */
'''


def suite(text, folder, **kw):
    src = os.path.join(folder, "src")
    os.makedirs(src, exist_ok=True)
    with open(os.path.join(src, "unit.c"), "w") as f:
        f.write(text)
    s = TestSuite([src], Config(lang="en", **kw)).generate()
    s.write(os.path.join(folder, "out"))
    return s


class Defined(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.TemporaryDirectory()
        cls.s = suite(DEFINED, cls.tmp.name)
        if CC:
            cls.s.run(CC)
        cls.data = cls.s.data()
        cls.f = {x["name"]: x for x in cls.data["files"][0]["functions"]}

    @classmethod
    def tearDownClass(cls):
        for _ in range(50):             # Windows keeps the folder of a program busy for a moment after its end
            try:
                shutil.rmtree(cls.tmp.name)
                break
            except OSError:
                time.sleep(0.1)
        cls.tmp.cleanup()

    def groups(self, name):
        return {t["group"] for t in self.f[name]["tests"]}

    def test_every_function_has_tests(self):
        self.assertIsNone(self.data["files"][0]["skipped"])
        self.assertEqual([(n, x["skipped"]) for n, x in self.f.items() if not x["tests"]], [])

    @unittest.skipUnless(CC, "needs a C compiler")
    def test_compiled_program_agrees_with_every_expected_value(self):
        run = self.data["files"][0]["run"]
        self.assertTrue(run["compiled"], run["output"])
        self.assertEqual(run["failed"], 0, run["output"])

    def test_nothing_undefined_is_claimed_for_guarded_code(self):
        for n in ("wrap8", "divide", "shifts", "average", "set_mode", "cell", "sum_list", "same", "jump", "digits"):
            self.assertEqual(self.f[n]["undefined"], [], n)

    def test_branches_are_covered(self):
        for n in ("average", "set_mode", "volts", "sequence", "cell", "fall", "jump"):
            self.assertEqual(self.f[n]["branches"]["missed"], [], n)

    def test_error_and_valid_inputs_are_told_apart(self):
        t = self.f["average"]["tests"]
        for x in t:
            ok = "return == R_OK" in x["checks"]
            self.assertEqual(x["group"], "valid" if ok else "error", x)
        self.assertEqual(self.groups("average"), {"valid", "error"})
        bad = [x for x in self.f["set_mode"]["tests"] if "m = (mode_t2)3" in x["inputs"]]
        self.assertTrue(bad)
        self.assertEqual({x["group"] for x in bad}, {"error"})
        self.assertEqual({x["group"] for x in self.f["volts"]["tests"] if "return == -1.0F" in x["checks"]}, {"error"})

    def test_ignored_invalid_input_is_reported_as_silent(self):
        self.assertIn("silent", {x["group"] for x in self.f["digits"]["tests"] if "s = NULL" in x["inputs"]})
        self.assertNotIn("error", self.groups("digits"))


class Undefined(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.TemporaryDirectory()
        cls.s = suite(UNDEFINED, cls.tmp.name)
        cls.cases = {x.name: x.undefined for x in cls.s.files[0].functions}

    @classmethod
    def tearDownClass(cls):
        for _ in range(50):             # Windows keeps the folder of a program busy for a moment after its end
            try:
                shutil.rmtree(cls.tmp.name)
                break
            except OSError:
                time.sleep(0.1)
        cls.tmp.cleanup()

    def test_every_kind_is_found_where_it_is(self):
        want = {}
        for ln in UNDEFINED.split("\n"):
            m = re.match(r"\w+ (\w+)\(.*/\* ([\w \-]+) \*/$", ln)
            if m:
                want[m.group(1)] = set(m.group(2).split())
        self.assertEqual({n: {c.why.kind for c in v} for n, v in self.cases.items()}, want)

    @unittest.skipUnless(CC, "needs a C compiler")
    def test_the_other_inputs_run(self):
        self.s.run(CC)
        run = self.s.data()["files"][0]["run"]
        self.assertTrue(run["compiled"], run["output"])
        self.assertEqual(run["failed"], 0, run["output"])

    @unittest.skipUnless(GNU and sys.platform.startswith("linux"), "needs the sanitizers of gcc")
    def test_sanitizers_confirm_the_predictions(self):
        """Predicted undefined inputs are caught by ASan/UBSan, all others run clean."""
        out, exe = self.s.folder, os.path.join(self.tmp.name, "san")
        p = subprocess.run(CC.argv + ["-std=c99", "-w", "-g", "-DMCT_RUN_UNDEFINED",
                            "-fsanitize=address,undefined,float-cast-overflow", "-fno-sanitize-recover=all",
                            "-o", exe, "test_unit.c", "-lm"], cwd=out, stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
        if p.returncode != 0:
            self.skipTest("sanitizers are not installed")
        env = dict(os.environ, ASAN_OPTIONS="detect_leaks=0")

        def caught(*a):
            q = subprocess.run([exe] + list(a), env=env, stdout=subprocess.PIPE, stderr=subprocess.PIPE, timeout=60)
            return b"runtime error" in q.stderr or b"Sanitizer" in q.stderr
        self.assertFalse(caught())
        blind = {"uninit", "no-return", "ctype"}         # not looked for by these sanitizers
        for name, cases in self.cases.items():
            for c in cases:
                if c.why.kind not in blind:
                    self.assertTrue(caught(c.id), "%s %s: %s" % (name, c.title, c.why.en))


class Refused(unittest.TestCase):
    def test_what_cannot_be_modelled_is_skipped_with_a_reason(self):
        with tempfile.TemporaryDirectory() as d:
            s = suite("#include <stdint.h>\n#include <stdio.h>\n"
                      "uint32_t reg(void) { return *(volatile uint32_t *)0x40000000U; }\n"
                      "void loop(void) { for (;;) { } }\n"
                      "int file(void) { FILE *f = fopen(\"x\", \"r\"); return f != NULL; }\n"
                      "int main(void) { return 0; }\n", d)
            x = {f["name"]: f for f in s.data()["files"][0]["functions"]}
            for n in ("reg", "loop", "file", "main"):
                self.assertTrue(x[n]["skipped"], n)
                self.assertEqual(x[n]["tests"], [], n)
            s = suite("#include \"missing.h\"\nint f(void) { return 0; }\n", d)
            self.assertIn("missing.h", s.data()["files"][0]["skipped"])


if __name__ == "__main__":
    unittest.main()
