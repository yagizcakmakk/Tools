#!/usr/bin/env python3
"""Builds the delivery and runs the whole verification of the DTF-1 application software.

Usage: python3 tools/verify.py [--faults] [step ...]
Without a step all steps run. --faults adds the seeded faults (tools/mutate.py), they take some minutes.
Every step writes reports/<step>.txt. The reports hold no times and no absolute paths, so git shows real changes only.
Exit code 0: every step passed.
"""
import concurrent.futures
import csv
import graphlib
import hashlib
import os
import pathlib
import re
import shutil
import subprocess
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
BUILD = ROOT / 'build'
REPORTS = ROOT / 'reports'
SOURCES = sorted(p.relative_to(ROOT).as_posix() for p in (ROOT / 'source').glob('*.c'))
TESTS = sorted(p.relative_to(ROOT).as_posix() for p in (ROOT / 'test').glob('*.c'))

CPU = '-mcpu=cortex-m7 -mfpu=fpv5-sp-d16 -mfloat-abi=hard -mthumb'.split()
WARNINGS = ('-std=c99 -pedantic -Wall -Wextra -Wconversion -Wsign-conversion -Wshadow -Wfloat-equal -Wcast-qual '
            '-Wmissing-prototypes -Wstrict-prototypes -Wswitch-default -Wundef -Wdouble-promotion -Wredundant-decls '
            '-Werror').split()
# Options of the delivered object code (SDP section 5)
TARGET = CPU + ('-O1 -ffp-contract=off -fno-builtin -fno-tree-loop-distribute-patterns -fno-if-conversion '
                '-fno-if-conversion2 -fno-ssa-phiopt').split()
TEST_WARNINGS = '-std=c99 -pedantic -Wall -Wextra -Wconversion -Wshadow -Wmissing-prototypes -Wstrict-prototypes -Werror'.split()
INCLUDE = ['-Isource', '-Itest']
ARM = 'arm-none-eabi-'
LIBRARY = 'libdtf1_as.a'
# Compiler of the same series with the corrections up to 2024-09-04 and the options that give it the settings of arm-none-eabi-gcc
NEWER = 'arm-linux-gnueabihf-gcc-13'
NEWER_OPTIONS = '-ffreestanding -fshort-enums -fno-pie -fno-stack-protector -fno-asynchronous-unwind-tables'.split()
MISRACHECK_COMMIT = '7703e5a'  # Branch claude/project-thread-raovh2 of this repository
QEMU = ('qemu-system-arm -M mps2-an500 -nographic -monitor none -serial none').split()
LEVELS = ('llr', 'hlr')


class Failed(Exception):
    pass


def run(command, cwd=ROOT, env=None, check=True, timeout=900):
    """Runs a command and returns its output."""
    result = subprocess.run([str(c) for c in command], cwd=cwd, env={**os.environ, 'LC_ALL': 'C', **(env or {})}, timeout=timeout,
                            stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, errors='replace')
    if check and result.returncode != 0:
        raise Failed('%s\nexit code %d\n%s' % (' '.join(str(c) for c in command)[:300], result.returncode, result.stdout[-3000:]))
    return result.stdout


def fresh(name):
    path = BUILD / name
    shutil.rmtree(path, ignore_errors=True)
    path.mkdir(parents=True)
    return path


def parallel(calls):
    with concurrent.futures.ThreadPoolExecutor(max_workers=os.cpu_count()) as pool:
        return [f.result() for f in [pool.submit(*call) for call in calls]]


# --- environment, documents, warnings, static analysis -----------------------------------------------------------------------------
def step_environment():
    """The installed tools have the versions of DTF1-SECI."""
    seci = (ROOT / 'docs' / '06_configuration' / 'ENVIRONMENT.md').read_text(encoding='utf-8')
    planned = dict(re.findall(r'^\| `([\w-]+)` \| `([^`]+)` \|', seci, re.M))
    installed = {'python3': '%d.%d.%d' % sys.version_info[:3]}
    text = run(['dpkg-query', '-W', '-f', '${Package} ${Version}\\n', *sorted(set(planned) - set(installed))], check=False)
    installed.update(re.findall(r'^([\w-]+) (\S+)$', text, re.M))
    lines = ['%-28s %-28s %s' % (n, v, 'as in DTF1-SECI' if installed.get(n) == v else 'DIFFERENT: ' + installed.get(n, 'not installed'))
             for n, v in planned.items()]
    if not planned or any('DIFFERENT' in li for li in lines):
        raise Failed('\n'.join(lines))
    return '\n'.join(lines) + '\n'


def step_documents():
    return run([sys.executable, 'tools/build_docs.py', '--check'])


def step_compile():
    """Three compilers, every warning is an error."""
    lines = ['Options: ' + ' '.join(WARNINGS), '']
    for compiler, extra in (('gcc', []), ('clang', []), (ARM + 'gcc', TARGET)):
        out = fresh('compile_' + compiler)
        parallel([(run, [compiler, *WARNINGS, *extra, '-c', s, '-o', out / (pathlib.Path(s).stem + '.o')]) for s in SOURCES])
        lines.append('%-20s %d files, 0 warnings' % (compiler, len(SOURCES)))
    return '\n'.join(lines) + '\n'


def load_deviations():
    """tools/deviations.csv: tool, guideline, file, text that the finding contains, deviation of the code standard."""
    with open(ROOT / 'tools' / 'deviations.csv', newline='', encoding='utf-8') as f:
        return [tuple(row) for row in csv.reader(f) if row and not row[0].startswith('#')]


def step_static():
    """MISRA with two tools, Clang Static Analyzer, GCC analyzer. Every finding needs an accepted deviation."""
    out = fresh('static')
    archive = subprocess.run(['git', 'archive', MISRACHECK_COMMIT, 'misracheck'], cwd=ROOT.parent, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL)
    if archive.returncode != 0:
        raise Failed('misracheck is read from commit %s of the Git repository, this folder is not part of it' % MISRACHECK_COMMIT)
    subprocess.run(['tar', '-x', '-C', str(out)], input=archive.stdout, check=True)
    run([sys.executable, out / 'misracheck' / 'misracheck.py', 'check', 'source', '--platform', 'arm32', '--lang', 'en', '-q',
         '--formats', 'csv', '-o', out / 'result', '--fail-on', 'never'])
    findings = []
    with open(out / 'result' / 'findings.csv', newline='', encoding='utf-8-sig') as f:
        for row in csv.DictReader(f):
            findings.append(('misracheck', row['Guideline'], pathlib.Path(row['File']).name, row['Line'], row['Description']))
    text = run(['cppcheck', '--std=c99', '--enable=all', '--inconclusive', '--addon=misra', '--suppress=missingIncludeSystem',
                '--suppress=checkersReport', '-q', '--template={file}|{line}|{id}|{message}', 'source'])
    for line in text.splitlines():
        parts = line.split('|')
        if len(parts) == 4 and parts[0].startswith('source/'):
            code = (ROOT / parts[0]).read_text().splitlines()[int(parts[1]) - 1].strip()
            message = code if parts[2].startswith('misra') else parts[3]
            findings.append(('cppcheck', parts[2], pathlib.Path(parts[0]).name, parts[1], message))
    analyzers = {'clang --analyze': ['clang', '--analyze', '--analyzer-output', 'text', '-std=c99', '-Xclang', '-analyzer-config',
                                     '-Xclang', 'aggressive-binary-operation-simplification=true'],
                 'gcc -fanalyzer': ['gcc', '-fanalyzer', '-std=c99', '-O1', '-c', '-o', '/dev/null']}
    lines, is_ok = [], True
    for name, command in analyzers.items():
        texts = parallel([(run, [*command, s]) for s in SOURCES])
        count = sum(t.count('warning:') for t in texts)
        is_ok = is_ok and count == 0
        lines.append('%-18s %d files, %d findings' % (name, len(SOURCES), count) + ('\n' + '\n'.join(texts) if count else ''))
    deviations, used = load_deviations(), set()
    lines += ['', 'MISRA C:2012 and style findings. The last column is the deviation in section 7 of the code standard.', '']
    for tool, rule, file, line, message in sorted(findings, key=lambda f: (f[0], f[1], f[2], int(f[3]))):
        match = [d for d in deviations if d[0] == tool and d[1] == rule and d[2] == file and d[3] in message]
        used.update(match)
        is_ok = is_ok and bool(match)
        lines.append('%-11s %-28s %-18s %4s  %s' % (tool, rule, file, line, match[0][4] if match else 'NOT ACCEPTED: ' + message))
    for stale in sorted(set(deviations) - used):
        is_ok = False
        lines.append('Deviation without a finding: ' + ', '.join(stale))
    lines.append('\n%d findings, %d without an accepted deviation' % (len(findings), sum('NOT ACCEPTED' in li for li in lines)))
    if not is_ok:
        raise Failed('\n'.join(lines))
    return '\n'.join(lines) + '\n'


def functions(path):
    """Name, first line and body of every function of a source file, comments removed."""
    text = path.read_text()
    text = re.sub(r'/\*.*?\*/', lambda m: re.sub(r'[^\n]', ' ', m.group()), text, flags=re.S)
    for m in re.finditer(r'^[a-z][\w ]*?[ *](\w+)\(([^;{}]*)\)\n\{', text, re.M):
        depth, end = 0, m.end() - 1
        while True:
            depth += {'{': 1, '}': -1}.get(text[end], 0)
            end += 1
            if depth == 0:
                break
        yield m.group(1), text.count('\n', 0, m.start()) + 1, text[m.end() - 1:end]


def step_metrics():
    """Complexity, nesting, length (CODE-STD-32, CODE-STD-10), direction of the calls (DES-STD-111, CODE-STD-04)."""
    lines, is_ok = ['%-20s %-20s %10s %8s %6s' % ('File', 'Function', 'Complexity', 'Nesting', 'Lines')], True
    for source in SOURCES:
        for name, _, body in functions(ROOT / source):
            complexity = 1 + len(re.findall(r'\b(?:if|for|while|case)\b|&&|\|\||\?', body))
            nesting, depth, stack = 0, 0, []
            for token in re.findall(r'\b(?:if|for|while|switch)\b|[{}]', body):
                if token == '{':
                    stack.append(depth)
                    depth += 1
                    nesting = max(nesting, depth - 1)
                elif token == '}':
                    depth = stack.pop()
            length = body.count('\n') + 1
            is_ok = is_ok and complexity <= 15 and nesting <= 4 and length <= 100
            lines.append('%-20s %-20s %10d %8d %6d' % (pathlib.Path(source).name, name, complexity, nesting, length))
    longest = max((len(li), '%s:%d' % (s.name, n)) for s in (ROOT / 'source').glob('*.[ch]') for n, li in enumerate(s.read_text().splitlines(), 1))
    is_ok = is_ok and longest[0] <= 160
    lines += ['', 'Limits: complexity 15, nesting 4, 100 lines (CODE-STD-32), 160 characters in a line (CODE-STD-10)',
              'Longest line: %d characters' % longest[0] + ('' if longest[0] <= 160 else ' (%s)' % longest[1])]
    code = sum(1 for s in (ROOT / 'source').glob('*.[ch]') for li in re.sub(r'/\*.*?\*/', '', s.read_text(), flags=re.S).splitlines() if li.strip())
    lines.append('Lines of code without comments and empty lines, headers included: %d' % code)
    bodies = {name: (pathlib.Path(s).stem, body) for s in SOURCES for name, _, body in functions(ROOT / s)}
    calls = {name: {c for c in re.findall(r'\b(\w+)\(', body) if c in bodies} for name, (_, body) in bodies.items()}
    modules = {m: sorted({bodies[c][0] for n in calls if bodies[n][0] == m for c in calls[n]} - {m}) for m in sorted({b[0] for b in bodies.values()})}
    lines += ['', 'Calls between the modules (DES-STD-111):'] + ['  %-16s -> %s' % (m, ', '.join(c) or 'none') for m, c in modules.items()]
    try:
        for graph in (calls, modules):
            graphlib.TopologicalSorter(graph).prepare()
        lines.append('No recursion, no circle between the modules')
    except graphlib.CycleError as error:
        is_ok = False
        lines.append('Circle: ' + ' -> '.join(error.args[1]))
    if not is_ok:
        raise Failed('\n'.join(lines))
    return '\n'.join(lines) + '\n'


# --- tests on the computer ----------------------------------------------------------------------------------------------
def result_of(text):
    m = re.search(r'(\d+) test cases, (\d+) failed\s*$', text)
    if not m or int(m.group(2)) != 0 or int(m.group(1)) == 0:
        raise Failed(text[-3000:])
    return int(m.group(1))


def step_tests():
    """All tests with gcc and sanitizers and with clang. Both have to print the same."""
    out = fresh('tests')
    builds = {'gcc': ['gcc', '-O1', '-g', '-fsanitize=address,undefined', '-fno-sanitize-recover=all'], 'clang': ['clang', '-O2']}
    parallel([(run, [*c, *TEST_WARNINGS, *INCLUDE, *TESTS, *SOURCES, '-lm', '-o', out / n]) for n, c in builds.items()])
    texts = dict(zip([(n, k) for n in builds for k in LEVELS],
                     parallel([(run, [out / n, k]) for n in builds for k in LEVELS])))
    lines = []
    for level in LEVELS:
        count = result_of(texts['gcc', level])
        if texts['gcc', level] != texts['clang', level]:
            raise Failed('gcc and clang print different results (%s)' % level)
        (REPORTS / ('tests_%s.txt' % level)).write_text(texts['gcc', level])
        lines.append('%s tests: %d test cases, 0 failed' % (level.upper(), count))
    lines += ['', 'gcc: %s' % ' '.join(builds['gcc'][1:]), 'clang: %s' % ' '.join(builds['clang'][1:]),
              'Both programs print the same results, see tests_llr.txt and tests_hlr.txt']
    return '\n'.join(lines) + '\n'


def step_channels():
    """All states of the channel decision (HLR-CHN-007)."""
    out = fresh('channels')
    run(['gcc', *TEST_WARNINGS, '-O1', '-fsanitize=address,undefined', '-fno-sanitize-recover=all', '-Isource',
         'test/analysis/channel_states.c', 'source/channel_control.c', '-o', out / 'channels'])
    return run([out / 'channels'])


def step_campaign():
    """10 000 closed loop runs with random faults, engines that differ from the nominal one, and a random pilot."""
    out = fresh('campaign')
    run(['gcc', *TEST_WARNINGS, '-O2', *INCLUDE, 'test/analysis/fault_campaign.c', 'test/engine_model.c', *SOURCES, '-lm',
         '-o', out / 'campaign'])
    parts = {'engine': 'Engines and fuel valves that differ from the nominal ones', 'flight': 'Faults in flight that can be detected',
             'range': 'One sensor wrong inside of its range', 'slow': 'One sensor drifts slowly through the tolerance of its comparison',
             'lever': 'Thrust lever pushed beyond its measured range', 'start': 'Faults during the start',
             'pilot': 'No fault: random use of the lever and of the master switch',
             'both': 'One fault and random use of the lever and of the master switch'}
    texts = parallel([(run, [out / 'campaign', p]) for p in parts])
    return '\n'.join('%s\n%s\n%s' % (title, '-' * len(title), text) for title, text in zip(parts.values(), texts))


def step_coverage():
    """Structural coverage of the LLR tests and of the HLR tests, each measured with two tools."""
    lines, is_ok = [], True
    # Clang: only the delivered sources are instrumented
    out = fresh('coverage_clang')
    parallel([(run, ['clang', '-std=c99', '-O0', '-g', '-fprofile-instr-generate', '-fcoverage-mapping', '-fcoverage-mcdc', '-c', s,
                     '-o', out / (pathlib.Path(s).stem + '.o')]) for s in SOURCES]
             + [(run, ['clang', '-std=c99', '-O1', *INCLUDE, '-c', t, '-o', out / (pathlib.Path(t).stem + '.o')]) for t in TESTS])
    run(['clang', '-fprofile-instr-generate', *sorted(out.glob('*.o')), '-lm', '-o', out / 'tests'])
    parallel([(run, [out / 'tests', k], out, {'LLVM_PROFILE_FILE': '%s.profraw' % k}) for k in LEVELS])
    for level in LEVELS:
        run(['llvm-profdata', 'merge', '-sparse', out / (level + '.profraw'), '-o', out / (level + '.profdata')])
        text = run(['llvm-cov', 'report', out / 'tests', '-instr-profile=%s' % (out / (level + '.profdata')), '-show-mcdc-summary',
                    '-show-region-summary=false', *[ROOT / s for s in SOURCES]])
        lines += ['%s tests, clang and llvm-cov' % level.upper(),
                  '%-20s %18s %18s %18s' % ('File', 'Lines', 'Branch outcomes', 'MC/DC conditions')]
        for row in re.findall(r'^(\S+\.c|TOTAL)\s+(.*)$', text, re.M):
            v = [int(x) for x in re.findall(r'\b(\d+)\b(?!\.\d*%|%)', re.sub(r'\d+\.\d+%', '', row[1]))]
            # functions, missed, lines, missed, branches, missed, conditions, missed
            pairs = [(v[i] - v[i + 1], v[i]) for i in (2, 4, 6)]
            is_ok = is_ok and all(a == b for a, b in pairs)
            lines.append('%-20s ' % pathlib.Path(row[0]).name + ' '.join('%18s' % ('%d of %d' % p) for p in pairs))
        lines.append('')
    # GCC 14: a second, independent tool
    for level in LEVELS:
        out = fresh('coverage_gcc_' + level)
        parallel([(run, ['gcc-14', '-std=c99', '-O0', '--coverage', '-fcondition-coverage', '-c', ROOT / s], out) for s in SOURCES]
                 + [(run, ['gcc-14', '-std=c99', '-O1', '-I%s' % (ROOT / 'source'), '-I%s' % (ROOT / 'test'), '-c', ROOT / t], out)
                    for t in TESTS])
        run(['gcc-14', '--coverage', *sorted(p.name for p in out.glob('*.o')), '-lm', '-o', 'tests'], out)
        run(['./tests', level], out)
        text = run(['gcov-14', '--conditions', '-b', *sorted(p.name for p in out.glob('*.gcda'))], out)
        lines += ['%s tests, gcc 14 and gcov' % level.upper(),
                  '%-20s %18s %18s %18s' % ('File', 'Lines', 'Branch outcomes', 'MC/DC conditions')]
        for block in re.split(r"(?=^File ')", text, flags=re.M):
            name = re.match(r"File '.*/source/(\w+\.c)'", block)
            if name:
                v = [re.search(p + r':([\d.]+)% of (\d+)', block) for p in ('Lines executed', 'Taken at least once', 'Condition outcomes covered')]
                is_ok = is_ok and all(m.group(1) == '100.00' for m in v)
                lines.append('%-20s ' % name.group(1) + ' '.join('%18s' % ('%s %% of %s' % m.groups()) for m in v))
        lines.append('')
    if not is_ok:
        raise Failed('\n'.join(lines))
    return '\n'.join(lines)


# --- delivery and target --------------------------------------------------------------------------------------------------
def build_library(out, extra=()):
    parallel([(run, [ARM + 'gcc', *WARNINGS, *TARGET, *extra, '-c', s, '-o', out / (pathlib.Path(s).stem + '.o')]) for s in SOURCES])
    objects = sorted(p.name for p in out.glob('*.o'))
    run([ARM + 'ar', 'rcsD', LIBRARY, *objects], out)
    return hashlib.sha256((out / LIBRARY).read_bytes()).hexdigest()


def step_compiler():
    """Known errors of the compiler: a newer compiler of the same series, which contains their corrections, gives the same object code."""
    out = fresh('compiler')
    builds = {'delivery': [ARM + 'gcc', *WARNINGS, *TARGET], 'newer': [NEWER, *WARNINGS, *TARGET, *NEWER_OPTIONS]}
    lines = [run([c[0], '--version']).splitlines()[0] for c in builds.values()]
    lines += ['Extra options of the second compiler: ' + ' '.join(NEWER_OPTIONS), '', '%-20s %6s %10s %12s' % ('Object', 'code', 'constants', 'relocations')]
    is_ok = True
    for source in SOURCES:
        parts = {}
        for name, command in builds.items():
            o = out / ('%s_%s.o' % (pathlib.Path(source).stem, name))
            run([*command, '-c', source, '-o', o])
            sections = [bytes.fromhex(''.join(re.findall(r'^ [0-9a-f]+ ((?:[0-9a-f]+ ){1,4})', run([ARM + 'objdump', '-s', '-j', s, o], check=False), re.M))
                                      .replace(' ', '')) for s in ('.text', '.rodata')]
            records = re.search(r'\[\.text\]:\n.*\n((?:.+\n)*)', run([ARM + 'objdump', '-r', o]))
            parts[name] = [*sections, records.group(1).splitlines() if records else []]
        is_same = parts['delivery'] == parts['newer'] and len(parts['newer'][0]) > 0
        is_ok = is_ok and is_same
        lines.append('%-20s %6d %10d %12d  %s' % (pathlib.Path(source).stem + '.o', *[len(p) for p in parts['delivery']], 'same' if is_same else 'DIFFERENT'))
    if not is_ok:
        raise Failed('\n'.join(lines))
    return '\n'.join(lines) + '\n'


def stack_of(objects, out):
    """Largest stack use of every function with everything that it calls."""
    own, calls = {}, {}
    for su in out.glob('*.su'):
        for name, size in re.findall(r':(\w+)\t(\d+)\tstatic', su.read_text()):
            own[name] = int(size)
    for o in objects:
        current = None
        for line in run([ARM + 'objdump', '-dr', o]).splitlines():
            m = re.match(r'^[0-9a-f]+ <(\w+)>:', line)
            if m:
                current = m.group(1)
                calls.setdefault(current, set())
            m = re.search(r'\b(?:bl|b\.w|b\.n|b)\s+[0-9a-f]+ <(\w+)>', line) or re.search(r'R_ARM_THM_(?:CALL|JUMP24)\s+(\w+)', line)
            if m and m.group(1) != current:
                calls[current].add(m.group(1))

    def depth(name, path=()):
        if name in path:
            raise Failed('recursion: ' + name)
        below = [depth(c, path + (name,)) for c in calls[name]]
        return own[name] + (max(below) if below else 0)
    return own, {n: depth(n) for n in own}


def step_target():
    """Builds the delivered library twice, compares both and measures memory."""
    out, second = fresh('target'), fresh('target_again')
    digest = build_library(out, ['-fstack-usage'])
    if build_library(second) != digest:
        raise Failed('the library is not reproducible')
    objects = sorted(out.glob('*.o'))
    lines = ['%s  %s' % (digest, LIBRARY), 'A second build gives the same file', '', 'Options: ' + ' '.join(TARGET), '',
             '%-20s %8s %8s %8s' % ('Object', 'code', 'data', 'bss')]
    total = [0, 0, 0]
    for row in run([ARM + 'size', *objects]).splitlines()[1:]:
        v = [int(x) for x in row.split()[:3]]
        total = [a + b for a, b in zip(total, v)]
        lines.append('%-20s %8d %8d %8d' % (pathlib.Path(row.split()[-1]).name, *v))
    lines.append('%-20s %8d %8d %8d' % ('Total', *total))
    defined, undefined = set(), set()
    for m in re.findall(r'^\s*(?:[0-9a-f]+)?\s+([A-Za-z]) (\w+)$', run([ARM + 'nm', *objects]), re.M):
        (undefined if m[0] == 'U' else defined).add(m[1])
    external = sorted(undefined - defined)
    lines += ['', 'Functions called from outside of the library: %s' % (', '.join(external) or 'none')]
    probe = out / 'sizes.c'
    probe.write_text('#include "eec_app.h"\nchar app[sizeof(eecApp_t)]; char in[sizeof(eecInputs_t)]; char outputs[sizeof(eecOutputs_t)];\n')
    run([ARM + 'gcc', *CPU, '-Isource', '-c', probe, '-o', out / 'sizes.obj'])
    sizes = dict((n, int(s, 16)) for s, n in re.findall(r'^[0-9a-f]+ ([0-9a-f]+) B (\w+)$', run([ARM + 'nm', '-S', out / 'sizes.obj']), re.M))
    data = sum(sizes.values())
    lines += ['Memory of one channel: eecApp_t %d, eecInputs_t %d, eecOutputs_t %d, together %d bytes' % (sizes['app'], sizes['in'], sizes['outputs'], data)]
    own, deep = stack_of(objects, out)
    lines += ['', '%-22s %10s %14s' % ('Function', 'own stack', 'with callees')]
    lines += ['%-22s %10d %14d' % (n, own[n], deep[n]) for n in sorted(own, key=lambda n: -deep[n])]
    lines += ['', 'HLR-GEN-004: program memory %d of 16384 bytes, data %d of 1024 bytes, stack %d of 1024 bytes'
              % (sum(total), data, max(deep.values()))]
    if external or total[1] or total[2] or sum(total) > 16384 or data > 1024 or max(deep.values()) > 1024:
        raise Failed('\n'.join(lines))
    return '\n'.join(lines) + '\n'


def link_tests(out, library):
    parallel([(run, [ARM + 'gcc', '-std=c99', *CPU, '-O1', '-ffp-contract=off', *INCLUDE, '-c', t, '-o', out / (pathlib.Path(t).stem + '.o')])
              for t in TESTS])
    run([ARM + 'gcc', '-std=gnu99', *CPU, '-O1', '-c', 'test/target/startup.c', '-o', out / 'startup.o'])
    run([ARM + 'gcc', *CPU, '--specs=rdimon.specs', '-T', 'test/target/mps2_an500.ld', '-nostartfiles', *sorted(out.glob('*.o')),
         library, '-lm', '-Wl,-Map=%s' % (out / 'tests.map'), '-o', out / 'tests.elf'])
    return out / 'tests.elf'


def qemu(elf, level, *extra):
    return [*QEMU, '-semihosting-config', 'enable=on,target=native,arg=tests,arg=%s' % level, *extra, '-kernel', elf]


def step_qemu():
    """The delivered library in all tests on an emulated Cortex-M7. The output has to be the same as on the computer."""
    out = fresh('qemu')
    elf = link_tests(out, BUILD / 'target' / LIBRARY)
    texts = parallel([(run, qemu(elf, k)) for k in LEVELS])
    lines = ['Machine: QEMU mps2-an500, Cortex-M7. Library: %s' % hashlib.sha256((BUILD / 'target' / LIBRARY).read_bytes()).hexdigest()]
    for level, text in zip(LEVELS, texts):
        count = result_of(text)
        if text != (REPORTS / ('tests_%s.txt' % level)).read_text():
            raise Failed('QEMU and computer print different results (%s)' % level)
        lines.append('%s tests: %d test cases, 0 failed, output identical to the computer' % (level.upper(), count))
    return '\n'.join(lines) + '\n'


def step_object():
    return run([sys.executable, 'tools/object_code.py'])


def step_trace():
    return run([sys.executable, 'tools/trace.py'])


def step_release():
    """Delivery folder, configuration index and SHA-256 values belong to this build."""
    return run([sys.executable, 'tools/release.py', '--check'])


def step_tracetest():
    """Every check of tools/trace.py finds a defect that is put into a copy (DTF1-TQ)."""
    return run([sys.executable, 'tools/trace_test.py'])


def step_faults():
    return run([sys.executable, 'tools/mutate.py'], timeout=3600)


STEPS = {'environment': step_environment, 'documents': step_documents, 'compile': step_compile, 'static': step_static,
         'metrics': step_metrics, 'tests': step_tests, 'channels': step_channels, 'target': step_target, 'compiler': step_compiler,
         'campaign': step_campaign, 'coverage': step_coverage, 'qemu': step_qemu, 'object': step_object, 'trace': step_trace,
         'tracetest': step_tracetest, 'faults': step_faults, 'release': step_release}
# Steps of one group run at the same time, the groups one after the other
GROUPS = [['environment', 'documents', 'compile', 'static', 'metrics', 'tests', 'channels', 'target', 'compiler'],
          ['campaign', 'coverage', 'qemu', 'object'],
          ['trace', 'faults'], ['tracetest'], ['release']]


def main():
    names = [a for a in sys.argv[1:] if not a.startswith('--')] or [s for s in STEPS if s != 'faults']
    if '--faults' in sys.argv:
        names.append('faults')
    BUILD.mkdir(exist_ok=True)
    REPORTS.mkdir(exist_ok=True)
    is_ok = True

    def execute(name):
        try:
            return name, True, STEPS[name]()
        except Failed as error:
            return name, False, str(error) + '\n'

    for group in GROUPS:
        for name, passed, text in parallel([(execute, n) for n in group if n in names]):
            (REPORTS / (name + '.txt')).write_text(text)
            print('%-10s %s' % (name, 'passed' if passed else 'FAILED'))
            if not passed:
                print(text)
                is_ok = False
    print('Result: %s' % ('all steps passed' if is_ok else 'FAILED'))
    return 0 if is_ok else 1


if __name__ == '__main__':
    sys.exit(main())
