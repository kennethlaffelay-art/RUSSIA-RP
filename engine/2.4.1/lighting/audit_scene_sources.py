"""Read-only ELF/source feasibility inventory; does not install native hooks."""
from pathlib import Path
import hashlib,json,re,sys,zipfile
sys.dont_write_bytecode=True
ROOT=Path(__file__).resolve().parent;WS=ROOT.parents[2]
sys.path.insert(0,str(WS/'work/scene-upgrade-20261206/native-research'))
from audit_shadows import ELF

def sha(b):return hashlib.sha256(b).hexdigest()

def main():
 apk=WS/'work/render-upgrade-20261207/build/published-download-qzngaort/RUSSIA-RP-2.3.0.apk'
 assert sha(apk.read_bytes())=='bdced6181d8dcc1b052ee2ce37a22cadf20acf56fd283f31891edfa6fe5fd7f5'
 report={'schema':'rrp-lighting-export-feasibility-v1','baseAPK_SHA256':sha(apk.read_bytes()),'hookInstalled':False,'nativeCodeLoaded':False,'physicalGameFrameVerified':False,'abis':{}}
 with zipfile.ZipFile(apk)as z:
  for abi,expected in [('arm64-v8a','89b7cc2d546c76d974399ff2e3fc7912bd7b703532b8346bccc003f2b7135942'),('armeabi-v7a','f0837bbbc850f984a78529e61f2f626adc20aa684b0a97dc8089db0efce91e17')]:
   game=z.read('lib/'+abi+'/libGame.so');assert sha(game)==expected
   elf=ELF(game);symbols=[]
   for s in elf.symbols:
    if s['section']and any(t in s['name']for t in ('CPointLights','CTimeCycle','CClouds','HeadLight','Headlight','Headlights','SetLightsWithTimeOfDay','AddAnExtraDirectionalLight','SetDirectionalLight')):
     symbols.append({k:s[k]for k in('name','address','size')})
   mp=z.read('lib/'+abi+'/libmultiplayer.so')
   shaderStrings=[]
   for match in re.finditer(rb'[\x20-\x7e\t\r\n]{10,}',mp):
    text=match.group().decode('ascii')
    if any(t in text for t in ('LightDiffuseColor','LightDirection','LightPosition','MaterialEmissive','SkyTopColor','SkyBottomColor')):
     shaderStrings.append({'fileOffset':match.start(),'text':text[:4096]})
   report['abis'][abi]={'gameSHA256':sha(game),'multiplayerSHA256':sha(mp),'exportedSymbols':symbols,'shaderStrings':shaderStrings}
 (ROOT/'scene-feasibility.json').write_text(json.dumps(report,indent=2)+'\n')
 print(json.dumps({abi:{'symbols':len(row['exportedSymbols']),'shaderStrings':len(row['shaderStrings']),'pointLightSymbols':[s['name']for s in row['exportedSymbols']if'CPointLights'in s['name']]}for abi,row in report['abis'].items()},indent=2))

if __name__=='__main__':main()
