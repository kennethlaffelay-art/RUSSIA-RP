"""Bounded static bodies around skin format and uniform setup; no execution."""
from pathlib import Path
from datetime import datetime, timezone
import hashlib, importlib.util, json, sys, zipfile
sys.dont_write_bytecode = True
R = Path(__file__).resolve().parent
s = importlib.util.spec_from_file_location('rrp_skin_symbols', R / 'inspect_symbols.py')
m = importlib.util.module_from_spec(s)
s.loader.exec_module(m)
SELECT = ['_Z11UseSkinningPK10RpGeometry',
          '_Z27_rpGeometryNeedsPreciseSkinPK10RpGeometryP6RpSkin',
          '_Z38_rpSkinOpenGLSkinPlatformGetMaxWeightsPK6RpSkin',
          '_Z19emu_SkinSetMatricesPfi',
          '_Z27emu_InternalSkinGetMatricesv',
          '_Z30emu_InternalSkinGetVectorCountv',
          '_ZN9ES2Shader16SetBonesConstantEiPKf',
          '_Z32_rpSkinOpenGLPrepareAtomicMatrixP8RpAtomicP6RpSkinP16RpHAnimHierarchy',
          '_ZN8RQShader11BuildSourceEjPPKcS2_']

def sha(b):
    return hashlib.sha256(b).hexdigest()

def main():
    dest = R / 'selected-flow-v1.json'
    assert not dest.exists()
    report = {'schema': 'rrp-skin-selected-static-flow-v1',
              'createdUTC': datetime.now(timezone.utc).isoformat(),
              'sourceSHA256': sha(Path(__file__).read_bytes()),
              'nativeExecution': False, 'libraries': {}}
    with zipfile.ZipFile(m.W / 'outputs/RUSSIA-RP-2.4.3.apk') as z:
        for abi, libs in m.PINS.items():
            for name, expected in libs.items():
                raw = z.read('lib/' + abi + '/' + name)
                assert sha(raw) == expected
                elf = m.m.ELF(raw)
                bodies = []
                for n in SELECT:
                    sym = elf.by_name.get(n)
                    if not sym or not sym['section']:
                        continue
                    assert 0 < sym['size'] < 4096
                    row = dict(sym)
                    row['codeSHA256'] = sha(elf.bytes(sym['address'], sym['size']))
                    row['instructions'] = m.m.disassemble(elf, sym)
                    bodies.append(row)
                extras = [dict(x) for x in elf.symbols if x['section'] and
                          any(k in x['name'] for k in ('AllInOne', 'ShaderFlags', 'RenderCB', 'emu_', 'VertexFormat'))]
                report['libraries'][abi + '/' + name] = {
                    'sha256': expected, 'selectedBodies': bodies, 'adjacentSymbolNames': extras}
    dest.write_text(json.dumps(report, indent=2) + '\n', encoding='utf8')
    print(json.dumps({k: {'selectedBodies': len(v['selectedBodies']),
                         'adjacentSymbols': [{'name': x['name'], 'size': x['size']} for x in v['adjacentSymbolNames']]}
                      for k, v in report['libraries'].items()}, indent=2))

if __name__ == '__main__':
    main()
