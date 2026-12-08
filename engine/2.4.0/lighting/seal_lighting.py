"""Bind existing successful independent GPU receipts to frozen runtime inputs.
Does not rerun or relabel failed fixtures; no production mutation.
"""
from pathlib import Path
import datetime,hashlib,json
ROOT=Path(__file__).resolve().parent
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def main():
 independentPath=ROOT.parent/'validation/lighting-material-independent-qualification.json'
 independent=json.loads(independentPath.read_text('utf8'));assert independent['status']=='passed'
 # Root may extend the composite wrapper after our shader functions qualify.
 # Bind only THIS module's files and standalone receipts; never relabel the
 # historical combined-wrapper result as proof of the changed root wrapper.
 for name,pin in independent['sourcePins'].items():
  if Path(name).parent==ROOT:assert sha(name)==pin,'Owned source raced: '+name
 receipts=[]
 for row in independent['receipts']:
  if row['kind']not in('directional','skin'):continue
  path=ROOT.parent/row['file'];assert sha(path)==row['sha256']
  data=json.loads(path.read_text('utf8'));assert data['exitCode']==0 and data['fixture']['passed']and not data['fixture']['failures']
  assert row['GLES']in(2,3)and row['checks']in(350,5494)
  receipts.append(row)
 assert len(receipts)==4 and sum(row['checks']for row in receipts)==11688
 runtime=['lighting_transform.cpp','lighting_transform.h','known_profiles.h','skin_transform.cpp','skin_transform.h','known_skin_profiles.h']
 pins={name:sha(ROOT/name)for name in runtime}
 assert pins['lighting_transform.cpp']=='66ec3195cd7730bdb2a581deedfdf811229427c1b16880c0cbaeef56f6be6d40'
 assert pins['skin_transform.cpp']=='103507640f2065f415fd9d054bf060b3cf2f86ff400b06a206d6c8b9b9d5119f'
 doc={'schema':'rrp-lighting-owned-qualification-v1','status':'passed','createdUTC':datetime.datetime.now(datetime.timezone.utc).isoformat(),
  'runtimeSHA256':pins,'runtimeAggregateSHA256':hashlib.sha256(json.dumps(pins,sort_keys=True).encode()).hexdigest(),
  'independentQualification':str(independentPath.relative_to(ROOT.parent)),'independentQualificationSHA256':sha(independentPath),
  'receipts':receipts,'totalPassedGPUAssertions':11688,'standaloneDirectionalChecksPerAPI':350,'standaloneSkinChecksPerAPI':5494,
  'scope':'Owned directional/skin functions and standalone actual-GLES fixtures only; composite root wrapper qualified separately.',
  'combinedRootWrapperQualifiedByThisSeal':False,'historicalCombinedWrapperChecksPerAPI':848,
  'validProfiles':{'oldEnvmap':45,'directional':9,'skin':28,'combined':82},'preservedInvalidOriginalProfiles':5,
  'skinBoneVec4BoundsTested':[48,96,192],'skinPosesPerBound':2,'actualGLES2AndGLES3':True,'actualPhysicalARMGameFrame':False,
  'newHeadlightSourcesAdded':False,'newPointOrSpotLightsAdded':False,'skinGeometryOrAnimationChanged':False,'nativeHookInstalledByThisAgent':False,
  'headlightResearchSeal':'headlights/headlight-research-seal.json','headlightResearchSealSHA256':sha(ROOT/'headlights/headlight-research-seal.json'),
  'worldHUDBoundaryResearchNotActive':True,'README_SHA256':sha(ROOT/'README.txt')}
 (ROOT/'lighting-qualification.json').write_text(json.dumps(doc,indent=2)+'\n')
 print(json.dumps({k:v for k,v in doc.items()if k not in('runtimeSHA256','receipts')}))
if __name__=='__main__':main()
