"""Bind read-only compatibility evidence; never upgrades the production asset seal."""
from pathlib import Path
import hashlib,json
ROOT=Path(__file__).resolve().parent;ENGINE=ROOT.parents[1]
def sha(b):return hashlib.sha256(b).hexdigest()
def main():
    sizes=json.loads((ROOT/'size-compatibility-proof.json').read_text());bridge=json.loads((ROOT/'combined-bridge-proof.json').read_text());static=json.loads((ROOT/'loader-static-proof.json').read_text())
    assert bridge['passed'] and set(sizes['ABIs'])==set(bridge['ABIs'])=={'arm64-v8a','armeabi-v7a'}
    summary={}
    for abi,row in sizes['ABIs'].items():
        assert row['recordCount']==243 and row['mipSizeComparisons']==2094
        assert row['allAllocationsCoverGameReadSpan']and row['allTotalSizesEqualLogicalPayload']
        b=bridge['ABIs'][abi];assert b['passed']and len(b['cases'])==48
        assert row['GameSHA256']==b['GameSHA256']==static['abis'][abi]['libGame.so']['sha256']
        assert row['MPSHA256']==b['MPSHA256']==static['abis'][abi]['libmultiplayer.so']['sha256']
        assert all(c['allUploadsWithinAllocatedAndMatchDecodedBytes']and c['GameAllocatedBytes']==c['decodedBytes']for c in b['cases'])
        summary[abi]={'GameSHA256':row['GameSHA256'],'MPSHA256':row['MPSHA256'],'records':243,'mipSizeComparisons':2094,'combinedBridgeCases':48,'allAllocationsCoverGameReads':True}
    files=[{'path':p.name,'bytes':p.stat().st_size,'sha256':sha(p.read_bytes())}for p in sorted(ROOT.iterdir())if p.is_file()and p.name!='mp-loader-seal.json']
    result={'schema':'rrp-mp-game-mip-loader-research-seal-v1','status':'bounded-compatibility-models-passed-runtime-state-unproven','summary':summary,
        'combinedBridgeCases':96,'logicalRecordsPerABI':243,'totalMipSizeComparisons':4188,'files':files,
        'productionModified':False,'assetQualificationModified':False,'hooksInstalled':0,
        'actualAndroidLoaderBindingProven':False,'actualStartupForceBoolProven':False,'actualGPUDriverOrGameSceneProven':False,
        'fullMPFileRLEPipelineExecuted':False,'riskConclusion':'No short-allocation/full-upload mismatch in exact delegated Game allocation plus either tested count binding model. This does not close external patch or actual Android startup binding state.',
        'upstreamResearchPins':{str(p.relative_to(ENGINE)).replace('\\','/'):sha(p.read_bytes())for p in (ENGINE/'assets-next/mip-force/mip-force-proof.json',ENGINE/'assets-next/mip-force/mip-force-static-refs.json')}}
    out=ROOT/'mp-loader-seal.json';out.write_text(json.dumps(result,indent=2)+'\n')
    print(json.dumps({'status':result['status'],'sealSHA256':sha(out.read_bytes()),'combinedCases':96,'frozen':True}))
if __name__=='__main__':main()
