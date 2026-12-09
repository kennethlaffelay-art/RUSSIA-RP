"""Hash primary extension texts without redistribution; seal source evidence."""
from pathlib import Path
from datetime import datetime, timezone
from concurrent.futures import ThreadPoolExecutor
import hashlib, json, urllib.request
R = Path(__file__).resolve().parent
W = R.parents[4]
ITEMS = [
 ('https://registry.khronos.org/OpenGL/extensions/EXT/EXT_sRGB.txt', '2011-09-14; status Not complete', 'context/reference only'),
 ('https://registry.khronos.org/EGL/extensions/KHR/EGL_KHR_gl_colorspace.txt', 'version5,2014-07-15; Complete', 'surface encoding attributes'),
 ('https://registry.khronos.org/OpenGL/extensions/EXT/EXT_color_buffer_half_float.txt', 'revision10,2017-09-26; Complete', 'float renderability and component representation'),
 ('https://registry.khronos.org/OpenGL/extensions/EXT/EXT_sRGB_write_control.txt', 'version2,2013-08-05; Complete', 'framebuffer write conversion gate'),
]
def sha(b): return hashlib.sha256(b).hexdigest()
def fetch(item):
    url, version, role = item
    request = urllib.request.Request(url, headers={'User-Agent':'RRP-study/1.0'})
    with urllib.request.urlopen(request, timeout=30) as response:
        data = response.read(256*1024+1)
    assert len(data) <= 256*1024 and b'Name' in data and b'Version' in data
    return {'url':url, 'versionAndStatusOnRead':version, 'role':role,
        'retrievedUTC':datetime.now(timezone.utc).isoformat(), 'bytes':len(data),
        'sha256':sha(data), 'fullCopySavedOrRedistributed':False}
def main():
    assert not (R / 'HANDOFF.json').exists()
    r = json.loads((R / 'pipeline-source-v1.json').read_text('utf8'))
    assert len(r['sourcePins']) == 4 and len(r['libraries']) == 2
    assert all(len(x['shaderBodies']) == 6 for x in r['libraries'].values())
    with ThreadPoolExecutor(max_workers=4) as pool:
        sources = list(pool.map(fetch, ITEMS))
    (R / 'SOURCES.json').write_text(json.dumps({'schema':'rrp-color-pipeline-primary-pins-v1',
        'sources':sources},indent=2)+'\n',encoding='utf8')
    related = []
    for name in ('render-stage/current-stage-contract.json', 'context-bootstrap/config-selection-v1.json',
                 'resource-lifecycle/HANDOFF.json'):
        p = R.parent / name
        data = p.read_bytes()
        related.append({'path':p.relative_to(W).as_posix(),'bytes':len(data),'sha256':sha(data)})
    files = []
    for p in sorted(R.iterdir()):
        if p.is_file() and p.name != 'HANDOFF.json':
            data = p.read_bytes()
            files.append({'path':p.relative_to(W).as_posix(),'bytes':len(data),'sha256':sha(data)})
    handoff = {'schema':'rrp-color-pipeline-source-seal-v1',
        'createdUTC':datetime.now(timezone.utc).isoformat(), 'state':'sealed-source-and-member-binding',
        'files':files, 'relatedEvidence':related, 'newNativeOrGPUExecution':False,
        'actualDriverSurfaceEncodingAndModuleActivationQualified':False,
        'runtimeOrSharedSourceModified':False}
    (R / 'HANDOFF.json').write_text(json.dumps(handoff,indent=2)+'\n',encoding='utf8')
    print(json.dumps({'files':len(files),'sourcePins':4,'publishedMembers':2,
                      'sealSHA256':sha((R / 'HANDOFF.json').read_bytes())}))
if __name__ == '__main__': main()
