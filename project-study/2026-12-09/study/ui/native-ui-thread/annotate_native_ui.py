"""Bounded native JNI annotations and direct ARM64 call witnesses; read-only."""
from pathlib import Path
from datetime import datetime, timezone
import bisect, hashlib, importlib.util, json, mmap, re, struct, sys
sys.dont_write_bytecode = True
OUT = Path(__file__).resolve().parent
def load(name, path):
    s = importlib.util.spec_from_file_location(name, path)
    m = importlib.util.module_from_spec(s); s.loader.exec_module(m); return m
q = load('native_ui_reader', OUT / 'inspect_native_ui.py')
a = load('native_ui_old_annotations', OUT.parent / 'bootstrap/annotate_bootstrap.py')
W = q.W
def cstring(e, addr):
    out = bytearray()
    for i in range(300):
        try: v = q.rawbytes(e, addr + i, 1)[0]
        except ValueError: return None
        if not v: return out.decode('ascii') if len(out) >= 2 else None
        if not 32 <= v < 127: return None
        out.append(v)
    return None
def main():
    inventory = json.loads((OUT / 'native-ui-inventory.json').read_text('utf8'))
    report = {'schema':'rrp-native-ui-arm64-annotated-v1', 'createdUTC':datetime.now(timezone.utc).isoformat(),
              'GameExecuted':False, 'libraries':{}}
    for lib in ('libmultiplayer.so','libGame.so'):
        prior = inventory['libraries']['arm64-v8a/' + lib]
        p = W / prior['matchingExistingELF']['path']
        assert q.pin(p)['sha256'] == prior['actualAPKPayloadSHA256']
        with p.open('rb') as f, mmap.mmap(f.fileno(),0,access=mmap.ACCESS_READ) as mm:
            e = q.b.m.ELF(mm); rel, addends, imports = a.addresses(e,mm)
            byaddr = {s['address']:s['name'] for s in e.symbols if s['section']}
            annotated = {}
            for name, body in prior['bodies'].items():
                regs = {}; rows = []
                for ins in body['instructions']:
                    i=dict(ins); op=i['op']; args=i['args']; parts=[v.strip()for v in args.split(',')]
                    if op in ('adrp','adr') and len(parts)==2 and parts[1].startswith('#0x'):
                        regs[parts[0]]=int(parts[1][1:],16)
                    elif op=='add' and len(parts)==3 and parts[1] in regs and parts[2].startswith('#'):
                        try: regs[parts[0]]=regs[parts[1]]+int(parts[2][1:],0)
                        except ValueError: pass
                        addr=regs.get(parts[0],0); text=cstring(e,addr)
                        if text:i['literal']={'VA':hex(addr),'register':parts[0],'text':text}
                    elif op=='ldr':
                        got=re.fullmatch(r'(x\d+), \[(x\d+), #(0x[0-9a-f]+)\]',args)
                        if got and got[2] in regs:
                            slot=regs[got[2]]+int(got[3],16)
                            if slot in rel:i['GOT']={'slot':hex(slot),'symbol':rel[slot],'addend':hex(addends.get(slot,0))}
                        regs.pop(parts[0],None)
                    elif op=='mov' and len(parts)==2:
                        if parts[1] in regs:regs[parts[0]]=regs[parts[1]]
                        else:regs.pop(parts[0],None)
                    elif op not in ('str','strb','strh','stur','stp','cmp','cmn','tst','b','bl','blr','br','ret','cbz','cbnz','tbz','tbnz'):
                        regs.pop(parts[0],None)
                    if op in ('b','bl') and args.startswith('#0x'):
                        target=int(args[1:],16);symbol=imports.get(target)or byaddr.get(target)
                        if symbol:i['target']=symbol
                        if op=='bl':
                            for reg in list(regs):
                                if reg.startswith('x') and reg[1:].isdigit() and int(reg[1:])<=18:regs.pop(reg,None)
                    rows.append(i)
                annotated[name]={'symbol':body['symbol'],'codeSHA256':body['codeSHA256'],'instructions':rows}
            # Scan actual 4-byte aligned A64 B/BL words; not a whole-program reachability proof.
            targets = {s['address']:s['name'] for s in prior['symbols'] if s['type']==2}
            targets.update({p:n for p,n in imports.items() if q.wanted(n)})
            spans=sorted((s['address'],s['address']+s['size'],s['name'])for s in e.symbols if s['section'] and s['type']==2 and s['size'])
            starts=[v[0]for v in spans];calls=[]
            for section in e.sections:
                if section['name'] not in ('.text','.plt'):continue
                for off in range(section['offset'],section['offset']+section['size']-3,4):
                    word=struct.unpack_from('<I',mm,off)[0]
                    if word&0x7c000000 != 0x14000000:continue
                    pc=section['address']+off-section['offset'];imm=word&0x3ffffff
                    if imm&0x2000000:imm-=0x4000000
                    target=pc+imm*4
                    if target not in targets:continue
                    at=bisect.bisect_right(starts,pc)-1
                    owner=spans[at][2]if at>=0 and pc<spans[at][1] else None
                    calls.append({'PC':hex(pc),'op':'bl'if word&0x80000000 else'b','targetVA':hex(target),'target':targets[target],'containingDynamicSymbol':owner})
            report['libraries'][lib]={'SHA256':prior['actualAPKPayloadSHA256'],'functions':annotated,'directCallWitnesses':calls,
              'JNIRelevantRelocations':[{'slot':hex(at),'symbol':n,'addend':hex(addends.get(at,0))}for at,n in rel.items()if any(t in n for t in('javaVM','jvm','JavaVM','JNIEnv','GUIManager5clazz','SnapShotsWrapper5clazz'))]}
    dest=OUT/'native-ui-arm64-annotated.json';dest.write_text(json.dumps(report,indent=2)+'\n','utf8')
    lines=[]
    for lib,v in report['libraries'].items():
        for n,f in v['functions'].items():
            lines.append('\n'+lib+' '+n+' '+hex(f['symbol']['address']))
            for i in f['instructions']:
                extra=' '.join(k+'='+str(i[k])for k in('literal','GOT','target')if k in i)
                lines.append(i['address']+' '+i['op'].ljust(8)+' '+i['args'].ljust(40)+' '+extra)
    (OUT/'native-ui-arm64-annotated.txt').write_text('\n'.join(lines)+'\n','utf8')
    print(json.dumps({lib:{'functions':len(v['functions']),'callWitnesses':len(v['directCallWitnesses'])}for lib,v in report['libraries'].items()}))
if __name__=='__main__':main()
