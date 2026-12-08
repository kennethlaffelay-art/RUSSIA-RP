from pathlib import Path
import hashlib,json,subprocess
ROOT=Path(__file__).resolve().parent;WS=ROOT.parents[3];OLD=WS/'work/engine-upgrade-20261208'
TOOL=Path('C:/Users/vladi/Documents/Codex/rrp-ndk-r27d/toolchains/llvm/prebuilt/windows-x86_64/bin')
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def main():
 files=[ROOT/n for n in('skinned_multi_transform.cpp','skinned_multi_transform.h','known_skinned_multi_profiles.h','skinned_multi_fixture.cpp')]+[OLD/'materials/material_transform.h']
 pins={str(p.relative_to(WS)):sha(p)for p in files};report={'schema':'rrp-evening-skinned-multi-build-v1','sourceSHA256':pins,'artifacts':{},'physicalGameFrameVerified':False}
 for abi,target in [('armeabi-v7a','armv7a-linux-androideabi26'),('arm64-v8a','aarch64-linux-android26'),('x86_64','x86_64-linux-android26')]:
  out=ROOT/'build'/abi;out.mkdir(parents=True,exist_ok=True);obj=out/'skinned_multi_transform.o'
  args=[TOOL/'clang++.exe','--target='+target,'-std=c++17','-Wall','-Wextra','-Werror','-O2','-fPIC','-fvisibility=hidden','-I',OLD/'materials','-c',ROOT/'skinned_multi_transform.cpp','-o',obj]
  p=subprocess.run(list(map(str,args)),capture_output=True,creationflags=subprocess.CREATE_NO_WINDOW);(out/'compile.log').write_bytes(p.stdout+p.stderr)
  if p.returncode:raise RuntimeError('Transform compile failed: '+str(out/'compile.log'))
  row={'objectSHA256':sha(obj),'bytes':obj.stat().st_size}
  if abi=='x86_64':
   fixture=out/'skinned-multi-fixture';args=[TOOL/'clang++.exe','--target='+target,'-std=c++17','-Wall','-Wextra','-Werror','-O2','-static-libstdc++','-I',OLD/'materials',ROOT/'skinned_multi_fixture.cpp',obj,'-lEGL','-lGLESv2','-o',fixture]
   p=subprocess.run(list(map(str,args)),capture_output=True,creationflags=subprocess.CREATE_NO_WINDOW);(out/'fixture-compile.log').write_bytes(p.stdout+p.stderr)
   if p.returncode:raise RuntimeError('Fixture compile failed: '+str(out/'fixture-compile.log'))
   row.update(fixture=str(fixture.relative_to(ROOT)),fixtureSHA256=sha(fixture),fixtureBytes=fixture.stat().st_size)
  report['artifacts'][abi]=row
 assert pins=={str(p.relative_to(WS)):sha(p)for p in files}
 (ROOT/'build-report.json').write_text(json.dumps(report,indent=2)+'\n');print(json.dumps(report))
if __name__=='__main__':main()
