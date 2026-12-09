"""Bind existing owned preflight evidence to exact current DEX method bytes.
This adds no reflection, class loading, native initialization or Android execution.
"""
from pathlib import Path
from datetime import datetime, timezone
import hashlib, json, struct, zipfile
OUT = Path(__file__).resolve().parent
WS = OUT.parents[4]

def sha(data):
    return hashlib.sha256(data).hexdigest()

def main():
    origin = WS / 'work/project-study-20261209/study/cache/installer-recovery/installer-evidence-raw.json'
    data = json.loads(origin.read_text('utf8'))
    methods = data['classes']['Lcom/russiarp/unified/BackendBridge;']['methods']
    preflight = next(row for row in methods if row['method']['name'] == 'preflightHookEngine')
    launch = next(row for row in methods if row['method']['name'] == 'launchGame')
    dex_pin = data['DEX']['classes15.dex']
    with zipfile.ZipFile(WS / 'outputs/RUSSIA-RP-2.4.3.apk') as apk:
        dex = apk.read('classes15.dex')
    assert sha(dex) == dex_pin['sha256']
    for method in (preflight, launch):
        start = method['codeOffset'] + 16
        word_count = struct.unpack_from('<I', dex, method['codeOffset'] + 12)[0]
        code = dex[start:start + word_count * 2]
        assert sha(code) == method['codeWordsSHA256']
    selected = []
    for name, method, predicate in (('preflightHookEngine', preflight, lambda word: 2 <= word <= 118), ('launchGame', launch, lambda word: 30 <= word <= 40 or 221 <= word <= 241)):
        row = {key: value for key, value in method.items() if key not in ('references', 'instructions')}
        row['selectedInstructions'] = [ins for ins in method['instructions'] if predicate(ins['word'])]
        selected.append(row)
    instructions = {ins['word']: ins for ins in preflight['instructions']}
    assert instructions[97]['opcode'] == '0x39' and instructions[115]['opcode'] == '0x39' and instructions[117]['opcode'] == '0xe'
    result = {'schema': 'rrp-owned-hook-preflight-excerpt-v1', 'createdUTC': datetime.now(timezone.utc).isoformat(), 'status': 'passed-readonly-extraction', 'AndroidReflectionOrHooksExecuted': False, 'DEX': {'entry': 'classes15.dex', 'bytes': len(dex), 'sha256': sha(dex)}, 'methods': selected, 'ownedSourcePin': next(row for row in data['sourcePins'] if row['path'].endswith('/BackendBridge.java')), 'findings': ['The owned BackendBridge.launchGame calls preflightHookEngine at word37 before reflection of RenderGameActivity at word224 and UI launch scheduling at word238.', 'Preflight reflects ShadowHook init using UNIQUE config, consumes the Integer result, and branches at word97. If init returned0, it reflects Java getInitErrno, consumes its Integer result and branches at word115. Nonzero status constructs/throws IOException; zero returns at word117.', 'The owned outer preflight gate is distinct from the donor Game.<clinit> that discards its direct init result. The latter alone cannot support a global claim that the current launcher ignores ShadowHook initialization errors.', 'Java ShadowHook.getInitErrno is a Java API, distinct from an identically themed native C export. Absence of packaged shadowhook_get_init_errno does not prove the Java method is missing.'], 'limits': ['This is SHA-verified static bytecode plus pinned existing source evidence; actual reflection/class loading, initialization outcome and hook success are not observed.', 'Selected instruction excerpts omit unrelated launch paths and text; full code byte hashes are independently validated against current DEX.', 'This gate checks library initialization status, not each hook registration or later replacement callback invocation.'], 'origin': {'path': origin.relative_to(WS).as_posix(), 'bytes': origin.stat().st_size, 'sha256AtExtraction': sha(origin.read_bytes())}, 'dependencies': [{'path': Path(__file__).relative_to(WS).as_posix(), 'sha256': sha(Path(__file__).read_bytes())}]}
    destination = OUT / 'owned-preflight-excerpt-v1.json'
    assert not destination.exists()
    destination.write_text(json.dumps(result, indent=2) + '\n', encoding='utf8')
    print(json.dumps({'bytes': destination.stat().st_size, 'sha256': sha(destination.read_bytes()), 'methodCodeSHAs': [row['codeWordsSHA256'] for row in selected]}), flush=True)

if __name__ == '__main__':
    main()
