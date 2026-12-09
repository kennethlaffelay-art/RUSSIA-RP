from pathlib import Path
from datetime import datetime,timezone
import hashlib,json,subprocess
OUT=Path(__file__).resolve().parent;R=OUT.parents[1];W=R.parents[1]
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def main():
 compiler=Path('C:/Users/vladi/Documents/Codex/rrp-ndk-r27d/toolchains/llvm/prebuilt/windows-x86_64/bin/clang++.exe')
 files=[OUT/'prelit_probe.cpp',R/'lighting/prelit-next/prelit_transform.cpp',R/'normal_math/normal_adapter.cpp']
 inputs=files+[R/'lighting/prelit-next/prelit_transform.h',R/'lighting/prelit-next/known_prelit_profiles.h',R/'normal_math/normal_adapter.h',R/'materials/material_transform.h',Path(__file__)]
 pins={p.relative_to(W).as_posix():sha(p)for p in inputs}
 assert sha(files[1])=='04cca60fa6d5c82094e2ed99a211da6ce01f0531413bd6151b39aa38495ba995'
 assert sha(files[2])=='8b584986be89736dc01aaaeb6cff9bb87cfa526ae798a09d15dc859ddbe2a1a4'
 lib=OUT/'shader-probe.so'
 args=[compiler,'--target=aarch64-linux-android26','-std=c++17','-O2','-fno-fast-math','-fPIC','-shared','-fvisibility=hidden','-static-libstdc++',
  '-Wall','-Wextra','-Werror','-I'+str(R/'lighting/prelit-next'),'-I'+str(R/'normal_math'),*files,'-ldl','-Wl,--no-undefined','-o',lib]
 p=subprocess.run([str(x)for x in args],capture_output=True,creationflags=getattr(subprocess,'CREATE_NO_WINDOW',0))
 (OUT/'compile.log').write_bytes(p.stdout+p.stderr);assert p.returncode==0,('compiler',p.returncode)
 assert pins=={p.relative_to(W).as_posix():sha(p)for p in inputs}
 report={'schema':'rrp-prelit-independent-ARM64-probe-build-v1','createdUTC':datetime.now(timezone.utc).isoformat(),
  'sourceSHA256':pins,'probeSHA256':sha(lib),'probeBytes':lib.stat().st_size,'command':[str(x)for x in args],
  'nativeOSLoaded':False,'probeABI':'ARM64 Android26','actualGL':False}
 (OUT/'shader-build-report.json').write_text(json.dumps(report,indent=2)+'\n','utf8')
 print(json.dumps({'probeSHA256':sha(lib),'bytes':lib.stat().st_size,'sourcePins':len(pins)}),flush=True)
if __name__=='__main__':main()
