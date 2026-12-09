"""Derive scoped246 static check from exact independently reviewed245 source."""
from pathlib import Path
import hashlib,json,re
R=Path(__file__).resolve().parents[2];W=R.parents[1];P=W/'work/engine-perf-20261209/validation/qualification/verify_apk245_static.py'
def sha(b):return hashlib.sha256(b).hexdigest()
def main():
 raw=P.read_bytes();assert sha(raw)=='f42b27630bc05bccc6656227d91d3dfc3fb6ed10347a1944c2cb808d5397d156';s=raw.decode();changes=[]
 def replace(a,b,count=None):
  nonlocal s
  if count is None:count=s.count(a)
  assert count>0 and s.count(a)==count,(a,s.count(a),count);s=s.replace(a,b);changes.append({'old':a,'new':b,'count':count})
 protected={m.group(0):'__FROZEN_PIN_'+chr(65+i)+'__'for i,m in enumerate(re.finditer(r'[0-9a-f]{64}',s))}
 for pin,marker in protected.items():s=s.replace(pin,marker)
 replace('2.4.5','2.4.6');replace('2.4.4','2.4.5');replace('245','246');replace('244','245')
 for pin,marker in protected.items():s=s.replace(marker,pin)
 replace('f08bf434f1c454166a2da72baa3d41f581ca3bb86c5555541f943ed2d88a2b31','0c3285bace6df8aaea4c70332acbb220e7942658b0aa5cabb59bbc39c31919c7',1)
 replace('2e849236a6847a33ff3afba368ee5878062f232850404954781e0e41702e3b55','526b7302ca1c04dd372e76e66f3435990ebb94ef62786055df3d644b64193948',1)
 replace('3bc8dba8a0b89bda86df9f20c20fadcd7459d9aac205bf0cd8842cd2d036f04d','f08bf434f1c454166a2da72baa3d41f581ca3bb86c5555541f943ed2d88a2b31',1)
 replace('375270889','375287357',1);replace('375250409','375270973',1)
 replace('1a245a0c5a206b80546e68d8d289c243f3d3a38ec9cdc616f28e8e4e5569b479','50a0d12957dbd88b3694fcca0e932797756d9c2a106756e11b4f0d1d33450629',1)
 replace("builder['versionCode']==99","builder['versionCode']==100",1);replace("'versionCode':99","'versionCode':100",1);replace("feature['versionCode']==99","feature['versionCode']==100",1);replace('code99','code100',1)
 replace("assert feature['selectorOptimizationEnabled']is(profile=='full')and feature['selectorOptimizationFullOnly']is True","assert feature['selectorOptimizationEnabled']is True and feature['selectorOptimizationFullOnly']is False\n            assert feature['skinCombinedNormalCorrectionEnabled']is(profile=='full')and feature['skinCombinedNormalCorrectionFullOnly']is True\n            assert feature['increasedSkinVertexArithmetic']is(profile=='full')\n            assert feature['skinCorrectionScope']=='Combined object and locally-constant bone-blend inverse transpose; conservative legacy fallback'",1)
 replace("base=audit_zip(BASE);base_identity,base_manifest=manifest('base245',BASE)","assert BASE.stat().st_size==375270889\n    base=audit_zip(BASE);base_identity,base_manifest=manifest('base245',BASE)\n    assert base_identity=={'package':'com.russiarp.client','versionCode':99,'versionName':'2.4.5'}",1)
 replace("'allGameMPAndRendererEntriesPreserved':True,'cacheGeneration':23,'sceneELF':libraries,","'allGameMPAndRendererEntriesPreserved':True,'cacheGeneration':23,'sceneELF':libraries,\n            'allFourPriorGraphicsFeaturesInherited':True,'selectorOptimizationInheritedBothProfiles':True,'skinCombinedNormalCorrectionEnabled':profile=='full','increasedSkinVertexArithmetic':profile=='full',",1)
 compile(s,'verify_apk246_static.py','exec');target=R/'validation/qualification/verify_apk246_static.py';assert not target.exists();target.write_bytes(s.encode());receipt={'schema':'rrp246-static-verifier-bounded-derivation-v1','parent':{'path':P.relative_to(W).as_posix(),'sha256':sha(raw)},'candidate':{'path':target.relative_to(W).as_posix(),'sha256':sha(target.read_bytes()),'bytes':target.stat().st_size},'changes':changes,'newScope':'PublishedFULL245 to246code100; compatnative exactFULL245; all4priorgraphicsandCPUoptbothprofiles; normalcorrectionandnewvertexcostfullonly.','AVDUsed':False,'SigningPerformed':False,'PrivateKeyRead':False,'APKDiskCopyCreated':False};out=R/'validation/apk246-static/verifier-derivation.json';assert not out.exists();out.write_text(json.dumps(receipt,indent=2)+'\n');print(json.dumps({'verifierSHA256':sha(target.read_bytes()),'rules':len(changes),'receiptSHA256':sha(out.read_bytes())}))
if __name__=='__main__':main()
