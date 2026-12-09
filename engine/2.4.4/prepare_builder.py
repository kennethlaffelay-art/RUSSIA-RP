"""Derive inactive2.4.4 packaging from the pinned2.4.3 builder, without building."""
from pathlib import Path
import hashlib,json
ROOT=Path(__file__).resolve().parent
OLD=ROOT.parent/'engine-late-20261208'
PARENT_SHA='59eb5e93ab6690d179f47fc4b8b7290632931b26430ed8320e2a2770f58c6b6b'
BASE_SHA='b5c6f4ab04ee4e341cadcdb9c397a53315a3acdc10baf9f705470b56af1086ae'
def sha(b):return hashlib.sha256(b).hexdigest()
def change(s,before,after,count=1):
 assert s.count(before)==count,'Builder semantic marker differs: '+before
 return s.replace(before,after)
def derive():
 raw=(OLD/'build_apk.py').read_bytes();assert sha(raw)==PARENT_SHA
 s=raw.decode('utf8')
 # Exact dotted version strings are semantic identifiers, never naked digits.
 s=s.replace('2.4.3','2.4.4').replace('2.4.2','2.4.3')
 s=change(s,"BASE_SHA='bfa73b587658a8cba06c7b3a04941eb5733e013d3c426555ac14fe9a4ff7770f'","BASE_SHA='"+BASE_SHA+"'")
 s=change(s,"('versionCode',97,16)","('versionCode',98,16)")
 s=change(s,"'versionCode':97","'versionCode':98",2)
 s=change(s,"else 97 if n=='versionCode'","else 98 if n=='versionCode'")
 s=change(s,"attrs.get('versionCode')==96","attrs.get('versionCode')==97")
 for before,after in(('rrp-late-scene-build-v1','rrp-morning-scene-build-v1'),('rrp-render-upgrade243-v1','rrp-render-upgrade244-v1'),('rrp-render243-apk-candidate-v1','rrp-render244-apk-candidate-v1'),('render-upgrade-243/feature.json','render-upgrade-244/feature.json'),('merged-243-','merged-244-'),("('243-'+args.profile", "('244-'+args.profile"),('nativeFallbackTo242','nativeFallbackTo243')):
  s=change(s,before,after)
 s=change(s,"'nativeSamplerAdapterPresent':args.profile=='full'","'nativeSamplerAdapterPresent':True")
 s=change(s,"'anisotropyOwnRequestCap':4 if args.profile=='full' else None","'anisotropyOwnRequestCap':4")
 s=change(s,"'gradientNumericPatchVersionsAccepted':args.profile=='full'","'gradientNumericPatchVersionsAccepted':True")
 feature="'matteQualifiedProfiles':96,'prelitQualifiedProfiles':96,'carQualifiedProfiles':24,'secondarySpecularQualifiedProfiles':76,'newMattePerFragmentEnabled':args.profile=='full','newPrelitPerFragmentEnabled':args.profile=='full','newCarReflectionEnabled':args.profile=='full','newSecondarySpecularEnabled':args.profile=='full',"
 s=change(s,"'physicalARMGameVerified':False}",feature+"'physicalARMGameVerified':False,'appInstallationVerified':False}")
 s=change(s,"'physicalARMGameVerified':False,'publicationApproved':False","'physicalARMGameVerified':False,'appInstallationVerified':False,'publicationApproved':False")
 s=change(s,"require(sha(BASE)==BASE_SHA,'Released2.4.3 baseline changed')","require(BASE.stat().st_size==374865217 and sha(BASE)==BASE_SHA,'Released2.4.3 baseline changed')")
 assert "'cacheGeneration':23"in s and "'all15DEXPreserved':True"in s
 assert '524288'not in s and '2.4.0'not in s  # No inherited cache URL is rewritten by packaging.
 compile(s,str(ROOT/'build_apk.py'),'exec')
 return s
def main():
 s=derive();target=ROOT/'build_apk.py'
 if target.exists():assert target.read_text('utf8')==s,'Never overwrite a changed builder'
 else:target.write_text(s,encoding='utf8',newline='\n')
 report={'schema':'rrp-render244-builder-derivation-v1','state':'inactive-no-APK-built','parentSHA256':PARENT_SHA,'builderSHA256':sha(target.read_bytes()),'baseAPK_SHA256':BASE_SHA,'baseAPKBytes':374865217,'baseVersion':'2.4.3','baseVersionCode':97,'version':'2.4.4','versionCode':98,'all15DEXPreserved':True,'cacheGeneration':23,'newFeatureProfiles':'full-only','compatNative':'exact2.4.3','publicationPerformed':False}
 p=ROOT/'builder-derivation.json';text=json.dumps(report,indent=2)+'\n'
 if p.exists():assert p.read_text('utf8')==text,'Builder derivation receipt differs'
 else:p.write_text(text,'utf8')
 print(json.dumps(report))
if __name__=='__main__':main()
