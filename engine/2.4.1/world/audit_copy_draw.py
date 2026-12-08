"""Read-only/source-pinned ALT copy shader/typed consumer evidence both ABIs.

Actual ctor and draw consumer run in a finite ARM VM. Shader source is captured
after the packaged Game source rewriter, before original GL Build. No real Game
or runtime hook installed. This is not a live HUD-isolation claim.
"""
import importlib.util
import json
import pathlib
import struct
import sys
import zipfile

sys.dont_write_bytecode = True
HERE = pathlib.Path(__file__).resolve().parent
WS = HERE.parents[2]
sys.path.insert(0, str(HERE))
import audit_queue as audit
import capture_immediate_queue as immediate
import capture_native_mips as arm


def cstring(u, pointer):
    raw = bytes(u.mem_read(pointer, 32769))
    n = raw.find(b'\0')
    if not 0 <= n <= 32768:
        raise ValueError('Native shader literal exceeds bound')
    return raw[:n].decode('ascii')


def source_capture32(data, vs, fs):
    u, e = arm.machine(data)
    u.mem_write(0x2000000, fs.encode() + b'\0')
    u.mem_write(0x2010000, vs.encode() + b'\0')
    u.reg_write(arm.UC_ARM_REG_R0, 0x2100000)
    u.reg_write(arm.UC_ARM_REG_R1, 0x2000000)
    u.reg_write(arm.UC_ARM_REG_R2, 0x2010000)
    u.reg_write(arm.UC_ARM_REG_LR, 0x7000000)
    names = {((s['address'] if s['section'] else 0x1000000 + 16 * i) & ~1): s['name'] for i, s in enumerate(e.symbols)}
    plt = next(s for s in e.sections if s['name'] == '.plt')
    result = {}
    def hook(uc, pc, size, user):
        if pc == 0x1ccb88:
            result.update(vertex=cstring(u, u.reg_read(arm.UC_ARM_REG_R2)), fragment=cstring(u, u.reg_read(arm.UC_ARM_REG_R1)))
            u.emu_stop()
            return
        name = names.get(pc)
        if name in ('strlen', '__strlen_chk'):
            u.reg_write(arm.UC_ARM_REG_R0, len(cstring(u, u.reg_read(arm.UC_ARM_REG_R0))))
            u.reg_write(arm.UC_ARM_REG_PC, u.reg_read(arm.UC_ARM_REG_LR))
        elif pc == 0x1ccb84 or 0x65c900 <= pc < 0x65e000 or plt['address'] <= pc < plt['address'] + plt['size']:
            return
        else:
            raise ValueError(f'Unexpected shader rewrite helper {pc:#x} {name}')
    u.hook_add(arm.UC_HOOK_CODE, hook)
    u.emu_start(e.by_name['_ZN9ES2Shader5BuildEPKcS1_']['address'], 0x7000000, count=100000)
    assert result
    return result


class CopyVM(immediate.VM):
    def __init__(self, data, abi):
        super().__init__(data, abi)
        self.allowed.extend(self.e.by_name[n] for n in ('_Z14GLDrawModeToRQj', '_Z27RQ_Command_rqDrawNonIndexedRPc',
            '_ZN14RQRenderTarget6CreateEjj17RQTargetColorType17RQTargetDepthType'))
        self.heap = 0x2800000

    def hook(self, u, pc, size, user):
        name = self.stubs.get(pc)
        if name in ('_Znwm', '_Znwj'):
            n = u.reg_read(self.regs[0])
            assert 0 < n <= 4096
            pointer = self.heap
            self.heap += 0x1000
            self.ret(pointer)
        elif name == 'glDrawArrays':
            self.calls.append({'GL': name, 'args': [u.reg_read(r) for r in self.regs[:3]], 'LR': hex(u.reg_read(self.lr))})
            self.ret()
        elif name in ('_Z16SetupVertexArrayv', '_Z21ES2BindActiveTexturesv'):
            self.calls.append({'stub': name})
            self.ret()
        else:
            return super().hook(u, pc, size, user)


def main():
    outputs = HERE / 'copy-shaders'
    outputs.mkdir(exist_ok=True)
    result = {'schema': 'rrp-alt-copy-consumer-shader-evidence-v1', 'runtimeHooksInstalled': False,
              'physicalGameHUDExclusionProven': False, 'ABIs': []}
    spec = importlib.util.spec_from_file_location('rrp_exact_game_rewriter64', WS / 'work/render-upgrade-20261207/materials/capture_final_sources.py')
    rewrite64 = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(rewrite64)
    with zipfile.ZipFile(WS / 'outputs/RUSSIA-RP-2.3.0.apk') as z:
        for abi in ('arm64-v8a', 'armeabi-v7a'):
            data = z.read('lib/' + abi + '/libGame.so')
            vm = CopyVM(data, abi)
            vm.setup()
            e, u = vm.e, vm.u
            consumer = e.by_name['_Z27RQ_Command_rqDrawNonIndexedRPc']['address']
            slots = [i for i in range(50) if vm.pointer(vm.queue + i * (8 if vm.is64 else 4)) == consumer]
            assert slots == [15]
            vm.call('_Z14GLDrawModeToRQj', [5])
            mode = u.reg_read(vm.regs[0])
            assert mode == 1
            packet, cursor = 0x2900000, 0x2901000
            u.mem_write(packet, struct.pack('<III', mode, 7, 4))
            vm.pointer(cursor, packet)
            vm.calls.clear()
            vm.call('_Z27RQ_Command_rqDrawNonIndexedRPc', [cursor])
            assert vm.pointer(cursor) == packet + 12
            draws = [c for c in vm.calls if c.get('GL') == 'glDrawArrays']
            assert len(draws) == 1 and draws[0]['args'] == [5, 7, 4]
            vm.call('_ZN14RQRenderTarget6CreateEjj17RQTargetColorType17RQTargetDepthType', [66, 38, 0, 2])
            target = u.reg_read(vm.regs[0])
            texture = vm.pointer(target)
            parent_offsets = [off for off in range(0, 0x38, 8 if vm.is64 else 4) if vm.pointer(texture + off) == target]
            assert parent_offsets == ([0x28] if vm.is64 else [0x24])
            # GL object name offset is read by this exact selected-texture handler.
            tex_id_offset = 0x30 if vm.is64 else 0x28
            shader_sources = {}
            for name in ('contrastVShader', 'contrastPShader', 'gradingPShader'):
                pointer = vm.pointer(e.by_name[name]['address'])
                shader_sources[name] = cstring(u, pointer)
            profiles = []
            for kind, fragment in [('contrast', shader_sources['contrastPShader']), ('grading', shader_sources['gradingPShader'])]:
                vertex = shader_sources['contrastVShader']
                stages = rewrite64.capture(vertex, fragment, 0)[0] if vm.is64 else source_capture32(data, vertex, fragment)
                files = {}
                for stage, text in stages.items():
                    path = outputs / f'{abi}-{kind}.{stage}.glsl'
                    path.write_text(text, encoding='ascii', newline='\n')
                    files[stage] = {'path': path.relative_to(WS).as_posix(), 'bytes': len(text), 'sha256': arm.m.sha(text.encode()),
                                    'unchangedByPackagedGameRewriter': text == (vertex if stage == 'vertex' else fragment)}
                profiles.append({'kind': kind, 'rawNativeSources': {'vertex': arm.m.sha(vertex.encode()), 'fragment': arm.m.sha(fragment.encode())},
                                 'GLBuildSources': files, 'rootFamilyTransformTokensAbsent': all(token not in stages['vertex'] for token in ('WorldNormal', 'rrpM_', 'rrpL_', 'rrpS_'))})
            result['ABIs'].append({'abi': abi, 'GameSHA256': arm.m.sha(data), 'backTarget': e.by_name['backTarget'],
                'dispatchDrawNonIndexed': {'slot': 15, 'slotByteOffset': 15 * (8 if vm.is64 else 4), 'function': e.by_name['_Z27RQ_Command_rqDrawNonIndexedRPc'],
                    'ABI': 'void (*)(char*& cursor)', 'payloadBytes': 12, 'payloadFields': ['u32 RQMode', 'u32 first', 'u32 count'],
                    'actualFixtureRQMode': mode, 'actualGLDraw': draws[0], 'tailCallReturnPCDoesNotIdentifyConsumer': True},
                'targetCreationFixture': {'dimensions': [66, 38], 'colorType': 0, 'depthType': 2, 'targetTexturePointerOffset': 0,
                    'textureParentTargetOffset': parent_offsets[0], 'textureGLNameOffsetFromConsumer': tex_id_offset,
                    'scope': 'Constructor/consumer instructions; no arbitrary entity layout and no live pointer dereference.'},
                'copyShaderProfiles': profiles})
    result['passed'] = True
    result['source'] = {'path': pathlib.Path(__file__).relative_to(WS).as_posix(), 'sha256': arm.m.sha(pathlib.Path(__file__).read_bytes())}
    (HERE / 'copy-draw-proof.json').write_text(json.dumps(result, indent=2) + '\n', encoding='utf8')
    print(json.dumps({a['abi']: {'slot': 15, 'profiles': len(a['copyShaderProfiles']), 'parentOffset': a['targetCreationFixture']['textureParentTargetOffset']} for a in result['ABIs']}))


if __name__ == '__main__':
    main()
