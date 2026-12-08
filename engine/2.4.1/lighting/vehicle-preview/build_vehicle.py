from pathlib import Path
import hashlib,json,subprocess
ROOT=Path(__file__).resolve().parent;LIGHT=ROOT.parent;ENGINE=LIGHT.parent
TOOL=Path('C:/Users/vladi/Documents/Codex/rrp-ndk-r27d/toolchains/llvm/prebuilt/windows-x86_64/bin')
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def main():
 v=LIGHT/'rewritten/actual-00002062-quality3.vertex.glsl';f=v.with_name(v.name.replace('.vertex.','.fragment.'))
 h='#pragma once\nstatic const char* kVehicleVertex=R"VEHICLE('+v.read_text('utf8')+')VEHICLE";\nstatic const char* kVehicleFragment=R"VEHICLE('+f.read_text('utf8')+')VEHICLE";\n'
 (ROOT/'preview_shaders.h').write_text(h,encoding='utf8',newline='\n')
 sources=[ROOT/'vehicle_fixture.cpp',LIGHT/'lighting_transform.cpp',ENGINE/'normal_math/normal_adapter.cpp'];inputs=sources+[ROOT/'preview_shaders.h',LIGHT/'lighting_transform.h',LIGHT/'known_profiles.h',ENGINE/'normal_math/normal_adapter.h',ENGINE/'materials/material_transform.h',ROOT/'dataset/vehicle.bin',ROOT/'dataset-manifest.json',v,f]
 pins={str(p):sha(p)for p in inputs};out=ROOT/'build';out.mkdir(exist_ok=True);binary=out/'vehicle-fixture'
 args=[TOOL/'clang++.exe','--target=x86_64-linux-android26','-std=c++17','-Wall','-Wextra','-Werror','-O2','-static-libstdc++',*sources,'-lEGL','-lGLESv2','-o',binary]
 p=subprocess.run(list(map(str,args)),capture_output=True,creationflags=subprocess.CREATE_NO_WINDOW);(out/'compile.log').write_bytes(p.stdout+p.stderr)
 if p.returncode:raise RuntimeError('Vehicle compile failed: '+str(out/'compile.log'))
 assert pins=={str(p):sha(p)for p in inputs},'sources raced build'
 report={'schema':'rrp-real-vehicle-preview-build-v1','sourceSHA256':pins,'binarySHA256':sha(binary),'binaryBytes':binary.stat().st_size,'datasetSHA256':sha(ROOT/'dataset/vehicle.bin'),'runtimeOrResourcePackChanged':False,'actualGLESExecuted':False}
 (ROOT/'build-report.json').write_text(json.dumps(report,indent=2)+'\n');print(json.dumps({k:v for k,v in report.items()if k!='sourceSHA256'}))
if __name__=='__main__':main()
