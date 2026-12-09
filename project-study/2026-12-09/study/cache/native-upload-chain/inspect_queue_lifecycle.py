"""Read-only queue capacity, publication and flush lifecycle disassembly."""
from pathlib import Path
from datetime import datetime, timezone
import hashlib, importlib.util, json, sys, zipfile
sys.dont_write_bytecode = True
OUT = Path(__file__).resolve().parent
s = importlib.util.spec_from_file_location('rrp_chain_queue_parent', OUT / 'probe_chain.py')
chain = importlib.util.module_from_spec(s)
s.loader.exec_module(chain)
NAMES = ['_ZN11RenderQueueC1Ev', '_ZN11RenderQueue10InitializeEv', '_ZN11RenderQueue5FlushEv', '_ZN11RenderQueue6FinishEv', '_ZN11RenderQueue7ProcessEv', '_ZN11RenderQueue14ProcessCommandEPc', '_Z16OS_SemaphoreWaitPv', '_ZN11RenderQueue5ResetEv', '_Z14GraphicsThreadPv', '_Z16OS_SemaphorePostPv']


def main():
    result = {'schema': 'rrp-native-queue-lifecycle-static-v1', 'createdUTC': datetime.now(timezone.utc).isoformat(), 'nativeCodeExecutedByThisScript': False, 'ABIs': {}, 'scriptSHA256': hashlib.sha256(Path(__file__).read_bytes()).hexdigest()}
    with zipfile.ZipFile(chain.WS / 'outputs/RUSSIA-RP-2.4.3.apk') as apk:
        for abi, expected in chain.capture.PINS.items():
            data = apk.read('lib/' + abi + '/libGame.so')
            assert hashlib.sha256(data).hexdigest() == expected
            e, inv = chain.base.inventory(data, NAMES)
            result['ABIs'][abi] = inv
            print(json.dumps({'ABI': abi, 'functions': {name: {'size': f['size'], 'calls': [(r['pc'], r.get('symbol', r.get('indirectRegister'))) for r in f['calls']]} for name, f in inv['functions'].items()}}))
    p = OUT / 'queue-lifecycle-static-v2.json'
    p.write_text(json.dumps(result, indent=2) + '\n', encoding='utf8')
    print(json.dumps({'reportSHA256': hashlib.sha256(p.read_bytes()).hexdigest()}))


if __name__ == '__main__':
    main()
