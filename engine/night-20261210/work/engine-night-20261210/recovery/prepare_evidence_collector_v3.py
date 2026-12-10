"""Add explicitly pinned external evidence dependencies to the next source layer."""
from pathlib import Path
import hashlib,json
R=Path(__file__).resolve().parent;N=R.parent;W=N.parents[1]
def sha(b):return hashlib.sha256(b).hexdigest()
inventory=json.loads((R/'next-evidence-dependency-inventory.json').read_bytes());rows=inventory['missingExternalScopePins'];assert len(rows)==36
for row in rows:
 p=W/row['path'];assert p.resolve().is_relative_to(W.resolve())and not p.is_symlink()and p.stat().st_size==row['bytes']and sha(p.read_bytes())==row['sha256']
manifest={'schema':'rrp-night-external-evidence-dependencies-v1','sourceInventorySHA256':sha((R/'next-evidence-dependency-inventory.json').read_bytes()),'files':rows,'scope':'Bounded exact workspace evidence files only; original paths restored. No SDK, private keys or large resource banks.'}
target=R/'evidence-external-dependencies.json';assert not target.exists();target.write_text(json.dumps(manifest,indent=2)+'\n')
raw=(N/'backup_state_v2.py').read_bytes();assert sha(raw)==json.loads((N/'checkpoint-v2-derivation.json').read_bytes())['sourceSHA256'];s=raw.decode('utf8')
anchor=" assert 1<len(files)<=4095 and sum(map(len,files.values()))<=128*1024**2";assert s.count(anchor)==1
extra=""" # Explicit external dependencies used by completed research proofs.
 external_manifest=R/'recovery/evidence-external-dependencies.json'
 external=json.loads(external_manifest.read_bytes());assert external['schema']=='rrp-night-external-evidence-dependencies-v1'
 for row in external['files']:
  name=row['path'];rel=Path(name);assert name.startswith('work/')and not rel.is_absolute()and all(x not in('..','.')for x in rel.parts)
  p=fs(W/name);assert p.is_file()and not p.is_symlink()and p.resolve().is_relative_to(fs(W).resolve())and 0<row['bytes']<=16*1024**2
  b=p.read_bytes();assert len(b)==row['bytes']and sha(b)==row['sha256']
  if name in files:assert files[name]==b
  else:files[name]=b;roles[name]='new-night-evidence-extra-dependency'
"""
s=s.replace(anchor,extra+anchor).replace("'collectorRevision':2,","'collectorRevision':3,'extraEvidenceDependencyManifestSHA256':sha(external_manifest.read_bytes()),")
target=N/'backup_state_v3.py';assert not target.exists();target.write_bytes(s.encode('utf8'))
raw_combine=(R/'combine_checkpoint.py').read_bytes();assert sha(raw_combine)=='bcd243e77f5406c8acc8c4a2b27f8d5b3a161b125d20ebedfc0d163921506cbe'
text=raw_combine.decode('utf8');assert text.count("meta['collectorRevision']==2")==1;text=text.replace("meta['collectorRevision']==2","meta['collectorRevision']in(2,3)")
combine=R/'combine_checkpoint_v3.py';assert not combine.exists();combine.write_bytes(text.encode('utf8'))
(R/'evidence-collector-v3-derivation.json').write_text(json.dumps({'schema':'rrp-pinned-extra-evidence-collector-v3','parentCollectorSHA256':sha(raw),'collectorSHA256':sha(target.read_bytes()),'parentCompositionHelperSHA256':sha(raw_combine),'compositionHelperSHA256':sha(combine.read_bytes()),'extraFiles':len(rows),'extraBytes':sum(r['bytes']for r in rows),'manifestSHA256':sha((R/'evidence-external-dependencies.json').read_bytes()),'archiveAndFileBoundsChanged':False,'originalInputsChanged':False},indent=2)+'\n')
print(json.dumps({'extraFiles':len(rows),'extraBytes':sum(r['bytes']for r in rows),'collectorSHA256':sha(target.read_bytes()),'compositionHelperSHA256':sha(combine.read_bytes())}))
