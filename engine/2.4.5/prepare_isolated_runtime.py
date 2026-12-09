"""Copy the exact244 native inputs and verified three selector replacements."""
from pathlib import Path
import hashlib,json
R=Path(__file__).resolve().parent;OLD=R.parent/'engine-graphics-20261209'
def sha(b):return hashlib.sha256(b).hexdigest()
def put(p,b):
 p.parent.mkdir(parents=True,exist_ok=True)
 if p.exists():assert p.read_bytes()==b,'Never overwrite another candidate: '+str(p)
 else:
  with p.open('xb')as f:f.write(b)
def main():
 report=(OLD/'build/scene-build-report.json').read_bytes();assert sha(report)=='314740203267724b963c6175b49b685d4fed4a2ca1e7e2cc4311389f50d3a217'
 d=json.loads(report);assert len(d['sourceSHA256'])==56
 pins={
  'lighting/matte-next/matte_transform.cpp':'74e10b75ff4d7a59edb800370be9978f49626f4bb3afcf4e773122d22b373230',
  'lighting/prelit-next/prelit_transform.cpp':'0db628c26adfacdc1b5c010baf4a2d9e2804ab242307f903f0a2ad800b61284c',
  'lighting/car-next/car_transform.cpp':'9cb81d35a8b33f4a22d79597c5f1d55dac3ca70b4d6cb9d96eb10c22bb5c6ebb'}
 rows=[]
 for name,pin in d['sourceSHA256'].items():
  p=OLD/name;b=p.read_bytes();assert sha(b)==pin
  if name in pins:
   b=(OLD/'research/selector-fastpath/drop-in'/name).read_bytes();assert sha(b)==pins[name]
  elif name=='materials/material_bridge.cpp':
   a=b'graphicsVersion\\\":\\\"2.4.4\\\"';z=b'graphicsVersion\\\":\\\"2.4.5\\\"'
   assert b.count(a)==1;b=b.replace(a,z)
  elif name=='build_scene.py':
   assert b.count(b'isolated244')==1;b=b.replace(b'isolated244',b'isolated245')
   a=b"'matteFragmentLightingPresent':True";assert b.count(a)==1;b=b.replace(a,a+b",'selectorCPUFastPathPresent':True")
  put(R/name,b);rows.append({'path':name,'baselineSHA256':pin,'candidateSHA256':sha(b)})
 put(R/'toolchain/ndk.json',(OLD/'toolchain/ndk.json').read_bytes())
 put(R/'provenance/244-native-build-report.json',report)
 transfer=(OLD/'research/selector-fastpath/drop-in/transfer-receipt.json').read_bytes();assert sha(transfer)=='0fabdbe96c722cc601882acad31b2f3574cb24c13811d09fde3b78df73605abd'
 put(R/'provenance/selector-transfer.json',transfer)
 result={'schema':'rrp245-isolated-runtime-transfer-v1','baseAPK_SHA256':'3bc8dba8a0b89bda86df9f20c20fadcd7459d9aac205bf0cd8842cd2d036f04d','sourceInputs':rows,'changedInputCount':sum(x['baselineSHA256']!=x['candidateSHA256']for x in rows),'oldStageChanged':False,'worldPointProducerEnabled':False}
 assert result['changedInputCount']==5
 put(R/'provenance/runtime-transfer.json',(json.dumps(result,indent=2)+'\n').encode())
 print(json.dumps({'nativeInputs':len(rows),'changed':result['changedInputCount'],'oldStagesChanged':False}))
if __name__=='__main__':main()
