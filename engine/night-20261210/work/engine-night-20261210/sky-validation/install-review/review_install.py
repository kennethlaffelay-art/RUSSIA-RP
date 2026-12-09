"""Read-only peer of supplementary PackageManager installation evidence; no ADB."""
from pathlib import Path
from datetime import datetime, timezone
import hashlib, json, re, zipfile
R = Path(__file__).resolve().parent
N = R.parents[1]
W = N.parents[1]
I = N / 'install-validation'
O = I / 'result-20261209T232215Z'
G = W / 'work/engine-skin-20261210'


def sha(b):
    return hashlib.sha256(b).hexdigest()


def main():
    pins = {}

    def pin(p, expected=None):
        h = hashlib.sha256()
        with p.open('rb') as f:
            for block in iter(lambda: f.read(1024 ** 2), b''):
                h.update(block)
        actual = h.hexdigest()
        assert expected is None or actual == expected, str(p)
        pins[p.relative_to(W).as_posix()] = actual
        return actual

    def read(p, expected=None):
        pin(p, expected)
        return p.read_text('utf8')

    def load(p, expected=None):
        return json.loads(read(p, expected))

    def binding(p):
        return {'path': p.relative_to(W).as_posix(), 'sha256': pin(p), 'bytes': p.stat().st_size}

    current = load(O / 'execution-receipt.json')
    assert current['status'] == 'passed' and len(current['steps']) == 4
    assert current['serial'] == 'emulator-5610' and current['adbPort'] == 5062
    assert current['AVD'] == 'RussiaEngineEvening20261208'
    assert all(current[k] is True for k in ('UIDPreserved', 'firstInstallTimePreserved', 'configurationUnchanged', 'ownedQALauncherStoppedBeforeEveryInstall'))
    assert all(current[k] is False for k in ('physicalPhone', 'GameFrameVerified', 'activityStarted', 'user5580Accessed', 'appPrivateDataPreservationTested'))
    d2, d3 = load(I / 'fixture-v2-derivation.json'), load(I / 'fixture-v3-derivation.json')
    old = read(I / 'check_updates.py', d2['originalSHA256'])
    v2 = read(I / 'check_updates_v2.py', d2['newSHA256'])
    v3 = read(I / 'check_updates_v3.py', d3['newSHA256'])
    assert d3['originalSHA256'] == d2['newSHA256']
    expected_v2 = old.replace('librrpscene.so', 'librrpshadows.so').replace("else None\n   if expected_native:", "else '9e0d510aef2e723eb7822deb1f9a761334742211b7aae737a1c0f38e876418d8'\n   if expected_native:")
    assert expected_v2 == v2
    anchor = "   check_device();apk=W/'outputs'/name;assert qa.sha(apk)==digest"
    replacement = """   check_device()
   # The blank QA Nexus launcher retains deleted icon-resource APK descriptors.
   # Stop only this owned QA system launcher to release those old test APKs.
   qa.adb('shell','am','force-stop','com.google.android.apps.nexuslauncher',log=out/(label+'.owned-launcher-stop.txt'))
   qa.adb('shell','df','-k','/data',log=out/(label+'.storage-before.txt'))
   apk=W/'outputs'/name;assert qa.sha(apk)==digest"""
    assert v2.count(anchor) == 1
    assert v2.replace(anchor, replacement).replace("'steps':[]}", "'ownedQALauncherStoppedBeforeEveryInstall':True,'steps':[]}") == v3
    assert not d2['APKModified'] and not d3['APKModified'] and not d3['AVDPartitionResized']
    assert "qa.adb('shell','am','force-stop','com.google.android.apps.nexuslauncher'" in v3
    assert "qa.adb('install','--streaming','--no-incremental','-r',apk" in v3
    assert "assert qa.adb('shell','pm','path',PKG,check=False).stdout.strip()==b''" in v3
    assert "assert not qa.adb('shell','pidof',PKG,check=False).stdout.strip()" in v3
    assert not any(token in v3 for token in ("'start'", "'start-activity'", "'monkey'", "'clear'", "'rm'", "'uninstall'"))
    preflight = load(I / 'preflight.json')
    assert preflight['ownedAVD'] == current['AVD'] and preflight['api'] == '30'
    assert set(preflight['packages'].splitlines()) == {'package:com.russiarp.graphics246qa.q01a2324a.' + s for s in ('arm32', 'arm64', 'x64')}
    assert not preflight['productionAPKInstalled'] and not preflight['activityStarted']
    pin(N / 'android-lab/lab_common.py', '26194e13c5a329685267261d89caab3bfdf7674dca301fbe45a91906f51e9a5f')
    owner = load(N / 'android-lab/process.json')
    assert owner['serial'] == 'emulator-5610' and owner['adbPort'] == 5062 and owner['RAMMiB'] == 1536
    assert owner['configurationSHA256'] == '0c57c8a427fa050e244929721dc3160ec9eb437b8ecd319b0e93bef0f0862de4'
    earlier = []
    for dirname, uid, label, expected_hash in (
            ('result-20261209T231727Z', 10170, 'full246', '0c3285bace6df8aaea4c70332acbb220e7942658b0aa5cabb59bbc39c31919c7'),
            ('result-20261209T231853Z', 10171, 'base245', 'f08bf434f1c454166a2da72baa3d41f581ca3bb86c5555541f943ed2d88a2b31')):
        receipt = load(I / dirname / 'execution-receipt.json')
        assert receipt['status'] == 'failed' and receipt['steps'][0]['uid'] == uid
        earlier.append(receipt)
        reset_name = 'reset-owned-test-package' + ('-v2' if uid == 10171 else '')
        reset = load(I / (reset_name + '.json'))
        assert reset['previousUnusedTestUID'] == uid and reset['installedSHA256VerifiedBeforeReset'] == expected_hash
        assert reset['onlyOwned5610Changed'] and reset['stoppedAndNoApplicationProcess'] and reset['remainingThreeLABPackagesUnchanged']
        assert not reset['user5580Accessed'] and 'Success' in read(I / (reset_name + '.txt'))
        reset_source = read(I / ('reset_owned_fixture_v2.py' if uid == 10171 else 'reset_owned_fixture.py'))
        assert "m.check_device()" in reset_source and f"userId={uid}" in reset_source
        assert "stopped=true" in reset_source and "pidof" in reset_source and "sha256sum" in reset_source
        assert "m.qa.adb('uninstall',m.PKG" in reset_source and "set(after)==set(before)-{'package:'+m.PKG}" in reset_source
        assert read(I / dirname / (label + '.installed-sha256.txt')).split()[0] == expected_hash
    assert earlier[0]['steps'][1]['installExitCode'] == 0 and '(None,' in earlier[0]['error']
    assert 'librrpscene.so' in read(I / 'result-20261209T231727Z/full246.native-sha256.txt')
    assert earlier[1]['steps'][1]['installExitCode'] == 1 and 'INSTALL_FAILED_INSUFFICIENT_STORAGE' in earlier[1]['error']
    lsof = read(I / 'root-open-files.txt')
    held = []
    for line in lsof.splitlines():
        if line.startswith('s.nexuslauncher') and 'base.apk (deleted)' in line:
            match = re.search(r'\b923\s+u0_a153\s+\d+r\s+REG\s+\d+,\d+\s+(\d+)\s+(\d+)\s+(.+base\.apk) \(deleted\)', line)
            assert match
            held.append({'bytes': int(match[1]), 'inode': int(match[2]), 'path': match[3]})
    assert len(held) == 2 and len({r['inode'] for r in held}) == 2
    assert sorted(r['bytes'] for r in held) == [375270889, 375287357]
    assert sum(r['bytes'] for r in held) == 750558246
    full_sha = '0c3285bace6df8aaea4c70332acbb220e7942658b0aa5cabb59bbc39c31919c7'
    native_new = '54b73f62d56b4a25122c5ad9ce689b6586b998141933d80645d83a50684f395d'
    native_old = '9e0d510aef2e723eb7822deb1f9a761334742211b7aae737a1c0f38e876418d8'
    cases = [('base245', 'RUSSIA-RP-2.4.5.apk', 99, '2.4.5', 'f08bf434f1c454166a2da72baa3d41f581ca3bb86c5555541f943ed2d88a2b31', native_old),
             ('full246', 'RUSSIA-RP-2.4.6.apk', 100, '2.4.6', full_sha, native_new),
             ('compat246', 'RUSSIA-RP-2.4.6-compat.apk', 100, '2.4.6-compat', '526b7302ca1c04dd372e76e66f3435990ebb94ef62786055df3d644b64193948', native_old),
             ('full246-again', 'RUSSIA-RP-2.4.6.apk', 100, '2.4.6', full_sha, native_new)]
    observations = []
    for expected, step in zip(cases, current['steps']):
        label, name, code, version_name, apk_sha, native_sha = expected
        assert (step['profile'], step['versionCode'], step['apkSHA256']) == (label, code, apk_sha)
        assert step['installExitCode'] == 0 and 'Success' in step['installOutput']
        assert step['uid'] == 10172 and step['firstInstallTime'] == '2026-12-10 02:22:20'
        assert step['primaryCpuABI'] == 'arm64-v8a' and step['stoppedWithoutActivity']
        assert step['extractedSceneLibrarySHA256'] == native_sha and step['installedAPKSHA256'] == apk_sha
        assert 'Success' in read(O / (label + '.install.txt'))
        dump = read(O / (label + '.package.txt'))
        assert int(re.search(r'\buserId=(\d+)', dump)[1]) == 10172
        assert int(re.search(r'\bversionCode=(\d+)', dump)[1]) == code
        assert re.search(r'\bversionName=([^\r\n]+)', dump)[1].strip() == version_name
        assert re.search(r'firstInstallTime=([^\r\n]+)', dump)[1].strip() == step['firstInstallTime']
        assert re.search(r'User 0:.*stopped=true.*notLaunched=true', dump)
        assert re.search(r'primaryCpuAbi=([^\r\n]+)', dump)[1].strip() == 'arm64-v8a'
        remote_sha, remote_apk = read(O / (label + '.installed-sha256.txt')).split()
        native_actual, native_path = read(O / (label + '.native-sha256.txt')).split()
        assert remote_sha == apk_sha and native_actual == native_sha
        assert native_path == remote_apk.rsplit('/', 1)[0] + '/lib/arm64/librrpshadows.so'
        assert re.fullmatch('/data/app/[A-Za-z0-9_./=+~-]+/base.apk', remote_apk)
        assert read(O / (label + '.owned-launcher-stop.txt')).strip() == ''
        read(O / (label + '.storage-before.txt'))
        apk = W / 'outputs' / name
        pin(apk, apk_sha)
        with zipfile.ZipFile(apk) as z:
            assert sha(z.read('lib/arm64-v8a/librrpshadows.so')) == native_sha
        observations.append({'profile': label, 'versionCode': code, 'versionName': version_name,
                             'installedAPKSHA256': remote_sha, 'extractedARM64SHA256': native_actual,
                             'UID': 10172, 'firstInstallTime': step['firstInstallTime'],
                             'stoppedAndNotLaunchedInPackageDump': True})
    qa = G / 'qa.json'
    pin(qa, '6fec5c85b7b9005e66a3151fa15a0e57aa0a4bd1c1bcfc807ccb4ba5c5d2acbd')
    assert json.loads(qa.read_bytes())['appInstallationVerified'] is False
    public = G / 'validation/reviews/qa-aggregate-peer/public246/public246-independent-review.json'
    pub = load(public, '9f621fc9c9fc905ca7dbd4a5dce8e111d358788a391c5b704c179f0fa7005edf')
    assert pub['status'] == 'passed' and pub['passedAssets'] == 17
    pin(Path(__file__))
    result = {'schema': 'rrp246-owned-QA-installation-independent-peer-review-v1',
              'status': 'passed-scoped-owned-Android-PackageManager-update-chain',
              'createdUTC': datetime.now(timezone.utc).isoformat(), 'blockersForStatedScope': [],
              'sourceBinding': pins,
              'artifactBinding': {'actualInstallationReceipt': binding(O / 'execution-receipt.json'),
                                   'failedV1Receipt': binding(I / 'result-20261209T231727Z/execution-receipt.json'),
                                   'failedV2StorageReceipt': binding(I / 'result-20261209T231853Z/execution-receipt.json'),
                                   'frozenCreationTimeQA': binding(qa), 'public17AssetVerification': binding(public)},
              'observations': observations, 'actualInstallations': 4,
              'ownedQAOnly': {'serial': 'emulator-5610', 'privateADBPort': 5062, 'AVD': current['AVD'],
                              'AndroidAPI': 30, 'hostABIs': preflight['abis'], 'nativeExtractionABI': 'arm64-v8a'},
              'UIDAndFirstInstallTimePreserved': True, 'sameCode100FullCompatFullSwitchAccepted': True,
              'failureHistoryPreserved': ['V1installed successfully then checked wronglibrrpscene.so; exact rerun after fixture correction.',
                                          'V2storage failure preserved; NexusLauncher held two deletedAPKfile descriptors totaling750558246bytes.'],
              'heldDeletedAPKWitness': held,
              'fixtureOnlyRepair': 'V2fixes actual library name/baseline expected nativeSHA. V3stops only task-owned QA NexusLauncher before each install; no AVDpartition resize or app-data deletion is introduced.',
              'ownedUnusedNamespaceResetUIDs': [10170, 10171], 'finalUID': 10172,
              'creationTimeCanonicalQAModified': False, 'supplementaryInstallationEvidence': True,
              'APKPayloadsModifiedByFixture': False, 'appPrivateDataPreservationTested': False,
              'GameFrameVerified': False, 'nativeLibraryLoadVerifiedByThisTest': False,
              'physicalPhone': False, 'user5580Accessed': False, 'ADBUsedByPeer': False,
              'limits': ['This is later supplementary PackageManager installation/update acceptance on blank task-owned API30emulator5610. It does not retroactively change the frozen246creation-time QA or published17asset scope.',
                         'The exact signed245baseline, full246and compat246bytes were installed; four device APK/native extraction hashes and package dumps are preserved. PrimaryARM64selection/extraction does not prove dlopen, Game rendering or physicalARMexecution.',
                         'All four package dumps show stopped=true and notLaunched=true; fixture explicitly starts no Activity/Game and asserts empty pidof after each install. This is not a continuous process-lifecycle trace.',
                         'The namespace was unused in preflight. Failed test installations were reset only after checking exact prior UID, firstInstallTime, stoppedstate, emptyPID, installedAPKhash and the remaining threeLABpackages.',
                         'UID/firstInstallTime continuity of an unused test package does not prove preservation or migration of real accounts, settings, cache or player data. No app private data preservation test was performed.',
                         'Two retained deletedAPKdescriptors explain the measured ownedQAstorage pressure; stopping only that QAlauncher released the handles for the successful sequence. This does not predict storage conditions on user phones.',
                         'This peer reads saved logs/source and exact local APKs only. It issues no ADB, installation, force-stop, uninstall, network or signing commands.']}
    target = R / 'peer-review.json'
    assert not target.exists()
    target.write_text(json.dumps(result, indent=2) + '\n')
    print(json.dumps({'status': result['status'], 'receipt': binding(target), 'sourcePins': len(pins), 'installations': 4}))


if __name__ == '__main__':
    main()
