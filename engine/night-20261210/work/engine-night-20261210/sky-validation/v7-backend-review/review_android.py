"""Independent combined V7/backend/cache software Android provenance/math peer."""
from pathlib import Path
from datetime import datetime,timezone
import ast,hashlib,json,math,re,sys
import numpy as np
sys.dont_write_bytecode=True
R=Path(__file__).resolve().parent;N=R.parents[1];W=N.parents[1];A=N/'light-transport-v7/android';OUT=A/'result-62b915120c69'
def sha(b):return hashlib.sha256(b).hexdigest()
def initializer(value):
 t=value.strip().removesuffix(';').replace('{','[').replace('}',']');t=re.sub(r'(?<=[\d.])f\b','',t);return ast.literal_eval(t)
def main():
 pins={};states={}
 def pin(path,expected=None,size=None):
  path=path.resolve();assert path.is_relative_to(W);key=path.relative_to(W).as_posix();st=path.stat();state=(st.st_size,st.st_mtime_ns,st.st_ctime_ns)
  if key in pins:assert states[key]==state;h=pins[key]
  else:
   obj=hashlib.sha256()
   with path.open('rb')as f:
    for block in iter(lambda:f.read(1024**2),b''):obj.update(block)
   h=obj.hexdigest();pins[key]=h;states[key]=state
  assert expected is None or h==expected,(key,h,expected);assert size is None or st.st_size==size;return h
 def read(path,expected=None):pin(path,expected);assert path.stat().st_size<5*1024**2;return path.read_bytes()
 def load(path,expected=None):return json.loads(read(path,expected))
 def bindings(v):
  if isinstance(v,dict):
   if isinstance(v.get('path'),str)and isinstance(v.get('sha256'),str):pin(W/v['path'],v['sha256'],v.get('bytes'))
   for k,x in v.items():
    if k.startswith(('work/','outputs/'))and isinstance(x,str)and re.fullmatch('[a-f0-9]{64}',x):pin(W/k,x)
    elif isinstance(x,(dict,list)):bindings(x)
  elif isinstance(v,list):
   for x in v:bindings(x)
 execution=load(OUT/'execution-receipt.json','6ba7b27635e01db737c15ec9f5d80742adfa80d19b41a312dee7f34b2c191b11');build=load(A/'build-report.json','143a5e293ccf7442d9572068b5119e0d8b2b2c58ab3a1ef49e82ba574cd36587');bindings(build);bindings(execution)
 assert execution['status']=='passed'and execution['exitCode']==0 and execution['fixture']==build['artifact']and execution['buildReceiptSHA256']==pin(W/execution['buildReceiptPath'])
 binary=read(W/build['artifact']['path'],'5ebbe04ff8a0e22bf9a0f90ab3451be9da7351b1133dc7a38aba823dc9b80396');assert len(binary)==1343120 and binary[:4]==b'\x7fELF'
 actual=load(OUT/'report.json',execution['actualReportSHA256']);raw=read(OUT/'stdout.txt',execution['rawStdoutSHA256']);assert [json.loads(line)for line in raw.splitlines()if line.startswith(b'{')]==[actual];assert read(OUT/'stderr.txt',execution['rawStderrSHA256'])==b''
 assert actual['passed']and actual['failures']==[]and actual['checks']==10946 and actual['producerChecks']==343 and actual['producerFailures']==actual['producerFirstFailure']==0
 assert actual['twoNativeThreads']and actual['producerThreadClosed']and actual['allGLOnConsumerThread']and actual['ownedContextClosed']and actual['componentCanDetach']
 assert actual['actualGLVersion']==execution['actualGLVersion']=='OpenGL ES 2.0 (OpenGL ES 3.0 SwiftShader 4.0.0.1)'and actual['fragmentHighpBits']==23
 assert actual['logicalObjects']==14 and actual['floatLanes']==48 and actual['fragmentUniformVectorCapability']>=16 and actual['varyingVectorCapability']>=5
 canonical=load(OUT/'canonical246-inputs-before-after.json',execution['canonical246InputsReceiptSHA256']);assert canonical['unchanged']and len(canonical['sourceBinding'])==1278;bindings(canonical)
 assert read(OUT/'packages-before.txt')==read(OUT/'packages-after.txt')and len(read(OUT/'packages-before.txt').splitlines())==4
 for label in ('before','after'):
  state=execution['packages'+label.title()];dump=read(OUT/f'main-package-{label}.txt',state['packageDumpSHA256']);assert re.search(rb'User\s+0:.*\bstopped=true\b',dump)and state['mainPIDEmpty']and state['mainStopped']
 assert execution['packagesBefore']['mainPathSHA256']==execution['packagesAfter']['mainPathSHA256']
 assert execution['serial']=='emulator-5610'and execution['adbPort']==5062 and execution['AVDName']=='RussiaEngineEvening20261208'and re.fullmatch('/data/local/tmp/rrp-night-consumer-v7-q01a2324a-[a-f0-9]{32}',execution['remoteOwnedDirectory'])
 for name in ('remoteSHA256VerifiedBeforeAfter','AVDConfigurationUnchanged','canonical246InputsUnchanged','fourPackageSetUnchanged','mainClientStoppedBeforeAfter','mainClientPIDEmptyBeforeAfter'):assert execution[name]
 for name in ('AndroidPackageInstalled','ActivityStarted','InstalledMainClientAPKOrPrivateDataRead','User5580Touched','agentChangedAdbdRoot','actualGame','nativeGameQueueIntegrationProven','physicalGPU','rangeCertificateProducerImplemented'):assert not execution[name]
 peer=load(R/'source-cpu-peer.json','c0bf1d8c986a5ba731d8739ed7329b88e8eac88c1f15620b3b1156042ca7eb51');closure=load(R/'contract-closure.json','8644c795f8136d8ab9076a21d82af35f0bd2250c89299e263aa3cd915e578448')
 policy=load(A.parent/'source-policy.json','48ca645f380e1160ef405b9514521d19b62f000a61355dcc46b599ae97730729');bindings(policy)
 header=read(A/'embedded_sources.h').decode();embedded=re.findall(r'R"RRPCONSUMER\((.*?)\)RRPCONSUMER"',header,re.S);assert len(embedded)==48;counter=0
 for p in policy['profiles']:
  for kind in ('candidate','baseline'):
   for stage in ('vertex','fragment'):
    entry=p[kind][stage];data=read(W/entry['path'],entry['sha256']);assert data==embedded[counter].encode()and data in binary;counter+=1
 mesh=load(A/'helper-bounds.json');vertices=np.asarray(mesh['vertices'],np.float32);assert vertices.shape==(3,9)and sha(vertices.tobytes())==mesh['meshSHA256']==build['meshSHA256']
 literalvertices=np.asarray(initializer(header.split('static const float vertices[]=',1)[1].split(';',1)[0]),np.float32);assert literalvertices.tobytes()==vertices.tobytes()
 table=np.asarray(initializer(header.split('static const float targetExpected[12][2][2][2][2][4]=',1)[1].strip()),np.float32);assert table.shape==(12,2,2,2,2,4)
 oracles=load(A/'target-oracles.json');assert len(oracles['rows'])==96 and oracles['RGBToleranceByte']==3 and oracles['alphaToleranceByte']==1.1
 own=N/'sky-validation/v7-review/independent_all_relative_oracle.py';namespace={'np':np,'math':math};exec(compile(read(own),str(own),'exec'),namespace);oracle=namespace['independent_oracle'];area=namespace['area'];f32=namespace['f32'];maxref=maxliteral=0.
 oracleRows=[]
 for index,row in enumerate(oracles['rows']):
  source=row['source'];frame=int(row['frameTranslation'][0]<-10000);offset=int(row['objectOffset']!=0);shift=int(row['lightShift']!=0);assert (source,frame,offset,shift)==(index//8+1,index//4%2,index//2%2,index%2)
  p=policy['profiles'][source-1];c=row['case'];target,detail=oracle(c,p['quality'],p['flags']);native,_=oracle({**c,'tag':0},p['quality'],p['flags']);diff=max(float(np.max(np.abs(target-row['candidateExpectedHistoricalDouble']))),float(np.max(np.abs(native-row['nativeExpectedHistoricalDouble']))));maxref=max(maxref,diff);assert diff<2e-8
  literal=max(float(np.max(np.abs(target-table[source-1,frame,offset,shift,1]))),float(np.max(np.abs(native-table[source-1,frame,offset,shift,0]))));maxliteral=max(maxliteral,literal);assert literal<1e-4
  # Verify that controlled oracle's shifted vertex parameterization exactly
  # matches actual uploaded matrix+unchanged vertex arithmetic in this fixture.
  tr=np.asarray(row['frameTranslation'],np.float32);origin=tr.copy();origin[0]=np.float32(origin[0]+np.float32(row['objectOffset']));actualworld=np.float32(vertices[:,:3]+origin);oracleworld=np.float32(np.asarray(c['positions'],np.float32)+tr);assert actualworld.tobytes()==oracleworld.tobytes()
  camera=np.float32(tr+[0,0,3]);actualrel=np.float32(vertices[:,:3]+np.float32(origin-camera));oraclerel=np.float32(np.asarray(c['positions'],np.float32)+np.float32(tr-camera));assert actualrel.tobytes()==oraclerel.tobytes()
  oracleRows.append({'source':source,'frame':frame,'objectOffset':row['objectOffset'],'lightShift':row['lightShift'],'independentReferenceDifferenceByte':diff,'compiledLiteralRoundoffByte':literal})
 helperrows=[]
 for cert in mesh['rasterCertificates']:
  screen=np.asarray(cert['uploadedFloat32ScreenVertices']);maximum=1.;covered=0
  def weights(x,y):
   q=np.array([2*(x+.5)/64-1,2*(y+.5)/64-1]);return np.array([area(q,screen[1],screen[2]),area(screen[0],q,screen[2]),area(screen[0],screen[1],q)])/area(*screen)
  for y in range(64):
   for x in range(64):
    if weights(x,y).min()<0:continue
    covered+=1
    for dx,dy in ((0,0),(1,0),(0,1),(1,1)):maximum=max(maximum,float(np.abs(weights(2*(x//2)+dx,2*(y//2)+dy)).sum()))
  assert covered==cert['coveredSamples']==1210 and abs(maximum-cert['helperScreenBarycentricL1MaximumDouble'])<2e-12 and maximum<cert['suppliedCertificateBound']==2
  helperrows.append({'cameraXY':cert['cameraXY'],'objectOffset':cert['objectOffset'],'coveredSamples':covered,'independentSignedAreaHelperKMaximum':maximum})
 events=actual['events'];owned=[e for e in events if e['kind']=='owned'];original=[e for e in events if e['kind']=='original'];builds=[e for e in events if e['kind']=='build']
 assert len(owned)==actual['ownedDraws']==53 and len(original)==actual['originalDraws']==23 and {e['source']for e in builds}==set(range(1,13))
 assert sum(e['newUniformCalls']==0 for e in owned)==actual['cacheZeroWriteDraws']==actual['zeroWrite48ReadbackChecks']==17
 assert sum(e['zero48']for e in owned)==actual['zero48NativeExactDraws']==29 and sum(not e['zero48']for e in owned)==actual['activeLightingWitnesses']==24
 assert all(e['alphaExact']for e in owned)and actual['wholeImageAlphaExactDraws']==53
 assert all(e['newUniformCalls']==0 for e in original)and actual['nativeRGBAExactComparisons']==29+23==52
 assert actual['uniformFloatReadbackComparisons']==53*48==2544 and actual['draws']==2*53+23==129
 assert sum(e['newUniformCalls']for e in owned)==435 and actual['uniformUploads']==actual['cacheWrites']==435+3+2==440
 assert actual['bindCalls']==53+actual['cacheFallbackRoutes']==56 and actual['cacheFallbackRoutes']==3 and actual['bindFailures']==1
 assert actual['unsafeRangeOriginalRoutes']==15 and actual['staleCameraOriginalRoutes']==0 and actual['contextEpochChanges']==1 and actual['actualEGLContextLossTested']is False
 assert [e['newUniformCalls']for e in owned[:5]]==[14,0,1,0,1]
 body=read(A/'fixture_body.inc').decode();cpp=read(A/'consumer_fixture.cpp').decode();derivation=load(A/'fixture-derivation.json');bindings(derivation);assert derivation['outputSHA256']==sha(body.encode())and derivation['sourceSHA256']==pin(A/'derive_fixture.py')
 parent=read(W/derivation['parent']['path']).decode();worker=lambda s:s.split('class Worker{',1)[1].split('struct Runtime',1)[0];assert worker(body)==worker(parent)and body.index('std::thread::id id{};')<body.index('std::thread thread_;')
 prefixpath=W/'work/engine-graphics-20261209/research/world-dynamic-fragment/independent-v3/android/point_fixture.cpp';prefix=read(prefixpath).decode().split('struct Case{')[0].replace('#include "point_sources.h"','#include "embedded_sources.h"\n#include "../qualified_sources_v7.h"\n#include "../../../engine-skin-20261210/materials/sha256.h"\n#include <atomic>\n#include <condition_variable>\n#include <functional>\n#include <memory>\n#include <mutex>\n#include <set>\n#include <sstream>\n#include <thread>').replace('static ','[[maybe_unused]] static ');assert cpp==prefix+body.replace('\r\n','\n')
 for token in ('all48readbacksaftercachedorwrittenupload','ownednativeuniformwritesdisjointfrom14cacheobjects','partial3writesfallbacknevercandidateDraw','failedbinddoesnotcallcandidateDraw','synchronouscacheinvalidatefallback','unsafeDisabledWorldHUDrouteoriginalbeforeV6upload','targetError<=3&&nativeError<=3','ce<=1.1&&ne<=1.1','worker.close();','originalcallbackzeroV7uniformcalls'):assert token in body
 assert 'runtime->queue'not in body and 'runtime->consumer'not in body and '-pthread'in build['command']and'-fno-fast-math'in build['command']and'-ffp-contract=off'in build['command']
 pin(Path(__file__));
 for name,state in states.items():st=(W/name).stat();assert(st.st_size,st.st_mtime_ns,st.st_ctime_ns)==state
 result={'schema':'rrp-V7-combined-native-backend-cache-Android-independent-peer-v1','createdUTC':datetime.now(timezone.utc).isoformat(),'status':'passed-scoped-native-standalone-Android-software-GLES2','blockersForStatedScope':[],'sourceBinding':pins,'independentOracleTables':96,'maxIndependentVsAuthorDoubleOracleByte':maxref,'maxCompiledFloatTargetRoundoffByte':maxliteral,'exactEmbeddedGLSLStagesCheckedInHeaderAndELF':48,'meshVertexBytesAndActualObjectUploadEquivalence':True,'helperBoundsIndependentSignedArea':helperrows,'sourceBoundConsumerChecks':10946,'sourceBoundProducerChecks':343,'actualTwoNativeFixtureThreads':True,'producerThreadJoined':True,'sourceBound48LaneReadbackComparisons':2544,'candidateDrawEventsRecounted':53,'zeroWriteDrawEventsRecounted':17,'readyEventUniformWritesRecounted':435,'partialCandidateWritesBeforeOriginal':5,'actualTotalUniformWritesRecounted':440,'zero48WholeRGBAPairComparisonsSourceBound':29,'originalNativeBaselineRoutesWithoutSecondImageComparison':23,'rawAggregateNativeCounterPreserved':52,'sourceBoundWholeImageAlphaComparisons':53,'actualDrawsRecounted':129,'unsafeOriginalBeforeV7BindRoutes':15,'cacheFailureOriginalRoutes':3,'bindFailureRoutes':1,'staleCameraConsumerRoutes':0,'canonical246FilesIndependentlyRehashed':1278,'RGBToleranceByteUnchanged':3.,'alphaOracleToleranceByteUnchanged':1.1,'actualDriver':actual['renderer'],'actualGLVersion':actual['actualGLVersion'],'sourceBoundActualMaxRGBErrorByte':actual['V7MaxCPUOracleRGBErrorByte'],'recomputedOracleRows':oracleRows,'runtimeEnabled':False,'actualGame':False,'physicalGPU':False,'GameQueueCompatibility':False,'rangeCertificateProducerImplemented':False,'ADBUsedByPeer':False,'GLExecutedByPeer':False,'limits':['Source/build/binary/raw-event-bound standalone native ELF on software SwiftShader GLES2. Frozen typed consumer plus private cache plus exactV7policy actually execute together on native producer/context threads; no physical GPU or Game frame.','96CPUtables are independently recomputed and actual uploaded object/vertex float32 arithmetic checked. Combined report does not persist per-draw RGBA values,uniform arrays or full images; actual53pixelerrors,max.363934B,whole-image assertions and2544readbacks remain source-bound executed checks,not an independent raw-pixel recomputation.','Raw nativeRGBAExactComparisons52 deliberately splits into29actual ownedzero48/native whole-image comparisons and23single original-baseline renders. No second framebuffer comparison is claimed for those23original routes.','Original event newUniformCalls0 covers only the original callback. The preceding failed cache upload wrote3or2objects before two original fallbacks; both candidate draws were suppressed,followed by fresh14repair. Total435readywrites+5partial=440.','Producer and consumer are real separate native threads,with synchronous posted jobs in this fixture. It does not replace the separately bound200koverlap SPSC proof,TSAN,API lifetime contracts or detach producer join.','Corrected V2Worker member initialization ordering is preserved byte-for-byte. Old unexecuted V1 history remains in the prior component proof.','Oldticket controls are rejected at producer API and caller invokes original explicitly. Duplicatecamera serial rejects; stale-current-camera consumer counter is0in this combined fixture. No private queue injection occurs.','Context epoch transition revokes ownership/reuses private GL programs while actual EGL remains alive. Full EGL loss/recreation and arbitrary external driver state are unqualified.','Supplied mesh/raster/material/helper certificates belong to a controlled immutable triangle; real renderer capture/certificate production remains absent. NativeAlphaModulate.7,texture,view/projection/fog safety are explicit prerequisites.','Beforeafter1278file/config/four-package/stopped/PID observations do not constitute continuous lifecycle tracing,private data inspection,new install or Activity/Game execution.','No mobile ISA,timing,FPS,thermal,battery or bandwidth gain follows.']}
 target=R/'android-peer.json';assert not target.exists();target.write_text(json.dumps(result,indent=2)+'\n');print(json.dumps({'status':result['status'],'sha256':sha(target.read_bytes()),'pins':len(pins),'maxOracleDifference':maxref,'maxLiteral':maxliteral,'owned':53}))
if __name__=='__main__':main()
