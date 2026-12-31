"""Run midpoint guard failures through the native tier, not only the IR."""
import ast
import re
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]


def cases():
    source = (ROOT / 'pkg/engine/js/opt_tests.blood').read_text()
    original = re.findall(r'^    opt_pair\((".*"),true(?:,true)?\)\?',source,re.M)
    assert len(original) == 37
    for i, quoted in enumerate(original):
        yield f'guard{i+1}',ast.literal_eval(quoted)
    # Live intervals overlap the failing instruction. A varying number of
    # loop-carried ints, FP temporaries and object references; use every
    # value again after the exit so dropping a spill changes the answer.
    for i in range(30):
        width = 4 + 2*(i%10)
        variables = [f'v{j}' for j in range(width)]
        init = ','.join(f'{v}={j+1}' for j,v in enumerate(variables))
        if i < 10:
            body = ';'.join(f'{v}+=i+{j}' for j,v in enumerate(variables))
        elif i < 20:
            body = ';'.join(f'{v}=i/{j+2}' for j,v in enumerate(variables))
        else:
            body = ';'.join(f'{v}=items[(i+{j})&3]' for j,v in enumerate(variables))
        use = '+'.join(v if i < 20 else v+'.n' for v in reversed(variables))
        yield f'live{i+1}', f'''()=>{{
            const items=[{{n:1}},{{n:2}},{{n:3}},{{n:4}}];
            let {init}, count=0, x={2147483640-i%5}, sum=0;
            for(let i=1;i<=16;i++) {{
                {body}; count++; x++; sum+=({use});
            }}
            return sum+x+count;
        }}'''


def main():
    binary = sys.argv[1] if len(sys.argv)>1 else ROOT / 'out/opt-test'
    failed = []
    with tempfile.TemporaryDirectory() as tmp:
        for name, src in cases():
            path = Path(tmp)/(name+'.js')
            path.write_text(src)
            p = subprocess.run([binary,path,'miss'],capture_output=True,text=True,timeout=40)
            counts = [] if p.returncode else [int(v) for v in p.stdout.split()[-1].split('/')]
            if len(counts)!=5 or not counts[2]:
                failed.append(name)
                print('FAIL',name,p.returncode,counts,p.stderr[:180],flush=True)
            else:
                print(name,*counts,flush=True)
    if failed:
        raise SystemExit('Failed '+', '.join(failed))

if __name__ == '__main__':
    main()
