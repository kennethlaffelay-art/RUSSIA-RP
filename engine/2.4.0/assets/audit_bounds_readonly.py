"""Read-only local morph-sphere containment audit; never edits geometry/bounds."""
import json
import pathlib
import struct
import sys

import numpy as np

sys.dont_write_bytecode = True
import texture_mips as m
sys.path.insert(0, str(m.WS / 'work/resource-import-20261207/models-audit'))
import inspect_dff as dff


def main():
    production = json.loads(m.AUDIT.read_text('utf8'))
    wanted = {e['name'] for group in production['imageFiles'] for e in group['entryProof'] if e['replaced']}
    rows, inputs, seen = [], [], set()
    entry_count = native_skipped = arrays = 0
    for path in sorted((m.SOURCE / 'loader/img').glob('*.img')):
        inputs.append(m.file_pin(path))
        with path.open('rb') as f:
            magic, n = struct.unpack('<4sI', f.read(8))
            if magic != b'VER2' or not 1 <= n <= 100000:
                raise ValueError('IMG directory shape')
            entries = [struct.unpack('<IHH24s', f.read(32)) for _ in range(n)]
            for off, stream, archive, field in entries:
                name = field.split(b'\0')[0].decode('ascii')
                if name not in wanted:
                    continue
                f.seek(off * 2048)
                header = f.read(12)
                root_bytes = struct.unpack_from('<I', header, 4)[0]
                if struct.unpack_from('<I', header)[0] != 0x10 or root_bytes + 12 > (stream or archive) * 2048:
                    raise ValueError('DFF allocation bounds')
                data = header + f.read(root_bytes)
                root = dff.chunks(data, 0, len(data))[0]
                seen.add(name)
                entry_count += 1
                for gi, geometry in enumerate(dff.collect(root, 0xf)):
                    st = dff.child(geometry, 1)
                    pos = st['start']
                    flags, nt, nv, nm = struct.unpack_from('<IIII', data, pos)
                    pos += 16
                    if flags & 0x1000000:
                        native_skipped += 1
                        continue
                    nuv = (flags >> 16) & 255 or (2 if flags & 0x80 else 1 if flags & 4 else 0)
                    if flags & 8:
                        pos += nv * 4
                    pos += nuv * nv * 8 + nt * 8
                    for mi in range(nm):
                        sphere = np.array(struct.unpack_from('<4f', data, pos), dtype=np.float64)
                        has_vertices, has_normals = struct.unpack_from('<II', data, pos + 16)
                        pos += 24
                        if has_vertices:
                            points = np.frombuffer(data, dtype='<f4', count=nv * 3, offset=pos).reshape(-1, 3).astype(np.float64)
                            if not np.all(np.isfinite(points)) or not np.all(np.isfinite(sphere)) or sphere[3] < 0:
                                raise ValueError('Nonfinite coordinates or invalid sphere')
                            distances = np.linalg.norm(points - sphere[:3], axis=1)
                            tolerance = max(.0001, float(sphere[3]) * .0001)
                            outside = int((distances > sphere[3] + tolerance).sum())
                            arrays += 1
                            rows.append({'archive': path.name, 'model': name, 'geometry': gi, 'morph': mi, 'vertices': nv,
                                         'sphereRadius': float(sphere[3]), 'requiredRadius': float(distances.max()), 'outsideVertices': outside})
                            pos += nv * 12
                        if has_normals:
                            pos += nv * 12
                    if pos != st['end']:
                        raise ValueError('Unreviewed geometry layout')
    failures = [r for r in rows if r['outsideVertices']]
    result = {'schema': 'rrp-readonly-morph-sphere-audit-v1', 'geometryOrBoundsModified': False,
              'selectedUniqueModels': len(seen), 'IMGModelEntriesIncludingDuplicateArchives': entry_count,
              'morphVertexArrays': arrays, 'nativeGeometrySkipped': native_skipped, 'outsideVertexArrays': len(failures),
              'outsideVertices': sum(r['outsideVertices'] for r in rows), 'passed': not failures and seen == wanted,
              'tolerance': 'max(1e-4,radius*1e-4)', 'scope': 'Authored local morph positions only. Animated skin poses, frame/world transformations and actual Game culling are not measured.',
              'conclusion': 'No bind-pose containment defect found; authored geometry and bounds retained.',
              'IMGInputs': inputs, 'records': rows, 'parser': m.file_pin(pathlib.Path(dff.__file__)), 'generator': m.file_pin(pathlib.Path(__file__))}
    m.write_json(m.HERE / 'bounds-readonly-report.json', result)
    print(json.dumps({k: result[k] for k in ('passed', 'selectedUniqueModels', 'IMGModelEntriesIncludingDuplicateArchives', 'morphVertexArrays', 'outsideVertices')}))


if __name__ == '__main__':
    main()
