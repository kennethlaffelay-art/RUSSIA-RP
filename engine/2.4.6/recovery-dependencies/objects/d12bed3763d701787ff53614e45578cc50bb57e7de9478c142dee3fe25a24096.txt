"""Run the independently built wrapper ELF in a new shell-owned LAB directory."""
from datetime import datetime,timezone
import json,re,uuid
from lab_common import *
PIN='8cd976c441575c0336eedd4f74004c683b6fc06c3862e190034b324fa2079231'
def main_meta():
 text=adb('shell','dumpsys','package','com.russiarp.client').stdout.decode('utf8','replace')
 return {'versionCodes':sorted(set(re.findall(r'versionCode=(\d+)',text))),'PID':adb('shell','pidof','com.russiarp.client',check=False).stdout.decode().strip()}
def main():
 import sys
 assert sys.argv[1:]==['--gpu-lease','granted'],'Parent GPU lease must be granted'
 source=ROOT/'validation/wrapper-next/fixture-v2-build-report.json';build=json.loads(source.read_text('utf8'))
 for name,digest in build['sourceBinding'].items():assert sha(WS/name)==digest,('fixture source pin',name)
 artifact=build['artifactBinding']['fixture'];binary=WS/artifact['path'];assert sha(binary)==artifact['sha256']==PIN and binary.stat().st_size==1702120
 before=main_meta();assert before['versionCodes']==['91'];run=uuid.uuid4().hex;out=OUT/('wrapper-result-'+PIN[:8]+'-'+run[:8]);out.mkdir(exist_ok=False)
 remote='/data/local/tmp/rrp-graphics245-q01a2324a-wrapper-'+run;assert re.fullmatch('/data/local/tmp/rrp-graphics245-q01a2324a-wrapper-[0-9a-f]{32}',remote)
 adb('shell','mkdir',remote);adb('shell','chmod','700',remote)
 adb('push',binary,remote+'/wrapper-fixture',log=out/'push.log');actual=adb('shell','sha256sum',remote+'/wrapper-fixture').stdout.decode().split()[0];assert actual==PIN
 adb('shell','chmod','700',remote+'/wrapper-fixture')
 try:
  p=adb('shell',remote+'/wrapper-fixture','--gles','2',timeout=150,check=False)
  assert len(p.stdout)+len(p.stderr)<=4*1024*1024
  (out/'stdout.txt').write_bytes(p.stdout);(out/'stderr.txt').write_bytes(p.stderr)
  candidates=[json.loads(line)for line in p.stdout.decode('utf8','replace').splitlines()if line.startswith('{')and line.endswith('}')];assert len(candidates)==1
  actual=candidates[0];(out/'report.json').write_text(json.dumps(actual,indent=2)+'\n')
  assert actual['positiveProfiles']==build['expectedPositiveProfiles']and actual['invalidOriginalProfiles']==build['expectedInvalidOriginalProfiles']
  assert actual['secondaryActivations']==build['expectedSecondaryActivations']and actual['newNormalAdapters']==build['expectedNewNormalAdapters']
  assert actual['requestedGLES']==2 and actual['actualGLVersion'].startswith('OpenGL ES 2.0 ')and actual['ownedContextClosed']
  assert not actual['GameFrame']and not actual['pixelReadbackCompared']
 finally:
  after=main_meta();assert before==after
 for name,digest in build['sourceBinding'].items():assert sha(WS/name)==digest
 receipt={'schema':'rrp-existing-Android-owned-LAB-wrapper-execution-v1','createdUTC':datetime.now(timezone.utc).isoformat(),'passed':p.returncode==0 and actual['passed'],'exitCode':p.returncode,'fixtureBuildReceipt':relative(source),'fixtureBuildReceiptSHA256':sha(source),'fixtureSHA256':PIN,'remoteOwnedDirectory':remote,'remoteSHA256Verified':True,'rawStdoutSHA256':sha(out/'stdout.txt'),'rawStderrSHA256':sha(out/'stderr.txt'),'reportSHA256':sha(out/'report.json'),'checks':actual['checks'],'actualGLVersion':actual['actualGLVersion'],'renderer':actual['renderer'],'mainClientBefore':before,'mainClientAfter':after,'mainCodeAndPIDPreserved':True,'mainClientAPKInstalledOrDataRead':False,'ActivityStarted':False,'GameFrame':False,'pixelReadbackCompared':False,'ownedContextClosed':actual['ownedContextClosed'],'sourceSHA256':sha(Path(__file__))}
 target=out/'execution-receipt.json';target.write_text(json.dumps(receipt,indent=2)+'\n');print(json.dumps({'passed':receipt['passed'],'checks':actual['checks'],'report':relative(target),'sha256':sha(target),'rawReport':relative(out/'report.json')}))
 if not receipt['passed']:raise SystemExit(1)
if __name__=='__main__':main()
