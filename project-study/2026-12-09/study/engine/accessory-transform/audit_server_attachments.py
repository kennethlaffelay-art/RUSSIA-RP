"""Read-only targeted lexical attachment audit over the exact server handoff pins.
Private headers/configuration are never printed or copied; only target call expressions.
"""
from pathlib import Path
from datetime import datetime, timezone
import collections, hashlib, json, re
OUT = Path(__file__).resolve().parent
WS = OUT.parents[4]
FUNCTIONS = ('SetPlayerAttachedObject', 'AttachObjectToPlayer', 'AttachPlayerObjectToPlayer')

def sha(data):
    return hashlib.sha256(data).hexdigest()

def without_comments(source):
    output = list(source)
    state, index = 'code', 0
    while index < len(source):
        char, pair = source[index], source[index:index + 2]
        if state == 'line':
            if char == '\n':
                state = 'code'
            else:
                output[index] = ' '
        elif state == 'block':
            if pair == '*/':
                output[index:index + 2] = [' ', ' ']
                index += 2
                state = 'code'
                continue
            if char not in '\r\n':
                output[index] = ' '
        elif state == 'string':
            if char in ('\\', '^') and index + 1 < len(source):
                index += 2
                continue
            if char == '"':
                state = 'code'
        elif pair in ('//', '/*'):
            output[index:index + 2] = [' ', ' ']
            index += 2
            state = 'line' if pair == '//' else 'block'
            continue
        elif char == '"':
            state = 'string'
        index += 1
    return ''.join(output)

def arguments(source, opening):
    depth, string, index, first = 1, False, opening + 1, opening + 1
    items = []
    while index < len(source):
        char = source[index]
        if string:
            if char in ('\\', '^'):
                index += 2
                continue
            if char == '"':
                string = False
        elif char == '"':
            string = True
        elif char in '([{':
            depth += 1
        elif char in ')]}':
            depth -= 1
            if depth == 0:
                items.append(' '.join(source[first:index].split()))
                return items, index + 1
        elif char == ',' and depth == 1:
            items.append(' '.join(source[first:index].split()))
            first = index + 1
        index += 1
    raise AssertionError('Unclosed targeted call')

def main():
    lock_path = WS / 'work/resource-import-20261207/shop-restore/purchase-review/final-service-handoff-lock.json'
    lock = json.loads(lock_path.read_text('utf8'))
    root = Path(lock['candidateRoot']).resolve()
    assert root.is_relative_to(WS)
    calls, declarations, constants, verified = [], [], {}, []
    pattern = re.compile(r'\b(' + '|'.join(FUNCTIONS) + r')\s*\(')
    for pin in lock['sourcePins']:
        path = root / pin['path']
        body = path.read_bytes()
        assert sha(body) == pin['sha256'], pin['path']
        verified.append({'path': pin['path'], 'bytes': len(body), 'sha256': pin['sha256']})
        if path.suffix.lower() not in ('.pwn', '.inc') or not any(name.encode('ascii') in body for name in FUNCTIONS):
            continue
        source = body.decode('cp1251')
        code = without_comments(source)
        for match in re.finditer(r'\benum\b[^;{}]*\{([^{}]*)\}', code):
            if 'A_OBJECT_BONE_' not in match.group(1):
                continue
            value = -1
            for field in match.group(1).split(','):
                field = field.strip()
                item = re.fullmatch(r'(A_OBJECT_BONE_[A-Z0-9_]+)(?:\s*=\s*([0-9]+))?', field)
                if item:
                    value = int(item.group(2)) if item.group(2) is not None else value + 1
                    constants[item.group(1)] = {'value': value, 'source': pin['path'], 'line': code.count('\n', 0, match.start()) + 1}
        for match in pattern.finditer(code):
            items, end = arguments(code, code.index('(', match.start()))
            line_start = code.rfind('\n', 0, match.start()) + 1
            prefix = code[line_start:match.start()].strip()
            row = {'source': pin['path'], 'sourceSHA256': pin['sha256'], 'line': code.count('\n', 0, match.start()) + 1, 'function': match.group(1), 'arguments': items, 'argumentCount': len(items)}
            if re.search(r'\b(native|forward|stock|public)\b', prefix) or prefix.startswith('#'):
                declarations.append(row)
            else:
                calls.append(row)
    mapping = json.loads((OUT / 'mapping-proof-v1.json').read_text('utf8'))
    bone_tags = {row['sampBoneID']: row['actualNativeHAnimTag'] for row in mapping['ABIs']['arm64-v8a']['validMappingCases']}
    for row in calls:
        if row['function'] == 'SetPlayerAttachedObject' and len(row['arguments']) >= 4:
            expression = row['arguments'][3]
            value = int(expression) if re.fullmatch(r'[0-9]+', expression) else constants.get(expression, {}).get('value')
            row['boneExpression'] = expression
            row['resolvedLiteralOrEnumBoneID'] = value
            row['nativeHAnimTagIfResolvedValid'] = bone_tags.get(value)
            slot = row['arguments'][1]
            row['literalSlotIfKnown'] = int(slot) if re.fullmatch(r'[0-9]+', slot) else None
            row['scaleArgumentsExplicit'] = row['arguments'][10:13] if len(row['arguments']) > 10 else []
    main_path = root / 'gamemodes/reBR.pwn'
    assert sha(main_path.read_bytes()) == '70009a2b7bc99c2e0e25faaca3577f43cf5ddbc14f7e9206f0f2a7ed0e7824ba'
    result = {'schema': 'rrp-server-targeted-attachment-lexical-audit-v1', 'createdUTC': datetime.now(timezone.utc).isoformat(), 'status': 'passed-exact-source-pins-and-targeted-extraction', 'serverNetworkCommandsOrCompilerOrGameplayExecuted': False, 'mainConfiguredDiskSourceSHA256': sha(main_path.read_bytes()), 'handoffLock': {'path': lock_path.relative_to(WS).as_posix(), 'sha256': sha(lock_path.read_bytes())}, 'verifiedSourcePins': verified, 'targetCallCandidatesWithoutComments': calls, 'excludedDeclarationCandidates': declarations, 'boneEnumConstants': constants, 'summary': {'sourcePinsVerified': len(verified), 'lexicalCallCandidates': len(calls), 'functions': dict(collections.Counter(row['function'] for row in calls)), 'SetPlayerBoneExpressions': dict(collections.Counter(row.get('boneExpression') for row in calls if row['function'] == 'SetPlayerAttachedObject'))}, 'limits': ['Targeted lexical code extraction removes comments but does not execute the Pawn preprocessor or prove every candidate is compiled/reachable. Handoff pins cover source files, not memory-running AMX state.', 'Only call expressions and relevant constants are copied; private header/configuration lines are excluded.', 'Numeric/enum bone IDs are resolved only when locally unambiguous. Dynamic expressions, player data and saved accessory rows remain unknown.', 'Default scales/rotations for omitted arguments depend on actual native/API declarations; absent values are not interpreted as zero scale.'], 'dependencies': [{'path': path.relative_to(WS).as_posix(), 'sha256': sha(path.read_bytes())} for path in (Path(__file__), OUT / 'mapping-proof-v1.json')]}
    destination = OUT / 'server-attachment-audit-v1.json'
    assert not destination.exists()
    destination.write_text(json.dumps(result, indent=2) + '\n', encoding='utf8')
    print(json.dumps({'summary': result['summary'], 'enumConstants': constants, 'bytes': destination.stat().st_size, 'sha256': sha(destination.read_bytes())}), flush=True)

if __name__ == '__main__':
    main()
