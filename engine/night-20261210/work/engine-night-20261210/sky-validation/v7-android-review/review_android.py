"""Independent read-only Android V7 source/raw-pixel/float32 audit. No ADB."""
from pathlib import Path
from datetime import datetime,timezone
import ast,hashlib,json,math,re,sys
import numpy as np
sys.dont_write_bytecode=True
R=Path(__file__).resolve().parent;N=R.parents[1];W=N.parents[1]
V=N/'lights/translation-research/proposal-v7';A=V/'android';OUT=A/'result-2985015c5242'
def sha(b):return hashlib.sha256(b).hexdigest()
def initializer(value):
 t=value.strip().removesuffix(',').replace('{','[').replace('}',']');t=re.sub(r'(?<=[\d.])f\b','',t);t=re.sub(r'\btrue\b','True',t);t=re.sub(r'\bfalse\b','False',t);return ast.literal_eval(t)
def f32(value):return np.asarray(value,np.float32)
def main():
 pins={};states={}
 def pin(path,expected=None,size=None):
  path=path.resolve();assert path.is_relative_to(W);key=path.relative_to(W).as_posix();st=path.stat();state=(st.st_size,st.st_mtime_ns,st.st_ctime_ns)
  if key in pins:assert states[key]==state;digest=pins[key]
  else:
   obj=hashlib.sha256()
   with path.open('rb') as stream:
    for block in iter(lambda:stream.read(1024**2),b''):obj.update(block)
   digest=obj.hexdigest();pins[key]=digest;states[key]=state
  assert expected is None or digest==expected,(key,digest,expected)
  assert size is None or st.st_size==size
  return digest
 def read(path,expected=None):pin(path,expected);assert path.stat().st_size<5*1024**2;return path.read_bytes()
 def load(path,expected=None):return json.loads(read(path,expected))
 def bindings(value):
  if isinstance(value,dict):
   if isinstance(value.get('path'),str)and isinstance(value.get('sha256'),str):pin(W/value['path'],value['sha256'],value.get('bytes'))
   for k,v in value.items():
    if k.startswith(('work/','outputs/'))and isinstance(v,str)and re.fullmatch('[a-f0-9]{64}',v):pin(W/k,v)
    elif isinstance(v,(dict,list)):bindings(v)
  elif isinstance(value,list):
   for x in value:bindings(x)
 execution=load(OUT/'execution-receipt.json','be144491cee8ef1a2dc5fbe0132f34fafcdd5c1b642bb127083ad6aa6570c69d')
 build=load(A/'build-report.json','b55df4cf4897bbb615d710ba9e6aa5bf9458da030115f9e4b3eab695cbff2db2')
 manifest=load(V/'relative-light-v7-manifest-v2.json','0718951f0b5c783393330c03787ad07af6d892f3894f7a99f65dd3bda5b9e8fa')
 original=load(V/'relative-light-v7-manifest.json','4025abf1ad1b340a59084abaa283c59e648d8be54f6cb3640eb3cf8ebbabdacf');assert original['profiles']==manifest['profiles']
 hostpeer=load(N/'sky-validation/v7-review/peer-review.json','9854f2b63c44e4d82811b2888e70c9eb579f7ff927ff168dde14cdca9717d4ad')
 bindings(build);bindings(execution);bindings(manifest)
 assert execution['status']=='passed'and execution['exitCode']==0
 assert execution['buildReceiptSHA256']==pin(W/execution['buildReceiptPath'])and execution['fixture']==build['artifact']
 binary=read(W/build['artifact']['path'],'f008fa6fc34d94640a26d8687a91740a026669117afd857c7cefaaf98667b34d');assert len(binary)==1371160 and binary[:4]==b'\x7fELF'
 raw=read(OUT/'stdout.txt',execution['rawStdoutSHA256']);assert read(OUT/'stderr.txt',execution['rawStderrSHA256'])==b''
 actual=load(OUT/'report.json',execution['actualReportSHA256']);assert [json.loads(line)for line in raw.splitlines()if line.startswith(b'{')]==[actual]
 assert actual['passed']and actual['failures']==[]
 assert actual['checks']==execution['checks']==20698 and actual['draws']==execution['draws']==build['expectedDraws']==4356
 assert actual['profiles']==12 and actual['casesPerProfile']==121 and actual['channelComparisons']==17424
 assert actual['RGBToleranceByte']==build['RGBToleranceByte']==3 and actual['alphaOracleToleranceByte']==build['alphaOracleToleranceByte']==1.1
 assert actual['logicalObjects']==execution['logicalUniformObjects']==14 and actual['floatLanes']==execution['floatLanes']==48
 assert actual['actualGLVersion']==execution['actualGLVersion']=='OpenGL ES 2.0 (OpenGL ES 3.0 SwiftShader 4.0.0.1)'
 assert actual['renderer']==execution['renderer']=='Android Emulator OpenGL ES Translator (Google SwiftShader)'
 assert actual['fragmentHighpBits']==23 and actual['fragmentUniformVectorCapability']>=16 and actual['varyingVectorCapability']>=5
 assert actual['maxDeclaredFragmentVectors']==16 and actual['maxDeclaredVaryingVectors']==5
 canonical=load(OUT/'canonical246-inputs-before-after.json',execution['canonical246InputsReceiptSHA256']);assert canonical['unchanged']and len(canonical['sourceBinding'])==execution['canonical246InputPins']==1278;bindings(canonical)
 assert execution['serial']=='emulator-5610'and execution['adbPort']==5062 and execution['AVDName']=='RussiaEngineEvening20261208'
 assert re.fullmatch('/data/local/tmp/rrp-night-all-relative-v7-q01a2324a-[a-f0-9]{32}',execution['remoteOwnedDirectory'])
 assert all(execution[k]is True for k in ('remoteSHA256VerifiedBeforeAfter','AVDConfigurationUnchanged','canonical246InputsUnchanged','fourPackageSetUnchanged','mainClientStoppedBeforeAfter','mainClientPIDEmptyBeforeAfter','ownedContextClosed'))
 assert all(execution[k]is False for k in ('AndroidPackageInstalled','ActivityStarted','InstalledMainClientAPKOrPrivateDataRead','User5580Touched','agentReadPrivateKeyMaterial','agentChangedAdbdRoot','actualGame','nativeGameQueueIntegrationProven','physicalGPU','rangeCertificateProducerImplemented'))
 assert read(OUT/'packages-before.txt')==read(OUT/'packages-after.txt');assert len(rawpackages:=read(OUT/'packages-before.txt').splitlines())==4
 for label in ('before','after'):
  dump=read(OUT/f'main-package-{label}.txt',execution['packages'+label.title()]['packageDumpSHA256']);assert re.search(rb'User\s+0:.*\bstopped=true\b',dump)
  assert execution['packages'+label.title()]['mainPIDEmpty']and execution['packages'+label.title()]['mainStopped']
 assert execution['packagesBefore']['mainPathSHA256']==execution['packagesAfter']['mainPathSHA256']
 header=read(A/'v7_sources.h').decode();embedded=re.findall(r'R"RRPV7\((.*?)\)RRPV7"',header,re.S);assert len(embedded)==72;counter=0
 for profile in manifest['profiles']:
  for kind in ('native','parentV6','candidate'):
   for stage in ('vertex','fragment'):
    entry=profile[kind][stage];data=read(W/entry['path'],entry['sha256']);assert data==embedded[counter].encode()and data in binary;counter+=1
 cases=load(V/'test-case-inputs.json');assert len(cases)==121
 caseblock=header.split('static const Case cases[]={',1)[1].split('};static const float expected',1)[0].strip();hc=[initializer(line)for line in caseblock.splitlines()];assert len(hc)==121
 for c,h in zip(cases,hc):
  assert len(h)==20 and h[0:2]==[c['name'],c['group']]
  tr=f32(c.get('translation',[0,0,0]));camera=f32(tr.astype(float)+[0,0,3]);relative=f32(tr.astype(float)-camera.astype(float))
  values=[c['tag'],c['spotMask'],tr,camera,relative,f32(np.asarray(c['points'])+tr),c['axes'],c['inner'],c['outer'],c['radii'],c.get('rgb',[[1.1,.7,.4],[.25,.7,.9],[.8,.3,.15]]),c.get('alphaModulate',.7)]
  for compiled,target in zip(h[2:14],values):assert f32(compiled).tobytes()==f32(target).tobytes(),(c['name'],'floatinput')
  assert h[14:17]==[c.get('textureAlpha',171),c.get('nativeExact',False),c['group']=='small-point-only']
  for compiled,target in zip(h[17:],[c.get('positions',[[-.8,-.7,0],[.8,-.7,0],[0,.8,0]]),c.get('linear',np.eye(3)),c.get('projectionScale',[1,1,1])]):assert f32(compiled).tobytes()==f32(target).tobytes()
 targetblock=header.split('static const float expected[][121][2][4]={',1)[1].split('};',1)[0];targets=f32([float(s)for s in re.findall(r'([-+]?(?:\d+(?:\.\d*)?|\.\d+)(?:[eE][-+]?\d+)?)f',targetblock)]).reshape(12,121,2,4)
 namespace={'np':np,'math':math};ownoracle=N/'sky-validation/v7-review/independent_all_relative_oracle.py';exec(compile(read(ownoracle),str(ownoracle),'exec'),namespace);oracle=namespace['independent_oracle']
 assert len(actual['records'])==1452 and [(r['profile'],r['case'])for r in actual['records']]==[(p,c)for p in range(12)for c in range(121)]
 rows=[];maxgpu=maxnative=maxold=maxalpha=maxliteral=maxprinted=0.;off=rescues=alpha=oldbad=0;compiledmax7=compiledmax6=0.
 for record in actual['records']:
  pi,ci=record['profile'],record['case'];p=manifest['profiles'][pi];c=cases[ci];target,_=oracle(c,p['quality'],p['flags']);native,_=oracle({**c,'tag':0},p['quality'],p['flags']);literalerror=max(float(np.max(np.abs(target-targets[pi,ci,1]))),float(np.max(np.abs(native-targets[pi,ci,0]))));maxliteral=max(maxliteral,literalerror);assert literalerror<1e-4
  pixels=np.asarray(record['pixels']);assert pixels.shape==(3,4)and((pixels>=0)&(pixels<=255)).all();errors=[float(np.max(np.abs(pixels[i,:3]-(native if i==0 else target)[:3])))for i in range(3)];ae=float(np.max(np.abs(pixels[:,3]-native[3])));maxgpu=max(maxgpu,errors[2]);maxnative=max(maxnative,errors[0]);maxold=max(maxold,errors[1]);maxalpha=max(maxalpha,ae);assert errors[0]<=3 and errors[2]<=3 and ae<=1.1
  for value,key in zip(errors,['native','V6','V7']):maxprinted=max(maxprinted,abs(value-record[key]));assert abs(value-record[key])<1e-4
  assert abs(ae-record['alpha'])<1e-4 and np.all(pixels[:,3]==pixels[0,3]);alpha+=1;oldbad+=errors[1]>3
  co=[float(np.max(np.abs(pixels[i,:3]-targets[pi,ci,0 if i==0 else 1,:3])))for i in range(3)];compiledmax7=max(compiledmax7,co[2]);compiledmax6=max(compiledmax6,co[1])
  expectedoff=hc[ci][15]or(c['name']=='AlphaModulate-zero'and p['flags']=='0x42e');assert record['nativeOff']==expectedoff
  if expectedoff:assert np.array_equal(pixels[0],pixels[2]);off+=1
  rescue=hc[ci][16]and np.array_equal(pixels[0],pixels[1])and np.max(np.abs(pixels[2,:3]-pixels[0,:3]))>3;assert rescue==record['pointRescue'];rescues+=int(rescue)
  rows.append({'profile':pi,'case':ci,'independentV7RGBErrorByte':errors[2],'independentV6ErrorAgainstNewContractByte':errors[1],'independentNativeRGBErrorByte':errors[0],'independentAlphaErrorByte':ae})
 assert (off,rescues,alpha,oldbad)==(232,180,1452,360)
 assert actual['V6DiscrepanciesPreserved']==oldbad and actual['nativeOffRGBAExactChecks']==off and actual['smallSinglePointRescueWitnesses']==rescues and actual['wholeImageAlphaExactChecks']==alpha
 assert abs(compiledmax7-actual['V7MaxRGBErrorByte'])<1e-4 and abs(compiledmax6-actual['V6MaxRGBErrorAgainstV7ContractByte'])<1e-4
 body=read(A/'fixture_body.inc').decode();cpp=read(A/'v7_fixture.cpp').decode();prefixpath=W/'work/engine-graphics-20261209/research/world-dynamic-fragment/independent-v3/android/point_fixture.cpp';prefix=read(prefixpath).decode().split('struct Case{')[0].replace('#include "point_sources.h"','#include "v7_sources.h"').replace('static ','[[maybe_unused]] static ');assert cpp==prefix+body.replace('\r\n','\n')
 for token in ('float(double(c.tr[i])-double(c.camera[i]))','relative[i]==c.objectRelative[i]','same14uniformmetadataV6V7','wholeimagealphaexact','images[0]==images[2]','errors[0]<=3&&errors[2]<=3&&ae<=1.1','glReadPixels(0,0,64,64,GL_RGBA,GL_UNSIGNED_BYTE','eglDestroyContext(display,context)'):assert token in body
 assert '--target=x86_64-linux-android26'in build['command']and'-fno-fast-math'in build['command']and'-ffp-contract=off'in build['command']
 runner=read(A/'run_fixture.py').decode();assert 'pm\',\'list\',\'packages\',\'-3\''in runner and "lab.adb('shell','pidof','com.russiarp.client'"in runner and "lab.adb('shell','dumpsys','package','com.russiarp.client'"in runner
 assert 'glUniform3fv' in prefix and 'glUniform4fv' in prefix and 'RunRelativeSnapshotTests'not in cpp
 pin(Path(__file__))
 for name,state in states.items():st=(W/name).stat();assert(st.st_size,st.st_mtime_ns,st.st_ctime_ns)==state
 result={'schema':'rrp-V7-Android-independent-peer-review-v1','createdUTC':datetime.now(timezone.utc).isoformat(),'status':'passed-scoped-Android-software-GLES2-standalone','blockersForStatedOFFLabScope':[],'sourceBinding':pins,'rawRecordsIndependentlyRecomputed':1452,'exactEmbeddedGLSLStagesCheckedInHeaderAndELF':counter,'actualFloat32CaseHeadersBitExactToOriginalMatrix':121,'independentV7MaxRGBErrorByte':maxgpu,'independentNativeMaxRGBErrorByte':maxnative,'independentV6MaxErrorAgainstNewContractByte':maxold,'independentMaxAlphaErrorByte':maxalpha,'compiledOracleV7MaxRGBErrorByte':compiledmax7,'compiledOracleV6MaxErrorAgainstNewContractByte':compiledmax6,'maxHeaderOracleRoundoffByte':maxliteral,'maxPrintedRowErrorRepresentationDifferenceByte':maxprinted,'V6DiscrepanciesAgainstNewContractPreserved':oldbad,'pointRescueOutputWitnesses':rescues,'rawPixelAlphaExact':alpha,'rawSelectedOffRGBAExact':off,'sourceBoundWholeImageAlphaExact':alpha,'sourceBoundWholeImageOffRGBAExact':off,'canonical246FilesIndependentlyRehashed':1278,'actualDraws':4356,'sourceBoundActualChecks':20698,'CPUObjectRelativeAnchorChecksSourceBound':13068,'logicalUniformObjects':14,'floatLanes':48,'actualNativeSnapshotCanonicalizerChecksInThisFixture':0,'RGBToleranceByteUnchanged':3.,'alphaOracleToleranceByteUnchanged':1.1,'actualGLVersion':actual['actualGLVersion'],'renderer':actual['renderer'],'actualFragmentUniformVectorCapability':actual['fragmentUniformVectorCapability'],'actualVaryingVectorCapability':actual['varyingVectorCapability'],'sourceMaxFragmentUniformVectors':16,'sourceMaxVaryingVectors':5,'fourPackageSetUnchanged':True,'mainStoppedAndNoPIDBeforeAfter':True,'noADBOrGPUExecutionByPeer':True,'runtimeEnabled':False,'actualGame':False,'physicalPhone':False,'nativeQueueIntegration':False,'recomputedRows':rows,'limits':['Source-bound API30x86_64 software SwiftShader GLES2 standalone ELF execution, reviewed through raw reports,source,build and saved selectedRGBA. No physical ARM GPU or Game execution.','The14objects/48lanes describe shader layout/direct queried test uniform uploads. This fixture does not execute the V6 typed native consumer, RelativeSnapshot canonicalizer or earlier2760native contract checks. The13068anchor checks are translation-camera comparisons in121cases×12profiles×3versions×3components.','Whole-image alpha/off comparisons are actual source-bound fixture assertions; images were not persisted for a second offline whole-image diff. All1452stored RGBA records were independently recomputed.','CPUexpected tables are9significant-digit literals rounded to float32. Their measured representation error is separate from unchanged3byteRGB/1.1bytealpha thresholds. Raw rounded print errors and historical V6 discrepancies are preserved.','V6 absolute point behavior is intentionally superseded by a new all-relative contract; its360differences are recorded against that new contract and are not a failure claim about its former contract.180rescues are inferred from saved outputs, not captured derivative registers.','Package/config/PID beforeafter guards are observational snapshots. No continuous lifecycle trace, private-data inspection or new installation/Activity occurred in this shader experiment.','Old V6 source policy rejects V7. New uniforms/shaders do not activate any Game/RQ/native42lane or V6consumer path. Real renderer camera/light/mesh/raster ownership, safe range certificate producer and original material/view/projection/fog safety remain activation gates.','Driver caps and fewer hostDXBCslots do not demonstrate physical mobile compatibility,FPS,heat,battery or bandwidth gains.']}
 target=R/'peer-review.json';assert not target.exists();target.write_text(json.dumps(result,indent=2)+'\n');print(json.dumps({'status':result['status'],'sha256':sha(target.read_bytes()),'records':1452,'maxGPU':maxgpu,'maxLiteral':maxliteral,'pins':len(pins)}))
if __name__=='__main__':main()
