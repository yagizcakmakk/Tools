#!/usr/bin/env python3
"""Checks the trace data in both directions and writes docs/05_verification/TRACE.md (DTF1-TRACE).

Usage: python3 tools/trace.py
Needs reports/tests_llr.txt and reports/tests_hlr.txt (step "tests" of tools/verify.py).
Exit code 0: no gap.
"""
import csv
import pathlib
import re
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
DOCS = ROOT / 'docs'
TRACE = DOCS / '05_verification' / 'TRACE.md'
MODULES = {'COMMON': 'eec_util.c', 'SIGNAL': 'signal_select.c', 'OVERSPEED': 'overspeed.c', 'MODE': 'engine_mode.c', 'FUEL': 'fuel_control.c',
           'CHANNEL': 'channel_control.c', 'APP': 'eec_app.c'}
TEST_FILES = {'COMMON': 'test_common.c', 'SIGNAL': 'test_signal.c', 'OVERSPEED': 'test_overspeed.c', 'MODE': 'test_mode.c', 'FUEL': 'test_fuel.c',
              'CHANNEL': 'test_channel.c', 'APP': 'test_app.c', 'HLR': 'test_hlr.c', 'LOOP': 'test_loop.c'}


TYPES = {'Functional', 'Operational', 'Performance', 'Interface', 'Safety', 'Constraint'}


def rows(path, first):
    """Table rows whose first cell matches the expression."""
    for line in path.read_text(encoding='utf-8').splitlines():
        cells = [c.strip() for c in line.strip().strip('|').split('|')]
        if line.startswith('|') and re.fullmatch(first, cells[0]):
            yield cells


def duplicates(names):
    names = list(names)
    return [n for n in names if names.count(n) > 1]


def split_ids(text):
    return re.findall(r'(?:SYS|HLR|LLR|TC)-[A-Z0-9-]*\d', text)


def natural(name):
    return [int(p) if p.isdigit() else p for p in re.split(r'(\d+)', name)]


def code_names(text):
    """Names of the code in a requirement: `name`, `pointer->member`, MACRO_NAME. The symbols of formulas are not names."""
    quoted = [q for q in re.findall(r'`([^`]+)`', text) if re.fullmatch(r'[A-Za-z_][\w.>\[\]-]*', q)]
    return {n for q in quoted for n in re.findall(r'[A-Za-z_]\w*', q)} | set(re.findall(r'\b[A-Z][A-Z0-9]*_[A-Z0-9_]+\b', text))


def read_llrs():
    llrs = {}
    for path in sorted((DOCS / '04_design' / 'llr').glob('LLR_*.md')):
        for block in re.split(r'^### (?=LLR-)', path.read_text(encoding='utf-8'), flags=re.M)[1:]:
            fields = dict(re.findall(r'^- \*\*(.+?):\*\* (.*)$', block, re.M))
            name = fields['Requirement ID'].strip('`')
            llrs[name] = {'heading': block.split('\n', 1)[0].strip(), 'module': path.stem[4:], 'trace': split_ids(fields['Trace Data']),
                          'derived': fields['Is Derived'] == 'YES', 'reason': fields['Rationale / Justification'],
                          'robust': fields['Is Robustness'] == 'YES', 'method': fields['Verification Method'], 'type': fields['Requirement Type'],
                          'names': code_names(fields['Requirement Description'])}
    return llrs


def read_code():
    """Function -> tags. A range "LLR-X-001 .. LLR-X-003" stands for all its members."""
    code = {}
    for path in sorted((ROOT / 'source').glob('*.c')):
        lines, name = path.read_text(encoding='utf-8').splitlines(), None
        for i, line in enumerate(lines):
            m = re.match(r'[a-z][\w ]*?[ *](\w+)\(', line)
            if m and ';' not in line and '=' not in line:
                k = i
                while not lines[k].rstrip().endswith(')') and not lines[k].rstrip().endswith(';'):
                    k += 1
                if lines[k].rstrip().endswith(')') and lines[k + 1] == '{':
                    name = m.group(1)
                    code[(path.name, name)] = []
            if line == '}':
                name = None
            tags = re.findall(r'LLR-[A-Z]+-\d+(?: \.\. LLR-[A-Z]+-\d+)?', line)
            for tag in tags:
                first, _, last = tag.partition(' .. ')
                prefix, start = first.rsplit('-', 1)
                stop = last.rsplit('-', 1)[1] if last else start
                for number in range(int(start), int(stop) + 1):
                    code.setdefault((path.name, name), []).append('%s-%03d' % (prefix, number))
    return code


def read_results():
    results = {}
    for level in ('llr', 'hlr'):
        for m in re.finditer(r'^(PASS|FAIL)\s+(\d+) (TC-\S+)$', (ROOT / 'reports' / ('tests_%s.txt' % level)).read_text(), re.M):
            results[m.group(3)] = (m.group(1), int(m.group(2)))
    return results


def documents():
    """Document number -> file, from the head tables."""
    found = {}
    for path in sorted(DOCS.rglob('*.md')):
        for cells in rows(path, r'DTF1-[A-Z-]+'):
            if len(cells) == 5 and re.fullmatch(r'\d+\.\d+', cells[1]):
                found[cells[0]] = path
                break
    return found


def main():
    system = {c[0]: c for c in rows(DOCS / '03_requirements' / 'SYSTEM_REQUIREMENTS.md', r'SYS-\d+')}
    hlrs = {c[0]: {'type': c[2], 'derived': c[3] == 'E', 'trace': split_ids(c[4]), 'method': c[5], 'reason': c[6]}
            for c in rows(DOCS / '03_requirements' / 'SOFTWARE_REQUIREMENTS.md', r'HLR-[A-Z]+-\d+')}
    llrs, code, results = read_llrs(), read_code(), read_results()
    cases = {c[0]: {'trace': split_ids(c[1]), 'kind': c[2]} for c in rows(DOCS / '05_verification' / 'TEST_CASES.md', r'TC-[A-Z]+-\d+') if len(c) == 5}
    sdd = (DOCS / '04_design' / 'DESIGN_DESCRIPTION.md').read_text(encoding='utf-8')
    by_architecture = {c[0] for c in rows(DOCS / '04_design' / 'DESIGN_DESCRIPTION.md', r'HLR-[A-Z]+-\d+')}
    functions = {}
    for path in sorted((ROOT / 'test').glob('test_*.c')):
        text = path.read_text(encoding='utf-8')
        called = set(re.findall(r'CASE\((\w+)\)', text))
        for name in re.findall(r'^static void (TC_\w+)\(void\)', text, re.M):
            functions[name.replace('_', '-')] = (path.name, name in called)

    parents = lambda child, items: [k for k in sorted(items, key=natural) if child in items[k]['trace']]
    tags = lambda name: [k for k, found in code.items() if name in found]
    checks = []

    def check(text, count, gaps):
        checks.append((text, count, sorted(set(gaps), key=natural)))

    # Form (REQ-STD-01 .. 04, DES-STD-46)
    ids = {'SYSTEM_REQUIREMENTS.md': r'(?:SYS|ASM)-\d+', 'SOFTWARE_REQUIREMENTS.md': r'HLR-[A-Z]+-\d+'}
    names = [c[0] for file, first in ids.items() for c in rows(DOCS / '03_requirements' / file, first)]
    names += [h for p in (DOCS / '04_design' / 'llr').glob('LLR_*.md') for h in re.findall(r'^### (LLR-\S+)', p.read_text(encoding='utf-8'), re.M)]
    names += [c[0] for c in rows(DOCS / '05_verification' / 'TEST_CASES.md', r'TC-[A-Z]+-\d+') if len(c) == 5]
    check('Her numara (SYS, ASM, HLR, LLR, TC) tektir', len(names), duplicates(names))
    check('Her HLR ve LLR\'nin türü ve doğrulama yöntemi standartta tanımlı', len(hlrs) + len(llrs),
          [n for n, r in {**hlrs, **llrs}.items() if not set(r['type'].split(', ')) <= TYPES or r['method'] not in ('Test', 'Analysis', 'Review')])
    # System requirements and high-level requirements
    check('Her SYS en az bir HLR\'ye iner', len(system), [s for s in system if not parents(s, hlrs)])
    check('Her HLR\'nin izi var olan bir SYS\'yi gösterir', len(hlrs), [h for h in hlrs if not hlrs[h]['trace'] or set(hlrs[h]['trace']) - set(system)])
    check('Türetilmiş HLR\'lerin gerekçesi yazılı', sum(h['derived'] for h in hlrs.values()),
          [n for n, h in hlrs.items() if h['derived'] and len(h['reason']) < 10])
    # High-level and low-level requirements
    check('Her HLR en az bir LLR\'ye iner ya da SDD bölüm 10\'da mimariyle karşılanır', len(hlrs),
          [h for h in hlrs if not parents(h, llrs) and h not in by_architecture])
    check('Her LLR var olan bir HLR\'yi gösterir ya da türetilmiştir', len(llrs),
          [n for n, r in llrs.items() if (not r['trace'] and not r['derived']) or set(r['trace']) - set(hlrs)])
    check('Türetilmiş LLR\'lerin gerekçesi yazılı', sum(r['derived'] for r in llrs.values()),
          [n for n, r in llrs.items() if r['derived'] and len(r['reason']) < 10])
    check('LLR başlığı, numarası ve modülü birbirini tutar, numaralar atlamaz', len(llrs),
          [n for n, r in llrs.items() if r['heading'] != n or n.split('-')[1] != r['module']]
          + ['LLR-%s-%03d' % (m, i + 1) for m in MODULES for i in range(sum(r['module'] == m for r in llrs.values()))
             if 'LLR-%s-%03d' % (m, i + 1) not in llrs])
    sources = ' '.join(re.sub(r'/\*.*?\*/', ' ', s.read_text(encoding='utf-8'), flags=re.S) for s in (ROOT / 'source').glob('*.[ch]'))
    known_names = set(re.findall(r'[A-Za-z_]\w*', sources))
    check('LLR metnindeki her kod adı kaynak kodda var (DES-STD-44)', sum(len(r['names']) for r in llrs.values()),
          ['%s: %s' % (n, name) for n, r in llrs.items() for name in r['names'] - known_names])
    # Code
    check('Her LLR kendi modülünün kodunda etiketli', len(llrs),
          [n for n, r in llrs.items() if MODULES[r['module']] not in [f for f, _ in tags(n)]])
    check('Koddaki her etiket var olan bir LLR\'dir', sum(len(t) for t in code.values()), [t for found in code.values() for t in found if t not in llrs])
    check('Her fonksiyonda en az bir LLR etiketi var, fonksiyon dışında etiket yok', len(code),
          ['%s: %s' % k for k, found in code.items() if not found or k[1] is None])
    # Tests
    tested = {**hlrs, **llrs}
    level = lambda name: 'HLR' if name.split('-')[1] in ('HLR', 'LOOP') else 'LLR'
    check('Yöntemi Test olan her HLR\'nin HLR testi var', sum(h['method'] == 'Test' for h in hlrs.values()),
          [h for h in hlrs if hlrs[h]['method'] == 'Test' and not [c for c in parents(h, cases) if level(c) == 'HLR']])
    check('Yöntemi Test olan her LLR\'nin LLR testi var', sum(r['method'] == 'Test' for r in llrs.values()),
          [r for r in llrs if llrs[r]['method'] == 'Test' and not [c for c in parents(r, cases) if level(c) == 'LLR']])
    check('Sağlamlık gereksinimi olan her LLR\'nin R türünde testi var', sum(r['robust'] for r in llrs.values()),
          [n for n, r in llrs.items() if r['robust'] and not [c for c in parents(n, cases) if cases[c]['kind'] == 'R']])
    check('Her test durumu kendi düzeyinde var olan bir gereksinimi gösterir', len(cases),
          [c for c in cases if not cases[c]['trace'] or [t for t in cases[c]['trace'] if t not in tested or not t.startswith(level(c))]])
    check('Her test durumunun prosedürü (test fonksiyonu) var ve çağrılıyor', len(cases),
          [c for c in cases if not functions.get(c, ('', False))[1] or functions[c][0] != TEST_FILES[c.split('-')[1]]])
    check('Her test fonksiyonu SVCP\'de tanımlı', len(functions), [f for f in functions if f not in cases])
    check('Her test durumunun sonucu PASS', len(cases), [c for c in cases if results.get(c, ('', 0))[0] != 'PASS'])
    check('SVCP\'de olmayan sonuç yok', len(results), [r for r in results if r not in cases])
    # Couplings, records, documents
    with open(ROOT / 'tools' / 'interface_faults.csv', newline='', encoding='utf-8') as f:
        faults = {row[0] for row in csv.reader(f) if row and not row[0].startswith('#')}
    couplings = set(re.findall(r'^\| ((?:CC|DC)-\d+) \|', sdd, re.M))
    check('SDD bölüm 4\'teki her bağlaşım için arayüz hatası denenmiş', len(couplings), couplings ^ faults)
    known = documents()
    texts = {p: p.read_text(encoding='utf-8') for p in DOCS.rglob('*.md') if p != TRACE}
    used = {m for t in texts.values() for m in re.findall(r'\bDTF1-[A-Z]+(?:-[A-Z]+)*\b', t)} - {'DTF1-AS'}
    check('Dokümanlarda adı geçen her doküman var', len(used),
          [u for u in used if u not in known and u != 'DTF1-TRACE' and not [k for k in known if k.startswith(u + '-')]])
    reports = set(re.findall(r'^### (PR-\d+)', texts.get(DOCS / '06_configuration' / 'PROBLEM_REPORTS.md', ''), re.M))
    mentioned = {m for t in texts.values() for m in re.findall(r'\bPR-\d{3}\b', t)}
    check('Adı geçen her problem raporu DTF1-PR\'de var', len(mentioned), mentioned - reports)
    paths = {(p, m) for p, t in texts.items() for m in re.findall(r'`((?:docs|source|test|tools|reports)/[\w./-]+?)/?`', t)}
    check('Dokümanlarda adı geçen her dosya var', len({m for _, m in paths}),
          ['%s: %s' % (p.name, m) for p, m in paths if not (ROOT / m).exists() and '*' not in m and 'TRACE' not in m])

    text = render(checks, system, hlrs, llrs, code, cases, results, functions, parents, tags, by_architecture)
    TRACE.write_text(text, encoding='utf-8')
    for name, count, gaps in checks:
        print('%-86s %4d  %s' % (name, count, 'OK' if not gaps else 'GAP: ' + ', '.join(gaps)))
    print('\n%d checks, %d with gaps' % (len(checks), sum(bool(g) for _, _, g in checks)))
    return 1 if any(g for _, _, g in checks) else 0


def render(checks, system, hlrs, llrs, code, cases, results, functions, parents, tags, by_architecture):
    joined = lambda items: ', '.join(items) if items else '–'
    where = lambda name: joined(['`%s`' % f for _, f in tags(name)])
    out = ['# DTF-1 EEC Uygulama Yazılımı: İz Verisi', '',
           '| Doküman no | Sürüm | Tarih | DO-178C | Kontrol kategorisi |', '|---|---|---|---|---|', '| DTF1-TRACE | 1.1 | 2026-12-30 | 11.21 | CC1 |', '',
           '| Hazırlayan | Bağımsız gözden geçirme | Onay |', '|---|---|---|',
           '| `tools/trace.py` (Claude\'un yazdığı betik) | Yapılmadı (açık) | Yapılmadı (açık) |', '',
           'Bu doküman elle değiştirilmez. `python3 tools/verify.py trace` onu gereksinim dokümanlarından, koddaki LLR etiketlerinden, SVCP\'den '
           've test sonuçlarından üretir ve boşluk bulursa hata koduyla biter. Betik nitelendirilmiş bir araç değildir (DTF1-TQ); izin doğruluğu, '
           'yani bir gereksinimin gerçekten karşılanıp karşılanmadığı, gözden geçirmeyle değerlendirilir (DTF1-REV).', '',
           '## 1. Denetim sonuçları', '', '| Denetim | Sayı | Sonuç |', '|---|---|---|']
    out += ['| %s | %d | %s |' % (t, n, 'Boşluk yok' if not g else '**Boşluk:** ' + ', '.join(g)) for t, n, g in checks]
    out += ['', '## 2. Sistem gereksinimi – HLR', '', '| SYS | HLR |', '|---|---|']
    out += ['| %s | %s |' % (s, joined(parents(s, hlrs))) for s in system]
    out += ['', '## 3. HLR – SYS, LLR, HLR testi', '', '"T": türetilmiş gereksinim. Sonuçlar bölüm 6\'dadır.', '',
            '| HLR | T | SYS | LLR | Test durumu |', '|---|---|---|---|---|']
    for h in hlrs:
        below = parents(h, llrs)
        out.append('| %s | %s | %s | %s | %s |' % (h, 'E' if hlrs[h]['derived'] else '', joined(hlrs[h]['trace']),
                                                 joined(below) if below else 'Mimari (SDD bölüm 10)' if h in by_architecture else '–',
                                                 joined(parents(h, cases)) if hlrs[h]['method'] == 'Test' else 'Analiz (SVCP bölüm 5)'))
    out += ['', '## 4. LLR – HLR, kod, LLR testi', '', '| LLR | T | HLR | Fonksiyon | Test durumu |', '|---|---|---|---|---|']
    out += ['| %s | %s | %s | %s | %s |' % (n, 'E' if r['derived'] else '', joined(r['trace']), where(n), joined(parents(n, cases))) for n, r in llrs.items()]
    out += ['', '## 5. Kod – LLR', '', '| Dosya | Fonksiyon | LLR |', '|---|---|---|']
    out += ['| `%s` | `%s` | %s |' % (f, n, joined(sorted(set(found), key=natural))) for (f, n), found in code.items()]
    out += ['', '## 6. Test durumu – gereksinim, prosedür, sonuç', '',
            'Sonuçlar `reports/tests_llr.txt` ve `reports/tests_hlr.txt` dosyalarından okunur.', '',
            '| Test durumu | Gereksinim | Prosedür | Denetim | Sonuç |', '|---|---|---|---|---|']
    for c in cases:
        passed, count = results.get(c, ('yok', 0))
        out.append('| %s | %s | `%s` | %d | %s |' % (c, joined(cases[c]['trace']), functions.get(c, ('yok',))[0], count, passed))
    return '\n'.join(out) + '\n'


if __name__ == '__main__':
    sys.exit(main())
