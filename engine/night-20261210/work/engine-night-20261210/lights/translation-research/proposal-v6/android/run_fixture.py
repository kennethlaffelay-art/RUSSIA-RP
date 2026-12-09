"""Run exact fixture only on leased5610/private5062, never install an APK."""
from pathlib import Path
from datetime import datetime,timezone
import hashlib,importlib.util,json,re,sys,uuid
sys.dont_write_bytecode=True
R=Path(__file__).resolve().parent;P=R.parent;W=R.parents[5];N=W/'work/engine-night-20261210';QA=W/'work/engine-skin-20261210'
HELPER=N/'android-lab/lab_common.py';spec=importlib.util.spec_from_file_location('rrp_V6_private_night_lab',HELPER);lab=importlib.util.module_from_spec(spec);spec.loader.exec_module(lab)
def sha(b):return hashlib.sha256(b).hexdigest()
def file_sha(p):return lab.sha(p)
def canonical_inputs():
 reviewed=QA/'reviewed-qa-inputs-v2.json';meta=json.loads(reviewed.read_bytes());paths={QA/'qa.json',reviewed,QA/'build/scene-build-report.json'}
 for name,pin in meta['seals'].items():
  p=QA/'validation/qualification'/name;assert file_sha(p)==pin;paths.add(p)
 for profile,entry in meta['profiles'].items():
  bp=QA/('build/game/246-'+profile+'-build-report.json');assert file_sha(bp)==entry['buildReportSHA256'];paths.add(bp);b=json.loads(bp.read_bytes());apk=Path(b['candidate']);assert apk.is_relative_to(W/'outputs')and apk.stat().st_size==entry['bytes']and file_sha(apk)==entry['sha256'];paths.add(apk)
 assert file_sha(QA/'build/scene-build-report.json')==meta['nativeBuildReportSHA256']
 def collect(value):
  if isinstance(value,dict):
   for k,v in value.items():
    if k=='sourceBinding'and isinstance(v,dict):
     for name,pin in v.items():
      if isinstance(pin,str)and re.fullmatch('[0-9a-f]{64}',pin):
       p=W/name;assert p.is_file()and file_sha(p)==pin;paths.add(p)
    elif k!='sourceBinding':collect(v)
  elif isinstance(value,list):
   for x in value:collect(x)
 collect(json.loads((QA/'qa.json').read_bytes()))
 return {p.relative_to(W).as_posix():file_sha(p)for p in sorted(paths,key=str)}
def main():
 assert sys.argv[1:]==['--gpu-lease','granted'];receipt=R/'build-report.json';assert sha(receipt.read_bytes())=='4f7440b24ec3e339c32736c84bfd7243010b4e7f05f78a7b18adafb0320ee9e4';build=json.loads(receipt.read_bytes())
 for path,pin in build['sourceBinding'].items():assert file_sha(W/path)==pin
 binary=W/build['artifact']['path'];assert binary.stat().st_size==1442056 and file_sha(binary)=='13e9d15995a3467b8d7514ef8a4877b95e0d745c6c2849c29f6dcf41f131f38f';owner=json.loads((N/'android-lab/process.json').read_bytes());assert owner['serial']=='emulator-5610'and owner['adbPort']==5062 and owner['AVDName']=='RussiaEngineEvening20261208'and owner['RAMMiB']==1536;cfg=Path(owner['AVD'])/'config.ini';config_before=file_sha(cfg);assert config_before==owner['configurationSHA256'];canonical=canonical_inputs()
 assert lab.adb('get-state').stdout.decode().strip()=='device';assert lab.adb('emu','avd','name').stdout.decode().splitlines()[0]=='RussiaEngineEvening20261208';run=uuid.uuid4().hex;out=R/('result-'+run[:12]);out.mkdir();remote='/data/local/tmp/rrp-night-relative-v6-q01a2324a-'+run;assert re.fullmatch('/data/local/tmp/rrp-night-relative-v6-q01a2324a-[0-9a-f]{32}',remote)
 packages=lab.adb('shell','pm','list','packages','-3').stdout;mainpath=lab.adb('shell','pm','path','com.russiarp.client',check=False).stdout;mainpid=lab.adb('shell','pidof','com.russiarp.client',check=False).stdout;assert not mainpath.strip()and not mainpid.strip();(out/'packages-before.txt').write_bytes(packages);assert len([x for x in packages.decode().splitlines()if x.startswith('package:')])==3
 lab.adb('shell','mkdir',remote);lab.adb('shell','chmod','700',remote);lab.adb('push',binary,remote+'/v6-fixture',log=out/'push.log');assert lab.adb('shell','sha256sum',remote+'/v6-fixture').stdout.decode().split()[0]==build['artifact']['sha256'];lab.adb('shell','chmod','700',remote+'/v6-fixture');p=lab.adb('shell',remote+'/v6-fixture',timeout=240,check=False);assert len(p.stdout)+len(p.stderr)<=2*1024**2;(out/'stdout.txt').write_bytes(p.stdout);(out/'stderr.txt').write_bytes(p.stderr);lines=[json.loads(line)for line in p.stdout.decode('utf8','replace').splitlines()if line.startswith('{')and line.endswith('}')];assert len(lines)==1;actual=lines[0];(out/'report.json').write_text(json.dumps(actual,indent=2)+'\n')
 after=lab.adb('shell','pm','list','packages','-3').stdout;(out/'packages-after.txt').write_bytes(after);assert packages==after;assert not lab.adb('shell','pm','path','com.russiarp.client',check=False).stdout.strip()and not lab.adb('shell','pidof','com.russiarp.client',check=False).stdout.strip();assert lab.adb('shell','sha256sum',remote+'/v6-fixture').stdout.decode().split()[0]==build['artifact']['sha256'];assert file_sha(cfg)==config_before
 for path,pin in build['sourceBinding'].items():assert file_sha(W/path)==pin
 for path,pin in canonical.items():assert file_sha(W/path)==pin
 (out/'canonical246-inputs-before-after.json').write_text(json.dumps({'unchanged':True,'sourceBinding':canonical},indent=2)+'\n');passed=p.returncode==0 and actual['passed'];result={'schema':'rrp-V6-relative-Android-ES2-execution-v1','createdUTC':datetime.now(timezone.utc).isoformat(),'status':'passed'if passed else'failed','exitCode':p.returncode,'buildReceiptSHA256':sha(receipt.read_bytes()),'fixtureSHA256':file_sha(binary),'reportSHA256':file_sha(out/'report.json'),'rawStdoutSHA256':sha(p.stdout),'rawStderrSHA256':sha(p.stderr),'remoteOwnedDirectory':remote,'remoteSHA256VerifiedBeforeAfter':True,'AVDConfigurationUnchanged':True,'serial':owner['serial'],'adbPort':owner['adbPort'],'AVDName':owner['AVDName'],'sourceSHA256':file_sha(Path(__file__)),'helperSHA256':file_sha(HELPER),'canonical246InputPins':len(canonical),'canonical246InputsReceiptSHA256':file_sha(out/'canonical246-inputs-before-after.json'),'canonical246InputsUnchanged':True,'privateThirdPartyPackageSetUnchanged':True,'mainPackageAbsentBeforeAfter':True,'mainPIDEmptyBeforeAfter':True,'ownedContextClosed':actual['ownedContextClosed'],'checks':actual['checks'],'actualGLVersion':actual['actualGLVersion'],'renderer':actual['renderer'],'V6MaxRGBErrorByte':actual['V6MaxRGBErrorByte'],'V6OriginalFailures':actual['V6OriginalFailures'],'V6TranslatedFailures':actual['V6TranslatedFailures'],'V4OriginNarrowFailures':actual['V4OriginNarrowFailures'],'V5OriginalFailures':actual['V5OriginalFailures'],'actualAndroidContractChecks':actual['actualAndroidContractChecks'],'AndroidPackageInstalled':False,'ActivityStarted':False,'MainClientAPKOrDataRead':False,'User5580Touched':False,'actualGame':False,'nativeProducer':False,'physicalGPU':False,'scope':'Same exact pinned V6 sources and original72hostcase matrix plus6smallgeometry guards on standalone owned Android GLES2 software driver. V4/V5 discrepancies remain recorded with unchanged RGB3/alpha1.1 thresholds. Source-qualified nativeGame producer/consumer and physical-device performance remain unimplemented/unverified.'};target=out/'execution-receipt.json';target.write_text(json.dumps(result,indent=2)+'\n');print(json.dumps({'executionReceipt':target.relative_to(W).as_posix(),'sha256':file_sha(target),'status':result['status'],'actual':{k:v for k,v in actual.items()if k not in('records','failures')},'failures':actual['failures']}),flush=True)
 if not passed:raise SystemExit(1)
if __name__=='__main__':main()
