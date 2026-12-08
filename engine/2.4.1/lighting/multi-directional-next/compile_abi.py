"""Compile-only portable transform coverage, no links/hooks/runtime replacement."""
from pathlib import Path
import hashlib,json,struct,subprocess
ROOT=Path(__file__).resolve().parent
NDK=Path('C:/Users/vladi/Documents/Codex/rrp-ndk-r27d/toolchains/llvm/prebuilt/windows-x86_64/bin')
def sha(b):return hashlib.sha256(b).hexdigest()
def main():
    expected='7a30c34ebd96a7839d3f5a5d135ab38f21a7057decbe8d5e8426716effd475bd'
    source=ROOT/'multi_transform.cpp';assert sha(source.read_bytes())==expected
    rows=[]
    for abi,target,machine,bits in(('arm64-v8a','aarch64-linux-android26',183,2),('armeabi-v7a','armv7a-linux-androideabi26',40,1)):
        out=ROOT/'abi-compile'/abi;out.mkdir(parents=True,exist_ok=True);obj=out/'multi_transform.o'
        args=[NDK/'clang++.exe','--target='+target,'-std=c++17','-Wall','-Wextra','-Werror','-O2','-fPIC','-c',source,'-o',obj]
        p=subprocess.run(list(map(str,args)),capture_output=True,creationflags=subprocess.CREATE_NO_WINDOW);(out/'compile.txt').write_bytes(p.stdout+p.stderr);assert p.returncode==0
        raw=obj.read_bytes();assert raw[:4]==b'\x7fELF'and raw[4]==bits and raw[5]==1 and struct.unpack_from('<H',raw,16)[0]==1 and struct.unpack_from('<H',raw,18)[0]==machine
        rows.append({'abi':abi,'target':target,'compilePassed':True,'objectSHA256':sha(raw),'objectBytes':len(raw),'ELFType':'REL','ELFMachine':machine,'args':list(map(str,args))})
    pins={str(p):sha(p.read_bytes())for p in (source,ROOT/'multi_transform.h',ROOT/'known_multi_profiles.h',ROOT.parents[1]/'materials/material_transform.h',Path(__file__))}
    out={'schema':'rrp-multi-directional-portable-abi-compile-v1','sourcePins':pins,'results':rows,'linkedOrInstalled':False,'nativeCodeExecuted':False,'productionModified':False}
    path=ROOT/'abi-compile-report.json';path.write_text(json.dumps(out,indent=2)+'\n');print(json.dumps({'compilePassed':2,'receiptSHA256':sha(path.read_bytes()),'sourceUnchanged':True}))
if __name__=='__main__':main()
