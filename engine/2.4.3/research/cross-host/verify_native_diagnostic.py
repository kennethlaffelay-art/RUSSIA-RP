"""Diagnostic Linux-host rebuild. Original strict failure is preserved; no Game/Android execution.

Primary NDK bytes/SHA1: https://dl.google.com/android/repository/repository2-1.xml
and https://github.com/android/ndk/releases/tag/r27d (browsed2026-12-08).
Google publishes SHA1, not SHA256, in these primary tables. Additional SHA256
pin601246... is independently documented at
https://github.com/kaspersigi/android-ndk-r27d-linux-aarch64#official-reference-package
and is verified against the actual Google download before extraction in CI.
"""
from pathlib import Path,PurePosixPath
import argparse,hashlib,json,os,re,struct,subprocess,sys,tempfile
REPORT_SHA='704cdb997ec940ece2498737b41caf15ae46d0f7cad2105a09f56478a4684b1e'
NDK_SHA1='22105e410cf29afcf163760cc95522b9fb981121'
NDK_SHA256='601246087a682d1944e1e16dd85bc6e49560fe8b6d61255be2829178c8ed15d9'
NDK_BYTES=663956036
FILES=('integration/scene_dispatch.cpp','materials/material_bridge.cpp','materials/material_link.cpp',
 'materials/material_transform.cpp','lighting/multi-directional-next/multi_transform.cpp',
 'lighting/skinned-multi/skinned_multi_transform.cpp','lighting/gradient-next/gradient_transform.cpp',
 'lighting/lighting_transform.cpp','lighting/skin_transform.cpp','normal_math/normal_adapter.cpp',
 'shadows/shadow_filter.cpp','shadows/shadow_v2.cpp','sampler/sampler_core.cpp','sampler-bridge/sampler_bridge.cpp')
EXPECTED={
 'armeabi-v7a':('armv7a-linux-androideabi26',40,806140,'0cd592661468b0830176f404b3b37b00dc7fdae4d7a08f323db0977d25bd48fc'),
 'arm64-v8a':('aarch64-linux-android26',183,1151712,'164efab5dceac513c5220213ee0e67dc899eb82c4b8b3a4f5eeb9aef23f86c40')}
NEEDED={'libGLESv2.so','libEGL.so','liblog.so','libdl.so','libm.so','libc.so'}
EXPORTS={'Java_com_russiarp_scene_ShadowBridge_'+n for n in('install','disable','getStatsJSON')}
def sha(b):return hashlib.sha256(b).hexdigest()
def file_hash(p,algorithm='sha256'):
 h=hashlib.new(algorithm)
 with p.open('rb')as f:
  for b in iter(lambda:f.read(1048576),b''):h.update(b)
 return h.hexdigest()
def git_bytes(commit,path):
 p=subprocess.run(['git','show',commit+':engine/2.4.3/'+path],capture_output=True,check=True)
 assert len(p.stdout)<=2*1024**2,'Source object exceeds bound'
 return p.stdout
def run(args):
 p=subprocess.run(list(map(str,args)),capture_output=True)
 if p.returncode:raise RuntimeError('Tool failed: '+str(args[0])+'; '+(p.stdout+p.stderr).decode('utf8','replace')[-2000:])
 return(p.stdout+p.stderr).decode('utf8','replace')
def section_profile(raw):
 assert raw[:4]==b'\x7fELF'and raw[5]==1
 bits=raw[4];assert bits in(1,2)
 if bits==2:
  off=struct.unpack_from('<Q',raw,40)[0];entry,count,names_index=struct.unpack_from('<HHH',raw,58);fmt='<IIQQQQIIQQ'
  ph=struct.unpack_from('<Q',raw,32)[0];phentry,phcount=struct.unpack_from('<HH',raw,54)
 else:
  off=struct.unpack_from('<I',raw,32)[0];entry,count,names_index=struct.unpack_from('<HHH',raw,46);fmt='<IIIIIIIIII'
  ph=struct.unpack_from('<I',raw,28)[0];phentry,phcount=struct.unpack_from('<HH',raw,42)
 assert entry==struct.calcsize(fmt)and 0<count<2048 and off+entry*count<=len(raw)and names_index<count
 tables=[struct.unpack_from(fmt,raw,off+n*entry)for n in range(count)];ns=tables[names_index];assert ns[4]+ns[5]<=len(raw);names=raw[ns[4]:ns[4]+ns[5]];result=[];comment=''
 for index,row in enumerate(tables):
  assert row[0]<len(names);end=names.find(b'\0',row[0]);assert end>=row[0];name=names[row[0]:end].decode('ascii')
  assert row[1]==8 or row[4]+row[5]<=len(raw)
  payload=None if row[1]==8 else raw[row[4]:row[4]+row[5]]
  result.append({'index':index,'name':name,'type':row[1],'flags':row[2],'address':row[3],'offset':row[4],'size':row[5],'sha256':None if payload is None else sha(payload),'allocated':bool(row[2]&2)})
  if name=='.comment':comment=payload[:2048].decode('utf8','replace')
 assert phcount<=256 and ph+phentry*phcount<=len(raw)
 return {'sections':result,'comment':comment,'programHeaderSHA256':sha(raw[ph:ph+phentry*phcount])}
def section_comparison(actual,baseline):
 before={r['name']:r for r in baseline['sections']};after={r['name']:r for r in actual['sections']};assert len(before)==len(baseline['sections'])and len(after)==len(actual['sections'])
 differences=[];payload=[];allocated=[]
 fields=('index','type','flags','address','offset','size','sha256')
 for name in sorted(set(before)|set(after)):
  b=before.get(name);a=after.get(name)
  changed=[f for f in fields if b is None or a is None or b[f]!=a[f]]
  if changed:
   row={'name':name,'changedFields':changed,'baseline':b,'actual':a};differences.append(row)
   if b is None or a is None or any(f in changed for f in('type','flags','address','size','sha256')):payload.append(name)
   if (b and b['flags']&2)or(a and a['flags']&2):allocated.append(name)
 return {'differences':differences,'sectionPayloadOrAddressDifferences':payload,'allSHF_ALLOCSectionDifferences':allocated,
  'allAllocatedSectionsExact':not allocated,
  'allSectionPayloadsExceptCommentBuildIDEqual':not(set(payload)-{'.comment','.note.gnu.build-id'}),
  'allocatedDifferencesBeyondBuildID':[n for n in allocated if n!='.note.gnu.build-id'],
  'baselineComment':baseline.get('comment','')[:2048]}

def main():
 ap=argparse.ArgumentParser();ap.add_argument('--ndk',type=Path,required=True);ap.add_argument('--archive',type=Path,required=True);a=ap.parse_args()
 proof={'schema':'rrp-render243-cross-host-diagnostic-v1','status':'failed','hostPlatform':sys.platform,'sourceCommit':os.environ.get('GITHUB_SHA'),'actualGame':False,'appInstallationVerified':False,'androidNativeLoadVerified':False,'runtimeHooksInstalled':0,'ABIs':{},'limits':['Host cross-compilation and static ELF/byte comparison only. No Android process, Game, device, graphics driver or live hook is executed.','NDK primary published hash is SHA1; the additional SHA256 pin is independently sourced and checked against the actual Google archive.']}
 failed=False
 try:
  assert sys.platform=='linux';commit=os.environ['GITHUB_SHA'];assert re.fullmatch('[0-9a-f]{40}',commit)
  assert a.archive.stat().st_size==NDK_BYTES and file_hash(a.archive,'sha1')==NDK_SHA1 and file_hash(a.archive)==NDK_SHA256
  proof['NDKArchive']={'bytes':NDK_BYTES,'sha1':NDK_SHA1,'sha256':NDK_SHA256,'primaryURL':'https://dl.google.com/android/repository/android-ndk-r27d-linux.zip'}
  binary=a.ndk.resolve()/'toolchains/llvm/prebuilt/linux-x86_64/bin';compiler=binary/'clang++';strip=binary/'llvm-strip';reader=binary/'llvm-readelf'
  assert all(p.is_file()for p in(compiler,strip,reader))
  assert '27.3.13750724'in(a.ndk/'source.properties').read_text('utf8')
  raw=git_bytes(commit,'build/scene-build-report.json');assert sha(raw)==REPORT_SHA
  report=json.loads(raw);pins=report['sourceSHA256'];assert len(pins)==43 and set(FILES)<=set(pins)
  proof['sourceBuildReportSHA256']=sha(raw);proof['sourceInputCount']=43
  baseline_raw=git_bytes(commit,'research/cross-host/windows-sections.json');baseline=json.loads(baseline_raw)
  assert baseline['schema']=='rrp-native243-section-baseline-v1'and set(baseline['ABIs'])==set(EXPECTED)
  proof['windowsSectionProfileSHA256']=sha(baseline_raw)
  for abi,(_,_,count,pin)in EXPECTED.items():assert baseline['ABIs'][abi]['sha256']==pin and baseline['ABIs'][abi]['bytes']==count
  with tempfile.TemporaryDirectory(prefix='rrp-native243-',dir=os.environ.get('RUNNER_TEMP'))as temporary:
   source=Path(temporary)/'source';source.mkdir();total=0
   for name,pin in pins.items():
    rel=PurePosixPath(name);assert not rel.is_absolute()and rel.as_posix()==name and '..'not in rel.parts and '\\'not in name and ':'not in name
    body=git_bytes(commit,name);assert sha(body)==pin;total+=len(body);assert total<=8*1024**2
    target=source/name;target.parent.mkdir(parents=True,exist_ok=True)
    with target.open('xb')as f:f.write(body)
   # All43 source pins, including the legacy SHA header, pass BEFORE compiling.
   assert all(file_hash(source/n)==d for n,d in pins.items())
   assert 'integration/legacy/sha256.h'in pins
   for abi,(target,machine,count,expected)in EXPECTED.items():
    row={'expectedSHA256':expected,'expectedBytes':count,'passed':False}
    try:
     out=Path(temporary)/(abi+'-librrpshadows.so')
     args=[compiler,'--target='+target,'--sysroot='+str(binary.parent/'sysroot'),'-std=c++17','-O2','-fno-fast-math','-g0','-fPIC','-shared','-fvisibility=hidden','-fvisibility-inlines-hidden','-static-libstdc++',
      '-Wall','-Wextra','-Werror=return-type','-I'+str(source/'materials'),'-Wl,-z,max-page-size=16384','-Wl,-z,common-page-size=16384','-Wl,--exclude-libs,ALL','-Wl,--no-undefined',
      '-Wl,-z,relro,-z,now','-Wl,--build-id=sha1','-Wl,-soname,librrpshadows.so','-Wl,--version-script='+str(source/'integration/scene-exports.map'),
      *[source/n for n in FILES],'-lGLESv2','-lEGL','-llog','-ldl','-o',out]
     run(args);run([strip,'--strip-unneeded',out]);body=out.read_bytes()
     row.update(actualSHA256=sha(body),actualBytes=len(body),byteIdentical=sha(body)==expected and len(body)==count)
     sections=section_profile(body);row['ELFSectionProfile']=sections;row['sectionComparison']=section_comparison(sections,baseline['ABIs'][abi])
     assert body[:4]==b'\x7fELF'and int.from_bytes(body[18:20],'little')==machine
     symbols=run([reader,'--dyn-syms','--wide',out]);exports={line.split()[-1]for line in symbols.splitlines()if' GLOBAL 'in line and' DEFAULT 'in line and' UND 'not in line}
     dynamic=run([reader,'-d',out]);needed=set(re.findall(r'Shared library: \[([^\]]+)\]',dynamic))
     headers=run([reader,'-l','--wide',out]);align=[int(line.split()[-1],16)for line in headers.splitlines()if line.strip().startswith('LOAD ')]
     assert exports==EXPORTS and needed==NEEDED and align and all(v>=16384 for v in align)
     row.update(exports=sorted(exports),needed=sorted(needed),loadAlignment=align,staticContractPassed=True)
     assert sha(body)==report['artifacts'][abi]['sha256']and len(body)==report['artifacts'][abi]['bytes'],'Cross-host output differs from signed243 artifact; strict byte comparison remains failed'
     row.update(passed=True)
    except Exception as error:failed=True;row['error']=str(error)[:2000]
    proof['ABIs'][abi]=row
   assert all(file_hash(source/n)==d for n,d in pins.items()),'Source changed during build'
  proof['status']='passed'if not failed else'failed'
 except Exception as error:failed=True;proof['error']=str(error)[:2000]
 finally:
  print('RRP_CROSS_HOST_243_DIAGNOSTIC_BEGIN',flush=True);print(json.dumps(proof,sort_keys=True),flush=True);print('RRP_CROSS_HOST_243_DIAGNOSTIC_END',flush=True)
 return 1 if failed else 0
if __name__=='__main__':raise SystemExit(main())
