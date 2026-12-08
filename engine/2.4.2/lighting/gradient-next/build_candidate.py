from pathlib import Path
import hashlib,json,subprocess
ROOT=Path(__file__).resolve().parent;WS=ROOT.parents[3];OLD=WS/'work/engine-upgrade-20261208';NDK=Path('C:/Users/vladi/Documents/Codex/rrp-ndk-r27d/toolchains/llvm/prebuilt/windows-x86_64/bin')
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def main():
 files=[ROOT/n for n in('gradient_transform.cpp','gradient_transform.h','known_gradient_profile.h','gradient_fixture.cpp')]+[OLD/'materials/material_transform.h'];pins={str(p.relative_to(WS)):sha(p)for p in files};out=ROOT/'build';out.mkdir(exist_ok=True);binary=out/'gradient-fixture'
 args=[NDK/'clang++.exe','--target=x86_64-linux-android26','-std=c++17','-Wall','-Wextra','-Werror','-O2','-static-libstdc++','-I',OLD/'materials',ROOT/'gradient_fixture.cpp',ROOT/'gradient_transform.cpp','-lGLESv2','-lEGL','-o',binary]
 p=subprocess.run(list(map(str,args)),capture_output=True,creationflags=subprocess.CREATE_NO_WINDOW);(out/'compile.txt').write_bytes(p.stdout+p.stderr);assert p.returncode==0,(out/'compile.txt').read_text()
 assert pins=={str(p.relative_to(WS)):sha(p)for p in files};report={'schema':'rrp-evening-gradient-build-v1','sourceSHA256':pins,'binarySHA256':sha(binary),'binaryBytes':binary.stat().st_size,'actualGLESExecuted':False,'runtimeEnabled':False,'productionModified':False};(ROOT/'build-report.json').write_text(json.dumps(report,indent=2)+'\n');print(json.dumps(report))
if __name__=='__main__':main()
