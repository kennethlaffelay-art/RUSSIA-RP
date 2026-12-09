"""Finite exact CJavaWrapper::GetEnv / NV thread wrapper JNI ABI fixtures.

No actual JavaVM, threads or Android calls. Demand-mapped ELF pages only; all
foreign boundaries are explicit recorders. No native library is loaded by host.
"""
from pathlib import Path
from datetime import datetime, timezone
import hashlib, importlib.util, json, mmap, struct, sys
sys.dont_write_bytecode=True
OUT=Path(__file__).resolve().parent
s=importlib.util.spec_from_file_location('rrp_ui_native_reader',OUT/'inspect_native_ui.py')
q=importlib.util.module_from_spec(s);s.loader.exec_module(q)
sys.path.insert(0,str(q.W/'work/render-upgrade-20261207/materials/toolchain'))
from unicorn import Uc,UC_ARCH_ARM,UC_ARCH_ARM64,UC_MODE_ARM,UC_MODE_THUMB,UC_HOOK_CODE,UC_HOOK_MEM_READ_UNMAPPED,UC_HOOK_MEM_WRITE_UNMAPPED,UC_HOOK_MEM_FETCH_UNMAPPED
import unicorn.arm64_const as R64
import unicorn.arm_const as R32
GET='_ZN12CJavaWrapper6GetEnvEv'
SPAWN='_ZN12CJavaWrapper17NVThreadSpawnProcEPv'
STACK=0x6000000;VM=0x7000000;VMT=0x7001000;ENV=0x7002000;ENVT=0x7003000;TLS=0x7100000;ARG=0x7200000;END=0x7300000
def sha(b):return hashlib.sha256(b).hexdigest()
def relocations(e):
    result={}
    for sec in e.sections:
        if sec['type'] not in (4,9):continue
        for at in range(sec['offset'],sec['offset']+sec['size'],sec['entsize']):
            address,info=struct.unpack_from('<QQ'if e.bits==64 else'<II',e.data,at)
            idx=info>>32 if e.bits==64 else info>>8
            if idx<len(e.symbols):result[address]=e.symbols[idx]['name']
    return result
def run(e,case,function=GET):
    is64=e.bits==64;R=R64 if is64 else R32;mask=(1<<e.bits)-1;ps=e.bits//8;pf='<Q'if is64 else'<I'
    u=Uc(UC_ARCH_ARM64 if is64 else UC_ARCH_ARM,UC_MODE_ARM if is64 else UC_MODE_THUMB)
    pages=set();events=[];count=0
    regs=[getattr(R,'UC_ARM64_REG_X'+str(i))for i in range(31)]if is64 else[getattr(R,'UC_ARM_REG_R'+str(i))for i in range(13)]
    PC=R.UC_ARM64_REG_PC if is64 else R.UC_ARM_REG_PC;LR=R.UC_ARM64_REG_X30 if is64 else R.UC_ARM_REG_LR;SP=R.UC_ARM64_REG_SP if is64 else R.UC_ARM_REG_SP
    def page(address):
        address&=~4095
        if address in pages:return
        assert len(pages)<64,'page budget'
        u.mem_map(address,4096);pages.add(address)
        for sec in e.sections:
            if sec['type']==8:continue
            lo=max(address,sec['address']);hi=min(address+4096,sec['address']+sec['size'])
            if lo<hi:
                off=sec['offset']+lo-sec['address'];u.mem_write(lo,bytes(e.data[off:off+hi-lo]))
    def write(address,data):
        for at in range(address&~4095,(address+len(data)+4095)&~4095,4096):page(at)
        u.mem_write(address,data)
    def read(address,size):
        for at in range(address&~4095,(address+size+4095)&~4095,4096):page(at)
        return bytes(u.mem_read(address,size))
    def cstr(ptr):
        out=bytearray()
        for i in range(512):
            c=read(ptr+i,1)[0]
            if not c:return out.decode('ascii')
            out.append(c)
        raise AssertionError('string limit')
    def miss(uc,access,address,size,value,user):
        if not 0x1000<=address<0x8000000:return False
        for at in range(address&~4095,(address+size+4095)&~4095,4096):page(at)
        return True
    u.hook_add(UC_HOOK_MEM_READ_UNMAPPED|UC_HOOK_MEM_WRITE_UNMAPPED|UC_HOOK_MEM_FETCH_UNMAPPED,miss)
    def arg(n):return u.reg_read(regs[n])
    def ret(v=0):u.reg_write(regs[0],v&mask);u.reg_write(PC,u.reg_read(LR))
    rel=relocations(e)
    # Only the globals actually read by the selected bounded function are bound.
    assert 'javaVM'in e.by_name
    java=e.by_name['javaVM']['address'];write(java,struct.pack(pf,VM))
    for slot,name in rel.items():
        if name=='javaVM':write(slot,struct.pack(pf,java))
        elif name=='__stack_chk_guard':write(slot,struct.pack(pf,TLS+0x100));write(TLS+0x100,struct.pack(pf,0x13572468))
    write(VM,struct.pack(pf,VMT));write(ENV,struct.pack(pf,ENVT))
    methods={0x7400000:'JavaVM.GetEnv',0x7400100:'JavaVM.AttachCurrentThread',0x7400200:'JavaVM.DetachCurrentThread'}
    for idx,at in ((6,0x7400000),(4,0x7400100),(5,0x7400200)):
        write(VMT+idx*ps,struct.pack(pf,at|(0 if is64 else 1)))
    symbol=e.by_name[function];start=symbol['address']&~1;finish=start+symbol['size']
    # Resolve exact imported call stubs using the pinned readers.
    bodies=q.b.m.disassemble(e,symbol)if is64 else q.a32.cfg_disassemble(e,symbol)
    imports={}
    if is64:
        aa=q.load('rrp_ui_annotations',OUT.parent/'bootstrap/annotate_bootstrap.py');_,_,imports=aa.addresses(e,e.data)
    else:
        for ins in bodies:
            if ins['op']in('bl','blx','b','b.w')and ins['args'].startswith('#0x'):
                at=int(ins['args'][1:],16);call=q.a32.c.imported_target(e,at,rel)
                if call:imports[at]=call['symbol']
    callback=0x7400300
    write(ARG,struct.pack(pf,0x2468ace0)+struct.pack(pf,callback|(0 if is64 else 1))+b'\0'*32)
    def hook(uc,pc,size,user):
        nonlocal count
        count+=1
        method=methods.get(pc&~1)
        if method=='JavaVM.GetEnv':
            assert arg(0)==VM and arg(2)==0x10006
            write(arg(1),struct.pack(pf,ENV if case.get('getEnvPointer',False)else 0))
            events.append({'boundary':method,'version':hex(arg(2)),'controlledStatus':case['status'],'controlledOutEnv':bool(case.get('getEnvPointer',False))})
            ret(case['status']);return
        if method=='JavaVM.AttachCurrentThread':
            assert arg(0)==VM and arg(2)==0
            write(arg(1),struct.pack(pf,ENV if case.get('attachPointer',False)else 0))
            events.append({'boundary':method,'controlledStatus':case['attachStatus'],'controlledOutEnv':bool(case.get('attachPointer',False))})
            ret(case['attachStatus']);return
        if method=='JavaVM.DetachCurrentThread':
            assert arg(0)==VM;events.append({'boundary':method,'controlledStatus':0});ret();return
        if pc&~1==callback:
            assert function==SPAWN and arg(0)==0x2468ace0
            events.append({'boundary':'native-callback-recording-stub','controlledReturn':0x1234});ret(0x1234);return
        if start<=pc<finish:return
        name=imports.get(pc&~1)
        if name=='_Z3LogPKcz':events.append({'boundary':'Log-recording-stub','message':cstr(arg(0))});ret();return
        if name=='_ZdlPv':
            assert function==SPAWN and arg(0)==ARG
            events.append({'boundary':'delete-thread-argument-recording-stub'});ret();return
        raise AssertionError(('unexpected execution boundary',hex(pc),name))
    u.hook_add(UC_HOOK_CODE,hook)
    write(STACK+0xf000,b'\0'*4096);write(END,b'\x1f\x20\x03\xd5'if is64 else b'\x00\xbf')
    if is64:write(TLS,b'\0'*0x40);u.reg_write(R64.UC_ARM64_REG_TPIDR_EL0,TLS)
    for reg in regs:u.reg_write(reg,0)
    u.reg_write(SP,STACK+0xff00);u.reg_write(LR,END|(0 if is64 else 1));u.reg_write(regs[0],ARG if function==SPAWN else 0)
    page(start);u.emu_start(symbol['address'],END,count=2000)
    assert u.reg_read(PC)==END,'instruction budget'
    result=u.reg_read(regs[0]);boundaries=[v['boundary']for v in events]
    assert boundaries.count('JavaVM.AttachCurrentThread')==(1 if case['status']==-2 else 0)
    if function==GET:
        assert 'JavaVM.DetachCurrentThread'not in boundaries
        expected=ENV if case.get('expectedNonNull',False)else 0
        assert result==expected,(case,result,expected)
    else:
        assert result==0x1234
        assert boundaries.count('native-callback-recording-stub')==1
        assert boundaries.count('JavaVM.DetachCurrentThread')==(1 if case['status']==-2 and case['attachStatus']==0 else 0)
    return {'fixture':case,'symbol':function,'events':events,'returnValue':hex(result),'mappedBytes':len(pages)*4096,'instructionsIncludingRecorders':count,'passed':True}
def main():
    prior=json.loads((OUT/'native-ui-inventory.json').read_text('utf8'))
    cases=[{'label':'already-attached','status':0,'getEnvPointer':True,'expectedNonNull':True},
      {'label':'GetEnv-success-null-output','status':0},
      {'label':'detached-attach-success','status':-2,'attachStatus':0,'attachPointer':True,'expectedNonNull':True},
      {'label':'detached-attach-fails','status':-2,'attachStatus':-1},
      {'label':'detached-attach-success-null-output','status':-2,'attachStatus':0},
      {'label':'unsupported-version','status':-3}, {'label':'generic-error','status':-1}]
    report={'schema':'rrp-native-ui-JNI-thread-finite-v1','createdUTC':datetime.now(timezone.utc).isoformat(),'AndroidOrJavaVMExecuted':False,'ActualThreadCreated':False,'NativeLibraryLoadedByHost':False,'ABIs':{}}
    for abi in ('arm64-v8a','armeabi-v7a'):
        pin=prior['libraries'][abi+'/libmultiplayer.so'];path=q.W/pin['matchingExistingELF']['path']
        assert q.pin(path)['sha256']==pin['actualAPKPayloadSHA256']
        with path.open('rb')as f,mmap.mmap(f.fileno(),0,access=mmap.ACCESS_READ)as mm:
            e=q.b.m.ELF(mm)
            rows=[run(e,c)for c in cases]
            # Empty name deliberately avoids Java Thread naming/reflection branches.
            rows += [run(e,c,SPAWN)for c in cases if c['label']in('already-attached','detached-attach-success','detached-attach-fails','unsupported-version')]
            pins={n:{'address':hex(e.by_name[n]['address']),'bytes':e.by_name[n]['size'],'codeSHA256':sha(q.rawbytes(e,e.by_name[n]['address']&~1,e.by_name[n]['size']))}for n in(GET,SPAWN)}
        report['ABIs'][abi]={'MPSHA256':pin['actualAPKPayloadSHA256'],'functionPins':pins,'cases':rows}
        print(json.dumps({'ABI':abi,'cases':len(rows),'maxMappedBytes':max(v['mappedBytes']for v in rows),'passed':True}),flush=True)
    report['limits']=['Only the unchanged selected function instructions execute in finite Unicorn guest memory. Every JavaVM/platform/log/delete/callback operation is a recording fixture, not real JNI or a real thread.',
      'NVThreadSpawnProc cases use an empty name and cover its native callback/detach path only; Java Thread naming, exceptions and pthread creation are not executed.',
      'GetEnv attach success does not prove that the real producer runs on any named thread, that all callers handle null, or that a native View is attached.',
      'No global native-library unload or process shutdown reference cleanup is exercised.']
    report['scriptPin']=q.pin(Path(__file__))
    p=OUT/'jni-thread-finite-v1.json';assert not p.exists();p.write_text(json.dumps(report,indent=2)+'\n','utf8')
if __name__=='__main__':main()
