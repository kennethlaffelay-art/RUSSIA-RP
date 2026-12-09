"""Bind supported Android smoke evidence; retain the unavailable ES3 boundary."""
from datetime import datetime,timezone
import argparse,json,zipfile
from lab_common import *
def main():
 p=argparse.ArgumentParser();p.add_argument('--matrix',required=True);p.add_argument('--native-snapshot',required=True);p.add_argument('--preservation',required=True);p.add_argument('--out',required=True);a=p.parse_args()
 matrix=source_file(a.matrix);m=json.loads(matrix.read_text('utf8'));snapshot=source_file(a.native_snapshot);native=json.loads(snapshot.read_text('utf8'));assert sha(snapshot)==m['nativeBuildReportSHA256']
 bpath=source_file(m['LABBuildReport']);b=json.loads(bpath.read_text('utf8'));assert sha(bpath)==m['LABBuildReportSHA256']
 preserve=source_file(a.preservation);saved=json.loads(preserve.read_text('utf8'));assert saved['sameVersionAndPID']and saved['before']==saved['after']and saved['before']['versionCodes']==['91']
 assert len(m['matrix'])==3;rows=[];total=0
 for r in m['matrix']:
  assert r['supportedStagesPassed'];jpath=source_file(r['report']);assert sha(jpath)==r['reportSHA256'];j=json.loads(jpath.read_text('utf8'))
  assert j['passed']and not j['failures']and j['cycles']==5 and len(j['results'])==15
  none=[x for x in j['results']if x['stage']=='no-context'];es2=[x for x in j['results']if x['stage']=='egl-request-2'];es3=[x for x in j['results']if x['stage']=='egl-request-3']
  assert len(none)==len(es2)==len(es3)==5
  for x in none+es2:
   assert x['installed']is False and x['GameAndMPAbsent']
   for key in('before','afterInstall','afterDisable'):assert x[key]['enabled']is False and x[key]['schema']==2
  assert all(x['actualGLVersion'].startswith('OpenGL ES 2.0 ')for x in es2)
  assert all(x['supported']is False and x['matchingConfigs']==0 for x in es3)
  abi=r['ABI'];apk=source_file(b['APKs'][abi]['file']);assert sha(apk)==r['APK_SHA256']and certificate(apk)==b['signerCertificateSHA256']
  with zipfile.ZipFile(apk)as z:
   import hashlib
   raw=z.read('lib/'+abi+'/librrpshadows.so');assert hashlib.sha256(raw).hexdigest()==r['nativeSHA256']==native['artifacts'][abi]['sha256']
  total+=j['checks'];rows.append({'ABI':abi,'report':r['report'],'reportSHA256':r['reportSHA256'],'nativeSHA256':r['nativeSHA256'],'APK_SHA256':r['APK_SHA256'],'checks':j['checks'],'passedNoContextCycles':5,'passedActualES2Cycles':5,'ES3UnsupportedAttempts':5,'process64Bit':j['process64Bit'],'translatedARM':r['translatedARM'],'actualGLVersion':es2[0]['actualGLVersion'],'renderer':es2[0]['renderer'],'limits':es2[0]['limits']})
 result={'schema':'rrp-headless-Android-scene-supported-scope-qualification-v1','createdUTC':datetime.now(timezone.utc).isoformat(),'status':'supported-scope-passed-ES3-unsupported','passedSupportedScope':True,'fullyRequestedMatrixPassed':False,'allRequestedAPIsAvailable':False,'nativeBuildSnapshot':a.native_snapshot,'nativeBuildReportSHA256':sha(snapshot),'matrix':a.matrix,'matrixSHA256':sha(matrix),'LABBuildReport':m['LABBuildReport'],'LABBuildReportSHA256':sha(bpath),'mainClientPreservation':a.preservation,'mainClientPreservationSHA256':sha(preserve),'scope':'Actual Android loader/JNI/fail-closed behavior with Game absent; no context and real public GLES2 offscreen lifecycle. ES3 unavailable, not passed.','totalChecks':total,'ABIs':rows,'sourceSHA256':{relative(q):sha(q)for q in(OUT/'ShadowBridge.java',OUT/'SmokeInstrumentation.java',OUT/'build_labs.py',OUT/'run_labs.py',OUT/'lab_common.py',Path(__file__))},'device':m['device'],'driverPublicGLESProperty':saved['emulatorPublicGLESVersion'],'mainClientCodeAndPIDPreserved':True,'mainClientAPKUpdated':False,'mainClientPrivateDataRead':False,'ActivityStarted':False,'GameFrame':False,'physicalPhoneOrPhysicalARMGPU':False,'newAVDOrGPUProfileChanged':False,'ownedLABPackagesLeftForFinalIteration':True,'privateKeyIncluded':False,'productionSigningKeyUsed':False,'limits':['Nested SwiftShader backend string mentioning3.0 does not establish a public ES3 API context.','ARM32/64 libraries run through emulator native translation; no native physicalARM compatibility claim.','This is loader/JNI/diagnostic/context behavior, not shader-pixel or Game-hook installation qualification.','Raw initially failed ES3-required receipts and full requested matrix failure are retained.','Only the exact native library hashes bound by this receipt qualify; changed libraries require a fresh parameterized run.']}
 out=OUT/a.out;assert out.parent.resolve()==OUT.resolve();out.write_text(json.dumps(result,indent=2)+'\n');print(json.dumps({'status':result['status'],'checks':total,'report':relative(out),'sha256':sha(out)}))
if __name__=='__main__':main()
