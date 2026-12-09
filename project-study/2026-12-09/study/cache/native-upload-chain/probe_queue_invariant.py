"""Finite actual queue constructor, boundary-size and flush-ack instructions.

No threads or semaphores are created: OS boundaries are recorded stubs. The
GraphicsThread case executes one empty-drain flush iteration and stops at post.
"""
from pathlib import Path
from datetime import datetime, timezone
import hashlib, importlib.util, json, struct, sys, zipfile
sys.dont_write_bytecode = True
OUT = Path(__file__).resolve().parent
s = importlib.util.spec_from_file_location('rrp_chain_queue_invariant', OUT / 'probe_chain.py')
chain = importlib.util.module_from_spec(s)
s.loader.exec_module(chain)
CTOR = '_ZN11RenderQueueC1Ev'
THREAD = '_Z14GraphicsThreadPv'
FLUSH = '_ZN11RenderQueue5FlushEv'


def sha(b):
    return hashlib.sha256(b).hexdigest()


class QueueProbe(chain.Probe):
    def __init__(self, data, e, u):
        super().__init__(data, e, u)
        self.low = False
        self.lifecycle = []
        self.execute_flush = False
        for n in (CTOR, THREAD):
            sym = e.by_name[n]
            self.allowed.append((sym['address'] & ~1, (sym['address'] & ~1) + sym['size']))
        self.baseoff, self.readoff, self.flagoff = (0x3f8, 0x408, 0x410) if self.is64 else (0x260, 0x268, 0x26c)

    def state(self):
        base = self.pget(self.queue + self.baseoff)
        return {'bufferBase': base, 'bufferEnd': self.pget(self.queue + self.endoff), 'capacity': self.pget(self.queue + self.endoff) - base, 'published': self.pget(self.queue + self.puboff), 'pending': self.pget(self.queue + self.pendoff), 'read': self.pget(self.queue + self.readoff), 'flushFlag': self.u.mem_read(self.queue + self.flagoff, 1)[0], 'threadMode': self.u.mem_read(self.queue + self.modeoff, 1)[0], 'mutexMode': self.u.mem_read(self.queue + self.modeoff + 1, 1)[0]}

    def hook(self, u, pc, size, user):
        name = self.symbols.get(pc & ~1) or self.external.get(pc & ~1)
        if name == '_Z15IsLowSpecDevicev':
            self.lifecycle.append({'stub': name, 'returned': int(self.low)})
            self.ret(int(self.low))
            return
        if name == 'malloc':
            n = self.arg(0)
            assert n in (0x80000, 0x100000)
            self.lifecycle.append({'stub': name, 'bytes': n, 'returned': self.buf})
            self.ret(self.buf)
            return
        if name == '_Z14OS_MutexCreatePKc':
            self.lifecycle.append({'stub': name, 'returned': 0x2900000})
            self.ret(0x2900000)
            return
        if name in ('_Z14OS_MutexObtainPv', '_Z15OS_MutexReleasePv', '_Z20OS_ThreadMakeCurrentv', '_Z17OS_ThreadSetValuePv', '_ZN13RQIndexBuffer7SetSafeEv', '_ZN14RQVertexBuffer7SetSafeEv'):
            self.lifecycle.append({'stub': name})
            self.ret()
            return
        if name == '_Z16OS_SemaphoreWaitPv':
            self.lifecycle.append({'stub': name, 'semaphore': self.arg(0), 'stateAtWait': self.state()})
            self.ret()
            return
        if name == '_Z16OS_SemaphorePostPv':
            self.lifecycle.append({'stub': name, 'semaphore': self.arg(0), 'stateBeforePost': self.state()})
            self.stop_at_atc = True  # generic bounded-stop marker in base harness
            u.emu_stop()
            return
        if name == FLUSH and self.execute_flush:
            return  # actual Flush body runs until modeled OS boundary
        super().hook(u, pc, size, user)

    def ctor(self, low):
        self.low = low
        self.setup()
        self.lifecycle = []
        self.stop_at_atc = False
        self.call(CTOR, [self.queue])
        st = self.state()
        assert st['capacity'] == (0x80000 if low else 0x100000)
        assert st['threadMode'] == st['mutexMode'] == 1
        assert st['published'] == st['pending'] == st['read'] == self.buf
        return {'lowSpecFixture': low, 'state': st, 'stubs': list(self.lifecycle)}

    def boundary(self, capacity, slack, size):
        self.setup()
        self.phase, self.pressure, self.pending = 'producer', False, None
        self.uploads, self.events = [], []
        self.sizes, self.raw_size = [size], size
        self.u.mem_write(self.payload, bytes([0x5a]) * size)
        offset = 8 if self.is64 else 4
        self.u.mem_write(self.texture + offset, struct.pack('<II', size, 1))
        self.u.mem_write(self.texture + (0x14 if self.is64 else 0x10), struct.pack('<I', 5))  # luminance, size*1 bytes
        end = self.buf + capacity
        pos = end - slack
        self.pput(self.queue + self.endoff, end)
        self.pput(self.queue + self.puboff, pos)
        self.pput(self.queue + self.pendoff, pos)
        self.stop_at_atc = False
        self.call(chain.UPLOAD, [self.texture, 0, self.payload])
        self.complete_upload()
        assert len(self.uploads) == 1
        row = self.uploads[0]
        overhead = 71 if self.is64 else 67
        expected = size + overhead <= slack
        assert row['queueCopied'] == expected
        return {'capacity': capacity, 'startSlack': slack, 'sizeFromActualGetMipSize': size, 'expectedCopyCondition': expected, 'observedQueueCopied': row['queueCopied'], 'flushBoundaryCalls': sum(r.get('stub') == FLUSH for r in self.events), 'preCall1024SlackInvariant': slack >= 1024}

    def flush_and_ack(self):
        self.ctor(False)
        self.lifecycle = []
        # Explicit running/non-paused fixture; the packaged data initial value
        # of IsAndroidPaused is not treated as an already-running Android app.
        self.u.mem_write(self.e.by_name['IsAndroidPaused']['address'], struct.pack('<I', 0))
        self.u.mem_write(self.e.by_name['KillGraphicsThread']['address'], b'\0')
        self.pput(self.e.by_name['GraphicsFlushSemaphore']['address'], 0x2900100)
        self.pput(self.e.by_name['GraphicsFinishSemaphore']['address'], 0x2900200)
        delta = 128
        for off in (self.puboff, self.pendoff, self.readoff):
            self.pput(self.queue + off, self.buf + delta)
        self.execute_flush = True
        self.stop_at_atc = False
        self.call(FLUSH, [self.queue])
        wait_events = list(self.lifecycle)
        assert wait_events[-1]['stub'] == '_Z16OS_SemaphoreWaitPv' and wait_events[-1]['stateAtWait']['flushFlag'] == 1
        self.execute_flush = False
        self.lifecycle = []
        self.call(THREAD, [0], limit=100000)
        assert self.stop_at_atc
        post = self.lifecycle[-1]
        assert post['stub'] == '_Z16OS_SemaphorePostPv'
        st = post['stateBeforePost']
        assert st['published'] == st['pending'] == st['read'] == self.buf and st['flushFlag'] == 0
        assert post['semaphore'] == wait_events[-1]['semaphore']
        self.stop_at_atc = False
        return {'fixture': 'Explicit non-paused/non-killed state and modeled semaphore handles. Already-drained published/read/pending at base+128, actual mode1 Flush to wait boundary, then one actual GraphicsThread empty-drain flush iteration to post boundary.', 'wait': wait_events, 'ack': list(self.lifecycle), 'sameSemaphoreWaitAndPost': True, 'resetBeforePost': True, 'actualConcurrentSchedulingExecuted': False}


def main():
    result = {'schema': 'rrp-native-queue-slack-invariant-probe-v1', 'createdUTC': datetime.now(timezone.utc).isoformat(), 'status': 'passed', 'GLDriverOrAndroidGameExecuted': False, 'actualOSSemaphoresOrThreadsCreated': False, 'wholeProgramSingleProducerInvariantProven': False, 'ABIs': {}}
    with zipfile.ZipFile(chain.WS / 'outputs/RUSSIA-RP-2.4.3.apk') as apk:
        for abi, expected in chain.capture.PINS.items():
            data = apk.read('lib/' + abi + '/libGame.so')
            assert sha(data) == expected
            u, e = chain.capture.machine(data)
            chain.finish_absolute_relocations(u, e, data)
            p = QueueProbe(data, e, u)
            ctors = [p.ctor(low) for low in (False, True)]
            cases = [p.boundary(cap, slack, n) for cap in (0x80000, 0x100000) for slack in (1024, 4096, cap) for n in (8, 16, 953, 954, 957, 958, 1024)]
            ack = p.flush_and_ack()
            u.hook_del(p.handle)
            result['ABIs'][abi] = {'GameSHA256': expected, 'actualConstructors': ctors, 'UploadBoundaryCases': cases, 'flushAck': ack}
            print(json.dumps({'abi': abi, 'ctors': len(ctors), 'boundaryCases': len(cases), 'allSmallTailsCopiedWith1024Slack': all(r['observedQueueCopied'] for r in cases if r['sizeFromActualGetMipSize'] in (8, 16)), 'flushResetBeforeSameSemaphorePost': True}), flush=True)
    result['inference'] = {'UploadCopyOverheadARM64': 71, 'UploadCopyOverheadARM32': 67, 'postPublicationFlushMarginBothABIs': 1024, 'minimumBCPayloadSizes': [8, 16], 'minimumBCTailFitsIf1024SlackInvariantHolds': True, 'forcedTinyCapacityAliasFixtureViolatesThisInvariant': True, 'conclusion': 'The prior forced-pointer minimum-tail alias fixture is not evidence that a compliant normal single-producer queue takes this branch for 8/16-byte tails. Actual whole-program threading/pointer integrity remains outside this finite proof.'}
    result['limits'] = ['Actual constructor, UploadMip/GetMipSize, mode1 Flush and one empty-drain GraphicsThread reset/ack iteration execute unchanged instructions.', 'Allocators, mutex/thread context, semaphore wait/post and unrelated buffer safe markers are recorded finite stubs; no actual concurrency or GL context exists.', 'Boundary fixtures use explicit near-end positions and luminance descriptors to vary actual mip byte count; they do not activate texture assets or establish runtime texture budgets.', 'OS semaphore errors, unsolicited external writers, unexamined queue producers and modified hook ordering are not modeled.']
    result['dependencies'] = [{'path': path.relative_to(chain.WS).as_posix(), 'sha256': sha(path.read_bytes())} for path in (Path(__file__), OUT / 'probe_chain.py', OUT / 'queue-lifecycle-static-v2.json')]
    dest = OUT / 'queue-invariant-proof-v1.json'
    dest.write_text(json.dumps(result, indent=2) + '\n', encoding='utf8')
    print(json.dumps({'status': result['status'], 'sha256': sha(dest.read_bytes())}), flush=True)


if __name__ == '__main__':
    main()
