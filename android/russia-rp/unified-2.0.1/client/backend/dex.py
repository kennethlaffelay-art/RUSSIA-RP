"""Read DEX tables/code metadata without executing donor classes."""
import struct


def uleb(data, at):
    value = shift = 0
    while True:
        byte = data[at]; at += 1
        value |= (byte & 127) << shift
        if not byte & 128:
            return value, at
        shift += 7
        if shift > 35:
            raise ValueError('ULEB overflow')


class Dex:
    def __init__(self, data):
        if data[:4] != b'dex\n' or len(data) != struct.unpack_from('<I', data, 32)[0]:
            raise ValueError('Invalid DEX header')
        self.data = data
        def table(at, stride):
            count, offset = struct.unpack_from('<II', data, at)
            if offset+count*stride > len(data):
                raise ValueError('DEX table bounds')
            return count, offset
        count, off = table(56, 4)
        self.strings = []
        for i in range(count):
            at = struct.unpack_from('<I', data, off+4*i)[0]
            _, at = uleb(data, at)
            self.strings.append(data[at:data.index(b'\0', at)].decode('utf-8', errors='replace'))
        count, off = table(64, 4)
        self.types = [self.strings[struct.unpack_from('<I', data, off+4*i)[0]] for i in range(count)]
        count, off = table(72, 12)
        self.protos = []
        for i in range(count):
            shorty, ret, args = struct.unpack_from('<III', data, off+12*i)
            n = struct.unpack_from('<I', data, args)[0] if args else 0
            names = [self.types[struct.unpack_from('<H', data, args+4+2*j)[0]] for j in range(n)]
            self.protos.append('(' + ''.join(names) + ')' + self.types[ret])
        count, off = table(88, 8)
        self.methods = []
        for i in range(count):
            cls, proto, name = struct.unpack_from('<HHI', data, off+8*i)
            self.methods.append({'class':self.types[cls], 'name':self.strings[name], 'prototype':self.protos[proto]})
        count, off = table(80, 8)
        self.fields = []
        for i in range(count):
            cls, typ, name = struct.unpack_from('<HHI', data, off+8*i)
            self.fields.append({'class':self.types[cls], 'name':self.strings[name], 'type':self.types[typ]})
        count, off = table(96, 32)
        self.classes = []
        for i in range(count):
            cls, access, supercls, interfaces, source, annotations, cdata, values = struct.unpack_from('<8I', data, off+32*i)
            methods, fields = [], []
            if cdata:
                counts = []
                for j in range(4):
                    value, cdata = uleb(data, cdata); counts.append(value)
                for n in counts[:2]:
                    index = 0
                    for j in range(n):
                        delta, cdata = uleb(data, cdata); flags, cdata = uleb(data, cdata); index += delta
                        fields.append({**self.fields[index], 'access':flags})
                for n in counts[2:]:
                    index = 0
                    for j in range(n):
                        delta, cdata = uleb(data, cdata); flags, cdata = uleb(data, cdata); code, cdata = uleb(data, cdata); index += delta
                        methods.append({**self.methods[index], 'access':flags, 'code_offset':code, 'method_index':index})
            self.classes.append({'name':self.types[cls], 'super':None if supercls == 0xffffffff else self.types[supercls],
                                 'access':access, 'source':None if source == 0xffffffff else self.strings[source], 'methods':methods, 'fields':fields})

    def code(self, method):
        at = method['code_offset']
        if not at:
            return []
        regs, incoming, outgoing, tries, debug, count = struct.unpack_from('<HHHHII', self.data, at)
        return list(struct.unpack_from('<'+'H'*count, self.data, at+16))

    def references(self, method):
        words = self.code(method)
        result = []
        at = 0
        while at < len(words):
            word = words[at]
            opcode, index = word & 255, words[at+1] if at+1 < len(words) else 0
            width = 1
            if opcode in (2,5,8,0x13,0x15,0x16,0x19,0x1a,0x1c,0x1f,0x20,0x22,0x23,0x29,0xfe,0xff) or 0x2d <= opcode <= 0x3d or 0x44 <= opcode <= 0x6d or 0x90 <= opcode <= 0xaf or 0xd0 <= opcode <= 0xe2:
                width = 2
            if opcode in (3,6,9,0x14,0x17,0x1b,0x24,0x25,0x26,0x2a,0x2b,0x2c,0xfc,0xfd) or 0x6e <= opcode <= 0x72 or 0x74 <= opcode <= 0x78:
                width = 3
            if opcode == 0x18:
                width = 5
            if opcode in (0xfa,0xfb):
                width = 4
            if opcode == 0 and word != 0:
                if word == 0x100:
                    width = 4+2*words[at+1]
                elif word == 0x200:
                    width = 2+4*words[at+1]
                elif word == 0x300:
                    width = 4+(words[at+1]*(words[at+2] | words[at+3] << 16)+1)//2
                else:
                    raise ValueError(f'Unknown DEX payload {word:04x} at word {at}: {method}')
            if opcode in range(0x6e, 0x73) or opcode in range(0x74, 0x79):
                if index < len(self.methods):
                    result.append({'word_offset':at, 'invoke':self.methods[index]})
            elif opcode == 0x1a and index < len(self.strings):
                result.append({'word_offset':at, 'string':self.strings[index]})
            elif opcode == 0x1b:
                result.append({'word_offset':at, 'string':self.strings[index | words[at+2] << 16]})
            elif opcode in range(0x52, 0x6e) and index < len(self.fields):
                result.append({'word_offset':at, 'field':self.fields[index]})
            at += width
        return result
