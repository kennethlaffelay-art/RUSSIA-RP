"""Freeze explicitly reviewed246 component, Android LAB and signed static evidence."""
from pathlib import Path
from datetime import datetime,timezone
import argparse,hashlib,json,re,os
def fs(p):
 text=str(p.absolute())
 return Path('\\\\?\\'+text)if os.name=='nt'and not text.startswith('\\\\?\\')else p
R=fs(Path(__file__).resolve().parent);W=R.parents[1].resolve();CACHE={}
BASE='f08bf434f1c454166a2da72baa3d41f581ca3bb86c5555541f943ed2d88a2b31'
CERT='464b211cf1e45291464d5cc8454a0e322e615b62744c47bf2a6cf533aa362939'
REQUIRED={'apk246-static-independent-qualification.json','graphics246-integration-independent-qualification.json','scene246-abi-independent-qualification.json','skin-normal-android-independent-qualification.json','skin-normal-independent-qualification.json'}

def location(value):
 p=Path(value);p=p if p.is_absolute()else W/p
 assert not p.is_symlink(),'Symlink binding refused'
 p=fs(p.resolve());assert p.is_relative_to(W)and p.is_file(),'Absent/outside workspace binding: '+str(p)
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
 baseline=W/'outputs/RUSSIA-RP-2.4.5.apk';assert sha_file(baseline)==BASE
 reports={};inputs={'baselineAPK':binding(baseline),'reviewedInputPins':binding(a.reviewed_inputs)}
 for profile,pin in reviewed['profiles'].items():
  p=R/('build/game/246-'+profile+'-build-report.json');d=json.loads(p.read_text('utf8'));reports[profile]=d;apk=location(d['candidate'])
  assert d['profile']==profile and d['versionCode']==100 and d['baseAPK_SHA256']==BASE
  assert sha_file(p)==pin['buildReportSHA256']and sha_file(apk)==pin['sha256']==d['apkSHA256']
  assert apk.stat().st_size==pin['bytes']==d['apkBytes']
  assert d['signatureV2Verified']and d['zipAlignment16KiBVerified']and d['certificateSHA256']==CERT
  assert d['allGameAndMPPreserved']and d['all15DEXPreserved']and d['allWinterUIPreserved']and d['cacheGeneration']==23
  expected={'AndroidManifest.xml'}|({f'lib/{abi}/librrpshadows.so'for abi in('armeabi-v7a','arm64-v8a')}if profile=='full'else set())
  assert set(d['modifiedEntries'])==expected and set(d['addedEntries'])=={'assets/render-upgrade-246/feature.json'}
  for path,pinsha in d['sourceSHA256'].items():assert sha_file(R/path)==pinsha,path
  inputs[profile+'APK']=binding(apk);inputs[profile+'BuildReceipt']=binding(p)
 scene=R/'build/scene-build-report.json';assert sha_file(scene)==reviewed['nativeBuildReportSHA256']
 sd=json.loads(scene.read_text('utf8'));native={n:r['sha256']for n,r in reports['full']['modifiedEntries'].items()if n.endswith('.so')}
 for abi in('armeabi-v7a','arm64-v8a'):
  assert native['lib/'+abi+'/librrpshadows.so']==sd['artifacts'][abi]['sha256']==sha_file(R/sd['artifacts'][abi]['file'])
 inputs['combinedNativeBuild']=binding(scene)
 cloud=R/'cloud-native/native246-windows-success.json';cp=json.loads(cloud.read_text('utf8'));assert cp['status']=='passed'and cp['sourceInputCount']==56 and cp['sourceSHA256']==sd['sourceSHA256'];assert all(cp['ABIs'][abi]['byteIdentical']and cp['ABIs'][abi]['actualSHA256']==sd['artifacts'][abi]['sha256']for abi in sd['artifacts']);inputs['independentCloudNativeRebuild']=binding(cloud)
 validations=[];seals={};bound=0
 for leaf,pin in sorted(reviewed['seals'].items()):
  p=R/'validation/qualification'/leaf;assert sha_file(p)==pin,'Canonical seal changed: '+leaf
  s=json.loads(p.read_text('utf8'));seals[leaf]=s
  assert (s['status']=='passed'or(leaf=='scene246-abi-independent-qualification.json'and s['status']=='passed-scoped-Android-noContext-and-publicES2-LAB')or(leaf=='skin-normal-independent-qualification.json'and s['status']=='passed-scoped-host-GPU-and-exact-source'))and all(s.get(k)for k in('scope','limits','sourceBinding','artifactBinding'))
  assert s.get('actualGame',False)is False and s.get('appInstallationVerified',False)is False
  bound+=verify_binding(s['sourceBinding'])+verify_binding(s['artifactBinding'])
  row={'name':leaf,'passed':True,'reportSHA256':pin,**{k:s[k]for k in('scope','limits','sourceBinding','artifactBinding')}}
  for key in('actualGame','actualES2Driver','actualAndroidDriver','androidNativeLoadVerified','appInstallationVerified','physicalPhone'):
   if key in s:row[key]=s[key]
  validations.append(row);inputs['canonical-'+leaf]=binding(p)
 own_source={fs(Path(__file__).resolve()).relative_to(W).as_posix():sha_file(__file__)}
 result={'schema':'rrp-render246-qa-v1','status':'passed','createdUTC':datetime.now(timezone.utc).isoformat(),
  'version':'2.4.6','versionCode':100,'qualificationType':'SKIN_NORMAL_EXACT_SOURCE_HOST_GPU_ANDROID_GLES2_ABI_SIGNED_STATIC',
  'baseAPK_SHA256':BASE,'profileAPKSHA256':{k:v['apkSHA256']for k,v in reports.items()},'nativeLibrarySHA256':native,
  'certificateSHA256':CERT,'inheritedGraphicsBothProfiles':['matte-fragment-lighting','prelit-lighting-delta','car-reflection-lighting','secondary-specular-coverage-v3'],
  'compatNativeBaselineVersion':'2.4.5','all15DEXPreserved':True,'allCachePreserved':True,'allWinterUIPreserved':True,'cacheGeneration':23,
  'appInstallationVerified':False,'compatInstallationVerified':False,'physicalARMGameVerified':False,'actualGameFrameVerified':False,
  'gameBridgeInstalled':False,'selectorCPUOptimizationBothProfiles':True,'skinCombinedNormalCorrectionFullOnly':True,'validations':validations,'verifiedSourceAndArtifactBindings':bound,'uniqueVerifiedFiles':len(CACHE),
  'sourceBinding':own_source,'artifactBinding':inputs,
  'qualificationScope':'Combined object and locally-constant blended-bone inverse transpose, conservative singular fallback, exact static program preservation and76secondary fingerprints. Independent host math/GPU/feedback plus actual Android GLES2 exact28skin programs, three-ABI JNI and signed APK payload verification; each of five seals retains its own scope.',
  'limits':['The full246 client was not installed or launched; no physicalARM phone, Game frame, production connection, actual model frequency or FPS result is claimed.', 'The correction is for locally constant skin weights. It does not account for spatial weight derivatives, remesh assets or rewrite bone animations.', 'Vertex arithmetic increases. Host DXBC instruction estimates are not mobile GPU timings or FPS.', 'Both profiles inherit the four244graphics components and245CPUselector optimization; only full includes the combined skin-normal correction. Compat retains exact FULL245native bytes.', 'Android uses isolated LAB packages and standalone software GLES2. TranslatedARM loading is not physicalARM graphics; ES3 is not qualified.', 'No new world/sky/headlight source, queue hook, shadow map, texture/model/cache replacement or native data transport is enabled by246.']}
 for p,(state,_)in CACHE.items():assert stamp(p)==state,'Verified input changed before freeze: '+str(p)
 with target.open('xb')as f:f.write((json.dumps(result,ensure_ascii=False,indent=2)+'\n').encode())
 print(json.dumps({'qa':binding(target),'validations':len(validations),'verifiedBindings':bound,'uniqueVerifiedFiles':len(CACHE)}))
if __name__=='__main__':main()
