"""Bounded real ARM32/64 RQ producers/consumer, explicitly synthetic mode cases.

No installed runtime hooks and no real GLES calls. Actual constructor initializes
the object/table; only its mode byte is varied in a finite fixture. Native
Select/Viewport enqueue and native Process dispatch execute unchanged. GL/OS
boundaries are logged stubs. This does not claim MP enables immediate mode.
"""
import json
import pathlib
import struct
import sys
import zipfile

sys.dont_write_bytecode = True
HERE = pathlib.Path(__file__).resolve().parent
WS = HERE.parents[2]
sys.path.insert(0, str(WS / 'work/engine-upgrade-20261208/assets'))
import capture_native_mips as arm

LAYOUT = {
 'arm64-v8a': dict(mode=0x3e8, mutex=0x3e9, base=0x3f8, read=0x408, head=0x418, write=0x420, size=0x430),
 'armeabi-v7a': dict(mode=0x258, mutex=0x259, base=0x260, read=0x268, head=0x270, write=0x274, size=0x280),
}


class VM:
    def __init__(self, data, abi, default_fbo=0):
        self.u, self.e = arm.machine(data)
        self.abi, self.layout, self.default_fbo = abi, LAYOUT[abi], default_fbo
        self.is64 = self.e.bits == 64
        self.regs = (arm.UC_ARM64_REG_X0, arm.UC_ARM64_REG_X1, arm.UC_ARM64_REG_X2, arm.UC_ARM64_REG_X3) if self.is64 else (arm.UC_ARM_REG_R0, arm.UC_ARM_REG_R1, arm.UC_ARM_REG_R2, arm.UC_ARM_REG_R3)
        self.lr, self.pc = (arm.UC_ARM64_REG_X30, arm.UC_ARM64_REG_PC) if self.is64 else (arm.UC_ARM_REG_LR, arm.UC_ARM_REG_PC)
        self.queue, self.ring = 0x2000000, 0x3000000
        self.calls = []
        self.stubs = {}
        for i, sym in enumerate(self.e.symbols):
            if not sym['name']:
                continue
            address = sym['address'] if sym['section'] else 0x1000000 + 16 * i
            self.stubs[address & ~1] = sym['name']
        self.allowed = [self.e.by_name[n] for n in ('_ZN11RenderQueueC1Ev', '_ZN11RenderQueue7ProcessEv',
             '_ZN14RQRenderTarget6SelectEPS_b', '_ZN14RQRenderTarget8ViewportEiijj',
             '_Z25RQ_Command_rqTargetSelectRPc', '_Z27RQ_Command_rqTargetViewportRPc')]
        self.allowed.extend(s for s in self.e.symbols if s['section'] and s['type'] == 2 and 'RQ_Command_' in s['name'])
        self.plt = next(s for s in self.e.sections if s['name'] == '.plt')
        self.u.hook_add(arm.UC_HOOK_CODE, self.hook)

    def pointer(self, address, value=None):
        fmt = '<Q' if self.is64 else '<I'
        if value is not None:
            self.u.mem_write(address, struct.pack(fmt, value))
        return struct.unpack(fmt, self.u.mem_read(address, 8 if self.is64 else 4))[0]

    def ret(self, value=0):
        self.u.reg_write(self.regs[0], value)
        self.u.reg_write(self.pc, self.u.reg_read(self.lr))

    def hook(self, u, pc, size, user):
        if any((s['address'] & ~1) <= pc < (s['address'] & ~1) + s['size'] for s in self.allowed):
            return
        if self.plt['address'] <= pc < self.plt['address'] + self.plt['size']:
            return
        name = self.stubs.get(pc)
        args = [u.reg_read(r) for r in self.regs]
        if name == '_Z14OS_MutexCreatePKc':
            self.ret(0x2700000)
        elif name == '_Z15IsLowSpecDevicev':
            self.ret(0)
        elif name == 'malloc':
            assert args[0] == 1024 * 1024
            self.ret(self.ring)
        elif name in ('_Z14OS_MutexObtainPv', '_Z15OS_MutexReleasePv'):
            self.ret()
        elif name in ('_Z17OS_ScreenGetWidthv', '_Z18OS_ScreenGetHeightv'):
            self.ret(96 if 'Width' in name else 64)
        elif name == 'glGetIntegerv':
            assert args[0] == 0x8ca6
            u.mem_write(args[1], struct.pack('<I', self.default_fbo))
            self.calls.append({'GL': name, 'pname': args[0], 'value': self.default_fbo})
            self.ret()
        elif name in ('glBindFramebuffer', 'glViewport'):
            self.calls.append({'GL': name, 'args': args[:2] if name == 'glBindFramebuffer' else args,
                               'nativeCallerLR': hex(u.reg_read(self.lr))})
            self.ret()
        elif name in ('glEnable', 'glDisable', 'glCullFace', 'glFrontFace', 'glDepthMask', 'glDepthFunc'):
            self.calls.append({'GL': name, 'args': args[:1], 'nativeCallerLR': hex(u.reg_read(self.lr))})
            self.ret()
        else:
            raise ValueError(f'Unmodeled native path {pc:#x} {name}')

    def call(self, name, args=()):
        for r, value in zip(self.regs, args):
            self.u.reg_write(r, value)
        self.u.reg_write(self.lr, 0x7000000)
        self.u.emu_start(self.e.by_name[name]['address'], 0x7000000, count=100000)

    def setup(self):
        self.call('_ZN11RenderQueueC1Ev', [self.queue])
        self.pointer(self.e.by_name['renderQueue']['address'], self.queue)
        default = self.e.by_name['_ZN15ES2RenderTarget10backBufferE']['address']
        self.u.mem_write(default, struct.pack('<I', 0xffffffff))
        return list(self.u.mem_read(self.queue + self.layout['mode'], 2))


def main():
    result = {'schema': 'rrp-native-immediate-queue-fixtures-v1', 'runtimeHooksInstalled': False,
              'actualGLDriverTested': False, 'modeValuesAreControlledFixtures': True, 'MPEnablesImmediateModeProven': False, 'ABIs': []}
    with zipfile.ZipFile(WS / 'outputs/RUSSIA-RP-2.3.0.apk') as z:
        for abi in LAYOUT:
            data = z.read('lib/' + abi + '/libGame.so')
            assert arm.m.sha(data) == arm.PINS[abi]
            cases = []
            for mode, fbo in ((0, 0), (0, 7), (1, 0)):
                vm = VM(data, abi, fbo)
                defaults = vm.setup()
                assert defaults == [1, 1]
                vm.u.mem_write(vm.queue + vm.layout['mode'], bytes([mode]))
                vm.call('_ZN14RQRenderTarget6SelectEPS_b', [0, 1])
                vm.call('_ZN14RQRenderTarget8ViewportEiijj', [0, 0, 96, 64])
                before = list(vm.calls)
                empty = vm.pointer(vm.queue + vm.layout['read']) == vm.pointer(vm.queue + vm.layout['head'])
                if mode == 0:
                    assert empty and any(c.get('GL') == 'glBindFramebuffer' for c in before)
                    assert before[-1] == {'GL': 'glViewport', 'args': [0, 0, 96, 64], 'nativeCallerLR': before[-1]['nativeCallerLR']}
                else:
                    assert not empty and not before
                    vm.call('_ZN11RenderQueue7ProcessEv', [vm.queue])
                    assert vm.calls
                cases.append({'mode': mode, 'controlledCachedDefaultFBO': fbo, 'constructorFlags': defaults,
                              'producerReturnQueueEmpty': empty, 'GLCallsBeforeProducerReturn': before,
                              'allNativeGLCalls': vm.calls, 'safeRootFBO0GateWouldAccept': mode == 0 and fbo == 0,
                              'passed': True})
            result['ABIs'].append({'abi': abi, 'GameSHA256': arm.m.sha(data), 'derivedQueueLayout': LAYOUT[abi], 'cases': cases})
    result['passed'] = True
    result['scope'] = 'Native constructor and typed producer/Process/GL consumer instructions only. GL is a recorded API boundary. No claim about live mode, EGL owner, original ALT composite, or real HUD isolation.'
    result['source'] = {'path': pathlib.Path(__file__).relative_to(WS).as_posix(), 'sha256': arm.m.sha(pathlib.Path(__file__).read_bytes())}
    (HERE / 'immediate-native-proof.json').write_text(json.dumps(result, indent=2) + '\n', encoding='utf8')
    print(json.dumps({'passed': True, 'ABIs': len(result['ABIs']), 'cases': 6, 'nativeCtorThreadedDefault': True, 'liveImmediateModeProven': False}))


if __name__ == '__main__':
    main()
