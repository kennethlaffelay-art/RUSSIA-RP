"""Compile the graphics adapter against the frozen phone UI; preserve the SA ABI."""
import copy, hashlib, json, os, pathlib, re, struct, subprocess, sys, tempfile, zipfile
ROOT = pathlib.Path(__file__).resolve().parent
WS = pathlib.Path(os.environ.get('RRP_WORKSPACE', str(ROOT.parents[1]))).resolve()
PROJECT = ROOT / 'project'
BUILD = ROOT / 'build'
BASE = WS / 'outputs/RUSSIA-RP-2.0.4.apk'
BASE_SHA = '1097b6eee9fc64193b867c85a3e1f10d9f77a08f1cc25f0598b83d179af7c889'
VERSION, CODE = '2.0.5', 86
OLD, PACKAGE = 'com.russiarp.moshud', 'com.russiarp.client'
SDK = json.loads(pathlib.Path(os.environ.get('RRP_TOOLCHAIN_JSON', str(WS / 'work/unified-launch-20261206/toolchain/toolchain.json'))).read_text())
PRIVATE = pathlib.Path(os.environ['USERPROFILE']) / '.codex/private/russia-rp-unified'
sys.path.insert(0, str(PROJECT / 'backend'))
from axml import Manifest, NO

def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()

def run(*args, log):
    result = subprocess.run(list(map(str, args)), capture_output=True, text=True, encoding='utf8', errors='replace')
    (BUILD / log).write_text(result.stdout + result.stderr, encoding='utf8')
    if result.returncode:
        raise RuntimeError(f'{pathlib.Path(str(args[0])).name}: {result.stdout}{result.stderr}')
    return result.stdout + result.stderr

def raw_copy(source, dest, entry):
    if entry.flag_bits & 8:
        raise ValueError('Streaming ZIP entry unsupported')
    info = copy.copy(entry)
    source.fp.seek(entry.header_offset)
    header = source.fp.read(30)
    name, extra = struct.unpack_from('<HH', header, 26)
    info.header_offset = dest.fp.tell()
    dest.fp.write(header)
    remaining = name + extra + entry.compress_size
    while remaining:
        block = source.fp.read(min(remaining, 1024 * 1024))
        if not block: raise EOFError(entry.filename)
        dest.fp.write(block)
        remaining -= len(block)
    dest.start_dir = dest.fp.tell()
    dest.filelist.append(info)
    dest.NameToInfo[info.filename] = info
    dest._didModify = True

def manifest(raw):
    m = Manifest(raw)
    edits = []
    for i, event in list(m.events()):
        chunk = bytearray(m.parts[i][3])
        changed = False
        attrs = {a['name']: a['value'] for a in event['attributes']}
        for attr in event['attributes']:
            value, typ, new = attr['value'], attr['type'], None
            if typ == 3 and isinstance(value, str) and (value == OLD or value.startswith(OLD + '.')):
                new = value.replace(OLD, PACKAGE, 1)
            if event['tag'] == 'manifest' and attr['name'] == 'versionName': new = VERSION
            if event['tag'] == 'manifest' and attr['name'] == 'versionCode': new, typ = CODE, 16
            if event['tag'] == 'application' and attr['name'] == 'label': new, typ = 'RUSSIA RP 2', 3
            if event['tag'] == 'activity' and attrs.get('name') == 'com.russiarp.unified.LauncherActivity' and attr['name'] == 'label':
                new, typ = 'RUSSIA RP 2', 3
            if new is None: continue
            encoded = m.add_string(new) if typ == 3 else new
            off = attr['offset']
            struct.pack_into('<I', chunk, off + 8, encoded if typ == 3 else NO)
            struct.pack_into('<HBBI', chunk, off + 12, 8, 0, typ, encoded)
            edits.append({'tag': event['tag'], 'attribute': attr['name'], 'before': value, 'after': new})
            changed = True
        if changed:
            part = m.parts[i]
            m.parts[i] = (part[0], part[1], part[2], bytes(chunk))
    result = m.serialize()
    for _, event in Manifest(result).events():
        for attr in event['attributes']:
            value = attr['value']
            if attr['type'] == 3 and isinstance(value, str) and (value == OLD or value.startswith(OLD + '.')):
                raise ValueError('Old registered identity retained')
    return result, edits

def main():
    if sha(BASE) != BASE_SHA: raise ValueError('Pinned phone UI APK changed')
    BUILD.mkdir(exist_ok=True)
    fresh = pathlib.Path(tempfile.mkdtemp(prefix='compile-', dir=BUILD))
    classes, dex = fresh / 'classes', fresh / 'dex'
    classes.mkdir(exist_ok=True); dex.mkdir(exist_ok=True)
    sources = sorted((PROJECT / 'src/main/java').rglob('*.java'))
    args = ['-encoding', 'UTF-8', '-source', '8', '-target', '8', '-bootclasspath',
            SDK['android_jar'] + os.pathsep + SDK['core_lambda_stubs'], '-d', str(classes), *map(str, sources)]
    argfile = BUILD / 'javac.args'
    argfile.write_text('\n'.join('"' + s.replace('\\', '/') + '"' for s in args), encoding='utf8')
    run(SDK['javac'], '@' + str(argfile), log='javac.log')
    run(SDK['java'], '-cp', SDK['d8_jar'], 'com.android.tools.r8.D8', '--release', '--min-api', '26',
        '--lib', SDK['android_jar'], '--output', dex, *sorted(classes.rglob('*.class')), log='d8.log')
    unsigned, aligned = BUILD / 'unsigned.apk', BUILD / 'aligned.apk'
    with zipfile.ZipFile(BASE) as z, zipfile.ZipFile(unsigned, 'w', allowZip64=False) as out:
        patched_manifest, edits = manifest(z.read('AndroidManifest.xml'))
        replacements = {'AndroidManifest.xml': patched_manifest, 'classes15.dex': (dex / 'classes.dex').read_bytes()}
        for name in ('source-plan.json', 'target-manifest.json', 'legacy-target-manifest.json'):
            replacements['assets/unified/' + name] = (PROJECT / 'src/main/assets/unified' / name).read_bytes()
        for entry in z.infolist():
            if re.fullmatch(r'META-INF/(MANIFEST\.MF|[^/]+\.(RSA|DSA|EC|SF))', entry.filename, re.I): continue
            if entry.filename in replacements:
                info = copy.copy(entry); info.compress_type = zipfile.ZIP_STORED
                out.writestr(info, replacements[entry.filename])
            else: raw_copy(z, out, entry)
        for name, data in replacements.items():
            if name not in z.namelist():
                info=zipfile.ZipInfo(name,(2026,12,6,0,0,0));info.create_system=0;info.external_attr=0o600<<16;info.compress_type=zipfile.ZIP_STORED
                out.writestr(info,data)
    run(SDK['zipalign'], '-f', '-P', '16', '4', unsigned, aligned, log='align.log')
    output = WS / f'outputs/RUSSIA-RP-{VERSION}.apk'
    run(SDK['java'], '-jar', SDK['apksigner_jar'], 'sign', '--ks', PRIVATE / 'russia-rp-unified.p12',
        '--ks-pass', 'file:' + str(PRIVATE / 'keystore.pass'), '--out', output, aligned, log='sign.log')
    verified = run(SDK['java'], '-jar', SDK['apksigner_jar'], 'verify', '--verbose', '--print-certs', output, log='signature-verification.txt')
    cert = re.search(r'Signer #1 certificate SHA-256 digest: ([0-9a-f]+)', verified).group(1)
    if cert != '464b211cf1e45291464d5cc8454a0e322e615b62744c47bf2a6cf533aa362939': raise ValueError('Unexpected signing certificate')
    if 'Verified using v2 scheme (APK Signature Scheme v2): true' not in verified: raise ValueError('APK v2 verification failed')
    run(SDK['zipalign'], '-c', '-P', '16', '4', output, log='alignment-verification.txt')
    preserved = []
    with zipfile.ZipFile(BASE) as original, zipfile.ZipFile(output) as result:
        if result.testzip() or len(set(result.namelist())) != len(result.namelist()): raise ValueError('ZIP integrity failed')
        ignored = lambda name: name in replacements or bool(re.fullmatch(r'META-INF/(MANIFEST\.MF|[^/]+\.(RSA|DSA|EC|SF))', name, re.I))
        if {name for name in original.namelist() if not ignored(name)} != {name for name in result.namelist() if not ignored(name)}:
            raise ValueError('Unreviewed APK entry change')
        for name in original.namelist():
            if ignored(name): continue
            before = hashlib.sha256(original.read(name)).hexdigest()
            if before != hashlib.sha256(result.read(name)).hexdigest(): raise ValueError('Preserved backend changed: ' + name)
            preserved.append({'path': name, 'sha256': before})
    source_lock = {p.relative_to(PROJECT).as_posix(): sha(p) for p in (PROJECT / 'src').rglob('*') if p.is_file()}
    report = {'version': VERSION, 'versionCode': CODE, 'package': PACKAGE, 'label': 'RUSSIA RP 2',
              'baseSHA256': BASE_SHA, 'apkSHA256': sha(output), 'apkBytes': output.stat().st_size,
              'signerSHA256': cert, 'manifestChanges': edits, 'sourceLock': source_lock,
              'modifiedEntries': list(replacements), 'preservedEntries': preserved,
              'nativeEngineUnchanged': True, 'gameCacheUnchanged': False, 'donorGraphicsLayerEnabled': True, 'runtimeGameplayVerified': False}
    (BUILD / 'build-report.json').write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding='utf8')
    print(json.dumps({k: v for k, v in report.items() if k not in ('preservedEntries', 'manifestChanges', 'sourceLock')}, ensure_ascii=False))

if __name__ == '__main__': main()
