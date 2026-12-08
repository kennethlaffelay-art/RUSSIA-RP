from pathlib import Path
import hashlib,json,subprocess
ROOT=Path(__file__).resolve().parent
TOOL=Path('C:/Users/vladi/Documents/Codex/rrp-ndk-r27d/toolchains/llvm/prebuilt/windows-x86_64/bin')

def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()

def main():
 sources=[ROOT/'lighting_transform.cpp',ROOT/'lighting_transform.h',ROOT/'known_profiles.h',ROOT/'lighting_fixture.cpp',ROOT.parent/'materials/material_transform.h']
 pins={str(p.relative_to(ROOT.parent)):sha(p)for p in sources}
 report={'schema':'rrp-lighting-native-build-v1','sourceSHA256':pins,'artifacts':{},'physicalGameFrameVerified':False}
 for abi,target in [('armeabi-v7a','armv7a-linux-androideabi26'),('arm64-v8a','aarch64-linux-android26'),('x86_64','x86_64-linux-android26')]:
  out=ROOT/'build'/abi;out.mkdir(parents=True,exist_ok=True)
  obj=out/'lighting_transform.o'
  args=[TOOL/'clang++.exe','--target='+target,'-std=c++17','-Wall','-Wextra','-Werror','-O2','-fPIC','-fvisibility=hidden','-c',ROOT/'lighting_transform.cpp','-o',obj]
  p=subprocess.run(list(map(str,args)),capture_output=True,creationflags=subprocess.CREATE_NO_WINDOW);(out/'compile.log').write_bytes(p.stdout+p.stderr)
  if p.returncode:raise RuntimeError('Lighting compile failed: '+str(out/'compile.log'))
  row={'objectSHA256':sha(obj),'bytes':obj.stat().st_size}
  if abi=='x86_64':
   fixture=out/'lighting-fixture'
   args=[TOOL/'clang++.exe','--target='+target,'-std=c++17','-Wall','-Wextra','-Werror','-O2','-static-libstdc++',ROOT/'lighting_fixture.cpp',obj,'-lEGL','-lGLESv2','-o',fixture]
   p=subprocess.run(list(map(str,args)),capture_output=True,creationflags=subprocess.CREATE_NO_WINDOW);(out/'fixture-compile.log').write_bytes(p.stdout+p.stderr)
   if p.returncode:raise RuntimeError('Lighting fixture compile failed: '+str(out/'fixture-compile.log'))
   row.update(fixture=str(fixture.relative_to(ROOT)),fixtureSHA256=sha(fixture),fixtureBytes=fixture.stat().st_size)
  report['artifacts'][abi]=row
 assert pins=={str(p.relative_to(ROOT.parent)):sha(p)for p in sources},'source raced build'
 (ROOT/'build-report.json').write_text(json.dumps(report,indent=2)+'\n')
 print(json.dumps(report,indent=2))

if __name__=='__main__':main()
