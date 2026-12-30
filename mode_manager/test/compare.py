#!/usr/bin/env python3
"""Compares the two test sets by running them on changed copies of the module.

    python3 test/compare.py

1. Coding errors: one error at a time is put into mode_manager.c.
2. Same behaviour, other code: the counter counts down instead of up.
3. Error in a pseudocode requirement: the code and the test case follow it.
4. Error in a textual requirement: the limit of the window is not stated, so
   the test cases stay away from it.

The errors are the usual mutation operators on every statement, condition and
constant of the module, and typical design errors for this requirement.
"""
import sys
import tempfile
from pathlib import Path

from run_tests import ROOT, SOURCE, TEST, build, coverage, run

INIT_MODE = "    currentMode = MODE_OPERATIONAL;\n"
INIT_COUNT = "    callCount = 0U;\n"
WINDOW = "callCount < MAINTENANCE_WINDOW_CALLS"
INCREMENT = "        callCount++;\n"
CONDITION = "isMaintenanceMessageReceived && isOnGround"
ASSIGN = "            currentMode = MODE_MAINTENANCE;\n        }\n"
RETURN = "return currentMode;"
IF_WINDOW = "    if (" + WINDOW + ")\n    {\n"
END_OF_WINDOW = ASSIGN + "    }\n"
LIMIT = "#define MAINTENANCE_WINDOW_CALLS (500U)"

# (group, description, [(old text, new text), ...])
ERRORS = [
    ("Init", "Mod ataması silindi", [(INIT_MODE, "")]),
    ("Init", "Mod `MODE_MAINTENANCE` yapılıyor", [(INIT_MODE, INIT_MODE.replace("OPERATIONAL", "MAINTENANCE"))]),
    ("Init", "Sayaç ataması silindi", [(INIT_COUNT, "")]),
    ("Init", "Sayaç 1'den başlıyor", [(INIT_COUNT, INIT_COUNT.replace("0U", "1U"))]),
    ("Pencere", "`<` yerine `<=`", [(WINDOW, WINDOW.replace("<", "<="))]),
    ("Pencere", "`<` yerine `>`", [(WINDOW, WINDOW.replace("<", ">"))]),
    ("Pencere", "`<` yerine `>=`", [(WINDOW, WINDOW.replace("<", ">="))]),
    ("Pencere", "`<` yerine `==`", [(WINDOW, WINDOW.replace("<", "=="))]),
    ("Pencere", "`<` yerine `!=`", [(WINDOW, WINDOW.replace("<", "!="))]),
    ("Pencere", "Koşul hep TRUE", [(WINDOW, "true")]),
    ("Pencere", "Koşul hep FALSE", [(WINDOW, "false")]),
    ("Pencere", "Sınır 499", [(LIMIT, LIMIT.replace("500", "499"))]),
    ("Pencere", "Sınır 501", [(LIMIT, LIMIT.replace("500", "501"))]),
    ("Sayaç", "Artırma silindi", [(INCREMENT, "")]),
    ("Sayaç", "Artırma yerine azaltma", [(INCREMENT, INCREMENT.replace("++", "--"))]),
    ("Sayaç", "2 artırılıyor", [(INCREMENT, INCREMENT.replace("++", " += 2U"))]),
    ("Geçiş", "`&&` yerine `||`", [(CONDITION, CONDITION.replace("&&", "||"))]),
    ("Geçiş", "Mesaj koşulu yok", [(CONDITION, "isOnGround")]),
    ("Geçiş", "Pin koşulu yok", [(CONDITION, "isMaintenanceMessageReceived")]),
    ("Geçiş", "Mesaj koşulu ters", [(CONDITION, "!" + CONDITION)]),
    ("Geçiş", "Pin koşulu ters", [(CONDITION, CONDITION.replace("isOnGround", "!isOnGround"))]),
    ("Geçiş", "Koşul hep TRUE", [(CONDITION, "true")]),
    ("Geçiş", "Koşul hep FALSE", [(CONDITION, "false")]),
    ("Geçiş", "Mod ataması silindi", [(ASSIGN, "        }\n")]),
    ("Geçiş", "Mod `MODE_OPERATIONAL` yapılıyor", [(ASSIGN, ASSIGN.replace("MAINTENANCE", "OPERATIONAL"))]),
    ("GetMode", "Hep `MODE_OPERATIONAL` dönüyor", [(RETURN, "return MODE_OPERATIONAL;")]),
    ("GetMode", "Hep `MODE_MAINTENANCE` dönüyor", [(RETURN, "return MODE_MAINTENANCE;")]),
    ("Tasarım", "Koşul sağlanmayınca `ELSE` ile Operational'a dönülüyor",
     [(ASSIGN, ASSIGN + "        else\n        {\n            currentMode = MODE_OPERATIONAL;\n        }\n")]),
    ("Tasarım", "Pencere kapanınca Operational'a dönülüyor",
     [(END_OF_WINDOW, END_OF_WINDOW + "    else\n    {\n        currentMode = MODE_OPERATIONAL;\n    }\n")]),
    ("Tasarım", "Sayaç pencere kapandıktan sonra da artıyor (65.536 çağrıda başa döner)",
     [(INCREMENT, ""), (IF_WINDOW, IF_WINDOW + "        /* window is open */\n"),
      (END_OF_WINDOW, END_OF_WINDOW + "    callCount++;\n")]),
    ("Tasarım", "Sayaç 8 bit (500'e ulaşamaz)", [("static uint16_t callCount;", "static uint8_t callCount;")]),
    ("Tasarım", "Pin OFF iken gelen mesaj pencereyi kapatıyor",
     [(ASSIGN, ASSIGN + "        else if (isMaintenanceMessageReceived)\n        {\n"
                        "            callCount = MAINTENANCE_WINDOW_CALLS;\n        }\n")]),
    ("Tasarım", "Mesaj saklanıyor, pin sonradan ON olunca geçiliyor",
     [("static uint16_t callCount;", "static uint16_t callCount;\nstatic bool isMessageStored;"),
      (INIT_COUNT, INIT_COUNT + "    isMessageStored = false;\n"),
      ("        if (" + CONDITION + ")", "        if (isMaintenanceMessageReceived)\n        {\n"
       "            isMessageStored = true;\n        }\n        if (isMessageStored && isOnGround)")]),
]

COUNT_DOWN = [(INIT_COUNT, "    callCount = MAINTENANCE_WINDOW_CALLS;\n"), (WINDOW, "callCount > 0U"),
              (INCREMENT, INCREMENT.replace("++", "--"))]

# LLR-MODE_PSC-002 with "ELSE SET currentMode TO MODE_OPERATIONAL" and the test case that follows from it
WRONG_ELSE = next(change for _, text, change in ERRORS if "`ELSE`" in text)
WRONG_TEST = [("""UPDATE, NO, OFF,
     {0U, MODE_MAINTENANCE}, {1U, MODE_MAINTENANCE}}""", """UPDATE, NO, OFF,
     {0U, MODE_MAINTENANCE}, {1U, MODE_OPERATIONAL}}""")]

# LLR-MODE_TXT-002 as "the window is 5 seconds long": the test cases use 4 s and 6 s, whose result is certain
VAGUE_TEST = [
    ("CALLS(499U, NO, ON, MODE_OPERATIONAL), CALLS(1U, YES, ON, MODE_MAINTENANCE)}, 3U}",
     "CALLS(399U, NO, ON, MODE_OPERATIONAL), CALLS(1U, YES, ON, MODE_MAINTENANCE)}, 3U}"),
    ("CALLS(500U, NO, ON, MODE_OPERATIONAL), CALLS(1U, YES, ON, MODE_OPERATIONAL)}, 3U}",
     "CALLS(599U, NO, ON, MODE_OPERATIONAL), CALLS(1U, YES, ON, MODE_OPERATIONAL)}, 3U}"),
    ("CALLS(500U, NO, ON, MODE_OPERATIONAL), CALLS(8640000U, YES, ON, MODE_OPERATIONAL)}, 3U}",
     "CALLS(599U, NO, ON, MODE_OPERATIONAL), CALLS(8640000U, YES, ON, MODE_OPERATIONAL)}, 3U}"),
    ("INIT, CALLS(499U, NO, ON, MODE_OPERATIONAL),\n      CALLS(1U, YES, ON, MODE_MAINTENANCE)}, 5U}",
     "INIT, CALLS(399U, NO, ON, MODE_OPERATIONAL),\n      CALLS(1U, YES, ON, MODE_MAINTENANCE)}, 5U}"),
]


def changed(text, changes):
    for old, new in changes:
        assert text.count(old) == 1, "text to change found %d times: %s" % (text.count(old), old)
        text = text.replace(old, new)
    return text


def copy_with(folder, changes):
    """Writes both source files with the changes. Each change belongs to the file that has the text."""
    folder.mkdir()
    for file in ("mode_manager.c", "mode_manager.h"):
        text = (SOURCE / file).read_text(encoding="utf-8")
        is_header = file.endswith(".h")
        own = [c for c in changes if (c[0] == LIMIT) == is_header]
        (folder / file).write_text(changed(text, own), encoding="utf-8")
    return folder


def failed(name, folder, test_file=None):
    exe = folder / name
    build(name, exe, folder, test_file)
    results = run(exe)
    return [r["id"] for r in results if r["result"] != "PASS"], len(results)


def short(ids):
    """TC-MODE_TXT-003, TC-MODE_TXT-004 -> 003, 004"""
    return ", ".join(i.rsplit("-", 1)[1] for i in ids)


def main():
    lines = ["# Karşılaştırma koşumları", "",
             "`test/compare.py` ile üretildi. Test numaraları: textual için `TC-MODE_TXT-`, pseudokod için "
             "`TC-MODE_PSC-`.", ""]
    with tempfile.TemporaryDirectory() as temporary:
        base = Path(temporary)

        rows, caught = [], {"textual": 0, "pseudocode": 0}
        for number, (group, text, changes) in enumerate(ERRORS, 1):
            folder = copy_with(base / ("error%d" % number), changes)
            cells = []
            for name in caught:
                ids, _ = failed(name, folder)
                caught[name] += bool(ids)
                cells.append(short(ids) or "**yakalamadı**")
            rows.append("| %d | %s | %s | %s | %s |" % (number, group, text.replace("|", "\\|"), *cells))
        _, stored = coverage("pseudocode", base / ("error%d" % len(ERRORS)), base / ("error%d" % len(ERRORS)))
        print("Kodlama hatası: %d hatadan textual %d, pseudokod %d yakaladı" % (
            len(ERRORS), caught["textual"], caught["pseudocode"]))
        lines += ["## 1. Koda tek tek eklenen hatalar", "",
                  "%d hatadan textual test seti **%d**, pseudokod test seti **%d** tanesini yakaladı." % (
                      len(ERRORS), caught["textual"], caught["pseudocode"]), "",
                  "| No | Yer | Hata | Yakalayan textual testler | Yakalayan pseudokod testler |",
                  "|---|---|---|---|---|", *rows, "",
                  "- 9 numaralı hata davranışı değiştirmez: sayaç normal çalışmada 500'ü aşmaz. Pseudokod testi bunu, "
                  "sayacı elle 65.535 yaparak görür.",
                  "- 33 numaralı hata ancak arka arkaya çağrılarda görülür. Pseudokod testleri fonksiyonu bir kez "
                  "çağırdığı için geçer; bu koddaki kapsamları satır %d/%d, dal %d/%d, MC/DC %d/%d." % (
                      *stored["lines"], *stored["branches"], *stored["mcdc"]), ""]

        folder = copy_with(base / "count_down", COUNT_DOWN)
        text_ids, text_count = failed("textual", folder)
        code_ids, code_count = failed("pseudocode", folder)
        print("Geri sayan sayaç: kalan testler textual %d/%d, pseudokod %d/%d" % (
            len(text_ids), text_count, len(code_ids), code_count))
        lines += ["## 2. Davranış aynı, kod farklı", "",
                  "Sayaç 0'dan 500'e artmak yerine 500'den 0'a azalıyor.", "",
                  "| Test seti | Kalan test |", "|---|---|",
                  "| Textual | %d / %d |" % (len(text_ids), text_count),
                  "| Pseudokod | %d / %d (%s) |" % (len(code_ids), code_count, short(code_ids)), ""]

        folder = copy_with(base / "wrong_pseudocode", WRONG_ELSE)
        test_file = folder / "test_pseudocode.c"
        test_file.write_text(changed((TEST / "test_pseudocode.c").read_text(encoding="utf-8"), WRONG_TEST),
                             encoding="utf-8")
        code_ids, code_count = failed("pseudocode", folder, test_file)
        text_ids, text_count = failed("textual", folder)
        _, covered = coverage("pseudocode", folder, folder, test_file)
        print("Hatalı pseudokod: kalan testler pseudokod %d/%d (MC/DC %d/%d), textual %d/%d (%s)" % (
            len(code_ids), code_count, *covered["mcdc"], len(text_ids), text_count, short(text_ids)))
        lines += ["## 3. Hata pseudokod LLR'nin kendisinde", "",
                  "LLR-MODE_PSC-002'ye `ELSE SET currentMode TO MODE_OPERATIONAL` eklendi. Kod ve TC-MODE_PSC-005'in "
                  "beklenen değeri bu pseudokoda göre yazıldı. Maintenance mod bu kodda tek çağrı (10 ms) sürer.", "",
                  "| Test seti | Kalan test |", "|---|---|",
                  "| Hatalı pseudokoddan türetilen testler | %d / %d (satır %d/%d, dal %d/%d, MC/DC %d/%d) |" % (
                      len(code_ids), code_count, *covered["lines"], *covered["branches"], *covered["mcdc"]),
                  "| Textual | %d / %d (%s) |" % (len(text_ids), text_count, short(text_ids)), ""]

        folder = copy_with(base / "vague_text", [(WINDOW, WINDOW.replace("<", "<="))])
        same = copy_with(base / "same_code", [])
        test_file = folder / "test_textual.c"
        test_file.write_text(changed((TEST / "test_textual.c").read_text(encoding="utf-8"), VAGUE_TEST),
                             encoding="utf-8")
        vague_right, text_count = failed("textual", same, test_file)
        vague_wrong, _ = failed("textual", folder, test_file)
        text_ids, _ = failed("textual", folder)
        code_ids, _ = failed("pseudocode", folder)
        print("Muğlak textual LLR: kalan testler doğru kodda %d/%d, 5,01 s'yi kabul eden kodda %d/%d" % (
            len(vague_right), text_count, len(vague_wrong), text_count))
        lines += ["## 4. Textual LLR muğlak", "",
                  "LLR-MODE_TXT-002'den \"500'üncü çağrı dahildir\" çıkarıldı, geriye \"pencere 5 saniyedir\" kaldı. "
                  "Testler bu yüzden sonucu kesin olan 4 ve 6 saniyede yapıldı.", "",
                  "| Test seti | Son kabul 5,00 s (doğru kod) | Son kabul 5,01 s (`<=`) |", "|---|---|---|",
                  "| Muğlak LLR'den türetilen textual testler, kalan | %d / %d | %d / %d |" % (
                      len(vague_right), text_count, len(vague_wrong), text_count),
                  "| Asıl textual testler, kalan | 0 / %d | %d / %d (%s) |" % (
                      text_count, len(text_ids), text_count, short(text_ids)),
                  "| Pseudokod testleri, kalan | 0 / %d | %d / %d (%s) |" % (
                      code_count, len(code_ids), code_count, short(code_ids)), ""]

    (ROOT / "reports" / "comparison.md").write_text("\n".join(lines), encoding="utf-8")
    return 0


if __name__ == "__main__":
    sys.exit(main())
