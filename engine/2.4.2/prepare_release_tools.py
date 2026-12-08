"""Derive isolated release tools over frozen241, keeping cache23 immutable."""
from pathlib import Path
import json,re
R=Path(__file__).resolve().parent;OLD=R.parent/'engine-upgrade-20261208/release241-tools';DEST=R/'release-tools'
BASE='471fbe86c84b62900803c6c08592abeecb887a3cee6c06c6222172b3764cec66'
OLD_BASE='58f3e090c686e0fd5fd80a790dd8bb697be34209b4d1e9e94c898d1e6e3cfbe6'
EVIDENCE={'prototype-independent-qualification.json','integration-independent-qualification.json','shadow-batch-independent-qualification.json','apk242-update-independent-qualification.json','scene242-abi-independent-qualification.json'}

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
   s=s.replace("len(EXPECTED_EVIDENCE)==4","len(EXPECTED_EVIDENCE)==5")
  elif name=='prepare_publication.py':
   s=re.sub(r'^REQUIRED_EVIDENCE=.*$', 'REQUIRED_EVIDENCE=set('+repr(sorted(EVIDENCE))+')',s,flags=re.M)
   s=s.replace('Exactly the four current242','Exactly the five current242')
   s=s.replace("ROOT/'qa242.json'","ROOT/'qa.json'")
   s=s.replace("WS/'work/scene-upgrade-20261206/decrypt_source_backup.cjs'","ROOT/'backup-tools/decrypt_source_backup.cjs'")
  elif name=='publish.template.yml':
   s=s.replace('gh release download russia-rp-v2.4.0','gh release download russia-rp-v2.4.1')
   s=s.replace('направленное освещение','освещение персонажей и тени')
  write(name,s)
 # These guarantees must survive derivation: cache URL and hash are inherited,
 # only baseAPK/name move to241; the resource pack stays in release2.4.0.
 s=(DEST/'reconstruct_release.py').read_text('utf8')
 assert "RESOURCE_REFERENCE={'release':'russia-rp-v2.4.0'"in s
 assert 'releases/download/russia-rp-v2.4.0/resources-'in s
 assert "BASE_SHA256='"+BASE+"'"in s and 'BASE_BYTES=374549657'in s
 assert s.count("len(EXPECTED_EVIDENCE)==5")==2
 print(json.dumps({'tools':4,'requiredEvidence':sorted(EVIDENCE),'baseline':'2.4.1','resourcePack':'2.4.0 unchanged','publicationPerformed':False}))
if __name__=='__main__':main()
