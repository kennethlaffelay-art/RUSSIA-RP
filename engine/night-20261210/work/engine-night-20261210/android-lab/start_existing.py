"""Reuse only the existing task-owned AVD configuration, never the user AVD."""
from pathlib import Path
from datetime import datetime,timezone
import hashlib,json,os,socket,subprocess,sys
R=Path(__file__).resolve().parent;N=R.parent;W=N.parents[1]
SDK=W/'work/unified-launch-20261206/toolchain/sdk'
AVDROOT=W/'work/engine-evening-20261208/validation/avd'
NAME='RussiaEngineEvening20261208';AVD=AVDROOT/(NAME+'.avd')
PRIVATE=Path.home()/'.codex/private/russia-rp-unified/engine-night-20261210-validation'
ADB=SDK/'platform-tools/adb.exe';EMU=SDK/'emulator/emulator.exe'
def sha(b):return hashlib.sha256(b).hexdigest()
def now():return datetime.now(timezone.utc).isoformat()
def env():
 e=os.environ.copy();e.update(ANDROID_AVD_HOME=str(AVDROOT),ANDROID_EMULATOR_HOME=str(R/'emulator-home'),ANDROID_USER_HOME=str(R/'android-user'),ANDROID_SDK_ROOT=str(SDK),ANDROID_HOME=str(SDK),ANDROID_ADB_SERVER_PORT='5062',ADB_SERVER_SOCKET='tcp:127.0.0.1:5062',ADB_VENDOR_KEYS=str(PRIVATE/'adbkey'),ADB_LOCAL_TRANSPORT_MAX_PORT='5553',ADB_MDNS_AUTO_CONNECT='');return e
def call(args):return subprocess.run(list(map(str,args)),env=env(),capture_output=True,timeout=45,creationflags=getattr(subprocess,'CREATE_NO_WINDOW',0))
def main():
 assert sys.argv[1:]==['--start-owned-existing']
 for port in(5062,5610,5611):
  with socket.socket()as s:s.settimeout(.3);assert s.connect_ex(('127.0.0.1',port))!=0,'Owned ports busy'
 cfg=AVD/'config.ini';before=cfg.read_bytes();assert b'AvdId=RussiaEngineEvening20261208'in before and b'hw.ramSize=1536'in before and b'disk.dataPartition.size=2047M'in before
 assert AVD.resolve().is_relative_to((W/'work/engine-evening-20261208/validation/avd').resolve())
 assert json.loads(subprocess.check_output(['powershell','-NoProfile','-Command','(Get-CimInstance Win32_OperatingSystem).FreePhysicalMemory | ConvertTo-Json']))>3.5*1024**2
 for p in(R/'emulator-home',R/'android-user',PRIVATE):p.mkdir(exist_ok=True,parents=True)
 owner=PRIVATE/'owner.json'
 if owner.exists():assert json.loads(owner.read_bytes())['owner']=='engine-night-20261210-validation'
 else:owner.write_text(json.dumps({'owner':'engine-night-20261210-validation','createdUTC':now(),'privateKeysUploaded':False})+'\n')
 dest=AVD/'userdata-qemu.img';created=False
 if not dest.exists():
  initial=(SDK/'system-images/android-30/google_apis/x86_64/userdata.img').read_bytes();assert len(initial)==1048576 and not any(initial)
  assert dest.resolve().parent==AVD.resolve()and not dest.is_symlink()
  p=call([SDK/'platform-tools/mke2fs.exe','-t','ext4','-F','-b','4096','-L','data',dest,str(2047*256)]);(R/'new-owned-userdata.log').write_bytes(p.stdout+p.stderr);assert p.returncode==0
  p=call(['compact.exe','/C','/I','/Q',dest]);assert p.returncode==0;created=True
 with dest.open('rb')as f:f.seek(1080);assert f.read(2)==b'\x53\xef'
 assert dest.stat().st_size==2047*1024**2
 if not (PRIVATE/'adbkey').exists():p=call([ADB,'keygen',PRIVATE/'adbkey']);assert p.returncode==0
 p=call([ADB,'-P','5062','--one-device','rrp-no-physical-usb-engine-night','start-server']);assert p.returncode==0
 args=['-avd',NAME,'-port','5610','-no-window','-no-audio','-no-snapshot','-no-snapshot-load','-no-snapshot-save','-no-boot-anim','-gpu','swiftshader','-feature','-GLESDynamicVersion','-feature','-QuickbootFileBacked','-accel','on','-cores','2','-memory','1536','-partition-size','2047','-no-metrics']
 with(R/'emulator.stdout.log').open('xb')as out,(R/'emulator.stderr.log').open('xb')as err:p=subprocess.Popen([str(EMU),*args],env=env(),stdout=out,stderr=err,creationflags=getattr(subprocess,'CREATE_NO_WINDOW',0))
 assert cfg.read_bytes()==before
 report={'schema':'rrp-night-owned-existing-AVD-process-v1','startedUTC':now(),'pid':p.pid,'serial':'emulator-5610','adbPort':5062,'AVDName':NAME,'AVD':str(AVD),'configurationSHA256':sha(before),'configurationChanged':False,'newBoundedBlankUserdata':created,'userdataBytes':dest.stat().st_size,'RAMMiB':1536,'arguments':args,'windowHidden':True,'user5580StartedOrChanged':False,'productionAPKInstalled':False,'privateKeysUploaded':False}
 target=R/'process.json';assert not target.exists();target.write_text(json.dumps(report,indent=2)+'\n');print(json.dumps(report),flush=True)
if __name__=='__main__':main()
