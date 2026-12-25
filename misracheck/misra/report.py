"""Result data and the report files (HTML, JSON, CSV, text)."""

import csv
import io
import json
import os

from . import VERSION
from .catalog import RULES, sort_key

HERE = os.path.dirname(os.path.abspath(__file__))
ORDER = {"mandatory": 0, "required": 1, "advisory": 2}
WORDS = {
    "tr": {"mandatory": "zorunlu", "required": "gerekli", "advisory": "tavsiye", "possible": "olası",
           "deviation": "sapma", "definite": "kesin", "found": "bulgu", "files": "dosya", "clean": "Bulgu yok.",
           "head": ["Kural", "Kategori", "Dosya", "Satır", "Sütun", "Kesinlik", "Açıklama", "Makro", "Sapma gerekçesi"]},
    "en": {"mandatory": "mandatory", "required": "required", "advisory": "advisory", "possible": "possible",
           "deviation": "deviation", "definite": "definite", "found": "findings", "files": "files", "clean": "No findings.",
           "head": ["Guideline", "Category", "File", "Line", "Column", "Certainty", "Description", "Macro",
                    "Justification"]},
}


def rule_list(lang):
    return [{"id": r.id, "label": r.label, "category": r.category, "text": r.tr if lang == "tr" else r.en,
             "coverage": r.cov, "note": r.note_tr if lang == "tr" else r.note_en}
            for r in sorted(RULES.values(), key=lambda r: sort_key(r.id))]


def analysis(project, lang, sources=True):
    """Everything known about one analysis as plain data."""
    found = project.findings
    items = [{"rule": f.rule, "label": RULES[f.rule].label, "category": f.category, "file": f.file, "line": f.line,
              "col": f.col, "message": f.message(lang), "possible": f.possible, "macro": f.macro,
              "deviation": f.deviation} for f in found]
    active = [x for x in items if not x["deviation"]]
    per = {}
    for x in items:
        c = per.setdefault(x["rule"], {"open": 0, "deviated": 0})
        c["deviated" if x["deviation"] else "open"] += 1
    rules = []
    for r in rule_list(lang):
        c = per.get(r["id"], {"open": 0, "deviated": 0})
        r.update(c)
        r["status"] = ("not selected" if r["id"] not in project.selected else "violated" if c["open"] else
                       "deviated" if c["deviated"] else
                       "not configured" if r["coverage"] == "config" and not project.cfg.trace_pattern else "no findings")
        rules.append(r)
    data = {
        "project": os.path.basename(project.root.rstrip("/\\")) or project.root,
        "platform": project.cfg.platform,
        "summary": {
            "files": len(project.files), "units": len(project.units), "selected": len(project.selected),
            "findings": len(active), "deviations": len(items) - len(active),
            "possible": sum(x["possible"] for x in active),
            "mandatory": sum(x["category"] == "mandatory" for x in active),
            "required": sum(x["category"] == "required" for x in active),
            "advisory": sum(x["category"] == "advisory" for x in active)},
        "files": [{"file": rel, "lines": len(f.src_lines), "findings": sum(x["file"] == rel for x in active)}
                  for rel, f in sorted(project.files.items())],
        "findings": items,
        "notes": [{"file": a, "line": b, "message": tr if lang == "tr" else en}
                  for a, b, tr, en in sorted(project.config.values(), key=lambda x: (x[0], x[1]))],
        "failed": [{"file": a, "message": b} for a, b in project.failed],
        "rules": rules,
    }
    if sources:
        need = {x["file"] for x in items}
        data["sources"] = {rel: f.src_lines for rel, f in project.files.items() if rel in need}
    return data


def bundle(check=None, tests=None, lang="tr"):
    return {"tool": "misracheck", "version": VERSION, "lang": lang, "check": check, "tests": tests}


def html(data):
    with open(os.path.join(HERE, "web", "app.html"), encoding="utf-8") as f:
        page = f.read()
    text = json.dumps(data, ensure_ascii=False).replace("<", "\\u003c").replace("\u2028", "\\u2028").replace(
        "\u2029", "\\u2029")
    return page.replace("/*DATA*/null", text, 1)


def to_csv(check, lang):
    w = WORDS[lang]
    out = io.StringIO()
    c = csv.writer(out, delimiter=";" if lang == "tr" else ",", lineterminator="\r\n")
    c.writerow(w["head"])
    for x in check["findings"]:
        row = [x["label"], w[x["category"]], x["file"], x["line"], x["col"],
               w["possible" if x["possible"] else "definite"], x["message"], x["macro"], x["deviation"] or ""]
        # a spreadsheet must not take text from the source code for a formula
        c.writerow(["'" + v if isinstance(v, str) and v[:1] in "=+-@\t" and v else v for v in row])
    return "\ufeff" + out.getvalue()


def to_text(check, lang):
    w = WORDS[lang]
    out = []
    for x in check["findings"]:
        tags = [w[x["category"]]] + ([w["possible"]] if x["possible"] else [])
        line = "%s:%d:%d: %s [%s] %s" % (x["file"], x["line"], x["col"], x["label"], ", ".join(tags), x["message"])
        if x["deviation"]:
            line += " (%s: %s)" % (w["deviation"], x["deviation"])
        out.append(line)
    s = check["summary"]
    for n in check["notes"]:
        out.append("! %s:%d: %s" % (n["file"], n["line"], n["message"]))
    for n in check["failed"]:
        out.append("! %s: %s" % (n["file"], n["message"]))
    out.append("%d %s, %d %s (%d %s, %d %s, %d %s), %d %s" % (
        s["files"], w["files"], s["findings"], w["found"], s["mandatory"], w["mandatory"], s["required"], w["required"],
        s["advisory"], w["advisory"], s["deviations"], w["deviation"]))
    return "\n".join(out) + "\n"


def write(folder, data, formats=("html", "json", "csv")):
    """Write the reports, returns the paths."""
    os.makedirs(folder, exist_ok=True)
    lang, done = data["lang"], []

    def put(name, text, **kw):
        p = os.path.join(folder, name)
        with open(p, "w", encoding="utf-8", newline="") as f:
            f.write(text)
        done.append(p)
    if "html" in formats:
        put("report.html", html(data))
    if "json" in formats:
        slim = dict(data)
        if slim["check"]:
            slim["check"] = {k: v for k, v in slim["check"].items() if k != "sources"}
        put("report.json", json.dumps(slim, ensure_ascii=False, indent=1) + "\n")
    if "csv" in formats and data["check"]:
        put("findings.csv", to_csv(data["check"], lang))
    if "txt" in formats and data["check"]:
        put("findings.txt", to_text(data["check"], lang))
    return done
