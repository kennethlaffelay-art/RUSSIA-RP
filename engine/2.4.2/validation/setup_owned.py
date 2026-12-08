"""Own emulator5610 / ADB5062 only. Never starts or queries global/user ADB."""
import argparse,datetime,json,os,pathlib,socket,subprocess,time,hashlib,shutil
ROOT=pathlib.Path(__file__).resolve().parent;WS=ROOT.parents[2]
SDK=WS/'work/unified-launch-20261206/toolchain/sdk'
PRIVATE=pathlib.Path(os.environ['USERPROFILE'])/'.codex/private/russia-rp-unified/engine-evening-20261208-validation'
NAME='RussiaEngineEvening20261208';SERIAL='emulator-5610';PORT='5062';OWNER='engine-evening-20261208-validation'
DATA_MIB=2047
ADB=SDK/'platform-tools/adb.exe';EMULATOR=SDK/'emulator/emulator.exe'
def now():return datetime.datetime.now(datetime.timezone.utc).isoformat()
def write(name,obj):(ROOT/name).write_text(json.dumps(obj,indent=2)+'\n',encoding='utf8')
def env():
 e=os.environ.copy();e.update(ANDROID_AVD_HOME=str(ROOT/'avd'),ANDROID_EMULATOR_HOME=str(ROOT/'emulator-home'),ANDROID_USER_HOME=str(ROOT/'android-user'),ANDROID_SDK_ROOT=str(SDK),ANDROID_HOME=str(SDK),ANDROID_ADB_SERVER_PORT=PORT,ADB_SERVER_SOCKET='tcp:127.0.0.1:'+PORT,ADB_VENDOR_KEYS=str(PRIVATE/'adbkey'),ADB_LOCAL_TRANSPORT_MAX_PORT='5553',ADB_MDNS_AUTO_CONNECT='')
 return e
def call(args,timeout=25):return subprocess.run(list(map(str,args)),env=env(),capture_output=True,timeout=timeout,creationflags=subprocess.CREATE_NO_WINDOW)
def adb(*args,timeout=25):return call([ADB,'-P',PORT,'-s',SERIAL,*args],timeout)
def verify_owned():
 rec=json.loads((ROOT/'process.json').read_text('utf8'))
 assert rec['serial']==SERIAL and rec['adbPort']==5062 and pathlib.Path(rec['avd']).resolve()==(ROOT/'avd'/f'{NAME}.avd').resolve()
 r=adb('emu','avd','name');assert r.returncode==0 and r.stdout.decode().splitlines()[0]==NAME,'Not our AVD'
 return rec
def setup():
 for p in (ROOT,ROOT/'avd',ROOT/'emulator-home',ROOT/'android-user',PRIVATE):p.mkdir(parents=True,exist_ok=True)
 owner=PRIVATE/'owner.json'
 if owner.exists():assert json.loads(owner.read_text('utf8'))['owner']==OWNER
 else:
  assert not any((PRIVATE/n).exists()for n in ('adbkey','adbkey.pub','lab-sign.p12','lab-sign.pass')),'Unowned key material in new QA profile'
  owner.write_text(json.dumps({'owner':OWNER,'createdUTC':now(),'privateKeysUploaded':False})+'\n')
 for p in (ADB,EMULATOR,SDK/'system-images/android-30/google_apis/x86_64/system.img'):assert p.is_file()

def prepare_bounded_userdata(avd):
 # Emulator37 forces6GiB only when it creates API>=24 userdata for the first
 # time. Format a NEW, bounded blank ext4 with bundled SDK tools instead. Never
 # copy old AVD state, overwrite an existing image, or alter the shared SDK.
 dest=avd/'userdata-qemu.img';assert dest.resolve().parent==avd.resolve() and avd.resolve().is_relative_to((ROOT/'avd').resolve())
 if dest.exists():
  with dest.open('rb') as f:f.seek(1080);assert f.read(2)==b'\x53\xef','Existing owned image is not ext4; refuse reset'
  return
 initial=SDK/'system-images/android-30/google_apis/x86_64/userdata.img';data=initial.read_bytes()
 assert len(data)==1048576 and not any(data),'Only the verified blank SDK initial image is supported'
 before=shutil.disk_usage(ROOT).free
 r=call([SDK/'platform-tools/mke2fs.exe','-t','ext4','-F','-b','4096','-L','data',dest,str(DATA_MIB*256)])
 (ROOT/'mke2fs-new-userdata.log').write_bytes(r.stdout+r.stderr);assert r.returncode==0,'Owned bounded userdata format failed; do not retry destructive reset'
 with dest.open('rb')as f:f.seek(1080);assert f.read(2)==b'\x53\xef'
 r=call(['compact.exe','/C','/I','/Q',dest]);assert r.returncode==0,'Owned NTFS compression failed'
 write('bounded-userdata-preparation.json',{'initialOSImageSHA256':hashlib.sha256(data).hexdigest(),'initialOSImageBytes':len(data),'initialOSImageWasBlank':True,'newUserdataBytes':dest.stat().st_size,'SDKImageModified':False,'oldAVDUserdataCopied':False,'method':f'bundled mke2fs ext4 {DATA_MIB*256}x4096byte blocks, NTFS compression, no preexisting file overwritten','freeBeforeBytes':before,'freeAfterBytes':shutil.disk_usage(ROOT).free,'createdUTC':now()})
def start(gles):
 setup()
 for port in (5062,5610,5611):
  with socket.socket()as s:s.settimeout(.3);assert s.connect_ex(('127.0.0.1',port))!=0,'Reserved port already used'
 avd=ROOT/'avd'/f'{NAME}.avd';avd.mkdir(exist_ok=True);config=avd/'config.ini'
 if not config.exists():
  assert not (avd/'userdata-qemu.img').exists(),'No reset of existing userdata'
  config.write_text('''avd.ini.encoding=UTF-8
AvdId=RussiaEngineEvening20261208
PlayStore.enabled=false
abi.type=x86_64
avd.ini.displayname=RUSSIA owned engine GPU QA
hw.cpu.arch=x86_64
hw.cpu.ncore=2
hw.ramSize=1536
hw.device.name=pixel_3
hw.device.manufacturer=Google
hw.lcd.width=1280
hw.lcd.height=720
hw.lcd.density=240
hw.gpu.enabled=yes
hw.gpu.mode=host
hw.keyboard=yes
hw.mainKeys=no
hw.audioInput=no
hw.audioOutput=no
hw.sdCard=no
disk.dataPartition.size=1536M
image.sysdir.1=system-images/android-30/google_apis/x86_64/
tag.id=google_apis
tag.display=Google APIs
runtime.network.latency=none
runtime.network.speed=full
showDeviceFrame=no
fastboot.forceColdBoot=yes
fastboot.forceFastBoot=no
'''.replace('disk.dataPartition.size=1536M',f'disk.dataPartition.size={DATA_MIB}M'),encoding='utf8')
  (ROOT/'avd'/f'{NAME}.ini').write_text('avd.ini.encoding=UTF-8\npath='+str(avd)+'\ntarget=android-30\n',encoding='utf8')
 prepare_bounded_userdata(avd)
 if not (PRIVATE/'adbkey').exists():
  r=call([ADB,'keygen',PRIVATE/'adbkey']);assert r.returncode==0
 r=call([ADB,'-P',PORT,'--one-device','rrp-no-physical-usb-engine-20261208','start-server']);assert r.returncode==0
 args=['-avd',NAME,'-port','5610','-no-window','-no-audio','-no-snapshot','-no-snapshot-load','-no-snapshot-save','-no-boot-anim','-gpu','host','-feature','GLESDynamicVersion'if gles==3 else'-GLESDynamicVersion','-feature','-QuickbootFileBacked','-accel','on','-cores','2','-memory','1536','-partition-size',str(DATA_MIB),'-no-metrics']
 out=(ROOT/f'emulator-gles{gles}.stdout.log').open('ab');err=(ROOT/f'emulator-gles{gles}.stderr.log').open('ab')
 proc=subprocess.Popen([str(EMULATOR),*args],env=env(),stdout=out,stderr=err,creationflags=subprocess.CREATE_NO_WINDOW)
 rec={'owner':OWNER,'pid':proc.pid,'serial':SERIAL,'adbPort':5062,'avd':str(avd),'requestedGLES':gles,'arguments':args,'generatedKeyPrefix':str(PRIVATE/'adbkey'),'startedUTC':now(),'windowHidden':True,'userDevicesTouched':False}
 write('process.json',rec);write('process-gles'+str(gles)+'-'+str(proc.pid)+'.json',rec);print(json.dumps(rec),flush=True)
def boot():
 deadline=time.monotonic()+45
 while time.monotonic()<deadline:
  try:
   r=adb('shell','getprop','sys.boot_completed',timeout=5)
   if r.returncode==0 and r.stdout.strip()==b'1':verify_owned();print('{"booted":true}');return
  except subprocess.TimeoutExpired:pass
  time.sleep(2)
 raise RuntimeError('Owned boot not ready; retry boot without touching other devices')
def shutdown(remove_keys=False):
 rec=verify_owned();r=adb('emu','kill');time.sleep(2);c=call([ADB,'-P',PORT,'kill-server']);removed=[]
 if remove_keys:
  assert json.loads((PRIVATE/'owner.json').read_text('utf8'))['owner']==OWNER
  for name in ('adbkey','adbkey.pub','lab-sign.p12','lab-sign.pass'):
   p=PRIVATE/name;assert p.resolve().parent==PRIVATE.resolve() and p.resolve().is_relative_to(PRIVATE.resolve())
   if p.exists():p.unlink();removed.append(name)
 report={'serial':SERIAL,'adbPort':5062,'emulatorKillSent':r.returncode==0,'ownedADBStopped':c.returncode==0,'generatedKeysRemoved':removed,'userdataPreserved':True,'userDevicesTouched':False,'completedUTC':now()}
 write('shutdown-'+str(rec['pid'])+'.json',report);print(json.dumps(report))
if __name__=='__main__':
 a=argparse.ArgumentParser();a.add_argument('mode',choices=['prepare','start','boot','stop','shutdown']);a.add_argument('--gles',type=int,choices=[2,3],default=3);v=a.parse_args()
 if v.mode=='prepare':setup();print('{"prepared":true}')
 elif v.mode=='start':start(v.gles)
 elif v.mode=='boot':boot()
 else:shutdown(v.mode=='shutdown')
