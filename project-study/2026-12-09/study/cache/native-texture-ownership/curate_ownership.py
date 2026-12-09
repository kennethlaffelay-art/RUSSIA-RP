"""Seal bounded ownership findings without extending them to complete runtime lifetime."""
from pathlib import Path
from datetime import datetime, timezone
import hashlib, json
OUT = Path(__file__).resolve().parent
WS = OUT.parents[4]

def sha(data):
    return hashlib.sha256(data).hexdigest()

def pin(path):
    return {'path': path.relative_to(WS).as_posix(), 'bytes': path.stat().st_size, 'sha256': sha(path.read_bytes())}

def validate(row):
    path = WS / row['path']
    assert sha(path.read_bytes()) == row['sha256']
    if 'bytes' in row:
        assert path.stat().st_size == row['bytes']

def main():
    proof = json.loads((OUT / 'proof-v1.json').read_text('utf8'))
    assert proof['status'] == 'passed' and proof['AndroidRealTexturesOrGLExecuted'] is False
    assert proof['PluginDeinitializationRasterDestructionOrFreeExecuted'] is False
    parts = []
    for dependency in proof['dependencies']:
        validate(dependency)
    for row in proof['ABIs'].values():
        assert row['fixtures'] == 11 and row['nativeMethodSteps'] == 14 and row['MPProxyFixtures'] == 2
        validate(row['report'])
        assert row['report']['bytes'] < 500000
        parts.append(row['report'])
    upstream = json.loads((OUT / 'upstream-source-pin.json').read_text('utf8'))
    assert upstream['revision'] == '18532c2e13efbc1aa43f0b00b4459831f9414de0'
    result = {'schema': 'rrp-native-texture-ownership-curated-v1', 'createdUTC': datetime.now(timezone.utc).isoformat(), 'status': 'passed-readonly-bounded-contract', 'canonicalReports': [pin(OUT / 'proof-v1.json'), pin(OUT / 'upstream-source-pin.json')], 'staticAndFiniteABIParts': parts, 'sources': [pin(OUT / 'probe_ownership.py'), pin(Path(__file__))], 'guide': pin(OUT / 'CURRENT.ru.txt'), 'ABIs': proof['ABIs'], 'matrix': [{'API': 'Game GetRWTexture / GetTexture', 'provedBoundary': 'Existing database pointer returned without +ref in tested loaded path', 'unknown': 'Missing payload branches and all callers/lifetimes'}, {'API': 'Game RwTextureRead', 'provedBoundary': 'Actual lookup chain returns texture, then +1 reference', 'unknown': 'Fallback dictionary/read callbacks and physical material usage'}, {'API': 'Game RwTextureDestroy with DB entry back-pointer', 'provedBoundary': 'External count can return to baseline1; tested state3→5 queues owning entry', 'unknown': 'All streaming state transitions, bank lifetime and concurrency'}, {'API': 'Game ordinary final Destroy', 'provedBoundary': 'Reaches plugin cleanup boundary', 'unknown': 'Plugin/raster/free/GL cleanup deliberately not executed'}, {'API': 'Game TextureAnnihilate', 'provedBoundary': 'Enters cleanup independently of normal reference guard; tested2→3 before boundary', 'unknown': 'Complete teardown or safe use for current application callers'}, {'API': 'Game DestroyTexture(reference)', 'provedBoundary': 'Clears one caller holder after actual Destroy returns', 'unknown': 'Other holders or whole object deletion'}, {'API': 'MP Read / Annihilate proxies', 'provedBoundary': 'Exact argument-preserving routes to pinned Game offsets', 'unknown': 'Actual runtime base, dynamic bindings and callback invocation'}], 'fieldSeparation': {'ARM64': {'textureRefCount': '0x64', 'rasterEntryBackPointer': '0x38', 'entryStreamingFlags': '0x0c', 'entryLookupFlags': '0x0e'}, 'ARM32': {'textureRefCount': '0x54', 'rasterEntryBackPointer': '0x2c', 'entryStreamingFlags': '0x08', 'entryLookupFlags': '0x0a'}, 'scope': 'Exact pinned binary layout, not a portable SDK or instructions to edit memory'}, 'practicalRules': ['Map actual acquisition API and active caller before porting a texture owner; identical pointer types do not mean identical reference ownership.', 'Keep ordinary release distinct from Annihilate and one-holder clearing.', 'Preserve database entry/back-pointer lifetime until all texture/raster users are accounted for.', 'Qualify real device ownership, queue transitions and physical deletion separately; current finite fixture is not whole-lifetime certification.'], 'unknowns': ['Actual loaded registry/order and nested MatFX resolution', 'All original/MP Android symbol bindings and active hooks', 'Real object/ref counts and scene/bank unload order', 'Plugin callbacks, texture/raster freeing and GL object deletion', 'All streaming states, threading, pressure and performance'], 'upstreamComparisonOnly': True, 'parentSealedScopesModified': False, 'ProductionCacheSDKOrBinaryMutated': False}
    destination = OUT / 'curated.json'
    assert not destination.exists()
    destination.write_text(json.dumps(result, indent=2) + '\n', encoding='utf8')
    print(json.dumps(pin(destination)), flush=True)
    print(json.dumps(pin(OUT / 'CURRENT.ru.txt')), flush=True)

if __name__ == '__main__':
    main()
