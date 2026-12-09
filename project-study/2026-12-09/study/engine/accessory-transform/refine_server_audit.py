"""Separate configured main/include call candidates from the historical root PWN copy."""
from pathlib import Path
from datetime import datetime, timezone
import hashlib, importlib.util, json, re
OUT = Path(__file__).resolve().parent
spec = importlib.util.spec_from_file_location('rrp_server_attachment_base', OUT / 'audit_server_attachments.py')
base = importlib.util.module_from_spec(spec)
spec.loader.exec_module(base)
WS = base.WS

def sha(data):
    return hashlib.sha256(data).hexdigest()

def main():
    origin = OUT / 'server-attachment-audit-v1.json'
    data = json.loads(origin.read_text('utf8'))
    root = WS / 'work/resource-import-20261207/shop-restore/purchase-review/final-services-server'
    main_path = root / 'gamemodes/reBR.pwn'
    include_path = root / 'gamemodes/reBR_include.inc'
    main = base.without_comments(main_path.read_text('cp1251'))
    includes = base.without_comments(include_path.read_text('cp1251'))
    edges = []
    for path, code, target in ((main_path, main, 'reBR_include.inc'), (include_path, includes, '../include/system/accessory.pwn'), (include_path, includes, '../include/system/collector_job.pwn'), (include_path, includes, '../include/system/family_addition.pwn')):
        lines = [(index + 1, line.strip()) for index, line in enumerate(code.splitlines()) if re.search(r'^\s*#include\s*[<"]' + re.escape(target), line)]
        assert len(lines) == 1
        edges.append({'source': path.relative_to(root).as_posix(), 'sourceSHA256': sha(path.read_bytes()), 'line': lines[0][0], 'includeDirective': lines[0][1]})
    selected = [row for row in data['targetCallCandidatesWithoutComments'] if row['source'] == 'gamemodes/reBR.pwn' or row['source'].startswith('include/system/')]
    excluded = [row for row in data['targetCallCandidatesWithoutComments'] if row not in selected]
    assert len(selected) == 16 and len(excluded) == 9 and all(row['source'] == 'reBR.pwn' for row in excluded)
    enum = next(match for match in re.finditer(r'\benum\b[^;{}]*\{([^{}]*)\}', main) if 'A_OBJECT_BONE_' in match.group(1))
    constants, value = {}, -1
    for field in enum.group(1).split(','):
        item = re.fullmatch(r'\s*(A_OBJECT_BONE_[A-Z0-9_]+)(?:\s*=\s*([0-9]+))?\s*', field)
        if item:
            value = int(item.group(2)) if item.group(2) is not None else value + 1
            constants[item.group(1)] = value
    assert constants == {name: pin['value'] for name, pin in data['boneEnumConstants'].items()}
    declarations_path = root / 'pawno/include/a_players.inc'
    declaration = next((index + 1, line.strip()) for index, line in enumerate(declarations_path.read_text('cp1251').splitlines()) if line.strip().startswith('native SetPlayerAttachedObject('))
    assert 'Float:fScaleX = 1.0' in declaration[1] and 'Float:fScaleY = 1.0' in declaration[1] and 'Float:fScaleZ = 1.0' in declaration[1]
    result = {'schema': 'rrp-current-server-attachment-source-refinement-v1', 'createdUTC': datetime.now(timezone.utc).isoformat(), 'status': 'passed-source-identity-and-target-include-edges', 'runtimeAMXGameplayOrPreprocessorExecuted': False, 'configuredMain': {'path': main_path.relative_to(WS).as_posix(), 'sha256': sha(main_path.read_bytes())}, 'directIncludeEdges': edges, 'configuredMainAndDirectIncludedModuleCandidates': selected, 'excludedHistoricalRootPWNCandidates': {'path': 'reBR.pwn', 'count': len(excluded), 'reason': 'Separate source copy from configured gamemodes/reBR.pwn; not counted as current main call sites'}, 'currentMainBoneEnum': {'line': main.count('\n', 0, enum.start()) + 1, 'constants': constants}, 'nativeDeclaration': {'source': declarations_path.relative_to(WS).as_posix(), 'sha256': sha(declarations_path.read_bytes()), 'line': declaration[0], 'text': declaration[1]}, 'partialScaleCase': [row for row in selected if row['source'] == 'gamemodes/reBR.pwn' and row['line'] == 36729], 'limits': ['16 lexical code call candidates are bound to configured main or explicitly included module sources; this is not complete Pawn preprocessor/reachability or memory-running AMX proof.', 'One current main call explicitly supplies only scaleX0.909999; pinned native defaults for omitted scaleY/Z are1.0. This is preserved contract information, not a claim that the nonuniform scale is unintended.', 'Dynamic bone/model/slot/player-data expressions and saved accessory records remain unobserved.'], 'dependencies': [{'path': path.relative_to(WS).as_posix(), 'sha256': sha(path.read_bytes())} for path in (Path(__file__), OUT / 'audit_server_attachments.py', origin)]}
    destination = OUT / 'current-server-attachments-v1.json'
    assert not destination.exists()
    destination.write_text(json.dumps(result, indent=2) + '\n', encoding='utf8')
    print(json.dumps({'currentCandidates': len(selected), 'excludedHistoricalCandidates': len(excluded), 'bytes': destination.stat().st_size, 'sha256': sha(destination.read_bytes())}), flush=True)

if __name__ == '__main__':
    main()
