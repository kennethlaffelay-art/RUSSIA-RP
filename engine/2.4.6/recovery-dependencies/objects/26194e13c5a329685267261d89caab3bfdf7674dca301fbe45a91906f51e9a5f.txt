"""Private-server fixture helpers for the already-owned QA AVD only."""
from pathlib import Path
import hashlib,importlib.util,subprocess
R=Path(__file__).resolve().parent
s=importlib.util.spec_from_file_location('rrp_night_qa_process',R/'start_existing.py');setup=importlib.util.module_from_spec(s);s.loader.exec_module(setup)
def sha(path):
 h=hashlib.sha256()
 with Path(path).open('rb')as f:
  for b in iter(lambda:f.read(1048576),b''):h.update(b)
 return h.hexdigest()
def run(args,log=None,timeout=90,check=True):
 p=subprocess.run(list(map(str,args)),env=setup.env(),capture_output=True,timeout=timeout,creationflags=getattr(subprocess,'CREATE_NO_WINDOW',0))
 if log is not None:Path(log).write_bytes(p.stdout+p.stderr)
 if check and p.returncode:raise RuntimeError('Owned QA tool failed: '+(p.stdout+p.stderr).decode('utf8','replace')[-2500:])
 return p
def adb(*args,timeout=60,check=True,log=None):return run([setup.ADB,'-P','5062','-s','emulator-5610',*args],log,timeout,check)
