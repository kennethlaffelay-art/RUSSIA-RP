"""Read small current-generation IDE/IPL recipe payloads without rebuilding cache.

Profiles mean explicit declarations only. Native implicit loads, load precedence,
streaming arrays and actual selected bootstrap are deliberately not inferred.
"""
from pathlib import Path
from datetime import datetime, timezone
import collections, hashlib, json, math, zipfile

OUT = Path(__file__).resolve().parent
WS = OUT.parents[3]
PIN = '9a88fe5a5e0cf2b7e7d9bfe466b789a2f0265cbf7d671a86317e373cd6d9c784'
PLAN = '4f70e31f020594225f9b05e486ef04e076ebb24e639490dac8d7550dabffd522'


def sha(b):
    return hashlib.sha256(b).hexdigest()


def records(body):
    # Latin1 preserves every byte, including undefined CP1251 0x98 in legacy
    # comments. No rewriting occurs. Section/ID/position syntax is ASCII.
    section = ''
    for line_no, line in enumerate(body.decode('latin1').splitlines(), 1):
        line = line.split('#', 1)[0].strip()
        if not line:
            continue
        if ',' not in line:
            section = '' if line.lower() == 'end' else line.lower()
            continue
        yield line_no, section, [v.strip() for v in line.split(',')]


def main():
    downloads = WS / 'work/unified-launch-20261206/cache/downloads'
    paths = {
        'stock': downloads / 'Weik-090aaaf02b2697e8a6945cf4e0a82aa28c459a85d426f7a3a038e0aa8871050b.zip',
        'channel20': downloads / 'channel20-aec496b553b3528483d9dea231440bc861a9c910588d99de20c67b0b5afbbe5c.zip',
        'apk': WS / 'outputs/RUSSIA-RP-2.4.3.apk',
    }
    zips = {k: zipfile.ZipFile(v) for k, v in paths.items()}
    try:
        apk = zips['apk']
        target_raw = apk.read('assets/unified/target-manifest.json')
        plan_raw = apk.read('assets/unified/source-plan.json')
        assert sha(target_raw) == PIN and sha(plan_raw) == PLAN
        target = {r['path']: r for r in json.loads(target_raw)['files']}
        rows = {r['path']: r for r in json.loads(plan_raw)['files']}
        fold = {n.casefold(): n for n in rows}
        pins, ide, ipl = [], {}, {}
        model_sections = {'objs', 'tobj', 'anim', 'peds', 'cars', 'weap', 'hier'}
        for path, row in rows.items():
            if not path.lower().endswith(('.ide', '.ipl')):
                continue
            r = row['recipe']
            assert r['source'] in zips
            entry = ('assets/' + r['androidAsset']) if r.get('androidAsset') else ('Weik/' if r['source'] == 'stock' else '') + r['member']
            zi = zips[r['source']].getinfo(entry)
            assert zi.file_size == row['size'] and zi.file_size <= 16 * 1024**2
            data = zips[r['source']].read(entry)
            assert (len(data), sha(data)) == (target[path]['size'], target[path]['sha256'])
            pin = {'path': path, 'size': len(data), 'sha256': sha(data), 'source': r['source'], 'sourceMember': entry}
            pins.append(pin)
            assert data[:4] != b'bnry', 'Binary IPL requires another bounded parser'
            rr = list(records(data))
            if path.lower().endswith('.ide'):
                definitions = []
                for line, section, fields in rr:
                    if section not in model_sections:
                        continue
                    assert len(fields) >= 3
                    model_id = int(fields[0])
                    definitions.append({'modelID': model_id, 'modelName': fields[1], 'TXD': fields[2], 'section': section, 'path': path, 'line': line})
                ide[path] = definitions
            else:
                inst, unsupported = [], []
                for line, section, fields in rr:
                    if section != 'inst':
                        continue
                    if len(fields) != 11:
                        unsupported.append({'line': line, 'fieldCount': len(fields)})
                        continue
                    pos = [float(v) for v in fields[3:6]]
                    quat = [float(v) for v in fields[6:10]]
                    assert all(math.isfinite(v) for v in pos + quat)
                    inst.append({'modelID': int(fields[0]), 'modelName': fields[1], 'interior': int(fields[2]), 'position': pos, 'quaternion': quat, 'lodIndex': int(fields[10]), 'line': line})
                nontrivial_lod = [r for r in inst if r['lodIndex'] != -1]
                outside = [r for r in nontrivial_lod if not 0 <= r['lodIndex'] < len(inst)]
                ipl[path] = {'instRows': len(inst), 'nontrivialLODRefs': len(nontrivial_lod), 'outOfFileArrayLODRefs': outside[:20], 'outOfFileArrayLODRefCount': len(outside), 'unsupportedInstRows': unsupported, 'inst': inst}
        assert len(ide) == 45 and len(ipl) == 22
        drift = json.loads((OUT / 'semantic-drift.json').read_text('utf8'))
        selected = {r['modelID']: r.get('targetModel', r['sourceModel']).removesuffix('.dff') for r in drift['vehicles'] + drift['skins']}
        all_by_id = collections.defaultdict(list)
        for definitions in ide.values():
            for definition in definitions:
                all_by_id[definition['modelID']].append(definition)
        all_selected = [{'modelID': mid, 'expectedReplacedDFFBase': expected, 'declarations': all_by_id.get(mid, []), 'expectedNameDeclared': any(x['modelName'].casefold() == expected.casefold() for x in all_by_id.get(mid, []))} for mid, expected in sorted(selected.items())]
        profiles = {}
        for name in ('data/gta.dat', 'SAMP/gta.dat'):
            body = apk.read('assets/weik-defaults/' + name)
            assert sha(body) == target[name]['sha256']
            directives = []
            for lineno, line in enumerate(body.decode('latin1').splitlines(), 1):
                line = line.split('#', 1)[0].strip()
                if not line:
                    continue
                kind, path = line.split(None, 1)
                key = fold.get(path.strip().replace('\\', '/').casefold())
                directives.append({'kind': kind, 'path': key, 'line': lineno})
            active_ide = [r['path'] for r in directives if r['kind'] == 'IDE' and r['path'] in ide]
            active_ipl = [r['path'] for r in directives if r['kind'] == 'IPL' and r['path'] in ipl]
            byid = collections.defaultdict(list)
            for path in active_ide:
                for row in ide[path]:
                    byid[row['modelID']].append(row)
            ambiguous = {str(mid): rr for mid, rr in byid.items() if len({(r['section'], r['modelName'].casefold()) for r in rr}) > 1}
            inst = [r for path in active_ipl for r in ipl[path]['inst']]
            unmatched = sorted({r['modelID'] for r in inst if r['modelID'] not in byid})
            name_disagreements = [{'modelID': r['modelID'], 'IPLName': r['modelName'], 'IDENames': sorted({x['modelName'] for x in byid[r['modelID']]})} for r in inst if r['modelID'] in byid and not any(r['modelName'].casefold() == x['modelName'].casefold() for x in byid[r['modelID']])]
            selected_bindings = []
            for mid, expected in sorted(selected.items()):
                defs = byid.get(mid, [])
                selected_bindings.append({'modelID': mid, 'expectedReplacedDFFBase': expected, 'declarations': defs, 'expectedNameDeclared': any(x['modelName'].casefold() == expected.casefold() for x in defs)})
            profiles[name] = {'interpretation': 'Explicit IDE/IPL declarations only, with casefold used for this host audit; native implicit/base preloads and precedence not inferred.', 'IDEPaths': active_ide, 'IPLPaths': active_ipl, 'declaredDefinitions': sum(map(len, byid.values())), 'uniqueModelIDs': len(byid), 'conflictingDefinitionIDs': len(ambiguous), 'conflictingDefinitionWitnesses': dict(list(sorted(ambiguous.items(), key=lambda x: int(x[0])))[:12]), 'IPLInstRows': len(inst), 'IPLUniqueIDsNotInExplicitIDECount': len(unmatched), 'IPLUniqueIDsNotInExplicitIDE': unmatched, 'IPLIDNameDisagreementRows': len(name_disagreements), 'IPLIDNameDisagreementWitnesses': name_disagreements[:20], 'selected94Bindings': selected_bindings, 'selected94ExpectedNamesNotDeclared': [r['modelID'] for r in selected_bindings if not r['expectedNameDeclared']]}
        old_registry_path = WS / 'work/crmp-mobile-rebase-20261206/cache/model-registry.json'
        old_registry_bytes = old_registry_path.read_bytes()
        old_ide = {r['logicalCachePath'] for r in json.loads(old_registry_bytes)['sources']}
        result = {'schema': 'rrp-cache23-declarative-registry-profiles-v1', 'createdUTC': datetime.now(timezone.utc).isoformat(), 'targetManifestSHA256': PIN, 'sourcePlanSHA256': PLAN, 'all67PayloadsVerifiedAgainstActualAPKTarget': True, 'wholeSourceArchivesHashedByThisScript': False, 'payloads': pins, 'IDEFileSummaries': [{'path': path, 'rows': len(rr), 'sections': dict(collections.Counter(r['section'] for r in rr)), 'minimumModelID': min((r['modelID'] for r in rr), default=None), 'maximumModelID': max((r['modelID'] for r in rr), default=None)} for path, rr in ide.items()], 'IPLFileSummaries': [{'path': path, **{k: v for k, v in r.items() if k != 'inst'}} for path, r in ipl.items()], 'oldRegistryComparison': {'path': old_registry_path.relative_to(WS).as_posix(), 'sha256': sha(old_registry_bytes), 'oldLogicalPaths': len(old_ide), 'g23IDEOnly': sorted(set(ide) - old_ide), 'oldOnly': sorted(old_ide - set(ide)), 'effectiveNativeLoadOrderResolved': False}, 'selected94AcrossAll45IDE': all_selected, 'selected94ExpectedNamesNotInAnyIDE': [r['modelID'] for r in all_selected if not r['expectedNameDeclared']], 'profiles': profiles, 'limits': ['Declarative profile comparison, not native selected bootstrap, implicit preload, duplicate resolution or rendered world proof.', 'Latin1 is a byte-preserving audit decode, not a proposal to change in-game text encoding.', 'A LOD reference outside this file array is a question for the real loader combined/streaming-array contract, not an asserted defect.', 'No DFF/IMG geometry, COL, phone cache, native GPU or game execution was changed or tested.'], 'scriptSHA256': sha(Path(__file__).read_bytes())}
        path = OUT / 'registry-profiles.json'
        path.write_text(json.dumps(result, ensure_ascii=False, indent=2) + '\n', encoding='utf8')
        print(json.dumps({'IDE': len(ide), 'IPL': len(ipl), 'payloadBytes': sum(r['size'] for r in pins), 'oldRegistryComparison': result['oldRegistryComparison'], 'selected94ExpectedNamesNotInAnyIDE': result['selected94ExpectedNamesNotInAnyIDE'], 'profileCounts': {n: {k: v for k, v in p.items() if k in ('declaredDefinitions', 'uniqueModelIDs', 'conflictingDefinitionIDs', 'IPLInstRows', 'IPLUniqueIDsNotInExplicitIDECount', 'IPLIDNameDisagreementRows')} for n, p in profiles.items()}, 'LODOutOfFile': {n: v['outOfFileArrayLODRefCount'] for n, v in ipl.items() if v['outOfFileArrayLODRefCount']}, 'reportSHA256': sha(path.read_bytes())}, ensure_ascii=False))
    finally:
        for z in zips.values():
            z.close()


if __name__ == '__main__':
    main()
