"""Finite valid-bank registry and texture lookup probes on original packaged Game.
Synthetic hash tables, names and GetRWTexture boundaries; no real bank/driver is used.
"""
from pathlib import Path
from datetime import datetime, timezone
import hashlib, importlib.util, json, struct, sys, zipfile
sys.dont_write_bytecode = True
OUT = Path(__file__).resolve().parent
spec = importlib.util.spec_from_file_location('rrp_lookup_resolution_base', OUT.parent / 'probe_resolution.py')
base = importlib.util.module_from_spec(spec)
spec.loader.exec_module(base)
chain = base.chain
GET_TEXTURE = '_ZN22TextureDatabaseRuntime10GetTextureEPKc'
GET_ENTRY = '_ZN22TextureDatabaseRuntime8GetEntryEPKcRb'
GET_RW = '_ZN22TextureDatabaseRuntime12GetRWTextureEi'
REGISTER = '_ZN22TextureDatabaseRuntime8RegisterEPS_'
UNREGISTER = '_ZN22TextureDatabaseRuntime10UnregisterEPS_'
HASH = '_Z10HashStringPKc'
REGISTRY = '_ZN22TextureDatabaseRuntime10registeredE'
PARENT = '_ZN22TextureDatabaseRuntime13curParentNameE'
NAMES = (GET_TEXTURE, GET_ENTRY, GET_RW, REGISTER, UNREGISTER, HASH)

def sha(data):
    return hashlib.sha256(data).hexdigest()

class LookupFixture(base.OriginalInstanceFixture):
    def __init__(self, data):
        super().__init__(data)
        self.bank_addresses = [0x6000000 + index * 0x1000 for index in range(4)]
        self.query = 0x6400000
        self.registry_data = 0x6600000
        self.heap = 0x6800000
        self.return_null = False
        self.native_hashes = {}

    def hook(self, u, pc, size, user):
        name = self.syms.get(pc & ~1) or self.ext.get(pc & ~1)
        if name == HASH:
            self.events.append({'boundary': 'Actual-Game-HashString-entry', 'input': self.string(self.arg(0))})
            return
        if name == GET_ENTRY:
            self.events.append({'boundary': 'Actual-Game-GetEntry-entry', 'bankPointer': hex(self.arg(0)), 'name': self.string(self.arg(1))})
            return
        if name == GET_RW:
            pointer, index = self.arg(0), self.arg(1)
            self.events.append({'boundary': 'GetRWTexture-recording-stub-not-loaded', 'bankPointer': hex(pointer), 'entryIndex': index, 'controlledReturnNull': self.return_null})
            self.ret(0 if self.return_null else 0x7001000 + self.bank_addresses.index(pointer) * 0x100 + index)
            return
        if name == 'strlen':
            self.ret(len(self.string(self.arg(0)).encode('ascii')))
            return
        if name == '__aeabi_uidivmod':
            numerator, denominator = self.arg(0), self.arg(1)
            assert denominator > 0
            quotient, remainder = divmod(numerator, denominator)
            self.events.append({'boundary': 'Transparent-ARM-EABI-uint-divmod-model', 'numerator': numerator, 'denominator': denominator, 'quotient': quotient, 'remainder': remainder})
            u.reg_write(self.regs[1], remainder)
            self.ret(quotient)
            return
        if name == 'snprintf':
            destination, capacity = self.arg(0), self.arg(1)
            template = self.string(self.arg(2))
            if self.is64:
                arguments = [self.string(self.arg(index)) for index in (3, 4)]
            else:
                second = struct.unpack('<I', bytes(u.mem_read(u.reg_read(self.sp), 4)))[0]
                arguments = [self.string(self.arg(3)), self.string(second)]
            assert template == '%s_%s'
            encoded = (template % tuple(arguments)).encode('ascii')
            assert 0 < capacity <= 128 and len(encoded) < capacity
            u.mem_write(destination, encoded + b'\0')
            self.events.append({'boundary': 'Bounded-snprintf-model', 'template': template, 'arguments': arguments, 'formattedName': encoded.decode('ascii')})
            self.ret(len(encoded))
            return
        if name in ('memset', '__aeabi_memclr8', '__aeabi_memclr4', '__aeabi_memclr'):
            destination = self.arg(0)
            length = self.arg(2) if name == 'memset' else self.arg(1)
            value = (self.arg(1) & 255) if name == 'memset' else 0
            assert 0 <= length <= 1024
            u.mem_write(destination, bytes([value]) * length)
            self.events.append({'boundary': 'Bounded-memory-fill-model', 'symbol': name, 'bytes': length})
            self.ret(destination)
            return
        if name in ('memmove', 'memcpy', '__aeabi_memmove4', '__aeabi_memcpy4', '__aeabi_memcpy'):
            destination, source, length = self.arg(0), self.arg(1), self.arg(2)
            assert 0 <= length <= 128
            u.mem_write(destination, bytes(u.mem_read(source, length)))
            self.events.append({'boundary': 'Bounded-memory-copy-model', 'symbol': name, 'bytes': length})
            self.ret(destination)
            return
        if name == 'malloc':
            length = self.arg(0)
            assert 0 < length <= 128
            pointer = self.heap
            self.heap += 0x1000
            self.events.append({'boundary': 'Bounded-guest-allocator', 'bytes': length, 'pointer': hex(pointer)})
            self.ret(pointer)
            return
        if name == 'free':
            self.events.append({'boundary': 'Guest-free-recording-stub', 'pointer': hex(self.arg(0))})
            self.ret()
            return
        if name in self.ext.values():
            raise AssertionError('Unexpected external ' + str(name))

    def pointer(self, address, value):
        self.u.mem_write(address, struct.pack(self.pf, value))

    def word(self, address, value):
        self.u.mem_write(address, struct.pack('<I', value))

    def hash_name(self, name):
        self.u.mem_write(self.query, name.encode('ascii') + b'\0')
        result = self.call(self.e.by_name[HASH]['address'], [self.query], 'pure-name-hash')['returnValue'] & 0xffffffff
        if name in self.native_hashes:
            assert result == self.native_hashes[name]
        self.native_hashes[name] = result
        return result

    def prepare(self, banks, order, parent=''):
        entry_stride = 31 if self.is64 else 23
        for bank_index, entries in enumerate(banks):
            bank = self.bank_addresses[bank_index]
            array = 0x6100000 + bank_index * 0x1000
            bucket = 0x6200000 + bank_index * 0x1000
            strings = 0x6300000 + bank_index * 0x1000
            self.u.mem_write(bank, b'\0' * 0x200)
            self.u.mem_write(array, b'\0' * 0x400)
            self.u.mem_write(bucket, struct.pack('<II', 0, len(entries)))
            self.pointer(bank + (0x28 if self.is64 else 0x1c), array)
            self.word(bank + (0x24 if self.is64 else 0x18), len(entries))
            self.pointer(bank + (0x108 if self.is64 else 0xc0), bucket)
            self.word(bank + (0x110 if self.is64 else 0xc4), 1)
            for index, item in enumerate(entries):
                name, flags, alias = item
                target = array + index * entry_stride
                self.word(target + (8 if self.is64 else 4), self.hash_name(name))
                self.u.mem_write(target + (0xe if self.is64 else 0xa), struct.pack('<H', flags))
                if alias is not None:
                    at = strings + index * 128
                    self.u.mem_write(at, alias.encode('ascii') + b'\0')
                    self.pointer(target + (0x17 if self.is64 else 0x13), at)
        registry = self.e.by_name[REGISTRY]['address']
        self.word(registry, 8)
        self.word(registry + 4, len(order))
        self.pointer(registry + 8, self.registry_data)
        self.u.mem_write(self.registry_data, b'\0' * 128)
        for index, bank_index in enumerate(order):
            self.pointer(self.registry_data + index * self.ps, self.bank_addresses[bank_index])
        self.u.mem_write(self.e.by_name[PARENT]['address'], parent.encode('ascii') + b'\0' * (64 - len(parent)))

    def lookup(self, case, banks, order, expected, parent='', query='chrome', null_result=False):
        self.prepare(banks, order, parent)
        self.u.mem_write(self.query, query.encode('ascii') + b'\0')
        self.return_null = null_result
        row = self.call(self.e.by_name[GET_TEXTURE]['address'], [self.query], 'texture-lookup')
        events = [event for event in row['events'] if event['boundary'] == 'GetRWTexture-recording-stub-not-loaded']
        if expected is None:
            assert not events and row['returnValue'] == 0
        else:
            bank, index = expected
            assert len(events) == 1 and int(events[0]['bankPointer'], 16) == self.bank_addresses[bank] and events[0]['entryIndex'] == index
            assert row['returnValue'] == (0 if null_result else 0x7001000 + bank * 0x100 + index)
        row.update({'fixture': case, 'inputBanks': banks, 'registrationOrder': order, 'parentName': parent, 'query': query, 'expectedBankAndEntry': expected, 'controlledGetRWTextureReturnNull': null_result})
        return row

    def registry_snapshot(self):
        registry = self.e.by_name[REGISTRY]['address']
        count = struct.unpack('<I', bytes(self.u.mem_read(registry + 4, 4)))[0]
        pointer = struct.unpack(self.pf, bytes(self.u.mem_read(registry + 8, self.ps)))[0]
        values = [struct.unpack(self.pf, bytes(self.u.mem_read(pointer + index * self.ps, self.ps)))[0] for index in range(count)]
        return values

    def register_cases(self):
        self.prepare([[('chrome', 0, None)]] * 3, [])
        registry = self.e.by_name[REGISTRY]['address']
        self.word(registry, 0)
        self.pointer(registry + 8, 0)
        rows = []
        operations = [(REGISTER, 0, [0]), (REGISTER, 1, [0, 1]), (REGISTER, 0, [0, 1]), (REGISTER, 2, [0, 1, 2]), (UNREGISTER, 1, [0, 2]), (UNREGISTER, 3, [0, 2]), (REGISTER, 1, [0, 2, 1]), (UNREGISTER, 0, [2, 1])]
        for name, bank, expected in operations:
            row = self.call(self.e.by_name[name]['address'], [self.bank_addresses[bank]], 'registry-operation')
            pointers = self.registry_snapshot()
            assert pointers == [self.bank_addresses[index] for index in expected]
            row.update({'operation': name, 'inputBank': bank, 'registryBankOrderAfter': expected})
            rows.append(row)
        return rows

def run(data):
    fixture = LookupFixture(data)
    hit = [('chrome', 0, None)]
    miss = [('envmap', 0, None)]
    parent_request = [('chrome', 2, None)]
    variant = [('chrome_parent', 0, None)]
    alias = [('chrome', 4, 'envmap'), ('envmap', 0, None)]
    cases = [
        ('all-match-last-wins', [hit, hit, hit], [0, 1, 2], (2, 0), '', 'chrome', False),
        ('first-two-match', [hit, hit, miss], [0, 1, 2], (1, 0), '', 'chrome', False),
        ('first-only-match', [hit, miss, miss], [0, 1, 2], (0, 0), '', 'chrome', False),
        ('no-match', [miss, miss, miss], [0, 1, 2], None, '', 'chrome', False),
        ('reordered-all-match', [hit, hit, hit], [2, 0, 1], (1, 0), '', 'chrome', False),
        ('last-load-null-no-earlier-fallback', [hit, hit, hit], [0, 1, 2], (2, 0), '', 'chrome', True),
        ('parent-variant-overrides-normal', [variant, parent_request, hit], [0, 1, 2], (0, 0), 'parent', 'chrome', False),
        ('parent-without-variant-keeps-normal', [hit, parent_request, hit], [0, 1, 2], (2, 0), 'parent', 'chrome', False),
        ('empty-parent-skips-variant-search', [hit, parent_request, hit], [0, 1, 2], (2, 0), '', 'chrome', False),
        ('one-hop-alias', [alias, miss, miss], [0, 1, 2], (0, 1), '', 'chrome', False),
        ('case-sensitive-hash-miss', [hit, hit, hit], [0, 1, 2], None, '', 'Chrome', False),
        ('empty-registry', [hit, hit, hit], [], None, '', 'chrome', False)
    ]
    rows = [fixture.lookup(*case) for case in cases]
    registry = fixture.register_cases()
    return rows, registry, fixture.native_hashes

def main():
    result = {'schema': 'rrp-native-bank-lookup-order-finite-v2', 'createdUTC': datetime.now(timezone.utc).isoformat(), 'status': 'passed', 'AndroidGameOrRealBankOrGLExecuted': False, 'ABIs': {}}
    with zipfile.ZipFile(chain.WS / 'outputs/RUSSIA-RP-2.4.3.apk') as apk:
        for abi, expected in chain.capture.PINS.items():
            data = apk.read('lib/' + abi + '/libGame.so')
            assert sha(data) == expected
            lookups, registry, hashes = run(data)
            elf, static = chain.base.inventory(data, NAMES)
            for item in static['functions'].values():
                for call in item['calls']:
                    call.pop('precedingInstructions', None)
            destination = OUT / ('lookup-' + abi + '-v2.json')
            record = {'GameSHA256': expected, 'lookupCases': lookups, 'registryOperationCases': registry, 'actualNativeStringHashes': hashes, 'staticFunctions': static}
            encoded = (json.dumps(record, indent=2) + '\n').encode('utf8')
            if destination.exists():
                assert destination.read_bytes() == encoded
            else:
                destination.write_bytes(encoded)
            result['ABIs'][abi] = {'GameSHA256': expected, 'lookupCases': len(lookups), 'registryOperationCases': len(registry), 'report': {'path': destination.relative_to(chain.WS).as_posix(), 'bytes': destination.stat().st_size, 'sha256': sha(destination.read_bytes())}}
            print(json.dumps({'abi': abi, 'lookupCases': len(lookups), 'registryOperations': len(registry), 'bytes': destination.stat().st_size}), flush=True)
    result['findings'] = ['Under original Game self bindings and a controlled valid registered array, GetTexture scans all banks in increasing array order and retains the last successful entry lookup. It invokes GetRWTexture only for that selected bank.', 'A null GetRWTexture result from the selected last match does not cause this function to load an earlier matching bank.', 'An entry flag bit1 seen in any matching base entry, together with nonempty curParentName, enables a second search for name_parent. A match in that second pass overrides the retained base-name result, again retaining the last successful variant match.', 'Register appends a previously absent exact bank pointer; registering the same pointer is a no-op and does not promote it. Unregister removes an exact pointer and preserves the remaining order.', 'The tested native hash lookup is case-sensitive and supports the tested one-hop alias flag bit2. These are numeric hash table fixtures, not proof of actual material lookup or every name/collision policy.']
    result['limits'] = ['Synthetic valid bank hash tables and registry pointers; actual phone bank registration order, current namespace bindings, physical extras and per-entry metadata are not observed.', 'GetRWTexture is a recording boundary; no actual texture loading, RLE, raster, queue, GPU or nested MatFX lookup occurs.', 'Actual Game HashString instructions execute with bounded strlen; ARM32 uint divmod is an explicitly recorded ARM EABI arithmetic model, snprintf and memory/allocator calls are bounded transparent models.', 'Only the listed valid alias/parent/name cases are exercised; alias cycles, malformed tables and all possible flags are not tested.', 'The proven order is for the registered array, not the loaded array or CFG textual order. Do not equate loading a bank with registration or successful material resolution.']
    result['dependencies'] = [{'path': path.relative_to(chain.WS).as_posix(), 'sha256': sha(path.read_bytes())} for path in (Path(__file__), OUT.parent / 'probe_resolution.py')]
    destination = OUT / 'proof-v2.json'
    assert not destination.exists()
    destination.write_text(json.dumps(result, indent=2) + '\n', encoding='utf8')
    print(json.dumps({'bytes': destination.stat().st_size, 'sha256': sha(destination.read_bytes())}), flush=True)

if __name__ == '__main__':
    main()
