"""Bounded offline MP startup patch-write audit. No actual code/runtime patched.

Pinned Game ELF is mapped only inside Unicorn at synthetic ASLR base. Existing
MP instructions execute; mprotect/cacheflush/redirect boundaries are logged
stubs. This audits these two startup routines, never claims all possible writes.
"""
import json
import pathlib
import struct
import sys
import zipfile

sys.dont_write_bytecode = True
HERE = pathlib.Path(__file__).resolve().parent
WS = HERE.parents[2]
sys.path.insert(0, str(WS / 'work/engine-upgrade-20261208/assets'))
import capture_native_mips as arm
from unicorn import UC_HOOK_MEM_WRITE


def load_game(u, data, base):
    u.mem_map(base, 0x2000000)
    bits = 64 if data[4] == 2 else 32
    off = struct.unpack_from('<Q' if bits == 64 else '<I', data, 32 if bits == 64 else 28)[0]
    size, count = struct.unpack_from('<HH', data, 54 if bits == 64 else 42)
    for i in range(count):
        p = struct.unpack_from('<IIQQQQQQ' if bits == 64 else '<IIIIIIII', data, off + i * size)
        if bits == 64:
            typ, flags, begin, va, pa, fs, ms, align = p
        else:
            typ, begin, va, pa, fs, ms, flags, align = p
        if typ == 1:
            u.mem_write(base + va, data[begin:begin + fs])


def capture(mp, game, abi, function):
    u, e = arm.machine(mp)
    ge = arm.ELF(game)
    base = 0x10000000
    load_game(u, game, base)
    is64 = e.bits == 64
    fmt, regs, lr, pc = ('<Q', (arm.UC_ARM64_REG_X0, arm.UC_ARM64_REG_X1), arm.UC_ARM64_REG_X30, arm.UC_ARM64_REG_PC) if is64 else ('<I', (arm.UC_ARM_REG_R0, arm.UC_ARM_REG_R1), arm.UC_ARM_REG_LR, arm.UC_ARM_REG_PC)
    u.mem_write(e.by_name['g_libGTASA']['address'], struct.pack(fmt, base))
    boundaries = {}
    for index, symbol in enumerate(e.symbols):
        address = symbol['address'] if symbol['section'] else 0x1000000 + 16 * index
        boundaries[address & ~1] = symbol['name']
    entry = e.by_name[function]
    writes, calls = [], []
    plt = next(s for s in e.sections if s['name'] == '.plt')
    # Resolve API boundaries at the exact import veneers too. Packaged MP has
    # secondary BTI/interworking trampolines, so a resolved body address alone
    # is not an adequate import-boundary whitelist.
    spec = __import__('importlib.util', fromlist=['util']).spec_from_file_location('rrp_mode_queue_reader', HERE / 'audit_queue.py')
    reader = __import__('importlib.util', fromlist=['util']).module_from_spec(spec)
    spec.loader.exec_module(reader)
    slots = {}
    for section in e.sections:
        if section['type'] not in (4, 9):
            continue
        for off in range(section['offset'], section['offset'] + section['size'], section['entsize']):
            dest, info = struct.unpack_from('<QQ' if is64 else '<II', mp, off)
            slots[dest] = e.symbols[info >> (32 if is64 else 8)]['name']
    for address in range(plt['address'], plt['address'] + plt['size'], 16 if is64 else 4):
        target = reader.boundary.consumer.imported_target(e, address, slots)
        if target:
            boundaries[address] = target['symbol']
            if not is64 and address >= plt['address'] + 4 and e.bytes(address - 4, 4) == bytes.fromhex('7847c046'):
                boundaries[address - 4] = target['symbol']
    def cstring(pointer):
        raw = bytes(u.mem_read(pointer, 4096))
        end = raw.find(b'\0')
        if end < 0:
            raise ValueError('Unterminated native literal')
        return raw[:end].decode('ascii', 'replace')
    def ret(value=0):
        u.reg_write(regs[0], value)
        u.reg_write(pc, u.reg_read(lr))
    def hook(uc, address, size, user):
        if (entry['address'] & ~1) <= address < (entry['address'] & ~1) + entry['size']:
            return
        name = boundaries.get(address, '')
        if name == 'dlsym':
            wanted = cstring(u.reg_read(regs[1]))
            symbol = ge.by_name.get(wanted)
            if not symbol or not symbol['section']:
                raise ValueError('Unresolved requested exact Game symbol: ' + wanted)
            calls.append({'api': name, 'symbol': wanted, 'GameAddress': hex(symbol['address'])})
            ret(base + symbol['address'])
        elif 'UnFuck' in name or name == 'cacheflush':
            ret()
        elif 'CHook3RET' in name:
            pointer = u.reg_read(regs[0])
            u.mem_write(pointer & ~1, bytes.fromhex('c0035fd6') if is64 else bytes.fromhex('7047'))
            calls.append({'api': 'RET-stub', 'GameAddress': hex((pointer & ~1) - base)})
            ret()
        elif 'CHook8Redirect' in name:
            calls.append({'api': 'Redirect-stub', 'symbol': cstring(u.reg_read(regs[0]))})
            ret()
        elif name == '_Z3LogPKcz':
            calls.append({'api': 'Log-stub', 'literal': cstring(u.reg_read(regs[0]))})
            ret()
        elif plt['address'] <= address < plt['address'] + plt['size']:
            return
        else:
            raise ValueError(f'Unmodeled MP instruction/API {address:#x} {name}')
    def memory(uc, access, address, size, value, user):
        writes.append({'offset': hex(address - base), 'bytes': size, 'value': hex(value & ((1 << (size * 8)) - 1))})
    u.hook_add(arm.UC_HOOK_CODE, hook)
    u.hook_add(UC_HOOK_MEM_WRITE, memory, begin=base, end=base + 0x2000000 - 1)
    u.reg_write(lr, 0x7000000)
    u.emu_start(entry['address'], 0x7000000, count=100000)
    ctor = ge.by_name['_ZN11RenderQueueC1Ev']
    ctor_start = ctor['address'] & ~1
    affected = [w for w in writes if ctor_start <= int(w['offset'], 16) < ctor_start + ctor['size']]
    return {'routine': function, 'calls': calls, 'GameWrites': writes, 'constructorWrites': affected,
            'scope': 'Only this routine. Redirect/RET protection stubs are explicit; no claim that all MP startup or live memory was traced.'}


def main():
    result = {'schema': 'rrp-offline-mp-queue-mode-patch-audit-v1', 'runtimeModified': False, 'ABIs': []}
    with zipfile.ZipFile(WS / 'outputs/RUSSIA-RP-2.3.0.apk') as z:
        for abi in ('arm64-v8a', 'armeabi-v7a'):
            mp, game = [z.read('lib/' + abi + '/' + name) for name in ('libmultiplayer.so', 'libGame.so')]
            rows = []
            for name in ('_Z19ApplyPatches_level0v', '_Z22ApplySAMPPatchesInGamev'):
                try:
                    rows.append(capture(mp, game, abi, name))
                except Exception as failure:
                    rows.append({'routine': name, 'completed': False, 'reason': str(failure)})
            result['ABIs'].append({'abi': abi, 'GameSHA256': arm.m.sha(game), 'MPSHA256': arm.m.sha(mp), 'routines': rows})
    result['source'] = {'path': pathlib.Path(__file__).relative_to(WS).as_posix(), 'sha256': arm.m.sha(pathlib.Path(__file__).read_bytes())}
    (HERE / 'mp-mode-write-audit.json').write_text(json.dumps(result, indent=2) + '\n', encoding='utf8')
    print(json.dumps({a['abi']: [{'routine': r['routine'], 'completed': r.get('completed', True), 'constructorWrites': r.get('constructorWrites'), 'reason': r.get('reason')} for r in a['routines']] for a in result['ABIs']}))


if __name__ == '__main__':
    main()
