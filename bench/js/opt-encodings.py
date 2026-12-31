"""Round-trip optimizer x64 instruction forms through objdump and clang."""
from pathlib import Path
import re
import subprocess as sp
import sys
import tempfile

root = Path(__file__).resolve().parents[2]
table = root / 'pkg/jsjit/opt_x64.tsv'
forms = set()
imm = bytes.fromhex('34120000')
suffix = ('488b84c2','4889b4c2','4181f2','813cc2','817cc210','48'+'3d','4805','493b81','49ff81')
for name in ['opt_native','opt_select']:
    text = (root / f'pkg/engine/js/{name}.blood').read_text()
    for raw in re.findall(r'm.emit\(\[([^\]]+)\]\)',text):
        ins = bytes(int(x,0) for x in raw.split(','))
        if ins.endswith(tuple(bytes.fromhex(x) for x in suffix)):
            ins += imm
        forms.add(ins)
# Dynamic forms: exercise both REX extension bits, both directions, and
# the callee-save mask. Branches/slots use the baseline assembler.
for reg in [0,6,10,12]:
    for src in [3,13]:
        forms.add(bytes([0x48|((src>>3)<<2)|(reg>>3),0x89,0xc0|((src&7)<<3)|(reg&7)]))
    for load in [True,False]:
        for lane in [0,15]:
            forms.add(bytes([0x66,0x48|((lane>>3)<<2)|(reg>>3),15,0x7e if load else 0x6e,0xc0|((lane&7)<<3)|(reg&7)]))
        for ctl in [0,1]:
            forms.add(bytes([0x48|ctl|((reg>>3)<<2),0x8b if load else 0x89,(0x81 if ctl else 0x84)|((reg&7)<<3)])+(b'' if ctl else b'\x24')+imm)
for reg in [3,5,12,13,14,15]:
    for opcode in [0x50,0x58]:
        forms.add((b'\x41' if reg>7 else b'')+bytes([opcode+(reg&7)]))
for prefix in ['4881c4','4881ec','3d']:
    forms.add(bytes.fromhex(prefix)+imm)
for cc in [2,3,4,5,6,7,12,13,14,15]:
    forms.add(bytes([15,0x90+cc,0xc0,12,2]))
for dst,src in [(13,14),(3,12),(15,5),(3,5)]:
    rex = 0x40 | (src>>3)<<2 | dst>>3
    for opcode in [1,0x29,0x21,9,0x31,0x39]:
        forms.add(bytes(([rex] if rex!=0x40 else [])+[opcode,0xc0 | ((src&7)<<3) | (dst&7)]))
    for group in [0,5,4,1,6,7]:
        for op,value in [(0x81,imm),(0x83,b'\x05')]:
            forms.add(bytes(([0x41] if dst>7 else [])+[op,0xc0|(group<<3)|(dst&7)])+value)
    forms.add(bytes([0x48|((dst>>3)<<2)|((src>>3)<<1),0x8b,0x44|((dst&7)<<3),0xc2|((src&7)<<3),24]))
for dst,src in [(2,3),(10,5),(3,12),(15,14)]:
    rex = 0x40 | (dst>>3)<<2 | src>>3
    for prefix,ops in [(0x66,[0x28,0x2e,0xef]),(0xf2,[0x2a,0x58,0x5c,0x59,0x5e])]:
        for op in ops:
            forms.add(bytes([prefix]+([rex] if rex!=0x40 else [])+[0x0f,op,0xc0|((dst&7)<<3)|(src&7)]))
with tempfile.TemporaryDirectory() as d:
    p = Path(d)/'data'
    rows = []
    for ins in sorted(forms):
        p.write_bytes(ins)
        text = sp.check_output(['objdump','-D','-b','binary','-m','i386:x86-64','--insn-width=16',p],text=True)
        asm = '; '.join(l.split('\t')[-1].strip() for l in text.splitlines() if '\t' in l)
        sp.run(['clang','-c','-x','assembler','-','-o',p],input=asm,text=True,check=True)
        encoded = sp.check_output(['objdump','-d','--insn-width=16',p],text=True)
        code = ''.join(l.split('\t')[1].replace(' ','') for l in encoded.splitlines() if '\t' in l)
        assert ins.hex()==code,(ins.hex(),asm,code)
        rows.append(code+'\t'+asm+'\n')
    result = ''.join(rows)
    if '--refresh' in sys.argv:
        table.write_text(result)
    assert table.read_text()==result
print(len(forms),'forms passed')
