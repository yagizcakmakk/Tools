#!/usr/bin/env python3
"""Seeds faults into copies of the source and runs the tests against each copy (SVP sections 6.4 and 6.5).

1. Interface faults (tools/interface_faults.csv): a call or a data item between two modules is wrong. Every fault has to fail an HLR
   test. This shows that the HLR tests exercise the data coupling and the control coupling of DTF1-SDD section 4.
2. Mutations: small automatic changes of operators, constants and statements. The LLR tests have to find them. A mutation that is not
   found has to be in tools/accepted_mutations.csv with the reason why it does not change the behaviour.

Usage: python3 tools/mutate.py [interface | mutations]
"""
import collections
import csv
import re
import shutil
import subprocess
import sys

import verify
from verify import BUILD, ROOT, SOURCES, TESTS, Failed, fresh, parallel, run

# The sanitizers are a part of the LLR test procedure, they find an index outside of an array
COMPILER = ['gcc', '-std=c99', '-O1', '-w', '-fsanitize=address,undefined', '-fno-sanitize-recover=all']
NUMBER = re.compile(r'(?<![\w.])(\d+\.\d+)F|(?<![\w.\[])(\d+)U(?!\w)')
SWAPS = {'<': '<=', '<=': '<', '>': '>=', '>=': '>', '==': '!=', '!=': '==', '&&': '||', '||': '&&', ' + ': ' - ', ' - ': ' + ',
         ' * ': ' / ', ' / ': ' * ', 'true': 'false', 'false': 'true', '|=': '=', '+=': '-='}
OPERATOR = re.compile(r'\|=|\+=|[<>=!]=|&&|\|\||(?<![-<>])[<>](?![<>=])| [-+*/] |\b(?:true|false)\b|!(?=[\w(])|<<')


def blank_comments(text):
    return re.sub(r'/\*.*?\*/', lambda m: re.sub(r'[^\n]', ' ', m.group()), text, flags=re.S)


def mutations_of(name):
    """(file, position, length, replacement) of every mutation of one file."""
    text = blank_comments((ROOT / 'source' / name).read_text())
    offset = 0
    for line in text.splitlines(keepends=True):
        code = line.strip()
        is_value = code.startswith('#define') and NUMBER.search(line)
        if code.startswith('#') and not is_value:
            offset += len(line)
            continue
        for m in NUMBER.finditer(line):
            digits = m.group(1) or m.group(2)
            decimals = len(digits.split('.')[1]) if '.' in digits else 0
            for change in (1, -1):
                value = float(digits) + change * 10.0 ** -decimals
                if value >= 0.0 or m.group(1):
                    yield name, offset + m.start(1 if m.group(1) else 2), len(digits), '%.*f' % (decimals, value)
        if not code.startswith('#') and not re.match(r'(static |const |typedef|extern )', code) or 'const' in code and '=' in code:
            for m in OPERATOR.finditer(line):
                if m.group() == '!':
                    yield name, offset + m.start(), 1, ' '
                elif m.group() in SWAPS and not re.match(r'\w[\w ]* \*', line[max(0, m.start() - 12):]):
                    yield name, offset + m.start(), len(m.group()), SWAPS[m.group()]
        # Statement on one line that is not a declaration and not a return
        if line.startswith('    ') and re.match(r'^(?!return\b)(break;|[\w>.\-\[\]]+(\(.*\)|\s*\|?=\s.*);)$', code):
            yield name, offset + line.index(code), len(code), ';'
        offset += len(line)


def build(work, name, text, objects):
    """Compiles one changed file, or all files after a change in a header, and links it with the unchanged rest."""
    shutil.rmtree(work, ignore_errors=True)
    shutil.copytree(ROOT / 'source', work)
    (work / name).write_text(text)
    changed = [s.split('/')[-1] for s in SOURCES] if name.endswith('.h') else [name]
    for c in changed:
        run([*COMPILER, '-c', work / c, '-o', work / (c[:-2] + '.o')])
    rest = [o for o in objects if o.stem + '.c' not in changed]
    run([*COMPILER, *[work / (c[:-2] + '.o') for c in changed], *rest, '-lm', '-o', work / 'tests'])


def failed_cases(program, level, timeout):
    """First failed test case, None if all passed."""
    try:
        result = subprocess.run([program, level], stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, errors='replace', timeout=timeout)
    except subprocess.TimeoutExpired:
        return 'timeout'
    failed = re.findall(r'^FAIL\s+\S+\s+(TC-\S+)', result.stdout, re.M)
    if failed:
        return failed[0] + (' and %d more' % (len(failed) - 1) if len(failed) > 1 else '')
    return None if re.search(r' 0 failed\s*$', result.stdout) else 'crash'


def interface_faults(objects):
    """Every fault between two modules has to fail an HLR test."""
    with open(ROOT / 'tools' / 'interface_faults.csv', newline='', encoding='utf-8') as f:
        faults = [r for r in csv.reader(f) if r and not r[0].startswith('#')]

    def execute(number, fault):
        identification, name, old, new = fault
        text = (ROOT / 'source' / name).read_text()
        if text.count(old) != 1:
            raise Failed('%s: %d matches in %s for: %s' % (identification, text.count(old), name, old))
        work = BUILD / 'faults' / ('i%d' % number)
        build(work, name, text.replace(old, new), objects)
        found = failed_cases(work / 'tests', 'hlr', 300)
        shutil.rmtree(work)
        return found
    results = parallel([(execute, n, f) for n, f in enumerate(faults)])
    lines = ['%-8s %-18s %-34s %s' % (f[0], f[1], found or 'NOT FOUND', '%s -> %s' % (f[2], f[3] or '(removed)'))
             for f, found in zip(faults, results)]
    return lines, len(faults), sum(r is None for r in results)


def mutations(objects):
    """Automatic small changes. LLR tests first, the HLR tests only for the rest."""
    names = [p.name for p in sorted((ROOT / 'source').glob('*.[ch]'))]
    todo = [m for n in names for m in mutations_of(n)]
    with open(ROOT / 'tools' / 'accepted_mutations.csv', newline='', encoding='utf-8') as f:
        accepted = {tuple(r[:4]): r[4] for r in csv.reader(f) if r and not r[0].startswith('#')}

    def execute(number, mutation):
        name, position, length, new = mutation
        text = (ROOT / 'source' / name).read_text()
        changed = text[:position] + new + text[position + length:]
        line = text.count('\n', 0, position)
        plain = blank_comments(text).splitlines()
        previous = next((' '.join(p.split()) for p in reversed(plain[:line]) if p.strip()), '')
        before, after = ' '.join(plain[line].split()), ' '.join(blank_comments(changed).splitlines()[line].split())
        work = BUILD / 'faults' / ('m%d' % number)
        try:
            build(work, name, changed, objects)
        except Failed:
            return name, line + 1, previous, before, after, 'not compiled', None
        found = failed_cases(work / 'tests', 'llr', 20)
        by_hlr = None if found else failed_cases(work / 'tests', 'hlr', 300)
        shutil.rmtree(work)
        return name, line + 1, previous, before, after, found, by_hlr
    results = parallel([(execute, n, m) for n, m in enumerate(todo)])
    lines, used = [], set()
    table = collections.OrderedDict()
    for name, line, previous, before, after, found, by_hlr in results:
        row = table.setdefault(name, collections.Counter())
        if found == 'not compiled':
            row['invalid'] += 1
            continue
        row['all'] += 1
        row['llr'] += bool(found)
        if not found:
            key = (name, previous, before, after)
            reason = accepted.get(key)
            used.add(key)
            row['accepted' if reason else 'open'] += 1
            lines.append('%s:%d  %s' % (name, line, 'accepted: ' + reason if reason else 'OPEN'))
            lines.append('    %s\n    %s\n    %s%s' % (previous, before, after, '\n    found by HLR test %s' % by_hlr if by_hlr else ''))
    head = ['%-20s %9s %18s %20s %6s' % ('File', 'Mutations', 'Found by LLR tests', 'Same behaviour', 'Open')]
    total = collections.Counter()
    for name, row in table.items():
        total.update(row)
        head.append('%-20s %9d %18d %20d %6d' % (name, row['all'], row['llr'], row['accepted'], row['open']))
    head.append('%-20s %9d %18d %20d %6d' % ('Total', total['all'], total['llr'], total['accepted'], total['open']))
    head += ['Changes that do not compile: %d' % total['invalid'], '', 'Not found by the LLR tests:', '']
    stale = [k for k in accepted if k not in used]
    lines += ['Accepted mutation that does not occur: %s: %s: %s -> %s' % k for k in stale]
    return head + lines, total['open'] + len(stale)


def main():
    what = sys.argv[1:] or ['interface', 'mutations']
    out = fresh('faults')
    (out / 'objects').mkdir()
    objects = [out / 'objects' / (s.split('/')[-1][:-2] + '.o') for s in TESTS + SOURCES]
    parallel([(run, [*COMPILER, '-Isource', '-Itest', '-c', s, '-o', o]) for s, o in zip(TESTS + SOURCES, objects)])
    is_ok = True
    if 'interface' in what:
        lines, count, missed = interface_faults(objects)
        print('Interface faults: %d, found by the HLR tests: %d\n' % (count, count - missed))
        print('\n'.join(lines) + '\n')
        is_ok = missed == 0
    if 'mutations' in what:
        lines, is_open = mutations(objects)
        print('Mutations\n')
        print('\n'.join(lines))
        is_ok = is_ok and is_open == 0
    return 0 if is_ok else 1


if __name__ == '__main__':
    try:
        sys.exit(main())
    except Failed as error:
        print(error)
        sys.exit(1)
