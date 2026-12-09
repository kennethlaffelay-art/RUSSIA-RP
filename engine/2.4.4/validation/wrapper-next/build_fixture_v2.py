"""Build only after the final combined wrapper is present; never deploy/run it."""
from pathlib import Path
from datetime import datetime,timezone
import hashlib,json,re,subprocess,sys
sys.dont_write_bytecode=True
OUT=Path(__file__).resolve().parent;R=OUT.parents[1];W=R.parents[1]
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def main():
 compiler=Path('C:/Users/vladi/Documents/Codex/rrp-ndk-r27d/toolchains/llvm/prebuilt/windows-x86_64/bin/clang++.exe')
 modules=['materials/material_link.cpp','materials/material_transform.cpp','lighting/lighting_transform.cpp','lighting/skin_transform.cpp',
  'lighting/multi-directional-next/multi_transform.cpp','lighting/skinned-multi/skinned_multi_transform.cpp','lighting/gradient-next/gradient_transform.cpp',
  'lighting/matte-next/matte_transform.cpp','lighting/car-next/car_transform.cpp','lighting/prelit-next/prelit_transform.cpp',
  'normal_math/normal_adapter.cpp','lighting/secondary-next/secondary_specular.cpp']
 text=(R/modules[0]).read_text('utf8')
 for name in('makeMatteLightingCandidate','makeCarReflectionCandidate','makePrelitMatteCandidate','makeSecondarySpecularCandidate'):assert name in text,'Final combined wrapper not ready: '+name
 assert text.index('improveNormalMatrix(candidate)')<text.index('makeSecondarySpecularCandidate'),'Secondary fingerprint must follow normal adapter'
 inputs=set();dirs=[R/'materials']
 def include(p):
  p=p.resolve();assert p.is_relative_to(R.resolve()),p
  if p in inputs:return
  assert p.is_file(),p;inputs.add(p)
  for name in re.findall(r'^\s*#include\s+"([^"\n]+)"',p.read_text('utf8'),re.M):
   targets=[p.parent/name,*[d/name for d in dirs]];dep=next((x for x in targets if x.is_file()),None);assert dep is not None,(p,name);include(dep)
 for p in[OUT/'wrapper_fixture_v2.cpp',*[R/x for x in modules]]:include(p)
 inputs.add(Path(__file__).resolve());pins={p.relative_to(W).as_posix():sha(p)for p in sorted(inputs)}
 binary=OUT/'wrapper-fixture-v2-x86_64';assert not binary.exists()
 args=[str(compiler),'--target=x86_64-linux-android26','-std=c++17','-O2','-fno-fast-math','-static-libstdc++','-Wall','-Wextra','-Werror','-DRRP_QA_PRELIT=1','-I'+str(R/'materials'),str(OUT/'wrapper_fixture_v2.cpp'),*[str(R/x)for x in modules],'-lEGL','-lGLESv2','-ldl',
  *['-Wl,--wrap='+name for name in('glGetIntegerv','glGetShaderPrecisionFormat','glGetBooleanv','glCreateShader','glAttachShader','glGetString')],'-Wl,-z,max-page-size=16384','-o',str(binary)]
 result=subprocess.run(args,capture_output=True,creationflags=getattr(subprocess,'CREATE_NO_WINDOW',0));(OUT/'compile-v2.log').write_bytes(result.stdout+result.stderr);assert result.returncode==0,(result.stdout+result.stderr).decode()
 assert all(sha(W/path)==pin for path,pin in pins.items()),'Source changed during fixture build'
 report={'schema':'rrp-graphics244-integrated-wrapper-fixture-build-v1','createdUTC':datetime.now(timezone.utc).isoformat(),'sourceBinding':pins,'artifactBinding':{'fixture':{'path':binary.relative_to(W).as_posix(),'sha256':sha(binary),'bytes':binary.stat().st_size}},'command':args,'GLRuntimeExecuted':False,'GameFrame':False,'AndroidPackageInstalled':False,'expectedPositiveProfiles':303,'expectedInvalidOriginalProfiles':5,'expectedSecondaryActivations':76,'expectedNewNormalAdapters':144,'scope':'Same final production material wrapper and all directly/recursively included project headers, standalone Android x86_64 EGL executable only.','limits':['Build-only receipt. Device execution and actual driver/API results must be recorded separately.','No whole Game or JNI/hook installation is part of this fixture.']}
 target=OUT/'fixture-v2-build-report.json';assert not target.exists();target.write_text(json.dumps(report,indent=2)+'\n','utf8');print(json.dumps({'binarySHA256':sha(binary),'bytes':binary.stat().st_size,'inputFiles':len(pins)}),flush=True)
if __name__=='__main__':main()
