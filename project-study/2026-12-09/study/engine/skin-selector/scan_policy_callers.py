"""Linear static call candidates for selected skin leaves, not a dynamic trace.

No assertion of complete indirect edges, runtime hooks, or mixed-mode code scan.
Only bounded caller bodies found from selected direct/PLT edges are retained.
"""
from pathlib import Path
from datetime import datetime, timezone
import bisect, hashlib, importlib.util, json, struct, sys, zipfile
sys.dont_write_bytecode = True
R = Path(__file__).resolve().parent
s = importlib.util.spec_from_file_location('rrp_skin_policy_static', R / 'inspect_policy.py')
m = importlib.util.module_from_spec(s)
s.loader.exec_module(m)
NAMES = ['_Z11UseSkinningPK10RpGeometry',
         '_Z27_rpGeometryNeedsPreciseSkinPK10RpGeometryP6RpSkin',
         '_Z38_rpSkinOpenGLSkinPlatformGetMaxWeightsPK6RpSkin',
         '_Z19emu_SkinSetMatricesPfi',
         '_ZN9ES2Shader16SetBonesConstantEiPKf']

def sha(b):
    return hashlib.sha256(b).hexdigest()

def main():
    dest = R / 'caller-candidates-v1.json'
    assert not dest.exists()
    result = {'schema': 'rrp-skin-static-caller-candidates-v1',
              'createdUTC': datetime.now(timezone.utc).isoformat(),
              'scriptSHA256': sha(Path(__file__).read_bytes()),
              'scope': {'linearTextScanOnly': True, 'nativeExecution': False,
                        'indirectEdgesComplete': False, 'liveHooksResolved': False}, 'ABIs': {}}
    with zipfile.ZipFile(m.m.W / 'outputs/RUSSIA-RP-2.4.3.apk') as z:
        for abi, libs in m.m.PINS.items():
            data = z.read('lib/' + abi + '/libGame.so')
            assert sha(data) == libs['libGame.so']
            e = m.m.m.ELF(data)
            relocations = {}
            for sec in e.sections:
                if sec['type'] not in (4, 9):
                    continue
                for off in range(sec['offset'], sec['offset'] + sec['size'], sec['entsize']):
                    address, info = struct.unpack_from('<QQ' if e.bits == 64 else '<II', data, off)
                    idx = info >> (32 if e.bits == 64 else 8)
                    if idx < len(e.symbols):
                        relocations[address] = e.symbols[idx]['name']
            targets = {e.by_name[n]['address'] & ~1: n for n in NAMES}
            plt = next(s for s in e.sections if s['name'] == '.plt')
            for address in range(plt['address'], plt['address'] + plt['size'], 16 if e.bits == 64 else 4):
                target = m.graph.consumer.imported_target(e, address, relocations)
                if target and target['symbol'] in NAMES:
                    targets[address] = target['symbol']
                    if e.bits == 32 and address >= plt['address'] + 4 and e.bytes(address - 4, 4) == bytes.fromhex('7847c046'):
                        targets[address - 4] = target['symbol']
            functions = sorted([s for s in e.symbols if s['section'] and s['type'] == 2 and s['size']],
                               key=lambda s: s['address'] & ~1)
            starts = [s['address'] & ~1 for s in functions]
            text = next(s for s in e.sections if s['name'] == '.text')
            c = m.graph.audit.capstone
            md = c.Cs(c.CS_ARCH_ARM64, c.CS_MODE_ARM) if e.bits == 64 else c.Cs(c.CS_ARCH_ARM, c.CS_MODE_THUMB)
            md.skipdata = True
            rows, callers, count = [], {}, 0
            for address, size, op, args in md.disasm_lite(e.bytes(text['address'], text['size']), text['address']):
                count += 1
                if op not in ('bl', 'blx', 'b', 'b.w') or not args.startswith('#0x'):
                    continue
                target = targets.get(int(args[1:], 16))
                if not target:
                    continue
                idx = bisect.bisect_right(starts, address) - 1
                caller = functions[idx] if idx >= 0 else None
                contained = caller and starts[idx] <= address < starts[idx] + caller['size']
                name = caller['name'] if contained else None
                rows.append({'callsiteVA': hex(address), 'opcode': op, 'target': target,
                             'containingDynamicSymbol': name})
                if name and name not in callers:
                    assert caller['size'] < 65536
                    _, iv = m.graph.inventory(data, [name])
                    f = iv['functions'][name]
                    f['codeSHA256'] = sha(e.bytes(f['address'], f['size']))
                    callers[name] = f
            result['ABIs'][abi] = {'GameSHA256': libs['libGame.so'],
                'linearInstructionOrDataItems': count,
                'directOrPLTTargetAddresses': {hex(a): n for a, n in targets.items()},
                'callCandidates': rows, 'callerBodies': callers}
            print(json.dumps({'abi': abi, 'callCandidates': len(rows),
                              'callers': [{'name': n, 'bytes': f['size']} for n, f in callers.items()]}))
    dest.write_text(json.dumps(result, indent=2) + '\n', encoding='utf8')

if __name__ == '__main__':
    main()
