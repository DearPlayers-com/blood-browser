"""Paired standalone and CDP optimized-tier measurements (Linux x64)."""
import argparse
import json
import re
import statistics
import subprocess as sp
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
GAP = HERE/'tiergap'
NODE = """const f=eval(require('fs').readFileSync(process.argv[1],'utf8'));
const n=Number(process.argv[2]);
for(let i=0;i<5;i++) f();
let start=process.hrtime.bigint(), result;
for(let i=0;i<n;i++) result=f();
console.log(result,Number(process.hrtime.bigint()-start)/n);"""


def run(binary, mode, path, count):
    text = sp.check_output([binary,mode,path,str(count)],text=True,timeout=60)
    *rows, line = text.strip().splitlines()
    result, interp, tier, *_ = line.split('\t')
    return result, int(interp), int(tier), dict((k,int(v)) for k,v in (row.split() for row in rows))


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('bench',type=Path)
    parser.add_argument('--browser',type=Path)
    parser.add_argument('--out',type=Path,required=True)
    parser.add_argument('--count',type=int,default=16)
    parser.add_argument('--repeats',type=int,default=3)
    parser.add_argument('--only',default='')
    args = parser.parse_args()
    args.out.mkdir(exist_ok=True,parents=True)
    text = (GAP/'kernels.js').read_text()
    extra = ''.join(f'F.{k} = () => {expr};\n' for k,expr in re.findall(
        r'scripts\.(richards_\w+) = `(.*?)`;', (HERE/'baseline.mjs').read_text(),re.S))
    text = text.replace('const K =',extra+'const K =')
    source = text.split('const K =')[0]
    names = [name for name in re.findall(r'^F\.(\w+) = ',source,re.M)
             if not name.startswith('react') and (not args.only or name in args.only.split(','))]
    with tempfile.TemporaryDirectory() as tmp:
        p = Path(tmp)/'kernel.js'
        with (args.out/'standalone.jsonl').open('w') as stream:
            for i in range(args.repeats):
                for name in names:
                    prefix = ''
                    if name in ('richards','deltablue'):
                        prefix = 'function BenchmarkSuite(){} function Benchmark(){} function alert(msg){throw Error(msg)}\n'
                        prefix += (HERE/'fixtures'/(name+'.js')).read_text() + '\n'
                    p.write_text(prefix+';(()=>{'+source+'\nreturn F.'+name+'()})()')
                    modes = ['baseline','opt']
                    runs = {m:run(args.bench,m,p,args.count) for m in modes[::1-2*(i%2)]}
                    result = runs['baseline'][0]
                    assert runs['opt'][0] == result
                    row = dict(name=name,repeat=i,checksum=result,baseline=runs['baseline'][2],opt=runs['opt'][2],
                               interp=statistics.mean(r[1] for r in runs.values()),**runs['opt'][3])
                    for label,flags in [('node',[]),('jitless',['--jitless'])]:
                        answer,ns = sp.check_output(['node',*flags,'-e',NODE,p,str(args.count)],
                                                     text=True,stderr=sp.DEVNULL).split()
                        assert answer==result,(name,answer,result)
                        row[label] = float(ns)
                    print(json.dumps(row),file=stream,flush=True)
                    print(name, i, row['baseline'],row['opt'],row.get('opt_entries'),flush=True)
        if args.browser:
            (args.out/'engines.json').write_text(json.dumps([
                dict(label=label,executablePath=str(args.browser.resolve()),env={'BLOOD_JS_JIT':mode})
                for label,mode in [('interp','0'),('baseline','baseline'),('opt','opt')]]))
            p.write_text(text)
            sp.run(['node',GAP/'tiergap.mjs','--engines',args.out/'engines.json','--kernels',p,
                    '--only',','.join(names),'--repeats',str(args.repeats),'--ref','baseline',
                    '--out',args.out/'browser.json'],check=True)

if __name__ == '__main__':
    main()
