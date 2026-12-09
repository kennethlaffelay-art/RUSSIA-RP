"""Derive explicitly upright controlled camera space from named authored bones."""
from pathlib import Path
import hashlib,json
R=Path(__file__).resolve().parent
old=R/'render_skins_v2.py';s=old.read_bytes().decode('utf8')
helper="""def display_alignment(arrays,model):
 rows=json.loads((R/'authored-axis-diagnostics.json').read_bytes());row=next(x for x in rows if x['model']==model['name']);lookup={x['name'].strip().lower():x['bone']for x in row['bones']}
 raw=arrays['inverseBindMatrices'].astype(float).copy();raw[:,3,:]=[0,0,0,1];bind=np.linalg.inv(raw);o=arrays['objectMatrix'][:3,:3].astype(float)
 head=bind[lookup['head'],:3,3];feet=(bind[lookup['l foot'],:3,3]+bind[lookup['r foot'],:3,3])*.5
 up=unit(o@(head-feet));left=o@(bind[lookup['l upperarm'],:3,3]-bind[lookup['r upperarm'],:3,3]);left=unit(left-up*np.dot(left,up));front=unit(np.cross(left,up))
 rotation=np.eye(4);rotation[:3,:3]=np.vstack((left,-front,up));assert np.linalg.det(rotation[:3,:3])>.999999 and np.max(np.abs(rotation[:3,:3]@rotation[:3,:3].T-np.eye(3)))<1e-10
 return rotation
"""
assert s.count('def scene_and_reference(arrays,palette,name):')==1;s=s.replace('def scene_and_reference(arrays,palette,name):',helper+'def scene_and_reference(arrays,palette,name,model):')
assert s.count("object=arrays['objectMatrix'].astype(float)")==1;s=s.replace("object=arrays['objectMatrix'].astype(float)","object=display_alignment(arrays,model)@arrays['objectMatrix'].astype(float)")
s=s.replace('scene_and_reference(arrays,palette,name)','scene_and_reference(arrays,palette,name,model)')
s=s.replace("R/'gpu-results-v2'","R/'gpu-results-v3'").replace("[.15,.17,.21]","[.22,.24,.28]").replace("[.78,.74,.68]","[.9,.85,.8]").replace("[-.3,-.65,.7]","[.5,-.4,.75]").replace("'EnvMapCoefficient',.22","'EnvMapCoefficient',.15")
s=s.replace("'controlledObjectMatrix':obj.flatten(order='F').tolist()","'controlledObjectMatrix':obj.flatten(order='F').tolist(),'uprightDisplayAlignment':display_alignment(arrays,model).flatten(order='F').tolist()")
s=s.replace("R/'textures-v2.json',N/","R/'textures-v2.json',R/'authored-axis-diagnostics.json',N/")
s=s.replace("'schema':'rrp246-authored-skin-controlled-GPU-comparison-v1'","'schema':'rrp246-authored-skin-controlled-GPU-comparison-v3'")
s=s.replace("'Actual cache geometry/UV/normals/material batches/4weights/indices and two authoredlevel0 textures; controlled synthetic pose, camera and light uniforms.'","'Actual cache geometry/UV/normals/material batches/4weights/indices and two authoredlevel0 textures; controlled synthetic pose, camera and light uniforms. Display orientation is a rigid control derived from named Head/Foot/UpperArm inverse-bind pivots, not a Game model placement.'")
out=R/'render_skins_v3.py';assert not out.exists();out.write_bytes(s.encode('utf8'))
(R/'render-v3-derivation.json').write_text(json.dumps({'schema':'rrp246-authored-skin-render-v3-controls','priorSourceSHA256':hashlib.sha256(old.read_bytes()).hexdigest(),'sourceSHA256':hashlib.sha256(out.read_bytes()).hexdigest(),'priorReportSHA256':'408928efd5204033a72d7db9a432b25f760275beb39d038eb2c3205bca9efaf7','reason':'Visual review found differing authored up axes. Derive a separate rigid display control from named authored bind pivots, and use one explicit brighter studio light in all three comparison paths. Preserve old successful27draw dataset.','RGBToleranceByte':3,'geometryOrTextureOrWeightsModified':False},indent=2)+'\n')
