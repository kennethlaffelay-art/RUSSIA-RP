"""Finite VM: exact NvFOpen instructions, synthetic libc/filesystem dependencies.

No Game process, Android, hook installation or host filesystem open by guest.
Only bounded ELF pages are mapped; fopen/FindGameFile return controlled fixtures.
"""
from pathlib import Path
from datetime import datetime,timezone
import hashlib,importlib.util,json,mmap,struct,sys
sys.dont_write_bytecode=True
OUT=Path(__file__).resolve().parent
spec=importlib.util.spec_from_file_location('bootstrap_reader',OUT/'inspect_bootstrap.py');b=importlib.util.module_from_spec(spec);spec.loader.exec_module(b)
sys.path.insert(0,str(b.W/'work/render-upgrade-20261207/materials/toolchain'))
from unicorn import Uc,UC_ARCH_ARM64,UC_MODE_ARM,UC_HOOK_CODE,UC_HOOK_MEM_READ_UNMAPPED,UC_HOOK_MEM_WRITE_UNMAPPED,UC_HOOK_MEM_FETCH_UNMAPPED
import unicorn.arm64_const as R
MASK=(1<<64)-1
STACK=0x6000000;HEAP=0x7000000;INPUT=0x8000000;ROOT=0x8001000;TLS=0x5000000;END=0x9000000

def run(e,case):
    u=Uc(UC_ARCH_ARM64,UC_MODE_ARM);pages=set();instructionCount=0;calls=[];opens=[];comparisons=[];alloc=HEAP;fallback=[]
    def page(address):
        address&=~4095
        if address in pages:return
        assert len(pages)<256,'VM bounded page budget'
        u.mem_map(address,4096);pages.add(address)
        for s in e.sections:
            if s['type']==8:continue
            lo=max(address,s['address']);hi=min(address+4096,s['address']+s['size'])
            if lo<hi:
                off=s['offset']+lo-s['address'];u.mem_write(lo,e.data[off:off+hi-lo])
    def write(address,data):
        for p in range(address&~4095,(address+len(data)+4095)&~4095,4096):page(p)
        u.mem_write(address,data)
    def read(address,size):
        for p in range(address&~4095,(address+size+4095)&~4095,4096):page(p)
        return bytes(u.mem_read(address,size))
    def unmapped(uc,access,address,size,value,user):
        if address<0x1000 or address>0xa000000:return False
        for p in range(address&~4095,(address+size+4095)&~4095,4096):page(p)
        return True
    u.hook_add(UC_HOOK_MEM_READ_UNMAPPED|UC_HOOK_MEM_WRITE_UNMAPPED|UC_HOOK_MEM_FETCH_UNMAPPED,unmapped)
    def reg(n):return u.reg_read(getattr(R,'UC_ARM64_REG_X'+str(n)))
    def ret(value=0):u.reg_write(R.UC_ARM64_REG_X0,value&MASK);u.reg_write(R.UC_ARM64_REG_PC,reg(30))
    def cstr(ptr):
        if ptr==0:return b''
        out=bytearray()
        for i in range(2048):
            value=read(ptr+i,1)[0]
            if value==0:return bytes(out)
            out.append(value)
        raise AssertionError('unterminated fixture string')
    def getstr(ptr):
        first=read(ptr,1)[0]
        if first&1:
            length,data=struct.unpack('<QQ',read(ptr+8,16))
            return read(data,length)
        return read(ptr+1,first>>1)
    def malloc(n):
        nonlocal alloc
        assert n<4096
        addr=alloc;alloc=(alloc+n+31)&~15;write(addr,bytes(n));return addr
    def putstr(ptr,data):
        if len(data)<=22:write(ptr,bytes([len(data)<<1])+data+b'\0'+bytes(22-len(data)))
        else:
            mem=malloc(len(data)+1);write(mem,data+b'\0');write(ptr,struct.pack('<QQQ',(len(data)+1)|1,len(data),mem))
    def cmp(a,c):return (a>c)-(a<c)
    native=e.by_name['_Z7NvFOpenPKcS0_ii'];start=native['address'];finish=start+native['size']
    def oncode(uc,address,size,user):
        nonlocal instructionCount
        instructionCount+=1
        if start<=address<finish:return
        calls.append(hex(address))
        if address==0x37d2f0:ret(len(cstr(reg(0))))
        elif address in (0x37d120,0x37f0b0):ret(malloc(reg(0)))
        elif address==0x37d130:
            dest=reg(0);write(dest,read(reg(1),reg(2)));ret(dest)
        elif address==0x37d750:ret(cmp(read(reg(0),reg(2)),read(reg(1),reg(2))))
        elif address==0x380ab0:
            a=cstr(reg(0));c=cstr(reg(1));n=reg(2)
            comparisons.append({'input':a.decode('ascii'),'literal':c.decode('ascii'),'length':n})
            ret(cmp((a+b'\0').ljust(n,b'\0')[:n].lower(),(c+b'\0').ljust(n,b'\0')[:n].lower()))
        elif address==0x1dd128:
            if STACK<=reg(0)<STACK+0x8000:
                fmt=cstr(reg(3)).decode('ascii');args=tuple(cstr(reg(i)).decode('ascii')for i in range(4,4+fmt.count('%s')))
                write(reg(0),(fmt%args).encode('ascii')+b'\0')
            ret()
        elif address==0x1dd2ac:
            fmt=cstr(reg(2)).decode('ascii');args=tuple(cstr(reg(i)).decode('ascii')for i in range(3,3+fmt.count('%s')))
            write(reg(0),(fmt%args).encode('ascii')+b'\0');ret()
        elif address==0x1dd1cc:
            result=getstr(reg(0)).find(cstr(reg(1)),reg(2));ret(result if result>=0 else MASK)
        elif address==0x37fb10:ret(cmp(getstr(reg(0))[reg(1):reg(1)+reg(2)],cstr(reg(3))))
        elif address==0x37dc80:
            path=cstr(reg(0)).decode('ascii');mode=cstr(reg(1)).decode('ascii');opens.append({'path':path,'mode':mode})
            ret(0 if case.get('failFirstOpen') and len(opens)==1 else HEAP+0xf000)
        elif address==0x1c6348:putstr(reg(0),cstr(reg(1)));ret(reg(0))
        elif address==0x37fb00:
            fallback.append({'root':cstr(reg(0)).decode('ascii'),'relative':getstr(reg(1)).decode('ascii')})
            putstr(reg(8),case['resolvedFixture'].encode('ascii'));ret()
        elif address in (0x1dd350,0x37d030,0x37f0a0,0x37dca0,0x37d290):ret()
        else:raise AssertionError(('Unstubbed guest call',hex(address),case['label']))
    u.hook_add(UC_HOOK_CODE,oncode)
    for p in range(STACK,STACK+0x8000,4096):page(p)
    write(INPUT,case['input'].encode('ascii')+b'\0');write(ROOT,b'/fixture/RMLT/\0');write(TLS,bytes(4096));write(END,b'\x1f\x20\x03\xd5')
    globalAddr=e.by_name['g_pszStorage']['address'];write(globalAddr,struct.pack('<Q',ROOT));write(0x3a5418,struct.pack('<Q',globalAddr))
    # These globals are only passed to ignored logging stubs, never dereferenced.
    write(0x3a6710,bytes(8))
    for n in range(31):u.reg_write(getattr(R,'UC_ARM64_REG_X'+str(n)),0)
    u.reg_write(R.UC_ARM64_REG_SP,STACK+0x7000);u.reg_write(R.UC_ARM64_REG_X30,END);u.reg_write(R.UC_ARM64_REG_X1,INPUT);u.reg_write(R.UC_ARM64_REG_TPIDR_EL0,TLS)
    page(start);u.emu_start(start,END,count=20000)
    assert u.reg_read(R.UC_ARM64_REG_PC)==END,('instruction limit',case['label'])
    assert [r['path']for r in opens]==case['expectedOpens'],(case['label'],opens)
    assert (u.reg_read(R.UC_ARM64_REG_X0)!=0)==case.get('success',True)
    return {'case':case,'observedFopen':opens,'caseInsensitiveComparisons':comparisons,'controlledFindGameFileCalls':fallback,
            'instructionsIncludingStubEntries':instructionCount,'mappedBytes':len(pages)*4096,'passed':True,
            'foreignCallsStubbed':sorted(set(calls))}

def main():
    prior=json.loads((OUT/'bootstrap-inventory.json').read_text());base=prior['libraries']['libmultiplayer.so'];p=b.W/base['matchingExistingELF']['path']
    assert b.file_pin(p)['sha256']==base['actualAPKPayloadSHA256']
    cases=[]
    for name in ('GTA.DAT','PEDS.IDE','VEHICLES.IDE'):
        for supplied in ('DATA\\'+name,'data/'+name.lower(),'DaTa/'+name.swapcase()):
            target={'GTA.DAT':'gta.dat','PEDS.IDE':'peds.ide','VEHICLES.IDE':'vehicles.ide'}[name]
            cases.append({'label':'redirect '+supplied,'input':supplied,'expectedOpens':['/fixture/RMLT/SAMP/'+target]})
    for supplied in ('DATA\\DEFAULT.DAT','DATA\\DEFAULT.IDE','data/maps/BRWinter.IDE','data/maps/Unknown.ide'):
        cases.append({'label':'unchanged '+supplied,'input':supplied,'expectedOpens':['/fixture/RMLT/'+supplied.replace('\\','/')]})
    cases.append({'label':'controlled lookup after miss','input':'DATA\\DEFAULT.IDE','failFirstOpen':True,
                  'resolvedFixture':'/fixture/RMLT/data/default.ide','expectedOpens':['/fixture/RMLT/DATA/DEFAULT.IDE','/fixture/RMLT/data/default.ide']})
    cases.append({'label':'known redirect comparison is prefix length','input':'DATA/GTA.DAT.extra',
                  'expectedOpens':['/fixture/RMLT/SAMP/gta.dat']})
    cases.append({'label':'controlled redirected file absent','input':'DATA/GTA.DAT','failFirstOpen':True,
                  'resolvedFixture':'','expectedOpens':['/fixture/RMLT/SAMP/gta.dat'],'success':False})
    cases.append({'label':'absolute path rejected by replacement','input':'/fixture/RMLT/data/gta.dat',
                  'expectedOpens':[],'success':False})
    for supplied,target in (('DATA\\SCRIPT\\SCRIPTV1.IMG','SAMP/script.img'),('data/script/scriptv1.img','SAMP/script.img'),('DATA\\SCRIPT\\mainV1.scm','SAMP/main.scm')):
        cases.append({'label':'script alias '+supplied,'input':supplied,'expectedOpens':['/fixture/RMLT/'+target]})
    for supplied in ('DATA\\MAPS\\paths.IMG','DATA\\SCRIPT\\SCRIPT.IMG'):
        cases.append({'label':'no direct alias '+supplied,'input':supplied,'expectedOpens':['/fixture/RMLT/'+supplied.replace('\\','/')]})
    with p.open('rb') as f,mmap.mmap(f.fileno(),0,access=mmap.ACCESS_READ)as mm:
        e=b.m.ELF(mm);results=[run(e,c)for c in cases]
    report={'schema':'rrp-nvfopen-finite-vm-v1','createdUTC':datetime.now(timezone.utc).isoformat(),'ABI':'arm64-v8a',
            'MP_SHA256':base['actualAPKPayloadSHA256'],'symbol':'_Z7NvFOpenPKcS0_ii','actualAndroidGameExecuted':False,
            'hostNativeGameLoaded':False,'hooksInstalled':False,'guestFilesystemAccess':False,
            'scope':'Exact original NvFOpen instructions; string/libc/format/file/decrypt helpers stubbed. Last case controls FindGameFile output, not its real directory scan.',
            'testCount':len(results),'cases':results,'passed':all(r['passed']for r in results)}
    (OUT/'nvfopen-finite-vm.json').write_text(json.dumps(report,indent=2)+'\n','utf8')
    print(json.dumps({'testCount':len(results),'maxMappedBytes':max(r['mappedBytes']for r in results),'passed':report['passed']}))

if __name__=='__main__':main()
