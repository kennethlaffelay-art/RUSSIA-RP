"""Pin frozen mesh, conservative light-cull and controlled adapter CPU sources."""
from pathlib import Path
import hashlib,json
R=Path(__file__).resolve().parent;N=R.parent;W=N.parents[1];old=N/'cloud-native'
def sha(b):return hashlib.sha256(b).hexdigest()
p=old/'prepare_inputs.py';s=p.read_bytes().decode('utf8')
before="[('uniform-cache','uniform-cache-v1/build/r-f6d1e800/report.json','uniform-cache-v1/test_driver.cpp'),('v7-backend','light-transport-v7/build/r-ea056917/report.json','light-transport-v7/test_driver.cpp')]"
after="[('mesh-bounds','mesh-bounds-v1/build/r-e499c10b/report.json','mesh-bounds-v1/test_driver.cpp'),('light-volume-cull','light-volume-cull-v1/build/r-35bdfa8a/report.json','light-volume-cull-v1/test_driver.cpp'),('mesh-backend-adapter','mesh-backend-lab/build/r-0711c921/report.json','mesh-backend-lab/test_driver.cpp')]"
assert s.count(before)==1;s=s.replace(before,after)
target=R/'prepare_inputs.py';assert not target.exists();target.write_bytes(s.encode('utf8'))
p=old/'verify_components_windows.py';raw=p.read_bytes();assert sha(raw)=='854e11c1ddf0fee5705f3c95b5768c1b1172c6aea3913da5be4eff21171476fb'
s=raw.decode('utf8');assert s.count("len(m['projects'])==2")==1;s=s.replace("len(m['projects'])==2","len(m['projects'])==3").replace('cloud-native','cloud-geometry')
target=R/'verify_components_windows.py';assert not target.exists();target.write_bytes(s.encode('utf8'))
(R/'derivation.json').write_text(json.dumps({'schema':'rrp-geometry-native-repro-derivation-v1','parentHelperSHA256':sha(raw),'derivedHelperSHA256':sha(target.read_bytes()),'changes':['Exactly three already-frozen CPU source projects','Separate output directory cloud-geometry'],'compilationFlagsChanged':False,'nativeCodeChanged':False,'payloadExecutionEnabled':False},indent=2)+'\n')
