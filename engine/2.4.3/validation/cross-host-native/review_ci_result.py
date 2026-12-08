"""Bind failed Linux CI observations to exact public Git inputs; no binaries fetched."""
from pathlib import Path
import base64,hashlib,importlib.util,json,re,sys
sys.dont_write_bytecode=True
ROOT=Path(__file__).resolve().parent;LATE=ROOT.parents[1];WS=LATE.parents[1]
spec=importlib.util.spec_from_file_location('rrp_cross_ci_public_api',LATE/'validation/public243/verify_public.py');net=importlib.util.module_from_spec(spec);spec.loader.exec_module(net)
COMMIT='04f50428999db071a4e3ac61425bc6eae72a52f4';TREE='73ea25f3547be7717cf33d7b910d79bdb108e322';SUBTREE='6cfb2a70ada36d7fa09c8a13baad564717275242'
def sha(b):return hashlib.sha256(b).hexdigest()
def get_file(path,pin):
 obj=net.public_json(net.API+'/contents/'+path+'?ref='+COMMIT);assert obj['encoding']=='base64';data=base64.b64decode(obj['content'].replace('\n',''),validate=True);assert len(data)==obj['size']and sha(data)==pin
 assert hashlib.sha1(b'blob '+str(len(data)).encode()+b'\0'+data).hexdigest()==obj['sha'];return data,obj['sha']
def main():
 log=ROOT/'run48131534949-job147708704596-decoded.log';text=log.read_text('utf8');lines=[re.sub(r'^\ufeff?\d{4}-\d\d-\d\dT\S+\s','',x)for x in text.splitlines()]
 assert lines.count('RRP_CROSS_HOST_243_BEGIN')==lines.count('RRP_CROSS_HOST_243_END')==1
 start=lines.index('RRP_CROSS_HOST_243_BEGIN');end=lines.index('RRP_CROSS_HOST_243_END');assert end==start+2;proof=json.loads(lines[start+1]);assert proof['status']=='failed'and proof['sourceCommit']==COMMIT and proof['sourceInputCount']==43
 run=json.loads((ROOT/'run48131534949-api.json').read_text());jobs=json.loads((ROOT/'run48131534949-jobs.json').read_text());assert run['id']==48131534949 and run['head_sha']==COMMIT and run['status']=='completed'and run['conclusion']=='failure';job=jobs['jobs'][0];assert job['id']==147708704596 and job['conclusion']=='failure'
 steps={x['name']:x['conclusion']for x in job['steps']};assert steps['Fetch and authenticate official Linux NDK r27d']=='success'and steps['Compile Git-object inputs and compare both exact ARM artifacts']=='failure'
 commit=net.public_json(net.API+'/git/commits/'+COMMIT);assert commit['sha']==COMMIT and commit['tree']['sha']==TREE
 tree=net.public_json(net.API+'/git/trees/'+SUBTREE+'?recursive=1');assert tree['truncated']is False;blobs={x['path']:x for x in tree['tree']if x['type']=='blob'}
 buildRaw,buildBlob=get_file('engine/2.4.3/build/scene-build-report.json','704cdb997ec940ece2498737b41caf15ae46d0f7cad2105a09f56478a4684b1e');report=json.loads(buildRaw);assert len(report['sourceSHA256'])==43
 for name,pin in report['sourceSHA256'].items():
  raw=(LATE/name).read_bytes();assert sha(raw)==pin;blob=hashlib.sha1(b'blob '+str(len(raw)).encode()+b'\0'+raw).hexdigest();assert blobs[name]['sha']==blob and blobs[name]['size']==len(raw)
 scriptRaw,scriptBlob=get_file('engine/2.4.3/research/cross-host/verify_native.py','6da02336b7180627b7b7f5ca126f47780a2dfcb296d5a64f61321b3e9a5a8d76')
 workflowRaw,workflowBlob=get_file('.github/workflows/verify-native-243.yml','4c37fc6f0a8ca1aea3f794db6c85488a8f05e0f191f5ee5c5348dd5ecbc5a05a')
 differences={}
 for abi,row in proof['ABIs'].items():
  expected=report['artifacts'][abi];assert row['error']=='Cross-host output differs from signed243 artifact'and row['passed']is False and row['byteIdentical']is False
  assert row['expectedSHA256']==expected['sha256']and row['expectedBytes']==expected['bytes'];differences[abi]={**row,'byteCountDelta':row['actualBytes']-row['expectedBytes']}
 assert set(differences)=={'armeabi-v7a','arm64-v8a'}and differences['armeabi-v7a']['byteCountDelta']==-156 and differences['arm64-v8a']['byteCountDelta']==-160
 assert proof['NDKArchive']=={'bytes':663956036,'primaryURL':'https://dl.google.com/android/repository/android-ndk-r27d-linux.zip','sha1':'22105e410cf29afcf163760cc95522b9fb981121','sha256':'601246087a682d1944e1e16dd85bc6e49560fe8b6d61255be2829178c8ed15d9'}
 out={'schema':'rrp-linux-cross-host-native-independent-result-v1','status':'failed_exact_byte_identity','reviewIntegrityPassed':True,'workflowID':run['id'],'workflowURL':run['html_url'],'jobID':job['id'],'sourceCommit':COMMIT,'sourceRootTree':TREE,'sourceSubtree':SUBTREE,'publicSourceInputsVerified':43,'sourceBuildReportSHA256':sha(buildRaw),'buildReportGitBlob':buildBlob,'actualExecutedScriptSHA256':sha(scriptRaw),'scriptGitBlob':scriptBlob,'actualWorkflowSHA256':sha(workflowRaw),'workflowGitBlob':workflowBlob,'NDKChecksumsAndSizePassedInCI':True,'NDKArchive':proof['NDKArchive'],'ABIResults':differences,'concreteFailure':'Both ABI compile/strip outputs differ in exactSHA256 and byte count from frozen Windows-signed243 scene libraries. Underlying section/content cause not established by this log.','staticGateObservation':{'ELFMachineAnd3ExportsAndSixNEEDEDAndLOAD16KiBGatesReachedBeforeMismatch':True,'basis':'The exact public script6da0 performs these assertions before the final unique Cross-host-output-differs assertion. They completed before that exception; detailedactual lists were assigned only after the failing assertion and are not present in the originalCIJSON.','detailedStaticValuesPublishedInOriginalJSON':False},'actualCrossHostByteIdentityVerified':False,'runtimeOrReleasedAPKChanged':False,'LinuxBinariesDownloadedLocally':False,'LinuxBinarySectionDiffPerformed':False,'actualGameFrameVerified':False,'androidNativeLoadVerified':False,'appInstallationVerified':False,'localNDKDownloadPerformed':False,'rawDecodedLogSHA256':net.sha(log),'rawLogEncoding':'UTF8 decodedGitHubjoblog, preserved timestamps and masked token placeholders','runAPI_SHA256':net.sha(ROOT/'run48131534949-api.json'),'jobsAPI_SHA256':net.sha(ROOT/'run48131534949-jobs.json'),'parsedCIJSON':proof,'reviewScriptSHA256':net.sha(Path(__file__)),'limits':['Source/build/result integrity only; failure is retained, no threshold or signed artifact was changed.','No semantic equivalence, section-only explanation, Game regression or binary tampering conclusion is justified by differing wholefile hashes alone.','Static gate completion is inferred from exact verified code control flow; no unreported actualexport/dependency/alignment values are invented.']}
 target=ROOT/'run48131534949-independent-review.json';assert not target.exists();target.write_text(json.dumps(out,indent=2)+'\n');print(json.dumps({'status':out['status'],'sourceInputs':43,'sha256':net.sha(target)}))
if __name__=='__main__':main()
