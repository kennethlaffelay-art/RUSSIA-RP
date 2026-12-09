"""Owned empty QA package-storage follow-up; no mutations."""
from pathlib import Path
import importlib.util,json,re,zipfile
R=Path(__file__).resolve().parent
s=importlib.util.spec_from_file_location('rrp_package_probe',R/'check_updates.py');m=importlib.util.module_from_spec(s);s.loader.exec_module(m);m.check_device()
p=m.qa.adb('shell','dumpsys','package',log=R/'all-owned-qa-package-manager.txt').stdout.decode('utf8','replace')
lines=p.splitlines();selected=[]
for i,line in enumerate(lines):
 if any(t in line for t in ('Active install sessions:','Historical install sessions:','Legacy install sessions:','Session ','prepared=','sealed=','committed=','destroyed=','stageDir=','sizeBytes=','packageName=com.russiarp.client','createdMillis=','updatedMillis=','appPackageName=com.russiarp.client')):selected.append(line)
path=m.qa.adb('shell','pm','path',m.PKG).stdout.decode().strip()[8:];assert re.fullmatch(r'/data/app/[A-Za-z0-9_./=+~-]+/base\.apk',path)
for key,args in [('installed-dir',['du','-k','-d','3',path.rsplit('/',1)[0]]),('installer-help',['cmd','package','help'])]:m.qa.adb('shell',*args,check=False,log=R/(key+'.txt'))
with zipfile.ZipFile(m.W/'outputs/RUSSIA-RP-2.4.6.apk')as z:dex=sum(f.file_size for f in z.infolist()if re.fullmatch(r'classes\d*\.dex',f.filename))
result={'dexUncompressedBytes':dex,'selectedOwnedQASessions':selected};(R/'install-session-diagnostics.json').write_text(json.dumps(result,indent=2)+'\n');print(json.dumps(result))
