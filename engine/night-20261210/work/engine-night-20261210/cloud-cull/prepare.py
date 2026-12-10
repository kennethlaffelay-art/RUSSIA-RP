"""Derive a separate immutable three-ABI check for the new CPU composition."""
from pathlib import Path
import hashlib,json
R=Path(__file__).resolve().parent;N=R.parent;W=N.parents[1];old=N/'cloud-native'
def sha(b):return hashlib.sha256(b).hexdigest()
proof=json.loads((N/'cull-mesh-backend-lab/proof.json').read_bytes());choices=[]
for name,pin in proof['sourceBinding'].items():
 if '/cull-mesh-backend-lab/build/'in name and name.endswith('/report.json'):
  raw=(W/name).read_bytes();assert sha(raw)==pin;d=json.loads(raw)
  if d.get('status')=='passed'and d.get('deterministic',{}).get('checks')==3513:choices.append(name)
assert len(choices)==1,choices;report=choices[0];rel=(W/report).relative_to(N).as_posix()
s=(old/'prepare_inputs.py').read_bytes().decode('utf8')
before="[('uniform-cache','uniform-cache-v1/build/r-f6d1e800/report.json','uniform-cache-v1/test_driver.cpp'),('v7-backend','light-transport-v7/build/r-ea056917/report.json','light-transport-v7/test_driver.cpp')]"
after=repr([('cull-mesh-backend',rel,'cull-mesh-backend-lab/test_driver.cpp')]);assert s.count(before)==1;s=s.replace(before,after)
target=R/'prepare_inputs.py';assert not target.exists();target.write_bytes(s.encode('utf8'))
raw=(old/'verify_components_windows.py').read_bytes();assert sha(raw)=='854e11c1ddf0fee5705f3c95b5768c1b1172c6aea3913da5be4eff21171476fb'
s=raw.decode('utf8');assert s.count("len(m['projects'])==2")==1;s=s.replace("len(m['projects'])==2","len(m['projects'])==1").replace('cloud-native','cloud-cull')
target=R/'verify_components_windows.py';assert not target.exists();target.write_bytes(s.encode('utf8'))
(R/'derivation.json').write_text(json.dumps({'schema':'rrp-cull-composition-native-repro-derivation-v1','parentHelperSHA256':sha(raw),'derivedHelperSHA256':sha(target.read_bytes()),'sourceBuildReport':report,'changes':['Exactly one frozen CPU composition project','Separate output directory cloud-cull'],'compilationFlagsChanged':False,'nativeCodeChanged':False,'payloadExecutionEnabled':False},indent=2)+'\n')
