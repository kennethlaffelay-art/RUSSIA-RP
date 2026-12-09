"""Read authored frame names and geometry extents; no asset transforms applied."""
from pathlib import Path
import importlib.util,json
import numpy as np
R=Path(__file__).resolve().parent
s=importlib.util.spec_from_file_location('rrp_skin_skeleton',R/'inspect_skeleton.py');m=importlib.util.module_from_spec(s);s.loader.exec_module(m);rows=[]
for model in json.loads((R/'models-v2.json').read_bytes())['models']:
 data=(R/model['name']).read_bytes();frames,bones,h,ids=m.skeleton(data);fc=m.p.rw.child(m.p.rw.chunks(data,0,len(data))[0],0xe);ext=[x for x in fc['children']if x['id']==3];names=[]
 for bone,fi in enumerate(bones):
  ns=m.p.rw.collect(ext[fi],0x253f2fe);names.append({'bone':bone,'nodeID':h['nodes'][bone][0],'name':m.p.text(data,ns[0])if ns else''})
 with np.load(R/model['dataset'],allow_pickle=False)as n:
  points=(np.c_[n['positions'],np.ones(len(n['positions']))]@n['objectMatrix'].T)[:,:3];raw=n['inverseBindMatrices'].astype(float);raw[:,3,:]=[0,0,0,1];bind=np.linalg.inv(raw);names=[{**row,'bindPivotLocal':bind[row['bone'],:3,3].tolist()}for row in names]
 rows.append({'model':model['name'],'authoredObjectWorldExtent':(points.max(0)-points.min(0)).tolist(),'bones':names})
p=R/'authored-axis-diagnostics.json';assert not p.exists();p.write_text(json.dumps(rows,indent=2)+'\n');print(json.dumps(rows))
