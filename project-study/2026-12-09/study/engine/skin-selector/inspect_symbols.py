"""Read exact current APK ELF symbol metadata. No native execution or patches."""
from pathlib import Path
from datetime import datetime, timezone
import hashlib, importlib.util, json, re, sys, zipfile
sys.dont_write_bytecode = True
R = Path(__file__).resolve().parent
W = R.parents[4]
HELPER = W / 'work/scene-upgrade-20261206/native-research/audit_shadows.py'
s = importlib.util.spec_from_file_location('rrp_skin_symbol_elf', HELPER)
m = importlib.util.module_from_spec(s)
s.loader.exec_module(m)
PINS = {
    'arm64-v8a': {
        'libGame.so': '89b7cc2d546c76d974399ff2e3fc7912bd7b703532b8346bccc003f2b7135942',
        'libmultiplayer.so': '2577fe605b4acf8fbd2c6bb1b4530cd837e6463c16901b0024f780ae43cec2cd'},
    'armeabi-v7a': {
        'libGame.so': 'f0837bbbc850f984a78529e61f2f626adc20aa684b0a97dc8089db0efce91e17',
        'libmultiplayer.so': 'ed51e23de22e45617350581201d31e88d3370b29fcb7a8e86a6df40a0e52c907'}}

def sha(b):
    return hashlib.sha256(b).hexdigest()

def main():
    out = R / 'symbol-surface-v1.json'
    assert not out.exists()
    result = {'schema': 'rrp-skin-selector-symbol-surface-v1',
              'createdUTC': datetime.now(timezone.utc).isoformat(),
              'scriptSHA256': sha(Path(__file__).read_bytes()),
              'ELFHelperSHA256': sha(HELPER.read_bytes()),
              'nativeExecution': False, 'libraries': {}}
    with zipfile.ZipFile(W / 'outputs/RUSSIA-RP-2.4.3.apk') as z:
        for abi, libs in PINS.items():
            for name, expected in libs.items():
                raw = z.read('lib/' + abi + '/' + name)
                assert sha(raw) == expected
                elf = m.ELF(raw)
                selected = [dict(x) for x in elf.symbols if x['section'] and
                            re.search(r'Skin|skin|Bone|bone|RQShader|ShaderSelect', x['name'])]
                for sym in selected:
                    if sym['type'] == 2 and sym['size']:
                        sym['codeSHA256'] = sha(elf.bytes(sym['address'], sym['size']))
                result['libraries'][abi + '/' + name] = {
                    'bytes': len(raw), 'sha256': expected,
                    'selectedSymbols': selected}
    out.write_text(json.dumps(result, indent=2) + '\n', encoding='utf8')
    print(json.dumps({k: [{'name': x['name'], 'size': x['size']} for x in v['selectedSymbols']]
                      for k, v in result['libraries'].items()}, indent=2))

if __name__ == '__main__':
    main()
