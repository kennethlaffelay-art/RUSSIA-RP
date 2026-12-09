"""Compile the research-only pure secondary transform and frozen243 baselines."""
from pathlib import Path
import hashlib,json,subprocess
OUT=Path(__file__).resolve().parent;W=OUT.parents[3];LATE=W/'work/engine-late-20261208'
NDK=Path('C:/Users/vladi/Documents/Codex/rrp-ndk-r27d/toolchains/llvm/prebuilt/windows-x86_64/bin')
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def main():
 files=[OUT/'secondary_probe.cpp',OUT/'secondary_specular.cpp',*[LATE/n for n in('lighting/multi-directional-next/multi_transform.cpp','lighting/skinned-multi/skinned_multi_transform.cpp','normal_math/normal_adapter.cpp')]]
 headers=[OUT/n for n in('baseline_probe.cpp','secondary_specular.h','secondary_profiles.h','secondary_sha256.h')]+[LATE/n for n in('materials/material_transform.h','lighting/multi-directional-next/multi_transform.h','lighting/multi-directional-next/known_multi_profiles.h','lighting/skinned-multi/skinned_multi_transform.h','lighting/skinned-multi/known_skinned_multi_profiles.h','normal_math/normal_adapter.h')]
 pins={str(p.relative_to(W)).replace('\\','/'):sha(p)for p in files+headers+[Path(__file__)]};out=OUT/'secondary-probe.so'
 command=[NDK/'clang++.exe','--target=aarch64-linux-android26','-std=c++17','-O2','-fPIC','-shared','-fvisibility=hidden','-static-libstdc++','-fno-threadsafe-statics',*[a for n in('materials','lighting/multi-directional-next','lighting/skinned-multi','normal_math')for a in('-I',LATE/n)],*files,'-Wl,--no-undefined','-o',out]
 p=subprocess.run(list(map(str,command)),capture_output=True,creationflags=subprocess.CREATE_NO_WINDOW);(OUT/'secondary-compile.txt').write_bytes(p.stdout+p.stderr);assert p.returncode==0,p.stderr.decode('utf8','replace')
 assert all(sha(W/n)==pin for n,pin in pins.items());report={'schema':'rrp-morning-secondary-specular-build-v1','sourceSHA256':pins,'probeSHA256':sha(out),'probeBytes':out.stat().st_size,'commands':[list(map(str,command))],'runtimeEnabled':False,'nativeGameOrDriverExecuted':False}
 (OUT/'secondary-build-report.json').write_text(json.dumps(report,indent=2)+'\n','utf8');print(json.dumps({'probeSHA256':sha(out),'bytes':out.stat().st_size}))
if __name__=='__main__':main()
