"""Bounded real packaged Game ARM instructions; no Android/game/GL process.

GetMipCount/GetMipSize/GetRQFormat execute unchanged. CreateRaster executes its
actual upload loop; allocation/RwRaster/RQTexture object and virtual upload API
are explicitly finite stubs. Captures which original GPU byte ranges it consumes.
This is consumer-layout proof, NOT native driver/phone/scene verification.
"""
import json
import pathlib
import struct
import sys
import zipfile

sys.dont_write_bytecode = True
import texture_mips as m
sys.path.insert(0, str(m.WS / 'work/render-upgrade-20261207/materials/toolchain'))
sys.path.insert(0, str(m.WS / 'work/scene-upgrade-20261206/native-research'))
from audit_shadows import ELF
from unicorn import Uc, UC_ARCH_ARM64, UC_ARCH_ARM, UC_MODE_ARM, UC_HOOK_CODE
from unicorn.arm64_const import *
from unicorn.arm_const import *

PINS = {'arm64-v8a': '89b7cc2d546c76d974399ff2e3fc7912bd7b703532b8346bccc003f2b7135942',
        'armeabi-v7a': 'f0837bbbc850f984a78529e61f2f626adc20aa684b0a97dc8089db0efce91e17'}


def machine(data):
    e = ELF(data)
    u = Uc(UC_ARCH_ARM64 if e.bits == 64 else UC_ARCH_ARM, UC_MODE_ARM)
    u.mem_map(0, 0x8000000)
    if e.bits == 64:
        off = struct.unpack_from('<Q', data, 32)[0]
        size, count = struct.unpack_from('<HH', data, 54)
        for i in range(count):
            typ, flags, p, va, pa, fs, ms, align = struct.unpack_from('<IIQQQQQQ', data, off + i * size)
            if typ == 1:
                u.mem_write(va, data[p:p + fs])
    else:
        off = struct.unpack_from('<I', data, 28)[0]
        size, count = struct.unpack_from('<HH', data, 42)
        for i in range(count):
            typ, p, va, pa, fs, ms, flags, align = struct.unpack_from('<IIIIIIII', data, off + i * size)
            if typ == 1:
                u.mem_write(va, data[p:p + fs])
    for sec in e.sections:
        if sec['type'] == 4 and e.bits == 64:
            for p in range(sec['offset'], sec['offset'] + sec['size'], 24):
                dest, info, addend = struct.unpack_from('<QQq', data, p)
                typ = info & 0xffffffff
                if typ == 1027:
                    u.mem_write(dest, struct.pack('<Q', addend))
                elif typ in (1025, 1026):
                    symbol = e.symbols[info >> 32]
                    target = symbol['address'] if symbol['section'] else 0x1000000 + 16 * (info >> 32)
                    u.mem_write(dest, struct.pack('<Q', target + addend))
        elif sec['type'] == 9 and e.bits == 32:
            for p in range(sec['offset'], sec['offset'] + sec['size'], 8):
                dest, info = struct.unpack_from('<II', data, p)
                typ = info & 255
                if typ in (21, 22):
                    symbol = e.symbols[info >> 8]
                    target = symbol['address'] if symbol['section'] else 0x1000000 + 16 * (info >> 8)
                    u.mem_write(dest, struct.pack('<I', target))
    if e.bits == 64:
        u.reg_write(UC_ARM64_REG_SP, 0x4000000)
        u.reg_write(UC_ARM64_REG_TPIDR_EL0, 0x4100000)
    else:
        u.reg_write(UC_ARM_REG_SP, 0x4000000)
        u.reg_write(UC_ARM_REG_C1_C0_2, 0xf00000)
        u.reg_write(UC_ARM_REG_FPEXC, 0x40000000)
    return u, e


def pure(u, e, name, header, level=0):
    u.mem_write(0x2000000, header)
    if e.bits == 64:
        regs, lr, out = (UC_ARM64_REG_X0, UC_ARM64_REG_X1), UC_ARM64_REG_X30, UC_ARM64_REG_W0
    else:
        regs, lr, out = (UC_ARM_REG_R0, UC_ARM_REG_R1), UC_ARM_REG_LR, UC_ARM_REG_R0
    u.reg_write(regs[0], 0x2000000)
    u.reg_write(regs[1], level)
    u.reg_write(lr, 0x7000000)
    u.emu_start(e.by_name[name]['address'], 0x7000000, count=10000)
    return u.reg_read(out)


def raster_capture(u, e, record):
    parsed = m.parse_record(record)
    header, raw = record[:8], parsed['raw']
    container, entry, raster, texture, vtable, payload = 0x2000000, 0x2100000, 0x2200000, 0x2300000, 0x2310000, 0x2400000
    is64 = e.bits == 64
    u.mem_write(container, header + struct.pack('<Q' if is64 else '<I', payload))
    u.mem_write(payload, raw)
    u.mem_write(entry, b'\0' * 64)
    u.mem_write(entry + (0xc if is64 else 8), struct.pack('<H', 2))
    u.mem_write(entry + (0x13 if is64 else 0xf), struct.pack('<HH', parsed['width'], parsed['height']))
    u.mem_write(e.by_name['RasterExtOffset']['address'], struct.pack('<I', 0x100))
    u.mem_write(raster, b'\0' * 0x200)
    u.mem_write(texture, struct.pack('<Q' if is64 else '<I', vtable))
    wrap, mode, upload = 0x5000000, 0x5000010, 0x5000020
    for off, target in [(0x18 if is64 else 0xc, wrap), (0x20 if is64 else 0x10, mode), (0x28 if is64 else 0x14, upload)]:
        u.mem_write(vtable + off, struct.pack('<Q' if is64 else '<I', target if is64 else target | 1))
    functions = {name: e.by_name[name] for name in ('_Z14RwRasterCreateiiii', '_ZN9RQTexture6CreateE15RQTextureFormatjjb',
                    '_ZNK23TextureListingContainer12CreateRasterERK20TextureDatabaseEntry', '_ZNK14TextureListing11GetMipCountEv',
                    '_ZNK14TextureListing10GetMipSizeEj', '_ZNK14TextureListing11GetRQFormatEv')}
    calls = []
    regs = (UC_ARM64_REG_X0, UC_ARM64_REG_X1, UC_ARM64_REG_X2, UC_ARM64_REG_X3) if is64 else (UC_ARM_REG_R0, UC_ARM_REG_R1, UC_ARM_REG_R2, UC_ARM_REG_R3)
    lr, pc_reg, size_reg = (UC_ARM64_REG_X30, UC_ARM64_REG_PC, UC_ARM64_REG_W26) if is64 else (UC_ARM_REG_LR, UC_ARM_REG_PC, UC_ARM_REG_R8)
    plt = next(s for s in e.sections if s['name'] == '.plt')
    def ret(value=None):
        if value is not None:
            u.reg_write(regs[0], value)
        u.reg_write(pc_reg, u.reg_read(lr))
    def hook(uc, pc, size, user):
        if pc == (functions['_Z14RwRasterCreateiiii']['address'] & ~1):
            ret(raster)
        elif pc == (functions['_ZN9RQTexture6CreateE15RQTextureFormatjjb']['address'] & ~1):
            calls.append({'api': 'RQTexture::Create', 'RQFormat': u.reg_read(regs[0]), 'width': u.reg_read(regs[1]),
                          'height': u.reg_read(regs[2]), 'hasMips': bool(u.reg_read(regs[3]))})
            ret(texture)
        elif pc == upload:
            level, pointer = u.reg_read(regs[1]), u.reg_read(regs[2])
            if level >= len(parsed['sizes']):
                raise ValueError('Native upload requested an undeclared mip')
            n = parsed['sizes'][level]
            off = pointer - payload
            if off < 0 or off + n > len(raw):
                raise ValueError('Native upload would read outside decoded DAT')
            calls.append({'api': 'SetMip', 'level': level, 'payloadOffset': off, 'bytes': n,
                          'width': max(1, parsed['width'] >> level), 'height': max(1, parsed['height'] >> level),
                          'sha256': m.sha(bytes(u.mem_read(pointer, n))), 'nativeComputedSize': u.reg_read(size_reg)})
            ret()
        elif pc == mode:
            calls.append({'api': 'SetMipMode', 'mode': u.reg_read(regs[1])})
            ret()
        elif pc == wrap:
            ret()
        elif plt['address'] <= pc < plt['address'] + plt['size']:
            return
        elif not any((s['address'] & ~1) <= pc < (s['address'] & ~1) + s['size'] for s in functions.values()):
            raise ValueError(f'Unexpected actual engine code path {pc:#x}')
    handle = u.hook_add(UC_HOOK_CODE, hook)
    try:
        u.reg_write(regs[0], container)
        u.reg_write(regs[1], entry)
        u.reg_write(lr, 0x7000000)
        u.emu_start(functions['_ZNK23TextureListingContainer12CreateRasterERK20TextureDatabaseEntry']['address'], 0x7000000, count=100000)
    finally:
        u.hook_del(handle)
    return calls


def main():
    candidate = json.loads((m.HERE / 'candidate-report.json').read_text('utf8'))
    result = {'schema': 'rrp-packaged-game-native-mip-consumer-v1', 'physicalARMGameTested': False, 'nativeGLDriverTested': False,
              'boundedARMInstructionEmulation': True, 'allocationAndVirtualAPIsStubbed': True,
              'candidateReport': m.file_pin(m.HERE / 'candidate-report.json'),
              'runtimeNotProven': ['Actual driver compressed-format fallback', 'Runtime MP force-no-mips flag/interposition state', 'Actual ARM Game scene'], 'ABIs': []}
    with zipfile.ZipFile(m.WS / 'outputs/RUSSIA-RP-2.3.0.apk') as z:
        for abi, pin in PINS.items():
            data = z.read('lib/' + abi + '/libGame.so')
            if m.sha(data) != pin:
                raise ValueError('Packaged Game baseline differs')
            u, e = machine(data)
            checked = []
            for row in candidate['opaqueRecords']:
                if row['variant'] != 'dxt':
                    continue
                raw = (m.WS / row['file']['path']).read_bytes()
                if m.sha(raw) != row['afterRecordSHA256'] or m.sha(raw) != row['file']['sha256']:
                    raise ValueError('Frozen record changed before native call')
                p = m.parse_record(raw)
                count = pure(u, e, '_ZNK14TextureListing11GetMipCountEv', raw[:8])
                sizes = [pure(u, e, '_ZNK14TextureListing10GetMipSizeEj', raw[:8], level) for level in range(count)]
                if count != len(p['sizes']) or sizes != p['sizes']:
                    raise ValueError('Actual native level count/sizes disagree with candidate')
                checked.append({'name': row['name'], 'levels': count, 'sizes': sizes})
            doc = {'abi': abi, 'GameSHA256': pin, 'actualGetMipCountAndSizes': len(checked), 'allPassed': True, 'records': checked}
            captures = []
            for row in candidate['opaqueRecords']:
                if row['variant'] != 'dxt':
                    continue
                raw = (m.WS / row['file']['path']).read_bytes()
                if m.sha(raw) != row['afterRecordSHA256']:
                    raise ValueError('Frozen record changed before native raster capture')
                parsed = m.parse_record(raw)
                calls = raster_capture(u, e, raw)
                uploads = [c for c in calls if c['api'] == 'SetMip']
                if len(uploads) != len(parsed['sizes']) or calls[-1] != {'api': 'SetMipMode', 'mode': 2}:
                    raise ValueError('Actual CreateRaster did not upload all declared mips/trilinear mode')
                offset, matches = 0, []
                for level, n in enumerate(parsed['sizes']):
                    expected = m.sha(parsed['raw'][offset:offset + n])
                    matches.append(uploads[level]['sha256'] == expected and uploads[level]['nativeComputedSize'] == n)
                    offset += n
                if not all(matches):
                    raise ValueError('Actual native minimum-block reuse differs from declared GPU mip bytes: ' + row['name'])
                captures.append({'name': row['name'], 'format': row['format'], 'recordSHA256': m.sha(raw),
                                 'allDeclaredMipBytesMatchNativeUploads': True, 'calls': calls})
            doc['actualCreateRasterCaptures'] = captures
            result['ABIs'].append(doc)
    result['passed'] = True
    result['generator'] = m.file_pin(pathlib.Path(__file__))
    m.write_json(m.HERE / 'native-mip-consumer-report.json', result)
    print(json.dumps({a['abi']: {'checked': a['actualGetMipCountAndSizes'], 'actualCreateRasterCaptures': len(a['actualCreateRasterCaptures']),
                     'totalMipUploads': sum(sum(c['api'] == 'SetMip' for c in r['calls']) for r in a['actualCreateRasterCaptures'])} for a in result['ABIs']}))


if __name__ == '__main__':
    main()
