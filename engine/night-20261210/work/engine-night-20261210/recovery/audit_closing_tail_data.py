"""Bounded RO actual closing ZIP/copy/public binding audit; no decryption."""
from pathlib import Path
from datetime import datetime,timezone
import hashlib,importlib.util,json,os,stat,zipfile
R=Path(__file__).resolve().parent;N=R.parent;W=N.parents[1];HELPER=R/'composition-peer-v4/audit_composition_v4_v2.py';spec=importlib.util.spec_from_file_location('rrp_owned_RO_tail_fs',HELPER);a=importlib.util.module_from_spec(spec);spec.loader.exec_module(a)
def sha(b):return hashlib.sha256(b).hexdigest()
def main():
 receiptPath=R/'closing-tail-1126547b.json';copyPath=R/'closing-tail-extraction-1126547b.json';publicPath=R/'closing-tail-public.json';staticPath=R/'closing-tail-source-peer.json';receipt=json.loads(receiptPath.read_bytes());copy=json.loads(copyPath.read_bytes());peer=json.loads(staticPath.read_bytes());archive=Path(receipt['plaintext']);private=Path.home()/'.codex/private/russia-rp-unified/engine-night-20261210';assert archive.parent.resolve()==private.resolve()and archive.stat().st_size==receipt['bytes']==543210 and sha(archive.read_bytes())==receipt['sha256']=='3eea53d300b738f533c716be7554773792f963b18720fb635c8ab193f39ae7fb';assert peer['status']=='passed-scoped-static-source-review'and peer['reviewedCollector']['sha256']=='45546ba8d3a18c10f6d4ab5b3e861b45b26d68bf5b30b7eaf387b15f06b3eab2'
 feature={'.cpp','.h','.inc','.glsl','.vert','.frag','.dll','.so','.npz','.dff','.bin','.elf','.o','.obj','.exe','.dxbc','.cso','.rgba','.png','.record'};payload={}
 with zipfile.ZipFile(archive)as z:
  infos=z.infolist();assert len(infos)==receipt['members']==55 and len(infos)<=255 and sum(x.file_size for x in infos)<=16*1024**2;a.namespace([x.filename for x in infos],False);assert z.testzip()is None
  for item in infos:assert not item.is_dir()and item.file_size<=4*1024**2 and stat.S_IFMT(item.external_attr>>16)in(0,stat.S_IFREG);payload[item.filename]=z.read(item)
 metadata=payload['NIGHT-CHECKPOINT.json'];m=json.loads(metadata);rows={x['path']:x for x in m['members']};assert len(rows)==54 and set(payload)==set(rows)|{'NIGHT-CHECKPOINT.json'}and m['secretCanaryPassed']and not m['privateKeysIncluded']and not m['featureCodeChangedAfterCheckpoint']and not m['actualGame'];assert m['parentNightArchiveSHA256']=='f7e3032cf18146f8db7af09984d34b18e0349ab7b0a6374d2a04e076dec1525b'and m['parentNightCipherSHA256']=='ffe3c257a8674fc3523e52daf4b01b46cddbdbb7e301a1c6c5a1e92624ca2cc7'and m['parent246ArchiveSHA256']=='4364370a8c2703a77467fa7c12ea091aae79e28a066415a6e146c8a5f9cbfd45'
 for name,row in rows.items():a.safe(name);assert len(payload[name])==row['bytes']and sha(payload[name])==row['sha256']and row['role']=='post-checkpoint-recovery-verification-and-status'and Path(name).suffix not in feature
 assert sum(x['bytes']for x in rows.values())==receipt['payloadBytes']==2802440;dest=Path(copy['destination']);assert dest.parent.resolve()==private.resolve()and dest.name=='closing-tail-restore-1126547b'and copy['archiveSHA256']==receipt['sha256'];actual={};stack=[dest]
 while stack:
  directory=stack.pop();a.no_links(directory,dest)
  with os.scandir(a.fs(directory))as entries:
   for entry in entries:
    p=a.logical(Path(entry.path));s=entry.stat(follow_symlinks=False);assert not stat.S_ISLNK(s.st_mode)and not(getattr(s,'st_file_attributes',0)&0x400)
    if stat.S_ISDIR(s.st_mode):stack.append(p);continue
    name=p.relative_to(dest).as_posix();assert name in payload and name not in actual;digest,count=a.file_hash(p,dest);assert digest==sha(payload[name])and count==len(payload[name]);actual[name]=digest
 assert len(actual)==copy['files']==55 and sum(map(len,payload.values()))==copy['bytes']==2817963
 pub=json.loads(publicPath.read_bytes())['files'];assert len(pub)==receipt['publicFiles']==53;expected={n for n,b in payload.items()if n!='NIGHT-CHECKPOINT.json'and len(b)<=1024**2}|{'NIGHT-CLOSING-TAIL.json'};assert {x['path']for x in pub}==expected
 for row in pub:
  raw=row['content'].encode('utf8');body=metadata if row['path']=='NIGHT-CLOSING-TAIL.json'else payload[row['path']];assert row['encoding']=='utf-8'and raw==body and len(raw)==row['bytes']and sha(raw)==row['sha256']and hashlib.sha1(b'blob '+str(len(raw)).encode()+b'\0'+raw).hexdigest()==row['gitBlobSHA1']
 required=peer['requiredRecoveryFilesPresentAndHashed']
 for row in required:assert row['path']in rows and sha(payload[row['path']])==row['sha256']and sha((W/row['path']).read_bytes())==row['sha256']
 parentReceipt=json.loads((N/'snapshots/20261210T012006Z-c66b3818.json').read_bytes());parent=Path(parentReceipt['plaintext']);assert sha(parent.read_bytes())==m['parentNightArchiveSHA256'];unchanged=0
 with zipfile.ZipFile(parent)as z:
  prior=json.loads(z.read('NIGHT-CHECKPOINT.json'));priorRows={x['path']:x for x in prior['members']}
  for name,row in priorRows.items():
   if name.startswith('work/engine-night-20261210/')and Path(name).suffix in feature:assert a.file_hash(W/name)[0]==row['sha256'];unchanged+=1
 assert unchanged==m['featureFilesVerifiedUnchanged']==receipt['featureFilesUnchanged']==1774
 paths=[Path(__file__),HELPER,receiptPath,copyPath,publicPath,staticPath,R/'prepare_closing_tail.py',N/'snapshots/20261210T012006Z-c66b3818.json'];pins={p.relative_to(W).as_posix():sha(p.read_bytes())for p in paths};report={'schema':'actual-closing-tail-independent-ZIP-copy-public-data-peer-v1','createdUTC':datetime.now(timezone.utc).isoformat(),'status':'passed-scoped-actual55members-and53public-bindings','sourceBinding':pins,'closingZIP_SHA256':receipt['sha256'],'ZIPBytes':543210,'ZIPCRCAndAllMemberSHA256Verified':55,'copiedBodiesSHA256AndNoExtras':55,'privateCopiedBytesIncludingManifest':2817963,'payloadRecords':54,'payloadBytes':2802440,'publicTextAndVirtualManifestBindings':53,'requiredCurrentRecoveryFilesMatched':len(required),'featureExtensionFilesCurrentHashExactParent':1774,'featureCppArtifactDeltaInTail':0,'archiveCapsBytes':16*1024**2,'perMemberCapBytes':4*1024**2,'memberCountCap':255,'postTailStaticSourcePeerOutsideImmutableTailSHA256':sha(staticPath.read_bytes()),'codeOrPayloadExecuted':False,'decryptionOrSecretCanaryReexecuted':False,'privateKeysOrSDKRead':False,'GLOrADBCalls':0,'originalFilesChanged':False,'scope':'Actual authenticated plaintextZIP and separately copied55bodies/public53text only. Root AES/Maze transport receipts remain their separately authenticated scope; this peer reads no encryption key and runs no payload or source collector.'};target=R/'closing-tail-data-peer.json';assert not target.exists();target.write_text(json.dumps(report,indent=2)+'\n');print(json.dumps({'SHA256':sha(target.read_bytes()),'members':55,'publicBindings':53,'requiredRecoveryFiles':len(required),'featureUnchanged':unchanged}))
if __name__=='__main__':main()
