"""Read exact exported node getters and bounded no-light submit instruction path."""
from pathlib import Path
import hashlib,importlib.util,json,struct,sys,zipfile
sys.dont_write_bytecode=True
ROOT=Path(__file__).resolve().parent;WS=ROOT.parents[3]
def module(name,path):
    s=importlib.util.spec_from_file_location(name,path);m=importlib.util.module_from_spec(s);s.loader.exec_module(m);return m
vm=module('sky_pipeline_vm',ROOT.parent/'headlights/verify_native_abi.py')
base=module('sky_pipeline_asm',ROOT.parent/'world-boundary-research/audit_boundary.py')
from unicorn import Uc,UC_ARCH_ARM64,UC_ARCH_ARM,UC_MODE_ARM,UC_MODE_THUMB
import unicorn.arm64_const as a64
import unicorn.arm_const as a32
GETTERS=('_Z36RxNodeDefinitionGetOpenGLImmInstancev','_Z38RxNodeDefinitionGetOpenGLSubmitNoLightv')
def sha(b):return hashlib.sha256(b).hexdigest()
def main():
    report={'schema':'rrp-native-sky-generic-immediate-pipeline-v1','hooksInstalled':0,'actualGameExecuted':False,'syntheticGetterExecutionOnly':True,'abis':{}}
    with zipfile.ZipFile(WS/'work/render-upgrade-20261207/build/published-download-qzngaort/RUSSIA-RP-2.3.0.apk')as z:
        for abi in ('arm64-v8a','armeabi-v7a'):
            data=z.read('lib/'+abi+'/libGame.so');bits=64 if abi=='arm64-v8a'else 32
            u=Uc(UC_ARCH_ARM64,UC_MODE_ARM)if bits==64 else Uc(UC_ARCH_ARM,UC_MODE_THUMB);u.mem_map(0,0x4000000);e=vm.load(u,data,0)
            reloc={}
            for sec in e.sections:
                if sec['type']not in(4,9):continue
                for off in range(sec['offset'],sec['offset']+sec['size'],sec['entsize']):
                    address,info=struct.unpack_from('<QQ'if bits==64 else'<II',data,off);index=info>>(32 if bits==64 else 8)
                    if index<len(e.symbols):reloc[address]=e.symbols[index]['name']
            targets={};plt=next(s for s in e.sections if s['name']=='.plt')
            for address in range(plt['address'],plt['address']+plt['size'],16 if bits==64 else 4):
                target=base.consumer.imported_target(e,address,reloc)
                if target:
                    targets[address]=target
                    if bits==32 and address>=plt['address']+4 and e.bytes(address-4,4)==bytes.fromhex('7847c046'):targets[address-4]=target
            nodes=[]
            for getter in GETTERS:
                if bits==64:u.reg_write(a64.UC_ARM64_REG_X30,0x3f00000)
                else:u.reg_write(a32.UC_ARM_REG_CPSR,0x30);u.reg_write(a32.UC_ARM_REG_LR,0x3f00001)
                u.emu_start(e.by_name[getter]['address'],0x3f00000,count=50)
                pointer=u.reg_read(a64.UC_ARM64_REG_X0 if bits==64 else a32.UC_ARM_REG_R0)
                words=struct.unpack('<'+('Q'if bits==64 else'I')*10,bytes(u.mem_read(pointer,bits//8*10)))
                name=bytes(u.mem_read(words[0],96)).split(b'\0')[0].decode('ascii')
                row={'getter':e.by_name[getter],'returnedDefinition':hex(pointer),'definitionName':name,'observedPointerWords':[hex(w)for w in words]}
                if 'SubmitNoLight' in name:
                    start=words[1];end=words[2]&~(1 if bits==32 else 0);size=end-(start&~(1 if bits==32 else 0))
                    assert 0<size<2048
                    instructions=base.asm(e,{'address':start,'size':size});calls=[]
                    for n,i in enumerate(instructions):
                        if i['op']in('bl','blx','b','b.w')and i['args'].startswith('#0x'):
                            found=targets.get(int(i['args'][1:],16))
                            if found:calls.append({'pc':i['address'],**found,'precedingInstructions':instructions[max(0,n-7):n]})
                    row.update(boundedBodyStart=hex(start),boundedBodyEnd=hex(end),disassembly=instructions,calls=calls)
                nodes.append(row)
            report['abis'][abi]={'gameSHA256':sha(data),'nodeGetterResults':nodes}
            print(json.dumps({'abi':abi,'noLightCalls':sorted({c['symbol']for c in nodes[1]['calls']})}))
    (ROOT/'immediate-pipeline-proof.json').write_text(json.dumps(report,indent=2)+'\n')
if __name__=='__main__':main()
