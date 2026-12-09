"""Wrap only new245 LAB actions with original-source/main-client guards."""
from datetime import datetime,timezone
from pathlib import Path
import json,re,sys
from lab_common import *
ORIGIN=WS/'work/engine-graphics-20261209/validation/android-smoke'
def main_meta():
 text=adb('shell','dumpsys','package','com.russiarp.client').stdout.decode('utf8','replace')
 return {'versionCodes':sorted(set(re.findall(r'versionCode=(\d+)',text))),'PID':adb('shell','pidof','com.russiarp.client',check=False).stdout.decode().strip()}
def main():
 assert sys.argv[1:]==['--gpu-lease','granted']
 report=OUT/'build-1a245a0c5a20-38fb21fe37/lab-build-report.json';assert sha(report)=='b6e7dece4a1f166bf97ab6dca9f60c5954dc71e418503088a5b446e63e4f83bc'
 protected={str((ORIGIN/name).relative_to(WS)).replace('\\','/'):sha(ORIGIN/name)for name in('ShadowBridge.java','SmokeInstrumentation.java','lab_common.py','build_labs.py','run_labs.py','test_guards.py','execute_wrapper_v2.py','execute_wrapper.py')}
 derivation=json.loads((OUT/'source-derivation.json').read_bytes())
 for row in derivation['files']:assert sha(WS/row['origin'])==row['originSHA256']and sha(WS/row['target'])==row['targetSHA256']
 before=main_meta();assert before['versionCodes']==['91']
 try:
  p=run([sys.executable,OUT/'run_labs.py','--lab-report',report,'--allow-lab-install','--gpu-lease','granted','--cycles','5'],timeout=200,check=False)
  assert len(p.stdout)+len(p.stderr)<2*1024**2
  (OUT/'actual-matrix.stdout.txt').write_bytes(p.stdout);(OUT/'actual-matrix.stderr.txt').write_bytes(p.stderr)
  lines=[json.loads(line)for line in p.stdout.decode('utf8','replace').splitlines()if line.startswith('{')and line.endswith('}')];last=lines[-1];matrix=source_file(last['report']);assert sha(matrix)==last['sha256'];j=json.loads(matrix.read_bytes())
 finally:after=main_meta();assert before==after
 for name,pin in protected.items():assert sha(WS/name)==pin
 result={'schema':'rrp245-isolated-Android-native-matrix-guarded-execution','createdUTC':datetime.now(timezone.utc).isoformat(),'passed':p.returncode==0 and j['passed'],'exitCode':p.returncode,'matrixReport':relative(matrix),'matrixReportSHA256':sha(matrix),'LABBuildReceipt':relative(report),'LABBuildReceiptSHA256':sha(report),'nativeBuildReportSHA256':j['nativeBuildReportSHA256'],'totalChecks':sum(row['checks']for row in j['matrix']),'mainClientBefore':before,'mainClientAfter':after,'mainCodeAndPIDPreserved':True,'original244EightLABSourcePinsUnchanged':protected,'rawStdoutSHA256':sha(OUT/'actual-matrix.stdout.txt'),'rawStderrSHA256':sha(OUT/'actual-matrix.stderr.txt'),'requestedGLES':[2],'ES3RequestedOrQualified':False,'GameFrame':False,'physicalPhoneOrARMGPU':False,'sourceSHA256':sha(Path(__file__))}
 target=OUT/'guarded-matrix-execution.json';assert not target.exists();target.write_text(json.dumps(result,indent=2)+'\n');print(json.dumps({'passed':result['passed'],'checks':result['totalChecks'],'matrix':relative(matrix),'matrixSHA256':sha(matrix),'guardedReceiptSHA256':sha(target)}))
 if not result['passed']:raise SystemExit(1)
if __name__=='__main__':main()
