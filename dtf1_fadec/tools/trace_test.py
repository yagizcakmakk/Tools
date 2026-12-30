#!/usr/bin/env python3
"""Shows that every check of tools/trace.py can fail (DTF1-TQ section 4).

One defect per check is put into a copy of the project. The check has to report a gap, other checks may report one too.

Usage: python3 tools/trace_test.py
Exit code 0: every defect is found and the copy without a defect has no gap.
"""
import re
import shutil
import subprocess
import sys

from verify import BUILD, ROOT, parallel

SRD = 'docs/03_requirements/SOFTWARE_REQUIREMENTS.md'
SDD = 'docs/04_design/DESIGN_DESCRIPTION.md'
LLR = 'docs/04_design/llr/LLR_FUEL.md'
SVCP = 'docs/05_verification/TEST_CASES.md'
RESULT = 'reports/tests_hlr.txt'
# One line per check, in the order of the output of trace.py: file, text, text with the defect
DEFECTS = [
    (SRD, '| HLR-GEN-002 |', '| HLR-GEN-001 |'),
    (SRD, '| Performance, Interface |', '| Speed |'),
    (SRD, '| SYS-05 |', '| SYS-04 |'),
    (SRD, '| SYS-15 |', '| SYS-15, SYS-99 |'),
    (SRD, 'Biriken hata, sınırdan çıkışta itkiyi istek dışı yüksek tutardı.', '–'),
    (LLR, 'HLR-FUE-015', 'HLR-FUE-013'),
    (LLR, 'HLR-FUE-015', 'HLR-FUE-099'),
    (LLR, '- **Is Derived:** NO', '- **Is Derived:** YES'),
    (LLR, '### LLR-FUEL-002', '### LLR-FUEL-022'),
    (LLR, '`fuelInit`,', '`fuelStart`,'),
    ('source/fuel_control.c', '/* LLR-FUEL-013 */', ''),
    ('source/fuel_control.c', '/* LLR-FUEL-013 */', '/* LLR-FUEL-013, LLR-FUEL-099 */'),
    ('source/eec_util.c', '/* LLR-COMMON-004 */', ''),
    (SVCP, 'HLR-FUE-015', 'HLR-FUE-014'),
    (SVCP, 'LLR-FUEL-006', 'LLR-FUEL-005'),
    (SVCP, 'LLR-CHANNEL-002', 'LLR-CHANNEL-003'),
    (SVCP, '| LLR-FUEL-006 |', '| HLR-FUE-015 |'),
    ('test/test_hlr.c', ', CASE(TC_HLR_053)', ''),
    (SVCP, '| TC-HLR-053 | HLR', '| TC-HLR-054 | HLR'),
    (RESULT, 'PASS      3 TC-HLR-053', 'FAIL      3 TC-HLR-053'),
    (RESULT, 'PASS      3 TC-HLR-053', 'PASS      3 TC-HLR-053\nPASS      3 TC-HLR-099'),
    (SDD, '| CC-19 |', '| CC-20 |'),
    ('docs/01_plans/SVP.md', 'DTF1-SRD', 'DTF1-SRX'),
    ('docs/05_verification/VERIFICATION_RESULTS.md', 'PR-018', 'PR-099'),
    ('docs/01_plans/SVP.md', '`tools/trace.py`', '`tools/trase.py`')]


def trace(number, defect):
    """Output of trace.py in a copy of the project with one defect."""
    copy = BUILD / 'trace_test' / ('%02d' % number)
    shutil.rmtree(copy, ignore_errors=True)
    for part in ('docs', 'source', 'test', 'tools', 'reports'):
        shutil.copytree(ROOT / part, copy / part, ignore=shutil.ignore_patterns('__pycache__'))
    if defect:
        path = copy / defect[0]
        text = path.read_text(encoding='utf-8')
        if defect[1] not in text:
            sys.exit('defect %d does not fit any more: %s' % (number, defect[1]))
        path.write_text(text.replace(defect[1], defect[2]), encoding='utf-8')
    result = subprocess.run([sys.executable, 'tools/trace.py'], cwd=copy, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, encoding='utf-8')
    return result.returncode, re.findall(r'^(.{86}) +\d+  (OK|GAP: .*)$', result.stdout, re.M)


def main():
    outputs = parallel([(trace, n, d) for n, d in enumerate([None, *DEFECTS])])
    code, checks = outputs[0]
    is_ok = code == 0 and len(checks) == len(DEFECTS)
    print('Without a defect: %d checks, %d with gaps\n' % (len(checks), sum(c[1] != 'OK' for c in checks)))
    for number, (defect, (code, found)) in enumerate(zip(DEFECTS, outputs[1:]), 1):
        is_found = code == 1 and len(found) == len(DEFECTS) and found[number - 1][1] not in ('OK', checks[number - 1][1])
        is_ok = is_ok and is_found
        print('%2d  %-9s %-86s %s' % (number, 'found' if is_found else 'NOT FOUND', checks[number - 1][0].strip() if checks else '', defect[0].split('/')[-1]))
    print('\n%d defects, %s' % (len(DEFECTS), 'all found' if is_ok else 'FAILED'))
    return 0 if is_ok else 1


if __name__ == '__main__':
    sys.exit(main())
