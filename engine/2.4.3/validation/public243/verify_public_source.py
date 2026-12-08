"""Independent unauthenticated public Git commit/tree/source binding proof."""
import base64,hashlib,json,pathlib,re,sys
sys.dont_write_bytecode=True
import verify_public as net
H=pathlib.Path(__file__).resolve().parent;LATE=H.parents[1]
SOURCE_COMMIT='654344297b6043e3a0b6b9183d4bc09622f7df18';RELEASE_COMMIT='d73d1b6aefaf4915b57a44a4cf60c1f8aa48cf22';SOURCE_ROOT_TREE='2d642e7880b6d5ae0226c55c2d57327ff253cb94';SUBTREE='898e4f83223f790150efd7b00dbf26323f163501';PREFIX='engine/2.4.3'
def sha(b):return hashlib.sha256(b).hexdigest()
def main():
 path=LATE/'source-checkpoint-public.json';raw=path.read_bytes();assert len(raw)<8*1024**2;checkpoint=json.loads(raw);rows=checkpoint['files'];assert len(rows)==219==len({r['path']for r in rows});expected={}
 for row in rows:
  name=row['path'];p=pathlib.PurePosixPath(name);assert p.as_posix()==name and not p.is_absolute()and all(x not in('','..','.')for x in p.parts)
  assert row['encoding']in('utf-8','base64')and 0<=row['bytes']<=384000
  if 'content'in row:data=row['content'].encode('utf8')if row['encoding']=='utf-8'else base64.b64decode(row['content'],validate=True)
  else:
   assert row['knownGitBlob']is True and(LATE/name).stat().st_size==row['bytes'];data=(LATE/name).read_bytes()
  assert len(data)==row['bytes']and hashlib.sha1(b'blob '+str(len(data)).encode()+b'\0'+data).hexdigest()==row['gitBlobSHA1'];expected[name]={'sha':row['gitBlobSHA1'],'bytes':row['bytes'],'sha256':sha(data)}
 source=net.public_json(net.API+'/git/commits/'+SOURCE_COMMIT);release=net.public_json(net.API+'/git/commits/'+RELEASE_COMMIT)
 assert source['sha']==SOURCE_COMMIT and source['tree']['sha']==SOURCE_ROOT_TREE and release['sha']==RELEASE_COMMIT and [p['sha']for p in release['parents']]==[SOURCE_COMMIT]
 def subtree(root):
  tree=root
  for segment in PREFIX.split('/'):
   obj=net.public_json(net.API+'/git/trees/'+tree);assert obj['truncated']is False
   row=next(x for x in obj['tree']if x['path']==segment);assert row['type']=='tree'and row['mode']=='040000';tree=row['sha']
  return tree
 assert subtree(source['tree']['sha'])==SUBTREE and subtree(release['tree']['sha'])==SUBTREE
 tree=net.public_json(net.API+'/git/trees/'+SUBTREE+'?recursive=1');assert tree['truncated']is False and tree['sha']==SUBTREE;actual={x['path']:x for x in tree['tree']if x['type']=='blob'};assert set(actual)==set(expected)
 for name,row in expected.items():assert actual[name]['mode']=='100644'and actual[name]['sha']==row['sha']and actual[name]['size']==row['bytes']
 q=json.loads((net.S/'qa.json').read_text());prefix='work/engine-late-20261208/';lateBindings={};external={}
 for row in q['validations']:
  for name,pin in row['sourceBinding'].items():
   if name.startswith(prefix):
    rel=name[len(prefix):];assert rel in expected and expected[rel]['sha256']==pin;lateBindings[name]=pin
   else:external[name]=pin
 # Public Git release files also bind exactly to the staged29 blob inventory.
 pub=json.loads((LATE/'release-tools/publication-manifest.json').read_text());rtree=net.public_json(net.API+'/git/trees/'+release['tree']['sha']+'?recursive=1');assert rtree['truncated']is False;allBlobs={x['path']:x for x in rtree['tree']if x['type']=='blob'}
 for row in pub['files']:
  x=allBlobs[row['path']];assert x['mode']=='100644'and x['sha']==row['gitBlobSHA1']and x['size']==row['bytes']
 out={'schema':'rrp-public243-independent-source-binding-v1','status':'passed','createdUTC':net.now(),'sourceCommit':SOURCE_COMMIT,'sourceRootTree':SOURCE_ROOT_TREE,'releaseCommit':RELEASE_COMMIT,'releaseParentExactSourceCommit':True,'publicSourcePrefix':PREFIX,'publicSourceSubtree':SUBTREE,'sourceSubtreeUnchangedInReleaseCommit':True,'publicSourceFiles':219,'all219SourceBlobSHA1AndByteCountsVerified':True,'allLocalCheckpointBytesRehashed':True,'publicReleaseBlobsVerified':len(pub['files']),'mappedCurrentLateCanonicalSourceBindings':len(lateBindings),'lateSourceBindings':lateBindings,'externalValidationSourceBindingsOutsideLateCheckpoint':external,'externalBindingsClaimedInThisReport':False,'publicCheckpointSHA256':sha(raw),'publicationManifestSHA256':net.sha(LATE/'release-tools/publication-manifest.json'),'sourceTreeResponseSHA256':sha(json.dumps(tree,sort_keys=True).encode()),'sourceParserSHA256':net.sha(pathlib.Path(__file__)),'networkUtilitySHA256':net.sha(pathlib.Path(net.__file__)),'noAuthorizationHeadersUsed':True,'TLSCertificateVerificationEnabled':True,'APKWholeBuffers':0,'physicalGameVerified':False,'appInstallationVerified':False,'limits':['Source219 snapshot is the exact parent of release commit, not a claim that later audit reports were already present there.','External historical validation inputs are listed separately; this report proves current late-source mappings, not closure of every historical validation/tool dependency.','Git SHA1 object identity is additionally tied to rehashed frozen local source bytes. No Game execution, device or package installation was performed.']}
 target=H/'public243-source-independent-review.json';assert not target.exists();target.write_text(json.dumps(out,indent=2)+'\n');print(json.dumps({'status':'passed','sourceFiles':219,'releaseBlobs':len(pub['files']),'lateSourceBindings':len(lateBindings),'externalHistoricalBindings':len(external),'sha256':net.sha(target)}))
if __name__=='__main__':main()
