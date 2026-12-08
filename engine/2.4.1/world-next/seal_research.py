"""Hash the bounded research sources/reports; never touch a runtime or server."""
from pathlib import Path
import argparse,ast,datetime,hashlib,json
R=Path(__file__).resolve().parent;W=R.parents[2]
REPORTS={
 'reuse-inventory.json':'audit_reuse.py',
 'field-writer-candidates.json':'scan_field_writers.py',
 'local-writer-chains.json':'classify_writers.py',
 'atomic-subtract-scan.json':'scan_atomic_rewinds.py',
 'lifecycle-direct-calls.json':'scan_lifecycle_calls.py',
 'canonical-queue-refs.json':'scan_queue_refs.py',
 'anonymous-raster-helper-proof.json':'prove_anonymous_writer.py',
 'native-lifecycle-vm.json':'probe_lifecycle.py',
 'mp-startup-refinement.json':'refine_mp_patches.py',
 'epoch-model-report.json':'epoch_model.py',
 'native-join-boundary.json':'probe_join_boundary.py',
 'producer-payload-vm.json':'probe_producer_payload.py',
 'cpu-event-route-proof.json':'probe_event_route.py',
 'worker-tls-dispatch-vm.json':'probe_worker_tls.py',
 'rewind-before-post-vm.json':'probe_rewind_boundary.py',
 'alt-copy-cfg-proof.json':'prove_quad_cfg.py',
 'mp-ui-paths.json':'audit_mp_ui.py',
}
def sha(b):return hashlib.sha256(b).hexdigest()
def read(name):return json.loads((R/name).read_text('utf8'))
def pin(p):
 p=Path(p);raw=p.read_bytes();return {'path':p.relative_to(W).as_posix(),'bytes':len(raw),'sha256':sha(raw)}
def count_cases(d):
 groups=d['ABIs'].values()if isinstance(d['ABIs'],dict)else d['ABIs'];cases=[c for g in groups for c in g['cases']]
 assert all(c['passed']is True for c in cases);return len(cases)
def main():
 ap=argparse.ArgumentParser();ap.add_argument('--final',action='store_true');args=ap.parse_args()
 for p in R.glob('*.py'):ast.parse(p.read_text('utf8'))
 for report,source in REPORTS.items():assert read(report)['sourceSHA256']==sha((R/source).read_bytes()),'Stale report: '+report
 counts={name:count_cases(read(file))for name,file in{'lifecycle':'native-lifecycle-vm.json','joinBoundary':'native-join-boundary.json','producerPayload':'producer-payload-vm.json','eventRoute':'cpu-event-route-proof.json','workerTLSDispatch':'worker-tls-dispatch-vm.json','rewindBeforePost':'rewind-before-post-vm.json'}.items()}
 assert counts=={'lifecycle':16,'joinBoundary':6,'producerPayload':4,'eventRoute':4,'workerTLSDispatch':6,'rewindBeforePost':12}
 mp=read('mp-startup-refinement.json');assert sum(r['completed']for a in mp['ABIs']for r in a['routines'])==4
 model=read('epoch-model-report.json');assert model['passed']and model['checks']==17 and model['eventSchedules']==630 and model['functionalWorldPassProven']is False and model['defaultGPUAuthorizations']==0
 old=read('native-lifecycle-vm.json')
 for abi in old['ABIs']:
  aba=next(c for c in abi['cases']if c['name']=='LegalAllocatorReuseABA');assert aba['oldAndNewDrawPayloadEqual']and aba['KillLeavesGlobalDangling']
 files=[]
 for p in sorted(R.iterdir()):
  if p.name=='research-handoff.json':continue
  assert p.is_file()and not p.is_symlink()and p.suffix in('.py','.json','.txt'),'Unexpected research member'
  assert p.stat().st_size<=4*1024**2,'Unexpected large research member'
  files.append(pin(p))
 historical=W/'work/engine-upgrade-20261208/validation/world/observer-cpu-owned/report.json';hist=json.loads(historical.read_text('utf8'))
 assert hist['binarySHA256']=='06b9c453eecf528651936366f766839fdbe5735b8cc0a96ccf65c8a94f80bfa2'and hist['report']['passed']and len(hist['report']['checks'])==17
 out={
  'schema':'rrp-world-next-disabled-research-handoff-v1',
  'createdUTC':datetime.datetime.now(datetime.timezone.utc).isoformat(),
  'status':'frozen-research-only-production-disabled'if args.final else'review-ready-research-only-production-disabled',
  'finalFrozen':args.final,'productionVersion':'2.4.0','installedHooks':0,
  'productionBridgeEnabled':False,'productionNativeModifiedByThisResearch':False,
  'APKOrCacheModifiedByThisResearch':False,'physicalGameFrameProven':False,
  'javaSessionToGameWorkerIntegrationProven':False,'nativeDeliveryLeaseProven':False,
  'functionalWorldPassProven':False,
  'GamePins':{'arm64-v8a':'89b7cc2d546c76d974399ff2e3fc7912bd7b703532b8346bccc003f2b7135942','armeabi-v7a':'f0837bbbc850f984a78529e61f2f626adc20aa684b0a97dc8089db0efce91e17'},
  'newEvidence':{'nativeCPUVMcases':sum(counts.values()),'nativeCPUVMGroups':counts,'selectedMPRoutineExecutions':4,'metadataModelSafetyChecks':17,'metadataInterleavings':630,'metadataSelections':model['metadataSelections'],'GPUAuthorizationsWithoutLease':0,'note':'Counts are separate evidence classes; neither VM cases nor abstract model checks are real Game/GPU/phone frames.'},
  'concreteClosedSubpaths':[
   'All three known native atomic rewind sites (standaloneReset, immediateFlush, threadedworker), bothABIs, exact encoding family scanned across entire .text including dynsym gaps.',
   'Anonymous raster queue writer derived from three exported tail branches; ARM64entry241e10/1460B and ARM32entry1b053c/1212B, resolving all six unowned lifecycle callsites perABI.',
   '104 ARM64 /105 ARM32 directFlush callsites route through common PLT/GOT in this pinned Game. Zero direct standaloneReset/destructor calls; one Initialize and one Kill native caller each.',
   'Actual finite worker main/flushDrain/finishDrain dispatch rawLRs and native OS TLS set/get paths, with explicit fake pthread/GL boundaries.',
   'Exact PRE GraphicsFlushSemaphore Post after rewind and consumer return for mutex0/1 and flush/finish/both; finish-only Post is not a rewind.',
   'Fresh legal allocator-address-reuse fixture after peer correction: Initialize ->draw ->Kill ->Initialize ->draw; raw object/ring/payload fingerprint equal. This is not a proof of actual worker restart.',
   'Actual native OS_ThreadWait routes to pthread_join; failed-join controls show nativeKill still frees. Live valid joinability/success remains unproven.',
   'Native draw producer virtualSelect can itself call existingFlush before final draw packet; a pre-native epoch must span it.',
   'Native CPU path MainGameFunc ->DoGameState ->RsEventHandler ->AppEventHandler ->Idle plus finite event26 dispatch; not exclusive live thread ownership.',
   'ALT begin/end/4vertex callsites are outside intraprocedural cycles; callee/MP/live draw counts are not proved.'
  ],
  'blockingProofGaps':[
   {'name':'Java session owner versus native worker','detail':'Activity ->onContextCreated ->native EGL transfer ->RQ worker ->processFrame/present acknowledgement is not end-to-end verified. BeforeHUD requires the existing Java session ownerthread/context. Native TLS/dispatch identity does not prove that match. No autobootstrap or owner transfer was implemented.'},
   {'name':'Unlocked ready selection TOCTOU','detail':'ready selection ->unlock ->successful epoch recheck ->retire at same renderer session ->callback remains a counterexample without a genuine native physical-frame/context/lifetime lease. No finite recheck, boolean assertion, registry lock across GL or added wait closes it.'},
   {'name':'Normal Flush availability','detail':'The conservative single-epoch model clears published world tags before native worker drains them. Safety checks and zero callbacks do not establish a functional pass. A draining consumer epoch is only a future design contingent on actual rewind+serialization ownership.'},
   {'name':'Lifecycle and pointer-path closure','detail':'Exact native patterns and canonical GOT references are enumerated, but alternate plain/TLS/foreign writes, all post-load MP patches/callbacks, standalone exportedReset/destructor and lifecycle concurrency are not universally excluded. Unknown paths must remain failclosed.'},
   {'name':'Native join is conditional','detail':'NativeKill ignores pthread_join result. Need the actual valid/joinable graphics pthread, correct identity, successful join and no self-join/detach/concurrent kill/close; fixture stubs do not supply this.'},
   {'name':'Live mode and exact packet ownership','detail':'Ctor mode/mutex defaults1/1 and selected MP routines have no ctor writes; this is not all-MP runtime mode proof. Shader vtable callbacks and unknown writers invalidate inference of ownership from an after-return write pointer.'},
   {'name':'Physical ALT/HUD and MP callbacks','detail':'No actual Game world frame or source/destination FBO proof. MP RenderWare variables, draw-command callbacks, virtual methods and dynamic GLES resolution prevent inferring complete HUD order from an import list or CPU call name.'}
  ],
  'futureNonblockingBoundaryOnly':{
   'producer':'Observe existingFlush before original to close new publications, but preserve an explicitly draining consumer epoch only when native lease is proved.',
   'consumerRewind':'Observe exact PRE originalGraphicsFlushSemaphore Post after rewind; invalidate old consumer generation before producerwake. OriginalPost always once, no lock across native calls.',
   'lifecycle':'Before staticInitialize/Kill and standaloneReset/destructor paths, retire safely. Do not guess constructor/destructor ABI; ARM32 ctor returns this and caller consumesR0.',
   'delivery':'Only a genuine worker physical-frame/context lifetime lease may authorize callback outside registry mutex, with existing expectedSession+monotonicTicket ABI. Keep disabled otherwise.',
   'runtimeInstallationPermitted':False
  },
  'historicalObserverCPUOnly':{**pin(historical),'checks':17,'frames':100000,'commands':200000,'scope':'Frozen old world prototype on owned Android x86_64 CPU/stdthread only. Not current native reset/integration/lease qualification.'},
  'reportedPeerSummaryReview':{'reviewer':'miniapp_backend','reviewedProvisionalHandoffSHA256':'15563b032ff03bba891a3da429f88a50b0c1331e397b6d07bf0dd40e61bdebb4','mode':'Read-only source/report summary review; not execution or certification of all48 VM cases or630 model orders.','result':'No remaining concrete overclaim blocker in reviewed summary. Corrected fresh-VM ABA composition confirmed.','correctedABASourceSHA256':'69f83a2fa76880cb0810e60c4005d40c00fda3bbcf1cdeb7ec2928fa56fe3dfa'},
  'unchangedFrozenWorldHandoff':pin(W/'work/engine-upgrade-20261208/world/handoff.json'),
  'ABIAndStatusDocuments':['ABI-NOTES.txt','STATUS.txt'],
  'members':files,
 }
 (R/'research-handoff.json').write_text(json.dumps(out,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
 print(json.dumps({'status':out['status'],'members':len(files),'nativeCPUVMcases':sum(counts.values()),'sha256':sha((R/'research-handoff.json').read_bytes())}))
if __name__=='__main__':main()
