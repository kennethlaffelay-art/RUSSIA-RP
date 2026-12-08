"""Encode already signed 2.4.0 APKs; no signing, publication or game execution."""
from pathlib import Path
import hashlib,json,subprocess,sys
HERE=Path(__file__).resolve().parent
ROOT=HERE.parent
WS=ROOT.parents[1]
sys.path.insert(0,str(WS/'work/unified-launch-20261206/toolchain/python'))
import zstandard
BASE_SHA='bdced6181d8dcc1b052ee2ce37a22cadf20acf56fd283f31891edfa6fe5fd7f5'
BASE_BYTES=374172468
PINS={'full':('58f3e090c686e0fd5fd80a790dd8bb697be34209b4d1e9e94c898d1e6e3cfbe6',374443077),
      'compat':('5270c6dd9a578e4b5060b51117d93aedf3edd0fd7a8b72bcfe91d35baf5c666c',374225989)}
def sha(b):return hashlib.sha256(b).hexdigest()
def need(ok,message):
 if not ok:raise ValueError(message)
def main():
 base=WS/'outputs/RUSSIA-RP-2.3.0.apk';raw=base.read_bytes()
 need((len(raw),sha(raw))==(BASE_BYTES,BASE_SHA),'Pinned signed baseline differs')
 need(zstandard.__version__=='0.25.0','Pinned zstandard decoder required')
 cli=WS/'work/unified-launch-20261206/toolchain/zstd-cli/zstd-v1.5.7-win64/zstd.exe'
 need(sha(cli.read_bytes())=='8076aae03feac7c66b319579e82172eed168deed2a3f25e5e2d3c60f55e84111','Pinned compressor differs')
 dictionary=zstandard.ZstdCompressionDict(raw,dict_type=zstandard.DICT_TYPE_RAWCONTENT)
 results={}
 for profile,(digest,count) in PINS.items():
  report=json.loads((ROOT/'build/game'/('merged-'+profile+'-build-report.json')).read_text('utf8'))
  target=(WS/'outputs'/('RUSSIA-RP-2.4.0'+('-compat' if profile=='compat' else '')+'.apk')).resolve()
  data=target.read_bytes()
  need(Path(report['candidate']).resolve()==target and (len(data),sha(data))==(count,digest),'Pinned signed candidate differs')
  need(report['apkSHA256']==digest and report['apkBytes']==count and report['signatureV2Verified'] is True,'Candidate receipt differs')
  dest=HERE/'capsules'/profile/digest[:16];dest.mkdir(parents=True,exist_ok=True)
  framefile=dest/'game.zst'
  need(not framefile.is_symlink(),'Unsafe capsule path')
  if not framefile.exists():
   p=subprocess.run([str(cli),'--patch-from='+str(base),'-19','-T1','--long=29',str(target),'-o',str(framefile)],capture_output=True,creationflags=getattr(subprocess,'CREATE_NO_WINDOW',0))
   (dest/'compress.log').write_bytes(p.stdout+p.stderr)
   need(p.returncode==0,'Compression failed; see owned compress.log')
  frame=framefile.read_bytes();params=zstandard.get_frame_parameters(frame)
  need(params.content_size==count and params.window_size<=512*1024**2,'Frame allocation differs')
  restored=zstandard.ZstdDecompressor(dict_data=dictionary,max_window_size=524288).decompress(frame,max_output_size=count,allow_extra_data=False)
  need(restored==data,'Exact signed APK roundtrip differs')
  row={'profile':profile,'baseSHA256':BASE_SHA,'apkName':target.name,'apkBytes':count,'apkSHA256':digest,'frameBytes':len(frame),'frameSHA256':sha(frame),'frameFile':str(framefile.resolve()),'roundTripByteIdentical':True,'resignedDuringRecovery':False,'maxWindowBytes':params.window_size,'decoderLimitKiB':524288,'compressorArguments':['-19','-T1','--long=29']}
  (dest/'transport-report.json').write_text(json.dumps(row,indent=2)+'\n',encoding='utf8')
  results[profile]=row;print(json.dumps(row),flush=True)
 (HERE/'capsules/transport-report.json').write_text(json.dumps(results,indent=2)+'\n',encoding='utf8')
if __name__=='__main__':main()
