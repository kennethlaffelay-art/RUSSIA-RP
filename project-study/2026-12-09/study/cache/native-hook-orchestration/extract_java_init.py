"""Extract one SHA-verified existing UI DEX witness, including bounded try handlers.
No DEX mutation, Java execution or Android operations are performed.
"""
from pathlib import Path
from datetime import datetime, timezone
import hashlib, json, struct, zipfile
OUT = Path(__file__).resolve().parent
WS = OUT.parents[4]

def sha(data):
    return hashlib.sha256(data).hexdigest()

def uleb(data, offset):
    value = 0
    for index in range(5):
        byte = data[offset]
        offset += 1
        value |= (byte & 0x7f) << (7 * index)
        if byte < 128:
            return value, offset
    raise AssertionError('Invalid bounded ULEB128')

def sleb(data, offset):
    value = 0
    for index in range(5):
        byte = data[offset]
        offset += 1
        value |= (byte & 0x7f) << (7 * index)
        if byte < 128:
            bits = 7 * (index + 1)
            if byte & 0x40:
                value -= 1 << bits
            return value, offset
    raise AssertionError('Invalid bounded SLEB128')

def type_name(dex, index):
    count, at = struct.unpack_from('<II', dex, 0x40)
    assert index < count
    string_index = struct.unpack_from('<I', dex, at + index * 4)[0]
    count, at = struct.unpack_from('<II', dex, 0x38)
    assert string_index < count
    offset = struct.unpack_from('<I', dex, at + string_index * 4)[0]
    _, offset = uleb(dex, offset)
    return dex[offset:dex.index(b'\0', offset)].decode('ascii')

def main():
    inventory_path = WS / 'work/project-study-20261209/study/ui/apk-inventory.json'
    raw_path = WS / 'work/project-study-20261209/study/ui/gui-lifecycle/current-lifecycle-bytecode.json'
    inventory = json.loads(inventory_path.read_text('utf8'))
    raw = json.loads(raw_path.read_text('utf8'))
    game = raw['classes']['Lcom/wn/blackrussia/game/Game;']
    method = next(item for item in game['methods'] if item['method']['name'] == '<clinit>')
    dex_pin = next(item for item in inventory['DEX'] if item['entry'] == 'classes3.dex')
    with zipfile.ZipFile(WS / 'outputs/RUSSIA-RP-2.4.3.apk') as apk:
        dex = apk.read('classes3.dex')
    assert sha(dex) == dex_pin['sha256']
    registers, incoming, outgoing, tries, debug, word_count = struct.unpack_from('<HHHHII', dex, method['codeOffset'])
    start = method['codeOffset'] + 16
    code = dex[start:start + word_count * 2]
    assert sha(code) == method['codeWordsSHA256'] and word_count == 78 and tries == 1
    at = start + len(code) + (2 if word_count % 2 else 0)
    handlers_start = at + tries * 8
    handler_count, _ = uleb(dex, handlers_start)
    handlers = []
    for index in range(tries):
        first, length, relative = struct.unpack_from('<IHH', dex, at + index * 8)
        offset = handlers_start + relative
        size, offset = sleb(dex, offset)
        typed = []
        for _ in range(abs(size)):
            type_index, offset = uleb(dex, offset)
            address, offset = uleb(dex, offset)
            typed.append({'typeIndex': type_index, 'type': type_name(dex, type_index), 'handlerWord': address})
        catch_all = None
        if size <= 0:
            catch_all, offset = uleb(dex, offset)
        assert first + length <= word_count
        handlers.append({'firstWord': first, 'wordCount': length, 'exclusiveEndWord': first + length, 'handlerOffsetFromList': relative, 'encodedSize': size, 'typedHandlers': typed, 'catchAllWord': catch_all})
    instructions = method['instructions']
    init = next(ins for ins in instructions if ins['word'] == 17)
    following = next(ins for ins in instructions if ins['word'] == 20)
    assert init['invoke']['class'] == 'Lcom/bytedance/shadowhook/ShadowHook;' and init['invoke']['name'] == 'init'
    assert following['opcode'] == '0x12'
    result = {'schema': 'rrp-Java-hook-init-excerpt-v1', 'createdUTC': datetime.now(timezone.utc).isoformat(), 'status': 'passed-readonly-extraction', 'JavaOrAndroidExecuted': False, 'APKModified': False, 'APKExpectedSHA256': inventory['APKExpectedSHA256'], 'DEX': {'entry': 'classes3.dex', 'bytes': len(dex), 'sha256': sha(dex)}, 'method': method, 'boundedRawTryHandlers': {'handlerListCount': handler_count, 'tries': handlers}, 'initResultConsumedByMoveResult': False, 'instructionsAroundInit': [ins for ins in instructions if 7 <= ins['word'] <= 23], 'limits': ['This is one SHA-verified DEX method and its raw try-handler metadata, not ART execution or confirmation of real library initialization.', 'The ShadowHook init result is discarded at this exact caller: invoke-static returning int at word17 is followed by const/4 at word20, not move-result.', 'Method call order does not prove that the loaded native libraries, namespaces, symbol bindings or hook registrations succeeded on a device.'], 'dependencies': [{'path': path.relative_to(WS).as_posix(), 'bytes': path.stat().st_size, 'sha256': sha(path.read_bytes())} for path in (Path(__file__), inventory_path, raw_path)]}
    destination = OUT / 'java-init-excerpt-v1.json'
    assert not destination.exists()
    destination.write_text(json.dumps(result, indent=2) + '\n', encoding='utf8')
    print(json.dumps({'bytes': destination.stat().st_size, 'sha256': sha(destination.read_bytes()), 'tryHandlers': handlers}), flush=True)

if __name__ == '__main__':
    main()
