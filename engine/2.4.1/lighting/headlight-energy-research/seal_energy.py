from pathlib import Path
import hashlib,json
ROOT=Path(__file__).resolve().parent
def sha(b):return hashlib.sha256(b).hexdigest()
def main():
    energy=json.loads((ROOT/'energy-vm-proof.json').read_text());flags=json.loads((ROOT/'directional-flags-proof.json').read_text());multi=json.loads((ROOT/'multi-shader-proof.json').read_text())
    assert energy['passed']and flags['passed']and len(multi['profiles'])==48
    assert sum(a['caseCount']for a in energy['ABIs'].values())==38
    assert sum(len(a['cases'])for a in flags['ABIs'].values())==30
    files=[{'path':p.relative_to(ROOT).as_posix(),'bytes':p.stat().st_size,'sha256':sha(p.read_bytes())}for p in sorted(ROOT.rglob('*'))if p.is_file()and p.name!='energy-research-seal.json']
    out={'schema':'rrp-native-headlight-energy-research-seal-v1','status':'research-complete-not-enabled','files':files,'nativeEnergyCases':38,'nativeClassificationCases':30,'controlledShaderPairs':48,
         'coefficients':{'distance':'(1-distance/radius)^2','scalar':'(1-distance/radius)*RGBsum/3','cone':'max(2*(-0.5-dot(toLight,beamDirection)),0) unless sourceEntity==targetEntity'},
         'productionModified':False,'hooksInstalled':0,'actualWorldToUniformSnapshotExecuted':False,'actualGameSceneOrGPUVerified':False,
         'nextStep':'Relocate existing secondary/tertiary directional Lambert response to fragment in a strict separate source-only candidate, preserving existing uniform names and primary-only specular. Not a true positional spotlight.',
         'references':['https://raw.githubusercontent.com/gta-reversed/gta-reversed/master/source/game_sa/PointLights.cpp','https://raw.githubusercontent.com/gta-reversed/gta-reversed/master/source/game_sa/PointLights.h'],
         'referenceLimit':'Desktop coefficients differ; quantitative claims here come from exact pinned MOBILE bytes and synthetic VM cases.'}
    path=ROOT/'energy-research-seal.json';path.write_text(json.dumps(out,indent=2)+'\n');print(json.dumps({'sealSHA256':sha(path.read_bytes()),'energyCases':38,'flagCases':30,'frozen':True}))
if __name__=='__main__':main()
