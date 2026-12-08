"""Read-only staged243 review. No APK bodies, decompression or Git mutations."""
from pathlib import Path,PurePosixPath
import ast,hashlib,importlib.util,json,struct,sys
sys.dont_write_bytecode=True
ROOT=Path(__file__).resolve().parent;LATE=ROOT.parent;WS=LATE.parents[1];TOOLS=LATE/'release-tools';STAGE=TOOLS/'publication';PUB=STAGE/'release/2.4.3'
sys.path.insert(0,str(WS/'work/unified-launch-20261206/toolchain/python'))
FULL='b5c6f4ab04ee4e341cadcdb9c397a53315a3acdc10baf9f705470b56af1086ae';COMPAT='34b1b59168d76be4f69ec1e708392e5935757f7452abbe5c6d58e0861401d066';SOURCE='fe1bcc8924612b2c93df8853971ea7bfd5df4f3e2c4baeccdf7bac41a0e537f2';QA='1da9148be5affadb9d8d74fb50fbabd47d797c14f61abd2c9061f3985b401fb8'
def sha(b):return hashlib.sha256(b).hexdigest()
def filesha(p):
 h=hashlib.sha256()
 with p.open('rb')as f:
  for b in iter(lambda:f.read(1048576),b''):h.update(b)
 return h.hexdigest()
def module(name,path):
 s=importlib.util.spec_from_file_location(name,path);m=importlib.util.module_from_spec(s);s.loader.exec_module(m);return m
def main():
 assertions=[]
 def check(n,v):assert v,n;assertions.append({'name':n,'passed':True})
 manifest=json.loads((TOOLS/'publication-manifest.json').read_text());m=json.loads((PUB/'metadata.json').read_text());q=json.loads((PUB/'qa.json').read_text());backup=json.loads((PUB/'source-backup.json').read_text());review=json.loads((ROOT/'release-helper-independent-review.json').read_text())
 for name,pin in review['reviewedPins'].items():check('reviewed helper unchanged '+name,filesha(WS/name)==pin)
 check('publication manifest29 unique files',len(manifest['files'])==29==len({r['path']for r in manifest['files']}))
 seen=set();publicBytes=0
 for row in manifest['files']:
  name=row['path'];relative=PurePosixPath(name);check('canonical publication path '+name,not relative.is_absolute()and relative.as_posix()==name and all(p not in('','..','.')for p in relative.parts)and '\\'not in name and ':'not in name)
  p=STAGE
  for part in relative.parts:p=p/part;assert not p.is_symlink()
  check('manifest localFile confined '+name,p.resolve().is_relative_to(STAGE.resolve())and p.resolve()==Path(row['localFile']).resolve())
  check('bounded public file '+name,p.is_file()and 0<p.stat().st_size<=384000)
  data=p.read_bytes();check('manifest SHA256/gitBlob/bytes '+name,len(data)==row['bytes']and sha(data)==row['sha256']and hashlib.sha1(b'blob '+str(len(data)).encode()+b'\0'+data).hexdigest()==row['gitBlobSHA1']);seen.add(name);publicBytes+=len(data)
 actual={p.relative_to(STAGE).as_posix()for p in STAGE.rglob('*')if p.is_file()};check('no unmanifested public files',actual==seen)
 check('no key or raw archive/APK staged',not any(Path(n).suffix.lower()in('.key','.p12','.pfx','.jks','.apk','.zip')for n in seen))
 expectedPaths={'.github/workflows/publish-render-243.yml','release/2.4.3/metadata.json',*('release/2.4.3/'+n for n in m['payloads'])};check('exact staged inventory from payload metadata',seen==expectedPaths)
 v=module('rrp243_actual_staged_helper',PUB/'reconstruct.py');check('all pending markers resolved','PENDING_FROZEN'not in(PUB/'reconstruct.py').read_text());check('four frozen evidence digests',len(v.EXPECTED_EVIDENCE)==4)
 check('frozen profile/source/QA values',(v.EXPECTED_FULL_SHA256,v.EXPECTED_FULL_BYTES,v.EXPECTED_COMPAT_SHA256,v.EXPECTED_COMPAT_BYTES,v.EXPECTED_SOURCE_SHA256,v.EXPECTED_SOURCE_BYTES,v.EXPECTED_QA_SHA256)==(FULL,374865217,COMPAT,374799681,SOURCE,3912739,QA))
 v.payloads(m);check('actual staged helper validates every payload',True)
 native={n:{'sha256':r['sha256']}for n,r in m['profiles']['full']['modifiedEntries'].items()if n.endswith('.so')};v.validate_qa(m,native);check('actual staged helper validates immutable aggregate and4seals',True)
 check('immutable QA scope truth',filesha(PUB/'qa.json')==QA and q['appInstallationVerified']is False and q['physicalARMGameVerified']is False and q['actualGameFrameVerified']is False and q['androidNativeLoadVerified']is False and q['actualES2DriverQualified']is False and bool(q['qualificationScope']))
 uniqueSources={};evidence={}
 for row in q['validations']:
  seal=json.loads((PUB/row['name']).read_text());check('canonical seal bindings '+row['name'],seal['status']=='passed'and row['sourceBinding']==seal['sourceBinding']and row['artifactBinding']==seal['artifactBinding']and row['reportSHA256']==v.EXPECTED_EVIDENCE[row['name']])
  evidence[row['name']]=(PUB/row['name']).read_bytes()
  for path,pin in row['sourceBinding'].items():
   check('source binding is local relative '+path,not Path(path).is_absolute()and '..'not in PurePosixPath(path).parts)
   check('source current digest '+path,filesha(WS/path)==pin);uniqueSources[path]=pin
 check('no resource recapsule',m['resourceReference']==v.RESOURCE_REFERENCE and m['resourceReference']['release']=='russia-rp-v2.4.0'and not any(n.startswith('resource.part-')for n in m['payloads']))
 check('no installation claim in metadata',m['appInstallationVerified']is False)
 reports={p:json.loads((LATE/'build/game'/('243-'+p+'-build-report.json')).read_text())for p in('full','compat')}
 for profile,report in reports.items():
  row=m['profiles'][profile];check('profile metadata bound to frozen build report '+profile,row['sha256']==report['apkSHA256']and row['bytes']==report['apkBytes']and row['modifiedEntries']==report['modifiedEntries']and row['addedEntries']==report['addedEntries'])
  check('profile strict allowlist '+profile,set(row['modifiedEntries'])==({'AndroidManifest.xml'}|set(native)if profile=='full'else{'AndroidManifest.xml'})and set(row['addedEntries'])=={'assets/render-upgrade-243/feature.json'})
  ps=v.parts(m,row['compressed'],profile,v.MAX_FRAME_BYTES);h=hashlib.sha256();count=0
  for part in ps:
   with(PUB/part['name']).open('rb')as f:
    for data in iter(lambda:f.read(1048576),b''):count+=len(data);h.update(data)
  check('streamed capsule digest '+profile,count==row['compressed']['bytes']and h.hexdigest()==row['compressed']['sha256'])
 # Exact source cipher hash/header; do not copy/decrypt or read a private key.
 src=m['sourceBackup'];ps=v.parts(m,src,'source',v.MAX_SOURCE_BYTES);h=hashlib.sha256();count=0;header=b''
 for part in ps:
  with(PUB/part['name']).open('rb')as f:
   for data in iter(lambda:f.read(1048576),b''):
    if len(header)<60:header+=(data[:60-len(header)])
    count+=len(data);h.update(data)
 check('streamed cipher exact expected digest',count==3912739==backup['bytes']==src['bytes']and h.hexdigest()==SOURCE==backup['sha256']==src['sha256'])
 check('source AESGCM header matches receipt',header[:8]==b'RRPBK01\0'and struct.unpack_from('<Q',header,20)[0]==backup['plaintextBytes']==3912663 and header[28:60].hex()==backup['plaintextSHA256']and backup['plaintextBytes']+76==src['bytes'])
 check('source222members/keyprivate/roundtrip scope',backup['memberCount']==222 and all(backup[n]is True for n in('roundTripVerified','independentDecryptionVerified','allMemberHashesVerified'))and backup['privateKeyIncluded']is False and backup['keyUploaded']is False and backup['profileAPKSHA256']==q['profileAPKSHA256'])
 # Reproduce exactly the8 approved AST substitutions using actual staged inputs.
 prepare=ast.parse((TOOLS/'prepare_publication.py').read_text());loop=next(n for n in ast.walk(prepare)if isinstance(n,ast.For)and isinstance(n.iter,ast.List)and len(n.iter.elts)==8)
 def need(ok,message):
  if not ok:raise ValueError(message)
 ns={'helper':(TOOLS/'reconstruct_release.py').read_text(),'reports':reports,'backup':backup,'qbytes':(PUB/'qa.json').read_bytes(),'evidence':evidence,'sha':sha,'need':need};exec(compile(ast.Module(body=[loop],type_ignores=[]),'actual-staged-eight-freezes','exec'),ns)
 check('staged helper exact eight-substitution result',ns['helper'].replace('\r\n','\n')==(PUB/'reconstruct.py').read_text())
 wf=(STAGE/'.github/workflows/publish-render-243.yml').read_bytes();check('staged workflow exact reviewed template',wf==(TOOLS/'publish.template.yml').read_bytes())
 releaseAssets=[m['profiles'][p]['name']for p in('full','compat')]+['full-signature-verification.txt','compat-signature-verification.txt','verification.json','source.zip.enc']+['metadata.json','qa.json','source-backup.json','RENDER-REPORT.txt','RECOVERY.txt','decrypt_source_backup.cjs']+[r['name']for r in q['validations']]
 check('exact release upload16 unique names',len(releaseAssets)==16==len(set(releaseAssets)))
 # Last read guards a changing public staging tree before sealing this review.
 for row in manifest['files']:assert filesha(STAGE/row['path'])==row['sha256']
 report={'schema':'rrp-late-staged-release-independent-review-v1','status':'passed_pending_github_reconstruction','passed':True,'checks':len(assertions),'assertions':assertions,'publicationManifestSHA256':filesha(TOOLS/'publication-manifest.json'),'publicGitFiles':29,'publicStagingBytes':publicBytes,'stagedHelperSHA256':filesha(PUB/'reconstruct.py'),'metadataSHA256':filesha(PUB/'metadata.json'),'aggregateQA_SHA256':QA,'canonicalEvidenceSHA256':v.EXPECTED_EVIDENCE,'verifiedUniqueSourceBindings':len(uniqueSources),'sourceBindings':uniqueSources,'sourceCipherSHA256':SOURCE,'sourceCipherBytes':3912739,'sourceArchiveMembersRecorded':222,'privateKeyIncluded':False,'keyUploaded':False,'sourceArchiveDecryptedByThisReview':False,'sourceAuthenticationProof':'exact frozen cipher/header and publisher+independent222member decryption receipts; no key opened in this review','expectedAPKs':{'full':{'sha256':FULL,'bytes':374865217},'compat':{'sha256':COMPAT,'bytes':374799681}},'capsuleFrames':{p:m['profiles'][p]['compressed']for p in('full','compat')},'expectedReleaseAssets':releaseAssets,'expectedReleaseAssetCount':16,'APKFilesOpenedByThisReview':0,'wholeAPKBuffers':0,'actualStagedAPKReconstructionPerformed':False,'actualGitHubWorkflowRunVerified':False,'publicationPerformed':False,'appInstallationVerified':False,'actualGameCallerVerified':False,'physicalGameFrameVerified':False,'physicalPhoneFPSMeasured':False,'priorReviewSHA256':filesha(ROOT/'release-helper-independent-review.json'),'reviewScriptSHA256':filesha(Path(__file__)),'limits':['Actual GitHub reconstruction/decompression/signature verification and uploaded draft asset digest checks must pass before publishing.','No APK body was opened, no restoredAPK materialized and no liveGitHub operation was performed by this review.','Scope remains component/static only; no package installation or native Game caller/phone verification.']}
 (ROOT/'staged-release-independent-review.json').write_text(json.dumps(report,indent=2)+'\n');print(json.dumps({k:v for k,v in report.items()if k in('status','passed','checks','publicGitFiles','verifiedUniqueSourceBindings','expectedReleaseAssetCount','stagedHelperSHA256')}));print('reviewSHA256='+filesha(ROOT/'staged-release-independent-review.json'))
if __name__=='__main__':main()
