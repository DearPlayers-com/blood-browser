"""Preserve Blood's call graph result across IDL regeneration.

IDL alone cannot tell whether e.g. a web conversion can reenter JS.
Store just the exceptions to the common case (throwing glue needs the
service, infallible glue doesn't). Refresh after running the threader.
"""
from pathlib import Path
import re

ROWS = Path(__file__).with_name('effects.txt')
NEEDS = ' needs { jsjit.RunGenerated }'
OFF = '    provide { jsjit.RunGenerated.Off } {\n'
FN = re.compile(r'^(?:pub|priv) fn ([\w.]+)\(')


def record():
    rows = []
    for path in Path('pkg/engine/web').glob('gen_*.blood'):
        lines = path.read_text().splitlines(True)
        for i, line in enumerate(lines):
            m = FN.match(line)
            if not m:
                continue
            if lines[i+1:i+2] == [OFF]:
                rows.append('off ' + m[1])
            elif (NEEDS in line) != (' fails {' in line):
                rows.append(('needs ' if NEEDS in line else 'pure ') + m[1])
    ROWS.write_text(''.join(row+'\n' for row in sorted(rows)))


def annotate(files):
    overrides = {name: mode for mode, name in (s.split() for s in ROWS.read_text().splitlines())}
    for path, source in files.items():
        lines = source.splitlines(True)
        for i in reversed(range(len(lines))):
            line = lines[i]
            m = FN.match(line)
            if not m:
                continue
            mode = overrides.get(m[1], 'needs' if ' fails {' in line else 'pure')
            if mode == 'off':
                end = next(j for j in range(i+1, len(lines)) if lines[j].startswith('}'))
                lines.insert(end, '    }\n')
                lines.insert(i+1, OFF)
            elif mode == 'needs':
                lines[i] = re.sub(r' (?:fails )?\{', lambda m: NEEDS + m[0], line, count=1)
        files[path] = ''.join(lines)


if __name__ == '__main__':
    record()
