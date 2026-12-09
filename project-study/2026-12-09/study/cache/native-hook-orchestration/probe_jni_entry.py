"""Finite JNI entry reachability with explicit recording JavaVM/JNIEnv fixtures.
Stops at InstallSpecialHooks before its body. No Java/Android runtime is invoked.
"""
from pathlib import Path
from datetime import datetime, timezone
import hashlib, importlib.util, json, struct, sys, zipfile
sys.dont_write_bytecode = True
OUT = Path(__file__).resolve().parent
spec = importlib.util.spec_from_file_location('rrp_jni_registration_base', OUT / 'probe_registration.py')
base = importlib.util.module_from_spec(spec)
spec.loader.exec_module(base)
chain = base.chain

def sha(data):
    return hashlib.sha256(data).hexdigest()

class EntryFixture(base.Fixture):
    def __init__(self, data, condition):
        super().__init__(data)
        self.condition = condition
        self.vm, self.vm_table, self.env, self.env_table = 0x6000000, 0x6010000, 0x6020000, 0x6030000
        self.methods = {0x7100000: 'JavaVM.GetEnv', 0x7100100: 'JNIEnv.FindClass', 0x7100200: 'JNIEnv.NewGlobalRef', 0x7100300: 'JNIEnv.DeleteLocalRef'}
        self.u.mem_write(self.vm, struct.pack(self.pf, self.vm_table))
        self.u.mem_write(self.env, struct.pack(self.pf, self.env_table))
        for table, index, target in ((self.vm_table, 6, 0x7100000), (self.env_table, 6, 0x7100100), (self.env_table, 21, 0x7100200), (self.env_table, 23, 0x7100300)):
            self.u.mem_write(table + index * self.ps, struct.pack(self.pf, target | (0 if self.is64 else 1)))

    def hook(self, u, pc, size, user):
        name = self.syms.get(pc & ~1) or self.ext.get(pc & ~1)
        method = self.methods.get(pc & ~1)
        if method == 'JavaVM.GetEnv':
            assert self.arg(0) == self.vm and self.arg(2) == 0x10006
            u.mem_write(self.arg(1), struct.pack(self.pf, self.env))
            self.events.append({'boundary': method, 'version': hex(self.arg(2)), 'controlledStatus': 0})
            self.ret(0)
            return
        if method == 'JNIEnv.FindClass':
            self.events.append({'boundary': method, 'className': self.string(self.arg(1)), 'controlledSuccess': True})
            self.ret(0x6040000)
            return
        if method == 'JNIEnv.NewGlobalRef':
            self.events.append({'boundary': method, 'reference': hex(self.arg(1))})
            self.ret(self.arg(1))
            return
        if method == 'JNIEnv.DeleteLocalRef':
            self.events.append({'boundary': method, 'reference': hex(self.arg(1))})
            self.ret()
            return
        if name == '_ZN5CUtil7FindLibEPKc':
            library = self.string(self.arg(0))
            result = 0 if (self.condition == 'missing-Game' and library == 'libGame.so') or (self.condition == 'missing-MP' and library == 'libmultiplayer.so') else 0x2000000 if library == 'libGame.so' else 0x1800000
            assert library in ('libGame.so', 'libmultiplayer.so')
            self.events.append({'boundary': 'FindLib-recording-stub', 'library': library, 'result': hex(result)})
            self.ret(result)
            return
        if name == '__android_log_print':
            self.events.append({'boundary': 'android-log-recording-stub', 'priority': self.arg(0), 'format': self.string(self.arg(2))})
            self.ret()
            return
        if name == '__system_property_get':
            self.events.append({'boundary': 'property-get-recording-stub', 'property': self.string(self.arg(0)), 'controlledResult': 0})
            self.ret(0)
            return
        if name == '_ZN12CJavaWrapper6GetEnvEv':
            self.events.append({'boundary': 'CJavaWrapper.GetEnv-recording-stub', 'controlledNonNullEnvironment': True})
            self.ret(self.env)
            return
        if name == '__cxa_guard_acquire':
            self.events.append({'boundary': 'cxa-guard-recording-stub', 'operation': 'acquire', 'controlledResult': 1})
            self.ret(1)
            return
        if name in ('__cxa_guard_release', '__cxa_atexit'):
            self.events.append({'boundary': 'cxa-recording-stub', 'operation': name})
            self.ret(0)
            return
        if name == '_ZN5CHook13InitHookStuffEv':
            self.events.append({'boundary': 'InitHookStuff-body-not-executed', 'qualifiedSeparately': 'resolution-proof-v1.json'})
            self.ret()
            return
        if name == '_Z19InstallSpecialHooksv':
            self.events.append({'boundary': 'InstallSpecialHooks-body-not-executed'})
            self.stopreason = 'Reached installer entry; no hook installed'
            u.emu_stop()
            return
        if name in self.ext.values():
            raise AssertionError('Unexpected external ' + str(name))

    def run(self):
        row = self.call(self.e.by_name['JNI_OnLoad']['address'], [self.vm, 0], 'JNI-entry', limit=100000)
        row['fixture'] = self.condition
        reached = any(event['boundary'] == 'InstallSpecialHooks-body-not-executed' for event in row['events'])
        row['reachedHookInstaller'] = reached
        if self.condition == 'success-until-installer':
            assert reached
        else:
            assert not reached and row['returnValue'] == 0x10006
        return row

def main():
    result = {'schema': 'rrp-native-JNI-hook-entry-finite-v1', 'createdUTC': datetime.now(timezone.utc).isoformat(), 'status': 'passed', 'AndroidOrJavaRuntimeExecuted': False, 'HooksInstalled': False, 'ABIs': {}}
    with zipfile.ZipFile(chain.WS / 'outputs/RUSSIA-RP-2.4.3.apk') as apk:
        for abi, expected in base.base.base.MPPINS.items():
            data = apk.read('lib/' + abi + '/libmultiplayer.so')
            assert sha(data) == expected
            rows = [EntryFixture(data, condition).run() for condition in ('missing-Game', 'missing-MP', 'success-until-installer')]
            result['ABIs'][abi] = {'MPSHA256': expected, 'cases': rows}
            print(json.dumps({'abi': abi, 'cases': len(rows), 'failedBaseLookupStillReturnsJNIVersion16': True, 'successfulControlledJNIReachesInstaller': True}), flush=True)
    result['findings'] = ['The actual JNI_OnLoad tests FindLib Game and MP base pointers before the hook installer. Each controlled missing-base case logs and returns JNI_VERSION_1_6 without calling the installer.', 'With controlled non-null bases and successful recording JavaVM/JNIEnv operations, unchanged JNI_OnLoad instructions reach InstallSpecialHooks. The fixture stops at installer entry.', 'A successful native-library load or JNI version return alone is weaker than evidence of completed game/hook initialization.']
    result['limits'] = ['This is a synthetic JavaVM/JNIEnv ABI fixture, not Java, ART, Android, actual classes or actual library mappings.', 'CJavaWrapper.GetEnv, guard locking, property lookup and logging are transparent recording stubs. Actual encrypted-string initialization instructions run, but no real JNI calls occur.', 'No negative JNI-class/reference fixture is included; the probe does not assert a complete JNI error model.', 'InstallSpecialHooks and InitHookStuff bodies are not run by this fixture. Their static or bounded VM evidence is separate.']
    result['dependencies'] = [{'path': path.relative_to(chain.WS).as_posix(), 'sha256': sha(path.read_bytes())} for path in (Path(__file__), OUT / 'probe_registration.py')]
    destination = OUT / 'jni-entry-proof-v1.json'
    assert not destination.exists()
    destination.write_text(json.dumps(result, indent=2) + '\n', encoding='utf8')
    print(json.dumps({'path': str(destination), 'bytes': destination.stat().st_size, 'sha256': sha(destination.read_bytes())}), flush=True)

if __name__ == '__main__':
    main()
