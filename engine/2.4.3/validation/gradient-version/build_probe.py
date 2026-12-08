from pathlib import Path
import hashlib,json,subprocess,sys
sys.dont_write_bytecode=True
ROOT=Path(__file__).resolve().parent;LATE=ROOT.parents[1];WS=ROOT.parents[3];EVENING=WS/'work/engine-evening-20261208'
BIN=Path('C:/Users/vladi/Documents/Codex/rrp-ndk-r27d/toolchains/llvm/prebuilt/windows-x86_64/bin')
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def main():
 files=[ROOT/'before.cpp',ROOT/'after.cpp',ROOT/'build_probe.py']
 for stage in(EVENING,LATE):
  files.extend(stage/'lighting/gradient-next'/n for n in('gradient_transform.cpp','gradient_transform.h','known_gradient_profile.h'))
  files.append(stage/'materials/material_transform.h')
 assert sha(EVENING/'materials/material_transform.h')==sha(LATE/'materials/material_transform.h')
 pins={p.relative_to(WS).as_posix():sha(p)for p in files};out=ROOT/'gradient-version-probe.so'
 args=[BIN/'clang++.exe','--target=aarch64-linux-android26','-std=c++17','-O2','-fPIC','-shared','-fvisibility=hidden','-static-libstdc++','-fno-threadsafe-statics','-I',LATE/'materials',ROOT/'before.cpp',ROOT/'after.cpp','-Wl,--no-undefined','-o',out]
 p=subprocess.run(list(map(str,args)),capture_output=True,creationflags=subprocess.CREATE_NO_WINDOW);(ROOT/'compile.txt').write_bytes(p.stdout+p.stderr);assert p.returncode==0,(ROOT/'compile.txt').read_text();assert pins=={p.relative_to(WS).as_posix():sha(p)for p in files}
 r={'schema':'rrp-late-gradient-version-source-probe-build-v1','passed':True,'sourcePins':pins,'probeSHA256':sha(out),'probeBytes':out.stat().st_size,'command':list(map(str,args)),'compilerSHA256':sha(BIN/'clang++.exe'),'nativeOSLoaded':False,'oldTUOnlySymbolRenames':['gradient_detail','gradientDerivativesSupported','makeGradientCandidate']}
 (ROOT/'build-report.json').write_text(json.dumps(r,indent=2)+'\n');print(json.dumps({'passed':True,'probeSHA256':sha(out),'bytes':out.stat().st_size}))
if __name__=='__main__':main()
