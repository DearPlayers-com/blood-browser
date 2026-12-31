// Integration tests for the privileged entry. Unlike engine unit tests,
// these require Linux x64 and permission to publish executable code.
import assert from 'node:assert/strict';
import { execFileSync } from 'node:child_process';
import { mkdtempSync, writeFileSync, rmSync } from 'node:fs';
import { tmpdir } from 'node:os';
import { join } from 'node:path';

const dir = mkdtempSync(join(tmpdir(), 'baseline-test-'));
const cases = [
  ['overflow', '()=>2147483647 + 1'],
  ['signed zero', '()=>{let x=-1;return 1/(x*0)}'],
  ['unordered', '()=>{let x=0/0;return x<1 || x>=1 ? 1:0}'],
  ['mixed', '()=>{let t=0.25;for(let i=1000;i>0;i--)t=t*0.5+i;return t}'],
  ['dense', '()=>{let a=[1,2,3]; a[1]=7;return a[1]}'],
  ['holes', '()=>{let a=[1,,3];a[1]=2;return a[1]}'],
  ['bounds', '()=>{let a=[1];a[-1]=2;return a[-1]}'],
  ['frozen', '(()=>{let a=Object.freeze([3]);return ()=>{try {a[0]=4}catch(e){return a[0]}return 0}})()'],
  ['accessor', '(()=>{let o={get x(){return 7}};return ()=>o.x+1})()'],
  ['proxy', '(()=>{let o=new Proxy({},{get(){return 8}});return ()=>o.x+1})()'],
  ['call', '(()=>{function step(x){return x+1}return ()=>{let t=0;for(let i=0;i<800;i++)t=step(t);return t}})()'],
  ['throw', '(()=>{function bad(){throw 42}return ()=>{try{bad()}catch(e){return e}}})()'],
  ['native', '()=>Math.floor(4.5)+1'],
  ['missing', '(()=>{function sum(x,y){return y===undefined?x:0}return ()=>{let t=0;for(let i=0;i<100;i++)t+=sum(i);return t}})()'],
  ['extra', '(()=>{function sum(x){return arguments.length+x}return ()=>{let t=0;for(let i=0;i<100;i++)t+=sum(i,1,2);return t}})()'],
  ['method', '(()=>{class A{f(x){return x+this.n}}const a=new A;a.n=7;return ()=>{let t=0;for(let i=0;i<100;i++)t+=a.f(i);return t}})()'],
  ['constructor', '(()=>{function C(x){this.n=x;if(x>8)return {n:7}}return ()=>{let t=0;for(let i=0;i<100;i++)t+=new C(i).n;return t}})()'],
  ['closure', '(()=>{const add=x=>y=>x+y;return ()=>{let t=0;for(let i=0;i<100;i++)t+=add(i)(2);return t}})()'],
  ['recursive', '(()=>{function rec(x){return x?rec(x-1)+1:0}return ()=>rec(30)})()'],
  ['poll', '()=>{let x=0;for(let i=0;i<4096;i++)x+=i;return x}'],
];
try {
  for (const [name, expression] of cases) {
    const file = join(dir, 'case.js');
    const script = "'use strict';(" + expression + ')';
    writeFileSync(file, script);
    const line = execFileSync(process.argv[2], ['baseline', file, '3', 'gc'], {encoding:'utf8'});
    const fields = line.trim().split('\t');
    assert.equal(fields[0], String(eval(script)()), name);
    if (name === 'poll') assert.ok(+fields[11] > 0);
    if (name === 'call') assert.ok(+fields[13] > 2000 && +fields[14] > 2000);
    console.log('ok', name);
  }
} finally { rmSync(dir, {recursive:true}); }
