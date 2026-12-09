"""Independent review of actual245 Android EGL wrapper execution, no rerun."""
from pathlib import Path
from datetime import datetime,timezone
import hashlib,json
W=Path(__file__).resolve().parents[3];R=W/'work/engine-perf-20261209';O=W/'work/engine-graphics-20261209';OUT=R/'validation/qualification'
def sha(p):
 with p.open('rb')as f:return hashlib.file_digest(f,'sha256').hexdigest()
def bind(p):return {'path':p.relative_to(W).as_posix(),'sha256':sha(p),'bytes':p.stat().st_size}
def read(p):return json.loads(p.read_text('utf8'))
def main():
 buildpath=R/'validation/wrapper-next/fixture-v2-build-report.json';build=read(buildpath)
 assert sha(buildpath)=='3aa81a76814284f3370eef07cdded674d3d950c2d0a83d66bcd2e1608e6dd8e3'
 for path,pin in build['sourceBinding'].items():assert sha(W/path)==pin,path
 artifact=build['artifactBinding']['fixture'];binary=W/artifact['path'];assert sha(binary)==artifact['sha256']=='8cd976c441575c0336eedd4f74004c683b6fc06c3862e190034b324fa2079231'and binary.stat().st_size==1702120
 run=R/'validation/android-smoke/wrapper-result-8cd976c4-b8f78291';receipt=run/'execution-receipt.json';r=read(receipt)
 assert sha(receipt)=='dc08b7bdddc8f9c1c7fa99cf6ba37675d963b2a500436cd988747b00c0fd4f6a'
 assert r['passed']and r['exitCode']==0 and r['fixtureSHA256']==artifact['sha256']and r['fixtureBuildReceiptSHA256']==sha(buildpath)and r['remoteSHA256Verified']
 for name,key in [('report.json','reportSHA256'),('stdout.txt','rawStdoutSHA256'),('stderr.txt','rawStderrSHA256')]:assert sha(run/name)==r[key]
 d=read(run/'report.json');assert d['passed']and d['checks']==6479 and d['positiveProfiles']==d['improvedPrograms']==303 and d['invalidOriginalProfiles']==5 and d['secondaryActivations']==76 and d['newNormalAdapters']==144 and not d['failures']
 assert d['requestedGLES']==2 and d['actualGLVersion'].startswith('OpenGL ES 2.0 ')and 'SwiftShader'in d['renderer']
 assert d['ownedContextClosed']and not d['GameFrame']and not d['pixelReadbackCompared']
 assert r['mainCodeAndPIDPreserved']and r['mainClientBefore']==r['mainClientAfter']and r['mainClientBefore']['versionCodes']==['91']
 assert not r['ActivityStarted']and not r['mainClientAPKInstalledOrDataRead']
 runner=R/'validation/android-smoke/execute_wrapper_v2.py';assert sha(runner)==r['sourceSHA256']
 for name in ('wrapper_fixture_v2.cpp','env_profiles.h'):
  assert (R/'validation/wrapper-next'/name).read_bytes()==(O/'validation/wrapper-next'/name).read_bytes()
 scene=R/'build/scene-build-report.json';s=read(scene);assert sha(scene)=='1a245a0c5a206b80546e68d8d289c243f3d3a38ec9cdc616f28e8e4e5569b479'
 sources={(R/path).relative_to(W).as_posix():pin for path,pin in s['sourceSHA256'].items()};sources.update(build['sourceBinding']);sources[runner.relative_to(W).as_posix()]=sha(runner);sources[Path(__file__).relative_to(W).as_posix()]=sha(Path(__file__))
 for path,pin in sources.items():assert sha(W/path)==pin,path
 result={'schema':'rrp-graphics245-integration-independent-qualification-v1','status':'passed','createdUTC':datetime.now(timezone.utc).isoformat(),'scope':'Actual source-bound245 combined material-link execution in a standalone Androidx86_64 EGL fixture on the public software GLES2 API, with303valid/5invalid sources, real compile/link and metadata/ownership/rollback/capability/counter checks. Independent source/artifact/recorded-run review; no GPU rerun by reviewer.','sourceBinding':sources,'artifactBinding':{'currentSceneBuild':bind(scene),'fixtureBuild':bind(buildpath),'fixture':bind(binary),'fixtureOrigin':bind(R/'validation/wrapper-next/fixture-origin.json'),'actualAndroidExecution':bind(receipt),'actualAndroidReport':bind(run/'report.json'),'rawStdout':bind(run/'stdout.txt'),'rawStderr':bind(run/'stderr.txt'),'selectorIndependentQualification':bind(OUT/'selector-optimization-independent-qualification.json'),'shaderByteEquivalenceTransfer':bind(OUT/'shader-byte-equivalence-independent-qualification.json')},'checks':d,'fixtureDerivation':'The244V2 fixture CPP and exact captured profile header are byte-identical. Only the fixture build receipt schema changes to245; all compiled project modules/headers resolve under the isolated245root. Historical244raw receipts are unchanged.','actualAndroidDriver':True,'actualES2Driver':True,'actualES3Driver':False,'actualGame':False,'physicalPhone':False,'physicalARMGPUVerified':False,'appInstallationVerified':False,'pixelReadbackCompared':False,'mainClientVersionAndPIDPreserved':True,'ownedGLContextsClosed':True,'worldPointPrototypeActivated':False,'limits':['Software SwiftShader public GLES2, standalone x86_64 executable; no Game/JNI hook installation, actual AndroidGame frame, physical ARM GPU or live material-frequency proof.','This wrapper pass does not read pixels or re-execute the four component pixel oracles. Their explicit unchanged-shader transfer has a separate245qualification.','Public AndroidES3 was not exercised by this fixture. Underlying driver-version text does not promote the requested/public ES2 API to an ES3 qualification.','The mainclient2.0.9/code91was read-only observed; the245APK was not installed or launched, and no UID/preferences/update-chain claim is made.']}
 target=OUT/'graphics245-integration-independent-qualification.json';assert not target.exists();target.write_text(json.dumps(result,indent=2,ensure_ascii=False)+'\n','utf8');print(json.dumps(bind(target)))
if __name__=='__main__':main()
