"""Finite VM proof of unchanged Game texture producer/queue/consumer boundaries.

No native library is loaded into a host or Android process. This imports existing
project ELF/Unicorn helpers by source path, without copying their implementations.
Only this directory receives reports. GL, allocation, wrap/mip-mode and Flush are
explicit recorded stubs. Actual UploadMip is never replaced with an upload stub.
"""
from pathlib import Path
from datetime import datetime, timezone
import hashlib, importlib.util, json, struct, sys, zipfile
sys.dont_write_bytecode = True
OUT = Path(__file__).resolve().parent
WS = OUT.parents[4]
ASSETS = WS / 'work/engine-upgrade-20261208/assets'
sys.path.insert(0, str(ASSETS))


def load(name, path):
    s = importlib.util.spec_from_file_location(name, path)
    m = importlib.util.module_from_spec(s)
    s.loader.exec_module(m)
    return m


capture = load('rrp_chain_mip_capture', ASSETS / 'capture_native_mips.py')
base_path = WS / 'work/engine-upgrade-20261208/lighting/world-boundary-research/audit_boundary.py'
base = load('rrp_chain_inventory', base_path)
from unicorn import UC_HOOK_CODE
from unicorn.arm64_const import *
from unicorn.arm_const import *

CREATE = '_ZNK23TextureListingContainer12CreateRasterERK20TextureDatabaseEntry'
FACTORY = '_ZN9RQTexture6CreateE15RQTextureFormatjjb'
UPLOAD = '_ZN10ES2Texture9UploadMipEjPKv'
CONSUMER = '_Z23RQ_Command_rqTextureMipRPc'
RQ_SIZE = '_ZNK9RQTexture10GetMipSizeEj'
GET_FORMAT = '_ZNK14TextureListing11GetRQFormatEv'
WRAPPED = '_Z30wrapped_glCompressedTexImage2DjijiiiPKv'
NAMES = [CREATE, FACTORY, UPLOAD, CONSUMER, RQ_SIZE, GET_FORMAT,
         '_ZNK14TextureListing10GetMipSizeEj', '_ZNK14TextureListing11GetMipCountEv',
         '_ZN11RenderQueue5FlushEv', '_ZN11RenderQueue7ProcessEv',
         '_ZN11RenderQueue4InitEjjb']


def sha(b):
    return hashlib.sha256(b).hexdigest()


def finish_absolute_relocations(u, e, data):
    # The old stub-vtable harness did not need these. Real ES2Texture virtual
    # dispatch requires exported function ABS relocations, not invented slots.
    applied = []
    for sec in e.sections:
        if e.bits == 64 and sec['type'] == 4:
            for off in range(sec['offset'], sec['offset'] + sec['size'], 24):
                dest, info, addend = struct.unpack_from('<QQq', data, off)
                if (info & 0xffffffff) != 257:  # R_AARCH64_ABS64, B=0
                    continue
                symbol = e.symbols[info >> 32]
                target = symbol['address'] if symbol['section'] else 0x1000000 + 16 * (info >> 32)
                u.mem_write(dest, struct.pack('<Q', target + addend))
                applied.append({'destination': hex(dest), 'symbol': symbol['name'], 'target': hex(target + addend), 'relocation': 'R_AARCH64_ABS64'})
        elif e.bits == 32 and sec['type'] == 9:
            for off in range(sec['offset'], sec['offset'] + sec['size'], 8):
                dest, info = struct.unpack_from('<II', data, off)
                if (info & 255) != 2:  # R_ARM_ABS32, B=0
                    continue
                symbol = e.symbols[info >> 8]
                addend = struct.unpack('<I', bytes(u.mem_read(dest, 4)))[0]
                target = symbol['address'] if symbol['section'] else 0x1000000 + 16 * (info >> 8)
                u.mem_write(dest, struct.pack('<I', (target + addend) & 0xffffffff))
                applied.append({'destination': hex(dest), 'symbol': symbol['name'], 'target': hex((target + addend) & 0xffffffff), 'relocation': 'R_ARM_ABS32'})
    return applied


class Probe:
    def __init__(self, data, e, u):
        self.data, self.e, self.u = data, e, u
        self.is64 = e.bits == 64
        self.ptr = 8 if self.is64 else 4
        self.pfmt = '<Q' if self.is64 else '<I'
        self.regs = tuple(range(UC_ARM64_REG_X0, UC_ARM64_REG_X0 + 8)) if self.is64 else (UC_ARM_REG_R0, UC_ARM_REG_R1, UC_ARM_REG_R2, UC_ARM_REG_R3)
        self.lr, self.pc, self.sp = (UC_ARM64_REG_X30, UC_ARM64_REG_PC, UC_ARM64_REG_SP) if self.is64 else (UC_ARM_REG_LR, UC_ARM_REG_PC, UC_ARM_REG_SP)
        self.queue, self.buf, self.payload, self.texture, self.raster = 0x3000000, 0x3100000, 0x2400000, 0x2800000, 0x2200000
        self.endoff, self.puboff, self.pendoff, self.modeoff = (0x400, 0x418, 0x420, 0x3e8) if self.is64 else (0x264, 0x270, 0x274, 0x258)
        self.uploads, self.events = [], []
        self.pending = None
        self.pressure = False
        self.phase = 'producer'
        self.consumer_events = []
        self.stop_at_atc = False
        self.symbols = {r['address'] & ~1: r['name'] for r in e.symbols if r['section'] and r['type'] == 2 and r['size']}
        self.external = {0x1000000 + 16 * i: r['name'] for i, r in enumerate(e.symbols) if not r['section'] and r['name']}
        self.allowed = [(r['address'] & ~1, (r['address'] & ~1) + r['size']) for r in e.symbols if r['name'] in NAMES or ('RQTexture' in r['name'] and r['type'] == 2)]
        self.plt = next(r for r in e.sections if r['name'] == '.plt')
        self.handle = u.hook_add(UC_HOOK_CODE, self.hook)

    def pget(self, address):
        return struct.unpack(self.pfmt, bytes(self.u.mem_read(address, self.ptr)))[0]

    def pput(self, address, value):
        self.u.mem_write(address, struct.pack(self.pfmt, value))

    def arg(self, i):
        if i < len(self.regs):
            return self.u.reg_read(self.regs[i])
        return struct.unpack(self.pfmt, bytes(self.u.mem_read(self.u.reg_read(self.sp) + self.ptr * (i - len(self.regs)), self.ptr)))[0]

    def ret(self, value=None):
        if value is not None:
            self.u.reg_write(self.regs[0], value)
        self.u.reg_write(self.pc, self.u.reg_read(self.lr))

    def call(self, name, args, limit=500000):
        self.u.reg_write(self.sp, 0x4000000)
        for i, a in enumerate(args):
            self.u.reg_write(self.regs[i], a)
        self.u.reg_write(self.lr, 0x7000000)
        self.u.emu_start(self.e.by_name[name]['address'], 0x7000000, count=limit)
        pc = self.u.reg_read(self.pc)
        if not self.stop_at_atc:
            assert pc == 0x7000000, (name, hex(pc), 'instruction budget reached')
        return self.u.reg_read(self.regs[0])

    def setup(self):
        self.u.mem_write(self.queue, b'\0' * 0x1000)
        self.pput(self.e.by_name['renderQueue']['address'], self.queue)
        self.pput(self.queue + self.endoff, self.buf + 0x700000)
        self.pput(self.queue + self.puboff, self.buf)
        self.pput(self.queue + self.pendoff, self.buf)
        self.u.mem_write(self.queue + self.modeoff, b'\1\0')
        self.u.mem_write(self.raster, b'\0' * 0x200)
        self.u.mem_write(self.texture, b'\0' * 0x100)
        self.u.mem_write(self.e.by_name['RasterExtOffset']['address'], struct.pack('<I', 0x100))

    def complete_upload(self):
        row = self.pending
        if row is None:
            return
        start = row['queueCommandStart']
        body = start + 4
        code = struct.unpack('<I', bytes(self.u.mem_read(start, 4)))[0]
        obj = self.pget(body)
        level, n, marker = struct.unpack('<III', bytes(self.u.mem_read(body + self.ptr, 12)))
        content = (body + self.ptr + 12 + self.ptr - 1) & ~(self.ptr - 1)
        pointer = content if marker else self.pget(content)
        assert code == 0x16 and obj == self.texture and level == row['level'] and n == row['size']
        got = bytes(self.u.mem_read(pointer, n))
        assert sha(got) == row['sourceSHA256']
        row.update(queueCopied=bool(marker), queuePayloadPointer=pointer, queuePayloadSHA256=sha(got), queueFlag=marker, queueCommandEnd=self.pget(self.queue + self.pendoff), sourceUnchanged=sha(bytes(self.u.mem_read(row['sourcePointer'], n))) == row['sourceSHA256'])
        self.uploads.append(row)
        self.pending = None

    def hook(self, u, pc, size, user):
        pc &= ~1
        if self.pending and pc == self.pending['returnPC']:
            self.complete_upload()
        name = self.symbols.get(pc) or self.external.get(pc)
        if name == '_Z14RwRasterCreateiiii':
            self.events.append({'stub': name, 'args': [self.arg(i) for i in range(4)]})
            self.ret(self.raster)
        elif name in ('_Znwm', '_Znwj'):
            assert self.arg(0) <= 0x100
            self.events.append({'stub': name, 'bytes': self.arg(0)})
            self.ret(self.texture)
        elif name and name.startswith('_ZN9RQTexture') and any(v in name for v in ('SetWrap', 'SetMipMode')):
            self.events.append({'stub': name, 'args': [self.arg(i) for i in range(3)]})
            self.ret()
        elif name in ('memcpy', '__aeabi_memcpy'):
            dest, src, n = [self.arg(i) for i in range(3)]
            assert 0 < n <= 1024**2
            self.u.mem_write(dest, bytes(self.u.mem_read(src, n)))
            self.events.append({'stub': name, 'bytes': n, 'destination': dest, 'source': src})
            self.ret(dest)
        elif name == '_ZN11RenderQueue5FlushEv':
            self.events.append({'stub': name, 'reason': 'Finite recorded boundary: no threads, synchronization, drain or GL work simulated.'})
            self.ret()
        elif name == UPLOAD and self.phase == 'producer':
            level, pointer = self.arg(1), self.arg(2)
            n = self.sizes[level]
            assert self.payload <= pointer and pointer + n <= self.payload + self.raw_size
            if self.pressure:
                self.pput(self.queue + self.endoff, self.pget(self.queue + self.puboff) + 8)
            self.pending = {'level': level, 'sourcePointer': pointer, 'payloadOffset': pointer - self.payload, 'size': n, 'sourceSHA256': sha(bytes(u.mem_read(pointer, n))), 'queueCommandStart': self.pget(self.queue + self.pendoff), 'returnPC': u.reg_read(self.lr) & ~1}
        elif name and name.startswith('gl'):
            args = [self.arg(i) for i in range(9 if name == 'glTexImage2D' else 8 if name == 'glCompressedTexImage2D' else 2)]
            pointer = args[8] if name == 'glTexImage2D' else args[7] if name == 'glCompressedTexImage2D' else None
            row = {'boundary': name, 'args': args}
            if pointer is not None:
                row.update(payloadPointer=pointer, inputBytes=self.consumer_size, payloadSHA256=sha(bytes(u.mem_read(pointer, self.consumer_size))))
            self.consumer_events.append(row)
            self.ret()
        elif name == WRAPPED:
            args = [self.arg(i) for i in range(7)]
            self.consumer_events.append({'boundary': name, 'args': args, 'payloadSHA256': sha(bytes(u.mem_read(args[6], self.consumer_size))), 'wrapperExecutedByThisProbe': False})
            self.ret()
        elif name and name.startswith('_Z') and 'ATCConvertFromDXT' in name:
            self.consumer_events.append({'boundary': name, 'args': [self.arg(i) for i in range(3)], 'payloadSHA256': sha(bytes(u.mem_read(self.arg(2), self.consumer_size))), 'conversionExecutedByThisProbe': False})
            self.stop_at_atc = True
            u.emu_stop()
        elif self.external.get(pc):
            raise RuntimeError('Unexpected external call: ' + name)
        elif self.plt['address'] <= pc < self.plt['address'] + self.plt['size']:
            pass
        elif pc == 0x7000000:
            pass
        elif not any(a <= pc < b for a, b in self.allowed):
            raise RuntimeError(f'Unexpected function path {pc:#x} {name}')

    def producer(self, record, pressure=False):
        parsed = capture.m.parse_record(record)
        self.setup()
        self.uploads, self.events, self.pending = [], [], None
        self.phase, self.pressure = 'producer', pressure
        self.sizes, self.raw_size = parsed['sizes'], len(parsed['raw'])
        self.u.mem_write(self.payload, parsed['raw'])
        container, entry = 0x2000000, 0x2100000
        self.u.mem_write(container, record[:8] + struct.pack(self.pfmt, self.payload))
        self.u.mem_write(entry, b'\0' * 64)
        self.u.mem_write(entry + (0xc if self.is64 else 8), struct.pack('<H', 2))
        self.u.mem_write(entry + (0x13 if self.is64 else 0xf), struct.pack('<HH', parsed['width'], parsed['height']))
        self.call(CREATE, [container, entry])
        self.complete_upload()
        vt = self.pget(self.texture)
        upload_slot = self.pget(vt + (0x28 if self.is64 else 0x14))
        assert upload_slot == self.e.by_name[UPLOAD]['address']
        assert len(self.uploads) == len(parsed['sizes'])
        assert all(r['queueCopied'] != pressure and r['sourceUnchanged'] for r in self.uploads)
        if not pressure:
            intervals = sorted((r['queuePayloadPointer'], r['queuePayloadPointer'] + r['size']) for r in self.uploads)
            assert all(a[1] <= b[0] for a, b in zip(intervals, intervals[1:]))
        rqfmt = struct.unpack('<I', bytes(self.u.mem_read(self.texture + (0x14 if self.is64 else 0x10), 4)))[0]
        return {'RQFormat': rqfmt, 'vtable': hex(vt), 'actualVirtualUploadSlot': hex(upload_slot), 'pressureForced': pressure, 'uploads': self.uploads, 'stubs': self.events, 'queueCopiesDisjoint': not pressure, 'sourceAllUnchangedAtQueueBoundary': True}

    def consumer(self, row, caps):
        self.phase = 'consumer'
        self.consumer_events, self.stop_at_atc = [], False
        self.consumer_size = row['size']
        self.u.mem_write(self.e.by_name['RQCaps']['address'], b'\0' * 16)
        self.u.mem_write(self.e.by_name['RQCaps']['address'] + 3, bytes(caps))
        ref = 0x2300000
        self.pput(ref, row['queueCommandStart'] + 4)
        before = sha(bytes(self.u.mem_read(row['queuePayloadPointer'], row['size'])))
        self.call(CONSUMER, [ref])
        after = sha(bytes(self.u.mem_read(row['queuePayloadPointer'], row['size'])))
        for event in self.consumer_events:
            if 'payloadSHA256' in event:
                assert event['payloadSHA256'] == before, ('Consumer payload mismatch', event)
            if event['boundary'] == 'glTexImage2D':
                assert event['args'][8] == row['queuePayloadPointer']
            elif event['boundary'] == 'glCompressedTexImage2D':
                assert event['args'][7] == row['queuePayloadPointer'] and event['args'][6] == row['size']
            elif event['boundary'] == WRAPPED:
                assert event['args'][6] == row['queuePayloadPointer'] and event['args'][5] == row['size']
        return {'capsDXT': caps[0], 'capsATC': caps[1], 'level': row['level'], 'queuedPayloadPointer': row['queuePayloadPointer'], 'beforeSHA256': before, 'afterSHA256': after, 'commandsReadPointer': self.pget(ref), 'stoppedAtATCConversionBoundary': self.stop_at_atc, 'events': self.consumer_events}


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    samples_path = OUT.parent / 'native-format-samples.json'
    samples = json.loads(samples_path.read_text('utf8'))
    selected = ['new-0x83f0', 'baseline-0x83f0', 'baseline-0x83f3', 'new-0x8363']
    records_by_name = {}
    for label in selected:
        row = samples['samples'][label]
        with (WS / row['path']).open('rb') as f:
            f.seek(row['recordOffset'])
            record = f.read(row['recordBytes'])
        assert sha(record) == row['recordSHA256']
        records_by_name[label] = record
    result = {'schema': 'rrp-native-texture-upload-chain-v2', 'createdUTC': datetime.now(timezone.utc).isoformat(), 'readOnlySourceAssets': True, 'APK': 'outputs/RUSSIA-RP-2.4.3.apk', 'GLDriverOrAndroidGameExecuted': False, 'nativeInstructionVM': True, 'wholeRenderQueueThreadingOrFlushExecuted': False, 'supersedes': {'path': 'proof-v1.json', 'reason': 'V1 used a 32-bit-style stack offset for ARM64 ninth GL argument and did not assert boundary pointer/hash equality; v2 fixes stack ABI, resets SP between independently bounded calls, and asserts payload equality.'}, 'ABIs': {}, 'dependencies': []}
    for p in (Path(__file__), samples_path, ASSETS / 'capture_native_mips.py', ASSETS / 'texture_mips.py', base_path, WS / 'work/scene-upgrade-20261206/native-research/audit_shadows.py'):
        result['dependencies'].append({'path': p.relative_to(WS).as_posix(), 'sha256': sha(p.read_bytes())})
    with zipfile.ZipFile(WS / result['APK']) as apk:
        for abi, expected in capture.PINS.items():
            raw = apk.read('lib/' + abi + '/libGame.so')
            assert sha(raw) == expected
            e, inv = base.inventory(raw, NAMES)
            u, em = capture.machine(raw)
            relocations = finish_absolute_relocations(u, em, raw)
            p = Probe(raw, em, u)
            rows = {}
            for label, record in records_by_name.items():
                normal = p.producer(record)
                consumer_rows = []
                for caps in ((0, 0), (1, 0), (0, 1), (1, 1)):
                    for row in normal['uploads']:
                        consumer_rows.append(p.consumer(row, caps))
                pressure = p.producer(record, True)
                rows[label] = {'recordSHA256': sha(record), 'normalProducer': normal, 'consumerBoundaries': consumer_rows, 'pressureProducer': pressure}
                print(json.dumps({'abi': abi, 'sample': label, 'mips': len(normal['uploads']), 'consumerCases': len(consumer_rows), 'normalCopies': True, 'forcedPressurePointers': True}), flush=True)
            p.u.hook_del(p.handle)
            vt = em.by_name['_ZTV10ES2Texture']
            vtable_relocations = [r for r in relocations if vt['address'] <= int(r['destination'], 16) < vt['address'] + vt['size']]
            result['ABIs'][abi] = {'GameSHA256': expected, 'staticInventory': inv, 'additionalAbsoluteRelocationsApplied': len(relocations), 'ES2VtableRelocations': vtable_relocations, 'samples': rows}
    result['limits'] = ['Actual factory, GetRQFormat/GetMipCount/GetMipSize, CreateRaster upload loop and ES2Texture::UploadMip execute unchanged ARM instructions.', 'RwRaster allocation, operator new, two unrelated virtual state methods, memcpy, GL entrypoints and RenderQueue::Flush are explicit finite stubs.', 'Queue-copy branch and forced-low-capacity pointer branch are both observed. No real queue sizing, threads, drain, context or Flush synchronization is proved.', 'Native RQ command consumer executes to GL/wrapper or ATC conversion boundaries; GL wrapper and ATC conversions are separate root research, not simulated as successful driver work.', 'No phone cache, driver upload, rendered image, visual quality or performance result is implied.']
    dest = OUT / 'proof-v2.json'
    dest.write_text(json.dumps(result, indent=2) + '\n', encoding='utf8')
    print(json.dumps({'reportSHA256': sha(dest.read_bytes()), 'ABIs': len(result['ABIs'])}), flush=True)


if __name__ == '__main__':
    main()
