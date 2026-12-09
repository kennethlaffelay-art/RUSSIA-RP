"""Bounded ELF file-mapping coverage, no instruction execution or patching.

Program headers map file-backed bytes. Sections provide a separate inventory.
Uncovered executable-segment bytes are not automatically classified as code.
ARM32 data addresses are never stripped of bit zero by this reader.
"""
from pathlib import Path
from datetime import datetime, timezone
import hashlib, json, struct, zipfile
R = Path(__file__).resolve().parent
W = R.parents[4]
PINS = {
 'arm64-v8a': {'libGame.so':'89b7cc2d546c76d974399ff2e3fc7912bd7b703532b8346bccc003f2b7135942',
              'libmultiplayer.so':'2577fe605b4acf8fbd2c6bb1b4530cd837e6463c16901b0024f780ae43cec2cd'},
 'armeabi-v7a': {'libGame.so':'f0837bbbc850f984a78529e61f2f626adc20aa684b0a97dc8089db0efce91e17',
                'libmultiplayer.so':'ed51e23de22e45617350581201d31e88d3370b29fcb7a8e86a6df40a0e52c907'}}

def sha(b): return hashlib.sha256(b).hexdigest()

class FileMap:
    def __init__(self, data):
        assert 64 <= len(data) <= 32*1024**2
        assert data[:4] == b'\x7fELF' and data[4] in (1, 2) and data[5:7] == b'\1\1'
        self.data = data
        self.bits = 64 if data[4] == 2 else 32
        self.limit = 1 << self.bits
        h = struct.unpack_from('<16sHHIQQQIHHHHHH' if self.bits == 64 else '<16sHHIIIIIHHHHHH', data)
        phoff, shoff, phsize, phnum, shsize, shnum, names_index = h[5], h[6], h[9], h[10], h[11], h[12], h[13]
        assert 0 < phnum <= 256 and phsize == (56 if self.bits == 64 else 32)
        assert phoff + phnum*phsize <= len(data)
        assert 0 < shnum <= 65534 and shsize == (64 if self.bits == 64 else 40)
        assert names_index < shnum and shoff + shnum*shsize <= len(data)
        self.loads = []
        for i in range(phnum):
            at = phoff + i*phsize
            if self.bits == 64:
                typ, flags, off, va, pa, fs, ms, align = struct.unpack_from('<IIQQQQQQ', data, at)
            else:
                typ, off, va, pa, fs, ms, flags, align = struct.unpack_from('<IIIIIIII', data, at)
            if typ != 1:
                continue
            assert fs <= ms and off + fs <= len(data) and va + ms <= self.limit
            self.loads.append({'index': i, 'address': va, 'offset': off, 'fileBytes': fs,
                               'memoryBytes': ms, 'flags': flags, 'alignment': align})
        assert self.loads
        fmt = '<IIQQQQIIQQ' if self.bits == 64 else '<IIIIIIIIII'
        raw = [struct.unpack_from(fmt, data, shoff + i*shsize) for i in range(shnum)]
        ns = raw[names_index]
        assert ns[4] + ns[5] <= len(data)
        names = data[ns[4]:ns[4]+ns[5]]
        self.sections = []
        for i, s in enumerate(raw):
            assert s[0] < len(names)
            end = names.find(b'\0', s[0])
            assert end >= 0
            name = names[s[0]:end].decode('ascii')
            if s[1] != 8:
                assert s[4] + s[5] <= len(data)
            self.sections.append({'index': i, 'name': name, 'type': s[1], 'flags': s[2],
                                  'address': s[3], 'offset': s[4], 'bytes': s[5]})

    def raw(self, address, count):
        assert isinstance(address, int) and isinstance(count, int)
        assert 0 <= address < self.limit and 0 < count <= 65536 and address + count <= self.limit
        found = []
        for seg in self.loads:
            if seg['address'] <= address and address + count <= seg['address'] + seg['fileBytes']:
                off = seg['offset'] + address - seg['address']
                found.append(self.data[off:off+count])
        if not found:
            raise ValueError('Not wholly file-backed by one PT_LOAD')
        assert all(b == found[0] for b in found), 'Ambiguous overlapping file mappings'
        assert len(found[0]) == count
        return found[0]

def gaps(begin, end, intervals):
    cursor, result = begin, []
    for low, high in sorted(intervals):
        low, high = max(low, begin), min(high, end)
        if high <= low:
            continue
        if cursor < low:
            result.append([cursor, low])
        cursor = max(cursor, high)
    if cursor < end:
        result.append([cursor, end])
    return result

def main():
    dest = R / 'coverage-v1.json'
    assert not dest.exists()
    result = {'schema': 'rrp-native-file-mapping-coverage-v1',
        'createdUTC': datetime.now(timezone.utc).isoformat(),
        'scriptSHA256': sha(Path(__file__).read_bytes()),
        'scope': {'fileMetadataAndByteReadsOnly': True, 'nativeInstructionsExecuted': False,
            'uncoveredPF_XAutomaticallyClassifiedAsCode': False,
            'sectionOrLinearTextScanIsWholeProgramReachability': False,
            'ARM32DataOddAddressPreserved': True, 'runtimeLoadMapObserved': False}, 'libraries': {}}
    with zipfile.ZipFile(W / 'outputs/RUSSIA-RP-2.4.3.apk') as z:
        for abi, libraries in PINS.items():
            for name, expected in libraries.items():
                data = z.read('lib/' + abi + '/' + name)
                assert sha(data) == expected
                m = FileMap(data)
                covered = []
                checks = 0
                for sec in m.sections:
                    if not (sec['flags'] & 2) or sec['type'] == 8 or sec['bytes'] == 0:
                        continue
                    for delta in sorted(set((0, min(1, sec['bytes']-1), sec['bytes']-1))):
                        n = min(7, sec['bytes'] - delta)
                        actual = m.raw(sec['address']+delta, n)
                        wanted = data[sec['offset']+delta:sec['offset']+delta+n]
                        assert actual == wanted, (abi, name, sec['name'], delta)
                        checks += 1
                    covered.append(sec)
                executable = []
                for seg in m.loads:
                    if not seg['flags'] & 1:
                        continue
                    intervals = [(s['address'], s['address'] + s['bytes']) for s in covered
                                 if s['address'] - seg['address'] == s['offset'] - seg['offset']]
                    missing = gaps(seg['address'], seg['address']+seg['fileBytes'], intervals)
                    executable.append({**seg, 'notCoveredByConsistentAllocatedFileSections':
                        [{'begin': hex(a), 'endExclusive': hex(b), 'bytes': b-a} for a,b in missing],
                        'uncoveredBytes': sum(b-a for a,b in missing)})
                dynstr = next(s for s in m.sections if s['name'] == '.dynstr')
                strings = data[dynstr['offset']:dynstr['offset']+dynstr['bytes']]
                pos, odd = 0, []
                while pos < len(strings) and len(odd) < 8:
                    stop = strings.find(b'\0', pos)
                    assert stop >= 0
                    if (dynstr['address'] + pos) & 1 and stop-pos > 4:
                        expected_string = strings[pos:stop+1]
                        actual = m.raw(dynstr['address']+pos, len(expected_string))
                        assert actual == expected_string
                        odd.append({'dataVA': hex(dynstr['address']+pos), 'bytesWithNUL': len(actual),
                                    'stringSHA256': sha(actual), 'lowBitPreserved': True})
                    pos = stop + 1
                assert len(odd) == 8
                key = abi + '/' + name
                result['libraries'][key] = {'sha256': expected, 'bytes': len(data), 'ELFBits': m.bits,
                    'programLoads': m.loads, 'allocatedFileSections': covered,
                    'executableSegmentCoverage': executable,
                    'crossTableBoundaryReadsPassed': checks, 'oddDynamicStringReads': odd}
                print(json.dumps({'library': key, 'PTLoads': len(m.loads),
                    'PF_XUnsectionedBytes': sum(r['uncoveredBytes'] for r in executable),
                    'crossTableReads': checks, 'oddStringReads': len(odd)}))
    dest.write_text(json.dumps(result, indent=2) + '\n', encoding='utf8')

if __name__ == '__main__': main()
