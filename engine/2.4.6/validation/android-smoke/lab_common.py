"""Bounded local LAB helpers. No production key, APK or application operations."""
from pathlib import Path,PurePosixPath
import hashlib,json,os,re,subprocess
OUT=Path(__file__).resolve().parent;ROOT=OUT.parents[1];WS=ROOT.parents[1]
TC_PATH=WS/'work/unified-launch-20261206/toolchain/toolchain.json'
TC=json.loads(TC_PATH.read_text('utf8'))
PREFIX='com.russiarp.graphics246qa.q01a2324a.'
ABIS={'armeabi-v7a':('arm32',40,1),'arm64-v8a':('arm64',183,2),'x86_64':('x64',62,2)}
ADB=WS/'work/unified-launch-20261206/toolchain/sdk/platform-tools/adb.exe'
PORT=5062;SERIAL='emulator-5610'
def sha(path):
 h=hashlib.sha256()
 with Path(path).open('rb')as f:
  for b in iter(lambda:f.read(1024*1024),b''):h.update(b)
 return h.hexdigest()
def relative(path):return Path(path).resolve().relative_to(ROOT.resolve()).as_posix()
def source_file(name):
 p=PurePosixPath(name)
 if p.is_absolute()or any(x in('..','.')for x in p.parts)or '\\'in name or ':'in name or '\0'in name:raise ValueError('Unsafe relative source path')
 target=ROOT.joinpath(*p.parts);assert target.is_file()and not target.is_symlink();assert target.resolve().is_relative_to(ROOT.resolve());return target
import importlib.util
QA_HELPER=WS/'work/engine-night-20261210/android-lab/lab_common.py'
assert sha(QA_HELPER)=='26194e13c5a329685267261d89caab3bfdf7674dca301fbe45a91906f51e9a5f'
_spec=importlib.util.spec_from_file_location('rrp246_private_QA',QA_HELPER)
_qa=importlib.util.module_from_spec(_spec);_spec.loader.exec_module(_qa)
def run(args,log=None,timeout=90,check=True):return _qa.run(args,log=log,timeout=timeout,check=check)

def adb(*args,timeout=60,check=True,log=None):return run([ADB,'-P',PORT,'-s',SERIAL,*args],log,timeout,check)
def certificate(apk,log=None):
 p=run([TC['java'],'-Xmx192m','-jar',TC['apksigner_jar'],'verify','--verbose','--print-certs',apk],log)
 text=(p.stdout+p.stderr).decode('utf8','replace');matches=re.findall(r'Signer #1 certificate SHA-256 digest: ([0-9a-f]{64})',text)
 assert len(matches)==1 and 'Verified using v2 scheme (APK Signature Scheme v2): true'in text;return matches[0]
def read_native_report(path,expected=None):
 path=Path(path).resolve();assert path.is_relative_to(ROOT.resolve())and path.is_file()and path.stat().st_size<1024*1024
 before=sha(path)
 if expected is not None:assert before==expected,'Unexpected native build receipt'
 report=json.loads(path.read_text('utf8'));assert set(report['artifacts'])==set(ABIS)
 for name,digest in report['sourceSHA256'].items():assert sha(source_file(name))==digest,('source pin',name)
 for abi,row in report['artifacts'].items():
  p=source_file(row['file']);assert p.stat().st_size==row['bytes']and p.stat().st_size<2*1024*1024 and sha(p)==row['sha256']
  assert set(row['jniExports'])=={'Java_com_russiarp_scene_ShadowBridge_'+n for n in('disable','install','getStatsJSON')}
  assert all(int(x,16)>=16384 for x in row['loadAlignment'])
  assert set(row['needed'])<={'libGLESv2.so','libEGL.so','liblog.so','libdl.so','libm.so','libc.so'}
 return path,report,before
def native_still_pinned(path,report,digest):
 assert sha(path)==digest,'Native build receipt changed during LAB work'
 for name,value in report['sourceSHA256'].items():assert sha(source_file(name))==value,('source changed',name)
 for row in report['artifacts'].values():assert sha(source_file(row['file']))==row['sha256'],'Native binary changed during LAB work'
