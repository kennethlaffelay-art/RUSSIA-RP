"""Actual RQ-consumer ATC leaf converters on pinned BC1/BC3 minimum mip tails.

Extends the finite queue probe; GL recording and allocator/Flush remain stubs.
ATC converters themselves execute unchanged, bounded native instructions.
Forced-pressure pointer cases are synthetic, not actual queue-pressure evidence.
"""
from pathlib import Path
from datetime import datetime, timezone
import hashlib, importlib.util, json, struct, sys, zipfile
sys.dont_write_bytecode = True
OUT = Path(__file__).resolve().parent
spec = importlib.util.spec_from_file_location('rrp_chain_parent', OUT / 'probe_chain.py')
chain = importlib.util.module_from_spec(spec)
spec.loader.exec_module(chain)
ATC1 = '_Z18ATCConvertFromDXT1iiPv'
ATC5 = '_Z18ATCConvertFromDXT5iiPv'


def sha(b):
    return hashlib.sha256(b).hexdigest()


class ATCProbe(chain.Probe):
    def __init__(self, data, e, u):
        super().__init__(data, e, u)
        for n in (ATC1, ATC5):
            s = e.by_name[n]
            self.allowed.append((s['address'] & ~1, (s['address'] & ~1) + s['size']))

    def hook(self, u, pc, size, user):
        name = self.symbols.get(pc & ~1) or self.external.get(pc & ~1)
        if self.phase == 'consumer' and name in (ATC1, ATC5):
            args = [self.arg(i) for i in range(3)]
            raw = bytes(u.mem_read(args[2], self.consumer_size))
            self.consumer_events.append({'boundary': name, 'args': args, 'payloadSHA256': sha(raw), 'payloadHex': raw.hex(), 'nativeConverterBodyAllowed': True})
            return  # Actual converter body executes, no stop or return stub.
        super().hook(u, pc, size, user)
        if self.phase == 'consumer' and name == 'glCompressedTexImage2D':
            event = self.consumer_events[-1]
            n = event['args'][6]
            event.update(nativeConverterReachedGLBoundary=True, payloadHex=bytes(u.mem_read(event['args'][7], n)).hex())

    def convert_consumer(self, row, caps, expected_format):
        self.phase, self.pressure = 'consumer', False
        self.consumer_events, self.stop_at_atc = [], False
        self.consumer_size = row['size']
        self.u.mem_write(self.e.by_name['RQCaps']['address'], b'\0' * 16)
        self.u.mem_write(self.e.by_name['RQCaps']['address'] + 3, bytes(caps))
        ref = 0x2300000
        self.pput(ref, row['queueCommandStart'] + 4)
        raw_before = bytes(self.u.mem_read(row['queuePayloadPointer'], row['size']))
        source_before = bytes(self.u.mem_read(row['sourcePointer'], row['size']))
        self.call(chain.CONSUMER, [ref], limit=100000)
        raw_after = bytes(self.u.mem_read(row['queuePayloadPointer'], row['size']))
        source_after = bytes(self.u.mem_read(row['sourcePointer'], row['size']))
        conversion = [r for r in self.consumer_events if r['boundary'] in (ATC1, ATC5)]
        gl = [r for r in self.consumer_events if r['boundary'] == 'glCompressedTexImage2D']
        assert len(conversion) == len(gl) == 1
        assert gl[0]['args'][2] == expected_format and gl[0]['args'][6] == row['size']
        assert gl[0]['args'][7] == row['queuePayloadPointer']
        assert gl[0]['payloadSHA256'] == sha(raw_after)
        assert conversion[0]['payloadSHA256'] == sha(raw_before)
        return {'level': row['level'], 'queueCopied': row['queueCopied'], 'sourcePointer': hex(row['sourcePointer']), 'queuePayloadPointer': hex(row['queuePayloadPointer']), 'inputMatchesOriginalQueuedBC': sha(raw_before) == row['sourceSHA256'], 'originalBCSHA256': row['sourceSHA256'], 'beforeHex': raw_before.hex(), 'afterHex': raw_after.hex(), 'queuedBytesMutated': raw_before != raw_after, 'sourceBytesMutatedByConsumer': source_before != source_after, 'sourceStillMatchesOriginalBC': sha(source_after) == row['sourceSHA256'], 'events': self.consumer_events}


def main():
    samples_path = OUT.parent / 'native-format-samples.json'
    samples = json.loads(samples_path.read_text('utf8'))
    result = {'schema': 'rrp-native-RQ-ATC-tail-probe-v1', 'createdUTC': datetime.now(timezone.utc).isoformat(), 'status': 'passed', 'APK': 'outputs/RUSSIA-RP-2.4.3.apk', 'GLDriverOrAndroidGameExecuted': False, 'nativeATCLeafConvertersExecuted': True, 'realFlushThreadSchedulingOrQueuePressureProven': False, 'ABIs': {}, 'dependencies': []}
    for path in (Path(__file__), OUT / 'probe_chain.py', samples_path):
        result['dependencies'].append({'path': path.relative_to(chain.WS).as_posix(), 'sha256': sha(path.read_bytes())})
    with zipfile.ZipFile(chain.WS / result['APK']) as apk:
        for abi, expected in chain.capture.PINS.items():
            data = apk.read('lib/' + abi + '/libGame.so')
            assert sha(data) == expected
            u, e = chain.capture.machine(data)
            chain.finish_absolute_relocations(u, e, data)
            probe = ATCProbe(data, e, u)
            rows = {}
            for label, fmt in (('new-0x83f0', 0x8c92), ('baseline-0x83f0', 0x8c92), ('baseline-0x83f3', 0x87ee)):
                pin = samples['samples'][label]
                with (chain.WS / pin['path']).open('rb') as f:
                    f.seek(pin['recordOffset'])
                    record = f.read(pin['recordBytes'])
                assert sha(record) == pin['recordSHA256']
                cases = []
                for pressure in (False, True):
                    for caps in ((0, 1), (1, 1)):
                        producer = probe.producer(record, pressure)
                        tail = producer['uploads'][-3:]
                        before_others = {r['level']: sha(bytes(u.mem_read(r['queuePayloadPointer'], r['size']))) for r in tail}
                        consumers = []
                        for row in tail:
                            consumers.append(probe.convert_consumer(row, caps, fmt))
                        if not pressure:
                            assert all(not c['sourceBytesMutatedByConsumer'] and c['inputMatchesOriginalQueuedBC'] for c in consumers)
                        cases.append({'forcedPressurePointerBranch': pressure, 'capsDXT': caps[0], 'capsATC': caps[1], 'originalTailHashes': before_others, 'nativeConsumerTailCalls': consumers, 'tailGLPayloadsEqual': len({r['events'][-1]['payloadHex'] for r in consumers}) == 1})
                rows[label] = {'recordSHA256': pin['recordSHA256'], 'expectedATCFormat': hex(fmt), 'cases': cases}
                print(json.dumps({'abi': abi, 'sample': label, 'nativeConsumerCalls': sum(len(c['nativeConsumerTailCalls']) for c in cases), 'normalTailGLPayloadsEqual': [c['tailGLPayloadsEqual'] for c in cases if not c['forcedPressurePointerBranch']], 'forcedPointerTailGLPayloadsEqual': [c['tailGLPayloadsEqual'] for c in cases if c['forcedPressurePointerBranch']]}), flush=True)
            u.hook_del(probe.handle)
            _, inv = chain.base.inventory(data, [ATC1, ATC5])
            result['ABIs'][abi] = {'GameSHA256': expected, 'ATCLeafStaticInventory': inv, 'samples': rows}
    result['limits'] = ['Actual RQ consumer and ATC1/ATC5 converters execute unchanged; GL upload is captured by a stub, not a driver.', 'Forced pointer branch queues source pointers under synthetic low capacity and a no-op Flush. Subsequent serial consumer calls demonstrate the pointer contract, not actual inter-thread scheduling or real-world pressure likelihood.', 'The 3 minimum mip tail levels are tested on 3 pinned real records, not all active textures or alpha variants.', 'Normal branch uses separate queue copies: in-place conversion may mutate the queue copy but not original DAT payload. Pointer branch may retain source aliasing and must be considered separately.']
    dest = OUT / 'atc-tail-proof-v1.json'
    dest.write_text(json.dumps(result, indent=2) + '\n', encoding='utf8')
    print(json.dumps({'status': result['status'], 'sha256': sha(dest.read_bytes())}), flush=True)


if __name__ == '__main__':
    main()
