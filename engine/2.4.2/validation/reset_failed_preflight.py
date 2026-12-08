import pathlib,sys,json,hashlib,datetime,shutil,socket
V=pathlib.Path(__file__).resolve().parent;sys.path.insert(0,str(V));import setup_owned as o
assert json.loads((o.PRIVATE/'owner.json').read_text())['owner']==o.OWNER
rec=json.loads((V/'process.json').read_text());base=(V/'avd/RussiaEngineEvening20261208.avd').resolve();assert pathlib.Path(rec['avd']).resolve()==base and rec['pid']==45284
r=o.call(['powershell','-NoProfile','-Command',"Get-CimInstance Win32_Process | Where-Object { $_.CommandLine -like '*RussiaEngineEvening20261208*' -and $_.Name -in @('emulator.exe','qemu-system-x86_64-headless.exe') } | Select-Object ProcessId,Name | ConvertTo-Json -Compress"]);assert r.returncode==0 and not r.stdout.strip(),'Own backend still running'
for port in [5610,5611,5062]:
 with socket.socket()as s:s.settimeout(.3);assert s.connect_ex(('127.0.0.1',port))!=0,'Own port still open'
assert base.is_relative_to(V.resolve());log=V/'emulator-gles3.stdout.log';assert 'FATAL        | Your device does not have enough disk space'in log.read_text()
historical=V/'historical/preflight2047-45284';historical.mkdir(exist_ok=False)
for name in ['process.json','emulator-gles3.stdout.log','bounded-userdata-preparation.json']:(historical/name).write_bytes((V/name).read_bytes())
before=shutil.disk_usage(V).free;rows=[]
for name in ['userdata-qemu.img.qcow2','userdata-qemu.img','encryptionkey.img.qcow2','encryptionkey.img','cache.img.qcow2','cache.img']:
 p=(base/name).resolve();assert p.parent==base and not p.is_symlink();assert p.is_file();st=p.stat()
 with p.open('rb')as f:head=f.read(4096)
 rows.append({'path':str(p),'logicalBytes':st.st_size,'mtimeNs':st.st_mtime_ns,'first4096SHA256':hashlib.sha256(head).hexdigest()});p.unlink();assert not p.exists()
r={'createdUTC':datetime.datetime.now(datetime.timezone.utc).isoformat(),'owner':o.OWNER,'reason':'Fresh2047MiB GPU-only lab restart could not meet emulator free-space preflight after previous boot consumedQCOW; no Game/target installed. Discard synthetic lab only and regenerateblank, then use single final boot forGPU+APK update.','allOwnedEmulatorProcessesAbsent':True,'portsClosed':[5610,5611,5062],'evidenceExported':True,'exactFilesDeleted':rows,'freeBeforeBytes':before,'freeAfterBytes':shutil.disk_usage(V).free,'oldAVDUserDataSDKOrProductionTouched':False};p=V/'owned-preflight2047-image-reset.json';assert not p.exists();p.write_text(json.dumps(r,indent=2)+'\n');print(json.dumps(r))
