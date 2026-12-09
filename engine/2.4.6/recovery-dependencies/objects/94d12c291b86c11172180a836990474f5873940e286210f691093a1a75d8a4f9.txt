"""Canonical source-bound ABI/LAB qualification; no new execution or secrets."""
from pathlib import Path
from datetime import datetime,timezone
import hashlib,json,zipfile
OUT=Path(__file__).resolve().parent;G=OUT.parents[1];W=G.parents[1]
def sha(b):return hashlib.sha256(b).hexdigest()
def bind(p):return {'path':p.relative_to(W).as_posix(),'bytes':p.stat().st_size,'sha256':sha(p.read_bytes())}
def main():
 native_path=G/'build/scene-build-report.json';assert sha(native_path.read_bytes())=='1a245a0c5a206b80546e68d8d289c243f3d3a38ec9cdc616f28e8e4e5569b479';native=json.loads(native_path.read_bytes());assert len(native['sourceSHA256'])==56
 guarded=OUT/'guarded-matrix-execution.json';assert sha(guarded.read_bytes())=='60644b50655f2e4e8b66357e5402ab06cf7bc3a87cdd09630e5abeb8034edc07';execution=json.loads(guarded.read_bytes());assert execution['passed']and execution['totalChecks']==1746 and execution['mainCodeAndPIDPreserved']
 matrix_path=G/execution['matrixReport'];assert sha(matrix_path.read_bytes())==execution['matrixReportSHA256']=='4501215bfdb73be5d90f2bd695e7739b881c054888786b2245110e6ecd53d581';matrix=json.loads(matrix_path.read_bytes());assert matrix['passed']and matrix['cycles']==5 and len(matrix['matrix'])==3
 build_path=G/execution['LABBuildReceipt'];build=json.loads(build_path.read_bytes());assert sha(build_path.read_bytes())==execution['LABBuildReceiptSHA256']=='b6e7dece4a1f166bf97ab6dca9f60c5954dc71e418503088a5b446e63e4f83bc'
 assert build['privateKeyIncluded']is False and build['productionSigningKeyUsed']is False
 sources={}
 for name,pin in native['sourceSHA256'].items():p=G/name;assert sha(p.read_bytes())==pin;sources[p.relative_to(W).as_posix()]=pin
 for name,pin in build['sourcePins'].items():p=G/name;assert sha(p.read_bytes())==pin;sources[p.relative_to(W).as_posix()]=pin
 for name in('prepare_labs.py','run_labs.py','run_owned_matrix.py','test_guards.py','seal_abi.py'):p=OUT/name;sources[p.relative_to(W).as_posix()]=sha(p.read_bytes())
 for name,pin in execution['original244EightLABSourcePinsUnchanged'].items():assert sha((W/name).read_bytes())==pin
 artifacts={'nativeBuild':bind(native_path),'LABBuild':bind(build_path),'actualMatrix':bind(matrix_path),'guardedExecution':bind(guarded),'sourceDerivation':bind(OUT/'source-derivation.json'),'guards':bind(OUT/'guard-verification.json')};abis=[]
 expected={'armeabi-v7a':'7e3016705fe554a872091efb4af135a71a49ec0b8f771853aec0640e0b283c4a','arm64-v8a':'9e0d510aef2e723eb7822deb1f9a761334742211b7aae737a1c0f38e876418d8','x86_64':'ca313a1bf921edbc80bfbf0dec58154baa55170d2670e99b6fe4633f08ffa994'}
 for row in matrix['matrix']:
  abi=row['ABI'];assert row['passed']and row['supportedStagesPassed']and row['allRequestedGLESAvailable']and row['checks']==582 and not row['unsupportedStages']
  report_path=G/row['report'];assert sha(report_path.read_bytes())==row['reportSHA256'];actual=json.loads(report_path.read_bytes());assert actual['requestedGLES']==[2]and actual['allRequestedGLESAvailable']and len(actual['results'])==10
  no=[r for r in actual['results']if r['stage']=='no-context'];es2=[r for r in actual['results']if r['stage']=='egl-request-2'];assert len(no)==len(es2)==5
  assert all(r['installed']is False and r['GameAndMPAbsent']for r in actual['results'])
  for r in actual['results']:
   for k in('before','afterInstall','afterDisable'):assert r[k]['materials']['graphicsVersion']=='2.4.5'and r[k]['enabled']is False
  assert all(r['requestedGLES']==2 and r['actualGLVersion'].startswith('OpenGL ES 2.0 ')and r['supported']for r in es2)
  native_row=native['artifacts'][abi];lib=G/native_row['file'];assert sha(lib.read_bytes())==native_row['sha256']==row['nativeSHA256']==expected[abi]
  lab=build['APKs'][abi];apk=G/lab['file'];assert sha(apk.read_bytes())==lab['sha256']==row['APK_SHA256']
  with zipfile.ZipFile(apk)as z:
   payload=z.read('lib/'+abi+'/librrpshadows.so');assert payload==lib.read_bytes()and sha(payload)==expected[abi]
  assert set(lab['actualJNIExports'])=={'Java_com_russiarp_scene_ShadowBridge_'+n for n in('disable','install','getStatsJSON')}
  assert all(int(x,16)>=16384 for x in lab['actualLoadAlignment'])and not lab['permissions']and not lab['hasActivity']and lab['targetSDK']==30
  for label,p in(('nativeSO',lib),('LABAPK',apk),('actualReport',report_path)):artifacts[label+'-'+abi]=bind(p)
  for suffix in('native-exports.txt','native-needed.txt','native-loads.txt','signature-verify.log','align-verify.log','badging.txt','manifest-tree.txt'):
   p=apk.parent/suffix;artifacts[abi+'-'+suffix]=bind(p)
  abis.append({'ABI':abi,'productionSO_SHA256':expected[abi],'bytes':len(payload),'exactSOPackagedInLAB':True,'LABPackage':lab['package'],'LABCertificateSHA256':lab['signerCertificateSHA256'],'process64Bit':actual['process64Bit'],'translatedARM':row['translatedARM'],'nativeBridge':matrix['device']['nativeBridge'],'checks':row['checks'],'cycles':5,'noContextStages':5,'publicES2Stages':5,'actualGLVersions':row['actualGLVersions'],'renderers':row['renderers'],'actualLimits':es2[0]['limits'],'installWithoutGame':False,'contextsClosed':True})
 original=Path(W/'work/engine-graphics-20261209');oldqa=json.loads((original/'qa.json').read_bytes())
 for v in oldqa['validations']:assert sha((original/'validation/qualification'/v['name']).read_bytes())==v['reportSHA256']
 report={'schema':'rrp-scene245-three-ABI-independent-qualification','status':'passed-scoped-Android-noContext-and-publicES2-LAB','createdUTC':datetime.now(timezone.utc).isoformat(),'scope':'Exact new245 production SOs, threeJNI entrypoints and safe absent-Game behavior loaded in isolated headless ABI-specific LAB packages; actual public Android software GLES2 lifecycle only.','sourceBinding':sources,'artifactBinding':artifacts,'ABIs':abis,'checks':{'totalNativeJNIAndLifecycle':1746,'ABIInstallAndOwnershipGuards':15,'cyclesPerABI':5,'stagesPerABI':10,'exactNativePayloadSHA256InEachLABAPK':True,'original244EightLABSourceFilesAndCanonicalSealsUnchanged':True},'androidNativeLoadVerified':True,'actualES2Driver':True,'actualAndroidDriver':True,'actualES3Driver':False,'requestedGLES':[2],'ES3Requested':False,'actualGame':False,'physicalPhone':False,'physicalARMGPUVerified':False,'appInstallationVerified':False,'compatInstallationVerified':False,'LABPackagesInstalled':True,'ownedGLContextsClosed':True,'mainClientBefore':execution['mainClientBefore'],'mainClientAfter':execution['mainClientAfter'],'mainCodeAndPIDPreserved':True,'privateKeyIncluded':False,'productionSigningKeyUsed':False,'limits':['ARM32/ARM64 execute through native translation in the existing x86 emulator, not physical ARM CPU/GPU or phone compatibility.','Public API is OpenGL ES2.0. Nested SwiftShader3.0 backend text does not qualify public ES3; ES3 was not requested in this run.','Only separate graphics245qa headless LAB packages installed; full/compat Gameclient installation, UID/preferences, mainclient data and Game world were not tested.','Exact native/JNI loading and absentGame failure are qualified, not actual Game hook installation, shader-image output or FPS.','Canonical244eightseals and original244sources remain immutable; this is a distinct245qualification.','No private signing key is archived or inspected by this seal; the LAB builder used a separate private ephemeral key and public certificate validation.']}
 target=G/'validation/qualification/scene245-abi-independent-qualification.json';target.parent.mkdir(parents=True,exist_ok=True);assert not target.exists();target.write_text(json.dumps(report,indent=2)+'\n');print(json.dumps({'passed':True,'checks':1746,'sourceBindings':len(sources),'artifactBindings':len(artifacts),'canonical':target.relative_to(W).as_posix(),'sha256':sha(target.read_bytes())}))
if __name__=='__main__':main()
