"""Derive inactive246 release tools from exact reviewed245 parents."""
from pathlib import Path
import hashlib,json,re
R=Path(__file__).resolve().parent;P=R.parent/'engine-perf-20261209/release-tools';D=R/'release-tools'
BASE='f08bf434f1c454166a2da72baa3d41f581ca3bb86c5555541f943ed2d88a2b31'
OLD_BASE='3bc8dba8a0b89bda86df9f20c20fadcd7459d9aac205bf0cd8842cd2d036f04d'
PINS={'reconstruct_release.py':'888bc7dd217092419cfb33a6300932bc5dc1774296357bf0bbb032b55779c0f1','prepare_publication.py':'446b99f171f84e46ed3a62199db1ce68bc5b1da8d20594a6e9a61fb941975e95','create_capsules.py':'21978e71a48251ead8b213a62e1e2fc5aa0b62a41087b4eb155375b0d6f0b174','publish.template.yml':'1f769f2049ff7f82820980141e53a19da4b39213ddd2826fc3d83e723ee28b7c'}
EVIDENCE={'skin-normal-independent-qualification.json','skin-normal-android-independent-qualification.json','graphics246-integration-independent-qualification.json','scene246-abi-independent-qualification.json','apk246-static-independent-qualification.json'}
def sha(b):return hashlib.sha256(b).hexdigest()
def once(s,a,b,n=1):assert s.count(a)==n,(a,s.count(a),n);return s.replace(a,b)
def semantic_versions(s):
 # Version tokens must never edit an embedded SHA whose digits include245.
 pins={m.group(0):'__FROZEN_PIN_'+chr(65+i)+'__'for i,m in enumerate(re.finditer(r'(?<![0-9a-f])(?:[0-9a-f]{64}|[0-9a-f]{40})(?![0-9a-f])',s))}
 for pin,marker in pins.items():s=s.replace(pin,marker)
 s=s.replace('2.4.5','2.4.6').replace('2.4.4','2.4.5').replace('245','246').replace('244','245')
 for pin,marker in pins.items():s=s.replace(marker,pin)
 s=s.replace(OLD_BASE,BASE).replace('375250325','375270889')
 s=s.replace("'versionCode']==99","'versionCode']==100").replace("'versionCode':99","'versionCode':100")
 return s
def derive(name):
 raw=(P/name).read_bytes();assert sha(raw)==PINS[name],'Reviewed245parent changed: '+name;s=semantic_versions(raw.decode())
 if name=='reconstruct_release.py':
  s=re.sub(r'^REQUIRED_EVIDENCE=.*$','REQUIRED_EVIDENCE=frozenset('+repr(sorted(EVIDENCE))+')',s,flags=re.M)
  s=once(s,"require(feature['selectorOptimizationEnabled']is(profile=='full')and feature['selectorOptimizationFullOnly']is True,'246 selector optimization profile differs')","require(feature['selectorOptimizationEnabled']is True and feature['selectorOptimizationFullOnly']is False,'246 inherited selector optimization differs')\n  require(feature['skinCombinedNormalCorrectionEnabled']is(profile=='full')and feature['skinCombinedNormalCorrectionFullOnly']is True and feature['increasedSkinVertexArithmetic']is(profile=='full'),'246 skin normal/cost profile differs')\n  require(feature['nativeFallbackTo245']is(profile=='compat')and feature['newPointSpotLights']is False and feature['worldBeforeHUDHookEnabled']is False,'246 native fallback/new transport profile differs')\n  require(feature['skinCorrectionScope']=='Combined object and locally-constant bone-blend inverse transpose; conservative legacy fallback','246 correction scope differs')")
 elif name=='prepare_publication.py':
  s=re.sub(r'^REQUIRED_EVIDENCE=.*$','REQUIRED_EVIDENCE=set('+repr(sorted(EVIDENCE))+')',s,flags=re.M)
  s=once(s,'Exactly the five current246 selector/byte-equivalence/integration/ABI/static seals are required','Exactly the five current246 skin math/Android/integration/ABI/static seals are required')
 elif name=='publish.template.yml':
  s=once(s,'codex/engine-perf-20261209','codex/engine-night-20261210',2)
  s=once(s,'оптимизация выбора шейдеров','корректное освещение деформируемых скинов')
 if name.endswith('.py'):compile(s,str(D/name),'exec')
 return s.encode()
def main():
 D.mkdir(parents=True,exist_ok=True);rows={}
 for name in PINS:
  b=derive(name);p=D/name
  if p.exists():assert p.read_bytes()==b,'Never overwrite changed246tool: '+name
  else:p.write_bytes(b)
  rows[name]={'sha256':sha(b),'bytes':len(b),'parentSHA256':PINS[name]}
 decoder=(D/'reconstruct_release.py').read_text('utf8');prepare=(D/'prepare_publication.py').read_text('utf8');capsule=(D/'create_capsules.py').read_text('utf8');workflow=(D/'publish.template.yml').read_text('utf8')
 assert 'PENDING_FROZEN'in decoder and decoder.count('len(EXPECTED_EVIDENCE)==5')==2
 assert all(n in decoder and n in prepare for n in EVIDENCE)
 assert "RESOURCE_REFERENCE={'release':'russia-rp-v2.4.0'"in decoder and 'releases/download/russia-rp-v2.4.0/resources-'in decoder
 assert 'BASE_BYTES=375270889'in decoder and BASE in decoder and "'schema']=='rrp-render246-qa-v1'"in decoder
 assert "q['appInstallationVerified']is False"in decoder and "feature['skinCombinedNormalCorrectionEnabled']is(profile=='full')"in decoder
 assert '524288'in capsule and "'-9'"in capsule and "'-19'"not in capsule and '--memory=512MB'in capsule and 'target.read_bytes()'not in capsule and 'base.read_bytes()'not in capsule
 assert 'russia-rp-v2.4.5 --repo'in workflow and 'russia-rp-v2.4.6'in workflow and '--clobber'not in workflow and '--force'not in workflow
 assert 'if e.code!=404:raise'in workflow and 'gh api --method POST'in workflow and 'gh release create --verify-tag'in workflow and "obj['sha']==os.environ['GITHUB_SHA']"in workflow
 report={'schema':'rrp-render246-tools-derivation-v1','state':'inactive-final-bindings-pending','tools':rows,'parentStage':'engine-perf-20261209','baseVersion':'2.4.5-FULL','baseAPK_SHA256':BASE,'baseAPKBytes':375270889,'version':'2.4.6','versionCode':100,'sourcePrefix':'engine/2.4.6','branch':'codex/engine-night-20261210','tag':'russia-rp-v2.4.6','requiredEvidence':sorted(EVIDENCE),'allFourPriorGraphicsFeaturesBothProfiles':True,'selectorOptimizationBothProfiles':True,'skinCombinedNormalCorrectionProfiles':'full-only','compatNative':'exact2.4.5-FULL','appInstallationVerified':False,'publicationPerformed':False,'capsulesCreated':False,'stagingCreated':False,'oldStagesModified':False,'compressionLevel':9,'compressedFrameMaximumBytes':32*1024**2,'decoderMaximumWindowBytes':512*1024**2,'generatorSHA256':sha(Path(__file__).read_bytes())};p=D/'derivation-report.json';b=(json.dumps(report,indent=2)+'\n').encode()
 if p.exists():assert p.read_bytes()==b,'Never overwrite differing246derivationreceipt'
 else:p.write_bytes(b)
 print(json.dumps({'tools':4,'state':report['state'],'derivationSHA256':sha(b),'pins':rows}))
if __name__=='__main__':main()
