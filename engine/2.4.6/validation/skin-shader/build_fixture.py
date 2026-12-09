"""Compile the frozen skin shader fixture only, no APK/device commands."""
from pathlib import Path
from datetime import datetime,timezone
import hashlib,json,subprocess
R=Path(__file__).resolve().parent;W=R.parents[3]
def sha(b):return hashlib.sha256(b).hexdigest()
def bind(p):b=p.read_bytes();return {'path':p.relative_to(W).as_posix(),'bytes':len(b),'sha256':sha(b)}
def main():
 source=R/'source-receipt.json';assert sha(source.read_bytes())=='e59be7b7217c087074413b31f19794a4acd0f598408ccc094df90d36018e5e44';pins=json.loads(source.read_bytes())['sourceBinding']
 for n,h in pins.items():assert sha((W/n).read_bytes())==h
 compiler=Path('C:/Users/vladi/Documents/Codex/rrp-ndk-r27d/toolchains/llvm/prebuilt/windows-x86_64/bin/clang++.exe');out=R/'skin-fixture-x86_64';assert not out.exists()
 args=[str(compiler),'--target=x86_64-linux-android26','-std=c++17','-O2','-fno-fast-math','-static-libstdc++','-Wall','-Wextra','-Werror',str(R/'skin_fixture.cpp'),'-lEGL','-lGLESv2','-Wl,-z,max-page-size=16384','-o',str(out)]
 p=subprocess.run(args,capture_output=True,creationflags=getattr(subprocess,'CREATE_NO_WINDOW',0));(R/'compile.log').write_bytes(p.stdout+p.stderr);assert p.returncode==0,(p.stdout+p.stderr).decode();assert 0<out.stat().st_size<3*1024**2
 for n,h in pins.items():assert sha((W/n).read_bytes())==h
 report={'schema':'rrp246-exact-skin-Android-fixture-build-v1','createdUTC':datetime.now(timezone.utc).isoformat(),'sourceBinding':pins,'artifact':bind(out),'command':args,'sourceReceipt':bind(source),'builder':bind(Path(__file__).resolve()),'GLExecuted':False,'actualGame':False,'PackageInstalled':False,'scope':'Exact28current/proposed shaders; controlled17matrixcases, separate CPU rounded-input diffuse oracle and complete alpha/coverage/fallback checks.'}
 p=R/'build-report.json';assert not p.exists();p.write_text(json.dumps(report,indent=2)+'\n');print(json.dumps({'artifact':bind(out),'report':bind(p)}))
if __name__=='__main__':main()
