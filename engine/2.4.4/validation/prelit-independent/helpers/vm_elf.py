from pathlib import Path
import struct,sys
sys.dont_write_bytecode=True
W=Path(__file__).resolve().parents[5]
sys.path.insert(0,str(W/'work/render-upgrade-20261207/materials/toolchain'))
sys.path.insert(0,str(W/'work/readonly-audit-tools'))
from unicorn import Uc,UC_ARCH_ARM64,UC_MODE_ARM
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

def load(u,data,base):
 e=ELF(data);bits=e.bits
 phoff=struct.unpack_from('<Q'if bits==64 else'<I',data,32 if bits==64 else 28)[0]
 phsize,phnum=struct.unpack_from('<HH',data,54 if bits==64 else 42)
 for n in range(phnum):
  p=phoff+n*phsize
  if bits==64:typ,flags,off,va,pa,fs,ms,align=struct.unpack_from('<IIQQQQQQ',data,p)
  else:typ,off,va,pa,fs,ms,flags,align=struct.unpack_from('<IIIIIIII',data,p)
  if typ==1:u.mem_write(base+va,data[off:off+fs])
 for section in e.sections:
  if section['type']not in(4,9):continue
  for p in range(section['offset'],section['offset']+section['size'],section['entsize']):
   off,info=struct.unpack_from('<QQ'if bits==64 else'<II',data,p);typ=info&((1<<(32 if bits==64 else 8))-1);idx=info>>(32 if bits==64 else 8)
   add=struct.unpack_from('<q',data,p+16)[0]if bits==64 else struct.unpack('<I',bytes(u.mem_read(base+off,4)))[0]
   if(bits==64 and typ==1027)or(bits==32 and typ==23):value=base+add
   elif(bits==64 and typ in(1025,1026,257))or(bits==32 and typ in(21,22,2)):
    symbol=e.symbols[idx];value=(base+symbol['address'])if symbol['section']else 0x3f01000
    if typ in(257,2):value+=add
   else:continue
   u.mem_write(base+off,struct.pack('<Q'if bits==64 else'<I',value))
 return e
