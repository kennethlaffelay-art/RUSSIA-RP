"""Read-only disassembly of native texture-capability/upload boundaries."""
from pathlib import Path
from datetime import datetime,timezone
import hashlib,importlib.util,json,sys,zipfile
sys.dont_write_bytecode=True
OUT=Path(__file__).resolve().parent;ROOT=OUT.parents[1];WS=ROOT.parents[1]
SOURCE=WS/'work/engine-upgrade-20261208/lighting/world-boundary-research/audit_boundary.py'
s=importlib.util.spec_from_file_location('rrp_morning_dispatch',SOURCE);base=importlib.util.module_from_spec(s);s.loader.exec_module(base)
NAMES=['_ZN10ES2Texture9UploadMipEjPKv','_ZN9RQTexture6CreateE15RQTextureFormatjjb','_Z17CanVideoCardDoDXTv','_Z30wrapped_glCompressedTexImage2DjijiiiPKv','_Z30wrapped_glCompressedTexImage2DRP9RQTextureijiiiPKvb','_Z19ConvertDXTToRaw8888PKv15RQTextureFormatjj','_Z17ConvertDXTToRaw16PKv15RQTextureFormatjj','_Z27dxtSwizzler_GetNativeFormatv']
def sha(b):return hashlib.sha256(b).hexdigest()
def main():
 target=OUT/'native-dispatch.json';assert not target.exists()
 report={'schema':'rrp-morning-texture-dispatch-static-v1','createdUTC':datetime.now(timezone.utc).isoformat(),'nativeCodeExecuted':False,'ABIs':{},'inspectorSHA256':sha(Path(__file__).read_bytes()),'inventoryHelperSHA256':sha(SOURCE.read_bytes())}
 with zipfile.ZipFile(WS/'outputs/RUSSIA-RP-2.4.3.apk')as z:
  for abi in('arm64-v8a','armeabi-v7a'):
   data=z.read('lib/'+abi+'/libGame.so');_,row=base.inventory(data,NAMES);report['ABIs'][abi]=row
 target.write_text(json.dumps(report,indent=2)+'\n',encoding='utf8')
 print(json.dumps({a:{n:{'size':r['size'],'calls':[c.get('symbol',c.get('indirectRegister'))for c in r['calls']]}for n,r in b['functions'].items()}for a,b in report['ABIs'].items()}))
if __name__=='__main__':main()
