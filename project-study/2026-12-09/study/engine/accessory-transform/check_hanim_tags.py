"""Historical selected-skin tag presence plus finite current native ID-to-index accessor.
Tag presence is inherited metadata, not actual bone-pose or physical accessory alignment.
"""
from pathlib import Path
from datetime import datetime, timezone
import hashlib, importlib.util, json, struct, sys, zipfile
sys.dont_write_bytecode = True
OUT = Path(__file__).resolve().parent
WS = OUT.parents[4]
spec = importlib.util.spec_from_file_location('rrp_hanim_accessory_base', OUT / 'inspect_accessory.py')
base = importlib.util.module_from_spec(spec)
spec.loader.exec_module(base)
chain = base.chain
spec = importlib.util.spec_from_file_location('rrp_hanim_game_fixture', WS / 'work/project-study-20261209/study/cache/native-hook-orchestration/probe_resolution.py')
resolution = importlib.util.module_from_spec(spec)
spec.loader.exec_module(resolution)
INDEX = '_Z17RpHAnimIDGetIndexP16RpHAnimHierarchyi'

def sha(data):
    return hashlib.sha256(data).hexdigest()

class WrapperFixture(base.base.Fixture):
    def __init__(self, data, target):
        super().__init__(data)
        self.target = self.gamebase + (target & ~1)

    def hook(self, u, pc, size, user):
        if (pc & ~1) == self.target:
            self.events.append({'boundary': 'Original-Game-HAnim-index-accessor-not-executed', 'relativeTarget': hex(self.target - self.gamebase), 'arguments': [self.arg(0), self.arg(1)]})
            self.ret(17)

    def run(self):
        row = self.call(self.e.by_name[INDEX]['address'], [0x6000000, 34], 'typed-HAnim-wrapper')
        assert row['returnValue'] == 17 and row['events'][0]['arguments'] == [0x6000000, 34]
        return row

def main():
    model_path = WS / 'work/project-study-20261209/study/engine/model-attributes/model-table.json'
    attribute_path = WS / 'work/project-study-20261209/study/engine/model-attributes/attributes.json'
    historical_path = WS / 'work/resource-import-20261207/models-audit/dff-content-audit.json'
    models = json.loads(model_path.read_text('utf8'))['rows']
    attributes = json.loads(attribute_path.read_text('utf8'))
    historical_pin = next(pin for pin in attributes['inputs'] if pin['path'] == historical_path.relative_to(WS).as_posix())
    assert sha(historical_path.read_bytes()) == historical_pin['sha256']
    historical = json.loads(historical_path.read_text('utf8'))
    mapping = json.loads((OUT / 'mapping-proof-v1.json').read_text('utf8'))
    tags = [row['actualNativeHAnimTag'] for row in mapping['ABIs']['arm64-v8a']['validMappingCases']]
    selected = []
    for model in models:
        if model['kind'] != 'ped':
            continue
        matches = [row for row in historical if row['container'] == model['sourceContainer'] and row['name'] == model['source']]
        assert len(matches) == 1
        roots = [row for row in matches[0]['hanim'] if row['nodes'] > 0]
        coverage = [{'declaredRootID': root['id'], 'declaredNodeCount': root['nodes'], 'nodeIDs': root['nodeIDs'], 'missingRequiredAttachmentTags': sorted(set(tags) - set(root['nodeIDs']))} for root in roots]
        selected.append({'targetID': model['targetID'], 'source': model['source'], 'sourceContainer': model['sourceContainer'], 'sourceSHA256FromFreshOwnerAudit': model['sourceSHA256'], 'candidateSHA256FromFreshOwnerAudit': model['candidateSHA256'], 'historicalHAnimHierarchies': coverage, 'allAttachmentTagsPresentInAtLeastOneDeclaredHierarchy': any(not root['missingRequiredAttachmentTags'] for root in coverage)})
    assert len(selected) == 21
    node_ids = selected[0]['historicalHAnimHierarchies'][0]['nodeIDs']
    assert len(node_ids) == 32 and all(tag in node_ids for tag in tags)
    result = {'schema': 'rrp-accessory-HAnim-tags-vs-indices-v1', 'createdUTC': datetime.now(timezone.utc).isoformat(), 'status': 'passed-inherited-tag-presence-and-finite-accessor', 'AndroidActualBoneMatricesOrPoseExecuted': False, 'selectedSkins': selected, 'ABIs': {}}
    with zipfile.ZipFile(WS / 'outputs/RUSSIA-RP-2.4.3.apk') as apk:
        for abi, expected in chain.capture.PINS.items():
            game = apk.read('lib/' + abi + '/libGame.so')
            multiplayer = apk.read('lib/' + abi + '/libmultiplayer.so')
            assert sha(game) == expected and sha(multiplayer) == base.base.base.base.MPPINS[abi]
            fixture = resolution.OriginalInstanceFixture(game)
            hierarchy, nodes = 0x6000000, 0x6100000
            fixture.u.mem_write(hierarchy, b'\0' * 64)
            fixture.u.mem_write(hierarchy + 4, struct.pack('<I', len(node_ids)))
            fixture.u.mem_write(hierarchy + (0x18 if fixture.is64 else 0x10), struct.pack(fixture.pf, nodes))
            stride = 24 if fixture.is64 else 16
            fixture.u.mem_write(nodes, b'\0' * (stride * len(node_ids)))
            for index, tag in enumerate(node_ids):
                fixture.u.mem_write(nodes + index * stride, struct.pack('<I', tag))
            rows = []
            for tag in tags:
                case = fixture.call(fixture.e.by_name[INDEX]['address'], [hierarchy, tag], 'valid-native-HAnim-ID-index')
                assert case['returnValue'] == node_ids.index(tag)
                rows.append({'nativeHAnimTag': tag, 'controlledTableIndex': case['returnValue']})
            wrapper = WrapperFixture(multiplayer, fixture.e.by_name[INDEX]['address']).run()
            _, static = chain.base.inventory(game, [INDEX])
            result['ABIs'][abi] = {'GameSHA256': expected, 'MPSHA256': sha(multiplayer), 'controlledValidNodeIDArray': node_ids, 'nodeInfoStride': stride, 'actualAccessorCases': rows, 'typedMPWrapperBoundary': wrapper, 'GameAccessorStatic': static}
            print(json.dumps({'abi': abi, 'accessorCases': len(rows), 'wrapperCases': 1}), flush=True)
    result['summary'] = {'selectedPedCount': len(selected), 'allRequiredTagsPresentInHistoricalMetadata': all(row['allAttachmentTagsPresentInAtLeastOneDeclaredHierarchy'] for row in selected), 'requiredTags': tags}
    result['limits'] = ['HAnim node ID lists are inherited from the pinned historical DFF audit. Fresh owner source/candidate hashes and node counts are referenced; full current candidate tag arrays are not independently re-parsed here.', 'The native accessor receives a synthetic valid node array seeded from one historical list. Returned indices are fixture indices, not observed live hierarchy indices or GPU skin palette indices.', 'Static tag presence does not prove bind pose, animation, bone matrices, hierarchy lifetime, actual mobile model selection or accessory alignment.', 'Typed MP wrapper routes to the exact current Game ID accessor, rather than the separately present unused-by-ProcessAttach GetBoneMatrix raw-offset helper.']
    result['dependencies'] = [{'path': path.relative_to(WS).as_posix(), 'sha256': sha(path.read_bytes())} for path in (Path(__file__), OUT / 'inspect_accessory.py', OUT / 'mapping-proof-v1.json', model_path, attribute_path, historical_path)]
    destination = OUT / 'hanim-tag-proof-v1.json'
    assert not destination.exists()
    destination.write_text(json.dumps(result, indent=2) + '\n', encoding='utf8')
    print(json.dumps({'summary': result['summary'], 'bytes': destination.stat().st_size, 'sha256': sha(destination.read_bytes())}), flush=True)

if __name__ == '__main__':
    main()
