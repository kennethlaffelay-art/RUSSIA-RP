"""Independent Windows-host rebuild using the same official r27d as local.
Official Windows archive metadata: https://github.com/android/ndk/releases/tag/r27d
and https://dl.google.com/android/repository/repository2-1.xml .
Bytes/SHA1 are primary Android metadata. SHA256 is the actual already-verified
local r27d Windows archive hash in the project's immutable toolchain/ndk.json.
No APK, Game, Android process, signing key or graphics driver is executed.
"""
from pathlib import Path,PurePosixPath
import argparse,hashlib,json,os,re,struct,subprocess,sys,tempfile
REPORT_SHA='314740203267724b963c6175b49b685d4fed4a2ca1e7e2cc4311389f50d3a217'
NDK_SHA1='56607cbccd3642d4a1991f6bb3114a00f884f426'
NDK_SHA256='82094f53e66a76b6a9ec4fc35a5076091a92de3b91d13c5d4a7cfdb226304c59'
NDK_BYTES=781506724
FILES=('integration/scene_dispatch.cpp','materials/material_bridge.cpp','materials/material_link.cpp','materials/material_transform.cpp',
 'lighting/multi-directional-next/multi_transform.cpp','lighting/skinned-multi/skinned_multi_transform.cpp',
 'lighting/gradient-next/gradient_transform.cpp','lighting/matte-next/matte_transform.cpp','lighting/prelit-next/prelit_transform.cpp',
 'lighting/car-next/car_transform.cpp','lighting/secondary-next/secondary_specular.cpp',
 'lighting/lighting_transform.cpp','lighting/skin_transform.cpp','normal_math/normal_adapter.cpp','shadows/shadow_filter.cpp','shadows/shadow_v2.cpp',
 'sampler/sampler_core.cpp','sampler-bridge/sampler_bridge.cpp')
EXPECTED={
 'armeabi-v7a':('armv7a-linux-androideabi26',40,986844,'57e9fd504f76504b48ca7a645ecd82d77ce067f30672006e56f030a7733e49dc'),
 'arm64-v8a':('aarch64-linux-android26',183,1341840,'753fc211162f711586b3438045c45cc7d04f2fcbb2fc8cc2828546f016d21f64'),
 'x86_64':('x86_64-linux-android26',62,1270680,'65f2622f395a8431ff016d3752b11bc0f863f7d35cba3ec61add9a19a53a98be')}
NEEDED={'libGLESv2.so','libEGL.so','liblog.so','libdl.so','libm.so','libc.so'}
EXPORTS={'Java_com_russiarp_scene_ShadowBridge_'+n for n in('install','disable','getStatsJSON')}
def sha(b):return hashlib.sha256(b).hexdigest()
def file_hash(p,algorithm='sha256'):
 h=hashlib.new(algorithm)
 with p.open('rb')as f:
  for b in iter(lambda:f.read(1048576),b''):h.update(b)
 return h.hexdigest()
def git_bytes(commit,path):
 rel=PurePosixPath(path)
 assert 0<len(path)<=512 and not rel.is_absolute()and rel.as_posix()==path and '\\'not in path and ':'not in path
 assert all(re.fullmatch('[A-Za-z0-9_.-]+',part)and part not in('.','..')for part in rel.parts)
 count=int(subprocess.check_output(['git','cat-file','-s',commit+':engine/2.4.4/'+path]))
 assert 0<count<=2*1024**2,'Source object exceeds bound before reading'
 p=subprocess.run(['git','show',commit+':engine/2.4.4/'+path],capture_output=True,check=True)
 assert len(p.stdout)==count,'Git object length changed'
 return p.stdout
def run(args):
 p=subprocess.run(list(map(str,args)),capture_output=True)
 if p.returncode:raise RuntimeError('Tool failed: '+str(args[0])+'; '+(p.stdout+p.stderr).decode('utf8','replace')[-2000:])
 return(p.stdout+p.stderr).decode('utf8','replace')
def main():
 ap=argparse.ArgumentParser();ap.add_argument('--ndk',type=Path,required=True);ap.add_argument('--archive',type=Path,required=True);ap.add_argument('--out',type=Path,required=True);a=ap.parse_args()
 proof={'schema':'rrp-render244-cross-host-native-windows-proof-v1','status':'failed','hostPlatform':sys.platform,'sourceCommit':os.environ.get('GITHUB_SHA'),'actualGame':False,'appInstallationVerified':False,'androidNativeLoadVerified':False,'runtimeHooksInstalled':0,'ABIs':{},'limits':['Host cross-compilation and static ELF/byte comparison only. No Android process, Game, device, graphics driver or live hook is executed.','NDK primary bytes/SHA1 and the project-verified exact Windows archive SHA256 are all checked before compilation.']}
 proof.update(productionARMABIs=['armeabi-v7a','arm64-v8a'],x86_64LabOnly=True,sourcePrefix='engine/2.4.4',qualifiedAsPhysicalGame=False)
 failed=False
 try:
  assert sys.platform=='win32';commit=os.environ['GITHUB_SHA'];assert re.fullmatch('[0-9a-f]{40}',commit)
  assert a.out.resolve().is_relative_to(Path(os.environ['RUNNER_TEMP']).resolve())and not a.out.exists()and not a.out.is_symlink(),'Output must be new runner-owned JSON'
  assert a.archive.stat().st_size==NDK_BYTES and file_hash(a.archive,'sha1')==NDK_SHA1 and file_hash(a.archive)==NDK_SHA256
  proof['NDKArchive']={'bytes':NDK_BYTES,'sha1':NDK_SHA1,'sha256':NDK_SHA256,'primaryURL':'https://dl.google.com/android/repository/android-ndk-r27d-windows.zip'}
  binary=a.ndk.resolve()/'toolchains/llvm/prebuilt/windows-x86_64/bin';compiler=binary/'clang++.exe';strip=binary/'llvm-strip.exe';reader=binary/'llvm-readelf.exe'
  assert all(p.is_file()for p in(compiler,strip,reader))
  assert '27.3.13750724'in(a.ndk/'source.properties').read_text('utf8')
  proof['compilerVersion']=run([compiler,'--version'])[:2000]
  raw=git_bytes(commit,'build/scene-build-report.json');assert sha(raw)==REPORT_SHA
  report=json.loads(raw);pins=report['sourceSHA256'];assert report['schema']=='rrp-morning-scene-build-v1'and len(pins)==56 and set(FILES)<=set(pins)
  assert set(report['artifacts'])==set(EXPECTED)and report['productionARMABIs']==['armeabi-v7a','arm64-v8a']and report['x86_64LabOnly']is True
  for abi,(_,machine,count,digest)in EXPECTED.items():
   artifact=report['artifacts'][abi];assert artifact['sha256']==digest and artifact['bytes']==count and artifact['elfMachine']==machine
  proof['sourceBuildReportSHA256']=sha(raw);proof['sourceInputCount']=56
  runner_temp=Path(os.environ['RUNNER_TEMP']).resolve();assert runner_temp.is_dir()and not runner_temp.is_symlink()
  with tempfile.TemporaryDirectory(prefix='rrp-native244-',dir=runner_temp)as temporary:
   # This exact newly-created directory is checked before any automatic cleanup.
   temporary_path=Path(temporary);assert not temporary_path.is_symlink()and temporary_path.resolve().parent==runner_temp and temporary_path.name.startswith('rrp-native244-')
   source=Path(temporary)/'source';source.mkdir();total=0
   for name,pin in pins.items():
    rel=PurePosixPath(name);assert not rel.is_absolute()and rel.as_posix()==name and '..'not in rel.parts and '\\'not in name and ':'not in name
    body=git_bytes(commit,name);assert sha(body)==pin;total+=len(body);assert total<=8*1024**2
    target=source/name;target.parent.mkdir(parents=True,exist_ok=True)
    with target.open('xb')as f:f.write(body)
   # All56 source pins, including the legacy SHA header, pass BEFORE compiling.
   assert all(file_hash(source/n)==d for n,d in pins.items())
   assert 'integration/legacy/sha256.h'in pins
   proof.update(allSourcePinsVerifiedBeforeCompile=True,sourceSHA256=pins)
   for abi,(target,machine,count,expected)in EXPECTED.items():
    row={'expectedSHA256':expected,'expectedBytes':count,'passed':False}
    try:
     out=Path(temporary)/(abi+'-librrpshadows.so')
     args=[compiler,'--target='+target,'--sysroot='+str(binary.parent/'sysroot'),'-std=c++17','-O2','-fno-fast-math','-g0','-fPIC','-shared','-fvisibility=hidden','-fvisibility-inlines-hidden','-static-libstdc++',
      '-Wall','-Wextra','-Werror=return-type','-I'+str(source/'materials'),'-Wl,-z,max-page-size=16384','-Wl,-z,common-page-size=16384','-Wl,--exclude-libs,ALL','-Wl,--no-undefined',
      '-Wl,-z,relro,-z,now','-Wl,--build-id=sha1','-Wl,-soname,librrpshadows.so','-Wl,--version-script='+str(source/'integration/scene-exports.map'),
      *[source/n for n in FILES],'-lGLESv2','-lEGL','-llog','-ldl','-o',out]
     row['compileArguments']=[str(v)for v in args]
     run(args);run([strip,'--strip-unneeded',out]);assert 0<out.stat().st_size<=16*1024**2;body=out.read_bytes()
     row.update(actualSHA256=sha(body),actualBytes=len(body),byteIdentical=sha(body)==expected and len(body)==count)
     assert body[:4]==b'\x7fELF'and int.from_bytes(body[18:20],'little')==machine
     symbols=run([reader,'--dyn-syms','--wide',out]);exports={line.split()[-1]for line in symbols.splitlines()if' GLOBAL 'in line and' DEFAULT 'in line and' UND 'not in line}
     dynamic=run([reader,'-d',out]);needed=set(re.findall(r'Shared library: \[([^\]]+)\]',dynamic))
     headers=run([reader,'-l','--wide',out]);align=[int(line.split()[-1],16)for line in headers.splitlines()if line.strip().startswith('LOAD ')]
     assert exports==EXPORTS and needed==NEEDED and align and all(v>=16384 for v in align)
     bits=body[4];phoff=struct.unpack_from('<Q'if bits==2 else'<I',body,32 if bits==2 else 28)[0];phsize,phnum=struct.unpack_from('<HH',body,54 if bits==2 else 42);loads=[]
     assert bits==(1 if abi=='armeabi-v7a'else 2)and 0<phnum<=128 and phoff+phsize*phnum<=len(body)
     for index in range(phnum):
      fields=struct.unpack_from('<IIQQQQQQ'if bits==2 else'<IIIIIIII',body,phoff+index*phsize)
      if fields[0]==1:
       offset,address=(fields[2],fields[3])if bits==2 else(fields[1],fields[2]);assert fields[7]>=16384 and(address-offset)%16384==0
       loads.append({'offset':offset,'virtualAddress':address,'alignment':fields[7]})
     assert loads and len(loads)==len(align)
     row.update(exports=sorted(exports),needed=sorted(needed),loadAlignment=align,loadSegments=loads,staticContractPassed=True,labOnly=abi=='x86_64')
     assert sha(body)==report['artifacts'][abi]['sha256']and len(body)==report['artifacts'][abi]['bytes'],'Windows-host output differs from local244 artifact; exact comparison remains failed'
     row.update(passed=True)
    except Exception as error:failed=True;row['error']=str(error)[:2000]
    proof['ABIs'][abi]=row
   assert all(file_hash(source/n)==d for n,d in pins.items()),'Source changed during build'
   proof['allSourcePinsUnchangedAfterCompile']=True
  proof['status']='passed'if not failed else'failed'
 except Exception as error:failed=True;proof['error']=str(error)[:2000]
 finally:
  print('RRP_CROSS_HOST_244_WINDOWS_BEGIN',flush=True);print(json.dumps(proof,sort_keys=True),flush=True);print('RRP_CROSS_HOST_244_WINDOWS_END',flush=True)
  if a.out.resolve().is_relative_to(Path(os.environ.get('RUNNER_TEMP',tempfile.gettempdir())).resolve())and not a.out.exists()and not a.out.is_symlink():
   a.out.parent.mkdir(parents=True,exist_ok=True)
   with a.out.open('x',encoding='utf8',newline='\n')as f:f.write(json.dumps(proof,indent=2,sort_keys=True)+'\n')
 return 1 if failed else 0
if __name__=='__main__':raise SystemExit(main())
