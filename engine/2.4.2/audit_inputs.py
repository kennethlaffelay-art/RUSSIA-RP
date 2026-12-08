"""Verify historical inputs and the narrow runtime source-change boundary."""
from pathlib import Path
import hashlib,json
R=Path(__file__).resolve().parent;OLD=R.parent/'engine-upgrade-20261208'
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()

def main():
 baseline=json.loads((R/'baseline.json').read_text('utf8'));changed={};preserved={}
 allowed={'materials/material_link.cpp','shadows/shadow_filter.cpp','shadows/shadow_v2.cpp'}
 for name,row in baseline['files'].items():
  assert sha(OLD/row['originalPath'])==row['sha256'],'Historical input changed: '+name
  current=sha(R/name)
  if current!=row['sha256']:changed[name]={'before':row['sha256'],'after':current}
  else:preserved[name]=current
 assert set(changed)==allowed,'Unexpected runtime source boundary: '+repr(set(changed))
 report=json.loads((R/'build/scene-build-report.json').read_text('utf8'))
 for name,h in report['sourceSHA256'].items():assert sha(R/name)==h,'Build no longer binds current source: '+name
 for abi,row in report['artifacts'].items():assert sha(R/row['file'])==row['sha256']and(R/row['file']).stat().st_size==row['bytes'],'Native artifact changed: '+abi
 out={'schema':'rrp-evening-input-audit-v1','passed':True,'historicalInputsUnchanged':True,'baselineFiles':len(baseline['files']),'changedRuntimeInputs':changed,'preservedRuntimeInputs':preserved,'nativeBuildReportSHA256':sha(R/'build/scene-build-report.json'),'newRuntimeSources':[n for n in report['sourceSHA256']if n.startswith('lighting/skinned-multi/')],'gameAndMultiplayerPatched':False}
 p=R/'input-audit.json';p.write_text(json.dumps(out,indent=2)+'\n');print(json.dumps({'passed':True,'baselineFiles':len(baseline['files']),'changed':sorted(changed),'historicalInputsUnchanged':True}))
if __name__=='__main__':main()
