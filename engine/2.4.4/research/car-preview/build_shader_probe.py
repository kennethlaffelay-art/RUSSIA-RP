"""Compile exact243 selection and current car transform; no GL/Android startup."""
from pathlib import Path
from datetime import datetime,timezone
import hashlib,json,subprocess
OUT=Path(__file__).resolve().parent;ROOT=OUT.parents[1];WS=ROOT.parents[1];OLD=WS/'work/engine-late-20261208'
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def main():
 assert sha(OLD/'materials/material_transform.h')==sha(ROOT/'materials/material_transform.h')
 original=(OLD/'materials/material_link.cpp').read_text('utf8');start=original.index('const bool ready=');end=original.index('        if(!ready)',start);expression=original[start:end].strip()
 own=(OUT/'preview_probe.cpp').read_text();start=own.index('const bool ready=');end=own.index(' // END_BASELINE_SELECTION',start);assert own[start:end].strip()==expression
 baselines=['materials/material_transform.cpp','lighting/skinned-multi/skinned_multi_transform.cpp','lighting/multi-directional-next/multi_transform.cpp','lighting/skin_transform.cpp','lighting/lighting_transform.cpp','lighting/gradient-next/gradient_transform.cpp']
 files=[OUT/'preview_probe.cpp',*[OLD/n for n in baselines],ROOT/'lighting/car-next/car_transform.cpp',ROOT/'normal_math/normal_adapter.cpp']
 headers=[p for folder in('materials','lighting','lighting/skinned-multi','lighting/multi-directional-next','lighting/gradient-next')for p in(OLD/folder).glob('*.h')]
 inputs=files+headers+[ROOT/'lighting/car-next/car_transform.h',ROOT/'lighting/car-next/known_car_profiles.h',ROOT/'normal_math/normal_adapter.h',ROOT/'materials/material_transform.h',OLD/'materials/material_link.cpp',Path(__file__)]
 pins={p.relative_to(WS).as_posix():sha(p)for p in inputs};lib=OUT/'car-probe.so';compiler=Path('C:/Users/vladi/Documents/Codex/rrp-ndk-r27d/toolchains/llvm/prebuilt/windows-x86_64/bin/clang++.exe')
 args=[compiler,'--target=aarch64-linux-android26','-std=c++17','-O2','-fno-fast-math','-fPIC','-shared','-fvisibility=hidden','-static-libstdc++','-Wall','-Wextra','-Werror','-I'+str(OLD/'materials'),*files,'-ldl','-Wl,--no-undefined','-o',lib]
 p=subprocess.run(list(map(str,args)),capture_output=True,creationflags=getattr(subprocess,'CREATE_NO_WINDOW',0));(OUT/'compile.log').write_bytes(p.stdout+p.stderr);assert p.returncode==0
 assert pins=={p.relative_to(WS).as_posix():sha(p)for p in inputs}
 result={'schema':'rrp-real-car-exact-before-after-shader-probe-v1','createdUTC':datetime.now(timezone.utc).isoformat(),'sourceSHA256':pins,'probeSHA256':sha(lib),'probeBytes':lib.stat().st_size,'compileArguments':list(map(str,args)),'baselineSelectionExpressionSHA256':hashlib.sha256(expression.encode()).hexdigest(),'baseline243ActualPureTransformFunctions':baselines,'manualShaderTranslation':False,'GLExecuted':False,'AndroidOrNativeOSLoaded':False}
 (OUT/'probe-build-report.json').write_text(json.dumps(result,indent=2)+'\n');print(json.dumps({'probeSHA256':sha(lib),'bytes':lib.stat().st_size,'sourcePins':len(pins)}))
if __name__=='__main__':main()
