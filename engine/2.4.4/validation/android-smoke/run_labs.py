"""Install/run ONLY uniquely owned headless LAB packages, never main client."""
from datetime import datetime,timezone
from pathlib import Path,PurePosixPath
import argparse,json,re,time,uuid
from lab_common import *
def owned_package(value):
 assert value in{PREFIX+v[0]for v in ABIS.values()},'Only this task exact LAB packages permitted'
 return value
def package_path(pkg):
 owned_package(pkg);p=adb('shell','pm','path',pkg,check=False)
 text=p.stdout.decode('utf8','replace').strip()
 if not text:return None
 lines=text.splitlines();assert len(lines)==1 and lines[0].startswith('package:'),'Unexpected package/split layout'
 path=lines[0][8:];assert re.fullmatch(r'/data/app/[A-Za-z0-9._~+/=-]+/base\.apk',path)and'..'not in PurePosixPath(path).parts
 return path
def remote_sha(path):
 text=adb('shell','sha256sum',path).stdout.decode('ascii').strip();digest=text.split()[0]
 assert re.fullmatch('[0-9a-f]{64}',digest);return digest
def check_existing_ownership(pkg,current_sha,record):
 owned_package(pkg)
 assert record is not None,'Preexisting LAB package has no this-runner ownership receipt; refusing replacement'
 assert record['owner']=='graphics244-q01a2324a'and record['deviceSerial']==SERIAL and record['package']==pkg
 assert record['APK_SHA256']==current_sha,'Preexisting package bytes changed; refusing replacement'
 old=source_file(record['APK']);assert sha(old)==record['APK_SHA256']
 assert certificate(old)==record['signerCertificateSHA256'],'Saved LAB signer ownership changed'
 return True
def main():
 p=argparse.ArgumentParser();p.add_argument('--lab-report',required=True);p.add_argument('--allow-lab-install',action='store_true');p.add_argument('--gpu-lease',choices=('granted',));p.add_argument('--contextless-only',action='store_true');p.add_argument('--cycles',type=int,default=5);a=p.parse_args()
 assert a.allow_lab_install,'Explicit authorized LAB install flag required';assert a.contextless_only or a.gpu_lease=='granted','Parent GPU lease required before any EGL tests';assert 1<=a.cycles<=8
 report_path=Path(a.lab_report).resolve();assert report_path.is_relative_to(OUT.resolve())and report_path.stat().st_size<1024*1024
 build=json.loads(report_path.read_text('utf8'));assert build['schema']=='rrp-headless-android-smoke-lab-build-v1'
 native_path,native,native_sha=read_native_report(source_file(build['nativeBuildReport']),build['nativeBuildReportSHA256'])
 for name,digest in build['sourcePins'].items():assert sha(source_file(name))==digest,('LAB source pin',name)
 assert adb('get-serialno').stdout.decode().strip()==SERIAL
 assert adb('shell','getprop','ro.kernel.qemu').stdout.decode().strip()=='1','Only the specified existing emulator is permitted'
 device={'serial':SERIAL,'adbPort':PORT,'SDK':adb('shell','getprop','ro.build.version.sdk').stdout.decode().strip(),'ABIList':adb('shell','getprop','ro.product.cpu.abilist').stdout.decode().strip(),'nativeBridge':adb('shell','getprop','ro.dalvik.vm.native.bridge').stdout.decode().strip()}
 assert int(device['SDK'])>=26
 run=uuid.uuid4().hex;out=OUT/('result-'+native_sha[:12]+'-'+run[:8]);out.mkdir(exist_ok=False)
 ownership=OUT/'device-ownership';ownership.mkdir(exist_ok=True);results=[]
 for abi,row in build['APKs'].items():
  assert abi in ABIS;pkg=owned_package(row['package']);assert pkg==PREFIX+ABIS[abi][0]
  apk=source_file(row['file']);assert apk.stat().st_size==row['bytes']and sha(apk)==row['sha256'];assert certificate(apk)==row['signerCertificateSHA256']==build['signerCertificateSHA256']
  current=package_path(pkg);owned=ownership/(ABIS[abi][0]+'.json')
  if current is not None:check_existing_ownership(pkg,remote_sha(current),json.loads(owned.read_text('utf8'))if owned.exists()else None)
  install=adb('install','-r','--no-streaming','--no-incremental','--abi',abi,apk,timeout=120,log=out/(ABIS[abi][0]+'-install.log'))
  assert b'Success'in install.stdout,'LAB APK install failed'
  remote=package_path(pkg);assert remote is not None and remote_sha(remote)==row['sha256'],'Installed LAB bytes mismatch'
  identity={'schema':'rrp-graphics244-lab-device-ownership-v1','owner':'graphics244-q01a2324a','deviceSerial':SERIAL,'package':pkg,'APK':row['file'],'APK_SHA256':row['sha256'],'signerCertificateSHA256':row['signerCertificateSHA256'],'proof':'device APK SHA256 equals locally apksigner-verified saved LAB artifact'}
  owned.write_text(json.dumps(identity,indent=2)+'\n')
  package=adb('shell','dumpsys','package',pkg).stdout.decode('utf8','replace');assert 'primaryCpuAbi='+abi in package
  (out/(ABIS[abi][0]+'-package.txt')).write_text(package,'utf8')
  nonce=uuid.uuid4().hex;adb('shell','am','force-stop',pkg)
  instrument=adb('shell','am','instrument','-w','-r','-e','run',nonce,'-e','cycles',a.cycles,'-e','egl','false'if a.contextless_only else'true',pkg+'/com.russiarp.graphics244qa.SmokeInstrumentation',timeout=150,check=False,log=out/(ABIS[abi][0]+'-instrument.log'))
  try:
   data=adb('exec-out','run-as',pkg,'cat','files/report-'+nonce+'.json',timeout=20).stdout
   assert 0<len(data)<=2*1024*1024;actual=json.loads(data);assert actual['run']==nonce and actual['package']==pkg
   assert actual['process64Bit']==(abi!='armeabi-v7a');assert actual['EGLRequested']==(not a.contextless_only)
   assert not actual['GameStarted']and not actual['physicalGameFrameVerified']and not actual['mainClientDataAccessed']and not actual['ActivityStarted']
   target=out/(ABIS[abi][0]+'-report.json');target.write_bytes(data)
   expected=a.cycles*(1 if a.contextless_only else 3);assert not actual['passed']or len(actual['results'])==expected
   available=actual['allRequestedGLESAvailable'];result={'ABI':abi,'package':pkg,'passed':actual['passed']and available,'supportedStagesPassed':actual['passed'],'allRequestedGLESAvailable':available,'checks':actual['checks'],'report':relative(target),'reportSHA256':sha(target),'APK_SHA256':row['sha256'],'nativeSHA256':row['nativeSHA256'],'primaryCpuABI':abi,'process64Bit':actual['process64Bit'],'instrumentationExitCode':instrument.returncode,'translatedARM':abi!='x86_64','actualGLVersions':sorted({x['actualGLVersion']for x in actual['results']if'actualGLVersion'in x}),'renderers':sorted({x['renderer']for x in actual['results']if'renderer'in x}),'unsupportedStages':[x for x in actual['results']if x.get('supported')is False]}
  except Exception as error:result={'ABI':abi,'package':pkg,'passed':False,'error':str(error),'instrumentationExitCode':instrument.returncode}
  finally:adb('shell','am','force-stop',pkg)
  results.append(result);print(json.dumps(result),flush=True)
 native_still_pinned(native_path,native,native_sha)
 result={'schema':'rrp-headless-android-scene-smoke-matrix-v1','createdUTC':datetime.now(timezone.utc).isoformat(),'passed':all(x['passed']for x in results)and len(results)==3,'device':device,'nativeBuildReportSHA256':native_sha,'LABBuildReport':relative(report_path),'LABBuildReportSHA256':sha(report_path),'runnerSHA256':sha(Path(__file__)),'commonSHA256':sha(OUT/'lab_common.py'),'cycles':a.cycles,'EGLExecuted':not a.contextless_only,'matrix':results,'mainClientAPKInstalledOrUpdated':False,'mainClientDataAccessed':False,'ActivityStarted':False,'AVDCreatedRestartedOrStopped':False,'GameFrame':False,'physicalPhoneOrARMGPU':False,'scope':'Android loader/JNI/fail-closed no-Game behavior and Java EGL lifecycle; ARM runs translated on the existing x86 emulator, not native physical ARM hardware.'}
 target=out/'matrix-report.json';target.write_text(json.dumps(result,indent=2)+'\n');print(json.dumps({'passed':result['passed'],'report':relative(target),'sha256':sha(target)}))
 if not result['passed']:raise SystemExit(1)
if __name__=='__main__':main()
