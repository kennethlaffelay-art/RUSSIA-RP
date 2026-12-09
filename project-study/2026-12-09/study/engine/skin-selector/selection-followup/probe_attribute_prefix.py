"""Valid attribute producer -> shader selection prefix, bounded native CPU only.

No malformed indices, GPU, actual mesh, shader compile, Android or live hooks.
SetupDrawState is stopped at an explicit boundary after influence flag writes;
its final tail callback is not executed and no full-method PASS is asserted.
"""
from pathlib import Path
from datetime import datetime, timezone
import hashlib, importlib.util, itertools, json, struct, sys, zipfile
sys.dont_write_bytecode=True
R=Path(__file__).resolve().parent
def load(name,path):
    s=importlib.util.spec_from_file_location(name,path);m=importlib.util.module_from_spec(s);s.loader.exec_module(m);return m
S=load('rrp_attribute_surface',R/'inspect_surface.py')
V=load('rrp_attribute_vm',R.parents[1]/'probe_format_wrapper.py')
from unicorn import UC_HOOK_CODE
SET='_Z22emu_ArraysVertexAttribjijhi'
SETUP='_ZN10ArrayState14SetupDrawStateEv'
def sha(b):return hashlib.sha256(b).hexdigest()
def main():
    dest=R/'attribute-prefix-finite-v2.json';assert not dest.exists()
    result={'schema':'rrp-valid-attribute-selection-prefix-finite-v1',
        'createdUTC':datetime.now(timezone.utc).isoformat(),'scriptSHA256':sha(Path(__file__).read_bytes()),
        'supersedesFailedOracle':'v1 confused the GL type input with the stored RQ enum; no first-version PASS claimed',
        'VMSourceSHA256':sha(Path(V.__file__).read_bytes()),'status':'failed',
        'scope':{'VMBytesPerABI':0x4000000,'validAttributeIndicesOnly':[4,5],
            'nativeAttributeSetterExecuted':True,'nativeSetupDrawStatePrefixExecuted':True,
            'finalSetupTailExecuted':False,'actualMeshDrawOrGPUExecuted':False,
            'AndroidGameOrDriverExecuted':False,'runtimeHooksInstalled':False},'ABIs':{}}
    try:
        with zipfile.ZipFile(S.W/'outputs/RUSSIA-RP-2.4.3.apk')as z:
            for abi,pin in V.PINS.items():
                raw=z.read('lib/'+abi+'/libGame.so');assert sha(raw)==pin
                vm=V.VM(raw,abi=='arm64-v8a');e=vm.e
                state=e.by_name['staticState'];flags=e.by_name['curShaderStateFlags']
                assert state['type']==1 and state['size'] in(192,224)and flags['size']==4
                base=0x48 if vm.is64 else 0x30
                boundary=0x250bb4 if vm.is64 else 0x1bd440
                assert base+6*20<=state['size']
                hits=[]
                def observer(u,pc,size,user):
                    if pc in vm.external:hits.append(vm.external[pc])
                vm.u.hook_add(UC_HOOK_CODE,observer)
                rows=[]
                for count,weights_on,indices_on in itertools.product((3,4),(False,True),(False,True)):
                    vm.u.mem_write(state['address'],bytes(state['size']))
                    vm.u.mem_write(flags['address'],struct.pack('<I',0x20c2))
                    attrs=[]
                    for index,components,fmt,normal,offset,enabled in[(4,count,0x1406,1,32,weights_on),(5,4,0x1401,0,16,indices_on)]:
                        if not enabled:continue
                        before=bytes(vm.u.mem_read(state['address'],state['size']))
                        vm.call(SET,[index,components,fmt,normal,offset])
                        after=bytes(vm.u.mem_read(state['address'],state['size']))
                        pos=base+index*20;record=after[pos:pos+20]
                        assert record[:2]==bytes((1,normal))
                        actual_count,zero,actual_offset,gltype=struct.unpack_from('<4I',record,4)
                        assert(actual_count,zero,actual_offset)==(components,0,offset)
                        assert gltype==(0 if fmt==0x1406 else 2),(fmt,gltype)
                        assert after[:pos]==before[:pos]and after[pos+20:]==before[pos+20:]
                        attrs.append({'index':index,'components':components,'inputGLType':hex(fmt),
                            'normalized':normal,'offset':offset,'storedRQFormatEnum':gltype,
                            'recordSHA256':sha(record),'otherStateBytesPreserved':True})
                    # Execute the exact this-only prefix, stopping before final tail.
                    if not vm.is64:vm.u.reg_write(V.a32.UC_ARM_REG_CPSR,0x30)
                    vm.u.reg_write(vm.sp,V.STACK);vm.u.mem_write(V.STACK,bytes(256))
                    vm.u.reg_write(vm.regs[0],state['address']);vm.u.reg_write(vm.lr,V.END|(0 if vm.is64 else 1))
                    vm.u.emu_start(e.by_name[SETUP]['address'],boundary,count=4096)
                    assert vm.u.reg_read(vm.pc)==boundary
                    actual=struct.unpack('<I',bytes(vm.u.mem_read(flags['address'],4)))[0]
                    expected=(0x100 if count==4 else 0x80)if weights_on and indices_on else 0
                    assert actual&0x180==expected
                    rows.append({'weightComponents':count,'weightsEnabled':weights_on,
                        'indicesEnabled':indices_on,'attributes':attrs,
                        'resultFlags':hex(actual),'influenceBits':hex(actual&0x180),
                        'stoppedAtBoundaryBeforeTail':True,'passed':True})
                assert not hits,hits
                result['ABIs'][abi]={'GameSHA256':pin,'stateSymbol':state,
                    'attributeRecordBase':base,'attributeStride':20,
                    'setupBoundaryVA':hex(boundary),'undefinedExternalHits':hits,
                    'caseCount':len(rows),'cases':rows,'passed':True}
                print(json.dumps({'ABI':abi,'cases':len(rows),'passed':True}))
        result['status']='passed'
    except Exception as error:result['failure']={'type':type(error).__name__,'message':str(error)[:1500]}
    dest.write_text(json.dumps(result,indent=2)+'\n',encoding='utf8')
    print(json.dumps({'status':result['status'],'failure':result.get('failure')}))
    return 0 if result['status']=='passed'else 1
if __name__=='__main__':raise SystemExit(main())
