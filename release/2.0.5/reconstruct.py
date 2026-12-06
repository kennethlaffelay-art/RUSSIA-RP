"""Recover the reviewed signed graphics APK from a public pinned base and delta."""
import hashlib, json, pathlib, re, subprocess, sys, zipfile
import zstandard
HERE = pathlib.Path(__file__).resolve().parent
def sha(path): return hashlib.sha256(path.read_bytes()).hexdigest()
def main():
    if zstandard.__version__ != '0.25.0': raise ValueError('Pinned zstandard version required')
    m = json.loads((HERE / 'metadata.json').read_text('utf8'))
    if m['version'] != '2.0.5' or m['versionCode'] != 86 or m['package'] != 'com.russiarp.client': raise ValueError('Unexpected release identity')
    work = pathlib.Path(sys.argv[1]).resolve(); work.mkdir(parents=True, exist_ok=True)
    sys.path.insert(0, str(pathlib.Path.cwd() / 'android/russia-rp/unified-2.0.1/cache'))
    from download_pinned import download
    base = download(m['base']['url'], m['base']['bytes'], m['base']['sha256'], 'base-2.0.4.apk', work)
    patch = HERE / 'bootstrap.zst'
    if patch.stat().st_size != m['patch']['bytes'] or sha(patch) != m['patch']['sha256']: raise ValueError('Patch hash mismatch')
    out = work / 'RUSSIA-RP-2.0.5.apk'
    dictionary = zstandard.ZstdCompressionDict(base.read_bytes(), dict_type=zstandard.DICT_TYPE_RAWCONTENT)
    decoder = zstandard.ZstdDecompressor(dict_data=dictionary, max_window_size=2**29)
    n = 0
    with patch.open('rb') as raw, decoder.stream_reader(raw) as stream, out.open('wb') as dst:
        while block := stream.read(1024 * 1024):
            n += len(block)
            if n > m['artifact']['bytes']: raise ValueError('Oversized reconstructed APK')
            dst.write(block)
    if n != m['artifact']['bytes'] or sha(out) != m['artifact']['sha256']: raise ValueError('APK reconstruction failed')
    changed = {'AndroidManifest.xml', 'classes15.dex', 'assets/unified/source-plan.json', 'assets/unified/target-manifest.json', 'assets/unified/legacy-target-manifest.json'}
    ignored = lambda name: name in changed or bool(re.fullmatch(r'META-INF/(MANIFEST\.MF|[^/]+\.(RSA|DSA|EC|SF))', name, re.I))
    with zipfile.ZipFile(base) as old, zipfile.ZipFile(out) as new:
        if new.testzip() or len(set(new.namelist())) != len(new.namelist()): raise ValueError('ZIP integrity failed')
        if {n for n in old.namelist() if not ignored(n)} != {n for n in new.namelist() if not ignored(n)}: raise ValueError('Unreviewed APK entry change')
        for name in old.namelist():
            if not ignored(name) and old.read(name) != new.read(name): raise ValueError('Native/backend content changed: ' + name)
    sdk = download(m['tools']['url'], m['tools']['bytes'], m['tools']['sha1'], 'build-tools.zip', work, algorithm='sha1')
    with zipfile.ZipFile(sdk) as z:
        names = [name for name in z.namelist() if name.endswith('/lib/apksigner.jar')]
        if len(names) != 1: raise ValueError('Ambiguous signature verifier')
        jar = work / 'apksigner.jar'; jar.write_bytes(z.read(names[0]))
    check = subprocess.run(['java', '-jar', str(jar), 'verify', '--verbose', '--print-certs', str(out)], capture_output=True, text=True, check=True).stdout
    if m['artifact']['certificateSHA256'] not in check or 'Verified using v2 scheme (APK Signature Scheme v2): true' not in check: raise ValueError('Signature certificate mismatch')
    (work / 'signature-verification.txt').write_text(check, encoding='utf8')
    print(json.dumps({'apkSHA256': sha(out), 'bytes': n, 'signatureVerified': True}))
if __name__ == '__main__': main()
