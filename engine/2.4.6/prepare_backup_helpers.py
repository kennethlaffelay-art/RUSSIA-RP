"""Derive scoped 246 backup tools from the qualified 245 implementations."""
from pathlib import Path
import hashlib,json
R=Path(__file__).resolve().parent
OLD=R.parent/'engine-perf-20261209'
NAMES=['archive_source.py','prepare_checkpoint.py','verify_encrypted_release.py','upload_encrypted_backup.py','export_source_chunk.py','export_publication_chunk.py','backup-tools/encrypt_source_backup.cjs','backup-tools/decrypt_source_backup.cjs']
replacements=[('engine-perf-20261209','engine-skin-20261210'),('engine-245-','engine-246-'),("'245-'","'246-'"),('versionCode\']==99','versionCode\']==100'),('rrp-perf-','rrp-skin-'),('3bc8dba8a0b89bda86df9f20c20fadcd7459d9aac205bf0cd8842cd2d036f04d','f08bf434f1c454166a2da72baa3d41f581ca3bb86c5555541f943ed2d88a2b31'),('russia-rp-v2.4.4','russia-rp-v2.4.5'),("OLD=R.parent/'engine-graphics-20261209'","OLD=R.parent/'engine-perf-20261209'")]
handoff=""" handoff=R/'validation/recovery/archive-handoff.json'
 hb=handoff.read_bytes();assert sha(hb)=='27d1543ea79da19ee626ae39cb7732792acf8d3851328c795b5249ce8691f740'
 files['validation/recovery/archive-handoff.json']=hb
 for row in json.loads(hb)['sourceBinding']:
  p=R/row['path'];assert p.is_file()and not p.is_symlink()and p.resolve().is_relative_to(R.resolve())
  b=p.read_bytes();assert len(b)==row['bytes']and sha(b)==row['sha256']
  files[row['path']]=b
"""
rows=[]
for name in NAMES:
 p=OLD/name;original=p.read_bytes();s=original.decode('utf8')
 for a,b in replacements:s=s.replace(a,b)
 if name in ('archive_source.py','prepare_checkpoint.py'):
  anchor=" cfg=configparser.ConfigParser();cfg.read("
  assert s.count(anchor)==1;s=s.replace(anchor,handoff+anchor)
 out=R/name;assert not out.exists(),name
 out.parent.mkdir(parents=True,exist_ok=True);data=s.encode('utf8');out.write_bytes(data)
 rows.append({'path':name,'parentSHA256':hashlib.sha256(original).hexdigest(),'sha256':hashlib.sha256(data).hexdigest()})
(R/'backup-helper-derivation.json').write_text(json.dumps({'schema':'rrp246-backup-helper-derivation-v1','replacements':replacements,'handoffPin':'27d1543ea79da19ee626ae39cb7732792acf8d3851328c795b5249ce8691f740','files':rows},indent=2)+'\n')
print(json.dumps({'status':'derived','files':len(rows)}))
