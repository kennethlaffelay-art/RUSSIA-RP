"""Independent read-only Android fixture review: exact bytes and SVD normal oracle."""
from pathlib import Path
from datetime import datetime, timezone
import hashlib, json, re
import numpy as np

Q = Path(__file__).resolve().parent
G = Q.parents[1]
W = G.parents[1]
F = G / 'validation/skin-shader'
A = W / 'work/engine-night-20261210/source-audit'
REVIEW = W / 'work/engine-night-20261210/sky-validation/skin-review'


def sha(b):
    return hashlib.sha256(b).hexdigest()


def bind(p):
    b = p.read_bytes()
    return {'path': p.relative_to(W).as_posix(), 'bytes': len(b), 'sha256': sha(b)}


def unit(v):
    return v / np.linalg.norm(v)


def svd_solve(a, b):
    # This second oracle does not import the author's cofactor or solve routine.
    u, singular, vh = np.linalg.svd(a)
    assert singular[-1] > 0
    return vh.T @ ((u.T @ b) / singular)


def floats(text):
    # Read the actual binary32 constants consumed by the compiled GL fixture.
    assert re.fullmatch(r'[0-9eE+., f\-]+', text), text
    return np.asarray([float(t.strip().removesuffix('f'))
                       for t in text.split(',')], dtype=np.float32).astype(float)


def main():
    sources, artifacts = {}, {}
    checks = 0

    def pin(p, expected=None):
        nonlocal checks
        b = p.read_bytes()
        h = sha(b)
        assert expected is None or h == expected, (str(p), h, expected)
        key = p.relative_to(W).as_posix()
        assert key not in sources or sources[key] == h
        sources[key] = h
        checks += 1
        return b

    def named(key, p, expected=None):
        raw = pin(p, expected)
        artifacts[key] = bind(p)
        return json.loads(raw)

    sr = named('fixtureSourceReceipt', F / 'source-receipt.json',
               'e59be7b7217c087074413b31f19794a4acd0f598408ccc094df90d36018e5e44')
    build = named('fixtureBuildReceipt', F / 'build-report.json',
                  'f4b2f2abea8afe2ef330ba4a8b2420166114ff4cf8fa6a0e3d4dcc5e80f40209')
    runpath = F / 'result-5e1f79c5/execution-receipt.json'
    run = named('actualAndroidExecutionReceipt', runpath,
                '971e0e045e7db953ae3b52da3a4ad726acbc7929c891388b7df69ad6c53c4a5a')
    assert sr['sourceBinding'] == build['sourceBinding']
    for path, digest in build['sourceBinding'].items():
        pin(W / path, digest)
    for path, digest in run['old244245SourceAndSealsUnchanged'].items():
        pin(W / path, digest)
    for binding in (build['sourceReceipt'], build['builder'], build['artifact']):
        b = pin(W / binding['path'], binding['sha256'])
        assert len(b) == binding['bytes']
    assert build['sourceReceipt']['sha256'] == sha((F / 'source-receipt.json').read_bytes())
    binary = pin(W / build['artifact']['path'], run['fixtureSHA256'])
    assert len(binary) == 1235600 and binary[:4] == b'\x7fELF'
    assert build['artifact']['sha256'] == 'dc30e11974c48300a496ec88626ddb78876e5746ddb01178ff348a0f6f16ecac'
    assert run['buildReceiptSHA256'] == sha((F / 'build-report.json').read_bytes())
    assert run['sourceSHA256'] == sha(pin(F / 'run_fixture.py'))
    helper = W / 'work/engine-night-20261210/android-lab/lab_common.py'
    pin(helper, run['helperSHA256'])
    assert '--target=x86_64-linux-android26' in build['command']
    assert '-fno-fast-math' in build['command'] and '-Werror' in build['command']
    assert build['GLExecuted'] is False and not build['actualGame']
    assert run['passed'] and run['exitCode'] == 0 and run['remoteSHA256Verified']
    assert re.fullmatch(r'/data/local/tmp/rrp246-skin-shader-q01a2324a-[0-9a-f]{32}', run['remoteOwnedDirectory'])
    assert run['mainClientBefore'] == run['mainClientAfter'] == {'versionCodes': [], 'PID': ''}
    assert run['packageInventoryUnchanged'] and run['ownedContextClosed']
    assert all(run[k] is False for k in ('PackageInstalled', 'ActivityStarted',
                                        'MainClientAPKOrDataRead', 'actualGame', 'physicalGPU'))
    stdout = pin(runpath.parent / 'stdout.txt', run['rawStdoutSHA256'])
    stderr = pin(runpath.parent / 'stderr.txt', run['rawStderrSHA256'])
    assert stderr == b''
    actual = named('actualAndroidPixelReport', runpath.parent / 'report.json', run['reportSHA256'])
    assert [json.loads(line) for line in stdout.decode().splitlines() if line.startswith('{')] == [actual]
    assert actual['passed'] and actual['failures'] == []
    assert actual['checks'] == run['checks'] == 3958
    assert actual['sourceProfiles'] == 28 and actual['cases'] == 476
    assert actual['drawCalls'] == 1064 and actual['analyticChannelComparisons'] == 3758496
    assert actual['legacyFallbackRGBAExactChecks'] == actual['emissiveRGBAExactChecks'] == 56
    assert actual['maxAnalyticRGBErrorByte'] == .518898 < 2.5
    assert actual['maxVisibleCorrectionByte'] == 52
    assert actual['actualGLVersion'] == run['actualGLVersion'] == 'OpenGL ES 2.0 (OpenGL ES 3.0 SwiftShader 4.0.0.1)'
    assert actual['renderer'] == run['renderer'] == 'Android Emulator OpenGL ES Translator (Google SwiftShader)'
    assert actual['fragmentHighpBits'] == 23 and actual['ownedContextClosed']
    assert all(actual[k] is False for k in ('actualGame', 'physicalGPU', 'nativeProducer'))

    before = json.loads(pin(A / 'current-extraction.json'))['profiles']
    after = json.loads(pin(A / 'candidate-v2-extraction.json'))['profiles']
    exact_v3 = named('independentV3SourceAndGeometryQualification',
                     REVIEW / 'skin-normal-independent-qualification.json',
                     '1933ec11f6ca342964dacfb4d0a2a30d7c694964b171e3286ffa16934afe7dc9')
    assert exact_v3['status'] == 'passed-scoped-host-GPU-and-exact-source'
    assert exact_v3['independentSourceClosure']['allFourStageBytesEqualQualifiedV2']
    assert exact_v3['independentSourceClosure']['checks'] == 743
    for path, digest in exact_v3['sourceBinding'].items():
        pin(W / path, digest)
    pin(G / 'normal_math/normal_adapter.cpp',
        '3a7d2fb6c9b6167008be754f3472cf3eeacb067a8cfd1bbc5ee733ed9b76e9e1')
    pin(G / 'lighting/secondary-next/secondary_profiles.h',
        '53421b6870704b10d2012a79cd789ddeecd45bc99dab4e07cf2d76e41b29f5da')
    native = json.loads(pin(G / 'build/scene-build-report.json',
                            '50a0d12957dbd88b3694fcca0e932797756d9c2a106756e11b4f0d1d33450629'))
    assert len(native['sourceSHA256']) == 56
    for path, digest in native['sourceSHA256'].items():
        pin(G / path, digest)

    header = pin(F / 'skin_sources.h').decode()
    embedded = re.findall(r'R"RRPSKIN\((.*?)\)RRPSKIN"', header, re.S)
    assert len(before) == len(after) == 28 and len(embedded) == 112
    meta = re.findall(r'^\{(\d+),(true|false),(true|false),R"RRPSKIN', header, re.M)
    assert len(meta) == 28
    embedded_i = 0
    for i, (old, new) in enumerate(zip(before, after)):
        assert int(meta[i][0]) == i
        strings = []
        for row in (old, new):
            for stage in ('candidate.vertex', 'candidate.fragment'):
                binding = row['stages'][stage]
                b = pin(W / binding['path'], binding['sha256'])
                assert len(b) == binding['bytes']
                assert embedded[embedded_i].encode() == b
                # Check the emitted fixture binary actually contains the frozen sources.
                assert b in binary
                strings.append(b.decode())
                embedded_i += 1
        assert meta[i][1] == str('rrpS_Wrap' in strings[1]).lower()
        assert meta[i][2] == str('AlphaModulate' in strings[1]).lower()
        assert strings[1] == strings[3]  # Fragment arithmetic remains byte exact.
        assert 'vec4 WorldPos = ObjMatrix * (vec4(Position,1.0) * Btl' in strings[0]
        old_position = strings[0].split('vec4 WorldPos = ')[1].split('vec3 WorldNormal=')[0]
        new_position = strings[2].split('vec4 WorldPos = ')[1].split('vec3 WorldNormal=')[0]
        assert old_position == new_position

    vertices = floats(re.search(r'static const float vertices\[\]=\{([^}]+)\};', header)[1]).reshape(3, 6)
    assert np.isfinite(vertices).all() and np.array_equal(vertices[:, 3:], np.tile(vertices[0, 3:], (3, 1)))
    normal = vertices[0, 3:]
    assert abs(np.linalg.norm(normal) - 1) < 1e-6
    entries = header.split('static const SkinCase cases[]={', 1)[1].strip().removesuffix('};').strip().splitlines()
    assert len(entries) == 17 and len(sr['cases']) == 17
    reviews = []
    target_error = direction_error = max_perp = 0.
    multipliers = np.array([.48, .455, .42]) * 255.
    for entry, declared in zip(entries, sr['cases']):
        match = re.fullmatch(r'\{"([^"]+)",(.*),(true|false),(true|false)\},', entry)
        assert match
        name, payload, fb, equivalent = match.groups()
        assert name == declared['name']
        arrays = re.findall(r'\{([^}]+)\}', payload)
        assert len(arrays) == 8
        obj, view, projection, bones, weights, direction, expected_old, expected_new = map(floats, arrays)
        assert [len(a) for a in map(floats, arrays)] == [16, 16, 16, 48, 4, 3, 3, 3]
        assert all(np.isfinite(a).all() for a in (obj, view, projection, bones, weights, direction, expected_old, expected_new))
        obj = obj.reshape(4, 4, order='F')
        view = view.reshape(4, 4, order='F')
        projection = projection.reshape(4, 4, order='F')
        bones = bones.reshape(4, 3, 4)
        assert np.array_equal(obj[3], [0, 0, 0, 1]) and weights[3] == 0 and np.all(bones[:, :, 3] == 0)
        assert np.all(weights >= 0) and abs(weights.sum() - 1) < 1e-6
        # GLSL uploads each bone ROW into a mat4 COLUMN then row-multiplies Position.
        # Thus local column-position map is the weighted row array, not its transpose.
        blend = np.einsum('i,ijk->jk', weights[:3], bones[:3, :, :3])
        linear = obj[:3, :3] @ blend
        scaled = obj[:3, :3] / np.max(np.abs(obj[:3, :3])) @ (blend / np.max(np.abs(blend)))
        scaled /= np.max(np.abs(scaled))
        sign, log_abs_det = np.linalg.slogdet(scaled)
        scaled_abs_det = 0. if sign == 0 else float(np.exp(log_abs_det))
        fallback = scaled_abs_det <= 1e-6
        assert fallback == (fb == 'true') == declared['fallback']
        old_normal = unit(svd_solve(obj[:3, :3].T, blend @ normal))
        new_normal = old_normal if fallback else unit(svd_solve(linear.T, normal))
        d_error = float(np.max(np.abs(direction - new_normal)))
        assert d_error < 4e-8, (name, d_error)
        direction_error = max(direction_error, d_error)
        old_cos = max(0., float(old_normal @ direction))
        new_cos = max(0., float(new_normal @ direction))
        # Every measured case lies in the positive half space. Therefore the
        # fixture's recovered clamped cosine is also valid for its wrap formula.
        assert old_cos > 0 and new_cos > 0
        e_error = max(float(np.max(np.abs(expected_old - multipliers * old_cos))),
                      float(np.max(np.abs(expected_new - multipliers * new_cos))))
        assert e_error < 1e-5, (name, e_error)
        target_error = max(target_error, e_error)
        world = (linear @ vertices[:, :3].T).T
        homogeneous = np.column_stack((world, np.ones(3)))
        clip = (projection @ view @ homogeneous.T).T
        assert np.all(np.abs(clip[:, :2] / clip[:, 3, None]) < .801)
        tangents = [world[1] - world[0], world[2] - world[0]]
        assert np.linalg.norm(np.cross(*tangents)) > 1e-8
        perp = max(abs(float(new_normal @ unit(t))) for t in tangents)
        if not fallback:
            assert perp < 1e-6, (name, perp)
            max_perp = max(max_perp, perp)
        if equivalent == 'true':
            assert np.max(np.abs(old_normal - new_normal)) < 1e-6
        reviews.append({'name': name, 'fallback': fallback,
                        'scaledAbsDeterminant': scaled_abs_det,
                        'actualF32TargetMaxErrorByte': e_error,
                        'actualF32DirectionMaxError': d_error,
                        'newNormalTangentMaxCosine': None if fallback else perp})

    cpp = pin(F / 'skin_fixture.cpp').decode()
    body = pin(F / 'fixture_body.inc').decode()
    previous = sr['previousUtilitySource']
    prefix_source = pin(W / previous['path'], previous['sha256']).decode()
    prefix = prefix_source.split('struct Case{')[0].replace('#include "point_sources.h"', '#include "skin_sources.h"').replace('static ', '[[maybe_unused]] static ')
    assert cpp == prefix + body
    for token in ('localWorst<=2.5', 'check(before==after,"singular legacy entireRGBA byteexact")',
                  'check(ea==eb,"zero light emissive entireRGBA byteexact")',
                  'check(alphaExact&&coverageExact', 'meta(p[0],true)==meta(p[1],true)',
                  'meta(p[0],false)==meta(p[1],false)', 'const unsigned char white[]={255,255,255,255}',
                  'scalar(p,"EnvMapCoefficient",0)', 'vec(p,"FogDistances",{0,0,0})',
                  'source.wrapped?(oldcos+.3)/1.3:oldcos', 'glUniform4fv(b,12,c.bones)',
                  'glVertexAttrib4f(5,0,1,2,3)', 'GL_CONTEXT_CLIENT_VERSION'):
        if token == 'GL_CONTEXT_CLIENT_VERSION':
            token = 'EGL_CONTEXT_CLIENT_VERSION,2'
        assert token in body, token
    assert '(F32' not in body  # All actual GL inputs come directly from parsed arrays.
    assert cpp.count('glDrawArrays(GL_TRIANGLES,0,3)') == 1
    assert cpp.count('skinDraw(p[0],vbo,texture,c,false)') == cpp.count('skinDraw(p[1],vbo,texture,c,false)') == 1
    sources[Path(__file__).relative_to(W).as_posix()] = sha(Path(__file__).read_bytes())
    report = {
        'schema': 'rrp246-skin-normal-Android-independent-qualification-v1',
        'status': 'passed',
        'createdUTC': datetime.now(timezone.utc).isoformat(),
        'scope': 'Independent exact-source, binary/source-receipt and float32 SVD-oracle review of the actual public Android software GLES2 skin-normal fixture.',
        'sourceBinding': sources, 'artifactBinding': artifacts,
        'independentChecks': {
            'bindingChecks': checks, 'nativeSourceInputs': 56,
            'exactEmbeddedGLSLStages': embedded_i, 'allEmbeddedGLSLPresentInBinary': True,
            'exactOldNewShaderPairs': 28, 'allFragmentsByteExact': True,
            'allPositionShaderCodeByteExact': True,
            'actualF32MatrixCases': len(reviews),
            'independentOracle': 'SVD solution of transpose(object*weighted bone-row position map), with original-route SVD solution for normalized determinant <=1e-6.',
            'maxHeaderTargetDifferenceByte': target_error,
            'maxHeaderLightDirectionDifference': direction_error,
            'maxCorrectedNormalTangentCosine': max_perp,
            'sameObjectBonesWeightsPositionInputsBeforeAfter': True,
            'sourceUtilityPrefixReconstructionByteExact': True,
            'unchangedGPUAcceptanceToleranceByte': 2.5,
            'noDeviceOrGLRerunForThisReview': True},
        'actualAndroidEvidence': actual,
        'cases': reviews,
        'actualES2Driver': True, 'actualAndroidDriver': True,
        'actualES3Driver': False, 'actualGame': False,
        'physicalPhone': False, 'physicalARMGPUVerified': False,
        'appInstallationVerified': False, 'nativeGameLoadVerified': False,
        'newWorldSkyHeadlightProducerEnabled': False,
        'limits': [
            'Android API30 x86_64 owned standalone process, public software GLES2 SwiftShader 4.0.0.1. This is not a physical phone or Game-frame result.',
            'The 28 primary shader pairs are the exact compiled C++ extraction, independently proven byte equal to conditional V3. Regenerated76secondary fingerprints and active combined EnvMap/secondary/fog are qualified by separate host reports.',
            'White1x1texel, zero EnvMap coefficient, zero fog and zero backlight isolate the diffuse normal response. The two emissive controls isolate normal-independent color. Authored texture-frequency, phone visuals and live draw integration are not exercised.',
            'Matrices, weights, vertices, normal, direction and target arrays were parsed from actual float32 header constants. The second oracle uses SVD rather than implementation cofactors or the author solve routine; tolerances for oracle roundoff do not replace the unchanged2.5byte GPU acceptance threshold.',
            'Locally constant skin weights only. Spatial weight derivatives, remeshing, animation quality, actual Game FPS/heat and throughput are not proven. The added vertex arithmetic has no claimed performance gain.',
            'The two singular/near-singular cases deliberately retain exact legacy behavior; determinant gating is not a universal matrix-conditioning guarantee.',
            'Raw stdout/report and source/build/run bindings were reviewed without replaying GL or issuing ADB commands. The separate ABI seal qualifies three-ABI publicJNI lifecycles; this image fixture does not load the native graphics bridge.'
        ]
    }
    for path, digest in sources.items():
        assert sha((W / path).read_bytes()) == digest
    target = Q / 'skin-normal-android-independent-qualification.json'
    assert not target.exists()
    target.write_text(json.dumps(report, indent=2) + '\n')
    print(json.dumps({'status': 'passed', 'checks': checks,
                      'sourceBindings': len(sources), 'canonical': target.relative_to(W).as_posix(),
                      'sha256': sha(target.read_bytes()),
                      'maxIndependentTargetErrorByte': target_error,
                      'maxIndependentDirectionError': direction_error}))


if __name__ == '__main__':
    main()
