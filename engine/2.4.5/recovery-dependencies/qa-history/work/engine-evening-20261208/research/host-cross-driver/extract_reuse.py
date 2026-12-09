"""Execute exact compiled pureC++241/242 selection in bounded ARM64 VM.
Only libc memory/allocator/classifier/atexit boundaries are finite stubs.
No shader hand translation, OS dynamic loading, EGL or Android execution.
"""
from pathlib import Path
import gc,hashlib,importlib.util,json,struct,sys,time,shutil
sys.dont_write_bytecode=True
ROOT=Path(__file__).resolve().parent;WS=ROOT.parents[3];OLD=WS/'work/engine-upgrade-20261208'
spec=importlib.util.spec_from_file_location('rrp_host_shader_vm',OLD/'lighting/headlights/verify_native_abi.py');base=importlib.util.module_from_spec(spec);spec.loader.exec_module(base)
from unicorn import UC_HOOK_CODE
from unicorn.arm64_const import *
def sha(b):return hashlib.sha256(b).hexdigest()
def create_vm():
 raw=(ROOT/'shader-probe.so').read_bytes();report=json.loads((ROOT/'shader-build-report.json').read_text());assert sha(raw)==report['probeSHA256']
 u=base.Uc(base.UC_ARCH_ARM64,base.UC_MODE_ARM);u.mem_map(0,0x4000000);bias=0x1000000;e=base.load(u,raw,bias);imports={};heap=0x2000000;allocations=0;live={};freeblocks=[]
 for sec in e.sections:
  if sec['type']not in(4,9):continue
  for off in range(sec['offset'],sec['offset']+sec['size'],sec['entsize']):
   slot,info=struct.unpack_from('<QQ',raw,off);symbol_index=info>>32
   if symbol_index>=len(e.symbols):continue
   sym=e.symbols[symbol_index]
   if not sym['section']and sym['name']:
    target=0x3e00000+symbol_index*16;imports[target]=sym['name'];u.mem_write(bias+slot,struct.pack('<Q',target))
 def cstring(p):
  b=bytes(u.mem_read(p,65536));n=b.find(b'\0');assert 0<=n<65536;return b[:n]
 def ret(v=0):u.reg_write(UC_ARM64_REG_X0,v);u.reg_write(UC_ARM64_REG_PC,u.reg_read(UC_ARM64_REG_X30))
 def hook(uc,pc,size,user):
  nonlocal heap,allocations
  name=imports.get(pc)
  if not name:return
  a,b,n=[uc.reg_read(r)for r in(UC_ARM64_REG_X0,UC_ARM64_REG_X1,UC_ARM64_REG_X2)]
  if name=='malloc':
   assert a<=1024*1024;needed=(max(a,16)+15)&~15;p=None
   for block,(address,capacity) in enumerate(freeblocks):
    if capacity>=needed:p=address;freeblocks.pop(block);live[p]=capacity;break
   if p is None:p=heap;heap+=needed;assert heap<0x3400000;live[p]=needed
   uc.mem_write(p,bytes(max(a,16)));allocations+=1;ret(p)
  elif name=='free':
   if a:assert a in live;freeblocks.append((a,live.pop(a)))
   ret()
  elif name in('__cxa_atexit','__cxa_finalize'):ret()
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
   assert n<=65536;x,y=bytes(uc.mem_read(a,n)),bytes(uc.mem_read(b,n));ret((int(x>y)-int(x<y))&0xffffffff)
  elif name=='memchr':
   assert n<=65536;index=bytes(uc.mem_read(a,n)).find(bytes([b&255]));ret(0 if index<0 else a+index)
  elif name in('strcmp','strncmp'):
   x,y=cstring(a),cstring(b)
   if name=='strncmp':assert n<=65536;x=x[:n];y=y[:n]
   ret((int(x>y)-int(x<y))&0xffffffff)
  elif name in('isspace','isalpha','isalnum','isdigit'):
   alpha=65<=a<=90 or 97<=a<=122;digit=48<=a<=57;ret(int({'isspace':a in(9,10,11,12,13,32),'isalpha':alpha,'isalnum':alpha or digit,'isdigit':digit}[name]))
  else:raise RuntimeError('Unmodeled pure-transform import '+name)
 hook_handle=u.hook_add(UC_HOOK_CODE,hook)
 def call(name,arg=0,arg1=0):
  u.reg_write(UC_ARM64_REG_SP,0x3800000);u.reg_write(UC_ARM64_REG_TPIDR_EL0,0x3700000);u.reg_write(UC_ARM64_REG_X30,0x3f00000);u.reg_write(UC_ARM64_REG_X0,arg);u.reg_write(UC_ARM64_REG_X1,arg1);u.emu_start(bias+e.by_name[name]['address'],0x3f00000,count=30000000);assert u.reg_read(UC_ARM64_REG_PC)==0x3f00000;return u.reg_read(UC_ARM64_REG_X0)
 return call,cstring,lambda:(allocations,heap),u,hook_handle

def extract_case(index,vm):
 call,cstring,metrics,u,hook_handle=vm
 assert call('CrossCount')==56;profile=cstring(call('CrossName',index)).decode('ascii');flags=call('CrossSelect',index);assert flags==3,(index,profile,flags);stages={}
 for i,label in enumerate(('before.vertex','before.fragment','after.vertex','after.fragment')):
  p=call('CrossSource',index,i);assert p;data=cstring(p);assert 100<len(data)<65536;f=ROOT/(f'all56-{index:02d}-'+label+'.glsl');f.write_bytes(data);stages[label]={'file':f.name,'sha256':sha(data),'bytes':len(data)}
 allocations,heap=metrics()
 out={'index':index,'name':profile,'profile':profile,'Bones':96,'actual242SkinnedCandidateReady':True,'actualNormalAdapterApplied':True,'selectionBits':flags,'stages':stages,'boundedVMMapBytes':0x4000000,'allocatorCalls':allocations,'allocatorBytes':heap-0x2000000,'nativeOSLoaded':False,'manualShaderTranslation':False}
 return out

def main():
 assert shutil.disk_usage(ROOT).free>=800*1024**2,'Reserve800MiB required'
 start=time.monotonic();cases=[];vm=create_vm()
 for index in range(56):
  row=extract_case(index,vm);cases.append(row);gc.collect();print(json.dumps({'index':index,'profile':row['profile'],'allocatorBytes':row['allocatorBytes'],'seconds':round(time.monotonic()-start,2)}),flush=True)
 assert len({r['profile']for r in cases})==56
 for r in cases:
  for stage in r['stages'].values():assert sha((ROOT/stage['file']).read_bytes())==stage['sha256']
 build=json.loads((ROOT/'shader-build-report.json').read_text())
 out={'schema':'rrp-host-cross-driver-actual242-shader-manifest-v1','status':'ready-for-independent-Intel-GLES3-compile-link','profiles':cases,'profileCount':56,'Bones':96,'probeSHA256':build['probeSHA256'],'sourceBuildReceiptSHA256':sha((ROOT/'shader-build-report.json').read_bytes()),'sourceSHA256':build['sourceSHA256'],'extractorSHA256':sha(Path(__file__).read_bytes()),'ELFLoaderSHA256':sha(Path(base.__file__).read_bytes()),'maximumVMMapBytesPerCase':0x4000000,'maximumAllocatorBytesPerCase':max(r['allocatorBytes']for r in cases),'freshVMPerCase':False,'trackedFreeListAllocator':True,'nativeOSLoaded':False,'actualGLCompilePerformedByExtractor':False,'GameFrameVerified':False,'totalSeconds':time.monotonic()-start}
 total=sum(p.stat().st_size for p in ROOT.iterdir()if p.is_file());assert total<5*1024**2,total
 (ROOT/'shader-manifest.json').write_text(json.dumps(out,indent=2)+'\n');print(json.dumps({'ready':True,'profiles':56,'files':224,'outputBytes':total,'manifestSHA256':sha((ROOT/'shader-manifest.json').read_bytes())}))
if __name__=='__main__':main()
