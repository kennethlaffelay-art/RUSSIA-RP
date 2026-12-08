"""Derive local-only recovery/export helpers from the preserved 242 tools."""
from pathlib import Path
import hashlib,json,shutil
R=Path(__file__).resolve().parent
OLD=R.parent/'engine-evening-20261208'
def copy(name,replacements=()):
 s=(OLD/name).read_text('utf8')
 for a,b in replacements:
  assert a in s,(name,a)
  s=s.replace(a,b)
 p=R/name;p.parent.mkdir(parents=True,exist_ok=True);p.write_text(s,encoding='utf8',newline='\n')
copy('archive_source.py',[
 ("'.toml','.yml'","'.toml','.log','.yml'"),
 ('engine-evening-20261208','engine-late-20261208'),('engine-242-','engine-243-'),("('242-'+p+","('243-'+p+"),('versionCode\']==96','versionCode\']==97'),
 ('rrp-evening-recovery','rrp-late-recovery'),
 ('471fbe86c84b62900803c6c08592abeecb887a3cee6c06c6222172b3764cec66','bfa73b587658a8cba06c7b3a04941eb5733e013d3c426555ac14fe9a4ff7770f'),('russia-rp-v2.4.1','russia-rp-v2.4.2'),
 ("own_preview=rel.parts[:2]==('research','host-preview')","own_preview=rel.parts[0] in ('sampler','validation')"),
 ("n.startswith('research/host-preview/')","n.startswith(('sampler/','validation/'))")])
copy('verify_encrypted_release.py',[('engine-evening-20261208','engine-late-20261208')])
copy('upload_encrypted_backup.py')
copy('export_source_chunk.py')
copy('export_publication_chunk.py',[('rrp-render242-publication-v1','rrp-render243-publication-v1')])
copy('prepare_checkpoint.py',[
 ("'.yaml','.diff'","'.yaml','.diff','.log'"),
 ("OLD=R.parent/'engine-upgrade-20261208'","OLD=R.parent/'engine-evening-20261208'"),
 ("preview=rel.parent.as_posix()=='research/host-preview'and p.suffix=='.png'","preview=rel.parts[0] in ('sampler','validation') and p.suffix=='.png'"),
 ('rrp-evening-source-checkpoint','rrp-late-source-checkpoint'),
 ("for row in json.loads(dep.read_text('utf8'))['files']:\n   p=R/row['bundledPath']", "for row in json.loads(dep.read_text('utf8'))['files']:\n   if not row.get('publicText',True):continue\n   p=R/row['bundledPath']"),
 ("for n,b in files.items():assert not any(s.encode()in b for s in secrets if len(s)>=5),'Secret canary: '+n", "for n,b in files.items():\n  assert k not in b,'Raw master-key canary: '+n\n  assert not any(s.encode()in b for s in secrets if len(s)>=5),'Secret canary: '+n"),
 ("secrets.append(ftp['password'])","secrets.append(ftp['password'])\n profile=Path.home()/'.codex/private/russia-rp-unified'\n secrets.append((profile/'keystore.pass').read_text('utf8').strip())\n k=(profile/'renderer-source-aes256.key').read_bytes()\n secrets.extend([k.hex(),base64.b64encode(k).decode('ascii')])"),
 ('miniapp-connect-20261208','miniapp-connect-20261208')])
for name in ('encrypt_source_backup.cjs','decrypt_source_backup.cjs'):
 copy('backup-tools/'+name)
deps=OLD/'recovery-dependencies'
if deps.exists():
 for p in deps.rglob('*'):
  if p.is_file():
   target=R/'recovery-dependencies'/p.relative_to(deps);target.parent.mkdir(parents=True,exist_ok=True)
   if target.exists():
    if p.name=='manifest.json':
     have={x['bundledPath']:x for x in json.loads(target.read_text('utf8'))['files']}
     assert all(have[x['bundledPath']]['sha256']==x['sha256'] for x in json.loads(p.read_text('utf8'))['files'])
    else:assert target.read_bytes()==p.read_bytes(),'Existing recovery dependency changed: '+str(target)
   else:shutil.copyfile(p,target)
print(json.dumps({'status':'prepared','helpersOnly':True}))
