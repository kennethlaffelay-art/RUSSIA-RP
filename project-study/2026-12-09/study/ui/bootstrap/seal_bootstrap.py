"""Pin the final compact bootstrap handoff and every raw evidence file."""
from pathlib import Path
from datetime import datetime,timezone
import hashlib,json
OUT=Path(__file__).resolve().parent;W=OUT.parents[4]
def sha(b):return hashlib.sha256(b).hexdigest()
def main():
    contract=json.loads((OUT/'bootstrap-contract.json').read_text('utf8'))
    assert contract['candidate37IDEProfile']['selected94ExpectedNamesMissing']==[]
    assert len(contract['candidate37IDEProfile']['selected94'])==94
    vm=json.loads((OUT/'nvfopen-finite-vm.json').read_text('utf8'));assert vm['passed'] and vm['testCount']==22
    for name in ('model-slot-finite-vm.json','storage-root-finite-vm.json'):
        assert json.loads((OUT/name).read_text('utf8'))['passed']
    files=[]
    for p in sorted(OUT.iterdir()):
        if not p.is_file()or p.name=='HANDOFF.json':continue
        raw=p.read_bytes()
        if p.suffix=='.json':json.loads(raw)
        files.append({'path':p.relative_to(W).as_posix(),'bytes':len(raw),'sha256':sha(raw),'publicPolicy':'archive-only-large-raw'if len(raw)>600000 else'curated-or-small-evidence'})
    first=W/'work/project-study-20261209/study/ui/HANDOFF.json';firstReport=json.loads(first.read_text('utf8'))
    assert all(sha((W/r['path']).read_bytes())==r['sha256']for r in firstReport['files'])
    result={'schema':'rrp-bootstrap-sealed-handoff-v1','createdUTC':datetime.now(timezone.utc).isoformat(),'status':'sealed-research-complete',
            'scope':OUT.relative_to(W).as_posix(),'firstPassUIScopeUntouched':True,
            'entrypoints':['ENTRYPOINT.ru.txt','bootstrap-contract.json','HANDOFF.json'],
            'staticABIs':['arm64-v8a','armeabi-v7a'],'finiteVM_ABI':'arm64-v8a',
            'fixtures':{'NvFOpen':22,'AddAtomicModelInvocations':3,'NvUtilInitHook':1},
            'candidateIDECount':37,'selected94ExpectedNamesMissing':[],
            'importantFindings':['Default.DAT core first, then SAMP/gta.dat via replacement hook.',
                                 'Native root hardcoded /storage/emulated/0/RMLT/ independently of Java path.',
                                 'Script IMG/SCM aliases resolve to actual SAMP target payloads.',
                                 'Numeric atomic model ID slot uses later successful pointer assignment.'],
            'runtimeClaims':False,'hooksInstalled':False,'productModified':False,
            'limits':contract['limits'],
            'rawArchivePolicy':'Keep full raw files in encrypted backup; public snapshot may retain this compact manifest and curated contract with raw SHA references.',
            'largeRawFiles':[r for r in files if r['bytes']>600000],'files':files}
    (OUT/'HANDOFF.json').write_text(json.dumps(result,indent=2,ensure_ascii=False)+'\n','utf8')
    print(json.dumps({'status':result['status'],'pinnedFiles':len(files),'largeRawFiles':len(result['largeRawFiles']),
                      'handoffSHA256':sha((OUT/'HANDOFF.json').read_bytes()),'contractSHA256':sha((OUT/'bootstrap-contract.json').read_bytes())}))
if __name__=='__main__':main()
