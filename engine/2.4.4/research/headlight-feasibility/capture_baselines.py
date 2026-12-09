"""Extract exact C++ frozen baseline outputs from 76 existing captured families."""
from pathlib import Path
import gc,hashlib,importlib.util,json,sys,time
sys.dont_write_bytecode=True
OUT=Path(__file__).resolve().parent;W=OUT.parents[3]
OLD=W/'work/engine-evening-20261208/research/host-cross-driver'
s=importlib.util.spec_from_file_location('morning_bounded_pure_vm',OLD/'extract_reuse.py');v=importlib.util.module_from_spec(s);s.loader.exec_module(v);v.ROOT=OUT
def sha(b):return hashlib.sha256(b).hexdigest()
def main():
 start=time.monotonic();vm=v.create_vm();call,cstring,metrics,u,hook=vm;assert call('CrossCount')==76;profiles=[];dest=OUT/'baseline';dest.mkdir(exist_ok=True)
 old=json.loads((OLD/'shader-manifest.json').read_text('utf8'))['profiles']
 for index in range(76):
  name=cstring(call('CrossName',index)).decode('ascii');assert call('CrossSelect',index)==3,(index,name);stages={}
  for stage,label in enumerate(('native.vertex','native.fragment','baseline.vertex','baseline.fragment')):
   body=cstring(call('CrossSource',index,stage));assert 100<len(body)<65536
   path=dest/(f'{index:02d}-'+label+'.glsl');path.write_bytes(body);stages[label]={'file':str(path.relative_to(OUT)).replace('\\','/'),'bytes':len(body),'sha256':sha(body)}
  if index>=20:
   prior=old[index-20]
   assert prior['name']==name
   for new_label,old_label in(('baseline.vertex','after.vertex'),('baseline.fragment','after.fragment')):assert stages[new_label]['sha256']==prior['stages'][old_label]['sha256']
  fragment=(OUT/stages['baseline.fragment']['file']).read_text('utf8');light_count=3 if'uniform highp vec3 DirLight3Direction;'in fragment else 2
  profiles.append({'index':index,'name':name,'skinned':index>=20,'lights':light_count,'varyingVectors':call('CrossVaryings'),'stages':stages})
  if index%10==0:print(json.dumps({'index':index,'seconds':round(time.monotonic()-start,2)}),flush=True)
  gc.collect()
 allocations,heap=metrics();u.hook_del(hook);build=json.loads((OUT/'shader-build-report.json').read_text('utf8'))
 manifest={'schema':'rrp-morning-secondary-specular-baselines-v1','status':'captured','profiles':profiles,'profileCount':76,'all56PreviousSkinnedBaselineBytesIdentical':True,'pureCppProbeSHA256':build['probeSHA256'],'sourceBuildReceiptSHA256':sha((OUT/'shader-build-report.json').read_bytes()),'sourceSHA256':build['sourceSHA256'],'VMMapBytes':0x4000000,'maxTrackedHeapBytes':heap-0x2000000,'allocatorCalls':allocations,'elapsedSeconds':time.monotonic()-start,'actualGame':False,'GLExecuted':False,'limits':['Frozen243 pureC++ transforms and normal adapter, original captured native input arrays; no manual GLSL translation.','VM allocator/libc/classifier boundaries are explicit controlled stubs; no Android or graphics driver runs.']}
 (OUT/'baseline-manifest.json').write_text(json.dumps(manifest,indent=2)+'\n','utf8');print(json.dumps({'profiles':76,'seconds':manifest['elapsedSeconds'],'maxHeap':manifest['maxTrackedHeapBytes'],'manifestSHA256':sha((OUT/'baseline-manifest.json').read_bytes())}))
if __name__=='__main__':main()
