"""Seal compact hook orchestration evidence and verify all declared local pins."""
from pathlib import Path
from datetime import datetime, timezone
import hashlib, json
OUT = Path(__file__).resolve().parent
WS = OUT.parents[4]
REPORTS = ('static-graph-v1.json', 'registration-proof-v1.json', 'full-method-proof-v1.json', 'resolution-proof-v1.json', 'jni-entry-proof-v1.json', 'installer-main-phase-proof-v1.json', 'dependency-proof-v1.json', 'java-init-excerpt-v1.json', 'owned-preflight-excerpt-v1.json')
SOURCES = ('inspect_hooks.py', 'probe_registration.py', 'probe_full_method.py', 'probe_resolution.py', 'probe_jni_entry.py', 'probe_installer_slice.py', 'inspect_dependency.py', 'extract_java_init.py', 'extract_owned_preflight.py', 'curate_hooks.py')

def sha(data):
    return hashlib.sha256(data).hexdigest()

def pin(path):
    return {'path': path.relative_to(WS).as_posix(), 'bytes': path.stat().st_size, 'sha256': sha(path.read_bytes())}

def validate_pin(row):
    path = WS / row['path']
    assert sha(path.read_bytes()) == row['sha256'], row['path']
    if 'bytes' in row:
        assert path.stat().st_size == row['bytes'], row['path']

def main():
    reports = {name: json.loads((OUT / name).read_text('utf8')) for name in REPORTS}
    for name, report in reports.items():
        assert (OUT / name).stat().st_size < 500000
        for dependency in report.get('dependencies', []):
            validate_pin(dependency)
    parts = []
    for row in reports['static-graph-v1.json']['ABIs'].values():
        for part in row['staticParts'].values():
            validate_pin(part)
            parts.append(part)
    for row in reports['resolution-proof-v1.json']['ABIs'].values():
        validate_pin(row['report'])
        parts.append(row['report'])
    assert all(part['bytes'] < 500000 for part in parts)
    per_abi = {}
    for abi in ('arm64-v8a', 'armeabi-v7a'):
        counts = {
            'registrationAndLambdaCases': len(reports['registration-proof-v1.json']['ABIs'][abi]['cases']),
            'fullMPMethodCases': len(reports['full-method-proof-v1.json']['ABIs'][abi]['cases']),
            'resolverAndGameConnectorCases': reports['resolution-proof-v1.json']['ABIs'][abi]['cases'],
            'JNIEntryCases': len(reports['jni-entry-proof-v1.json']['ABIs'][abi]['cases']),
            'installerMainPhaseCases': len(reports['installer-main-phase-proof-v1.json']['ABIs'][abi]['cases'])
        }
        assert counts == {'registrationAndLambdaCases': 10, 'fullMPMethodCases': 8, 'resolverAndGameConnectorCases': 7, 'JNIEntryCases': 3, 'installerMainPhaseCases': 2}
        hashes = [reports[name]['ABIs'][abi]['MPSHA256'] for name in ('registration-proof-v1.json', 'full-method-proof-v1.json', 'resolution-proof-v1.json', 'jni-entry-proof-v1.json', 'installer-main-phase-proof-v1.json', 'dependency-proof-v1.json')]
        assert len(set(hashes)) == 1
        per_abi[abi] = {'MPSHA256': hashes[0], 'GameSHA256': reports['resolution-proof-v1.json']['ABIs'][abi]['GameSHA256'], 'finiteNativeFixtureCounts': counts, 'totalFiniteNativeFixtures': sum(counts.values()), 'dependencyPureGetterCalls': 2}
    matrix = [
        {'component': 'Owned BackendBridge preflight', 'staticStatus': 'SHA-verified current DEX gate before RenderGameActivity loading', 'finiteStatus': 'No ART or reflection execution', 'qualification': 'Checks Java init/getInitErrno results; does not prove individual native hooks succeeded.'},
        {'component': 'Donor Game static initializer', 'staticStatus': 'UNIQUE config/init precedes named library loads; direct init result discarded', 'finiteStatus': 'Raw DEX/code SHA and try-handler metadata verified', 'qualification': 'Do not generalize this one caller to the outer owned launcher preflight.'},
        {'component': 'MP JNI_OnLoad', 'staticStatus': 'Calls InitHookStuff and InstallSpecialHooks after FindLib base checks', 'finiteStatus': 'Missing Game/MP base returns JNI_VERSION_1_6 without installer; controlled successful JNI reaches installer', 'qualification': 'Java native library load success is weaker than completed hook initialization.'},
        {'component': 'TextureDatabase::InjectHooks', 'staticStatus': 'Called by global injector; empty return body', 'finiteStatus': 'Child-call boundary recorded', 'qualification': 'No texture database override installed by this empty method.'},
        {'component': 'TextureDatabaseEntry::InjectHooks', 'staticStatus': 'Called by global injector; empty return body', 'finiteStatus': 'Child-call boundary recorded', 'qualification': 'Do not treat SDK LoadInstanceHook as installed from its mere presence.'},
        {'component': 'TextureListing::InjectHooks', 'staticStatus': 'Empty return body; not called in selected root graph', 'finiteStatus': 'Not an installation witness', 'qualification': 'No global negative claim about every possible external actor.'},
        {'component': 'TextureDatabaseRuntime::InjectHooks', 'staticStatus': 'Called by global injector; Redirect request targets original Game LoadFullTexture', 'finiteStatus': 'Exact registration name/replacement pointer and lambda null guards proved in both ABI', 'qualification': 'Physical target patch and replacement invocation remain unobserved.'},
        {'component': 'MP TextureDatabaseRuntime::Load', 'staticStatus': 'Directly called by MP InitialiseRenderWare; resolves original Game loader after selector', 'finiteStatus': 'Selector qualified in earlier sealed bank-selection scope', 'qualification': 'Not evidence that the whole MP class replaces the original Game class.'},
        {'component': 'MP LoadFullTexture', 'staticStatus': 'Registered replacement lambda forwards valid runtime/index to this function', 'finiteStatus': 'Actual function entry through original Game LoadInstance boundary, before/after record and cap controls, plus early returns', 'qualification': 'Synthetic file adapter; RLE flag0 pair; actual metadata/chip/hook state unknown.'},
        {'component': 'Original Game LoadInstance', 'staticStatus': 'Const-reference mangled name differs from MP pointer SDK copy', 'finiteStatus': 'Forwards (container,entry) to exact const Game CreateRaster from sealed upload chain', 'qualification': 'Android resolved-symbol module identity not observed.'},
        {'component': 'Main ShadowHook registration phase', 'staticStatus': '17 requests per ABI, including TextureDatabaseRuntime GetEntry', 'finiteStatus': 'Same registration sequence with all controlled null/non-null hook results', 'qualification': 'No actual ShadowHook API invoked; phase end is not a success gate.'},
        {'component': 'GetTexture_hook / GetDatabase_hook', 'staticStatus': 'Defined functions exist in MP', 'finiteStatus': 'Installation not proved by these selected fixtures', 'qualification': 'Earlier chat wording over-attributed these registrations; canonical raw target lists establish GetEntry only.'},
        {'component': 'Packaged ShadowHook', 'staticStatus': 'Exact binary hashes; version getter1.0.10; declared upstream get_init_errno C export absent', 'finiteStatus': 'Pure version/mode getter only; no constructors/init/hook API', 'qualification': 'Java getInitErrno is distinct and remains part of owned preflight; fresh ELF mode0 is not runtime mode.'}
    ]
    result = {
        'schema': 'rrp-native-texture-hook-orchestration-curated-v1',
        'createdUTC': datetime.now(timezone.utc).isoformat(),
        'status': 'passed-readonly-static-and-finite-VM-evidence',
        'scope': 'Exact APK2.4.3 Game/MP/ShadowHook, both ABI, and three current DEX method byte hashes. No Android process or hook is installed.',
        'canonicalReports': [pin(OUT / name) for name in REPORTS],
        'staticEvidenceParts': parts,
        'sources': [pin(OUT / name) for name in SOURCES],
        'guide': pin(OUT / 'CURRENT.ru.txt'),
        'ABIs': per_abi,
        'matrix': matrix,
        'conditionalActivePath': ['Owned launcher preflight passes', 'Game class/native libraries load', 'JNI_OnLoad obtains non-null bases and valid JNI context', 'InitHookStuff obtains the expected handle; dlsym resolves expected Game symbols', 'Global injector reaches runtime texture Redirect', 'Redirect permissions/write/cache maintenance completes on actual target', 'A Game texture request calls the redirected LoadFullTexture target', 'MP lambda guards pass and MP loader obtains the actual bank record', 'MP passes a container through original Game LoadInstance to exact const CreateRaster'],
        'priorities': [
            {'priority': 1, 'action': 'During a future authorized physical-device run, record native hashes, existing owned preflight status, resolved modules/relative offsets, per-hook result/error and one replacement-callback counter. Separate raw Redirect from ShadowHook records.'},
            {'priority': 2, 'action': 'Bind source edits to the exact active symbol/name/offset and registration path. Do not edit an empty/unregistered SDK copy and infer a game effect.'},
            {'priority': 3, 'action': 'For mip quality, compare actual forwarded header/level/pointer as well as encoded top-level file hash, using the existing conditional cap8 policy and exact metadata.'},
            {'priority': 4, 'action': 'Keep bank priority/duplicate-name and MatFX nested lookup unknown until actual registration/lookup evidence exists. Name presence in a TXT is insufficient.'}
        ],
        'unknowns': ['Actual loaded module namespaces and symbol interposition', 'Real per-hook installation results and raw Redirect writes/cache synchronization', 'Actual function/callback execution and physical texture requests', 'Actual phone metadata, cap8/chip and bank variant/extras', 'Duplicate-name bank lookup order and nested MatFX resolution', 'RLE-compressed branch of the full-method fixture', 'GPU pixels, performance, memory pressure and scene lifecycle'],
        'priorSealedReportsModified': False,
        'productionCacheSDKOrBinaryMutated': False,
        'allNewPublicProofFilesBelow500KB': True
    }
    destination = OUT / 'curated.json'
    assert not destination.exists()
    destination.write_text(json.dumps(result, indent=2) + '\n', encoding='utf8')
    print(json.dumps(pin(destination)), flush=True)
    print(json.dumps(pin(OUT / 'CURRENT.ru.txt')), flush=True)

if __name__ == '__main__':
    main()
