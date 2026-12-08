"""One isolated ARM64 rebuild from authenticated archive inputs. Never runs archived main."""
from pathlib import Path
from datetime import datetime,timezone
import hashlib,io,json,re,struct,subprocess,zipfile
from cryptography.hazmat.primitives.ciphers.aead import AESGCM

OUT=Path(__file__).resolve().parent
R=OUT.parents[1];W=R.parents[1]
ARCHIVE=R/'backup/engine-243-candidate-20261208T175112Z.zip.enc'
PREFIX='work/engine-late-20261208/'
FILES=('integration/scene_dispatch.cpp','materials/material_bridge.cpp','materials/material_link.cpp',
 'materials/material_transform.cpp','lighting/multi-directional-next/multi_transform.cpp',
 'lighting/skinned-multi/skinned_multi_transform.cpp','lighting/gradient-next/gradient_transform.cpp',
 'lighting/lighting_transform.cpp','lighting/skin_transform.cpp','normal_math/normal_adapter.cpp',
 'shadows/shadow_filter.cpp','shadows/shadow_v2.cpp','sampler/sampler_core.cpp','sampler-bridge/sampler_bridge.cpp')

def sha(b):return hashlib.sha256(b).hexdigest()
def sha_file(p):
 h=hashlib.sha256()
 with p.open('rb') as f:
  for b in iter(lambda:f.read(1048576),b''):h.update(b)
 return h.hexdigest()
def bind(p):return {'path':p.relative_to(W).as_posix(),'sha256':sha_file(p),'bytes':p.stat().st_size}
def run(args,log):
 p=subprocess.run([str(a)for a in args],capture_output=True,creationflags=getattr(subprocess,'CREATE_NO_WINDOW',0))
 log.write_bytes(p.stdout+p.stderr)
 assert p.returncode==0,(log.name,p.returncode)
 return (p.stdout+p.stderr).decode('utf8','replace')

def main():
 target=OUT/'rebuild-proof.json';assert not target.exists()
 assert ARCHIVE.stat().st_size==3912739 and sha_file(ARCHIVE)=='fe1bcc8924612b2c93df8853971ea7bfd5df4f3e2c4baeccdf7bac41a0e537f2'
 raw=ARCHIVE.read_bytes();assert raw[:8]==b'RRPBK01\0'
 header=raw[:60];size=struct.unpack_from('<Q',header,20)[0]
 assert size==3912663 and len(raw)==size+76
 key=(Path.home()/'.codex/private/russia-rp-unified/renderer-source-aes256.key').read_bytes()
 assert len(key)==32
 plain=AESGCM(key).decrypt(header[8:20],raw[60:],header)
 assert len(plain)==size and sha(plain)==header[28:60].hex()=='454bd67d4d297776f6a1ca934ab767cb300605dcb471cfd45b5d863c1b22a0ad'
 assert key not in plain
 source=OUT/'recovered-inputs';assert not source.exists();source.mkdir()
 with zipfile.ZipFile(io.BytesIO(plain))as z:
  names=z.namelist();assert len(names)==len(set(names))==222
  manifest=json.loads(z.read('RECOVERY-MANIFEST.json'))
  expected={PREFIX+v['path']:v for v in manifest['members']}
  assert set(names)==set(expected)|{'RECOVERY-MANIFEST.json'}
  assert manifest['noSigningKeyOrMasterAESKeyIncluded'] is True
  for name,row in expected.items():
   assert not name.startswith('/') and '\\' not in name and '..' not in name.split('/')
   assert row['bytes']<=16*1024*1024
   h=hashlib.sha256();n=0
   with z.open(name)as f:
    for b in iter(lambda:f.read(1048576),b''):h.update(b);n+=len(b)
   assert n==row['bytes'] and h.hexdigest()==row['sha256'],name
  build_bytes=z.read(PREFIX+'build/scene-build-report.json')
  assert sha(build_bytes)=='704cdb997ec940ece2498737b41caf15ae46d0f7cad2105a09f56478a4684b1e'
  build=json.loads(build_bytes);pins=build['sourceSHA256'];assert len(pins)==43
  for relative,pin in pins.items():
   name=PREFIX+relative;assert expected[name]['sha256']==pin
   path=source/relative;assert path.resolve().is_relative_to(source.resolve())
   path.parent.mkdir(parents=True,exist_ok=True)
   with path.open('xb')as f:f.write(z.read(name))
   assert sha_file(path)==pin
  ndk=json.loads(z.read(PREFIX+'toolchain/ndk.json'))
 del key,plain,raw
 cpp=set(n for n in pins if n.endswith('.cpp'))-{'integration/legacy/scene_shadow_bridge.cpp'}
 assert cpp==set(FILES)
 macro_hits=[]
 for name in pins:
  if name.endswith(('.cpp','.h')):
   text=(source/name).read_text('utf8')
   for token in ('__FILE__','__BASE_FILE__','__builtin_FILE','__DATE__','__TIME__','__TIMESTAMP__'):
    if token in text:macro_hits.append({'path':name,'token':token})
 assert not macro_hits,macro_hits
 compiler=Path(ndk['tools']['clang++.exe']);bin=compiler.parent
 assert compiler.is_file()and bin.name=='bin'
 tool_root=bin.parent.resolve()
 lib=OUT/'librrpshadows-rebuilt-arm64.so'
 args=[compiler,'--target=aarch64-linux-android26','--sysroot='+str(bin.parent/'sysroot'),
  '-std=c++17','-O2','-fno-fast-math','-g0','-fPIC','-shared','-fvisibility=hidden','-fvisibility-inlines-hidden','-static-libstdc++',
  '-Wall','-Wextra','-Werror=return-type','-I'+str(source/'materials'),'-Wl,-z,max-page-size=16384','-Wl,-z,common-page-size=16384',
  '-Wl,--exclude-libs,ALL','-Wl,--no-undefined','-Wl,-z,relro,-z,now','-Wl,--build-id=sha1','-Wl,-soname,librrpshadows.so',
  '-Wl,--version-script='+str(source/'integration/scene-exports.map'),'-H',
  *[source/name for name in FILES],'-lGLESv2','-lEGL','-llog','-ldl','-o',lib]
 print('Authenticated all222 archive members; isolated43inputs; ARM64 compile starting',flush=True)
 log=run(args,OUT/'compile-and-header-trace.txt')
 run([bin/'llvm-strip.exe','--strip-unneeded',lib],OUT/'strip.txt')
 project_headers=set();ndk_headers=set();outside=[]
 for line in log.splitlines():
  match=re.match(r'^\.+ (.+)$',line)
  if not match:continue
  path=Path(match[1].removesuffix(' (framework directory)')).resolve()
  if path.is_relative_to(source.resolve()):project_headers.add(path.relative_to(source).as_posix())
  elif path.is_relative_to(tool_root):ndk_headers.add(path.relative_to(tool_root).as_posix())
  else:outside.append(str(path))
 assert project_headers and ndk_headers and not outside,('Unbundled header dependency',outside)
 assert all(name in pins for name in project_headers)
 actual=sha_file(lib);expected_sha=build['artifacts']['arm64-v8a']['sha256']
 identical=actual==expected_sha
 header_report=OUT/'header-dependencies.json'
 header_report.write_text(json.dumps({'projectHeaders':sorted(project_headers),'NDKHeaders':sorted(ndk_headers),
  'outsideExtractedInputsOrExistingNDK':outside,'diagnosticFlagOnly':'-H'},indent=2)+'\n','utf8')
 instructions=OUT/'REBUILD.txt'
 instructions.write_text('The authenticated source ZIP contains all 43 project input files for this ARM64 build.\n'
  'Use Android NDK r27d, target aarch64-linux-android26. Retain the original directory layout.\n'
  'Run rebuild_from_archive.py from this isolated directory with the existing private AES key stored locally; it never prints the key or runs the archived build_scene.py main.\n'
  'The report records the full compiler/strip arguments. -H is diagnostic-only; it proves project headers come only from the extracted input set, while Android/C++ headers come from NDK.\n'
  'For another machine, point the driver at the same NDK release, sysroot and official clang/strip tools. Change only local root paths. No original workspace source/header access is required.\n'
  'This is a native-library reproducibility check, not an APK, Android installation or live Game test.\n','utf8')
 report={'schema':'rrp-243-isolated-source-archive-native-rebuild-v1',
  'status':'passed' if identical else 'built-with-byte-difference','createdUTC':datetime.now(timezone.utc).isoformat(),
  'scope':'One actual ARM64 native-library compilation from only authenticated archived project input files, using the existing Android NDK27d; no archived main, original output or APK is modified.',
  'sourceBinding':{(source/name).relative_to(W).as_posix():pin for name,pin in pins.items()},
  'artifactBinding':{'cipherArchive':bind(ARCHIVE),'rebuiltARM64':bind(lib),'compileAndHeaderTrace':bind(OUT/'compile-and-header-trace.txt'),
   'stripLog':bind(OUT/'strip.txt'),'headerDependencies':bind(header_report),'portableInstructions':bind(instructions)},
  'archiveAuthenticationVerified':True,'allArchiveMemberHashesAndCRCsVerified':True,'archiveMemberCount':222,
  'projectInputFilesExtracted':43,'plaintextZIPWritten':False,'privateKeyWrittenOrPrinted':False,
  'archivedBuilderMainExecuted':False,'originalProjectHeadersUsed':False,'outsideProjectHeaderDependencies':outside,
  'uniqueExtractedProjectHeadersUsed':len(project_headers),'uniqueNDKHeadersUsed':len(ndk_headers),
  'pathSensitiveMacroHits':macro_hits,'exactPackagedARM64SHA256':expected_sha,'actualRebuiltSHA256':actual,
  'byteIdenticalToPackagedARM64':identical,'bytes':lib.stat().st_size,
  'compilerCommand':[str(v)for v in args],'stripCommand':[str(bin/'llvm-strip.exe'),'--strip-unneeded',str(lib)],
  'toolchain':{'compiler':str(compiler),'compilerSHA256':sha_file(compiler),'stripSHA256':sha_file(bin/'llvm-strip.exe')},
  'actualGame':False,'appInstallationVerified':False,'AVDStarted':False,
  'limits':['One ABI and the existing pinned Windows NDK27d toolchain are tested. Cross-OS/toolchain-version reproducibility is not claimed.',
   'The external official NDK is a documented prerequisite; it is not embedded in the small source archive.',
   'Compiler/linker success and byte identity do not prove Android linker execution, Game-hook activation, frames, physical-phone behavior or FPS.']}
 report['sourceBinding'][Path(__file__).resolve().relative_to(W).as_posix()]=sha_file(Path(__file__))
 assert all(sha_file(W/path)==pin for path,pin in report['sourceBinding'].items())
 target.write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n','utf8')
 print(json.dumps({'report':bind(target),'byteIdenticalToPackagedARM64':identical,'sha256':actual,
  'projectInputFiles':43,'projectHeaders':len(project_headers),'NDKHeaders':len(ndk_headers)}),flush=True)

if __name__=='__main__':main()
