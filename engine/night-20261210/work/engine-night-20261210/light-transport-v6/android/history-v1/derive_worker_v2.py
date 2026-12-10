"""Preserve unexecuted V1 and move all worker-visible state before thread_."""
from pathlib import Path
from datetime import datetime,timezone
import hashlib,json
H=Path(__file__).resolve().parent;R=H.parent;W=R.parents[3]
def sha(b):return hashlib.sha256(b).hexdigest()
def main():
 report=R/'build-report.json';assert sha(report.read_bytes())=='381f6f292ae2f6e4a4a3ab8269c58b3abdb962eaa75e248fd70ca654b195d63f';m=json.loads(report.read_bytes());mapping={};source=H/'source';source.mkdir(exist_ok=True)
 for name,pin in m['sourceBinding'].items():
  p=W/name;assert sha(p.read_bytes())==pin
  if p.parent==R:
   dest=source/p.name;assert not dest.exists()or dest.read_bytes()==p.read_bytes();dest.write_bytes(p.read_bytes());mapping[name]={'snapshot':dest.relative_to(W).as_posix(),'sha256':pin}
 artifact=W/m['artifact']['path'];assert sha(artifact.read_bytes())==m['artifact']['sha256'];(H/artifact.name).write_bytes(artifact.read_bytes());(H/'build-report.json').write_bytes(report.read_bytes());(H/'compile.log').write_bytes((R/'compile.log').read_bytes())
 p=R/'fixture_body.inc';before=p.read_bytes();s=before.decode().replace('\r\n','\n');old='class Worker{\n std::mutex';new='class Worker{\npublic:\n std::thread::id id{};\nprivate:\n std::mutex';assert s.count(old)==1;s=s.replace(old,new);old2='public:\n std::thread::id id{};\n Worker()';assert s.count(old2)==1;s=s.replace(old2,'public:\n Worker()');assert s.index('std::thread::id id{};')<s.index('std::mutex mutex_')<s.index('std::thread thread_;');p.write_bytes(s.encode());assert report.read_bytes()==(H/'build-report.json').read_bytes();report.unlink()
 receipt={'schema':'rrp-native-consumer-fixture-worker-init-order-v2-derivation','createdUTC':datetime.now(timezone.utc).isoformat(),'V1BuildReceiptSHA256':sha((H/'build-report.json').read_bytes()),'V1ArtifactSHA256':sha((H/artifact.name).read_bytes()),'V1WasExecuted':False,'V1SnapshotMapping':mapping,'oldBodySHA256':sha(before),'newBodySHA256':sha(p.read_bytes()),'boundedChanges':['Normalize CRLF to LF in fixture body.','Declare id before mutex/CV/job/flags.','Construct thread_ last, after every member accessed by its function.'],'shutdownInvariant':'Explicit close joins before GL teardown; destructor close is idempotent and runs before worker-visible member destruction. Runtime/Harness constructed before Worker and outlives Worker.','coreRangeShaderChanges':False,'ADBUsed':False,'TSANExecuted':False,'sourceSHA256':sha(Path(__file__).read_bytes())};(H/'derivation.json').write_text(json.dumps(receipt,indent=2)+'\n');print(json.dumps({'derivationSHA256':sha((H/'derivation.json').read_bytes()),'oldBody':sha(before),'newBody':sha(p.read_bytes()),'V1PreservedUnexecuted':True}))
if __name__=='__main__':main()
