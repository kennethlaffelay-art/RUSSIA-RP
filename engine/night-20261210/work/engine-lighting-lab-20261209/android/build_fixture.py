"""Compile an already source-bound standalone fixture; no device commands."""
from pathlib import Path
from datetime import datetime,timezone
import hashlib,json,subprocess
R=Path(__file__).resolve().parent;L=R.parent;W=L.parents[1]
def sha(b):return hashlib.sha256(b).hexdigest()
def bind(p):return {'path':p.relative_to(W).as_posix(),'bytes':p.stat().st_size,'sha256':sha(p.read_bytes())}
def main():
 receipt=R/'source-receipt.json';assert sha(receipt.read_bytes())=='a0e271a9702f2b672681684294604345ac2380ddf6d7c62873919d9cc5863b45';source=json.loads(receipt.read_bytes());pins=source['sourceBinding']
 for name,digest in pins.items():assert sha((W/name).read_bytes())==digest
 compiler=Path('C:/Users/vladi/Documents/Codex/rrp-ndk-r27d/toolchains/llvm/prebuilt/windows-x86_64/bin/clang++.exe');out=R/'spot-fixture-x86_64';assert not out.exists()
 args=[str(compiler),'--target=x86_64-linux-android26','-std=c++17','-O2','-fno-fast-math','-static-libstdc++','-Wall','-Wextra','-Werror',str(R/'spot_fixture.cpp'),'-lEGL','-lGLESv2','-Wl,-z,max-page-size=16384','-o',str(out)]
 result=subprocess.run(args,capture_output=True,creationflags=getattr(subprocess,'CREATE_NO_WINDOW',0));(R/'compile.log').write_bytes(result.stdout+result.stderr);assert result.returncode==0,(result.stdout+result.stderr).decode();assert 0<out.stat().st_size<3*1024**2
 for name,digest in pins.items():assert sha((W/name).read_bytes())==digest
 report={'schema':'rrp-OFF-spot-v4-Android-fixture-build-v1','createdUTC':datetime.now(timezone.utc).isoformat(),'sourceBinding':pins,'sourceReceipt':bind(receipt),'builder':bind(Path(__file__).resolve()),'artifact':bind(out),'command':args,'GLExecuted':False,'actualGame':False,'AndroidPackageInstalled':False,'newNativeUniformIDs':0,'laboratoryUniformVec4Count':4,'scope':'Standalone source-embedded EGL fixture, no APK/JNI/Game/native producer or hooks.'}
 p=R/'build-report.json';assert not p.exists();p.write_text(json.dumps(report,indent=2)+'\n');print(json.dumps({'artifact':bind(out),'report':bind(p)}))
if __name__=='__main__':main()
