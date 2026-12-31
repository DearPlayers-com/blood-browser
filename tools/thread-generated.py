#!/usr/bin/env python3
"""From repo root after the service commit, before mechanical edits. Blood 0.0.21."""
from collections import Counter, defaultdict
from pathlib import Path
import re
import subprocess
import sys

SERVICE = 'jsjit.RunGenerated'
DECL = re.compile(r'^(?:@[\w().,: ]+ )?(?:(?:pub|priv) )?fn ([\w.]+)|^test "')
counts = Counter()


def edit(locations, diagnostics=False):
    for path, refs in locations.items():
        lines = path.read_text().splitlines(True)
        starts = set()
        for line in refs:
            i = line - 1
            while not DECL.match(lines[i]):
                i += -1 if diagnostics else 1
                assert 0 <= i < len(lines), (path, line)
            starts.add(i)
        for i in sorted(starts, reverse=True):
            name = DECL.match(lines[i])[1]
            if not name or name == 'main' or name.startswith('bench_'):
                # Preserve all body bytes (including multiline strings).
                wiring = 'provide { jsjit.RunGenerated.Off } {'
                if path == Path('pkg/app/main.blood') and name == 'main':
                    wiring = ('let mode = std.sys.Env.var("BLOOD_JS_JIT") ?? ""\n'
                              '    let enabled = mode is "" | "1" | "trace"\n'
                              '    provide { std.Unsafe } { provide { jsjit.GeneratedABI } { '
                              'provide { jsjit.RunGenerated.Page(enabled) } {')
                j = i
                while not lines[j].rstrip().endswith('{') and not re.search(r'\{\s*//', lines[j]):
                    assert not lines[j].rstrip().endswith('}'), (path, lines[j])
                    j += 1
                k = next(k for k in range(j+1, len(lines)) if lines[k].startswith('}'))
                if path == Path('pkg/app/main.blood') and name == 'main':
                    j = next(t for t in range(j+1,k) if 'provide { std.sys.Host,' in lines[t])
                if SERVICE in ''.join(lines[j+1:j+4]):
                    continue
                lines.insert(k, '    ' + ' '.join('}' * wiring.count('provide')) + '\n')
                lines.insert(j+1, '    ' + wiring + '\n')
                counts[name or 'test'] += 1
            else:
                j = i
                while True:
                    sig = ''.join(lines[i:j+1])
                    body = re.search(r'\{', re.sub(r'(needs|fails)\s*\{[^}]*\}', lambda m: ' '*len(m[0]), sig))
                    if body:
                        break
                    j += 1
                head = sig[:body.start()]
                if SERVICE in head:
                    continue
                if re.search(r'needs\s*\{', head):
                    head, n = re.subn(r'needs\s*\{\s*', r'\g<0>'+SERVICE+', ', head, count=1)
                    assert n, (path, sig)
                else:
                    pos = head.index('fails ') if 'fails ' in head else len(head)
                    head = head[:pos].rstrip() + ' needs { '+SERVICE+' } '+head[pos:]
                lines[i:j+1] = [head + sig[body.start():]]
                counts['signature'] += 1
        path.write_text(''.join(lines))
        manifest = next(d/'package.blood' for d in path.parents if (d/'package.blood').exists())
        s = manifest.read_text()
        if 'name: "jsjit"' not in s:
            assert 'deps: [' in s
            manifest.write_text(s.replace('deps: [', 'deps: [Dep { name: "jsjit" }, ', 1).replace(', \n', ',\n'))
            counts['dependency'] += 1
    print(counts, flush=True)


def boundaries():
    # Stored callbacks cannot carry a service row. Refuse locally, including
    # any JS called back from inside a native.
    files = {p:p.read_text() for base in ('pkg/engine','pkg/app','tests','bench')
             for p in Path(base).rglob('*.blood')}
    callbacks = {'sync_network'}
    for s in files.values():
        callbacks.update(n.split('.')[-1] for n in re.findall(r'(?:Native|Exotic)Mod\s*\{\s*f:\s*([\w.]+)',s))
    for p,s in files.items():
        lines = s.splitlines(True)
        for i in reversed(range(len(lines))):
            m = re.search(r'fn (\w+)\(mut \w+:\s*(?:js\.)?(?:Runtime|web.Host),.* needs \{ jsjit.RunGenerated \}',lines[i])
            if not m or m[1] not in callbacks or 'entry: u64' in lines[i]:
                continue
            assert lines[i].rstrip().endswith('{'), lines[i]
            k = next(k for k in range(i+1,len(lines)) if lines[k].startswith('}'))
            lines[i] = lines[i].replace(' needs { jsjit.RunGenerated }','')
            lines.insert(k,'    }\n')
            lines.insert(i+1,'    provide { jsjit.RunGenerated.Off } {\n')
            counts['callback'] += 1
        if ''.join(lines) != s:
            p.write_text(''.join(lines))
    print(counts, flush=True)


def main():
    graph = subprocess.check_output(['blood','show','--callers','--all','--kind','calls','js.dispatch'], text=True)
    locs = defaultdict(set)
    for path, line in re.findall(r'(\S+\.blood):(\d+) \(depth', graph):
        locs[Path(path)].add(int(line))
    p = Path('pkg/engine/js/interpreter.blood')
    locs[p].add(next(i for i,s in enumerate(p.read_text().splitlines(),1) if 'fn dispatch(' in s))
    edit(locs)
    boundaries()
    while True:
        check = subprocess.run(['blood','check','--all-errors'], stdout=subprocess.PIPE,
                               stderr=subprocess.STDOUT, text=True)
        if not check.returncode:
            subprocess.run([sys.executable, "tools/idl/effects.py"], check=True)
            return
        locs.clear()
        for msg in check.stdout.splitlines():
            if 'service_wiring' in msg and 'needs `'+SERVICE+'`' in msg:
                m = re.search(r' at (\S+\.blood):(\d+):', msg)
                if m:
                    locs[Path(m[1])].add(int(m[2]))
        before = counts.copy()
        edit(locs, True)
        if before == counts:
            sys.exit(check.stdout)


if __name__ == '__main__':
    main()
