"""Derive a four-weight+UV fixture and clarify per-bone influence census."""
from pathlib import Path
import hashlib,json
import numpy as np
R=Path(__file__).resolve().parent
def sha(b):return hashlib.sha256(b).hexdigest()
source=R/'models.json';models=json.loads(source.read_bytes())
for m in models['models']:
 with np.load(R/m['dataset'],allow_pickle=False)as n:
  w=n['weights'];idx=n['boneIndices'];tri=n['drawIndices'];dense=np.zeros((len(w),m['bones']),'<f4')
  for j in range(4):np.add.at(dense,(np.arange(len(w)),idx[:,j]),w[:,j])
  count=int(np.any(dense[tri]!=dense[tri[:,0]][:,None,:],axis=(1,2)).sum())
 m['storedWeightLaneVectorsDifferTriangles']=m.pop('spatiallyVaryingWeightTriangles');m['spatiallyVaryingBoneInfluenceTriangles']=count
models['priorMetadataSHA256']=sha(source.read_bytes());models['metadataClarification']='Per-bone influence census includes different bone IDs even where the four numeric weight lanes match. All authored arrays/datasets remain unchanged.'
dest=R/'models-v2.json';assert not dest.exists();dest.write_text(json.dumps(models,indent=2)+'\n')
old=R/'render_skins.py';s=old.read_bytes().decode('utf8');assert s.count('[23]')==2;s=s.replace('[23]','[33]').replace("'shaderFullSecondaryProfile':23","'shaderFullSecondaryProfile':33").replace("R/'gpu-results'","R/'gpu-results-v2'").replace("R/'models.json'","R/'models-v2.json'")
out=R/'render_skins_v2.py';assert not out.exists();out.write_bytes(s.encode('utf8'))
(R/'render-v2-derivation.json').write_text(json.dumps({'schema':'rrp246-authored-skin-render-fixture-v2-derivation','priorSourceSHA256':sha(old.read_bytes()),'sourceSHA256':sha(out.read_bytes()),'priorOutcome':'Profile23 has four weights but no UV. Pre-GL source assertion correctly rejected it; empty gpu-results folder retained.','selectedProfile':33,'selectionRequirements':['exact old/new4weight.w shader','TexCoord0 present','fragment source unchanged'],'metadataSHA256':sha(dest.read_bytes()),'correctedInfluenceTriangleCounts':{m['name']:m['spatiallyVaryingBoneInfluenceTriangles']for m in models['models']}},indent=2)+'\n')
print(json.dumps({'profile':33,'modelInfluenceTriangles':{m['name']:m['spatiallyVaryingBoneInfluenceTriangles']for m in models['models']}}))
