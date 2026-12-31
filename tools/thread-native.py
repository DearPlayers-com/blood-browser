"""One-time migration on the threaded tree: python3 tools/thread-native.py."""
from pathlib import Path
import re
import subprocess
import sys

# The static match is the source of truth for registration tags.
table = Path('pkg/engine/js/native_modules.blood').read_text()
tags = {fn: tag for tag, fn in re.findall(
    r'\.(\w+) => (?:[\w.]+\.)?(\w+)\(mut rt, id, base, argc\)', table)}
for folder in ('pkg/engine', 'tests'):
    for path in Path(folder).rglob('*.blood'):
        old = path.read_text()
        if path.name.startswith('gen_'):
            continue
        def register(m):
            name = m[2]
            variant = tags.get(name, 'Custom(' + name + ')')
            return m[1] + '.' + variant

        lines = re.sub(r'((?:js\.)?NativeMod) \{\s*f:\s*(\w+)\s*\}', register, old).splitlines(True)
        if folder == 'pkg/engine' and 'test' not in path.name:
            for i in reversed(range(len(lines))):
                if 'provide { jsjit.RunGenerated.Off }' not in lines[i] or 'fn ' not in lines[i-1]:
                    continue
                end = next(j for j in range(i+1, len(lines)) if lines[j].startswith('}'))
                assert lines[end-1] == '    }\n'
                del lines[end-1], lines[i]
                sig = lines[i-1]
                if '/js/' not in str(path) or path.name == 'wasm_api.blood':
                    sig = sig.replace('priv fn ', 'pub fn ')
                assert sig.endswith(' -> bool {\n')
                lines[i-1] = sig[:-2] + 'needs { jsjit.RunGenerated } {\n'
        if ''.join(lines) != old:
            path.write_text(''.join(lines))

rows = Path('tools/idl/effects.txt')
rows.write_text(rows.read_text().replace('off call_', 'needs call_'))
subprocess.run([sys.executable, 'tools/idl/gen.py'], check=True)
