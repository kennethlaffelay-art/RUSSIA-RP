"""Compile exactly the same allocation-free core for host tests and Android ABIs."""
from pathlib import Path
import hashlib,json,subprocess,sys
sys.dont_write_bytecode=True
ROOT=Path(__file__).resolve().parent;WS=ROOT.parents[2]
BIN=Path('C:/Users/vladi/Documents/Codex/rrp-ndk-r27d/toolchains/llvm/prebuilt/windows-x86_64/bin')
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def main():
 commands=[]
 def run(args):
  args=list(map(str,args));commands.append(args);subprocess.run(args,check=True,capture_output=True)
 flags=['-O2','-Wall','-Wextra','-Werror','-fno-exceptions','-fno-rtti','-fno-stack-protector']
 for src in('sampler_core','test_exports'):
  run([BIN/'clang++.exe','--target=x86_64-pc-windows-msvc',*flags,'-c',ROOT/(src+'.cpp'),'-o',ROOT/(src+'.obj')])
 run([BIN/'ld.lld.exe','-flavor','link','/dll','/noentry','/nodefaultlib','/machine:x64','/out:'+str(ROOT/'sampler_test.dll'),ROOT/'sampler_core.obj',ROOT/'test_exports.obj'])
 for abi,target in(('arm64-v8a','aarch64-linux-android21'),('armeabi-v7a','armv7a-linux-androideabi21')):
  run([BIN/'clang++.exe','--target='+target,*flags,'-fPIC','-fvisibility=hidden','-c',ROOT/'sampler_core.cpp','-o',ROOT/('sampler_core-'+abi+'.o')])
 sources={n:sha(ROOT/n)for n in('sampler_core.h','sampler_core.cpp','test_exports.cpp','build_core.py')}
 artifacts={p.name:{'sha256':sha(p),'bytes':p.stat().st_size}for p in ROOT.iterdir()if p.suffix in('.dll','.obj','.o')}
 report={'schema':'rrp-late-sampler-core-build-v1','passed':True,'sourcePins':sources,'artifacts':artifacts,'commands':commands,'compilerSHA256':sha(BIN/'clang++.exe'),'linkerSHA256':sha(BIN/'ld.lld.exe'),'AndroidProof':'compile-only portable core; no installed hook/nativeGame execution','hostDLLUsesCRT':False}
 (ROOT/'build-report.json').write_text(json.dumps(report,indent=2)+'\n');print(json.dumps(report))
if __name__=='__main__':main()
