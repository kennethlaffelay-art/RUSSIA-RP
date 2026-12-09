"""Derive245 source checkpoint/AES backup tools; private material stays external."""
from pathlib import Path
import hashlib,json
R=Path(__file__).resolve().parent;OLD=R.parent/'engine-graphics-20261209'
def sha(b):return hashlib.sha256(b).hexdigest()
def save(name,s):
 p=R/name;p.parent.mkdir(parents=True,exist_ok=True);b=s.encode()
 if p.exists()and p.read_bytes()!=b:
  previous=json.loads((R/'backup-helper-derivation.json').read_text('utf8'));old={x['file']:x['candidateSHA256']for x in previous['files']}
  actual=p.read_bytes();assert sha(actual)==old.get(name),'Never overwrite an independently changed helper: '+name
  history=R/'provenance/backup-helpers-before-longpath'/name;history.parent.mkdir(parents=True,exist_ok=True)
  if history.exists():assert history.read_bytes()==actual
  else:history.write_bytes(actual)
  p.write_bytes(b)
 elif p.exists():assert p.read_bytes()==b
 else:p.write_bytes(b)
def main():
 rows=[]
 for name in('archive_source.py','prepare_checkpoint.py','verify_encrypted_release.py','upload_encrypted_backup.py','export_source_chunk.py','export_publication_chunk.py','backup-tools/encrypt_source_backup.cjs','backup-tools/decrypt_source_backup.cjs'):
  raw=(OLD/name).read_bytes();s=raw.decode()
  s=s.replace('engine-graphics-20261209','engine-perf-20261209')
  if name=='archive_source.py':
   for a,b in [('engine-244-','engine-245-'),("('244-'+p+","('245-'+p+"),("versionCode']==98","versionCode']==99"),('rrp-morning-recovery','rrp-perf-recovery'),('b5c6f4ab04ee4e341cadcdb9c397a53315a3acdc10baf9f705470b56af1086ae','3bc8dba8a0b89bda86df9f20c20fadcd7459d9aac205bf0cd8842cd2d036f04d'),('russia-rp-v2.4.3','russia-rp-v2.4.4')]:
    assert a in s,(name,a);s=s.replace(a,b)
   marker=" files['toolchain/ndk.json']=(R/'toolchain/ndk.json').read_bytes()";assert s.count(marker)==1
   s=s.replace(marker,marker+"\n required=R/'recovery-dependencies/required-stage-files.json'\n assert required.is_file(),'Current source/artifact closure missing'\n for row in json.loads(required.read_text('utf8'))['files']:\n  p=(W/row['path']).resolve();assert p.is_relative_to(R.resolve())and p.is_file()and not p.is_symlink()\n  b=p.read_bytes();assert len(b)==row['bytes']and sha(b)==row['sha256']and len(b)<=16*1024**2\n  files[p.relative_to(R).as_posix()]=b")
  elif name=='prepare_checkpoint.py':
   s=s.replace("OLD=R.parent/'engine-late-20261208'","OLD=R.parent/'engine-graphics-20261209'")
   s=s.replace('rrp-morning-source-checkpoint','rrp-perf-source-checkpoint')
   marker=" files['toolchain/ndk.json']=(R/'toolchain/ndk.json').read_bytes()";assert s.count(marker)==1
   s=s.replace(marker,marker+"\n required=R/'recovery-dependencies/required-stage-files.json'\n for row in json.loads(required.read_text('utf8'))['files']:\n  if not row.get('publicText',True):continue\n  p=(W/row['path']).resolve();assert p.is_relative_to(R.resolve())and p.is_file()and not p.is_symlink()\n  b=p.read_bytes();assert len(b)==row['bytes']and sha(b)==row['sha256'];b.decode('utf8')\n  files[p.relative_to(R).as_posix()]=b")
  elif name=='export_publication_chunk.py':s=s.replace('reviewed244','reviewed245').replace('rrp-render244-publication-v1','rrp-render245-publication-v1')
  if name.endswith('.py')and name!='export_source_chunk.py':
   # Use one canonical extended root so rglob/relative_to and explicit required
   # bindings agree even when recovery paths exceed MAX_PATH on this host.
   support="\nimport os\ndef fs(p):\n text=str(p.absolute())\n if os.name!='nt'or text.startswith('\\\\\\\\?\\\\'):return p\n return type(p)('\\\\\\\\?\\\\UNC\\\\'+text[2:]if text.startswith('\\\\\\\\')else'\\\\\\\\?\\\\'+text)\n"
   anchor='R=Path(__file__).resolve().parent'if 'R=Path(__file__).resolve().parent'in s else'ROOT=pathlib.Path(__file__).resolve().parent'
   assert s.count(anchor)==1,(name,'extended-root anchor')
   replacement='R=fs(Path(__file__).resolve().parent)'if anchor.startswith('R=')else'ROOT=fs(pathlib.Path(__file__).resolve().parent)'
   s=s.replace(anchor,support+replacement)
   if name=='verify_encrypted_release.py':
    assert 'p=args.cipher.resolve()'in s;s=s.replace('p=args.cipher.resolve()','p=fs(args.cipher.resolve())')
   elif name=='upload_encrypted_backup.py':
    assert 'p=pathlib.Path(sys.argv[1]).resolve()'in s;s=s.replace('p=pathlib.Path(sys.argv[1]).resolve()','p=fs(pathlib.Path(sys.argv[1]).resolve())')
   elif name=='export_publication_chunk.py':
    assert "p=Path(row['localFile']).resolve()"in s;s=s.replace("p=Path(row['localFile']).resolve()","p=fs(Path(row['localFile']).resolve())")
  compile(s,str(R/name),'exec')if name.endswith('.py')else None
  save(name,s);rows.append({'file':name,'parentSHA256':sha(raw),'candidateSHA256':sha(s.encode())})
 assert sha((R/'backup-tools/decrypt_source_backup.cjs').read_bytes())=='033cc292d067cf159668aed94be6919f115c905108e898742cac69bd13c09fdd'
 (R/'backup-helper-derivation.json').write_text(json.dumps({'schema':'rrp245-backup-helper-derivation-v1','files':rows,'privateKeysBundled':False},indent=2)+'\n')
 print(json.dumps({'helpers':len(rows),'privateKeysBundled':False}))
if __name__=='__main__':main()
