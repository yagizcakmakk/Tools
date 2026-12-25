"""Engine, configuration, deviations, reports, command line, GUI server and the example project."""

import contextlib
import csv
import io
import json
import os
import re
import shutil
import sys
import tempfile
import threading
import time
import unittest
from unittest import mock
import urllib.error
import urllib.request
from http.server import ThreadingHTTPServer

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, ROOT)

from misra import cc, cli, gui, report                              # noqa: E402
from misra.catalog import RULES, SelectionError, select         # noqa: E402
from misra.config import Config                                 # noqa: E402
from misra.engine import Project                                # noqa: E402
from misra.cc import find_compiler, host_platform  # noqa: E402
from misra.testwrite import TestSuite     # noqa: E402

EXAMPLE = os.path.join(ROOT, "examples", "pompa_kontrol")
RESULTS = os.path.join(ROOT, "examples", "pompa_kontrol_sonuc")


class Files(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.dir = os.path.realpath(self.tmp.name)

    def put(self, name, text):
        p = os.path.join(self.dir, name)
        os.makedirs(os.path.dirname(p), exist_ok=True)
        with open(p, "w", encoding="utf-8") as f:
            f.write(text)
        return p

    def check(self, **kw):
        return Project([self.dir], Config(**kw)).run()

    def found(self, **kw):
        return [(f.rule, f.line) for f in self.check(**kw).findings]


class Selection(unittest.TestCase):
    def test_numbers(self):
        self.assertEqual(len(RULES), 175)
        self.assertEqual(sum(r[0] == "D" for r in RULES), 17)
        self.assertEqual(select(""), set(RULES))

    def test_forms(self):
        self.assertEqual(select("15.6"), {"15.6"})
        self.assertEqual(select("Rule 15.6, Dir 4.6"), {"15.6", "D4.6"})
        self.assertEqual(select("dir-4.6"), {"D4.6"})
        self.assertEqual(select("16"), {"16.%d" % i for i in range(1, 8)})
        self.assertEqual(select("13.5-14.2"), {"13.5", "13.6", "14.1", "14.2"})
        self.assertEqual({RULES[r].category for r in select("mandatory")}, {"mandatory"})
        self.assertEqual(select("16", "16.1,16.2"), {"16.%d" % i for i in range(3, 8)})
        for bad in ("99", "15.99", "foo", "dir 9"):
            self.assertRaises(SelectionError, select, bad)


class Engine(Files):
    CODE = "int f(int a);\nint f(int a)\n{\n    if (a > 0) return 1;\n    return 0;\n}\n"

    def test_only_selected_rules_are_reported(self):
        self.put("a.c", self.CODE)
        self.assertEqual(self.found(rules="15.5,15.6"), [("15.5", 4), ("15.6", 4)])
        self.assertEqual(self.found(rules="15.6"), [("15.6", 4)])
        self.assertNotIn("15.6", {r for r, _ in self.found(exclude_rules="15.6")})
        self.assertEqual(self.found(rules="16"), [])

    def test_deviation_needs_a_reason_and_covers_its_line_only(self):
        self.put("a.c", "int f(int a)\n{\n    /* MISRA-DEV 15.5: early exit */\n    if (a > 0) { return 1; }\n"
                 "    if (a < 0) { return 2; }\n    if (a < 9) { return 3; } /* MISRA-DEV 15.5 */\n"
                 "    if (a < 8) { return 4; } /* MISRA-DEV 15.5: */\n    return 0;\n}\n")
        p = self.check(rules="15.5")
        self.assertEqual([(f.line, f.deviation) for f in p.findings],
                         [(4, "early exit"), (5, None), (6, None), (7, None)])
        self.assertEqual([n[1] for n in p.config.values()], [7])

    def test_mandatory_rules_cannot_be_deviated(self):
        self.put("a.c", "int f(void)\n{\n    int x;\n    return x; /* MISRA-DEV 9.1: no */\n}\n")
        p = self.check(rules="9.1")
        self.assertEqual([(f.rule, f.deviation) for f in p.findings], [("9.1", None)])
        self.assertEqual(len(p.config), 1)

    def test_file_deviation(self):
        self.put("a.c", "/* MISRA-DEV-FILE 15.5: legacy */\n" + self.CODE)
        self.assertEqual([f.deviation for f in self.check(rules="15.5").findings], ["legacy"])

    def test_exclude_and_headers(self):
        self.put("src/a.c", '#include "a.h"\nint g(void) { return A; }\n')
        self.put("inc/a.h", "#define A 010\n")
        self.put("third/b.c", "int h(void) { return 010; }\n")
        self.assertEqual({f.file for f in self.check(rules="7.1").findings}, {"inc/a.h", "third/b.c"})
        self.assertNotIn("third/b.c", {f.file for f in self.check(rules="7.1", exclude=["third"]).findings})

    def test_defines_and_platform(self):
        self.put("a.c", "#if defined(X) && (X == 3)\nint v = 010;\n#endif\n#include <limits.h>\n"
                 "#if LONG_MAX > 2147483647\nint w = 011;\n#endif\n")
        self.assertEqual(self.found(rules="7.1"), [])
        self.assertEqual(self.found(rules="7.1", defines={"X": "3"}), [("7.1", 2)])
        self.assertEqual(self.found(rules="7.1", platform="lp64"), [("7.1", 6)])

    def test_missing_header_is_noted_not_guessed(self):
        self.put("a.c", '#include "gone.h"\nvoid f(gone_t *p) { gone_call(p, GONE); }\n')
        p = self.check()
        self.assertTrue(any("gone.h" in n[3] for n in p.config.values()))
        self.assertEqual({f.rule for f in p.findings} & {"1.1", "D2.1", "17.3"}, set())

    def test_broken_source_is_reported_and_the_rest_checked(self):
        self.put("a.c", "int f(void) { return (; }\nint g(void) { return 010; }\n")
        got = self.found(rules="7.1,1.1,dir 2.1")
        self.assertIn(("7.1", 2), got)
        self.assertTrue({"1.1", "D2.1"} & {r for r, _ in got})

    def test_odd_input_does_not_crash(self):
        self.put("empty.c", "")
        self.put("bin.c", "\x00\x01\u00ff\n/* open")
        self.put("quote.c", "char *a = \"abc\nint b;\n#if\n#endif\n#else\n")
        self.put("deep.c", "int x = " + "(" * 3000 + "1" + ")" * 3000 + ";\n")
        p = cli.big_stack(self.check)
        self.assertEqual(len(p.units) + len(p.failed), 4)

    def test_latin_source_and_bom(self):
        with open(os.path.join(self.dir, "t.c"), "wb") as f:
            f.write(b"\xef\xbb\xbf/* \xc3\xa7 */\r\nint a = 010;\r\n")
        with open(os.path.join(self.dir, "u.c"), "wb") as f:
            f.write("/* çğş */\nint b = 010;\n".encode("cp1254"))
        self.assertEqual(self.found(rules="7.1"), [("7.1", 2), ("7.1", 2)])

    def test_config_errors(self):
        self.assertRaises(ValueError, Config, nonsense=1)
        self.assertRaises(ValueError, Config, include_dirs="x")
        self.assertRaises(ValueError, Project, [self.dir], Config(platform="z80"))


class CommandLine(Files):
    def run_cli(self, *a):
        out, err = io.StringIO(), io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
            code = cli.main(list(a))
        return code, out.getvalue(), err.getvalue()

    def test_exit_codes(self):
        self.put("a.c", "extern int v;\nint v = 010;\n")
        self.assertEqual(self.run_cli("check", self.dir, "--rules", "7.1")[0], 1)
        self.assertEqual(self.run_cli("check", self.dir, "--rules", "7.1", "--fail-on", "mandatory")[0], 0)
        self.assertEqual(self.run_cli("check", self.dir, "--rules", "15")[0], 0)
        self.assertEqual(self.run_cli("check", self.dir, "--rules", "99")[0], 2)
        self.assertEqual(self.run_cli("check", os.path.join(self.dir, "none"))[0], 2)

    def test_reports_and_settings_file(self):
        self.put("p/a.c", "extern int v;\nint v = 010;\nint g(int a) { if (a > 0) return 1; return 0; }\n")
        self.put("p/misracheck.json", '{"rules": "7.1", "lang": "en"}')
        out = os.path.join(self.dir, "p", "out")
        code, text, _ = self.run_cli("check", os.path.join(self.dir, "p"), "-o", out, "--formats", "html,json,csv,txt")
        self.assertEqual(code, 1)
        self.assertIn("a.c:2:9: Rule 7.1 [required]", text)
        self.assertEqual(sorted(os.listdir(out)), ["findings.csv", "findings.txt", "report.html", "report.json"])
        with open(os.path.join(out, "report.json"), encoding="utf-8") as f:
            d = json.load(f)
        self.assertEqual([x["rule"] for x in d["check"]["findings"]], ["7.1"])
        with open(os.path.join(out, "findings.csv"), encoding="utf-8-sig", newline="") as f:
            self.assertEqual(len(list(csv.reader(f))), 2)

    def test_source_text_cannot_break_out_of_the_report(self):
        self.put("a.c", "extern int v;\nint v = 010; /* </script><script>alert(1)</script> */\n")
        p = self.check(rules="7.1")
        page = report.html(report.bundle(report.analysis(p, "tr")))
        self.assertEqual(page.count("</script>"), 1)


class Server(Files):
    def setUp(self):
        Files.setUp(self)
        self.app, self.box = gui.App(), {"quit": threading.Event()}
        self.srv = ThreadingHTTPServer(("127.0.0.1", 0), gui.handler(self.app, self.box))
        threading.Thread(target=self.srv.serve_forever, daemon=True).start()
        self.addCleanup(self.srv.server_close)
        self.addCleanup(self.srv.shutdown)
        self.url = "http://127.0.0.1:%d" % self.srv.server_address[1]

    def post(self, name, data=None, token=None, **headers):
        r = urllib.request.Request(self.url + "/api/" + name, json.dumps(data or {}).encode(),
                                   dict({"X-Token": self.app.token if token is None else token}, **headers))
        try:
            with urllib.request.build_opener(urllib.request.ProxyHandler({})).open(r, timeout=20) as f:
                return f.status, json.loads(f.read().decode())
        except urllib.error.HTTPError as e:
            return e.code, json.loads(e.read().decode())

    def test_strangers_are_refused(self):
        self.assertEqual(self.post("browse", token="wrong")[0], 403)
        self.assertEqual(self.post("browse", Host="evil.example:80")[0], 403)
        self.assertEqual(self.post("__init__")[0], 404)

    def test_job(self):
        self.put("p/a.c", "extern int v;\nint v = 010;\n")
        self.put("p/misracheck.json", '{"rules": "7", "bool_types": ["flag_t"], "exclude_rules": "7.2"}')
        d = self.post("project", {"project": os.path.join(self.dir, "p")})[1]
        self.assertEqual(d["ids"], ["7.1", "7.3", "7.4"])
        cfg = {k: d["config"][k] for k in ("rules", "platform", "include_dirs", "defines", "exclude", "trace_pattern", "lang")}
        cfg["rules"] = "7.1"
        self.assertEqual(self.post("start", {"job": "check", "project": d["project"], "out": d["out"], "config": cfg})[0], 200)
        for _ in range(200):
            s = self.post("status")[1]
            if s["state"] != "running":
                break
            time.sleep(0.05)
        self.assertEqual(s, {"state": "done"})
        r = self.post("result")[1]
        self.assertEqual([x["rule"] for x in r["check"]["findings"]], ["7.1"])
        self.assertTrue(os.path.exists(os.path.join(d["out"], "report.html")))
        self.assertEqual(self.post("save", {"project": d["project"], "config": cfg})[0], 200)
        with open(os.path.join(d["project"], "misracheck.json")) as f:
            self.assertEqual(json.load(f), {"rules": "7.1", "bool_types": ["flag_t"], "lang": "tr"})
        self.assertEqual(self.post("start", {"job": "check", "project": self.dir + "/none", "config": cfg})[0], 400)


class Example(unittest.TestCase):
    """The BEKLENEN notes in the example sources are the specification."""

    @classmethod
    def setUpClass(cls):
        cls.p = Project([EXAMPLE], Config()).run()

    def expected(self):
        out = set()
        for rel in self.p.files:
            with open(os.path.join(EXAMPLE, rel), encoding="utf-8") as f:
                for i, ln in enumerate(f, 1):
                    m = re.search(r"BEKLENEN: ([\w., ]+)", ln)
                    if m:
                        out |= {(rel, i, r) for r in select(m.group(1))}
        return out

    def test_findings_are_exactly_the_expected_ones(self):
        got = {(f.file, f.line, f.rule) for f in self.p.findings if not f.deviation}
        self.assertEqual(got, self.expected())
        self.assertEqual({f for f, _, _ in got}, {"src/command.c", "src/legacy.c"})
        self.assertEqual([(f.file, f.rule) for f in self.p.findings if f.deviation], [("src/pump.c", "15.5")])

    def test_committed_results_are_up_to_date(self):
        with open(os.path.join(RESULTS, "report.json"), encoding="utf-8") as f:
            old = json.load(f)
        new = report.analysis(self.p, "tr", False)
        self.assertEqual(old["check"], json.loads(json.dumps(new)))

    @unittest.skipIf(host_platform() != "lp64", "the committed tests were made for a 64-bit Linux")
    def test_committed_unit_tests_are_up_to_date(self):
        with tempfile.TemporaryDirectory() as d:
            shutil.copytree(EXAMPLE, os.path.join(d, "pompa_kontrol"))
            out = os.path.join(d, "pompa_kontrol_sonuc", "tests")
            s = TestSuite([os.path.join(d, "pompa_kontrol")], Config()).generate()
            s.write(out)
            for name in sorted(os.listdir(os.path.join(RESULTS, "tests"))):
                with open(os.path.join(RESULTS, "tests", name), "rb") as a, open(os.path.join(out, name), "rb") as b:
                    self.assertEqual(a.read().replace(b"\r", b""), b.read().replace(b"\r", b""), name)
            if find_compiler():
                s.run()
                m = s.data()["summary"]
                self.assertEqual((m["passed"], m["failed"]), (m["tests"], 0))


class Computer(Files):
    """Differences between operating systems and installed compilers."""

    def test_stack_size_that_windows_refuses(self):
        real, asked = threading.stack_size, []

        def windows(n=0):
            asked.append(n)
            if n >= 256 * 1024 * 1024:
                raise ValueError("size not valid: %d bytes" % n)
            return real(n) if n else real()
        with mock.patch("threading.stack_size", windows):
            self.assertEqual(cli.big_stack(lambda: 7), 7)
        self.assertGreaterEqual(max(asked), 64 * 1024 * 1024)

    def test_stack_size_that_is_always_refused(self):
        def never(n=0):
            if n:
                raise ValueError(n)
            return 0
        with mock.patch("threading.stack_size", never):
            self.assertEqual(cli.big_stack(lambda: 7), 7)

    def choice(self, *found):
        with mock.patch.object(cc, "FOUND", []), mock.patch.object(cc, "candidates", lambda: iter(found)):
            return cc.find_compiler()

    def test_compiler_for_64_bit_programs_is_preferred(self):
        old, new = cc.Compiler(["old"], bits=32), cc.Compiler(["new"], bits=64)
        self.assertIs(self.choice(None, old, new), new)
        self.assertIs(self.choice(None, old), old)
        self.assertIsNone(self.choice(None))

    def test_compiler_that_was_removed_is_searched_again(self):
        path = self.put("gcc", "")
        gone, other = cc.Compiler([path]), cc.Compiler(["other"])
        with mock.patch.object(cc, "FOUND", [gone]), mock.patch.object(cc, "candidates", lambda: iter([other])):
            self.assertIs(cc.find_compiler(), gone)
            os.remove(path)
            self.assertIs(cc.find_compiler(), other)

    def test_unknown_compiler_name(self):
        with self.assertRaises(ValueError):
            cc.named("no-such-compiler-here")


if __name__ == "__main__":
    unittest.main()
