"""Read-only postfreeze hotpath audit; no runtime edit, VM rerun, GL or APK buffers."""
from pathlib import Path
from datetime import datetime,timezone
import hashlib,json
R=Path(__file__).resolve().parents[1];W=R.parents[1]
def sha(p):
 h=hashlib.sha256()
 with p.open('rb') as f:
  for b in iter(lambda:f.read(1048576),b''):h.update(b)
 return h.hexdigest()
def bind(p):return {'path':p.relative_to(W).as_posix(),'sha256':sha(p),'bytes':p.stat().st_size}
def main():
 p=R/'validation/postfreeze-sampler-audit.json';assert not p.exists()
 bridge=R/'sampler-bridge/sampler_bridge.cpp';core=R/'sampler/sampler_core.cpp'
 assert sha(bridge)=='1d53952b1d4e5af4a4c43237263d8810005ad4b3b783f7c357d72e6f2ba2091d'
 assert sha(core)=='245b3b0e4a2eeb19c19a32f9e1ae9443354f33fbfa660da19de03c26ae21123f'
 transport=json.loads((R/'sampler-bridge/transport-vm.json').read_text('utf8'))
 rows={}
 for abi,data in transport['ABIs'].items():
  examples=[r for r in data['cases'] if any(e['call']=='glTexParameteri' and e['args'][1]==0x2801 for e in r['GLCalls'])]
  assert examples
  for row in examples:
   calls=[e for e in row['GLCalls'] if e['call']=='glTexParameteri']
   assert calls[-1]['args']==[0xde1,0x2800,0x2601]
   assert int(calls[-1]['nativeLR'],16)&~1!=int(data['minimumCallReturnRVA'],16)
  rows[abi]={'canonicalMinimumReturnPC':data['minimumCallReturnRVA'],
   'minimumThenForeignMAGExamples':len(examples),'cachedFrequencyEvidence':data['frequency'],
   'initialTextureModeCache':data['nativeCreation']}
 names=['sampler/sampler_core.h','sampler/sampler_core.cpp','sampler-bridge/sampler_bridge.cpp',
  'sampler-bridge/sampler_bridge.h','sampler-bridge/publish_guard.h','sampler-bridge/bridge_platform.h',
  'sampler-bridge/sampler_dispatch.h','sampler-bridge/probe_transport.py','integration/scene_dispatch.cpp','build_scene.py']
 sources={(R/n).relative_to(W).as_posix():sha(R/n)for n in names}
 sources[Path(__file__).resolve().relative_to(W).as_posix()]=sha(Path(__file__))
 result={'schema':'rrp-243-postfreeze-sampler-audit-v1','status':'passed-with-diagnostic-limitation',
  'createdUTC':datetime.now(timezone.utc).isoformat(),
  'scope':'Read-only exact frozen source and existing native CPU transport/adapter evidence audit of sampler hotpath costs, ARM calling convention and publication; no repeated VM/GL/installation tests.',
  'sourceBinding':sources,'artifactBinding':{n:bind(R/n)for n in('sampler-bridge/transport-vm.json','sampler-bridge/adapter-vm.json','sampler-bridge/native-inventory.json','build/scene-build-report.json','validation/qualification/sampler-bridge-independent-qualification.json')},
  'novelFunctionalBlockerFound':False,'runtimeModified':False,'qaOrSealsModified':False,
  'diagnosticFinding':{'severity':'diagnostic-nonblocking','field':'lastCoreReason',
   'behavior':'The native consumer follows its qualified MIN call with MAG=LINEAR through the same Game glTexParameteri slot at a different caller PC. Passthrough writes Ineligible into lastCoreReason, usually hiding the immediately preceding Applied/MissingExtension/etc result.',
   'evidence':rows,'effect':'Filtering and original forwarding remain unchanged. Applied/skipped/ownershipFailures counters remain primary; lastCoreReason describes the latest hook entry, not the latest qualified MIN attempt.',
   'decision':'Parent accepted as documented limitation; no frozen runtime edit.'},
  'hotpathCostModel':{'method':'Source path enumeration, consistent with existing compiled adapter extraQueries=7 on eligible ES3; not timing measurements.',
   'eligibleES3':{'originalParameteriCalls':1,'eglCurrentContextCalls':1,'additionalGLReadQueries':6,'additionalGLWritesWhenBelowTarget':1,'additionalGLWritesWhenAlreadySufficient':0},
   'eligibleES2SyntheticOnly':{'originalParameteriCalls':1,'eglCurrentContextCalls':1,'additionalGLReadQueries':5,'additionalGLWritesAtMost':1},
   'ownedMetadataChecksPerEligibleAttempt':{'fullConsumerBytesCompared':{'armeabi-v7a':160,'arm64-v8a':220},'ownedAndRelatedGOTAtomicReads':4},
   'perEventCPUWork':'Version parsing and up to two bounded passes over the extension string, plus atomic counters and TLS lookup. No capability/texture-ID cache, registry lock, file I/O, module hashing, explicit bind, or glGetError in the qualified hook path.',
   'costRisk':'Driver queries may have nontrivial vendor-dependent cost; native same-object mode cache suppresses controlled repeated commands, but no actual material distribution/frame frequency or CPU/GPU timing is measured.',
   'disabledForeignPath':'Original still runs once, with metadata/counter/TLS overhead. Resident forwarding after disable is deliberately not zero-cost. First thread-local access may require runtime TLS allocation, which the VM explicitly stubs.'},
  'ABIAndPublicationReview':['ARM32 canonical return-PC removes Thumb bit; ARM64 return-PC is exact. Existing actual compiled-hook VM tests execute typed integer forwarding and TLS recursion on both ABIs.',
   'Static ARM32 core disassembly passes glTexParameterf float bits in r2 under Android base AAPCS; ARM64 uses s0 with target/pname w0/w1. Same typed C++ function-pointer signature is retained in the final build.',
   'Inactive entry reads neither minimumReturn nor immutable API; passthrough uses atomic-acquired original. Active release/acquire publishes immutable metadata before qualified reads.',
   'GOT compare-exchange only publishes or rolls back its own pointer; original is prepared before publication. A failed restoration remains explicit and a once-observed wrapper is never reinitialized.',
   'The native ELF/PLT boundary is not a formal arbitrary weak-memory or foreign-writer exclusion proof; module lifetime and conforming resident driver assumptions remain explicit.'],
  'functionalLimits':['Texture state is changed only on eligible native MIN events; creation/cache suppression or later native anisotropy commands can prevent or overwrite a requested value. This is not a per-frame universal 4x enforcement.',
   'Texture anisotropy persists through nonmip filters and disable. Scratch-unit sampler guard says nothing about sampler objects subsequently bound on draw units; no UI/HUD role exclusion is claimed.'],
  'limits':['No VM rerun, actual Android/ES2 driver, Game hook activation, physical phone, FPS, latency or live production workload was tested in this audit.',
   'Static disassembly observation is ABI evidence, not execution against an Android driver; existing driver and native VM receipts retain their separate scopes.']}
 assert all(sha(W/path)==pin for path,pin in sources.items())
 p.write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n','utf8')
 print(json.dumps(bind(p)))
if __name__=='__main__':main()
