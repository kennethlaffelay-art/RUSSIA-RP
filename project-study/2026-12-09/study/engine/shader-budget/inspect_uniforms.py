"""Conservative declared uniform rows, not active linked shader resources.

Reuses sealed native RQMaxBones formula fixtures and published profile evidence;
does not repeat native initialization, shader capture, GPU lab, or Game tests.
"""
from pathlib import Path
from datetime import datetime, timezone
import hashlib, json, re
R = Path(__file__).resolve().parent
W = R.parents[4]

def sha(b):
    return hashlib.sha256(b).hexdigest()

def pin(p):
    b = p.read_bytes()
    return {'path': p.relative_to(W).as_posix(), 'bytes': len(b), 'sha256': sha(b)}

def uniforms(source):
    clean = re.sub(r'/\*.*?\*/|//[^\n]*', '', source, flags=re.S)
    matches = list(re.finditer(r'\buniform\s+(?:(lowp|mediump|highp)\s+)?(\w+)\s+(\w+)\s*(?:\[\s*(\d+)\s*\])?\s*;', clean))
    assert len(matches) == len(re.findall(r'\buniform\b', clean)), 'Unsupported uniform syntax'
    rows = []
    names = set()
    for m in matches:
        precision, typ, name, n = m.groups()
        assert name not in names
        names.add(name)
        count = int(n or 1)
        assert count > 0
        if typ.startswith('mat'):
            units = int(typ[-1])
            assert typ in ('mat2', 'mat3', 'mat4')
        else:
            units = 1
            assert typ in ('float', 'int', 'bool', 'vec2', 'vec3', 'vec4', 'ivec2', 'ivec3', 'ivec4', 'sampler2D', 'samplerCube')
        rows.append({'name': name, 'type': typ, 'precision': precision,
                     'arrayLength': count, 'conservativeRows': units * count,
                     'sampler': typ.startswith('sampler')})
    return rows

def main():
    dest = R / 'declared-budget-v1.json'
    assert not dest.exists()
    prior = R.parent / 'skin-variants/profile-influences-v1.json'
    evidence = json.loads(prior.read_text('utf8'))
    header = W / evidence['sourceHeader']['path']
    assert sha(header.read_bytes()) == evidence['sourceHeader']['sha256']
    stage = W / 'work/engine-late-20261208'
    build = json.loads((stage / 'build/scene-build-report.json').read_text('utf8'))
    transform = stage / 'lighting/skin_transform.cpp'
    transform_sha = sha(transform.read_bytes())
    assert transform_sha == build['sourceSHA256']['lighting/skin_transform.cpp']
    text = transform.read_text('utf8')
    canon = text.split('bool canonicalBones(', 1)[1].split('bool known(', 1)[0]
    assert 'value<3||value>768||value%3' in canon and 'tokens[n+5].text="96"' in canon
    native_caps = R.parents[1] / 'cache/native-caps-discovery/curated.json'
    caps = json.loads(native_caps.read_text('utf8'))
    tables = [r['RQMaxBonesOracle'] for r in caps['ABIs'].values()]
    assert len(tables) == 2 and tables[0] == tables[1]
    gpu_cases = [{'syntheticVertexUniformVectors': int(k), 'nativeRQMaxBonesFromSealedProof': v}
                 for k, v in tables[0].items()]
    pairs = re.findall(r'\{"([^\"]+)",R"RRP_SKIN\((.*?)\)RRP_SKIN",R"RRP_SKIN\((.*?)\)RRP_SKIN"\}', header.read_text('utf8'), re.S)
    results = []
    for name, vertex, fragment in pairs:
        v, f = uniforms(vertex), uniforms(fragment)
        bone = [r for r in v if r['name'] == 'Bones']
        assert len(bone) == 1 and bone[0]['type'] == 'vec4' and bone[0]['arrayLength'] == 96
        nonbone = sum(r['conservativeRows'] for r in v if r['name'] != 'Bones')
        cases = []
        for case in gpu_cases:
            n = case['nativeRQMaxBonesFromSealedProof']
            total = n * 3 + nonbone
            cases.append({**case, 'projectedBonesVec4': n * 3,
                          'declaredConservativeRowsIncludingSamplers': total,
                          'arithmeticHeadroomToSyntheticLimit': case['syntheticVertexUniformVectors'] - total,
                          'thisIsNotNewBuilderOrDriverExecution': True})
        results.append({'name': name, 'vertexSHA256': sha(vertex.encode()),
            'fragmentSHA256': sha(fragment.encode()), 'vertexDeclarations': v,
            'fragmentDeclarations': f, 'vertexNonBonesConservativeRows': nonbone,
            'fragmentConservativeRowsIncludingSamplers': sum(r['conservativeRows'] for r in f),
            'fragmentSamplerDeclarations': sum(r['arrayLength'] for r in f if r['sampler']),
            'projectedVertexCases': cases})
    assert len(results) == 28
    report = {'schema': 'rrp-declared-skin-uniform-budget-v1',
        'createdUTC': datetime.now(timezone.utc).isoformat(),
        'scriptSHA256': sha(Path(__file__).read_bytes()),
        'scope': {'staticSourceAndArithmeticOnly': True, 'declarationRowsConservativeOnePerScalarVector': True,
            'matrixColumnsCountedSeparately': True, 'samplersExplicitlyIncludedAndReportedSeparately': True,
            'activeUniformLivenessPackingOrLinkerAllocationKnown': False,
            'newNativeInitializationBuilderCompilerOrGPUExecution': False,
            'actualPhoneLimitsOrDrawKnown': False},
        'relatedEvidence': [pin(prior), pin(native_caps), pin(stage / 'build/scene-build-report.json')],
        'sourceHeader': pin(header), 'sourceTransform': pin(transform),
        'canonicalBonesPolicy': {'numericVectorBoundsInclusive': [3, 768], 'mustBeMultipleOf': 3,
            'decimalNoLeadingZero': True, 'normalizationIsTemporaryTokenMatchOnly': True,
            'matchedOutputRetainsOriginalUniformBound': 'Static source edit-flow review; prior fixture source contains the same assertion but was not executed or rebound here'},
        'canonicalBonesFunctionRegionSHA256': sha(canon.encode()),
        'nativeBudgetFormulaReused': 'min(128, trunc((N-32)/3))',
        'profiles': results,
        'summary': {'profiles': len(results),
            'vertexNonBonesRowsMinMax': [min(r['vertexNonBonesConservativeRows'] for r in results), max(r['vertexNonBonesConservativeRows'] for r in results)],
            'fragmentRowsMinMax': [min(r['fragmentConservativeRowsIncludingSamplers'] for r in results), max(r['fragmentConservativeRowsIncludingSamplers'] for r in results)],
            'minimumProjectedArithmeticHeadroom': min(c['arithmeticHeadroomToSyntheticLimit'] for r in results for c in r['projectedVertexCases'])}}
    dest.write_text(json.dumps(report, indent=2) + '\n', encoding='utf8')
    print(json.dumps(report['summary']))

if __name__ == '__main__':
    main()
