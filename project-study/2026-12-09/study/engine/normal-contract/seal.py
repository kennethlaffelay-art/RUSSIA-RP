"""Seal the conditional normal mathematics study without runtime changes."""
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
    r = json.loads((R / 'normal-math-v1.json').read_text('utf8'))
    assert r['status'] == 'passed' and r['caseCount'] == 21
    assert r['nonsingularCases'] == 18 and r['singularCasesKeptUnqualified'] == 3
    assert r['conditionalDirectNormalDisagreementCases'] == 5
    previous = [pin(R.parent / 'skin-variants/profile-influences-v1.json'),
                pin(R.parent / 'accessory-transform/curated.json'),
                pin(R.parent / 'model-attributes/MODEL-ATTRIBUTES-MANIFEST.json')]
    files = [pin(p) for p in sorted(R.rglob('*')) if p.is_file() and '__pycache__' not in p.parts
             and p.name != 'HANDOFF.json']
    handoff = {'schema': 'rrp-normal-object-transform-seal-v1',
        'createdUTC': datetime.now(timezone.utc).isoformat(),
        'state': 'sealed-conditional-math', 'files': files,
        'relatedEvidence': previous, 'runtimeOrSharedSourceModified': False,
        'physicalGameVisualBugOrFixProven': False}
    (R / 'HANDOFF.json').write_text(json.dumps(handoff, indent=2) + '\n', encoding='utf8')
    print(json.dumps({'files': len(files), 'caseCount': 21, 'sealSHA256': sha((R / 'HANDOFF.json').read_bytes())}))

if __name__ == '__main__':
    main()
