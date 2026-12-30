#!/usr/bin/env python3
"""Writes the data dictionary (sections 3 and 4) of the LLR documents from the source code.

The text of the requirements stays as it is, only the part between the two "llrgen" markers is replaced.
Usage: python3 tools/build_docs.py [--check]      --check: change nothing, fail if a document is out of date
"""
import pathlib
import re
import subprocess
import sys
import tempfile

ROOT = pathlib.Path(__file__).resolve().parent.parent
SOURCE = ROOT / 'source'
LLR = ROOT / 'docs' / '04_design' / 'llr'
MODULES = {
    'COMMON': ['eec_types.h', 'eec_util.h', 'eec_util.c'],
    'SIGNAL': ['signal_select.h', 'signal_select.c'],
    'OVERSPEED': ['overspeed.h', 'overspeed.c'],
    'MODE': ['engine_mode.h', 'engine_mode.c'],
    'FUEL': ['fuel_control.h', 'fuel_control.c'],
    'CHANNEL': ['channel_control.h', 'channel_control.c'],
    'APP': ['eec_app.h', 'eec_app.c'],
}
BEGIN, END = '<!-- llrgen: begin -->', '<!-- llrgen: end -->'


def loop_counters(text, module):
    """llrgen has no description for loop counters, their range is the loop condition."""
    code = '\n'.join((SOURCE / f).read_text() for f in MODULES[module])
    for name, start, bound in re.findall(r'for \(uint32_t (\w) = (\d+)U; \w < (\w+);', code):
        text = re.sub(r'\| `%s` \| `uint32_t` \| [^|]+ \| TBD \|' % name,
                      '| `%s` | `uint32_t` | %s .. %s | Loop counter |' % (name, start, bound.replace('_', r'\_')), text)
    return text


def dictionary():
    """Runs llrgen and returns sections 3 and 4 of every module."""
    with tempfile.TemporaryDirectory() as out:
        groups = ''.join('[%s]\n%s\n' % (m, ''.join('/%s\n' % f for f in files)) for m, files in MODULES.items())
        (pathlib.Path(out) / '.llrmodules').write_text(groups)
        subprocess.run([sys.executable, str(ROOT / 'tools' / 'llrgen.py'), str(SOURCE), '-o', out, '--formats', 'md'],
                       check=True, stdout=subprocess.DEVNULL)
        result = {}
        for module in MODULES:
            text = (pathlib.Path(out) / (module + '.md')).read_text()
            part = text[text.index('## 3. MODULE SPECIFIC TYPES'):text.index('## 5. MODULE REQUIREMENTS')]
            result[module] = loop_counters(part, module).strip()
        return result


def main():
    check = '--check' in sys.argv
    is_ok = True
    for module, part in dictionary().items():
        path = LLR / ('LLR_%s.md' % module)
        old = path.read_text()
        head, tail = old.split(BEGIN)[0], old.split(END)[1]
        new = head + BEGIN + '\n\n' + part + '\n\n' + END + tail
        if 'TBD' in part:
            print('%s: the data dictionary has entries without a description' % path.name)
            is_ok = False
        if new != old:
            if check:
                print('%s is out of date' % path.name)
                is_ok = False
            else:
                path.write_text(new)
                print('%s updated' % path.name)
    print('LLR data dictionary: %s' % ('OK' if is_ok else 'NOT OK'))
    return 0 if is_ok else 1


if __name__ == '__main__':
    sys.exit(main())
