"""Independent RO V6 lifecycle/thread/GL evidence review; no GPU/ADB rerun."""
from pathlib import Path
from datetime import datetime,timezone
import ast,hashlib,json,re
import numpy as np
R=Path(__file__).resolve().parent;N=R.parents[1];W=N.parents[1];T=N/'light-transport-v6';A=T/'android';O=A/'result-c7017d7b91cb'

def sha(b):return hashlib.sha256(b).hexdigest()

def main():
 pins={};states={};artifacts={};external_toolchain={}
 def pin(p,expected=None,size=None):
  p=p.resolve()
  if not p.is_relative_to(W):
   assert p.is_relative_to(Path('C:/Users/vladi/Documents/Codex/rrp-ndk-r27d')),str(p)
   data=p.read_bytes();actual=sha(data);assert expected is None or actual==expected;assert size is None or len(data)==size;external_toolchain[str(p)]={'sha256':actual,'bytes':len(data)};return actual
  key=p.relative_to(W).as_posix();s=p.stat();stamp=(s.st_size,s.st_mtime_ns,s.st_ctime_ns)
  if key in pins:assert states[key]==stamp;h=pins[key]
  else:
   digest=hashlib.sha256()
   with p.open('rb')as f:
    for b in iter(lambda:f.read(1024**2),b''):digest.update(b)
   h=digest.hexdigest();pins[key]=h;states[key]=stamp
  assert expected is None or h==expected,(key,h,expected);assert size is None or s.st_size==size;return h
 def read(p,expected=None):pin(p,expected);assert p.stat().st_size<16*1024**2;return p.read_bytes()
 def load(p,expected=None):return json.loads(read(p,expected))
 def binding(p):return {'path':p.relative_to(W).as_posix(),'sha256':pin(p),'bytes':p.stat().st_size}
 def check(value):
  if isinstance(value,dict):
   if isinstance(value.get('path'),str)and isinstance(value.get('sha256'),str):pin(W/value['path'],value['sha256'],value.get('bytes'))
   for key,item in value.items():
    if key.startswith(('work/','outputs/'))and isinstance(item,str)and re.fullmatch('[a-f0-9]{64}',item):pin(W/key,item)
    elif isinstance(item,(dict,list)):check(item)
  elif isinstance(value,list):
   for item in value:check(item)
 seal=load(T/'component-proof.json','6fa65f8ee2bd4f9ab8591ea0c35be4aa773a9848a6f1e1a24f1c19873249824b');assert seal['status']=='passed-scoped-engine-owned-V6-OFF';check(seal)
 evidence={}
 for key,row in seal['evidence'].items():
  p=W/row['path'];d=load(p,row['sha256']);check(d);evidence[key]=d;artifacts[key]=binding(p)
 cpu=evidence['actualHostAndThreeABICompile'];vm=evidence['actualARMInstructionVM'];host=evidence['actualOwnedHostGPU'];execution=evidence['actualNativeThreadAndroidSoftwareGLES2'];ranges=evidence['conditionalRangeAdmission']
 assert cpu['status']==vm['status']==host['status']==execution['status']=='passed';assert cpu['deterministic']['checks']==1304 and cpu['deterministic']['failures']==0
 assert cpu['concurrency']['CXXProduced']==cpu['concurrency']['CXXConsumed']==200000 and cpu['concurrency']['CXXOrderOrPayloadErrors']==0 and cpu['concurrency']['threadsClosed']
 assert set(vm['ABIs'])=={'armeabi-v7a','arm64-v8a'}and all(x['checks']==1304 and x['failures']==0 and not x['threadConcurrencyExecutedInVM']and not x['externalCallStubs']for x in vm['ABIs'].values())
 assert host['ownedDraws']==29 and host['uniformFloatReadbackComparisons']==1392 and len(host['nativeExactCases'])==39 and host['actualSourcePoliciesLinked']==list(range(1,13))
 core=read(T/'light_transport_v6.h','151fe3867a52844f2a2d01b59a957488f1c76d423d252a32c14310de6ea9d2de').decode();bounded=read(N/'light-transport/bounded_storage.h','1b81de6815e00424f12d3379f25ab6eef676c0ebd2c1c57ab1bf7f3afe1d42b2').decode();base=read(N/'light-transport/light_transport.h','dcb64ea67356974ecefa2555a3da69130e88b609c6ef52ca00f3d32a0eb02fd6').decode()
 generator=read(T/'derive_core.py').decode();tree=ast.parse(generator);mainfn=next(n for n in tree.body if isinstance(n,ast.FunctionDef)and n.name=='main');derived=base[base.index('struct ProducerEntry'):];delta=[];top=None
 for node in mainfn.body:
  if isinstance(node,ast.Expr)and isinstance(node.value,ast.Call)and isinstance(node.value.func,ast.Name)and node.value.func.id=='replace':
   old,new=map(ast.literal_eval,node.value.args);assert derived.count(old)==1;derived=derived.replace(old,new);delta.append([old,new])
  if isinstance(node,ast.Assign)and any(isinstance(t,ast.Name)and t.id=='top'for t in node.targets):top=ast.literal_eval(node.value)
 assert top and (top+derived).replace('\r\n','\n')==core.replace('\r\n','\n')
 assert bounded.index('slots_[head&(Capacity-1)]=packet;')<bounded.index('head_.release(head+1)')
 assert bounded.index('packet=slots_[tail&(Capacity-1)];')<bounded.index('tail_.release(tail+1)')
 assert 'head_.relaxed(),tail=tail_.acquire()'in bounded and 'tail_.relaxed(),head=head_.acquire()'in bounded
 for contract in('scopes_[depth_-1].epoch!=epoch_','camera.serial<=camera_.serial','camera.frame<camera_.frame','command.draw.submission=submission;command.draw.camera=camera_',
                  'if(!equalCamera(draw.camera,camera_))','if(submission.range.drawId!=draw.drawId)','if(!validated.accepted)',
                  'if(processing_)return false;Command command{};if(!queue_.pop(command))return false;',
                  'bool canDetach()const noexcept{return quiesced_&&ownedCount()==0&&queue_.empty();}'):
  assert contract in core
 assert core.index('if(!equalCamera(draw.camera,camera_))')<core.index('const RangeResult validated=validateRange(')<core.index('if(!validated.accepted)')<core.index('if(sink_.ownedDraw)sink_.ownedDraw(')
 assert not any(token in core for token in('glUseProgram','glUniform','glDraw','std::thread','new('))
 policy=load(T/'source-policy.json','2ddfb4923705bd636602061124c11fff098d5d1cd0d2eb0c082aa2ee37241c09');manifest=load(N/'lights/translation-research/proposal-v6/spot-prototype-v6-manifest.json','554b5cf51354eaef8931f1a7aac746ff90235aa9627acebc35d827e8a1ab23d7');header=read(T/'qualified_sources_v6.h').decode();literal=re.findall(r'\{(\d+),\{digest\("([a-f0-9]{64})"\),digest\("([a-f0-9]{64})"\)\},\{digest\("([a-f0-9]{64})"\),digest\("([a-f0-9]{64})"\)\}\},',header)
 assert len(literal)==len(policy['profiles'])==len(manifest['profiles'])==12
 for i,(p,m,encoded)in enumerate(zip(policy['profiles'],manifest['profiles'],literal),1):
  assert p['id']==i and p['candidate']==m['candidate']and p['baseline']==m['native'];assert encoded==(str(i),m['candidate']['vertex']['sha256'],m['candidate']['fragment']['sha256'],m['native']['vertex']['sha256'],m['native']['fragment']['sha256'])
  check([p['candidate'],p['baseline']])
 range_header=read(N/'lights/translation-research/proposal-v6/range-contract-v1/range_snapshot.h','549e701e5f95e0372b3cffd013e2d04719ce7f665e57f798519f070c1115a5a6').decode();assert 'Merely filling this POD does NOT establish truth' in range_header
 actual=load(O/'report.json',execution['actualReportSHA256']);stdout=read(O/'stdout.txt',execution['rawStdoutSHA256']);assert [json.loads(line)for line in stdout.splitlines()if line.startswith(b'{')]==[actual];assert read(O/'stderr.txt',execution['rawStderrSHA256'])==b''
 build=load(W/execution['buildReceiptPath'],execution['buildReceiptSHA256']);check(build);binary=read(W/execution['fixture']['path'],execution['fixture']['sha256']);assert len(binary)==1334488 and execution['fixture']==build['artifact']
 assert actual['passed']and not actual['failures']and actual['checks']==6127 and actual['producerChecks']==252 and actual['producerFailures']==actual['producerFirstFailure']==0
 assert all(actual[k]for k in('twoNativeThreads','producerThreadClosed','allGLOnConsumerThread','ownedContextClosed','componentCanDetach'))
 assert actual['ownedDraws']==33 and actual['uniformUploads']==33*14==462 and actual['uniformFloatReadbackComparisons']==33*48==1584
 assert actual['originalDraws']==21 and actual['nativeRGBAExactComparisons']==38 and actual['zero48NativeExactDraws']==17 and actual['activeLightingWitnesses']==16
 assert actual['wholeImageAlphaExactDraws']==33 and actual['unsafeRangeOriginalRoutes']==15 and actual['staleCameraOriginalRoutes']==1
 assert actual['linkedSourceProfiles']==12 and actual['actualFailedLinks']==actual['wrongSourceHashRejectedBeforeCompile']==actual['duplicateActiveHandleProofsRejected']==1
 assert actual['actualGLVersion']=='OpenGL ES 2.0 (OpenGL ES 3.0 SwiftShader 4.0.0.1)'and not actual['actualEGLContextLossTested']and not actual['rangeCertificateProducerImplemented']and not actual['actualGame']
 assert execution['serial']=='emulator-5610'and execution['adbPort']==5062 and execution['AVDName']=='RussiaEngineEvening20261208'
 assert all(execution[k]for k in('remoteSHA256VerifiedBeforeAfter','AVDConfigurationUnchanged','canonical246InputsUnchanged','fourPackageSetUnchanged','mainClientStoppedBeforeAfter','mainClientPIDEmptyBeforeAfter'))
 assert all(execution[k]is False for k in('agentChangedAdbdRoot','AndroidPackageInstalled','ActivityStarted','InstalledMainClientAPKOrPrivateDataRead','User5580Touched','actualGame','nativeGameQueueIntegrationProven','physicalGPU','rangeCertificateProducerImplemented'))
 canonical=load(O/'canonical246-inputs-before-after.json',execution['canonical246InputsReceiptSHA256']);assert canonical['unchanged']and len(canonical['sourceBinding'])==1278;check(canonical)
 for label in('before','after'):
  data=read(O/('main-package-'+label+'.txt'));assert sha(data)==execution['packages'+label.title()]['packageDumpSHA256'];assert re.search(rb'User 0:.*stopped=true',data)
 assert sorted(read(O/'packages-before.txt').splitlines())==sorted(read(O/'packages-after.txt').splitlines())
 body=read(A/'fixture_body.inc').decode().replace('\r\n','\n');history=load(A/'history-v1/derivation.json');assert not history['V1WasExecuted']and not history['coreRangeShaderChanges'];old_build=load(A/'history-v1/build-report.json',history['V1BuildReceiptSHA256']);pin(A/'history-v1/consumer-fixture-x86_64',history['V1ArtifactSHA256'])
 for path,digest in old_build['sourceBinding'].items():
  mapped=history['V1SnapshotMapping'].get(path);pin(W/mapped['snapshot']if mapped else W/path,digest)
 old_body=read(A/'history-v1/source/fixture_body.inc',history['oldBodySHA256']).decode().replace('\r\n','\n');fixed=old_body.replace('class Worker{\n std::mutex','class Worker{\npublic:\n std::thread::id id{};\nprivate:\n std::mutex').replace('public:\n std::thread::id id{};\n Worker()','public:\n Worker()');assert fixed==body;assert body.index('std::thread::id id{};')<body.index('std::mutex mutex_')<body.index('std::thread thread_;')
 assert execution['fixture']['sha256']!=history['V1ArtifactSHA256']and sha(read(A/'fixture_body.inc'))==history['newBodySHA256']
 assert 'worker.close();'in body and body.index('worker.close();')<body.index('h.closePrograms();')
 embedded=re.findall(r'R"RRPCONSUMER\((.*?)\)RRPCONSUMER"',read(A/'embedded_sources.h').decode(),re.S);assert len(embedded)==48;cursor=0
 for p in policy['profiles']:
  for kind in('candidate','baseline'):
   for stage in('vertex','fragment'):
    b=p[kind][stage];raw=read(W/b['path'],b['sha256']);assert embedded[cursor].encode()==raw and raw in binary;cursor+=1
 events=actual['events'];owned=[e for e in events if e['kind']=='owned'];original=[e for e in events if e['kind']=='original'];builds=[e for e in events if e['kind']=='build']
 assert len(owned)==33 and all(e['newUniformCalls']==14 and e['alphaExact']for e in owned);assert sum(e['zero48']for e in owned)==17
 assert len(original)==21 and all(e['newUniformCalls']==0 for e in original);assert {e['source']for e in builds}==set(range(1,13))
 for token in('added==expected','meta(p,false)==meta(h.native(policy.id),false)','actual48uniformreadbacksbitwise','originalcallbackzeroV6uniformcalls','safeoffHUDfreshzero48nativeRGBAexact','unsafeDisabledWorldHUDrouteoriginalbeforeV6upload','immutablecopiedmatrixandlightsnotpostenqueuemutations'):
  assert token in body
 helper=load(A/'helper-bounds.json');vertices=np.asarray(helper['vertices'],np.float32);assert sha(vertices.tobytes())==helper['meshSHA256']==build['meshSHA256'];certificate_rows=[]
 def orient(a,b,c):return float((b[0]-a[0])*(c[1]-a[1])-(b[1]-a[1])*(c[0]-a[0]))
 for cert in helper['rasterCertificates']:
  tr=np.asarray(cert['objectTranslation'],np.float32);world=np.asarray(vertices[:,:3]+tr,np.float32);screen=np.asarray(world-tr,np.float32)[:,:2].astype(float);assert np.array_equal(screen,cert['uploadedFloat32ScreenVertices']);area=orient(*screen);maximum=1.;covered=0
  def weights(x,y):
   target=np.array([2*(x+.5)/64-1,2*(y+.5)/64-1]);return np.array([orient(target,screen[1],screen[2]),orient(screen[0],target,screen[2]),orient(screen[0],screen[1],target)])/area
  for y in range(64):
   for x in range(64):
    if weights(x,y).min()<0:continue
    covered+=1
    for hx in(x//2*2,x//2*2+1):
     for hy in(y//2*2,y//2*2+1):maximum=max(maximum,float(np.abs(weights(hx,hy)).sum()))
  assert covered==cert['coveredSamples']==1210 and abs(maximum-cert['helperScreenBarycentricL1MaximumDouble'])<1e-12 and maximum<cert['suppliedCertificateBound']==2.
  certificate_rows.append({'translation':tr.tolist(),'coveredSamples':covered,'independentHelperBarycentricL1Max':maximum,'suppliedCertificateBound':2.,'clipW':1.})
 readme=read(T/'README.md').decode()
 for text in('not retained','not join','test injection','forged bound','outside the 48 lanes'):
  assert text in readme
 pin(Path(__file__));artifacts.update(component=binding(T/'component-proof.json'),androidBuild=binding(A/'build-report.json'),androidRawReport=binding(O/'report.json'),workerV1V2Derivation=binding(A/'history-v1/derivation.json'))
 findings=[{'kind':'trusted-callback-ownership','detail':'A rejected LinkProof.program is deliberately not retired by Consumer because it can be foreign or duplicate. Backend owns cleanup of newly unaccepted GL resources and must not destroy an already-owned duplicate. Controlled test sinks follow this contract; general cleanup is not automated.'},
 {'kind':'trusted-renderer-certificate','detail':'Current camera serial/ticket/frame/mesh/raster values are ordered immutable PODs. Their internal consistency and strict ranges do not prove actual Game draw/camera/geometry ownership. Real certificate producer and immediate use remain absent.'},
 {'kind':'caller-lifetime','detail':'Only first pending control is retained; later DeferredControl intents require retry. processOne is the only integration ingress. canDetach is consumer-local ACK, not producer join or callback/scope lifetime termination.'}]
 result={'schema':'rrp-V6-owned-light-component-independent-peer-v1','createdUTC':datetime.now(timezone.utc).isoformat(),'status':'passed-scoped-OFF-component-with-explicit-caller-contracts','blockersForStatedScope':[],'sourceBinding':pins,'artifactBinding':artifacts,'checks':{'exactASTLiteralV4ToV6CoreDerivation':True,'boundedCoreReplacementCount':len(delta),'frozenSPSCStorageUnchanged':True,'exactSourcePolicies':12,'embeddedAndroidSourceStagesCheckedInHeaderAndELF':48,'hostCPUDeterministicChecks':1304,'hostConcurrentPackets':200000,'ARM32VMChecks':1304,'ARM64VMChecks':1304,'hostOwnedDraws':29,'hostUniformReadbacks':1392,'hostNativeRGBAExactCases':39,'AndroidConsumerChecks':6127,'AndroidProducerChecks':252,'AndroidOwnedDraws':33,'AndroidOriginalCallbacksWithoutV6UniformWrites':21,'AndroidUniformLaneReadbacks':1584,'AndroidNativeRGBAExactComparisons':38,'AndroidUnsafeRangeRoutesOriginal':15,'canonical246FilesIndependentlyRehashed':1278,'workerV1InitRacePreservedUnexecuted':True,'workerV2DeclarationOrderCorrect':True,'noADBOrGPURerunByPeer':True},'independentControlledHelperCertificates':certificate_rows,'findings':findings,'actualAndroidSoftwareES2':True,'actualHostGPUES3Evidence':True,'actualAndroidES3Qualified':False,'actualGame':False,'nativeGameQueueCompatibilityProven':False,'rangeCertificateProducerImplemented':False,'physicalPhone':False,'runtimeEnabled':False,'production246Changed':False,'limits':['Source/build/binary/raw-event review only. Actual host/ARMVM/Android tests retain their separate scopes; no new tests or ADB/GL execution were performed.','SPSC release/acquire edges publish complete value copies and release slots only after consumer copies. Exactly one producer and one consumer are mandatory. Modulo cursor correctness follows bounded occupancy; no4billion-packet wrap or TSAN run is claimed.','Source and link/metadata/current-context/exclusive ownership proofs come from trusted consumer-thread callbacks. Rejected programs cannot safely be deleted by the generic consumer; backend cleanup remains its obligation.','Android truly uses two native threads with allGL on the consumer. Its blocking worker jobs establish fixture ordering; the200kconcurrent stress is a separate hostCPU proof, not an Android contention benchmark.','WorkerV1was preserved before execution after an initialization-order race was found. V2constructs id/mutex/CV/job/flags before thread_, joins before GL teardown and outlives all worker-visible state. Only the V2binary is bound by the actual execution receipt.','Fallback original callback performs ordinary native rendering and therefore may make nativeGLcalls. The proven zero-call claim concerns newV6uniform writes/payload, not allGLcalls or repair of unsafe native assets.','Context epoch revocation/program reuse is logical within the owned context. ActualEGLcontext destruction/recreation, nativeRQ integration, real mesh/raster certificate production, phones and FPS remain unproven.','Controlled helper bounds were independently recomputed for the two affine triangle cases. Range certificate truth and safe nativeAlphaModulate/texture/view/projection/fog remain external integration obligations.']}
 for path,state in states.items():
  s=(W/path).stat();assert(s.st_size,s.st_mtime_ns,s.st_ctime_ns)==state
 target=R/'peer-review.json';assert not target.exists();target.write_text(json.dumps(result,indent=2)+'\n');print(json.dumps({'status':result['status'],'receipt':binding(target),'checkedPolicies':12,'checkedCanonicalFiles':1278,'sourcePins':len(pins)}))
if __name__=='__main__':main()
