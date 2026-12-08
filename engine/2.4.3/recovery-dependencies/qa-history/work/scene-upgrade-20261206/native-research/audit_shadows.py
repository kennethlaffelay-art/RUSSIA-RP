"""Read-only ELF shadow/callback inventory of the exact packaged client.

No executable patches, hook installation or game calls. No offsets are inferred
from another game/version: every reported address comes from this ELF's symbols.
"""
from __future__ import annotations

import bisect
import hashlib
import json
from pathlib import Path
import struct
import subprocess
import sys
import zipfile

ROOT = Path(__file__).resolve().parents[3]
OUT = Path(__file__).resolve().parent
NDK = Path('C:/Users/vladi/Documents/Codex/rrp-ndk-r27d/toolchains/llvm/prebuilt/windows-x86_64/bin')
sys.path.insert(0, str(ROOT / 'work/readonly-audit-tools'))
import capstone


class ELF:
    def __init__(self, data: bytes):
        self.data = data
        assert data[:4] == b'\x7fELF' and data[5] == 1
        self.bits = 64 if data[4] == 2 else 32
        fmt = '<16sHHIQQQIHHHHHH' if self.bits == 64 else '<16sHHIIIIIHHHHHH'
        h = struct.unpack_from(fmt, data)
        sh_fmt = '<IIQQQQIIQQ' if self.bits == 64 else '<IIIIIIIIII'
        raw = [struct.unpack_from(sh_fmt, data, h[6] + i*h[11]) for i in range(h[12])]
        names = data[raw[h[13]][4]:raw[h[13]][4]+raw[h[13]][5]]
        self.sections = []
        for s in raw:
            name = names[s[0]:names.find(b'\0', s[0])].decode()
            self.sections.append(dict(name=name, type=s[1], address=s[3], offset=s[4], size=s[5], link=s[6], entsize=s[9]))
        self.symbols = []
        for s in self.sections:
            if s['type'] != 11: continue
            names_sec = self.sections[s['link']]
            names = data[names_sec['offset']:names_sec['offset']+names_sec['size']]
            fmt = '<IBBHQQ' if self.bits == 64 else '<IIIBBH'
            for o in range(s['offset'], s['offset']+s['size'], s['entsize']):
                t = struct.unpack_from(fmt, data, o)
                if self.bits == 64: n, info, other, section, address, size = t
                else: n, address, size, info, other, section = t
                name = names[n:names.find(b'\0', n)].decode(errors='replace')
                self.symbols.append(dict(name=name, address=address, size=size, type=info & 15, section=section))
        self.by_name = {s['name']:s for s in self.symbols}

    def bytes(self, address: int, size: int):
        address &= ~1 if self.bits == 32 else -1
        for s in self.sections:
            if s['address'] <= address and address+size <= s['address']+s['size']:
                o = s['offset'] + address-s['address']
                return self.data[o:o+size]
        raise ValueError(f'not file backed {address:x} + {size}')

    def cstring(self, address: int):
        for s in self.sections:
            if s['address'] <= address < s['address']+s['size']:
                o = s['offset'] + address-s['address']
                return self.data[o:self.data.find(b'\0', o)].decode(errors='replace')
        return None


def disassemble(elf: ELF, sym: dict):
    md = capstone.Cs(capstone.CS_ARCH_ARM64, capstone.CS_MODE_ARM) if elf.bits == 64 else capstone.Cs(capstone.CS_ARCH_ARM, capstone.CS_MODE_THUMB)
    return [dict(address=f'0x{x.address:x}', op=x.mnemonic, args=x.op_str) for x in md.disasm(elf.bytes(sym['address'], sym['size']), sym['address'] & ~1)]


def main():
    apk = ROOT / 'outputs/RUSSIA-RP-2.1.0.apk'
    result = dict(apk=str(apk.relative_to(ROOT)), apkSHA256=hashlib.sha256(apk.read_bytes()).hexdigest(), libraries=[])
    for abi in ('arm64-v8a', 'armeabi-v7a'):
        for lib in ('libGame.so', 'libmultiplayer.so'):
            with zipfile.ZipFile(apk) as z: data = z.read(f'lib/{abi}/{lib}')
            elf = ELF(data)
            selected = [s for s in elf.symbols if s['section'] and any(k in s['name'] for k in ('Shadow', '_Z4IdlePvb', '_Z11RenderSceneb', '_ZN9CRenderer9PreRender', 'ApplyGlobalPatches', 'ApplySAMPPatchesInGame', 'InstallSpecialHooks', '_Z11InjectHooksv', '_Z14RwRasterCreateiiii', '_Z21_rwOpenGLRasterCreate', '_Z26_rwOpenGLCameraBeginUpdate'))]
            dest = OUT / f'{abi}-{lib}-shadow-audit.json'
            for s in selected:
                if s['type'] == 2 and s['size']: s['disassembly'] = disassemble(elf, s)
            doc = dict(abi=abi, library=lib, sha256=hashlib.sha256(data).hexdigest(), bytes=len(data), dynamicSymbolCount=len(elf.symbols), symbols=selected)
            dest.write_text(json.dumps(doc, indent=2)+'\n')
            result['libraries'].append({k:v for k,v in doc.items() if k != 'symbols'} | dict(report=str(dest.relative_to(ROOT)), shadowSymbolCount=len(selected)))
    (OUT/'elf-inventory.json').write_text(json.dumps(result, indent=2)+'\n')
    print(json.dumps(result, indent=2))


if __name__ == '__main__': main()
