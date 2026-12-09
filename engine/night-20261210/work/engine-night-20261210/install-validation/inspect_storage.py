"""Read storage diagnostics only from owned QA after the bounded install failure."""
from pathlib import Path
import importlib.util,json,zipfile
R=Path(__file__).resolve().parent
s=importlib.util.spec_from_file_location('rrp_package_probe',R/'check_updates.py');m=importlib.util.module_from_spec(s);s.loader.exec_module(m);m.check_device()
results={}
for key,args in [('space',['df','-k','/data']),('apps',['du','-k','-d','2','/data/app']),('package',['dumpsys','package',m.PKG]),('storage',['dumpsys','devicestoragemonitor']),('sessions',['pm','list','staged-sessions']),('process',['pidof',m.PKG])]:
 p=m.qa.adb('shell',*args,check=False,log=R/('storage-'+key+'.txt'));results[key]={'exitCode':p.returncode,'output':p.stdout.decode('utf8','replace')}
with zipfile.ZipFile(m.W/'outputs/RUSSIA-RP-2.4.6.apk')as z:results['libraryBytesARM64']=sum(f.file_size for f in z.infolist()if f.filename.startswith('lib/arm64-v8a/'))
(R/'storage-diagnostics.json').write_text(json.dumps(results,indent=2)+'\n')
print(json.dumps({k:v for k,v in results.items()if k in('space','storage','sessions','process','libraryBytesARM64')}))
