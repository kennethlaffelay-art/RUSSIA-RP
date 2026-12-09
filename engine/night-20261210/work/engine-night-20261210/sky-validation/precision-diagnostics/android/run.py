"""Use root-granted private QA lease only; no APK/activity or main-client access."""
from pathlib import Path
from datetime import datetime,timezone
import hashlib,importlib.util,json,re,sys,uuid
sys.dont_write_bytecode=True
R=Path(__file__).resolve().parent;W=R.parents[4];LAB=W/'work/engine-night-20261210/android-lab'
def sha(b):return hashlib.sha256(b).hexdigest()
def main():
 assert sys.argv[1:]==['--gpu-lease','granted']
 helpers={LAB/'lab_common.py':'26194e13c5a329685267261d89caab3bfdf7674dca301fbe45a91906f51e9a5f',LAB/'start_existing.py':'f73d570e1ebc707898d7770c4f0bb149aaf194df48463290865a3f1c078abed0',LAB/'process.json':'11aa1f2fb5b35f5aefc489021b05b16a36a522067b6d91958712872ae2cff03c'}
 for p,h in helpers.items():assert sha(p.read_bytes())==h
 s=importlib.util.spec_from_file_location('rrp_normalization_owned_qa',LAB/'lab_common.py');lab=importlib.util.module_from_spec(s);s.loader.exec_module(lab)
 buildpath=R/'build-report.json';assert sha(buildpath.read_bytes())=='69889acaec39c9ecb1d07dc6a62aa55cbdb53ba731f23a4963db4a9c7e4708b1';build=json.loads(buildpath.read_bytes());binary=W/build['artifact']['path'];assert sha(binary.read_bytes())==build['artifact']['sha256']=='8d020d42c01951431d3daab3aba3281e70d058948d85861ebfa5d42d1bb8a0cf'and binary.stat().st_size==479576
 for n,h in build['sourceBinding'].items():assert sha((W/n).read_bytes())==h
 protected=json.loads((W/'work/engine-night-20261210/sky/android-v3/result-e4c5fa9f/execution-receipt.json').read_bytes())['publishedRuntimeAndQualificationPinsUnchanged']
 for n,h in protected.items():assert sha((W/n).read_bytes())==h
 assert lab.adb('get-state').stdout.decode().strip()=='device'
 def state():
  name=lab.adb('emu','avd','name').stdout.decode().splitlines();assert name[0]=='RussiaEngineEvening20261208'
  packages=lab.adb('shell','pm','list','packages').stdout;assert len(packages)<256*1024 and b'com.russiarp.client'not in packages
  return {'AVDName':name[0],'serial':'emulator-5610','adbPort':5062,'AndroidAPI':lab.adb('shell','getprop','ro.build.version.sdk').stdout.decode().strip(),'packageInventorySHA256':sha(packages)}
 before=state();assert before['AndroidAPI']=='30'
 run=uuid.uuid4().hex;out=R/('result-'+run[:8]);out.mkdir(exist_ok=False);remote='/data/local/tmp/rrp-night-normalization-'+run;assert re.fullmatch('/data/local/tmp/rrp-night-normalization-[0-9a-f]{32}',remote)
 lab.adb('shell','mkdir',remote);lab.adb('shell','chmod','700',remote);lab.adb('push',binary,remote+'/fixture',log=out/'push.log');assert lab.adb('shell','sha256sum',remote+'/fixture').stdout.decode().split()[0]==build['artifact']['sha256'];lab.adb('shell','chmod','700',remote+'/fixture')
 try:
  p=lab.adb('shell',remote+'/fixture',timeout=90,check=False);assert len(p.stdout)+len(p.stderr)<=512*1024;(out/'stdout.txt').write_bytes(p.stdout);(out/'stderr.txt').write_bytes(p.stderr)
  lines=[json.loads(line)for line in p.stdout.decode('utf8','replace').splitlines()if line.startswith('{')and line.endswith('}')];assert len(lines)==1;actual=lines[0];(out/'report.json').write_text(json.dumps(actual,indent=2)+'\n')
 finally:after=state();assert before==after
 for n,h in build['sourceBinding'].items():assert sha((W/n).read_bytes())==h
 for n,h in protected.items():assert sha((W/n).read_bytes())==h
 for path,h in helpers.items():assert sha(path.read_bytes())==h
 result={'schema':'rrp-independent-normalization-privateQA-Android-execution-v1','createdUTC':datetime.now(timezone.utc).isoformat(),'executionPassed':p.returncode==0 and actual['executionPassed'],'exitCode':p.returncode,'buildReceiptSHA256':sha(buildpath.read_bytes()),'fixtureSHA256':sha(binary.read_bytes()),'rawStdoutSHA256':sha((out/'stdout.txt').read_bytes()),'rawStderrSHA256':sha((out/'stderr.txt').read_bytes()),'reportSHA256':sha((out/'report.json').read_bytes()),'AVDBefore':before,'AVDAfter':after,'remoteOwnedDirectory':remote,'remoteSHA256Verified':True,'helperPins':{path.relative_to(W).as_posix():h for path,h in helpers.items()},'protectedPublishedSourcePins':protected,'sourceSHA256':sha(Path(__file__).read_bytes()),'actualGame':False,'nativeTransport':False,'AndroidPackageInstalled':False,'ActivityStarted':False,'MainClientAPKOrDataRead':False,'physicalGPU':False,'ownedContextClosed':actual['ownedContextClosed'],'scope':'Own standalone x86_64 process only on pre-created task QA AVD5610/ADB5062; software public GLES2 SwiftShader, root-granted exclusive fixture lease.'}
  # A passed execution only establishes valid draws/readbacks; numeric errors remain observations.
 target=out/'execution-receipt.json';target.write_text(json.dumps(result,indent=2)+'\n');print(json.dumps({'executionPassed':result['executionPassed'],'receipt':target.relative_to(W).as_posix(),'sha256':sha(target.read_bytes()),'observations':[{k:row[k]for k in('normalization','case','mode','maxAbsoluteError')}for row in actual['observations']]}))
 if not result['executionPassed']:raise SystemExit(1)
if __name__=='__main__':main()
