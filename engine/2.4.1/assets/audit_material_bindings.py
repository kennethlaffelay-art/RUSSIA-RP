"""Read actual production IMG texture sampler declarations, never rewrite DFFs."""
import collections
import json
import pathlib
import struct
import sys

sys.dont_write_bytecode = True
import texture_mips as m
sys.path.insert(0, str(m.WS / 'work/resource-import-20261207/models-audit'))
import inspect_dff as dff


def main():
    report = json.loads((m.HERE / 'candidate-report.json').read_text('utf8'))
    wanted = {r['name'] for r in report['opaqueRecords']}
    references, filters, models, inputs = [], collections.Counter(), set(), []
    for path in sorted((m.SOURCE / 'loader/img').glob('*.img')):
        inputs.append(m.file_pin(path))
        with path.open('rb') as f:
            magic, n = struct.unpack('<4sI', f.read(8))
            if magic != b'VER2' or not 1 <= n <= 100000:
                raise ValueError('IMG directory count/type')
            entries = [struct.unpack('<IHH24s', f.read(32)) for _ in range(n)]
            for off, stream, archive, name in entries:
                allocated = (stream or archive) * 2048
                if off * 2048 + allocated > path.stat().st_size:
                    raise ValueError('IMG entry bounds')
                f.seek(off * 2048)
                header = f.read(12)
                if struct.unpack_from('<I', header)[0] != 0x10:
                    continue
                size = struct.unpack_from('<I', header, 4)[0]
                if size + 12 > allocated:
                    raise ValueError('DFF exceeds IMG allocation')
                data = header + f.read(size)
                root = dff.chunks(data, 0, len(data))[0]
                for texture in dff.collect(root, 6):
                    names = [dff.cstring(data, x) for x in texture['children'] if x['id'] == 2]
                    if not names or names[0] not in wanted:
                        continue
                    st = dff.child(texture, 1)
                    if st['end'] - st['start'] != 4:
                        raise ValueError('Unreviewed serialized texture sampler shape')
                    value = struct.unpack_from('<I', data, st['start'])[0]
                    sampler = value & 255
                    if sampler != 6:
                        raise ValueError('Candidate diffuse is not declared LINEARMIPLINEAR')
                    model = name.split(b'\0')[0].decode('ascii')
                    filters[hex(value)] += 1
                    models.add(model)
                    references.append({'model': model, 'texture': names[0], 'filterAddressing': hex(value), 'filterMode': sampler})
    if {r['texture'] for r in references} != wanted:
        raise ValueError('Some candidate color textures are not referenced in actual production DFFs')
    result = {'schema': 'rrp-production-dff-color-sampler-audit-v1', 'passed': True, 'DFFModified': False,
              'uniqueOpaqueTextures': len(wanted), 'textureReferences': len(references), 'models': len(models),
              'allReferencesFilterMode6_LINEARMIPLINEAR': True, 'serializedFilterAddressing': dict(filters),
              'alphaAndMaterialPropertiesModified': False, 'IMGInputs': inputs, 'references': references,
              'candidateReport': m.file_pin(m.HERE / 'candidate-report.json'),
              'parserSource': m.file_pin(pathlib.Path(dff.__file__)), 'generator': m.file_pin(pathlib.Path(__file__)),
              'runtimeScope': 'Serialized declarations and exact native CreateRaster mode2 proof; actual phone sampler state is not measured.'}
    m.write_json(m.HERE / 'material-bindings-report.json', result)
    print(json.dumps({k: result[k] for k in ('passed', 'uniqueOpaqueTextures', 'textureReferences', 'models', 'serializedFilterAddressing')}))


if __name__ == '__main__':
    main()
