"""Record an externally verified source publication and authenticated Maze copy.

This does not publish or validate GitHub remotely. The caller must first verify
the recursive Git tree against every snapshot blob SHA/size and lease the ref.
Only this study's metadata is written; no credentials or runtime files are used.
"""
from pathlib import Path
from datetime import datetime, timezone
import argparse, json, re
R = Path(__file__).resolve().parent

def read(p):
    return json.loads(p.read_text('utf8'))

def write(p, value):
    p.write_text(json.dumps(value, ensure_ascii=False, indent=2) + '\n', encoding='utf8')

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--publication-receipt', required=True)
    ap.add_argument('--stamp', required=True)
    a = ap.parse_args()
    assert re.fullmatch(r'\d{8}T\d{6}Z', a.stamp)
    p = (R / a.publication_receipt).resolve()
    assert p.is_relative_to(R) and p.suffix == '.json'
    published = read(p)
    assert published['allBlobSHAAndSizeVerified'] and published['leasedRefUpdateSucceeded']
    assert all(re.fullmatch('[a-f0-9]{40}', published[k]) for k in ('commit', 'rootTree', 'subtree'))
    payload = read(R / 'source-checkpoint-public.json')
    assert len(payload['files']) == published['files']
    source = read(R / 'SAVEPOINTS.json')
    input_receipt = read(R / 'backup' / ('input-' + a.stamp + '.json'))
    ciphers = list((R / 'backup').glob('project-study-*-' + a.stamp + '.zip.enc.json'))
    assert len(ciphers) == 1
    cipher = read(ciphers[0])
    assert cipher['independentDecryptionVerified'] and cipher['allMemberHashesVerified']
    assert cipher['plaintextSHA256'] == input_receipt['sha256']
    remote = read(R / 'backup' / (cipher['sha256'][:12] + '-maze-upload.json'))
    assert remote['uploaded'] and remote['remoteSHA256Verified']
    assert remote['sha256'] == cipher['sha256'] and remote['bytes'] == cipher['bytes']
    assert not remote['keyUploaded'] and not remote['plaintextUploaded']
    stamp = datetime.strptime(a.stamp, '%Y%m%dT%H%M%SZ').replace(tzinfo=timezone.utc).isoformat().replace('+00:00', 'Z')
    row = {'snapshotUTC': stamp, 'remotePath': remote['relativePath'],
           'bytes': cipher['bytes'], 'sha256': cipher['sha256'],
           'archiveMembers': cipher['memberCount'],
           'JSONFilesParsed': input_receipt['JSONFilesParsed'],
           'AESGCMAndAllMemberHashesVerified': True,
           'remoteReadbackSHA256Verified': True, 'keyUploaded': False}
    if not any(r['sha256'] == row['sha256'] for r in source['snapshots']):
        source['snapshots'].append(row)
    source.update(latestSourceCommit=published['commit'], latestSourceSubtree=published['subtree'],
                  latestSourceFilesVerified=published['files'], latestSourceRootTree=published['rootTree'])
    write(R / 'SAVEPOINTS.json', source)
    known = {'schema': 'rrp-project-study-git-known-blobs-v1',
             'verifiedCommit': published['commit'], 'verifiedSubtree': published['subtree'],
             'files': published['files'], 'gitBlobSHA1': sorted(set(f['gitBlobSHA1'] for f in payload['files']))}
    write(R / 'known-git-blobs.json', known)
    status = read(R / 'status.json')
    status.update(latestSourceCommit=published['commit'], latestSourceFilesVerified=published['files'],
                  lastBackupUTC=stamp, lastBackupRemoteReadbackVerified=True)
    write(R / 'status.json', status)
    print(json.dumps({'recordedCommit': published['commit'], 'sourceFiles': published['files'],
                      'backupUTC': stamp, 'archiveMembers': cipher['memberCount']}))

if __name__ == '__main__':
    main()
