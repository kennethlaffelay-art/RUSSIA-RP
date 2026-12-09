"""Derive2.4.5 packaging narrowly from the frozen2.4.4 builder; do not build."""
from pathlib import Path
import hashlib,json
ROOT=Path(__file__).resolve().parent
OLD=ROOT.parent/'engine-graphics-20261209'
PARENT_SHA='7e1f8fe8741ceb8cad9d5373f254e0787c7c7884a1ec79570372498dd52b41c9'
BASE_SHA='3bc8dba8a0b89bda86df9f20c20fadcd7459d9aac205bf0cd8842cd2d036f04d'
def sha(b):return hashlib.sha256(b).hexdigest()
def change(s,before,after,count=1):
 assert s.count(before)==count,'Builder semantic marker differs: '+before
 return s.replace(before,after)
def derive():
 raw=(OLD/'build_apk.py').read_bytes();assert sha(raw)==PARENT_SHA;s=raw.decode('utf8')
 # Dotted versions only. Numeric sizes, cache generation and decoder bounds
 # are changed below by exact semantic markers, never a global244 replacement.
 s=s.replace('2.4.4','2.4.5').replace('2.4.3','2.4.4')
 s=change(s,"BASE_SHA='b5c6f4ab04ee4e341cadcdb9c397a53315a3acdc10baf9f705470b56af1086ae'","BASE_SHA='"+BASE_SHA+"'")
 s=change(s,"attrs.get('versionCode')==97","attrs.get('versionCode')==98")
 s=change(s,"('versionCode',98,16)","('versionCode',99,16)")
 s=change(s,"'versionCode':98","'versionCode':99",2)
 s=change(s,"else 98 if n=='versionCode'","else 99 if n=='versionCode'")
 s=change(s,"BASE.stat().st_size==374865217","BASE.stat().st_size==375250325")
 for before,after in(('rrp-render-upgrade244-v1','rrp-render-upgrade245-v1'),('rrp-render244-apk-candidate-v1','rrp-render245-apk-candidate-v1'),('render-upgrade-244/feature.json','render-upgrade-245/feature.json'),('merged-244-','merged-245-'),("('244-'+args.profile","('245-'+args.profile"),('nativeFallbackTo243','nativeFallbackTo244')):s=change(s,before,after)
 for name in('newMattePerFragmentEnabled','newPrelitPerFragmentEnabled','newCarReflectionEnabled','newSecondarySpecularEnabled'):
  s=change(s,"'"+name+"':args.profile=='full'","'"+name+"':True")
 s=change(s,"'physicalARMGameVerified':False,'appInstallationVerified':False}","'selectorOptimizationEnabled':args.profile=='full','selectorOptimizationFullOnly':True,'physicalARMGameVerified':False,'appInstallationVerified':False}")
 assert "report['schema']=='rrp-morning-scene-build-v1'"in s
 assert "'nativeSamplerAdapterPresent':True"in s and "'gradientNumericPatchVersionsAccepted':True"in s and "'skinnedMultiDirectionalEnabled':True"in s
 assert "'cacheGeneration':23"in s and "'all15DEXPreserved':True"in s and '2.4.0'not in s
 compile(s,str(ROOT/'build_apk.py'),'exec');return s
def main():
 s=derive();target=ROOT/'build_apk.py'
 if target.exists():assert target.read_text('utf8')==s,'Never overwrite a changed builder'
 else:target.write_text(s,encoding='utf8',newline='\n')
 report={'schema':'rrp-render245-builder-derivation-v1','state':'inactive-no-APK-built-by-derivation','parentSHA256':PARENT_SHA,'builderSHA256':sha(target.read_bytes()),'baseAPK_SHA256':BASE_SHA,'baseAPKBytes':375250325,'baseVersion':'2.4.4','baseVersionCode':98,'version':'2.4.5','versionCode':99,'all15DEXPreserved':True,'cacheGeneration':23,'allFour244GraphicsFeaturesBothProfiles':True,'newSelectorOptimizationProfiles':'full-only','compatNative':'exact2.4.4-FULL','publicationPerformed':False}
 p=ROOT/'builder-derivation.json';text=json.dumps(report,indent=2)+'\n'
 if p.exists():assert p.read_text('utf8')==text,'Builder derivation receipt differs'
 else:p.write_text(text,'utf8')
 print(json.dumps(report))
if __name__=='__main__':main()
