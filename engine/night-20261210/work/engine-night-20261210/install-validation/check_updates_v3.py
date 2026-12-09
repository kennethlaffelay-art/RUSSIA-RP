"""Install/update exact signed candidates on blank owned QA; never starts app."""
from pathlib import Path
import datetime,hashlib,importlib.util,json,re,sys,time
R=Path(__file__).resolve().parent;N=R.parent;W=N.parents[1]
s=importlib.util.spec_from_file_location('rrp_owned_qa',N/'android-lab/lab_common.py');qa=importlib.util.module_from_spec(s);s.loader.exec_module(qa)
PKG='com.russiarp.client'
CASES=[('base245','RUSSIA-RP-2.4.5.apk',99,'f08bf434f1c454166a2da72baa3d41f581ca3bb86c5555541f943ed2d88a2b31'),('full246','RUSSIA-RP-2.4.6.apk',100,'0c3285bace6df8aaea4c70332acbb220e7942658b0aa5cabb59bbc39c31919c7'),('compat246','RUSSIA-RP-2.4.6-compat.apk',100,'526b7302ca1c04dd372e76e66f3435990ebb94ef62786055df3d644b64193948'),('full246-again','RUSSIA-RP-2.4.6.apk',100,'0c3285bace6df8aaea4c70332acbb220e7942658b0aa5cabb59bbc39c31919c7')]
def now():return datetime.datetime.now(datetime.timezone.utc).isoformat()
def check_device():
 assert qa.adb('emu','avd','name').stdout.decode().splitlines()[0].strip()=='RussiaEngineEvening20261208'
 proc=json.loads((N/'android-lab/process.json').read_text());cfg=Path(proc['AVD'])/'config.ini';assert qa.sha(cfg)==proc['configurationSHA256']
def package():return qa.adb('shell','dumpsys','package',PKG).stdout.decode('utf8','replace')
def main():
 assert sys.argv[1:]==['--owned-blank-qa-only']
 check_device();assert qa.adb('shell','pm','path',PKG,check=False).stdout.strip()==b'','Requires empty owned QA package namespace'
 out=R/('result-'+datetime.datetime.now(datetime.timezone.utc).strftime('%Y%m%dT%H%M%SZ'));out.mkdir(exist_ok=False)
 result={'schema':'rrp246-owned-qa-package-update-v1','startedUTC':now(),'serial':'emulator-5610','adbPort':5062,'AVD':'RussiaEngineEvening20261208','physicalPhone':False,'GameFrameVerified':False,'activityStarted':False,'user5580Accessed':False,'appPrivateDataPreservationTested':False,'ownedQALauncherStoppedBeforeEveryInstall':True,'steps':[]}
 uid=None;first=None
 try:
  for label,name,version,digest in CASES:
   check_device()
   # The blank QA Nexus launcher retains deleted icon-resource APK descriptors.
   # Stop only this owned QA system launcher to release those old test APKs.
   qa.adb('shell','am','force-stop','com.google.android.apps.nexuslauncher',log=out/(label+'.owned-launcher-stop.txt'))
   qa.adb('shell','df','-k','/data',log=out/(label+'.storage-before.txt'))
   apk=W/'outputs'/name;assert qa.sha(apk)==digest
   start=time.monotonic();p=qa.adb('install','--streaming','--no-incremental','-r',apk,timeout=420,check=False,log=out/(label+'.install.txt'))
   step={'profile':label,'apkSHA256':digest,'versionCode':version,'installExitCode':p.returncode,'installOutput':(p.stdout+p.stderr).decode('utf8','replace').strip(),'seconds':time.monotonic()-start};result['steps'].append(step)
   assert p.returncode==0 and b'Success'in p.stdout,step['installOutput']
   dump=package();(out/(label+'.package.txt')).write_text(dump)
   actual=int(re.search(r'\bversionCode=(\d+)',dump)[1]);current_uid=int(re.search(r'\buserId=(\d+)',dump)[1]);current_first=re.search(r'firstInstallTime=([^\r\n]+)',dump)[1].strip()
   assert actual==version
   if uid is None:uid=current_uid;first=current_first
   assert current_uid==uid and current_first==first
   assert re.search(r'User 0:.*stopped=true',dump),'Package should remain stopped and never launched'
   assert not qa.adb('shell','pidof',PKG,check=False).stdout.strip(),'Application unexpectedly running'
   path=qa.adb('shell','pm','path',PKG).stdout.decode().strip();assert path.startswith('package:');path=path[8:]
   assert re.fullmatch(r'/data/app/[A-Za-z0-9_./=+~-]+/base\.apk',path),path
   remote=qa.adb('shell','sha256sum',path,timeout=120,log=out/(label+'.installed-sha256.txt')).stdout.decode().split()[0];assert remote==digest
   native_path=path.rsplit('/',1)[0]+'/lib/arm64/librrpshadows.so'
   native=qa.adb('shell','sha256sum',native_path,timeout=60,check=False,log=out/(label+'.native-sha256.txt'))
   native_sha=native.stdout.decode().split()[0]if native.returncode==0 else None
   expected_native='54b73f62d56b4a25122c5ad9ce689b6586b998141933d80645d83a50684f395d'if label.startswith('full246')else '9e0d510aef2e723eb7822deb1f9a761334742211b7aae737a1c0f38e876418d8'
   if expected_native:assert native_sha==expected_native,(native_sha,expected_native)
   step.update(installedAPKSHA256=remote,uid=current_uid,firstInstallTime=current_first,stoppedWithoutActivity=True,extractedSceneLibrarySHA256=native_sha,primaryCpuABI=re.search(r'primaryCpuAbi=([^\r\n]+)',dump)[1].strip())
   result['status']='in_progress';(out/'execution-receipt.json').write_text(json.dumps(result,indent=2)+'\n');print(json.dumps(step),flush=True)
  result.update(status='passed',UIDPreserved=True,firstInstallTimePreserved=True,configurationUnchanged=True,completedUTC=now())
 except Exception as e:
  result.update(status='failed',error=str(e),completedUTC=now());raise
 finally:
  (out/'execution-receipt.json').write_text(json.dumps(result,indent=2)+'\n');print(json.dumps({'status':result['status'],'receipt':str(out/'execution-receipt.json')}),flush=True)
if __name__=='__main__':main()
