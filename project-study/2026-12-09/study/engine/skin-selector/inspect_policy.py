"""Static accessor/mesh caller contracts. Does not execute a shader or Game."""
from pathlib import Path
from datetime import datetime, timezone
import hashlib, importlib.util, json, sys, zipfile
sys.dont_write_bytecode = True
R = Path(__file__).resolve().parent
s = importlib.util.spec_from_file_location('rrp_skin_symbols', R / 'inspect_symbols.py')
m = importlib.util.module_from_spec(s)
s.loader.exec_module(m)
H = m.W / 'work/engine-upgrade-20261208/lighting/world-boundary-research/audit_boundary.py'
s = importlib.util.spec_from_file_location('rrp_skin_graph', H)
graph = importlib.util.module_from_spec(s)
s.loader.exec_module(graph)
NAMES = ['RpSkinGeometryGetSkin', 'RpSkinGetVertexBoneWeights',
         '_Z27_rpGeometryNeedsPreciseSkinPK10RpGeometryP6RpSkin',
         '_Z42_rxOpenGLAllInOneAtomicInstanceVertexArrayP24RxOpenGLMeshInstanceDataPK8RpAtomicPK10RpGeometry14RpGeometryFlagiiPhP6RwRGBASA_']

def sha(b):
    return hashlib.sha256(b).hexdigest()

def main():
    dest = R / 'policy-static-v1.json'
    assert not dest.exists()
    result = {'schema': 'rrp-skin-policy-static-v1',
              'createdUTC': datetime.now(timezone.utc).isoformat(),
              'scriptSHA256': sha(Path(__file__).read_bytes()),
              'graphHelperSHA256': sha(H.read_bytes()),
              'nativeExecution': False, 'ABIs': {}}
    with zipfile.ZipFile(m.W / 'outputs/RUSSIA-RP-2.4.3.apk') as z:
        for abi, libs in m.PINS.items():
            data = z.read('lib/' + abi + '/libGame.so')
            assert sha(data) == libs['libGame.so']
            elf, record = graph.inventory(data, NAMES)
            for f in record['functions'].values():
                f['codeSHA256'] = sha(elf.bytes(f['address'], f['size']))
            result['ABIs'][abi] = record
            print(json.dumps({'abi': abi, 'bodies': {
                n: f['disassembly'] for n, f in record['functions'].items()
                if f['size'] < 40}, 'meshCalls': {
                    n: [c.get('symbol', c.get('indirectRegister')) for c in f['calls']]
                    for n, f in record['functions'].items() if f['size'] >= 40}}, indent=2))
    dest.write_text(json.dumps(result, indent=2) + '\n', encoding='utf8')

if __name__ == '__main__':
    main()
