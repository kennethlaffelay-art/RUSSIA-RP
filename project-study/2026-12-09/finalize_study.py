"""Close the expired research and preserve unfinished artifacts without experiments."""
from pathlib import Path
from datetime import datetime, timezone
import hashlib,json
R=Path(__file__).resolve().parent
def sha(b):return hashlib.sha256(b).hexdigest()
def write(path,value):path.write_text(json.dumps(value,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
def main():
    out=R/'finalization';out.mkdir(exist_ok=True)
    assert not(out/'HANDOFF.json').exists()
    roots=['study/engine/frame-scheduling','study/engine/depth-cull-contract',
           'study/integration/headlight-contract','study/cache/vehicle-frames']
    rows=[]
    for root in roots:
        assert not(R/root/'HANDOFF.json').exists(), 'Unexpected new seal; review first: '+root
        for p in sorted((R/root).rglob('*')):
            if not p.is_file()or'__pycache__'in p.parts:continue
            data=p.read_bytes()
            if p.suffix=='.json':json.loads(data)
            rows.append({'path':p.relative_to(R.parents[1]).as_posix(),'bytes':len(data),
                'sha256':sha(data),'snapshotDisposition':'archive-only: unfinished scope retained completely, no completion claim'})
    write(out/'HANDOFF.json',{'schema':'rrp-expired-study-finalization-v1',
        'recordedHostUTC':datetime.now(timezone.utc).isoformat(),'clientReportedDate':'2026-12-10',
        'deadlineUTC':'2026-12-09T07:00:00Z','state':'closed_after_deadline',
        'newResearchOrExperimentsDuringFinalization':False,'unfinishedScopes':roots,
        'unfinishedFiles':rows,'unfinishedFileCount':len(rows),
        'physicalGameQualified':False,'automationDeleted':True})
    write(out/'automation-closure.json',{'automationId':'8763f9f4-4a62-4984-94e0-be8d23ddd12f',
        'mode':'delete','observedToolResult':'Deleted automation in the app.',
        'deleteStatus':'deleted','reportedCadenceEndUTC':'2026-12-09T07:00:00Z'})
    status=json.loads((R/'status.json').read_text('utf8'))
    status.update(state='closed_after_deadline',phase='final_preservation_only',
        finalizationRecordedHostUTC=datetime.now(timezone.utc).isoformat(),
        clientReportedDate='2026-12-10',automationDeleted=True,activeAgents=0,
        completedContractRows=32,guideReferences=42,
        uninterruptedWorkUntilDeadlineClaimed=False,unfinishedScopesPreserved=roots)
    write(R/'status.json',status)
    print(json.dumps({'unfinishedFilesPreserved':len(rows),'state':status['state'],
        'handoffSHA256':sha((out/'HANDOFF.json').read_bytes())}))
if __name__=='__main__':main()
