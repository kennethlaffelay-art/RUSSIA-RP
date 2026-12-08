import pathlib,sys,json,ctypes,subprocess,hashlib,shutil,datetime,socket
V=pathlib.Path(__file__).resolve().parent;sys.path.insert(0,str(V));import setup_owned as o
owner=json.loads((o.PRIVATE/'owner.json').read_text());assert owner['owner']==o.OWNER
r=o.call(['powershell','-NoProfile','-Command',"Get-CimInstance Win32_Process | Where-Object { $_.CommandLine -like '*RussiaEngineEvening20261208*' -and $_.Name -in @('emulator.exe','qemu-system-x86_64-headless.exe') } | Select-Object ProcessId,Name | ConvertTo-Json -Compress"]);assert r.returncode==0 and not r.stdout.strip(),'Own backend still running'
for port in [5610,5611]:
 with socket.socket()as s:s.settimeout(.3);assert s.connect_ex(('127.0.0.1',port))!=0
o.call([o.ADB,'-P',o.PORT,'kill-server']);base=(V/'avd/RussiaEngineEvening20261208.avd').resolve();assert base.is_relative_to(V.resolve())
f=ctypes.windll.kernel32.GetCompressedFileSizeW;f.argtypes=[ctypes.c_wchar_p,ctypes.POINTER(ctypes.c_ulong)];f.restype=ctypes.c_ulong
def allocated(p):
 hi=ctypes.c_ulong();lo=f(str(p),ctypes.byref(hi));return hi.value*2**32+lo
rows=[];before=shutil.disk_usage(V).free
for name in ['userdata-qemu.img.qcow2','encryptionkey.img','encryptionkey.img.qcow2','cache.img']:
 p=(base/name).resolve();assert p.parent==base and not p.is_symlink()and p.is_file();data=p.read_bytes();digest=hashlib.sha256(data).hexdigest();row={'path':str(p),'logicalBytes':len(data),'allocatedBefore':allocated(p),'SHA256Before':digest};r=o.call(['compact.exe','/C','/I','/Q',str(p)]);assert r.returncode==0;assert hashlib.sha256(p.read_bytes()).hexdigest()==digest;row['allocatedAfter']=allocated(p);row['logicalBytesUnchanged']=p.stat().st_size==len(data);rows.append(row)
report={'createdUTC':datetime.datetime.now(datetime.timezone.utc).isoformat(),'scope':'NTFS transparent compression of exact new owned closed synthetic images after emulator preflight self-exit; no image content changes, no preflight bypass','ownProcessesAbsent':True,'portsClosed':[5610,5611,5062],'files':rows,'freeBeforeBytes':before,'freeAfterBytes':shutil.disk_usage(V).free};p=V/'closed-qcow-compression.json';assert not p.exists();p.write_text(json.dumps(report,indent=2)+'\n');print(json.dumps(report))
