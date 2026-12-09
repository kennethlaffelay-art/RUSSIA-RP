"""Read exact Game vertex/array/shader selector symbol surface. No execution."""
from pathlib import Path
from datetime import datetime, timezone
import hashlib, importlib.util, json, re, sys, zipfile
sys.dont_write_bytecode = True
R = Path(__file__).resolve().parent
W = R.parents[5]
def load(name, path):
    s = importlib.util.spec_from_file_location(name, path)
    m = importlib.util.module_from_spec(s)
    s.loader.exec_module(m)
    return m
S = load('rrp_selection_symbols', R.parent / 'inspect_symbols.py')
F = load('rrp_selection_filemap', R.parents[1] / 'native-file-mapping/inspect_mapping.py')
NAMES = ['_Z22emu_ArraysVertexAttribjijhi', '_Z16emu_ArraysVertexPvjjj',
         '_Z21emu_ArraysDrawCurrentj', '_Z17emu_ArraysIndicesPvjj']
def sha(b): return hashlib.sha256(b).hexdigest()
def main():
    dest = R / 'surface-v1.json'
    assert not dest.exists()
    result = {'schema':'rrp-skin-selector-surface-followup-v1',
        'createdUTC':datetime.now(timezone.utc).isoformat(),
        'scriptSHA256':sha(Path(__file__).read_bytes()),
        'fileMapSHA256':sha(Path(F.__file__).read_bytes()),
        'nativeExecution':False, 'actualDrawSelectionProven':False, 'ABIs':{}}
    with zipfile.ZipFile(W / 'outputs/RUSSIA-RP-2.4.3.apk') as z:
        for abi, expected in S.PINS.items():
            data = z.read('lib/' + abi + '/libGame.so')
            assert sha(data) == expected['libGame.so']
            e, fm = S.m.ELF(data), F.FileMap(data)
            syms = [dict(s) for s in e.symbols if s['section'] and re.search(r'Vertex|ShaderFlags|shaderFlags|ES2Shader|emu_.*Arrays|SkinOpenGL', s['name'])]
            bodies = []
            c = S.m.capstone
            for name in NAMES:
                s = e.by_name.get(name)
                if not s or not s['section']:
                    continue
                assert 0 < s['size'] < 4096
                address = s['address'] & ~1 if fm.bits == 32 else s['address']
                raw = fm.raw(address, s['size'])
                md = c.Cs(c.CS_ARCH_ARM64,c.CS_MODE_ARM) if fm.bits == 64 else c.Cs(c.CS_ARCH_ARM,c.CS_MODE_THUMB if s['address']&1 else c.CS_MODE_ARM)
                md.skipdata = True
                instructions = [{'VA':hex(a),'opcode':op,'operands':args} for a,n,op,args in md.disasm_lite(raw,address)]
                bodies.append({**s,'codeSHA256':sha(raw),'instructions':instructions})
            result['ABIs'][abi] = {'GameSHA256':sha(data),'symbols':syms,'selectedBodies':bodies}
            print(json.dumps({'ABI':abi,'selectedSymbols':len(syms),
                'potentialSelectorNames':[{'name':s['name'],'size':s['size']} for s in syms
                    if any(k in s['name'] for k in ('VertexFormat','VertexBuffer','ShaderFlags','ArraysVertex','ES2Shader'))]},indent=2))
    dest.write_text(json.dumps(result,indent=2)+'\n',encoding='utf8')
if __name__ == '__main__': main()
