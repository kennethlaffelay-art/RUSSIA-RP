"""Bounded ownership transitions around already-loaded synthetic database textures.
No real textures, GL, raster destruction, plugin cleanup, free callbacks or Android hooks run.
"""
from pathlib import Path
from datetime import datetime, timezone
import hashlib, importlib.util, json, struct, sys, zipfile
sys.dont_write_bytecode = True
OUT = Path(__file__).resolve().parent
spec = importlib.util.spec_from_file_location('rrp_ownership_lookup_base', OUT.parent / 'native-hook-orchestration/getentry-lookup/probe_lookup.py')
lookup = importlib.util.module_from_spec(spec)
spec.loader.exec_module(lookup)
chain = lookup.chain
registration = lookup.base.base
READ = '_Z13RwTextureReadPKcS0_'
DESTROY = '_Z16RwTextureDestroyP9RwTexture'
ANNIHILATE = '_Z17TextureAnnihilateP9RwTexture'
HOLDER_DESTROY = '_Z14DestroyTextureRP9RwTexture'
UNLOAD = '_ZN22TextureDatabaseRuntime21CanUnloadTextureEntryEP20TextureDatabaseEntry'
CREATE = '_Z15RwTextureCreateP8RwRaster'
PLUGIN = '_Z29_rwPluginRegistryDeInitObjectPK16RwPluginRegistryPv'
GAME_NAMES = (lookup.GET_RW, lookup.GET_TEXTURE, READ, DESTROY, ANNIHILATE, HOLDER_DESTROY, UNLOAD, CREATE, '_ZN20TextureDatabaseEntry12LoadInstanceERK23TextureListingContainer')

def sha(data):
    return hashlib.sha256(data).hexdigest()

class OwnershipFixture(lookup.LookupFixture):
    def __init__(self, data):
        super().__init__(data)
        self.texture, self.raster, self.holder = 0x6700000, 0x6710000, 0x6720000
        self.entry = 0x6100000
        self.ref_offset = 0x64 if self.is64 else 0x54
        self.stream_offset = 0xc if self.is64 else 8
        self.back_offset = 0x38 if self.is64 else 0x2c
        self.queue = 0x6630000
        self.qcount = 0xdc if self.is64 else 0xa0
        self.qpointer = 0xe0 if self.is64 else 0xa4
        self.qcapacity = 0xd8 if self.is64 else 0x9c

    def hook(self, u, pc, size, user):
        name = self.syms.get(pc & ~1) or self.ext.get(pc & ~1)
        if name == lookup.GET_RW:
            self.events.append({'boundary': 'Actual-Game-GetRWTexture-entry', 'bankPointer': hex(self.arg(0)), 'entryIndex': self.arg(1) & 0xffffffff})
            return
        if name == UNLOAD:
            self.events.append({'boundary': 'Actual-Game-CanUnloadTextureEntry-entry', 'entryPointer': hex(self.arg(0))})
            return
        if name == PLUGIN:
            self.events.append({'boundary': 'Stopped-before-plugin-deinitialization-and-cleanup', 'texturePointer': hex(self.arg(1)), 'refCountAtBoundary': self.refcount()})
            self.stopreason = 'Cleanup boundary captured; no plugin/raster/free work executed'
            u.emu_stop()
            return
        if name == '_Z15RwRasterDestroyP8RwRaster':
            raise AssertionError('Raster destruction must not execute')
        super().hook(u, pc, size, user)

    def refcount(self):
        return struct.unpack('<I', bytes(self.u.mem_read(self.texture + self.ref_offset, 4)))[0]

    def setup_texture(self, count=1, state=3, database=True, queued=False):
        self.prepare([[('chrome', 0, None)]], [0])
        self.u.mem_write(self.texture, b'\0' * 0x100)
        self.u.mem_write(self.raster, b'\0' * 0x100)
        self.pointer(self.entry + (0x17 if self.is64 else 0x13), self.texture)
        self.u.mem_write(self.entry + self.stream_offset, struct.pack('<H', state << 12))
        self.pointer(self.texture, self.raster)
        self.word(self.texture + self.ref_offset, count)
        self.pointer(self.raster + self.back_offset, self.entry if database else 0)
        self.pointer(self.holder, self.texture)
        self.u.mem_write(self.query, b'chrome\0')
        self.u.mem_write(0x6730000, b'\0')
        loaded = self.e.by_name['_ZN22TextureDatabaseRuntime6loadedE']['address']
        self.word(loaded, 4)
        self.word(loaded + 4, 1)
        self.pointer(loaded + 8, 0x6620000)
        self.pointer(0x6620000, self.bank_addresses[0])
        self.word(self.bank_addresses[0] + self.qcapacity, 4)
        self.word(self.bank_addresses[0] + self.qcount, 1 if queued else 0)
        self.pointer(self.bank_addresses[0] + self.qpointer, self.queue)
        self.u.mem_write(self.queue, b'\0' * 32)

    def snapshot(self):
        state = struct.unpack('<H', bytes(self.u.mem_read(self.entry + self.stream_offset, 2)))[0]
        count = struct.unpack('<I', bytes(self.u.mem_read(self.bank_addresses[0] + self.qcount, 4)))[0]
        return {'refCount': self.refcount(), 'entryStreamingFlagsHex': hex(state), 'entryTexturePointer': hex(struct.unpack(self.pf, bytes(self.u.mem_read(self.entry + (0x17 if self.is64 else 0x13), self.ps)))[0]), 'callerHolderPointer': hex(struct.unpack(self.pf, bytes(self.u.mem_read(self.holder, self.ps)))[0]), 'queueEntryIndices': list(struct.unpack('<' + 'I' * count, bytes(self.u.mem_read(self.queue, count * 4)))) if count else []}

    def step(self, name, args):
        before = self.snapshot()
        row = self.call(self.e.by_name[name]['address'], args, 'ownership-' + name)
        row['function'] = name
        row['before'] = before
        row['after'] = self.snapshot()
        return row

    def run(self):
        rows = []
        for label, name, args in (('GetRWTexture-borrowed-pointer', lookup.GET_RW, [self.bank_addresses[0], 0]), ('GetTexture-borrowed-pointer', lookup.GET_TEXTURE, [self.query]), ('RwTextureRead-acquires-reference', READ, [self.query, 0x6730000])):
            self.setup_texture()
            step = self.step(name, args)
            assert step['returnValue'] == self.texture and self.refcount() == (2 if name == READ else 1)
            rows.append({'fixture': label, 'steps': [step]})
        self.setup_texture()
        steps = [self.step(READ, [self.query, 0x6730000]), self.step(READ, [self.query, 0x6730000]), self.step(DESTROY, [self.texture]), self.step(DESTROY, [self.texture])]
        assert [step['after']['refCount'] for step in steps] == [2, 3, 2, 1]
        assert steps[-1]['after']['entryStreamingFlagsHex'] == '0x5000' and steps[-1]['after']['queueEntryIndices'] == [0]
        rows.append({'fixture': 'two-acquires-and-balanced-releases', 'steps': steps})
        self.setup_texture()
        step = self.step(DESTROY, [self.texture])
        assert self.refcount() == 1 and step['after']['queueEntryIndices'] == [0] and step['stopped'] == 'Sentinel return'
        rows.append({'fixture': 'DB-baseline-release-retains-one-and-queues-entry', 'steps': [step]})
        self.setup_texture(count=2, database=False)
        step = self.step(DESTROY, [self.texture])
        assert self.refcount() == 1 and not any(event['boundary'] == 'Actual-Game-CanUnloadTextureEntry-entry' for event in step['events'])
        rows.append({'fixture': 'ordinary-nonfinal-release', 'steps': [step]})
        self.setup_texture(count=1, database=False)
        step = self.step(DESTROY, [self.texture])
        assert step['stopped'].startswith('Cleanup boundary') and self.refcount() == 1
        rows.append({'fixture': 'ordinary-final-release-stops-at-cleanup-boundary', 'steps': [step]})
        self.setup_texture(count=2)
        step = self.step(ANNIHILATE, [self.texture])
        assert step['stopped'].startswith('Cleanup boundary') and self.refcount() == 3
        rows.append({'fixture': 'Annihilate-not-a-normal-reference-release', 'steps': [step]})
        self.setup_texture(count=2)
        step = self.step(HOLDER_DESTROY, [self.holder])
        assert self.refcount() == 1 and step['after']['callerHolderPointer'] == '0x0' and step['after']['entryTexturePointer'] == hex(self.texture)
        rows.append({'fixture': 'DestroyTexture-clears-caller-holder-only', 'steps': [step]})
        self.setup_texture(state=5, queued=True)
        step = self.step(lookup.GET_RW, [self.bank_addresses[0], 0])
        assert self.refcount() == 1 and step['returnValue'] == self.texture and step['after']['queueEntryIndices'] == []
        rows.append({'fixture': 'loaded-state5-GetRWTexture-removes-queued-index', 'steps': [step]})
        self.setup_texture()
        step = self.step(lookup.GET_RW, [self.bank_addresses[0], 0xffffffff])
        assert step['returnValue'] == 0 and self.refcount() == 1
        rows.append({'fixture': 'minus1-entry-index-returns-null', 'steps': [step]})
        return rows

class MPRouterFixture(registration.Fixture):
    def __init__(self, data, targets):
        super().__init__(data)
        self.targets = {self.gamebase + (address & ~1): name for name, address in targets.items()}

    def hook(self, u, pc, size, user):
        target = self.targets.get(pc & ~1)
        if target:
            count = 2 if target == READ else 1
            self.events.append({'boundary': 'Original-Game-proxy-target-not-executed', 'symbol': target, 'relativeTarget': hex((pc & ~1) - self.gamebase), 'arguments': [self.arg(index) for index in range(count)]})
            self.stopreason = 'Captured original Game proxy boundary'
            u.emu_stop()
            return
        name = self.ext.get(pc & ~1)
        if name:
            raise AssertionError('Unexpected external ' + name)

    def run(self):
        rows = []
        for name, args in ((READ, [0x6000000, 0x6010000]), (ANNIHILATE, [0x6020000])):
            row = self.call(self.e.by_name[name]['address'], args, 'MP-proxy')
            assert len(row['events']) == 1 and row['events'][0]['symbol'] == name and row['events'][0]['arguments'] == args
            rows.append(row)
        return rows

def main():
    result = {'schema': 'rrp-native-texture-ownership-bounded-v1', 'createdUTC': datetime.now(timezone.utc).isoformat(), 'status': 'passed', 'AndroidRealTexturesOrGLExecuted': False, 'PluginDeinitializationRasterDestructionOrFreeExecuted': False, 'ABIs': {}}
    with zipfile.ZipFile(chain.WS / 'outputs/RUSSIA-RP-2.4.3.apk') as apk:
        for abi, expected in chain.capture.PINS.items():
            game = apk.read('lib/' + abi + '/libGame.so')
            multiplayer = apk.read('lib/' + abi + '/libmultiplayer.so')
            mp_expected = registration.base.base.MPPINS[abi]
            assert sha(game) == expected and sha(multiplayer) == mp_expected
            fixture = OwnershipFixture(game)
            cases = fixture.run()
            targets = {name: fixture.e.by_name[name]['address'] for name in (READ, ANNIHILATE)}
            proxies = MPRouterFixture(multiplayer, targets).run()
            _, game_static = chain.base.inventory(game, GAME_NAMES)
            _, mp_static = chain.base.inventory(multiplayer, [READ, ANNIHILATE])
            for static in (game_static, mp_static):
                for item in static['functions'].values():
                    for call in item['calls']:
                        call.pop('precedingInstructions', None)
            body = {'GameSHA256': expected, 'MPSHA256': mp_expected, 'fixtureCases': cases, 'MPProxyCases': proxies, 'offsets': {'textureRefCount': hex(fixture.ref_offset), 'rasterDatabaseEntryBackPointer': hex(fixture.back_offset), 'entryStreamingFlags': hex(fixture.stream_offset), 'entryLookupFlagsAreDifferent': '0x0e' if fixture.is64 else '0x0a'}, 'GameStatic': game_static, 'MPStatic': mp_static}
            destination = OUT / ('ownership-' + abi + '-v1.json')
            assert not destination.exists()
            destination.write_text(json.dumps(body, indent=2) + '\n', encoding='utf8')
            result['ABIs'][abi] = {'GameSHA256': expected, 'MPSHA256': mp_expected, 'fixtures': len(cases), 'nativeMethodSteps': sum(len(case['steps']) for case in cases), 'MPProxyFixtures': len(proxies), 'report': {'path': destination.relative_to(chain.WS).as_posix(), 'bytes': destination.stat().st_size, 'sha256': sha(destination.read_bytes())}}
            print(json.dumps({'abi': abi, 'fixtures': len(cases), 'methodSteps': sum(len(case['steps']) for case in cases), 'MPProxies': len(proxies), 'bytes': destination.stat().st_size}), flush=True)
    result['findings'] = ['On the tested already-loaded paths, actual Game GetRWTexture and GetTexture return the database texture pointer without adding a reference. Actual RwTextureRead adds one reference after a non-null texture lookup.', 'Balanced two Read/two Destroy steps move count1→2→3→2→1. The last database release invokes actual CanUnloadTextureEntry, changes tested streaming state3→5 and queues the entry index; database baseline count1 remains.', 'Destroy from database baseline1 restores/retains1 and queues the valid owning entry rather than entering ordinary cleanup. Ordinary final release enters plugin cleanup; the probe stops before its body.', 'TextureAnnihilate enters cleanup independently of the normal final-reference guard; its tested count2 becomes3 before the plugin boundary. It is not interchangeable with normal reference release.', 'DestroyTexture(reference-to-pointer) clears that caller holder after actual Destroy returns, while the database entry retains its own pointer and baseline reference.', 'MP Read and Annihilate proxies route to the exact packaged Game method offsets. Actual loaded base and callback invocation remain unobserved.']
    result['limits'] = ['Synthetic valid objects, loaded/registered arrays and state fields under original Game self bindings; no real texture database or physical object is loaded.', 'Cleanup probes stop at plugin-deinitialization entry; no plugin destruction, raster destruction, texture pool free, GPU object deletion or complete lifetime is proved.', 'Only the listed already-loaded pointer and state cases are tested. Missing-payload load branches, all streaming transitions, concurrency, scene unload and device memory pressure remain unproved.', 'Lookup hash/string/memory models are inherited transparently from the sealed GetEntry refinement; no ownership of actual application callers is inferred merely from function names.', 'Streaming flags and lookup alias/parent flags occupy different fields and must not be conflated.']
    result['dependencies'] = [{'path': path.relative_to(chain.WS).as_posix(), 'sha256': sha(path.read_bytes())} for path in (Path(__file__), OUT.parent / 'native-hook-orchestration/getentry-lookup/probe_lookup.py')]
    destination = OUT / 'proof-v1.json'
    assert not destination.exists()
    destination.write_text(json.dumps(result, indent=2) + '\n', encoding='utf8')
    print(json.dumps({'bytes': destination.stat().st_size, 'sha256': sha(destination.read_bytes())}), flush=True)

if __name__ == '__main__':
    main()
