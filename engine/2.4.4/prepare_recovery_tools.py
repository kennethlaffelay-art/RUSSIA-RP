"""Derive small stage recovery helpers with explicit version substitutions."""
from pathlib import Path
import json,shutil
R=Path(__file__).resolve().parent;OLD=R.parent/'engine-late-20261208'
def copy(name,replacements=()):
 s=(OLD/name).read_text('utf8')
 for a,b in replacements:
  assert a in s,(name,a)
  s=s.replace(a,b)
 target=R/name;target.parent.mkdir(parents=True,exist_ok=True);target.write_text(s,encoding='utf8',newline='\n')
def main():
 copy('archive_source.py',[
  ('engine-late-20261208','engine-graphics-20261209'),('engine-243-','engine-244-'),
  ("('243-'+p+","('244-'+p+"),('versionCode\']==97','versionCode\']==98'),
  ('rrp-late-recovery','rrp-morning-recovery'),
  ('bfa73b587658a8cba06c7b3a04941eb5733e013d3c426555ac14fe9a4ff7770f','b5c6f4ab04ee4e341cadcdb9c397a53315a3acdc10baf9f705470b56af1086ae'),
  ('russia-rp-v2.4.2','russia-rp-v2.4.3'),
  ("('sampler','validation')","('sampler','validation','research')"),
  ("('sampler/','validation/')","('sampler/','validation/','research/')")])
 archive=R/'archive_source.py'
 s=archive.read_text('utf8').replace("'.h','.glsl'","'.h','.inc','.xml','.glsl'")
 s=s.replace("  if p.suffix not in ext and not binary and not rendered:continue", "  lab_apk=rel.parts[0]=='validation' and p.suffix=='.apk' and p.stat().st_size<=2*1024**2\n  preview_input=tuple(rel.parts[:2])in(('research','car-preview'),('research','world-material-preview'))and p.suffix in('.dff','.npz','.rgba','.bin')and p.stat().st_size<=4*1024**2\n  if p.suffix not in ext and not binary and not rendered and not lab_apk and not preview_input:continue")
 archive.write_text(s,encoding='utf8',newline='\n')
 copy('prepare_checkpoint.py',[
  ("OLD=R.parent/'engine-evening-20261208'","OLD=R.parent/'engine-late-20261208'"),
  ('rrp-late-source-checkpoint','rrp-morning-source-checkpoint'),
  ("('sampler','validation')","('sampler','validation','research')")])
 checkpoint=R/'prepare_checkpoint.py'
 checkpoint.write_text(checkpoint.read_text('utf8').replace("'.h','.glsl'","'.h','.inc','.xml','.glsl'"),encoding='utf8',newline='\n')
 copy('verify_encrypted_release.py',[('engine-late-20261208','engine-graphics-20261209')])
 for name in ('upload_encrypted_backup.py','export_source_chunk.py','backup-tools/encrypt_source_backup.cjs','backup-tools/decrypt_source_backup.cjs'):copy(name)
 # These inputs are copied only if missing; an expanded future manifest remains.
 src=OLD/'recovery-dependencies';dest=R/'recovery-dependencies'
 for path in src.rglob('*'):
  if path.is_file()and not path.is_symlink():
   target=dest/path.relative_to(src);target.parent.mkdir(parents=True,exist_ok=True)
   if not target.exists():shutil.copyfile(path,target)
 print(json.dumps({'status':'prepared','credentialsCopied':False,'oldStagesModified':False}))
if __name__=='__main__':main()
