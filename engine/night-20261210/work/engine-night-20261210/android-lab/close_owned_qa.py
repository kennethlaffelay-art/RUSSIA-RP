"""Stop only this task's named AVD5610 and private ADB5062 after final guards."""
from pathlib import Path
from datetime import datetime,timezone
import hashlib,importlib.util,json,re,socket,sys,time
R=Path(__file__).resolve().parent;N=R.parent;W=N.parents[1]
def sha(p):
 h=hashlib.sha256()
 with Path(p).open('rb')as f:
  for block in iter(lambda:f.read(1048576),b''):h.update(block)
 return h.hexdigest()
def stamp():return datetime.now(timezone.utc).isoformat()
def opened(port):
 with socket.socket()as sock:sock.settimeout(.3);return sock.connect_ex(('127.0.0.1',port))==0
def main():
 if not __debug__ or sys.flags.optimize:raise SystemExit('Refuse optimized Python: ownership guards require assertions')
 assert sys.argv[1:]==['--stop-owned-existing'];out=R/'shutdown-receipt.json';assert not out.exists()
 assert sha(R/'lab_common.py')=='26194e13c5a329685267261d89caab3bfdf7674dca301fbe45a91906f51e9a5f'
 assert sha(R/'start_existing.py')=='f73d570e1ebc707898d7770c4f0bb149aaf194df48463290865a3f1c078abed0'
 s=importlib.util.spec_from_file_location('rrp_owned_qa_close_helper',R/'lab_common.py');lab=importlib.util.module_from_spec(s);s.loader.exec_module(lab)
 process=R/'process.json';receipt=json.loads(process.read_bytes())
 assert receipt['serial']=='emulator-5610'and receipt['adbPort']==5062 and receipt['AVDName']=='RussiaEngineEvening20261208'
 assert sha(R/'lab_common.py')=='26194e13c5a329685267261d89caab3bfdf7674dca301fbe45a91906f51e9a5f'
 config=Path(receipt['AVD'])/'config.ini';assert sha(config)==receipt['configurationSHA256']=='0c57c8a427fa050e244929721dc3160ec9eb437b8ecd319b0e93bef0f0862de4'
 process_id=receipt['pid'];assert isinstance(process_id,int)and process_id>0
 query=f'Get-CimInstance Win32_Process -Filter "ProcessId={process_id}" | Select-Object ProcessId,Name,ExecutablePath,CommandLine | ConvertTo-Json -Compress'
 owner=json.loads(lab.run(['powershell','-NoProfile','-Command',query]).stdout.decode('utf8'))
 assert owner['ProcessId']==process_id and owner['Name']=='emulator.exe'and Path(owner['ExecutablePath']).resolve()==lab.setup.EMU.resolve()
 assert f"-avd {receipt['AVDName']} "in owner['CommandLine']and re.search(r'(?:^|\s)-port\s+5610(?:\s|$)',owner['CommandLine'])
 assert all(opened(port)for port in(5062,5610,5611)),'Private server/AVD must already be running; do not auto-start a server'
 name=lab.adb('emu','avd','name').stdout.decode('utf8','replace').strip();assert name.splitlines()[0]==receipt['AVDName']
 guard=N/'lights/translation-research/proposal-v6/android/result-f5fe3c8bafd8/canonical246-inputs-before-after.json'
 assert sha(guard)=='718d5bcde1f60aaa10d8d5dde950e8da1b739a6901917aa658373555e2838ee4';pins=json.loads(guard.read_bytes())['sourceBinding'];assert len(pins)==1278
 for name,pin in pins.items():assert sha(W/name)==pin,('Canonical production input changed',name)
 packages=['com.russiarp.client',*[f'com.russiarp.graphics246qa.q01a2324a.{abi}'for abi in('arm32','arm64','x64')]];details={}
 for package in packages:
  raw=lab.adb('shell','dumpsys','package',package).stdout.decode('utf8','replace');assert 'versionCode='in raw
  user0=next((line.strip()for line in raw.splitlines()if re.match(r'^\s*User 0:',line)),None);assert user0 is not None
  details[package]={'dumpSHA256':hashlib.sha256(raw.encode()).hexdigest(),'version':re.findall(r'version(?:Code|Name)=[^\r\n]+',raw),'userState':user0}
  if package=='com.russiarp.client':
   assert re.search(r'(?m)^\s*versionCode=100(?:\s|$)',raw)and re.search(r'(?m)^\s*versionName=2\.4\.6\s*$',raw)
   assert re.search(r'(?:^|\s)stopped=true(?:\s|$)',user0)and re.search(r'(?:^|\s)notLaunched=true(?:\s|$)',user0)
   assert not lab.adb('shell','pidof',package,check=False).stdout.strip()
 report={'schema':'rrp-owned-QA-shutdown-v1','startedUTC':stamp(),'AVDName':receipt['AVDName'],'serial':'emulator-5610','privateADBPort':5062,'canonicalInputsVerified':len(pins),'configurationSHA256':sha(config),'ownedProcessBefore':owner,'packagesBefore':details,'mainClientStoppedAndNeverLaunchedBefore':True,'user5580OrADB5037Or5038CommandsIssued':False,'filesDeleted':0,'privateKeysUploaded':False,'actualGameLaunched':False,'sourceBinding':{p.relative_to(W).as_posix():sha(p)for p in(Path(__file__),R/'lab_common.py',R/'start_existing.py',process,guard)}}
 killed=lab.adb('emu','kill',timeout=30);report['emulatorKillOutput']=killed.stdout.decode('utf8','replace').strip()
 deadline=time.monotonic()+30
 while time.monotonic()<deadline and any(opened(port)for port in(5610,5611)):time.sleep(.25)
 assert not any(opened(port)for port in(5610,5611)),'Owned emulator did not close in30seconds'
 stopped=lab.run([lab.setup.ADB,'-P','5062','kill-server'],timeout=30);assert stopped.returncode==0
 assert not opened(5062)and sha(config)==report['configurationSHA256']
 report.update(completedUTC=stamp(),ownedPortsClosed=[5062,5610,5611],configurationUnchanged=True,status='passed-owned-only-orderly-shutdown')
 out.write_text(json.dumps(report,indent=2)+'\n');print(json.dumps({key:value for key,value in report.items()if key not in('sourceBinding','packagesBefore')},indent=2))
if __name__=='__main__':main()
