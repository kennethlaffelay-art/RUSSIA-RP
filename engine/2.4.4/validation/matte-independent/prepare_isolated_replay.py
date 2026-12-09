"""Preserve copied evidence and prepare only owned isolated replay paths/dependencies."""
from pathlib import Path
from datetime import datetime,timezone
import ast,hashlib,json
OUT=Path(__file__).resolve().parent;R=OUT.parents[1];W=R.parents[1]
A=R/'research/graphics-audit'
def sha(path):return hashlib.sha256(path.read_bytes()).hexdigest()
def definition(path,name,kind):
 text=path.read_text('utf8');node=next(n for n in ast.parse(text).body if isinstance(n,kind)and n.name==name)
 return ast.get_source_segment(text,node)
def preserve(path,dest):
 assert path.resolve().is_relative_to(R.resolve())and dest.resolve().is_relative_to(R.resolve())
 assert path.exists()and not path.is_symlink()and not dest.exists()
 path.rename(dest)
def main():
 target=OUT/'isolated-replay-preparation.json';assert not target.exists()
 assert sha(A/'matte-profile-manifest.json')=='703df65a1a2626c0b3be46ba13279207d898bbeb93cfdb41f69752035038cfb8'
 for folder in (A,OUT):
  for name in ('matte-profile-manifest.json','graphics-audit.json','candidate-manifest.json','gpu-oracle-report.json','opaque-visual-report.json','shader-build-report.json'):
   path=folder/name
   if path.exists():preserve(path,path.with_name(path.stem+'.origin.json'))
  if(folder/'captured').exists():preserve(folder/'captured',folder/'captured-origin')
 for name in ('shader-probe.so','compile.log'):
  path=OUT/name
  if path.exists():preserve(path,path.with_name(path.stem+'.origin'+path.suffix))
 # Bundle project ELF/relocation logic locally; Unicorn/Capstone remain external tools.
 elf_source=W/'work/scene-upgrade-20261206/native-research/audit_shadows.py'
 load_source=W/'work/engine-upgrade-20261208/lighting/headlights/verify_native_abi.py'
 loader=("from pathlib import Path\nimport struct,sys\nsys.dont_write_bytecode=True\n"
  "W=Path(__file__).resolve().parents[5]\n"
  "sys.path.insert(0,str(W/'work/render-upgrade-20261207/materials/toolchain'))\n"
  "sys.path.insert(0,str(W/'work/readonly-audit-tools'))\n"
  "from unicorn import Uc,UC_ARCH_ARM64,UC_MODE_ARM\nimport capstone\n\n"+
  definition(elf_source,'ELF',ast.ClassDef)+'\n\n'+definition(elf_source,'disassemble',ast.FunctionDef)+'\n\n'+definition(load_source,'load',ast.FunctionDef)+'\n')
 vm_old=W/'work/engine-evening-20261208/research/host-cross-driver/extract_reuse.py'
 vm=("from pathlib import Path\nimport gc,hashlib,importlib.util,json,struct,sys\nsys.dont_write_bytecode=True\n"
  "ROOT=Path(__file__).resolve().parents[1];WS=ROOT.parents[3]\n"
  "spec=importlib.util.spec_from_file_location('matte_bundled_ELF',Path(__file__).with_name('vm_elf.py'));base=importlib.util.module_from_spec(spec);spec.loader.exec_module(base)\n"
  "from unicorn import UC_HOOK_CODE\nfrom unicorn.arm64_const import *\n"
  "def sha(b):return hashlib.sha256(b).hexdigest()\n\n"+definition(vm_old,'create_vm',ast.FunctionDef)+'\n')
 for folder in (A/'helpers',OUT/'helpers'):
  folder.mkdir(exist_ok=True)
  (folder/'vm_elf.py').write_text(loader,'utf8')
 (OUT/'helpers/tracked_vm.py').write_text(vm,'utf8')
 base=W/'work/render-upgrade-20261207/materials'
 helper_records={}
 for name in ('capture_builders.py','capture_final_sources.py'):
  src=base/name;text=src.read_text('utf8')
  text=text.replace('ws=root.parents[2]','ws=root.parents[4]')
  text=text.replace("sys.path.insert(0,str(root/'toolchain'))","sys.path.insert(0,str(ws/'work/render-upgrade-20261207/materials/toolchain'))")
  text=text.replace("sys.path.insert(0,str(ws/'work/scene-upgrade-20261206/native-research'))","sys.path.insert(0,str(root))")
  text=text.replace('from audit_shadows import ELF,disassemble','from vm_elf import ELF,disassemble').replace('from audit_shadows import ELF','from vm_elf import ELF')
  text=text.replace('RUSSIA-RP-2.2.1.apk','RUSSIA-RP-2.4.3.apk')
  path=A/'helpers'/name;path.write_text(text,'utf8');helper_records[name]={'originalSHA256':sha(src),'isolatedSHA256':sha(path)}
 # Change only new copies. Their Python root derivations otherwise stay valid.
 path=A/'capture_matte_profiles.py';text=path.read_text('utf8').replace("BASE=W/'work/render-upgrade-20261207/materials'","BASE=OUT/'helpers'");path.write_text(text,'utf8')
 path=OUT/'extract_and_check.py';text=path.read_text('utf8').replace("OLD=W/'work/engine-evening-20261208/research/host-cross-driver/extract_reuse.py'","OLD=OUT/'helpers/tracked_vm.py'")
 text=text.replace("report['sourceBinding'][OLD.relative_to(W).as_posix()]=sha(OLD.read_bytes())", "report['sourceBinding'][OLD.relative_to(W).as_posix()]=sha(OLD.read_bytes())\n report['sourceBinding'][(OUT/'helpers/vm_elf.py').relative_to(W).as_posix()]=sha((OUT/'helpers/vm_elf.py').read_bytes())")
 path.write_text(text,'utf8')
 host_old=W/'work/engine-late-20261208/validation/anisotropy/host_egl.py';(OUT/'host_egl.py').write_bytes(host_old.read_bytes())
 path=OUT/'gpu_oracle.py';text=path.read_text('utf8').replace("HELPER=W/'work/engine-late-20261208/validation/anisotropy/host_egl.py'","HELPER=OUT/'host_egl.py'");path.write_text(text,'utf8')
 result={'schema':'rrp-matte-isolated-replay-preparation-v1','createdUTC':datetime.now(timezone.utc).isoformat(),
  'modifiedOnlyNewOwnedCopies':True,'originalMorningModified':False,'originalNativeManifestSHA256':sha(A/'matte-profile-manifest.origin.json'),
  'bundledCaptureHelpers':helper_records,'ELFClassOriginSHA256':sha(elf_source),'ELFLoadOriginSHA256':sha(load_source),
  'trackedVMOriginSHA256':sha(vm_old),'hostEGLOriginSHA256':sha(host_old),
  'notes':['All43/46production source inputs are separately root-copied; project loader/capture/GPU helper source dependencies are now local to the unique graphics stage.',
   'Existing official NDK, baseline243APK, PythonUnicorn/Capstone andSDKANGLE DLLs remain external prerequisites, not copied binaries.']}
 target.write_text(json.dumps(result,indent=2)+'\n','utf8')
 print(json.dumps({'preparationSHA256':sha(target),'originManifestSHA256':result['originalNativeManifestSHA256']}))
if __name__=='__main__':main()
