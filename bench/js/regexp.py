"""taskset -c 4-11 python3 bench/js/regexp.py BASE CANDIDATE"""
import json
from pathlib import Path
import statistics
import subprocess
import sys
import tempfile

source = Path(__file__).with_suffix('.js').read_text()
print('row base candidate jitless node checksum')
with tempfile.TemporaryDirectory() as tmp:
    path = Path(tmp) / 'row.js'
    for i in range(26):
        path.write_text(source.replace("cases.map((_, i) => run(i)).join(',')", f"run({i})"))
        samples = []
        checks = set()
        for binary in sys.argv[1:3]:
            rows = subprocess.check_output([binary, '5', path], text=True)
            times = []
            for line in rows.splitlines():
                _, ns, _, result = line.split('\t')
                checks.add(int(json.loads(result)))
                times.append(int(ns) / 1e6)
            samples.append(statistics.median(times))
        for flags in [['--jitless'], []]:
            code = """const s = new (require('vm').Script)(require('fs').readFileSync(process.argv[1],'utf8'));
            for(let i=0;i<5;i++){const t=performance.now();const v=s.runInThisContext();
            console.log(performance.now()-t,v)}"""
            rows = subprocess.check_output(['node', *flags, '-e', code, path], text=True)
            times = []
            for line in rows.splitlines():
                ms, result = line.split()
                checks.add(int(result))
                times.append(float(ms))
            samples.append(statistics.median(times))
        assert len(checks) == 1, (i, checks)
        print(i, *(round(x, 4) for x in samples), checks.pop(), flush=True)
