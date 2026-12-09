"""Compile V2 adapter with exact current pure skin transform; no native hooks."""
from pathlib import Path
import hashlib,json,subprocess
R=Path(__file__).resolve().parent;W=R.parents[2];D=R/'candidate-v2'
def sha(b):return hashlib.sha256(b).hexdigest()
def main():
 old=json.loads((R/'candidate/probe-build-report.json').read_bytes());args=[a.replace(str(R/'candidate'),str(D))for a in old['compileArguments']];lib=D/'car-probe.so';assert not lib.exists()
 pins={n:s for n,s in old['sourceSHA256'].items()if not n.startswith((R/'candidate').relative_to(W).as_posix()+'/')};pins[(D/'normal_adapter.cpp').relative_to(W).as_posix()]=sha((D/'normal_adapter.cpp').read_bytes());pins[(D/'normal_adapter.h').relative_to(W).as_posix()]=sha((D/'normal_adapter.h').read_bytes());pins[Path(__file__).relative_to(W).as_posix()]=sha(Path(__file__).read_bytes())
 r=subprocess.run(args,capture_output=True,creationflags=getattr(subprocess,'CREATE_NO_WINDOW',0));(D/'compile.log').write_bytes(r.stdout+r.stderr);assert r.returncode==0,(r.stdout+r.stderr).decode();assert all(sha((W/n).read_bytes())==s for n,s in pins.items());report={**old,'schema':'rrp-candidate-v2-skin-normal-pure-probe-v1','sourceSHA256':pins,'probeSHA256':sha(lib.read_bytes()),'probeBytes':lib.stat().st_size,'compileArguments':args};p=D/'probe-build-report.json';assert not p.exists();p.write_text(json.dumps(report,indent=2)+'\n');print(json.dumps({'probeSHA256':report['probeSHA256'],'bytes':lib.stat().st_size}))
if __name__=='__main__':main()
