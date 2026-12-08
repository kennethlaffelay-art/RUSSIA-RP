"""Pin immutable baseline and summarize captured profiles/resources, not driver use."""
from pathlib import Path
from collections import Counter
import hashlib,json,re
ROOT=Path(__file__).resolve().parent;WS=ROOT.parents[3];OLD=WS/'work/engine-upgrade-20261208'
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def main():
 files=['next-integration/material_link.cpp','lighting/skin_transform.cpp','lighting/skin_transform.h','lighting/known_skin_profiles.h','lighting/lighting_transform.cpp','lighting/multi-directional-next/multi_transform.cpp','normal_math/normal_adapter.cpp','normal_math/normal_adapter.h','materials/material_transform.h']
 pins={n:sha(OLD/n)for n in files};g=json.loads((ROOT/'generation-proof.json').read_text());capture=json.loads((ROOT/'capture-proof.json').read_text()); resources=[]
 added=['AmbientLightColor','MaterialEmissive','MaterialAmbient','MaterialDiffuse','DirLightDiffuseColor','DirLightDirection','DirBackLightDirection','DirLight2DiffuseColor','DirLight2Direction']
 seen=set()
 for row in g['matrix']:
  if row['uniquePairIndex']in seen:continue
  seen.add(row['uniquePairIndex'])
  source=next(r for r in capture['profiles']if r['flags']==row['flags']and r['controlledRQMaxBones']==32 and r['controlledGameQuality']==row['quality'])
  fragment=(ROOT/source['stages']['fragment']['file']).read_text();vertex=(ROOT/source['stages']['vertex']['file']).read_text()
  # Every listed declaration is scalar/vector/sampler, at most one vec4 slot.
  original=re.findall(r'\buniform\s+(?:(?:lowp|mediump|highp)\s+)?(?:float|vec[234]|sampler2D)\s+(\w+)\s*;',fragment)
  names=original+added+(['DirLight3DiffuseColor','DirLight3Direction']if row['directions']==3 else [])
  assert len(names)==len(set(names)),names
  assert all(re.search(r'\b'+n+r'\b',vertex+'\n'+fragment)for n in names)
  resources.append({'uniquePairIndex':row['uniquePairIndex'],'directions':row['directions'],'weights':row['weights'],'fog':row['fog'],'diffuse':row['diffuse'],'alphaModulate':row['alphaModulate'],'varyingVectors':row['varyingVectors'],'fragmentDeclaredUniformConservativeVec4Slots':len(names),'fragmentUniformNames':names,'allNamesAlreadyInOriginalProgram':True})
 matrix=g['matrix'];report={'schema':'rrp-evening-skinned-multi-baseline-resource-audit-v1','baselineReleasedVersion':'2.4.1 code95','baselineSHA256':pins,'capturedPairs':len(capture['profiles']),'canonicalProfiles':len(resources),'profileDimensions':dict(Counter(f"{r['directions']}lights-{r['weights']}weights"for r in resources)),'maxVaryingVectors':max(r['varyingVectors']for r in resources),'maxConservativeFragmentUniformVec4Slots':max(r['fragmentDeclaredUniformConservativeVec4Slots']for r in resources),'resources':resources,'declaredUniformCountIsNotActualDriverAllocation':True,'existingCompiledOriginalAndCloneCompileLinkRequired':True,'originalBoneBoundIsNotGPUCapacityGuarantee':True,'primarySpecularAndBacklightSemantics':'Only primary diffuse RGB drives native primary-specular and native backlight; extra directions are plain Lambert, summed before MaterialDiffuse.','references':[{'url':'https://registry.khronos.org/OpenGL/specs/es/2.0/es_full_spec_2.0.pdf','section':'3.8.1; table6.20','supports':'Implementation-specific uniform storage and required link failure when over budget; declaration count here is only conservative source estimate.'}],'productionModified':False}
 (ROOT/'baseline-resource-audit.json').write_text(json.dumps(report,indent=2)+'\n')
 print(json.dumps({k:v for k,v in report.items()if k not in('resources','baselineSHA256','references')}))
if __name__=='__main__':main()
