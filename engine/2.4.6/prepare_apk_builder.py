"""Derive246 packaging from the reviewed245 builder with bounded substitutions."""
from pathlib import Path
import ast,hashlib,json
R=Path(__file__).resolve().parent;P=R.parent/'engine-perf-20261209/build_apk.py'
def sha(b):return hashlib.sha256(b).hexdigest()
def main():
 raw=P.read_bytes();assert sha(raw)=='0fdfccbcf62feb0959394d559be50f8b67d54586c74d09bbecab91c59be231c1';s=raw.decode();changes=[]
 def replace(a,b,count):
  nonlocal s
  assert s.count(a)==count,(a,s.count(a),count);s=s.replace(a,b);changes.append({'old':a,'new':b,'count':count})
 replace('2.4.5','2.4.6',s.count('2.4.5'));replace('245','246',s.count('245'))
 replace('released 2.4.4','released 2.4.5',1);replace("BASE=WS/'outputs/RUSSIA-RP-2.4.4.apk'","BASE=WS/'outputs/RUSSIA-RP-2.4.5.apk'",1)
 replace("BASE_SHA='3bc8dba8a0b89bda86df9f20c20fadcd7459d9aac205bf0cd8842cd2d036f04d'","BASE_SHA='f08bf434f1c454166a2da72baa3d41f581ca3bb86c5555541f943ed2d88a2b31'",1)
 replace("attrs.get('versionName')=='2.4.4' and attrs.get('versionCode')==98","attrs.get('versionName')=='2.4.5' and attrs.get('versionCode')==99",1)
 replace("('versionCode',99,16)","('versionCode',100,16)",1);replace("'versionCode':99","'versionCode':100",2);replace("else 99 if n=='versionCode'","else 100 if n=='versionCode'",1)
 replace('BASE.stat().st_size==375250325','BASE.stat().st_size==375270889',1);replace('Released2.4.4 baseline changed','Released2.4.5 baseline changed',1)
 replace("'nativeFallbackTo244'","'nativeFallbackTo245'",1);replace("'selectorOptimizationEnabled':args.profile=='full'","'selectorOptimizationEnabled':True",1);replace("'selectorOptimizationFullOnly':True","'selectorOptimizationFullOnly':False",1)
 anchor="'physicalARMGameVerified':False,'appInstallationVerified':False}"
 replace(anchor,"'skinCombinedNormalCorrectionEnabled':args.profile=='full','skinCombinedNormalCorrectionFullOnly':True,'skinCorrectionScope':'Combined object and locally-constant bone-blend inverse transpose; conservative legacy fallback','increasedSkinVertexArithmetic':args.profile=='full',"+anchor,1)
 ast.parse(s);out=R/'build_apk.py'
 if out.exists():assert out.read_bytes()==s.encode(),'Existing candidate differs from exact derivation'
 else:out.write_bytes(s.encode())
 receipt={'schema':'rrp246-apk-builder-derivation-v1','parentPath':P.as_posix(),'parentSHA256':sha(raw),'candidateSHA256':sha(out.read_bytes()),'changes':changes,'nativeBuildSHA256':'50a0d12957dbd88b3694fcca0e932797756d9c2a106756e11b4f0d1d33450629','productionSigningKeyOrCertificateChanged':False,'cacheOrDEXChangesAllowed':False,'compatBase':'FULL2.4.5','skinCorrectionFullOnly':True,'physicalGameVerified':False}
 (R/'provenance/apk-builder-derivation.json').write_text(json.dumps(receipt,indent=2)+'\n');print(json.dumps({'builderSHA256':sha(out.read_bytes()),'substitutionRules':len(changes),'signatureUnchanged':True}))
if __name__=='__main__':main()
