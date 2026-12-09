"""Read held deleted APKs; no app or filesystem changes."""
from pathlib import Path
import importlib.util,json
R=Path(__file__).resolve().parent
s=importlib.util.spec_from_file_location('rrp_package_probe',R/'check_updates.py');m=importlib.util.module_from_spec(s);s.loader.exec_module(m);m.check_device()
p=m.qa.adb('shell','lsof',timeout=60,check=False,log=R/'root-open-files.txt')
lines=p.stdout.decode('utf8','replace').splitlines();selected=[line for line in lines if '(deleted)'in line or '/data/app/'in line]
(R/'root-held-package-files.json').write_text(json.dumps({'selected':selected,'lsofExitCode':p.returncode},indent=2)+'\n');print(json.dumps({'selected':selected,'lines':len(lines)}))
