"""Independent frozen V7policy/core/cache owner-lifecycle peer; no GL/ADB."""
from pathlib import Path
from datetime import datetime,timezone
import hashlib,json,re,struct,subprocess
R=Path(__file__).resolve().parent;N=R.parents[1];W=N.parents[1];A=N/'light-transport-v7';B=A/'build/r-ea056917'
BIN=Path('C:/Users/vladi/Documents/Codex/rrp-ndk-r27d/toolchains/llvm/prebuilt/windows-x86_64/bin')
def sha(b):return hashlib.sha256(b).hexdigest()
def main():
 pins={}
 def pin(path,expected=None,size=None):
  b=path.read_bytes();actual=sha(b);assert expected is None or actual==expected,(str(path),actual,expected);assert size is None or len(b)==size;pins[path.relative_to(W).as_posix()]=actual;return b
 def load(path,expected=None):return json.loads(pin(path,expected))
 def bindings(v):
  if isinstance(v,dict):
   if isinstance(v.get('path'),str)and isinstance(v.get('sha256'),str):pin(W/v['path'],v['sha256'],v.get('bytes'))
   for k,x in v.items():
    if k.startswith('work/')and isinstance(x,str)and re.fullmatch('[a-f0-9]{64}',x):pin(W/k,x)
    elif isinstance(x,(dict,list)):bindings(x)
  elif isinstance(v,list):
   for x in v:bindings(x)
 backend=pin(A/'backend.h','3734e9ce5dc4efd6fd987a9597b3acab8cf241b3bb10140e0b26071be4a2f78d').decode()
 core=pin(N/'light-transport-v6/light_transport_v6.h','151fe3867a52844f2a2d01b59a957488f1c76d423d252a32c14310de6ea9d2de').decode();pin(N/'uniform-cache-v1/uniform_cache.h','3d4f78b1e9a00fc1baf969e8627c6b8a4d03c6e12030cbb0dc31f08d8d1700e1')
 cpu=load(B/'report.json','fdbbaccf2a36e18da880f8a27c7596c27e45cb918e03bc7ccb39ad1c427e45bb');vm=load(B/'native-vm.json','ace3ae3bc869edb0a9c1b6f3ee579a719ce2cf3767c654249e70898b2ae0ee76');bindings(cpu);bindings(vm)
 cachepeer=load(N/'sky-validation/uniform-cache-review/source-cpu-peer.json','76ef4514a56f0c85eaf362ca3412220b730b664731b1ed9ed39583a03a4d2855');gpucachepeer=load(N/'sky-validation/uniform-cache-review/gpu-peer.json','e810b4210a6173fd00c2901d6ac59b3b53e8492890656f562df8972ffa033f52')
 corepeer=load(N/'sky-validation/v6-component-review/peer-review.json','3c3511b891278928a9fa683ec0da55e7966722636171218694e546875ae12f97');closure=load(N/'sky-validation/v6-component-review/contract-closure.json','c45c432844e4c61c13fe6d88e70d9bf35c58e3470acaeb5c59a23123ad5087ae')
 shaderpeer=load(N/'sky-validation/v7-review/peer-review.json','9854f2b63c44e4d82811b2888e70c9eb579f7ff927ff168dde14cdca9717d4ad');androidshaderpeer=load(N/'sky-validation/v7-android-review/peer-review.json','8db6d9d73e6d57eb4102510652125b3d2fe7248f5a267b2fde93dcf94ce85057')
 policy=load(A/'source-policy.json','48ca645f380e1160ef405b9514521d19b62f000a61355dcc46b599ae97730729');bindings(policy)
 manifest=load(W/policy['manifest']['path'],'0718951f0b5c783393330c03787ad07af6d892f3894f7a99f65dd3bda5b9e8fa');header=pin(A/'qualified_sources_v7.h','9996b9b78cf8cfaa9331227bd9d084152e2de6ba90c9eeea5a32102ed5f39651').decode()
 entries=[line for line in header.splitlines()if re.match(r'^\{\d+,\{digest',line)];assert len(entries)==policy['policyCount']==12
 oldpolicy=load(N/'light-transport-v6/source-policy.json','2ddfb4923705bd636602061124c11fff098d5d1cd0d2eb0c082aa2ee37241c09');oldidentities={(p['candidate']['vertex']['sha256'],p['candidate']['fragment']['sha256'])for p in oldpolicy['profiles']}
 for i,(p,m,line)in enumerate(zip(policy['profiles'],manifest['profiles'],entries),1):
  assert p['id']==i and p['candidate']==m['candidate']and p['baseline']==m['native']and p['flags']==m['flags']and p['quality']==m['quality'];hashes=re.findall(r'digest\("([0-9a-f]{64})"\)',line);expected=[p[k][s]['sha256']for k in('candidate','baseline')for s in('vertex','fragment')];assert hashes==expected and re.match(r'^\{'+str(i)+',',line)
  assert tuple(expected[:2])not in oldidentities
 assert cpu['status']==vm['status']=='passed'and vm['buildReceiptSHA256']==sha((B/'report.json').read_bytes())
 assert cpu['deterministic']['checks']==258 and cpu['deterministic']['returnCode']==cpu['deterministic']['failures']==cpu['deterministic']['firstFailureCheck']==0
 for name,digest in cpu['sourceBinding'].items():pin(W/cpu['sourceSnapshot']/Path(name).relative_to('work/engine-night-20261210'),digest)
 abirows=[]
 for abi,machine,cl in(('armeabi-v7a',40,1),('arm64-v8a',183,2),('x86_64',62,2)):
  item=cpu['artifacts'][abi];binary=pin(W/item['path'],item['sha256'],item['bytes']);assert binary[:4]==b'\x7fELF'and binary[4]==cl and struct.unpack_from('<H',binary,18)[0]==machine
  p=subprocess.run([str(BIN/'llvm-nm.exe'),'--undefined-only',str(W/item['path'])],capture_output=True,timeout=15);assert p.returncode==0 and not p.stdout.strip()
  if abi in vm['ABIs']:
   row=vm['ABIs'][abi];assert row['artifact']==item and row['checks']==258 and row['actualReturnCode']==row['failures']==row['firstFailureCheck']==0 and row['externalCallStubs']==[]and not row['threadConcurrencyExecutedInVM']and not row['actualAndroidProcess']
  abirows.append({'abi':abi,'undefinedImportsIndependentlyChecked':0,'ARMInstructionVMChecks':258 if abi in vm['ABIs']else 0,'AndroidProcessExecuted':False})
 # Fresh members, noncopyable owner and retirement ordering close ID-restart
 # cache aliases without adding a global/static residency table.
 assert 'core::Queue queue_{};core::Producer producer_;uploads::Cache<CacheCapacity>cache_{};'in backend and 'Backend(const Backend&)=delete;Backend&operator=(const Backend&)=delete;'in backend
 assert backend.index('s.cache_.forgetProgram(binding.ticket.epoch,binding.program)')<backend.index('if(s.hooks_.retire)')
 owned=backend.split('static void owned(',1)[1].split('static void original(void*',1)[0]
 assert owned.index('sameBinding(s.locations_')<owned.index('s.hooks_.bind(')<owned.index('s.cache_.apply(')<owned.index('if(!s.lastResult_.drawReady())')<owned.index('s.hooks_.draw(')
 assert 's.writing_=binding;s.lastResult_=s.cache_.apply(key,packet,write,&s);s.writing_={};'in backend
 assert 'if(processing_)return false;processing_=true;const bool result=consumer_.processOne();processing_=false;'in backend
 assert 'if(!uploads::validKey(key)){answer.proof.linked=false;s.locations_[t.slot]={};}'in backend
 assert core.index('if(!entry.live||!entry.owned||!equal(entry.binding.ticket,t))')<core.index('const RangeResult validated=validateRange(')<core.index('sink_.ownedDraw(')
 assert 'producer_(queue_,policies,count),consumer_(queue_,policies,count,{this,build,retire,owned,original})'in backend
 driver=pin(A/'test_driver.cpp').decode();assert 'core::Producer(*q,core::QualifiedSources,core::QualifiedSourceCount)'in driver and 'old->create(100+n,v::QualifiedSources[n].candidate)==b::Submit::Rejected'in driver
 pin(Path(__file__));result={'schema':'rrp-V7-private-backend-independent-source-CPU-ARM-peer-v1','createdUTC':datetime.now(timezone.utc).isoformat(),'status':'passed-off-private-hooks-source-CPU-ARM-awaiting-combined-GPU','blockersForStatedControlledScope':[],'sourceBinding':pins,'qualifiedV7PoliciesIndependentlyMatched':12,'oldV6PolicyUnchangedAndRejectsV7':True,'freshQueueCoreAndCachePerBackend':True,'hostAuthorChecksSourceBound':258,'ABIs':abirows,'logicalUniformObjects':14,'floatLanes':48,'trustedHookContracts':['Supply the immutable12V7 policies from qualified_sources_v7.h; Backend is a generic constructor and does not hardcode a policy. Configured and source hash identity alone are not proof of actual program ownership.','Build hook must compile/link exact source,reflect14unique public vec3/vec4 locations,prove exclusive program/context ownership and accurately return LinkProof. False proofs remain outside this trusted API.','Every newly allocated unaccepted program must be cleaned by its allocating backend/hook; neither frozen core nor this wrapper has a general rejection cleanup callback. Internal invalid-location rejection can make a newly built result unowned,so hook must validate/clean locations before returning or otherwise retain cleanup responsibility. Never delete a foreign/already-owned duplicate.','Bind hook must establish actual current program and only make audited native writes disjoint from all14cached locations. Bind executes before every apply,including zero-write hits.','Write must report actual GL success and retain no pointer. Failed/interrupted residency routes original and must never issue a partial candidate draw. Original callback owns actual baseline restoration/rendering.','Same owner-context thread invokes processOne,hooks,cache invalidations and inspections. One producer owns producer methods/scopes. Public canDetach is owner-side acknowledgement only; join producer/API calls and release scopes before destruction.','New Backend construction creates fresh queue/cache/locations and cannot be copied. Reusing the old backend/cache across an actual context-owner restart is prohibited even if numeric IDs repeat.'],'reviewedOrdering':['Frozen consumer ticket/generation/epoch/source/actual-LinkProof/camera/range gates all execute before backend owned callback. Unsafe geometry routes original before bind even with zero lighting.','Location registry is matched by complete ProgramBinding,not slot alone. Rejected build entries may leave a registry snapshot,but unowned consumer state cannot reach owned/write.','Bind and fresh complete key precede cache apply. Missing registry/bind failure invalidate residency and route original; cache failure/refusal routes original and no draw hook.','Retire forgets cache program/context before deleting the private program. Core context transition retires every owned program and resets camera.','Nested backend pumps are refused before queue pop. Write-time invalidation interrupts cache before commit; no later lifecycle command is consumed mid-draw.','Fresh backend member ordering initializes queue before producer and consumer; immutable policies/hooks must outlive queued use. No static mutable backend/cache state exists in the header.'],'pendingDocumentationClarification':'The V6 rejected-LinkProof allocation cleanup obligation has been requested explicitly for new V7 documentation,including internal invalid-location rejection. This receipt preserves that obligation now; no automatic cleanup mechanism is claimed.','GLExecutedByThisPeer':False,'ADBUsed':False,'actualGame':False,'runtimeEnabled':False,'physicalPhone':False,'limits':['Source/build/binary-bound CPU and bounded ARM-instruction evidence only. Actual combined consumer+cache+V7 GL execution remains pending a separate raw receipt.','Frozen151fe core and3d4f cache are reused exactly; prior separate CPU/hostGPU/softwareAndroid proof scopes are referenced rather than relabelled as new combined execution.','No actual Game/RQ hooks,renderer camera/light/mesh/raster certificate producer,native fixed uniform IDs or production42lane core changes.','The backend cannot authenticate forged bounds,external uniform mutation,false hook proofs or source-string identity. Trusted owned callbacks must meet all contracts.','No physical mobile driver,TSAN,API concurrency beyond inherited SPSC contract,FPS,timing,thermal,battery or bandwidth claim.']}
 for name,digest in pins.items():assert sha((W/name).read_bytes())==digest
 target=R/'source-cpu-peer.json';assert not target.exists();target.write_text(json.dumps(result,indent=2)+'\n');print(json.dumps({'status':result['status'],'sha256':sha(target.read_bytes()),'pins':len(pins)}))
if __name__=='__main__':main()
