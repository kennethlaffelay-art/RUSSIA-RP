"""Finite positive post-hierarchy-lookup ProcessAttach slice.
Actual ProjectMatrix and Scale execute; Rotate is a recorded non-mutating boundary.
Stops before entity SetMatrix/RenderWare update. No live bone pose or accessory is created.
"""
from pathlib import Path
from datetime import datetime, timezone
import hashlib, importlib.util, json, math, struct, sys, zipfile
sys.dont_write_bytecode = True
OUT = Path(__file__).resolve().parent
spec = importlib.util.spec_from_file_location('rrp_accessory_static_base', OUT / 'inspect_accessory.py')
base = importlib.util.module_from_spec(spec)
spec.loader.exec_module(base)
chain = base.chain
from unicorn.arm64_const import *
from unicorn.arm_const import *
PROJECT = '_Z13ProjectMatrixP7CVectorP7CMatrixS0_'
SCALE = '_Z13RwMatrixScaleP11RwMatrixTagP5RwV3d'
ROTATE = '_Z14RwMatrixRotateP11RwMatrixTagP7CVectorf15RwOpCombineType'
SET = '_ZN10CPlaceable9SetMatrixER7CMatrix'

def sha(data):
    return hashlib.sha256(data).hexdigest()

def matrix_bytes(groups):
    opaque = [0x1236567f, 0x9abcdef0, 0x13572468, 0x24681357]
    return b''.join(struct.pack('<fffI', *vector, opaque[index]) for index, vector in enumerate(groups))

class TransformFixture(base.base.Fixture):
    def hook(self, u, pc, size, user):
        name = self.syms.get(pc & ~1) or self.ext.get(pc & ~1)
        if name == PROJECT:
            self.events.append({'boundary': 'Actual-MP-ProjectMatrix-entry', 'localOffset': list(struct.unpack('<fff', bytes(u.mem_read(self.arg(2), 12))))})
            return
        if name == ROTATE:
            if self.is64:
                angle = struct.unpack('<f', struct.pack('<I', u.reg_read(UC_ARM64_REG_S0)))[0]
                combine = self.arg(2)
            else:
                angle = struct.unpack('<f', struct.pack('<I', self.arg(2)))[0]
                combine = self.arg(3)
            self.events.append({'boundary': 'RwMatrixRotate-not-executed-nonmutating-stub', 'axis': list(struct.unpack('<fff', bytes(u.mem_read(self.arg(1), 12)))), 'anglePassedUnchanged': angle, 'combineSelector': combine})
            self.ret()
            return
        if name == SCALE:
            self.events.append({'boundary': 'Actual-MP-RwMatrixScale-entry', 'scale': list(struct.unpack('<fff', bytes(u.mem_read(self.arg(1), 12))))})
            return
        if name == SET:
            body = bytes(u.mem_read(self.arg(1), 64))
            self.events.append({'boundary': 'Entity-SetMatrix-not-executed', 'entityPointer': hex(self.arg(0)), 'matrix64Hex': body.hex(), 'vectorGroups': [list(struct.unpack_from('<fff', body, index * 16)) for index in range(4)], 'fourthWordsHex': [hex(struct.unpack_from('<I', body, index * 16 + 12)[0]) for index in range(4)]})
            self.stopreason = 'Captured entity matrix boundary before world/RW update'
            u.emu_stop()
            return
        if name in self.ext.values():
            raise AssertionError('Unexpected external ' + str(name))

    def run(self, label, groups, offset, rotation, scale):
        self.events = []
        self.stopreason = None
        self.phase = 'post-lookup-transform'
        sp, hierarchy, matrices, wrapper, entity = 0x4000000, 0x6000000, 0x6100000, 0x6200000, 0x6300000
        self.u.reg_write(self.sp, sp)
        self.u.reg_write(self.lr, 0x7000000)
        self.u.mem_write(sp, b'\0' * 0x200)
        self.u.mem_write(hierarchy, b'\0' * 64)
        self.u.mem_write(hierarchy + 8, struct.pack(self.pf, matrices))
        source = matrix_bytes(groups)
        self.u.mem_write(matrices, source)
        self.u.mem_write(wrapper + (0x380 if self.is64 else 0x2b4), struct.pack(self.pf, entity))
        if self.is64:
            start = 0x1ebcec
            for register, value in ((UC_ARM64_REG_X20, hierarchy), (UC_ARM64_REG_X21, 0), (UC_ARM64_REG_X22, wrapper), (UC_ARM64_REG_X26, sp + 0x60), (UC_ARM64_REG_X27, sp + 0x20), (UC_ARM64_REG_W28, 0x3f800000)):
                self.u.reg_write(register, value)
            self.u.mem_write(sp + 0x68, struct.pack('<fff', *offset))
            self.u.mem_write(sp + 0x74, struct.pack('<fff', *rotation))
            self.u.mem_write(sp + 0x80, struct.pack('<fff', *scale))
        else:
            start = 0x15292b
            for register, value in ((UC_ARM_REG_R5, hierarchy), (UC_ARM_REG_R9, 0), (UC_ARM_REG_R8, wrapper), (UC_ARM_REG_S16, 0x461c4000)):
                self.u.reg_write(register, value)
            self.u.mem_write(sp, struct.pack('<III', sp + 0x70, sp + 0x58, sp + 0x88))
            self.u.mem_write(sp + 0x70, struct.pack('<fff', *offset))
            self.u.mem_write(sp + 0x7c, struct.pack('<fff', *rotation))
            self.u.mem_write(sp + 0x88, struct.pack('<fff', *scale))
        self.u.emu_start(start, 0x7000000, count=100000)
        captures = [event for event in self.events if event['boundary'] == 'Entity-SetMatrix-not-executed']
        assert len(captures) == 1, hex(self.u.reg_read(self.pc))
        capture = captures[0]
        expected_position = [groups[3][axis] + sum(groups[index][axis] * offset[index] for index in range(3)) for axis in range(3)]
        assert all(math.isclose(left, right, rel_tol=1e-6, abs_tol=1e-5) for left, right in zip(capture['vectorGroups'][3], expected_position))
        calls = [event for event in self.events if event['boundary'].startswith('RwMatrixRotate-')]
        expected_calls = [(axis, angle) for axis, angle in zip(((1, 0, 0), (0, 1, 0), (0, 0, 1)), rotation) if angle != 0]
        assert len(calls) == len(expected_calls)
        for call, (axis, angle) in zip(calls, expected_calls):
            assert call['axis'] == list(axis) and call['anglePassedUnchanged'] == angle and call['combineSelector'] == 1
        for index in range(3):
            expected = [component * scale[index] for component in groups[index]]
            assert all(math.isclose(left, right, rel_tol=1e-6, abs_tol=1e-5) for left, right in zip(capture['vectorGroups'][index], expected))
        original_words = [struct.unpack_from('<I', source, index * 16 + 12)[0] for index in range(4)]
        assert capture['fourthWordsHex'] == [hex(original_words[0] & ~0x20003)] + [hex(value) for value in original_words[1:]]
        assert bytes(self.u.mem_read(matrices, 64)) == source
        return {'fixture': label, 'nativeSliceStart': hex(start), 'boneMatrixInput64Hex': source.hex(), 'localOffset': offset, 'rotationInputs': rotation, 'scaleInputs': scale, 'expectedWorldPosition': expected_position, 'RotateBodyExecuted': False, 'fullFinalOrientationWithNonzeroRotationProved': False, 'sourceBoneMatrixUnmodified': True, 'events': list(self.events)}

def main():
    result = {'schema': 'rrp-accessory-post-lookup-transform-slice-v1', 'createdUTC': datetime.now(timezone.utc).isoformat(), 'status': 'passed', 'AndroidGameBonePoseAttachmentOrWorldUpdateExecuted': False, 'ABIs': {}}
    cases = [('translated-identity', [(1, 0, 0), (0, 1, 0), (0, 0, 1), (10, 20, 30)], (1, 2, 3), (0, 0, 0), (1, 1, 1)), ('rotated-bone-local-offset-and-nonuniform-scale', [(0, 1, 0), (-1, 0, 0), (0, 0, 1), (10, 20, 30)], (2, 3, 4), (0, 0, 0), (2, 3, 4)), ('Euler-request-order-only', [(1, 0, 0), (0, 1, 0), (0, 0, 1), (10, 20, 30)], (1, 2, 3), (10, 20, 30), (1.25, 0.75, 1.5))]
    with zipfile.ZipFile(base.WS / 'outputs/RUSSIA-RP-2.4.3.apk') as apk:
        for abi, expected in base.base.base.base.MPPINS.items():
            data = apk.read('lib/' + abi + '/libmultiplayer.so')
            assert sha(data) == expected
            fixture = TransformFixture(data)
            rows = [fixture.run(*case) for case in cases]
            result['ABIs'][abi] = {'MPSHA256': expected, 'cases': rows}
            print(json.dumps({'abi': abi, 'cases': len(rows), 'actualProjectAndScale': True, 'rotationBoundaryOnly': True}), flush=True)
    result['findings'] = ['The actual post-lookup caller copies one supplied hierarchy matrix, computes world position from bone basis/local offset plus bone translation, and writes that translation before rotation/scale calls.', 'Nonzero Euler inputs are requested in X then Y then Z order, each with numeric combine selector1. Rotate is a recorded non-mutating boundary, so complete final orientation is deliberately not claimed.', 'Actual MP Scale scales the three basis vectors separately and preserves position. It clears flags bits0,1,17 in the fourth word at byte12; other tested opaque fourth words are preserved.', 'The source hierarchy matrix stays unchanged. Entity SetMatrix and all later world/RW update calls are stopped.']
    result['limits'] = ['Finite slice starts after a controlled valid hierarchy/index lookup and object callback; it does not produce actual bone matrices or create/access a real ped/accessory.', 'For nonzero rotation fixtures, basis values reflect the explicit no-op Rotate model, not actual rotated orientation. Only rotation call order/axis/angle/combine arguments are proved.', 'No network RPC, native hierarchy lifetime, animation, entity setter, GPU or physical alignment is exercised.', 'Root CMatrix/skin leaf proof is referenced by hash; its arithmetic is not rerun or expanded into bone-pose claims.']
    matrix = base.WS / 'work/project-study-20261209/study/engine/matrix-layout/matrix-proof-v2.json'
    result['rootMatrixLeafReference'] = {'path': matrix.relative_to(base.WS).as_posix(), 'sha256': sha(matrix.read_bytes()), 'scope': 'Previously sealed four V3D groups/point layout; not actual bone matrix production.'}
    result['dependencies'] = [{'path': path.relative_to(base.WS).as_posix(), 'sha256': sha(path.read_bytes())} for path in (Path(__file__), OUT / 'inspect_accessory.py')]
    destination = OUT / 'transform-slice-proof-v1.json'
    assert not destination.exists()
    destination.write_text(json.dumps(result, indent=2) + '\n', encoding='utf8')
    print(json.dumps({'bytes': destination.stat().st_size, 'sha256': sha(destination.read_bytes())}), flush=True)

if __name__ == '__main__':
    main()
