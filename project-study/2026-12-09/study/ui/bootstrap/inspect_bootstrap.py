"""Read-only bounded ELF/bootstrap analysis, no native or Android execution."""
from pathlib import Path
from datetime import datetime, timezone
import hashlib, importlib.util, json, mmap, re, struct, sys, zipfile
sys.dont_write_bytecode = True
OUT = Path(__file__).resolve().parent
W = OUT.parents[4]
helper = W / 'work/scene-upgrade-20261206/native-research/audit_shadows.py'
spec = importlib.util.spec_from_file_location('bootstrap_elf_reader', helper)
m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m)

def sha_stream(f):
    h=hashlib.sha256()
    while True:
        b=f.read(1024*1024)
        if not b: return h.hexdigest()
        h.update(b)

def file_pin(p):
    with p.open('rb') as f: digest=sha_stream(f)
    return {'path':p.relative_to(W).as_posix(),'bytes':p.stat().st_size,'sha256':digest}

def main():
    report={'schema':'rrp-bootstrap-static-inventory-v1','createdUTC':datetime.now(timezone.utc).isoformat(),
            'noGameExecution':True,'noProductModification':True,'helper':file_pin(helper),'libraries':{}}
    with zipfile.ZipFile(W/'outputs/RUSSIA-RP-2.4.3.apk') as z:
        for lib in ('libGame.so','libmultiplayer.so'):
            member='lib/arm64-v8a/'+lib
            with z.open(member) as f: actual=sha_stream(f)
            chosen=None
            for folder in ('work/interior-native-audit/arm64-v8a','work/interior-spatial-debug','work/gap-assets/apk-static'):
                candidate=W/folder/lib
                if candidate.is_file() and file_pin(candidate)['sha256']==actual: chosen=candidate;break
            assert chosen, ('No matching existing ELF; do not extract large native files',lib,actual)
            with chosen.open('rb') as f, mmap.mmap(f.fileno(),0,access=mmap.ACCESS_READ) as mm:
                e=m.ELF(mm)
                relevant=[s for s in e.symbols if any(t in s['name'] for t in
                    ('CGame10Initialise','CGame17Initialise','CGame22Initialise','CFileLoader','NvFOpen','NVFOpen',
                     'FileOpen','OpenFile','InitialiseGame','InitGame','InjectHooks','InstallHooks','ApplyGlobalPatches','fopen'))]
                strings=[]
                for needle in (b'gta.dat',b'GTA.DAT',b'default.dat',b'DEFAULT.DAT',b'default.ide',b'DEFAULT.IDE',b'peds.ide',b'PEDS.IDE',b'vehicles.ide',b'VEHICLES.IDE'):
                    pos=0
                    while True:
                        at=mm.find(needle,pos)
                        if at<0:break
                        pos=at+1;start=mm.rfind(b'\0',max(0,at-256),at)+1;end=mm.find(b'\0',at,at+512)
                        if end<0:continue
                        text=mm[start:end].decode('ascii','replace')
                        addr=None
                        for sec in e.sections:
                            if sec['offset']<=start<sec['offset']+sec['size']:
                                addr=sec['address']+start-sec['offset'];break
                        row={'offset':hex(start),'address':hex(addr) if addr is not None else None,'text':text}
                        if row not in strings:strings.append(row)
                bodies={s['name']:{'symbol':s,'instructions':m.disassemble(e,s)} for s in relevant if s['type']==2 and s['section'] and s['size']<=25000}
                row={'APKMember':member,'actualAPKPayloadSHA256':actual,'matchingExistingELF':file_pin(chosen),
                     'symbols':relevant,'pathStrings':strings,'bodies':bodies}
                report['libraries'][lib]=row
                print(json.dumps({'lib':lib,'sha256':actual,'symbols':len(relevant),'bodies':len(bodies),'strings':strings}))
    (OUT/'bootstrap-inventory.json').write_text(json.dumps(report,indent=2)+'\n',encoding='utf8')
    print('report',file_pin(OUT/'bootstrap-inventory.json'))

if __name__=='__main__':main()
