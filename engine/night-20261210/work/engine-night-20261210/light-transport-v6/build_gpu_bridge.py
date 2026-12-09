"""Compile an isolated no-import Windows C ABI bridge for owned GPU callbacks."""
from pathlib import Path
from datetime import datetime,timezone
import hashlib,json,struct,subprocess,uuid
R=Path(__file__).resolve().parent;W=R.parents[2]
BIN=Path('C:/Users/vladi/Documents/Codex/rrp-ndk-r27d/toolchains/llvm/prebuilt/windows-x86_64/bin')
def sha(b):return hashlib.sha256(b).hexdigest()
def main():
 out=R/'gpu-validation'/('b-'+uuid.uuid4().hex[:8]);out.mkdir(parents=True,exist_ok=False);source=out/'s';source.mkdir();pins={}
 for name in [*(str(R.relative_to(W)/n).replace('\\','/') for n in ('light_transport_v6.h','qualified_sources_v6.h','test_driver.cpp','gpu_bridge.cpp','build_gpu_bridge.py')),'work/engine-night-20261210/light-transport/light_transport.h','work/engine-night-20261210/light-transport/bounded_storage.h','work/engine-night-20261210/lights/translation-research/proposal-v6/relative_snapshot.h','work/engine-night-20261210/lights/translation-research/proposal-v6/range-contract-v1/range_snapshot.h']:
  b=(W/name).read_bytes();pins[name]=sha(b);prefix='work/engine-night-20261210/';assert name.startswith(prefix);p=source/name[len(prefix):];p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(b)
 obj=out/'gpu_bridge.obj';dll=out/'light-transport-gpu.dll'
 commands=[[str(BIN/'clang++.exe'),'--target=x86_64-pc-windows-msvc','-mno-stack-arg-probe','-std=c++17','-O2','-fno-fast-math','-ffreestanding','-fno-builtin','-fno-exceptions','-fno-rtti','-fno-stack-protector','-fvisibility=hidden','-Wall','-Wextra','-Werror','-c',str(source/'light-transport-v6/gpu_bridge.cpp'),'-o',str(obj)],[str(BIN/'ld.lld.exe'),'-flavor','link','/dll','/noentry','/nodefaultlib','/out:'+str(dll),str(obj)]]
 for i,args in enumerate(commands):
  p=subprocess.run(args,capture_output=True,timeout=120,creationflags=getattr(subprocess,'CREATE_NO_WINDOW',0));(out/('tool-'+str(i)+'.log')).write_bytes(p.stdout+p.stderr);assert p.returncode==0,(p.stdout+p.stderr).decode()
 b=dll.read_bytes();pe=struct.unpack_from('<I',b,0x3c)[0];assert b[pe:pe+4]==b'PE\0\0'and struct.unpack_from('<II',b,pe+24+112+8)==(0,0)
 assert all(sha((W/name).read_bytes())==digest for name,digest in pins.items())
 report={'schema':'rrp-owned-v6-light-transport-GPU-bridge-build-v1','createdUTC':datetime.now(timezone.utc).isoformat(),'sourceBinding':pins,'artifact':{'path':dll.relative_to(W).as_posix(),'bytes':len(b),'sha256':sha(b)},'commands':commands,'WindowsImports':0,'actualGLExecuted':False,'actualGame':False,'V4RuntimeAPIChanged':False,'logicalUniformObjects':14,'floatLanes':48,'scope':'Test-only C callback ABI over the exact C++ core; same component source, no native hooks or Game code.'}
 p=out/'build-report.json';p.write_text(json.dumps(report,indent=2)+'\n');print(json.dumps({'report':p.relative_to(W).as_posix(),'sha256':sha(p.read_bytes()),'artifact':report['artifact']}))
if __name__=='__main__':main()
