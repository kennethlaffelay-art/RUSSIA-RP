"""Map authored HAnim IDs to frame hierarchy and inspect affine bind consistency."""
from pathlib import Path
import importlib.util,json,struct
import numpy as np
R=Path(__file__).resolve().parent
s=importlib.util.spec_from_file_location('rrp_skin_reader',R/'parse_skin.py');p=importlib.util.module_from_spec(s);s.loader.exec_module(p)
def skeleton(data):
 root=p.rw.chunks(data,0,len(data))[0];fc=p.rw.child(root,0xe);fs=p.rw.child(fc,1);nf=struct.unpack_from('<I',data,fs['start'])[0];ext=[x for x in fc['children']if x['id']==3];assert len(ext)==nf
 frames=[];ids={};hier=[]
 for i in range(nf):
  v=struct.unpack_from('<12fii',data,fs['start']+4+i*56);local=np.eye(4);local[:3,0]=v[:3];local[:3,1]=v[3:6];local[:3,2]=v[6:9];local[:3,3]=v[9:12];parent=v[12];assert -1<=parent<i
  world=local if parent<0 else frames[parent]['world']@local;frames.append({'local':local,'world':world,'parent':parent})
  h=p.rw.collect(ext[i],0x11e);assert len(h)<=1
  if h:
   off=h[0]['start'];ver,bid,n=struct.unpack_from('<3i',data,off);assert ver==0x100;assert bid not in ids;ids[bid]=i
   if n:
    flags,key=struct.unpack_from('<2I',data,off+12);assert off+20+n*12==h[0]['end'];nodes=[struct.unpack_from('<3i',data,off+20+j*12)for j in range(n)];hier.append({'frame':i,'flags':flags,'nodes':nodes})
 assert len(hier)==1;h=hier[0];assert all(node[1]==i for i,node in enumerate(h['nodes']));assert all(node[0]in ids for node in h['nodes'])
 return frames,[ids[node[0]]for node in h['nodes']],h,ids
def main():
 rows=[]
 for model in json.loads((R/'models.json').read_bytes())['models']:
  data=(R/model['name']).read_bytes();frames,bones,h,ids=skeleton(data)
  with np.load(R/model['dataset'],allow_pickle=False)as n:raw=n['inverseBindMatrices'];obj=n['objectMatrix']
  affine=raw.copy();affine[:,3,:]=np.array([0,0,0,1],'<f4');assert np.array_equal(affine[:,:3,:],raw[:,:3,:])
  deviations=[]
  for inv,fi in zip(affine,bones):deviations.append(float(np.max(np.abs(np.linalg.inv(obj)@frames[fi]['world']@inv-np.eye(4)))))
  rows.append({'model':model['name'],'frameCount':len(frames),'hierarchyFrame':h['frame'],'boneFrames':bones,'nodeIDs':[node[0]for node in h['nodes']],'bindPaletteMaxIdentityError':max(deviations),'rawPaddingRows':[row.tolist()for row in raw[:2,3,:]],'canonicalBottomRowDerivedSeparately':True})
 out=R/'skeleton-bind-diagnostics.json';assert not out.exists();out.write_text(json.dumps(rows,indent=2)+'\n');print(json.dumps(rows))
if __name__=='__main__':main()
