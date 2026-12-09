"""Read only the current candidate's unwind metadata with a narrow decoder.

Supports encountered fixed-width encodings and bounded LEBs, refuses unknown
augmentations. It does not unwind a running stack or establish C++ type names.
"""
from pathlib import Path
from datetime import datetime, timezone
import hashlib, importlib.util, json, struct, sys, zipfile
sys.dont_write_bytecode = True
R = Path(__file__).resolve().parent
s = importlib.util.spec_from_file_location('rrp_palette_candidate', R / 'inspect_candidate.py')
m = importlib.util.module_from_spec(s)
s.loader.exec_module(m)

def sha(b):
    return hashlib.sha256(b).hexdigest()

def rawread(e, va, n):
    for sec in e.sections:
        if sec['type'] != 8 and sec['address'] <= va and va + n <= sec['address'] + sec['size']:
            off = sec['offset'] + va - sec['address']
            return e.data[off:off+n]
    raise ValueError('Not file backed')

def u32(e, p):
    return struct.unpack('<I', rawread(e, p, 4))[0]

def leb(e, p, signed=False):
    result, shift = 0, 0
    while True:
        assert shift < 64
        b = rawread(e, p, 1)[0]
        p += 1
        result |= (b & 127) << shift
        shift += 7
        if not b & 128:
            break
    if signed and b & 64:
        result -= 1 << shift
    return result, p

def encoded(e, p, enc, data_base):
    start = p
    fmt, application = enc & 15, enc & 0x70
    assert enc != 0xff and application in (0, 0x10, 0x30)
    if fmt in (0, 3, 0xb):
        size = 8 if fmt == 0 else 4
        value = int.from_bytes(rawread(e, p, size), 'little', signed=fmt == 0xb)
        p += size
    elif fmt in (1, 9):
        value, p = leb(e, p, signed=fmt == 9)
    else:
        raise ValueError('Unsupported encoding format ' + hex(enc))
    value += start if application == 0x10 else data_base if application == 0x30 else 0
    # An indirect personality pointer is skipped, never dereferenced.
    return value, p

def cie(e, start):
    length = u32(e, start)
    assert 8 <= length < 256 and u32(e, start + 4) == 0
    p = start + 8
    version = rawread(e, p, 1)[0]
    p += 1
    assert version in (1, 3)
    aug = ''
    while True:
        c = rawread(e, p, 1)[0]
        p += 1
        if c == 0:
            break
        aug += chr(c)
        assert len(aug) < 16
    code_align, p = leb(e, p)
    data_align, p = leb(e, p, True)
    if version == 1:
        reg = rawread(e, p, 1)[0]
        p += 1
    else:
        reg, p = leb(e, p)
    assert aug.startswith('z')
    aug_len, p = leb(e, p)
    aug_end = p + aug_len
    fde_encoding = 0
    for char in aug[1:]:
        if char == 'P':
            enc = rawread(e, p, 1)[0]
            _, p = encoded(e, p + 1, enc, 0)
        elif char in ('L', 'R'):
            enc = rawread(e, p, 1)[0]
            p += 1
            if char == 'R':
                fde_encoding = enc
        elif char == 'S':
            pass
        else:
            raise ValueError('Unsupported augmentation ' + char)
    assert p == aug_end <= start + length + 4
    return {'startVA': start, 'bytes': length + 4, 'sha256': sha(rawread(e, start, length + 4)),
            'version': version, 'augmentation': aug, 'codeAlignment': code_align,
            'dataAlignment': data_align, 'returnRegister': reg,
            'FDEPointerEncoding': fde_encoding}

def main():
    dest = R / 'unwind-boundary-v1.json'
    assert not dest.exists()
    previous = json.loads((R / 'candidate-static-v1.json').read_text('utf8'))
    report = {'schema': 'rrp-palette-candidate-unwind-static-v1',
        'createdUTC': datetime.now(timezone.utc).isoformat(),
        'scriptSHA256': sha(Path(__file__).read_bytes()),
        'candidateEvidenceSHA256': sha((R / 'candidate-static-v1.json').read_bytes()),
        'runtimeStackUnwound': False, 'nativeExecuted': False, 'ABIs': {}}
    with zipfile.ZipFile(m.W / 'outputs/RUSSIA-RP-2.4.3.apk') as z:
        data = z.read('lib/arm64-v8a/libGame.so')
        assert sha(data) == m.m.PINS['arm64-v8a']['libGame.so']
        e = m.m.m.ELF(data)
        h = next(s for s in e.sections if s['name'] == '.eh_frame_hdr')
        base = h['address']
        version, ptr_enc, count_enc, table_enc = rawread(e, base, 4)
        assert version == 1
        frame, p = encoded(e, base + 4, ptr_enc, base)
        count, p = encoded(e, p, count_enc, base)
        assert 0 < count < 100000
        selected = None
        for i in range(count):
            start, p = encoded(e, p, table_enc, base)
            fde, p = encoded(e, p, table_enc, base)
            if start == 0x25c978:
                selected = (i, start, fde)
        assert p <= base + h['size'] and selected is not None
        index, start, fde = selected
        length = u32(e, fde)
        assert 8 <= length < 1024
        cie_start = fde + 4 - u32(e, fde + 4)
        c = cie(e, cie_start)
        pc_start, p = encoded(e, fde + 8, c['FDEPointerEncoding'], 0)
        pc_range, p = encoded(e, p, c['FDEPointerEncoding'] & 15, 0)
        assert pc_start == start == 0x25c978 and pc_start + pc_range == 0x25ca20
        report['ABIs']['arm64-v8a'] = {'GameSHA256': sha(data),
            'header': {'version': version, 'pointerEncoding': hex(ptr_enc),
                       'countEncoding': hex(count_enc), 'tableEncoding': hex(table_enc),
                       'tableEntries': count, 'sectionSHA256': sha(rawread(e, base, h['size']))},
            'selectedTableEntry': index, 'FDE': {'startVA': fde, 'bytes': length + 4,
                'sha256': sha(rawread(e, fde, length + 4)), 'codeStart': hex(pc_start),
                'codeEndExclusive': hex(pc_start + pc_range), 'codeBytes': pc_range}, 'CIE': c,
            'candidateStartAndSelectedEndMatchFDE': True}
        a32 = previous['ABIs']['armeabi-v7a']
        rows = a32['ARMExidxNeighborhood']
        hit = next(i for i, row in enumerate(rows) if row['functionStartCandidate'] == 0x1c85f0)
        assert rows[hit]['unwindWord'] != '0x1' and rows[hit + 1]['functionStartCandidate'] == 0x1c865c
        report['ABIs']['armeabi-v7a'] = {'GameSHA256': a32['GameSHA256'],
            'selectedEXIDXEntry': rows[hit], 'nextEntryStart': '0x1c865c',
            'candidateStartMatchesNonCANTUNWINDEntry': True,
            'selectedInstructionsEndExclusive': a32['selectedEnd'],
            'remainingEightBytesAreNotExecutedBySelectedTailBranch': True,
            'nextEntryIsNotIndependentExactExecutableEndProof': True}
    dest.write_text(json.dumps(report, indent=2) + '\n', encoding='utf8')
    print(json.dumps(report, indent=2))

if __name__ == '__main__':
    main()
