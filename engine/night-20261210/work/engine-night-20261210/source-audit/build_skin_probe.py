"""Compile exact current pure skin+normal transforms, never edit runtime files."""
from pathlib import Path
from datetime import datetime,timezone
import hashlib,json,subprocess
R=Path(__file__).resolve().parent;W=R.parents[2];P=W/'work/engine-perf-20261209'
def sha(b):return hashlib.sha256(b).hexdigest()
def main():
 files=[R/'skin_probe.cpp',P/'lighting/skin_transform.cpp',P/'normal_math/normal_adapter.cpp']
 inputs=files+[P/'lighting/skin_transform.h',P/'lighting/known_skin_profiles.h',P/'normal_math/normal_adapter.h',P/'materials/material_transform.h',Path(__file__).resolve()]
 pins={p.relative_to(W).as_posix():sha(p.read_bytes())for p in inputs};lib=R/'car-probe.so';assert not lib.exists()
 compiler=Path('C:/Users/vladi/Documents/Codex/rrp-ndk-r27d/toolchains/llvm/prebuilt/windows-x86_64/bin/clang++.exe')
 args=[str(compiler),'--target=aarch64-linux-android26','-std=c++17','-O2','-fno-fast-math','-fPIC','-shared','-fvisibility=hidden','-static-libstdc++','-Wall','-Wextra','-Werror','-I'+str(P/'materials'),'-I'+str(P/'lighting'),'-I'+str(P/'normal_math'),*map(str,files),'-ldl','-Wl,--no-undefined','-o',str(lib)]
 result=subprocess.run(args,capture_output=True,creationflags=getattr(subprocess,'CREATE_NO_WINDOW',0));(R/'compile.log').write_bytes(result.stdout+result.stderr);assert result.returncode==0,(result.stdout+result.stderr).decode()
 assert all(sha((W/n).read_bytes())==s for n,s in pins.items());report={'schema':'rrp-current-skin-normal-pure-probe-v1','createdUTC':datetime.now(timezone.utc).isoformat(),'sourceSHA256':pins,'probeSHA256':sha(lib.read_bytes()),'probeBytes':lib.stat().st_size,'compileArguments':args,'GLExecuted':False,'GameExecuted':False,'runtimeChanged':False}
 p=R/'probe-build-report.json';assert not p.exists();p.write_text(json.dumps(report,indent=2)+'\n');print(json.dumps({'probeSHA256':report['probeSHA256'],'bytes':lib.stat().st_size,'inputs':len(inputs)}))
if __name__=='__main__':main()
