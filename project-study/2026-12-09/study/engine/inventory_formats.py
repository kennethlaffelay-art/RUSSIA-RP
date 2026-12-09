"""Read exact APK native ELF symbols to locate texture-format boundaries."""
from pathlib import Path
from datetime import datetime,timezone
import hashlib,importlib.util,json,re,sys,zipfile
sys.dont_write_bytecode=True
OUT=Path(__file__).resolve().parent;ROOT=OUT.parents[1];WS=ROOT.parents[1]
SOURCE=WS/'work/scene-upgrade-20261206/native-research/audit_shadows.py'
s=importlib.util.spec_from_file_location('rrp_morning_elf',SOURCE);base=importlib.util.module_from_spec(s);s.loader.exec_module(base)
def sha(b):return hashlib.sha256(b).hexdigest()
def main():
 out=OUT/'format-inventory.json';assert not out.exists()
 pattern=re.compile(r'compressed|decompress|dxt|s3tc|pvrtc|texture.*(?:upload|raster|read)|rq.*(?:teximage|texture)|glteximage|etc[12]texture',re.I)
 report={'schema':'rrp-morning-texture-format-symbols-v1','createdUTC':datetime.now(timezone.utc).isoformat(),'APK':'outputs/RUSSIA-RP-2.4.3.apk','APKExpectedSHA256':'b5c6f4ab04ee4e341cadcdb9c397a53315a3acdc10baf9f705470b56af1086ae','APKBodyRehashed':False,'nativeCodeExecuted':False,'moduleBodiesSaved':False,'libraries':{},'ELFParserSHA256':sha(SOURCE.read_bytes())}
 with zipfile.ZipFile(WS/report['APK'])as z:
  for abi in('arm64-v8a','armeabi-v7a'):
   for name in('libGame.so','libmultiplayer.so','libImmEmulatorJ.so','librrprender.so'):
    path='lib/'+abi+'/'+name
    if path not in z.namelist():continue
    assert z.getinfo(path).file_size<32*1024**2
    raw=z.read(path);row={'bytes':len(raw),'sha256':sha(raw)}
    try:
     e=base.ELF(raw);matches=[r for r in e.symbols if r['section']and pattern.search(r['name'])]
     row.update(ELFClass=e.bits,matches=matches,matchCount=len(matches))
    except Exception as error:row['parserErrorType']=type(error).__name__
    report['libraries'][path]=row
 report['scriptSHA256']=sha(Path(__file__).read_bytes())
 out.write_text(json.dumps(report,indent=2)+'\n',encoding='utf8')
 print(json.dumps({k:{'bytes':v['bytes'],'matches':v.get('matchCount'),'error':v.get('parserErrorType')}for k,v in report['libraries'].items()}))
if __name__=='__main__':main()
