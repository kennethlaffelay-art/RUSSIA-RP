"""Read-only exact TextureListing bridge implementation and call inventory."""
from pathlib import Path
import hashlib,importlib.util,json,sys,zipfile
sys.dont_write_bytecode=True
ROOT=Path(__file__).resolve().parent;ENGINE=ROOT.parents[1];WS=ENGINE.parents[1]
s=importlib.util.spec_from_file_location('rrp_mip_loader_asm',ENGINE/'lighting/world-boundary-research/audit_boundary.py')
base=importlib.util.module_from_spec(s);s.loader.exec_module(base)
def sha(b):return hashlib.sha256(b).hexdigest()
def main():
    apk=WS/'outputs/RUSSIA-RP-2.4.0.apk';assert sha(apk.read_bytes())=='58f3e090c686e0fd5fd80a790dd8bb697be34209b4d1e9e94c898d1e6e3cfbe6'
    report={'schema':'rrp-packaged-mp-game-texture-loader-static-v1','APK_SHA256':sha(apk.read_bytes()),'hooksInstalled':0,'productionModified':False,'abis':{}}
    with zipfile.ZipFile(apk)as z:
        for abi in ('arm64-v8a','armeabi-v7a'):
            row={}
            for library in ('libmultiplayer.so','libGame.so'):
                data=z.read('lib/'+abi+'/'+library);e=base.audit.ELF(data)
                symbols=[s for s in e.symbols if s['section']and any(t in s['name']for t in ('TextureListing','TextureDatabase','disableMip','SymbolGTA','GetSymbol','LoadSegment','DecodeSegment'))]
                names=[s['name']for s in symbols if s['type']==2 and s['size']]
                _,inv=base.inventory(data,names)
                row[library]={'sha256':sha(data),'symbols':symbols,'functions':inv['functions']}
            report['abis'][abi]=row
            print(json.dumps({'abi':abi,'MPFunctions':list(row['libmultiplayer.so']['functions'])}))
    (ROOT/'loader-static-proof.json').write_text(json.dumps(report,indent=2)+'\n')
if __name__=='__main__':main()
