"""Run only the source-bound standalone ELF on leased5610/private5062.

No package install/activity/force-stop/root/settings/emulator control is used.
The already-installed main client must remain stopped and have no process.
"""
from pathlib import Path
from datetime import datetime,timezone
import argparse,hashlib,importlib.util,json,re,sys,uuid
sys.dont_write_bytecode=True
R=Path(__file__).resolve().parent;N=R.parents[3];W=N.parents[1]
HELPER=N/'android-lab/lab_common.py'
spec=importlib.util.spec_from_file_location('rrp_V7_all_relative_owned_lab',HELPER);lab=importlib.util.module_from_spec(spec);spec.loader.exec_module(lab)
GUARD=N/'lights/translation-research/proposal-v6/android/result-f5fe3c8bafd8/canonical246-inputs-before-after.json'
GUARD_SHA='718d5bcde1f60aaa10d8d5dde950e8da1b739a6901917aa658373555e2838ee4'
def sha(b):return hashlib.sha256(b).hexdigest()
def checked_path(value):
 assert isinstance(value,str)and value.startswith(('work/','outputs/'))and'\\'not in value and':'not in value
 assert all(p not in('..','.codex','private','.ssh','.aws','.git')for p in Path(value).parts)
 assert Path(value).suffix.lower()not in('.key','.jks','.keystore','.p12','.pfx')and Path(value).name!='.env'
 p=W/value;assert p.is_relative_to(W);return p
def pins_check(pins):
 for name,pin in pins.items():assert re.fullmatch('[a-f0-9]{64}',pin)and lab.sha(checked_path(name))==pin,(name,'source/canonical hash differs')
def package_snapshot(out,label):
 p=lab.adb('shell','pm','list','packages','-3').stdout;lines=sorted(p.decode().splitlines());assert len(lines)==4 and'package:com.russiarp.client'in lines
 main=lab.adb('shell','pm','path','com.russiarp.client').stdout;assert main.decode().strip().startswith('package:')
 pid=lab.adb('shell','pidof','com.russiarp.client',check=False).stdout;assert not pid.strip(),'Main client unexpectedly running; no force-stop will be performed'
 status=lab.adb('shell','dumpsys','package','com.russiarp.client').stdout;assert re.search(rb'User\s+0:.*\bstopped=true\b',status),'Main package must already be stopped'
 (out/('packages-'+label+'.txt')).write_bytes(p);(out/('main-package-'+label+'.txt')).write_bytes(status)
 return {'sortedPackages':lines,'mainPathSHA256':sha(main),'mainPIDEmpty':True,'mainStopped':True,'packageDumpSHA256':sha(status)}
def main():
 ap=argparse.ArgumentParser();ap.add_argument('--gpu-lease',choices=['granted'],required=True);ap.add_argument('--build-report',type=Path,required=True);ap.add_argument('--build-report-sha256',required=True);a=ap.parse_args()
 receipt=a.build_report.resolve();assert receipt.is_relative_to(R)and sha(receipt.read_bytes())==a.build_report_sha256;build=json.loads(receipt.read_bytes());pins_check(build['sourceBinding'])
 artifact=build['artifact'];binary=checked_path(artifact['path']);assert binary.is_relative_to(R)and 0<binary.stat().st_size==artifact['bytes']<=16*1024**2 and lab.sha(binary)==artifact['sha256']
 assert sha(GUARD.read_bytes())==GUARD_SHA;canonical=json.loads(GUARD.read_bytes())['sourceBinding'];assert len(canonical)==1278;pins_check(canonical)
 owner=json.loads((N/'android-lab/process.json').read_bytes());assert owner['serial']=='emulator-5610'and owner['adbPort']==5062 and owner['AVDName']=='RussiaEngineEvening20261208'and owner['RAMMiB']==1536
 config=Path(owner['AVD'])/'config.ini';before_config=lab.sha(config);assert before_config==owner['configurationSHA256']
 assert lab.adb('get-state').stdout.decode().strip()=='device';assert lab.adb('emu','avd','name').stdout.decode().splitlines()[0]==owner['AVDName']
 run=uuid.uuid4().hex;out=R/('result-'+run[:12]);out.mkdir(exist_ok=False);packages_before=package_snapshot(out,'before');uid=lab.adb('shell','id').stdout.decode().strip();(out/'shell-id.txt').write_text(uid+'\n')
 remote='/data/local/tmp/rrp-night-all-relative-v7-q01a2324a-'+run;assert re.fullmatch('/data/local/tmp/rrp-night-all-relative-v7-q01a2324a-[a-f0-9]{32}',remote)
 lab.adb('shell','test','!','-e',remote);lab.adb('shell','mkdir',remote);lab.adb('shell','chmod','700',remote);target=remote+'/v7-fixture';lab.adb('push',binary,target,log=out/'push.log');assert lab.adb('shell','sha256sum',target).stdout.decode().split()[0]==artifact['sha256'];lab.adb('shell','chmod','700',target)
 p=lab.adb('shell',target,timeout=240,check=False);assert len(p.stdout)+len(p.stderr)<=2*1024**2;(out/'stdout.txt').write_bytes(p.stdout);(out/'stderr.txt').write_bytes(p.stderr)
 packages_after=package_snapshot(out,'after');assert packages_before['sortedPackages']==packages_after['sortedPackages']and packages_before['mainPathSHA256']==packages_after['mainPathSHA256'];assert lab.adb('shell','sha256sum',target).stdout.decode().split()[0]==artifact['sha256'];assert lab.sha(config)==before_config;pins_check(build['sourceBinding']);pins_check(canonical)
 lines=[json.loads(line)for line in p.stdout.decode('utf8','replace').splitlines()if line.startswith('{')and line.endswith('}')];assert len(lines)==1;actual=lines[0];(out/'report.json').write_text(json.dumps(actual,indent=2)+'\n')
 assert actual['logicalObjects']==14 and actual['floatLanes']==48 and actual['ownedContextClosed']is True
 assert actual['profiles']==12 and actual['casesPerProfile']==121 and actual['draws']==4356 and actual['RGBToleranceByte']==3 and actual['alphaOracleToleranceByte']==1.1
 passed=p.returncode==0 and actual['passed']is True
 (out/'canonical246-inputs-before-after.json').write_text(json.dumps({'unchanged':True,'sourceBinding':canonical},indent=2)+'\n')
 report={'schema':'rrp-V7-all-relative-Android-execution-v1','createdUTC':datetime.now(timezone.utc).isoformat(),'status':'passed'if passed else'failed','exitCode':p.returncode,'buildReceiptPath':receipt.relative_to(W).as_posix(),'buildReceiptSHA256':sha(receipt.read_bytes()),'fixture':artifact,'actualReportSHA256':lab.sha(out/'report.json'),'rawStdoutSHA256':sha(p.stdout),'rawStderrSHA256':sha(p.stderr),'remoteOwnedDirectory':remote,'remoteSHA256VerifiedBeforeAfter':True,'AVDConfigurationSHA256':before_config,'AVDConfigurationUnchanged':True,'serial':owner['serial'],'adbPort':owner['adbPort'],'AVDName':owner['AVDName'],'shellUIDAlreadyConfigured':uid,'agentChangedAdbdRoot':False,'sourceBinding':{HELPER.relative_to(W).as_posix():lab.sha(HELPER),(N/'android-lab/start_existing.py').relative_to(W).as_posix():lab.sha(N/'android-lab/start_existing.py'),Path(__file__).relative_to(W).as_posix():lab.sha(Path(__file__)),GUARD.relative_to(W).as_posix():GUARD_SHA},'canonical246InputPins':1278,'canonical246InputsReceiptSHA256':lab.sha(out/'canonical246-inputs-before-after.json'),'canonical246InputsUnchanged':True,'packagesBefore':packages_before,'packagesAfter':packages_after,'fourPackageSetUnchanged':True,'mainClientStoppedBeforeAfter':True,'mainClientPIDEmptyBeforeAfter':True,'ownedContextClosed':actual['ownedContextClosed'],'profiles':actual['profiles'],'casesPerProfile':actual['casesPerProfile'],'draws':actual['draws'],'checks':actual['checks'],'V7MaxRGBErrorByte':actual['V7MaxRGBErrorByte'],'V6DiscrepanciesPreserved':actual['V6DiscrepanciesPreserved'],'pointRescueWitnesses':actual['smallSinglePointRescueWitnesses'],'logicalUniformObjects':14,'floatLanes':48,'actualGLVersion':actual['actualGLVersion'],'renderer':actual['renderer'],'AndroidPackageInstalled':False,'ActivityStarted':False,'InstalledMainClientAPKOrPrivateDataRead':False,'canonicalWorkspaceProductionAPKsReadOnlyStreamHashed':True,'User5580Touched':False,'agentReadPrivateKeyMaterial':False,'actualGame':False,'nativeGameQueueIntegrationProven':False,'physicalGPU':False,'rangeCertificateProducerImplemented':False,'scope':'New standalone ELF, exact12V7/V6/native shader pairs and121 controlled cases on leased private Android software GLES2. This does not execute the V6 typed native consumer. All1278 canonical workspace pins (including APK stream hashes) unchanged. No Game hook/RQ, live source owner, real renderer certificate producer, physical phone or FPS proof. RGB3/alpha1.1 thresholds remain unchanged; old V6 point discrepancies are preserved.'}
 target=out/'execution-receipt.json';target.write_text(json.dumps(report,indent=2)+'\n');print(json.dumps({'receipt':target.relative_to(W).as_posix(),'sha256':lab.sha(target),'status':report['status'],'actual':{k:v for k,v in actual.items()if k not in('events','failures')},'failures':actual.get('failures',[])}),flush=True)
 if not passed:raise SystemExit(1)
if __name__=='__main__':main()
