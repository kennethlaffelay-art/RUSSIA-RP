from pathlib import Path
import hashlib,json,subprocess
R=Path(__file__).resolve().parent;ROOT=R.parents[1];WS=ROOT.parents[1];NDK=Path('C:/Users/vladi/Documents/Codex/rrp-ndk-r27d/toolchains/llvm/prebuilt/windows-x86_64/bin')
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def main():
 sources=[R/'shader_probe.cpp',ROOT/'lighting/skinned-multi/skinned_multi_transform.cpp',ROOT/'normal_math/normal_adapter.cpp'];headers=[ROOT/'materials/material_transform.h',ROOT/'lighting/skinned-multi/skinned_multi_transform.h',ROOT/'lighting/skinned-multi/known_skinned_multi_profiles.h',ROOT/'normal_math/normal_adapter.h'];inputs=sources+headers;pins={p.relative_to(WS).as_posix():sha(p)for p in inputs};out=R/'shader-probe.so'
 args=[NDK/'clang++.exe','--target=aarch64-linux-android26','-std=c++17','-O2','-fPIC','-shared','-fvisibility=hidden','-static-libstdc++','-fno-threadsafe-statics','-I',ROOT/'materials','-I',ROOT/'normal_math','-I',ROOT/'lighting/skinned-multi',*sources,'-Wl,--no-undefined','-o',out]
 p=subprocess.run(list(map(str,args)),capture_output=True,creationflags=subprocess.CREATE_NO_WINDOW);(R/'compile.txt').write_bytes(p.stdout+p.stderr);assert p.returncode==0,p.stderr.decode();assert pins=={p.relative_to(WS).as_posix():sha(p)for p in inputs};report={'schema':'rrp-cross-driver-probe-build-v1','sourceSHA256':pins,'probeSHA256':sha(out),'probeBytes':out.stat().st_size,'nativeOSLoaded':False};(R/'build-report.json').write_text(json.dumps(report,indent=2)+'\n');print(json.dumps(report))
if __name__=='__main__':main()
