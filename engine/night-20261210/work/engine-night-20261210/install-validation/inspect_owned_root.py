"""Read package-directory accounting on disposable task-owned Google QA image."""
from pathlib import Path
import importlib.util,json
R=Path(__file__).resolve().parent
s=importlib.util.spec_from_file_location('rrp_package_probe',R/'check_updates.py');m=importlib.util.module_from_spec(s);s.loader.exec_module(m);m.check_device()
p=m.qa.adb('root',check=False,log=R/'owned-adbd-root.txt');m.qa.adb('wait-for-device',timeout=30);m.check_device()
identity=m.qa.adb('shell','id',log=R/'owned-adbd-identity.txt').stdout.decode();assert 'uid=0'in identity
for name,args in [('data',['du','-x','-k','-d','2','/data']),('apps',['du','-x','-k','-d','2','/data/app']),('open-deleted',['lsof','-n','+L1'])]:m.qa.adb('shell',*args,timeout=60,check=False,log=R/('root-storage-'+name+'.txt'))
print('Read-only storage accounting on task-owned QA completed; no app files removed.')
