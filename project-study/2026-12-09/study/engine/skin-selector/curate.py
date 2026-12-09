"""Seal bounded skin policy/palette evidence, with primary language source pin."""
from pathlib import Path
from datetime import datetime, timezone
import hashlib, json, urllib.request
R = Path(__file__).resolve().parent
W = R.parents[4]

def sha(b):
    return hashlib.sha256(b).hexdigest()

def pin(p):
    b = p.read_bytes()
    return {'path': p.relative_to(W).as_posix(), 'bytes': len(b), 'sha256': sha(b)}

def main():
    assert not (R / 'HANDOFF.json').exists()
    policy = json.loads((R / 'policy-finite-v1.json').read_text('utf8'))
    palette = json.loads((R / 'palette-finite-v2.json').read_text('utf8'))
    failed = json.loads((R / 'palette-finite-v1.json').read_text('utf8'))
    assert policy['status'] == palette['status'] == 'passed'
    assert failed['status'] == 'failed' and failed['failure']['type'] == 'AssertionError'
    assert all(r['caseCount'] == 41 for r in policy['ABIs'].values())
    assert all(r['thresholdBits'] == '0x3d8f5c29' for r in policy['ABIs'].values())
    assert len(palette['packingMathCases']) == 12
    url = 'https://registry.khronos.org/OpenGL/specs/es/2.0/GLSL_ES_Specification_1.00.pdf'
    request = urllib.request.Request(url, headers={'User-Agent': 'RRP-study/1.0'})
    with urllib.request.urlopen(request, timeout=30) as response:
        pdf = response.read(4 * 1024 * 1024 + 1)
    assert pdf.startswith(b'%PDF-') and len(pdf) <= 4 * 1024 * 1024
    sources = {'schema': 'rrp-skin-primary-language-source-v1',
               'retrievedUTC': datetime.now(timezone.utc).isoformat(),
               'sources': [{'url': url, 'bytes': len(pdf), 'sha256': sha(pdf),
                            'revision': 'GLSL ES 1.00 revision 17, 2009-05-12',
                            'sections': ['5.6 matrix component indexing', '5.9 row/column multiplication',
                                         '5.11 vector and matrix operations'],
                            'localFullCopySavedOrRedistributed': False}],
               'failedAlternativeURL': 'https://registry.khronos.org/OpenGL-Refpages/es2.0/xhtml/glUniform.xml',
               'failedAlternativeUseAsEvidence': False}
    (R / 'SOURCES.json').write_text(json.dumps(sources, indent=2) + '\n', encoding='utf8')
    contract = {'schema': 'rrp-skin-policy-and-palette-contract-v1',
        'createdUTC': datetime.now(timezone.utc).isoformat(),
        'baseline': 'Pinned libGame.so from APK 2.4.3, both ABI',
        'leafEvidence': {'UseSkinning': 'skin != null and numBones <= RQMaxBones and UseGpuSkinning != 0',
            'NeedsPreciseSkin': 'eligibility word == 4; nonempty geometry; max vertex fourth weight >= literal float32 0.07',
            'thresholdBits': '0x3d8f5c29', 'finitePolicyCases': 82,
            'paletteSetter': 'copies count * 48 bytes unchanged, stores count, sets dirty flag',
            'paletteGetterVectorCount': 'count * 3', 'finitePaletteGroups': 6,
            'mathematicalPackingCases': 12},
        'limits': ['Eligibility word is described by native offset, not a claimed public SDK struct field name.',
            'An available exported eligibility helper is not proof of actual mesh flag selection or runtime invocation.',
            'Linear direct/PLT scan found an unnamed palette setter caller; it did not close the draw selector or indirect edges.',
            'Palette producer copying is not the GPU uniform consumer, native matrix packing caller, lifetime, or a Game scene.',
            'Twenty-eight published profile pairs already contain both xyz and xyzw variants; no current fourth-weight loss is proved.',
            'CPU GLSL arithmetic uses deliberately packed synthetic inputs; no shader compilation or GPU execution occurs.'],
        'history': {'failedPaletteV1': 'Both native paths completed their byte checks. Final ARM32 boundary allowlist omitted the observed __aeabi_memcpy4 name.',
                    'correctedV2': 'Adds only that already modelled helper name; preserves failed receipt and source history.'},
        'relatedEvidence': [pin(R.parent / 'skin-variants/profile-influences-v1.json'),
                            pin(R.parent / 'matrix-layout/matrix-proof-v2.json')],
        'primarySources': pin(R / 'SOURCES.json')}
    (R / 'contract.json').write_text(json.dumps(contract, indent=2) + '\n', encoding='utf8')
    files = [pin(p) for p in sorted(R.rglob('*')) if p.is_file() and '__pycache__' not in p.parts
             and p.name != 'HANDOFF.json']
    manifest = {'schema': 'rrp-skin-selector-scope-seal-v1',
                'createdUTC': datetime.now(timezone.utc).isoformat(),
                'state': 'sealed-bounded-evidence', 'files': files,
                'runtimeOrSharedSourceModified': False,
                'actualMeshVariantSelectorStillUnknown': True}
    (R / 'HANDOFF.json').write_text(json.dumps(manifest, indent=2) + '\n', encoding='utf8')
    print(json.dumps({'files': len(files), 'policyCases': 82, 'paletteGroups': 6,
                      'packingMathCases': 12, 'sealSHA256': sha((R / 'HANDOFF.json').read_bytes())}))

if __name__ == '__main__':
    main()
