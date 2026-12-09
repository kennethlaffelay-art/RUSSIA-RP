"""Compile the same freestanding C++ on Windows/three NDK ABIs and execute host tests."""
from pathlib import Path
from datetime import datetime,timezone
import ctypes,hashlib,json,shutil,struct,subprocess,threading,time,uuid
R=Path(__file__).resolve().parent;W=R.parents[2]
BIN=Path('C:/Users/vladi/Documents/Codex/rrp-ndk-r27d/toolchains/llvm/prebuilt/windows-x86_64/bin')
def sha(b):return hashlib.sha256(b).hexdigest()
def bind(p):return {'path':p.relative_to(W).as_posix(),'bytes':p.stat().st_size,'sha256':sha(p.read_bytes())}
def run(args,log):
 p=subprocess.run(list(map(str,args)),capture_output=True,timeout=120,creationflags=getattr(subprocess,'CREATE_NO_WINDOW',0));log.write_bytes(p.stdout+p.stderr)
 assert p.returncode==0,(p.returncode,(p.stdout+p.stderr).decode('utf8','replace')[-6000:]);return p
def main():
 out=R/'build'/('run-'+uuid.uuid4().hex[:12]);out.mkdir(parents=True,exist_ok=False)
 names=[*(str(R.relative_to(W)/n).replace('\\','/') for n in ('light_transport_v6.h','qualified_sources_v6.h','test_driver.cpp','source-policy.json','prepare_sources.py','derive_core.py','core-derivation.json','build_and_test.py')),'work/engine-night-20261210/light-transport/light_transport.h','work/engine-night-20261210/light-transport/bounded_storage.h','work/engine-night-20261210/lights/translation-research/proposal-v6/relative_snapshot.h','work/engine-night-20261210/lights/translation-research/proposal-v6/range-contract-v1/range_snapshot.h'];pins={};source=out/'source';source.mkdir();snapshotR=source/'light-transport-v6'
 for name in names:
  raw=(W/name).read_bytes();pins[name]=sha(raw);prefix='work/engine-night-20261210/';assert name.startswith(prefix);p=source/name[len(prefix):];p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(raw)
 report={'schema':'rrp-owned-v6-light-transport-compiled-tests-v1','startedUTC':datetime.now(timezone.utc).isoformat(),'status':'failed','sourceBinding':pins,'sourceSnapshot':source.relative_to(W).as_posix(),'runtimeEnabled':False,'actualGame':False,'actualAndroidProcess':False,'nativeQueueIntegrationProven':False,'logicalUniformObjects':14,'floatLanes':48,'trustedMeshRasterCertificatesOnly':True,'artifacts':{},'commands':[],'TSAN':{'executed':False,'reason':'No supported Windows ThreadSanitizer runtime/toolchain is provided; this report does not imply a TSAN pass.'}}
 try:
  common=['-std=c++17','-O2','-fno-fast-math','-ffreestanding','-fno-builtin','-fno-exceptions','-fno-rtti','-fno-stack-protector','-fvisibility=hidden','-Wall','-Wextra','-Werror']
  host=out/'host';host.mkdir();obj=host/'test_driver.obj';dll=host/'light-transport-tests.dll'
  args=[BIN/'clang++.exe','--target=x86_64-pc-windows-msvc','-mno-stack-arg-probe',*common,'-c',snapshotR/'test_driver.cpp','-o',obj];report['commands'].append(list(map(str,args)));run(args,host/'compile.log')
  args=[BIN/'ld.lld.exe','-flavor','link','/dll','/noentry','/nodefaultlib','/out:'+str(dll),obj];report['commands'].append(list(map(str,args)));run(args,host/'link.log')
  raw=dll.read_bytes();pe=struct.unpack_from('<I',raw,0x3c)[0];assert raw[pe:pe+4]==b'PE\0\0';optional=pe+24;assert struct.unpack_from('<H',raw,optional)[0]==0x20b;imports=struct.unpack_from('<II',raw,optional+112+8);assert imports==(0,0),'Host fixture has unexpected DLL/CRT imports'
  report['artifacts']['Windows']=bind(dll);report['WindowsImportDirectory']={'RVA':imports[0],'bytes':imports[1],'noCRTOrHeapOrExternalImports':True}
  lib=ctypes.CDLL(str(dll))
  for name in('RunDeterministic','BeginConcurrent','ProduceOne','ConsumeOne'):getattr(lib,name).restype=ctypes.c_uint32
  for name in('GetChecks','GetFailures','GetFirstFailure','GetSizeState','GetSizeCommand','GetEvents','ConcurrentValue','GetEventField'):getattr(lib,name).restype=ctypes.c_uint64
  lib.ProduceOne.argtypes=[ctypes.c_uint64];lib.ConcurrentValue.argtypes=[ctypes.c_uint32];lib.GetEventField.argtypes=[ctypes.c_uint32,ctypes.c_uint32]
  code=lib.RunDeterministic();report['deterministic']={'returnCode':code,'checks':lib.GetChecks(),'failures':lib.GetFailures(),'firstFailureCheck':lib.GetFirstFailure(),'stateBytes':lib.GetSizeState(),'commandBytes':lib.GetSizeCommand()}
  assert code==0,report['deterministic']
  report['deterministicFinalCapacityTrace']=[[lib.GetEventField(i,j)for j in range(8)]for i in range(min(140,lib.GetEvents()))]
  assert lib.BeginConcurrent()==0;total=200000;errors=[];stop=threading.Event();counts=[0,0]
  def producer():
   try:
    n=1
    while n<=total and not stop.is_set():
     if lib.ProduceOne(n):counts[0]+=1;n+=1
     else:time.sleep(0)
   except BaseException as e:errors.append(repr(e));stop.set()
  def consumer():
   try:
    while counts[1]<total and not stop.is_set():
     code=lib.ConsumeOne()
     if code==1:counts[1]+=1
     elif code==2:raise RuntimeError('Consumer event was not one complete owned draw')
     else:time.sleep(0)
   except BaseException as e:errors.append(repr(e));stop.set()
  start=time.monotonic();threads=[threading.Thread(target=producer),threading.Thread(target=consumer)]
  for t in threads:t.start()
  for t in threads:t.join(timeout=120)
  if any(t.is_alive()for t in threads):stop.set()
  for t in threads:t.join(timeout=5)
  report['concurrency']={'targetCommands':total,'pythonThreadCompletions':counts,'CXXProduced':lib.ConcurrentValue(0),'CXXConsumed':lib.ConcurrentValue(1),'CXXOrderOrPayloadErrors':lib.ConcurrentValue(2),'nonfiniteOrNoncanonicalUploads':lib.ConcurrentValue(3),'unexpectedOriginalRoutes':lib.ConcurrentValue(4),'elapsedSeconds':time.monotonic()-start,'twoHostThreads':True,'ctypesCDLLReleasesGIL':True,'errors':errors,'threadsClosed':not any(t.is_alive()for t in threads),'scope':'Actual same C++ core in a freestanding Windows DLL. One producer and one consumer concurrently exchange immutable value packets. This is not a native Game/RQ/GL test.'}
  assert not errors and counts==[total,total]and all(not t.is_alive()for t in threads)
  assert all(lib.ConcurrentValue(i)==value for i,value in enumerate((total,total,0,0,0))),report['concurrency']
  for abi,target in(('armeabi-v7a','armv7a-linux-androideabi26'),('arm64-v8a','aarch64-linux-android26'),('x86_64','x86_64-linux-android26')):
   folder=out/abi;folder.mkdir();artifact=folder/'liblight-transport-tests.so'
   runtime=Path(run([BIN/'clang++.exe','--target='+target,'--print-libgcc-file-name'],folder/'compiler-runtime-path.txt').stdout.decode().strip());assert runtime.is_file()and runtime.is_relative_to(BIN.parent)
   args=[BIN/'clang++.exe','--target='+target,*common,'-fPIC','-shared','-nostdlib','-Wl,--no-undefined','-Wl,-z,max-page-size=16384',snapshotR/'test_driver.cpp',runtime,'-o',artifact];report['commands'].append(list(map(str,args)));run(args,folder/'compile.log')
   symbols=run([BIN/'llvm-nm.exe','--undefined-only',artifact],folder/'undefined.txt').stdout.decode();assert not symbols.strip(),'NDK fixture has external runtime/heap imports'
   data=artifact.read_bytes();assert data[:4]==b'\x7fELF';report['artifacts'][abi]={**bind(artifact),'elfClass':data[4],'machine':struct.unpack_from('<H',data,18)[0],'undefinedImports':0,'compiledOnly':True,'compilerRuntime':{'path':str(runtime),'bytes':runtime.stat().st_size,'sha256':sha(runtime.read_bytes()),'scope':'Statically selected compiler arithmetic/memory builtins; no unresolved libc/heap/thread imports remain.'}}
  assert all(sha((W/name).read_bytes())==digest for name,digest in pins.items());report['status']='passed';report['completedUTC']=datetime.now(timezone.utc).isoformat()
 except BaseException as error:
  report['error']=repr(error);raise
 finally:
  p=out/'report.json';p.write_text(json.dumps(report,indent=2)+'\n');print(json.dumps({'report':p.relative_to(W).as_posix(),'sha256':sha(p.read_bytes()),'status':report['status'],'deterministic':report.get('deterministic'),'concurrency':report.get('concurrency')}),flush=True)
if __name__=='__main__':main()
