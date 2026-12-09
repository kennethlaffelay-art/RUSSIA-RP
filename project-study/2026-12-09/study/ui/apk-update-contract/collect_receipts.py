"""Reuse exact existing signing/build qualification; never rehash APK bodies."""
from pathlib import Path
from datetime import datetime,timezone
import hashlib,json,re
OUT=Path(__file__).resolve().parent;W=OUT.parents[4]
def sha(b):return hashlib.sha256(b).hexdigest()
def pin(path):
 raw=path.read_bytes();return {'path':path.relative_to(W).as_posix(),'bytes':len(raw),'sha256':sha(raw)}
def main():
 qpath=W/'work/engine-late-20261208/validation/qualification/apk243-static-independent-qualification.json';q=json.loads(qpath.read_text('utf8'))
 profiles={}
 for name in('full','compat'):
  official={}
  for kind in('signature','badging','alignment','manifest'):
   key='officialToolLog-'+name+'.'+kind+'.txt';expected=q['artifactBinding'][key];path=W/expected['path'];actual=pin(path)
   assert actual['bytes']==expected['bytes']and actual['sha256']==expected['sha256'];official[kind]=actual
  reportPath=W/f'work/engine-late-20261208/build/game/243-{name}-build-report.json';build=json.loads(reportPath.read_text('utf8'))
  reportPin=pin(reportPath);expected=q['artifactBinding'][name+'BuilderReceipt'];assert reportPin['sha256']==expected['sha256']
  sig=(W/official['signature']['path']).read_text('utf8');fingerprint=re.search(r'Signer #1 certificate SHA-256 digest: ([0-9a-f]{64})',sig).group(1)
  assert fingerprint==build['certificateSHA256']==q['profiles'][name]['signature']['singleSignerSHA256']
  schemes={n:('Verified using '+n+' scheme')in sig and bool(re.search(r'Verified using '+re.escape(n)+r' scheme.*: true',sig))for n in('v1','v2','v3','v3.1','v4')}
  profiles[name]={'profile':name,'buildReceipt':reportPin,'officialToolLogs':official,
                  'expectedWholeAPKSHA256':build['apkSHA256'],'bytes':build['apkBytes'],'certificateSHA256':fingerprint,
                  'officialSignatureSchemes':schemes,'currentPassApksignerRerun':False,
                  'qualification':{k:v for k,v in q['profiles'][name].items()if k in('identity','all15DEXPreserved','allCacheAndUIEntriesPreserved','allGameMPAndRendererEntriesPreserved','cacheGeneration','modifiedEntries','removedEntries','appInstallationVerified','androidNativeLoadVerified')},
                  'wholeAPKRehashedThisPass':False}
 old=W/'work/unified-launch-20261206/client/public-proof/runtime-2.0.1.json';oldData=json.loads(old.read_text('utf8'))
 oldScope={'receipt':pin(old),'readableReceipt':pin(old.with_suffix('.md')),'versionCode':oldData['versionCode'],'expectedWholeAPKSHA256':oldData['apkSHA256'],
           'historicalInstallSuccess':oldData['installSuccess'],'physicalPhone':oldData['physicalPhone'],
           'actualPrimaryABI':oldData['actualPrimaryABI'],'gameRenderPass':oldData['gameRenderPass'],'preflight':oldData['preflight'],
           'scope':'Historical owned translated ARM32 test, not the user phone or a fresh current APK installation.'}
 report={'schema':'rrp-apk-update-existing-receipt-binding-v1','createdUTC':datetime.now(timezone.utc).isoformat(),'currentQualification':pin(qpath),
         'currentProfiles':profiles,'historical201':oldScope,
         'limits':['Only report/log files hashed; APK bodies are not newly hashed or signature-verified.',
                   'Existing official verification is bound to the exact expected full APK hashes by its qualification receipt.',
                   'Both current installation flags remain false; no actual device/package-install session inspected.']}
 (OUT/'receipt-bindings.json').write_text(json.dumps(report,indent=2,ensure_ascii=True)+'\n','utf8')
 print(json.dumps({'profiles':list(profiles),'schemes':{n:p['officialSignatureSchemes']for n,p in profiles.items()},'historical201Install':oldData['installSuccess'],'APKBodyRehashed':False}))
if __name__=='__main__':main()
