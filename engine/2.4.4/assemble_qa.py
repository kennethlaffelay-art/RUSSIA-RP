"""Freeze explicitly reviewed 244 component, Android LAB and signed static evidence."""
from pathlib import Path
from datetime import datetime,timezone
import argparse,hashlib,json,re
R=Path(__file__).resolve().parent;W=R.parents[1].resolve();CACHE={}
BASE='b5c6f4ab04ee4e341cadcdb9c397a53315a3acdc10baf9f705470b56af1086ae'
CERT='464b211cf1e45291464d5cc8454a0e322e615b62744c47bf2a6cf533aa362939'
REQUIRED={'matte-component-independent-qualification.json','prelit-component-independent-qualification.json',
 'car-component-independent-qualification.json','secondary-specular-component-independent-qualification.json',
 'graphics-integration-independent-qualification.json','scene244-abi-independent-qualification.json',
 'apk244-static-independent-qualification.json','material-activation-independent-qualification.json'}

def location(value):
 p=Path(value);p=p if p.is_absolute()else W/p
 assert not p.is_symlink(),'Symlink binding refused'
 p=p.resolve();assert p.is_relative_to(W)and p.is_file(),'Absent/outside workspace binding: '+str(p)
 return p

def stamp(p):
 s=p.stat();return s.st_size,s.st_mtime_ns,s.st_ctime_ns

def sha_file(value):
 p=location(value);state=stamp(p)
 if p in CACHE:
  assert CACHE[p][0]==state,'Previously verified input changed: '+str(p)
  return CACHE[p][1]
 h=hashlib.sha256()
 with p.open('rb')as f:
  for b in iter(lambda:f.read(1048576),b''):h.update(b)
 assert stamp(p)==state,'Hash input raced'
 CACHE[p]=(state,h.hexdigest());return h.hexdigest()

def binding(value):
 p=location(value);return {'path':p.relative_to(W).as_posix(),'sha256':sha_file(p),'bytes':p.stat().st_size}

def verify_binding(value):
 count=0
 if isinstance(value,dict):
  if isinstance(value.get('path'),str)and isinstance(value.get('sha256'),str):
   p=location(value['path']);assert re.fullmatch('[0-9a-f]{64}',value['sha256'])and sha_file(p)==value['sha256'],'Artifact binding changed: '+str(p)
   if 'bytes'in value:assert p.stat().st_size==value['bytes']
   count+=1
  for key,item in value.items():
   if isinstance(key,str)and key.replace('\\','/').startswith(('work/','outputs/'))and isinstance(item,str)and re.fullmatch('[0-9a-f]{64}',item):
    assert sha_file(key)==item,'Source binding changed: '+key
    count+=1
   elif isinstance(item,(dict,list)):count+=verify_binding(item)
 elif isinstance(value,list):
  for item in value:count+=verify_binding(item)
 return count

def main():
 ap=argparse.ArgumentParser(description=__doc__);ap.add_argument('--reviewed-inputs',type=Path,required=True);a=ap.parse_args()
 reviewed=json.loads(a.reviewed_inputs.read_text('utf8'));assert set(reviewed['seals'])==REQUIRED
 assert set(reviewed['profiles'])=={'full','compat'}and reviewed['reviewComplete']is True
 target=R/'qa.json';assert not target.exists(),'Never replace frozen QA'
 baseline=W/'outputs/RUSSIA-RP-2.4.3.apk';assert sha_file(baseline)==BASE
 reports={};inputs={'baselineAPK':binding(baseline),'reviewedInputPins':binding(a.reviewed_inputs)}
 for profile,pin in reviewed['profiles'].items():
  p=R/('build/game/244-'+profile+'-build-report.json');d=json.loads(p.read_text('utf8'));reports[profile]=d;apk=location(d['candidate'])
  assert d['profile']==profile and d['versionCode']==98 and d['baseAPK_SHA256']==BASE
  assert sha_file(p)==pin['buildReportSHA256']and sha_file(apk)==pin['sha256']==d['apkSHA256']
  assert apk.stat().st_size==pin['bytes']==d['apkBytes']
  assert d['signatureV2Verified']and d['zipAlignment16KiBVerified']and d['certificateSHA256']==CERT
  assert d['allGameAndMPPreserved']and d['all15DEXPreserved']and d['allWinterUIPreserved']and d['cacheGeneration']==23
  expected={'AndroidManifest.xml'}|({f'lib/{abi}/librrpshadows.so'for abi in('armeabi-v7a','arm64-v8a')}if profile=='full'else set())
  assert set(d['modifiedEntries'])==expected and set(d['addedEntries'])=={'assets/render-upgrade-244/feature.json'}
  for path,pinsha in d['sourceSHA256'].items():assert sha_file(R/path)==pinsha,path
  inputs[profile+'APK']=binding(apk);inputs[profile+'BuildReceipt']=binding(p)
 scene=R/'build/scene-build-report.json';assert sha_file(scene)==reviewed['nativeBuildReportSHA256']
 sd=json.loads(scene.read_text('utf8'));native={n:r['sha256']for n,r in reports['full']['modifiedEntries'].items()if n.endswith('.so')}
 for abi in('armeabi-v7a','arm64-v8a'):
  assert native['lib/'+abi+'/librrpshadows.so']==sd['artifacts'][abi]['sha256']==sha_file(R/sd['artifacts'][abi]['file'])
 inputs['combinedNativeBuild']=binding(scene)
 validations=[];seals={};bound=0
 for leaf,pin in sorted(reviewed['seals'].items()):
  p=R/'validation/qualification'/leaf;assert sha_file(p)==pin,'Canonical seal changed: '+leaf
  s=json.loads(p.read_text('utf8'));seals[leaf]=s
  assert s['status']=='passed'and all(s.get(k)for k in('scope','limits','sourceBinding','artifactBinding'))
  assert s.get('actualGame',False)is False and s.get('appInstallationVerified',False)is False
  bound+=verify_binding(s['sourceBinding'])+verify_binding(s['artifactBinding'])
  row={'name':leaf,'passed':True,'reportSHA256':pin,**{k:s[k]for k in('scope','limits','sourceBinding','artifactBinding')}}
  for key in('actualGame','actualES2Driver','actualAndroidDriver','androidNativeLoadVerified','appInstallationVerified','physicalPhone'):
   if key in s:row[key]=s[key]
  validations.append(row);inputs['canonical-'+leaf]=binding(p)
 own_source={Path(__file__).resolve().relative_to(W).as_posix():sha_file(__file__)}
 result={'schema':'rrp-render244-qa-v1','status':'passed','createdUTC':datetime.now(timezone.utc).isoformat(),
  'version':'2.4.4','versionCode':98,'qualificationType':'COMPONENT_ANDROID_LAB_AND_SIGNED_STATIC',
  'baseAPK_SHA256':BASE,'profileAPKSHA256':{k:v['apkSHA256']for k,v in reports.items()},'nativeLibrarySHA256':native,
  'certificateSHA256':CERT,'newComponentsFullOnly':['matte-fragment-lighting','prelit-lighting-delta','car-reflection-lighting','secondary-specular-coverage-v3'],
  'compatNativeBaselineVersion':'2.4.3','all15DEXPreserved':True,'allCachePreserved':True,'allWinterUIPreserved':True,'cacheGeneration':23,
  'appInstallationVerified':False,'compatInstallationVerified':False,'physicalARMGameVerified':False,'actualGameFrameVerified':False,
  'gameBridgeInstalled':False,'validations':validations,'verifiedSourceAndArtifactBindings':bound,'uniqueVerifiedFiles':len(CACHE),
  'sourceBinding':own_source,'artifactBinding':inputs,
  'qualificationScope':'Four source-bound material components with independent host GLES3 pixel oracles; combined wrapper lifecycle on the Android LAB software GLES2 driver; three-ABI native/JNI LAB loading; finite actual Game/MP producer/caller proof; official signed APK preservation checks. Individual seals define the exact executed scope.',
  'limits':['The full244 client was not installed or launched; no physical ARM phone, production connection, Game frame, real material frequency or FPS result is claimed.',
   'Android LAB uses a separate package and software SwiftShader GLES2; translated ARM native/JNI load is not physical ARM GPU execution. ES3 was unavailable on that Android context.',
   'Pure component pixel oracles use host Intel ANGLE GLES3. Integrated Android tests and scalar/image oracles provide distinct evidence.',
   'Native producer emulation uses bounded VM/stubs. Actual loader hook installation, live caller activation, cache warmup and concurrent foreign module mutation remain outside that proof.',
   'Existing directional light uniforms are reused. No new positional headlights, spotlight transport, shadow-map renderer, texture/vehicle/skin/cache rewrite is introduced.',
   'Shader matching is conservative and falls back on unknown families or insufficient capabilities. No universal scene quality/performance guarantee is made.',
   'Compat retains released243 native libraries; only full contains the four new material components.']}
 for p,(state,_)in CACHE.items():assert stamp(p)==state,'Verified input changed before freeze: '+str(p)
 with target.open('xb')as f:f.write((json.dumps(result,ensure_ascii=False,indent=2)+'\n').encode())
 print(json.dumps({'qa':binding(target),'validations':len(validations),'verifiedBindings':bound,'uniqueVerifiedFiles':len(CACHE)}))
if __name__=='__main__':main()
