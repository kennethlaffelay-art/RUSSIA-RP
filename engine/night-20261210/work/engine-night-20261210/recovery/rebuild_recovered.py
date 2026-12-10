"""Compile from the copied workspace with already-audited current helpers only."""
from pathlib import Path
from datetime import datetime,timezone
import hashlib,json,os,subprocess,sys
R=Path(__file__).resolve().parent;N=R.parent;W=N.parents[1]
def fs(p):
 p=Path(p);text=str(p.absolute());return Path('\\\\?\\'+text)if os.name=='nt'and not text.startswith('\\\\?\\')else p
def sha(p):return hashlib.sha256(fs(p).read_bytes()).hexdigest()
def visit(value,pins):
 if isinstance(value,dict):
  binding=value.get('sourceBinding')
  if isinstance(binding,dict):
   for name,pin in binding.items():
    if isinstance(name,str)and name.startswith('work/')and isinstance(pin,str)and len(pin)==64:
     if name in pins:assert pins[name]==pin
     pins[name]=pin
  for item in value.values():visit(item,pins)
 elif isinstance(value,list):
  for item in value:visit(item,pins)
def main():
 assert sys.argv[1:]==['--checkpoint-c66b3818'];report_path=R/'composition-restore-c66b3818.json';composition=json.loads(report_path.read_bytes());assert composition['status']=='passed-actual-new-workspace-copy-and-hash'and composition['composedFiles']==5571
 restored=Path(composition['privateDestination']).resolve();private=(Path.home()/'.codex/private/russia-rp-unified/engine-night-20261210').resolve();assert restored.is_relative_to(private)and restored.name.startswith('composed-source-proof-')
 status=json.loads((restored/'work/engine-night-20261210/status.json').read_bytes());pins={}
 for row in status['completed'].values():
  p=restored/row['path'];assert sha(p)==row['sha256'];visit(json.loads(p.read_bytes()),pins)
 assert len(pins)==1852
 for name,pin in pins.items():assert sha(restored/name)==pin,('Recovered direct input missing/different',name)
 out=R/'restored-native-builds';out.mkdir(exist_ok=True);results=[];source_pins={}
 for folder,expected_projects in [('cloud-native',2),('cloud-geometry',3),('cloud-cull',1)]:
  current=N/folder;recovered=restored/'work/engine-night-20261210'/folder;helper=current/'verify_components_windows.py';cloud=json.loads((current/'cloud-success-proof.json').read_bytes())
  assert cloud['status']=='passed'and sha(helper)==cloud['verificationSourceSHA256']and sha(recovered/'verify_components_windows.py')==sha(helper)
  manifest=recovered/'inputs.json';assert sha(manifest)==cloud['sourceManifestSHA256'];destination=recovered/'recovered-build-transient.json';assert not destination.exists()
  args=[sys.executable,str(helper),'--manifest',str(fs(manifest)),'--manifest-sha256',sha(manifest),'--ndk','C:/Users/vladi/Documents/Codex/rrp-ndk-r27d','--out',str(fs(destination)),'--local-workspace',str(fs(restored))]
  # NDK is an external prerequisite; the independent cloud authenticated its archive.
  run=subprocess.run(args,capture_output=True,timeout=180);(out/(folder+'-run.log')).write_bytes(run.stdout+run.stderr);assert run.returncode==0,(folder,(run.stdout+run.stderr)[-2000:])
  result=json.loads(destination.read_bytes());assert result['status']=='passed'and len(result['projects'])==expected_projects and result['localDryRun']and not result['payloadExecuted']
  artifacts=sum(len(project['ABIs'])for project in result['projects']);assert artifacts==expected_projects*3
  target=out/(folder+'-proof.json');assert not target.exists()and destination.resolve().is_relative_to(restored)and target.resolve().is_relative_to(R.resolve());destination.rename(target)
  results.append({'helperPath':helper.relative_to(W).as_posix(),'helperSHA256':sha(helper),'recoveredManifestSHA256':sha(manifest),'reportPath':target.relative_to(W).as_posix(),'reportSHA256':sha(target),'nativeArtifactsByteIdentical':artifacts})
  source_pins[helper.relative_to(W).as_posix()]=sha(helper)
 for name,pin in pins.items():assert sha(restored/name)==pin,('Recovered input changed after compile',name)
 members=json.loads((R/'composed-members-c66b3818.json').read_bytes())['members']
 for row in members:assert sha(restored/row['path'])==row['sha256']
 report={'schema':'rrp-actual-restored-source-native-build-v1','createdUTC':datetime.now(timezone.utc).isoformat(),'status':'passed','restoredRoot':str(restored),'compositionReportSHA256':sha(report_path),'completedProofs':len(status['completed']),'directWorkspacePinsVerifiedBeforeAfter':len(pins),'restoredOriginalFilesUnchanged':len(members),'results':results,'nativeArtifactsByteIdentical':sum(row['nativeArtifactsByteIdentical']for row in results),'nativePayloadExecuted':False,'PythonCodeFromRecoveredWorkspaceExecuted':False,'originalFilesOverwritten':0,'temporaryMetadataReportsMovedOutOfRestoredTree':3,'NDKArchiveReauthenticatedInThisLocalRun':False,'NDKAuthenticationScope':'Three earlier independent cloud runs verify exact official archive size/SHA1/SHA256; this run uses the installed same r27d and checks byte-identical ELF results.','sourceBinding':{**source_pins,Path(__file__).relative_to(W).as_posix():sha(__file__),report_path.relative_to(W).as_posix():sha(report_path)}}
 target=R/'recovered-build-c66b3818.json';assert not target.exists();target.write_text(json.dumps(report,indent=2)+'\n');print(json.dumps({key:value for key,value in report.items()if key not in('results','sourceBinding')},indent=2))
if __name__=='__main__':main()
