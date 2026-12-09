"""Pin primary gABI page bytes and seal bounded file metadata checks."""
from pathlib import Path
from datetime import datetime, timezone
import hashlib, json, urllib.request
R = Path(__file__).resolve().parent
W = R.parents[4]
def sha(b): return hashlib.sha256(b).hexdigest()
def main():
    assert not (R / 'HANDOFF.json').exists()
    result = json.loads((R / 'coverage-v1.json').read_text('utf8'))
    libs = result['libraries']
    assert len(libs) == 4
    assert sum(r['crossTableBoundaryReadsPassed'] for r in libs.values()) == 246
    assert sum(len(r['oddDynamicStringReads']) for r in libs.values()) == 32
    sources_path = R / 'SOURCES.json'
    sources = json.loads(sources_path.read_text('utf8'))
    url = 'https://gabi.xinuos.com/elf/07-pheader.html'
    request = urllib.request.Request(url, headers={'User-Agent':'RRP-study/1.0'})
    with urllib.request.urlopen(request, timeout=30) as response:
        data = response.read(1024*1024+1)
    assert len(data) <= 1024*1024 and b'p_filesz' in data and b'PT_LOAD' in data
    sources['sources'].append({'url': url, 'retrievedUTC': datetime.now(timezone.utc).isoformat(),
        'versionOnRead': 'ELF Object File Format4.3 DRAFT', 'bytes': len(data), 'sha256': sha(data),
        'sectionsRead': ['7.1 program header entry', '7.2 PT_LOAD', 'segment contents'],
        'fullCopySavedOrRedistributed': False})
    sources_path.write_text(json.dumps(sources, indent=2) + '\n', encoding='utf8')
    files = []
    for p in sorted(R.iterdir()):
        if p.is_file() and p.name != 'HANDOFF.json':
            data = p.read_bytes()
            files.append({'path': p.relative_to(W).as_posix(), 'bytes': len(data), 'sha256': sha(data)})
    seal = {'schema':'rrp-native-file-mapping-seal-v1',
        'createdUTC': datetime.now(timezone.utc).isoformat(), 'files': files,
        'state':'sealed-file-metadata-and-reads', 'crossTableBoundaryReads':246,
        'oddDynamicStringReads':32, 'nativeExecutionOrCodeClassification':False,
        'runtimeOrSharedSourceModified':False}
    (R / 'HANDOFF.json').write_text(json.dumps(seal, indent=2) + '\n', encoding='utf8')
    print(json.dumps({'files':len(files), 'reads':278, 'sealSHA256':sha((R / 'HANDOFF.json').read_bytes())}))
if __name__ == '__main__': main()
