"""Annotate exact ARM64 bootstrap calls/literals, with no execution."""
from pathlib import Path
import bisect, importlib.util, json, mmap, re, struct, sys
sys.dont_write_bytecode=True
OUT=Path(__file__).resolve().parent
spec=importlib.util.spec_from_file_location('bootstrap_reader',OUT/'inspect_bootstrap.py')
b=importlib.util.module_from_spec(spec);spec.loader.exec_module(b)
W=b.W;m=b.m

def addresses(e,mm):
    rel={};addends={}
    for sec in e.sections:
        if sec['type'] not in (4,9):continue
        for off in range(sec['offset'],sec['offset']+sec['size'],sec['entsize']):
            address,info=struct.unpack_from('<QQ',mm,off);index=info>>32
            if index<len(e.symbols):rel[address]=e.symbols[index]['name']
            if sec['type']==4:addends[address]=struct.unpack_from('<q',mm,off+16)[0]
    plt=next(s for s in e.sections if s['name']=='.plt')
    rp=next(s for s in e.sections if s['name']=='.rela.plt')
    imports={}
    for idx,off in enumerate(range(rp['offset'],rp['offset']+rp['size'],rp['entsize'])):
        address,info=struct.unpack_from('<QQ',mm,off)
        imports[plt['address']+32+16*idx]=e.symbols[info>>32]['name']
    return rel,addends,imports

def cstring(e,addr):
    try: raw=e.bytes(addr,1)
    except ValueError:return None
    # Bounded cstring rather than consuming another arbitrary data object.
    chars=[]
    for offset in range(300):
        try:c=e.bytes(addr+offset,1)[0]
        except (ValueError,IndexError):return None
        if c==0:return ''.join(chars) if len(chars)>=2 else None
        if not (32<=c<127):return None
        chars.append(chr(c))
    return None

def main():
    previous=json.loads((OUT/'bootstrap-inventory.json').read_text())
    result={'schema':'rrp-bootstrap-annotated-arm64-v1','executedNativeGame':False,'libraries':{}}
    for lib,base in previous['libraries'].items():
        p=W/base['matchingExistingELF']['path']
        with p.open('rb') as f,mmap.mmap(f.fileno(),0,access=mmap.ACCESS_READ) as mm:
            e=m.ELF(mm);rel,addends,imports=addresses(e,mm)
            by_addr={s['address']:s['name'] for s in e.symbols if s['section']}
            names=[s['name']for s in e.symbols if s['type']==2 and s['section'] and s['size']<=25000 and
                   (s['name'].startswith('_ZN5CGame') or any(t in s['name']for t in
                    ('NvFOpen','NvUtilInit','setStorageRoot','GetStoragePath','OS_FileOpen','FindGameFile','_Z14InitialiseGamev','CFileLoader9LoadLevel','CFileLoader15LoadObjectTypes','CFileLoader10LoadObject','CModelInfo14AddAtomicModel','CModelInfo15AddVehicleModel','CModelInfo11AddPedModel','CModelInfo11injectHooks','CFileMgr8OpenFile','_Z12InstallHooksv','InstallSpecialHooks','JNI_OnLoad','_Z11InjectHooksv','_Z18ApplyGlobalPatchesv')))]
            bodies={}
            for name in names:
                regs={};rows=[]
                for ins in m.disassemble(e,e.by_name[name]):
                    i=dict(ins);a=i['args'];op=i['op'];parts=[x.strip()for x in a.split(',')]
                    if op in ('adrp','adr'):
                        if len(parts)==2 and parts[1].startswith('#0x'):regs[parts[0]]=int(parts[1][1:],16)
                    elif op=='add' and len(parts)==3 and parts[1] in regs and parts[2].startswith('#'):
                        try:regs[parts[0]]=regs[parts[1]]+int(parts[2][1:],0)
                        except ValueError:pass
                        text=cstring(e,regs.get(parts[0],0))
                        if text:i['literal']={'register':parts[0],'address':hex(regs[parts[0]]),'text':text}
                    elif op=='ldr':
                        got=re.fullmatch(r'(x\d+), \[(x\d+), #(0x[0-9a-f]+)\]',a)
                        if got and got[2]in regs:
                            slot=regs[got[2]]+int(got[3],16)
                            if slot in rel:i['GOT']={'slot':hex(slot),'symbol':rel[slot],'addend':hex(addends.get(slot,0))}
                        if parts:regs.pop(parts[0],None)
                    elif op=='mov' and len(parts)==2:
                        if parts[1]in regs:regs[parts[0]]=regs[parts[1]]
                        else:regs.pop(parts[0],None)
                    elif op not in ('str','strb','strh','stur','stp','cmp','cmn','tst','b','bl','blr','br','ret','cbz','cbnz','tbz','tbnz')and parts:
                        regs.pop(parts[0],None)
                    if op in ('bl','b')and a.startswith('#0x'):
                        target=int(a[1:],16);symbol=imports.get(target)or by_addr.get(target)
                        if symbol:i['target']=symbol
                        if op=='bl':
                            for reg in list(regs):
                                if reg.startswith('x')and reg[1:].isdigit()and int(reg[1:])<=18:regs.pop(reg,None)
                    rows.append(i)
                bodies[name]={'symbol':e.by_name[name],'instructions':rows}
            result['libraries'][lib]={'SHA256':base['actualAPKPayloadSHA256'],'functions':bodies,
                                     'relocationSymbols':[{'slot':hex(a),'symbol':n,'addend':hex(addends.get(a,0))}for a,n in rel.items()if any(t in n for t in ('Storage','NvFOpen','OS_FileOpen','CFileLoader','CGame'))]}
    (OUT/'bootstrap-annotated.json').write_text(json.dumps(result,indent=2)+'\n','utf8')
    lines=[]
    for lib,r in result['libraries'].items():
        for name,f in r['functions'].items():
            lines.append('\n'+lib+' '+name+' '+hex(f['symbol']['address']))
            for i in f['instructions']:
                extra=' '.join(k+'='+str(i[k])for k in ('literal','GOT','target')if k in i)
                lines.append(i['address']+' '+i['op'].ljust(8)+' '+i['args'].ljust(38)+' '+extra)
    (OUT/'bootstrap-annotated.txt').write_text('\n'.join(lines)+'\n','utf8')
    print(json.dumps({lib:len(r['functions'])for lib,r in result['libraries'].items()}))

if __name__=='__main__':main()
