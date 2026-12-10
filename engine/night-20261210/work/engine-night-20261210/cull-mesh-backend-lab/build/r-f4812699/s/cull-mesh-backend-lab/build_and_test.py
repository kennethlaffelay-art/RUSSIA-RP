"""Compile actual bounded cache on Windows/three NDK ABIs; execute host tests."""
from pathlib import Path
from datetime import datetime,timezone
import ctypes,hashlib,json,struct,subprocess,uuid
R=Path(__file__).resolve().parent;W=R.parents[2];N='work/engine-night-20261210/'
BIN=Path('C:/Users/vladi/Documents/Codex/rrp-ndk-r27d/toolchains/llvm/prebuilt/windows-x86_64/bin')
def sha(b):return hashlib.sha256(b).hexdigest()
def bind(p):return {'path':p.relative_to(W).as_posix(),'bytes':p.stat().st_size,'sha256':sha(p.read_bytes())}
def run(args,log):
 p=subprocess.run(list(map(str,args)),capture_output=True,timeout=120,creationflags=getattr(subprocess,'CREATE_NO_WINDOW',0));log.write_bytes(p.stdout+p.stderr);assert p.returncode==0,(p.stdout+p.stderr).decode('utf8','replace')[-6000:];return p
def main():
 out=R/'build'/('r-'+uuid.uuid4().hex[:8]);out.mkdir(parents=True,exist_ok=False);source=out/'s';source.mkdir();pins={}
 names=[N+'cull-mesh-backend-lab/'+x for x in('controlled_plan.h','test_driver.cpp','build_and_test.py')]+[N+x for x in('light-volume-cull-v1/light_volume_cull.h','mesh-backend-lab/prepared_mesh.h','mesh-backend-lab/mesh_fixtures.h','mesh-bounds-v1/mesh_bounds.h','mesh-bounds-v1/range_adapter.h','light-transport-v7/backend.h','light-transport-v7/qualified_sources_v7.h','uniform-cache-v1/uniform_cache.h','light-transport-v6/light_transport_v6.h','light-transport-v6/qualified_sources_v6.h','light-transport/light_transport.h','light-transport/bounded_storage.h','lights/translation-research/proposal-v6/relative_snapshot.h','lights/translation-research/proposal-v6/range-contract-v1/range_snapshot.h')]
 for name in names:
  raw=(W/name).read_bytes();pins[name]=sha(raw);p=source/name[len(N):];p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(raw)
 report={'schema':'rrp-CPU-model-cull-prepared-mesh-backend-tests-v1','startedUTC':datetime.now(timezone.utc).isoformat(),'status':'failed','sourceBinding':pins,'sourceSnapshot':source.relative_to(W).as_posix(),'runtimeEnabled':False,'actualGame':False,'contextThreadOnly':True,'freshCachePerBackend':True,'newPolicyNotV6Default':True,'multithreadClaim':False,'TSANExecuted':False,'artifacts':{},'commands':[]}
 try:
  common=['-std=c++17','-O2','-fno-fast-math','-ffreestanding','-fno-builtin','-fno-exceptions','-fno-rtti','-fno-stack-protector','-fvisibility=hidden','-Wall','-Wextra','-Werror'];cpp=source/'cull-mesh-backend-lab/test_driver.cpp';obj=out/'tests.obj';dll=out/'uniform-cache-tests.dll'
  for args in([BIN/'clang++.exe','--target=x86_64-pc-windows-msvc','-mno-stack-arg-probe',*common,'-c',cpp,'-o',obj],[BIN/'ld.lld.exe','-flavor','link','/dll','/noentry','/nodefaultlib','/out:'+str(dll),obj]):
   report['commands'].append(list(map(str,args)));run(args,out/('host-'+str(len(report['commands']))+'.log'))
  raw=dll.read_bytes();pe=struct.unpack_from('<I',raw,0x3c)[0];assert raw[pe:pe+4]==b'PE\0\0'and struct.unpack_from('<II',raw,pe+24+112+8)==(0,0)
  report['artifacts']['Windows']=bind(dll);report['WindowsImports']=0
  lib=ctypes.CDLL(str(dll));lib.RunDeterministic.restype=ctypes.c_uint32
  for name in('GetChecks','GetFailures','GetFirstFailure','GetSizeState','GetSizeCommand','GetSizeCache'):getattr(lib,name).restype=ctypes.c_uint64
  result=lib.RunDeterministic();report['deterministic']={'returnCode':result,'checks':lib.GetChecks(),'failures':lib.GetFailures(),'firstFailureCheck':lib.GetFirstFailure(),'testStateBytes':lib.GetSizeState(),'commandBytes':lib.GetSizeCommand(),'cache64Bytes':lib.GetSizeCache()};assert result==0 and lib.GetChecks()>100,report['deterministic']
  lib.GetCacheTrace.restype=ctypes.c_uint64;lib.GetCacheTrace.argtypes=[ctypes.c_uint32];report['computedMeshCullBackendCacheWriteTrace']=[lib.GetCacheTrace(i)for i in range(3)];assert report['computedMeshCullBackendCacheWriteTrace']==[14,0,1]
  lib.GetLedgerCount.restype=ctypes.c_uint64;lib.GetLedgerWord.restype=ctypes.c_uint64;lib.GetLedgerWord.argtypes=[ctypes.c_uint32,ctypes.c_uint32]
  ledger={'schema':'CPU-only-controlled-cull-exact-bit-ledger-v1','wordsPerCase':256,'caseCount':lib.GetLedgerCount(),'wordMap':{'0..3':'case,sourceId,layoutId,variant','4..11':'inputMask,outputMask,clearedMask,status,reason,envelopeProvided,slackFloat64Bits,quarantine','12..22':'input object4,error6,lightSerial','24..31':'meshSHA256 8littleu32words','32..47':'exactV7 vertex+fragment SHA256 8littleu32 each','48..63':'matrix16 f32bits','64..66':'cameraXYZf32bits','68..79':'sphereXYZradius3 f32bits','80..127':'actual backend CPU-model48uniform bitpatterns','128..139':'envelope object4,error6,lightSerial,mask','144..159':'envelope matrix16bits','160..162':'envelope cameraXYZbits','168..175':'envelope meshSHA256','176..187':'envelope sphereXYZradius3bits','188..192':'filteredvalid,dynamic,spotMask,candidateDraws,safeOriginalModelRoutes','193..204':'mesh accepted,count,reserved,minXYZ,maxXYZ,localAbsXYZ f32bits','208..243':'filtered lights role,position3,radius,rgb3,axis3,cosOuter f32bits (12words each)'},'rows':[{'case':i+1,'wordsHex':[f'{lib.GetLedgerWord(i,j):016x}'for j in range(256)]}for i in range(lib.GetLedgerCount())],'actualGPU':False,'driverContract':'OpaqueCPUBinary32NearestHelperL1Two only; unknownGPU domain retainsall'}
  path=out/'case-ledger.json';path.write_text(json.dumps(ledger,indent=2)+'\n');report['caseLedger']=bind(path)
  for abi,target in(('armeabi-v7a','armv7a-linux-androideabi26'),('arm64-v8a','aarch64-linux-android26'),('x86_64','x86_64-linux-android26')):
   folder=out/abi;folder.mkdir();artifact=folder/'uniform-cache-tests.so';runtime=Path(run([BIN/'clang++.exe','--target='+target,'--print-libgcc-file-name'],folder/'compiler-runtime-path.txt').stdout.decode().strip());assert runtime.is_file()and runtime.is_relative_to(BIN.parent)
   args=[BIN/'clang++.exe','--target='+target,*common,'-fPIC','-shared','-nostdlib','-Wl,--no-undefined','-Wl,-z,max-page-size=16384',cpp,runtime,'-o',artifact];report['commands'].append(list(map(str,args)));run(args,folder/'compile.log');assert not run([BIN/'llvm-nm.exe','--undefined-only',artifact],folder/'undefined.txt').stdout.strip();data=artifact.read_bytes();assert data[:4]==b'\x7fELF';report['artifacts'][abi]={**bind(artifact),'compiledOnly':True,'undefinedImports':0,'elfClass':data[4],'machine':struct.unpack_from('<H',data,18)[0]}
  assert all(sha((W/name).read_bytes())==pin for name,pin in pins.items());report['status']='passed';report['completedUTC']=datetime.now(timezone.utc).isoformat()
 except BaseException as e:report['error']=repr(e);raise
 finally:
  p=out/'report.json';p.write_text(json.dumps(report,indent=2)+'\n');print(json.dumps({'report':p.relative_to(W).as_posix(),'sha256':sha(p.read_bytes()),'status':report['status'],'deterministic':report.get('deterministic')}))
if __name__=='__main__':main()
