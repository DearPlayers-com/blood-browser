"""Instrument a disposable checkout, never the timed build. Run once from repo root."""
from pathlib import Path
import json


def replace(path, old, new):
    p = Path(path)
    text = p.read_text()
    assert text.count(old) == 1, (path, old)
    p.write_text(text.replace(old, new))


# The label follows the innermost refusing provider, not a guess based on
# the current stack depth. Count once per instruction, not per operand word.
sites = ['Page', 'Off']
for root in ('pkg/app', 'pkg/engine'):
    for path in sorted(Path(root).rglob('*.blood')):
        if 'test' in path.name:
            continue
        lines = path.read_text().splitlines(True)
        changed = False
        for i, line in enumerate(lines):
            if 'RunGenerated.Off' in line:
                name = lines[i-1].split('fn ')[-1].split('(')[0]
                sites.append(f'{path}:{name}')
                lines[i] = line.replace('RunGenerated.Off', f'RunGenerated.Count({len(sites)-1})')
                changed = True
        if changed:
            path.write_text(''.join(lines))
Path('cuts.json').write_text(json.dumps(sites))

service = Path('pkg/jsjit/generated.blood')
text = service.read_text()
for marker, body in [('service RunGenerated', ''), ('RunGenerated.Off', ' { 1 }'),
                     ('RunGenerated.Page', ' { 0 }')]:
    start = text.index('\n', text.index(marker))
    text = text[:start] + '\n    fn site() -> u64' + body + text[start:]
service.write_text(text + '''
pub layer RunGenerated.Count(id: u64): RunGenerated {
    fn site() -> u64 { id }
    fn enter(code: GeneratedEntry) -> Option<u64> { .None }
}
''')

replace('pkg/engine/js/runtime.blood', 'pub linear struct Runtime {',
        'pub linear struct Runtime {\n    pub ops_by_site: Vec<u64> = []')
fetch = '''    let fi = rt.frames.len() - 1
    let frame = rt.frames[fi]
    let base = frame.base
    let pc = frame.pc
    loop {
        let ins = rt.code[pc]'''
replace('pkg/engine/js/interpreter.blood', fetch,
        '''    let site = jsjit.RunGenerated.site()
    while rt.ops_by_site.len() <= site { rt.ops_by_site.push(0) }
''' + fetch.replace('        let ins', '        rt.ops_by_site[site] += 1\n        let ins'))
replace('pkg/app/cdp_commands.blood', '            "Blood.getJitStats"', r'''            "Blood.counts" => {
                let sums: Vec<u64> = []
                for i in 0..p.runtimes.len() {
                    for j in 0..p.runtimes[i].ops_by_site.len() {
                        if j == sums.len() { sums.push(0) }
                        sums[j] += p.runtimes[i].ops_by_site[j]
                    }
                }
                .Some("{\"counts\":${std.json.encode(sums)}}")
            }
            "Blood.getJitStats"''')
