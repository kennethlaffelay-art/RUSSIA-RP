"""Execute real compiled pure secondary transform in a bounded ARM64 VM."""
from pathlib import Path
import gc,hashlib,importlib.util,json,sys,time
sys.dont_write_bytecode=True
OUT=Path(__file__).resolve().parent;W=OUT.parents[3]
OLD=W/'work/engine-evening-20261208/research/host-cross-driver'
s=importlib.util.spec_from_file_location('morning_secondary_bounded_vm',OLD/'extract_reuse.py');v=importlib.util.module_from_spec(s);s.loader.exec_module(v)
# The old VM reads only these two exact names; temporarily route them through
# tiny read-only path proxies. No old file is changed and no new OS loader runs.
class Route:
 def __truediv__(self,name):return OUT/({'shader-probe.so':'secondary-probe.so','shader-build-report.json':'secondary-build-report.json'}.get(name,name))
v.ROOT=Route()
def sha(b):return hashlib.sha256(b).hexdigest()
def main():
 started=time.monotonic();vm=v.create_vm();call,cstring,metrics,u,hook=vm;assert call('CrossCount')==76
 baseline=json.loads((OUT/'baseline-manifest.json').read_text('utf8'));dest=OUT/'candidate';dest.mkdir(exist_ok=True);profiles=[]
 for row in baseline['profiles']:
  index=row['index'];assert call('SecondarySelect',index,0)==1,(index,cstring(call('SecondaryReason')))
  for stage,label in((2,'baseline.vertex'),(3,'baseline.fragment')):
   assert sha(cstring(call('CrossSource',index,stage)))==row['stages'][label]['sha256'],(index,'fresh baseline changed',label)
  stages={}
  for stage,label in enumerate(('candidate.vertex','candidate.fragment')):
   body=cstring(call('SecondarySource',stage));path=dest/(f'{index:02d}-'+label+'.glsl');path.write_bytes(body);stages[label]={'file':str(path.relative_to(OUT)).replace('\\','/'),'bytes':len(body),'sha256':sha(body)}
  assert stages['candidate.vertex']['sha256']==row['stages']['baseline.vertex']['sha256']
  assert call('SecondaryVaryings')==row['varyingVectors']
  base=(OUT/row['stages']['baseline.fragment']['file']).read_bytes();candidate=(OUT/stages['candidate.fragment']['file']).read_bytes()
  assert candidate.count(b'rrpSS_E=clamp')==1 and len(candidate)>len(base)
  profiles.append({**row,'alphaModulated':'AlphaModulate'in base.decode('utf8'),'stages':{**row['stages'],**stages},'freshBaselinePairMatchesOrigin':True,'vertexByteExact':True,'varyingMetadataExact':True,'pureCppCandidateReady':True})
  if index%10==0:print(json.dumps({'index':index,'seconds':round(time.monotonic()-started,2)}),flush=True)
  gc.collect()
 negatives=[]
 for index in(0,19,20,75):
  for mode,label in((1,'no-highp'),(2,'fragment-whitespace-not-exact'),(3,'vertex-whitespace-not-exact'),(4,'unknown-matte'),(5,'varying-metadata'),(6,'embedded-NUL'),(7,'oversized-fragment')):
   assert call('SecondarySelect',index,mode)==0,(index,label)
   assert call('SecondaryUntouched')==1
   negatives.append({'index':index,'case':label,'reason':cstring(call('SecondaryReason')).decode(),'outputUntouched':True,'passed':True})
 allocations,heap=metrics();u.hook_del(hook);build=json.loads((OUT/'secondary-build-report.json').read_text('utf8'))
 result={'schema':'rrp-morning-secondary-specular-manifest-v1','status':'research-candidate-OFF','runtimeEnabled':False,'profiles':profiles,'positiveProfiles':76,'negativeCases':negatives,'vertexAndVaryingMetadataPreserved':True,'baselineManifestSHA256':sha((OUT/'baseline-manifest.json').read_bytes()),'pureCppProbeSHA256':build['probeSHA256'],'buildReceiptSHA256':sha((OUT/'secondary-build-report.json').read_bytes()),'sourceSHA256':build['sourceSHA256'],'VMMapBytes':0x4000000,'maxTrackedHeapBytes':heap-0x2000000,'allocatorCalls':allocations,'elapsedSeconds':time.monotonic()-started,'actualGame':False,'actualGLDriverExecuted':False,'newUniforms':0,'newVaryings':0,'newHooks':0,'limits':['Source generation and exact profile gate only. Pixel, active metadata, minimum shader precision, energy/clip, motion, alpha, blend and fog behavior require separate actual GPU qualification.','VM libc/allocator/classifier callbacks are finite named stubs; no Android process or native dynamic loader is used.']}
 result.update(extractorSHA256=sha(Path(__file__).read_bytes()),VMHelperSHA256=sha((OLD/'extract_reuse.py').read_bytes()),baselineOriginCopySHA256=sha((OUT/'ORIGIN-COPY.json').read_bytes()),baselineProvenance='Original frozen capture retained with original bindings; every current C++ baseline pair additionally re-read and matched by SHA256 before accepting the new candidate.')
 result.update(formulaVersion='independent-lobes-coverage-v3',alphaModulatedProfiles=sum(p['alphaModulated']for p in profiles),effectiveCoverageWeighted=True)
 (OUT/'secondary-manifest.json').write_text(json.dumps(result,indent=2)+'\n','utf8');print(json.dumps({'positiveProfiles':76,'negativeCases':len(negatives),'seconds':result['elapsedSeconds'],'maxHeap':result['maxTrackedHeapBytes'],'manifestSHA256':sha((OUT/'secondary-manifest.json').read_bytes())}))
if __name__=='__main__':main()
