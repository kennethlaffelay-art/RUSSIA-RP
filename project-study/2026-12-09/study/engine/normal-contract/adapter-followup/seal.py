"""Seal the clarification while checking the preceding owned seal unchanged."""
from pathlib import Path
from datetime import datetime, timezone
import hashlib, json
R = Path(__file__).resolve().parent
W = R.parents[5]
def sha(b): return hashlib.sha256(b).hexdigest()
def main():
    assert not (R / 'HANDOFF.json').exists()
    parent = json.loads((R.parent / 'HANDOFF.json').read_text('utf8'))
    for row in parent['files']:
        b = (W / row['path']).read_bytes()
        assert len(b) == row['bytes'] and sha(b) == row['sha256']
    files = []
    for p in sorted(R.iterdir()):
        if p.is_file() and p.name != 'HANDOFF.json':
            b = p.read_bytes()
            files.append({'path': p.relative_to(W).as_posix(), 'bytes': len(b), 'sha256': sha(b)})
    result = {'schema': 'rrp-existing-normal-adapter-seal-v1',
        'createdUTC': datetime.now(timezone.utc).isoformat(), 'files': files,
        'precedingSealFilesUnchanged': len(parent['files']),
        'existingCodeClarifiedNotNewRuntimeFix': True, 'newNativeOrGLExecution': False}
    (R / 'HANDOFF.json').write_text(json.dumps(result, indent=2) + '\n', encoding='utf8')
    print(json.dumps({'files': len(files), 'precedingSealUnchanged': True, 'sha256': sha((R / 'HANDOFF.json').read_bytes())}))
if __name__ == '__main__': main()
