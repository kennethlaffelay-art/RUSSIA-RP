"""Compile the proposed adapter with the unchanged exact current skin transform."""
from pathlib import Path
from datetime import datetime,timezone
import hashlib,json,subprocess
R=Path(__file__).resolve().parent;W=R.parents[2];D=R/'candidate'
def sha(b):return hashlib.sha256(b).hexdigest()
def main():
 parent=json.loads((R/'probe-build-report.json').read_bytes());args=parent['compileArguments'][:];old=str(W/'work/engine-perf-20261209/normal_math/normal_adapter.cpp');assert args.count(old)==1;args[args.index(old)]=str(D/'normal_adapter.cpp');args.insert(args.index('-ldl'),'-I'+str(D));lib=D/'car-probe.so';assert not lib.exists();args[-1]=str(lib)
 pins=dict(parent['sourceSHA256']);pins[(D/'normal_adapter.cpp').relative_to(W).as_posix()]=sha((D/'normal_adapter.cpp').read_bytes());pins[(D/'normal_adapter.h').relative_to(W).as_posix()]=sha((D/'normal_adapter.h').read_bytes());pins[Path(__file__).relative_to(W).as_posix()]=sha(Path(__file__).read_bytes())
 result=subprocess.run(args,capture_output=True,creationflags=getattr(subprocess,'CREATE_NO_WINDOW',0));(D/'compile.log').write_bytes(result.stdout+result.stderr);assert result.returncode==0,(result.stdout+result.stderr).decode();assert all(sha((W/n).read_bytes())==s for n,s in pins.items())
 report={'schema':'rrp-candidate-skin-normal-pure-probe-v1','createdUTC':datetime.now(timezone.utc).isoformat(),'sourceSHA256':pins,'probeSHA256':sha(lib.read_bytes()),'probeBytes':lib.stat().st_size,'compileArguments':args,'GLExecuted':False,'GameExecuted':False,'runtimeChanged':False};p=D/'probe-build-report.json';assert not p.exists();p.write_text(json.dumps(report,indent=2)+'\n');print(json.dumps({'probeSHA256':report['probeSHA256'],'bytes':lib.stat().st_size}))
if __name__=='__main__':main()
