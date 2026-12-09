"""Seal accessory ID/source/transform evidence with explicit pose and runtime limits."""
from pathlib import Path
from datetime import datetime, timezone
import hashlib, json
OUT = Path(__file__).resolve().parent
WS = OUT.parents[4]
REPORTS = ('mapping-proof-v1.json', 'server-attachment-audit-v1.json', 'current-server-attachments-v1.json', 'transform-slice-proof-v1.json', 'hanim-tag-proof-v1.json', 'upstream-sources.json')
SOURCES = ('inspect_accessory.py', 'audit_server_attachments.py', 'refine_server_audit.py', 'probe_transform_slice.py', 'check_hanim_tags.py', 'curate_accessories.py')

def sha(data):
    return hashlib.sha256(data).hexdigest()

def pin(path):
    return {'path': path.relative_to(WS).as_posix(), 'bytes': path.stat().st_size, 'sha256': sha(path.read_bytes())}

def validate(row):
    path = WS / row['path']
    assert sha(path.read_bytes()) == row['sha256'], row['path']
    if 'bytes' in row:
        assert path.stat().st_size == row['bytes']

def main():
    reports = {name: json.loads((OUT / name).read_text('utf8')) for name in REPORTS}
    for name, report in reports.items():
        assert (OUT / name).stat().st_size < 500000
        for dependency in report.get('dependencies', []):
            validate(dependency)
    mapping = reports['mapping-proof-v1.json']
    transform = reports['transform-slice-proof-v1.json']
    tags = reports['hanim-tag-proof-v1.json']
    server = reports['current-server-attachments-v1.json']
    assert len(server['configuredMainAndDirectIncludedModuleCandidates']) == 16
    assert server['excludedHistoricalRootPWNCandidates']['count'] == 9
    assert reports['server-attachment-audit-v1.json']['summary']['sourcePinsVerified'] == 195
    assert server['configuredMain']['sha256'] == '70009a2b7bc99c2e0e25faaca3577f43cf5ddbc14f7e9206f0f2a7ed0e7824ba'
    assert tags['summary']['selectedPedCount'] == 21 and tags['summary']['allRequiredTagsPresentInHistoricalMetadata'] is True
    parts, counts = [], {}
    for abi in ('arm64-v8a', 'armeabi-v7a'):
        one, two, three = mapping['ABIs'][abi], transform['ABIs'][abi], tags['ABIs'][abi]
        assert one['MPSHA256'] == two['MPSHA256'] == three['MPSHA256']
        assert len(one['validMappingCases']) == 18 and len(two['cases']) == 3 and len(three['actualAccessorCases']) == 18
        assert all(row['RotateBodyExecuted'] is False and row['fullFinalOrientationWithNonzeroRotationProved'] is False for row in two['cases'])
        validate(one['staticReport'])
        assert one['staticReport']['bytes'] < 500000
        parts.append(one['staticReport'])
        counts[abi] = {'MPSHA256': one['MPSHA256'], 'GameSHA256': three['GameSHA256'], 'pureSAMPMappingCases': 18, 'postLookupTransformSlices': 3, 'nativeHAnimIndexAccessorCases': 18, 'typedMPAccessorProxyBoundaryCases': 1, 'totalFiniteCases': 40}
    validate(transform['rootMatrixLeafReference'])
    result = {'schema': 'rrp-accessory-transform-curated-v1', 'createdUTC': datetime.now(timezone.utc).isoformat(), 'status': 'passed-readonly-contract-study', 'canonicalReports': [pin(OUT / name) for name in REPORTS], 'staticABIParts': parts, 'sources': [pin(OUT / name) for name in SOURCES], 'guide': pin(OUT / 'RULES.ru.txt'), 'ABIs': counts, 'IDLayers': ['Attachment slot0..9', 'SAMP bone ID1..18', 'Converted native HAnim tag', 'Runtime hierarchy node index returned by current accessor', 'Matrix slot at hierarchy index*64', 'GPU skin palette index: distinct contract, not interchangeable with native tag'], 'matrix': [{'layer': 'SAMP scripting API', 'proved': 'Current server enum1..18, pinned declaration defaults and16 main/direct-module lexical calls', 'unknown': 'Complete Pawn preprocessor/reachability, memory-running AMX and saved/player data'}, {'layer': 'MP bone ID conversion', 'proved': 'Exact current helper maps18 valid IDs identically in both ABI', 'unknown': 'Physical left/right alignment and pose; table not rewritten from labels'}, {'layer': 'Native hierarchy accessor', 'proved': 'Typed MP proxy targets exact current Game ID accessor;18 valid synthetic table searches per ABI', 'unknown': 'Actual selected hierarchy, matrices and lifetime'}, {'layer': 'Post-lookup transform', 'proved': 'Actual ProjectMatrix local offset basis transform, actual basis Scale, captured Euler X→Y→Z requests with selector1', 'unknown': 'Real Rotate body/final nonzero-angle orientation and actual bone pose'}, {'layer': 'World update', 'proved': 'Static translation magnitude guard<10000 and recorded SetMatrix boundary', 'unknown': 'Actual entity setter/RW/frame callbacks and gameplay image'}, {'layer': 'Selected skin tag coverage', 'proved': 'All18 required tags in pinned historical metadata for21 selected sources, linked to fresh owner source/candidate hashes', 'unknown': 'Full current candidate tag arrays independently re-parsed, native hierarchy selection, animation or accessory alignment'}, {'layer': 'SDK helper distinction', 'proved': 'ProcessAttach uses typed hierarchy/index functions rather than separately present CPlayerPed::GetBoneMatrix raw-offset helper', 'unknown': 'All possible callers of that helper; no current crash claim'}], 'rootLeafReferences': [transform['rootMatrixLeafReference']], 'priorities': [{'priority': 1, 'action': 'Keep all ID spaces separate; preserve native conversion and route through current hierarchy accessor rather than indexing a matrix with SAMP ID/tag directly.'}, {'priority': 2, 'action': 'Preserve local offsets and all three scales; omitted scale values use pinned1.0 defaults. Current scaleX-only0.909999 case is not uniform scale and is not declared a design error.'}, {'priority': 3, 'action': 'For future device qualification capture actual model/hash, tag/index, bone matrix and entity setter callback in several poses, including rotated bone and nonuniform accessory scale.'}, {'priority': 4, 'action': 'Qualify imported far-coordinate interiors/maps against the native world-position guard. Current actual player/map coordinates are not observed here.'}], 'unknowns': ['Actual hierarchy and inverse bind/bone pose production', 'Physical phone alignment and animation', 'Complete nonzero-angle native Rotate result', 'Attachment entity/object lifetime and concurrent updates', 'Actual network/server memory-running state and saved accessories', 'Model selection, full candidate HAnim arrays and gameplay/GPU output'], 'noProductionNetworkCommandsExecuted': True, 'oldSealedScopesModified': False, 'productionCacheSDKOrBinaryMutated': False, 'allNewProofFilesBelow500KB': True}
    destination = OUT / 'curated.json'
    assert not destination.exists()
    destination.write_text(json.dumps(result, indent=2) + '\n', encoding='utf8')
    print(json.dumps(pin(destination)), flush=True)
    print(json.dumps(pin(OUT / 'RULES.ru.txt')), flush=True)

if __name__ == '__main__':
    main()
