"""Preserve a cross-driver partial qualification; do not relabel host failure."""
from pathlib import Path
from datetime import datetime,timezone
import hashlib,importlib.util,json
R=Path(__file__).resolve().parent;L=R.parent;W=L.parents[2]
def sha(b):return hashlib.sha256(b).hexdigest()
def bind(p):b=p.read_bytes();return {'path':p.relative_to(W).as_posix(),'bytes':len(b),'sha256':sha(b)}
def load(p,pin):b=p.read_bytes();assert sha(b)==pin;return json.loads(b)
def main():
 manifest=L/'spot-prototype-v5-manifest.json';m=load(manifest,'8c4084908d21c26d550061b502f768442f9a9aba366b649035ed2f3b813c73c1')
 host_path=R/'host-narrow-v5.json';host=load(host_path,'a72e813c802eda9850137f1e7d5c40cf901224d371850a6ad4bf0010df1d9389')
 android_path=R/'android/result-6e4534da313f/execution-receipt.json';receipt=load(android_path,'68f8ddf82bae04e1195d47472f17f556b5b4168ce6615d269c7547185a9fed0a');actual_path=android_path.parent/'report.json';actual=json.loads(actual_path.read_bytes());assert sha(actual_path.read_bytes())==receipt['reportSHA256']
 build_path=R/'android/build-report.json';build=load(build_path,'9b419b95376cc0fc4e2181931ee7359c90661d15042005507e8854505e6c997b');assert receipt['buildReceiptSHA256']==sha(build_path.read_bytes())
 assert host['V5passed']is False and len(host['failures'])==9 and receipt['status']=='passed'and actual['passed']and actual['V4OriginNarrowFailures']==120 and actual['V5OriginNarrowFailures']==actual['V5TranslatedFailures']==0
 assert actual['RGBToleranceByte']==host['RGBToleranceByte']==3 and actual['alphaToleranceByte']==host['alphaOracleToleranceByte']==1.1
 helper=R/'test_v5_host.py';spec=importlib.util.spec_from_file_location('rrp_precision_review_reference',helper);ref=importlib.util.module_from_spec(spec);spec.loader.exec_module(ref);cases=ref.cases();origin4=origin5=0.;translations=[]
 for profile in host['profiles']:
  for i,row in enumerate(profile['cases']):
   c=cases[i];translated=any(c.get('translation',[0,0,0]));origin=bool(c.get('narrow')and not translated and not c.get('nativeExact')and c['name']!='AlphaModulate-zero')
   if origin:origin4=max(origin4,row['V4RGBErrorByte']);origin5=max(origin5,row['V5RGBErrorByte'])
   if translated and row['V5RGBErrorByte']>3:translations.append({'flags':profile['flags'],'quality':profile['quality'],'caseIndex':i,'translation':c['translation'],'V4':row['V4RGBErrorByte'],'V5':row['V5RGBErrorByte']})
 assert origin4<=3 and origin5<=3 and len(translations)==9
 pins={};structural=[]
 for profile in m['profiles']:
  data={}
  for kind in('parentV4','candidate'):
   data[kind]={}
   for stage in('vertex','fragment'):
    b=profile[kind][stage];p=W/b['path'];raw=p.read_bytes();assert len(raw)==b['bytes']and sha(raw)==b['sha256'];pins[b['path']]=b['sha256'];data[kind][stage]=raw
  assert data['candidate']['vertex']==data['parentV4']['vertex'];raw=data['candidate']['fragment'];a=b'rrpH_Axis/=sqrt(dot(rrpH_Axis,rrpH_Axis));';b=b'dot(-rrpW_To/sqrt(rrpW_D2),rrpH_Axis)';assert raw.count(a)==raw.count(b)==3
  restored=raw.replace(a,b'rrpH_Axis*=inversesqrt(dot(rrpH_Axis,rrpH_Axis));').replace(b,b'dot(-rrpW_To*inversesqrt(rrpW_D2),rrpH_Axis)');assert restored==data['parentV4']['fragment']
  structural.append({'flags':profile['flags'],'quality':profile['quality'],'vertexByteExact':True,'exactAxisNormalizationEdits':3,'exactSpotDirectionEdits':3,'restoredV4FragmentByteExact':True})
 for report in(host,build):
  for name,pin in report['sourceBinding'].items():assert sha((W/name).read_bytes())==pin;assert name not in pins or pins[name]==pin;pins[name]=pin
 for p in(Path(__file__).resolve(),manifest,R/'android/run_fixture.py',W/'work/engine-night-20261210/android-lab/lab_common.py'):pins[p.relative_to(W).as_posix()]=sha(p.read_bytes())
 assert receipt['sourceSHA256']==sha((R/'android/run_fixture.py').read_bytes())and receipt['helperSHA256']==sha((W/'work/engine-night-20261210/android-lab/lab_common.py').read_bytes())
 report={'schema':'rrp-spot-V5-cross-driver-precision-review-v1','createdUTC':datetime.now(timezone.utc).isoformat(),'status':'PARTIAL-Android-pass-host-large-coordinate-fail','globalQualificationPassed':False,'runtimeEnabled':False,'productionActivationApproved':False,'sourceBinding':dict(sorted(pins.items())),'manifest':bind(manifest),'structuralProof':structural,'host':{'receipt':bind(host_path),'fullMatrixPassed':False,'profiles':12,'casesPerProfile':52,'originNarrowV4MaxErrorByte':origin4,'originNarrowV5MaxErrorByte':origin5,'originNarrowV4FailureObserved':False,'largeCoordinateFailureRows':translations,'nativeRGBAExactChecks':host['nativeRGBAExactChecks'],'V4MaskZeroRGBAExactChecks':host['V4MaskZeroPointRGBAExactChecks'],'driver':host['renderer'],'GLVersion':host['actualGLVersion']},'Android':{'receipt':bind(android_path),'rawReport':bind(actual_path),'build':bind(build_path),'matrixPassed':True,'sameDriverV4ToV5Contrast':True,'draws':actual['draws'],'checks':actual['checks'],'scalarChannelComparisons':actual['channelComparisons'],'V4OriginNarrowFailures':120,'V5OriginNarrowFailures':0,'V4OriginNarrowMaxErrorByte':actual['V4OriginNarrowMaxErrorByte'],'V5OriginNarrowMaxErrorByte':actual['V5OriginNarrowMaxErrorByte'],'nativeRGBAExactChecks':actual['nativeRGBAExactChecks'],'V4MaskZeroRGBAExactChecks':actual['V4MaskZeroRGBAExactChecks'],'driver':actual['renderer'],'GLVersion':actual['actualGLVersion'],'ownedContextClosed':actual['ownedContextClosed'],'APKOrActivityOrUserAVDTouched':False},'thresholdsUnchanged':{'RGBByte':3.,'alphaByte':1.1},'limits':['V5 fixes the observed Android SwiftShader inverse-square-root cone precision error on the exact same matrix/driver/thresholds.','IntelANGLE origin narrow cases pass for both V4 and V5; its V4NarrowFailureObserved flag in the original host report includes translated cases and must not be presented as an origin rsqrt failure.','Nine IntelANGLE large-coordinate narrow/mixed-slot rows still fail for BOTH V4 and V5. They remain failed, not removed/rescaled or silently declared camera-relative.','World interpolation precision diagnosis belongs to a separate research directory; this review does not pre-approve any V6 fix.','Only the exact V5spot axis/direction normalization changes are qualified here. Point Lambert, radius, alpha, texture/fog and fixed metadata remain unchanged by structural proof; mask0 exactness is observed on both drivers.','No live producer/native RQ/physical ARM Game performance, general arbitrary world coordinates or production rollout is qualified.']}
 p=R/'v5-cross-driver-precision-review.json';assert not p.exists();p.write_text(json.dumps(report,indent=2)+'\n');print(json.dumps({'reportSHA256':sha(p.read_bytes()),'status':report['status'],'hostOriginMaxV4':origin4,'hostOriginMaxV5':origin5,'sourceFiles':len(pins),'translatedFailureRows':len(translations)}))
if __name__=='__main__':main()
