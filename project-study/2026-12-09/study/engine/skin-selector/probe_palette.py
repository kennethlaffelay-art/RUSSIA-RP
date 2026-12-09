"""Finite palette copy/getter leaves and independent GLSL packing arithmetic.

Tests the producer-side copies with explicit memcpy semantics. No queue consumer,
GL uniforms, physical GPU, complete matrix preparation, or Game scene is run.
"""
from pathlib import Path
from datetime import datetime, timezone
import hashlib, importlib.util, json, math, struct, sys, zipfile
sys.dont_write_bytecode = True
R = Path(__file__).resolve().parent
W = R.parents[4]
VM_SOURCE = R.parent / 'probe_format_wrapper.py'
s = importlib.util.spec_from_file_location('rrp_skin_palette_vm', VM_SOURCE)
m = importlib.util.module_from_spec(s)
s.loader.exec_module(m)
from unicorn import UC_HOOK_CODE
SET = '_Z19emu_SkinSetMatricesPfi'
GET = '_Z27emu_InternalSkinGetMatricesv'
COUNT = '_Z30emu_InternalSkinGetVectorCountv'
DIRTY = '_Z29emu_InternalSkinMatricesDirtyv'
CLEAR = '_Z26emu_InternalSkinClearDirtyv'
INPUT = 0x2200000

def sha(b):
    return hashlib.sha256(b).hexdigest()

def main():
    dest = R / 'palette-finite-v2.json'
    assert not dest.exists()
    report = {'schema': 'rrp-skin-palette-leaves-finite-v2',
              'createdUTC': datetime.now(timezone.utc).isoformat(), 'status': 'failed',
              'scriptSHA256': sha(Path(__file__).read_bytes()),
              'VMSourceSHA256': sha(VM_SOURCE.read_bytes()),
              'scope': {'VMBytesPerABI': 0x4000000, 'syntheticPalettes': True,
                        'actualNativeProducerAndGetterInstructions': True,
                        'memcpyExplicitBoundedModel': True,
                        'GLSLResultsAreIndependentCPUArithmetic': True,
                        'actualNativeMatrixPackCallerProven': False,
                        'shaderOrQueueConsumerExecuted': False,
                        'GLDriverAndroidOrGameProcess': False}, 'ABIs': {}}
    try:
        with zipfile.ZipFile(W / 'outputs/RUSSIA-RP-2.4.3.apk') as z:
            for abi, expected in m.PINS.items():
                raw = z.read('lib/' + abi + '/libGame.so')
                assert sha(raw) == expected
                vm = m.VM(raw, abi == 'arm64-v8a')
                hits, rows = [], []
                def observer(u, pc, size, user):
                    if pc in vm.external:
                        hits.append(vm.external[pc])
                vm.u.hook_add(UC_HOOK_CODE, observer)
                storage = vm.e.by_name['skin_map']
                assert storage['size'] == 6144
                for count in (1, 2, 32):
                    n = 48 * count
                    payload = struct.pack('<' + 'f' * (n // 4), *[i / 16. + .25 for i in range(n // 4)])
                    vm.u.mem_write(storage['address'], b'\xa5' * storage['size'])
                    vm.u.mem_write(INPUT, payload + b'\x5a' * 64)
                    vm.call(CLEAR, [])
                    vm.call(DIRTY, [])
                    assert vm.u.reg_read(vm.regs[0]) == 0
                    vm.call(SET, [INPUT, count])
                    assert bytes(vm.u.mem_read(storage['address'], n)) == payload
                    assert bytes(vm.u.mem_read(storage['address'] + n, storage['size'] - n)) == b'\xa5' * (storage['size'] - n)
                    assert bytes(vm.u.mem_read(INPUT, n + 64)) == payload + b'\x5a' * 64
                    vm.call(GET, [])
                    assert vm.u.reg_read(vm.regs[0]) == storage['address']
                    vm.call(COUNT, [])
                    assert vm.u.reg_read(vm.regs[0]) == count * 3
                    vm.call(DIRTY, [])
                    assert vm.u.reg_read(vm.regs[0]) == 1
                    rows.append({'boneCount': count, 'copiedBytes': n,
                                 'vectorCount': count * 3, 'payloadSHA256': sha(payload),
                                 'sourceAndTrailingStoragePreserved': True,
                                 'dirtyFlagSet': True, 'passed': True})
                assert len(hits) == 3 and all(n in ('memcpy', '__aeabi_memcpy', '__aeabi_memcpy4') for n in hits), hits
                report['ABIs'][abi] = {'GameSHA256': expected,
                    'storageSymbol': {'name': storage['name'], 'bytes': storage['size']},
                    'externalEntryHits': hits, 'cases': rows, 'passed': True}
                print(json.dumps({'abi': abi, 'cases': len(rows), 'passed': True}))
        math_cases = []
        for label, basis, pos in [
                ('translation', ((1., 0., 0.), (0., 1., 0.), (0., 0., 1.)), (10., 20., 30.)),
                ('shear', ((2., .5, -1.), (-.25, 3., 2.), (4., -2., 1.5)), (10., -20., 30.)),
                ('Z90', ((0., 1., 0.), (-1., 0., 0.), (0., 0., 1.)), (-7., 9., 2.))]:
            # GLSL matrix columns loaded from three Bones vec4 values; row-vector multiply.
            bones = [[basis[j][i] for j in range(3)] + [pos[i]] for i in range(3)]
            for point in [(0., 0., 0.), (1., 0., 0.), (0., 1., 0.), (1.25, -2.5, 3.75)]:
                glsl = [math.fsum(a * b for a, b in zip((*point, 1.), col)) for col in bones]
                reference = [math.fsum([basis[j][i] * point[j] for j in range(3)] + [pos[i]]) for i in range(3)]
                assert glsl == reference
                math_cases.append({'matrix': label, 'position': point, 'BonesThreeVec4': bones,
                                   'GLSLRowVectorProductXYZ': glsl, 'nativeLayoutMathXYZ': reference,
                                   'passed': True})
        report['packingMathCases'] = math_cases
        report['status'] = 'passed'
    except Exception as error:
        report['failure'] = {'type': type(error).__name__, 'message': str(error)[:1500]}
    dest.write_text(json.dumps(report, indent=2) + '\n', encoding='utf8')
    print(json.dumps({'status': report['status'], 'failure': report.get('failure')}))
    return 0 if report['status'] == 'passed' else 1

if __name__ == '__main__':
    raise SystemExit(main())
