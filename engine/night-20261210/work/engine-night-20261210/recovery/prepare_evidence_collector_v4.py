"""Extend the explicit evidence set after the final native integration audit."""
from pathlib import Path
import hashlib,json
R=Path(__file__).resolve().parent;N=R.parent;W=N.parents[1]
def sha(b):return hashlib.sha256(b).hexdigest()
inventory=json.loads((R/'next-evidence-dependency-inventory.json').read_bytes());rows=inventory['missingExternalScopePins'];assert inventory['completedProofs']==22 and len(rows)==48
prior=json.loads((R/'evidence-external-dependencies.json').read_bytes());old={r['path']:r for r in prior['files']};new={r['path']:r for r in rows}
assert len(old)==36 and all(new.get(name)==row for name,row in old.items())
for row in rows:
 p=W/row['path'];assert p.resolve().is_relative_to(W.resolve())and not p.is_symlink()and p.stat().st_size==row['bytes']and sha(p.read_bytes())==row['sha256']
manifest={'schema':'rrp-night-external-evidence-dependencies-v1','sourceInventorySHA256':sha((R/'next-evidence-dependency-inventory.json').read_bytes()),'files':rows,'scope':'Bounded exact workspace evidence files only; original paths restored. No SDK, private keys, closed Game bodies or large resource banks.','extendsPriorManifestSHA256':sha((R/'evidence-external-dependencies.json').read_bytes())}
target=R/'evidence-external-dependencies-v2.json';assert not target.exists();target.write_text(json.dumps(manifest,indent=2)+'\n')
raw=(N/'backup_state_v3.py').read_bytes();assert sha(raw)=='0c22659c186f385af068edebb3b5e7a53061e2d8da9e19814c495e3ce09e06e5';s=raw.decode('utf8')
for before,after in [("recovery/evidence-external-dependencies.json","recovery/evidence-external-dependencies-v2.json"),("'collectorRevision':3,","'collectorRevision':4,")]:
 assert s.count(before)==1;s=s.replace(before,after)
target=N/'backup_state_v4.py';assert not target.exists();target.write_bytes(s.encode('utf8'))
raw_combine=(R/'combine_checkpoint_v3.py').read_bytes();assert sha(raw_combine)=='aa88c7d392ed6a800d6d06f0eb52862de3996cdd68d7f8d62b99c25bfdc24248';s=raw_combine.decode('utf8')
assert s.count("meta['collectorRevision']in(2,3)")==1;s=s.replace("meta['collectorRevision']in(2,3)","meta['collectorRevision']in(2,3,4)")
helper=R/'combine_checkpoint_v4.py';assert not helper.exists();helper.write_bytes(s.encode('utf8'))
(R/'evidence-collector-v4-derivation.json').write_text(json.dumps({'schema':'rrp-pinned-extra-evidence-collector-v4','parentCollectorSHA256':sha(raw),'collectorSHA256':sha(target.read_bytes()),'parentCompositionHelperSHA256':sha(raw_combine),'compositionHelperSHA256':sha(helper.read_bytes()),'extraFiles':len(rows),'extraBytes':sum(r['bytes']for r in rows),'manifestSHA256':sha((R/'evidence-external-dependencies-v2.json').read_bytes()),'priorExtraFiles':36,'addedFiles':12,'archiveAndFileBoundsChanged':False,'originalInputsChanged':False},indent=2)+'\n')
print(json.dumps({'extraFiles':len(rows),'extraBytes':sum(r['bytes']for r in rows),'collectorSHA256':sha(target.read_bytes()),'compositionHelperSHA256':sha(helper.read_bytes())}))
