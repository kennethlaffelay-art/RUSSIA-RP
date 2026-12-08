from pathlib import Path
import hashlib,json,subprocess
ROOT=Path(__file__).resolve().parent
NDK=Path('C:/Users/vladi/Documents/Codex/rrp-ndk-r27d/toolchains/llvm/prebuilt/windows-x86_64/bin')
def sha(b):return hashlib.sha256(b).hexdigest()
def main():
    out=ROOT/'build';out.mkdir(exist_ok=True);binary=out/'multi-directional-fixture'
    args=[NDK/'clang++.exe','--target=x86_64-linux-android26','-std=c++17','-Wall','-Wextra','-Werror','-O2','-static-libstdc++',ROOT/'multi_fixture.cpp',ROOT/'multi_transform.cpp',ROOT.parents[1]/'normal_math/normal_adapter.cpp','-lEGL','-lGLESv2','-o',binary]
    p=subprocess.run(list(map(str,args)),capture_output=True,creationflags=subprocess.CREATE_NO_WINDOW);(out/'compile.txt').write_bytes(p.stdout+p.stderr);assert p.returncode==0,(out/'compile.txt').read_text()
    paths=[ROOT/n for n in('multi_fixture.cpp','multi_transform.cpp','multi_transform.h','known_multi_profiles.h','generation-proof.json','generate_candidate.py','extend_fixture.py','capture_fog.py','build_multi.py')]+[ROOT.parents[1]/'materials/material_transform.h',ROOT.parents[1]/'normal_math/normal_adapter.cpp',ROOT.parents[1]/'normal_math/normal_adapter.h']
    report={'schema':'rrp-multi-directional-fixture-build-v1','binarySHA256':sha(binary.read_bytes()),'binaryBytes':binary.stat().st_size,'sourcePins':{str(x):sha(x.read_bytes())for x in paths},'args':list(map(str,args)),'actualGLESExecuted':False,'productionModified':False}
    (ROOT/'build-report.json').write_text(json.dumps(report,indent=2)+'\n');print(json.dumps({'binarySHA256':report['binarySHA256'],'bytes':report['binaryBytes']}))
if __name__=='__main__':main()
