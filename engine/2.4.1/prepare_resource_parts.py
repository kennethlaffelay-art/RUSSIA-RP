"""Freeze independently qualified immutable resource pack as bounded Git blobs."""
from pathlib import Path
import hashlib,json
R=Path(__file__).resolve().parent;W=R.parents[1]
def sha(b):return hashlib.sha256(b).hexdigest()
def main():
 plan=json.loads((R/'assets/apk-overlay-plan.json').read_text('utf8'));p=W/plan['resourcePack']['path'];raw=p.read_bytes()
 assert len(raw)==plan['resourcePack']['size'] and sha(raw)==plan['resourcePack']['sha256']
 q=json.loads((R/'validation/asset-independent-qualification.json').read_text('utf8'))
 assert (R/'assets/asset-handoff.json').is_file() and q
 dest=R/'resource-parts';dest.mkdir(exist_ok=True);files=[]
 for i,start in enumerate(range(0,len(raw),384000)):
  b=raw[start:start+384000];name=f'resource.part-{i:03d}';target=dest/name
  if target.exists():assert target.read_bytes()==b
  else:target.write_bytes(b)
  files.append({'path':'release/2.4.0/'+name,'localFile':str(target.resolve()),'bytes':len(b),'sha256':sha(b),'gitBlobSHA1':hashlib.sha1(b'blob '+str(len(b)).encode()+b'\0'+b).hexdigest()})
 report={'schema':'rrp-resource-public-parts-v1','sha256':sha(raw),'bytes':len(raw),'releaseName':'resources-'+sha(raw)+'.zip','files':files,'allPartsRejoinedByteIdentical':b''.join(Path(f['localFile']).read_bytes()for f in files)==raw,'containsCredentials':False}
 (R/'resource-public-manifest.json').write_text(json.dumps(report,indent=2)+'\n');print(json.dumps({k:v for k,v in report.items()if k!='files'}|{'parts':len(files)}))
if __name__=='__main__':main()
