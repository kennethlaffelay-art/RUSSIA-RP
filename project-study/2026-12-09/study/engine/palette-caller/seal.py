"""Seal this append-only native packing study; no runtime operations."""
from pathlib import Path
from datetime import datetime, timezone
import hashlib, json
R = Path(__file__).resolve().parent
W = R.parents[4]

def sha(b):
    return hashlib.sha256(b).hexdigest()

def pin(p):
    b = p.read_bytes()
    return {'path': p.relative_to(W).as_posix(), 'bytes': len(b), 'sha256': sha(b)}

def main():
    assert not (R / 'HANDOFF.json').exists()
    proof = json.loads((R / 'packing-finite-v1.json').read_text('utf8'))
    assert proof['status'] == 'passed' and len(proof['ABIs']) == 2
    assert all(r['caseGroups'] == 3 and r['nativePackedPointMathChecks'] == 70 for r in proof['ABIs'].values())
    contract = {'schema': 'rrp-native-palette-packing-contract-v1',
        'createdUTC': datetime.now(timezone.utc).isoformat(),
        'inputStride': 64, 'outputStride': 48,
        'floatByteOffsetsToThreeVec4': [0, 16, 32, 48, 4, 20, 36, 52, 8, 24, 40, 56],
        'opaqueWordsExcludedAt': [12, 28, 44, 60],
        'nativeChain': ['unwind-supported unnamed packer', 'emu_SkinSetMatrices', 'bounded memcpy model'],
        'caseGroups': 6, 'nativePackedPointArithmeticChecks': 140,
        'actualAnimationHierarchyOrDrawOrGPUQualified': False,
        'previousEvidence': [pin(R.parent / 'skin-selector/HANDOFF.json'),
                             pin(R.parent / 'matrix-layout/matrix-proof-v2.json')],
        'primarySources': pin(R / 'SOURCES.json')}
    (R / 'contract.json').write_text(json.dumps(contract, indent=2) + '\n', encoding='utf8')
    files = [pin(p) for p in sorted(R.rglob('*')) if p.is_file() and '__pycache__' not in p.parts
             and p.name != 'HANDOFF.json']
    manifest = {'schema': 'rrp-native-palette-packing-seal-v1',
        'createdUTC': datetime.now(timezone.utc).isoformat(),
        'state': 'sealed-bounded-evidence', 'runtimeOrSharedSourceModified': False,
        'files': files}
    (R / 'HANDOFF.json').write_text(json.dumps(manifest, indent=2) + '\n', encoding='utf8')
    print(json.dumps({'files': len(files), 'caseGroups': 6, 'pointMathChecks': 140,
                      'sealSHA256': sha((R / 'HANDOFF.json').read_bytes())}))

if __name__ == '__main__':
    main()
