"""Bounded ARM64 emulation of pinned pure string-builder instruction paths.
No Android/JNI startup, system calls, donor scripts or native host execution.
Stops before C++ stream finalization; append helper byte ranges are collected.
"""
from pathlib import Path
import sys,zipfile,hashlib,struct,json
root=Path(__file__).resolve().parent
ws=root.parents[4]
sys.path.insert(0,str(ws/'work/render-upgrade-20261207/materials/toolchain'))
sys.path.insert(0,str(root))
from vm_elf import ELF,disassemble
from unicorn import Uc,UC_ARCH_ARM64,UC_MODE_ARM,UC_HOOK_CODE
from unicorn.arm64_const import *
with zipfile.ZipFile(ws/'outputs/RUSSIA-RP-2.4.3.apk') as z:data=z.read('lib/arm64-v8a/libmultiplayer.so')
assert hashlib.sha256(data).hexdigest()=='2577fe605b4acf8fbd2c6bb1b4530cd837e6463c16901b0024f780ae43cec2cd'
elf=ELF(data)
helpers={'format':disassemble(elf,{'address':0x1bb564,'size':140}),'varargs':disassemble(elf,{'address':0x1bb70c,'size':156})}
plt=next(s for s in elf.sections if s['name']=='.plt');rel=next(s for s in elf.sections if s['name']=='.rela.plt')
helpers['external']={}
for idx,p in enumerate(range(rel['offset'],rel['offset']+rel['size'],24)):
    off,info,a=struct.unpack_from('<QQq',data,p);va=plt['address']+32+16*idx
    if va in (0x37de40,0x37d8c0,0x37d110,0x37d130):helpers['external'][hex(va)]=elf.symbols[info>>32]['name']
if __name__=='__main__':(root/'builder-format-helpers.json').write_text(json.dumps(helpers,indent=2))
def capture(kind,flags):
    u=Uc(UC_ARCH_ARM64,UC_MODE_ARM);u.mem_map(0,0x4000000)
    phoff=struct.unpack_from('<Q',data,32)[0];phsize,phnum=struct.unpack_from('<HH',data,54)
    for i in range(phnum):
        typ,fl,off,va,pa,fs,ms,align=struct.unpack_from('<IIQQQQQQ',data,phoff+i*phsize)
        if typ==1:u.mem_write(va,data[off:off+fs])
    # Apply RELATIVE relocations to match the ET_DYN zero load bias.
    for section in elf.sections:
        if section['type']!=4:continue
        for p in range(section['offset'],section['offset']+section['size'],24):
            off,info,addend=struct.unpack_from('<QQq',data,p)
            if (info&0xffffffff)==1027:u.mem_write(off,struct.pack('<Q',addend))
            elif (info&0xffffffff)==1025:
                symbol=elf.symbols[info>>32]
                u.mem_write(off,struct.pack('<Q',(symbol['address'] if symbol['section'] else 0xc00000)+addend))
    u.reg_write(UC_ARM64_REG_SP,0xf00000);u.reg_write(UC_ARM64_REG_TPIDR_EL0,0xe00000)
    u.reg_write(UC_ARM64_REG_W0,flags);u.reg_write(UC_ARM64_REG_X30,0xd00000)
    start,end=(0x1b9b3c,0x1ba09c) if kind=='fragment' else (0x1ba26c,0x1bae30)
    pieces=[];calls=[]
    def hook(uc,pc,size,user):
        if pc==end:uc.emu_stop();return
        if pc==0x1bb484: # stream constructor, not used by collected appends
            uc.reg_write(UC_ARM64_REG_PC,uc.reg_read(UC_ARM64_REG_X30));return
        if pc==0x37d2f0: # exact PLT strlen; no memory writes
            ptr=uc.reg_read(UC_ARM64_REG_X0);b=bytes(uc.mem_read(ptr,65536));n=b.find(b'\0');assert 0<=n<65536
            uc.reg_write(UC_ARM64_REG_X0,n);uc.reg_write(UC_ARM64_REG_PC,uc.reg_read(UC_ARM64_REG_X30));return
        if pc==0x37de40: # exact PLT vsnprintf, one promoted float, verified helper
            target=uc.reg_read(UC_ARM64_REG_X0);capacity=uc.reg_read(UC_ARM64_REG_X1);fmtptr=uc.reg_read(UC_ARM64_REG_X2);ap=uc.reg_read(UC_ARM64_REG_X3)
            fmt=bytes(uc.mem_read(fmtptr,16)).split(b'\0')[0].decode('ascii');assert fmt=='%.4f',repr(fmt)
            stack,grtop,vrtop,groff,vroff=struct.unpack('<QQQii',bytes(uc.mem_read(ap,32)))
            value=struct.unpack('<d',bytes(uc.mem_read(vrtop+vroff,8)))[0]
            text=(fmt%value).encode();assert 0<capacity<=64
            uc.mem_write(target,text[:capacity-1]+b'\0');uc.reg_write(UC_ARM64_REG_X0,len(text));uc.reg_write(UC_ARM64_REG_PC,uc.reg_read(UC_ARM64_REG_X30));return
        if pc in (0x37d110,0x37d130): # exact PLT memmove/memcpy used by to_string SSO
            target=uc.reg_read(UC_ARM64_REG_X0);source=uc.reg_read(UC_ARM64_REG_X1);n=uc.reg_read(UC_ARM64_REG_X2);assert n<65536
            uc.mem_write(target,bytes(uc.mem_read(source,n)));uc.reg_write(UC_ARM64_REG_PC,uc.reg_read(UC_ARM64_REG_X30));return
        if pc==0x37d8c0:
            ptr=uc.reg_read(UC_ARM64_REG_X1);name=bytes(uc.mem_read(ptr,128)).split(b'\0')[0].decode('ascii')
            raise RuntimeError(f'controlled dlsym dependency {name}')
        if 0x1bb564<=pc<0x1bb7a8:return
        if pc==0x1bb7a8:
            ptr=uc.reg_read(UC_ARM64_REG_X1);n=uc.reg_read(UC_ARM64_REG_W2)
            assert 0<n<65536
            pieces.append(bytes(uc.mem_read(ptr,n)).decode('ascii'))
            calls.append({'returnPC':hex(uc.reg_read(UC_ARM64_REG_X30)),'sourceVA':hex(ptr),'bytes':n})
            uc.reg_write(UC_ARM64_REG_PC,uc.reg_read(UC_ARM64_REG_X30));return
        if not (start<=pc<start+(1840 if kind=='fragment' else 3628)):
            raise RuntimeError(f'unhandled helper {pc:#x}, LR={uc.reg_read(UC_ARM64_REG_X30):#x}')
    u.hook_add(UC_HOOK_CODE,hook)
    try:u.emu_start(start,0xd00000,count=20000)
    except Exception as e:raise RuntimeError(f'{e}; PC={u.reg_read(UC_ARM64_REG_PC):#x},x9={u.reg_read(UC_ARM64_REG_X9):#x},x21={u.reg_read(UC_ARM64_REG_X21):#x}') from e
    text=''.join(pieces)
    assert 20<len(text)<65536
    return text,calls
if __name__=='__main__':
    result={'librarySHA256':hashlib.sha256(data).hexdigest(),'execution':'bounded ARM64 source-builder emulation, no Android process','profiles':[]}
    out=root/'fixtures';out.mkdir(exist_ok=True)
    for flags in (0x40,0x42,0x46,0x62,0x462,0x662,0xc62,0x10462,0x840,0x2042,0x20042):
        row={'flags':hex(flags),'stages':{}}
        for kind in ('fragment','vertex'):
            try:
                text,calls=capture(kind,flags)
                path=out/f'actual-{flags:08x}.{kind}.glsl';path.write_text(text)
                row['stages'][kind]={'file':path.name,'sha256':hashlib.sha256(text.encode()).hexdigest(),'bytes':len(text),'appendCalls':calls}
            except Exception as e:row['stages'][kind]={'error':str(e)}
        result['profiles'].append(row)
    (root/'builder-capture-proof.json').write_text(json.dumps(result,indent=2))
    print(json.dumps({x['flags']:{k:('ok' if 'file'in v else v)for k,v in x['stages'].items()}for x in result['profiles']},indent=2))
