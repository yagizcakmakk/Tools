#!/usr/bin/env python3
"""Builds and runs both test sets, measures the coverage and writes the reports.

    python3 test/run_tests.py

Needs gcc for the test runs and clang 18 or newer with llvm-profdata and
llvm-cov for the coverage. Every test case runs in a process of its own.
"""
import hashlib
import json
import os
import platform
import subprocess
import sys
import tempfile
import time
from datetime import datetime
from pathlib import Path
from zoneinfo import ZoneInfo

ROOT = Path(__file__).resolve().parent.parent
SOURCE = ROOT / "source"
TEST = ROOT / "test"
WARNINGS = ["-Wall", "-Wextra", "-Wpedantic", "-Wconversion", "-Wshadow", "-Werror"]

SETS = {
    "textual": {
        "title": "textual LLR'ler",
        "file": "test_textual.c",
        "prefix": "LLR-MODE_TXT-",
        "llrs": 8,
        "inputs": "Girdiler (çağrı no: değerler)",
        "note": "Mod, her çağrıdan sonra okunup beklenenle karşılaştırıldı. Sayılar çağrı numarasıdır: "
                "0, `modeManagerInit()` sonrasıdır; 500, 5,00 saniyedir.",
    },
    "pseudocode": {
        "title": "pseudokod LLR'ler",
        "file": "test_pseudocode.c",
        "prefix": "LLR-MODE_PSC-",
        "llrs": 3,
        "inputs": "Başlangıç ve girdiler",
        "note": "Her testte `callCount` ve `currentMode` ayarlandı, fonksiyon bir kez çağrıldı, ikisi yeniden okundu.",
    },
}
FIELDS = ("id", "requirements", "purpose", "inputs", "expected", "actual", "result")


def build(name, exe, source_dir=SOURCE, test_file=None, compiler="gcc", flags=()):
    """Compiles one test set with the mode_manager.c and .h in source_dir."""
    command = [compiler, "-std=c99", *flags, "-I", str(source_dir), "-I", str(TEST)]
    if name == "textual":                       # test_pseudocode.c includes mode_manager.c itself
        command.append(str(Path(source_dir) / "mode_manager.c"))
    command += [str(test_file or TEST / SETS[name]["file"]), "-o", str(exe)]
    subprocess.run(command, check=True)


def run(exe, env=None):
    """Runs every test case in its own process and returns one dictionary per test case."""
    results = []
    while True:
        done = subprocess.run([str(exe), str(len(results) + 1)], capture_output=True, text=True,
                              encoding="utf-8", env=env, timeout=60)
        if done.returncode == 2:                # no test case with this number
            return results
        values = done.stdout.rstrip("\n").split("\t")
        if len(values) != len(FIELDS) or (done.returncode == 0) != (values[-1] == "PASS"):
            raise RuntimeError("unexpected output: %r %s" % (done.stdout, done.stderr))
        results.append(dict(zip(FIELDS, values)))


def coverage(name, folder, source_dir=SOURCE, test_file=None):
    """Runs the test set again with clang and returns the coverage of mode_manager.c."""
    exe = Path(folder) / (name + "_coverage")
    build(name, exe, source_dir, test_file, "clang",
          ["-fprofile-instr-generate", "-fcoverage-mapping", "-fcoverage-mcdc"])
    raw = Path(folder) / (name + "_raw")
    raw.mkdir()
    results = run(exe, dict(os.environ, LLVM_PROFILE_FILE=str(raw / "%p.profraw")))
    data = Path(folder) / (name + ".profdata")
    subprocess.run(["llvm-profdata", "merge", *map(str, sorted(raw.iterdir())), "-o", str(data)], check=True)
    exported = subprocess.run(["llvm-cov", "export", str(exe), "-instr-profile=" + str(data),
                               str(Path(source_dir) / "mode_manager.c")],
                              check=True, capture_output=True, text=True).stdout
    report = json.loads(exported)["data"][0]
    assert len(report["files"]) == 1, "coverage of one file expected"
    summary = report["files"][0]["summary"]
    values = {key: (summary[key]["covered"], summary[key]["count"]) for key in ("lines", "branches", "mcdc")}
    values["calls"] = sum(f["count"] for f in report["functions"] if f["name"].endswith("modeManagerUpdate"))
    return results, values


def traced(name, results):
    """Requirements that at least one test case names."""
    return {SETS[name]["prefix"] + number.strip() for r in results for number in r["requirements"].split(",")}


def first_line(*command):
    return subprocess.run(command, check=True, capture_output=True, text=True).stdout.splitlines()[0]


def software_version():
    git = ["git", "-C", str(ROOT)]
    commit = first_line(*git, "log", "-1", "--format=%h", "--", "source", "test/test_textual.c",
                        "test/test_pseudocode.c", "test/test_common.h")
    changed = subprocess.run([*git, "status", "--porcelain", "--", "source", "test"], check=True,
                             capture_output=True, text=True).stdout.strip()
    return "commit `%s`%s" % (commit, " (**commit'lenmemiş değişiklik var**)" if changed else "")


def thousands(number):
    return "{:,}".format(number).replace(",", ".")


def write_report(name, results, covered, seconds):
    info = SETS[name]
    passed = sum(r["result"] == "PASS" for r in results)
    llrs = {info["prefix"] + "%03d" % (i + 1) for i in range(info["llrs"])}
    found = traced(name, results)
    assert found <= llrs, "a test case names an unknown requirement"
    digest = hashlib.sha256((SOURCE / "mode_manager.c").read_bytes()).hexdigest()
    now = datetime.now(ZoneInfo("Europe/Istanbul"))
    lines = [
        "# Test koşum raporu: " + info["title"], "",
        "**Sonuç: %d / %d test geçti.**" % (passed, len(results)), "",
        "| | |", "|---|---|",
        "| Test edilen yazılım | `mode_manager.c`, %s, SHA-256 `%s…` |" % (software_version(), digest[:16]),
        "| Test seti | `%s` |" % info["file"],
        "| Koşum | %s (Türkiye saati), %.2f saniye |" % (now.strftime("%d.%m.%Y %H:%M"), seconds),
        "| Ortam | PC, %s %s. Testler: %s. Kapsam: %s |" % (
            platform.system(), platform.machine(), first_line("gcc", "--version"), first_line("clang", "--version")),
        "| Koşan | Claude, `test/run_tests.py` ile |", "",
        "## Sonuçlar", "", info["note"], "",
        "| Test | LLR | Amaç | %s | Beklenen | Gerçekleşen | Sonuç |" % info["inputs"],
        "|---|---|---|---|---|---|---|",
    ]
    for r in results:
        lines.append("| %s | %s | %s | %s | %s | %s | %s |" % (
            r["id"], r["requirements"], r["purpose"], r["inputs"], r["expected"], r["actual"],
            "Geçti" if r["result"] == "PASS" else "**KALDI**"))
    lines += [
        "", "## Kapsam", "",
        "| Ölçü (`mode_manager.c`) | Kapsanan |", "|---|---|",
        "| LLR | %d / %d |" % (len(found), len(llrs)),
        "| Satır | %d / %d |" % covered["lines"],
        "| Dal (karar sonuçları) | %d / %d |" % covered["branches"],
        "| MC/DC (birleşik karardaki koşullar) | %d / %d |" % covered["mcdc"],
        "| `modeManagerUpdate()` çağrısı | %s |" % thousands(covered["calls"]), "",
        "## Sınırlar", "",
        "- Testler PC'de koştu, hedef işlemcide koşmadı.",
        "- LLR'leri, kodu ve testleri aynı kişi (Claude) yazdı. DAL A'nın istediği bağımsızlık sağlanmadı.", "",
    ]
    path = ROOT / "reports" / ("report_%s.md" % name)
    path.write_text("\n".join(lines), encoding="utf-8")
    return passed == len(results) and found == llrs


def main():
    is_passed = True
    with tempfile.TemporaryDirectory() as folder:
        for name in SETS:
            exe = Path(folder) / name
            build(name, exe, flags=WARNINGS)
            start = time.perf_counter()
            results = run(exe)
            seconds = time.perf_counter() - start
            clang_results, covered = coverage(name, folder)
            assert clang_results == results, "gcc and clang builds give different results"
            is_passed = write_report(name, results, covered, seconds) and is_passed
            print("%-11s %d/%d geçti, satır %d/%d, dal %d/%d, MC/DC %d/%d, %s çağrı" % (
                name, sum(r["result"] == "PASS" for r in results), len(results), *covered["lines"],
                *covered["branches"], *covered["mcdc"], thousands(covered["calls"])))
    return 0 if is_passed else 1


if __name__ == "__main__":
    sys.exit(main())
