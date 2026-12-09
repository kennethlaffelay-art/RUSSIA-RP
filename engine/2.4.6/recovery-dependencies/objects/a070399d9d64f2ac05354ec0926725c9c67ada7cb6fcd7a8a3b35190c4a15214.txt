"""Pinned native Build->rewriter->glShaderSource/glLinkProgram caller audit.

Each case uses a fresh sequential64MiB VM. Native Game code executes; GL/OS
boundaries record typed arguments. No driver, Android or production hook runs.
"""
from pathlib import Path
import hashlib,importlib.util,json,struct,sys,zipfile
sys.dont_write_bytecode=True
OUT=Path(__file__).resolve().parent;W=OUT.parents[3]
def module(name,p):
 s=importlib.util.spec_from_file_location(name,p);m=importlib.util.module_from_spec(s);s.loader.exec_module(m);return m
base=module('material_activation_loader',W/'work/engine-upgrade-20261208/lighting/headlights/verify_native_abi.py')
from unicorn import Uc,UC_ARCH_ARM64,UC_ARCH_ARM,UC_MODE_ARM,UC_MODE_THUMB,UC_HOOK_CODE
import unicorn.arm64_const as a64
import unicorn.arm_const as a32
BUILD='_ZN9ES2Shader5BuildEPKcS1_'
PINS={'arm64-v8a':'89b7cc2d546c76d974399ff2e3fc7912bd7b703532b8346bccc003f2b7135942','armeabi-v7a':'f0837bbbc850f984a78529e61f2f626adc20aa684b0a97dc8089db0efce91e17'}
MP_PINS={'arm64-v8a':'2577fe605b4acf8fbd2c6bb1b4530cd837e6463c16901b0024f780ae43cec2cd','armeabi-v7a':'ed51e23de22e45617350581201d31e88d3370b29fcb7a8e86a6df40a0e52c907'}
END=0x3f00000;STACK=0x3800000;TLS=0x3700000;FRAGMENT=0x1600000;VERTEX=0x1700000;SHADER=0x1800000
def sha(b):return hashlib.sha256(b).hexdigest()
def bind(p):return {'path':p.relative_to(W).as_posix(),'sha256':sha(p.read_bytes()),'bytes':p.stat().st_size}
class VM:
 def __init__(self,raw,abi,tier):
  self.bits=64 if abi=='arm64-v8a'else 32;self.u=Uc(UC_ARCH_ARM64,UC_MODE_ARM)if self.bits==64 else Uc(UC_ARCH_ARM,UC_MODE_THUMB)
  self.u.mem_map(0,0x4000000);self.e=base.load(self.u,raw,0);self.tier=tier;self.events=[];self.tail=[];self.external={};self.heap=0x2000000;self.allocated=0;self.shaderid=100;self.rewritten=None;self.linked=False
  self.regs=a64 if self.bits==64 else a32;self.PC=a64.UC_ARM64_REG_PC if self.bits==64 else a32.UC_ARM_REG_PC;self.LR=a64.UC_ARM64_REG_LR if self.bits==64 else a32.UC_ARM_REG_LR
  for index,sym in enumerate(self.e.symbols):
   if sym['name']and not sym['section']:self.external[0x3e00000+16*index]=sym['name']
  self.linkSlots=[]
  for section in self.e.sections:
   if section['type']not in(4,9):continue
   for off in range(section['offset'],section['offset']+section['size'],section['entsize']):
    slot,info=struct.unpack_from('<QQ'if self.bits==64 else'<II',raw,off);index=info>>(32 if self.bits==64 else 8);typ=info&((1<<(32 if self.bits==64 else 8))-1)
    if typ not in((1025,1026)if self.bits==64 else(21,22))or index>=len(self.e.symbols):continue
    sym=self.e.symbols[index]
    if not sym['section']:
     self.putptr(slot,0x3e00000+16*index)
     if sym['name']=='glLinkProgram':self.linkSlots.append({'slot':hex(slot),'relocationType':typ,'section':section['name'],'syntheticResolvedGLPointer':hex(0x3e00000+16*index)})
  assert len([r for r in self.linkSlots if r['section']=='.rela.plt'or r['section']=='.rel.plt'])==1
  build=self.e.by_name[BUILD];begin=build['address']&~1
  self.originalBody=self.e.bytes(begin,build['size'])
  assert bytes(self.u.mem_read(begin,build['size']))==self.originalBody
  self.staticContract=self.static_contract(raw)
  self.u.hook_add(UC_HOOK_CODE,self.hook)
 def static_contract(self,raw):
  bits=self.bits;phoff=struct.unpack_from('<Q'if bits==64 else'<I',raw,32 if bits==64 else 28)[0]
  phsize,phnum=struct.unpack_from('<HH',raw,54 if bits==64 else 42);loads=[];dynamic={}
  for index in range(phnum):
   fields=struct.unpack_from('<IIQQQQQQ'if bits==64 else'<IIIIIIII',raw,phoff+index*phsize)
   typ,off,va,fs,ms,flags=(fields[0],fields[2],fields[3],fields[5],fields[6],fields[1])if bits==64 else(fields[0],fields[1],fields[2],fields[4],fields[5],fields[6])
   if typ==1:loads.append({'begin':va,'end':va+ms,'fileOffset':off,'fileBytes':fs,'flags':flags})
   if typ==2:
    step=16 if bits==64 else 8
    for pos in range(off,off+fs,step):
     tag,value=struct.unpack_from('<QQ'if bits==64 else'<II',raw,pos)
     if not tag:break
     dynamic[tag]=value
  plt=next(s for s in self.e.sections if s['name']==('.rela.plt'if bits==64 else'.rel.plt'))
  assert dynamic[23]==plt['address']and dynamic[2]==plt['size']and dynamic[20]==(7 if bits==64 else 17)
  body=self.e.by_name[BUILD];begin=body['address']&~1;end=begin+body['size'];tramp=0x8114a0 if bits==64 else 0x65c994;rewrite=0x8114a8 if bits==64 else 0x65c99c
  assert any(r['begin']<=begin<end<=r['end']and r['flags']&5==5 for r in loads)
  assert any(r['begin']<=tramp<rewrite<r['end']and r['flags']&5==5 for r in loads)
  return {'buildRange':{'begin':hex(begin),'end':hex(end),'bytes':body['size'],'bodySHA256':sha(self.originalBody),'matchesRuntimeLoadedBodyBeforeExecution':True},'packagedSourceProcessor':{'entryBranchTarget':hex(rewrite),'originalTrampoline':hex(tramp),'executablePTLOAD':next({k:hex(v)if k in('begin','end','fileOffset')else v for k,v in r.items()}for r in loads if r['begin']<=tramp<rewrite<r['end'])},'dynamicPLT':{'DT_JMPREL':hex(dynamic[23]),'DT_PLTRELSZ':dynamic[2],'DT_PLTREL':dynamic[20],'sectionMatchesDynamic':True},'loaderResolutionIsSynthetic':True}
 def reg(self,n):return getattr(self.regs,('UC_ARM64_REG_X'if self.bits==64 else'UC_ARM_REG_R')+str(n))
 def arg(self,n):
  if n<(8 if self.bits==64 else 4):return self.u.reg_read(self.reg(n))
  sp=self.u.reg_read(a64.UC_ARM64_REG_SP if self.bits==64 else a32.UC_ARM_REG_SP);return self.ptr(sp+(n-4)*4)
 def ptr(self,p):return struct.unpack('<Q'if self.bits==64 else'<I',bytes(self.u.mem_read(p,self.bits//8)))[0]
 def putptr(self,p,v):self.u.mem_write(p,struct.pack('<Q'if self.bits==64 else'<I',v))
 def word(self,p,v):self.u.mem_write(p,struct.pack('<I',v))
 def ret(self,v=0):self.u.reg_write(self.reg(0),v&((1<<self.bits)-1));self.u.reg_write(self.PC,self.u.reg_read(self.LR))
 def string(self,p,limit=131072):
  assert 0<p<0x4000000-limit
  raw=bytes(self.u.mem_read(p,limit));end=raw.find(b'\0');assert 0<=end<limit;return raw[:end]
 def hook(self,u,pc,size,user):
  self.tail.append(hex(pc));self.tail=self.tail[-20:]
  quality=0x811490 if self.bits==64 else 0x65c980
  trampoline=0x8114a0 if self.bits==64 else 0x65c994
  if pc==quality:self.ret(self.tier);return
  if pc==trampoline:
   self.rewritten={kind:{'bytes':len(raw),'sha256':sha(raw)}for kind,raw in(('fragment',self.string(self.arg(1))),('vertex',self.string(self.arg(2))))}
  name=self.external.get(pc)
  if not name:return
  lr=self.u.reg_read(self.LR);args=[self.arg(n)for n in range(4)]
  if name=='malloc':
   n=args[0];assert 0<n<=131072;p=self.heap;self.heap+=(n+15)&~15;self.allocated+=n;assert self.heap<0x2a00000;u.mem_write(p,bytes(n));self.ret(p);return
  if name=='free':self.ret();return
  if name=='strlen':self.ret(len(self.string(args[0])));return
  if name in('memcpy','memmove','__memcpy_chk','__memmove_chk'):
   assert args[2]<=131072
   if name.endswith('_chk'):assert args[2]<=args[3]
   u.mem_write(args[0],bytes(u.mem_read(args[1],args[2])));self.ret(args[0]);return
  if name in('memset','__memset_chk'):
   assert args[2]<=131072
   if name.endswith('_chk'):assert args[2]<=args[3]
   u.mem_write(args[0],bytes([args[1]&255])*args[2]);self.ret(args[0]);return
  if name=='glCreateProgram':self.events.append({'API':name,'LR':hex(lr)});self.ret(1234);return
  if name=='glCreateShader':self.events.append({'API':name,'LR':hex(lr),'type':args[0]});self.shaderid+=1;self.ret(self.shaderid);return
  if name=='glShaderSource':
   assert args[1]==1;pointer=self.ptr(args[2]);cstring=self.string(pointer)
   explicit=struct.unpack('<i',bytes(u.mem_read(args[3],4)))[0]if args[3]else None
   if explicit is not None and explicit>=0:
    assert explicit<=131072;source=bytes(u.mem_read(pointer,explicit))
   else:source=cstring
   self.events.append({'API':name,'LR':hex(lr),'shader':args[0],'source':{'bytes':len(source),'sha256':sha(source)},'lengthPointerNull':args[3]==0,'explicitSignedLength':explicit,'effectiveLengthMode':'explicit'if explicit is not None and explicit>=0 else'NUL-terminated','CString':{'bytes':len(cstring),'sha256':sha(cstring)}});self.ret();return
  if name=='glGetShaderiv':
   assert args[1]==0x8b81;self.word(args[2],1);self.ret();return
  if name in('glCompileShader','glAttachShader','glBindAttribLocation'):
   self.events.append({'API':name,'LR':hex(lr)});self.ret();return
  if name=='glLinkProgram':
   body=self.e.by_name[BUILD];begin=body['address']&~1;end=begin+body['size'];caller=lr&~1 if self.bits==32 else lr
   self.events.append({'API':name,'LR':hex(lr),'maskedCaller':hex(caller),'guardBegin':hex(begin),'guardEnd':hex(end),'passesCurrentBridgeCallerGuard':begin<=caller<end,'program':args[0]});self.linked=True;u.emu_stop();return
  raise AssertionError(('Unmodeled external',name,hex(lr),self.tail))
 def run(self,vs,fs):
  self.u.mem_write(FRAGMENT,fs+b'\0');self.u.mem_write(VERTEX,vs+b'\0');self.u.mem_write(SHADER,bytes(0x500))
  self.u.reg_write(a64.UC_ARM64_REG_SP if self.bits==64 else a32.UC_ARM_REG_SP,STACK)
  if self.bits==64:self.u.reg_write(a64.UC_ARM64_REG_TPIDR_EL0,TLS)
  else:
   self.u.reg_write(a32.UC_ARM_REG_C1_C0_2,0xf<<20);self.u.reg_write(a32.UC_ARM_REG_FPEXC,0x40000000);self.u.reg_write(a32.UC_ARM_REG_C13_C0_3,TLS)
  for n,v in enumerate((SHADER,FRAGMENT,VERTEX)):self.u.reg_write(self.reg(n),v)
  self.u.reg_write(self.LR,END|int(self.bits==32))
  self.u.emu_start(self.e.by_name[BUILD]['address'],END,count=2000000)
  assert self.linked and self.rewritten,(self.tail,self.events)
  body=self.e.by_name[BUILD];assert bytes(self.u.mem_read(body['address']&~1,body['size']))==self.originalBody
  sources=[r['source']for r in self.events if r['API']=='glShaderSource'];assert len(sources)==2
  assert sorted(sources,key=lambda r:r['sha256'])==sorted(self.rewritten.values(),key=lambda r:r['sha256'])
  links=[r for r in self.events if r['API']=='glLinkProgram'];assert len(links)==1 and links[0]['passesCurrentBridgeCallerGuard']
  return {'qualityControlled':self.tier,'buildSymbol':self.e.by_name[BUILD],'staticContract':self.staticContract,'runtimeBuildBodyUnchangedAtLinkBoundary':True,'linkSlots':self.linkSlots,'rewrittenInputs':self.rewritten,'events':self.events,'allocatedBytes':self.allocated,'passed':True}
def selected_profiles():
 p=W/'work/engine-graphics-20261209/research/graphics-audit/matte-profile-manifest.json';j=json.loads(p.read_text());row=j['profiles'][0]
 stages=row['rawStages'];profiles=[('matte-raw',W/stages['vertex']['path'],W/stages['fragment']['path'])]
 h=W/'work/engine-graphics-20261209/research/headlight-feasibility'
 for name,index in(('reflective-multi-static',0),('reflective-multi-skinned',20)):
  profiles.append((name,h/'baseline'/f'{index:02d}-native.vertex.glsl',h/'baseline'/f'{index:02d}-native.fragment.glsl'))
 car=W/'work/engine-graphics-20261209/research/car-feasibility';cj=json.loads((car/'capture-proof.json').read_text());cr=next(r for r in cj['profiles']if r['flags']=='0x1002022'and r['quality']==0)
 for stage in('vertex','fragment'):assert sha((car/cr['stages'][stage]['file']).read_bytes())==cr['stages'][stage]['sha256']
 profiles.append(('native-car-Out_Refl-clear-bit6-0x1002022',car/cr['stages']['vertex']['file'],car/cr['stages']['fragment']['file']))
 return profiles
def main():
 report={'schema':'rrp-native-material-activation-audit-v1','status':'pending','cases':[],'VMMapBytes':0x4000000,'actualGame':False,'actualGLDriver':False,'installedHooks':0}
 try:
  with zipfile.ZipFile(W/'outputs/RUSSIA-RP-2.4.3.apk')as z:
   for abi,pin in PINS.items():
    raw=z.read('lib/'+abi+'/libGame.so');assert sha(raw)==pin;assert sha(z.read('lib/'+abi+'/libmultiplayer.so'))==MP_PINS[abi]
    for label,vs,fs in selected_profiles():
     for tier in range(4):
      vm=VM(raw,abi,tier);row=vm.run(vs.read_bytes(),fs.read_bytes());row.update(abi=abi,profile=label,GameSHA256=pin,multiplayerSHA256=MP_PINS[abi],inputStages={'vertex':bind(vs),'fragment':bind(fs)});report['cases'].append(row);del vm
      print(abi,label,tier,'PASS',flush=True)
  report.update(status='passed',caseCount=len(report['cases']),sourceBinding=[bind(Path(__file__)),bind(W/'work/engine-graphics-20261209/materials/material_bridge.cpp'),bind(W/'work/engine-upgrade-20261208/lighting/headlights/verify_native_abi.py')],limits=['Native packaged entry rewrite, trampoline and original Build execute; shader compilation/link GL statuses are finite named stubs. glLinkProgram is recorded and stops before actual driver linking.','findLinkSlot relocation structure and callbackLR guard evaluated against exact native binaries; real Android loader/dlsym/mprotect/GOT publication is not executed.','Existing runtime foreign inline/GOT interception is not simulated. Exact body/pointer equality guards must still pass in live deployment; no installed runtime activation/phone claim.'])
 except Exception as error:
  report.update(status='failed',error=str(error),tail=getattr(locals().get('vm'),'tail',[]));(OUT/'attempt-failure.json').write_text(json.dumps(report,indent=2)+'\n','utf8');raise
 target=OUT/'activation-proof.json';target.write_text(json.dumps(report,indent=2)+'\n','utf8');print(json.dumps({'status':'passed','cases':len(report['cases']),'sha256':sha(target.read_bytes())}))
if __name__=='__main__':main()
