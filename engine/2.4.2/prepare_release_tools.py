"""Derive isolated release tools over frozen241, keeping cache23 immutable."""
from pathlib import Path
import json,re
R=Path(__file__).resolve().parent;OLD=R.parent/'engine-upgrade-20261208/release241-tools';DEST=R/'release-tools'
BASE='471fbe86c84b62900803c6c08592abeecb887a3cee6c06c6222172b3764cec66'
OLD_BASE='58f3e090c686e0fd5fd80a790dd8bb697be34209b4d1e9e94c898d1e6e3cfbe6'
EVIDENCE={'prototype-independent-qualification.json','integration-independent-qualification.json','shadow-batch-independent-qualification.json','gradient-independent-qualification.json','apk242-update-independent-qualification.json','scene242-abi-independent-qualification.json'}

def generic(s):
 s=s.replace('2.4.1','2.4.2').replace('241','242')
 s=s.replace('RUSSIA-RP-2.4.0.apk','RUSSIA-RP-2.4.1.apk').replace(OLD_BASE,BASE).replace('374443077','374549657')
 return re.sub(r'\b95\b','96',s)

def write(n,s):
 p=DEST/n;p.parent.mkdir(parents=True,exist_ok=True)
 if p.exists():assert p.read_text('utf8')==s,'Changed tool already exists: '+n
 else:p.write_text(s,encoding='utf8',newline='\n')

def main():
 for name in('reconstruct_release.py','prepare_publication.py','create_capsules.py','publish.template.yml'):
  s=generic((OLD/name).read_text('utf8'))
  if name=='reconstruct_release.py':
   s=s.replace("len(EXPECTED_EVIDENCE)==4","len(EXPECTED_EVIDENCE)==6")
  elif name=='prepare_publication.py':
   s=re.sub(r'^REQUIRED_EVIDENCE=.*$', 'REQUIRED_EVIDENCE=set('+repr(sorted(EVIDENCE))+')',s,flags=re.M)
   s=s.replace('Exactly the four current242','Exactly the six current242')
   s=s.replace("ROOT/'qa242.json'","ROOT/'qa.json'")
   s=s.replace("WS/'work/scene-upgrade-20261206/decrypt_source_backup.cjs'","ROOT/'backup-tools/decrypt_source_backup.cjs'")
   s=s.replace('def read(p):', "def file_sha(p):\n h=hashlib.sha256()\n with p.open('rb')as f:\n  for b in iter(lambda:f.read(1048576),b''):h.update(b)\n return h.hexdigest()\n\ndef read(p):",1)
   s=s.replace("apk=Path(report['candidate']).resolve();data=apk.read_bytes()", "apk=Path(report['candidate']).resolve();apk_sha=file_sha(apk);apk_bytes=apk.stat().st_size")
   s=s.replace('(sha(data),len(data))==pinned', '(apk_sha,apk_bytes)==pinned')
  elif name=='publish.template.yml':
   s=s.replace('gh release download russia-rp-v2.4.0','gh release download russia-rp-v2.4.1')
   s=s.replace('направленное освещение','освещение персонажей и тени')
   s=s.replace('          gh release create ', '          gh api --method POST "repos/$GITHUB_REPOSITORY/git/refs" -f ref=refs/tags/russia-rp-v2.4.2 -f "sha=$GITHUB_SHA" > .reconstruct/created-tag.json\n          gh release create --verify-tag ',1)
   s=s.replace("          if gh release view", """          python - <<'PY'
          import os,urllib.request,urllib.error
          req=urllib.request.Request('https://api.github.com/repos/'+os.environ['GITHUB_REPOSITORY']+'/git/ref/tags/russia-rp-v2.4.2',headers={'Authorization':'Bearer '+os.environ['GH_TOKEN'],'Accept':'application/vnd.github+json'})
          try:
              with urllib.request.urlopen(req,timeout=30):pass
          except urllib.error.HTTPError as e:
              if e.code!=404:raise
          else:raise RuntimeError('Release tag already exists; refusing to reuse or overwrite it.')
          PY
          if gh release view""",1)
   s=s.replace("          assets=release['assets'];", """          import re,urllib.request
          def api(path):
              req=urllib.request.Request('https://api.github.com/repos/'+os.environ['GITHUB_REPOSITORY']+'/'+path,headers={'Authorization':'Bearer '+os.environ['GH_TOKEN'],'Accept':'application/vnd.github+json'})
              with urllib.request.urlopen(req,timeout=30)as response:return json.load(response)
          obj=api('git/ref/tags/russia-rp-v2.4.2')['object'];seen=set()
          for depth in range(5):
              assert re.fullmatch('[0-9a-f]{40}',obj['sha'])and obj['sha']not in seen
              seen.add(obj['sha'])
              if obj['type']=='commit':break
              assert obj['type']=='tag';obj=api('git/tags/'+obj['sha'])['object']
          else:raise RuntimeError('Tag chain exceeds bound.')
          assert obj['type']=='commit'and obj['sha']==os.environ['GITHUB_SHA'],'Release tag does not bind the reviewed source commit.'
          assets=release['assets'];""",1)
  write(name,s)
 # These guarantees must survive derivation: cache URL and hash are inherited,
 # only baseAPK/name move to241; the resource pack stays in release2.4.0.
 s=(DEST/'reconstruct_release.py').read_text('utf8')
 assert "RESOURCE_REFERENCE={'release':'russia-rp-v2.4.0'"in s
 assert 'releases/download/russia-rp-v2.4.0/resources-'in s
 assert "BASE_SHA256='"+BASE+"'"in s and 'BASE_BYTES=374549657'in s
 assert s.count("len(EXPECTED_EVIDENCE)==6")==2
 print(json.dumps({'tools':4,'requiredEvidence':sorted(EVIDENCE),'baseline':'2.4.1','resourcePack':'2.4.0 unchanged','publicationPerformed':False}))
if __name__=='__main__':main()
