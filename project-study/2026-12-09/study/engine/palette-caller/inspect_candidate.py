"""Bounded static palette setter caller candidate, without assumed prototype.

Reads current APK members. No executable files are extracted or loaded on host.
Unwind entries are recorded as metadata, not automatically treated as complete
function extents or as authorization to execute a guessed entry point.
"""
from pathlib import Path
from datetime import datetime, timezone
import hashlib, importlib.util, json, struct, sys, zipfile
sys.dont_write_bytecode = True
R = Path(__file__).resolve().parent
W = R.parents[4]
H = R.parent / 'skin-selector/inspect_symbols.py'
s = importlib.util.spec_from_file_location('rrp_palette_symbols', H)
m = importlib.util.module_from_spec(s)
s.loader.exec_module(m)

def sha(b):
    return hashlib.sha256(b).hexdigest()

def prel31(word, at):
    value = word & 0x7fffffff
    if value & 0x40000000:
        value -= 0x80000000
    return (at + value) & 0xffffffff

def main():
    dest = R / 'candidate-static-v1.json'
    assert not dest.exists()
    report = {'schema': 'rrp-palette-caller-candidate-static-v1',
              'createdUTC': datetime.now(timezone.utc).isoformat(),
              'scriptSHA256': sha(Path(__file__).read_bytes()),
              'symbolHelperSHA256': sha(H.read_bytes()),
              'nativeExecution': False, 'ABIs': {}}
    with zipfile.ZipFile(W / 'outputs/RUSSIA-RP-2.4.3.apk') as z:
        for abi, expected in m.PINS.items():
            data = z.read('lib/' + abi + '/libGame.so')
            assert sha(data) == expected['libGame.so']
            elf = m.m.ELF(data)
            begin, end, callsite = (0x25c978, 0x25ca20, 0x25ca1c) if elf.bits == 64 else (0x1c85f0, 0x1c8654, 0x1c8650)
            assert end - begin < 512
            code = elf.bytes(begin, end - begin)
            ins = m.m.disassemble(elf, {'address': begin | (0 if elf.bits == 64 else 1), 'size': len(code)})
            assert any(int(x['address'], 16) == callsite for x in ins)
            nearby = [dict(x) for x in elf.symbols if x['section'] and begin - 64 <= (x['address'] & ~1) <= end + 64]
            unwind_sections = [dict(x) for x in elf.sections if x['name'] in ('.ARM.exidx', '.ARM.extab', '.eh_frame', '.eh_frame_hdr', '.symtab')]
            entries = []
            for sec in unwind_sections:
                if sec['name'] != '.ARM.exidx':
                    continue
                all_entries = []
                for off in range(sec['offset'], sec['offset'] + sec['size'], 8):
                    va = sec['address'] + off - sec['offset']
                    start_word, unwind_word = struct.unpack_from('<II', data, off)
                    all_entries.append({'entryVA': va, 'functionStartCandidate': prel31(start_word, va), 'unwindWord': hex(unwind_word)})
                for i, row in enumerate(all_entries):
                    stop = all_entries[i + 1]['functionStartCandidate'] if i + 1 < len(all_entries) else 0xffffffff
                    if row['functionStartCandidate'] <= callsite < stop:
                        entries = all_entries[max(0, i - 1):i + 3]
                        break
            report['ABIs'][abi] = {'GameSHA256': expected['libGame.so'],
                'candidateStart': hex(begin), 'selectedEnd': hex(end),
                'bytes': len(code), 'codeSHA256': sha(code), 'instructions': ins,
                'nearbyDefinedDynamicSymbols': nearby, 'unwindSections': unwind_sections,
                'ARMExidxNeighborhood': entries,
                'candidatePrototypeEstablished': False,
                'candidateFunctionExtentEstablished': False}
            print(json.dumps({'abi': abi, 'bytes': len(code), 'instructions': ins,
                              'unwindSections': unwind_sections, 'ARMExidxNeighborhood': entries}, indent=2))
    dest.write_text(json.dumps(report, indent=2) + '\n', encoding='utf8')

if __name__ == '__main__':
    main()
