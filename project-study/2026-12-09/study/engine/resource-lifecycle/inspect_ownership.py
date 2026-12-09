"""Read frozen component ownership and lifecycle contracts; source-only.

No hooks, resets, GL calls, native Game or prior large fixtures are executed.
Names such as managerEpoch are kept distinct from EGL context generations.
"""
from pathlib import Path
from datetime import datetime, timezone
import hashlib, json
R = Path(__file__).resolve().parent
W = R.parents[4]
STAGE = W / 'work/engine-late-20261208'

def sha(b): return hashlib.sha256(b).hexdigest()
def pin(p):
    b = p.read_bytes()
    return {'path': p.relative_to(W).as_posix(), 'bytes': len(b), 'sha256': sha(b)}

def main():
    dest = R / 'ownership-static-v1.json'
    assert not dest.exists()
    build_path = STAGE / 'build/scene-build-report.json'
    build = json.loads(build_path.read_text('utf8'))
    names = ['materials/material_link.cpp', 'materials/material_link.h',
             'shadows/shadow_filter.cpp', 'shadows/shadow_filter.h',
             'shadows/shadow_v2.cpp', 'integration/scene_dispatch.cpp']
    pins = []
    texts = {}
    for name in names:
        p = STAGE / name
        row = pin(p)
        assert row['sha256'] == build['sourceSHA256'][name]
        row['matchesBuildReport'] = True
        pins.append(row)
        texts[name] = p.read_text('utf8')
    core, header = texts['shadows/shadow_filter.cpp'], texts['shadows/shadow_filter.h']
    link, dispatch = texts['materials/material_link.cpp'], texts['integration/scene_dispatch.cpp']
    assert 'c.epochs++;epochUpdates=0;epochNs=0;' in core
    assert 'if(!c.enabled||cleanupPending){cleanup();return;}' in core
    assert 'if(!ownThread()||inside||!api.currentCamera||api.currentCamera())return;' in core
    assert 'void disable(){c.enabled=false;c.reason=2;}' in core
    assert '#ifdef RRP_SHADOW_V2_TESTING' in core
    assert 'EGLContext' not in header and 'eglGetCurrentContext' not in core
    assert 'eglGetCurrentContext()==EGL_NO_CONTEXT' in link
    assert 'glDeleteShader' in link and 'glDeleteProgram' not in link
    assert 'highResolution||materials||softShadows||sampler' in dispatch
    report = {'schema': 'rrp-render-resource-lifecycle-source-v1',
        'createdUTC': datetime.now(timezone.utc).isoformat(),
        'scriptSHA256': sha(Path(__file__).read_bytes()), 'buildReport': pin(build_path),
        'sourcePins': pins, 'scope': {'sourceOnly': True, 'newNativeGLOrGameExecution': False,
            'liveInstallCallbackCoverageOrContextResetKnown': False,
            'runtimeOrSharedSourceModified': False},
        'materialLink': {
            'candidateNeedsNonNullCurrentContext': True,
            'candidateSkipsCurrentProgramAndPendingDeletion': True,
            'ownerOfPersistentProgram': 'Game / caller; selected adapter does not create/delete programs',
            'ownedObjects': 'temporary vertex/fragment clone shaders',
            'originalAttachmentsRestored': True,
            'failedCandidateLinkAttemptsOriginalAttachmentsRelink': True,
            'perProgramPersistentCacheInSelectedBody': False,
            'normalAdapterOptionalAndReturnNotCountedSeparately': True},
        'shadowCore': {
            'ownerThreadEstablishedBy': 'first managerEnter native thread ID',
            'threadChangePolicy': 'disable core processing; do not free from foreign thread',
            'managerEpochMeaning': 'accepted outer managerEnter update scope, not EGL identity or GPU frame completion',
            'maximumEntries': 2, 'targetsPerEntry': 2, 'targetDimensions': [1024, 1024],
            'entryKey': 'original RW raster pointer',
            'entryInvalidation': ['afterShadowEnd marks existing entry invalid',
                'rasterWillBeDestroyed removes pending reference and destroys matching owned entry on owner thread when camera idle',
                'stop clears valid flags and schedules guarded cleanup'],
            'cleanupGates': ['owner thread', 'not inside filter', 'current camera callback exists and returns null'],
            'disableMeaning': 'flag change; next eligible owner managerEnter attempts guarded cleanup',
            'immediateCleanupOnArbitraryDisableCallerGuaranteed': False,
            'resetForFixtureCompiledUnderTestingGuardOnly': True,
            'EGLIdentityOrContextGenerationInSuppliedApi': False,
            'fullGameContextLossOrNativeImplicitRasterRecreationQualified': False,
            'maximumExtraBaseRGBA8BytesLiteral': 16777216,
            'thatLiteralIsTotalVRAMMeasurement': False,
            'enqueueCpuBudgetMilliseconds': 2.0, 'GPUTimeOrFPSMeasuredByThisCounter': False,
            'snapshotNativeStates': [1, 2, 6, 8, 9, 10, 11, 12, 14, 20],
            'restoreOrder': 'unbind raster -> restore remaining native states -> restore caller raster last',
            'allGLStateOrFBOOwnershipProvenByNativeStateList': False},
        'componentStatus': {
            'combinedEnabled': 'OR of four installation results, not every effect or frame qualification',
            'shadowAttachedActiveCoreEnabledAndFilteredCountersAreDifferent': True},
        'nextQualification': ['actual thread / context / surface ownership and lifetime evidence',
            'native raster destruction/recreation coverage under real pause/resume and context reset',
            'per-component selection and result counters interpreted at their own layer',
            'physical supported-device scene and frame timing if evaluating stability or performance']}
    dest.write_text(json.dumps(report, indent=2) + '\n', encoding='utf8')
    print(json.dumps({'sourcePinsMatchedBuild': len(pins), 'sourceOnly': True,
                      'managerEpochIsNotEGLGeneration': True, 'physicalContextResetKnown': False}))

if __name__ == '__main__': main()
