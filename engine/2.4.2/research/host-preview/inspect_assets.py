"""Read small selected production DFFs in place; no mesh/texture copies."""
from pathlib import Path
import hashlib,json,struct,sys
sys.dont_write_bytecode=True
ROOT=Path(__file__).resolve().parent;WS=ROOT.parents[3];OLD=WS/'work/engine-upgrade-20261208'
sys.path.insert(0,str(WS/'work/resource-import-20261207/models-audit'));import inspect_dff as dff
SOURCE=WS/'work/resource-import-20261207/models-audit/candidate-production-overlay'
def main():
 audit=json.loads((SOURCE.parent/'production-overlay-audit.json').read_text('utf8'));pins={r['name']:r for r in audit['modelProof']};rows=[];img=SOURCE/'loader/img/loader_skin.img'
 with img.open('rb')as f:
  magic,count=struct.unpack('<4sI',f.read(8));assert magic==b'VER2'and count<100000;entries=[struct.unpack('<IHH24s',f.read(32))for _ in range(count)]
  for off,n,archive,name in entries:
   name=name.split(b'\0')[0].decode('ascii')
   if name not in pins:continue
   f.seek(off*2048);header=f.read(12);size=struct.unpack_from('<I',header,4)[0];assert size+12<=(n or archive)*2048 and size<8*1024*1024;raw=header+f.read(size);h=hashlib.sha256(raw).hexdigest();assert h==pins[name]['candidateSHA256'];meta=dff.inspect(raw)
   rows.append({'name':name,'offset':off*2048,'bytes':len(raw),'sha256':h,'vertices':meta['vertices'],'triangles':meta['triangles'],'geometry':meta['geometry'],'textureRefs':meta['textureRefs'],'frames':meta['frames'],'hanim':meta['hanim']})
 report={'schema':'rrp-host-preview-production-skin-inventory-v1','IMG':str(img.relative_to(WS)),'models':sorted(rows,key=lambda r:r['triangles']),'sourceFilesCopied':False};(ROOT/'asset-inventory.json').write_text(json.dumps(report,indent=2)+'\n');print(json.dumps([{'name':r['name'],'triangles':r['triangles'],'skin':[g['skin']for g in r['geometry']],'textures':r['textureRefs']}for r in report['models'][:5]],indent=2))
if __name__=='__main__':main()
