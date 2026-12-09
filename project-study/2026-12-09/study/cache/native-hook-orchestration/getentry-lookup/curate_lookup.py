"""Seal the lookup refinement without modifying the parent sealed hook guide."""
from pathlib import Path
from datetime import datetime, timezone
import hashlib, json
OUT = Path(__file__).resolve().parent
WS = OUT.parents[5]

def sha(data):
    return hashlib.sha256(data).hexdigest()

def pin(path):
    return {'path': path.relative_to(WS).as_posix(), 'bytes': path.stat().st_size, 'sha256': sha(path.read_bytes())}

def check(row):
    path = WS / row['path']
    assert sha(path.read_bytes()) == row['sha256']
    if 'bytes' in row:
        assert path.stat().st_size == row['bytes']

def main():
    lookup = json.loads((OUT / 'proof-v2.json').read_text('utf8'))
    entry = json.loads((OUT / 'entry-delegate-proof-v1.json').read_text('utf8'))
    assert lookup['status'] == entry['status'] == 'passed'
    parts = []
    counts = {}
    for abi in ('arm64-v8a', 'armeabi-v7a'):
        one, two = lookup['ABIs'][abi], entry['ABIs'][abi]
        assert one['GameSHA256'] == two['GameSHA256']
        assert one['lookupCases'] == 12 and one['registryOperationCases'] == 8
        assert len(two['directGameEntryCases']) == 5 and len(two['MPDelegateCases']) == 2
        check(one['report'])
        parts.append(one['report'])
        counts[abi] = {'GameSHA256': one['GameSHA256'], 'MPSHA256': two['MPSHA256'], 'GetTextureCases': 12, 'registryOperations': 8, 'directGameEntryCases': 5, 'MPDelegateCases': 2, 'totalFiniteFixtures': 27}
    for report in (lookup, entry):
        for dependency in report['dependencies']:
            check(dependency)
    partial = OUT / 'lookup-arm64-v8a-v1.json'
    canonical = OUT / 'lookup-arm64-v8a-v2.json'
    assert json.loads(partial.read_text('utf8')) == json.loads(canonical.read_text('utf8'))
    assert all(row['bytes'] < 500000 for row in parts)
    result = {'schema': 'rrp-getentry-lookup-curated-v1', 'createdUTC': datetime.now(timezone.utc).isoformat(), 'status': 'passed-readonly-native-finite-refinement', 'canonicalReports': [pin(OUT / name) for name in ('proof-v2.json', 'entry-delegate-proof-v1.json')], 'staticAndCaseParts': parts, 'sources': [pin(OUT / name) for name in ('probe_lookup.py', 'probe_entry_delegate.py', 'curate_lookup.py')], 'guide': pin(OUT / 'CURRENT.ru.txt'), 'ABIs': counts, 'matrix': [{'operation': 'MP GetEntry replacement', 'proved': 'Null this returns -1; otherwise arguments and return are delegated unchanged to controlled original pointer', 'notProved': 'Real ShadowHook trampoline or callback execution'}, {'operation': 'Game instance GetEntry', 'proved': 'Per-bank native hash lookup, tested flag-output OR and one-hop alias', 'notProved': 'Actual bank metadata, malformed/cyclic aliases or all hash collision policies'}, {'operation': 'Game GetTexture', 'proved': 'Last successful match over controlled registered array; selected GetRWTexture called once', 'notProved': 'Actual current bank registration order or loaded texture'}, {'operation': 'Parent pass', 'proved': 'Flag bit1 plus nonempty curParentName enables name_parent second search which can override base match', 'notProved': 'Actual flag/parent state for a given material'}, {'operation': 'Register/Unregister', 'proved': 'Append absent exact pointer, duplicate no-op, stable exact-pointer removal, initial growth fixture', 'notProved': 'All ownership/scene lifetime or actual registration events'}], 'actualCurrentBankOrder': 'UNKNOWN', 'actualNestedMatFXResolution': 'UNKNOWN', 'history': {'partialV1A64': pin(partial), 'canonicalV2A64': pin(canonical), 'JSONSemanticEqualityVerified': True, 'rawDifference': 'Text-mode CRLF versus explicit LF bytes', 'reasonV1NotWholePass': 'ARM32 initially stopped at unmodeled __aeabi_memclr8; transparent bounded fill model added before canonical v2 both-ABI pass', 'v1PartialNotWholeABIPass': True}, 'scopeLimits': lookup['limits'] + entry['limits'], 'parentSealedGuideModified': False, 'productionOrCacheOrSDKModified': False}
    destination = OUT / 'curated.json'
    assert not destination.exists()
    destination.write_text(json.dumps(result, indent=2) + '\n', encoding='utf8')
    print(json.dumps(pin(destination)), flush=True)
    print(json.dumps(pin(OUT / 'CURRENT.ru.txt')), flush=True)

if __name__ == '__main__':
    main()
