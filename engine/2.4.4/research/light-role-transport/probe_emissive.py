"""Research-only role snapshot through existing native vector constant storage.

Original native Game runs in a finite64MiB VM. Observer/register reads and one
explicit test-only vector-input substitution are VM hooks, never runtime hooks.
No renderer, source shader, APK, asset, liveGame or physical GL is changed.
"""
from pathlib import Path
import hashlib,importlib.util,json,struct,sys,zipfile
sys.dont_write_bytecode=True
OUT=Path(__file__).resolve().parent;W=OUT.parents[3]
p=OUT.parent/'world-lighting-feasibility/probe_array_gate.py';spec=importlib.util.spec_from_file_location('role_transport_array_vm',p);a=importlib.util.module_from_spec(spec);spec.loader.exec_module(a)
g=a.g;q=a.q;arm=q.arm
ADD='_Z26AddAnExtraDirectionalLightP7RpWorldffffff'
COLOR='_Z15RpLightSetColorP7RpLightPK10RwRGBAReal'
GL_LIGHT='_Z13emu_glLightfvjjPKf'
VECTOR='_ZN9ES2Shader17SetVectorConstantE24RQShaderVectorConstantIDPKfi'
INIT='_ZN9ES2Shader22InitializeAfterCompileEv'
SCRATCH=0x3360000
def sha(b):return hashlib.sha256(b).hexdigest()
def encode(dynamic,valid):
 assert 0<=dynamic<8 and 0<=valid<8 and dynamic&~valid==0
 return -(1+dynamic+8*valid)/128.
def decode(value):
 if not(-.5<=value<=-1/128):return None
 code=round(-value*128)-1;dynamic=code&7;valid=(code>>3)&7
 return(dynamic,valid)if dynamic&~valid==0 else None
class VM(a.VM):
 def __init__(self,raw):
  super().__init__(raw);self.sourceEvents=[];self.rwTags={};self.emuTags={};self.currentSource=None;self.roleCode=None;self.vectorEvents=[];self.uniformQueries=[]
 def hook(self,u,pc,size,user):
  lr=u.reg_read(arm.UC_ARM64_REG_LR)
  if pc==0x6d5ecc:self.currentSource=None
  if pc==self.symbol(ADD):
   assert lr==0x6d5ecc
   index=u.reg_read(arm.UC_ARM64_REG_X26);array=u.reg_read(arm.UC_ARM64_REG_X24)
   assert array==self.symbol('_ZN12CPointLights7aLightsE')and 0<=index<self.word(self.symbol('_ZN12CPointLights9NumLightsE'))<=32
   source=array+56*index;raw=bytes(u.mem_read(source,56));values=struct.unpack_from('<10f',raw)
   self.currentSource={'index':index,'sourceAddress':hex(source),'kind':raw[48],'position':list(values[:3]),'direction':list(values[3:6]),'range':values[6],'sourceRGB':list(values[7:10]),'nativeCallerLR':hex(lr),'sourceRecordSHA256':sha(raw)}
   self.sourceEvents.append(dict(self.currentSource))
  if pc==self.symbol(COLOR)and lr==0x6f6288:
   assert self.currentSource is not None
   target=u.reg_read(arm.UC_ARM64_REG_X0);assert target in q.b.LIGHTS
   self.rwTags[target]=dict(self.currentSource)
  if pc==self.symbol(GL_LIGHT)and 0x2cc8d8<=lr<0x2ccc48 and u.reg_read(arm.UC_ARM64_REG_X1)==0x1203:
   # x28 derives natively from the current directional RW link at2cc9e0.
   light=u.reg_read(arm.UC_ARM64_REG_X28);slot=u.reg_read(arm.UC_ARM64_REG_X0)-0x4000;assert 0<=slot<8
   primary=bool(bytes(u.mem_read(light+0x62,1))[0]);tag=self.rwTags.get(light)
   self.emuTags[slot]={'rwLight':hex(light),'primaryFlag':primary,'role':'global-primary'if primary else'produced-dynamic'if tag is not None else'unknown','source':tag,'nativeCallerLR':hex(lr)}
  if pc==self.symbol(VECTOR):
   constant=u.reg_read(arm.UC_ARM64_REG_X1);pointer=u.reg_read(arm.UC_ARM64_REG_X2);count=u.reg_read(arm.UC_ARM64_REG_X3)
   if constant==8:
    self.vectorEvents.append({'constantID':constant,'componentCount':count,'nativeCallerLR':hex(lr),'input':self.floats(pointer,4),'injectedRoleCode':self.roleCode})
    if self.roleCode is not None:
     assert count==4
     value=self.floats(pointer,4);value[3]=self.roleCode;u.mem_write(SCRATCH,struct.pack('<4f',*value));u.reg_write(arm.UC_ARM64_REG_X2,SCRATCH)
  external=self.external.get(pc)
  if external=='glGetUniformLocation':
   pointer=u.reg_read(arm.UC_ARM64_REG_X1);name=bytes(u.mem_read(pointer,256)).split(b'\0')[0].decode('ascii');self.uniformQueries.append(name);self.ret(1008 if name=='MaterialEmissive'else 0xffffffff);return
  if external=='glGetAttribLocation':self.ret(0xffffffff);return
  super().hook(u,pc,size,user)
def setup(vm,sources,sun,normals=True):
 vm.setup(sources,0,sun,3);vm.queue_setup();vm.u.mem_write(q.b.SUN+0x2c,struct.pack('<4f',.2,.1,.05,1.))
 flags=0x3e if normals else 0x2e;g.seed(vm,flags);vm.p32(vm.symbol('curShaderStateFlags'),0x60)
 vm.call(q.b.GEN,q.b.POINT,q.b.SCALAR,q.b.energy.ENTITY);vm.call(g.CB,g.ATOMIC);vm.call(g.MAT,g.MATERIAL,flags)
 vm.call('_Z15emu_ArraysResetv')
 for index,size,typ,normalized in((0,3,0x1406,0),(1,2,0x1406,0),(3,4,0x1401,1)):vm.call(a.ATTR,index,size,typ,normalized,0)
 if normals:vm.call(a.ATTR,2,3,0x1406,0,0)
 vm.call(a.SETUP,vm.qword(0x84b998));vm.call(q.b.FLAGS,int(normals));vm.call(a.EVAL)
 flags=vm.word(vm.symbol('curShaderStateFlags'));vm.p32(q.EMU+0xc,flags)
 for index in range(24):vm.p32(q.SHADER+8+28*index,0xffffffff)
 for index in range(1,8):vm.p32(q.SHADER+8+28*index,1000+index)
 vm.p32(q.SHADER+8+28*8,1008)
 return flags
def snapshot(vm,code=None):
 vm.roleCode=code;vm.GL=[];start,end,packet=vm.snapshot(True)
 vm.u.mem_write(SCRATCH,struct.pack('<4f',99,98,97,96));vm.roleCode=None;vm.rwTags={};vm.emuTags={}
 assert bytes(vm.u.mem_read(start,end-start))==packet
 vm.call(q.PROCESS,q.QUEUE)
 uniforms={str(e['args'][0]-1000):e['values']for e in vm.GL if e['API'].startswith('glUniform')and 1000<e['args'][0]<1024}
 return {'packetBytes':len(packet),'packetSHA256':sha(packet),'uniforms':uniforms,'sourceScratchAndMetadataPoisonedBeforeConsumer':True,'nativeVectorEvents':list(vm.vectorEvents)},packet
def selected_roles(vm):
 selected=[];dynamic=valid=0
 for slot in range(8):
  light=vm.emu(slot)
  if not light['enabled']or light['position'][3]!=0.:continue
  row={'emuSlot':slot,**vm.emuTags.get(slot,{'role':'unknown'})};selected.append(row);bit=1<<(len(selected)-1)
  if row['role']!='unknown':valid|=bit
  if row['role']=='produced-dynamic':dynamic|=bit
  if len(selected)==3:break
 return selected,dynamic,valid
def main():
 with zipfile.ZipFile(W/'outputs/RUSSIA-RP-2.4.3.apk')as z:raw=z.read('lib/arm64-v8a/libGame.so')
 assert sha(raw)==g.PIN
 vm=VM(raw);vm.setup([],0,False,3);vm.queue_setup()
 if INIT not in vm.e.by_name:
  names=[n for n in vm.e.by_name if'InitializeAfterCompile'in n];assert len(names)==1;initializer=names[0]
 else:initializer=INIT
 vm.call(initializer,q.SHADER);material_slots=[i for i in range(24)if vm.word(q.SHADER+8+28*i)==1008];assert material_slots==[8]
 metadata={'initializer':initializer,'nativeUniformQueries':vm.uniformQueries,'MaterialEmissiveFixedConstantIDs':material_slots,'newUniformIDsAdded':0};del vm
 rows=[];plain=[];tagged=[]
 for global_primary in(True,False):
  point=q.b.energy.light(rgb=(.8,.4,.2));point['position']=[0.,0.,-10.]
  inputs=[]if global_primary else[point]
  for inject in(False,True):
   vm=VM(raw);flags=setup(vm,inputs,global_primary);roles,dynamic,valid=selected_roles(vm);source_events=list(vm.sourceEvents);code=encode(dynamic,valid)if inject else None
   result,packet=snapshot(vm,code);result.update(source='global-primary'if global_primary else'produced-point',roles=roles,dynamicMask=dynamic,validMask=valid,encodedRole=code,shaderFlags=hex(flags),sourceEvents=source_events,observerInjectionEnabled=inject)
   assert flags==0x206a
   if inject:assert result['uniforms']['8'][3]==code and decode(code)==(dynamic,valid)
   rows.append(result);(tagged if inject else plain).append(packet);del vm
 assert plain[0]==plain[1]and tagged[0]!=tagged[1]
 assert rows[0]['roles'][0]['emuSlot']==0 and rows[2]['roles'][0]['emuSlot']==1
 # All representable bitfield states are exact under minimum8-bit fixed-step
 # quantization and IEEE binary16; no host GPU precision claim is made.
 encoded=[]
 for valid in range(8):
  for dynamic in range(8):
   if dynamic&~valid:continue
   value=encode(dynamic,valid);fixed=round(value*256)/256;half=struct.unpack('<e',struct.pack('<e',value))[0];assert decode(value)==decode(fixed)==decode(half)==(dynamic,valid);encoded.append([dynamic,valid,value])
 report={'schema':'rrp-native-light-role-carrier-research-v1','status':'passed-finite-research-OFF','GameSHA256':g.PIN,'metadata':metadata,'cases':rows,'plainSourceAmbiguityReproduced':True,'taggedPacketsDifferent':True,'encodedStates':encoded,'encodedStateCount':len(encoded),'VMMapBytes':0x4000000,'runtimeHooksInstalled':0,'actualGame':False,'actualGLDriver':False,'runtimeEnabled':False,'sourceBinding':[g.bind(Path(__file__)),g.bind(p),g.bind(OUT.parent/'world-lighting-feasibility/probe_geometry.py'),g.bind(g.LATE/'probe_uniform_queue.py'),g.bind(g.LATE/'probe_handoff.py')],'limits':['Only controlled ARM64 synthetic RW identity-worlds and named late OS/RW/GL stubs; observer register reads are not a compiled installed ABI shim.','A test-only SetVectorConstant ID8 input pointer is substituted by copiedRGBA with encodedW; original native setter/cache/queue/consumer still execute and prove value-copy.','Original geometry contains normals in the two ambiguity/carrier cases. No shader/GLconsumer decodes the role yet; unknown original shader writers/users and real per-object ordering/lifetimes remain unqualified.','Slot0 means the observed native global-primary flag, not a universal proof of physical sunlight. Produced metadata comes from exactCPointLights record→acceptedRWdestination→EmuSlot correlation in finite cases.','Original point position/range exists in the source snapshot but is NOT carried by this singleW role field. True per-fragment positional law still needs additional scoped data.']}
 target=OUT/'emissive-role-carrier-proof.json';target.write_text(json.dumps(report,indent=2)+'\n','utf8');print(json.dumps({'status':report['status'],'cases':len(rows),'fixedConstantIDs':material_slots,'encodedStates':len(encoded),'sha256':sha(target.read_bytes())}))
if __name__=='__main__':main()
