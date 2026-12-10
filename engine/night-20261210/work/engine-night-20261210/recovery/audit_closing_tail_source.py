"""Read-only preflight of closing-tail source/current selection; no secrets/ZIP write."""
from pathlib import Path
from datetime import datetime,timezone
import ast,hashlib,json,zipfile
R=Path(__file__).resolve().parent;N=R.parent;W=N.parents[1]
def sha(b):return hashlib.sha256(b).hexdigest()
def fs(p):return Path('\\\\?\\'+str(p.absolute()))
def main():
 pins={}
 def pin(p):
  b=fs(p).read_bytes();pins[p.relative_to(W).as_posix()]=sha(b);return b
 sourcepath=R/'prepare_closing_tail.py';source=pin(sourcepath).decode();tree=ast.parse(source);mainnode=next(x for x in tree.body if isinstance(x,ast.FunctionDef)and x.name=='main')
 constants={n.targets[0].id:ast.literal_eval(n.value)for n in mainnode.body if isinstance(n,ast.Assign)and len(n.targets)==1 and isinstance(n.targets[0],ast.Name)and n.targets[0].id in('excluded','extensions')}
 excluded=constants['excluded'];extensions=constants['extensions'];feature={'.cpp','.h','.inc','.glsl','.vert','.frag','.dll','.so','.npz','.dff','.bin','.elf','.o','.obj','.exe','.dxbc','.cso','.rgba','.png','.record'}
 parent=Path.home()/'.codex/private/russia-rp-unified/engine-night-20261210/engine-night-checkpoint-20261210T012006Z-c66b3818.zip';obj=hashlib.sha256()
 with parent.open('rb')as f:
  for block in iter(lambda:f.read(1024**2),b''):obj.update(block)
 assert obj.hexdigest()=='f7e3032cf18146f8db7af09984d34b18e0349ab7b0a6374d2a04e076dec1525b'
 with zipfile.ZipFile(parent)as z:
  assert len(z.namelist())==len(set(z.namelist()))==3423;prior={i.filename:(i.file_size,sha(z.read(i.filename)))for i in z.infolist()};manifest=json.loads(z.read('NIGHT-CHECKPOINT.json'))
 files={};featurecount=0;eligible=0;unexpected=[];featurechanged=[];seen=set()
 for p0 in N.rglob('*'):
  rel=p0.relative_to(N);p=fs(p0)
  if not p.is_file()or p.is_symlink()or any(x in excluded for x in rel.parts)or p.suffix not in extensions or 'source-checkpoint-'in p.name or p.name in('source-checkpoint-public.json','closing-tail-public.json'):continue
  raw=p.read_bytes();assert p.read_bytes()==raw;name=p0.relative_to(W).as_posix();entry=(len(raw),sha(raw));seen.add(name);eligible+=1
  if p.suffix in feature:
   featurecount+=1
   if prior.get(name)!=entry:featurechanged.append(name)
  if prior.get(name)==entry:continue
  if not(name.startswith('work/engine-night-20261210/recovery/')or rel.as_posix()in{'status.json','record_progress.py','SESSION-RESULT.ru.txt','RECOVERY-FINAL.ru.txt'}):unexpected.append(name)
  files[name]=raw
 assert not featurechanged,('post-checkpoint feature drift',featurechanged)
 assert not unexpected,('unpermitted post-checkpoint metadata drift',unexpected)
 missing=[name for name in prior if name.startswith('work/engine-night-20261210/')and Path(name).suffix in feature and not any(x in excluded for x in Path(name).parts)and name not in seen];assert not missing,missing
 receipt=N/'snapshots/20261210T012006Z-c66b3818.json';receiptName=receipt.relative_to(W).as_posix();files[receiptName]=pin(receipt);assert receiptName not in prior and json.loads(files[receiptName])['sha256']==obj.hexdigest()
 pub=W/'work/engine-skin-20261210/publication-status.json';raw=pin(pub);name=pub.relative_to(W).as_posix()
 if prior.get(name)!=(len(raw),sha(raw)):files[name]=raw
 external=json.loads(pin(R/'evidence-external-dependencies-v2.json'));assert len(external['files'])==48
 for e in external['files']:assert prior[e['path']]==(e['bytes'],e['sha256'])and not e['path'].endswith(('libGame.so','.apk'))
 required=['prepare_closing_tail.py','audit_closing_tail_source.py','combine_checkpoint_v5.py','combine_checkpoint_v6.py','prepare_composition_v5.py','prepare_composition_v6.py','composition-v5-derivation.json','composition-v6-derivation.json','extract_source_layer.py','extraction-peer.json','rebuild_recovered.py','recovered-build-c66b3818.json','composition-portable-preflight-c66b3818.json','composition-portable-restore-c66b3818.json','composed-portable-members-c66b3818.json','portable-parent-extraction.json','composition-peer-v4/peer-review-v2.json','composition-peer-v4/rebuild-peer.json','composition-peer-v4/collector-chain-peer.json']
 closure=[]
 for name in required:
  path=R/name;raw=pin(path);key=path.relative_to(W).as_posix();assert key in files or prior.get(key)==(len(raw),sha(raw));closure.append({'path':key,'inClosingDeltaAtReview':key in files,'inParentMain':key in prior})
 portable=json.loads((R/'composition-portable-restore-c66b3818.json').read_bytes());assert portable['status']=='passed-actual-new-workspace-copy-and-hash'
 # Static source guards are inspected, never executed. No key/password files
 # are opened by this auditor and no claim that final canaries ran is made.
 requiredtokens=['1<len(files)<=254','all(len(raw)<=4*1024**2 for raw in files.values())','len(files)+1<=255','len(virtual)<=4*1024**2','sum(map(len,files.values()))+len(virtual)<=16*1024**2','key.hex().encode()','base64.b64encode(key)','renderer-source-aes256.key','keystore.pass',"ftp['password']","cfg['client']['password']","z.writestr('NIGHT-CHECKPOINT.json',virtual)","'path':'NIGHT-CLOSING-TAIL.json'","if len(raw)>1024**2:continue"]
 for token in requiredtokens:assert token in source,token
 assert source.index('len(files)+1<=255')<source.index("with zipfile.ZipFile(target,'x'")and source.index('Secret canary failed')<source.index("with zipfile.ZipFile(target,'x'")
 public=[]
 for name,raw in files.items():
  assert len(raw)<=4*1024**2
  if len(raw)<=1024**2:raw.decode('utf8');public.append(name)
 assert len(files)+1<=255 and sum(map(len,files.values()))<16*1024**2
 # Estimate exact-size manifest using the actual serialized AST dict without
 # evaluating secret/file/archive operations or writing any manifest/archive.
 metaAssign=next(x for x in mainnode.body if isinstance(x,ast.Assign)and any(isinstance(t,ast.Name)and t.id=='meta'for t in x.targets))
 meta=eval(compile(ast.Expression(metaAssign.value),'<reviewed-meta-expression>','eval'),{'datetime':datetime,'timezone':timezone,'sha':sha,'json':json},{'files':files,'feature_files':featurecount});virtual=(json.dumps(meta,indent=2)+'\n').encode();assert len(virtual)<=1024**2 and sum(map(len,files.values()))+len(virtual)<=16*1024**2
 target=R/'closing-tail-source-peer.json';result={'schema':'rrp-closing-tail-independent-source-peer-v1','createdUTC':datetime.now(timezone.utc).isoformat(),'status':'passed-source-and-current-selection-before-one-shot','blockersForStatedScope':[],'sourceBinding':pins,'reviewedCollectorSHA256':sha(source.encode()),'parentMainArchiveSHA256':obj.hexdigest(),'parentMainMembers':3423,'externalEvidenceMembersVerifiedAlreadyInParent':48,'eligibleCurrentFilesObserved':eligible,'featureFilesIndependentlyComparedToParent':featurecount,'featureDriftObserved':featurechanged,'priorFeatureFilesMissingObserved':missing,'unexpectedMetadataDriftObserved':unexpected,'snapshotReceiptExplicitlyIncluded':True,'requiredRecoveryClosure':closure,'currentDeltaFilesBeforeThisPeerReceipt':len(files),'currentDeltaPayloadBytes':sum(map(len,files.values())),'estimatedManifestBytesAtReview':len(virtual),'currentPublicTextPayloadsUTF8Under1MiB':len(public),'snapshotReceiptAndPublicationStatusGlobal4MiBCap':True,'finalManifestIncludedIn255Member16MiBGuards':True,'sourcePublicExportsBackupAVDPrivateOutsideCapture':True,'newPeerReceiptWillBeCapturedOnNextCollectorPass':True,'selfReferenceReview':'Collector excludes old/new public export filenames and snapshot directories,then explicitly adds the immutable parent snapshot receipt. New own preparationreceipt is created after ZIP and not self-required; source-peer metadata is captured at final one-shot. PrivateZIP usesNIGHT-CHECKPOINT; publicvirtual usesNIGHT-CLOSING-TAIL,so restore layers must extract separately.','secretCanarySourceReviewed':['actual32byteAES/rawlowerhex/base64','actualkeystorepassword','actualFTPpassword','actualDBpassword'],'secretMaterialReadByPeer':False,'actualFinalSecretCanariesExecutedByPeer':False,'archiveCreatedByPeer':False,'GL_ADB_NativeExecutedByPeer':False,'limits':['Static source review and read-only current-tree/parentZIP observation. Root must freeze final status/docs and execute source-bound one-shot; actual canary/AES/ZIP/decryption/MazeRETR checks remain later separate receipts.','Currentdelta counts intentionally precede this peerreceipt and later final status/closingmetadata. They are not an asserted finalarchive manifest. All featurecurrentfiles matched parentMain and all priorfeaturefiles remained present at review.','48explicit external evidence dependencies already match parentMain actualZIPmember bytes. Tail is a recovery/tooling/status delta and requires immutable parent246+Main layers/portablecomposition recipe; it does not duplicate features/nativebinaries.','4MiB/255members/16MiB include explicitreceipt/publicationstatus and serializedmanifest before archivewrite. Current eligiblepublictexts and virtualmanifest each fit1MiB; largertext remains encrypted-only.','No privatekey/password was opened or printed, no originalsource/artifact overwritten, no archive/ciphercreated, no native/GL/ADB/hooks executed by this peer.']}
 target.write_text(json.dumps(result,indent=2)+'\n');print(json.dumps({'status':result['status'],'sha256':sha(target.read_bytes()),'collectorSHA256':sha(source.encode()),'featuresUnchanged':featurecount,'deltaFilesBeforePeer':len(files),'deltaBytes':sum(map(len,files.values())),'manifestBytes':len(virtual)}))
if __name__=='__main__':main()
