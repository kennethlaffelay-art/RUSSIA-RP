"""Finite per-bank GetEntry and the registered MP null guard, kept separate from GetTexture."""
from pathlib import Path
from datetime import datetime, timezone
import hashlib, importlib.util, json, struct, sys, zipfile
sys.dont_write_bytecode = True
OUT = Path(__file__).resolve().parent
spec = importlib.util.spec_from_file_location('rrp_entry_lookup_base', OUT / 'probe_lookup.py')
lookup = importlib.util.module_from_spec(spec)
spec.loader.exec_module(lookup)
chain = lookup.chain
registration = lookup.base.base

def sha(data):
    return hashlib.sha256(data).hexdigest()

class DelegateFixture(registration.Fixture):
    def __init__(self, data):
        super().__init__(data)
        self.original = 0x7100000
        self.u.mem_write(self.e.by_name['CTextureDatabaseRuntime__GetEntry']['address'], struct.pack(self.pf, self.original | (0 if self.is64 else 1)))

    def hook(self, u, pc, size, user):
        if (pc & ~1) == self.original:
            self.events.append({'boundary': 'Original-GetEntry-trampoline-recording-stub', 'arguments': [self.arg(index) for index in range(3)]})
            u.mem_write(self.arg(2), b'\1')
            self.ret(17)
            return
        name = self.ext.get(pc & ~1)
        if name:
            raise AssertionError('Unexpected external ' + name)

    def run(self):
        name_pointer, out_pointer, bank = 0x6000000, 0x6010000, 0x6020000
        self.u.mem_write(name_pointer, b'chrome\0')
        name = '_Z38CTextureDatabaseRuntime__GetEntry_hook' + ('m' if self.is64 else 'j') + 'PKcPb'
        rows = []
        for valid in (False, True):
            self.u.mem_write(out_pointer, b'\0')
            row = self.call(self.e.by_name[name]['address'], [bank if valid else 0, name_pointer, out_pointer], 'GetEntry-replacement')
            row['fixture'] = 'valid-this-delegates' if valid else 'null-this-return-minus1'
            row['outputBool'] = self.u.mem_read(out_pointer, 1)[0]
            if valid:
                assert row['returnValue'] == 17 and row['outputBool'] == 1 and row['events'][0]['arguments'] == [bank, name_pointer, out_pointer]
            else:
                assert row['returnValue'] & 0xffffffff == 0xffffffff and not row['events'] and row['outputBool'] == 0
            rows.append(row)
        return name, rows

def direct_game_cases(data):
    fixture = lookup.LookupFixture(data)
    output = 0x6500000
    rows = []
    cases = [('plain-hit', [('chrome', 0, None)], 'chrome', 0, 0, 0), ('plain-miss', [('envmap', 0, None)], 'chrome', 0, -1, 0), ('alias-hit', [('chrome', 4, 'envmap'), ('envmap', 0, None)], 'chrome', 0, 1, 0), ('flag-bit1-updates-output', [('chrome', 2, None)], 'chrome', 0, 0, 1), ('preexisting-output-retained', [('chrome', 0, None)], 'chrome', 1, 0, 1)]
    for label, entries, query, initial, expected, final in cases:
        fixture.prepare([entries], [0])
        fixture.u.mem_write(fixture.query, query.encode('ascii') + b'\0')
        fixture.u.mem_write(output, bytes([initial]))
        row = fixture.call(fixture.e.by_name[lookup.GET_ENTRY]['address'], [fixture.bank_addresses[0], fixture.query, output], 'per-bank-GetEntry')
        got = row['returnValue'] & 0xffffffff
        assert got == (expected & 0xffffffff) and fixture.u.mem_read(output, 1)[0] == final
        row.update({'fixture': label, 'inputEntries': entries, 'query': query, 'initialOutputBool': initial, 'finalOutputBool': final, 'expectedEntryIndex': expected})
        rows.append(row)
    return rows

def main():
    result = {'schema': 'rrp-native-per-bank-entry-and-MP-delegate-v1', 'createdUTC': datetime.now(timezone.utc).isoformat(), 'status': 'passed', 'AndroidHooksOrRealBankOrGLExecuted': False, 'ABIs': {}}
    with zipfile.ZipFile(chain.WS / 'outputs/RUSSIA-RP-2.4.3.apk') as apk:
        for abi, expected in chain.capture.PINS.items():
            game = apk.read('lib/' + abi + '/libGame.so')
            multiplayer = apk.read('lib/' + abi + '/libmultiplayer.so')
            mp_expected = registration.base.base.MPPINS[abi]
            assert sha(game) == expected and sha(multiplayer) == mp_expected
            name, delegated = DelegateFixture(multiplayer).run()
            rows = direct_game_cases(game)
            _, static = chain.base.inventory(multiplayer, [name])
            result['ABIs'][abi] = {'GameSHA256': expected, 'MPSHA256': mp_expected, 'directGameEntryCases': rows, 'MPDelegateCases': delegated, 'MPReplacementStatic': static}
            print(json.dumps({'abi': abi, 'directGameCases': len(rows), 'MPDelegateCases': len(delegated)}), flush=True)
    result['limits'] = ['Actual per-bank Game GetEntry is distinct from Game GetTexture registered-array selection; no real bank is parsed or texture loaded.', 'MP replacement only guards null this and delegates unchanged arguments through the controlled original-function pointer. The real ShadowHook trampoline address, installation and invocation are not observed.', 'Per-bank hash/alias fixtures use the same explicit arithmetic/string models as probe_lookup.py; no alias-cycle or malformed-table behavior is tested.']
    result['dependencies'] = [{'path': path.relative_to(chain.WS).as_posix(), 'sha256': sha(path.read_bytes())} for path in (Path(__file__), OUT / 'probe_lookup.py')]
    destination = OUT / 'entry-delegate-proof-v1.json'
    assert not destination.exists()
    destination.write_text(json.dumps(result, indent=2) + '\n', encoding='utf8')
    print(json.dumps({'bytes': destination.stat().st_size, 'sha256': sha(destination.read_bytes())}), flush=True)

if __name__ == '__main__':
    main()
