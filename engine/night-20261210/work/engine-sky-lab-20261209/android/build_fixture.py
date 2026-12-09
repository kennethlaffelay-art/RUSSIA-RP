"""Compile only the source-bound standalone sky/cloud laboratory fixture."""
from pathlib import Path
from datetime import datetime,timezone
import hashlib,json,subprocess
R=Path(__file__).resolve().parent;L=R.parent;W=L.parents[1]
def sha(b):return hashlib.sha256(b).hexdigest()
def bind(p):return {'path':p.relative_to(W).as_posix(),'bytes':p.stat().st_size,'sha256':sha(p.read_bytes())}
def main():
 receipt=R/'source-receipt.json';assert sha(receipt.read_bytes())=='9447ec139b8e7525c1c6a4a6eb6f585313c58c1aa15ba5e3daaec720fdd85066';pins=json.loads(receipt.read_bytes())['sourceBinding']
 for name,pin in pins.items():assert sha((W/name).read_bytes())==pin
 compiler=Path('C:/Users/vladi/Documents/Codex/rrp-ndk-r27d/toolchains/llvm/prebuilt/windows-x86_64/bin/clang++.exe');out=R/'sky-fixture-x86_64';assert not out.exists()
 args=[str(compiler),'--target=x86_64-linux-android26','-std=c++17','-O2','-fno-fast-math','-static-libstdc++','-Wall','-Wextra','-Werror',str(R/'sky_fixture.cpp'),'-lEGL','-lGLESv2','-Wl,-z,max-page-size=16384','-o',str(out)]
 result=subprocess.run(args,capture_output=True,creationflags=getattr(subprocess,'CREATE_NO_WINDOW',0));(R/'compile.log').write_bytes(result.stdout+result.stderr);assert result.returncode==0,(result.stdout+result.stderr).decode();assert 0<out.stat().st_size<3*1024**2
 for name,pin in pins.items():assert sha((W/name).read_bytes())==pin
 report={'schema':'rrp-owned-sky-Android-fixture-build-v1','createdUTC':datetime.now(timezone.utc).isoformat(),'sourceBinding':pins,'sourceReceipt':bind(receipt),'builder':bind(Path(__file__).resolve()),'artifact':bind(out),'command':args,'GLExecuted':False,'actualGame':False,'AndroidPackageInstalled':False,'nativeGameSkyComparison':False,'scope':'Own sky/cloud GLSL with decoded authored pixels and explicit controlled uniforms; standalone EGL, no production renderer or native ownership.'}
 p=R/'build-report.json';assert not p.exists();p.write_text(json.dumps(report,indent=2)+'\n');print(json.dumps({'artifact':bind(out),'report':bind(p)}))
if __name__=='__main__':main()
