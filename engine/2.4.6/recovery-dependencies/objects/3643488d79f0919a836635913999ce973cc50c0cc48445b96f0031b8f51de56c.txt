"""Capture arguments after the packaged Game source rewriter, before GL Build.
Emulates pinned ARM64 instructions only. malloc/free are bounded host stubs;
the runtime graphics-quality selector is explicitly varied over 0/1/2/3.
"""
from pathlib import Path
import sys,zipfile,hashlib,struct,json
root=Path(__file__).resolve().parent;ws=root.parents[4]
sys.path.insert(0,str(ws/'work/render-upgrade-20261207/materials/toolchain'))
sys.path.insert(0,str(root))
from vm_elf import ELF
from unicorn import Uc,UC_ARCH_ARM64,UC_MODE_ARM,UC_HOOK_CODE
from unicorn.arm64_const import *
with zipfile.ZipFile(ws/'outputs/RUSSIA-RP-2.4.3.apk') as z:data=z.read('lib/arm64-v8a/libGame.so')
assert hashlib.sha256(data).hexdigest()=='89b7cc2d546c76d974399ff2e3fc7912bd7b703532b8346bccc003f2b7135942'
elf=ELF(data)
def capture(vs,fs,tier):
    u=Uc(UC_ARCH_ARM64,UC_MODE_ARM);u.mem_map(0,0x8000000)
    phoff=struct.unpack_from('<Q',data,32)[0];phsize,phnum=struct.unpack_from('<HH',data,54)
    for i in range(phnum):
        typ,fl,off,va,pa,fsz,ms,align=struct.unpack_from('<IIQQQQQQ',data,phoff+i*phsize)
        if typ==1:u.mem_write(va,data[off:off+fsz])
    for section in elf.sections:
        if section['type']!=4:continue
        for p in range(section['offset'],section['offset']+section['size'],24):
            off,info,addend=struct.unpack_from('<QQq',data,p);typ=info&0xffffffff
            if typ==1027:u.mem_write(off,struct.pack('<Q',addend))
            elif typ==1025:
                s=elf.symbols[info>>32];u.mem_write(off,struct.pack('<Q',(s['address']if s['section']else 0x1000000)+addend))
    u.mem_write(0x2000000,fs.encode()+b'\0');u.mem_write(0x2010000,vs.encode()+b'\0')
    u.reg_write(UC_ARM64_REG_SP,0x4000000);u.reg_write(UC_ARM64_REG_TPIDR_EL0,0x4100000)
    u.reg_write(UC_ARM64_REG_X0,0x2100000);u.reg_write(UC_ARM64_REG_X1,0x2000000);u.reg_write(UC_ARM64_REG_X2,0x2010000);u.reg_write(UC_ARM64_REG_X30,0x7000000)
    heap=0x3000000;result={};allocs=[]
    def cstring(ptr):
        b=bytes(u.mem_read(ptr,32769));end=b.find(b'\0');assert 0<=end<=32768;return b[:end].decode('ascii')
    def hook(uc,pc,size,user):
        nonlocal heap
        if pc==0x8114a0:
            result.update(fragment=cstring(uc.reg_read(UC_ARM64_REG_X1)),vertex=cstring(uc.reg_read(UC_ARM64_REG_X2)))
            uc.emu_stop();return
        if pc==0x811490:uc.reg_write(UC_ARM64_REG_W0,tier);uc.reg_write(UC_ARM64_REG_PC,uc.reg_read(UC_ARM64_REG_X30));return
        if pc==0x811460:
            n=uc.reg_read(UC_ARM64_REG_X0);assert 0<n<=131072
            allocs.append(n);uc.reg_write(UC_ARM64_REG_X0,heap);heap+=(n+15)&~15
            assert heap<0x3800000;uc.reg_write(UC_ARM64_REG_PC,uc.reg_read(UC_ARM64_REG_X30));return
        if pc==0x81146c:uc.reg_write(UC_ARM64_REG_PC,uc.reg_read(UC_ARM64_REG_X30));return
        if pc!=0x261c60 and not 0x8114a8<=pc<0x812000:raise RuntimeError(f'unhandled external PC={pc:#x}')
    u.hook_add(UC_HOOK_CODE,hook);u.emu_start(0x261c60,0x7000000,count=2000000)
    assert result;return result,allocs
if __name__=='__main__':
    proof={'gameSHA256':hashlib.sha256(data).hexdigest(),'entry':'0x261c60 -> 0x8114a8 -> rewriter -> 0x8114a0 original trampoline -> 0x261c64','captureBoundary':'original Build arguments before original glShaderSource; no GL/Android process execution','qualitySelector':'controlled values 0,1,2,3; not a claim about a phone setting','profiles':[]}
    out=root/'fixtures/final';out.mkdir(exist_ok=True)
    for v in sorted((root/'fixtures').glob('*.vertex.glsl')):
        f=v.with_name(v.name.replace('.vertex.','.fragment.'))
        if not f.exists():continue
        for tier in (0,1,2,3):
            sources,allocs=capture(v.read_text(),f.read_text(),tier)
            row={'profile':v.stem,'quality':tier,'allocations':allocs,'stages':{}}
            for kind,text in sources.items():
                p=out/f'{v.stem.split(".")[0]}-quality{tier}.{kind}.glsl';p.write_text(text)
                row['stages'][kind]={'file':str(p.relative_to(root)),'bytes':len(text),'sha256':hashlib.sha256(text.encode()).hexdigest(),'unchanged':text==(v if kind=='vertex' else f).read_text(),'vEUses':text.count('vE'),'hasRrCoat':'rrCoat'in text,'hasRrDiffuse':'rrDiffuse'in text}
            proof['profiles'].append(row)
    (root/'final-source-capture-proof.json').write_text(json.dumps(proof,indent=2))
    print(json.dumps([{'profile':p['profile'],'quality':p['quality'],'unchanged':all(s['unchanged']for s in p['stages'].values()),'vE':{k:s['vEUses']for k,s in p['stages'].items()}}for p in proof['profiles']],indent=2))
