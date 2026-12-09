"""Separate ARM32 static bootstrap evidence, no ARM64 offset inference."""
from pathlib import Path
from datetime import datetime,timezone
import importlib.util,json,mmap,re,struct,sys,zipfile
sys.dont_write_bytecode=True
OUT=Path(__file__).resolve().parent
spec=importlib.util.spec_from_file_location('bootstrap_reader',OUT/'inspect_bootstrap.py');b=importlib.util.module_from_spec(spec);spec.loader.exec_module(b)
spec=importlib.util.spec_from_file_location('bootstrap_calls',b.W/'work/render-upgrade-20261207/shadows/prove_consumer.py');c=importlib.util.module_from_spec(spec);spec.loader.exec_module(c)
def small_string(e,addr):
    out=[]
    for off in range(256):
        at=addr+off;raw=b''
        for section in e.sections:
            if section['type']!=8 and section['address']<=at<section['address']+section['size']:
                pos=section['offset']+at-section['address'];raw=e.data[pos:pos+1];break
        if not raw:return None
        value=raw[0]
        if value==0:return ''.join(out) if len(out)>=2 else None
        if not 32<=value<127:return None
        out.append(chr(value))
    return None
def cfg_disassemble(e,symbol):
    # Thumb literal pools interrupt linear decode. Follow bounded in-function
    # branch edges; no dynamic branches or indirect calls are guessed.
    start=symbol['address']&~1;end=start+symbol['size'];pending=[start];seen={}
    md=b.m.capstone.Cs(b.m.capstone.CS_ARCH_ARM,b.m.capstone.CS_MODE_THUMB)
    while pending:
        at=pending.pop()
        if at in seen or not start<=at<end:continue
        for ins in md.disasm(e.bytes(at,end-at),at):
            if ins.address in seen:break
            row={'address':hex(ins.address),'op':ins.mnemonic,'args':ins.op_str};seen[ins.address]=row
            assert len(seen)<15000
            op=ins.mnemonic;a=ins.op_str
            branch=op.startswith('b')and op not in('bl','blx','bx','bic','bics','bfi','bfc')and a.startswith('#0x')
            if branch:
                target=int(a[1:],16)
                if start<=target<end:pending.append(target)
                if op in('b','b.w'):break
            if op in('cbz','cbnz')and a.split(',')[-1].strip().startswith('#0x'):
                target=int(a.split(',')[-1].strip()[1:],16)
                if start<=target<end:pending.append(target)
            if (op in('pop','pop.w')and 'pc'in a)or(op=='bx'and a=='lr'):break
    return [seen[a]for a in sorted(seen)]
def main():
    report={'schema':'rrp-bootstrap-arm32-static-v1','createdUTC':datetime.now(timezone.utc).isoformat(),'ABI':'armeabi-v7a','GameExecuted':False,'VMExecuted':False,
            'method':'Bounded Thumb CFG follows direct branches/CBZ through inline pools; indirect branch/switch dataflow not solved. PIC literal annotations checked locally, not full symbolic execution.','libraries':{}}
    with zipfile.ZipFile(b.W/'outputs/RUSSIA-RP-2.4.3.apk')as z:
        for lib in ('libGame.so','libmultiplayer.so'):
            member='lib/armeabi-v7a/'+lib
            with z.open(member)as f:actual=b.sha_stream(f)
            chosen=None
            for directory in ('work/interior-native-audit/armeabi-v7a','work/interior-spatial-debug'):
                candidate=b.W/directory/(lib if 'audit'in directory else 'arm32-'+lib)
                if candidate.is_file()and b.file_pin(candidate)['sha256']==actual:chosen=candidate;break
            assert chosen,('No current exact existing ARM32 native',lib,actual)
            with chosen.open('rb')as f,mmap.mmap(f.fileno(),0,access=mmap.ACCESS_READ)as mm:
                e=b.m.ELF(mm);rel={}
                for sec in e.sections:
                    if sec['type']not in(4,9):continue
                    for off in range(sec['offset'],sec['offset']+sec['size'],sec['entsize']):
                        at,info=struct.unpack_from('<II',mm,off);index=info>>8
                        if index<len(e.symbols):rel[at]=e.symbols[index]['name']
                byaddr={s['address']&~1:s['name']for s in e.symbols if s['section']}
                names=[s['name']for s in e.symbols if s['section']and s['type']==2 and s['size']<=25000 and
                       (any(t in s['name']for t in ('CGame10Initialise','CGame5Init2','CGame11InjectHooks','CFileLoader9LoadLevel','CFileLoader15LoadObjectTypes','CFileMgr8OpenFile','InitialiseGamev','InstallSpecialHooks','JNI_OnLoad','NvFOpen','NvUtilInit','OS_FileOpen','FindGameFile')))]
                functions={}
                for name in names:
                    regs={};rows=[]
                    for ins in cfg_disassemble(e,e.by_name[name]):
                        row=dict(ins);a=row['args'];op=row['op'];pc=int(row['address'],16)
                        literal=re.fullmatch(r'(r\d+), \[pc, #(0x[0-9a-f]+)\]',a)
                        if op.startswith('ldr')and literal:
                            at=((pc+4)&~3)+int(literal[2],16)
                            value=struct.unpack('<I',e.bytes(at,4))[0];regs[literal[1]]=value
                            row['PCPool']={'address':hex(at),'rawValue':hex(value)}
                        addpc=re.fullmatch(r'(r\d+), pc',a)
                        if op.startswith('add')and addpc and addpc[1]in regs:
                            reg=addpc[1];regs[reg]=(regs[reg]+pc+4)&0xffffffff
                            txt=small_string(e,regs[reg])
                            if txt:row['literal']={'register':reg,'address':hex(regs[reg]),'text':txt}
                        got=re.fullmatch(r'(r\d+), \[(r\d+)\]',a)
                        if op.startswith('ldr')and got and got[2]in regs:
                            slot=regs[got[2]]
                            if slot in rel:row['GOT']={'slot':hex(slot),'symbol':rel[slot]}
                        adr=re.fullmatch(r'(r\d+), #(0x[0-9a-f]+)',a)
                        if op=='adr'and adr:
                            addr=((pc+4)&~3)+int(adr[2],16);txt=small_string(e,addr)
                            if txt:row['literal']={'register':adr[1],'address':hex(addr),'text':txt}
                        if op in('bl','blx','b','b.w')and a.startswith('#0x'):
                            target=int(a[1:],16);call=c.imported_target(e,target,rel)
                            if call:row['target']=call['symbol'];row['PLT']=call
                            elif target in byaddr:row['target']=byaddr[target]
                        if op in('bl','blx'):
                            for reg in ('r0','r1','r2','r3'):regs.pop(reg,None)
                        elif op.startswith(('b','cbz','cbnz'))and op not in('bic','bics','bfi','bfc'):
                            regs.clear()
                        elif op.startswith('ldr')and not literal:
                            regs.pop(a.split(',')[0],None)
                        elif not literal and not addpc and op!='adr'and op.startswith(('mov','lsl','lsr','asr','and','orr','eor','sub','add','mul','mvn')):
                            regs.pop(a.split(',')[0],None)
                        rows.append(row)
                    functions[name]={'symbol':e.by_name[name],'instructions':rows}
                pathstrings=[]
                for needle in (b'gta.dat',b'GTA.DAT',b'DEFAULT.DAT',b'peds.ide',b'PEDS.IDE',b'vehicles.ide',b'VEHICLES.IDE'):
                    pos=0
                    while True:
                        at=mm.find(needle,pos)
                        if at<0:break
                        pos=at+1;start=mm.rfind(b'\0',max(0,at-128),at)+1;end=mm.find(b'\0',at,at+256)
                        if end>=0:pathstrings.append({'offset':hex(start),'text':mm[start:end].decode('ascii','replace')})
                report['libraries'][lib]={'APKMember':member,'actualAPKPayloadSHA256':actual,'matchingExistingELF':b.file_pin(chosen),'functions':functions,'pathStrings':pathstrings}
    (OUT/'bootstrap-arm32.json').write_text(json.dumps(report,indent=2)+'\n','utf8')
    lines=[]
    for lib,r in report['libraries'].items():
        for name,f in r['functions'].items():
            lines.append('\n'+lib+' '+name+' '+hex(f['symbol']['address']))
            for i in f['instructions']:
                extra=' '.join(k+'='+str(i[k])for k in('literal','PCPool','GOT','target')if k in i)
                lines.append(i['address']+' '+i['op'].ljust(8)+' '+i['args'].ljust(35)+' '+extra)
    (OUT/'bootstrap-arm32.txt').write_text('\n'.join(lines)+'\n','utf8')
    print(json.dumps({lib:{'SHA256':r['actualAPKPayloadSHA256'],'functions':len(r['functions']),'strings':r['pathStrings']}for lib,r in report['libraries'].items()}))
if __name__=='__main__':main()
