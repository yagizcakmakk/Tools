#!/usr/bin/env python3
"""Object code analysis of the delivered library (SVP section 4, objective A-7.9) and instruction count of one cycle.

1. Every conditional branch of the object code is listed with its source line. A branch without a source decision is a finding.
2. The LLR tests run on an emulated Cortex-M7 with one instruction per step. Both outcomes of every branch have to occur.
3. The longest path of eecAppStep is calculated from the object code and the loop bounds of the source (instructions, not time).
4. The largest instruction count of all tests is measured. It has to be below the calculated bound.

Usage: python3 tools/object_code.py  (after the steps target and tests of tools/verify.py)
"""
import os
import re
import subprocess
import sys

import verify
from verify import ARM, BUILD, LIBRARY, ROOT, SOURCES, Failed, fresh, qemu, run

CONDITIONAL = re.compile(r'^(?:b(?:eq|ne|cs|cc|mi|pl|vs|vc|hi|ls|ge|lt|gt|le)(?:\.[nw])?|cbn?z)$')
# Tokens of a source line that belongs to a decision or to a comparison
DECISION = re.compile(r'\b(?:if|for|while|switch|case)\b|&&|\|\||\?|[<>]=?|[=!]=|!\w')


class Instruction:
    def __init__(self, address, function, line, name, operands):
        self.address, self.function, self.line, self.name, self.operands = address, function, line, name, operands
        self.next = []      # Addresses of the possible next instructions inside of the function
        self.call = None    # Called function


def read_code(elf, names):
    """Instructions of the functions, address -> Instruction. Table data (tbb) is stored as target addresses."""
    code, function, line, inlined, last = {}, None, None, None, None
    tables = {}
    for text in run([ARM + 'objdump', '-dl', '--no-show-raw-insn', elf]).splitlines():
        m = re.match(r'^([0-9a-f]+) <(\w+)>:', text)
        if m:
            function = m.group(2) if m.group(2) in names else None
            continue
        if function is None:
            continue
        m = re.search(r'source/(\w+\.c):(\d+)', text)
        if m and '\t' not in text:
            line = (m.group(1), int(m.group(2)))
            continue
        m = re.match(r'^\s*([0-9a-f]+):\t(\S+)\s*(.*)$', text)
        if not m:
            continue
        address, name, operands = int(m.group(1), 16), m.group(2), re.sub(r'\s*[;@].*', '', m.group(3))
        if name in ('.byte', '.short', '.word'):
            size = {'.byte': 1, '.short': 2, '.word': 4}[name]
            tables.setdefault(last, bytearray()).extend(int(operands, 16).to_bytes(size, 'little'))
        else:
            code[address] = Instruction(address, function, line, name, operands)
            last = address
    addresses = sorted(code)
    after = dict(zip(addresses, addresses[1:]))
    entry = {}
    for a in addresses:
        entry.setdefault(code[a].function, a)
    for a in addresses:
        i = code[a]
        target = re.search(r'([0-9a-f]+) <(\w+)', i.operands)
        if CONDITIONAL.match(i.name):
            i.next = [int(target.group(1), 16), after[a]]
        elif re.match(r'^b(\.[nw])?$', i.name):
            if target.group(2) != i.function:
                i.call = target.group(2)            # Tail call: call and return
            else:
                i.next = [int(target.group(1), 16)]
        elif i.name == 'bl':
            i.call, i.next = target.group(2), [after[a]]
        elif i.name == 'tbb':
            before = code[addresses[addresses.index(a) - 2]]
            count = int(re.search(r'#(\d+)', before.operands).group(1)) + 1
            i.next = sorted({a + 4 + 2 * b for b in tables[a][:count]})
        elif i.name in ('tbh', 'blx') or (i.name.startswith('ldr') and re.match(r'pc\b', i.operands)):
            raise Failed('unknown jump: %s %s' % (i.name, i.operands))
        elif not (i.name in ('bx', 'nop') or (re.match(r'^(pop|ldm)', i.name) and 'pc' in i.operands)):
            i.next = [after[a]]
    # A nop is only allowed as padding behind the last instruction of a function: nothing leads to it
    for a in [a for a in addresses if code[a].name == 'nop']:
        if any(a in i.next for i in code.values()):
            raise Failed('nop inside of %s' % code[a].function)
        del code[a]
    return code, entry


def measure_edges(elf, first, last):
    """All pairs of instruction and next instruction that occur in the LLR tests."""
    edges, previous = set(), None
    log = str(BUILD / 'object' / 'exec.fifo')
    if not os.path.exists(log):
        os.mkfifo(log)
    process = subprocess.Popen([str(c) for c in qemu(elf, 'llr', '-accel', 'tcg,one-insn-per-tb=on', '-d', 'exec,nochain', '-dfilter',
                                                     '0x%x+0x%x' % (first, last - first), '-D', log)],
                               stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, text=True)
    with open(log) as lines:
        for line in lines:
            pc = line[line.index('/') + 1:][:16]
            edges.add((previous, pc))
            previous = pc
    verify.result_of(process.communicate()[0])
    return {(int(a, 16), int(b, 16)) for a, b in edges if a}


def longest_paths(code, entry, bounds):
    """Largest number of instructions of every function: longest path with the loop bounds of the source."""
    result, loops = {}, []

    def function_cost(name):
        if name in result:
            return result[name]
        nodes = [a for a in sorted(code) if code[a].function == name]
        cost = {a: 1 + (function_cost(code[a].call) if code[a].call else 0) for a in nodes}
        # Back edges by depth first search
        state, back, stack = {}, [], [(entry[name], iter(code[entry[name]].next))]
        state[entry[name]] = 1
        while stack:
            a, successors = stack[-1]
            b = next(successors, None)
            if b is None:
                state[a] = 2
                stack.pop()
            elif state.get(b) == 1:
                back.append((a, b))
            elif b not in state:
                state[b] = 1
                stack.append((b, iter(code[b].next)))

        def longest(start, allowed, ends=None):
            """Longest path from start inside of the allowed nodes, without back edges."""
            memo = {}

            def visit(a):
                if a not in memo:
                    below = [visit(b) for b in code[a].next if b in allowed and (a, b) not in back]
                    below = [c for c in below if c is not None]
                    is_end = (a in ends) if ends else not below
                    memo[a] = None if not (below or is_end) else cost[a] + (max(below) if below else 0)
                return memo[a]
            return visit(start)

        bodies = {}
        for latch, header in back:
            body, work = {header}, [latch]
            while work:
                a = work.pop()
                if a not in body:
                    body.add(a)
                    work += [p for p in nodes if a in code[p].next]
            bodies.setdefault(header, (set(), set()))
            bodies[header][0].update(body)
            bodies[header][1].add(latch)
        for header, (body, latches) in sorted(bodies.items(), key=lambda item: len(item[1][0])):
            lines = {code[a].line for a in body}
            inner = {l for h, (b, _) in bodies.items() if h != header and b < body for l in {code[a].line for a in b}}
            own = [bounds[l] for l in lines - inner if l in bounds]
            if len(own) != 1:
                raise Failed('no loop bound for %s at %x' % (name, header))
            iteration = longest(header, body, latches)
            loops.append((name, own[0], iteration))
            cost[header] += own[0] * iteration
        result[name] = longest(entry[name], set(nodes))
        return result[name]

    for name in entry:
        function_cost(name)
    return result, loops


def loop_bounds(elf):
    """(file, line) -> largest number of passes, from the for statements of the source."""
    tables = re.findall(r'^[0-9a-f]+ ([0-9a-f]+) \w (demandTable|startTable|ratioTable)$', run([ARM + 'nm', '-S', elf]), re.M)
    constants = {'count': max(int(size, 16) for size, _ in tables) // 8}
    types = (ROOT / 'source' / 'eec_types.h').read_text()
    for name in ('SIGNAL_COUNT', 'SENSOR_COUNT', 'SPOOL_COUNT'):
        value = re.search(r'#define %s \((\d+)U?\)' % name, types)
        if value:
            constants[name] = int(value.group(1))
        else:
            body = re.search(r'\{([^{}]*\b%s\b[^{}]*)\}' % name, re.sub(r'/\*.*?\*/', '', types, flags=re.S)).group(1)
            constants[name] = [e.split('=')[0].strip() for e in body.split(',')].index(name)
    bounds = {}
    for source in SOURCES:
        for number, text in enumerate((ROOT / source).read_text().splitlines(), 1):
            m = re.search(r'\bfor \(uint32_t \w+ = \dU; \w+ < (\w+); \w+\+\+\)', text)
            if m:
                bounds[(source.split('/')[-1], number)] = constants[m.group(1)]
    return bounds, constants


def main():
    out = fresh('object')
    # Same options plus -g: the code has to be the same as in the delivery
    verify.build_library(out, ['-g'])
    for o in sorted(out.glob('*.o')):
        def code_of(path):
            return run([ARM + 'objdump', '-dr', '-j', '.text', path]).split('Disassembly', 1)[1]
        if code_of(o) != code_of(BUILD / 'target' / o.name):
            raise Failed('%s: code with -g differs from the delivery' % o.name)
    names = {m for m in re.findall(r' [Tt] (\w+)$', run([ARM + 'nm', *sorted(out.glob('*.o'))]), re.M)}
    tests = fresh('object_tests')
    elf = verify.link_tests(tests, out / LIBRARY)
    code, entry = read_code(elf, names)
    first, last = min(code), max(code) + 4
    edges = measure_edges(elf, first, last)
    source = {s.split('/')[-1]: (ROOT / s).read_text().splitlines() for s in SOURCES}
    order = {f: n for n, f in enumerate(sorted(entry, key=lambda f: (source_of(code[entry[f]]), entry[f])))}

    lines = ['Library %s, built with the options of the delivery' % (BUILD / 'target' / LIBRARY).name,
             'The code of the objects with and without debug information is the same.', '',
             'Conditional branches: address in the function, source line, outcomes in the LLR tests on QEMU', '']
    findings, branches, both = [], 0, 0
    for a in sorted(code, key=lambda a: (order[code[a].function], a)):
        i = code[a]
        if not CONDITIONAL.match(i.name):
            continue
        branches += 1
        text = source[i.line[0]][i.line[1] - 1].strip()
        taken, passed = (a, i.next[0]) in edges, (a, i.next[1]) in edges
        both += taken and passed
        where = '%-18s +%03x %-7s %s:%d' % (i.function, a - entry[i.function], i.name, *i.line)
        lines.append('%-62s %-8s %s' % (where, 'both' if taken and passed else 'taken' if taken else 'passed' if passed else 'none', text))
        if not (taken and passed):
            findings.append('One outcome only: ' + where)
        if not DECISION.search(text):
            findings.append('No source decision: ' + where + '  ' + text)
    lines += ['', 'Jump tables (switch): address in the function, source line, targets reached', '']
    for a in sorted(code):
        i = code[a]
        if i.name == 'tbb':
            reached = sum((a, t) in edges for t in i.next)
            lines.append('%-18s +%03x %s:%d  %d of %d' % (i.function, a - entry[i.function], *i.line, reached, len(i.next)))
            if reached != len(i.next):
                findings.append('Jump table with unused target: ' + i.function)
    lines += ['', 'Comparison results that are stored without a branch (IT blocks): address in the function, source line', '']
    for a in sorted(code):
        i = code[a]
        if i.name.startswith('it'):
            text = source[i.line[0]][i.line[1] - 1].strip()
            lines.append('%-18s +%03x %-5s %s:%d  %s' % (i.function, a - entry[i.function], i.name, *i.line, text))
            if not DECISION.search(text):
                findings.append('IT block without a source comparison: ' + lines[-1])
    unreached = sorted(a for a in code if not any(b == a for _, b in edges) and a not in entry.values())
    lines += ['', '%d instructions, %d not executed by the LLR tests' % (len(code), len(unreached))]
    findings += ['Not executed: %s +%x' % (code[a].function, a - entry[code[a].function]) for a in unreached]
    lines += ['%d conditional branches, %d with both outcomes' % (branches, both), '']

    bounds, constants = loop_bounds(elf)
    paths, loops = longest_paths(code, entry, bounds)
    lines += ['Longest path of one eecAppStep call, calculated from the object code: %d instructions' % paths['eecAppStep'],
              'Longest path of eecAppInit: %d instructions' % paths['eecAppInit'],
              'Loops: ' + '; '.join('%s %d x %d' % l for l in loops),
              'Loop limits: ' + ', '.join('%s = %d' % c for c in sorted(constants.items())), '']

    # Measured: a wrapper around eecAppStep counts instructions
    run([ARM + 'gcc', '-std=gnu99', *verify.CPU, '-O1', '-Isource', '-c', 'test/target/timing.c', '-o', tests / 'timing.o'])
    run([ARM + 'gcc', *verify.CPU, '--specs=rdimon.specs', '-T', 'test/target/mps2_an500.ld', '-nostartfiles', '-Wl,--wrap=eecAppStep',
         *sorted(tests.glob('*.o')), BUILD / 'target' / LIBRARY, '-lm', '-o', tests / 'timing.elf'])
    texts = verify.parallel([(run, qemu(tests / 'timing.elf', k, '-icount', 'shift=6')) for k in verify.LEVELS])
    for level, text in zip(verify.LEVELS, texts):
        calls, most = map(int, re.search(r'calls (\d+), most instructions in one call (\d+)', text).groups())
        lines.append('%s tests: %d calls of eecAppStep, at most %d instructions in one call' % (level.upper(), calls, most))
        if most > paths['eecAppStep']:
            findings.append('Measured count above the calculated bound')
    lines += ['', '%d findings' % len(findings), *findings]
    print('\n'.join(lines))
    return 1 if findings else 0


def source_of(instruction):
    return instruction.line[0]


if __name__ == '__main__':
    try:
        sys.exit(main())
    except Failed as error:
        print(error)
        sys.exit(1)
