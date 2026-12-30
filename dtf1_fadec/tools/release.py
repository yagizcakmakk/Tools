#!/usr/bin/env python3
"""Writes the delivery and its configuration index.

Usage: python3 tools/release.py [--check]      --check: change nothing, fail if something is out of date
Needs build/target/libdtf1_as.a (step "target" of tools/verify.py). Writes
  delivery/libdtf1_as.a                      the delivered object code
  docs/06_configuration/CONFIGURATION_INDEX.md  the tables between the two "release" markers (DTF1-SCI)
  docs/05_verification/TRACE.md              step "trace" of tools/verify.py, after the index
  docs/06_configuration/SHA256SUMS           the SHA-256 values of all configuration items, for "sha256sum -c"
"""
import hashlib
import pathlib
import re
import subprocess
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
BUILT = ROOT / 'build' / 'target' / 'libdtf1_as.a'
LIBRARY = ROOT / 'delivery' / 'libdtf1_as.a'
INDEX = ROOT / 'docs' / '06_configuration' / 'CONFIGURATION_INDEX.md'
SUMS = ROOT / 'docs' / '06_configuration' / 'SHA256SUMS'
# The records grow after the baseline, reports/release.txt is the output of this script
EXCLUDED = {'docs/06_configuration/SHA256SUMS', 'docs/06_configuration/CM_RECORDS.md', 'reports/release.txt'}
BEGIN, END = '<!-- release: begin -->', '<!-- release: end -->'


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def items():
    """All files of the project that Git knows or would add."""
    git = subprocess.run(['git', 'ls-files', '--cached', '--others', '--exclude-standard'], cwd=ROOT, stdout=subprocess.PIPE,
                         stderr=subprocess.DEVNULL, text=True)
    if git.returncode != 0:
        sys.exit('The list of files is read from the Git repository, this folder is not part of it')
    return sorted(f for f in git.stdout.splitlines() if f not in EXCLUDED and (ROOT / f).is_file())


def tables():
    lines = ['### 2.1 Teslim edilen nesne kodu', '', '| Dosya | Boy (bayt) | SHA-256 |', '|---|---|---|',
             '| `delivery/%s` | %d | `%s` |' % (LIBRARY.name, LIBRARY.stat().st_size, digest(LIBRARY)), '',
             '### 2.2 Kaynak kod', '', '| Dosya | SHA-256 |', '|---|---|']
    lines += ['| `%s` | `%s` |' % (f, digest(ROOT / f)) for f in items() if f.startswith('source/')]
    lines += ['', '### 2.3 Dokümanlar', '', '| Doküman | Sürüm | DO-178C | Kategori | Dosya |', '|---|---|---|---|---|']
    found = []
    for f in items() + ['docs/06_configuration/CM_RECORDS.md']:
        if f.endswith('.md') and (ROOT / f).is_file():
            m = re.search(r'^\| (DTF1-[A-Z-]+) \| ([\d.]+) \| [\d-]+ \| ([^|]+) \| ([^|]+) \|$', (ROOT / f).read_text(encoding='utf-8'), re.M)
            if m:
                found.append((f, m.groups()))
    lines += ['| %s | %s | %s | %s | `%s` |' % (*m, f) for f, m in found]
    lines += ['', '### 2.4 Diğer ögeler', '', '| Klasör | Dosya sayısı | İçerik |', '|---|---|---|']
    for folder, text in (('test/', 'Test prosedürleri, motor modeli, analiz programları, hedef başlangıç kodu (11.13)'),
                         ('tools/', 'Yapım ve doğrulama betikleri, kabul edilen bulgu ve hata listeleri (11.13)'),
                         ('reports/', 'Doğrulama adımlarının çıktıları (11.14)')):
        # reports/release.txt always belongs to the reports, but has no value in SHA256SUMS
        lines.append('| `%s` | %d | %s |' % (folder, sum(f.startswith(folder) for f in items()) + (folder == 'reports/'), text))
    return '\n'.join(lines)


def main():
    is_check = '--check' in sys.argv
    wrong = []

    def put(path, data):
        if not path.is_file() or path.read_bytes() != data:
            wrong.append(path.relative_to(ROOT).as_posix())
            if not is_check:
                path.parent.mkdir(exist_ok=True)
                path.write_bytes(data)

    put(LIBRARY, BUILT.read_bytes())
    old = INDEX.read_text(encoding='utf-8')
    put(INDEX, (old.split(BEGIN)[0] + BEGIN + '\n\n' + tables() + '\n\n' + END + old.split(END)[1]).encode())
    if not is_check:
        # The trace document counts the files that the index names, so it has to follow the index
        subprocess.run([sys.executable, 'tools/verify.py', 'trace'], cwd=ROOT, stdout=subprocess.DEVNULL, check=True)
    files = items()
    put(SUMS, ''.join('%s  %s\n' % (digest(ROOT / f), f) for f in files).encode())
    print('%d configuration items, library %s' % (len(files), digest(LIBRARY)))
    for name in wrong:
        print('%s %s' % (name, 'is out of date' if is_check else 'updated'))
    print('Configuration index: %s' % ('out of date, run tools/release.py' if is_check and wrong else 'OK'))
    return 1 if is_check and wrong else 0


if __name__ == '__main__':
    sys.exit(main())
