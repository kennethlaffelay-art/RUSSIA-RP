from pathlib import Path
from datetime import datetime,timezone
import hashlib,json,struct,subprocess,sys
sys.dont_write_bytecode=True
R=Path(__file__).resolve().parent;N=R.parents[1];W=N.parents[1];BIN=Path('C:/Users/vladi/Documents/Codex/rrp-ndk-r27d/toolchains/llvm/prebuilt/windows-x86_64/bin')
def sha(b):return hashlib.sha256(b).hexdigest()
def main():
 core=R.parent/'uniform_cache.h';assert sha(core.read_bytes())=='3d4f78b1e9a00fc1baf969e8627c6b8a4d03c6e12030cbb0dc31f08d8d1700e1';files=[core,R/'cache_bridge.cpp',Path(__file__),N/'light-transport-v6/light_transport_v6.h',N/'light-transport/light_transport.h',N/'light-transport/bounded_storage.h',N/'lights/translation-research/proposal-v6/relative_snapshot.h',N/'lights/translation-research/proposal-v6/range-contract-v1/range_snapshot.h'];pins={p.relative_to(W).as_posix():sha(p.read_bytes())for p in files};obj=R/'cache-bridge.obj';dll=R/'cache-bridge.dll';commands=[[str(BIN/'clang++.exe'),'--target=x86_64-pc-windows-msvc','-std=c++17','-O2','-fno-fast-math','-ffreestanding','-fno-builtin','-fno-exceptions','-fno-rtti','-mno-stack-arg-probe','-c',str(R/'cache_bridge.cpp'),'-o',str(obj)],[str(BIN/'ld.lld.exe'),'-flavor','link','/dll','/noentry','/nodefaultlib','/out:'+str(dll),str(obj)]]
 for i,args in enumerate(commands):
  p=subprocess.run(args,capture_output=True,timeout=60,creationflags=getattr(subprocess,'CREATE_NO_WINDOW',0));(R/('build-'+str(i)+'.log')).write_bytes(p.stdout+p.stderr);assert p.returncode==0,(p.stdout+p.stderr).decode()
 data=dll.read_bytes();pe=struct.unpack_from('<I',data,0x3c)[0];assert struct.unpack_from('<II',data,pe+24+112+8)==(0,0);assert all(sha((W/name).read_bytes())==pin for name,pin in pins.items());report={'schema':'rrp-uniform-cache-owned-host-GL-bridge-build-v1','createdUTC':datetime.now(timezone.utc).isoformat(),'sourceBinding':pins,'artifact':{'path':dll.relative_to(W).as_posix(),'bytes':len(data),'sha256':sha(data)},'commands':commands,'WindowsImports':0,'capacity':2,'actualGPUExecuted':False,'actualGame':False};target=R/'build-report.json';assert not target.exists();target.write_text(json.dumps(report,indent=2)+'\n');print(json.dumps({'reportSHA256':sha(target.read_bytes()),'artifact':report['artifact']}))
if __name__=='__main__':main()
