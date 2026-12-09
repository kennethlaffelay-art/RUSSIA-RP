"""Independent RO audit of actual V6 Android raw pixels, inputs and frozen source chain."""
from pathlib import Path
from datetime import datetime, timezone
import ast, difflib, hashlib, importlib.util, json, re, sys
import numpy as np
sys.dont_write_bytecode = True
R = Path(__file__).resolve().parent
N = R.parents[1]
W = N.parents[1]
V6 = N / 'lights/translation-research/proposal-v6'
A = V6 / 'android'
OUT = A / 'result-f5fe3c8bafd8'
HOST_PEER = N / 'sky-validation/v6-review'


def sha(b):
    return hashlib.sha256(b).hexdigest()


def f32(value):
    return np.asarray(value, np.float32)


def initializer(value):
    text = value.strip().removesuffix(',').replace('{', '[').replace('}', ']')
    text = re.sub(r'(?<=[\d.])f\b', '', text)
    text = re.sub(r'\btrue\b', 'True', text)
    text = re.sub(r'\bfalse\b', 'False', text)
    return ast.literal_eval(text)


def main():
    pins, stat_pins = {}, {}

    def pin(path, expected=None, size=None):
        path = path.resolve()
        assert path.is_relative_to(W)
        key = path.relative_to(W).as_posix()
        st = path.stat()
        state = (st.st_size, st.st_mtime_ns, st.st_ctime_ns)
        if key in pins:
            assert stat_pins[key] == state
            h = pins[key]
        else:
            hobj = hashlib.sha256()
            with path.open('rb') as f:
                for chunk in iter(lambda: f.read(1024 ** 2), b''):
                    hobj.update(chunk)
            h = hobj.hexdigest()
            assert (path.stat().st_size, path.stat().st_mtime_ns, path.stat().st_ctime_ns) == state
            pins[key], stat_pins[key] = h, state
        assert expected is None or h == expected, (key, h, expected)
        assert size is None or st.st_size == size
        return h

    def read(path, expected=None):
        pin(path, expected)
        assert path.stat().st_size < 5 * 1024 ** 2
        return path.read_bytes()

    def load(path, expected=None):
        return json.loads(read(path, expected))

    def binding(path, expected=None):
        return {'path': path.relative_to(W).as_posix(), 'sha256': pin(path, expected), 'bytes': path.stat().st_size}

    def check_bindings(value):
        if isinstance(value, dict):
            if isinstance(value.get('path'), str) and isinstance(value.get('sha256'), str):
                pin(W / value['path'], value['sha256'], value.get('bytes'))
            for name, child in value.items():
                if name.startswith(('work/', 'outputs/')) and isinstance(child, str) and re.fullmatch('[a-f0-9]{64}', child):
                    pin(W / name, child)
                elif isinstance(child, (dict, list)):
                    check_bindings(child)
        elif isinstance(value, list):
            for child in value:
                check_bindings(child)

    qualification = load(A / 'qualification.json', '0134d077a7adbe9b740e06d5542166b97e69f54ccbca21501dced7ae4a2566f8')
    manifest = load(V6 / 'spot-prototype-v6-manifest.json', '554b5cf51354eaef8931f1a7aac746ff90235aa9627acebc35d827e8a1ab23d7')
    build = load(A / 'build-report.json', '4f7440b24ec3e339c32736c84bfd7243010b4e7f05f78a7b18adafb0320ee9e4')
    execution = load(OUT / 'execution-receipt.json', 'f4e939635afff580aecb0d315fd62e5dcfcb692f3ea1bdeaec1dfca49ce80498')
    peer = load(HOST_PEER / 'peer-review.json', '69f2d3dcfcbbe8bf1833707599d744523642daa4e77f5dffcad02e70d640ecef')
    assert qualification['status'] == build.get('status', 'passed') == execution['status'] == 'passed'
    assert peer['status'] == 'passed-scoped-offline-source-host-evidence-and-pure-value'
    assert qualification['independentAuditRequired'] and execution['exitCode'] == 0
    check_bindings(qualification)
    check_bindings(peer)
    binary = read(W / build['artifact']['path'], '13e9d15995a3467b8d7514ef8a4877b95e0d745c6c2849c29f6dcf41f131f38f')
    assert len(binary) == 1442056 and binary[:4] == b'\x7fELF'
    assert build['artifact']['sha256'] == execution['fixtureSHA256'] == sha(binary)
    assert execution['buildReceiptSHA256'] == pin(A / 'build-report.json')
    assert execution['sourceSHA256'] == pin(A / 'run_fixture.py')
    pin(N / 'android-lab/lab_common.py', execution['helperSHA256'])
    stdout = read(OUT / 'stdout.txt', execution['rawStdoutSHA256'])
    stderr = read(OUT / 'stderr.txt', execution['rawStderrSHA256'])
    actual = load(OUT / 'report.json', execution['reportSHA256'])
    assert stderr == b'' and [json.loads(line) for line in stdout.splitlines() if line.startswith(b'{')] == [actual]
    assert actual['passed'] and actual['failures'] == []
    assert actual['checks'] == execution['checks'] == qualification['checks'] == 67780
    assert actual['draws'] == build['expectedDraws'] == qualification['draws'] == 3816
    assert actual['profiles'] == 12 and actual['casesPerProfile'] == 78
    assert actual['channelComparisons'] == 14976
    assert actual['actualAndroidContractChecks'] == 2760 and actual['actualAndroidContractFailures'] == actual['actualAndroidContractFirstFailure'] == 0
    assert actual['packetObjects'] == 14 and actual['packetLanes'] == 48 and actual['packetUploads'] == 1008
    assert actual['RGBToleranceByte'] == build['thresholds']['RGBByte'] == 3.
    assert actual['alphaToleranceByte'] == build['thresholds']['alphaByte'] == 1.1
    assert actual['actualGLVersion'] == execution['actualGLVersion'] == 'OpenGL ES 2.0 (OpenGL ES 3.0 SwiftShader 4.0.0.1)'
    assert actual['renderer'] == execution['renderer'] == 'Android Emulator OpenGL ES Translator (Google SwiftShader)'
    assert actual['fragmentHighpBits'] == 23 and actual['samples'] == 0
    assert actual['fragmentUniformVectorCapability'] >= 16 and actual['varyingVectorCapability'] >= 6
    assert execution['serial'] == 'emulator-5610' and execution['adbPort'] == 5062
    assert execution['AVDName'] == 'RussiaEngineEvening20261208'
    assert re.fullmatch('/data/local/tmp/rrp-night-relative-v6-q01a2324a-[0-9a-f]{32}', execution['remoteOwnedDirectory'])
    assert all(execution[k] is True for k in ('remoteSHA256VerifiedBeforeAfter', 'AVDConfigurationUnchanged',
               'canonical246InputsUnchanged', 'privateThirdPartyPackageSetUnchanged', 'mainPackageAbsentBeforeAfter',
               'mainPIDEmptyBeforeAfter', 'ownedContextClosed'))
    assert all(execution[k] is False for k in ('AndroidPackageInstalled', 'ActivityStarted', 'MainClientAPKOrDataRead',
               'User5580Touched', 'actualGame', 'nativeProducer', 'physicalGPU'))
    canonical = load(OUT / 'canonical246-inputs-before-after.json', execution['canonical246InputsReceiptSHA256'])
    assert canonical['unchanged'] and len(canonical['sourceBinding']) == execution['canonical246InputPins'] == 1278
    check_bindings(canonical)
    assert read(OUT / 'packages-before.txt') == read(OUT / 'packages-after.txt')
    assert len(read(OUT / 'packages-before.txt').splitlines()) == 3

    header = read(A / 'v6_sources.h').decode()
    embedded = re.findall(r'R"RRPV6\((.*?)\)RRPV6"', header, re.S)
    assert len(embedded) == 12 * 8
    counter = 0
    for profile in manifest['profiles']:
        for kind in ('native', 'parentV4', 'parentV5', 'candidate'):
            for stage in ('vertex', 'fragment'):
                entry = profile[kind][stage]
                raw = read(W / entry['path'], entry['sha256'])
                assert embedded[counter].encode() == raw and raw in binary
                counter += 1
    probe = re.search(r'R"RRPPROBE\((.*?)\)RRPPROBE"', header, re.S)[1].encode()
    assert probe == read(V6 / 'normal-guard-diagnostic.fragment.glsl') and probe in binary
    cases = load(A / 'case-input-matrix.json')
    host = load(V6 / 'host-relative-v6.json', 'bfb99535b108c1f3431027f9d265810e43f09f26a383de01818c16b5faec1f78')
    historical = load(N / 'lights/validation/host-narrow-v5.json', 'a72e813c802eda9850137f1e7d5c40cf901224d371850a6ad4bf0010df1d9389')
    assert cases[:72] == host['caseInputMatrix'] and len(cases) == 78
    case_block = header.split('static const Case cases[]={', 1)[1].split('};static const float expected', 1)[0].strip()
    header_cases = [initializer(line) for line in case_block.splitlines()]
    assert len(header_cases) == 78
    for c, hc in zip(cases, header_cases):
        assert len(hc) == 22 and hc[0] == c['name'] and hc[1] == c['group']
        translated = f32(c.get('translation', [0, 0, 0]))
        expected_values = [c['tag'], c['spotMask'], translated, f32(np.asarray(c['points']) + translated), c['axes'],
                           c['inner'], c['outer'], c['radii'], c.get('rgb', [[1.1, .7, .4], [.25, .7, .9], [.8, .3, .15]]),
                           c.get('alphaModulate', .7)]
        for literal, expected in zip(hc[2:12], expected_values):
            assert f32(literal).tobytes() == f32(expected).tobytes(), c['name']
        assert hc[12] == c.get('textureAlpha', 171)
        assert hc[13] == c.get('nativeExact', False) and hc[14] == (c['spotMask'] == 0)
        origin_narrow = bool(c.get('narrow') and not translated.any() and not c.get('nativeExact') and c['name'] != 'AlphaModulate-zero')
        assert hc[15:19] == [origin_narrow, bool(translated.any()), c['group'] == 'original52', c['group'] == 'normal-guard']
        for literal, expected in zip(hc[19:], [c.get('positions', [[-.8, -.7, 0], [.8, -.7, 0], [0, .8, 0]]), c.get('linear', np.eye(3)), c.get('projectionScale', [1, 1, 1])]):
            assert f32(literal).tobytes() == f32(expected).tobytes()
    target_block = header.split('static const float expected[][78][3][4]={', 1)[1].split('};static const char*normalProbe', 1)[0]
    targets = f32([float(number) for number in re.findall(r'([-+]?(?:\d+(?:\.\d*)?|\.\d+)(?:[eE][-+]?\d+)?)f', target_block)]).reshape(12, 78, 3, 4)
    reference_source = HOST_PEER / 'review_v6.py'
    spec = importlib.util.spec_from_file_location('rrp_v6_peer_independent_math', reference_source)
    own_math = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(own_math)
    rows = []
    original_v4 = extra_v4 = v5_original_failures = v6_failures = rescues = off = point = 0
    max_new = max_native = max_old_v6 = max_old_v5 = max_literal = 0.
    legacy_literal_max_ulp = legacy_literal_different_channels = 0
    legacy_literal_max_byte = 0.
    assert len(actual['records']) == 936
    assert [(r['profile'], r['case']) for r in actual['records']] == [(p, c) for p in range(12) for c in range(78)]
    for r in actual['records']:
        pi, ci = r['profile'], r['case']
        p, c, hc = manifest['profiles'][pi], cases[ci], header_cases[ci]
        assert r['name'] == c['name'] and r['group'] == c['group']
        target, detail = own_math.independent_oracle(c, p['quality'], p['flags'])
        native, _ = own_math.independent_oracle({**c, 'tag': 0}, p['quality'], p['flags'])
        literal_error = max(float(np.max(np.abs(target - targets[pi, ci, 2]))),
                            float(np.max(np.abs(native - targets[pi, ci, 0]))))
        assert literal_error < 1e-4
        max_literal = max(max_literal, literal_error)
        pixels = np.asarray(r['pixels'], dtype=int)
        assert pixels.shape == (4, 4) and ((0 <= pixels) & (pixels <= 255)).all()
        en = float(np.max(np.abs(pixels[0, :3] - native[:3])))
        ev = float(np.max(np.abs(pixels[3, :3] - target[:3])))
        alpha = float(np.max(np.abs(pixels[:, 3] - native[3])))
        assert en <= 3 and ev <= 3 and alpha <= 1.1
        assert abs(en - r['native']) < 1e-4 and abs(ev - r['V6']) < 1e-4
        assert np.all(pixels[:, 3] == pixels[0, 3])
        max_new, max_native = max(max_new, ev), max(max_native, en)
        original = hc[17]
        if original:
            old_row = historical['profiles'][pi]
            assert old_row['flags'] == p['flags'] and old_row['quality'] == p['quality']
            old_case = old_row['cases'][ci]
            assert old_case['name'] == c['name']
            old_target = np.asarray(old_case['expectedCandidate'])
            old_f32 = f32(old_target)
            compiled_f32 = targets[pi, ci, 1]
            ulp = np.abs(old_f32.view(np.uint32).astype(np.int64) - compiled_f32.view(np.uint32).astype(np.int64))
            # The author prints double targets with9significant decimal digits
            # before C++binary32 conversion. A double-rounding midpoint can move
            # one binary32 ULP; this is oracle representation, not a GPU tolerance.
            assert int(ulp.max()) <= 1
            legacy_literal_max_ulp = max(legacy_literal_max_ulp, int(ulp.max()))
            legacy_literal_different_channels += int(np.count_nonzero(ulp))
            legacy_literal_max_byte = max(legacy_literal_max_byte, float(np.max(np.abs(old_target - compiled_f32))))
            old_v4 = float(np.max(np.abs(pixels[1, :3] - old_target[:3])))
            old_v5 = float(np.max(np.abs(pixels[2, :3] - old_target[:3])))
            old_v6 = float(np.max(np.abs(pixels[3, :3] - old_target[:3])))
            max_old_v5, max_old_v6 = max(max_old_v5, old_v5), max(max_old_v6, old_v6)
            v5_original_failures += old_v5 > 3
            assert old_v5 <= 3 and old_v6 <= 3
            if hc[15] and old_v4 > 3:
                original_v4 += 1
        elif hc[15] and np.max(np.abs(pixels[1, :3] - targets[pi, ci, 1, :3])) > 3:
            extra_v4 += 1
        expected_off = hc[13] or (c['name'] == 'AlphaModulate-zero' and p['flags'] == '0x42e')
        assert r['nativeExact'] == expected_off and r['pointExact'] == hc[14]
        if expected_off:
            off += 1
            assert np.array_equal(pixels[0], pixels[3])
        if hc[14]:
            point += 1
            assert np.array_equal(pixels[1], pixels[3]) and np.array_equal(pixels[2], pixels[3])
        if hc[18]:
            assert r['relativeNormalValid']
            if r['oldNormalInvalid']:
                rescues += 1
                assert np.array_equal(pixels[0], pixels[2])
                assert np.max(np.abs(pixels[3, :3] - pixels[0, :3])) > 3
        rows.append({'profile': pi, 'case': ci, 'independentV6RGBErrorByte': ev,
                     'independentNativeRGBErrorByte': en, 'alphaErrorByte': alpha})
    assert (original_v4, extra_v4, v5_original_failures, off, point, rescues) == (120, 18, 0, 184, 48, 60)
    assert actual['V4OriginNarrowFailures'] == original_v4 + extra_v4 == 138
    assert actual['wholeImageAlphaExactChecks'] == 936 and actual['nativeRGBAExactChecks'] == off
    assert actual['V4V5MaskZeroRGBAExactChecks'] == point and actual['normalGuardRescueWitnesses'] == rescues
    assert actual['V5OriginalFailures'] == actual['V6OriginalFailures'] == actual['V6TranslatedFailures'] == 0
    assert abs(max_new - qualification['recomputedMaxV6RGBErrorByte']) < 1e-8
    assert abs(max_old_v6 - qualification['recomputedMaxV6AgainstOriginalUnchangedOracleRGBErrorByte']) < 1e-8
    body = read(A / 'fixture_body.inc').decode()
    cpp = read(A / 'v6_fixture.cpp').decode()
    for token in ('RunRelativeSnapshotTests()', 'contractChecks==2760', 'version>=3', 'for(const auto&layout:RelativeUniformLayouts)',
                  'if(version==3)check(l>=0', 'glUniform3fv(l,1,packet.values.values+layout.offset)',
                  'glUniform4fv(l,1,packet.values.values+layout.offset)', 'allversionsentirealphaimageexact',
                  'images[0]==images[3]', 'images[1]==images[3]&&images[2]==images[3]',
                  'error[0]<=3&&error[3]<=3&&alpha<=1.1&&legacy6<=3'):
        assert token in body
    assert str(V6 / 'relative_snapshot_tests.cpp') in build['command']
    assert '--target=x86_64-linux-android26' in build['command'] and '-fno-fast-math' in build['command']
    parent_cpp = W / 'work/engine-graphics-20261209/research/world-dynamic-fragment/independent-v3/android/point_fixture.cpp'
    prefix = read(parent_cpp).decode().split('struct Case{')[0].replace('#include "point_sources.h"', '#include "v6_sources.h"\n#include "../relative_snapshot.h"').replace('static ', '[[maybe_unused]] static ')
    # prepare_fixture uses read_text for the body, which normalizes WindowsCRLF.
    assert cpp == prefix + body.replace('\r\n', '\n'), '\n'.join(difflib.unified_diff((prefix + body).splitlines(), cpp.splitlines()))
    pin(Path(__file__))
    for path, state in stat_pins.items():
        st = (W / path).stat()
        assert (st.st_size, st.st_mtime_ns, st.st_ctime_ns) == state
    result = {'schema': 'rrp-v6-Android-independent-peer-review-v1',
              'status': 'passed-scoped-Android-software-GLES2-standalone',
              'createdUTC': datetime.now(timezone.utc).isoformat(), 'blockersForStatedOFFLabScope': [],
              'sourceBinding': pins,
              'artifactBinding': {'authorQualification': binding(A / 'qualification.json'),
                   'actualExecution': binding(OUT / 'execution-receipt.json'), 'actualRawReport': binding(OUT / 'report.json'),
                   'fixtureBuild': binding(A / 'build-report.json'), 'independentHostMathAndValueReview': binding(HOST_PEER / 'peer-review.json'),
                   'rawCanonical246Preservation': binding(OUT / 'canonical246-inputs-before-after.json')},
              'independentChecks': {'rawRecordsRecomputed': len(rows), 'targetRGBAChannels': 14976,
                   'exactEmbeddedGLSLStagesCheckedInHeaderAndELF': counter, 'actualF32CaseHeadersBitExactToCaseJSON': 78,
                   'original624LegacyTargetsComparedWithFullPrecisionFrozenHistoricalV5Oracle': True,
                   'compiledLegacyTargetTableMaxDifferenceULP': legacy_literal_max_ulp,
                   'compiledLegacyTargetTableChangedFloat32Channels': legacy_literal_different_channels,
                   'compiledLegacyTargetTableMaxDifferenceFromHistoricalDoubleByte': legacy_literal_max_byte,
                   'maxHeaderTargetRoundoffByte': max_literal, 'maxV6ActualGPUErrorAgainstSecondOracleByte': max_new,
                   'maxNativeActualGPUErrorAgainstSecondOracleByte': max_native,
                   'maxV6ActualGPUErrorAgainstHistoricalOriginalOracleByte': max_old_v6,
                   'maxV5ActualGPUErrorAgainstHistoricalOriginalOracleByte': max_old_v5,
                   'originalV4NarrowFailuresPreserved': original_v4, 'extraOriginBinaryV4FailuresPreserved': extra_v4,
                   'rawAggregateV4CounterPreserved': original_v4 + extra_v4,
                   'originalV5Failures': 0, 'V6Failures': 0,
                   'rawPixelAlphaExactChecks': 936, 'sourceBoundWholeImageAlphaExactChecks': 936,
                   'sourceBoundWholeImageOffRGBAExactChecks': off, 'sourceBoundWholeImageMask0RGBAExactChecks': point,
                   'relativeNormalRescueWitnesses': rescues,
                   'actualAndroidPureValueContractChecks': 2760, 'actualPacketUploads': 1008,
                   'logicalObjectsPerPacket': 14, 'floatLanesPerPacket': 48,
                   'canonical246FilesIndependentlyRehashed': 1278, 'RGBToleranceByteUnchanged': 3., 'alphaToleranceByteUnchanged': 1.1,
                   'noNewADBOrGPUExecutionByPeer': True},
              'actualGLVersion': actual['actualGLVersion'], 'renderer': actual['renderer'],
              'actualES2Driver': True, 'actualAndroidDriver': True, 'actualAndroidES3Qualified': False,
              'actualGame': False, 'physicalPhone': False, 'nativeQueueIntegration': False,
              'mainClientInstallationVerified': False, 'runtimeEnabled': False,
              'recomputedPixels': rows,
              'limits': ['The actual Android execution is a source-bound API30x86_64 software SwiftShader GLES2 standalone process. No physical ARM GPU, Game frame, production APK installation or real renderer-owned source/queue is qualified.',
                         'The peer performed read-only source/raw-output/hash review and an independent previously frozen signed-area float32 CPU formula. No ADB or new GPU command was executed.',
                         'Whole-image comparisons are the actual bound C++ fixture assertions; the images were not persisted for a second offline whole-image diff. All936stored target RGBA pixels and their errors were independently recomputed.',
                         'The old V4 counter138 includes120original narrow failures and18extra origin binary failures. HostV5translated failure remains separate preserved evidence; a passing Android driver does not erase it.',
                         'The fixture prints double CPU targets with9significant digits before C++float conversion. Some midpoint literals differ by1float32ULP from direct rounding of historical doubles. The measured representation error is recorded separately; all original pixel errors/counters were recomputed against the full historical targets and the unchanged3byte GPU threshold.',
                         'All96embedded shader stages and the diagnostic probe match frozen source bytes in both header and ELF. The same canonicalizer/tests were compiled and its2760checks executed; future real snapshot freshness and program generation remain absent.',
                         '48lanes14logical objects are uploaded only by the synthetic fixture via queried locations. The frozen production42lane core, native fixed IDs, Game/RQ hooks and live consumer are not extended or activated.',
                         'Finite affine controls do not establish numeric safety for arbitrary finite FLT_MAX products. Range/derivative fallback, actual renderer camera/object/light ownership, physical-driver budgets and performance remain future activation gates.',
                         'No mobile ISA/timing, thermal/battery behavior or FPS guarantee follows from host DXBC slots or software-driver correctness.']}
    target_path = R / 'peer-review.json'
    assert not target_path.exists()
    target_path.write_text(json.dumps(result, indent=2) + '\n')
    print(json.dumps({'status': result['status'], 'receipt': binding(target_path),
                      'rawRecords': len(rows), 'V4OriginalNarrow': original_v4, 'V4ExtraOrigin': extra_v4,
                      'maxV6AgainstSecondOracleByte': max_new, 'canonicalPinsVerified': 1278}))


if __name__ == '__main__':
    main()
