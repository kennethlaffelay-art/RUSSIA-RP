"""Read-only sampler/native path inventory of pinned released Game and MP."""
from pathlib import Path
import hashlib,importlib.util,json,sys,zipfile
sys.dont_write_bytecode=True
ROOT=Path(__file__).resolve().parent;WS=ROOT.parents[3];OLD=WS/'work/engine-upgrade-20261208'
spec=importlib.util.spec_from_file_location('rrp_evening_sampler_asm',OLD/'lighting/world-boundary-research/audit_boundary.py');base=importlib.util.module_from_spec(spec);spec.loader.exec_module(base)
def sha(b):return hashlib.sha256(b).hexdigest()
def main():
 apk=WS/'outputs/RUSSIA-RP-2.4.1.apk';assert sha(apk.read_bytes())=='471fbe86c84b62900803c6c08592abeecb887a3cee6c06c6222172b3764cec66'
 report={'schema':'rrp-evening-native-sampler-research-v1','baseAPK_SHA256':sha(apk.read_bytes()),'hooksInstalled':0,'productionModified':False,'nativeCodeLoadedOnHost':False,'abis':{}}
 with zipfile.ZipFile(apk)as z:
  for abi in('arm64-v8a','armeabi-v7a'):
   row={}
   for lib in('libGame.so','libmultiplayer.so'):
    data=z.read('lib/'+abi+'/'+lib);e=base.audit.ELF(data)
    terms=('Aniso','anisotrop','TexParameter','Sampler','TextureFilter','TextureAddress','RQTexture','TextureSetFilter','TextureSetRaster','TexEnv')
    symbols=[s for s in e.symbols if any(t in s['name']for t in terms)]
    names=[s['name']for s in symbols if s['section']and s['type']==2 and s['size'] and any(t in s['name']for t in('Aniso','anisotrop','TexParameter','Sampler','TextureFilter','TextureSetFilter','SetMipMode','SetWrap'))]
    _,inv=base.inventory(data,names)
    row[lib]={'sha256':sha(data),'symbols':symbols,'functions':inv['functions'],'stringPresence':{s: s.encode()in data for s in('GL_EXT_texture_filter_anisotropic','GL_ARB_texture_filter_anisotropic','GL_OES_texture_npot','GL_EXT_texture_lod_bias')}}
    print(json.dumps({'abi':abi,'library':lib,'selectedFunctionNames':names,'symbols':symbols}),flush=True)
   report['abis'][abi]=row
 (ROOT/'sampler-static-proof.json').write_text(json.dumps(report,indent=2)+'\n')
if __name__=='__main__':main()
