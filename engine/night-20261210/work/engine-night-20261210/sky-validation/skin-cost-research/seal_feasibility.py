"""Freeze a concrete OFF feasibility decision, preserving production246 unchanged."""
from pathlib import Path
from datetime import datetime, timezone
import hashlib, json
R = Path(__file__).resolve().parent
N = R.parents[1]
W = N.parents[1]


def sha(b):
    return hashlib.sha256(b).hexdigest()


def main():
    refs = {
        'frozenV3NormalAdapter': W / 'work/engine-skin-20261210/normal_math/normal_adapter.cpp',
        'independentMathSourceGeometrySeal': N / 'sky-validation/skin-review/skin-normal-independent-qualification.json',
        'independentAndroidImageSeal': W / 'work/engine-skin-20261210/validation/qualification/skin-normal-android-independent-qualification.json',
        'fullCombinedHostImageProof': N / 'source-audit/skin-full-overlay-gpu.json',
        'originalDXBCCost': N / 'source-audit/dxbc-cost-report.json',
        'compilerExperiment': R / 'compiler-feasibility.json',
        'arithmeticBoundaryWitness': R / 'arithmetic-gate-witness.json'}
    bindings = {}
    for name, p in refs.items():
        b = p.read_bytes()
        bindings[name] = {'path': p.relative_to(W).as_posix(), 'sha256': sha(b), 'bytes': len(b)}
    assert bindings['frozenV3NormalAdapter']['sha256'] == '3a7d2fb6c9b6167008be754f3472cf3eeacb067a8cfd1bbc5ee733ed9b76e9e1'
    assert bindings['independentMathSourceGeometrySeal']['sha256'] == '1933ec11f6ca342964dacfb4d0a2a30d7c694964b171e3286ffa16934afe7dc9'
    assert bindings['independentAndroidImageSeal']['sha256'] == '79b58fc06faf438f9ef642ddea22736c279de98e8d29718e01d453e06dc8d7e3'
    costs = json.loads(refs['compilerExperiment'].read_bytes())
    witness = json.loads(refs['arithmeticBoundaryWitness'].read_bytes())
    result = {
        'schema': 'rrp-skin-vertex-cost-feasibility-audit-v1',
        'status': 'reviewed-no-qualified-source-only-optimization-found',
        'createdUTC': datetime.now(timezone.utc).isoformat(),
        'sourceBinding': {p.relative_to(W).as_posix(): sha(p.read_bytes()) for p in (Path(__file__), R / 'experiment_cost.py', R / 'arithmetic_gate_probe.py')},
        'artifactBinding': bindings,
        'currentCostEvidence': {'oldPreCorrectionHostDXBCSlots': 92, 'qualifiedCorrectionHostDXBCSlots': 152,
                                'qualifiedCorrectionHostTemporaryRegisters': 14,
                                'notMobileISAOrExecutedInstructionCount': True},
        'actualCompilerExperiments': costs['variants'],
        'actualCPUArithmeticWitnesses': {'count': len(witness['witnesses']), 'trials': witness['trials'],
            'conclusion': 'Division to reciprocal/multiply rewrite can select the opposite existing determinant-gate route in separate binary32 arithmetic. No actual GPU trace is claimed.'},
        'sourceFindings': [
            'The weighted Btl is computed once and reused by position and normal paths. A second bone blend is not present to remove.',
            'The explicit transpose constructor is mostly component wiring/swizzles; it is not itself a second3x3matrix multiplication.',
            'The object and blended-bone max normalization precede composition to avoid overflow/underflow. The combined max normalization defines the dimensionless1e-6determinant gate.',
            'Cofactors c1/c2 are unnecessary for deciding determinant, but merely sinking them after the gate produced the same152slots/14temps on the tested host compiler.',
            'The exact legacy normal helper runs only on failed gates. The frozen shader does not calculate the full old normal as unconditional redundant work.',
            'Final vertex max-scale normalization plus inverse square root bounds the varying; fragment normalization handles interpolation. Removing either is a numeric/lighting-contract change, especially for huge/small covectors.',
            'Object-only normalization terms are uniform across a draw, but the currently qualified source-only bridge does not supply precomputed normal uniforms or a trusted renderer-owned draw packet for them.'
        ],
        'proposals': [
            {'priority': 1, 'candidate': 'Renderer-owned per-draw normalized object matrix',
             'concreteChange': 'In a future separate adapter/consumer, compute the object max scale and normalized3x3from the exact submitted float32 ObjMatrix once per draw. Upload three owned vec3columns and a validity/scale lane, while retaining the original ObjMatrix for native positions and fallback.',
             'potentialSaving': 'Moves object max-reduction and three vector divisions out of every corrected vertex; bone blending, normalized combined determinant and cofactor correction remain per vertex.',
             'requiredNewContract': 'Roughly10newfloat lanes/fourlogical owned uniform objects with source hashes, actual locations, draw/frame/context/program-generation ownership, no partial/stale uploads, and explicit original fallback.',
             'risks': 'New uniforms and native draw transport are unimplemented. CPU/GPU division and signed-zero/subnormal differences may move determinant gates. Capacity and CPU-uniform cost can offset shader savings.',
             'reference': 'FrozenV3TF captures96 and28primary/76combined source programs, actualAndroid17matrix cases and singular/near fallback entireRGBA evidence; rerun plus gate-boundary ULP ring and10newlane ownership tests.'},
            {'priority': 2, 'candidate': 'Keep arithmetic and determinant gate; investigate backend control-flow shaping',
             'concreteChange': 'A future local GLSL candidate may branch around c1/c2cofactors on a failed determinant without duplicating fallback. Keep old position, gate arithmetic, normalized matrix, determinant sign and exact old helper.',
             'measuredResult': 'DirectHLSL cofactor-sink unchanged152slots/14temps. Naive early-return made223slots/17temps because three early exits duplicated fallback. No immediate patch is recommended.',
             'risks': 'Compilers can hoist arithmetic or flatten branches. Static slot reduction is not dynamic GPU improvement; real shader translation and physical timing would be required.'},
            {'priority': 3, 'candidate': 'Optional fast range for omitting combined max normalization',
             'concreteChange': 'Mathematically cof(C/ms)N equals cof(C)N/ms^2, so the common positive scale cancels after normal normalization. A bounded-range candidate could avoid the last matrix division and use abs(det(C)) >1e-6*ms^3.',
             'decision': 'High-risk algebraic research only, not a strict equivalent replacement.',
             'risks': 'The rewritten determinant comparison has different float32 rounding, can underflow ms^3/cofactors for small combined matrices, and can change exact fallback selection. A bounded fast branch still needs the old normalized path outside the safe range and costs additional checks.'},
            {'priority': 4, 'candidate': 'Share a combined position matrix with the normal path',
             'decision': 'Reject under246native-geometry exactness requirements.',
             'reason': 'Changing Obj*(rowPos*Btl) into a precombined matrix route reorders float arithmetic and bone/object translation composition. Equivalent real algebra does not preserve position/coverage bytes; the current source contract deliberately keeps native position expressions exact.'},
            {'priority': 5, 'candidate': 'Replace inverse transpose by blended per-bone inverse transposes or a rigidity shortcut',
             'decision': 'Reject as an unconditional optimization.',
             'reason': 'Inverse transpose is nonlinear: inverseTranspose(sum(w*B)) is generally not sum(w*inverseTranspose(B)). Blends of rigid rotations can be nonuniform or singular. Approximate rigidity gates add per-vertex cost and can misclassify scale/shear/mirrors; any future preclassified fast path needs trusted asset metadata and independent proof.'},
            {'priority': 6, 'candidate': 'Explicit cached reciprocal scales',
             'decision': 'No demonstrated benefit; keep divisions in frozen code.',
             'measuredResult': 'HostDXBC155slots/14temps instead of152/14. CPUF32boundary probe found3route flips in33trials.',
             'risks': 'Reciprocal multiplication changes rounding/subnormal behavior and the conservative determinant gate. It cannot inherit exact fallback guarantees without fresh qualification.'}
        ],
        'recommendedNextStep': 'Keep246immutable. If pursuing performance, prototype a separate renderer-owned per-draw object-normal constant contract first, with exact submitted float32data and all fallback/generation gates; do not activate it until independent shader/transport and physical mobile profiling pass.',
        'frozenProductionFilesChanged': False, 'GLExecuted': False, 'ADBUsed': False,
        'actualGame': False, 'FPSGainMeasured': False,
        'limits': ['Compiler experiments edit one already-translated HLSL core directly. They are feasibility evidence, not actualANGLEtranslation or driver execution of new GLSL.',
                   'No actual mobile ISA, FPS, power, heat, battery or executed-branch timing was measured.',
                   'No source-only optimization with preserved qualified behavior and measured host instruction reduction was found. New candidates need separate immutable source identities and fresh numerical/geometry/fallback qualification.']}
    target = R / 'feasibility-audit.json'
    assert not target.exists()
    target.write_text(json.dumps(result, indent=2) + '\n')
    print(json.dumps({'status': result['status'], 'sha256': sha(target.read_bytes()), 'proposals': len(result['proposals'])}))


if __name__ == '__main__':
    main()
