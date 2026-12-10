"""Independent source/contracts, exact build closure and64-entry model peer."""
from pathlib import Path
from datetime import datetime,timezone
import hashlib,json,re,struct,subprocess
R=Path(__file__).resolve().parent;N=R.parents[1];W=N.parents[1];A=N/'uniform-cache-v1';B=A/'build/r-f6d1e800'
BIN=Path('C:/Users/vladi/Documents/Codex/rrp-ndk-r27d/toolchains/llvm/prebuilt/windows-x86_64/bin')
def sha(b):return hashlib.sha256(b).hexdigest()
def main():
 pins={}
 def pin(path,expected=None,size=None):
  raw=path.read_bytes();actual=sha(raw);assert expected is None or actual==expected,(str(path),actual,expected);assert size is None or len(raw)==size;key=path.relative_to(W).as_posix();assert key not in pins or pins[key]==actual;pins[key]=actual;return raw
 def load(path,expected=None):return json.loads(pin(path,expected))
 def bindings(value):
  if isinstance(value,dict):
   if isinstance(value.get('path'),str)and isinstance(value.get('sha256'),str):pin(W/value['path'],value['sha256'],value.get('bytes'))
   for k,v in value.items():
    if k.startswith('work/')and isinstance(v,str)and re.fullmatch('[a-f0-9]{64}',v):pin(W/k,v)
    elif isinstance(v,(dict,list)):bindings(v)
  elif isinstance(value,list):
   for x in value:bindings(x)
 header=pin(A/'uniform_cache.h','3d4f78b1e9a00fc1baf969e8627c6b8a4d03c6e12030cbb0dc31f08d8d1700e1').decode()
 readme=pin(A/'README.md').decode();cpu=load(B/'report.json','9f63e98bc5d58f713f75bc21f035e8982025b8b476d3bd341d5f5e705eccbf88');vm=load(B/'native-vm.json');model=load(R/'model-probe.json','0c71fc198bf9ff4682dade43b30770469a5375fb0625fa4de4f2cbf32660fab7')
 assert cpu['status']==vm['status']==model['status']=='passed';bindings(cpu);bindings(vm);bindings(model)
 assert cpu['deterministic']['checks']==2303 and cpu['deterministic']['returnCode']==cpu['deterministic']['failures']==cpu['deterministic']['firstFailureCheck']==0
 assert cpu['deterministic']['cache64Bytes']==19568 and cpu['deterministic']['keyBytes']==104
 assert vm['buildReceiptSHA256']==sha((B/'report.json').read_bytes())and vm['runnerSHA256']==sha(pin(A/'run_native_vm.py'))
 for name,digest in cpu['sourceBinding'].items():
  snapshot=W/cpu['sourceSnapshot']/Path(name).relative_to('work/engine-night-20261210');pin(snapshot,digest)
 abirows=[]
 for abi,machine,cl in(('armeabi-v7a',40,1),('arm64-v8a',183,2),('x86_64',62,2)):
  entry=cpu['artifacts'][abi];binary=pin(W/entry['path'],entry['sha256'],entry['bytes']);assert binary[:4]==b'\x7fELF'and binary[4]==cl and struct.unpack_from('<H',binary,18)[0]==machine
  p=subprocess.run([str(BIN/'llvm-nm.exe'),'--undefined-only',str(W/entry['path'])],capture_output=True,timeout=15);assert p.returncode==0 and p.stdout.strip()==b'';assert pin(B/abi/'undefined.txt')==b''
  if abi in vm['ABIs']:
   row=vm['ABIs'][abi];assert row['artifact']==entry and row['status']=='passed'and row['actualReturnCode']==row['failures']==row['firstFailureCheck']==0 and row['checks']==2303
   assert row['syntheticMemoryBytes']==67108864 and row['instructionBoundPerCall']==20000000 and row['externalCallStubs']==[]and not row['threadConcurrencyExecutedInVM']and not row['actualAndroidProcess']
  abirows.append({'abi':abi,'machine':machine,'elfClass':cl,'undefinedImportsIndependentlyChecked':0,'ARMInstructionVMChecks':2303 if abi in vm['ABIs']else 0,'AndroidProcessExecuted':False})
 dll=pin(W/cpu['artifacts']['Windows']['path'],cpu['artifacts']['Windows']['sha256']);pe=struct.unpack_from('<I',dll,0x3c)[0];assert dll[pe:pe+4]==b'PE\0\0'and struct.unpack_from('<II',dll,pe+24+112+8)==(0,0)
 assert model['checks']==9859 and model['cacheCapacity']==64 and model['cacheBytes']==19568 and model['interleavedDrawReadyCalls']==400
 pin(R/'model_probe-wrong-span-v1.py')
 # Exact partition, independently read from frozen declaration, establishes
 # that dirty comparison/write spans cover each of48lanes exactly once.
 layout=pin(N/'lights/translation-research/proposal-v6/relative_snapshot.h').decode();objects=re.findall(r'\{"([A-Za-z0-9_]+)",(\d+),(\d+)\}',layout.split('RelativeUniformLayouts[14]={',1)[1].split('};',1)[0]);assert len(objects)==14
 lanes=[n for _,offset,count in objects for n in range(int(offset),int(offset)+int(count))];assert lanes==list(range(48))and all(int(count)in(3,4)for _,_,count in objects)
 # Ordered source invariants and all trusted caller boundaries, rather than
 # pretending that arithmetic packet equality establishes GL ownership.
 assert header.index('const Key stagedKey=key;const Packet staged=packet;')<header.index('if(!write||!validKey(stagedKey))')<header.index('if(!finitePacket(staged))')<header.index('Entry*entry=nullptr')<header.index('write(user,stagedKey.binding.program')
 assert header.index('if(applying_)')<header.index('const Key stagedKey=key;')
 assert header.index('if(entry)entry->valid=false;applying_=true;')<header.index('write(user,stagedKey.binding.program')<header.index('entry->packet=staged;entry->valid=true;')
 for token in ('if(interrupted_||mutation_!=token)','if(mutation_==~u64(0))serialExhausted_=true','if(serialExhausted_)entry=nullptr','Status::UncachedCapacity,writes,false','__builtin_bit_cast(u32,entry->packet.values','if(k.locations[i]==k.locations[j])return false','k.context!=t.epoch','Cache(const Cache&)=delete','Cache&operator=(const Cache&)=delete'):assert token in header
 for token in ('MUST bind the intended GL program before apply AND draw','Every\nunknown/external GL uniform mutation','ONE context thread','new cache is\nconstructed','No callback may retain a pointer','committed == false','known native matrix/material'):
  assert token.lower()in readme.lower(),token
 pin(Path(__file__))
 for name,digest in pins.items():assert sha((W/name).read_bytes())==digest
 result={'schema':'rrp-uniform-cache-independent-source-CPU-ARM-peer-v1','createdUTC':datetime.now(timezone.utc).isoformat(),'status':'passed-off-private-context-owner-CPU-scope-awaiting-GPU-seal','blockersForStatedScope':[],'sourceBinding':pins,'defaultCapacity':64,'cacheBytes':19568,'logicalObjects':14,'floatLanes':48,'spanPartitionExact':[{'name':name,'offset':int(offset),'components':int(count)}for name,offset,count in objects],'hostAuthorDeterministicChecksSourceBound':2303,'independent64EntryResidencyModelChecks':9859,'interleavedIndependentDrawReadyCalls':400,'ABIs':abirows,'WindowsImportsIndependentlyChecked':0,'trustedOwnerContracts':['Cache is non-atomic and accessed by exactly one context-owning private-program thread. All external invalidations must be marshalled and ordered there. No cross-thread API claim.','Actual current GL program must be bound before apply and draw even when apply performs zero callbacks. drawReady means residency only, and committed=false may still be a successful capacity fallback.','Key identity includes ticket object/generation/epoch/slot, source ID, GLuint, context and all14unique reflected locations. It does not itself authorize a ticket/source/live program or verify actual reflection types.','Known native uniform writes may preserve cache only after proving disjoint actual locations; every unknown/external mutation,relink or location/context change must invalidate.','A fresh backend/context owner must construct a fresh cache, even when restarted numeric epoch/generation/ticket/GLuint values repeat. Persisting a cache across that restart can return a false hit.','Write must report actual operation success, retain no staged pointer, and candidate draw must be skipped on failure/interruption. No rollback of already issued GL operations exists.'],'sourceInvariants':['Input key/48floatpacket copied and finite/key validated before any callback. Every logical object is compared bitwise, retaining signed-zero differences.','Entry becomes cold before writes and commits the whole staged packet only after every required write succeeds and mutation/reentrancy tokens remain stable.','Reentrant apply is refused and invalidates outer state; owner-thread invalidation/forget inside a callback interrupts the outer upload before commit.','GLuint aliases sharing context but differing identity are discarded. Full capacity issues all14objects without evicting other resident programs.','Serial exhaustion permanently bypasses caching and writes all14objects; unsigned diagnostic counters are not synchronization or ownership.'],'explicitFailureWitnesses':['Outside mutation without invalidate causes an intentional zero-write false residency hit in the independent model. This confirms exclusive-owner contract, not universal mutation detection.','The first independent model accidentally used a three-component MaterialDiffuse span and wrong subsequent offsets. It failed before completing the first packet; the wrong-span script is preserved. Corrected14spans cover all48lanes exactly and the same frozen core passes9859checks.'],'nativeVMMetadataClarification':'The ARMVM receipt contains a copied final scope phrase about a separate host two-thread proof. This cache test source and build explicitly claim context-thread-only, multithreadClaim=false, TSAN=false; no cache concurrency result is inferred from that phrase.','GLExecutedByThisPeer':False,'ADBUsed':False,'actualGame':False,'runtimeEnabled':False,'physicalPhone':False,'limits':['Source/build/raw CPU/ARM-instruction reports plus one independent hardware-callback residency model. Actual GL driver binding/uploads/reflection/pixels await a separate immutable GPU report.','ARMVM uses bounded synthetic memory/instructions and zero imports. It is not an Android process,physical CPU/GPU,queue concurrency test or performance measurement.','The model deliberately uses arbitrary finite packet bits to test residency without drawing. Canonical mask/range/source admission remains the real consumer responsibility.','The old V6 source policy,typed consumer and production246files are frozen. No V7 backend or live Game source routing is activated by this cache header.','19568bytes/zero or reduced upload callback counts do not establish FPS,thermal,battery or bandwidth gains.']}
 target=R/'source-cpu-peer.json';assert not target.exists();target.write_text(json.dumps(result,indent=2)+'\n');print(json.dumps({'status':result['status'],'sha256':sha(target.read_bytes()),'pins':len(pins)}))
if __name__=='__main__':main()
