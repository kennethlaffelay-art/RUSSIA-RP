"""Read-only inventory of workspace files pinned by completed night proofs."""
from pathlib import Path
import hashlib,json
R=Path(__file__).resolve().parent;N=R.parent;W=N.parents[1]
def sha(b):return hashlib.sha256(b).hexdigest()
status=json.loads((N/'status.json').read_bytes());pins={};reports=[]
def visit(value):
 if isinstance(value,dict):
  binding=value.get('sourceBinding')
  if isinstance(binding,dict):
   for name,pin in binding.items():
    if isinstance(name,str)and name.startswith('work/')and isinstance(pin,str)and len(pin)==64:
     if name in pins:assert pins[name]==pin,('Conflicting current proof pin',name)
     pins[name]=pin
  for item in value.values():visit(item)
 elif isinstance(value,list):
  for item in value:visit(item)
for key,row in status['completed'].items():
 p=W/row['path'];assert sha(p.read_bytes())==row['sha256'];d=json.loads(p.read_bytes());visit(d);reports.append(row)
composition=json.loads((R/'composition-restore-edf189a2.json').read_bytes());restored=Path(composition['privateDestination'])
next_scopes=('work/engine-night-20261210/','work/engine-lighting-lab-20261209/','work/engine-sky-lab-20261209/')
counts={'alreadyRestoredExact':0,'nextNightScope':0};missing=[]
for name,pin in sorted(pins.items()):
 p=W/name;assert p.is_file()and sha(p.read_bytes())==pin,('Current pin mismatch',name)
 prior=restored/name
 if prior.is_file()and sha(prior.read_bytes())==pin:counts['alreadyRestoredExact']+=1
 elif name.startswith(next_scopes):counts['nextNightScope']+=1
 else:missing.append({'path':name,'sha256':pin,'bytes':p.stat().st_size})
out={'schema':'rrp-next-source-snapshot-dependency-inventory-v1','completedProofs':len(reports),'uniqueDirectWorkspacePins':len(pins),'sourceProofs':reports,'priorCompositionArchive':'edf189a2','coverage':counts,'missingExternalScopePins':missing,'payloadExecuted':False,'originalFilesChanged':False,'completeWithoutExtraCapsule':not missing}
(R/'next-evidence-dependency-inventory.json').write_text(json.dumps(out,indent=2)+'\n')
print(json.dumps({k:v for k,v in out.items()if k!='sourceProofs'},indent=2))
