"""Read-only release helper review; mutations confined to synthetic owned fixtures."""
import contextlib
import hashlib
import importlib.util
import io
import json
from pathlib import Path
import struct
import sys
import tempfile
from unittest.mock import patch
import warnings
import zipfile
sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
ENGINE = HERE.parent.parent
WS = ENGINE.parents[1]
sys.path.insert(0, str(WS / 'work/unified-launch-20261206/toolchain/python'))
from cryptography.hazmat.primitives.ciphers.aead import AESGCM


def sha(b): return hashlib.sha256(b).hexdigest()
def load(name, file):
    spec = importlib.util.spec_from_file_location(name, file)
    result = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(result)
    return result


checks = []
def check(name, fn):
    fn()
    checks.append(name)


def rejects(name, fn):
    try:
        fn()
    except Exception:
        checks.append(name)
    else:
        raise AssertionError('Expected rejection: ' + name)


archive = load('review_archive', ENGINE / 'archive_release.py')
verify = load('review_verify', ENGINE / 'verify_encrypted_release.py')
reconstruct = load('review_reconstruct', ENGINE / 'release-tools/reconstruct_release.py')
source_files = [ENGINE / n for n in ('archive_release.py', 'verify_encrypted_release.py')]
source_files += [ENGINE / 'release-tools' / n for n in ('reconstruct_release.py', 'prepare_publication.py', 'publish.template.yml')]

# Real signed APKs are inspected without extraction/signing/execution.
reports = {p: json.loads((ENGINE / f'build/game/merged-{p}-build-report.json').read_text()) for p in ('full', 'compat')}
model = {'profiles': {p: {'modifiedEntries': r['modifiedEntries'], 'addedEntries': r['addedEntries']} for p, r in reports.items()}}
real_scope = {}
for profile, report in reports.items():
    apk = Path(report['candidate'])
    expected = reconstruct.EXPECTED_FULL_SHA256 if profile == 'full' else reconstruct.EXPECTED_COMPAT_SHA256
    assert reconstruct.sha(apk) == report['apkSHA256'] == expected
    real_scope[profile] = reconstruct.validate_apk(WS / 'outputs/RUSSIA-RP-2.3.0.apk', apk, model, profile)
    checks.append(profile + '-real-pinned-apk-strict-member-dex-ui-cache-export-contract')
assert not reconstruct.digest(reconstruct.EXPECTED_SOURCE_SHA256)
checks.append('unfrozen-template-cannot-reconstruct-public-artifacts')

# Fake credentials, fake APKs and fake encryption keys only.
fixture_parent = '\\\\?\\' + str(HERE) if sys.platform == 'win32' else str(HERE)
with tempfile.TemporaryDirectory(prefix='synthetic-', dir=fixture_parent) as temp:
    root = Path(temp)
    fixture_engine = root / 'workspace/work/engine-upgrade-20261208'
    fixture_ws = root / 'workspace'
    home = root / 'home'
    private = home / '.codex/private/russia-rp-unified/engine-upgrade-20261208'
    private.mkdir(parents=True)
    fixture_engine.mkdir(parents=True)
    config = fixture_ws / 'work/unified-launch-20261206/server/private'
    config.mkdir(parents=True)
    config.joinpath('maze-db.cfg').write_text('[client]\npassword="synthetic_fixture_database_password"\n')
    config.joinpath('maze-ftp.json').write_text(json.dumps({'password': 'synthetic_fixture_ftp_password'}))
    fixture_engine.joinpath('safe.cpp').write_text('/* synthetic source, no credentials */\n')
    fixture_engine.joinpath('never.key').write_text('synthetic-signing-key-not-an-allowed-extension')
    fixture_engine.joinpath('backup').mkdir()
    fixture_engine.joinpath('backup/excluded.txt').write_text('synthetic_fixture_ftp_password')
    for profile in ('full', 'compat'):
        game = fixture_engine / 'build/game'
        game.mkdir(parents=True, exist_ok=True)
        apk = game / f'{profile}.apk'
        apk.write_bytes(b'SYNTHETIC APK - NOT A REAL APPLICATION')
        (game / f'merged-{profile}-build-report.json').write_text(json.dumps({
            'candidate': str(apk), 'apkSHA256': sha(apk.read_bytes()), 'versionCode': 94,
            'certificateSHA256': reconstruct.CERT}))
    archive.R, archive.W = fixture_engine, fixture_ws
    with patch.object(Path, 'home', return_value=home), patch.object(sys, 'argv', ['archive_release.py']):
        with contextlib.redirect_stdout(io.StringIO()): archive.main()
        archive_file = next(private.glob('*.zip'))
        with zipfile.ZipFile(archive_file) as z:
            names = z.namelist()
            assert any(n.endswith('/safe.cpp') for n in names)
            assert not any(n.endswith(('.key', '.apk')) or '/backup/' in n for n in names)
            assert all(b'synthetic_fixture_' not in z.read(n) for n in names)
        checks.append('synthetic-archive-excludes-keys-apks-backup-and-canaries')
        fixture_engine.joinpath('leak.json').write_text('{"bad":"synthetic_fixture_database_password"}')
        rejects('synthetic-known-password-canary-rejected-before-archive-write', archive.main)
        fixture_engine.joinpath('leak.json').unlink()

    # Construct authenticated toy inputs for the actual independent verifier.
    verify.R = fixture_engine
    key = bytes(range(32))
    keypath = home / '.codex/private/russia-rp-unified/renderer-source-aes256.key'
    keypath.parent.mkdir(parents=True, exist_ok=True)
    keypath.write_bytes(key)
    backup_dir = fixture_engine / 'backup'
    def make_cipher(label, member_path='safe.cpp', extra=False, duplicate=False, tamper=False):
        raw = b'/* synthetic recovery source */'
        manifest = {'noSigningKeyOrMasterAESKeyIncluded': True, 'secretCanaryPassed': True,
                    'gameBridgeInstalled': False, 'candidateAPKs': {'full': {'sha256': '0' * 64}, 'compat': {'sha256': '1' * 64}},
                    'members': [{'path': member_path, 'bytes': len(raw), 'sha256': sha(raw)}]}
        stream = io.BytesIO()
        with warnings.catch_warnings():
            warnings.simplefilter('ignore', UserWarning)
            with zipfile.ZipFile(stream, 'w') as z:
                z.writestr('work/engine-upgrade-20261208/' + member_path, raw)
                if duplicate: z.writestr('work/engine-upgrade-20261208/' + member_path, raw)
                if extra: z.writestr('not-in-manifest.txt', b'not secret')
                z.writestr('RECOVERY-MANIFEST.json', json.dumps(manifest))
        plain = stream.getvalue()
        nonce = bytes(range(12))
        header = b'RRPBK01\0' + nonce + struct.pack('<Q', len(plain)) + hashlib.sha256(plain).digest()
        cipher = header + AESGCM(key).encrypt(nonce, plain, header)
        if tamper: cipher = cipher[:-1] + bytes([cipher[-1] ^ 1])
        path = backup_dir / (label + '.zip.enc')
        path.write_bytes(cipher)
        Path(str(path) + '.json').write_text(json.dumps({'file': str(path), 'bytes': len(cipher), 'sha256': sha(cipher), 'plaintextSHA256': sha(plain)}))
        return path
    def verify_file(path):
        with patch.object(Path, 'home', return_value=home), patch.object(sys, 'argv', ['verify_encrypted_release.py', str(path)]), contextlib.redirect_stdout(io.StringIO()):
            verify.main()
    check('actual-python-aesgcm-and-every-member-hash-positive-synthetic', lambda: verify_file(make_cipher('good')))
    rejects('actual-verifier-rejects-authentication-tag-tampering', lambda: verify_file(make_cipher('bad-tag', tamper=True)))
    rejects('actual-verifier-rejects-parent-traversal', lambda: verify_file(make_cipher('parent', '../escape')))
    rejects('actual-verifier-rejects-backslash-path', lambda: verify_file(make_cipher('backslash', 'bad\\name')))
    rejects('actual-verifier-rejects-unmanifested-member', lambda: verify_file(make_cipher('extra', extra=True)))
    rejects('actual-verifier-rejects-duplicate-zip-name', lambda: verify_file(make_cipher('duplicate', duplicate=True)))
    rejects('actual-verifier-rejects-drive-qualified-member', lambda: verify_file(make_cipher('drive-qualified', 'C:/unexpected.cpp')))
    rejects('actual-verifier-rejects-absolute-posix-member', lambda: verify_file(make_cipher('absolute', '/unexpected.cpp')))
    rejects('actual-verifier-rejects-noncanonical-dot-member', lambda: verify_file(make_cipher('dot', './unexpected.cpp')))
    rejects('actual-verifier-rejects-noncanonical-empty-component', lambda: verify_file(make_cipher('empty', 'dir//unexpected.cpp')))

workflow = (ENGINE / 'release-tools/publish.template.yml').read_text()
preparation = (ENGINE / 'release-tools/prepare_publication.py').read_text()
assert "0<len(b)<=384000" in preparation and '600000' not in preparation
checks.append('latest-preparation-and-reconstruct-use-matching384000-part-bound')
assert workflow.index('Reconstruct and verify both') < workflow.index('Stage reviewed draft') < workflow.index('Verify every uploaded draft') < workflow.index('Publish the completely verified')
assert 'a.get(\'digest\')' in workflow and '--draft --prerelease --latest=false' in workflow
assert '--clobber' not in workflow and 'Release already exists; refusing' in workflow
checks.append('static-workflow-reconstruct-draft-all-digests-then-publish-no-overwrite')
report = {
    'schema': 'rrp-release-helper-independent-review-v1',
    'status': 'scoped-review-passed-with-nonblocking-recommendations',
    'checks': len(checks), 'checkNames': checks,
    'sourcePins': {str(p.relative_to(ENGINE)).replace('\\', '/'): sha(p.read_bytes()) for p in source_files},
    'realSignedAPKScope': real_scope,
    'productionFilesEdited': False, 'realSecretsReadBySyntheticTests': False,
    'workflowRun': False, 'publicationPerformed': False,
    'recommendations': [
        'Final staged reconstruct.py must be locally executed after source/QA substitution; this review of the inactive template is not that complete recovery execution.',
        'Nonempty QA sourceBinding/artifactBinding fields do not independently prove semantic correspondence; root must preserve exact frozen qualification scopes and pins.'
    ],
    'resolvedDuringOwnerFreeze': ['Preparation resource-part bound matches384000; verified in3831877e source pin.', 'Root independent verifier now rejects absolute/drive-qualified/noncanonical paths; actual synthetic negative probes pass.'],
    'authoritativeReferences': ['https://docs.github.com/en/rest/releases/assets', 'https://cli.github.com/manual/gh_release_create'],
}
out = HERE / 'release-helper-independent-review.json'
out.write_text(json.dumps(report, indent=2) + '\n')
print(json.dumps({'checks': len(checks), 'status': report['status'], 'reportSHA256': sha(out.read_bytes())}))
