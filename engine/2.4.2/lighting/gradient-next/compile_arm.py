"""Compile-only ABI proof; no loading, hooks, Game or GL execution."""
from pathlib import Path
import hashlib,json,subprocess
ROOT=Path(__file__).resolve().parent;WS=ROOT.parents[3];OLD=WS/'work/engine-upgrade-20261208';NDK=Path('C:/Users/vladi/Documents/Codex/rrp-ndk-r27d/toolchains/llvm/prebuilt/windows-x86_64/bin')
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def main():
 files=[ROOT/n for n in('gradient_transform.cpp','gradient_transform.h','known_gradient_profile.h')]+[OLD/'materials/material_transform.h'];pins={p.relative_to(WS).as_posix():sha(p)for p in files};artifacts={}
 for abi,target in(('armeabi-v7a','armv7a-linux-androideabi26'),('arm64-v8a','aarch64-linux-android26')):
  out=ROOT/'build'/abi;out.mkdir(parents=True,exist_ok=True);obj=out/'gradient_transform.o';args=[NDK/'clang++.exe','--target='+target,'-std=c++17','-Wall','-Wextra','-Werror','-O2','-fPIC','-fvisibility=hidden','-I',OLD/'materials','-c',ROOT/'gradient_transform.cpp','-o',obj];p=subprocess.run(list(map(str,args)),capture_output=True,creationflags=subprocess.CREATE_NO_WINDOW);(out/'compile.txt').write_bytes(p.stdout+p.stderr);assert p.returncode==0,(out/'compile.txt').read_text();artifacts[abi]={'file':obj.relative_to(ROOT).as_posix(),'sha256':sha(obj),'bytes':obj.stat().st_size}
 assert pins=={p.relative_to(WS).as_posix():sha(p)for p in files};r={'schema':'rrp-evening-gradient-arm-compile-v1','sourceSHA256':pins,'artifacts':artifacts,'compileOnly':True,'nativeGameOrGLExecuted':False,'runtimeEnabled':False};(ROOT/'arm-compile-report.json').write_text(json.dumps(r,indent=2)+'\n');print(json.dumps(r))
if __name__=='__main__':main()
