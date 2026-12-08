import pathlib,sys,json,socket,datetime,shutil
V=pathlib.Path(__file__).resolve().parent;sys.path.insert(0,str(V));import setup_owned as o
owner=json.loads((o.PRIVATE/'owner.json').read_text());assert owner['owner']==o.OWNER
assert json.loads((V/'runtime-closed-emergency-host-reserve.json').read_text())['allRetainedProcessHandlesSignalled'];assert json.loads((V/'seals-current-binding-check.json').read_text())['status']=='passed'
for port in [5610,5611,5062]:
 with socket.socket()as s:s.settimeout(.3);assert s.connect_ex(('127.0.0.1',port))!=0
r=o.call(['powershell','-NoProfile','-Command',"Get-CimInstance Win32_Process | Where-Object { $_.CommandLine -like '*RussiaEngineEvening20261208*' -and $_.Name -in @('emulator.exe','qemu-system-x86_64-headless.exe') } | Select-Object ProcessId,Name | ConvertTo-Json -Compress"]);assert r.returncode==0 and not r.stdout.strip()
private=o.PRIVATE.resolve();assert private.name=='engine-evening-20261208-validation';rows=[]
for name in ['adbkey','adbkey.pub','lab-sign.p12','lab-sign.pass']:
 p=(private/name).resolve();assert p.parent==private and p.is_file()and not p.is_symlink();rows.append({'name':name,'bytes':p.stat().st_size});p.unlink();assert not p.exists()
report={'createdUTC':datetime.datetime.now(datetime.timezone.utc).isoformat(),'owner':o.OWNER,'allOwnedProcessesAbsent':True,'portsClosed':[5610,5611,5062],'deletedExactEphemeralPrivateFiles':rows,'privateContentsPrintedOrUploaded':False,'productionSigningKeyOrOtherProfilesTouched':False,'allBoundArtifactsSourcesSealsPreserved':True,'regeneration':'setup_owned.py setup recreates only own ADB key; bootstrap_scene_qa.py documents generation of a new private lab signing key. Production signing key remains separate and unchanged.','freeHostBytes':shutil.disk_usage(V).free};p=V/'private-lab-key-retirement.json';assert not p.exists();p.write_text(json.dumps(report,indent=2)+'\n');print(json.dumps({'retiredFiles':len(rows),'report':str(p),'freeHostBytes':report['freeHostBytes']}))
