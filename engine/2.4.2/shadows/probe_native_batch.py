"""Finite real ARM Im2D traces; no live Game, GL, network, or runtime hooks."""
import sys, pathlib, json, zipfile, struct, hashlib
sys.dont_write_bytecode=True
OUT=pathlib.Path(__file__).resolve().parent; ROOT=OUT.parents[2]
sys.path.insert(0,str(ROOT/'work/engine-upgrade-20261208/world'))
import capture_immediate_queue as immediate
arm=immediate.arm
from unicorn import UC_HOOK_MEM_WRITE

class VM(immediate.VM):
    def __init__(self,data,abi):
        super().__init__(data,abi)
        self.events=[];self.copies=[];self.capture_rq_only=False;self.callback_range=None
        self.allowed.extend(self.e.by_name[n] for n in ('_Z21RwIm2DRenderPrimitive15RwPrimitiveTypeP14RwOpenGLVertexi','_Z21emu_ArraysDrawCurrentj','_ZN10ArrayState4DrawEj','_Z16emu_ArraysVertexPvjjj','_ZN10ArrayState16SetupVertexStateEPS_b','_ZN14RQVertexBuffer3SetEPKvjPFvvE','_Z27_rwOpenGLIm2DSetSubmitFuncsv','_Z17_rwOpenGLIm2DOpenP8RwDevice','_Z16RQDrawNonIndexedP8RQShader10RQDrawModejj','_ZN14RQVertexBuffer7SetSafeEv','_ZN13RQIndexBuffer7SetSafeEv'))
        self.writes=[]
        self.u.hook_add(UC_HOOK_MEM_WRITE,lambda u,a,p,n,v,user:self.writes.append((p,n,v)))
        self.shader,self.vtable,self.apply_stub=0x2100000,0x2110000,0x2701000
        self.pointer(self.shader,self.vtable);self.pointer(self.vtable+(0x30 if self.is64 else 0x18),self.apply_stub if self.is64 else self.apply_stub|1)
        self.stubs[self.apply_stub]='fixture_shader_apply'
    def hook(self,u,pc,size,user):
        if self.callback_range and self.callback_range[0]<=pc<self.callback_range[1]:return
        name=self.stubs.get(pc);args=[u.reg_read(r)for r in self.regs]
        if name in ('memcpy','__aeabi_memcpy'):
            dest,source,n=args[:3];assert 0<n<=4096
            data=bytes(u.mem_read(source,n));u.mem_write(dest,data)
            self.copies.append({'destination':hex(dest),'source':hex(source),'bytes':n,'sha256':hashlib.sha256(data).hexdigest(),'nativeLR':hex(u.reg_read(self.lr))});self.ret(dest);return
        if name=='_Z21emu_ArraysDrawCurrentj':
            self.events.append({'name':name,'mode':args[0],'nativeLR':hex(u.reg_read(self.lr))})
        if name=='_Z16RQDrawNonIndexedP8RQShader10RQDrawModejj' and self.capture_rq_only:
            self.events.append({'name':name,'args':args,'nativeLR':hex(u.reg_read(self.lr))});self.ret();return
        if name=='_Z16emu_ArraysVertexPvjjj':
            self.events.append({'name':name,'pointer':hex(args[0]),'bytes':args[1],'vertices':args[2],'stride':args[3]})
        if name=='_ZN13RQVertexState5ApplyEPS_':self.events.append({'name':name,'args':args});self.ret();return
        if name in ('_ZN10ArrayState14SetupDrawStateEv','_Z16RQSetDescriptionRK25RQVertexBufferDescription','fixture_shader_apply','_Z16SetupVertexArrayv','_Z21ES2BindActiveTexturesv'):
            self.events.append({'name':name,'args':args});self.ret();return
        if name=='glDrawArrays':self.events.append({'name':name,'args':args[:3]});self.ret();return
        if name in ('glBindBuffer','glBufferData','glBufferSubData'):
            self.events.append({'name':name,'args':args})
            if name=='glBufferData' and args[1]==840:self.events[-1]['payloadSHA256']=hashlib.sha256(bytes(u.mem_read(args[2],840))).hexdigest()
            self.ret();return
        # These are explicit finite shader/matrix/attribute API stubs, not GL
        # execution. The native submission and queue-copy routines stay native.
        if name and any(t in name for t in ('SetupScreenSpaceProjection','emu_ArraysReset','Im2DBegin','Im2DEnd','emu_glMatrix','emu_glLoad','emu_glPopMatrix','ArraysVertexAttrib','OpenGLSetVertexAlpha','OpenGLIm2D')) and name not in ('_Z27_rwOpenGLIm2DSetSubmitFuncsv','_Z17_rwOpenGLIm2DOpenP8RwDevice'):
            self.events.append({'name':name,'args':args});self.ret();return
        return super().hook(u,pc,size,user)

def main():
    report={'schema':'rrp-evening-shadow-im2d-batch-proof-v1','executedNativeGame':False,'GLCallsAreStubs':True,'ABIs':{}}
    with zipfile.ZipFile(ROOT/'outputs/RUSSIA-RP-2.4.1.apk') as z:
        for abi in ('arm64-v8a','armeabi-v7a'):
            data=z.read(f'lib/{abi}/libGame.so'); vm=VM(data,abi);u,e=vm.u,vm.e; is64=e.bits==64
            regs=(arm.UC_ARM64_REG_X0,arm.UC_ARM64_REG_X1,arm.UC_ARM64_REG_X2,arm.UC_ARM64_REG_X3) if is64 else (arm.UC_ARM_REG_R0,arm.UC_ARM_REG_R1,arm.UC_ARM_REG_R2,arm.UC_ARM_REG_R3)
            lr,pc=(arm.UC_ARM64_REG_X30,arm.UC_ARM64_REG_PC) if is64 else (arm.UC_ARM_REG_LR,arm.UC_ARM_REG_PC)
            def call(name,args=()):
                for r,v in zip(regs,args):u.reg_write(r,v)
                u.reg_write(lr,0x7000000);u.emu_start(e.by_name[name]['address'],0x7000000,count=100000)
            vm.setup();vm.capture_rq_only=True
            device=0x2200000
            call('_Z17_rwOpenGLIm2DOpenP8RwDevice',[device]);before_submit=bytes(u.mem_read(device,64 if is64 else 48));call('_Z27_rwOpenGLIm2DSetSubmitFuncsv')
            callbacks=list(struct.unpack('<' + ('Q'*8 if is64 else 'I'*12),u.mem_read(device,64 if is64 else 48)))
            row={'libGameSHA256':hashlib.sha256(data).hexdigest(),'devicePointers':[hex(p) for p in callbacks],'setSubmitReplacesSamePointers':before_submit==bytes(u.mem_read(device,64 if is64 else 48)),'callbacks':{}}
            for pointer in callbacks:
                if not pointer:continue
                name=next((s['name'] for s in e.symbols if s['address']==pointer),None)
                if name:continue
                from audit_shadows import disassemble
                row['callbacks'][hex(pointer)]=disassemble(e,{'address':pointer,'size':800})
            callback=struct.unpack('<Q' if is64 else '<I',u.mem_read(device+(0x38 if is64 else 0x20),8 if is64 else 4))[0]
            expected_rva=0x23e9c0 if is64 else 0x1ad771
            code_bytes=0xcc if is64 else 0x9c
            assert callback==expected_rva
            assert bytes(u.mem_read(callback&~1,code_bytes))==e.bytes(callback,code_bytes)
            row['drawGuardPin']={'callbackRVA':hex(callback),'codeBytes':code_bytes,'codeSHA256':hashlib.sha256(e.bytes(callback,code_bytes)).hexdigest(),'fullBodyMatchesRelocatedMemory':True,'RwGlobalsDrawCallbackOffset':0x50 if is64 else 0x30}
            vm.callback_range=(callback&~1,(callback&~1)+(0xcc if is64 else 0x98))
            vertices=bytes((i*37+11)&255 for i in range(840));source=0x2800000;u.mem_write(source,vertices)
            globals_pointer=device-(0x18 if is64 else 0x10)
            vm.pointer(e.by_name['RwEngineInstance']['address'],globals_pointer)
            call('_Z21RwIm2DRenderPrimitive15RwPrimitiveTypeP14RwOpenGLVertexi',[3,source,30])
            row['typedIm2DCall']={'primitive':3,'count':30,'vertexBytes':840,'returned':u.reg_read(regs[0]),'events':vm.events}
            assert row['typedIm2DCall']['returned']==1
            assert any(ev.get('bytes')==840 and ev.get('vertices')==30 and ev.get('stride')==28 for ev in vm.events)
            assert any(ev.get('name')=='_Z21emu_ArraysDrawCurrentj' and ev['mode']==4 for ev in vm.events)
            rq=[ev for ev in vm.events if ev['name']=='_Z16RQDrawNonIndexedP8RQShader10RQDrawModejj']
            assert len(rq)==1 and rq[0]['args'][1:]==[0,0,30],rq
            row['queueCopies']=vm.copies
            exact=[c for c in vm.copies if c['source']==hex(source) and c['bytes']==840]
            assert len(exact)==1,vm.copies
            dest=int(exact[0]['destination'],16);assert bytes(u.mem_read(dest,840))==vertices
            u.mem_write(source,b'\xa5'*840)
            assert bytes(u.mem_read(dest,840))==vertices
            row['sourcePoisonDoesNotAffectQueuePayload']=True
            # Separate clean queue: native typed RQ producer and actual handler
            # must deliver the triangle-list mode and all thirty vertices.
            vm2=VM(data,abi);vm2.setup();vm2.call('_Z16RQDrawNonIndexedP8RQShader10RQDrawModejj',[vm2.shader,rq[0]['args'][1],0,30])
            vm2.call('_ZN11RenderQueue7ProcessEv',[vm2.queue])
            draw=[ev for ev in vm2.events if ev['name']=='glDrawArrays']
            assert len(draw)==1 and draw[0]['args']==[4,0,30],draw
            row['nativeRQProducerConsumer']=vm2.events
            direct=VM(data,abi);direct.setup();direct.u.mem_write(direct.queue+direct.layout['mode'],b'\0');direct.u.mem_write(source,vertices)
            direct.call('_ZN14RQVertexBuffer3SetEPKvjPFvvE',[source,840,0])
            direct_copy=[c for c in direct.copies if c['source']==hex(source) and c['bytes']==840]
            assert len(direct_copy)==1,direct.copies
            direct_dest=int(direct_copy[0]['destination'],16)
            direct.u.mem_write(source,b'\xa5'*840)
            assert bytes(direct.u.mem_read(direct_dest,840))==vertices
            row['immediateVertexTransportEvents']=direct.events
            row['immediateQueueCopies']=direct.copies
            row['modeZeroSourcePoisonDoesNotAffectPayload']=True
            row['passed']=True
            report['ABIs'][abi]=row
    report.update(passed=True,cases=8,sourceSHA256=hashlib.sha256(pathlib.Path(__file__).read_bytes()).hexdigest(),
       scope='Exact pinned ARM32/64 Im2D callback, arrays submission, native vertex-buffer queue copy, mode-zero copy, and separate typed native RQ producer/consumer instructions. Shader/matrix/description/GL/OS boundaries are finite stubs. Source poisoning occurs only after the native submission returns.',
       limits=['Not a live Game frame or physical phone test.','No claim of new queue synchronization/lifecycle proof, GPU time or FPS.','Queue capacity rewind and existing internal Flush synchronization are inherited native behavior, not replaced by this change.','The full native shader state application is stubbed here; byte-exact GLSL and state behavior are separately tested on actual GLES fixtures.'])
    (OUT/'native-batch-probe.json').write_text(json.dumps(report,indent=2)+'\n','utf8')
    print(json.dumps({a:r['devicePointers'] for a,r in report['ABIs'].items()}))
if __name__=='__main__':main()
