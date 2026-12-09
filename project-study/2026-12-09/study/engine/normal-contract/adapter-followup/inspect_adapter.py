"""Bind the already existing normal adapter and its optional link-stage call.

This append-only clarification leaves the preceding conditional math seal intact.
No source transformation, compilation, native loading or GL operation is run.
"""
from pathlib import Path
from datetime import datetime, timezone
import hashlib, json
R = Path(__file__).resolve().parent
W = R.parents[5]
STAGE = W / 'work/engine-late-20261208'

def sha(b):
    return hashlib.sha256(b).hexdigest()

def pin(p):
    b = p.read_bytes()
    return {'path': p.relative_to(W).as_posix(), 'bytes': len(b), 'sha256': sha(b)}

def main():
    dest = R / 'adapter-contract.json'
    assert not dest.exists()
    build_path = STAGE / 'build/scene-build-report.json'
    build = json.loads(build_path.read_text('utf8'))
    names = ['normal_math/normal_adapter.cpp', 'materials/material_link.cpp',
             'materials/material_link.h', 'integration/scene_dispatch.cpp']
    pins = []
    for name in names:
        p = STAGE / name
        row = pin(p)
        assert row['sha256'] == build['sourceSHA256'][name]
        row['matchesBuildReport'] = True
        pins.append(row)
    adapter = (STAGE / names[0]).read_text('utf8')
    link = (STAGE / names[1]).read_text('utf8')
    assert 'improveNormalMatrix(candidate);' in link
    assert link.index('if(!ready)') < link.index('improveNormalMatrix(candidate);') < link.index('Clone v,f;')
    assert 'if(!improveNormalMatrix' not in link
    assert 'rrpN_Transform(mat3(ObjMatrix),Normal*mat3(Btl))' in adapter
    assert 'rrpN_Transform(mat3(ObjMatrix),Normal)' in adapter
    conditions = ['v.empty()', 'v.size()>65536', 'v.find("rrpN_")',
                  'v.find("//")', 'v.find("/*")', 'families!=1', 'at<main']
    assert all(c in adapter for c in conditions)
    previous = R.parent / 'HANDOFF.json'
    report = {'schema': 'rrp-existing-normal-adapter-static-contract-v1',
        'createdUTC': datetime.now(timezone.utc).isoformat(),
        'scriptSHA256': sha(Path(__file__).read_bytes()),
        'buildReport': pin(build_path), 'sourcePins': pins,
        'precedingMathStudySeal': pin(previous),
        'clarification': 'The earlier math study inventories original captured profiles, not the final linked candidate. A normal adapter already exists in the frozen 2.4.3 source.',
        'existingAdapter': {
            'callOrder': 'known material candidate ready -> optional improveNormalMatrix -> clone compile/link',
            'optionalReturnConsumedByLinkResult': False,
            'eligibleFamilies': ['rrpM_', 'rrpL_', 'rrpS_'], 'exactlyOneFamilyRequired': True,
            'refusesCommentsPriorHelperOversizedOrEmptyVertexSource': True,
            'matchingRules': ['one exact unskinned WorldNormal form', 'one exact skinned WorldNormal form'],
            'boneExpressionPreserved': 'Normal*mat3(Btl)',
            'newUniformVaryingSamplerOrNativeHookAddedByAdapter': False,
            'math': 'common positive scale normalization, cofactor columns, determinant sign; singular fallback uses scaled legacy direction',
            'actualAppliedCoverageOrGPUPixelsMeasured': False},
        'materialLinkOwnership': {
            'currentContextRequiredForCandidate': True,
            'skipsCurrentProgramAndPendingDeleteShadersOrProgram': True,
            'temporaryCloneShadersRAIIOwned': True,
            'originalAttachmentsRestoredAfterCandidateLink': True,
            'failedCandidateLinkAttemptsOriginalAttachmentsRelink': True,
            'noPersistentGLProgramTextureOrFBOCacheInSelectedMaterialLinkBody': True,
            'doesNotEstablishShadowOrGameGlobalContextLifecycle': True},
        'scope': {'staticSourceOnly': True, 'newExperimentsOrRuntimeFixes': False,
                  'liveBridgeInstallationOrCandidateSelectionKnown': False,
                  'precedingSealModified': False}}
    dest.write_text(json.dumps(report, indent=2) + '\n', encoding='utf8')
    print(json.dumps({'sourcePinsMatchedBuild': len(pins), 'existingNormalAdapterFound': True,
                      'actualAppliedCoverageKnown': False}))

if __name__ == '__main__':
    main()
