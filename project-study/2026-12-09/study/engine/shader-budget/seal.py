"""Seal static declaration arithmetic without promoting it to driver limits."""
from pathlib import Path
from datetime import datetime, timezone
import hashlib, json
R = Path(__file__).resolve().parent
W = R.parents[4]

def sha(b):
    return hashlib.sha256(b).hexdigest()

def main():
    assert not (R / 'HANDOFF.json').exists()
    r = json.loads((R / 'declared-budget-v1.json').read_text('utf8'))
    assert r['summary']['profiles'] == 28 and r['summary']['minimumProjectedArithmeticHeadroom'] == 10
    files = []
    for p in sorted(R.rglob('*')):
        if p.is_file() and '__pycache__' not in p.parts and p.name != 'HANDOFF.json':
            b = p.read_bytes()
            files.append({'path': p.relative_to(W).as_posix(), 'bytes': len(b), 'sha256': sha(b)})
    report = {'schema': 'rrp-static-skin-uniform-budget-seal-v1',
        'createdUTC': datetime.now(timezone.utc).isoformat(), 'state': 'sealed-static-arithmetic',
        'files': files, 'newNativeOrGPUExperiments': False,
        'actualDriverLimitsActiveProgramOrNewSkeletonQualified': False,
        'runtimeOrSharedSourceModified': False}
    (R / 'HANDOFF.json').write_text(json.dumps(report, indent=2) + '\n', encoding='utf8')
    print(json.dumps({'files': len(files), 'profiles': 28, 'sealSHA256': sha((R / 'HANDOFF.json').read_bytes())}))

if __name__ == '__main__':
    main()
