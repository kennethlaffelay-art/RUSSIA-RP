"""Bind isolated scene artifacts to completed independent source/GL/JNI/update receipts."""
from pathlib import Path
import hashlib,json
HERE=Path(__file__).resolve().parent;ROOT=HERE.parent
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def main():
    buildpath=HERE/'scene-next-build-report.json';build=json.loads(buildpath.read_text())
    for path,pin in build['sourceSHA256'].items():assert sha(ROOT/path)==pin
    for abi,row in build['artifacts'].items():assert sha(ROOT/row['file'])==row['sha256']
    quals={}
    for name in('prototype-independent-qualification.json','integration-independent-qualification.json','scene241-abi-independent-qualification.json','apk241-update-independent-qualification.json'):
        path=ROOT/'validation/multi-directional-next'/name;value=json.loads(path.read_text());assert value['status']=='passed'
        quals[name]={'file':path.relative_to(ROOT).as_posix(),'sha256':sha(path),'scope':value['scope']}
    wrapper=json.loads((ROOT/quals['integration-independent-qualification.json']['file']).read_text())
    assert wrapper['fullSceneBuildReport']['sha256']==sha(buildpath)and wrapper['positiveProfiles']==102 and wrapper['newMultiProfiles']==20
    for path,pin in wrapper['sourcePins'].items():assert sha(Path(path))==pin
    assert {r['GLES']for r in wrapper['matrix']}=={2,3}
    for row in wrapper['matrix']:
        receipt=ROOT/row['receipt']['file'];assert sha(receipt)==row['receipt']['sha256'];host=json.loads(receipt.read_text());f=host['fixture']
        assert f['passed']and not f['failures']and row['checks']==1311
    jni=json.loads((ROOT/quals['scene241-abi-independent-qualification.json']['file']).read_text())
    assert jni['sourceBinding']['sceneNextBuildReport']['sha256']==sha(buildpath)
    for abi,pin in jni['artifactBinding'].items():assert build['artifacts'][abi]['sha256']==pin
    update=json.loads((ROOT/quals['apk241-update-independent-qualification.json']['file']).read_text())
    assert update['appUpdate']['passed']and update['appUpdate']['sameAppUID']and update['appUpdate']['preferencesPreserved']
    result={'schema':'rrp-isolated-next-scene-producer-qualification-v1','status':'integration-and-update-gates-qualified-publication-not-performed-by-owner',
        'buildReport':{'file':buildpath.relative_to(ROOT).as_posix(),'sha256':sha(buildpath)},'artifacts':build['artifacts'],'independentQualification':quals,
        'sourcePinsVerified':build['sourceSHA256'],'wrapperProfiles':{'old':82,'new':20,'invalidOriginal':5},'actualWrapperChecksPerAPI':1311,
        'actualGPUAPIs':[2,3],'ARMJNILifecycleChecksPerABI':63,'signedAPKIdentityFromIndependentQA':update['artifactBinding'],
        'original2_4RuntimeSourcesAndAPKsModifiedByThisOwner':False,'publicationOrSigningPerformedByThisOwner':False,
        'newNativeWorldHooksOrLampSources':False,'truePositionalSpotlightImplemented':False,'physicalARMGameSceneVerified':False,
        'limits':wrapper['limits']+jni['limits']+update['limits']}
    out=HERE/'next-scene-qualification.json';out.write_text(json.dumps(result,indent=2)+'\n');print(json.dumps({'status':result['status'],'sealSHA256':sha(out),'frozen':True}))
if __name__=='__main__':main()
