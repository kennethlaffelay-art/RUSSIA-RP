"""Derive a separate immutable bootstrap for the nine geometry ABI artifacts."""
from pathlib import Path
import hashlib,json
R=Path(__file__).resolve().parent;N=R.parent;old=N/'cloud-native'
def sha(b):return hashlib.sha256(b).hexdigest()
proof=json.loads((R/'local-proof.json').read_bytes());assert proof['status']=='passed'and len(proof['projects'])==3
text=(old/'verify-components-night-v2.yml').read_bytes().decode('utf8')
replacements={
 'Independently rebuild renderer V7 and uniform cache on Windows':'Independently rebuild renderer geometry and conservative light culling',
 'verify-components-night.yml':'verify-geometry-night.yml',
 'cloud-native/':'cloud-geometry/',
 'rrp-night-render-components':'rrp-night-render-geometry',
 'all six native artifacts':'all nine native artifacts',
 '854e11c1ddf0fee5705f3c95b5768c1b1172c6aea3913da5be4eff21171476fb':sha((R/'verify_components_windows.py').read_bytes()),
 'b7ceb9744ae17a85a7a05c285c26efec5524e724b7226eeb1352713e0ca31840':sha((R/'inputs.json').read_bytes()),
 'renderer-components-windows-':'renderer-geometry-windows-',
}
for before,after in replacements.items():assert before in text,before;text=text.replace(before,after)
target=R/'workflow.yml';assert not target.exists();target.write_bytes(text.encode('utf8'))
(R/'workflow-derivation.json').write_text(json.dumps({'schema':'rrp-geometry-workflow-derivation-v1','parentSHA256':sha((old/'verify-components-night-v2.yml').read_bytes()),'derivedSHA256':sha(target.read_bytes()),'sourceHelperSHA256':sha((R/'verify_components_windows.py').read_bytes()),'manifestSHA256':sha((R/'inputs.json').read_bytes()),'unchangedNDKAuthentication':True,'unchangedPinnedActions':True,'changes':list(replacements)},indent=2)+'\n')
