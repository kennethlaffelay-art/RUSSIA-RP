"""Native array metadata -> AssignShader boolean -> light/colour flag gates.

AssignShader itself is a named stop boundary; only its incoming typed bool is
recorded. Its exact lighting reevaluation/evaluate callees execute separately.
No shader compiler, program assignment, geometry buffers or GL driver executes.
"""
from pathlib import Path
import hashlib,importlib.util,itertools,json,sys,zipfile
sys.dont_write_bytecode=True
OUT=Path(__file__).resolve().parent;W=OUT.parents[3]
s=importlib.util.spec_from_file_location('world_geometry_callback',OUT/'probe_geometry.py');g=importlib.util.module_from_spec(s);s.loader.exec_module(g)
q=g.q
ASSIGN='_ZN9EmuShader12AssignShaderEb'
SETUP='_ZN10ArrayState14SetupDrawStateEv'
EVAL='_ZN9EmuShader19EvaluateRenderFlagsEv'
ATTR='_Z22emu_ArraysVertexAttribjijhi'
class VM(q.VM):
 def __init__(self,raw):
  super().__init__(raw);self.assignInputs=[]
 def hook(self,u,pc,size,user):
  if pc==self.symbol(ASSIGN):
   self.assignInputs.append({'boolInput':u.reg_read(q.arm.UC_ARM64_REG_X0),'nativeCallerLR':hex(u.reg_read(q.arm.UC_ARM64_REG_LR))});self.ret();return
  super().hook(u,pc,size,user)
def sha(b):return hashlib.sha256(b).hexdigest()
def run_case(raw,light,normals,prelit,source):
 vm=VM(raw);lights=[q.b.energy.light(rgb=(.8,.4,.2))]if source in('point','sun-point')else[]
 sun=source in('sun','sun-point');vm.setup(lights,0,sun,3);vm.queue_setup()
 flags=6|(32 if light else 0)|(16 if normals else 0)|(8 if prelit else 0);g.seed(vm,flags)
 vm.p32(vm.symbol('curShaderStateFlags'),0x60)
 vm.call(q.b.GEN,q.b.POINT,q.b.SCALAR,q.b.energy.ENTITY);vm.call(g.CB,g.ATOMIC);vm.call(g.MAT,g.MATERIAL,flags)
 vm.call('_Z15emu_ArraysResetv')
 vm.call(ATTR,0,3,0x1406,0,0);vm.call(ATTR,1,2,0x1406,0,0)
 if normals:vm.call(ATTR,2,3,0x1406,0,0)
 if prelit:vm.call(ATTR,3,4,0x1401,1,0)
 state=vm.qword(0x84b998);assert 0<state<0x3000000
 vm.call(SETUP,state);assert len(vm.assignInputs)==1
 normal_arg=vm.assignInputs[0]['boolInput'];assert normal_arg==int(normals)
 vm.call(q.b.FLAGS,normal_arg);before_eval=vm.word(vm.symbol('curShaderStateFlags'))
 vm.call(EVAL);shader_flags=vm.word(vm.symbol('curShaderStateFlags'))
 vm.p32(q.EMU+0xc,shader_flags)
 for index in range(24):vm.p32(q.SHADER+8+28*index,1000+index)
 start,end,packet=vm.snapshot(True);assert not vm.GL;vm.call(q.PROCESS,q.QUEUE)
 updates={str(event['args'][0]-1000):event['values']for event in vm.GL if event['API'].startswith('glUniform')and 1000<=event['args'][0]<1024}
 expected_count=(int(sun)+int(bool(lights)))if light and normals else 0
 expected_mask=0x2000 if expected_count==1 else 0x6000 if expected_count==2 else 0
 assert shader_flags&0xe000==expected_mask,(flags,source,hex(shader_flags),hex(expected_mask))
 # Native shader baked-colour term bit8 only when LIGHTING is active and
 # GL_COLOR_MATERIAL (selected by material PRELIT) is enabled.
 expected_baked=bool(light and (sun or lights) and prelit)
 assert bool(shader_flags&8)==expected_baked,(flags,source,hex(shader_flags),'baked expected',expected_baked)
 row={'geometryFlags':hex(flags),'light':light,'normals':normals,'prelit':prelit,'source':source,'arrayStateAddress':hex(state),'assignShaderBoundary':vm.assignInputs[0],'beforeEvaluateFlags':hex(before_eval),'nativeShaderFlags':hex(shader_flags),'directionalMask':hex(shader_flags&0xe000),'shaderBakedRGBBit8':bool(shader_flags&8),'shaderBit0x10':bool(shader_flags&16),'uniformUpdates':updates,'queuePacketBytes':end-start,'queuePacketSHA256':sha(packet),'passed':True}
 del vm;return row
def main():
 with zipfile.ZipFile(W/'outputs/RUSSIA-RP-2.4.3.apk')as z:raw=z.read('lib/arm64-v8a/libGame.so')
 assert sha(raw)==g.PIN
 rows=[]
 for light,normals,prelit,source in itertools.product((False,True),(False,True),(False,True),('none','sun','point','sun-point')):
  rows.append(run_case(raw,light,normals,prelit,source));print(rows[-1]['geometryFlags'],source,rows[-1]['nativeShaderFlags'],flush=True)
 result={'schema':'rrp-world-native-array-lighting-gate-v1','status':'passed','GameSHA256':g.PIN,'caseCount':len(rows),'cases':rows,'VMMapBytes':0x4000000,'sources':[g.bind(Path(__file__)),g.bind(OUT/'probe_geometry.py'),g.bind(g.LATE/'probe_uniform_queue.py'),g.bind(g.LATE/'probe_handoff.py')],'scope':'Actual native AtomicLightingCB/material/array metadata setup, typed AssignShader incoming bool capture, actual native lighting/render flag evaluators, ES2 uniform queue snapshot and recorded native consumer arguments.','actualGame':False,'actualGLDriver':False,'hooksInstalled':0,'explicitAdditionalStub':'EmuShader::AssignShader entry records its bool and returns. Its light/render flag evaluators are called independently according to the observed actual body. No compile/cache/program assignment executes.','limits':['Synthetic identity-root RW world and empty atomic sector list; all inherited late bounded OS/RW/allocator/GL recording stubs remain.','Array attribute slots0/1/2/3 are configured explicitly through actual native emu_ArraysVertexAttrib. This does not execute a real DFF loader, normal generation, instancing, buffer upload or validate asset geometry→attribute mapping for every custom pipeline.','Calling ReevaluateLightingFlags on each case conservatively forces an update; native AssignShader may reuse cached flags when no dirty bit. No concurrent cache or draw lifetime claim.','This closes the native typed normal-attribute bool gate and illustrates baked-colour bit8. It does not qualify enabling LIGHT or changing real assets, and does not prove a separate dynamic-only delta without sun/ambient double count.']}
 target=OUT/'array-gate-proof.json';target.write_text(json.dumps(result,indent=2)+'\n','utf8');print(json.dumps({'status':'passed','cases':len(rows),'sha256':sha(target.read_bytes())}))
if __name__=='__main__':main()
