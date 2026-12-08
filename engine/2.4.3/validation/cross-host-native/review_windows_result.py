"""Independent cloud-Windows native result, or honest deadline-pending state."""
from pathlib import Path
import base64,hashlib,importlib.util,json,re,sys
sys.dont_write_bytecode=True
ROOT=Path(__file__).resolve().parent;LATE=ROOT.parents[1]
s=importlib.util.spec_from_file_location('rrp_win_cloud_public_api',LATE/'validation/public243/verify_public.py');net=importlib.util.module_from_spec(s);s.loader.exec_module(net)
COMMIT='a53c304bfc1f0b6ee239fe66c4f67eb457ecdc0c';TREE='e0d6075b9782a40c3580f9639d0d903d08ed6137';SUBTREE='1b94138d8cc0af1d384ee4aa931381444f6f4aea';RUN=48134876961
def sha(b):return hashlib.sha256(b).hexdigest()
def get_file(path,pin):
 obj=net.public_json(net.API+'/contents/'+path+'?ref='+COMMIT);data=base64.b64decode(obj['content'].replace('\n',''),validate=True);assert sha(data)==pin and len(data)==obj['size'];return data
def main():
 runPath=ROOT/f'run{RUN}-api.json';jobPath=ROOT/f'run{RUN}-jobs.json';run=json.loads(runPath.read_text());jobs=json.loads(jobPath.read_text());assert run['id']==RUN and run['head_sha']==COMMIT
 log=ROOT/f'run{RUN}-decoded.log';out={'schema':'rrp-windows-cloud-native-independent-result-v1','workflowID':RUN,'workflowURL':run['html_url'],'sourceCommit':COMMIT,'sourceRootTree':TREE,'sourceSubtree':SUBTREE,'workflowConclusion':run['conclusion'],'workflowStatus':run['status'],'actualGameFrameVerified':False,'androidNativeLoadVerified':False,'appInstallationVerified':False,'releasedAPKOrRuntimeChanged':False,'localNDKDownloaded':False,'LinuxByteIdentityFailureRemainsPreserved':True,'runAPI_SHA256':net.sha(runPath),'jobsAPI_SHA256':net.sha(jobPath),'reviewScriptSHA256':net.sha(Path(__file__))}
 if run['status']!='completed' or not log.exists():
  out.update(status='pending_at_final_save_deadline',exactNativeByteRebuildVerified=False,reason='No completed job log/result available before18:56UTC save cutoff; no pass inferred.')
 else:
  lines=[re.sub(r'^\ufeff?\d{4}-\d\d-\d\dT\S+\s','',x)for x in log.read_text('utf8').splitlines()];begin='RRP_CROSS_HOST_243_WINDOWS_BEGIN';end='RRP_CROSS_HOST_243_WINDOWS_END';assert lines.count(begin)==lines.count(end)==1;i=lines.index(begin);assert lines.index(end)==i+2;proof=json.loads(lines[i+1]);assert proof['sourceCommit']==COMMIT and proof['hostPlatform']=='win32'
  out['rawDecodedLogSHA256']=net.sha(log);out['parsedCIJSON']=proof
  if proof['status']!='passed':out.update(status='failed_cloud_native_rebuild',exactNativeByteRebuildVerified=False)
  else:
   assert run['conclusion']=='success'and proof['sourceInputCount']==43 and proof['sourceBuildReportSHA256']=='704cdb997ec940ece2498737b41caf15ae46d0f7cad2105a09f56478a4684b1e'
   commit=net.public_json(net.API+'/git/commits/'+COMMIT);assert commit['tree']['sha']==TREE;tree=net.public_json(net.API+'/git/trees/'+SUBTREE+'?recursive=1');assert tree['truncated']is False;blobs={x['path']:x for x in tree['tree']if x['type']=='blob'}
   raw=get_file('engine/2.4.3/build/scene-build-report.json',proof['sourceBuildReportSHA256']);report=json.loads(raw);assert len(report['sourceSHA256'])==43
   for n,pin in report['sourceSHA256'].items():
    b=(LATE/n).read_bytes();assert sha(b)==pin and blobs[n]['sha']==hashlib.sha1(b'blob '+str(len(b)).encode()+b'\0'+b).hexdigest()
   script=get_file('engine/2.4.3/research/cross-host/verify_native_windows.py','fe332a3ecf12200930b676de978ae2244e10d7f380266933a18b3004ab45b9f5');wf=get_file('.github/workflows/verify-native-windows-243.yml','f369f5f4d4ce143a90a8dc99a05bbdb27065670aff16a86a712102c2314a3a7b')
   assert proof['NDKArchive']=={'bytes':781506724,'primaryURL':'https://dl.google.com/android/repository/android-ndk-r27d-windows.zip','sha1':'56607cbccd3642d4a1991f6bb3114a00f884f426','sha256':'82094f53e66a76b6a9ec4fc35a5076091a92de3b91d13c5d4a7cfdb226304c59'}
   assert set(proof['ABIs'])=={'armeabi-v7a','arm64-v8a'}
   for abi,row in proof['ABIs'].items():
    expected=report['artifacts'][abi];assert row['passed']is True and row['byteIdentical']is True and row['staticContractPassed']is True
    assert row['actualSHA256']==row['expectedSHA256']==expected['sha256']and row['actualBytes']==row['expectedBytes']==expected['bytes']
    assert set(row['exports'])==set(expected['jniExports'])and set(row['needed'])==set(expected['needed'])and all(x>=16384 for x in row['loadAlignment'])
   out.update(status='passed_exact_independent_windows_cloud_native_rebuild',exactNativeByteRebuildVerified=True,sourceInputsVerified=43,executedScriptSHA256=sha(script),workflowSHA256=sha(wf),NDKArchive=proof['NDKArchive'],ABIs=proof['ABIs'])
 out['limits']=['IndependentWindows cloud cross-compilation of two native libraries only. No APK rebuilding, package installation, Game, Android driver or physical phone is implied.','The separate Linux fullfile comparison remains failed, with metadata section differences diagnosed in its immutable receipts.','Deadline-pending or failed status is preserved rather than inferred as success.']
 target=ROOT/f'run{RUN}-independent-review.json';assert not target.exists();target.write_text(json.dumps(out,indent=2)+'\n');print(json.dumps({'status':out['status'],'sha256':net.sha(target)}))
if __name__=='__main__':main()
