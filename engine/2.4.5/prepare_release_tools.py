"""Derive inactive245 recovery/publication tools from exact frozen244 tools."""
from pathlib import Path
import hashlib,json,re
ROOT=Path(__file__).resolve().parent;OLD=ROOT.parent/'engine-graphics-20261209/release-tools';DEST=ROOT/'release-tools'
BASE='3bc8dba8a0b89bda86df9f20c20fadcd7459d9aac205bf0cd8842cd2d036f04d'
PARENT_BASE='b5c6f4ab04ee4e341cadcdb9c397a53315a3acdc10baf9f705470b56af1086ae'
PINS={'reconstruct_release.py':'638ed13eac8a459b91bd734b3c0d91d4a03c4894806f35f5eb381b55b80b90db','prepare_publication.py':'0c3355f7b8c4c4c0ba4229fca4da4491998da7506c139dc7920d2e90adc807b5','create_capsules.py':'80f9c9b89bc4e45a58729b3e33b51fc96eec5f51f2ebf42d45abe2976e776188','publish.template.yml':'fbebfa7dee4420d31b6b1cc475409ecbd9469ea39b13d857270d916a411a48c6'}
EVIDENCE={'selector-optimization-independent-qualification.json','shader-byte-equivalence-independent-qualification.json','graphics245-integration-independent-qualification.json','scene245-abi-independent-qualification.json','apk245-static-independent-qualification.json'}
def sha(b):return hashlib.sha256(b).hexdigest()
def once(s,a,b,count=1):
 assert s.count(a)==count,'Release semantic marker differs: '+a
 return s.replace(a,b)
def semantic_versions(s):
 s=s.replace('2.4.4','2.4.5').replace('2.4.3','2.4.4')
 for a,b in(('rrp-render244','rrp-render245'),('rrp_release244_validator','rrp_release245_validator'),('rrp-render-upgrade244','rrp-render-upgrade245'),('render-upgrade-244/','render-upgrade-245/'),('publish-render-244.yml','publish-render-245.yml'),('russia-rp-render-244','russia-rp-render-245'),('244-full-build-report.json','245-full-build-report.json'),('244-compat-build-report.json','245-compat-build-report.json'),('RELEASE-244.txt','RELEASE-245.txt')):s=s.replace(a,b)
 s=s.replace("'versionCode']==98","'versionCode']==99").replace("'versionCode':98","'versionCode':99")
 s=s.replace(PARENT_BASE,BASE).replace('BASE_BYTES=374865217','BASE_BYTES=375250325')
 return s
def derive(name):
 raw=(OLD/name).read_bytes();assert sha(raw)==PINS[name],'Frozen244 helper changed: '+name;s=semantic_versions(raw.decode('utf8'))
 if name=='reconstruct_release.py':
  s=once(s,'len(EXPECTED_EVIDENCE)==8','len(EXPECTED_EVIDENCE)==5',2)
  s=once(s,'EXPECTED_EVIDENCE={}\n','EXPECTED_EVIDENCE={}\nREQUIRED_EVIDENCE=frozenset('+repr(sorted(EVIDENCE))+')\n')
  s=once(s,'len(EXPECTED_EVIDENCE)==5','len(EXPECTED_EVIDENCE)==5 and set(EXPECTED_EVIDENCE)==REQUIRED_EVIDENCE',2)
  s=once(s,"all(feature[k]is(profile=='full')for k in('newMattePerFragmentEnabled','newPrelitPerFragmentEnabled','newCarReflectionEnabled','newSecondarySpecularEnabled'))","all(feature[k]is True for k in('newMattePerFragmentEnabled','newPrelitPerFragmentEnabled','newCarReflectionEnabled','newSecondarySpecularEnabled'))")
  s=once(s,"'244 new-feature profile differs')","'245 inherited244 graphics profile differs')\n  require(feature['selectorOptimizationEnabled']is(profile=='full')and feature['selectorOptimizationFullOnly']is True,'245 selector optimization profile differs')")
  for a,b in(('243 profile entry allowlist differs','245 profile entry allowlist differs'),('Preserved243 member differs','Preserved244 member differs'),('244 feature identity/scope differs','245 feature identity/scope differs'),('244 family-qualification counts differ','245 inherited family-qualification counts differ'),('Frozen243QA differs','Frozen245QA differs'),('243QA identity/scope differs','245QA identity/scope differs'),('Required current243 seals absent/duplicated','Required current245 seals absent/duplicated'),('Frozen243 evidence differs','Frozen245 evidence differs'),('244 component/static-only QA scope differs','245 component/static/LAB QA scope differs'),('Unverified244 installation','Unverified245 installation'),('243 must reference inherited resources','245 must reference inherited resources')):s=s.replace(a,b)
 elif name=='prepare_publication.py':
  s=re.sub(r'^REQUIRED_EVIDENCE=.*$','REQUIRED_EVIDENCE=set('+repr(sorted(EVIDENCE))+')',s,flags=re.M)
  s=s.replace('Exactly the eight current244 component/integration/ABI/static/activation seals are required','Exactly the five current245 selector/byte-equivalence/integration/ABI/static seals are required')
  s=s.replace('244 component/static-only QA scope differs','245 component/static/LAB QA scope differs').replace('Unverified244 installation','Unverified245 installation')
 elif name=='create_capsules.py':
  s=s.replace('signed 243 APKs','signed245 APKs').replace('signed243','signed245').replace('Pinned signed2.4 baseline differs','Pinned signed2.4.4 baseline differs')
 elif name=='publish.template.yml':
  s=once(s,'codex/engine-graphics-20261209','codex/engine-perf-20261209',2)
  s=once(s,'свет и отражения','оптимизация выбора шейдеров')
  s=once(s,'test "$(stat -c%s .reconstruct/base.apk)" = 374865217','test "$(stat -c%s .reconstruct/base.apk)" = 375250325')
 if name.endswith('.py'):compile(s,str(DEST/name),'exec')
 return s
def main():
 DEST.mkdir(parents=True,exist_ok=True);rows={}
 for name in PINS:
  s=derive(name);p=DEST/name
  if p.exists():assert p.read_text('utf8')==s,'Never overwrite changed245 helper: '+name
  else:p.write_text(s,encoding='utf8',newline='\n')
  rows[name]={'sha256':sha(p.read_bytes()),'bytes':p.stat().st_size,'parentSHA256':PINS[name]}
 decoder=(DEST/'reconstruct_release.py').read_text('utf8');prepare=(DEST/'prepare_publication.py').read_text('utf8');capsule=(DEST/'create_capsules.py').read_text('utf8');workflow=(DEST/'publish.template.yml').read_text('utf8')
 assert 'PENDING_FROZEN'in decoder and decoder.count('len(EXPECTED_EVIDENCE)==5')==2
 assert all(n in prepare for n in EVIDENCE)and 'len(EXPECTED_EVIDENCE)==8'not in decoder
 assert "RESOURCE_REFERENCE={'release':'russia-rp-v2.4.0'"in decoder and 'releases/download/russia-rp-v2.4.0/resources-'in decoder
 assert 'BASE_BYTES=375250325'in decoder and BASE in decoder and "'schema']=='rrp-render245-qa-v1'"in decoder
 assert "q['appInstallationVerified']is False"in decoder and "'selectorOptimizationEnabled'"in decoder
 assert '524288'in capsule and "'-9'"in capsule and "'-19'"not in capsule and '--memory=512MB'in capsule and 'target.read_bytes()'not in capsule and 'base.read_bytes()'not in capsule
 assert 'russia-rp-v2.4.4 --repo'in workflow and 'russia-rp-v2.4.5'in workflow and '--clobber'not in workflow and '--force'not in workflow
 assert 'if e.code!=404:raise'in workflow and 'gh api --method POST'in workflow and 'gh release create --verify-tag'in workflow and "obj['sha']==os.environ['GITHUB_SHA']"in workflow
 report={'schema':'rrp-render245-tools-derivation-v1','state':'inactive-final-bindings-pending','tools':rows,'baseVersion':'2.4.4','baseAPK_SHA256':BASE,'baseAPKBytes':375250325,'version':'2.4.5','versionCode':99,'sourcePrefix':'engine/2.4.5','branch':'codex/engine-perf-20261209','requiredEvidence':sorted(EVIDENCE),'allFour244GraphicsFeaturesBothProfiles':True,'newSelectorOptimizationProfiles':'full-only','compatNative':'exact2.4.4-FULL','appInstallationVerified':False,'publicationPerformed':False,'oldStagesModified':False,'compressionLevel':9,'decoderMaximumWindowBytes':512*1024**2}
 p=DEST/'derivation-report.json';text=json.dumps(report,indent=2)+'\n'
 if p.exists():assert p.read_text('utf8')==text,'245 tool derivation receipt differs'
 else:p.write_text(text,'utf8')
 print(json.dumps({'tools':4,'state':report['state'],'derivationSHA256':sha(p.read_bytes())}))
if __name__=='__main__':main()
