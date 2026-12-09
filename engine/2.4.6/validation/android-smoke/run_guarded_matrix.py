"""Run exact new246LAB packages on private QA AVD; main-client controls absent."""
from pathlib import Path
from datetime import datetime,timezone
import json,sys
from lab_common import *
N=W=WS/'work/engine-night-20261210'
def snapshot():
 name=adb('emu','avd','name').stdout.decode().splitlines();assert name[0]=='RussiaEngineEvening20261208'
 packages=adb('shell','pm','list','packages').stdout.decode().splitlines();assert all(x.startswith('package:')for x in packages);names={x[8:]for x in packages};assert 'com.russiarp.client'not in names
 return {'AVDName':name[0],'serial':SERIAL,'adbPort':PORT,'packages':names}
def main():
 assert sys.argv[1:]==['--gpu-lease','granted']
 build=OUT/'build-50a0d12957db-e9a3ffdeb4/lab-build-report.json';assert sha(build)=='072fc670b3b500a5fc2742d333d67551defcddb108f4308e60978468d88d52f4'
 parent=N/'sky/android-v3/result-e4c5fa9f/execution-receipt.json';protected=json.loads(parent.read_bytes())['publishedRuntimeAndQualificationPinsUnchanged']
 for name,pin in protected.items():assert sha(WS/name)==pin
 derivation=json.loads((OUT/'source-derivation.json').read_bytes())
 for row in derivation['files']:assert sha(WS/row['origin'])==row['originSHA256']and sha(WS/row['target'])==row['targetSHA256']
 before=snapshot();allowed={PREFIX+x[0]for x in ABIS.values()};assert before['AVDName']=='RussiaEngineEvening20261208'
 try:
  p=run([sys.executable,OUT/'run_labs.py','--lab-report',build,'--allow-lab-install','--gpu-lease','granted','--cycles','5'],timeout=250,check=False);assert len(p.stdout)+len(p.stderr)<=2*1024**2
  (OUT/'actual-matrix.stdout.txt').write_bytes(p.stdout);(OUT/'actual-matrix.stderr.txt').write_bytes(p.stderr)
  lines=[json.loads(line)for line in p.stdout.decode('utf8','replace').splitlines()if line.startswith('{')and line.endswith('}')];assert lines;last=lines[-1];matrix=source_file(last['report']);assert sha(matrix)==last['sha256'];j=json.loads(matrix.read_bytes())
 finally:
  after=snapshot();assert before['AVDName']==after['AVDName']and before['serial']==after['serial'];assert before['packages']-allowed==after['packages']-allowed
 for name,pin in protected.items():assert sha(WS/name)==pin
 for row in derivation['files']:assert sha(WS/row['origin'])==row['originSHA256']and sha(WS/row['target'])==row['targetSHA256']
 result={'schema':'rrp246-privateQA-native-matrix-guarded-execution-v1','createdUTC':datetime.now(timezone.utc).isoformat(),'passed':p.returncode==0 and j['passed'],'exitCode':p.returncode,'matrixReport':relative(matrix),'matrixReportSHA256':sha(matrix),'LABBuildReceipt':relative(build),'LABBuildReceiptSHA256':sha(build),'nativeBuildReportSHA256':j['nativeBuildReportSHA256'],'totalChecks':sum(row['checks']for row in j['matrix']),'QAAVD':before['AVDName'],'deviceSerial':SERIAL,'ADBPort':PORT,'onlyNew246LABPackagesAdded':sorted(after['packages']-before['packages']),'foreignPackageInventoryUnchanged':True,'mainClientInstalledOrStarted':False,'mainClientAPKOrDataRead':False,'oldPublishedPinsUnchanged':protected,'rawStdoutSHA256':sha(OUT/'actual-matrix.stdout.txt'),'rawStderrSHA256':sha(OUT/'actual-matrix.stderr.txt'),'requestedGLES':[2],'ES3RequestedOrQualified':False,'GameFrame':False,'physicalPhoneOrARMGPU':False,'sourceSHA256':sha(Path(__file__))}
 target=OUT/'guarded-matrix-execution.json';assert not target.exists();target.write_text(json.dumps(result,indent=2)+'\n');print(json.dumps({'passed':result['passed'],'checks':result['totalChecks'],'matrix':relative(matrix),'matrixSHA256':sha(matrix),'guardedReceiptSHA256':sha(target)}))
 if not result['passed']:raise SystemExit(1)
if __name__=='__main__':main()
