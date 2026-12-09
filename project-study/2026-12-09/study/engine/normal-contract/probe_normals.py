"""CPU geometric normal experiment and pinned profile expression inventory.

No shader compiler, driver, native Game or runtime assets are executed/changed.
Skinned part is identity in the arithmetic experiment: only object transform
effects are compared. Varying per-vertex skin weights are not qualified here.
"""
from pathlib import Path
from datetime import datetime, timezone
import hashlib, json, math, re
R = Path(__file__).resolve().parent
W = R.parents[4]

def sha(b):
    return hashlib.sha256(b).hexdigest()

def dot(a, b):
    return math.fsum(x*y for x, y in zip(a, b))

def cross(a, b):
    return (a[1]*b[2]-a[2]*b[1], a[2]*b[0]-a[0]*b[2], a[0]*b[1]-a[1]*b[0])

def norm(v):
    length = math.sqrt(dot(v, v))
    if length <= 1e-14:
        return None
    return tuple(x/length for x in v)

def mul(m, v):
    return tuple(dot(row, v) for row in m)

def cofactor(m):
    out = []
    for r in range(3):
        row = []
        for c in range(3):
            a = [[m[i][j] for j in range(3) if j != c] for i in range(3) if i != r]
            row.append((-1 if (r+c) % 2 else 1) * (a[0][0]*a[1][1]-a[0][1]*a[1][0]))
        out.append(tuple(row))
    return tuple(out)

def main():
    dest = R / 'normal-math-v1.json'
    assert not dest.exists()
    prior = R.parent / 'skin-variants/profile-influences-v1.json'
    profile_proof = json.loads(prior.read_text('utf8'))
    header = W / profile_proof['sourceHeader']['path']
    data = header.read_bytes()
    assert sha(data) == profile_proof['sourceHeader']['sha256']
    pairs = re.findall(r'\{"([^\"]+)",R"RRP_SKIN\((.*?)\)RRP_SKIN",R"RRP_SKIN\((.*?)\)RRP_SKIN"\}', data.decode('utf8'), re.S)
    observed = []
    for name, vertex, fragment in pairs:
        compact = re.sub(r'\s+', '', vertex)
        expression = 'normalize(mat3(ObjMatrix)*(Normal*mat3(Btl)))'
        observed.append({'name': name, 'vertexSHA256': sha(vertex.encode()),
                         'objectAndBoneNormalExpressionMatched': expression in compact})
    assert len(observed) == 28 and all(r['objectAndBoneNormalExpressionMatched'] for r in observed)
    transforms = [
        ('identity', ((1., 0., 0.), (0., 1., 0.), (0., 0., 1.))),
        ('Z90', ((0., -1., 0.), (1., 0., 0.), (0., 0., 1.))),
        ('uniform-2-Z90', ((0., -2., 0.), (2., 0., 0.), (0., 0., 2.))),
        ('nonuniform-2-1-half', ((2., 0., 0.), (0., 1., 0.), (0., 0., .5))),
        ('shear', ((1., .5, 0.), (0., 1., .25), (0., 0., 1.))),
        ('mirror-X', ((-1., 0., 0.), (0., 1., 0.), (0., 0., 1.))),
        ('singular-Z-zero', ((1., 0., 0.), (0., 1., 0.), (0., 0., 0.)))]
    triangles = [('tilted', (1., 0., 1.), (0., 1., 1.)),
                 ('flat-XY', (1., 0., 0.), (0., 1., 0.)),
                 ('general', (1., 2., -1.), (-2., 1., 3.))]
    rows = []
    for label, matrix in transforms:
        determinant = dot(matrix[0], cross(matrix[1], matrix[2]))
        cof = cofactor(matrix)
        for triangle, a, b in triangles:
            original = cross(a, b)
            wa, wb = mul(matrix, a), mul(matrix, b)
            geometric = cross(wa, wb)
            transformed_cofactor = mul(cof, original)
            assert all(abs(x-y) <= 1e-10 for x, y in zip(geometric, transformed_cofactor))
            direct = norm(mul(matrix, original))
            surface = norm(geometric)
            inv_t = None
            if determinant != 0:
                inv_t = norm(tuple(x/determinant for x in transformed_cofactor))
                assert inv_t and surface
                assert abs(dot(inv_t, wa)) < 1e-10 and abs(dot(inv_t, wb)) < 1e-10
                assert abs(abs(dot(inv_t, surface))-1.) < 1e-10
                if label in ('identity', 'Z90', 'uniform-2-Z90'):
                    assert direct and abs(dot(direct, surface)-1.) < 1e-10
            alignment = dot(direct, surface) if direct and surface else None
            angle = math.degrees(math.acos(min(1., abs(alignment)))) if alignment is not None else None
            rows.append({'transform': label, 'triangle': triangle, 'determinant': determinant,
                'objectMatrix': matrix, 'inputEdges': [a, b],
                'geometricNormalFromTransformedEdges': surface,
                'directMat3NormalNormalized': direct,
                'inverseTransposeNormalNormalized': inv_t,
                'directVsSurfaceUnorientedAngleDegrees': angle,
                'directVsWindingSurfaceSignedAlignment': alignment,
                'inverseTransposePolicyDefined': determinant != 0,
                'reflectionRequiresSeparateWindingAndHandednessPolicy': determinant < 0,
                'cofactorMatchesIndependentTransformedEdgeCross': True, 'passed': True})
    conditional = [r for r in rows if r['transform'] in ('nonuniform-2-1-half', 'shear') and (r['directVsSurfaceUnorientedAngleDegrees'] or 0) > .01]
    assert conditional
    report = {'schema': 'rrp-normal-object-transform-math-v1',
        'createdUTC': datetime.now(timezone.utc).isoformat(), 'status': 'passed',
        'scriptSHA256': sha(Path(__file__).read_bytes()),
        'profileEvidenceSHA256': sha(prior.read_bytes()),
        'sourceHeaderSHA256': sha(data), 'selectedPublishedProfileExpressions': observed,
        'scope': {'CPUArithmeticOnly': True, 'syntheticTrianglesAndObjectTransforms': True,
            'boneMatrixIdentityInComparison': True, 'nativeOrShaderOrDriverExecuted': False,
            'currentDrawSelectionOrLiveObjectScaleKnown': False,
            'currentGameVisualBugProven': False, 'varyingSkinWeightNormalDerivativeQualified': False},
        'cases': rows, 'caseCount': len(rows),
        'nonsingularCases': sum(r['determinant'] != 0 for r in rows),
        'singularCasesKeptUnqualified': sum(r['determinant'] == 0 for r in rows),
        'conditionalDirectNormalDisagreementCases': len(conditional)}
    dest.write_text(json.dumps(report, indent=2) + '\n', encoding='utf8')
    print(json.dumps({k: report[k] for k in ('status', 'caseCount', 'nonsingularCases', 'singularCasesKeptUnqualified', 'conditionalDirectNormalDisagreementCases')}))

if __name__ == '__main__':
    main()
