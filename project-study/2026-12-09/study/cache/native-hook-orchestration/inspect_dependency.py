"""Pin packaged ShadowHook identity and pure getter defaults in an ELF-only VM.
No hook API, initializer, constructor, platform operation or Android runtime is run.
"""
from pathlib import Path
from datetime import datetime, timezone
import hashlib, importlib.util, json, struct, sys, zipfile
sys.dont_write_bytecode = True
OUT = Path(__file__).resolve().parent
spec = importlib.util.spec_from_file_location('rrp_shadow_resolution_base', OUT / 'probe_resolution.py')
base = importlib.util.module_from_spec(spec)
spec.loader.exec_module(base)
chain = base.chain

def sha(data):
    return hashlib.sha256(data).hexdigest()

def dynamic_names(data, elf):
    dynamic = next(section for section in elf.sections if section['type'] == 6)
    strings = elf.sections[dynamic['link']]
    result = []
    for offset in range(dynamic['offset'], dynamic['offset'] + dynamic['size'], 16 if elf.bits == 64 else 8):
        tag, value = struct.unpack_from('<QQ' if elf.bits == 64 else '<II', data, offset)
        if tag in (1, 14):
            at = strings['offset'] + value
            name = data[at:data.index(b'\0', at)].decode('ascii')
            result.append({'kind': 'DT_NEEDED' if tag == 1 else 'DT_SONAME', 'name': name})
    return result

def main():
    expected = {'arm64-v8a': 'e222299e4110fad03c4612c369d15c94700549bf3dd637c6a1fcd37d00395980', 'armeabi-v7a': '28a2b7bd4195d7be7fdf15cdeefdf2e0422c8f758cb10c7dcafc3f72ce4daa34'}
    result = {'schema': 'rrp-packaged-hook-dependency-v1', 'createdUTC': datetime.now(timezone.utc).isoformat(), 'status': 'passed-pure-getters-and-static-identity', 'HooksInitializersConstructorsOrAndroidExecuted': False, 'ABIs': {}}
    with zipfile.ZipFile(chain.WS / 'outputs/RUSSIA-RP-2.4.3.apk') as apk:
        for abi, expected_hash in expected.items():
            shadow = apk.read('lib/' + abi + '/libshadowhook.so')
            multiplayer = apk.read('lib/' + abi + '/libmultiplayer.so')
            assert sha(shadow) == expected_hash and sha(multiplayer) == base.base.base.base.MPPINS[abi]
            fixture = base.OriginalInstanceFixture(shadow)
            row = fixture.call(fixture.e.by_name['shadowhook_get_version']['address'], [], 'pure-version-getter')
            version = fixture.string(row['returnValue'])
            mode = fixture.call(fixture.e.by_name['shadowhook_get_mode']['address'], [], 'pure-mode-getter')
            get_names = ['shadowhook_get_version', 'shadowhook_get_mode']
            _, source = chain.base.inventory(shadow, get_names)
            _, mp = chain.base.inventory(multiplayer, [])
            mp_elf = chain.capture.ELF(multiplayer)
            pure = {'versionString': version, 'freshMappedELFMode': mode['returnValue'], 'initializersAndConstructorsExecuted': False}
            assert '1.0.10' in version
            result['ABIs'][abi] = {'ShadowHookPath': 'lib/' + abi + '/libshadowhook.so', 'ShadowHookBytes': len(shadow), 'ShadowHookSHA256': expected_hash, 'MPSHA256': sha(multiplayer), 'MPDynamicDependencies': dynamic_names(multiplayer, mp_elf), 'ShadowHookGetInitErrnoExportPresent': 'shadowhook_get_init_errno' in fixture.e.by_name, 'ShadowHookExports': [symbol['name'] for symbol in fixture.e.symbols if symbol['section'] and symbol['name'].startswith('shadowhook_')], 'MPShadowHookImports': [symbol['name'] for symbol in mp_elf.symbols if not symbol['section'] and symbol['name'].startswith('shadowhook_')], 'pureGetters': pure, 'staticGetterInstructions': source}
            print(json.dumps({'abi': abi, 'version': version, 'freshMappedMode': mode['returnValue'], 'hookAPIExecuted': False}), flush=True)
    result['limits'] = ['Version getter and exact binary SHA identify the packaged dependency; the matching upstream version label alone does not establish a byte-identical upstream build.', 'Pure getter defaults come from a fresh ELF mapping without constructors or Java/native initialization. They are not the current phone state.', 'The declared upstream shadowhook_get_init_errno symbol is absent from both packaged dynamic export tables; diagnostics must be based on actually exported APIs. No shadowhook_init or hook/unhook API is invoked. Actual initialization ordering, mode, permissions, trampolines, callback execution and library namespace remain separate evidence requirements.']
    result['upstreamReferences'] = [
        {'title': 'ShadowHook 1.0.10 header', 'version': 'v1.0.10', 'url': 'https://raw.githubusercontent.com/bytedance/android-inline-hook/v1.0.10/shadowhook/src/main/cpp/include/shadowhook.h', 'accessedUTCDate': '2026-12-09', 'use': 'Version macro, init/status/error API declarations. Not proof that the current phone initialized the packaged library.'},
        {'title': 'ShadowHook 1.0.10 manual', 'version': 'v1.0.10', 'url': 'https://raw.githubusercontent.com/bytedance/android-inline-hook/v1.0.10/doc/manual.md', 'accessedUTCDate': '2026-12-09', 'use': 'Native init contract and hook_func_addr null/non-null results; diagnostic get_errno/to_errmsg. No hook operations executed.'},
        {'title': 'Bionic dlfcn header', 'version': 'android-15.0.0_r1', 'url': 'https://raw.githubusercontent.com/aosp-mirror/platform_bionic/android-15.0.0_r1/libc/include/dlfcn.h', 'accessedUTCDate': '2026-12-09', 'use': 'dlopen/dlsym/dladdr contracts and ABI-specific RTLD constants. Not a claim that the phone runs Android15.'},
        {'title': 'Android linker changes for NDK developers', 'version': 'android-15.0.0_r1', 'url': 'https://raw.githubusercontent.com/aosp-mirror/platform_bionic/android-15.0.0_r1/android-changes-for-ndk-developers.md', 'accessedUTCDate': '2026-12-09', 'use': 'OS/API-level dependent linker groups and resolution; cannot infer runtime bindings from duplicate dynamic symbol names alone.'},
        {'title': 'Android NDK JNI tips', 'version': 'live primary documentation, accessed2026-12-09', 'url': 'https://developer.android.com/ndk/guides/jni-tips#native_libraries', 'accessedUTCDate': '2026-12-09', 'use': 'System.loadLibrary and JNI_OnLoad are lifecycle boundaries, not graphics or hook-success witnesses.'}
    ]
    result['dependencies'] = [{'path': path.relative_to(chain.WS).as_posix(), 'sha256': sha(path.read_bytes())} for path in (Path(__file__), OUT / 'probe_resolution.py')]
    destination = OUT / 'dependency-proof-v1.json'
    assert not destination.exists()
    destination.write_text(json.dumps(result, indent=2) + '\n', encoding='utf8')
    print(json.dumps({'path': str(destination), 'bytes': destination.stat().st_size, 'sha256': sha(destination.read_bytes())}), flush=True)

if __name__ == '__main__':
    main()
