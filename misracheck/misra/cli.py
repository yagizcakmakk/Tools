"""Command line."""

import argparse
import os
import sys
import threading

from . import VERSION, report
from .catalog import SelectionError
from .cc import INSTALL, host_platform, named
from .config import Config
from .engine import Project
from .typesys import PLATFORMS

CONFIG_NAME = "misracheck.json"


def big_stack(f):
    """Run f in a thread with a stack that is large enough for deeply nested sources."""
    out = {}

    def body():
        try:
            out["r"] = f()
        except BaseException as e:          # handed over to the caller's thread
            out["e"] = e
    old = threading.stack_size()
    for mib in (240, 64, 16):               # Windows refuses 256 MiB and more
        try:
            threading.stack_size(mib * 1024 * 1024)
            break
        except ValueError:
            pass
    try:
        t = threading.Thread(target=body)
        t.start()
    finally:
        threading.stack_size(old)
    t.join()
    if "e" in out:
        raise out["e"]
    return out["r"]


def parser():
    p = argparse.ArgumentParser(prog="misracheck", description="MISRA C:2012 static analysis and unit test generation "
                                "for C99 projects. Without arguments the graphical interface is started.")
    p.add_argument("--version", action="version", version="misracheck " + VERSION)
    sub = p.add_subparsers(dest="cmd")

    def common(q):
        q.add_argument("paths", nargs="+", metavar="PATH", help="project folder or .c files")
        q.add_argument("-o", "--out", metavar="DIR", help="output folder")
        q.add_argument("-I", dest="include", action="append", default=[], metavar="DIR", help="additional include folder")
        q.add_argument("-D", dest="define", action="append", default=[], metavar="NAME[=VALUE]", help="macro definition")
        q.add_argument("--exclude", action="append", default=[], metavar="PATTERN", help="files or folders to leave out")
        q.add_argument("--config", metavar="FILE", help="settings file (default: %s in the project folder)" % CONFIG_NAME)
        q.add_argument("--lang", choices=("tr", "en"), help="language of messages and reports (default: tr)")
        q.add_argument("-q", "--quiet", action="store_true", help="no progress output")
    c = sub.add_parser("check", help="check the MISRA C:2012 guidelines")
    common(c)
    c.add_argument("--rules", metavar="LIST", help='only these guidelines, e.g. "10,15.6,dir-4.6,17-19,mandatory"')
    c.add_argument("--exclude-rules", metavar="LIST", help="guidelines to leave out")
    c.add_argument("--platform", choices=sorted(PLATFORMS), help="target platform (default: ilp32)")
    c.add_argument("--formats", default="html,json,csv", help="report files: html,json,csv,txt (default: %(default)s)")
    c.add_argument("--fail-on", choices=("mandatory", "required", "advisory", "never"), default="advisory",
                   help="exit code 1 for definite findings of this category or a stricter one (default: advisory)")
    t = sub.add_parser("tests", help="generate unit tests for the project")
    common(t)
    t.add_argument("--platform", choices=("lp64", "llp64", "ilp32", "arm32"),
                   help="platform the tests are run on (default: this computer)")
    t.add_argument("--run", action="store_true", help="compile and run the tests as well")
    t.add_argument("--compiler", metavar="CC", help="compiler for --run (default: the first one found)")
    b = sub.add_parser("all", help="check the guidelines, generate and run the unit tests, one common report")
    common(b)
    b.add_argument("--rules", metavar="LIST", help="only these guidelines")
    b.add_argument("--exclude-rules", metavar="LIST", help="guidelines to leave out")
    b.add_argument("--platform", choices=sorted(PLATFORMS), help="target platform of the analysis (default: ilp32)")
    b.add_argument("--compiler", metavar="CC", help="compiler for the tests (default: the first one found)")
    r = sub.add_parser("rules", help="list the guidelines and how far they are checked")
    r.add_argument("--rules", metavar="LIST")
    r.add_argument("--lang", choices=("tr", "en"), default="tr")
    g = sub.add_parser("gui", help="start the graphical interface")
    g.add_argument("--no-browser", action="store_true", help="only print the address")
    g.add_argument("--port", type=int, default=0)
    return p


def settings(a):
    path = a.config
    first = a.paths[0]
    if path is None and os.path.isdir(first):
        cand = os.path.join(first, CONFIG_NAME)
        path = cand if os.path.exists(cand) else None
    cfg = Config.load(path) if path else Config()
    # folders given on the command line are relative to the current folder
    cfg.include_dirs = cfg.include_dirs + [os.path.abspath(d) for d in a.include]
    for d in a.define:
        k, _, v = d.partition("=")
        cfg.defines[k] = v if "=" in d else "1"
    cfg.exclude = cfg.exclude + a.exclude
    for k in ("rules", "exclude_rules", "platform", "lang"):
        v = getattr(a, k, None)
        if v is not None and not (k == "platform" and a.cmd == "tests"):
            setattr(cfg, k, v)
    if a.out:
        try:
            inside = os.path.relpath(os.path.abspath(a.out), os.path.abspath(first)) if os.path.isdir(first) else ".."
        except ValueError:                  # another drive on Windows
            inside = ".."
        if not inside.startswith("..") and inside != "." and not os.path.isabs(inside):
            cfg.exclude = cfg.exclude + [inside.replace(os.sep, "/")]
    return cfg


def show_progress(quiet):
    if quiet or not sys.stderr.isatty():
        return None

    def f(done, total, text):
        sys.stderr.write("\r%3d%% %-60.60s" % (100 * done / total if total else 100, text))
        if done >= total:
            sys.stderr.write("\r%66s\r" % "")
        sys.stderr.flush()
    return f


def check(a):
    cfg = settings(a)
    formats = [x.strip() for x in a.formats.split(",") if x.strip()]
    bad = set(formats) - {"html", "json", "csv", "txt"}
    if bad:
        raise ValueError("unknown format: %s" % ", ".join(sorted(bad)))
    p = Project(a.paths, cfg)
    if not p.sources:
        raise ValueError("no .c files found")
    p.run(show_progress(a.quiet))
    data = report.analysis(p, cfg.lang)
    sys.stdout.write(report.to_text(data, cfg.lang))
    if a.out:
        for f in report.write(a.out, report.bundle(data, None, cfg.lang), formats):
            print(f)
    limit = {"never": -1}.get(a.fail_on, report.ORDER.get(a.fail_on, 2))
    hit = any(report.ORDER[x["category"]] <= limit for x in data["findings"] if not x["deviation"] and not x["possible"])
    return 1 if hit or p.failed else 0


def tests(a):
    from .testwrite import TestSuite
    cfg = settings(a)
    if not a.out:
        raise ValueError("tests needs an output folder (-o)")
    cc = named(a.compiler) if a.compiler else None
    s = TestSuite(a.paths, cfg, platform=a.platform or (cc and host_platform(cc)))
    if not s.project.sources:
        raise ValueError("no .c files found")
    s.generate(show_progress(a.quiet))
    s.write(a.out)
    ran = s.run(cc, show_progress(a.quiet)) if a.run else False
    d = s.data()
    for f in report.write(a.out, report.bundle(None, d, cfg.lang), ("html", "json")):
        print(f)
    summary(d, cfg.lang, ran)
    if a.run and not ran:
        print(("derleyici bulunamadı; kurmak için: %s" if cfg.lang == "tr" else "no compiler found; to install one: %s") % INSTALL)
        return 2
    broken = any(f.get("run") and not f["run"]["compiled"] for f in d["files"])
    return 1 if broken or d["summary"]["failed"] else 0


def everything(a):
    cfg = settings(a)
    if not a.out:
        raise ValueError("all needs an output folder (-o)")
    from .testwrite import TestSuite
    cc = named(a.compiler) if a.compiler else None
    p = Project(a.paths, cfg)
    if not p.sources:
        raise ValueError("no .c files found")
    p.run(show_progress(a.quiet))
    found = report.analysis(p, cfg.lang)
    s = TestSuite(a.paths, cfg, platform=cc and host_platform(cc))
    s.generate(show_progress(a.quiet))
    s.write(os.path.join(a.out, "tests"))
    ran = s.run(cc, show_progress(a.quiet))
    d = s.data()
    sys.stdout.write(report.to_text(found, cfg.lang))
    for f in report.write(a.out, report.bundle(found, d, cfg.lang), ("html", "json", "csv", "txt")):
        print(f)
    summary(d, cfg.lang, ran)
    broken = any(f.get("run") and not f["run"]["compiled"] for f in d["files"])
    return 1 if found["summary"]["findings"] or p.failed or broken or d["summary"]["failed"] else 0


def summary(d, lang, ran):
    m, tr = d["summary"], lang == "tr"
    print(("%d fonksiyon, %d test (%d geçerli, %d hata beklenen, %d sessiz), %d tanımsız durum, dal kapsamı %d/%d" if tr
           else "%d functions, %d tests (%d valid, %d error, %d silent), %d undefined cases, branch coverage %d/%d") % (
        m["functions"], m["tests"], m["valid"], m["error"], m["silent"], m["undefined"], m["branches_covered"],
        m["branches_total"]))
    for f in d["files"]:
        if f["skipped"]:
            print("! %s: %s" % (f["file"], f["skipped"]))
        elif f.get("run") and not f["run"]["compiled"]:
            print("%s:\n%s" % (f["program"], f["run"]["output"]))
    if ran:
        print(("geçen: %d, kalan: %d" if tr else "passed: %d, failed: %d") % (m["passed"], m["failed"]))


def rules(a):
    from .catalog import RULES, select, sort_key
    chosen = select(a.rules)
    w = report.WORDS[a.lang]
    names = {"tr": {"full": "tam", "partial": "kısmi", "config": "ayar gerekir"},
             "en": {"full": "full", "partial": "partial", "config": "needs a setting"}}[a.lang]
    for r in sorted(chosen, key=sort_key):
        x = RULES[r]
        note = x.note_tr if a.lang == "tr" else x.note_en
        print("%-10s %-9s %-12s %s%s" % (x.label, w[x.category], names[x.cov], x.tr if a.lang == "tr" else x.en,
                                        " [%s]" % note if note else ""))
    return 0


def main(argv=None):
    argv = list(sys.argv[1:] if argv is None else argv)
    for s in (sys.stdout, sys.stderr):
        if s is not None and hasattr(s, "reconfigure"):
            s.reconfigure(errors="replace")         # old Windows consoles
    if argv and not argv[0].startswith("-") and argv[0] not in ("check", "tests", "all", "rules", "gui") \
            and os.path.exists(argv[0]):
        argv.insert(0, "check")
    a = parser().parse_args(argv)
    if a.cmd in (None, "gui"):
        from .gui import serve
        return serve(getattr(a, "port", 0), not getattr(a, "no_browser", False))
    try:
        return big_stack(lambda: {"check": check, "tests": tests, "all": everything, "rules": rules}[a.cmd](a))
    except SelectionError as e:
        sys.stderr.write("misracheck: unknown guideline '%s'\n" % e)
    except (ValueError, OSError) as e:
        sys.stderr.write("misracheck: %s\n" % e)
    except KeyboardInterrupt:
        sys.stderr.write("\n")
    return 2
