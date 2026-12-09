"""Finite OFF producer model: refresh existing constants for owned unlit shader.

No installed native shim, source transform, GL driver or gameplay is involved.
The explicit test producer calls existing native setters after original Select.
"""
from pathlib import Path
import hashlib,importlib.util,json,math,struct,sys,zipfile
sys.dont_write_bytecode=True
OUT=Path(__file__).resolve().parent;W=OUT.parents[3]
spec=importlib.util.spec_from_file_location('unlit_role_native_model',OUT/'probe_roles.py');r=importlib.util.module_from_spec(spec);spec.loader.exec_module(r)
a=r.a;g=r.g;q=r.q;arm=r.arm
VECTOR=r.VECTOR;ALLOWED={0x2a,0x42a,0x42e}
def sha(b):return hashlib.sha256(b).hexdigest()
class VM(r.VM):
 def __init__(self,raw):
  super().__init__(raw);self.allVectorCalls=[];self.driverUniforms={}
 def hook(self,u,pc,size,user):
  if pc==self.symbol(VECTOR):
   constant=u.reg_read(arm.UC_ARM64_REG_X1);count=u.reg_read(arm.UC_ARM64_REG_X3);pointer=u.reg_read(arm.UC_ARM64_REG_X2);lr=u.reg_read(arm.UC_ARM64_REG_LR);assert 1<=count<=4
   self.allVectorCalls.append({'id':constant,'componentCount':count,'callerLR':hex(lr),'kind':'explicit-test-producer'if lr==q.b.END else'native-original','values':self.floats(pointer,count)})
  name=self.external.get(pc)
  if name=='glGetUniformLocation':
   pointer=u.reg_read(arm.UC_ARM64_REG_X1);text=bytes(u.mem_read(pointer,256)).split(b'\0')[0].decode('ascii');self.uniformQueries.append(text)
   mapping={'DirLightDiffuseColor':1,'DirLightDirection':2,'DirBackLightDirection':3,'DirLight2DiffuseColor':4,'DirLight2Direction':5,'DirLight3DiffuseColor':6,'DirLight3Direction':7,'MaterialEmissive':8,'MaterialAmbient':9,'MaterialDiffuse':10}
   self.ret(1000+mapping[text]if text in mapping else 0xffffffff);return
  super().hook(u,pc,size,user)
def set_vector(vm,index,value):
 assert 1<=len(value)<=4 and all(math.isfinite(v)for v in value)
 vm.u.mem_write(r.SCRATCH,struct.pack('<4f',*(list(value)+[0.]*(4-len(value)))))
 vm.call(VECTOR,q.SHADER,index,r.SCRATCH,len(value))
def prepare(vm,lights,sun,diffuse,mode=0x2a,first=False):
 vm.sourceEvents=[];vm.rwTags={};vm.emuTags={};vm.currentSource=None;vm.allVectorCalls=[];vm.vectorEvents=[]
 vm.setup(lights,0,sun,3)
 if first:vm.queue_setup()
 cached_lighting=bool(vm.word(vm.qword(0x84e0e8)))
 vm.p32(vm.symbol('curShaderStateFlags'),0x20|(2 if cached_lighting else 0))
 vm.u.mem_write(q.b.SUN+0x2c,struct.pack('<4f',.2,.1,.05,1.));g.seed(vm,0x2e);vm.u.mem_write(g.MATERIAL+0x20,struct.pack('<f',diffuse))
 vm.call(q.b.GEN,q.b.POINT,q.b.SCALAR,q.b.energy.ENTITY);vm.call(g.CB,g.ATOMIC);vm.call(g.MAT,g.MATERIAL,0x2e)
 vm.call('_Z15emu_ArraysResetv')
 for index,size,typ,normalized in((0,3,0x1406,0),(1,2,0x1406,0),(3,4,0x1401,1)):vm.call(a.ATTR,index,size,typ,normalized,0)
 vm.call(a.SETUP,vm.qword(0x84b998));assert vm.assignInputs[-1]['boolInput']==0
 vm.call(q.b.FLAGS,0);vm.call(a.EVAL);actual=vm.word(vm.symbol('curShaderStateFlags'));assert actual==0x2a,hex(actual)
 # Fog/Alpha variants control only the Shader::Select mode under study; full
 # native render-state/alpha/fog setter sequence is not reproduced by this model.
 vm.p32(vm.symbol('curShaderStateFlags'),mode);vm.p32(q.EMU+0xc,mode)
 for index in range(24):vm.p32(q.SHADER+8+28*index,0xffffffff)
 for index in range(11):vm.p32(q.SHADER+8+28*index,1000+index)
 return {'nativeBaseMode':hex(actual),'selectModeControlled':hex(mode),'materialDiffuse':vm.floats(vm.symbol('MaterialDiffuse'),4),'materialAmbient':vm.floats(vm.symbol('MaterialAmbient'),4),'materialEmissive':vm.floats(vm.symbol('MaterialEmissive'),4)}
def eligible(vm,mode):
 w=vm.floats(q.SHADER+0x10+28*8,4)[3];location=vm.word(q.SHADER+8+28*8)
 return mode in ALLOWED and location!=0xffffffff and r.decode(w)is not None
def explicit_producer(vm,mode):
 if not eligible(vm,mode):return {'accepted':False,'reason':'No owned-cache marker/allowed mode; original-only.'}
 selected,dynamic,valid=r.selected_roles(vm);values={};slots=[]
 for row in selected:
  light=vm.emu(row['emuSlot']);assert all(math.isfinite(v)for v in light['diffuse']+light['position'])
  slots.append({'metadata':row,'diffuse':light['diffuse'][:3],'direction':light['position'][:3]})
 for n,(color_id,direction_id)in enumerate(((1,2),(4,5),(6,7))):
  color=slots[n]['diffuse']if n<len(slots)else[0.,0.,0.];direction=slots[n]['direction']if n<len(slots)else[0.,0.,0.]
  values[color_id]=color;values[direction_id]=direction
 values[3]=[-.2*v for v in values[2]]
 values[8]=vm.floats(vm.symbol('MaterialEmissive'),4);values[8][3]=r.encode(dynamic,valid)
 values[10]=vm.floats(vm.symbol('MaterialDiffuse'),4)
 for index,value in sorted(values.items()):set_vector(vm,index,value)
 return {'accepted':True,'dynamicMask':dynamic,'validMask':valid,'selected':slots,'expectedConstants':{str(k):v for k,v in values.items()},'encodedW':values[8][3]}
def queue(vm):
 start=vm.qword(q.QUEUE+0x418);vm.call(q.RQSELECT,q.SHADER);end=vm.qword(q.QUEUE+0x418);packet=bytes(vm.u.mem_read(start,end-start));assert 0<len(packet)<4096 and not vm.GL
 saved=[]
 for index in range(11):
  ptr=q.SHADER+0x10+28*index;saved.append((ptr,bytes(vm.u.mem_read(ptr,16))));vm.u.mem_write(ptr,struct.pack('<4f',90,91,92,93))
 for name in('MaterialAmbient','MaterialEmissive','MaterialDiffuse','EmulatorLights'):
  symbol=vm.e.by_name[name];ptr=symbol['address'];size=symbol['size'];saved.append((ptr,bytes(vm.u.mem_read(ptr,size))));vm.u.mem_write(ptr,bytes([0xa5])*size)
 vm.u.mem_write(r.SCRATCH,struct.pack('<4f',99,98,97,96));vm.rwTags={};vm.emuTags={};assert bytes(vm.u.mem_read(start,end-start))==packet
 vm.call(q.PROCESS,q.QUEUE)
 updates={str(e['args'][0]-1000):e['values']for e in vm.GL if e['API'].startswith('glUniform')and 1000<=e['args'][0]<1024}
 vm.driverUniforms.update(updates);uniforms={k:list(v)for k,v in vm.driverUniforms.items()}
 for ptr,data in saved:vm.u.mem_write(ptr,data)
 vm.GL=[]
 return {'queueBytes':len(packet),'queueSHA256':sha(packet),'uniforms':uniforms,'uniformIDsActuallyUpdated':sorted(updates),'cacheGlobalsScratchAndRoleMetadataPoisonedBeforeConsumer':True}
def frame(vm,label,lights,sun,diffuse,producer,mode=0x2a,first=False,marker=False):
 controls=prepare(vm,lights,sun,diffuse,mode,first)
 constructor_w=vm.floats(q.SHADER+0x10+28*8,4)[3]
 if marker:
  value=vm.floats(vm.symbol('MaterialEmissive'),4);value[3]=r.encode(0,0);set_vector(vm,8,value)
 vm.allVectorCalls=[];vm.call(q.SELECT,q.EMU,1);original_calls=list(vm.allVectorCalls)
 cached_directionals=[hex(vm.call('_Z14GetLightByType12EmuLightTypej',0,n))for n in range(3)]
 assert all(c['id']not in(1,2,3,4,5,6,7,8,10)for c in original_calls)
 before=eligible(vm,mode);injected=explicit_producer(vm,mode)if producer else{'accepted':False,'reason':'Producer intentionally absent negative/control.'}
 result=queue(vm)
 if injected['accepted']:
  for index,expected in injected['expectedConstants'].items():assert q.b.vector_near(result['uniforms'][index],expected),(label,index,result['uniforms'][index],expected)
  assert result['uniforms']['9'][3]==controls['materialAmbient'][3]>=0.,'Existing ambient alpha changed'
 result.update(name=label,controls=controls,cacheEmissiveWBeforeMarker=constructor_w,producerEligibleAfterOriginal=before,nativeCachedDirectionalGetterPointers=cached_directionals,nativeOriginalVectorCalls=original_calls,testProducer=injected,allVectorCalls=list(vm.allVectorCalls),passed=True)
 return result
def main():
 with zipfile.ZipFile(W/'outputs/RUSSIA-RP-2.4.3.apk')as z:raw=z.read('lib/arm64-v8a/libGame.so')
 assert sha(raw)==g.PIN
 vm=VM(raw);vm.setup([],0,False,3);vm.queue_setup();initializer=next(n for n in vm.e.by_name if'InitializeAfterCompile'in n);vm.call(initializer,q.SHADER)
 registered={i:vm.word(q.SHADER+8+28*i)for i in range(1,11)};assert registered[8]==1008 and registered[10]==1010
 default_w=vm.floats(q.SHADER+0x10+28*8,4)[3];assert default_w==1.;del vm
 point_a=q.b.energy.light(rgb=(.8,.4,.2));point_a['position']=[0.,0.,-10.]
 point_b=q.b.energy.light(rgb=(.2,.8,.4));point_b['position']=[5.,0.,0.]
 rows=[];vm=VM(raw)
 rows.append(frame(vm,'unowned-cold-original-only',[point_a],False,.25,True,first=True));assert rows[-1]['testProducer']['accepted']is False
 rows.append(frame(vm,'owned-marker-only-no-producer',[point_a],False,.25,False,marker=True));assert r.decode(rows[-1]['uniforms']['8'][3])==(0,0)
 rows.append(frame(vm,'owned-A-fresh-producer',[point_a],False,.25,True));assert rows[-1]['testProducer']['dynamicMask']==1
 rows.append(frame(vm,'owned-B-without-refresh-is-stale',[point_b],False,.75,False))
 assert rows[-1]['uniforms']['1']==rows[-2]['uniforms']['1']and rows[-1]['uniforms']['10']==rows[-2]['uniforms']['10']
 assert rows[-1]['controls']['materialDiffuse']!=rows[-1]['uniforms']['10']
 rows[-1]['staleDirectionsAndDiffuseWithoutExplicitProducer']=True
 rows.append(frame(vm,'owned-B-refreshed',[point_b],False,.75,True));assert rows[-1]['uniforms']['1']!=rows[-2]['uniforms']['1']and rows[-1]['uniforms']['10']!=rows[-2]['uniforms']['10']
 rows.append(frame(vm,'sun-plus-selected-point-dynamic-mask',[point_b],True,.5,True));assert rows[-1]['testProducer']['dynamicMask']==2 and rows[-1]['testProducer']['validMask']==3
 weak=q.b.energy.light(rgb=(.1,.1,.1));strong=q.b.energy.light(rgb=(.8,.4,.2));beam=q.b.energy.light(rgb=(.9,.6,.3),kind=1,owner=q.b.energy.ENTITY)
 rows.append(frame(vm,'sun-plus-native-weakest-slot-replacement',[weak,strong,beam],True,.5,True));selection=rows[-1]['testProducer'];assert selection['dynamicMask']==6 and selection['validMask']==7
 assert [x['metadata']['source']['index']for x in selection['selected'][1:]]==[2,1]
 assert selection['selected'][1]['metadata']['source']['kind']==1
 same_a=q.b.energy.light(rgb=(.8,.4,.2));same_a['position']=[0.,0.,-10.]
 same_b=q.b.energy.light(rgb=(.8,.4,.2),kind=1,owner=q.b.energy.ENTITY);same_b['position']=[0.,0.,-20.];same_b['radius']=40.
 rows.append(frame(vm,'identical-packed-colors-directions-distinct-source-metadata',[same_a,same_b],False,.5,True));selection=rows[-1]['testProducer'];assert selection['dynamicMask']==selection['validMask']==3
 assert selection['selected'][0]['diffuse']==selection['selected'][1]['diffuse']and selection['selected'][0]['direction']==selection['selected'][1]['direction']
 assert selection['selected'][0]['metadata']['source']['range']!=selection['selected'][1]['metadata']['source']['range']
 assert selection['selected'][0]['metadata']['source']['kind']!=selection['selected'][1]['metadata']['source']['kind']
 for mode in(0x42a,0x42e):rows.append(frame(vm,'controlled-mode-'+hex(mode),[point_b],True,.5,True,mode=mode))
 del vm
 report={'schema':'rrp-unlit-existing-constant-refresh-research-v1','status':'passed-finite-producer-model-OFF','GameSHA256':g.PIN,'MaterialEmissiveFixedID':8,'MaterialDiffuseFixedID':10,'registeredExistingNativeLocations':registered,'nativeConstructorDefaultEmissiveW':default_w,'cases':rows,'caseCount':len(rows),'allExistingNativeIDs':True,'newUniformIDs':0,'newQueueOpcodes':0,'actualGLDriver':False,'actualGame':False,'installedRuntimeHooks':0,'runtimeEnabled':False,'VMMapBytes':0x4000000,'sources':[g.bind(Path(__file__)),g.bind(OUT/'probe_roles.py'),g.bind(OUT.parent/'world-lighting-feasibility/probe_array_gate.py'),g.bind(g.LATE/'probe_uniform_queue.py'),g.bind(g.LATE/'probe_handoff.py')],'limits':['Synthetic current-program locations simulate an owned linked extension; actual GLSL/compiler/driver activation, the candidateInit TLS marker writer and compiled/native callback shim are NOT implemented or qualified.','Only sequential ARM64 identity-object/root-world. Fog/alpha mode bits are controlled for Select; full native render-state transitions and live threaded object scheduling are not proved.','Original unlit Select has no freshDir/Emissive/Diffuse upload. The explicit test producer is a NEW step using native setter API, not proof this behavior already exists or is installed.','Role source snapshots show finite Generate→acceptedRWlight→EmuSlot correlation; original position/range is recorded before collapse but not sent to shaders by this bitfield.','Any live feature must still prove candidate-only marker ownership, native constructor/destructor/writer closure, correct per-object producer ordering, light coordinate space and module/thread lifetime. Unknown state must preserve original-only behavior.']}
 target=OUT/'unlit-refresh-proof.json';target.write_text(json.dumps(report,indent=2)+'\n','utf8');print(json.dumps({'status':report['status'],'cases':len(rows),'sha256':sha(target.read_bytes())}))
if __name__=='__main__':main()
