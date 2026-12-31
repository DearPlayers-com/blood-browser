"""Check fixed encoder sequences against the checked-in clang table.
Use --refresh only when reviewing an encoder change, on Linux x86-64.
"""
from pathlib import Path
import subprocess as sp,re,sys,tempfile
base=Path('pkg/engine/js/baseline.blood').read_text()
table=Path('pkg/jsjit/x64.tsv')
forms=set()
for raw in re.findall(r'm.emit\(\[([^\]]+)\]',base):
    for alt in range(2):
        data=re.sub(r'if [^{]+\{ (\w+) \} else \{ (\w+) \}',lambda m:m[1+alt],raw)
        data=re.sub(r'CLASS_\w+|\(HF_\w+>>40\).to_u8\(\)|(?:size|words|b|delta).to_u8\(\)','7',data)
        for cc in ([2,3,4,5,6,7,12,13,14,15] if '+cc' in data else [0]):
            buf=bytes(int(x,0) for x in data.replace('0x90+cc',str(144+cc)).split(','))
            if buf.endswith(tuple(bytes.fromhex(x) for x in ('4181fa','4805','480d','813cc2','41c74108','41c74168','41ffa1','41817970','41c74140','41ba','41bb','418b81','4d3b91','4d8991','4889b4c2','42c704d2','498981','498b81','49ff81'))):
                buf+=bytes.fromhex('34120000')
            if buf.hex()=="4983b9": buf+=bytes.fromhex("3412000000")
            forms.add(buf)
forms.update(bytes.fromhex(x) for x in ['b834120000','c3'])
if '--refresh' in sys.argv:
    with tempfile.TemporaryDirectory() as d,table.open('w') as out:
        for form in sorted(forms):
            p=Path(d)/'data'
            p.write_bytes(form)
            dump=sp.check_output(['objdump','-D','-b','binary','-m','i386:x86-64','--insn-width=16',p],text=True)
            asm='; '.join(l.split('\t')[-1].strip() for l in dump.splitlines() if '\t' in l)
            sp.run(['clang','-c','-x','assembler','-','-o',p],input=asm,text=True,check=True)
            encoded=sp.check_output(['objdump','-d','--insn-width=16',p],text=True)
            code=''.join(l.split('\t')[1].replace(' ','') for l in encoded.splitlines() if '\t' in l)
            print(code,asm,sep='\t',file=out)
expected={bytes.fromhex(l.split('\t')[0]) for l in table.read_text().splitlines()}
assert expected==forms, [x.hex() for x in expected^forms]
print(len(forms),'fixed forms passed')
