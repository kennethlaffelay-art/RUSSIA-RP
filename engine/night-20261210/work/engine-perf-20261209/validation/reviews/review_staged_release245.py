"""Read-only staged245 verification; no reconstruction/full APK buffers/network."""
from pathlib import Path
import hashlib,importlib.util,json,re,struct,sys
sys.dont_write_bytecode=True
OUT=Path(__file__).resolve().parent;ROOT=OUT.parents[1];W=ROOT.parents[1];STAGE=ROOT/'release-tools/publication/release/2.4.5'
sys.path.insert(0,str(W/'work/unified-launch-20261206/toolchain/python'))
import zstandard
def sha(b):return hashlib.sha256(b).hexdigest()
def file_sha(p):
 h=hashlib.sha256()
 with p.open('rb')as f:
  for b in iter(lambda:f.read(1048576),b''):h.update(b)
 return h.hexdigest()
def read(p):return json.loads(p.read_text('utf8'))
def main():
 checks=[]
 def ok(n,v):assert v,n;checks.append(n)
 publication=ROOT/'release-tools/publication-manifest.json';j=read(publication);m=read(STAGE/'metadata.json');q=read(STAGE/'qa.json');backup=read(STAGE/'source-backup.json')
 ok('39 Git files',j['schema']=='rrp-render245-publication-v1'and len(j['files'])==39 and len({r['path']for r in j['files']})==39)
 for row in j['files']:
  p=Path(row['localFile']);b=p.read_bytes();ok('Git publication '+row['path'],p.resolve().is_relative_to((ROOT/'release-tools/publication').resolve())and not p.is_symlink()and len(b)==row['bytes']and sha(b)==row['sha256']and hashlib.sha1(b'blob '+str(len(b)).encode()+b'\0'+b).hexdigest()==row['gitBlobSHA1']);ok('only245 path '+row['path'],row['path'].startswith('release/2.4.5/')or row['path']=='.github/workflows/publish-render-245.yml')
 ok('target identity99/base244',m['version']=='2.4.5'and m['versionCode']==99 and(m['base']['name'],m['base']['bytes'],m['base']['sha256'])==('RUSSIA-RP-2.4.4.apk',375250325,'3bc8dba8a0b89bda86df9f20c20fadcd7459d9aac205bf0cd8842cd2d036f04d'))
 ok('QA exact immutable aggregate',file_sha(STAGE/'qa.json')==file_sha(ROOT/'qa.json')=='87bb261b313443cb11283b86d07a03c19be55590af42a6dd1deb6b6db3b4615b')
 expected_profiles={'full':('f08bf434f1c454166a2da72baa3d41f581ca3bb86c5555541f943ed2d88a2b31',375270889),'compat':('2e849236a6847a33ff3afba368ee5878062f232850404954781e0e41702e3b55',375250409)}
 for profile,(digest,count)in expected_profiles.items():
  p=m['profiles'][profile];ok('frozen profile '+profile,(p['sha256'],p['bytes'])==(digest,count)and q['profileAPKSHA256'][profile]==digest);ok('profile99 '+profile,p['versionCode']==99 if 'versionCode'in p else p['version'].startswith('2.4.5'))
 names={r['name']for r in q['validations']};expected_names={'selector-optimization-independent-qualification.json','shader-byte-equivalence-independent-qualification.json','graphics245-integration-independent-qualification.json','scene245-abi-independent-qualification.json','apk245-static-independent-qualification.json'};ok('five canonical seals',names==expected_names and len(q['validations'])==5)
 evidence={}
 for row in q['validations']:
  n=row['name'];h=file_sha(STAGE/n);ok('immutable seal '+n,h==row['reportSHA256']==file_sha(ROOT/'validation/qualification'/n));evidence[n]=h
 text=(ROOT/'release-tools/reconstruct_release.py').read_text('utf8');replacements=[("EXPECTED_FULL_SHA256='PENDING_FROZEN_FULL_APK'","EXPECTED_FULL_SHA256="+repr(m['profiles']['full']['sha256'])),('EXPECTED_FULL_BYTES=0','EXPECTED_FULL_BYTES='+str(m['profiles']['full']['bytes'])),("EXPECTED_COMPAT_SHA256='PENDING_FROZEN_COMPAT_APK'","EXPECTED_COMPAT_SHA256="+repr(m['profiles']['compat']['sha256'])),('EXPECTED_COMPAT_BYTES=0','EXPECTED_COMPAT_BYTES='+str(m['profiles']['compat']['bytes'])),("EXPECTED_SOURCE_SHA256='PENDING_FROZEN_ENCRYPTED_SOURCE'","EXPECTED_SOURCE_SHA256="+repr(m['sourceBackup']['sha256'])),('EXPECTED_SOURCE_BYTES=0','EXPECTED_SOURCE_BYTES='+str(m['sourceBackup']['bytes'])),("EXPECTED_QA_SHA256='PENDING_FROZEN_QA'","EXPECTED_QA_SHA256="+repr(file_sha(STAGE/'qa.json'))),('EXPECTED_EVIDENCE={}','EXPECTED_EVIDENCE='+repr(dict(sorted(evidence.items()))))]
 for before,after in replacements:ok('unique frozen marker '+before,text.count(before)==1);text=text.replace(before,after)
 ok('exact eight reviewed substitutions only',(STAGE/'reconstruct.py').read_text('utf8')==text and'PENDING_FROZEN'not in text)
 spec=importlib.util.spec_from_file_location('staged245_reviewed_decoder',STAGE/'reconstruct.py');decoder=importlib.util.module_from_spec(spec);spec.loader.exec_module(decoder);decoder.payloads(m);ok('actual decoder all37 payload descriptors',len(m['payloads'])==37)
 native={n:{'sha256':r['sha256']}for n,r in m['profiles']['full']['modifiedEntries'].items()if n.endswith('librrpshadows.so')};decoder.validate_qa(m,native);ok('actual decoder final QA/native/source/artifact gates',len(native)==2)
 streams=[('full',m['profiles']['full']['compressed'],decoder.MAX_FRAME_BYTES),('compat',m['profiles']['compat']['compressed'],decoder.MAX_FRAME_BYTES),('source',m['sourceBackup'],decoder.MAX_SOURCE_BYTES)]
 for name,row,bound in streams:
  parts=decoder.parts(m,row,name,bound);h=hashlib.sha256();count=0;prefix=b''
  for part in parts:
   p=STAGE/part['name'];b=p.read_bytes();ok('bounded part '+part['name'],len(b)==part['bytes']<=384000 and sha(b)==part['sha256']);prefix=(prefix+b)[:60];h.update(b);count+=len(b)
  ok('stream joined digest '+name,count==row['bytes']and h.hexdigest()==row['sha256'])
  if name!='source':
   params=zstandard.get_frame_parameters(prefix);ok('frame allocation '+name,params.content_size==m['profiles'][name]['bytes']and params.window_size<=512*1024**2)
  else:
   ok('cipher exact reviewed identity',(count,h.hexdigest())==(8301181,'dd13f588e60d99d27ac950a579d2c89355ceca7613068308543176c23593a73c'));ok('cipher header matches plaintext ZIP receipt',prefix[:8]==b'RRPBK01\0'and struct.unpack_from('<Q',prefix,20)[0]==backup['plaintextBytes']==8301105 and prefix[28:60].hex()==backup['plaintextSHA256']=='236150870e5f981d3e7fc0bf400f9ce2e480dc3b3a1d3199016ff99710f70c78')
 ok('source verification flags',all(backup[k]is True for k in('roundTripVerified','independentDecryptionVerified','allMemberHashesVerified'))and backup['privateKeyIncluded']is False and backup['keyUploaded']is False and backup['memberCount']==541 and backup['profileAPKSHA256']==q['profileAPKSHA256'])
 ok('immutable resource240',m['resourceReference']==decoder.RESOURCE_REFERENCE and m['resourceReference']['release']=='russia-rp-v2.4.0')
 workflow=ROOT/'release-tools/publication/.github/workflows/publish-render-245.yml';wf=workflow.read_text('utf8');ok('workflow exact reviewed template',wf==(ROOT/'release-tools/publish.template.yml').read_text('utf8'))
 for name,condition in [('branch perf','codex/engine-perf-20261209'in wf),('reconstruct before draft',wf.index('python release/2.4.5/reconstruct.py')<wf.index('gh release create --verify-tag')),('strict404 tag preflight','if e.code!=404:raise'in wf),('explicit new tag POST','gh api --method POST'in wf),('postdraft bounded exact ref',"obj['sha']==os.environ['GITHUB_SHA']"in wf),('digest before publish',wf.index("(a['size'],a.get('digest'))==expected[a['name']]")<wf.index('gh release edit')),('nooverwrite noforce','--force'not in wf and'--clobber'not in wf),('same signed base','russia-rp-v2.4.4 --repo'in wf and decoder.BASE_SHA256 in wf),('checkout no credentials','persist-credentials: false'in wf)]:ok('workflow '+name,condition)
 fixed=[m['profiles'][p]['name']for p in('full','compat')]+[m['sourceBackup']['name'],'metadata.json','qa.json','source-backup.json','RENDER-REPORT.txt','RECOVERY.txt','decrypt_source_backup.cjs',*sorted(names)];public=fixed+['verification.json','full-signature-verification.txt','compat-signature-verification.txt'];ok('17 exact planned output assets',len(public)==len(set(public))==17)
 ok('no false installation/Game claims',q['appInstallationVerified']is False and q['compatInstallationVerified']is False and q['physicalARMGameVerified']is False and q['actualGameFrameVerified']is False and m['appInstallationVerified']is False)
 report={'schema':'rrp245-staged-publication-independent-readonly-review-v1','status':'passed-staged-bindings-scope','checkCount':len(checks),'checks':checks,'GitFileCount':39,'plannedPublicAssets':sorted(public),'plannedPublicAssetCount':17,'sourceBinding':{'reviewerSHA256':file_sha(Path(__file__)),'decoderTemplateSHA256':file_sha(ROOT/'release-tools/reconstruct_release.py'),'stagedDecoderSHA256':file_sha(STAGE/'reconstruct.py'),'workflowSHA256':file_sha(workflow)},'artifactBinding':{'publicationManifestSHA256':file_sha(publication),'metadataSHA256':file_sha(STAGE/'metadata.json'),'QASHA256':file_sha(STAGE/'qa.json'),'sourceCipherSHA256':m['sourceBackup']['sha256'],'sourceCipherBytes':m['sourceBackup']['bytes'],'profileAPKSHA256':q['profileAPKSHA256']},'productionAPKBodyRead':False,'APKReconstructionExecuted':False,'keysRead':False,'AESRepeated':False,'GitChanged':False,'releasePublished':False,'actualGame':False,'findings':[],'limits':['Read-only staging/source/metadata and streaming transport parts; no signed APK materialization or full-APK rehash/CRC/signature execution. Canonical static seals and root roundtrip receipts carry those checks.','Actual GitHub Actions reconstruction, remote tag/draft/assets/publication and download integrity remain later independent gates, not performed here.','Only the17planned output asset inventory is asserted; three generated signature/verification reports appear after successful GHA reconstruction.']}
 p=OUT/'staged245-owner-independent-review.json';assert not p.exists();p.write_text(json.dumps(report,indent=2)+'\n','utf8');print(json.dumps({'status':report['status'],'checks':len(checks),'sha256':file_sha(p)}))
if __name__=='__main__':main()
