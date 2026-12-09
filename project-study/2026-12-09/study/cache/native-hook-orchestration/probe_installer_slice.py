"""Finite main InstallSpecialHooks registration phase with recording ShadowHook stubs.
All real hook bodies and platform writes are stopped; the EGL resolver phase is excluded.
"""
from pathlib import Path
from datetime import datetime, timezone
import hashlib, importlib.util, json, struct, sys, zipfile
sys.dont_write_bytecode = True
OUT = Path(__file__).resolve().parent
spec = importlib.util.spec_from_file_location('rrp_installer_registration_base', OUT / 'probe_registration.py')
base = importlib.util.module_from_spec(spec)
spec.loader.exec_module(base)
chain = base.chain

def sha(data):
    return hashlib.sha256(data).hexdigest()

class InstallerFixture(base.Fixture):
    def __init__(self, data, return_success):
        super().__init__(data)
        self.return_success = return_success
        self.target_names = {}
        self.end_phase = 0x1df158 if self.is64 else 0x148264

    def hook(self, u, pc, size, user):
        name = self.syms.get(pc & ~1) or self.ext.get(pc & ~1)
        if (pc & ~1) == self.end_phase:
            self.stopreason = 'Stopped after main hook requests, before EGL resolver phase'
            u.emu_stop()
            return
        if name == base.INJECT:
            self.events.append({'boundary': 'global-InjectHooks-body-not-executed', 'qualifiedSeparately': 'registration-proof-v1.json'})
            self.ret()
            return
        if name == 'dlsym':
            symbol = self.string(self.arg(1))
            pointer = self.resolved.setdefault(symbol, 0x5000000 + len(self.resolved) * 0x100)
            self.target_names[pointer] = symbol
            self.events.append({'boundary': 'dlsym-recording-stub', 'targetSymbol': symbol, 'controlledGuestTarget': hex(pointer)})
            self.ret(pointer | (0 if self.is64 else 1))
            return
        if name == 'shadowhook_hook_func_addr':
            target, replacement, original_out = self.arg(0), self.arg(1), self.arg(2)
            self.events.append({'boundary': 'ShadowHook-recording-stub-not-installed', 'targetSymbol': self.target_names.get(target & ~1), 'targetPointer': hex(target), 'replacementCodePointer': hex(replacement), 'replacementDefinedSymbol': self.syms.get(replacement & ~1), 'originalFunctionOutputPointer': hex(original_out), 'controlledReturn': 'non-null' if self.return_success else 'null'})
            self.ret(0x7300000 if self.return_success else 0)
            return
        if name and name.startswith('_ZN5CHook6UnFuck'):
            self.events.append({'boundary': 'page-permission-stub-not-executed', 'targetGuestOnly': hex(self.arg(0)), 'bytes': self.arg(1)})
            self.ret()
            return
        if name and name.startswith('_ZN5CHook3RET'):
            self.events.append({'boundary': 'RET-helper-body-not-executed', 'targetGuestOnly': hex(self.arg(0))})
            self.ret()
            return
        if name in ('cacheflush', '__clear_cache'):
            self.events.append({'boundary': 'guest-cache-operation-stub-not-executed', 'symbol': name})
            self.ret()
            return
        if name in self.ext.values():
            raise AssertionError('Unexpected external ' + str(name))

    def run(self):
        row = self.call(self.e.by_name['_Z19InstallSpecialHooksv']['address'], [], 'installer-main-phase', limit=100000)
        row['allShadowHookReturnsControlledNonNull'] = self.return_success
        registrations = [event for event in row['events'] if event['boundary'] == 'ShadowHook-recording-stub-not-installed']
        assert len(registrations) >= 15
        assert any('TextureDatabaseRuntime' in (event['targetSymbol'] or '') for event in registrations)
        row['registrationCount'] = len(registrations)
        return row

def main():
    result = {'schema': 'rrp-native-main-installer-finite-v1', 'createdUTC': datetime.now(timezone.utc).isoformat(), 'status': 'passed', 'AndroidGameOrGLExecuted': False, 'HooksOrShadowHookInstalled': False, 'PlatformPermissionOrCacheCallsExecuted': False, 'ABIs': {}}
    with zipfile.ZipFile(chain.WS / 'outputs/RUSSIA-RP-2.4.3.apk') as apk:
        for abi, expected in base.base.base.MPPINS.items():
            data = apk.read('lib/' + abi + '/libmultiplayer.so')
            assert sha(data) == expected
            rows = [InstallerFixture(data, flag).run() for flag in (True, False)]
            def signature(row):
                return [(event['targetSymbol'], event['replacementCodePointer']) for event in row['events'] if event['boundary'] == 'ShadowHook-recording-stub-not-installed']
            assert signature(rows[0]) == signature(rows[1])
            result['ABIs'][abi] = {'MPSHA256': expected, 'phaseEnd': hex(0x1df158 if abi == 'arm64-v8a' else 0x148264), 'cases': rows, 'registrationSequenceUnaffectedByControlledReturn': True}
            print(json.dumps({'abi': abi, 'cases': len(rows), 'registrationsPerCase': rows[0]['registrationCount'], 'sameSequenceForNullAndNonNullShadowHookResults': True}), flush=True)
    result['findings'] = ['The actual InstallSpecialHooks main registration phase requests multiple named Game hooks, including TextureDatabaseRuntime getters. Registered replacements and exact names are captured from unchanged code.', 'Under controlled successful dlsym, forcing every ShadowHook call to return null does not prevent this finite phase from reaching the same end boundary and requesting the same hook sequence. The callers in this phase do not turn those return values into a global installation-success gate.', 'Global InjectHooks is a recording boundary here; its texture Runtime redirect request is qualified separately. This fixture does not install or repeat it.']
    result['limits'] = ['Only the main registration phase before the EGL/alpha resolver code runs. No claim is made about later installer branches.', 'Dlsym, ShadowHook, permissions, cache operations and helper RET calls are explicit recording stubs. Inline writes by installer instructions affect only isolated Unicorn guest memory.', 'The synthetic null-return fixture does not prove a real phone hook failure. It proves that reaching the selected installer phase boundary alone is not proof of hook success.', 'No trampoline, replacement callback, original callback pointer or actual loaded module is tested.']
    result['dependencies'] = [{'path': path.relative_to(chain.WS).as_posix(), 'sha256': sha(path.read_bytes())} for path in (Path(__file__), OUT / 'probe_registration.py')]
    destination = OUT / 'installer-main-phase-proof-v1.json'
    assert not destination.exists()
    destination.write_text(json.dumps(result, indent=2) + '\n', encoding='utf8')
    print(json.dumps({'path': str(destination), 'bytes': destination.stat().st_size, 'sha256': sha(destination.read_bytes())}), flush=True)

if __name__ == '__main__':
    main()
