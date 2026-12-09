"""Independent actual ZIP/CRC/hash and frozen source-only restorer review.

No SDK/Game/ELF/LAB/backup payload is executed. Only the exact previously tested
copy-only restore_sources.py is run, in a fresh retained private UUID namespace.
"""
from pathlib import Path, PurePosixPath
from datetime import datetime, timezone
import hashlib, json, os, re, stat, subprocess, sys, uuid, zipfile

HERE = Path(__file__).resolve().parent
STAGE = HERE.parents[2]
PREFIX = 'work/engine-skin-20261210/'
ZIP = Path(r'C:/Users/vladi/.codex/private/russia-rp-unified/engine-skin-20261210/engine-246-candidate-20261209T230805Z.zip')
ZIP_SHA = '4364370a8c2703a77467fa7c12ea091aae79e28a066415a6e146c8a5f9cbfd45'
RESTORER_SHA = '1ac55b9f8ab70d3c032c14709783358e9f7d3648fb56805a68824a2bcf2a62b2'
QA_SHA = '6fec5c85b7b9005e66a3151fa15a0e57aa0a4bd1c1bcfc807ccb4ba5c5d2acbd'
BUILD_SHA = '50a0d12957dbd88b3694fcca0e932797756d9c2a106756e11b4f0d1d33450629'
HANDOFF_SHA = '27d1543ea79da19ee626ae39cb7732792acf8d3851328c795b5249ce8691f740'
MAX_FILE = 16 * 1024**2
MAX_TOTAL = 128 * 1024**2
MAX_MEMBERS = 4096
MAX_TARGETS = 4352

def sha(b):
    return hashlib.sha256(b).hexdigest()

def fs(p):
    t = str(p.absolute())
    return p if os.name != 'nt' or t.startswith('\\\\?\\') else Path('\\\\?\\UNC\\' + t[2:] if t.startswith('\\\\') else '\\\\?\\' + t)

def safe(value):
    assert isinstance(value, str) and 0 < len(value) <= 1024
    p = PurePosixPath(value)
    assert not p.is_absolute() and p.as_posix() == value
    assert not any(c in value for c in ('\\', ':', '\0'))
    assert all(x not in ('', '.', '..') for x in p.parts)
    assert not any(x.lower() in ('.codex', 'private', '.ssh', '.aws', '.git') for x in p.parts)
    assert p.suffix.lower() not in ('.key', '.jks', '.keystore', '.p12', '.pfx') and p.name != '.env'
    for part in p.parts:
        assert not any(c in part for c in '<>"|?*') and not any(ord(c) < 32 for c in part)
        assert not part.endswith(('.', ' '))
        stem = part.split('.')[0].upper()
        assert stem not in ('CON', 'PRN', 'AUX', 'NUL')
        assert not (len(stem) == 4 and stem[:3] in ('COM', 'LPT') and stem[3] in '123456789')
    return value

def namespace(paths):
    folded = {}
    for value in paths:
        safe(value)
        assert value.casefold() not in folded, 'Duplicate/case alias'
        folded[value.casefold()] = value
    for value in paths:
        parts = PurePosixPath(value).parts
        for i in range(1, len(parts)):
            assert '/'.join(parts[:i]).casefold() not in folded, 'File/parent collision'

def main():
    archive = ZIP.read_bytes()
    assert len(archive) == 16862821 and sha(archive) == ZIP_SHA
    source = Path(__file__).read_bytes()
    checked = []
    with zipfile.ZipFile(ZIP) as z:
        infos = z.infolist()
        assert len(infos) == 1028 and len(infos) <= MAX_MEMBERS
        namespace([i.filename for i in infos])
        assert sum(i.file_size for i in infos) <= MAX_TOTAL
        assert all(not i.is_dir() and 0 <= i.file_size <= MAX_FILE for i in infos)
        assert all(stat.S_IFMT(i.external_attr >> 16) in (0, stat.S_IFREG) for i in infos)
        assert z.testzip() is None
        raw = {i.filename: z.read(i) for i in infos}
    manifest_raw = raw['RECOVERY-MANIFEST.json']
    manifest = json.loads(manifest_raw)
    assert manifest['noSigningKeyOrMasterAESKeyIncluded'] is True and manifest['secretCanaryPassed'] is True
    rows = manifest['members']
    assert len(rows) == 1027 and set(raw) == {'RECOVERY-MANIFEST.json'} | {PREFIX + safe(r['path']) for r in rows}
    assert len({r['path'] for r in rows}) == len(rows)
    for row in rows:
        b = raw[PREFIX + row['path']]
        assert type(row['bytes']) is int and len(b) == row['bytes'] and sha(b) == row['sha256']
        checked.append({'path': row['path'], 'bytes': len(b), 'sha256': sha(b)})
    stage_raw = {r['path']: raw[PREFIX + r['path']] for r in rows}
    assert sha(stage_raw['restore_sources.py']) == RESTORER_SHA
    assert sha(stage_raw['qa.json']) == QA_SHA
    assert sha(stage_raw['build/scene-build-report.json']) == BUILD_SHA
    assert sha(stage_raw['validation/recovery/archive-handoff.json']) == HANDOFF_SHA
    dep = json.loads(stage_raw['recovery-dependencies/manifest.json'])
    required = json.loads(stage_raw['recovery-dependencies/required-stage-files.json'])
    handoff = json.loads(stage_raw['validation/recovery/archive-handoff.json'])
    assert dep['currentQA_SHA256'] == QA_SHA and dep['nativeBuildSHA256'] == BUILD_SHA
    assert len(required['files']) == required['fileCount'] == 874
    assert len(dep['files']) == dep['dependencyCount'] == 2030
    assert len(dep['objects']) == dep['uniqueObjectCount'] == 708
    for row in required['files']:
        assert row['path'].startswith(PREFIX)
        b = stage_raw[row['path'][len(PREFIX):]]
        assert len(b) == row['bytes'] and sha(b) == row['sha256']
    for row in handoff['sourceBinding']:
        b = stage_raw[row['path']]
        assert len(b) == row['bytes'] and sha(b) == row['sha256']
    assert len(handoff['sourceBinding']) == 12
    expected = {PREFIX + name: b for name, b in stage_raw.items()}
    for row in dep['files']:
        target = safe(row['originWorkspacePath'])
        assert target.startswith('work/') and target not in expected
        b = stage_raw[safe(row['bundledPath'])]
        assert len(b) == row['bytes'] and sha(b) == row['sha256']
        expected[target] = b
    namespace(expected)
    assert len(expected) <= MAX_TARGETS and sum(map(len, expected.values())) <= MAX_TOTAL
    private = ZIP.parent / ('postarchive-verify-' + uuid.uuid4().hex)
    assert not fs(private).exists()
    fs(private).mkdir()
    extracted = private / 'extracted'
    for name, b in raw.items():
        p = extracted / name
        fs(p.parent).mkdir(parents=True, exist_ok=True)
        with fs(p).open('xb') as f:
            f.write(b)
    destination = private / 'restored'
    cli = [sys.executable, str(extracted / PREFIX / 'restore_sources.py'), '--destination', str(destination)]
    result = subprocess.run(cli, cwd=private, capture_output=True, text=True, timeout=180, check=False)
    (HERE / 'restore-stdout.txt').write_text(result.stdout)
    (HERE / 'restore-stderr.txt').write_text(result.stderr)
    assert result.returncode == 0, 'Frozen restorer failed; preserve namespace and archive'
    cli_receipt = json.loads(result.stdout)
    assert cli_receipt['files'] == len(expected) and cli_receipt['bytes'] == sum(map(len, expected.values()))
    actual = {}
    for p in fs(destination).rglob('*'):
        assert not p.is_symlink() and not getattr(p, 'is_junction', lambda: False)()
        if p.is_file():
            rel = p.relative_to(fs(destination)).as_posix()
            actual[rel] = p.read_bytes()
    assert set(actual) == set(expected)
    for name, b in expected.items():
        assert len(actual[name]) == len(b) and sha(actual[name]) == sha(b)
    qa = json.loads(actual[PREFIX + 'qa.json'])
    build = json.loads(actual[PREFIX + 'build/scene-build-report.json'])
    assert len(build['sourceSHA256']) == 56
    for name, digest in build['sourceSHA256'].items():
        assert sha(actual[PREFIX + name]) == digest
    for row in build['artifacts'].values():
        b = actual[PREFIX + row['file']]
        assert sha(b) == row['sha256'] and len(b) == row['bytes']
    canonical = []
    for row in qa['validations']:
        path = PREFIX + 'validation/qualification/' + row['name']
        assert sha(actual[path]) == row['reportSHA256'] and row['passed'] is True
        canonical.append({'path': path, 'sha256': row['reportSHA256']})
    assert len(canonical) == 5
    externals = {r['path']: r for r in json.loads(stage_raw['recovery-dependencies/external-prerequisites.json'])['files']}
    binding_records = []
    external_records = []
    def binding(path, digest, count=None):
        safe(path)
        assert re.fullmatch('[a-f0-9]{64}', digest)
        if path.startswith('outputs/'):
            row = externals[path]
            assert row['sha256'] == digest and (count is None or row['bytes'] == count)
            external_records.append({'path': path, 'sha256': digest, 'bodyRead': False})
        else:
            b = actual[path]
            assert sha(b) == digest and (count is None or len(b) == count)
            binding_records.append({'path': path, 'sha256': digest})
    def artifacts(value):
        if isinstance(value, dict):
            if isinstance(value.get('path'), str) and isinstance(value.get('sha256'), str):
                binding(value['path'], value['sha256'], value.get('bytes'))
            else:
                for v in value.values():
                    artifacts(v)
        elif isinstance(value, list):
            for v in value:
                artifacts(v)
    for context in [qa, *qa['validations']]:
        for path, digest in context['sourceBinding'].items():
            binding(path, digest)
        artifacts(context['artifactBinding'])
    assert sha(ZIP.read_bytes()) == ZIP_SHA and sha((STAGE / 'qa.json').read_bytes()) == QA_SHA
    report = {
        'schema': 'rrp246-independent-actual-zip-source-only-restore-v1',
        'status': 'passed-actual-full-source-only-restore',
        'createdUTC': datetime.now(timezone.utc).isoformat(),
        'archive': {'path': str(ZIP), 'bytes': len(archive), 'sha256': ZIP_SHA, 'members': len(raw), 'uncompressedBytes': sum(map(len, raw.values())), 'allCRCsPassed': True, 'allManifestMemberSHA256Passed': len(checked)},
        'extractedRoot': str(extracted), 'restoredRoot': str(destination),
        'actualRestoredFiles': len(actual), 'actualRestoredBytes': sum(map(len, actual.values())),
        'allRestoredFileHashesPassed': len(actual), 'requiredStageRowsPassed': 874,
        'dependencyAliasesPassed': 2030, 'deduplicatedObjectsPassed': 708,
        'nativeSourcePinsPassed': 56, 'nativeArtifactsPassed': len(build['artifacts']),
        'canonicalSeals': canonical, 'currentQASHA256': QA_SHA,
        'qaCurrentBindingRecordsPassed': len(binding_records),
        'qaCurrentUniquePathsPassed': len({r['path'] for r in binding_records}),
        'externalAPKBindingRecordsCheckedWithoutBodyRead': external_records,
        'handoffSourceBindingsPassed': 12, 'handoffReceiptSHA256': HANDOFF_SHA,
        'frozenRestorerSHA256': RESTORER_SHA, 'frozenRestorerCLIExecuted': True,
        'restorerCLIResult': cli_receipt,
        'limitsUnchanged': {'maxFileBytes': MAX_FILE, 'maxTotalBytes': MAX_TOTAL, 'maxMembers': MAX_MEMBERS, 'maxTargets': MAX_TARGETS, 'maxDependencyAliases': 2048},
        'remainingRestoreBytes': MAX_TOTAL - sum(map(len, actual.values())),
        'reviewSourceSHA256': sha(source), 'productionAPKBodiesRead': False,
        'privateKeysRead': False, 'SDKGameNativeOrLabCodeExecuted': False,
        'restoredOtherBuildTestOrBackupCodeExecuted': False,
        'existingFilesOverwritten': 0, 'filesDeleted': 0,
        'archiveOrFrozenStageModified': False,
        'limits': ['The ZIP is checked against the exact root-supplied SHA; AES/signature ownership and remote availability are separate checks.', 'Only the reviewed copy-only restorer is executed. Restored source presence does not establish SDK installation, automatic historical phase replay, live Game rendering or physical ARM performance.', 'The new private namespace is trusted and not concurrently replaced; no atomic adversarial directory-swap guarantee is claimed.']
    }
    out = HERE / 'full-restore-review.json'
    assert not out.exists()
    out.write_text(json.dumps(report, indent=2) + '\n')
    print(json.dumps({'reportSHA256': sha(out.read_bytes()), 'files': len(actual), 'bytes': report['actualRestoredBytes'], 'qaBindingRecords': len(binding_records), 'qaUniquePaths': report['qaCurrentUniquePathsPassed'], 'privateRoot': str(private)}))

if __name__ == '__main__':
    main()
