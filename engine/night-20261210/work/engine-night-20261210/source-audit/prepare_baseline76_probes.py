"""Build current and scopedV3 actual76 baseline producers in isolated dirs."""
from pathlib import Path
from datetime import datetime,timezone
import hashlib,json,subprocess
R=Path(__file__).resolve().parent;W=R.parents[2];P=W/'work/engine-perf-20261209';G=W/'work/engine-graphics-20261209/research/headlight-feasibility'
def sha(b):return hashlib.sha256(b).hexdigest()
def main():
 probe=R/'baseline76_probe.cpp';assert not probe.exists();probe.write_bytes((G/'baseline_probe.cpp').read_bytes())
 for variant in('current76','candidate-v3'):
  out=R/variant;out.mkdir(exist_ok=True);lib=out/'car-probe.so';assert not lib.exists();normal=P/'normal_math/normal_adapter.cpp'if variant=='current76'else out/'normal_adapter.cpp'
  files=[probe,P/'lighting/multi-directional-next/multi_transform.cpp',P/'lighting/skinned-multi/skinned_multi_transform.cpp',normal];headers=[P/n for n in('materials/material_transform.h','lighting/multi-directional-next/multi_transform.h','lighting/multi-directional-next/known_multi_profiles.h','lighting/skinned-multi/skinned_multi_transform.h','lighting/skinned-multi/known_skinned_multi_profiles.h','normal_math/normal_adapter.h')]
  inputs=files+headers+[Path(__file__)];pins={p.relative_to(W).as_posix():sha(p.read_bytes())for p in inputs};compiler=Path('C:/Users/vladi/Documents/Codex/rrp-ndk-r27d/toolchains/llvm/prebuilt/windows-x86_64/bin/clang++.exe');args=[str(compiler),'--target=aarch64-linux-android26','-std=c++17','-O2','-fno-fast-math','-fPIC','-shared','-fvisibility=hidden','-static-libstdc++','-Wall','-Wextra','-Werror',*[a for n in('materials','lighting/multi-directional-next','lighting/skinned-multi','normal_math')for a in('-I',str(P/n))],*map(str,files),'-Wl,--no-undefined','-o',str(lib)]
  result=subprocess.run(args,capture_output=True,creationflags=getattr(subprocess,'CREATE_NO_WINDOW',0));(out/'compile.log').write_bytes(result.stdout+result.stderr);assert result.returncode==0,(result.stdout+result.stderr).decode();assert all(sha((W/n).read_bytes())==s for n,s in pins.items());report={'schema':'rrp-actual76-baseline-probe-v1','variant':variant,'createdUTC':datetime.now(timezone.utc).isoformat(),'sourceSHA256':pins,'probeSHA256':sha(lib.read_bytes()),'probeBytes':lib.stat().st_size,'compileArguments':args,'GLExecuted':False,'runtimeChanged':False};p=out/'probe-build-report.json';assert not p.exists();p.write_text(json.dumps(report,indent=2)+'\n');print(json.dumps({'variant':variant,'probeSHA256':report['probeSHA256'],'bytes':lib.stat().st_size}))
if __name__=='__main__':main()
