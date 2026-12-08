"""Bind the immutable shadow candidate to native/oracle and final GLES evidence."""
import argparse,hashlib,json,pathlib
OUT=pathlib.Path(__file__).resolve().parent;ROOT=OUT.parents[2]
def sha(path):return hashlib.sha256(path.read_bytes()).hexdigest()
def binding(path):return {'path':path.relative_to(ROOT).as_posix(),'sha256':sha(path),'bytes':path.stat().st_size}
def main():
    ap=argparse.ArgumentParser();ap.add_argument('--allow-pending',action='store_true');args=ap.parse_args()
    fixture=json.loads((OUT/'fixture-build.json').read_text('utf8'));binary=ROOT/fixture['binary']
    assert sha(binary)==fixture['binarySHA256']
    for path,pin in fixture['sourceLock'].items():assert sha(ROOT/path)==pin,path
    native=json.loads((OUT/'native-batch-probe.json').read_text('utf8'));oracle=json.loads((OUT/'precision-geometry-oracle.json').read_text('utf8'))
    assert native['passed'] and len(native['ABIs'])==2 and oracle['passed'] and not oracle['pairingEnabled']
    for row in native['ABIs'].values():assert row['passed'] and row['sourcePoisonDoesNotAffectQueuePayload'] and row['modeZeroSourcePoisonDoesNotAffectPayload']
    gpu={}
    for path in sorted((OUT.parent/'validation/results').glob('*/report.json')):
        row=json.loads(path.read_text('utf8'))
        if row.get('binarySHA256')!=fixture['binarySHA256']:continue
        f=row['fixture'];api=row['requestedGLES']
        assert row['exitCode']==0 and f['passed'] and f['abCases']==10 and f['abMaxPixelError']==0 and f['abDifferentComponents']==0 and f['checks']>446
        assert f['nativeDrawsBeforePerMap']==10 and f['nativeDrawsAfterPerMap']==2
        assert not f['actualGameFrameVerified'] and not f['physicalPhoneVerified']
        gpu[str(api)]={**binding(path),'checks':f['checks'],'actualGLVersion':f['actualGLVersion'],'byteExactABCases':10,'maximumABPixelError':0}
    if set(gpu)!={'2','3'} and not args.allow_pending:raise ValueError('Final matching GLES2 and GLES3 evidence is required')
    runtime=['shadow_filter.cpp','shadow_v2.cpp','draw_callback_guard.h','shadow_filter.h','shadow_platform.h','sha256.h']
    proof=['fixture-build.json','native-batch-probe.json','native-batch-inventory.json','draw-callback-writers.json','precision-geometry-oracle.json']
    old=ROOT/'work/engine-upgrade-20261208/shadows'
    inherited={'shadow_filter.h':'105cbb2c37f13ca6c2319e5e020b7c002d7f54a1554876a54ad6ff39b301b401','shadow_platform.h':'2e2434e54501f7645c1e4942443f4badbcc41bdaa182297e370aa42ee60aa8ce','sha256.h':'56627c1c0e8bca74970821d32643b621da5b1856be32fde48da821e6a90d31f4'}
    for leaf,pin in inherited.items():assert sha(OUT/leaf)==pin and sha(old/leaf)==pin
    assert sha(old/'shadow_filter.cpp')=='21e2971bbcf628272278074d0611b9f1ce9612eed738192ae291f9787a80760a'
    assert sha(old/'shadow_v2.cpp')=='99e6a40822f468422b404ce13faa63bcd08d3d59defe5b9985f4063a8a6e4e42'
    result={'schema':'rrp-evening-shadow-batch-handoff-v1','status':'component-qualified-pending-root-integration' if set(gpu)=={'2','3'} else 'pending-final-matching-GLES-evidence','baseline':'2.4.1','runtimeSource':[binding(OUT/p) for p in runtime],'fixture':binding(binary),'proofs':[binding(OUT/p) for p in proof],'GLES':gpu,'deterministicChange':{'nativeDrawsPerFilteredMapBefore':10,'nativeDrawsPerFilteredMapAfter':2,'nativeDrawSubmissionReductionPercent':80,'weights':[16,64,95,64,16],'offsetsTexels':[-2,-1,0,1,2],'passes':2,'mapSize':1024,'maximumFilteredMaps':2,'maximumExtraBaseRGBA8Bytes':16777216,'enqueueCpuBudgetMs':2,'vertexBytesPerMapBefore':1120,'vertexBytesPerMapAfter':1680},'safety':{'rawGLProducerCommandsAdded':False,'worldHUDHooksAdded':False,'ownNativeFlushOrWaitAdded':False,'originalPixelsModified':False,'newShadowCastersAdded':False,'pairingEnabled':False,'oldSourcesModified':False,'APKModifiedByAgent':False},'limits':['Actual captured-shader/queued-RW GPU component fixtures, not a live Game frame or physical phone.','No framebuffer-fragment work reduction, GPU-time or phone FPS improvement is claimed.','Native VM uses explicit finite GL/OS/shader/matrix/description stubs; it is not a GPU execution.','Native queue synchronization/capacity rewind/lifecycle is inherited, not replaced.','Pointer/full-code callback guard requires a stable known driver under the existing owner-thread/native lifecycle contract. It does not lock arbitrary concurrent or reentrant foreign mutations after the check.','Named writer/direct-call scan is not proof of absence of hardcoded/indirect foreign writers.','Final ARM native integration, ABI loading and APK qualification belong to the root build/QA.'],'sourceSHA256':sha(pathlib.Path(__file__))}
    (OUT/'handoff.json').write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n','utf8')
    print(json.dumps({'status':result['status'],'GLES':list(gpu),'handoffSHA256':sha(OUT/'handoff.json')}))
if __name__=='__main__':main()
