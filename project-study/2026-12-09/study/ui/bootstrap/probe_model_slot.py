"""Finite VM: nominal AddAtomicModel ID-pointer replacement; no game execution."""
from pathlib import Path
from datetime import datetime,timezone
import importlib.util,json,mmap,struct,sys
sys.dont_write_bytecode=True
OUT=Path(__file__).resolve().parent
spec=importlib.util.spec_from_file_location('bootstrap_reader',OUT/'inspect_bootstrap.py');b=importlib.util.module_from_spec(spec);spec.loader.exec_module(b)
sys.path.insert(0,str(b.W/'work/render-upgrade-20261207/materials/toolchain'))
from unicorn import Uc,UC_ARCH_ARM64,UC_MODE_ARM,UC_HOOK_CODE,UC_HOOK_MEM_READ_UNMAPPED,UC_HOOK_MEM_WRITE_UNMAPPED,UC_HOOK_MEM_FETCH_UNMAPPED
import unicorn.arm64_const as R
GAMEBASE=0x2000000;POOL=0x7000000;SLOTS=0x7100000;LIBPTR=0x7200000;STACK=0x6000000;END=0x9000000;INIT=END+0x1000

def main():
    prior=json.loads((OUT/'bootstrap-inventory.json').read_text());row=prior['libraries']['libmultiplayer.so'];p=b.W/row['matchingExistingELF']['path']
    assert b.file_pin(p)['sha256']==row['actualAPKPayloadSHA256']
    with p.open('rb') as f,mmap.mmap(f.fileno(),0,access=mmap.ACCESS_READ)as mm:
        e=b.m.ELF(mm);u=Uc(UC_ARCH_ARM64,UC_MODE_ARM);pages=set();callbacks=[];instructions=0
        def page(addr):
            addr&=~4095
            if addr in pages:return
            assert len(pages)<32
            u.mem_map(addr,4096);pages.add(addr)
            for s in e.sections:
                if s['type']==8:continue
                lo=max(addr,s['address']);hi=min(addr+4096,s['address']+s['size'])
                if lo<hi:
                    off=s['offset']+lo-s['address'];u.mem_write(lo,mm[off:off+hi-lo])
        def wr(addr,data):
            for pg in range(addr&~4095,(addr+len(data)+4095)&~4095,4096):page(pg)
            u.mem_write(addr,data)
        def word(addr,value):wr(addr,struct.pack('<Q',value))
        def unmapped(uc,access,addr,size,value,user):
            if not 0x1000<=addr<0xa000000:return False
            for pg in range(addr&~4095,(addr+size+4095)&~4095,4096):page(pg)
            return True
        u.hook_add(UC_HOOK_MEM_READ_UNMAPPED|UC_HOOK_MEM_WRITE_UNMAPPED|UC_HOOK_MEM_FETCH_UNMAPPED,unmapped)
        symbol=e.by_name['_ZN10CModelInfo14AddAtomicModelEi'];start=symbol['address'];finish=start+symbol['size']
        def oncode(uc,addr,size,user):
            nonlocal instructions
            instructions+=1
            if start<=addr<finish:return
            assert addr in (GAMEBASE+0x45b3bc,INIT),('unexpected guest call',hex(addr))
            callbacks.append({'address':hex(addr),'this':hex(u.reg_read(R.UC_ARM64_REG_X0))})
            u.reg_write(R.UC_ARM64_REG_PC,u.reg_read(R.UC_ARM64_REG_X30))
        u.hook_add(UC_HOOK_CODE,oncode)
        word(0x3a54f0,POOL);word(0x3a5498,LIBPTR);word(0x3a5548,SLOTS);word(LIBPTR,GAMEBASE);word(POOL,0)
        word(GAMEBASE+0x82eee8+0x38,INIT)
        wr(STACK,bytes(8192));wr(END,b'\x1f\x20\x03\xd5');page(start)
        outputs=[]
        for mid in (1377,1377,1378):
            u.reg_write(R.UC_ARM64_REG_X0,mid);u.reg_write(R.UC_ARM64_REG_SP,STACK+0x1000);u.reg_write(R.UC_ARM64_REG_X30,END)
            u.emu_start(start,END,count=1000)
            assert u.reg_read(R.UC_ARM64_REG_PC)==END
            pointer=u.reg_read(R.UC_ARM64_REG_X0);slot=struct.unpack('<Q',bytes(u.mem_read(SLOTS+mid*8,8)))[0]
            assert pointer==slot
            outputs.append({'modelID':mid,'returnedPointer':hex(pointer),'slotPointer':hex(slot),'storeCounter':struct.unpack('<Q',bytes(u.mem_read(POOL,8)))[0]})
        assert outputs[0]['returnedPointer']!=outputs[1]['returnedPointer']
        assert outputs[1]['slotPointer']==hex(struct.unpack('<Q',bytes(u.mem_read(SLOTS+1377*8,8)))[0])
        report={'schema':'rrp-atomic-model-slot-finite-vm-v1','createdUTC':datetime.now(timezone.utc).isoformat(),'ABI':'arm64-v8a',
                'MP_SHA256':row['actualAPKPayloadSHA256'],'symbol':symbol,'actualAndroidGameExecuted':False,'hooksInstalled':False,
                'scope':'Exact AddAtomicModel nominal allocation/store; constructor+vtable init stubbed; pool/counter/ID pointers synthetic. No loader, model DFF, name/TXD or streaming execution.',
                'results':outputs,'constructorInitCallbacks':callbacks,'mappedBytes':len(pages)*4096,'instructions':instructions,
                'duplicateIDReplacesLookupPointerWithoutKeepingFirst':True,'oldObjectFreedByThisFunction':False,'passed':True}
    (OUT/'model-slot-finite-vm.json').write_text(json.dumps(report,indent=2)+'\n','utf8')
    print(json.dumps({'passed':True,'results':outputs,'mappedBytes':report['mappedBytes']}))

if __name__=='__main__':main()
