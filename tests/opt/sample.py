"""Generate an isolated x64 test262 probe; do not grant FFI to the normal probe."""
from pathlib import Path
import os
import json
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[2]
TEST = ROOT/'tests/test262'
sys.path.insert(0,str(TEST))
import run

PATHS = '''language/expressions language/statements/for language/statements/if
language/statements/while built-ins/RegExp built-ins/Array/prototype/map
built-ins/Array/prototype/sort built-ins/Array/prototype/filter built-ins/Function
built-ins/Object language/statements/class'''.split()


def build(path):
    tmp = ROOT/'pkg/opt_probe_gen'
    tmp.mkdir()
    manifest = tmp/'package.blood'
    main = tmp/'main.blood'
    try:
        manifest.write_text((TEST/'package.blood').read_text().replace('jsprobe','optprobe')
                            .replace('Ffi {}','Ffi { symbols: ["@indirect"] }'))
        src = (TEST/'main.blood').read_text().replace('namespace jsprobe','namespace optprobe')
        start = src.index('    provide',src.index('pub fn main()'))
        end = src.index('\n}',start)
        src = src[:start]+'''    provide { std.Unsafe } {
        provide { std.sys.Host, std.tasks.PoolTasks, jsjit.Native, Enter, jsjit.Code } {
            let mode = std.sys.Env.var("BLOOD_JS_JIT") ?? "0"
            if mode == "opt" {
                if !(std.os.target() is .Linux) || !(std.os.uname_arch() is .Some(.X86_64)) || jsjit.Native.permitted() != 1 { return 4 }
                provide { Generated(true,true) } { run_tests()? }
            } else { provide { jsjit.RunGenerated.Off } { run_tests()? } }
        }
    }'''+src[end:]
        src = src.replace('    let at_resolution = mode == "module"', '''    let forced = jsjit.RunGenerated.optimizing()
    if forced {
        js.opt_init(mut rt)
        rt.tier[0][27] = 1
        rt.tier[0][57] = 2
    }
    defer { if forced { js.release_tier(mut rt) } }
    let at_resolution = mode == "module"''')
        main.write_text(src+'\n'+(ROOT/'bench/js/generated.blood').read_text().split('namespace jsbench')[1])
        subprocess.run(['blood','build','optprobe.main','-o',path],cwd=ROOT,check=True)
    finally:
        manifest.unlink(missing_ok=True)
        main.unlink(missing_ok=True)
        tmp.rmdir()


if __name__ == '__main__':
    run.ENGINE = ROOT/'out/optprobe'
    run.ENGINE.parent.mkdir(exist_ok=True)
    if '--no-build' not in sys.argv:
        build(run.ENGINE)
    sets = []
    for mode in ['0','opt']:
        os.environ['BLOOD_JS_JIT'] = mode
        report = ROOT/f'out/opt-sample-{mode}.json'
        sys.argv = ['run.py','--no-build','--report',str(report),'--jobs','5','--batch','32',*PATHS]
        run.main()
        sets.append({(p,m) for p,m,*_ in json.loads(report.read_text())['failures']})
    a,b = sets
    print('failures',len(a),len(b),'fixed',sorted(a-b),'new',sorted(b-a))
    sys.exit(a != b)
