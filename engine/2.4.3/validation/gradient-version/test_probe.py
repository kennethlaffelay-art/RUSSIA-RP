"""Execute actual before/after ARM64 C++ parsers, explicit byte lengths incl NUL."""
from pathlib import Path
import hashlib,importlib.util,json,struct,sys
sys.dont_write_bytecode=True
ROOT=Path(__file__).resolve().parent;WS=ROOT.parents[3];LOADER=WS/'work/engine-upgrade-20261208/lighting/headlights/verify_native_abi.py'
spec=importlib.util.spec_from_file_location('rrp_gradient_version_vm',LOADER);base=importlib.util.module_from_spec(spec);spec.loader.exec_module(base)
from unicorn import UC_HOOK_CODE
from unicorn.arm64_const import *
def sha(b):return hashlib.sha256(b).hexdigest()
def main():
 build=json.loads((ROOT/'build-report.json').read_text());raw=(ROOT/'gradient-version-probe.so').read_bytes();assert sha(raw)==build['probeSHA256']
 for name,pin in build['sourcePins'].items():assert sha((WS/name).read_bytes())==pin
 u=base.Uc(base.UC_ARCH_ARM64,base.UC_MODE_ARM);u.mem_map(0,0x4000000);bias=0x1000000;e=base.load(u,raw,bias);imports={};heap=0x2000000;allocations=0;observed=set()
 for sec in e.sections:
  if sec['type']not in(4,9):continue
  for off in range(sec['offset'],sec['offset']+sec['size'],sec['entsize']):
   slot,info=struct.unpack_from('<QQ',raw,off);index=info>>32
   if index>=len(e.symbols):continue
   sym=e.symbols[index]
   if not sym['section']and sym['name']:
    target=0x3e00000+index*16;imports[target]=sym['name'];u.mem_write(bias+slot,struct.pack('<Q',target))
 def cstring(p):
  b=bytes(u.mem_read(p,131072));n=b.find(b'\0');assert 0<=n<131072;return b[:n]
 def ret(v=0):u.reg_write(UC_ARM64_REG_X0,v);u.reg_write(UC_ARM64_REG_PC,u.reg_read(UC_ARM64_REG_X30))
 def hook(uc,pc,size,user):
  nonlocal heap,allocations
  name=imports.get(pc)
  if not name:return
  observed.add(name);a,b,n=[uc.reg_read(r)for r in(UC_ARM64_REG_X0,UC_ARM64_REG_X1,UC_ARM64_REG_X2)]
  if name=='malloc':
   assert a<=1024*1024;p=heap;heap+=(max(a,16)+15)&~15;assert heap<0x3000000;uc.mem_write(p,bytes(max(a,16)));allocations+=1;ret(p)
  elif name in('free','__cxa_atexit','__cxa_finalize'):ret()
  elif name in('memcpy','memmove','__memcpy_chk','__memmove_chk'):
   assert n<=1024*1024
   if name.endswith('_chk'):assert n<=uc.reg_read(UC_ARM64_REG_X3)
   uc.mem_write(a,bytes(uc.mem_read(b,n)));ret(a)
  elif name in('memset','__memset_chk'):
   assert n<=1024*1024
   if name.endswith('_chk'):assert n<=uc.reg_read(UC_ARM64_REG_X3)
   uc.mem_write(a,bytes([b&255])*n);ret(a)
  elif name=='strlen':ret(len(cstring(a)))
  elif name=='memcmp':
   assert n<=131072;x,y=bytes(uc.mem_read(a,n)),bytes(uc.mem_read(b,n));ret((int(x>y)-int(x<y))&0xffffffff)
  elif name=='memchr':
   assert n<=131072;index=bytes(uc.mem_read(a,n)).find(bytes([b&255]));ret(0 if index<0 else a+index)
  elif name in('strcmp','strncmp'):
   x,y=cstring(a),cstring(b)
   if name=='strncmp':assert n<=131072;x=x[:n];y=y[:n]
   ret((int(x>y)-int(x<y))&0xffffffff)
  elif name in('isspace','isalpha','isalnum','isdigit'):
   alpha=65<=a<=90 or 97<=a<=122;digit=48<=a<=57;ret(int({'isspace':a in(9,10,11,12,13,32),'isalpha':alpha,'isalnum':alpha or digit,'isdigit':digit}[name]))
  else:raise RuntimeError('Unmodeled parser import '+name)
 u.hook_add(UC_HOOK_CODE,hook)
 def call(name,version,extensions):
  assert len(version)<=131072 and len(extensions)<=131072
  u.mem_write(0x100000,version+b'\0');u.mem_write(0x140000,extensions+b'\0')
  for reg,val in((UC_ARM64_REG_SP,0x3800000),(UC_ARM64_REG_TPIDR_EL0,0x3700000),(UC_ARM64_REG_X30,0x3f00000),(UC_ARM64_REG_X0,0x100000),(UC_ARM64_REG_X1,len(version)),(UC_ARM64_REG_X2,0x140000),(UC_ARM64_REG_X3,len(extensions))):u.reg_write(reg,val)
  u.emu_start(bias+e.by_name[name]['address'],0x3f00000,count=3000000);assert u.reg_read(UC_ARM64_REG_PC)==0x3f00000;value=u.reg_read(UC_ARM64_REG_X0);assert value in(0,1);return bool(value)
 cases=[]
 def case(name,version,extensions=b'',before=False,after=False):
  old=call('GradientBefore',version,extensions);new=call('GradientAfter',version,extensions);assert(old,new)==(before,after),(name,old,new,before,after)
  cases.append({'name':name,'versionBytes':len(version),'versionEscaped':repr(version)if len(version)<150 else None,'extensionsBytes':len(extensions),'extensionsEscaped':repr(extensions)if len(extensions)<150 else None,'versionSHA256':sha(version),'extensionsSHA256':sha(extensions),'before242':old,'afterLate':new,'expectedBefore':before,'expectedAfter':after,'passed':True})
 for version in(b'OpenGL ES 3.0.0 (ANGLE 2.1.22762 git hash: 533fa5cedc61)',b'OpenGL ES 3.1.123',b'OpenGL ES 3.2.12345678',b'OpenGL ES 3.0.1.2',b'OpenGL ES 3.0.0(ANGLE)'):
  case('new-numeric-patch-'+version.decode(),version,after=True)
 for version in(b'OpenGL ES 3.0',b'OpenGL ES 3.1',b'OpenGL ES 3.2',b'OpenGL ES 3.1 V@145.0',b'OpenGL ES 3.2 (Adreno)',b'OpenGL ES 3.0(ANGLE)'):
  case('unchanged-standard-'+version.decode(),version,b'',True,True)
 for version in(b'',b'OpenGL',b'OpenGL 3.1',b'OpenGL ES-CM 1.1',b'OpenGL ES 1.1',b'OpenGL ES 0.0',b'OpenGL ES 3',b'OpenGL ES 3.',b'OpenGL ES .1',b'OpenGL ES 3.x',b'OpenGL ES 3.0garbage',b'OpenGL ES 3.0..',b'OpenGL ES 3.0.0garbage',b'OpenGL ES 3.0.',b'OpenGL ES 3.0.0.',b'OpenGL ES 3.0.1.2.3',b'OpenGL ES 3.0.123456789',b'OpenGL ES 003.0',b'OpenGL ES 3.000',b'OpenGL ES +3.0',b'OpenGL ES -3.0',b'OpenGL ES 3.0\0 vendor',b'OpenGL ES 3.0\0',b'\0OpenGL ES 3.0'):
  case('malformed-'+repr(version),version)
 case('version1024-allowed',b'OpenGL ES 3.1 '+b'X'*(1024-len(b'OpenGL ES 3.1 ')),before=True,after=True)
 case('version1025-rejected',b'OpenGL ES 3.1 '+b'X'*(1025-len(b'OpenGL ES 3.1 ')))
 token=b'GL_OES_standard_derivatives'
 for version in(b'OpenGL ES 2.0',b'OpenGL ES 2.0 vendor'):
  for ext in(token,b' '+token+b' ',b'GL_A '+token+b' GL_B',b'\t'+token+b'\r\n'):
   case('ES2-exact-'+repr(version)+'-'+repr(ext),version,ext,True,True)
  for ext in(b'',b'X'+token,token+b'X',token+b'_partial',token+b'\0',b'GL_A\0 '+token):case('ES2-missing-partial-NUL-'+repr(version)+'-'+repr(ext),version,ext)
 case('ES2-new-numeric-patch',b'OpenGL ES 2.0.0 (ANGLE)',token,after=True)
 case('ES2-patch-no-EXT',b'OpenGL ES 2.0.0 (ANGLE)')
 case('ES2-extension65536-allowed',b'OpenGL ES 2.0',token+b' '*(65536-len(token)),True,True)
 case('ES2-extension65537-rejected',b'OpenGL ES 2.0',token+b' '*(65537-len(token)))
 case('ES3-core-ignores-unneeded-oversize-EXT',b'OpenGL ES 3.1',b'X'*65537,True,True)
 case('ES3-core-ignores-unneeded-NUL-EXT',b'OpenGL ES 3.1',b'GL_A\0',True,True)
 stages={}
 for index,name in enumerate(('before.vertex','before.fragment','after.vertex','after.fragment')):
  for reg,val in((UC_ARM64_REG_SP,0x3800000),(UC_ARM64_REG_TPIDR_EL0,0x3700000),(UC_ARM64_REG_X30,0x3f00000),(UC_ARM64_REG_X0,index)):u.reg_write(reg,val)
  u.emu_start(bias+e.by_name['GradientProfileSource']['address'],0x3f00000,count=3000000);assert u.reg_read(UC_ARM64_REG_PC)==0x3f00000
  pointer=u.reg_read(UC_ARM64_REG_X0);assert pointer;data=cstring(pointer);assert 100<len(data)<65536
  filename=name+'.glsl';(ROOT/filename).write_bytes(data);stages[name]={'file':filename,'sha256':sha(data),'bytes':len(data)}
 for name,pin in build['sourcePins'].items():assert sha((WS/name).read_bytes())==pin
 out={'schema':'rrp-late-gradient-version-source-bound-vm-v1','passed':True,'cases':cases,'caseCount':len(cases),'actualCppParserCalls':len(cases)*2,'probeSHA256':sha(raw),'buildReceiptSHA256':sha((ROOT/'build-report.json').read_bytes()),'testSourceSHA256':sha(Path(__file__).read_bytes()),'ELFLoaderSHA256':sha(LOADER.read_bytes()),'boundedVMMapBytes':0x4000000,'allocatorCalls':allocations,'allocatorBytes':heap-0x2000000,'observedExplicitStubBoundaries':sorted(observed),'GLCalled':False,'OSLoaderUsed':False,'nativeGameFrameVerified':False,'stdStringExplicitLengths':True,'NULInputsActuallyPreserved':True,'oldSourcesModified':False,'ES3ExtensionInputSemantics':'core >=3 bypasses irrelevant extension bytes by design, preserved from242','actualCandidateExtracted':True,'stages':stages}
 (ROOT/'parser-verification.json').write_text(json.dumps(out,indent=2)+'\n');print(json.dumps({k:v for k,v in out.items()if k!='cases'}))
if __name__=='__main__':main()
