"""Derive inactive2.4.4 tools from pinned2.4.3; no APK/Git/release mutations."""
from pathlib import Path
import hashlib,json,re
ROOT=Path(__file__).resolve().parent
OLD=ROOT.parent/'engine-late-20261208/release-tools'
DEST=ROOT/'release-tools'
BASE='b5c6f4ab04ee4e341cadcdb9c397a53315a3acdc10baf9f705470b56af1086ae'
PARENT_BASE='bfa73b587658a8cba06c7b3a04941eb5733e013d3c426555ac14fe9a4ff7770f'
PINS={'reconstruct_release.py':'12bd054d1276f42767f6ed72ffdd12fcffe17b3b274c589253f0214098bf142d','prepare_publication.py':'7380663fe34dfcfcf6dd1378204ef38219fd3a18e8fda0f8469c573534b4ec4c','create_capsules.py':'a1291d8940127e824b3c4748494ae7b8ee844dba652238303664b1448a829081','publish.template.yml':'186e7903379fcc42cb72b8a88bc74309df7767ecc01c445266e64ef9bc099f36'}
EVIDENCE={
 'matte-component-independent-qualification.json',
 'prelit-component-independent-qualification.json',
 'car-component-independent-qualification.json',
 'secondary-specular-component-independent-qualification.json',
 'graphics-integration-independent-qualification.json',
 'scene244-abi-independent-qualification.json',
 'apk244-static-independent-qualification.json',
 'material-activation-independent-qualification.json',
}
def sha(b):return hashlib.sha256(b).hexdigest()
def once(s,a,b,count=1):
 assert s.count(a)==count,'Release semantic marker differs: '+a
 return s.replace(a,b)
def semantic_versions(s):
 # Only exact dotted versions, named schemas, filenames and version fields.
 # In particular524288, bounds, counts, hashes and cache-generation23 are not
 # subject to any naked243->244 or97->98 substitution.
 s=s.replace('2.4.3','2.4.4').replace('2.4.2','2.4.3')
 for a,b in(('rrp-render243','rrp-render244'),('rrp_release243_validator','rrp_release244_validator'),('rrp-render-upgrade243','rrp-render-upgrade244'),('render-upgrade-243/','render-upgrade-244/'),('publish-render-243.yml','publish-render-244.yml'),('russia-rp-render-243','russia-rp-render-244'),('243-full-build-report.json','244-full-build-report.json'),('243-compat-build-report.json','244-compat-build-report.json'),('RELEASE-243.txt','RELEASE-244.txt')):
  s=s.replace(a,b)
 s=s.replace("'versionCode']==97","'versionCode']==98").replace("'versionCode':97","'versionCode':98")
 s=s.replace(PARENT_BASE,BASE).replace('BASE_BYTES=374783213','BASE_BYTES=374865217')
 return s
def derive(name):
 raw=(OLD/name).read_bytes();assert sha(raw)==PINS[name],'Frozen parent helper changed: '+name
 s=semantic_versions(raw.decode('utf8'))
 if name=='reconstruct_release.py':
  s=once(s,'len(EXPECTED_EVIDENCE)==4','len(EXPECTED_EVIDENCE)==8',2)
  s=once(s,"feature['nativeSamplerAdapterPresent']is(profile=='full') and feature['gradientNumericPatchVersionsAccepted']is(profile=='full')","feature['nativeSamplerAdapterPresent']is True and feature['anisotropyOwnRequestCap']==4 and feature['gradientNumericPatchVersionsAccepted']is True and feature['skinnedMultiDirectionalEnabled']is True")
  s=once(s,"'243 feature identity/scope differs')","'244 feature identity/scope differs')\n  require(all(feature[k]is(profile=='full')for k in('newMattePerFragmentEnabled','newPrelitPerFragmentEnabled','newCarReflectionEnabled','newSecondarySpecularEnabled')),'244 new-feature profile differs')\n  require({k:feature[k]for k in('matteQualifiedProfiles','prelitQualifiedProfiles','carQualifiedProfiles','secondarySpecularQualifiedProfiles')}=={'matteQualifiedProfiles':96,'prelitQualifiedProfiles':96,'carQualifiedProfiles':24,'secondarySpecularQualifiedProfiles':76},'244 family-qualification counts differ')")
  s=s.replace('243 component/static-only QA scope differs','244 component/static-only QA scope differs').replace('Unverified243 installation','Unverified244 installation')
 elif name=='prepare_publication.py':
  s=re.sub(r'^REQUIRED_EVIDENCE=.*$', 'REQUIRED_EVIDENCE=set('+repr(sorted(EVIDENCE))+')',s,flags=re.M)
  s=s.replace('Exactly the four current243 component/bridge/parser/static seals are required','Exactly the eight current244 component/integration/ABI/static/activation seals are required')
  s=s.replace('243 component/static-only QA scope differs','244 component/static-only QA scope differs').replace('Unverified243 installation','Unverified244 installation')
 elif name=='create_capsules.py':
  s=once(s,"'-19'","'-9'",2)
 elif name=='publish.template.yml':
  s=once(s,'codex/engine-upgrade-20261208','codex/engine-graphics-20261209',2)
  s=once(s,'адаптивная фильтрация текстур','свет и отражения')
  s=once(s,'test "$(stat -c%s .reconstruct/base.apk)" = 374783213','test "$(stat -c%s .reconstruct/base.apk)" = 374865217')
  s=once(s,'      - uses: actions/checkout@11bd71901bbe5b1630ceea73d27597364c9af683','      - uses: actions/checkout@11bd71901bbe5b1630ceea73d27597364c9af683\n        with:\n          persist-credentials: false')
 if name.endswith('.py'):compile(s,str(DEST/name),'exec')
 return s
def main():
 DEST.mkdir(parents=True,exist_ok=True);rows={}
 for name in PINS:
  s=derive(name);p=DEST/name
  if p.exists():assert p.read_text('utf8')==s,'Never overwrite changed244 helper: '+name
  else:p.write_text(s,encoding='utf8',newline='\n')
  rows[name]={'sha256':sha(p.read_bytes()),'bytes':p.stat().st_size,'parentSHA256':PINS[name]}
 decoder=(DEST/'reconstruct_release.py').read_text('utf8');capsule=(DEST/'create_capsules.py').read_text('utf8');workflow=(DEST/'publish.template.yml').read_text('utf8')
 assert 'PENDING_FROZEN'in decoder and decoder.count('len(EXPECTED_EVIDENCE)==8')==2
 assert "RESOURCE_REFERENCE={'release':'russia-rp-v2.4.0'"in decoder and 'releases/download/russia-rp-v2.4.0/resources-'in decoder
 assert 'BASE_BYTES=374865217'in decoder and BASE in decoder
 assert "'schema']=='rrp-render244-qa-v1'"in decoder and "q['appInstallationVerified']is False"in decoder
 assert '524288'in capsule and "'-9'"in capsule and "'-19'"not in capsule and '--memory=512MB'in capsule and 'target.read_bytes()'not in capsule and 'base.read_bytes()'not in capsule
 assert 'russia-rp-v2.4.3 --repo'in workflow and 'russia-rp-v2.4.4'in workflow and '--clobber'not in workflow and '--force'not in workflow
 assert 'if e.code!=404:raise'in workflow and 'gh api --method POST'in workflow and 'gh release create --verify-tag'in workflow and "obj['sha']==os.environ['GITHUB_SHA']"in workflow
 report={'schema':'rrp-render244-tools-derivation-v1','state':'inactive-final-bindings-pending','tools':rows,'baseVersion':'2.4.3','baseAPK_SHA256':BASE,'baseAPKBytes':374865217,'version':'2.4.4','versionCode':98,'sourcePrefix':'engine/2.4.4','branch':'codex/engine-graphics-20261209','requiredEvidence':sorted(EVIDENCE),'appInstallationVerified':False,'publicationPerformed':False,'oldStagesModified':False,'compressionLevel':9,'decoderMaximumWindowBytes':512*1024**2}
 p=DEST/'derivation-report.json';text=json.dumps(report,indent=2)+'\n'
 if p.exists():assert p.read_text('utf8')==text,'244 tool derivation receipt differs'
 else:p.write_text(text,'utf8')
 print(json.dumps({'tools':4,'state':report['state'],'derivationSHA256':sha(p.read_bytes())}))
if __name__=='__main__':main()
