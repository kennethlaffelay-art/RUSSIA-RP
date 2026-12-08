"""Encode exact already-signed 243 APKs; explicit reviewed hashes required."""
from pathlib import Path
import argparse,hashlib,json,re,subprocess,sys
R=Path(__file__).resolve().parent;ROOT=R.parent;W=ROOT.parents[1]
sys.path.insert(0,str(W/'work/unified-launch-20261206/toolchain/python'))
import zstandard
BASE_SHA='bfa73b587658a8cba06c7b3a04941eb5733e013d3c426555ac14fe9a4ff7770f'
BASE_BYTES=374783213
CERT='464b211cf1e45291464d5cc8454a0e322e615b62744c47bf2a6cf533aa362939'
def sha(b):return hashlib.sha256(b).hexdigest()
def file_sha(p):
 h=hashlib.sha256()
 with p.open('rb')as f:
  for b in iter(lambda:f.read(1048576),b''):h.update(b)
 return h.hexdigest()

def verify_stream(cli,base,frame,count,digest,log):
 command=[str(cli),'--decompress','--stdout','--patch-from='+str(base),'--long=29','--memory=512MB',str(frame)]
 h=hashlib.sha256();total=0
 with log.open('wb')as errors:
  process=subprocess.Popen(command,stdout=subprocess.PIPE,stderr=errors,creationflags=getattr(subprocess,'CREATE_NO_WINDOW',0))
  try:
   while True:
    b=process.stdout.read(1048576)
    if not b:break
    total+=len(b);need(total<=count,'Decoded stream exceeded reviewed byte bound');h.update(b)
   need(process.wait()==0,'Pinned CLI streaming decode failed; inspect decompress.log')
  finally:
   process.stdout.close()
   if process.poll()is None:process.kill();process.wait()
 need(total==count and h.hexdigest()==digest,'Exact signed243 streaming byte roundtrip differs')

def need(ok,message):
 if not ok:raise ValueError(message)
def main():
 ap=argparse.ArgumentParser(description=__doc__)
 ap.add_argument('--full-report',type=Path,default=ROOT/'build/game/243-full-build-report.json')
 ap.add_argument('--compat-report',type=Path,default=ROOT/'build/game/243-compat-build-report.json')
 ap.add_argument('--full-sha256',required=True);ap.add_argument('--compat-sha256',required=True);args=ap.parse_args()
 expected={'full':args.full_sha256,'compat':args.compat_sha256}
 need(all(re.fullmatch('[0-9a-f]{64}',s)for s in expected.values()),'Reviewed APK hashes are not frozen')
 reports={'full':json.loads(args.full_report.read_text('utf8')),'compat':json.loads(args.compat_report.read_text('utf8'))}
 base=W/'outputs/RUSSIA-RP-2.4.2.apk';need(not base.is_symlink()and(base.stat().st_size,file_sha(base))==(BASE_BYTES,BASE_SHA),'Pinned signed2.4 baseline differs')
 need(zstandard.__version__=='0.25.0','Pinned decoder required')
 cli=W/'work/unified-launch-20261206/toolchain/zstd-cli/zstd-v1.5.7-win64/zstd.exe'
 need(file_sha(cli)=='8076aae03feac7c66b319579e82172eed168deed2a3f25e5e2d3c60f55e84111','Pinned compressor differs')
 results={}
 for profile,report in reports.items():
  target=(W/'outputs'/('RUSSIA-RP-2.4.3'+('-compat'if profile=='compat'else'')+'.apk')).resolve();target_bytes=target.stat().st_size;target_sha=file_sha(target)
  need(not target.is_symlink()and Path(report['candidate']).resolve()==target and target_bytes==report['apkBytes']and target_sha==report['apkSHA256']==expected[profile],'Frozen signed243 candidate differs')
  need(report['versionCode']==97 and report['baseAPK_SHA256']==BASE_SHA and report['certificateSHA256']==CERT and report['signatureV2Verified']is True and report['zipAlignment16KiBVerified']is True,'Reviewed signed243 receipt differs')
  need(0<target_bytes<=512*1024**2,'APK size bound')
  dest=R/'capsules'/profile/expected[profile][:16];dest.mkdir(parents=True,exist_ok=True);framefile=dest/'game.zst';need(not framefile.is_symlink(),'Unsafe capsule path')
  if not framefile.exists():
   p=subprocess.run([str(cli),'--patch-from='+str(base),'-19','-T1','--long=29',str(target),'-o',str(framefile)],capture_output=True,creationflags=getattr(subprocess,'CREATE_NO_WINDOW',0))
   (dest/'compress.log').write_bytes(p.stdout+p.stderr);need(p.returncode==0,'Compression failed')
  frame_bytes=framefile.stat().st_size;need(0<frame_bytes<=32*1024**2,'Frame allocation bound')
  with framefile.open('rb')as f:params=zstandard.get_frame_parameters(f.read(18))
  frame_sha=file_sha(framefile)
  need(frame_bytes<=32*1024**2 and params.content_size==target_bytes and params.window_size<=512*1024**2,'Frame allocation bound')
  verify_stream(cli,base,framefile,target_bytes,target_sha,dest/'decompress.log')
  row={'profile':profile,'baseSHA256':BASE_SHA,'apkName':target.name,'apkBytes':target_bytes,'apkSHA256':expected[profile],'frameBytes':frame_bytes,'frameSHA256':frame_sha,'frameFile':str(framefile.resolve()),'roundTripByteIdentical':True,'resignedDuringRecovery':False,'maxWindowBytes':params.window_size,'decoderLimitKiB':524288,'pythonReadChunkBytes':1048576,'decodedAPKMaterialized':False,'decodeArguments':['--decompress','--stdout','--long=29','--memory=512MB'],'compressorArguments':['-19','-T1','--long=29']}
  (dest/'transport-report.json').write_text(json.dumps(row,indent=2)+'\n',encoding='utf8');results[profile]=row;print(json.dumps(row),flush=True)
 (R/'capsules/transport-report.json').write_text(json.dumps(results,indent=2)+'\n',encoding='utf8')
if __name__=='__main__':main()
