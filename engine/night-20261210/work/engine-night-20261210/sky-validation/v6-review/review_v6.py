"""Independent frozen V6 inverse-source, float32 coordinate and48lane contract review."""
from pathlib import Path
from datetime import datetime, timezone
import ctypes, hashlib, json, math, re, struct, subprocess, sys
import numpy as np
sys.dont_write_bytecode = True
R = Path(__file__).resolve().parent
N = R.parents[1]
W = N.parents[1]
V6 = N / 'lights/translation-research/proposal-v6'
BIN = Path('C:/Users/vladi/Documents/Codex/rrp-ndk-r27d/toolchains/llvm/prebuilt/windows-x86_64/bin')


def sha(b):
    return hashlib.sha256(b).hexdigest()


def f32(a):
    return np.asarray(a, dtype=np.float32).astype(float)


def normalized(v):
    largest = float(np.max(np.abs(v)))
    if largest <= 1e-20:
        return None
    u = v / largest
    return u / math.sqrt(sum(float(x) ** 2 for x in u))


def area(a, b, c):
    return float((b[0] - a[0]) * (c[1] - a[1]) - (b[1] - a[1]) * (c[0] - a[0]))


def independent_oracle(case, quality, flags):
    # All inputs are freshly rounded from the recorded fixture case, rather than
    # importing any author data(), oracle(), cases() or solve implementation.
    translation = f32(case.get('translation', [0, 0, 0]))
    matrix = f32(case.get('linear', np.eye(3)))
    position = f32(case.get('positions', [[-.8, -.7, 0], [.8, -.7, 0], [0, .8, 0]]))
    local = f32(position @ matrix.T)
    world = f32(local + translation)
    camera = f32(translation + [0, 0, 3])
    origin = f32(translation - camera)
    relative = f32(local + origin)
    screen = f32(f32(world - translation) * f32(case.get('projectionScale', [1, 1, 1])))[:, :2]
    pixel_screen = np.array([1 / 64, -15 / 64])
    determinant = area(screen[0], screen[1], screen[2])
    weights = np.array([area(pixel_screen, screen[1], screen[2]),
                        area(screen[0], pixel_screen, screen[2]),
                        area(screen[0], screen[1], pixel_screen)]) / determinant
    assert weights.min() > .025 and abs(weights.sum() - 1) < 1e-12
    absolute_pixel = weights @ world
    relative_pixel = weights @ relative
    old_normal = normalized(np.cross(world[1] - world[0], world[2] - world[0]))
    new_normal = normalized(np.cross(relative[1] - relative[0], relative[2] - relative[0]))
    if determinant < 0:
        old_normal = None if old_normal is None else -old_normal
        new_normal = None if new_normal is None else -new_normal
    points = f32(np.asarray(case['points']) + translation)
    axes = f32(case['axes'])
    radii, inner, outer = map(f32, (case['radii'], case['inner'], case['outer']))
    colors = f32(case.get('rgb', [[1.1, .7, .4], [.25, .7, .9], [.8, .3, .15]]))
    code = -128 * float(f32(case['tag']))
    nearest = math.floor(code + .5)
    encoded = 1 <= nearest <= 64 and abs(code - nearest) < .001
    dynamic = (nearest - 1) % 8 if encoded else 0
    valid = (nearest - 1) // 8 if encoded else 0
    enabled = encoded and not (dynamic & ~valid) and np.linalg.det(matrix) > 1e-12
    raw_spots = float(f32(case['spotMask']))
    spots = math.floor(raw_spots + .5)
    spots_ok = 0 <= spots <= 7 and abs(raw_spots - spots) < .001
    accumulated = np.zeros(3)
    detail = []
    for i in range(3):
        use_relative = spots_ok and bool(spots & (1 << i))
        displacement = f32(points[i] - camera) - relative_pixel if use_relative else points[i] - absolute_pixel
        normal = new_normal if use_relative else old_normal
        length = math.sqrt(sum(float(v) ** 2 for v in displacement))
        response = 0.
        cone = 0.
        if enabled and dynamic & (1 << i) and normal is not None and 1e-4 < radii[i] <= 4096 and 1e-4 < length < radii[i]:
            radial = ((radii[i] - length) * (radii[i] + length) / radii[i] ** 2) ** 2
            diffuse = max(0., float(normal @ displacement) / length)
            cone = 1. if spots_ok else 0.
            if use_relative:
                largest_axis = float(np.max(np.abs(axes[i])))
                cone = 0.
                if 1e-12 < largest_axis <= 1e12 and outer[i] >= -1 and inner[i] <= 1 and inner[i] - outer[i] >= 1e-4:
                    axis = normalized(axes[i])
                    cosine = -float(axis @ displacement) / length
                    edge_fraction = min(1., max(0., (cosine - outer[i]) / (inner[i] - outer[i])))
                    cone = 3 * edge_fraction ** 2 - 2 * edge_fraction ** 3
            response = diffuse * radial * cone
            accumulated += response * np.maximum(colors[i], 0)
        detail.append({'spot': use_relative, 'displacement': displacement.tolist(),
                       'response': response, 'cone': cone})

    def tone(rgb):
        def channel(value):
            if quality and value > .75:
                u = value - .75
                value = .75 + u / (1 + 1.6 * u)
            return min(1., max(0., value))
        return np.array([channel(float(v)) for v in rgb])

    base = f32([.15, .16, .17]) * f32([.4, .3, .2]) + f32([.2, .25, .3])
    texture = np.array([170, 140, 110, case.get('textureAlpha', 171)]) / 255.
    alpha = float(f32(.85)) * float(f32(.8))
    modulate = float(f32(case.get('alphaModulate', .7))) if flags == '0x42e' else 1.
    coverage = min(1., max(0., texture[3] * alpha * modulate))
    color = np.clip(tone(base) + (tone(base + accumulated * f32([.8, .7, .6])) - tone(base)) * coverage, 0, 1)
    rgba = np.r_[texture[:3] * color, texture[3] * alpha]
    if flags != '0x2a':
        camera_distance = np.sqrt(np.sum((world - camera) ** 2, axis=1))
        fog_distance = np.minimum(1., camera_distance * float(f32(.2)))
        fog_height = np.clip((160 - world[:, 2]) / 155, 0, 1) ** 1.6
        fog = float(weights @ (fog_distance * fog_height)) * .92
        rgba[:3] = rgba[:3] * (1 - fog) + f32([.12, .16, .2]) * fog
    rgba[3] *= modulate
    return rgba * 255, {'weights': weights.tolist(), 'objectOriginRelative': origin.tolist(),
                        'camera': camera.tolist(), 'relativePixel': relative_pixel.tolist(),
                        'absolutePixel': absolute_pixel.tolist(), 'slots': detail}


def reverse_approved_v6(vertex, fragment):
    def remove_once(text, old, new=''):
        assert text.count(old) == 1, old
        return text.replace(old, new)
    vertex = remove_once(vertex, '\nvarying highp vec3 rrpR_World;\nuniform highp vec3 rrpR_ObjectOriginRelative;')
    vertex = remove_once(vertex, 'rrpR_World=mat3(ObjMatrix)*Position+rrpR_ObjectOriginRelative;')
    fragment = remove_once(fragment, '\nvarying highp vec3 rrpR_World;\nuniform highp vec3 rrpR_CameraOrigin;')
    fragment = remove_once(fragment, 'highp vec3 rrpR_N=cross(dFdx(rrpR_World),dFdy(rrpR_World));highp float rrpR_NS=max(max(abs(rrpR_N.x),abs(rrpR_N.y)),abs(rrpR_N.z));')
    fragment = remove_once(fragment, '&&(rrpW_NS>1.e-20||rrpR_NS>1.e-20)&&rrpW_Coverage>0.', '&&rrpW_NS>1.e-20&&rrpW_Coverage>0.')
    old_normal = 'rrpW_N/=rrpW_NS;rrpW_N*=inversesqrt(dot(rrpW_N,rrpW_N));if(!gl_FrontFacing)rrpW_N=-rrpW_N;'
    fragment = remove_once(fragment, 'if(rrpW_NS>1.e-20){' + old_normal + '}if(rrpR_NS>1.e-20){rrpR_N/=rrpR_NS;rrpR_N/=sqrt(dot(rrpR_N,rrpR_N));if(!gl_FrontFacing)rrpR_N=-rrpR_N;}', old_normal)
    for i, suffix in enumerate(('', '2', '3')):
        dynamic = ['rrpW_Mask', 'floor(rrpW_Mask*.5)', 'floor(rrpW_Mask*.25)'][i]
        spots = ['rrpH_Mask', 'floor(rrpH_Mask*.5)', 'floor(rrpH_Mask*.25)'][i]
        opening = 'if(mod(' + dynamic + ',2.)>0.){'
        start = fragment.index(opening)
        cursor = start + len(opening)
        nesting = 1
        while nesting:
            nesting += int(fragment[cursor] == '{') - int(fragment[cursor] == '}')
            cursor += 1
        block = fragment[start:cursor]
        guard = 'bool rrpR_Spot=rrpH_MaskOK&&mod(' + spots + ',2.)>0.;if((rrpR_Spot&&rrpR_NS>1.e-20)||(!rrpR_Spot&&rrpW_NS>1.e-20)){'
        block = remove_once(block, guard)
        assert block.endswith('}}')
        block = block[:-1]
        block = remove_once(block, 'if(rrpR_Spot){highp vec3 rrpR_Light=DirLight' + suffix + 'Direction-rrpR_CameraOrigin;rrpW_To=rrpR_Light-rrpR_World;}')
        point = 'rrpW_D+=max(dot(rrpW_N,rrpW_To*inversesqrt(rrpW_D2)),0.)*max(DirLight' + suffix + 'DiffuseColor,vec3(0.))*rrpW_Att;'
        spot = 'rrpW_D+=max(dot(rrpR_N,rrpW_To/sqrt(rrpW_D2)),0.)*max(DirLight' + suffix + 'DiffuseColor,vec3(0.))*rrpW_Att;'
        block = remove_once(block, 'if(rrpR_Spot){' + spot + '}else{' + point + '}', point)
        fragment = fragment[:start] + block + fragment[cursor:]
    assert 'rrpR_' not in vertex + fragment
    return vertex.encode(), fragment.encode()


def main():
    pins = {}
    artifacts = {}

    def pin(path, expected=None, size=None):
        b = path.read_bytes()
        h = sha(b)
        assert expected is None or h == expected, (str(path), h, expected)
        assert size is None or len(b) == size
        key = path.relative_to(W).as_posix()
        assert key not in pins or pins[key] == h
        pins[key] = h
        return b

    def binding(path):
        b = pin(path)
        return {'path': path.relative_to(W).as_posix(), 'sha256': sha(b), 'bytes': len(b)}

    def recursive_bindings(value):
        if isinstance(value, dict):
            if all(isinstance(value.get(k), str) for k in ('path', 'sha256')):
                pin(W / value['path'], value['sha256'], value.get('bytes'))
            for name, child in value.items():
                if name.startswith('work/') and isinstance(child, str) and re.fullmatch('[a-f0-9]{64}', child):
                    pin(W / name, child)
                elif isinstance(child, (dict, list)):
                    recursive_bindings(child)
        elif isinstance(value, list):
            for child in value:
                recursive_bindings(child)

    manifest_path = V6 / 'spot-prototype-v6-manifest.json'
    manifest = json.loads(pin(manifest_path, '554b5cf51354eaef8931f1a7aac746ff90235aa9627acebc35d827e8a1ab23d7'))
    handoff_path = V6 / 'HOST-HANDOFF.json'
    handoff = json.loads(pin(handoff_path))
    assert handoff['status'] == 'host-qualified-laboratory-only'
    recursive_bindings(handoff)
    reports = {}
    for entry in handoff['reports']:
        p = W / entry['path']
        d = json.loads(pin(p, entry['sha256'], entry['bytes']))
        assert d['status'] == 'passed'
        recursive_bindings(d)
        reports[p.name] = d
        artifacts[p.name] = binding(p)
    host = reports['host-relative-v6.json']
    assert len(manifest['profiles']) == len(host['profiles']) == 12
    assert len(host['caseInputMatrix']) == host['caseCountPerProfile'] == 72
    source_rows = []
    cpu_rows = []
    largest_reference = largest_gpu = 0.
    layout_types = {}
    for shader_profile, measured in zip(manifest['profiles'], host['profiles']):
        candidate = {stage: pin(W / value['path'], value['sha256'], value['bytes']) for stage, value in shader_profile['candidate'].items()}
        parent = {stage: pin(W / value['path'], value['sha256'], value['bytes']) for stage, value in shader_profile['parentV5'].items()}
        assert reverse_approved_v6(candidate['vertex'].decode(), candidate['fragment'].decode()) == (parent['vertex'], parent['fragment'])
        for stage, raw in candidate.items():
            for typ, name in re.findall(r'\buniform\s+(?:(?:lowp|mediump|highp)\s+)?(\w+)\s+(\w+)\s*;', raw.decode()):
                assert name not in layout_types or layout_types[name] == typ
                layout_types[name] = typ
        assert len(measured['cases']) == 72
        assert measured['flags'] == shader_profile['flags'] and measured['quality'] == shader_profile['quality']
        per_profile = []
        for case, recorded in zip(host['caseInputMatrix'], measured['cases']):
            assert recorded['name'] == case['name']
            expected, detail = independent_oracle(case, shader_profile['quality'], shader_profile['flags'])
            difference = float(np.max(np.abs(expected - recorded['expectedV6'])))
            assert difference < 2e-8, (case['name'], difference)
            actual_error = float(np.max(np.abs(np.asarray(recorded['actualPixel']['candidate'])[:3] - expected[:3])))
            assert actual_error <= host['RGBToleranceByte'] == 3.
            largest_reference = max(largest_reference, difference)
            largest_gpu = max(largest_gpu, actual_error)
            assert np.max(np.abs(np.asarray(recorded['reference']['weights']) - detail['weights'])) < 1e-12
            assert np.array_equal(recorded['reference']['objectOriginRelative'], detail['objectOriginRelative'])
            assert np.array_equal(recorded['reference']['cameraOrigin'], detail['camera'])
            for checked_slot, recorded_slot in zip(detail['slots'], recorded['reference']['slots']):
                assert checked_slot['spot'] == recorded_slot['spot']
                assert np.max(np.abs(np.asarray(checked_slot['displacement']) - recorded_slot['delta'])) < 1e-8
                assert abs(checked_slot['response'] - recorded_slot['scalarResponse']) < 1e-9
            per_profile.append({'name': case['name'], 'independentTargetDifferenceByte': difference, 'actualGPUErrorAgainstSecondOracleByte': actual_error})
        source_rows.append({'flags': shader_profile['flags'], 'quality': shader_profile['quality'], 'inverseBothStagesExactV5': True})
        cpu_rows.append({'flags': shader_profile['flags'], 'quality': shader_profile['quality'], 'cases': per_profile})

    relative_header = pin(V6 / 'relative_snapshot.h', 'bb3b8adbda34db2b0d1b079002f89a5b37eaf93c605a5939efabe6e4589daa2b').decode()
    core_header = pin(N / 'light-transport/light_transport.h').decode()
    relative_layout = [(name, int(offset), int(count)) for name, offset, count in re.findall(r'\{"([^"]+)",(\d+),(\d+)\}', relative_header)]
    original_layout = [(name, int(offset), int(count)) for name, offset, count in re.findall(r'\{"([^"]+)",(\d+),(\d+)\}', core_header)]
    assert len(relative_layout) == 14 and len(original_layout) == 12 and relative_layout[:12] == original_layout
    cursor = 0
    for name, offset, count in relative_layout:
        assert offset == cursor and layout_types[name] == 'vec' + str(count)
        cursor += count
    assert cursor == 48
    assert relative_layout[-2:] == [('rrpR_CameraOrigin', 42, 3), ('rrpR_ObjectOriginRelative', 45, 3)]
    for gate in ('camera.frame!=geometry.frame', 'object.frame!=geometry.frame', 'object.entity!=geometry.entity',
                 'object.geometrySerial!=geometry.serial', '!camera.serial', 'inputContext!=consumerContext',
                 'camera.context!=consumerContext', 'object.context!=consumerContext',
                 'object.matrix[12]!=0.f', 'object.matrix[13]!=0.f', 'object.matrix[14]!=0.f', 'object.matrix[15]!=1.f'):
        assert gate in relative_header
    assert 'generation' not in relative_header and 'Ticket' not in relative_header
    assert 'actual renderer draw lease' in ' '.join(handoff['futureActivationGates'])

    build = R / 'build'
    build.mkdir(exist_ok=True)
    obj, dll = build / 'relative_probe.obj', build / 'relative_probe.dll'
    assert not obj.exists() and not dll.exists()
    source = R / 'relative_probe.cpp'
    pin(source)
    commands = [[str(BIN / 'clang++.exe'), '--target=x86_64-pc-windows-msvc', '-std=c++17', '-O2', '-fno-fast-math',
                 '-ffreestanding', '-fno-builtin', '-fno-exceptions', '-fno-rtti', '-fno-stack-protector', '-mno-stack-arg-probe',
                 '-Wall', '-Wextra', '-Werror', '-I' + str(V6), '-c', str(source), '-o', str(obj)],
                [str(BIN / 'ld.lld.exe'), '-flavor', 'link', '/dll', '/noentry', '/nodefaultlib', '/out:' + str(dll), str(obj)]]
    for index, command in enumerate(commands):
        process = subprocess.run(command, capture_output=True, timeout=60, creationflags=getattr(subprocess, 'CREATE_NO_WINDOW', 0))
        p = build / f'compile-{index}.log'
        p.write_bytes(process.stdout + process.stderr)
        assert process.returncode == 0, p.read_text(errors='replace')
    pe_bytes = pin(dll)
    pe_offset = struct.unpack_from('<I', pe_bytes, 0x3c)[0]
    assert pe_bytes[pe_offset:pe_offset + 4] == b'PE\0\0'
    assert struct.unpack_from('<II', pe_bytes, pe_offset + 24 + 112 + 8) == (0, 0)
    library = ctypes.CDLL(str(dll))
    probe = library.ProbeRelative
    fp = ctypes.POINTER(ctypes.c_float)
    probe.argtypes = [fp, fp, ctypes.c_uint64, ctypes.c_uint, fp]
    probe.restype = ctypes.c_uint
    expected42 = f32([1, 2, 3, -.5, .9, .8, .7, 1,
                      1, 2, 3, .25, .5, .75, 4, 5, 6, .5, .25, .125, 7, 8, 9, .1, .2, .3,
                      0, 0, -1, .7, 0, 0, 0, 0, 0, -1, 0, .6, .9, 0, .85, 5]).astype(np.float32)
    anchors = [([0., -0., 0.], [-0., 0., -0.]),
               ([32768., -16384., 0.], [32768.25, -16384.5, 3.]),
               ([-32768., 16384., 0.], [-32767.75, 16383.5, 3.]),
               ([1048576., -1048576., 4096.], [1048575.875, -1048575.5, 4099.])]
    rng = np.random.default_rng(20261210)
    for _ in range(32):
        origin = f32(rng.uniform(-900000, 900000, 3))
        camera = f32(origin + rng.uniform(-12, 12, 3))
        anchors.append((origin.tolist(), camera.tolist()))
    actual_packet_cases = []
    for origin_values, camera_values in anchors:
        matrix = np.eye(4, dtype=np.float32)
        matrix[:3, 3] = origin_values
        camera = np.asarray(camera_values, dtype=np.float32)
        output = np.empty(48, dtype=np.float32)
        status = probe(matrix.ctypes.data_as(fp), camera.ctypes.data_as(fp), 223, 0, output.ctypes.data_as(fp))
        expected = np.r_[expected42, camera, f32(matrix[:3, 3].astype(float) - camera.astype(float)).astype(np.float32)]
        assert status == 7 and output.tobytes() == expected.tobytes()
        other_serial = np.empty(48, dtype=np.float32)
        assert probe(matrix.ctypes.data_as(fp), camera.ctypes.data_as(fp), 9999, 0, other_serial.ctypes.data_as(fp)) == 7
        assert output.tobytes() == other_serial.tobytes()  # Explicit freshness-binding gap.
        actual_packet_cases.append({'objectOriginActualF32': matrix[:3, 3].tolist(), 'cameraActualF32': camera.tolist(),
                                    'objectRelativeActualF32': output[45:].tolist(), 'all48FloatBitsMatchIndependentLayout': True,
                                    'differentNonzeroCameraSerialStillAccepted': True})
    for fault in range(1, 18):
        assert probe(matrix.ctypes.data_as(fp), camera.ctypes.data_as(fp), 223, fault, output.ctypes.data_as(fp)) == 0
        assert output.tobytes() == bytes(48 * 4)
    assert probe(matrix.ctypes.data_as(fp), camera.ctypes.data_as(fp), 0, 0, output.ctypes.data_as(fp)) == 0
    assert output.tobytes() == bytes(48 * 4)
    # Finite affine alone is not a proof of bounded intermediate shader math.
    extreme = matrix.copy()
    extreme[0, 0] = np.finfo(np.float32).max
    assert probe(extreme.ctypes.data_as(fp), camera.ctypes.data_as(fp), 223, 0, output.ctypes.data_as(fp)) == 7
    matrix_contract = {'status': 'passed-scoped-host-pure-value', 'hostCompileCommands': commands,
                       'hostDLL': binding(dll), 'WindowsNoImports': True,
                       'validMixedPointSpotAnchorCases': len(actual_packet_cases), 'rejectedAllZero48Cases': 18,
                       'laneLayoutAndFloat32AnchorBitsMatch': True, 'cases': actual_packet_cases,
                       'freshnessCounterexample': 'Different nonzero camera serials are accepted and not serialized. Program generation is absent. This is intentionally a trusted caller contract, not authenticated freshness.',
                       'finiteMatrixRangeCounterexample': 'Finite FLT_MAX affine linear coefficient is accepted; adapter does not prove bounded shader intermediates. Future activation must qualify usable geometry/matrix ranges and derivative validity.'}
    packet_path = R / 'independent-packet-probe.json'
    assert not packet_path.exists()
    packet_path.write_text(json.dumps(matrix_contract, indent=2) + '\n')
    artifacts['independentPacketProbe'] = binding(packet_path)
    artifacts['handoff'] = binding(handoff_path)
    artifacts['manifest'] = binding(manifest_path)
    pin(Path(__file__))
    findings = [
        {'severity': 'activation-gate', 'title': 'Renderer freshness and program ownership are not implemented',
         'detail': 'The48lane adapter validates supplied frame/context/entity/geometrySerial and nonzero cameraSerial only. Different nonzero serials pass unchanged; no Ticket, program generation/epoch, actual currentGL locations or draw-owned camera proof exists. Handoff explicitly preserves this future gate.'},
        {'severity': 'scope-limit', 'title': 'Finite affine matrices do not guarantee bounded intermediates',
         'detail': 'Canonicalizer accepts finite linear coefficients without a magnitude/conditioning bound. That is sufficient for the tested finite fixtures, not a universal lighting guarantee for every finite matrix/position. Near/overflowing or quantized absolute geometry still needs a qualified future renderer range/fallback policy.'},
        {'severity': 'activation-gate', 'title': '48lane14object packet cannot enter the frozen42lane consumer',
         'detail': 'All14actual V6 logical types match, with first42lanes byte-identical to V4. The extra6lanes have no native fixed IDs or implemented Consumer/Sink/queue/source-policy path. Do not reinterpret, partially upload or activate the old packet as V6.'},
        {'severity': 'scope-limit', 'title': 'Point-role preservation assumes valid V6 anchors',
         'detail': 'Point shader statements and mask0 images are preserved, but canonicalizeRelative also requires camera/object anchors for point-only packets. Missing/invalid V6 anchors return all48zero lanes rather than silently invoking a V4 point path.'}]
    result = {'schema': 'rrp-v6-relative-light-independent-peer-review-v1',
              'status': 'passed-scoped-offline-source-host-evidence-and-pure-value',
              'createdUTC': datetime.now(timezone.utc).isoformat(), 'blockersForStatedOFFLabScope': [],
              'sourceBinding': pins, 'artifactBinding': artifacts,
              'independentShaderInverse': source_rows,
              'independentAnalyticChecks': {'caseCount': sum(len(row['cases']) for row in cpu_rows),
                  'referenceMethod': 'Independent signed-area barycentrics and relative/absolute triangle normals from actual float32 uploaded matrix/vertices/anchors/light values; independently evaluated radius/Lambert/cone/coverage/fog and target RGBA.',
                  'maxDifferenceToSavedAuthorTargetByte': largest_reference,
                  'maxSavedActualGPUErrorAgainstSecondOracleByte': largest_gpu,
                  'unchangedGPUAcceptanceToleranceByte': 3., 'cases': cpu_rows},
              'uniformLayout': relative_layout, 'snapshotObjects': 14, 'snapshotFloatLanes': 48,
              'native42LaneCoreUnchanged': True,
              'findings': findings, 'runtimeEnabled': False, 'actualGame': False,
              'physicalPhone': False, 'actualAndroidDriver': False, 'newGPUExecutionByPeer': False,
              'limits': ['This review invokes no ADB, APK, Game, new GL draw, publication or live renderer integration.',
                         'Saved host driver results are source/hash bound and checked with a second analytic formula. Android qualification is owned separately and is not inferred from host proof.',
                         'Exact inverse restores both V5shader stages after only the approved relative declarations, coordinate path and separate normal guards are removed. Native projection/fog/alpha code and legacy point arithmetic therefore retain exact parent source.',
                         'The new relative normal bypasses a degenerate absolute derivative normal only for spot roles; legacy point roles keep their own absolute-normal gate. Zero/tag/alpha/invalid-mask and mask0 whole-image controls remain saved scoped evidence.',
                         'Relative arithmetic cannot recover float32 coordinates already rounded before upload and leaves native absolute projection unchanged. ANGLE translated text is not a universal backend reassociation guarantee.',
                         'Extra measured host DXBC slots are static branch/instruction estimates, not mobile ISA, phone GPU timing, battery/thermal behavior or FPS. No nativeGame/RQ/newRenderer queue path is activated.']}
    for path, digest in pins.items():
        assert sha((W / path).read_bytes()) == digest
    target = R / 'peer-review.json'
    assert not target.exists()
    target.write_text(json.dumps(result, indent=2) + '\n')
    print(json.dumps({'status': result['status'], 'receipt': binding(target), 'sourcePins': len(pins),
                      'independentOracleChecks': result['independentAnalyticChecks']['caseCount'],
                      'targetDifferenceByte': largest_reference, 'savedGPUErrorByte': largest_gpu,
                      'compiledPacketCases': len(actual_packet_cases), 'allZeroRejectedCases': 18}))


if __name__ == '__main__':
    main()
