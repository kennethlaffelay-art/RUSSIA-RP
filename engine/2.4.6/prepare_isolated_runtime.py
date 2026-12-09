"""Freeze exact245 native inputs and the two independently reviewed V3 changes."""
from pathlib import Path
import hashlib,json
R=Path(__file__).resolve().parent;OLD=R.parent/'engine-perf-20261209';A=R.parent/'engine-night-20261210/source-audit'
def sha(b):return hashlib.sha256(b).hexdigest()
def put(p,b):
 p.parent.mkdir(parents=True,exist_ok=True)
 if p.exists():assert p.read_bytes()==b,'Never overwrite another candidate: '+str(p)
 else:
  with p.open('xb')as f:f.write(b)
def main():
 raw=(OLD/'build/scene-build-report.json').read_bytes();assert sha(raw)=='1a245a0c5a206b80546e68d8d289c243f3d3a38ec9cdc616f28e8e4e5569b479';d=json.loads(raw);assert len(d['sourceSHA256'])==56
 changes={'normal_math/normal_adapter.cpp':('candidate-v3/normal_adapter.cpp','3a7d2fb6c9b6167008be754f3472cf3eeacb067a8cfd1bbc5ee733ed9b76e9e1'),'lighting/secondary-next/secondary_profiles.h':('candidate-v3/secondary_profiles.h','53421b6870704b10d2012a79cd789ddeecd45bc99dab4e07cf2d76e41b29f5da')};rows=[]
 for name,pin in d['sourceSHA256'].items():
  b=(OLD/name).read_bytes();assert sha(b)==pin
  if name in changes:
   path,expected=changes[name];b=(A/path).read_bytes();assert sha(b)==expected
  elif name=='materials/material_bridge.cpp':
   a=b'graphicsVersion\\\":\\\"2.4.5\\\"';z=b'graphicsVersion\\\":\\\"2.4.6\\\"';assert b.count(a)==1;b=b.replace(a,z)
  elif name=='build_scene.py':
   assert b.count(b'isolated245')==1;b=b.replace(b'isolated245',b'isolated246');a=b"'selectorCPUFastPathPresent':True";assert b.count(a)==1;b=b.replace(a,a+b",'skinCombinedNormalCorrectionPresent':True")
  put(R/name,b);rows.append({'path':name,'baselineSHA256':pin,'candidateSHA256':sha(b)})
 put(R/'toolchain/ndk.json',(OLD/'toolchain/ndk.json').read_bytes());put(R/'provenance/245-native-build-report.json',raw)
 for name,pin in(('baseline76-regeneration.json','418536eb07fb6bbba16824f47fd3230319bfed131420414610217403edc76e85'),('v3-primary28-equivalence.json','a55b027becde81831af67e1cf1f637b25932b554a58e7ba9bbbbec8ae8624e3f'),('skin-normal-gpu-v2.json','6499c91bd8e82616fb3c649728cb0da4673cf11ea01b297bb31b9e22dc24bab7')):
  b=(A/name).read_bytes();assert sha(b)==pin;put(R/'provenance'/name,b)
 result={'schema':'rrp246-isolated-runtime-transfer-v1','baseAPK_SHA256':'f08bf434f1c454166a2da72baa3d41f581ca3bb86c5555541f943ed2d88a2b31','sourceInputs':rows,'changedInputCount':sum(x['baselineSHA256']!=x['candidateSHA256']for x in rows),'oldStagesChanged':False,'worldPointProducerEnabled':False,'skinCorrectionScope':'Combined object and locally-constant blended-bone inverse transpose, conservative legacy fallback.','newUniformsOrVaryings':0};assert result['changedInputCount']==4
 put(R/'provenance/runtime-transfer.json',(json.dumps(result,indent=2)+'\n').encode());print(json.dumps({'nativeInputs':len(rows),'changed':4,'oldStagesChanged':False}))
if __name__=='__main__':main()
