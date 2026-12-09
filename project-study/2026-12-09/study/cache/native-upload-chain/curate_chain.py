"""Compact public-readable conclusions and SHA bindings for larger raw proofs."""
from pathlib import Path
from datetime import datetime, timezone
import hashlib, json, sys
sys.dont_write_bytecode=True
OUT=Path(__file__).resolve().parent; WS=OUT.parents[4]
sys.path.insert(0,str(WS/'work/render-upgrade-20261207/materials/toolchain'))
sys.path.insert(0,str(WS/'work/readonly-audit-tools'))
import unicorn, capstone, numpy, PIL
def sha(b):return hashlib.sha256(b).hexdigest()
def pin(p):return {'path':p.relative_to(WS).as_posix(),'bytes':p.stat().st_size,'sha256':sha(p.read_bytes())}

def main():
 docs={n:json.loads((OUT/n).read_text('utf8'))for n in('proof-v2.json','atc-tail-proof-v1.json','queue-invariant-proof-v1.json','format-dispatch-proof-v1.json','queue-lifecycle-static-v2.json')}
 dependencies=[]
 for name,doc in docs.items():
  for item in doc.get('dependencies',[]):
   p=WS/item['path'];assert sha(p.read_bytes())==item['sha256'];dependencies.append(item)
  assert set(doc['ABIs'])=={'arm64-v8a','armeabi-v7a'}
 rows={}
 for abi,producer in docs['proof-v2.json']['ABIs'].items():
  samples=producer['samples'];normal=sum(len(s['normalProducer']['uploads'])for s in samples.values());pressure=sum(len(s['pressureProducer']['uploads'])for s in samples.values());consumers=sum(len(s['consumerBoundaries'])for s in samples.values())
  atc=docs['atc-tail-proof-v1.json']['ABIs'][abi];inv=docs['queue-invariant-proof-v1.json']['ABIs'][abi];fmt=docs['format-dispatch-proof-v1.json']['ABIs'][abi]
  assert normal==pressure==39 and consumers==156
  assert all(s['normalProducer']['queueCopiesDisjoint']for s in samples.values())
  atc_cases=[]
  for name,s in atc['samples'].items():
   for c in s['cases']:
    calls=c['nativeConsumerTailCalls'];assert len(calls)==3
    atc_cases.append({'sample':name,'forcedPointerBranch':c['forcedPressurePointerBranch'],'capsDXT':c['capsDXT'],'capsATC':c['capsATC'],'logicalDimensions':[r['events'][0]['args'][:2]for r in calls],'inputStillOriginalBC':[r['inputMatchesOriginalQueuedBC']for r in calls],'sourceChangedDuringConsumer':[r['sourceBytesMutatedByConsumer']for r in calls],'all3GLPayloadsEqual':c['tailGLPayloadsEqual'],'finalGLFormats':[hex(r['events'][-1]['args'][2])for r in calls]})
  rows[abi]={'GameSHA256':producer['GameSHA256'],'realPinnedSamples':4,'actualProducerUploadsNormal':normal,'actualProducerUploadsForcedPressure':pressure,'actualConsumerBoundaryCases':consumers,'actualATCMinimumTailCalls':sum(len(c['nativeConsumerTailCalls'])for s in atc['samples'].values()for c in s['cases']),'nativeFormatMap':fmt['formatMap'],'actualQueueCtorCapacities':[r['state']['capacity']for r in inv['actualConstructors']],'boundarySizeCases':len(inv['UploadBoundaryCases']),'all8And16ByteTailsCopyWith1024Slack':all(r['observedQueueCopied']for r in inv['UploadBoundaryCases']if r['sizeFromActualGetMipSize']in(8,16)),'nativeFlushWaitAndNativeThreadResetBeforePost':inv['flushAck']['sameSemaphoreWaitAndPost']and inv['flushAck']['resetBeforePost'],'actualCommandHandlerDispatchCases':len(fmt['handlerTableDispatches']),'ATCTailCases':atc_cases}
 findings=[
 {'id':'actual-chain','status':'bounded-native-instruction-proof','finding':'Actual CreateRaster calls actual RQ factory; relocated ES2 vtable dispatches to actual UploadMip. Actual ctor registers command0x16; actual ProcessCommand selects the actual mip consumer. Consumer reaches GL/wrapper/ATC boundaries.','limits':'Explicit allocation, GL/OS APIs, two unrelated texture-state virtual methods and memcpy stubs; full GraphicsThread scheduling and driver not executed.'},
 {'id':'queue-copy','status':'bounded-native-instruction-proof','finding':'Normal producer fixture copies mip payloads to separate disjoint queue ranges before consumer conversion; reuse of a source minimum BC block is not aliasing of those queue copies.','limits':'The first producer fixture uses synthetic ample capacity. Actual capacities and branch boundaries are proved separately.'},
 {'id':'capability-priority','status':'bounded-native-instruction-proof','finding':'For RQ compressed enums7..10, caps(DXT,ATC)=00 uses wrapped GL fallback,10 direct compressed,01/11 native ATC conversion then compressed GL. Actual RQ consumer therefore prefers ATC when both flags are set.','limits':'Standalone GetNativeFormat wrapper uses DXT preference; these are distinct paths. Actual device capability population is not proved here.'},
 {'id':'ATC-tail','status':'bounded-native-instruction-proof','finding':'Actual ATC1/ATC5 bodies convert 3 real BC tail records on both ABIs including logical dimensions below4. Normal queue copies retain original BC input and yield equal tail output blocks; original DAT payload remains unchanged.','limits':'GL captures bytes and arguments; no driver sampling or complete alpha qualification.'},
 {'id':'forced-pointer-alias','status':'controlled-invalid-slack-witness-not-a-cache-defect','finding':'Artificial tiny-capacity/no-op-Flush fixture causes source-pointer reuse and successive ATC conversions of already converted tail bytes.','limits':'That fixture violates normal1024-byte slack/ack contract. It does not show real minimum tails taking the pointer branch.'},
 {'id':'actual-slack-contract','status':'bounded-native-instruction-proof-plus-scoped-inference','finding':'Actual ctor capacities512KB/1MB. Copy condition N+71<=slack on ARM64, N+67<=slack on ARM32; post-publication Flush margin1024. Actual mode1 Flush waits; controlled actual GraphicsThread reset clears3 pointers and flag before posting same semaphore. Thus8/16-byte tails copy when this contract holds.','limits':'No whole-program single-producer proof, real sem_wait error handling, actual scheduling or arbitrary external writers tested.'},
 {'id':'format-gate','status':'bounded-native-instruction-proof','finding':'Current g23 formats83F0/83F3/8363 map to RQ7/10/2. Tested ETC2 enums9274/9278 and ASTC93B0 map to defaultRQ0, not a new codec implementation.','limits':'Do not add unsupported compressed enums by suffix change or based only on GPU capability.'}]
 raw=[]
 for p in sorted(OUT.iterdir()):
  if p.is_file()and p.suffix in('.json','.py')and p.name not in('curated.json','curate_chain.py'):
   raw.append({**pin(p),'archiveOnlyRecommended':p.stat().st_size>600*1024,'historicalSuperseded':p.name in('proof.json','proof-v1.json','probe_chain-v1.py','queue-lifecycle-static.json','inspect_queue_lifecycle-v1.py')})
 result={'schema':'rrp-native-upload-chain-curated-v1','createdUTC':datetime.now(timezone.utc).isoformat(),'status':'sealed-study-with-scoped-limits','GLDriverOrAndroidGameExecuted':False,'productionModified':False,'cache23Modified':False,'sealedEarlierCacheStudyModified':False,'toolVersions':{'Python':sys.version.split()[0],'Unicorn':unicorn.__version__,'Capstone':capstone.__version__,'NumPy':numpy.__version__,'Pillow':PIL.__version__},'factsAndLimits':findings,'ABIs':rows,'canonicalEvidence':[pin(OUT/n)for n in docs],'allDependencyPinsRechecked':True,'rawArtifacts':raw,'curatorSHA256':sha(Path(__file__).read_bytes()),'nextUsefulEvidence':['Actual RQCaps initialization/readback on supported physical GPU modes.','Exact Game/RwRaster ownership and lifetime through queue drain, with caller/thread assumptions recorded.','Physical driver upload/sample evidence remains separate from CPU byte/branch proof.']}
 p=OUT/'curated.json';p.write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
 print(json.dumps({'curatedBytes':p.stat().st_size,'curatedSHA256':sha(p.read_bytes()),'canonicalReports':len(docs),'rawArchiveOnly':[r['path']for r in raw if r['archiveOnlyRecommended']],'dependencyPinsRechecked':len(dependencies)}),flush=True)
if __name__=='__main__':main()
