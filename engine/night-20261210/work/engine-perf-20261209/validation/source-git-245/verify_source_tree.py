"""Read-only Git content-address identity against a local public checkpoint."""
from pathlib import Path,PurePosixPath
from datetime import datetime,timezone
import base64,hashlib,json,os,re
H=Path(__file__).resolve().parent;R=H.parents[1];W=R.parents[1]
COMMIT='204092751fd40bddd28282dfc3e8235bd9d040d7';ROOT='d4fe048fd80c780d1bfb6ac503fec830317594fa';SUBTREE='df4d141e587855dbafc6d20d6f5b92b8b51d26d3'
def fs(p):
 s=str(p.absolute())
 return p if os.name!='nt'or s.startswith('\\\\?\\')else Path('\\\\?\\UNC\\'+s[2:]if s.startswith('\\\\')else'\\\\?\\'+s)
def sha(b):return hashlib.sha256(b).hexdigest()
def read(p):return json.loads(fs(p).read_text('utf8'))
def bind(p):
 b=fs(p).read_bytes();return {'path':p.relative_to(W).as_posix(),'sha256':sha(b),'bytes':len(b)}
def git(kind,b):return hashlib.sha1(kind.encode()+b' '+str(len(b)).encode()+b'\0'+b).hexdigest()
def safe(n):
 p=PurePosixPath(n);assert isinstance(n,str)and n and p.as_posix()==n and not p.is_absolute()and '\\'not in n and ':'not in n and '\0'not in n and all(x not in('','..','.')for x in p.parts)
 return p
def main():
 cp=R/'source-checkpoint-public.json';raw=fs(cp).read_bytes();assert sha(raw)=='3944ff6a440f26aff02128f8648bf2300222336d0f45c42842d0ecfad2ac2426';payload=json.loads(raw);rows=payload['files'];assert len(rows)==468
 commit=read(H/'commit.json');root=read(H/'root-tree.json');engine=read(H/'engine-tree.json');source=read(H/'source-tree-recursive.json')
 assert commit['sha']==COMMIT and commit['tree']['sha']==root['sha']==ROOT and not root['truncated']
 en=next(x for x in root['tree']if x['path']=='engine');assert en['type']=='tree'and en['sha']==engine['sha']and not engine['truncated']
 version=next(x for x in engine['tree']if x['path']=='2.4.5');assert version['type']=='tree'and version['sha']==source['sha']==SUBTREE and not source['truncated']
 remote={x['path']:x for x in source['tree']};assert len(remote)==len(source['tree'])==595
 blobs={k:x for k,x in remote.items()if x['type']=='blob'};assert len(blobs)==468 and all(x['mode']=='100644'for x in blobs.values())
 local={x['path']:x for x in rows};assert len(local)==468 and set(local)==set(blobs)
 manifestrow=local['SOURCE-CHECKPOINT.json'];assert manifestrow['encoding']=='utf-8'and 'content'in manifestrow
 manifestbytes=manifestrow['content'].encode('utf8');manifest=json.loads(manifestbytes);assert manifest['secretCanaryPassed']is True and not manifest['originalGameBinaryOrTextureBankIncluded']
 manifestfiles={x['path']:x for x in manifest['members']};assert len(manifestfiles)==467 and set(manifestfiles)==set(local)-{'SOURCE-CHECKPOINT.json'}
 verified=[];tree={}
 for name,row in sorted(local.items()):
  parts=safe(name).parts;remote_row=blobs[name];assert remote_row['size']==row['bytes']and remote_row['sha']==row['gitBlobSHA1']
  if name=='SOURCE-CHECKPOINT.json':b=manifestbytes;sourcekind='virtual manifest bytes embedded in checkpoint payload'
  else:
   p=R/Path(*parts);assert fs(p).is_file()and not fs(p).is_symlink();b=fs(p).read_bytes();sourcekind='current local frozen stage file'
  assert len(b)==row['bytes']and git('blob',b)==row['gitBlobSHA1'],name
  if 'content'in row:
   content=base64.b64decode(row['content'],validate=True)if row['encoding']=='base64'else row['content'].encode('utf8');assert content==b,name
  digest=sha(b)
  if name in manifestfiles:assert manifestfiles[name]['sha256']==digest and manifestfiles[name]['bytes']==len(b)
  verified.append({'path':name,'bytes':len(b),'localSHA256':digest,'localAndRemoteGitBlobSHA1':row['gitBlobSHA1'],'localSource':sourcekind})
  node=tree
  for part in parts[:-1]:
   if part not in node:node[part]={}
   assert isinstance(node[part],dict);node=node[part]
  assert parts[-1]not in node;node[parts[-1]]=row['gitBlobSHA1']
 computed={}
 def merkle(node,path=''):
  entries=[]
  for name,item in node.items():
   sub=name if not path else path+'/'+name
   if isinstance(item,dict):value=merkle(item,sub);mode=b'40000';sort=name.encode()+b'/'
   else:value=item;mode=b'100644';sort=name.encode()
   entries.append((sort,mode+b' '+name.encode()+b'\0'+bytes.fromhex(value)))
  result=git('tree',b''.join(value for _,value in sorted(entries)));computed[path]=result;return result
 assert merkle(tree)==SUBTREE
 for name,row in remote.items():
  if row['type']=='tree':assert computed[name]==row['sha']
  else:assert row['type']=='blob'
 native=read(R/'build/scene-build-report.json');byname={x['path']:x for x in verified};assert len(native['sourceSHA256'])==56
 for name,pin in native['sourceSHA256'].items():assert byname[name]['localSHA256']==pin
 result={'schema':'rrp-245-remote-source-git-checkpoint-review-v1','status':'passed','createdUTC':datetime.now(timezone.utc).isoformat(),'scope':'Read-only GitHub connector Git commit/tree API observations; exact468 source blob identities matched to local frozen checkpoint/current stage bytes and independent Git Merkle reconstruction.','repository':'kennethlaffelay-art/RUSSIA-RP','commit':COMMIT,'rootTree':ROOT,'engineTree':engine['sha'],'sourcePrefix':'engine/2.4.5','sourceSubtree':SUBTREE,'remoteSourceBlobsVerified':468,'localStageFilesVerified':467,'virtualCheckpointManifestVerified':1,'recursiveTreeObjectsVerifiedIncludingSourceRoot':len(computed),'activeNativeSourceInputsVerified':56,'allRemoteTreeResponsesUntruncated':True,'exactBlobFileSet':True,'GitBlobSHA1AndSizeMatch':True,'independentSourceMerkleSHA1Match':True,'localSHA256MatchesEmbeddedManifest':True,'sourceCanaryAttestationChecked':True,'secretCanaryRecomputed':False,'credentialOrPrivateKeyRead':False,'remoteWritesPerformed':False,'sourceFilesChanged':False,'actualGame':False,'appInstallationVerified':False,'sourceBinding':{Path(__file__).relative_to(W).as_posix():sha(Path(__file__).read_bytes())},'artifactBinding':{'localCheckpoint':bind(cp),'remoteCommit':bind(H/'commit.json'),'remoteRootTree':bind(H/'root-tree.json'),'remoteEngineTree':bind(H/'engine-tree.json'),'remoteRecursiveSourceTree':bind(H/'source-tree-recursive.json'),'currentNativeBuild':bind(R/'build/scene-build-report.json')},'files':verified,'limits':['Remote identity is established using GitHub Git tree blob SHA1/size and local Git content hashing/Merkle reconstruction; the468remote file bodies were not individually downloaded again.','The checkpoint manifest exists as authenticated-by-Git virtual bytes in the local checkpoint payload; no SOURCE-CHECKPOINT.json local stage file is fabricated.','This proves the named immutable source snapshot, not inclusion of binaries/SDK/private keys or future branch state. Large/private external prerequisites and source cipher have separate receipts.','No branch mutation, executable execution, build, Android access or signing/decryption key read occurred.']}
 target=H/'remote-source-independent-review.json';assert not target.exists();target.write_text(json.dumps(result,indent=2)+'\n','utf8');print(json.dumps(bind(target)))
if __name__=='__main__':main()
