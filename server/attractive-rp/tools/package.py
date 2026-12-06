#!/usr/bin/env python3
"""Package the reviewed build, excluding donor logs, private dumps and backups."""
from pathlib import Path
from datetime import datetime, timezone
from zipfile import ZipFile, ZIP_DEFLATED
import hashlib
import json

ROOT = Path(__file__).resolve().parents[1]
OUTPUT = Path('/workspace/outputs/RUSSIA-RP-Attractive-Donate-v1.zip')
PREFIX = 'RUSSIA-RP-Attractive-Donate'


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


build = json.loads((ROOT/'reports/build.json').read_text())
activity = json.loads((ROOT/'reports/test_activity.json').read_text())
shop = json.loads((ROOT/'reports/test_shop/report.json').read_text())
core = json.loads((ROOT/'reports/test_premium.json').read_text())
assert build['success'] and build['error_count'] == 0
assert sha(ROOT/'gamemodes/supreme.pwn') == build['source_sha256_after']
assert sha(ROOT/'build/gamemodes/supreme.amx') == build['amx']['sha256']
assert activity['summary']['failures'] == 0 and shop['summary']['failed'] == 0
assert core['success'] and core['pawn_tests']['failed'] == 0
assert sha(ROOT/'gamemodes/rrp/premium_activity.inc') == activity['module_sha256']
assert sha(ROOT/'gamemodes/rrp/premium_shop.inc') == shop['actual_include_sha256']
for path, digest in core['input_sha256'].items():
    assert sha(Path(path)) == digest, path

# Explicitly verify that the installed RUSSIA RP transfer remains byte-for-byte intact.
original_checks = {}
for name in ['CLOUD-PACKAGE-MANIFEST.json', 'CLOUD-QA-SUPPLEMENT-MANIFEST.json']:
    manifest = json.loads((Path('/workspace')/name).read_text(encoding='utf-8-sig'))
    for relative, item in manifest.items():
        path = Path('/workspace')/relative
        assert path.stat().st_size == item['bytes'] and sha(path) == item['sha256'], relative
    original_checks[name] = len(manifest)

summary = {
    'generated_utc': datetime.now(timezone.utc).isoformat(),
    'project': str(ROOT), 'base': 'Attractive RP supreme',
    'compile': {'errors': build['error_count'], 'warnings': build['warning_count'],
                'amx_bytes': build['amx']['bytes'], 'amx_sha256': build['amx']['sha256']},
    'tests': {'scenarios': activity['summary']['scenarios'] + shop['summary']['scenarios'] + core['pawn_tests']['cases'],
              'assertions': activity['summary']['assertions'] + shop['summary']['assertions'] + core['pawn_tests']['assertions'],
              'failures': 0, 'real_sql_queries': core['pawn_tests']['core_queries'],
              'injected_database_faults': core['pawn_tests']['faults']},
    'fresh_database': {'tables': core['fresh_world']['tables'], 'repeated_seed_verified': True,
                       'donor_accounts_or_payments_imported': False},
    'original_manifests_unchanged': original_checks,
    'live_game_server_changed': False, 'android_crash_free_confirmed': False,
    'source_encoding': 'CP1251', 'new_wallet': 'R-Coins, separate from legacy balances',
    'credits': 'manual RCON operator with globally unique receipt',
}
final_report = ROOT/'reports/FINAL-VERIFICATION.json'
if final_report.exists():
    raise SystemExit('Back up the existing final report before repackaging')
final_report.write_text(json.dumps(summary, ensure_ascii=False, indent=2)+'\n')

plugins = {'crashdetect.so','sscanf.so','streamer.so','mysql_static.so','pawncmd.so','pawnraknet.so','pawnregex.so',
           'pawncmd.cfg','pawnraknet.cfg','pawnregex.cfg'}
files = {}
for path in ROOT.rglob('*'):
    if not path.is_file() or path.is_symlink():
        continue
    relative = path.relative_to(ROOT)
    parts = relative.parts
    include = relative.as_posix() in ['README.md','server.cfg.example','.gitattributes']
    if parts[0] in ['gamemodes','library','pawno']:
        include = path.suffix.lower() in ['.pwn','.inc'] and path.name not in ['edit.pwn','anticheat2.inc']
    elif parts[0] == 'sql':
        include = path.suffix == '.sql'
    elif parts[0] == 'plugins':
        include = relative.name in plugins
    elif parts[0] == 'scriptfiles':
        include = path.suffix.lower() not in ['.log','.rar','.zip','.exe','.dll']
    elif parts[0] == 'tools':
        include = path.suffix in ['.py','.c','.pwn'] and path.name != 'integrate_base.py'
    elif parts[0] == 'reports':
        include = path.suffix in ['.json','.log'] and not any('backup' in part.lower() for part in parts)
    if include:
        files[relative.as_posix()] = path
files['gamemodes/supreme.amx'] = ROOT/'build/gamemodes/supreme.amx'
manifest = [{'path': relative, 'bytes': path.stat().st_size, 'sha256': sha(path)}
            for relative, path in sorted(files.items())]
assert not OUTPUT.exists(), 'Back up the previous package before replacing it'
OUTPUT.parent.mkdir(parents=True, exist_ok=True)
with ZipFile(OUTPUT, 'x', compression=ZIP_DEFLATED, compresslevel=9) as archive:
    for relative, path in sorted(files.items()):
        archive.write(path, PREFIX+'/'+relative)
    archive.writestr(PREFIX+'/MANIFEST.json', json.dumps(manifest, indent=2)+'\n')
with ZipFile(OUTPUT) as archive:
    assert archive.testzip() is None
    for item in manifest:
        data = archive.read(PREFIX+'/'+item['path'])
        assert len(data) == item['bytes'] and hashlib.sha256(data).hexdigest() == item['sha256']
    assert json.loads(archive.read(PREFIX+'/reports/FINAL-VERIFICATION.json')) == summary
    assert archive.read(PREFIX+'/gamemodes/supreme.pwn') == (ROOT/'gamemodes/supreme.pwn').read_bytes()
package = {'path': str(OUTPUT), 'bytes': OUTPUT.stat().st_size, 'sha256': sha(OUTPUT),
           'manifest_files_verified': len(manifest), 'zip_crc': 'PASS', 'summary': summary}
(ROOT/'reports/PACKAGE.json').write_text(json.dumps(package, ensure_ascii=False, indent=2)+'\n')
OUTPUT.with_suffix('.zip.sha256').write_text(package['sha256']+'  '+OUTPUT.name+'\n')
print(json.dumps(package, ensure_ascii=False, indent=2))
