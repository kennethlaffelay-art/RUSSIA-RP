"""Run only the standalone owned sky/cloud fixture on the existing emulator, no app install."""
from pathlib import Path
from datetime import datetime,timezone
import importlib.util,json,re,sys,uuid
sys.dont_write_bytecode=True
R=Path(__file__).resolve().parent;W=R.parents[3]
G=W/'work/engine-graphics-20261209';P=W/'work/engine-perf-20261209'
spec=importlib.util.spec_from_file_location('rrp_sky_lab_helpers',W/'work/engine-night-20261210/android-lab/lab_common.py');lab=importlib.util.module_from_spec(spec);spec.loader.exec_module(lab)
def main_meta():
 t=lab.adb('shell','dumpsys','package','com.russiarp.client').stdout.decode('utf8','replace')
 return {'versionCodes':sorted(set(re.findall(r'versionCode=(\d+)',t))),'PID':lab.adb('shell','pidof','com.russiarp.client',check=False).stdout.decode().strip()}
def main():
 assert sys.argv[1:]==['--gpu-lease','granted']
 receipt=R/'build-report.json';assert lab.sha(receipt)=='aa0935bc9cb3ed514ecfded8cb4c5293998e498947116b1e22c110c262f41256';build=json.loads(receipt.read_bytes())
 for name,pin in build['sourceBinding'].items():assert lab.sha(W/name)==pin
 binary=W/build['artifact']['path'];assert lab.sha(binary)==build['artifact']['sha256']=='589b47d619a160d8f8e38b94c78c43e0c7eb01ee96cde83476ca33325434c0fe'and binary.stat().st_size==1192360
 protected={}
 for stage,reportSHA,qaSHA in((G,'314740203267724b963c6175b49b685d4fed4a2ca1e7e2cc4311389f50d3a217','c4f21c6f43cb7637dc868de40124d4c91ca62045c54b62fadaa88c39de58a7b6'),(P,'1a245a0c5a206b80546e68d8d289c243f3d3a38ec9cdc616f28e8e4e5569b479','87bb261b313443cb11283b86d07a03c19be55590af42a6dd1deb6b6db3b4615b')):
  b=stage/'build/scene-build-report.json';q=stage/'qa.json';assert lab.sha(b)==reportSHA and lab.sha(q)==qaSHA
  protected[str(b)]=reportSHA;protected[str(q)]=qaSHA
  for name,pin in json.loads(b.read_bytes())['sourceSHA256'].items():assert lab.sha(stage/name)==pin;protected[str(stage/name)]=pin
  for row in json.loads(q.read_bytes())['validations']:
   p=stage/'validation/qualification'/row['name'];assert lab.sha(p)==row['reportSHA256'];protected[str(p)]=row['reportSHA256']
 assert lab.adb('get-state').stdout.decode().strip()=='device'
 before=main_meta();assert not before['PID'],'Main game is active; isolated fixture postponed'
 run=uuid.uuid4().hex;out=R/('result-'+run[:8]);out.mkdir(exist_ok=False)
 remote='/data/local/tmp/rrp-sky-lab-q01a2324a-sky-v2-recheck-'+run
 assert re.fullmatch('/data/local/tmp/rrp-sky-lab-q01a2324a-sky-v2-recheck-[0-9a-f]{32}',remote)
 lab.adb('shell','mkdir',remote);lab.adb('shell','chmod','700',remote);lab.adb('push',binary,remote+'/sky-fixture',log=out/'push.log');assert lab.adb('shell','sha256sum',remote+'/sky-fixture').stdout.decode().split()[0]==build['artifact']['sha256'];lab.adb('shell','chmod','700',remote+'/sky-fixture')
 try:
  result=lab.adb('shell',remote+'/sky-fixture',timeout=90,check=False);assert len(result.stdout)+len(result.stderr)<=2*1024**2
  (out/'stdout.txt').write_bytes(result.stdout);(out/'stderr.txt').write_bytes(result.stderr)
  lines=[json.loads(line)for line in result.stdout.decode('utf8','replace').splitlines()if line.startswith('{')and line.endswith('}')];assert len(lines)==1
  actual=lines[0];(out/'report.json').write_text(json.dumps(actual,indent=2)+'\n')
 finally:
  after=main_meta();assert before==after
 for name,pin in build['sourceBinding'].items():assert lab.sha(W/name)==pin
 for name,pin in protected.items():assert lab.sha(Path(name))==pin
 report={'schema':'rrp-owned-sky-cloud-privateQA-Android-ES2-V2-recheck','createdUTC':datetime.now(timezone.utc).isoformat(),'passed':result.returncode==0 and actual['passed'],'exitCode':result.returncode,'buildReceiptSHA256':lab.sha(receipt),'fixtureSHA256':lab.sha(binary),'remoteOwnedDirectory':remote,'remoteSHA256Verified':True,'rawStdoutSHA256':lab.sha(out/'stdout.txt'),'rawStderrSHA256':lab.sha(out/'stderr.txt'),'reportSHA256':lab.sha(out/'report.json'),'checks':actual['checks'],'actualGLVersion':actual['actualGLVersion'],'renderer':actual['renderer'],'mainClientBefore':before,'mainClientAfter':after,'mainCodeAndPIDPreserved':True,'publishedRuntimeAndQualificationPinsUnchanged':{str(Path(n).relative_to(W)).replace('\\','/'):h for n,h in protected.items()},'ownedContextClosed':actual['ownedContextClosed'],'sourceSHA256':lab.sha(Path(__file__)),'AndroidPackageInstalled':False,'ActivityStarted':False,'MainClientAPKOrDataRead':False,'actualGame':False,'nativeProducer':False,'physicalGPU':False,'scope':'Standalone x86_64 process on task-owned emulator-5610/private ADB5062, public GLES2 SwiftShader, no app replacement or native hook.'}
 target=out/'execution-receipt.json';target.write_text(json.dumps(report,indent=2)+'\n');print(json.dumps({'passed':report['passed'],'report':target.relative_to(W).as_posix(),'sha256':lab.sha(target),'actual':actual}))
 if not report['passed']:raise SystemExit(1)
if __name__=='__main__':main()
