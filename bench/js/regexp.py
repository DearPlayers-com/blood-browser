"""taskset -c 4-11 python3 bench/js/regexp.py BASE CANDIDATE [iterations per input]"""
import json
import statistics
import subprocess
import sys
import tempfile
from pathlib import Path

setup = Path(__file__).with_suffix('.js')
iterations = int(sys.argv[3]) if len(sys.argv) > 3 else 10000
count = int(subprocess.check_output(['node', '-p', setup.read_text() + '\nrows.length']))
node = """
const fs = require('fs'), vm = require('vm');
vm.runInThisContext(fs.readFileSync(process.argv[1], 'utf8'));
const row = new vm.Script(fs.readFileSync(process.argv[2], 'utf8'));
for (let i = 0; i < 5; i++) {
    const start = process.hrtime.bigint();
    const checksum = row.runInThisContext();
    console.log(Number(process.hrtime.bigint() - start), checksum);
}
"""
print('row base candidate jitless node checksum (ns/op)')
columns = [[] for _ in range(4)]
with tempfile.TemporaryDirectory() as tmp:
    path = Path(tmp) / 'row.js'
    for i in range(count):
        path.write_text(f'run({i}, {iterations})')
        checks = set()
        commands = [[binary, '5', path, setup] for binary in sys.argv[1:3]]
        commands += [['node', *flags, '-e', node, setup, path] for flags in [['--jitless'], []]]
        for k in ([0, 1, 2, 3] if i % 2 == 0 else [1, 0, 3, 2]):
            times = []
            for line in subprocess.check_output(commands[k], text=True).splitlines():
                if k < 2:
                    _, ns, _, result = line.split('\t')
                else:
                    ns, result = line.split()
                checks.add(int(json.loads(result)))
                times.append(int(ns) / (iterations * 4))
            columns[k].append(statistics.median(times))
        assert len(checks) == 1, (i, checks)
        print(i, *(round(c[-1], 2) for c in columns), checks.pop(), flush=True)
print('GM', *(round(statistics.geometric_mean(c), 2) for c in columns))
