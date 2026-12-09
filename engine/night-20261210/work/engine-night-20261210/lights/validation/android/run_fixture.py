"""Run this source-bound executable only in a new directory on owned5610."""
from pathlib import Path
from datetime import datetime,timezone
import hashlib,importlib.util,json,re,sys,uuid
sys.dont_write_bytecode=True
R=Path(__file__).resolve().parent;L=R.parents[1];N=L.parent;W=N.parents[1]
HELPER=N/'android-lab/lab_common.py';spec=importlib.util.spec_from_file_location('rrp_V5_owned_night_lab',HELPER);lab=importlib.util.module_from_spec(spec);spec.loader.exec_module(lab)
def sha(b):return hashlib.sha256(b).hexdigest()
def main():
 assert sys.argv[1:]==['--gpu-lease','granted']
 receipt=R/'build-report.json';assert sha(receipt.read_bytes())=='9b419b95376cc0fc4e2181931ee7359c90661d15042005507e8854505e6c997b';build=json.loads(receipt.read_bytes())
 for name,pin in build['sourceBinding'].items():assert sha((W/name).read_bytes())==pin
 binary=W/build['artifact']['path'];assert len(binary.read_bytes())==1283192 and sha(binary.read_bytes())=='3b2f2094ce6424c66e2e8d5aab0bdae831c2b021c4db2f80ab0e59daf71b7a91'
 process=N/'android-lab/process.json';owner=json.loads(process.read_bytes());assert owner['serial']=='emulator-5610'and owner['adbPort']==5062 and owner['AVDName']=='RussiaEngineEvening20261208'and owner['RAMMiB']==1536
 cfg=Path(owner['AVD'])/'config.ini';before=sha(cfg.read_bytes());assert before==owner['configurationSHA256']
 assert lab.adb('get-state').stdout.decode().strip()=='device';name=lab.adb('emu','avd','name').stdout.decode();assert name.splitlines()[0]=='RussiaEngineEvening20261208'
 run=uuid.uuid4().hex;out=R/('result-'+run[:12]);out.mkdir(exist_ok=False);remote='/data/local/tmp/rrp-night-spot-v5-q01a2324a-'+run;assert re.fullmatch('/data/local/tmp/rrp-night-spot-v5-q01a2324a-[0-9a-f]{32}',remote)
 lab.adb('shell','mkdir',remote);lab.adb('shell','chmod','700',remote);lab.adb('push',binary,remote+'/v5-fixture',log=out/'push.log');assert lab.adb('shell','sha256sum',remote+'/v5-fixture').stdout.decode().split()[0]==build['artifact']['sha256'];lab.adb('shell','chmod','700',remote+'/v5-fixture')
 p=lab.adb('shell',remote+'/v5-fixture',timeout=120,check=False);assert len(p.stdout)+len(p.stderr)<=2*1024**2
 (out/'stdout.txt').write_bytes(p.stdout);(out/'stderr.txt').write_bytes(p.stderr);lines=[json.loads(line)for line in p.stdout.decode('utf8','replace').splitlines()if line.startswith('{')and line.endswith('}')];assert len(lines)==1;actual=lines[0];(out/'report.json').write_text(json.dumps(actual,indent=2)+'\n')
 assert sha(cfg.read_bytes())==before
 for n,pin in build['sourceBinding'].items():assert sha((W/n).read_bytes())==pin
 result={'schema':'rrp-V5-narrow-Android-ES2-execution-v1','createdUTC':datetime.now(timezone.utc).isoformat(),'status':'passed'if p.returncode==0 and actual['passed']else'failed','exitCode':p.returncode,'buildReceiptSHA256':sha(receipt.read_bytes()),'fixtureSHA256':sha(binary.read_bytes()),'reportSHA256':sha((out/'report.json').read_bytes()),'rawStdoutSHA256':sha(p.stdout),'rawStderrSHA256':sha(p.stderr),'remoteOwnedDirectory':remote,'remoteSHA256Verified':True,'AVDConfigurationUnchanged':True,'AVDName':owner['AVDName'],'serial':owner['serial'],'adbPort':owner['adbPort'],'sourceSHA256':sha(Path(__file__).read_bytes()),'helperSHA256':sha(HELPER.read_bytes()),'ownedContextClosed':actual['ownedContextClosed'],'checks':actual['checks'],'actualGLVersion':actual['actualGLVersion'],'renderer':actual['renderer'],'V4OriginNarrowFailures':actual['V4OriginNarrowFailures'],'V5OriginNarrowFailures':actual['V5OriginNarrowFailures'],'V5TranslatedFailures':actual['V5TranslatedFailures'],'AndroidPackageInstalled':False,'ActivityStarted':False,'MainClientAPKOrDataRead':False,'User5580Touched':False,'actualGame':False,'nativeProducer':False,'physicalGPU':False,'scope':'Same executable/draw matrix/oracle and unchangedRGB3/alpha1.1 thresholds for V4/V5 on owned private Android GLES2 software driver. Absolute-world precision failures remain failures, not rescaled thresholds.'}
 target=out/'execution-receipt.json';target.write_text(json.dumps(result,indent=2)+'\n');print(json.dumps({'report':target.relative_to(W).as_posix(),'sha256':sha(target.read_bytes()),'status':result['status'],'actual':{k:v for k,v in actual.items()if k not in('errors','failures')},'failureRows':len(actual['errors'])}),flush=True)
 if result['status']!='passed':raise SystemExit(1)
if __name__=='__main__':main()
