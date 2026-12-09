"""Finite exact Game skin eligibility leaves, with valid synthetic structures.

No Game process, draw selector, shader compiler, GL driver or hooks are run.
Offsets are established by pinned native accessors; they are not SDK type claims.
"""
from pathlib import Path
from datetime import datetime, timezone
import hashlib, importlib.util, json, struct, sys, zipfile
sys.dont_write_bytecode = True
R = Path(__file__).resolve().parent
W = R.parents[4]
VM_SOURCE = R.parent / 'probe_format_wrapper.py'
s = importlib.util.spec_from_file_location('rrp_skin_policy_vm', VM_SOURCE)
m = importlib.util.module_from_spec(s)
s.loader.exec_module(m)
from unicorn import UC_HOOK_CODE
USE = '_Z11UseSkinningPK10RpGeometry'
PRECISE = '_Z27_rpGeometryNeedsPreciseSkinPK10RpGeometryP6RpSkin'
GEOMETRY, SKIN, WEIGHTS = 0x2200000, 0x2210000, 0x2220000

def sha(b):
    return hashlib.sha256(b).hexdigest()

def float_from_bits(n):
    return struct.unpack('<f', struct.pack('<I', n))[0]

def main():
    dest = R / 'policy-finite-v1.json'
    assert not dest.exists()
    report = {'schema': 'rrp-skin-policy-finite-v1',
              'createdUTC': datetime.now(timezone.utc).isoformat(),
              'status': 'failed', 'scriptSHA256': sha(Path(__file__).read_bytes()),
              'VMSourceSHA256': sha(VM_SOURCE.read_bytes()),
              'scope': {'VMBytesPerABI': 0x4000000,
                        'syntheticGeometrySkinAndWeights': True,
                        'actualNativeLeafInstructions': True,
                        'actualMeshShaderFlagsOrDrawSelectionProven': False,
                        'AndroidOrGameProcess': False,
                        'GLDriverOrShaderExecution': False,
                        'runtimeHooks': False}, 'ABIs': {}}
    try:
        with zipfile.ZipFile(W / 'outputs/RUSSIA-RP-2.4.3.apk') as z:
            for abi, expected in m.PINS.items():
                raw = z.read('lib/' + abi + '/libGame.so')
                assert sha(raw) == expected
                vm = m.VM(raw, abi == 'arm64-v8a')
                external_hits = []
                def observer(u, pc, size, user):
                    if pc in vm.external:
                        external_hits.append(vm.external[pc])
                vm.u.hook_add(UC_HOOK_CODE, observer)
                e = vm.e
                pformat = '<Q' if vm.is64 else '<I'
                count_off, eligibility_off, weight_off = (0x1c, 0x18, 0x28) if vm.is64 else (0x14, 0x10, 0x18)
                # Literal operands captured in selected-flow-v1, read as data.
                threshold_va = 0x710ae8 if vm.is64 else 0x21f928
                threshold_raw = bytes(vm.u.mem_read(threshold_va, 4))
                threshold_bits = struct.unpack('<I', threshold_raw)[0]
                threshold = struct.unpack('<f', threshold_raw)[0]
                assert 0 < threshold < .25
                vm.u.mem_write(e.by_name['_rpSkinGlobals']['address'] + 8, struct.pack('<i', 128))
                def reset(has_skin=True):
                    vm.u.mem_write(GEOMETRY, bytes(256))
                    vm.u.mem_write(SKIN, bytes(256))
                    vm.u.mem_write(WEIGHTS, bytes(4096))
                    vm.u.mem_write(GEOMETRY + 128, struct.pack(pformat, SKIN if has_skin else 0))
                    vm.u.mem_write(SKIN + weight_off, struct.pack(pformat, WEIGHTS))
                rows = []
                use_cases = [('no-skin', False, 32, 32, 1, False),
                             ('32-of-32-on', True, 32, 32, 1, True),
                             ('33-of-32-on', True, 33, 32, 1, False),
                             ('32-of-64-on', True, 32, 64, 1, True),
                             ('32-of-32-off', True, 32, 32, 0, False)]
                for label, has_skin, bones, limit, enabled, wanted in use_cases:
                    reset(has_skin)
                    vm.u.mem_write(SKIN, struct.pack('<I', bones))
                    vm.u.mem_write(e.by_name['RQMaxBones']['address'], struct.pack('<I', limit))
                    vm.u.mem_write(e.by_name['UseGpuSkinning']['address'], struct.pack('<I', enabled))
                    vm.call(USE, [GEOMETRY])
                    actual = vm.u.reg_read(vm.regs[0])
                    assert actual == int(wanted), (abi, label, actual)
                    rows.append({'function': 'UseSkinning', 'case': label,
                                 'actual': bool(actual), 'passed': True})
                values = [('zero', 0.), ('below-literal', float_from_bits(threshold_bits - 1)),
                          ('at-literal', threshold), ('above-literal', float_from_bits(threshold_bits + 1)),
                          ('fourth-0.22865', .22865)]
                for count in (0, 1, 7, 8, 9, 16, 17):
                    for label, weight in values:
                        reset()
                        vm.u.mem_write(GEOMETRY + count_off, struct.pack('<I', count))
                        vm.u.mem_write(SKIN + eligibility_off, struct.pack('<I', 4))
                        # Put maximum on the last record to include SIMD/tail boundaries.
                        for i in range(count):
                            w = weight if i == count - 1 else 0.
                            vm.u.mem_write(WEIGHTS + i * 16, struct.pack('<4f', 1. - w, 0., 0., w))
                        vm.call(PRECISE, [GEOMETRY, SKIN])
                        actual = vm.u.reg_read(vm.regs[0])
                        wanted = count > 0 and weight >= threshold
                        assert actual == int(wanted), (abi, count, label, actual, wanted)
                        rows.append({'function': 'NeedsPreciseSkin', 'case': label,
                                     'vertices': count, 'maxFourthWeight': weight if count else None,
                                     'actual': bool(actual), 'passed': True})
                reset()
                vm.u.mem_write(GEOMETRY + count_off, struct.pack('<I', 1))
                vm.u.mem_write(SKIN + eligibility_off, struct.pack('<I', 3))
                vm.u.mem_write(WEIGHTS, struct.pack('<4f', .75, 0., 0., .25))
                vm.call(PRECISE, [GEOMETRY, SKIN])
                assert vm.u.reg_read(vm.regs[0]) == 0
                rows.append({'function': 'NeedsPreciseSkin', 'case': 'eligibility-word-3',
                             'actual': False, 'passed': True})
                assert not external_hits
                report['ABIs'][abi] = {'GameSHA256': expected,
                    'thresholdFloat32': threshold, 'thresholdBits': hex(threshold_bits),
                    'thresholdDataVA': hex(threshold_va),
                    'syntheticLayout': {'geometryPluginOffset': 128,
                        'geometryVertexCountOffset': count_off,
                        'skinPreciseEligibilityWordOffset': eligibility_off,
                        'skinWeightsPointerOffset': weight_off},
                    'undefinedExternalEntryHits': external_hits,
                    'cases': rows, 'caseCount': len(rows), 'passed': True}
                print(json.dumps({'abi': abi, 'threshold': threshold, 'cases': len(rows), 'passed': True}))
        report['status'] = 'passed'
    except Exception as error:
        report['failure'] = {'type': type(error).__name__, 'message': str(error)[:1500]}
    dest.write_text(json.dumps(report, indent=2) + '\n', encoding='utf8')
    print(json.dumps({'status': report['status'], 'failure': report.get('failure')}))
    return 0 if report['status'] == 'passed' else 1

if __name__ == '__main__':
    raise SystemExit(main())
