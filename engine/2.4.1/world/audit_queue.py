"""Read-only exact packaged RenderQueue/ALT consumer and semaphore ABI evidence.

No installed hooks, native process, network or GLES calls. Dynamic symbols,
relocations and actual instructions are retained for independent review.
"""
import hashlib
import importlib.util
import json
import pathlib
import struct
import sys
import zipfile

sys.dont_write_bytecode = True
HERE = pathlib.Path(__file__).resolve().parent
WS = HERE.parents[2]
spec = importlib.util.spec_from_file_location('rrp_world_boundary_reader', WS / 'work/engine-upgrade-20261208/lighting/world-boundary-research/audit_boundary.py')
boundary = importlib.util.module_from_spec(spec)
spec.loader.exec_module(boundary)

NAMES = ['_Z14GraphicsThreadPv', '_ZN11RenderQueueC1Ev', '_ZN11RenderQueue10InitializeEv',
         '_ZN11RenderQueue4KillEv', '_ZN11RenderQueue5FlushEv', '_ZN11RenderQueue6FinishEv',
         '_ZN11RenderQueue7ProcessEv', '_ZN11RenderQueue14ProcessCommandEPc',
         '_ZN14RQVertexBuffer3SetEPKvjPFvvE', '_Z24RQ_Command_rqDebugMarkerRPc',
         '_Z24emu_FlushAltRenderTargetv', '_Z22emu_SetAltRenderTargetii', '_Z21emu_IsAltRenderTargetv',
         '_Z23emu_BindAltRenderTargetv', '_Z23emu_DropAltRenderTargetv', '_Z13Render2dStuffv',
         '_ZN14RQRenderTarget6CreateEjj17RQTargetColorType17RQTargetDepthType',
         '_ZN14RQRenderTarget6SelectEPS_b', '_ZN14RQRenderTarget8ViewportEiijj',
         '_Z25RQ_Command_rqTargetCreateRPc', '_Z25RQ_Command_rqTargetSelectRPc',
         '_Z27RQ_Command_rqTargetViewportRPc', '_Z16OS_SemaphorePostPv', '_Z16OS_SemaphoreWaitPv',
         '_Z19OS_SemaphoreTryWaitPv', '_Z20OS_ThreadMakeCurrentv', '_Z22OS_ThreadUnmakeCurrentv']
DATA = ['renderQueue', 'GraphicsFlushSemaphore', 'GraphicsFinishSemaphore', '_Z14GraphicsThreadPv',
        '_Z16OS_SemaphorePostPv', '_Z16OS_SemaphoreWaitPv', '_ZN11RenderQueue5FlushEv',
        '_Z24emu_FlushAltRenderTargetv']


def sha(b):
    return hashlib.sha256(b).hexdigest()


def pin(path):
    return {'path': path.relative_to(WS).as_posix(), 'sha256': sha(path.read_bytes()), 'size': path.stat().st_size}


def main():
    HERE.mkdir(parents=True, exist_ok=True)
    apk = WS / 'outputs/RUSSIA-RP-2.3.0.apk'
    assert sha(apk.read_bytes()) == 'bdced6181d8dcc1b052ee2ce37a22cadf20acf56fd283f31891edfa6fe5fd7f5'
    result = {'schema': 'rrp-world-queue-research-v1', 'status': 'read-only-research', 'baseAPK': pin(apk),
              'runtimeHooksInstalled': False, 'physicalWorldBeforeHUDProven': False, 'abis': {}}
    with zipfile.ZipFile(apk) as z:
        for abi in ('arm64-v8a', 'armeabi-v7a'):
            data = z.read('lib/' + abi + '/libGame.so')
            e, report = boundary.inventory(data, NAMES)
            relocations = []
            byslot = {}
            for section in e.sections:
                if section['type'] not in (4, 9):
                    continue
                for off in range(section['offset'], section['offset'] + section['size'], section['entsize']):
                    dest, info = struct.unpack_from('<QQ' if e.bits == 64 else '<II', data, off)
                    index = info >> (32 if e.bits == 64 else 8)
                    symbol = e.symbols[index]
                    byslot[dest] = symbol['name']
                    if symbol['name'] in DATA:
                        relocations.append({'slot': hex(dest), 'symbol': symbol['name'], 'symbolAddress': hex(symbol['address']),
                                            'symbolSize': symbol['size'], 'section': section['name'],
                                            'type': info & (0xffffffff if e.bits == 64 else 255)})
            # Retain exact CPU caller PCs for natural ALTflush and consumer posts.
            rt = report['functions']['_Z13Render2dStuffv']
            natural = [c for c in rt['calls'] if c.get('symbol') == '_Z24emu_FlushAltRenderTargetv']
            if not natural:
                # ARM32 uses IT NE + BLXNE; the older shared inventory helper
                # lists unconditional calls only. Resolve its exact PLT target.
                for ins in rt['disassembly']:
                    if ins['op'].startswith('bl') and ins['args'].startswith('#0x'):
                        target = boundary.consumer.imported_target(e, int(ins['args'][1:], 16), byslot)
                        if target and target['symbol'] == '_Z24emu_FlushAltRenderTargetv':
                            natural.append({'pc': ins['address'], 'conditionalOpcode': ins['op'], **target})
            worker = report['functions']['_Z14GraphicsThreadPv']
            posts = [c for c in worker['calls'] if c.get('symbol') == '_Z16OS_SemaphorePostPv']
            assert len(natural) == 1 and len(posts) == 2
            instruction_map = {int(i['address'], 16): i for i in rt['disassembly']}
            nextpc = next(k for k in sorted(instruction_map) if k > int(natural[0]['pc'], 16))
            # Fast exact ARM64 direct B/BL inventory: stop/kill caller evidence.
            callers = []
            if e.bits == 64:
                kill = e.by_name['_ZN11RenderQueue4KillEv']['address']
                plt = next(s for s in e.sections if s['name'] == '.plt')
                targets = {kill}
                for addr in range(plt['address'], plt['address'] + plt['size'], 16):
                    target = boundary.consumer.imported_target(e, addr, byslot)
                    if target and target['symbol'] == '_ZN11RenderQueue4KillEv':
                        targets.add(addr)
                text = next(s for s in e.sections if s['name'] == '.text')
                funcs = sorted([s for s in e.symbols if s['section'] and s['type'] == 2 and s['size']], key=lambda s: s['address'])
                for p in range(text['offset'], text['offset'] + text['size'] - 3, 4):
                    word = struct.unpack_from('<I', data, p)[0]
                    if word & 0x7c000000 != 0x14000000:
                        continue
                    pc = text['address'] + p - text['offset']
                    delta = word & 0x03ffffff
                    if delta & 0x02000000:
                        delta -= 1 << 26
                    target = pc + delta * 4
                    if target in targets:
                        owners = [s['name'] for s in funcs if s['address'] <= pc < s['address'] + s['size']]
                        callers.append({'pc': hex(pc), 'target': hex(target), 'owners': owners})
            report.update({'selectedRelocations': relocations,
                           'naturalALTFlushCaller': {'call': natural[0], 'returnPC': hex(nextpc),
                                                    'ABI_LR': hex(nextpc if e.bits == 64 else nextpc | 1), 'prototype': 'void(*)()'},
                           'workerSemaphorePosts': posts, 'killDirectCallers': callers,
                           'prototypes': {'GraphicsThread': 'unsigned int (*)(void*)', 'RenderQueueFlush': 'void (*)(void* thisQueue)',
                              'OS_SemaphorePost': 'void (*)(void* semaphore)', 'OS_SemaphoreWait': 'void (*)(void* semaphore)'}})
            result['abis'][abi] = report
    result['findings'] = [
        'RQVertexBuffer::Set callback runs on producer before queue payload publication, not on the graphics consumer.',
        'rqDebugMarker consumer calls glHint(GENERATE_MIPMAP_HINT,DONT_CARE), has no unique owned payload or exported producer.',
        'Natural Render2dStuff ALTflush first queues RQRenderTarget::Select(nullptr), then composite commands; there is no dedicated FlushAltRenderTarget RQ command.',
        'Threaded RenderQueue::Flush blocks on GraphicsFlushSemaphore; worker drains then rewinds queue before its exact flush-post call.',
        'Native ALT main colorType0 becomes GL_RGB/UNSIGNED_BYTE texture attachment; auxiliary colorType1 becomes GL_RGBA/UNSIGNED_BYTE. No FP16/HDR path proven.',
        'Cached default framebuffer may be nonzero. Any future renderer must validate actual bound FBO/viewport/context rather than assume screen dimensions.',
        'No timeout may be substituted for native Flush wait: proceeding before worker rewind/ack can violate native queue ownership.',
    ]
    result['requiredBeforeRuntime'] = ['Bounded VM request/drain/post/producer-resume proof both ABIs',
         'Worker lifetime and shutdown ordering, or skip all uncertain cases', 'Owned EGL synthetic offscreen RGB FBO dimensions/encoding/resolve-before-HUD proof',
         'Exact caller/post/semaphore identity gates with original OSPost always once', 'No foreign flush request may consume an owned token']
    result['source'] = pin(pathlib.Path(__file__))
    (HERE / 'queue-interface-proof.json').write_text(json.dumps(result, indent=2) + '\n', encoding='utf8')
    print(json.dumps({a: {'ALTreturnPC': r['naturalALTFlushCaller']['returnPC'], 'workerPosts': [c['pc'] for c in r['workerSemaphorePosts']], 'KillCallers': r['killDirectCallers']} for a, r in result['abis'].items()}))


if __name__ == '__main__':
    main()
