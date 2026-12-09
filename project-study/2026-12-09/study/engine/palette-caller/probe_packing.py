"""Finite actual bounded Game packer -> actual palette setter chain.

Entry points are supported by current unwind metadata and pinned instructions.
Only synthetic count descriptors and valid affine matrices are passed. No C++
type name, actual animated hierarchy, draw selection, GL or Game is assumed.
"""
from pathlib import Path
from datetime import datetime, timezone
import hashlib, importlib.util, json, math, struct, sys, zipfile
sys.dont_write_bytecode = True
R = Path(__file__).resolve().parent
W = R.parents[4]
VM_SOURCE = R.parent / 'probe_format_wrapper.py'
s = importlib.util.spec_from_file_location('rrp_palette_packing_vm', VM_SOURCE)
m = importlib.util.module_from_spec(s)
s.loader.exec_module(m)
from unicorn import UC_HOOK_CODE
SET = '_Z19emu_SkinSetMatricesPfi'
GET = '_Z27emu_InternalSkinGetMatricesv'
COUNT = '_Z30emu_InternalSkinGetVectorCountv'
CLEAR = '_Z26emu_InternalSkinClearDirtyv'
DESCRIPTOR, INPUT = 0x2200000, 0x2210000
MARKERS = (0x11223344, 0x55667788, 0x99aabbcc, 0xddeeff00)

def sha(b):
    return hashlib.sha256(b).hexdigest()

def matrix_bytes(basis, pos):
    return b''.join(struct.pack('<3fI', *v, word) for v, word in zip((*basis, pos), MARKERS))

def main():
    dest = R / 'packing-finite-v1.json'
    assert not dest.exists()
    static = json.loads((R / 'candidate-static-v1.json').read_text('utf8'))
    unwind = json.loads((R / 'unwind-boundary-v1.json').read_text('utf8'))
    assert unwind['ABIs']['arm64-v8a']['candidateStartAndSelectedEndMatchFDE']
    assert unwind['ABIs']['armeabi-v7a']['candidateStartMatchesNonCANTUNWINDEntry']
    report = {'schema': 'rrp-native-palette-packing-finite-v1',
        'createdUTC': datetime.now(timezone.utc).isoformat(), 'status': 'failed',
        'scriptSHA256': sha(Path(__file__).read_bytes()),
        'VMSourceSHA256': sha(VM_SOURCE.read_bytes()),
        'unwindEvidenceSHA256': sha((R / 'unwind-boundary-v1.json').read_bytes()),
        'scope': {'VMBytesPerABI': 0x4000000, 'syntheticDescriptorsAndMatrices': True,
                  'nativePackerAndSetterInstructionsExecuted': True,
                  'memcpyExplicitBoundedModel': True,
                  'CPlusPlusTypeNameOrActualHierarchyProven': False,
                  'actualSkinningMatrixPreparationOrDrawSelectorProven': False,
                  'GLDriverShaderAndroidOrGameExecuted': False, 'hooksInstalled': False},
        'ABIs': {}}
    try:
        with zipfile.ZipFile(W / 'outputs/RUSSIA-RP-2.4.3.apk') as z:
            for abi, expected in m.PINS.items():
                raw = z.read('lib/' + abi + '/libGame.so')
                assert sha(raw) == expected
                vm = m.VM(raw, abi == 'arm64-v8a')
                candidate = static['ABIs'][abi]
                entry = int(candidate['candidateStart'], 16)
                assert sha(vm.e.bytes(entry, candidate['bytes'])) == candidate['codeSHA256']
                if vm.is64:
                    scratch = 0x894810
                else:
                    relative = struct.unpack('<I', bytes(vm.u.mem_read(0x1c8654, 4)))[0]
                    scratch = (0x1c8608 + relative) & 0xffffffff
                name = '_study_validated_bounded_palette_packer'
                # This adds a test metadata label, never modifies instructions.
                vm.e.by_name[name] = {'address': entry | (0 if vm.is64 else 1)}
                setter_entry = vm.e.by_name[SET]['address'] & ~1
                events, external = [], []
                def observer(u, pc, size, user):
                    if pc in vm.external:
                        external.append(vm.external[pc])
                    if (pc & ~1) == setter_entry:
                        src, count = vm.arg(0), vm.arg(1)
                        assert 0 < count <= 32
                        events.append({'source': src, 'boneCount': count,
                                       'payloadSHA256': sha(bytes(u.mem_read(src, count * 48)))})
                vm.u.hook_add(UC_HOOK_CODE, observer)
                rows = []
                for count in (1, 2, 32):
                    vm.u.mem_write(DESCRIPTOR, bytes(64))
                    vm.u.mem_write(DESCRIPTOR + 4, struct.pack('<i', count))
                    source, wanted, matrices = bytearray(), bytearray(), []
                    for i in range(count):
                        basis = ((1. + i / 8., .5, -1.), (-.25, 2. + i / 16., 1.), (1., -2., 1.5))
                        pos = (10. + i, -20. - i / 4., 30. + i / 2.)
                        raw_matrix = matrix_bytes(basis, pos)
                        source.extend(raw_matrix)
                        # Byte oracle independent of scalar float arithmetic.
                        wanted.extend(b''.join(raw_matrix[o:o+4] for o in (0, 16, 32, 48, 4, 20, 36, 52, 8, 24, 40, 56)))
                        matrices.append((basis, pos))
                    vm.u.mem_write(INPUT, bytes(source) + b'\x5a' * 64)
                    vm.u.mem_write(scratch, b'\xa5' * (count * 48 + 64))
                    storage = vm.e.by_name['skin_map']['address']
                    vm.u.mem_write(storage, b'\xc3' * vm.e.by_name['skin_map']['size'])
                    events.clear()
                    vm.call(CLEAR, [])
                    vm.call(name, [DESCRIPTOR, INPUT])
                    assert len(events) == 1 and events[0]['source'] == scratch and events[0]['boneCount'] == count
                    actual = bytes(vm.u.mem_read(storage, len(wanted)))
                    assert actual == bytes(wanted)
                    assert bytes(vm.u.mem_read(scratch, len(wanted))) == actual
                    assert bytes(vm.u.mem_read(scratch + len(wanted), 64)) == b'\xa5' * 64
                    assert bytes(vm.u.mem_read(INPUT, len(source) + 64)) == bytes(source) + b'\x5a' * 64
                    vm.call(GET, [])
                    assert vm.u.reg_read(vm.regs[0]) == storage
                    vm.call(COUNT, [])
                    assert vm.u.reg_read(vm.regs[0]) == count * 3
                    checks = []
                    for i, (basis, pos) in enumerate(matrices):
                        palette = struct.unpack_from('<12f', actual, i * 48)
                        for point in ((0., 0., 0.), (1.25, -2.5, 3.75)):
                            xyz = [math.fsum(a * b for a, b in zip((*point, 1.), palette[j*4:j*4+4])) for j in range(3)]
                            oracle = [math.fsum([basis[j][k] * point[j] for j in range(3)] + [pos[k]]) for k in range(3)]
                            assert xyz == oracle
                            checks.append({'matrixIndex': i, 'point': point, 'XYZ': xyz, 'passed': True})
                    rows.append({'matrixCount': count, 'inputBytes': len(source),
                        'packedBytes': len(actual), 'packedSHA256': sha(actual),
                        'scratchAndSetterOutputMatchByteOracle': True,
                        'opaqueWordsExcluded': True, 'inputAndTrailingScratchPreserved': True,
                        'setterBoundary': dict(events[0]), 'GLSLRowVectorMathChecks': checks, 'passed': True})
                assert len(external) == 3 and all(n in ('memcpy', '__aeabi_memcpy4', '__aeabi_memcpy') for n in external)
                report['ABIs'][abi] = {'GameSHA256': expected,
                    'entryAndCodePin': {'entryVA': hex(entry), 'codeBytes': candidate['bytes'], 'codeSHA256': candidate['codeSHA256']},
                    'externalEntryHits': external, 'cases': rows, 'caseGroups': len(rows),
                    'nativePackedPointMathChecks': sum(len(r['GLSLRowVectorMathChecks']) for r in rows), 'passed': True}
                print(json.dumps({'abi': abi, 'caseGroups': len(rows),
                                  'pointMathChecks': report['ABIs'][abi]['nativePackedPointMathChecks'], 'passed': True}))
        report['status'] = 'passed'
    except Exception as error:
        report['failure'] = {'type': type(error).__name__, 'message': str(error)[:1500]}
    dest.write_text(json.dumps(report, indent=2) + '\n', encoding='utf8')
    print(json.dumps({'status': report['status'], 'failure': report.get('failure')}))
    return 0 if report['status'] == 'passed' else 1

if __name__ == '__main__':
    raise SystemExit(main())
