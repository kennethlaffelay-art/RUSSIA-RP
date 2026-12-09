"""Execute actual compiled matte+normal C++ in one tracked64MiB ARM VM; no GL translation."""
from pathlib import Path
from datetime import datetime,timezone
import ast,gc,hashlib,importlib.util,json,struct,sys,time
sys.dont_write_bytecode=True
OUT=Path(__file__).resolve().parent;R=OUT.parents[1];W=R.parents[1]
OLD=OUT/'helpers/tracked_vm.py'
s=importlib.util.spec_from_file_location('matte_reused_VM_helpers',OLD);old=importlib.util.module_from_spec(s);s.loader.exec_module(old)
def sha(b):return hashlib.sha256(b).hexdigest()
def bind(p):return {'path':p.relative_to(W).as_posix(),'sha256':sha(p.read_bytes()),'bytes':p.stat().st_size}

def make_vm():
 source=OLD.read_text('utf8');node=next(n for n in ast.parse(source).body if isinstance(n,ast.FunctionDef)and n.name=='create_vm')
 body=ast.get_source_segment(source,node)
 marker=' def cstring(p):';assert body.count(marker)==1
 body=body.replace(marker,""" for sym in e.symbols:
  if sym['name']in('__cxa_guard_acquire','__cxa_guard_release')and sym['section']:
   imports[bias+sym['address']]=sym['name']
"""+marker)
 marker="  elif name in('__cxa_atexit','__cxa_finalize'):ret()";assert body.count(marker)==1
 body=body.replace(marker,"""  elif name=='__cxa_guard_acquire':ret(int(bytes(uc.mem_read(a,1))[0]==0))
  elif name=='__cxa_guard_release':uc.mem_write(a,b'\\1');ret()
"""+marker)
 namespace=dict(vars(old));namespace['ROOT']=OUT
 exec(compile(body,str(OUT/'tracked-VM-create'),'exec'),namespace)
 return namespace['create_vm']()

def main():
 target=OUT/'candidate-manifest.json';assert not target.exists()
 build=json.loads((OUT/'shader-build-report.json').read_text('utf8'))
 for name,pin in build['sourceSHA256'].items():assert sha((W/name).read_bytes())==pin
 capture=json.loads((R/'research/prelit-matte-inventory/prelit-profile-manifest.json').read_text('utf8'))
 call,cstring,metrics,u,hook=make_vm();assert call('PrelitProbeLayout')==64
 from unicorn.arm64_const import UC_ARM64_REG_X2,UC_ARM64_REG_X3,UC_ARM64_REG_X4
 def probe(vertex,fragment,budget):
  if isinstance(vertex,str):vertex=vertex.encode()
  if isinstance(fragment,str):fragment=fragment.encode()
  assert len(vertex)<131072 and len(fragment)<131072
  vp,fp=0x1a00000,0x1a20000
  u.mem_write(vp,vertex+b'\0');u.mem_write(fp,fragment+b'\0')
  u.reg_write(UC_ARM64_REG_X2,fp);u.reg_write(UC_ARM64_REG_X3,len(fragment));u.reg_write(UC_ARM64_REG_X4,budget)
  response=call('PrelitProbe',vp,len(vertex));data=struct.unpack('<6Q4I',bytes(u.mem_read(response,64)))
  v,vl,f,fl,r,rl,ready,normal,unchanged,varyings=data
  assert max(vl,fl,rl)<=65536
  return {'vertex':bytes(u.mem_read(v,vl)),'fragment':bytes(u.mem_read(f,fl)),'reason':bytes(u.mem_read(r,rl)).decode(),
   'ready':bool(ready),'normalApplied':bool(normal),'unchangedOnReject':bool(unchanged),'varyingVectors':varyings}
 generated=OUT/'captured';generated.mkdir(exist_ok=True);rows=[];checks=[];start=time.monotonic()
 for index,row in enumerate(capture['profiles']):
  v=(W/row['stages']['vertex']['path']).read_bytes();f=(W/row['stages']['fragment']['path']).read_bytes()
  result=probe(v,f,8);assert result['ready']and result['normalApplied'],(row['name'],result)
  required=max(v.count(b'varying '),f.count(b'varying '))+3
  assert result['varyingVectors']==required
  stages={'before.vertex':row['stages']['vertex'],'before.fragment':row['stages']['fragment']}
  for kind in ('vertex','fragment'):
   path=generated/f'{index:02d}-{row["name"]}.after.{kind}.glsl'
   with path.open('xb')as out:out.write(result[kind])
   stages['after.'+kind]=bind(path)
  bad=probe(v,f,required-1);assert not bad['ready']and bad['unchangedOnReject']and bad['reason']=='varying-budget'
  checks.append({'name':row['name']+'-below-varying-budget','passed':True})
  rows.append({**{k:row[k]for k in('name','flags','GameQualityControlled','textured','fogFlag','alphaFlag','directionalCount','primaryWrapPresent','colorShoulderPresent')},
   'stages':stages,'varyingVectors':required,'actualCompiledCPPCandidate':True,'actualNormalAdapterApplied':True})
  gc.collect()
  if index%12==11:print('positive',index+1,'/96; allocator',metrics()[1]-0x2000000,flush=True)
 sample=capture['profiles'][-1];v=(W/sample['stages']['vertex']['path']).read_bytes();f=(W/sample['stages']['fragment']['path']).read_bytes()
 output=probe(v,f,8)
 variants=[('ambient-coefficient-mutated',v.replace(b'MaterialAmbient.xyz',b'MaterialAmbient.yxz'),f),
  ('embedded-NUL-explicit-length',v+b'\0tail',f),('preprocessor-added',b'#define EXTRA 1\n'+v,f),
  ('over-limit',v+b' '*(65537-len(v)),f),('already-transformed',output['vertex'],output['fragment']),
  ('bones-declaration-added',v+b'\nuniform vec4 Bones[96];',f),('vertex-color-use-added',v.replace(b'MaterialAmbient.w * GlobalColor.w',b'MaterialAmbient.w * GlobalColor.x'),f),
  ('fragment-uniform-mutated',v,f.replace(b'AlphaModulate',b'OtherAlpha')),
  ('unmatched-fragment',v,(W/capture['profiles'][0]['stages']['fragment']['path']).read_bytes())]
 for name,vs,fs in variants:
  assert (vs,fs)!=(v,f),name
  bad=probe(vs,fs,8);assert not bad['ready']and bad['unchangedOnReject'],(name,bad)
  checks.append({'name':name,'passed':True,'reason':bad['reason']})
 allocations,heap=metrics()
 report={'schema':'rrp-prelit-actual-CPP-ARM64-candidate-manifest-v1','status':'CPU-qualified-awaiting-GPU',
  'createdUTC':datetime.now(timezone.utc).isoformat(),'sourceBinding':dict(build['sourceSHA256']),
  'artifactBinding':{'probeBuild':bind(OUT/'shader-build-report.json'),'probeELF':bind(OUT/'shader-probe.so'),
   'nativeProfileCapture':bind(R/'research/prelit-matte-inventory/prelit-profile-manifest.json')},
  'profiles':rows,'profileCount':len(rows),'uniqueFinalNativePairs':60,'positiveCandidateNormalChecks':len(rows),
  'negativeChecks':checks,'negativeCheckCount':len(checks),'maximumVMMapBytes':0x4000000,
  'maximumAllocatorAddress':hex(heap),'maximumHeapBytes':heap-0x2000000,'trackedAllocatorCalls':allocations,
  'singleTrackedFreeListVM':True,'actualNativeOSLoaded':False,'handwrittenShaderTranslation':False,'actualGLCompile':False,
  'elapsedSeconds':time.monotonic()-start,
  'limits':['Actual compiled C++ executes in bounded ARM64 Unicorn; memory/ASCII classifier/allocator and single-thread static guards are named semantic stubs.',
   'Profile capture includes controlled native flags, not actual world material-frequency proof.',
   'No live Android/Game/driver/lifecycle or concurrent static-guard qualification is claimed.']}
 report['sourceBinding'][Path(__file__).resolve().relative_to(W).as_posix()]=sha(Path(__file__).read_bytes())
 report['sourceBinding'][OLD.relative_to(W).as_posix()]=sha(OLD.read_bytes())
 report['sourceBinding'][(OUT/'helpers/vm_elf.py').relative_to(W).as_posix()]=sha((OUT/'helpers/vm_elf.py').read_bytes())
 assert all(sha((W/p).read_bytes())==h for p,h in report['sourceBinding'].items())
 target.write_text(json.dumps(report,indent=2)+'\n','utf8')
 print(json.dumps({'manifest':bind(target),'profiles':len(rows),'negatives':len(checks),'heapBytes':heap-0x2000000}),flush=True)
if __name__=='__main__':main()
