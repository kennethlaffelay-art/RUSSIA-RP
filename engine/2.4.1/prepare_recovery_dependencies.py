"""Preserve small source/tool manifests required by the existing APK packer."""
from pathlib import Path
import hashlib,json
R=Path(__file__).resolve().parent;W=R.parents[1]
INPUTS=('work/scene-upgrade-20261206/build_game.py','work/unified-launch-20261206/client/backend/axml.py','work/unified-launch-20261206/client/backend/dex.py','work/unified-launch-20261206/toolchain/toolchain.json')

def main():
 out=R/'recovery-dependencies';rows=[]
 for name in INPUTS:
  source=(W/name).resolve();assert source.is_relative_to(W.resolve()) and not source.is_symlink()
  raw=source.read_bytes();assert len(raw)<500000;raw.decode('utf8')
  target=out/'original'/name;target.parent.mkdir(parents=True,exist_ok=True)
  if target.exists():assert target.read_bytes()==raw
  else:
   with target.open('xb') as f:f.write(raw)
  rows.append({'workspacePath':name,'bundledPath':target.relative_to(R).as_posix(),'bytes':len(raw),'sha256':hashlib.sha256(raw).hexdigest()})
 manifest={'schema':'rrp-engine240-small-build-dependencies-v1','files':rows,'largeSDKOrPrivateKeysIncluded':False,'note':'SDK/NDK/JDK binaries remain external; pinned SDK archives and NDK manifest document installation. Restore only missing exact helper files; existing different files must never be replaced.'}
 (out/'manifest.json').write_text(json.dumps(manifest,indent=2)+'\n');print(json.dumps({'files':len(rows),'bytes':sum(x['bytes'] for x in rows)}))
if __name__=='__main__':main()
