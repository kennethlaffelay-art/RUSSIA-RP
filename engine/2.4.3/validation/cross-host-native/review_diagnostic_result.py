"""Independent section-level diagnosis; never promotes failed fullfile identity."""
from pathlib import Path
import base64,hashlib,importlib.util,json,re,struct,sys
sys.dont_write_bytecode=True
ROOT=Path(__file__).resolve().parent;LATE=ROOT.parents[1]
s=importlib.util.spec_from_file_location('rrp_diag_public_api',LATE/'validation/public243/verify_public.py');net=importlib.util.module_from_spec(s);s.loader.exec_module(net)
COMMIT='f5d9663e2f49957a8553c23a30f651c7196e9cef';TREE='1721855c3b2492f7c72938a6c1daa2f6d6748bac';SUBTREE='70ed9b7dcbc433067eef3e23ffb952eb54d016b7';BASELINE='8155872ec7a60e3b3970578c105684927de4bbbea2807e958708455149f20cbd'
def sha(b):return hashlib.sha256(b).hexdigest()
def gitfile(path,pin):
 obj=net.public_json(net.API+'/contents/'+path+'?ref='+COMMIT);data=base64.b64decode(obj['content'].replace('\n',''),validate=True);assert sha(data)==pin and len(data)==obj['size'];return data
def main():
 logs=ROOT/'run48133145599-job147714417086-decoded.log';lines=[re.sub(r'^\ufeff?\d{4}-\d\d-\d\dT\S+\s','',x)for x in logs.read_text('utf8').splitlines()];begin='RRP_CROSS_HOST_243_DIAGNOSTIC_BEGIN';end='RRP_CROSS_HOST_243_DIAGNOSTIC_END';assert lines.count(begin)==lines.count(end)==1;i=lines.index(begin);assert lines.index(end)==i+2;proof=json.loads(lines[i+1])
 assert proof['status']=='failed'and proof['sourceCommit']==COMMIT and proof['windowsSectionProfileSHA256']==BASELINE and proof['sourceInputCount']==43
 run=json.loads((ROOT/'run48133145599-api.json').read_text());jobs=json.loads((ROOT/'run48133145599-jobs.json').read_text());assert run['id']==48133145599 and run['head_sha']==COMMIT and run['conclusion']=='failure'and jobs['jobs'][0]['id']==147714417086
 c=net.public_json(net.API+'/git/commits/'+COMMIT);assert c['tree']['sha']==TREE
 tree=net.public_json(net.API+'/git/trees/'+SUBTREE+'?recursive=1');assert tree['truncated']is False;blobs={x['path']:x for x in tree['tree']if x['type']=='blob'}
 baselineRaw=gitfile('engine/2.4.3/research/cross-host/windows-sections.json',BASELINE);baseline=json.loads(baselineRaw)
 scriptRaw=gitfile('engine/2.4.3/research/cross-host/verify_native_diagnostic.py','36984dff7acf0af9bafebfebd507baa6f55272bb2095259459061d9b3b189656')
 wfRaw=gitfile('.github/workflows/verify-native-diagnostic-243.yml','9cb04782036d6eb95066c7ca89a10f42fce5ef76c26179fb393a6f3335e369ff')
 reportRaw=gitfile('engine/2.4.3/build/scene-build-report.json','704cdb997ec940ece2498737b41caf15ae46d0f7cad2105a09f56478a4684b1e');report=json.loads(reportRaw);assert len(report['sourceSHA256'])==43
 for n,pin in report['sourceSHA256'].items():
  b=(LATE/n).read_bytes();assert sha(b)==pin and blobs[n]['sha']==hashlib.sha1(b'blob '+str(len(b)).encode()+b'\0'+b).hexdigest()
 results={}
 for abi,row in proof['ABIs'].items():
  assert row['staticContractPassed']is True and row['byteIdentical']is False and row['passed']is False
  expected=report['artifacts'][abi];raw=(LATE/expected['file']).read_bytes();assert sha(raw)==expected['sha256']==row['expectedSHA256']and len(raw)==expected['bytes']==row['expectedBytes']
  win=baseline['ABIs'][abi];assert win['sha256']==expected['sha256']and win['bytes']==expected['bytes']
  before={x['name']:x for x in win['sections']};after={x['name']:x for x in row['ELFSectionProfile']['sections']};assert len(before)==len(after)==27 and set(before)==set(after)
  differences={};payload=[];allocated=[];allocatedNonID=[]
  for name in sorted(before):
   b,a=before[name],after[name];changed=[f for f in('index','type','flags','address','offset','size','sha256')if b[f]!=a[f]]
   if changed:differences[name]=changed
   if any(x in changed for x in('type','flags','address','size','sha256')):payload.append(name)
   if b['flags']&2 or a['flags']&2:
    if changed:allocated.append(name)
    if name!='.note.gnu.build-id':
     assert not changed;allocatedNonID.append(name)
  assert set(payload)=={'.comment','.note.gnu.build-id'}and allocated==['.note.gnu.build-id']
  assert differences['.note.gnu.build-id']==['sha256']and not(before['.comment']['flags']&2)and not(after['.comment']['flags']&2)
  if raw[4]==2:ph=struct.unpack_from('<Q',raw,32)[0];entry,count=struct.unpack_from('<HH',raw,54)
  else:ph=struct.unpack_from('<I',raw,28)[0];entry,count=struct.unpack_from('<HH',raw,42)
  phsha=sha(raw[ph:ph+entry*count]);assert phsha==row['ELFSectionProfile']['programHeaderSHA256']
  assert set(row['exports'])==set(expected['jniExports'])and set(row['needed'])==set(expected['needed'])and all(x>=16384 for x in row['loadAlignment'])
  results[abi]={'actualSHA256':row['actualSHA256'],'expectedSHA256':row['expectedSHA256'],'actualBytes':row['actualBytes'],'expectedBytes':row['expectedBytes'],'fullFileByteIdentical':False,'sectionsChecked':27,'independentlyComparedSectionDifferences':differences,'sectionPayloadOrAddressDifferences':payload,'allocatedSectionDifferences':allocated,'allAllocatedSectionFieldsAndPayloadsExceptBuildIDExact':True,'exactAllocatedNonBuildIDSectionCount':len(allocatedNonID),'programHeaderBytesExact':True,'programHeaderSHA256':phsha,'actual3JNI':row['exports'],'actualNEEDED':row['needed'],'actualLOADAlignment':row['loadAlignment'],'WindowsComment':win['comment'],'LinuxComment':row['ELFSectionProfile']['comment']}
 out={'schema':'rrp-linux-cross-host-native-diagnostic-independent-v1','status':'diagnosed_section_metadata_difference_full_sha_still_failed','diagnosticReviewPassed':True,'workflowID':run['id'],'workflowURL':run['html_url'],'jobID':147714417086,'workflowConclusion':'failure','sourceCommit':COMMIT,'sourceRootTree':TREE,'sourceSubtree':SUBTREE,'sourceInputCountVerified':43,'sourceBuildReportSHA256':sha(reportRaw),'executedDiagnosticSourceSHA256':sha(scriptRaw),'workflowSourceSHA256':sha(wfRaw),'WindowsBaselineSHA256':BASELINE,'ABIResults':results,'actualCrossHostWholeFileIdentityVerified':False,'originalStrictFailurePreserved':True,'originalFailureReceiptSHA256':net.sha(ROOT/'run48131534949-independent-review.json'),'rawDecodedLogSHA256':net.sha(logs),'runAPI_SHA256':net.sha(ROOT/'run48133145599-api.json'),'jobsAPI_SHA256':net.sha(ROOT/'run48133145599-jobs.json'),'reviewScriptSHA256':net.sha(Path(__file__)),'NDKArchive':proof['NDKArchive'],'LinuxBinariesDownloadedLocally':False,'localNDKDownloaded':False,'releasedAPKOrRuntimeChanged':False,'actualGameFrameVerified':False,'AndroidNativeLoadVerified':False,'appInstallationVerified':False,'limits':['This independently establishes equality of named SHF_ALLOC section payloads/addresses/types/flags/offsets except only the buildID hash, plus exact programheader bytes.','It does not establish whole PT_LOAD image identity: ELF fileheader e_shoff and gaps/padding are not captured as namedsections by this diagnostic.','Fullfile SHA and signedWindows artifacts remain distinct; no threshold or original strictCI was weakened.','No behavioral equivalence, Game/driver, physical phone, APK installation or FPS proof.']}
 target=ROOT/'run48133145599-independent-review.json';assert not target.exists();target.write_text(json.dumps(out,indent=2)+'\n');print(json.dumps({'status':out['status'],'sourceInputs':43,'ABIs':{k:v['sectionPayloadOrAddressDifferences']for k,v in results.items()},'sha256':net.sha(target)}))
if __name__=='__main__':main()
