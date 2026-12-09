"""CPU binary32 boundary witnesses for proposed reciprocal rewrites; no GPU claims."""
from pathlib import Path
from datetime import datetime, timezone
import hashlib, json
import numpy as np
R = Path(__file__).resolve().parent


def scaled_diagonal(o, b, reciprocal):
    divide = (lambda x, s: np.float32(x * np.float32(np.float32(1) / s))) if reciprocal else (lambda x, s: np.float32(x / s))
    os, bs = np.max(np.abs(o)), np.max(np.abs(b))
    normalized_object, normalized_bones = divide(o, os), divide(b, bs)
    combined = np.float32(normalized_object * normalized_bones)
    a = divide(combined, np.max(np.abs(combined)))
    # Exact operation order for a diagonal cofactor determinant in separate F32.
    determinant = np.float32(a[0] * np.float32(a[1] * a[2]))
    return float(determinant), a.astype(float).tolist()


def main():
    rng = np.random.default_rng(20261210)
    threshold = np.float32(1e-6)
    witnesses = []
    trials = 0
    for _ in range(10000):
        o = rng.uniform(.2, 3, 3).astype(np.float32)
        b = rng.uniform(.2, 3, 3).astype(np.float32)
        xy = o[:2].astype(float) * b[:2].astype(float)
        z = np.float32(float(threshold) * max(xy) ** 3 / (xy[0] * xy[1] * float(o[2])))
        for offset in range(-4, 5):
            zz = np.asarray(np.asarray(z).view(np.uint32).item() + offset, np.uint32).view(np.float32).item()
            b[2] = zz
            old, aa = scaled_diagonal(o, b, False)
            changed, bb = scaled_diagonal(o, b, True)
            trials += 1
            if (old > threshold) != (changed > threshold):
                witnesses.append({'objectDiagonalActualF32': o.astype(float).tolist(),
                                  'bonePositionDiagonalActualF32': b.astype(float).tolist(),
                                  'thresholdActualF32': float(threshold),
                                  'divisionDeterminantActualF32': old,
                                  'reciprocalMultiplicationDeterminantActualF32': changed,
                                  'divisionCorrectedRoute': bool(old > threshold),
                                  'reciprocalCorrectedRoute': bool(changed > threshold),
                                  'normalizedDiagonalDivision': aa, 'normalizedDiagonalReciprocal': bb})
                break
        if len(witnesses) == 3:
            break
    assert len(witnesses) == 3
    result = {'schema': 'rrp-skin-normal-reciprocal-gate-CPU-f32-witness-v1',
              'createdUTC': datetime.now(timezone.utc).isoformat(),
              'status': 'CPU-arithmetic-counterexamples-found', 'trials': trials,
              'sourceSHA256': hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
              'witnesses': witnesses, 'GLExecuted': False, 'actualGame': False,
              'limits': ['Separate NumPyfloat32 operations on diagonal matrices only; this is not an actual shader/compiler/GPU trace or proof that a particular driver emits these operations.',
                         'The witnesses prove that an explicit reciprocal/multiply rewrite is not generally bit-equivalent to scalar division at the existing1e-6 gate. A future candidate needs its own actual-driver gate-boundary and exact-fallback tests.',
                         'No frozen production shader, threshold, source manifest or qualification was modified.']}
    p = R / 'arithmetic-gate-witness.json'
    assert not p.exists()
    p.write_text(json.dumps(result, indent=2) + '\n')
    print(json.dumps({'witnesses': len(witnesses), 'trials': trials,
                      'sha256': hashlib.sha256(p.read_bytes()).hexdigest()}))


if __name__ == '__main__':
    main()
