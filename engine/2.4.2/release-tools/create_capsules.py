"""Encode exact already-signed 242 APKs; explicit reviewed hashes required."""
from pathlib import Path
import argparse,hashlib,json,re,subprocess,sys
R=Path(__file__).resolve().parent;ROOT=R.parent;W=ROOT.parents[1]
sys.path.insert(0,str(W/'work/unified-launch-20261206/toolchain/python'))
import zstandard
BASE_SHA='471fbe86c84b62900803c6c08592abeecb887a3cee6c06c6222172b3764cec66'
BASE_BYTES=374549657
CERT='464b211cf1e45291464d5cc8454a0e322e615b62744c47bf2a6cf533aa362939'
def sha(b):return hashlib.sha256(b).hexdigest()
def need(ok,message):
 if not ok:raise ValueError(message)
def main():
 ap=argparse.ArgumentParser(description=__doc__)
 ap.add_argument('--full-report',type=Path,default=ROOT/'build/game/242-full-build-report.json')
 ap.add_argument('--compat-report',type=Path,default=ROOT/'build/game/242-compat-build-report.json')
 ap.add_argument('--full-sha256',required=True);ap.add_argument('--compat-sha256',required=True);args=ap.parse_args()
 expected={'full':args.full_sha256,'compat':args.compat_sha256}
 need(all(re.fullmatch('[0-9a-f]{64}',s)for s in expected.values()),'Reviewed APK hashes are not frozen')
 reports={'full':json.loads(args.full_report.read_text('utf8')),'compat':json.loads(args.compat_report.read_text('utf8'))}
 base=W/'outputs/RUSSIA-RP-2.4.1.apk';raw=base.read_bytes();need((len(raw),sha(raw))==(BASE_BYTES,BASE_SHA),'Pinned signed2.4 baseline differs')
 need(zstandard.__version__=='0.25.0','Pinned decoder required')
 cli=W/'work/unified-launch-20261206/toolchain/zstd-cli/zstd-v1.5.7-win64/zstd.exe'
 need(sha(cli.read_bytes())=='8076aae03feac7c66b319579e82172eed168deed2a3f25e5e2d3c60f55e84111','Pinned compressor differs')
 dictionary=zstandard.ZstdCompressionDict(raw,dict_type=zstandard.DICT_TYPE_RAWCONTENT);results={}
 for profile,report in reports.items():
  target=(W/'outputs'/('RUSSIA-RP-2.4.2'+('-compat'if profile=='compat'else'')+'.apk')).resolve();data=target.read_bytes()
  need(not target.is_symlink()and Path(report['candidate']).resolve()==target and len(data)==report['apkBytes']and sha(data)==report['apkSHA256']==expected[profile],'Frozen signed242 candidate differs')
  need(report['versionCode']==96 and report['baseAPK_SHA256']==BASE_SHA and report['certificateSHA256']==CERT and report['signatureV2Verified']is True and report['zipAlignment16KiBVerified']is True,'Reviewed signed242 receipt differs')
  need(0<len(data)<=512*1024**2,'APK size bound')
  dest=R/'capsules'/profile/expected[profile][:16];dest.mkdir(parents=True,exist_ok=True);framefile=dest/'game.zst';need(not framefile.is_symlink(),'Unsafe capsule path')
  if not framefile.exists():
   p=subprocess.run([str(cli),'--patch-from='+str(base),'-19','-T1','--long=29',str(target),'-o',str(framefile)],capture_output=True,creationflags=getattr(subprocess,'CREATE_NO_WINDOW',0))
   (dest/'compress.log').write_bytes(p.stdout+p.stderr);need(p.returncode==0,'Compression failed')
  frame=framefile.read_bytes();params=zstandard.get_frame_parameters(frame)
  need(len(frame)<=32*1024**2 and params.content_size==len(data)and params.window_size<=512*1024**2,'Frame allocation bound')
  restored=zstandard.ZstdDecompressor(dict_data=dictionary,max_window_size=524288).decompress(frame,max_output_size=len(data),allow_extra_data=False)
  need(restored==data,'Exact signed242 byte roundtrip differs')
  row={'profile':profile,'baseSHA256':BASE_SHA,'apkName':target.name,'apkBytes':len(data),'apkSHA256':expected[profile],'frameBytes':len(frame),'frameSHA256':sha(frame),'frameFile':str(framefile.resolve()),'roundTripByteIdentical':True,'resignedDuringRecovery':False,'maxWindowBytes':params.window_size,'decoderLimitKiB':524288,'compressorArguments':['-19','-T1','--long=29']}
  (dest/'transport-report.json').write_text(json.dumps(row,indent=2)+'\n',encoding='utf8');results[profile]=row;print(json.dumps(row),flush=True)
 (R/'capsules/transport-report.json').write_text(json.dumps(results,indent=2)+'\n',encoding='utf8')
if __name__=='__main__':main()
