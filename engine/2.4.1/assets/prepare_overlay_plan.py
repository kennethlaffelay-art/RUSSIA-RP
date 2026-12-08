"""Prepare immutable generation23 recipes/metadata, never publish or patch APK.

Rebases six mip-enabled DAT/TOC outputs to the SAME pinned pre-resource rows used
by generation22. Thus the proven launcher receives one resource_pack layer, not
an illegal resource_pack nested in resource_pack. Seven other resource changes
retain their exact existing HDR2 recipes/tiles. Every one of13 streams is hashed
independently against its declared target before a new candidate pack is sealed.
"""
import copy
import hashlib
import io
import json
import pathlib
import re
import struct
import zipfile
import zlib

import texture_mips as m

APK = m.WS / 'outputs/RUSSIA-RP-2.3.0.apk'
APK_SHA = 'bdced6181d8dcc1b052ee2ce37a22cadf20acf56fd283f31891edfa6fe5fd7f5'
OLD_PACK = m.WS / 'work/resource-import-20261207/cache-pack/resource-pack.zip'
OLD_PACK_SHA = 'e19e715c4d70c789c1287afb0d829efe5a10755eb187f138341049c4ec0c0e12'
BASE = m.WS / 'work/graphics-upgrade-20261206/audit-engine-assets/materialized-hd'
OUT = m.HERE / 'client-patch'
PACK = m.HERE / 'immutable-pack'
CHUNK = 1024 * 1024


def encoded(value):
    return (json.dumps(value, ensure_ascii=False, indent=2) + '\n').encode('utf8')


def at(root, name):
    p = root / name
    if not p.resolve().is_relative_to(root.resolve()) or '\\' in name:
        raise ValueError('Unsafe output path')
    return p


def save(path, data):
    path.parent.mkdir(parents=True, exist_ok=True)
    if path.exists() and path.read_bytes() != data:
        raise ValueError('Refuse to silently change a sealed content-addressed asset: ' + path.name)
    path.write_bytes(data)


def split_recipe(raw, expected_size):
    if len(raw) < 16:
        raise ValueError('Short HDR2')
    magic, size, count = struct.unpack_from('>4sQI', raw)
    if magic != b'HDR2' or size != expected_size or count > 100000 or len(raw) != 16 + count * 48:
        raise ValueError('HDR2 envelope')
    result, cursor = [], 0
    for i in range(count):
        off, oldn, newn, digest = struct.unpack_from('>QII32s', raw, 16 + i * 48)
        if off < cursor or off + oldn > expected_size:
            raise ValueError('HDR2 non-monotonic/out-of-bounds region')
        cursor = off + oldn
        result.append((off, oldn, newn, digest.hex()))
    return result


def stream_verify(base, spans, target):
    digest, written, cursor = hashlib.sha256(), 0, 0
    with base.open('rb') as f:
        def append(source, n):
            nonlocal written
            while n:
                b = source.read(min(CHUNK, n))
                if not b:
                    raise ValueError('Short HDR2 rebuild source')
                digest.update(b)
                written += len(b)
                n -= len(b)
        for off, oldn, newn, key in spans:
            append(f, off - cursor)
            f.seek(oldn, 1)
            tile = PACK / 'tiles' / key
            if tile.stat().st_size != newn or m.file_pin(tile)['sha256'] != key:
                raise ValueError('Tile content hash or length mismatch')
            with tile.open('rb') as t:
                append(t, newn)
            cursor = off + oldn
        append(f, base.stat().st_size - cursor)
    if (written, digest.hexdigest()) != (target['size'], target['sha256']):
        raise ValueError('Independent stream reconstruction mismatch: ' + target['path'])
    return {'bytes': written, 'sha256': digest.hexdigest(), 'passed': True}


def main():
    if m.file_pin(APK)['sha256'] != APK_SHA or m.file_pin(OLD_PACK)['sha256'] != OLD_PACK_SHA:
        raise ValueError('Release or immutable old resource pack pin differs')
    report = json.loads((m.HERE / 'candidate-report.json').read_text('utf8'))
    replacements = {}
    for bank in report['banks']:
        for suffix in ('DAT', 'TOC'):
            p = m.WS / bank['output' + suffix]['path']
            if m.file_pin(p) != bank['output' + suffix]:
                raise ValueError('Frozen texture candidate changed')
            name = p.relative_to(m.HERE / 'candidate-opaque').as_posix()
            replacements[name] = p
    with zipfile.ZipFile(APK) as z:
        rawplan, rawtarget = z.read('assets/unified/source-plan.json'), z.read('assets/unified/target-manifest.json')
        plan, target = json.loads(rawplan), json.loads(rawtarget)
        if (target['generation'], len(target['files'])) != (22, 313) or m.sha(rawtarget) != 'cdac921455f07901c5f51e73552b2fd1de2beac5421a12c5f5b55cd6ad99ae68':
            raise ValueError('APK current cache catalog differs')
        original_entries = {n: {'size': z.getinfo(n).file_size, 'sha256': m.sha(z.read(n)), 'zipCRC32': f'{z.getinfo(n).CRC:08x}'}
                            for n in ('classes15.dex', 'assets/unified/source-plan.json', 'assets/unified/target-manifest.json', 'assets/json/weik-cache.json')}
        all_dex = {n: m.sha(z.read(n)) for n in z.namelist() if re.fullmatch(r'classes\d*\.dex', n)}
        native = {n: m.sha(z.read(n)) for n in z.namelist() if re.fullmatch(r'lib/(arm64-v8a|armeabi-v7a)/(libGame|libmultiplayer)\.so', n)}
        image_assets = {n: m.sha(z.read(n)) for n in z.namelist() if n.startswith('assets/figma/')}
    if len(replacements) != 6 or len(all_dex) != 15:
        raise ValueError('Expected six texture files /15 inherited DEX')
    assets = OUT / 'src/main/assets'
    baseline = OUT / 'baseline-assets'
    baseline.mkdir(parents=True, exist_ok=True)
    (baseline / 'source-plan.json').write_bytes(rawplan)
    (baseline / 'target-manifest.json').write_bytes(rawtarget)
    (assets / 'unified').mkdir(parents=True, exist_ok=True)
    (assets / 'unified/legacy-resource-target-manifest.json').write_bytes(rawtarget)
    newsteps, proof, used_recipes, used_tiles = {}, [], set(), set()
    with zipfile.ZipFile(OLD_PACK) as oldzip:
        for row in plan['files']:
            recipe = row['recipe']
            if recipe['source'] != 'resource_pack':
                if row['path'] in replacements:
                    raise ValueError('Candidate does not replace an existing resource row')
                continue
            base, oldstep = recipe['base'], recipe['step']
            if base['recipe']['source'] == 'resource_pack':
                raise ValueError('Unexpected nested resource baseline')
            bpath = at(BASE, row['path'])
            if (bpath.stat().st_size, m.file_pin(bpath)['sha256']) != (base['size'], base['sha256']):
                raise ValueError('Pinned pre-resource base mismatch')
            if row['path'] in replacements:
                candidate = replacements[row['path']]
                if candidate.suffix == '.dat':
                    # Preserve every byte of the complete original bank prefix.
                    with bpath.open('rb') as a, candidate.open('rb') as b:
                        left = base['size']
                        while left:
                            n = min(CHUNK, left)
                            if a.read(n) != b.read(n):
                                raise ValueError('DAT no longer preserves exact original prefix')
                            left -= n
                        inserted = b.read()
                    off, oldn = base['size'], 0
                else:
                    inserted, off, oldn = candidate.read_bytes(), 0, base['size']
                key = m.sha(inserted)
                save(PACK / 'tiles' / key, inserted)
                spans = [(off, oldn, len(inserted), key)]
                rawrecipe = struct.pack('>4sQI', b'HDR2', base['size'], 1) + struct.pack('>QII32s', off, oldn, len(inserted), bytes.fromhex(key))
                name = 'resource-' + m.sha(rawrecipe) + '.recipe'
                save(PACK / 'recipes' / name, rawrecipe)
                after = {'path': row['path'], 'size': candidate.stat().st_size, 'sha256': m.file_pin(candidate)['sha256']}
                step = {'path': row['path'], 'inputBytes': base['size'], 'inputSHA256': base['sha256'],
                        'outputBytes': after['size'], 'outputSHA256': after['sha256'], 'mode': 'B', 'payload': name}
                old22 = {k: row[k] for k in ('path', 'size', 'sha256')}
                row.update(after)
                row['recipe'] = {'source': 'resource_pack', 'base': base, 'step': step}
                newsteps[row['path']] = dict(before22=old22, beforeRecipeBase=base, after=after, step=step,
                                             source=m.file_pin(candidate), outputCRC32=f'{zlib.crc32(candidate.read_bytes()) & 0xffffffff:08x}')
            else:
                step = oldstep
                name = step['payload']
                if not re.fullmatch(r'resource-[a-f0-9]{64}\.recipe', name):
                    raise ValueError('Unsafe inherited recipe name')
                rawrecipe = oldzip.read('assets/graphics64/' + name)
                if m.sha(rawrecipe) != name[9:-7]:
                    raise ValueError('Inherited recipe content address mismatch')
                save(PACK / 'recipes' / name, rawrecipe)
                spans = split_recipe(rawrecipe, base['size'])
                for off, oldn, newn, key in spans:
                    tile = oldzip.read('assets/graphics64/tiles/' + key)
                    if m.sha(tile) != key or len(tile) != newn:
                        raise ValueError('Inherited tile hash/size mismatch')
                    save(PACK / 'tiles' / key, tile)
            spans = split_recipe(rawrecipe, base['size'])
            used_recipes.add(name)
            used_tiles.update(s[3] for s in spans)
            proof.append({'path': row['path'], 'baseSHA256': base['sha256'], 'targetSHA256': row['sha256'],
                          'recipeSHA256': m.sha(rawrecipe), 'streamReconstruction': stream_verify(bpath, spans, row),
                          'mipCandidateChanged': row['path'] in replacements})
    if len(proof) != 13 or len(newsteps) != 6:
        raise ValueError('Resource pack transaction scope changed')
    packpath = PACK / 'resource-pack-generation23.zip'
    with zipfile.ZipFile(packpath, 'w', compression=zipfile.ZIP_DEFLATED, compresslevel=6) as z:
        for names, directory, prefix in ((used_recipes, 'recipes', 'assets/graphics64/'), (used_tiles, 'tiles', 'assets/graphics64/tiles/')):
            for name in sorted(names):
                p = PACK / directory / name
                entry = zipfile.ZipInfo(prefix + name, (2026, 12, 8, 0, 0, 0))
                entry.compress_type = zipfile.ZIP_DEFLATED
                entry.external_attr = 0o100644 << 16
                with p.open('rb') as source, z.open(entry, 'w', force_zip64=True) as dest:
                    while b := source.read(CHUNK):
                        dest.write(b)
    pin = m.file_pin(packpath)
    url = 'https://github.com/kennethlaffelay-art/RUSSIA-RP/releases/download/russia-rp-v2.4.0/resources-' + pin['sha256'] + '.zip'
    plan['sources']['resourcePack'] = {'url': url, 'size': pin['size'], 'sha256': pin['sha256'],
        'provenance': 'Existing94 semantic models retained;243 opaque donor textures gain full lower mip chains. Original top blocks, alpha assets, metadata and TMB unchanged.'}
    plan['engineAssetMipRevision'] = {'generation': 23, 'opaqueTextures': 243, 'recordsIncludingVariants': 317,
                                     'alphaTexturesDeferred': 47, 'headlightTexturesDeferred': 2, 'physicalARMGameVerified': False,
                                     'nativeMinimumBCBlock': 'OpaqueBC1 final4x4/2x2/1x1 share one constant linear-average block, matching actual ARM32/64 CreateRaster pointer reuse. Original top blocks unchanged.'}
    plan['requiredOrder'].append('Generation23 replaces the single pinned13-file resource pack; six DAT/TOC outputs gain opaque color mips; no nested resource_pack.')
    planbytes = encoded(plan)
    for row in target['files']:
        if row['path'] in newsteps:
            row.update(newsteps[row['path']]['after'])
    oldpin = m.sha(rawtarget)
    target.update(generation=23, baseGeneration=22, sourceManifestSHA256=m.sha(planbytes),
                  engineAssetMips={'opaqueTextures': 243, 'changedFiles': 6, 'existingFilesUnchanged': 307,
                                   'baseManifestSHA256': oldpin, 'alphaModeAndTopEncodedBytesPreserved': True, 'physicalARMGameVerified': False})
    targetbytes = encoded(target)
    (assets / 'unified/source-plan.json').write_bytes(planbytes)
    (assets / 'unified/target-manifest.json').write_bytes(targetbytes)
    replacements_apk = []
    for name in ('source-plan.json', 'target-manifest.json'):
        path = assets / 'unified' / name
        replacements_apk.append({'entry': 'assets/unified/' + name, 'original': original_entries['assets/unified/' + name],
                                 'candidate': m.file_pin(path), 'candidateCRC32': f'{zlib.crc32(path.read_bytes()) & 0xffffffff:08x}'})
    legacy = assets / 'unified/legacy-resource-target-manifest.json'
    result = {'schema': 'rrp-engine-apk-overlay-plan-v1', 'status': 'prepared-not-published-not-installed',
       'baselineAPK': m.file_pin(APK), 'proposedVersionName': '2.4.0', 'proposedVersionCode': 94,
       'cacheGeneration': 23, 'previousCacheGeneration': 22, 'cachePIN': m.sha(targetbytes), 'previousCachePIN': oldpin,
       'sourcePlanSHA256': m.sha(planbytes), 'targetRows': 313, 'cacheBytes': sum(r['size'] for r in target['files']),
       'definitiveTextureScope': {'uniqueOpaque': 243, 'modifiedRecordsIncludingDXTAndETC': 317, 'alphaQAOnlyNotActivated': 47,
                                  'protectedHeadlightNotChanged': 2, 'totalNamespacedDonorTextures': 292},
       'resourcePack': dict(pin, plannedImmutableURL=url, published=False, recipes=len(used_recipes), tiles=len(used_tiles)),
       'resourceRecipeReconstruction': proof, 'changedCacheFiles': newsteps, 'apkAssetReplacements': replacements_apk,
       'newAPKAssets': [{'entry': 'assets/unified/legacy-resource-target-manifest.json', 'candidate': m.file_pin(legacy),
                          'candidateCRC32': f'{zlib.crc32(legacy.read_bytes()) & 0xffffffff:08x}'}],
       'requiredNarrowDEXChange': {'entry': 'classes15.dex', 'baselineSHA256': all_dex['classes15.dex'],
                                  'class': 'Lcom/russiarp/unified/CacheGate;',
                                  'changes': ['Render new current PIN', 'Add generation22 cdac recovery branch to new legacy-resource manifest'],
                                  'candidatePending': True},
       'mustRemainByteExact': {'dexExceptClasses15': {n: h for n, h in all_dex.items() if n != 'classes15.dex'},
                               'GameAndMultiplayer': native, 'figmaAssets': image_assets,
                               'legacyWeikCatalog': original_entries['assets/json/weik-cache.json']},
       'crcPolicy': 'Recompute APK ZIP CRC32 for replaced/new entries; Android DEX SHA1+Adler32 and APK signing handled by root build. Cache gate authenticates SHA256; old weik-cache.json remains original stock download range catalog.',
       'immutableDependencies': {'all13ProductionSourcePins': json.loads((m.HERE/'audit.json').read_text('utf8'))['sourcePins'],
                                 'TXTandTMB': 'No changes. Aliases, semantic global plates/remap/lights and all47 BC3 record bytes unchanged.',
                                 'DATTOCTransaction': 'Update all six targets in source-plan+target-manifest; global313-file SHA transaction guards activation.'},
       'installedCacheUpdate': [
          'CacheGate.prepare verifies the new compiled PIN against target-manifest before reading phone files.',
          'Recover old generation22 journals using its exact legacy catalog and .RMLT-rrp-backup-cdac921455f0 before new recovery.',
          'Old RMLT/Wake bytes are accepted only if equal to target23 or exact row.recipe.base. Other stale/unknown bytes cannot win over target hashes.',
          'If generation22 RMLT is not the pre-resource base21 row, launcher reconstructs a known base from existing immutable stock/graphics sources, then applies the single new pack.',
          'Download new content-addressed resource ZIP into private cache/unified-downloads/resources-NEW_SHA.zip, never reuse or overwrite old GitHub release URL.',
          'Verify input+output hashes, stage six changed files, validate all313 targets, journal+rename transaction, write new .rrp-cache-ready-v1 only after complete verification.',
          'Do not delete or modify source phone Wake. Keep local settings and credentials outside cache manifests.'
       ],
       'acceptanceRequired': ['CPU18checks+all13 HDR2 stream hashes', 'Actual supported GLES2/3 upload/sample fixtures',
                              'Actual app CacheGate migration22->23 and interrupted22 journal recovery', 'PhysicalARM game remains unverified until real scene run'],
       'generator': m.file_pin(pathlib.Path(__file__))}
    m.write_json(m.HERE / 'apk-overlay-plan.json', result)
    print(json.dumps({k: result[k] for k in ('status', 'cachePIN', 'sourcePlanSHA256', 'cacheGeneration', 'definitiveTextureScope', 'resourcePack')}))


if __name__ == '__main__':
    main()
