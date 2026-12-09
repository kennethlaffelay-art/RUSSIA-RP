"""Independent read-only review of frozen246 QA and its five exact canonical leaves."""
from pathlib import Path
from datetime import datetime, timezone
import ast, hashlib, importlib.util, json, os, re, sys, zipfile
sys.dont_write_bytecode = True
R = Path(__file__).resolve().parent
G = R.parents[2]
W = G.parents[1]
OLD = W / 'work/engine-perf-20261209'
PINS = {
    'apk246-static-independent-qualification.json': '185d282ad7fd2ab381b21fa7fba6d951ac2579b14992e6484e9fd428e3d1106c',
    'graphics246-integration-independent-qualification.json': 'b11c0586a88fc0af8b10043f6d61ae9aaeeccd88d18181ec9de4d57790d06743',
    'scene246-abi-independent-qualification.json': '9813958b7ceac1efe6f6cbd6064d377ee7c5a7b53ccb9094bc2bba1b7aebd267',
    'skin-normal-independent-qualification.json': '57a70f09941000c41595cb1a996a4ef01be2309a85cccd5d2d94fd3d8e539c90',
    'skin-normal-android-independent-qualification.json': '79b58fc06faf438f9ef642ddea22736c279de98e8d29718e01d453e06dc8d7e3'}
BASE = 'f08bf434f1c454166a2da72baa3d41f581ca3bb86c5555541f943ed2d88a2b31'
CERT = '464b211cf1e45291464d5cc8454a0e322e615b62744c47bf2a6cf533aa362939'


def sha(b):
    return hashlib.sha256(b).hexdigest()


def normal_path(path):
    p = Path(path)
    if not p.is_absolute():
        p = W / p
    assert not p.is_symlink()
    p = p.resolve()
    # Independent canonical spelling strips only the native Windows long prefix.
    text = str(p)
    if os.name == 'nt' and text.startswith('\\\\?\\'):
        p = Path(text[4:])
    assert p.is_relative_to(W) and p.is_file(), str(p)
    return p


def records(value):
    """Yield both explicit artifact tuples and flat workspace source-map records."""
    if isinstance(value, dict):
        if isinstance(value.get('path'), str) and isinstance(value.get('sha256'), str):
            yield value['path'], value['sha256'], value.get('bytes')
        for key, child in value.items():
            if isinstance(key, str) and isinstance(child, str) and re.fullmatch('[0-9a-f]{64}', child) and key.replace('\\', '/').startswith(('work/', 'outputs/')):
                yield key, child, None
            elif isinstance(child, (dict, list)):
                yield from records(child)
    elif isinstance(value, list):
        for child in value:
            yield from records(child)


def main():
    checked = {}
    stamps = {}
    direct = {}

    def digest(path, expected=None, size=None):
        p = normal_path(path)
        stat = p.stat()
        state = (stat.st_size, stat.st_mtime_ns, stat.st_ctime_ns)
        key = p.relative_to(W).as_posix()
        if key in checked:
            assert stamps[key] == state, ('raced cached input', key)
            actual = checked[key]['sha256']
        else:
            h = hashlib.sha256()
            with p.open('rb') as f:
                for chunk in iter(lambda: f.read(1024 * 1024), b''):
                    h.update(chunk)
            again = p.stat()
            assert (again.st_size, again.st_mtime_ns, again.st_ctime_ns) == state
            actual = h.hexdigest()
            checked[key] = {'sha256': actual, 'bytes': stat.st_size}
            stamps[key] = state
        assert expected is None or actual == expected, (key, actual, expected)
        assert size is None or stat.st_size == size, (key, stat.st_size, size)
        return actual

    def read(path, expected=None):
        digest(path, expected)
        return normal_path(path).read_bytes()

    def load(path, expected=None):
        return json.loads(read(path, expected))

    def bind(path, expected=None):
        p = normal_path(path)
        return {'path': p.relative_to(W).as_posix(), 'sha256': digest(p, expected), 'bytes': p.stat().st_size}

    qa_path = G / 'qa.json'
    qa = load(qa_path, '6fec5c85b7b9005e66a3151fa15a0e57aa0a4bd1c1bcfc807ccb4ba5c5d2acbd')
    digest(qa_path, size=485618)
    child_path = G / 'assemble_qa.py'
    parent_path = OLD / 'assemble_qa.py'
    child = read(child_path, '8d0460e9477f8c5134a8c3849ab0799cbf67fbddd803bdb2c2d43126d384c8bc').decode()
    parent = read(parent_path, 'cc8335d895452610dc73854e8c6ae9914cc336fb5630280e35a2c756094b84bc').decode()
    derivation = load(G / 'provenance/qa-assembler-derivation.json')
    assert set(derivation['exactRequiredSeals']) == set(PINS)
    rebuilt = parent
    semantic_changes = []
    for change in derivation['changes']:
        if 'old' in change:
            assert rebuilt.count(change['old']) == change['count']
            rebuilt = rebuilt.replace(change['old'], change['new'])
            semantic_changes.append(change['old'])
        else:
            begin = rebuilt.index("  'qualificationScope':")
            end = rebuilt.index('\n for p,(state,_)in CACHE.items()', begin)
            child_begin = child.index("  'qualificationScope':")
            child_end = child.index('\n for p,(state,_)in CACHE.items()', child_begin)
            assert sha(rebuilt[begin:end].encode()) == change['replacedScopeBlockSHA256']
            assert sha(child[child_begin:child_end].encode()) == change['newScopeBlockSHA256']
            rebuilt = rebuilt[:begin] + child[child_begin:child_end] + rebuilt[end:]
    assert rebuilt == child and len(derivation['changes']) == 20
    assert derivation['parentSHA256'] == sha(parent.encode()) and derivation['candidateSHA256'] == sha(child.encode())
    old_ast, new_ast = ast.parse(parent), ast.parse(child)
    old_functions = {n.name: n for n in old_ast.body if isinstance(n, ast.FunctionDef)}
    new_functions = {n.name: n for n in new_ast.body if isinstance(n, ast.FunctionDef)}
    unchanged_functions = ['stamp', 'sha_file', 'binding', 'verify_binding']
    for name in unchanged_functions:
        assert ast.dump(old_functions[name], include_attributes=False) == ast.dump(new_functions[name], include_attributes=False), name
    assert set(new_functions) == set(old_functions) | {'fs'}
    # No execution of main or preparation scripts. Import exercises only path setup.
    spec = importlib.util.spec_from_file_location('rrp246_peer_readonly_assembler', child_path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    ordinary = G / 'assemble_qa.py'
    extended = Path('\\\\?\\' + str(ordinary)) if os.name == 'nt' else ordinary
    assert module.location(ordinary) == module.location(extended)
    assert module.location(ordinary).relative_to(module.W).as_posix() == 'work/engine-skin-20261210/assemble_qa.py'
    assert module.fs(module.fs(ordinary)) == module.fs(ordinary)
    assert module.sha_file(ordinary) == module.sha_file(extended) == sha(child.encode())
    rejected = []
    for name, value in [('outside', Path('C:/Windows/System32/cmd.exe')),
                        ('missing', G / 'no-such-peer-input-8a4c99.json')]:
        try:
            module.location(value)
        except AssertionError:
            rejected.append(name)
        else:
            raise AssertionError(('accepted invalid path', name))
    assert rejected == ['outside', 'missing']
    probe = R / 'owned-cache-guard-probe.tmp'
    assert not probe.exists()
    probe.write_bytes(b'first')
    try:
        module.sha_file(probe)
        probe.write_bytes(b'second-longer')
        try:
            module.sha_file(probe)
        except AssertionError as error:
            assert 'Previously verified input changed' in str(error)
        else:
            raise AssertionError('cached-file replacement not rejected')
    finally:
        probe.unlink()
    module.CACHE.clear()

    reviewed = load(G / 'reviewed-qa-inputs-v2.json', 'd2da01f0a87ad0d5b00a7cfda458583af9f0614ca2ed406d7a31e7960f6b6d4c')
    assert reviewed['reviewComplete'] and reviewed['seals'] == PINS
    v1 = load(G / 'reviewed-qa-inputs.json', '95d2ee3a60dee69300fa6acc04a9a976e3683551c21f89032f9b99ec2c692463')
    normalized_review = dict(reviewed)
    normalization = normalized_review.pop('hostSealSchemaNormalization')
    normalized_review['seals'] = dict(normalized_review['seals'])
    normalized_review['seals']['skin-normal-independent-qualification.json'] = '1933ec11f6ca342964dacfb4d0a2a30d7c694964b171e3286ffa16934afe7dc9'
    assert normalized_review == v1 and normalization['scopeExpanded'] is False
    for item in (normalization['normalizer'], reviewed['staticSelfLogRepair']):
        for path, h, size in records(item):
            digest(path, h, size)
    leaves = {}
    binding_count = 0
    aggregated_paths = set()
    for name, expected in sorted(PINS.items()):
        p = G / 'validation/qualification' / name
        s = load(p, expected)
        leaves[name] = s
        assert s['status'] in {'passed', 'passed-scoped-Android-noContext-and-publicES2-LAB'}
        assert all(s.get(k) for k in ('scope', 'limits', 'sourceBinding', 'artifactBinding'))
        assert s.get('actualGame', False) is False and s.get('appInstallationVerified', False) is False
        for path, h, size in records([s['sourceBinding'], s['artifactBinding']]):
            digest(path, h, size)
            aggregated_paths.add(normal_path(path).relative_to(W).as_posix())
            binding_count += 1
    assert binding_count == qa['verifiedSourceAndArtifactBindings'] == 2876
    expected_validations = []
    for name, s in sorted(leaves.items()):
        row = {'name': name, 'passed': True, 'reportSHA256': PINS[name]}
        row.update({k: s[k] for k in ('scope', 'limits', 'sourceBinding', 'artifactBinding')})
        row.update({k: s[k] for k in ('actualGame', 'actualES2Driver', 'actualAndroidDriver',
                                    'androidNativeLoadVerified', 'appInstallationVerified', 'physicalPhone') if k in s})
        expected_validations.append(row)
    assert qa['validations'] == expected_validations

    raw_host = read(G / 'validation/qualification-data/skin-normal-host-source-report.1933.json',
                    '1933ec11f6ca342964dacfb4d0a2a30d7c694964b171e3286ffa16934afe7dc9')
    assert raw_host == read(W / 'work/engine-night-20261210/sky-validation/skin-review/skin-normal-independent-qualification.json')
    host = json.loads(raw_host)
    wrapper = leaves['skin-normal-independent-qualification.json']
    assert wrapper['schemaNormalizationOnly'] and wrapper['upstreamStatus'] == host['status']
    assert wrapper['unchangedUpstreamSHA256'] == sha(raw_host)
    for key in ('mathContract', 'independentGPU', 'independentSourceClosure'):
        assert wrapper[key] == host[key]
    assert wrapper['limits'][:-1] == host['limits']
    assert wrapper['artifactBinding']['independentEvidence'] == host['evidence']
    assert wrapper['artifactBinding']['qualifiedCandidate'] == host['candidate']
    assert all(wrapper['sourceBinding'][p] == h for p, h in host['sourceBinding'].items())
    repair = load(reviewed['staticSelfLogRepair']['path'], reviewed['staticSelfLogRepair']['sha256'])
    assert repair['status'] == 'repaired-by-full-static-rerun-with-explicit-tool-log-registry'
    assert not repair['emptyLogFabricatedOrRestored'] and not repair['APKsChanged'] and not repair['newCanonicalPending']
    assert repair['newCanonicalSHA256'] == PINS['apk246-static-independent-qualification.json']
    history = G / repair['oldCanonicalPreservedAt']
    old_static = load(history, repair['oldCanonicalSHA256'])
    observed = read(G / 'validation/apk246-static-history/verification-post-seal-summary.txt', repair['observedPostSealStdoutSHA256'])
    assert len(observed) == repair['observedPostSealStdoutBytes'] == 503
    empty_logs = [b for b in old_static['artifactBinding'].values() if isinstance(b, dict) and b.get('bytes') == 0]
    assert len(empty_logs) == 2 and all(b['sha256'] == sha(b'') for b in empty_logs)
    self_stdout = old_static['artifactBinding']['officialToolLog-verification.stdout.txt']
    self_stderr = old_static['artifactBinding']['officialToolLog-verification.stderr.txt']
    assert read(W / self_stdout['path']) == observed
    assert read(W / self_stderr['path']) == b''
    verifier_old = read(G / 'validation/qualification/verify_apk246_static.py', repair['parentVerifierSHA256']).decode()
    verifier_v2 = read(G / 'validation/qualification/verify_apk246_static_v2.py', repair['newVerifierSHA256']).decode()
    rebuilt_verifier = verifier_old
    for change in repair['changes']:
        assert rebuilt_verifier.count(change['old']) == 1
        rebuilt_verifier = rebuilt_verifier.replace(change['old'], change['new'])
    assert rebuilt_verifier == verifier_v2 and len(repair['changes']) == 4
    static = leaves['apk246-static-independent-qualification.json']
    log_bindings = {k: b for k, b in static['artifactBinding'].items() if k.startswith('officialToolLog-')}
    assert len(log_bindings) == 18
    assert all('/apk246-static-v2/' in b['path'] for b in log_bindings.values())
    assert all(b['path'] not in {self_stdout['path'], self_stderr['path']} for b in log_bindings.values())
    assert not any('verification-post' in b['path'] for b in log_bindings.values())

    scene = load(G / 'build/scene-build-report.json', reviewed['nativeBuildReportSHA256'])
    assert len(scene['sourceSHA256']) == 56
    for path, h in scene['sourceSHA256'].items():
        digest(G / path, h)
    cloud = load(G / 'cloud-native/native246-windows-success.json',
                 'a6a1586fe873fcaa06f1e7803fa14f6e99fc83683c3259ccb4f194c98088c879')
    assert cloud['status'] == 'passed' and cloud['sourceInputCount'] == 56
    assert cloud['sourceSHA256'] == scene['sourceSHA256']
    native_bindings = {}
    for abi, row in scene['artifacts'].items():
        native_bindings[abi] = bind(G / row['file'], row['sha256'])
        assert native_bindings[abi]['bytes'] == row['bytes']
        assert cloud['ABIs'][abi]['byteIdentical'] and cloud['ABIs'][abi]['actualSHA256'] == row['sha256']
    baseline = W / 'outputs/RUSSIA-RP-2.4.5.apk'
    digest(baseline, BASE)
    profiles = {}
    for profile, pin in reviewed['profiles'].items():
        bp = G / f'build/game/246-{profile}-build-report.json'
        b = load(bp, pin['buildReportSHA256'])
        apk = normal_path(b['candidate'])
        digest(apk, pin['sha256'], pin['bytes'])
        assert b['apkSHA256'] == pin['sha256'] and b['apkBytes'] == pin['bytes']
        assert b['baseAPK_SHA256'] == BASE and b['versionCode'] == 100
        assert b['signatureV2Verified'] and b['zipAlignment16KiBVerified'] and b['certificateSHA256'] == CERT
        for path, h in b['sourceSHA256'].items():
            digest(G / path, h)
            aggregated_paths.add((G / path).relative_to(W).as_posix())
        expected_modified = {'AndroidManifest.xml'}
        if profile == 'full':
            expected_modified |= {f'lib/{abi}/librrpshadows.so' for abi in ('armeabi-v7a', 'arm64-v8a')}
        assert set(b['modifiedEntries']) == expected_modified
        assert set(b['addedEntries']) == {'assets/render-upgrade-246/feature.json'}
        with zipfile.ZipFile(apk) as z, zipfile.ZipFile(baseline) as old:
            assert len(z.namelist()) == len(set(z.namelist()))
            for abi in ('armeabi-v7a', 'arm64-v8a'):
                entry = f'lib/{abi}/librrpshadows.so'
                raw = z.read(entry)
                if profile == 'full':
                    assert raw == read(G / scene['artifacts'][abi]['file'])
                else:
                    assert raw == old.read(entry)
            dex_names = sorted(n for n in old.namelist() if re.fullmatch(r'classes\d*\.dex', n))
            assert len(dex_names) == 15
            assert all(sha(z.read(n)) == sha(old.read(n)) for n in dex_names)
        sig = read(G / f'validation/apk246-static-v2/{profile}.signature.txt').decode()
        assert re.search(r'Verified using v2 scheme.*:\s*true', sig)
        assert re.findall(r'Signer #\d+ certificate SHA-256 digest:\s*([0-9a-f]+)', sig) == [CERT]
        assert 'Number of signers: 1' in sig
        profiles[profile] = {'apk': bind(apk), 'buildReceipt': bind(bp), 'actualEmbeddedARMNativeMatchesIntendedBaseline': True, 'all15DEXRecheckedExact': True}

    for path, h, size in records(qa['artifactBinding']):
        digest(path, h, size)
        aggregated_paths.add(normal_path(path).relative_to(W).as_posix())
    for path, h, size in records(qa['sourceBinding']):
        digest(path, h, size)
        aggregated_paths.add(normal_path(path).relative_to(W).as_posix())
    # The assembler hashes both ARM payloads directly before traversing leaves.
    for abi in ('armeabi-v7a', 'arm64-v8a'):
        aggregated_paths.add((G / scene['artifacts'][abi]['file']).relative_to(W).as_posix())
    assert len(aggregated_paths) == qa['uniqueVerifiedFiles'] == 1340, len(aggregated_paths)
    assert qa['sourceBinding'] == {'work/engine-skin-20261210/assemble_qa.py': sha(child.encode())}
    assert qa['version'] == '2.4.6' and qa['versionCode'] == 100 and qa['status'] == 'passed'
    assert qa['baseAPK_SHA256'] == BASE and qa['certificateSHA256'] == CERT
    assert qa['profileAPKSHA256'] == {p: d['apk']['sha256'] for p, d in profiles.items()}
    assert qa['nativeLibrarySHA256'] == {f'lib/{abi}/librrpshadows.so': scene['artifacts'][abi]['sha256'] for abi in ('armeabi-v7a', 'arm64-v8a')}
    assert qa['compatNativeBaselineVersion'] == '2.4.5'
    assert qa['selectorCPUOptimizationBothProfiles'] and qa['skinCombinedNormalCorrectionFullOnly']
    assert all(qa[k] is True for k in ('all15DEXPreserved', 'allCachePreserved', 'allWinterUIPreserved'))
    assert all(qa[k] is False for k in ('appInstallationVerified', 'compatInstallationVerified', 'physicalARMGameVerified', 'actualGameFrameVerified', 'gameBridgeInstalled'))
    assert qa['cacheGeneration'] == 23 and len(qa['limits']) == 6
    assert 'locally-constant' in qa['qualificationScope']
    assert any('ES3 is not qualified' in s for s in qa['limits'])
    assert any('no physicalARM phone' in s for s in qa['limits'])
    assert any('No new world/sky/headlight source' in s for s in qa['limits'])
    direct = {name: bind(G / 'validation/qualification' / name, h) for name, h in PINS.items()}
    direct.update(qa=bind(qa_path), assembler=bind(child_path), parentAssembler=bind(parent_path),
                  reviewedInputs=bind(G / 'reviewed-qa-inputs-v2.json'),
                  derivation=bind(G / 'provenance/qa-assembler-derivation.json'),
                  staticRepair=bind(W / reviewed['staticSelfLogRepair']['path']))
    digest(Path(__file__))
    for path, state in stamps.items():
        p = normal_path(path)
        st = p.stat()
        assert (st.st_size, st.st_mtime_ns, st.st_ctime_ns) == state, path
    manifest = R / 'verified-bindings.json'
    assert not manifest.exists()
    manifest.write_text(json.dumps({'schema': 'rrp246-QA-peer-verified-files-v1',
                                    'files': dict(sorted(checked.items()))}, indent=2) + '\n')
    result = {
        'schema': 'rrp246-QA-aggregate-independent-peer-review-v1',
        'status': 'passed', 'createdUTC': datetime.now(timezone.utc).isoformat(),
        'blockers': [],
        'scope': 'Read-only derivation, exact five-leaf scope preservation, immutable input hashes, signed APK identity/payload transfer and Windows filesystem guard review of frozen246 QA.',
        'sourceBinding': {Path(__file__).relative_to(W).as_posix(): sha(Path(__file__).read_bytes())},
        'artifactBinding': {**direct, 'verifiedFileManifest': bind(manifest)},
        'checks': {'exactRecordedParentToChildDerivation': True, 'ASTUnchangedHashAndBindingGuards': unchanged_functions,
                   'reviewedSubstitutionRecords': len(derivation['changes']), 'fiveCanonicalSealsExact': True,
                   'independentlyHashedLeafRecords': binding_count, 'aggregateUniqueFilesBeforeQAFinalization': len(aggregated_paths),
                   'aggregatePrintUniqueFilesAfterAddingQA': len(aggregated_paths) + 1,
                   'allValidationScopeLimitsAndBindingsExact': True, 'reviewedInputV2OnlySchemaNormalization': True,
                   'rawHost1933PreservedAtBothLocations': True, 'hostWrapperMathEvidenceAndLimitsPreserved': True,
                   'staticOld503ByteLogAndInvalidatedSealPreserved': True,
                   'staticV2ExactFourEditsWithExplicitOfficialLogRegistry': True,
                   'newStaticOfficialToolLogs': len(log_bindings),
                   'emptyLogFabricated': False, 'nativeABIsHashed': sorted(native_bindings),
                   'cloudReportExact56SourceAnd3ABIPins': True,
                   'WindowsNormalAndExtendedPathAliasMatches': True,
                   'WindowsSelfPrefixBindingMatchesWorkspace': True,
                   'outsideAndMissingPathsRejected': rejected, 'cachedFileMutationRejected': True},
        'profiles': profiles, 'nativeArtifacts': native_bindings,
        'actualGame': False, 'appInstallationVerified': False, 'actualAndroidDriver': False,
        'actualES2Driver': False, 'physicalPhone': False,
        'limits': [
            'This peer review performs no new GPU/Android/Game execution. It retains the five leaves and their precise existing host, software Android and static scopes.',
            'Signed APK SHA256 and embedded ARM native payloads plus all15DEX were independently read. Existing official apksigner/zipalign logs are exact-pinned evidence, not new tool executions by this reviewer.',
            'The original static self-stdout binding became invalid after503bytes were printed; that frozen history is deliberately preserved. The replacement canonical static seal excludes redirected outer stdout and re-audits unchanged APKs with only explicitly recorded official-tool logs.',
            'Raw1933 host evidence is unchanged. Its wrapper adds schema/scope/artifact fields and exact246source pins without extending qualification to Game, physical phones or full-app installation.',
            '1340 is the frozen pre-write verified-file count. The assembler print summary counts1341 after hashing newly written qa.json; these are distinct stages rather than an unexplained mismatch.',
            'Windows long-prefix handling is local filesystem access normalization. Recorded paths remain workspace-relative; existing containment, symlink, file-stamp, freeze-exclusivity and source-hash guards are retained.',
            'Full246changes only the qualified combined skin normal correction and metadata over245. Compat retains exact FULL245native. No live world/sky/headlight pass or new data transport is enabled; no FPS gain is claimed.'
        ]}
    target = R / 'peer-review.json'
    assert not target.exists()
    target.write_text(json.dumps(result, indent=2) + '\n')
    print(json.dumps({'status': 'passed', 'peerReceipt': bind(target),
                      'leafBindingRecords': binding_count, 'aggregateUniqueFiles': len(aggregated_paths),
                      'independentlyHashedFiles': len(checked)}))


if __name__ == '__main__':
    main()
