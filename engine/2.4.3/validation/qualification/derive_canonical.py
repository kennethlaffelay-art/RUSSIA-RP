"""Derive release-canonical, scoped receipts from completed immutable independent reviews."""
from pathlib import Path
from datetime import datetime, timezone
import hashlib,json

OUT=Path(__file__).resolve().parent
R=OUT.parents[1]
WS=R.parents[1]

def sha(path):return hashlib.sha256(path.read_bytes()).hexdigest()
def read(path):return json.loads(path.read_text('utf8'))
def binding(path):return {'path':path.relative_to(WS).as_posix(),'sha256':sha(path),'bytes':path.stat().st_size}
def validate(report):
    for path,pin in report['sourceBinding'].items():assert sha(WS/path)==pin,('source',path)
    for value in report['artifactBinding'].values():assert binding(WS/value['path'])==value,('artifact',value['path'])

def main():
    scene_path=R/'build/scene-build-report.json';scene=read(scene_path)
    for name,pin in scene['sourceSHA256'].items():assert sha(R/name)==pin,name
    assert scene['sourceSHA256']['sampler-bridge/sampler_bridge.cpp']=='1d53952b1d4e5af4a4c43237263d8810005ad4b3b783f7c357d72e6f2ba2091d'
    assert '-fno-fast-math' in (R/'build_scene.py').read_text('utf8')
    for abi,row in scene['artifacts'].items():
        assert binding(R/row['file'])=={'path':(R/row['file']).relative_to(WS).as_posix(),'sha256':row['sha256'],'bytes':row['bytes']}
        assert len(row['jniExports'])==3 and all(int(v,16)>=16384 for v in row['loadAlignment'])
        assert set(row['needed'])<={'libGLESv2.so','libEGL.so','liblog.so','libdl.so','libm.so','libc.so'}
    specs=[
        ('sampler-component-independent-qualification.json',R/'validation/anisotropy/independent-qualification.json',
         '02cb5474deb26a0cdff24c84ec381caa210098d164bea6d15cbe459c24ef14ec','sampler-component'),
        ('sampler-bridge-independent-qualification.json',R/'validation/anisotropy/bridge-independent-review.json',
         'd3d994abeeedb50de9c97290e25db6adac4af55d58d0e80ff83cb4589250a0f7','sampler-bridge'),
        ('gradient-version-independent-qualification.json',R/'validation/gradient-version/independent-review.json',
         '45666c25548dd85c59e78c996ce2bbe1fe2cede34480acfeb2fce689e5b5698b','gradient-version')]
    results=[]
    for leaf,parent,expected,component in specs:
        assert sha(parent)==expected,parent
        old=read(parent);assert old['status']=='passed';validate(old)
        report={'schema':'rrp-243-'+component+'-canonical-independent-qualification-v1',
            'status':'passed','createdUTC':datetime.now(timezone.utc).isoformat(),
            'scope':old['scope'],'limits':list(old['limits']),
            'sourceBinding':dict(old['sourceBinding']),'artifactBinding':dict(old['artifactBinding']),
            'derivation':{'method':'Canonical immutable derivative of completed independent review; source/artifact hashes revalidated. No repeated GPU/VM tests or stronger runtime scope.',
                'originalReview':binding(parent)},
            'actualGame':False,'actualGameFrameVerified':False,'physicalPhoneVerified':False,
            'actualES2Driver':False,'actualES2DriverQualified':False,
            'appInstallationVerified':False,'androidNativeLoadVerified':False}
        report['sourceBinding'][Path(__file__).resolve().relative_to(WS).as_posix()]=sha(Path(__file__))
        report['artifactBinding']['immutableIndependentReview']=binding(parent)
        if component=='sampler-component':
            report['actualHostGLVerified']=True
            report['nativeIntegrationQualified']=False
            report['completedChecks']=old.get('completedChecks',old.get('checksCompleted',[]))
            report['resultSummary']={'stateAndLivenessChecks':37,'realProductionBC1Texture':True,
                'projectiveViews':3,'nativeCompressedUpload':True,'independentReferenceSupersampling':[4,8],
                'allThreeViewsImproved':True,'specificFlatAndPixelAlignedAlphaControlsByteExact':True,
                'universalUIExclusion':False,'FPSMeasured':False}
        elif component=='sampler-bridge':
            report['completedReviewChecks']=old['completedReviewChecks']
            report['resolvedReviewFinding']=old['resolvedReviewFinding']
            report['referencedAuthorEvidence']=old['referencedAuthorEvidence']
            report['integrationReview']={'method':'Read-only final combined JNI dispatch and linked build evidence review, no Android loading.',
                'checks':['Sampler install is independently exception-contained and participates in the existing combined enabled OR.',
                    'Native sampler diagnostics are composed into stats; sampler disable runs before old components and resident forwarding remains deliberate.',
                    'Final build includes the exact independently reviewed core and bridge with explicit -fno-fast-math.',
                    'Current scene source map, all three library hashes, three JNI exports, dependency allowlist and 16KiB load alignment are revalidated.'],
                'activeBuildInputCount':len(scene['sourceSHA256'])}
            report['sourceBinding'].update({(R/n).relative_to(WS).as_posix():pin for n,pin in scene['sourceSHA256'].items()})
            report['artifactBinding']['finalLinkedSceneBuild']=binding(scene_path)
            report['artifactBinding'].update({'linkedScene-'+abi:binding(R/row['file']) for abi,row in scene['artifacts'].items()})
            report['limits'].append('Combined JNI integration is read-only source and ELF/build metadata qualification; no Android linker execution or installed application claim follows.')
        else:
            report['completedReviewChecks']=old['checksCompleted']
            report['resultSummary']={'actualARM64CPPParserCases':63,'actualCPPCalls':126,
                'referencedHostGLChecks':14,'shaderMathChanged':False,'old242SourceModified':False}
        validate(report)
        target=OUT/leaf;assert not target.exists(),'Preserve immutable canonical review: '+leaf
        target.write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n','utf8')
        results.append(binding(target))
    print(json.dumps({'status':'passed','canonicalReviews':results},ensure_ascii=False))

if __name__=='__main__':main()
