from pathlib import Path
from datetime import datetime,timezone
import hashlib,json,subprocess
OUT=Path(__file__).resolve().parent;ROOT=OUT.parents[1];WS=ROOT.parents[1]
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def main():
 compiler=Path('C:/Users/vladi/Documents/Codex/rrp-ndk-r27d/toolchains/llvm/prebuilt/windows-x86_64/bin/clang++.exe')
 files=[OUT/'car_probe.cpp',OUT/'car_transform.cpp',ROOT/'normal_math/normal_adapter.cpp']
 inputs=files+[OUT/'car_transform.h',OUT/'known_car_profiles.h',ROOT/'normal_math/normal_adapter.h',ROOT/'materials/material_transform.h',Path(__file__)]
 pins={p.relative_to(WS).as_posix():sha(p)for p in inputs};lib=OUT/'car-probe.so'
 args=[compiler,'--target=aarch64-linux-android26','-std=c++17','-O2','-fno-fast-math','-fPIC','-shared','-fvisibility=hidden','-static-libstdc++',
  '-Wall','-Wextra','-Werror','-I'+str(OUT),*files,'-ldl','-Wl,--no-undefined','-o',lib]
 p=subprocess.run([str(x)for x in args],capture_output=True,creationflags=getattr(subprocess,'CREATE_NO_WINDOW',0))
 (OUT/'compile.log').write_bytes(p.stdout+p.stderr);assert p.returncode==0,('compiler',p.returncode)
 assert pins=={p.relative_to(WS).as_posix():sha(p)for p in inputs}
 report={'schema':'rrp-car-OutRefl-ARM64-probe-build-v1','createdUTC':datetime.now(timezone.utc).isoformat(),'sourceSHA256':pins,
  'probeSHA256':sha(lib),'probeBytes':lib.stat().st_size,'command':[str(x)for x in args],'nativeOSLoaded':False,'probeABI':'ARM64 Android26','actualGL':False}
 (OUT/'probe-build-report.json').write_text(json.dumps(report,indent=2)+'\n');print(json.dumps({'probeSHA256':sha(lib),'bytes':lib.stat().st_size,'sourcePins':len(pins)}))
if __name__=='__main__':main()
