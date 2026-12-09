"""Run source-bound GLSL only in an owned shell process on privateQA5610."""
from pathlib import Path
from datetime import datetime,timezone
import importlib.util,json,re,sys,uuid
sys.dont_write_bytecode=True
R=Path(__file__).resolve().parent;S=R.parents[1];W=R.parents[3]
helper=W/'work/engine-night-20261210/android-lab/lab_common.py';spec=importlib.util.spec_from_file_location('rrp246_skin_ownedQA',helper);lab=importlib.util.module_from_spec(spec);spec.loader.exec_module(lab)
def main_meta():
 t=lab.adb('shell','dumpsys','package','com.russiarp.client').stdout.decode('utf8','replace');return {'versionCodes':sorted(set(re.findall(r'versionCode=(\d+)',t))),'PID':lab.adb('shell','pidof','com.russiarp.client',check=False).stdout.decode().strip()}
def main():
 assert sys.argv[1:]==['--gpu-lease','granted'];receipt=R/'build-report.json';assert lab.sha(receipt)=='f4b2f2abea8afe2ef330ba4a8b2420166114ff4cf8fa6a0e3d4dcc5e80f40209';b=json.loads(receipt.read_bytes())
 for n,h in b['sourceBinding'].items():assert lab.sha(W/n)==h
 binary=W/b['artifact']['path'];assert binary.stat().st_size==1235600 and lab.sha(binary)=='dc30e11974c48300a496ec88626ddb78876e5746ddb01178ff348a0f6f16ecac'
 assert lab.adb('get-state').stdout.decode().strip()=='device'and lab.adb('emu','avd','name').stdout.decode().splitlines()[0]=='RussiaEngineEvening20261208'
 protected={}
 for name in('engine-graphics-20261209','engine-perf-20261209'):
  stage=W/'work'/name;q=stage/'qa.json';protected[str(q)]=lab.sha(q)
  for row in json.loads(q.read_bytes())['validations']:
   p=stage/'validation/qualification'/row['name'];assert lab.sha(p)==row['reportSHA256'];protected[str(p)]=row['reportSHA256']
  for n,h in json.loads((stage/'build/scene-build-report.json').read_bytes())['sourceSHA256'].items():assert lab.sha(stage/n)==h;protected[str(stage/n)]=h
 before=main_meta();assert not before['PID'];packages=lab.adb('shell','pm','list','packages','-f').stdout
 uid=uuid.uuid4().hex;out=R/('result-'+uid[:8]);out.mkdir(exist_ok=False);remote='/data/local/tmp/rrp246-skin-shader-q01a2324a-'+uid;assert re.fullmatch('/data/local/tmp/rrp246-skin-shader-q01a2324a-[0-9a-f]{32}',remote)
 lab.adb('shell','mkdir',remote);lab.adb('shell','chmod','700',remote);lab.adb('push',binary,remote+'/skin-fixture',log=out/'push.log');assert lab.adb('shell','sha256sum',remote+'/skin-fixture').stdout.decode().split()[0]==lab.sha(binary);lab.adb('shell','chmod','700',remote+'/skin-fixture')
 try:
  p=lab.adb('shell',remote+'/skin-fixture',timeout=120,check=False);assert len(p.stdout)+len(p.stderr)<=2*1024**2;(out/'stdout.txt').write_bytes(p.stdout);(out/'stderr.txt').write_bytes(p.stderr)
  lines=[json.loads(line)for line in p.stdout.decode('utf8','replace').splitlines()if line.startswith('{')and line.endswith('}')];assert len(lines)==1;actual=lines[0];(out/'report.json').write_text(json.dumps(actual,indent=2)+'\n')
 finally:
  after=main_meta();assert before==after and lab.adb('shell','pm','list','packages','-f').stdout==packages
 for n,h in b['sourceBinding'].items():assert lab.sha(W/n)==h
 for n,h in protected.items():assert lab.sha(Path(n))==h
 result={'schema':'rrp246-exact-skin-Android-ES2-execution-v1','createdUTC':datetime.now(timezone.utc).isoformat(),'passed':p.returncode==0 and actual['passed'],'exitCode':p.returncode,'buildReceiptSHA256':lab.sha(receipt),'fixtureSHA256':lab.sha(binary),'remoteOwnedDirectory':remote,'remoteSHA256Verified':True,'rawStdoutSHA256':lab.sha(out/'stdout.txt'),'rawStderrSHA256':lab.sha(out/'stderr.txt'),'reportSHA256':lab.sha(out/'report.json'),'checks':actual['checks'],'actualGLVersion':actual['actualGLVersion'],'renderer':actual['renderer'],'mainClientBefore':before,'mainClientAfter':after,'packageInventoryUnchanged':True,'old244245SourceAndSealsUnchanged':{str(Path(n).relative_to(W)).replace('\\','/'):h for n,h in protected.items()},'ownedContextClosed':actual['ownedContextClosed'],'sourceSHA256':lab.sha(Path(__file__)),'helperSHA256':lab.sha(helper),'PackageInstalled':False,'ActivityStarted':False,'MainClientAPKOrDataRead':False,'actualGame':False,'physicalGPU':False,'scope':'Exact28programs/17constantweightcases on privateQA A30 x86_64 public softwareGLES2. No nativeGame/frame, phone, currentpose frequency or installation test.'}
 target=out/'execution-receipt.json';target.write_text(json.dumps(result,indent=2)+'\n');print(json.dumps({'passed':result['passed'],'report':target.relative_to(W).as_posix(),'sha256':lab.sha(target),'actual':actual}))
 if not result['passed']:raise SystemExit(1)
if __name__=='__main__':main()
