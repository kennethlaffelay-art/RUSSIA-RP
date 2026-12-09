"""Clarify reviewed24 vs genuinely additional23; retain initial report."""
from pathlib import Path
from datetime import datetime,timezone
import hashlib,json
OUT=Path(__file__).resolve().parent
def sha(b):return hashlib.sha256(b).hexdigest()
def main():
 old=OUT/'replay-prerequisite-addendum.json';assert sha(old.read_bytes())=='494f7eacda5c3aba834ada26df291d1c66a1d5e2818150f44194dc0df26d0ea2';j=json.loads(old.read_bytes());reviewed=j['proposedAdditionalFiles'];missing=[r for r in reviewed if not r['alreadyInDirect341']];covered=[r for r in reviewed if r['alreadyInDirect341']];assert len(missing)==23 and len(covered)==1
 j.update(schema='rrp245-readonly-replay-prerequisite-addendum-v2',createdUTC=datetime.now(timezone.utc).isoformat(),status='23_small_missing_prerequisites_for_prepared_current245_replay',proposedAdditionalFiles=missing,additionalFileCount=len(missing),additionalBytes=sum(r['bytes']for r in missing),reviewedPrerequisiteCount=len(reviewed),alreadyDirectAndNeedNotDuplicate=covered,priorReportSHA256=sha(old.read_bytes()),correction='Graph/toolchain/ndk.json is already in direct341; reviewed24 includes23 genuinely missing files, not24 new files.',sourceSHA256=sha(Path(__file__).read_bytes()))
 p=OUT/'replay-prerequisite-addendum-final.json';assert not p.exists();p.write_text(json.dumps(j,indent=2)+'\n');print(json.dumps({'additionalFiles':len(missing),'additionalBytes':j['additionalBytes'],'alreadyDirect':covered[0]['path'],'sha256':sha(p.read_bytes())}))
if __name__=='__main__':main()
