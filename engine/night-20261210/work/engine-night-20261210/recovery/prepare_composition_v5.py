"""Preserve both historical and final diagnostic-log versions explicitly."""
from pathlib import Path
import hashlib,json
R=Path(__file__).resolve().parent;p=R/'combine_checkpoint_v4.py';raw=p.read_bytes()
def sha(b):return hashlib.sha256(b).hexdigest()
assert sha(raw)=='9eb3b90f0e267de12ec6d42ed2b55473b741f82a0402f43f162749c5fd7dec5a';s=raw.decode('utf8')
before="""for row in deps:
  name=row.get('originWorkspacePath',row['workspacePath']);assert len(plan[name])==row['bytes']and sha(plan[name])==row['sha256']"""
after="""historical_aliases=[]
 for row in deps:
  name=row.get('originWorkspacePath',row['workspacePath']);current=plan[name]
  if len(current)==row['bytes']and sha(current)==row['sha256']:continue
  # Only the owned emulator's diagnostic output acquired a final shutdown tail.
  # It is neither a canonical production input nor a required native source row.
  assert name=='work/engine-night-20261210/android-lab/emulator.stdout.log'and name not in canonical
  assert row['sourceKind']=='deduplicated-blob'and row['bundledPath']=='recovery-dependencies/objects/'+row['sha256']+'.txt'
  historical='work/engine-skin-20261210/'+row['bundledPath'];assert historical in plan
  assert len(plan[historical])==row['bytes']and sha(plan[historical])==row['sha256']
  assert any(c['path']==name and c['priorSHA256']==row['sha256']and c['nightSHA256']==sha(current)and c['role']=='new-laboratory-and-night-stage'for c in changes)
  historical_aliases.append({'originalWorkspacePath':name,'historicalBundledWorkspacePath':historical,'historicalBytes':row['bytes'],'historicalSHA256':row['sha256'],'currentBytes':len(current),'currentSHA256':sha(current),'reason':'Owned QA shutdown appended diagnostic lines; both exact versions retained. Historical246 qualification replay uses its isolated base layer or this explicit historical binding.'})"""
assert s.count(before)==1;s=s.replace(before,after)
before="'dependencyAliasesPreserved':len(deps),";after="'dependencyAliasesPreserved':len(deps)-len(historical_aliases),'historicalDependencyAliasRebindings':historical_aliases,'dependencyBodiesPreservedTotal':len(deps),";assert s.count(before)==1;s=s.replace(before,after)
assert s.count('rrp-two-source-layer-composition-v1')==1;s=s.replace('rrp-two-source-layer-composition-v1','rrp-two-source-layer-composition-v2')
target=R/'combine_checkpoint_v5.py';assert not target.exists();target.write_bytes(s.encode('utf8'))
(R/'composition-v5-derivation.json').write_text(json.dumps({'schema':'rrp-historical-diagnostic-alias-composition-derivation-v1','parentHelperSHA256':sha(raw),'derivedHelperSHA256':sha(target.read_bytes()),'allowedHistoricalAliasOnly':'work/engine-night-20261210/android-lab/emulator.stdout.log','bothExactBodiesRequired':True,'canonicalAndRequiredInputChecksChanged':False,'nativeCodeChanged':False,'workspaceAndArchiveCapsChanged':False,'oldHelperChanged':False,'priorPreflightFailure':'composition-v4-diagnostic-failure.log'},indent=2)+'\n')
print(json.dumps({'helperSHA256':sha(target.read_bytes()),'strictSingleDiagnosticAliasOnly':True}))
