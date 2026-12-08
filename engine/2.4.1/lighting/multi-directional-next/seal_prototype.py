"""Bind only standalone/independent prototype GPU proofs, never deployment."""
from pathlib import Path
import hashlib,json
ROOT=Path(__file__).resolve().parent;ENGINE=ROOT.parents[1]
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def main():
    build=json.loads((ROOT/'build-report.json').read_text());peerpath=ENGINE/'validation/multi-directional-next/prototype-independent-qualification.json';peer=json.loads(peerpath.read_text())
    assert peer['status']=='passed'and peer['profileCount']==20 and peer['sourcePins']==build['sourcePins']
    for path,pin in build['sourcePins'].items():assert sha(Path(path))==pin
    assert sha(ROOT/'build/multi-directional-fixture')==build['binarySHA256']=='ff552f503e2d116f2897b71617d64795c2d3921ad9139e72cd376a86bc73ed0b'
    assert {(r['suite'],r['GLES'])for r in peer['receipts']}=={('multi-next-v1',2),('multi-next-v1',3),('multi-matrix-v1',2),('multi-matrix-v1',3)}
    for row in peer['receipts']:
        path=ENGINE/row['receipt']['file'];assert sha(path)==row['receipt']['sha256'];host=json.loads(path.read_text());fixture=host.get('fixture',host)
        assert fixture['passed']and not fixture['failures']and fixture['actualGLVersion'].startswith('OpenGL ES '+str(row['GLES'])+'.')
    compilepath=ROOT/'abi-compile-report.json';compileproof=json.loads(compilepath.read_text());assert len(compileproof['results'])==2
    for path,pin in compileproof['sourcePins'].items():assert sha(Path(path))==pin
    files=[{'path':p.relative_to(ROOT).as_posix(),'bytes':p.stat().st_size,'sha256':sha(p)}for p in sorted(ROOT.rglob('*'))if p.is_file()and p.name!='multi-directional-qualification.json']
    result={'schema':'rrp-multi-directional-prototype-producer-qualification-v1','status':'standalone-gpu-qualified-not-deployed','profileCount':20,
        'buildReportSHA256':sha(ROOT/'build-report.json'),'sourcePins':build['sourcePins'],'binarySHA256':build['binarySHA256'],
        'independentQualification':{'file':peerpath.relative_to(ENGINE).as_posix(),'sha256':sha(peerpath)},'actualGPUReceipts':peer['receipts'],
        'counts':'2470 base checks/API plus independent3991 matrix-suite checks/API; matrix suite repeats base checks, not disjoint coverage.',
        'compileOnlyARMReportSHA256':sha(compilepath),'files':files,'productionReleaseModified':False,'hooksInstalled':0,
        'combinedWrapperQualifiedByThisSeal':False,'actualGameFrameOrPhysicalARMPhoneVerified':False,'truePositionalSpotlightImplemented':False,
        'scope':peer['scope'],'limits':peer['limits']}
    out=ROOT/'multi-directional-qualification.json';out.write_text(json.dumps(result,indent=2)+'\n');print(json.dumps({'status':result['status'],'sealSHA256':sha(out),'profileCount':20}))
if __name__=='__main__':main()
