"""Derive a separate bootstrap and bounded public compile-input export."""
from pathlib import Path
import hashlib,json
R=Path(__file__).resolve().parent;N=R.parent;old=N/'cloud-native'
def sha(b):return hashlib.sha256(b).hexdigest()
p=json.loads((R/'local-proof.json').read_bytes());assert p['status']=='passed'and len(p['projects'])==1
s=(old/'verify-components-night-v2.yml').read_bytes().decode('utf8')
replacements={
 'Independently rebuild renderer V7 and uniform cache on Windows':'Independently rebuild the controlled CPU cull renderer composition',
 'verify-components-night.yml':'verify-cull-composition-night.yml',
 'cloud-native/':'cloud-cull/',
 'rrp-night-render-components':'rrp-night-render-cull-composition',
 'all six native artifacts':'all three native artifacts',
 '854e11c1ddf0fee5705f3c95b5768c1b1172c6aea3913da5be4eff21171476fb':sha((R/'verify_components_windows.py').read_bytes()),
 'b7ceb9744ae17a85a7a05c285c26efec5524e724b7226eeb1352713e0ca31840':sha((R/'inputs.json').read_bytes()),
 'renderer-components-windows-':'renderer-cull-composition-windows-',
}
for before,after in replacements.items():assert before in s,before;s=s.replace(before,after)
target=R/'workflow.yml';assert not target.exists();target.write_bytes(s.encode('utf8'))
(R/'workflow-derivation.json').write_text(json.dumps({'schema':'rrp-cull-composition-workflow-derivation-v1','parentSHA256':sha((old/'verify-components-night-v2.yml').read_bytes()),'derivedSHA256':sha(target.read_bytes()),'sourceHelperSHA256':sha((R/'verify_components_windows.py').read_bytes()),'manifestSHA256':sha((R/'inputs.json').read_bytes()),'unchangedNDKAuthentication':True,'unchangedPinnedActions':True,'changes':list(replacements)},indent=2)+'\n')
s=(N/'cloud-geometry/prepare_public.py').read_bytes().decode('utf8');assert s.count('verify-geometry-night.yml')==1;s=s.replace('verify-geometry-night.yml','verify-cull-composition-night.yml')
target=R/'prepare_public.py';assert not target.exists();target.write_bytes(s.encode('utf8'))
(R/'export_minimal.py').write_bytes((old/'export_minimal.py').read_bytes())
