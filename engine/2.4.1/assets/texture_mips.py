"""Bounded, format-preserving TEXDB mip generator. Never writes source cache.

The immutable top GPU bytes, GL format, alpha declaration, texture name, and
thumbnail remain unchanged. Only qualified color textures receive lower mips.
BC1 is RGB (not one-bit-alpha BC1); BC3 is straight alpha on disk, filtered in
linear-light premultiplied space and returned to straight alpha before encoding.
"""
from __future__ import annotations

import collections
import hashlib
import io
import json
import pathlib
import re
import struct
import sys

import numpy as np
from PIL import Image, ImageFile

HERE = pathlib.Path(__file__).resolve().parent
WS = HERE.parents[2]
SOURCE = WS / 'work/resource-import-20261207/models-audit/candidate-production-overlay'
AUDIT = SOURCE.parent / 'production-overlay-audit.json'
MANIFEST = SOURCE.parent / 'production-overlay-manifest.json'
MAX_RECORD = 64 * 1024 * 1024
MAX_SIDE = 4096
FORMATS = {0x83F0: ('BC1_RGB', 8), 0x83F3: ('BC3_RGBA', 16), 0x8363: ('RGB565', 2)}
# Dynamic semantics and data-map names are excluded before the namespace rewrite.
PROTECTED = re.compile(r'(^remap|plate|headlamp|headlight|lights|normal|(?:^|_)nrm|bump|roughness|metallic|specular|(?:^|_)mask|lightmap|occlusion|heightmap)', re.I)


def sha(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def file_pin(path: pathlib.Path) -> dict:
    h = hashlib.sha256()
    with path.open('rb') as f:
        for b in iter(lambda: f.read(1024 * 1024), b''):
            h.update(b)
    return {'path': path.relative_to(WS).as_posix(), 'size': path.stat().st_size, 'sha256': h.hexdigest()}


def write_json(path: pathlib.Path, obj) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(obj, ensure_ascii=False, indent=2) + '\n', encoding='utf8', newline='\n')


def mip_size(fmt: int, w: int, h: int) -> int:
    if fmt not in FORMATS:
        raise ValueError(f'Unsupported GL format {fmt:#x}')
    if not 1 <= w <= MAX_SIDE or not 1 <= h <= MAX_SIDE:
        raise ValueError('Texture dimension out of bounds')
    if fmt == 0x8363:
        return w * h * 2
    return ((w + 3) // 4) * ((h + 3) // 4) * FORMATS[fmt][1]


def dimensions(w: int, h: int):
    while True:
        yield w, h
        if (w, h) == (1, 1):
            return
        w, h = max(1, w // 2), max(1, h // 2)


def unrle(body: bytes, block: int) -> bytes:
    if len(body) < 4:
        raise ValueError('Short RLE header')
    if body[:4] == b'\0' * 4:
        if len(body) - 4 > MAX_RECORD:
            raise ValueError('Uncompressed payload exceeds budget')
        return body[4:]
    marker = body[0]
    out = bytearray()
    pos = 4
    while pos < len(body):
        if body[pos] == marker:
            if pos + 2 + block > len(body) or body[pos + 1] == 0:
                raise ValueError('Truncated or empty RLE run')
            count = body[pos + 1]
            value = body[pos + 2:pos + 2 + block]
            pos += 2 + block
        else:
            if pos + block > len(body):
                raise ValueError('Truncated RLE literal')
            count, value = 1, body[pos:pos + block]
            pos += block
        if len(out) + count * block > MAX_RECORD:
            raise ValueError('RLE expansion exceeds budget')
        out.extend(value * count)
    return bytes(out)


def parse_record(record: bytes) -> dict:
    if len(record) < 16:
        raise ValueError('Short DAT record')
    key, fmt, w, hf, length = struct.unpack_from('<HHHHI', record)
    if length != len(record) - 12 or length > MAX_RECORD:
        raise ValueError('DAT length/budget mismatch')
    h = hf & 0x7fff
    block = FORMATS[fmt][1] if fmt in (0x83F0, 0x83F3) else 4
    raw = unrle(record[12:], block)
    sizes = [mip_size(fmt, x, y) for x, y in dimensions(w, h)] if hf & 0x8000 else [mip_size(fmt, w, h)]
    if len(raw) != sum(sizes):
        raise ValueError('Mip payload length does not match complete declared chain')
    return {'key': key, 'format': fmt, 'width': w, 'height': h, 'hasMips': bool(hf & 0x8000), 'raw': raw, 'sizes': sizes}


def dds_header(fmt: int, w: int, h: int) -> bytes:
    fourcc = b'DXT1' if fmt == 0x83F0 else b'DXT5'
    header = struct.pack('<7I', 124, 0x00081007, h, w, mip_size(fmt, w, h), 0, 1) + b'\0' * 44
    header += struct.pack('<II4s5I', 32, 4, fourcc, 0, 0, 0, 0, 0) + struct.pack('<5I', 0x1000, 0, 0, 0, 0)
    return b'DDS ' + header


def decode(fmt: int, w: int, h: int, raw: bytes) -> np.ndarray:
    if len(raw) != mip_size(fmt, w, h):
        raise ValueError('Wrong single-mip byte length')
    if fmt == 0x8363:
        words = np.frombuffer(raw, '<u2').reshape(h, w).astype(np.uint32)
        rgb = np.stack(((words >> 11) * 255 / 31, ((words >> 5) & 63) * 255 / 63, (words & 31) * 255 / 31), axis=-1)
        a = np.full((h, w, 1), 255, dtype=np.uint8)
        return np.concatenate((np.floor(rgb + .5).astype(np.uint8), a), axis=-1)
    with Image.open(io.BytesIO(dds_header(fmt, w, h) + raw)) as im:
        im.load()
        out = np.array(im.convert('RGBA'), dtype=np.uint8)
    if fmt == 0x83F0:
        # EXT_s3tc RGB BC1 has alpha=1 even when c0 <= c1 and index3.
        out[..., 3] = 255
    return out


def encode(fmt: int, rgba: np.ndarray) -> bytes:
    h, w, c = rgba.shape
    if c != 4 or rgba.dtype != np.uint8:
        raise ValueError('Expected quantized RGBA image')
    if fmt == 0x8363:
        rgb = rgba[..., :3].astype(np.uint32)
        r = (rgb[..., 0] * 31 + 127) // 255
        g = (rgb[..., 1] * 63 + 127) // 255
        b = (rgb[..., 2] * 31 + 127) // 255
        out = ((r << 11) | (g << 5) | b).astype('<u2').tobytes()
    elif fmt in (0x83F0, 0x83F3):
        mode = 'RGB' if fmt == 0x83F0 else 'RGBA'
        data = rgba[..., :3] if mode == 'RGB' else rgba
        im = Image.fromarray(data, mode)
        buf = io.BytesIO()
        im.save(buf, format='DDS', pixel_format='DXT1' if fmt == 0x83F0 else 'DXT5')
        encoded = buf.getvalue()
        if encoded[:4] != b'DDS ' or len(encoded) < 128:
            raise ValueError('Unexpected Pillow BC encoder envelope')
        out = encoded[128:]
    else:
        raise ValueError('Encoder format is not reviewed')
    if len(out) != mip_size(fmt, w, h):
        raise ValueError('Encoder produced unexpected block layout')
    return out


def to_linear(rgb):
    rgb = rgb.astype(np.float32) / 255
    return np.where(rgb <= .04045, rgb / 12.92, ((rgb + .055) / 1.055) ** 2.4)


def to_srgb(rgb):
    rgb = np.clip(rgb, 0, 1)
    srgb = np.where(rgb <= .0031308, rgb * 12.92, 1.055 * rgb ** (1 / 2.4) - .055)
    return np.floor(np.clip(srgb, 0, 1) * 255 + .5).astype(np.uint8)


def reduce_box(values: np.ndarray) -> np.ndarray:
    h, w, _ = values.shape
    if (w & (w - 1)) or (h & (h - 1)):
        raise ValueError('Only exact power-of-two authored images are qualified')
    if h > 1:
        values = values.reshape(h // 2, 2, w, -1).mean(axis=1, dtype=np.float32)
    if w > 1:
        values = values.reshape(max(1, h // 2), w // 2, 2, -1).mean(axis=2, dtype=np.float32)
    return values


def build_chain(fmt: int, w: int, h: int, top: bytes) -> tuple[bytes, list[dict]]:
    rgba = decode(fmt, w, h, top)
    alpha = rgba[..., 3:4].astype(np.float32) / 255
    accum = np.concatenate((to_linear(rgba[..., :3]) * alpha, alpha), axis=-1)
    # Actual packaged Game CreateRaster advances its payload pointer only when
    # GetMipSize(current)>GetMipSize(next). BC1's4x4/2x2/1x1 all occupy8bytes,
    # so these native uploads reuse one block. Make that *shared* minimum block
    # a constant global linear average; its2x2/1x1 crops then remain correct.
    # Higher mips retain their spatial color data. Original top blocks never change.
    shared_min_block = top if fmt == 0x83f0 and max(w, h) <= 4 else None
    global_accum = accum.mean(axis=(0, 1), keepdims=True, dtype=np.float64)
    chunks = [top]
    levels = [{'level': 0, 'width': w, 'height': h, 'bytes': len(top), 'sha256': sha(top), 'topPreserved': True}]
    for level, (mw, mh) in enumerate(list(dimensions(w, h))[1:], 1):
        accum = reduce_box(accum)
        a = accum[..., 3:4]
        color = np.divide(accum[..., :3], a, out=np.zeros_like(accum[..., :3]), where=a > 0)
        quant = np.concatenate((to_srgb(color), np.floor(np.clip(a, 0, 1) * 255 + .5).astype(np.uint8)), axis=-1)
        native_shared = fmt == 0x83f0 and max(mw, mh) <= 4
        if native_shared:
            constant = np.concatenate((to_srgb(global_accum[..., :3]), np.full((1, 1, 1), 255, dtype=np.uint8)), axis=-1)
            quant = np.broadcast_to(constant, (mh, mw, 4)).copy()
            if shared_min_block is None:
                # Encode a full physical4x4 block, then repeat its exact bytes.
                # This avoids relying on codec padding for sub-block dimensions.
                shared_min_block = encode(fmt, np.broadcast_to(constant, (4, 4, 4)).copy())
            encoded = shared_min_block
        else:
            encoded = encode(fmt, quant)
        actual = decode(fmt, mw, mh, encoded)
        weighted_error = np.abs(to_linear(actual[..., :3]) - to_linear(quant[..., :3])) * (quant[..., 3:4] / 255)
        levels.append({'level': level, 'width': mw, 'height': mh, 'bytes': len(encoded), 'sha256': sha(encoded),
                       'alphaMeanExpected': float(a.mean()), 'alphaMeanDecoded': float(actual[..., 3].mean() / 255),
                       'alphaMaxError': int(np.abs(actual[..., 3].astype(np.int16) - quant[..., 3].astype(np.int16)).max()),
                       'nativeSharedMinimumBCBlock': native_shared,
                       'premultipliedLinearRGB_MAE': float(weighted_error.mean())})
        chunks.append(encoded)
    return b''.join(chunks), levels


def metadata(path: pathlib.Path) -> list[dict]:
    rows = []
    for line in path.read_text('cp1251').splitlines():
        m = re.match(r'^"([^\"]+)"', line)
        if not m:
            continue
        fields = dict(re.findall(r'(\w+)=("[^\"]*"|\S+)', line[m.end():]))
        rows.append(dict(name=m[1], **{k: v.strip('"') for k, v in fields.items()}))
    return rows


def get_records(folder: pathlib.Path, bank: str, variant: str):
    data = (folder / f'{bank}.{variant}.dat').read_bytes()
    tocraw = (folder / f'{bank}.{variant}.toc').read_bytes()
    rows = metadata(folder / f'{bank}.txt')
    if len(tocraw) != (len(rows) + 1) * 4:
        raise ValueError('TOC row count/alignment')
    toc = struct.unpack('<' + 'I' * (len(rows) + 1), tocraw)
    if toc[0] != len(data):
        raise ValueError('TOC total length')
    end = 0
    result = []
    for row, off in zip(rows, toc[1:]):
        if off == 0xffffffff:
            result.append((row, None))
            continue
        if off != end or off + 16 > len(data):
            raise ValueError('Nonsequential/invalid DAT offset')
        length = struct.unpack_from('<I', data, off + 8)[0]
        end = off + 12 + length
        if end > len(data) or length > MAX_RECORD:
            raise ValueError('Out-of-bounds record')
        result.append((row, data[off:end]))
    if end != len(data):
        raise ValueError('Unexplained DAT tail')
    return result


def qualify() -> dict:
    manifest = json.loads(MANIFEST.read_text('utf8'))
    pins = []
    for expected in manifest['files']:
        path = SOURCE / expected['path']
        actual = file_pin(path)
        if (actual['size'], actual['sha256']) != (expected['size'], expected['sha256']):
            raise ValueError('Frozen production overlay differs: ' + expected['path'])
        pins.append(actual)
    audit = json.loads(AUDIT.read_text('utf8'))
    inverse = {kind: {target: source for source, target in names.items()} for kind, names in audit['namespaces'].items()}
    records = []
    summary = []
    for bank, variant, kind in [('loader_car', 'dxt', 'cars'), ('loader_skin', 'dxt', 'skins'), ('loader_skin', 'etc', 'skins')]:
        rows = get_records(SOURCE / 'texdb' / bank, bank, variant)
        count = collections.Counter()
        for meta, raw in rows:
            name = meta['name']
            if not name.startswith(('r7c_', 'r7s_')):
                continue
            original = inverse[kind][name]
            rec = parse_record(raw)
            reason = None
            if PROTECTED.search(original):
                reason = 'protected-semantic-or-data-map'
            elif rec['hasMips']:
                reason = 'already-complete'
            elif rec['width'] & (rec['width'] - 1) or rec['height'] & (rec['height'] - 1):
                reason = 'NPOT-native-path-not-reviewed'
            item = {k: v for k, v in rec.items() if k != 'raw'}
            item.update(bank=bank, variant=variant, name=name, sourceName=original, alphaMode=meta.get('alphamode'),
                        originalRecordSHA256=sha(raw), originalTopSHA256=sha(rec['raw']), reason=reason,
                        colorRole='authored-RW-diffuse-texture', qualified=reason is None)
            records.append(item)
            count['selected' if reason is None else 'excluded'] += 1
            count['topOnly'] += not rec['hasMips']
        summary.append(dict(bank=bank, variant=variant, totalSlots=len(rows), **count))
    report = {'schema': 'rrp-engine-assets-mip-audit-v1', 'candidateOnly': True, 'sourceCacheModified': False,
              'baselineVersion': '2.3.0 native over 2.2.2 asset pack',
              'productionOverlayManifest': file_pin(MANIFEST), 'productionOverlayAudit': file_pin(AUDIT),
              'sourcePins': pins, 'summary': summary, 'records': records,
              'protectedPolicy': PROTECTED.pattern,
              'alphaPolicy': 'Top mip, alpha format/declaration and TMB unchanged; premultiplied-linear averaging for optional alpha candidate. No unknown cutout threshold invented.',
              'formatPolicy': {hex(k): v[0] for k, v in FORMATS.items()}}
    return report


if __name__ == '__main__':
    report = qualify()
    write_json(HERE / 'audit.json', report)
    print(json.dumps({'summary': report['summary'], 'pins': len(report['sourcePins'])}))
