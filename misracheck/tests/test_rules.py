"""Every guideline has two small projects under tests/cases/<id>/:

bad/   lines on which the guideline must be reported carry the word HATA
       (or are listed in expected.txt when a comment would disturb the case);
       a report on any other line fails the test.
good/  look-alikes that are compliant: any report fails the test.
"""

import os
import re
import sys
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))

from misra.catalog import RULES, sort_key          # noqa: E402
from misra.config import Config                     # noqa: E402
from misra.engine import Project                    # noqa: E402

CASES = os.path.join(HERE, "cases")


def analyse(folder, rule):
    cfg = Config(rules=rule, trace_pattern="REQ-[0-9]+")
    p = Project([folder], cfg).run()
    return {(f.file, f.line): f for f in p.findings}


def expected(folder):
    side = os.path.join(folder, "expected.txt")
    if os.path.exists(side):
        with open(side) as f:
            return {(a, int(b)) for a, b in (ln.strip().rsplit(":", 1) for ln in f if ln.strip())}
    out = set()
    for d, _, files in os.walk(folder):
        for name in files:
            path = os.path.join(d, name)
            with open(path, encoding="utf-8") as f:
                for i, ln in enumerate(f, 1):
                    if re.search(r"\bHATA\b", ln):
                        out.add((os.path.relpath(path, folder).replace(os.sep, "/"), i))
    return out


class RuleCases(unittest.TestCase):
    def test_every_guideline_has_cases(self):
        self.assertEqual(set(os.listdir(CASES)), set(RULES))


def add(rule):
    def bad(self):
        folder = os.path.join(CASES, rule, "bad")
        want, got = expected(folder), analyse(folder, rule)
        self.assertTrue(want, "the case has no expected line")
        self.assertEqual(sorted(want - set(got)), [], "expected but not reported")
        self.assertEqual([(k, got[k].en) for k in sorted(set(got) - want)], [], "reported but not expected")

    def good(self):
        got = analyse(os.path.join(CASES, rule, "good"), rule)
        self.assertEqual([(k, got[k].en) for k in sorted(got)], [], "false positive")
    n = rule.replace(".", "_")
    setattr(RuleCases, "test_%s_bad" % n, bad)
    setattr(RuleCases, "test_%s_good" % n, good)


for _r in sorted(RULES, key=sort_key):
    add(_r)

if __name__ == "__main__":
    unittest.main()
