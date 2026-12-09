"""Compile only isolated source copies; no production native build."""
from pathlib import Path
from datetime import datetime,timezone
import hashlib,json,subprocess,sys
sys.dont_write_bytecode=True
OUT=Path(__file__).resolve().parent;G=OUT.parents[1];W=G.parents[1]
def sha(b):return hashlib.sha256(b).hexdigest()
def main():
 compiler=Path('C:/Users/vladi/Documents/Codex/rrp-ndk-r27d/toolchains/llvm/prebuilt/windows-x86_64/bin/clang++.exe');inputs=[p for p in OUT.rglob('*')if p.is_file()and p.suffix in('.py','.cpp','.h')and '__pycache__'not in p.parts]
 pins={p.relative_to(W).as_posix():sha(p.read_bytes())for p in inputs};binary=OUT/'selector-phase1-x86_64';assert not binary.exists()
 cpp=[OUT/'selector_fixture.cpp',*[OUT/(kind+'_'+family+'.cpp')for kind in('baseline','phase1')for family in('matte','prelit','car')]]
 args=[str(compiler),'--target=x86_64-linux-android26','-std=c++17','-O2','-fno-fast-math','-static-libstdc++','-Wall','-Wextra','-Werror',*[str(p)for p in cpp],'-Wl,--wrap=malloc','-Wl,-z,max-page-size=16384','-o',str(binary)]
 p=subprocess.run(args,capture_output=True,creationflags=getattr(subprocess,'CREATE_NO_WINDOW',0));(OUT/'compile.log').write_bytes(p.stdout+p.stderr);assert p.returncode==0,(p.stdout+p.stderr).decode();assert binary.stat().st_size<3*1024**2
 assert all(sha((W/name).read_bytes())==pin for name,pin in pins.items());report={'schema':'rrp-selector-phase1-build-only','createdUTC':datetime.now(timezone.utc).isoformat(),'sourceBinding':pins,'artifact':{'path':binary.relative_to(W).as_posix(),'sha256':sha(binary.read_bytes()),'bytes':binary.stat().st_size},'command':args,'toolchainDescriptor':{'path':(G/'toolchain/ndk.json').relative_to(W).as_posix(),'sha256':sha((G/'toolchain/ndk.json').read_bytes())},'CPUExecuted':False,'GLExecuted':False,'productionModified':False};target=OUT/'build-report.json';assert not target.exists();target.write_text(json.dumps(report,indent=2)+'\n');print(json.dumps({'artifact':report['artifact'],'sourceFiles':len(pins),'receiptSHA256':sha(target.read_bytes())}))
if __name__=='__main__':main()
