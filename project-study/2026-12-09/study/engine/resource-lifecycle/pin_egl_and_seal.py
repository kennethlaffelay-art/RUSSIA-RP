"""Pin primary EGL bytes without redistribution; seal source-only evidence."""
from pathlib import Path
from datetime import datetime, timezone
import hashlib, json, urllib.request
R = Path(__file__).resolve().parent
W = R.parents[4]
def sha(b): return hashlib.sha256(b).hexdigest()
def main():
    assert not (R / 'HANDOFF.json').exists()
    p = R / 'SOURCES.json'
    sources = json.loads(p.read_text('utf8'))
    url = 'https://registry.khronos.org/EGL/specs/eglspec.1.5.pdf'
    request = urllib.request.Request(url, headers={'User-Agent': 'RRP-study/1.0'})
    with urllib.request.urlopen(request, timeout=30) as response:
        pdf = response.read(4 * 1024 * 1024 + 1)
    assert pdf.startswith(b'%PDF-') and len(pdf) <= 4 * 1024 * 1024
    sources['sources'].append({'url': url, 'retrievedUTC': datetime.now(timezone.utc).isoformat(),
        'version': 'EGL1.5, 2014-08-27', 'bytes': len(pdf), 'sha256': sha(pdf),
        'sectionsRead': ['2.4 shared state', '3.7.2 destroying contexts', '3.7.3 current contexts'],
        'fullCopySavedOrRedistributed': False})
    p.write_text(json.dumps(sources, indent=2) + '\n', encoding='utf8')
    files = []
    for f in sorted(R.iterdir()):
        if f.is_file() and f.name != 'HANDOFF.json':
            b = f.read_bytes()
            files.append({'path': f.relative_to(W).as_posix(), 'bytes': len(b), 'sha256': sha(b)})
    report = {'schema': 'rrp-render-resource-lifecycle-source-seal-v1',
        'createdUTC': datetime.now(timezone.utc).isoformat(), 'state': 'sealed-source-review',
        'files': files, 'actualGLContextLossAndRecoveryQualified': False,
        'runtimeOrSharedSourceModified': False, 'newNativeOrGPUExecution': False}
    (R / 'HANDOFF.json').write_text(json.dumps(report, indent=2) + '\n', encoding='utf8')
    print(json.dumps({'files': len(files), 'sourceOnly': True, 'sealSHA256': sha((R / 'HANDOFF.json').read_bytes())}))
if __name__ == '__main__': main()
