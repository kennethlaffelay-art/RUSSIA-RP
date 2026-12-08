"""Control only the new evening AVD, including its headless child process."""
import argparse,ctypes,datetime,hashlib,json,pathlib,re,shutil,socket,subprocess
import setup_owned as owned
V=pathlib.Path(__file__).resolve().parent
def now():return datetime.datetime.now(datetime.timezone.utc).isoformat()
def inventory():
 rec=owned.verify_owned();assert re.fullmatch('[A-Za-z0-9]+',owned.NAME)
 script="Get-CimInstance Win32_Process | Where-Object { $_.Name -in @('emulator.exe','qemu-system-x86_64-headless.exe') -and $_.CommandLine -like '*-avd "+owned.NAME+" -port 5610*' } | Select-Object ProcessId,ParentProcessId,Name,ExecutablePath,CommandLine | ConvertTo-Json"
 r=subprocess.run(['powershell','-NoProfile','-Command',script],capture_output=True,creationflags=subprocess.CREATE_NO_WINDOW);assert r.returncode==0;rows=json.loads(r.stdout);rows=rows if isinstance(rows,list)else[rows]
 allowed={owned.EMULATOR.resolve(),(owned.SDK/'emulator/qemu/windows-x86_64/qemu-system-x86_64-headless.exe').resolve()}
 assert len(rows)==2 and any(p['ProcessId']==rec['pid']for p in rows)
 for p in rows:assert pathlib.Path(p['ExecutablePath']).resolve()in allowed and(p['ProcessId']==rec['pid']or p['ParentProcessId']==rec['pid'])
 return rec,rows
def close(label,discard_images=False,remove_keys=False,reason='Completed isolated QA'):
 assert re.fullmatch('[A-Za-z0-9_-]{1,60}',label);assert json.loads((owned.PRIVATE/'owner.json').read_text())['owner']==owned.OWNER
 rec,rows=inventory();k=ctypes.windll.kernel32;k.OpenProcess.argtypes=[ctypes.c_ulong,ctypes.c_int,ctypes.c_ulong];k.OpenProcess.restype=ctypes.c_void_p;k.WaitForSingleObject.argtypes=[ctypes.c_void_p,ctypes.c_ulong];k.TerminateProcess.argtypes=[ctypes.c_void_p,ctypes.c_uint];k.CloseHandle.argtypes=[ctypes.c_void_p];k.QueryFullProcessImageNameW.argtypes=[ctypes.c_void_p,ctypes.c_ulong,ctypes.c_wchar_p,ctypes.POINTER(ctypes.c_ulong)]
 handles=[];before=shutil.disk_usage(V).free
 try:
  for row in rows:
   handle=k.OpenProcess(0x00101001,False,row['ProcessId']);assert handle;buf=ctypes.create_unicode_buffer(32768);size=ctypes.c_ulong(len(buf));assert k.QueryFullProcessImageNameW(handle,0,buf,ctypes.byref(size));assert pathlib.Path(buf.value).resolve()==pathlib.Path(row['ExecutablePath']).resolve();handles.append((row,handle))
  # Discarded synthetic guest has no required state; avoid a disk-spiking raw merge.
  for row,handle in sorted(handles,key=lambda p:p[0]['Name']=='emulator.exe'):
   if k.WaitForSingleObject(handle,0)!=0:assert k.TerminateProcess(handle,0)
  for row,handle in handles:assert k.WaitForSingleObject(handle,30000)==0
 finally:
  for row,handle in handles:k.CloseHandle(handle)
 assert owned.call([owned.ADB,'-P',owned.PORT,'kill-server']).returncode==0
 for port in(5610,5611,5062):
  with socket.socket()as s:assert s.connect_ex(('127.0.0.1',port))!=0
 deleted=[];avd=(V/'avd'/f'{owned.NAME}.avd').resolve();assert avd.is_relative_to(V)and avd.name==owned.NAME+'.avd'
 if discard_images:
  for name in('userdata-qemu.img.qcow2','userdata-qemu.img','encryptionkey.img.qcow2','encryptionkey.img','cache.img.qcow2','cache.img'):
   p=(avd/name).resolve();assert p.parent==avd and p.is_file()and not p.is_symlink();st=p.stat()
   with p.open('rb')as f:header=f.read(4096)
   deleted.append({'literalPath':str(p.relative_to(V)),'bytes':st.st_size,'mtime':st.st_mtime,'first4096SHA256':hashlib.sha256(header).hexdigest(),'fullFileHashComputed':False});p.unlink()
 assert not(avd/'snapshots/default_boot/ram.img').exists()
 keys=[]
 if remove_keys:
  for name in('adbkey','adbkey.pub','lab-sign.p12','lab-sign.pass'):
   p=(owned.PRIVATE/name).resolve();assert p.parent==owned.PRIVATE.resolve()
   if p.exists():p.unlink();keys.append(name)
 result={'schema':'rrp-evening-owned-runtime-closure-v1','completedUTC':now(),'reason':reason,'owner':owned.OWNER,'closedProcesses':rows,'allRetainedProcessHandlesSignalled':True,'portsClosed':[5610,5611,5062],'deletedExactSyntheticImages':deleted,'generatedPrivateLabKeysRemoved':keys,'oldAVDsSDKUserDataOrProductionKeyTouched':False,'allHostEvidencePreserved':True,'hostFreeBeforeBytes':before,'hostFreeAfterBytes':shutil.disk_usage(V).free,'closureMethod':'Verified own frontend/headless child terminated after evidence export; optional QCOW raw merge avoided.'};path=V/('runtime-closed-'+label+'.json');assert not path.exists();path.write_text(json.dumps(result,indent=2)+'\n',encoding='utf8');print(json.dumps({'closed':[r['ProcessId']for r in rows],'freeAfter':result['hostFreeAfterBytes'],'receipt':str(path)}));return result
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('action',choices=['inventory','close']);p.add_argument('--label');p.add_argument('--discard-images',action='store_true');p.add_argument('--remove-keys',action='store_true');p.add_argument('--reason',default='Completed isolated QA');a=p.parse_args()
 if a.action=='inventory':print(json.dumps(inventory()))
 else:assert a.label;close(a.label,a.discard_images,a.remove_keys,a.reason)
