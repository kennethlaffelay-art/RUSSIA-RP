"""Independent saved CI/source/ELF closure; no network/build/payload/driver."""
from pathlib import Path
from datetime import datetime,timezone
import ast,hashlib,json,re,struct,subprocess
R=Path(__file__).resolve().parent;N=R.parents[1];W=N.parents[1];A=N/'cloud-native'
BIN=Path('C:/Users/vladi/Documents/Codex/rrp-ndk-r27d/toolchains/llvm/prebuilt/windows-x86_64/bin')
def sha(b):return hashlib.sha256(b).hexdigest()
def main():
 pins={}
 def pin(path,expected=None,size=None):
  b=path.read_bytes();actual=sha(b);assert expected is None or actual==expected;assert size is None or len(b)==size;pins[path.relative_to(W).as_posix()]=actual;return b
 def load(path,expected=None):return json.loads(pin(path,expected))
 def bindreport(report):
  for name,digest in report['sourceBinding'].items():pin(W/name,digest)
 manifest=load(A/'inputs.json','b7ceb9744ae17a85a7a05c285c26efec5524e724b7226eeb1352713e0ca31840');helper=pin(A/'verify_components_windows.py','854e11c1ddf0fee5705f3c95b5768c1b1172c6aea3913da5be4eff21171476fb').decode()
 cloud=load(A/'cloud-success-proof.json');log=load(A/'cloud-success-log.json');failed=load(A/'failed-checkout-48438362886.json');checkpoint=load(A/'source-git-checkpoint.json')
 assert cloud['status']=='passed'and not cloud['localDryRun']and cloud['officialArchiveVerifiedInThisRun']and cloud['allSourcePinsVerifiedBeforeCompile']and cloud['allSourcePinsUnchangedAfterCompile']
 assert cloud['verificationSourceSHA256']==sha(pin(A/'verify_components_windows.py'))and cloud['sourceManifestSHA256']==sha(pin(A/'inputs.json'))
 assert cloud['sourceCommit']==checkpoint['workflowFixCommit']=='1cb2bc8f57a39b1992ac640cf6db7b09c42520cb'and log['runID']==48438728774 and log['jobID']==148784409365
 for flag in ('payloadExecuted','AndroidOrGraphicsDriverExecuted','actualGame','runtimeEnabled','privateKeysRead'):assert not cloud[flag]
 bindreport(cloud);assert len(cloud['sourceBinding'])==cloud['sourceInputs']==15
 clean=[re.sub(r'^\S+Z ','',line)for line in log['content'].splitlines()];begin=clean.index('RRP_NIGHT_COMPONENTS_BEGIN');end=clean.index('RRP_NIGHT_COMPONENTS_END');assert end==begin+2 and json.loads(clean[begin+1])==cloud
 cirows=[json.loads(line)for line in clean if line.startswith('{"project":')];assert len(cirows)==6
 assert cloud['sourceCommit']in log['content']and 'core.longpaths true'in log['content']and 'sparse-checkout set .github'in log['content']
 ndk=manifest['NDK'];assert cloud['NDK']==ndk and ndk['bytes']==781506724 and ndk['revision']=='27.3.13750724'and ndk['sha1']=='56607cbccd3642d4a1991f6bb3114a00f884f426'and ndk['sha256']=='82094f53e66a76b6a9ec4fc35a5076091a92de3b91d13c5d4a7cfdb226304c59'
 old=pin(A/'verify-components-night.yml','732a39651bbdd0128a43b3b78eb824c0732f66750abc59ae8debdbc8e94b22c0').decode();new=pin(A/'verify-components-night-v2.yml','3b9e2ded6f51506dc375961d19eb9eafcb5ce98095386d955b11a1c1f500cb3b').decode();derivation=load(A/'workflow-v2-derivation.json');public=load(A/'workflow-v2-public.json')
 inverse=new.replace('      - name: Allow long paths in this disposable Windows runner\n        run: git config --global core.longpaths true\n','').replace('          sparse-checkout: |\n            .github\n          sparse-checkout-cone-mode: true\n','');assert inverse==old
 assert public['content']==new and public['bytes']==len(new.encode())and public['gitBlobSHA1']==hashlib.sha1(b'blob '+str(len(new.encode())).encode()+b'\0'+new.encode()).hexdigest()==checkpoint['workflowFixGitBlobSHA1']
 assert derivation['parentWorkflowSHA256']==sha(old.encode())and derivation['workflowSHA256']==sha(new.encode())and not derivation['compilerHelperChanged']and not derivation['nativeExpectedHashesChanged']
 assert failed['runID']==derivation['failedRun']==48438362886 and failed['jobID']==148783102585 and failed['sourceCommit']==checkpoint['initialRootCommit']and not failed['compilerOrNDKExecuted']
 assert 'Filename too long'in failed['content']and 'RRP_NIGHT_COMPONENTS_BEGIN'not in failed['content']and 'Download action repository' in failed['content']and 'Native ELF bytes differ'not in failed['content']
 # Match every cloud result to original independently read local native bytes,
 # not merely to duplicated boolean report claims.
 projects={p['label']:p for p in cloud['projects']};source_union={};rows=[]
 common=next(ast.literal_eval(node.value)for node in ast.parse(helper).body if isinstance(node,ast.Assign)and any(isinstance(t,ast.Name)and t.id=='COMMON'for t in node.targets))
 for project in manifest['projects']:
  name=project['label'];row=projects[name];entry=project['sourceBuildReport'];report=load(W/entry['path'],entry['sha256']);assert report['sourceBinding']==project['sourceBinding']and row['sourceBuildReport']==entry and project['compileFlags']==common
  source_union.update(report['sourceBinding']);bindreport(report)
  for abi,expected in project['expected'].items():
   artifact=report['artifacts'][abi];body=pin(W/artifact['path'],expected['sha256'],expected['bytes']);assert artifact['sha256']==expected['sha256']and artifact['bytes']==expected['bytes'];measured=row['ABIs'][abi]
   assert measured['passed']and measured['byteIdentical']and measured['bytes']==len(body)and measured['sha256']==sha(body)and measured['undefinedImports']==0
   assert body[:4]==b'\x7fELF'and body[4]==expected['elfClass']and struct.unpack_from('<H',body,18)[0]==expected['machine']
   # Independently unpack PT_LOAD headers, including congruence, not just align.
   bits=body[4];offset=struct.unpack_from('<Q'if bits==2 else'<I',body,32 if bits==2 else 28)[0];size,count=struct.unpack_from('<HH',body,54 if bits==2 else 42);loads=[]
   for i in range(count):
    fields=struct.unpack_from('<IIQQQQQQ'if bits==2 else'<IIIIIIII',body,offset+i*size)
    if fields[0]==1:
     pos,address=(fields[2],fields[3])if bits==2 else(fields[1],fields[2]);assert fields[7]>=16384 and(address-pos)%16384==0;loads.append(fields[7])
   assert loads==measured['loadAlignments'];p=subprocess.run([str(BIN/'llvm-nm.exe'),'--undefined-only',str(W/artifact['path'])],capture_output=True,timeout=15);assert p.returncode==0 and not p.stdout.strip()
   assert {'project':name,'abi':abi,'sha256':sha(body),'byteIdentical':True}in cirows
   rows.append({'project':name,'abi':abi,'bytes':len(body),'sha256':sha(body),'undefinedImportsIndependentlyChecked':0,'PT_LOADAlignmentsAndCongruenceIndependentlyChecked':loads})
 assert source_union==cloud['sourceBinding']and len(rows)==6
 for token in ('sha(raw)==report[\'sha256\']','json.loads(raw)[\'sourceBinding\']==project[\'sourceBinding\']','sha(body)==expected[\'sha256\']','project[\'compileFlags\']==COMMON','--undefined-only','a.archive.stat().st_size==expected[\'bytes\']','file_hash(a.archive,\'sha1\')==expected[\'sha1\']','file_hash(a.archive)==expected[\'sha256\']','commit+\':\'+m[\'sourcePrefix\']+name'):assert token in helper
 assert new.index('Get-FileHash -LiteralPath $componentArchive -Algorithm SHA256')<new.index('Expand-Archive')and '--local-workspace'not in new
 assert 'contents: read'in new and 'persist-credentials: false'in new and 'localDryRun' in helper
 pin(Path(__file__));result={'schema':'rrp-cloud-native-components-independent-saved-evidence-peer-v1','createdUTC':datetime.now(timezone.utc).isoformat(),'status':'passed-scoped-cross-host-native-compilation-closure','blockersForStatedScope':[],'sourceBinding':pins,'runID':log['runID'],'jobID':log['jobID'],'sourceCommit':cloud['sourceCommit'],'exactPinnedSourceInputs':15,'exactNativeELFsIndependentlyRehashed':6,'nativeArtifactRows':rows,'cloudProofExtractedExactlyFromSavedJobLog':True,'helperAndManifestPinsVerified':True,'sourceReportExpectedHashesComparedToActualNativeFiles':True,'oldCheckoutFailurePreserved':True,'workflowV2InverseRestoresV1Exactly':True,'workflowFixChangesOnlyLongPathsAndSparseCheckout':True,'officialNDKArchiveAuthenticationSourceAndLogBound':True,'officialNDKArchiveRehashedByThisPeer':False,'networkUsedByPeer':False,'buildExecutedByPeer':False,'payloadExecutedByPeer':False,'GLOrAndroidExecutedByCI':False,'runtimeEnabled':False,'actualGame':False,'limits':['Independent offline review of saved service job log/proof,exact current sources/helper/manifest and six original nativeELF bytes. No new GitHub API request,checkout,push,build,NDKdownload,driver or payload execution.','Cloud proof is exactly the JSON between saved log markers; six compile summaries match it and local binaries. Saved-log provenance is accepted from the parent extraction; this peer does not independently authenticate a fresh remote job/service response.','Official781506724byte archive size/SHA1/SHA256 checks are enforced before extraction in workflow and rechecked before compile in helper. Their actual cloud execution is source/log-bound; the archive was not downloaded/rehashed here.','Only the disposable runner checkout changed after the preserved initial path-length failure. Immutable Git-object compiler inputs and expected native artifact hashes remained the same.','Byte-identical nativeELFs,zeroimports and16Kalignment establish cross-host static reproducibility for these synthetic components. They do not prove Android loading,physical CPU/GPU correctness,Game/RQcompatibility,FPS,thermal or battery behavior.','No APK,key,secret,original cache bank or production runtime was included in this compiler payload.']}
 target=R/'peer-review.json';assert not target.exists();target.write_text(json.dumps(result,indent=2)+'\n');print(json.dumps({'status':result['status'],'sha256':sha(target.read_bytes()),'pins':len(pins),'ELFs':len(rows)}))
if __name__=='__main__':main()
