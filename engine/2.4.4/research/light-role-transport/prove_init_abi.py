"""Actual packaged constructor/Build/link/Initialize call-frame research.

No installed shim, real compiler/GL, ABI guess, runtime or APK modification.
Uses the frozen activation VM but continues successful/failed link paths.
"""
from pathlib import Path
import hashlib,importlib.util,json,struct,sys,zipfile
sys.dont_write_bytecode=True
OUT=Path(__file__).resolve().parent;W=OUT.parents[3]
p=OUT.parent/'material-activation-audit/probe_activation.py';spec=importlib.util.spec_from_file_location('role_init_activation_vm',p);m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m)
def sha(b):return hashlib.sha256(b).hexdigest()
class VM(m.VM):
 def __init__(self,raw,abi,tier,link_success=True,accepted=False):
  super().__init__(raw,abi,tier);self.link_success=link_success;self.accepted=accepted;self.initEvents=[];self.uniformQueries=[];self.constructor=None;self.constructed=False;self.finished=False
  self.init=next(n for n in self.e.by_name if'InitializeAfterCompile'in n)
 def hook(self,u,pc,size,user):
  lr=u.reg_read(self.LR);name=self.external.get(pc)
  if pc==(self.e.by_name[self.init]['address']&~1):
   self.initEvents.append({'phase':'entry','this':hex(self.arg(0)),'nativeCallerLR':hex(lr),'linkAcceptedByTestModel':self.accepted,'linkSuccessByGLStub':self.link_success})
  if name=='glLinkProgram':
   body=self.e.by_name[m.BUILD];begin=body['address']&~1;end=begin+body['size'];caller=lr&~1 if self.bits==32 else lr;assert begin<=caller<end
   self.events.append({'API':name,'LR':hex(lr),'maskedCaller':hex(caller),'guardBegin':hex(begin),'guardEnd':hex(end),'passesCurrentBridgeCallerGuard':True,'program':self.arg(0),'GLStubOnly':True});self.linked=True;self.ret();return
  if name=='glGetProgramiv':
   parameter=self.arg(1);assert parameter in(0x8b82,0x8b84)
   self.word(self.arg(2),int(self.link_success)if parameter==0x8b82 else 0);self.ret();return
  if name=='glGetUniformLocation':
   text=self.string(self.arg(1),256).decode('ascii');self.uniformQueries.append({'name':text,'program':self.arg(0),'callerLR':hex(lr)})
   self.ret(1008 if text=='MaterialEmissive'and self.accepted else 0xffffffff);return
  if name=='glGetAttribLocation':self.ret(0xffffffff);return
  if name in('glDeleteShader','glDeleteProgram','glDetachShader'):
   self.events.append({'API':name,'LR':hex(lr)});self.ret();return
  if name in('glUseProgram','glUniform1i'):
   self.events.append({'API':name,'LR':hex(lr),'firstArgument':self.arg(0),'stub':'No GL driver'});self.ret();return
  if name=='glGetProgramInfoLog':
   if self.arg(2):self.word(self.arg(2),0)
   if self.arg(3):u.mem_write(self.arg(3),b'\0')
   self.ret();return
  if name in('__android_log_print','__android_log_vprint'):
   self.events.append({'API':name,'LR':hex(lr),'stub':'No external logging'});self.ret();return
  if name=='strcpy':
   target=self.arg(0);source=self.string(self.arg(1));assert len(source)<131072;u.mem_write(target,source+b'\0');self.ret(target);return
  if name=='strncat':
   target=self.arg(0);count=self.arg(2);assert count<=131072;before=self.string(target);source=self.string(self.arg(1))[:count];assert len(before)+len(source)<131072;u.mem_write(target,before+source+b'\0');self.ret(target);return
  super().hook(u,pc,size,user)
 def call_constructor(self):
  u=self.u;u.mem_write(m.SHADER,bytes([0xcc])*0x800)
  u.reg_write(m.a64.UC_ARM64_REG_SP if self.bits==64 else m.a32.UC_ARM_REG_SP,m.STACK)
  if self.bits==64:u.reg_write(m.a64.UC_ARM64_REG_TPIDR_EL0,m.TLS)
  else:
   u.reg_write(m.a32.UC_ARM_REG_C1_C0_2,0xf<<20);u.reg_write(m.a32.UC_ARM_REG_FPEXC,0x40000000);u.reg_write(m.a32.UC_ARM_REG_C13_C0_3,m.TLS)
  u.reg_write(self.reg(0),m.SHADER);u.reg_write(self.LR,m.END|int(self.bits==32))
  sym=self.e.by_name['_ZN9ES2ShaderC2Ev'];u.emu_start(sym['address'],m.END,count=100000)
  assert u.reg_read(self.PC)==m.END
  loc_offset=8 if self.bits==64 else 4;data_offset=loc_offset+8;w_offset=data_offset+12
  initial=struct.unpack('<4f',bytes(u.mem_read(m.SHADER+data_offset+28*8,16)));assert initial==(1.,1.,1.,1.)
  self.constructor={'symbol':sym,'rawReturnRegister':hex(u.reg_read(self.reg(0))),'thisArgument':hex(m.SHADER),'cacheBaseLocationOffset':loc_offset,'cacheValueOffset':data_offset,'slot8WOffset':w_offset+28*8,'slot8Default':list(initial),'vectorStride':28,'actualNativeConstructorExecuted':True};self.constructed=True
 def run_full(self,vs,fs):
  self.call_constructor();u=self.u;u.mem_write(m.FRAGMENT,fs+b'\0');u.mem_write(m.VERTEX,vs+b'\0')
  u.reg_write(m.a64.UC_ARM64_REG_SP if self.bits==64 else m.a32.UC_ARM_REG_SP,m.STACK)
  for index,value in enumerate((m.SHADER,m.FRAGMENT,m.VERTEX)):u.reg_write(self.reg(index),value)
  u.reg_write(self.LR,m.END|int(self.bits==32));u.emu_start(self.e.by_name[m.BUILD]['address'],m.END,count=2000000)
  assert u.reg_read(self.PC)==m.END and self.linked
  returned=u.reg_read(self.reg(0));assert returned==int(self.link_success)
  if self.link_success:assert len(self.initEvents)==1 and self.initEvents[0]['this']==hex(m.SHADER)
  else:assert not self.initEvents
  offset=self.constructor['cacheBaseLocationOffset'];locations=[struct.unpack('<i',bytes(u.mem_read(m.SHADER+offset+28*i,4)))[0]for i in range(24)]
  if self.link_success:assert locations[8]==(1008 if self.accepted else-1)
  # Native init alone does not seed an ownership mark; this is deliberately
  # still constructor-positive for both accepted/unknown program models.
  w=struct.unpack('<f',bytes(u.mem_read(m.SHADER+self.constructor['slot8WOffset'],4)))[0];assert w==1.
  return {'constructor':self.constructor,'linkSuccessByGLStub':self.link_success,'candidateAcceptedByTestModel':self.accepted,'nativeBuildReturnRegister':returned,'initEvents':self.initEvents,'uniformQueries':self.uniformQueries,'slot8LocationAfterNativeInit':locations[8],'slot8WAfterNativeInit':w,'newOwnershipMarkerActuallyWritten':False,'events':self.events,'passed':True}
def main():
 rows=[];profile=m.selected_profiles()[0];vs=profile[1].read_bytes();fs=profile[2].read_bytes()
 with zipfile.ZipFile(W/'outputs/RUSSIA-RP-2.4.3.apk')as z:
  for abi,pin in m.PINS.items():
   raw=z.read('lib/'+abi+'/libGame.so');assert sha(raw)==pin
   for success,accepted in((True,False),(True,True),(False,False)):
    vm=VM(raw,abi,3,success,accepted)
    try:row=vm.run_full(vs,fs)
    except Exception:
     print(abi,success,accepted,'FAIL',vm.tail,vm.events[-4:]);raise
    rows.append({'abi':abi,'GameSHA256':pin,**row});del vm
 report={'schema':'rrp-native-shader-init-abi-research-v1','status':'passed-finite-entry-and-caller-proof-OFF','cases':rows,'caseCount':len(rows),'VMMapBytes':0x4000000,'runtimeHooksInstalled':0,'actualGame':False,'actualGLDriver':False,'candidateTLSImplemented':False,'sources':[{'path':Path(__file__).relative_to(W).as_posix(),'sha256':sha(Path(__file__).read_bytes())},{'path':p.relative_to(W).as_posix(),'sha256':sha(p.read_bytes())}],'limits':['Native constructor/Build/source rewrite/Initialize execute; glLink/glGetProgramiv/glGetUniformLocation/attribute/log APIs remain named finite stubs, not a real accepted candidate/driver.','No new Init marker writer or TLS observer is installed. Actual C++ wrapper ownership/return forwarding, nested-build guard, attachment-restoration observation and thread synchronization still require separate qualification.','Constructor return is recorded raw, not generalized into an invented cross-ABI source-language return type. NativeBuild boolreturn is separately proved by success/failure paths.','Cache layout derives from exact native constructors and named-uniform location updates in these pinned binaries; it is not portable to another Game build.']}
 target=OUT/'init-abi-proof.json';target.write_text(json.dumps(report,indent=2)+'\n','utf8');print(json.dumps({'status':report['status'],'cases':len(rows),'sha256':sha(target.read_bytes())}))
if __name__=='__main__':main()
