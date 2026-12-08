"""Build six isolated opaque-only TEXDB files plus optional alpha QA records.

No IMG/model/collision/skeleton/metadata/TMB/APK or launcher/cache source writes.
The immutable release integrator must replace each DAT+TOC atomically and issue
a new cache generation/hash. This module never installs or publishes anything.
"""
import collections
import json
import pathlib
import struct

import numpy as np
from PIL import Image

import texture_mips as m

OUT = m.HERE / 'candidate-opaque'
RECORDS = m.HERE / 'records-opaque'
ALPHA = m.HERE / 'records-alpha-QA-only'


def build():
    audit = m.qualify()
    m.write_json(m.HERE / 'audit.json', audit)
    selected = {(r['bank'], r['variant'], r['name']): r for r in audit['records'] if r['qualified']}
    once = {}
    proof, banks, alpha_proof = [], [], []
    for bank, variant in [('loader_car', 'dxt'), ('loader_skin', 'dxt'), ('loader_skin', 'etc')]:
        source = m.SOURCE / 'texdb' / bank
        rows = m.get_records(source, bank, variant)
        dest = OUT / 'texdb' / bank
        dest.mkdir(parents=True, exist_ok=True)
        dat = dest / f'{bank}.{variant}.dat'
        toc = [0]
        counts = collections.Counter()
        decoded_growth = 0
        with dat.open('wb') as f:
            for meta, original in rows:
                if original is None:
                    toc.append(0xffffffff)
                    counts['aliasesUnchanged'] += 1
                    continue
                key = (bank, variant, meta['name'])
                r = selected.get(key)
                output = original
                if r:
                    before = m.parse_record(original)
                    identity = (bank, r['name'])
                    if identity in once:
                        cached = once[identity]
                        if r['originalRecordSHA256'] != cached['originalRecordSHA256']:
                            raise ValueError('Shared dxt/etc donor record differs')
                        replacement, levels = cached['bytes'], cached['levels']
                    else:
                        raw, levels = m.build_chain(before['format'], before['width'], before['height'], before['raw'])
                        body = b'\0' * 4 + raw
                        replacement = struct.pack('<HHHHI', before['key'], before['format'], before['width'], before['height'] | 0x8000, len(body)) + body
                        once[identity] = dict(bytes=replacement, levels=levels, originalRecordSHA256=r['originalRecordSHA256'])
                    after = m.parse_record(replacement)
                    if after['raw'][:len(before['raw'])] != before['raw'] or after['format'] != before['format']:
                        raise ValueError('Immutable top-level/format changed')
                    is_alpha = before['format'] == 0x83f3
                    target = (ALPHA if is_alpha else RECORDS) / (r['name'] + '.record')
                    target.parent.mkdir(parents=True, exist_ok=True)
                    target.write_bytes(replacement)
                    row = {'bank': bank, 'variant': variant, 'name': r['name'], 'sourceName': r['sourceName'],
                           'alphaMode': r['alphaMode'], 'format': hex(before['format']), 'width': before['width'], 'height': before['height'],
                           'beforeRecordSHA256': m.sha(original), 'afterRecordSHA256': m.sha(replacement),
                           'topBytesPreserved': True, 'topEncodedSHA256': m.sha(before['raw']), 'levels': levels,
                           'mipBytesAdded': len(after['raw']) - len(before['raw']), 'file': m.file_pin(target)}
                    if is_alpha:
                        # Unknown runtime cutout thresholds are a hard release gate.
                        alpha_proof.append(row)
                        counts['alphaLeftByteExact'] += 1
                    else:
                        output = replacement
                        proof.append(row)
                        counts['opaqueMipsAdded'] += 1
                        decoded_growth += row['mipBytesAdded']
                else:
                    counts['unselectedRecordsByteExact'] += 1
                toc.append(f.tell())
                f.write(output)
            toc[0] = f.tell()
        tocpath = dest / f'{bank}.{variant}.toc'
        tocpath.write_bytes(struct.pack('<' + 'I' * len(toc), *toc))
        # Metadata and thumbnails are immutable dependencies; do not duplicate them.
        result = validate_bank(bank, variant, dat, tocpath, selected)
        if result['changed'] != counts['opaqueMipsAdded']:
            raise ValueError('Independent selected count mismatch')
        banks.append({'bank': bank, 'variant': variant, 'counts': dict(counts), 'validation': result,
                      'sourceDAT': m.file_pin(source / f'{bank}.{variant}.dat'),
                      'sourceTOC': m.file_pin(source / f'{bank}.{variant}.toc'),
                      'outputDAT': m.file_pin(dat), 'outputTOC': m.file_pin(tocpath),
                      'diskBytesAdded': dat.stat().st_size - (source / f'{bank}.{variant}.dat').stat().st_size,
                      'residentGPUBytesAdded': decoded_growth})
    report = {'schema': 'rrp-format-preserving-color-mips-v1', 'candidateOnly': True,
              'physicalARMGameVerified': False, 'publishedOrInstalled': False,
              'productionScope': 'opaque-only', 'uniqueOpaqueTextures': len({r['name'] for r in proof}),
              'modifiedRecordsIncludingVariants': len(proof), 'alphaQAOnlyTextures': len({r['name'] for r in alpha_proof}),
              'protectedSemanticTexturesNeverModified': True, 'modelsGeometrySkeletonCollisionsNeverModified': True,
              'allToplevelEncodedBytesPreserved': True, 'allMetadataAndThumbnailsUnmodified': True,
              'sourceManifest': m.file_pin(m.MANIFEST), 'sourceAudit': m.file_pin(m.AUDIT),
              'generator': m.file_pin(pathlib.Path(__file__)), 'generatorCore': m.file_pin(pathlib.Path(m.__file__)),
              'nativeBCMinimumBlockPolicy': 'Actual Game ARM32/64 reuses first minimum-size BC block. Opaque BC1 final4x4/2x2/1x1 use one identical constant global linear-average block; higher mips retain spatial color data. No Game code changes.',
              'codec': {'Pillow': Image.__version__, 'numpy': np.__version__,
                  'BC': 'Pillow DDS bcn encoder, lower mips only; original top encoded block bytes preserved',
                  'filter': 'IEC sRGB EOTF/OETF; float32 premultiplied-linear exact 2x2 box; straight-alpha storage',
                  'alphaReleaseGate': 'BC3 records are QA-only. Native material alpha-test thresholds not proven.'},
              'banks': banks, 'opaqueRecords': proof, 'alphaQAOnlyRecords': alpha_proof,
              'additionalGPUBytesAcrossAllBanks': sum(b['residentGPUBytesAdded'] for b in banks),
              'additionalGPUBytesActiveDXTOnly': sum(b['residentGPUBytesAdded'] for b in banks if b['variant'] == 'dxt'),
              'additionalDiskBytes': sum(b['diskBytesAdded'] for b in banks)}
    m.write_json(m.HERE / 'candidate-report.json', report)
    print(json.dumps({k: v for k, v in report.items() if k not in ('opaqueRecords', 'alphaQAOnlyRecords', 'banks', 'codec')}, ensure_ascii=False))


def validate_bank(bank, variant, path, tocpath, selected):
    """Independent byte walk over final output, not generator's planned offsets."""
    data = path.read_bytes()
    rawtoc = tocpath.read_bytes()
    if len(rawtoc) % 4:
        raise ValueError('Output TOC is misaligned')
    words = struct.unpack('<' + 'I' * (len(rawtoc) // 4), rawtoc)
    old = m.get_records(m.SOURCE / 'texdb' / bank, bank, variant)
    if words[0] != len(data) or len(words) != len(old) + 1:
        raise ValueError('Output TOC size/count mismatch')
    end = changed = unchanged = aliases = 0
    for (meta, before), off in zip(old, words[1:]):
        if before is None:
            if off != 0xffffffff:
                raise ValueError('Alias offset changed')
            aliases += 1
            continue
        if off != end or off + 16 > len(data):
            raise ValueError('Output record offsets are not contiguous')
        end = off + 12 + struct.unpack_from('<I', data, off + 8)[0]
        if end > len(data):
            raise ValueError('Output record exceeds DAT')
        after = data[off:end]
        item = selected.get((bank, variant, meta['name']))
        if item and item['format'] != 0x83f3:
            a, b = m.parse_record(before), m.parse_record(after)
            if not b['hasMips'] or b['raw'][:len(a['raw'])] != a['raw']:
                raise ValueError('Top mip or complete chain validation failed')
            if (a['key'], a['format'], a['width'], a['height']) != (b['key'], b['format'], b['width'], b['height']):
                raise ValueError('Namespace/format/dimensions changed')
            changed += 1
        else:
            if before != after:
                raise ValueError('Unselected/alpha/protected record changed')
            unchanged += 1
    if end != len(data):
        raise ValueError('Output DAT contains an unexplained tail')
    return {'passed': True, 'changed': changed, 'unselectedRecordBytesPreserved': unchanged, 'aliasesPreserved': aliases,
            'completeMipTailTo1x1': True, 'sameTextureOrder': True, 'sameNameHashes': True, 'sameFormats': True}


if __name__ == '__main__':
    build()
