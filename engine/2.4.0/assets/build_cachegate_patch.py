"""Reproduce actual2.3.0 classes15, then change only CacheGate PIN/recovery.

No APK assembly/signing/deploy. No frozen source/build mutations. Original Java
lineage is accepted ONLY when its122-class D8 binary reproduces the exact entry
from the hash-pinned2.3.0 APK. Independent baksmali checks every other class.
"""
import difflib
import json
import os
import pathlib
import shutil
import subprocess
import zipfile

import texture_mips as m

OUT = m.HERE / 'client-patch'
SNAP = m.WS / 'work/resource-import-20261207/client/build/compile-2jnpq70g'
SDK = json.loads((m.WS / 'work/unified-launch-20261206/toolchain/toolchain.json').read_text('utf8'))
OLD = 'cdac921455f07901c5f51e73552b2fd1de2beac5421a12c5f5b55cd6ad99ae68'
BASEDEX = '7f7af957316a0bd40861f84d26980102b6ba60c10c3505074c436c7a860c1013'


def run(label, args):
    result = subprocess.run(list(map(str, args)), capture_output=True, creationflags=subprocess.CREATE_NO_WINDOW)
    (OUT / (label + '.log')).write_bytes(result.stdout + result.stderr)
    if result.returncode:
        raise ValueError(label + ' failed, inspect isolated log')


def d8(classes, dest):
    dest.mkdir(parents=True, exist_ok=True)
    emitted = sorted(classes.rglob('*.class'))
    run('d8-' + dest.name, [SDK['java'], '-cp', SDK['d8_jar'], 'com.android.tools.r8.D8', '--release', '--min-api', '26',
         '--lib', SDK['android_jar'], '--classpath', SNAP / 'donor-compile-only.jar', '--output', dest, *emitted])
    return dest / 'classes.dex'


def main():
    planpath = m.HERE / 'apk-overlay-plan.json'
    plan = json.loads(planpath.read_text('utf8'))
    if plan['requiredNarrowDEXChange']['baselineSHA256'] != BASEDEX:
        raise ValueError('Actual APK classes15 lineage differs')
    with zipfile.ZipFile(m.WS / plan['baselineAPK']['path']) as z:
        original = z.read('classes15.dex')
    if m.sha(original) != BASEDEX or m.file_pin(SNAP / 'dex/classes.dex')['sha256'] != BASEDEX:
        raise ValueError('Compiled snapshot is not the actual2.3.0 classes15')
    receipt = json.loads((SNAP / 'build-report.json').read_text('utf8'))
    sourcepins = receipt['compiledSourceSHA256']
    for name, pin in sourcepins.items():
        if m.file_pin(SNAP / 'source' / name)['sha256'] != pin:
            raise ValueError('Snapshot compiled Java changed: ' + name)
    if len(sourcepins) != 15:
        raise ValueError('Expected exact15 Java sources')
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / 'classes15-baseline.dex').write_bytes(original)
    baselineclasses = OUT / 'baseline-classes'
    classes = OUT / 'classes'
    originals = {}
    for p in sorted((SNAP / 'classes').rglob('*.class')):
        name = p.relative_to(SNAP / 'classes')
        originals[name.as_posix()] = m.file_pin(p)['sha256']
        for root in (baselineclasses, classes):
            q = root / name
            q.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(p, q)
    reproduced = d8(baselineclasses, OUT / 'baseline-dex')
    if m.file_pin(reproduced)['sha256'] != BASEDEX:
        raise ValueError('Exact original classfiles did not reproduce baseline D8 entry')
    rel = 'com/russiarp/unified/CacheGate.java'
    oldtext = (SNAP / 'source' / rel).read_text('utf8')
    olddecl = 'private static final String PIN = "' + OLD + '";'
    newdecl = 'private static final String PIN = "' + plan['cachePIN'] + '";'
    oldroute = 'else if("c06540312d96ec7a20d670d746dd584ea84e683ea7b4799072ef465e17ba08c1".equals(legacyPin))catalog="unified/legacy-scene-target-manifest.json";'
    newroute = 'else if("' + OLD + '".equals(legacyPin))catalog="unified/legacy-resource-target-manifest.json";'
    if oldtext.count(olddecl) != 1 or oldtext.count(oldroute) != 1 or newroute in oldtext:
        raise ValueError('Expected CacheGate currentPIN/recovery source anchors differ')
    newtext = oldtext.replace(olddecl, newdecl).replace(oldroute, oldroute + '\n            ' + newroute)
    source = OUT / 'src/main/java' / rel
    source.parent.mkdir(parents=True, exist_ok=True)
    source.write_text(newtext, encoding='utf8', newline='\n')
    (OUT / 'CacheGate.portable.diff').write_text(''.join(difflib.unified_diff(oldtext.splitlines(True), newtext.splitlines(True),
                  fromfile='baseline-2.3.0/CacheGate.java', tofile='candidate-2.4.0/CacheGate.java')), encoding='utf8', newline='\n')
    boot = SDK['android_jar'] + os.pathsep + SDK['core_lambda_stubs']
    classpath = str(classes) + os.pathsep + str(SNAP / 'donor-compile-only.jar')
    run('javac-CacheGate', [SDK['javac'], '-encoding', 'UTF-8', '-source', '8', '-target', '8',
         '-bootclasspath', boot, '-classpath', classpath, '-d', classes, source])
    modified = []
    for name, pin in originals.items():
        if m.file_pin(classes / name)['sha256'] != pin:
            modified.append(name)
    if modified != ['com/russiarp/unified/CacheGate.class']:
        raise ValueError('Unexpected classfile changes: ' + str(modified))
    candidate = d8(classes, OUT / 'candidate-dex')
    # Independent textual disassembly ignores relocated numeric string/method IDs.
    jars = m.WS / 'work/resource-import-20261207/shop-restore/toolchain'
    cp = os.pathsep.join(str(p) for p in sorted(jars.glob('*.jar')))
    beforedir, afterdir = OUT / 'smali-baseline', OUT / 'smali-candidate'
    for label, src, dest in [('before', OUT / 'classes15-baseline.dex', beforedir), ('after', candidate, afterdir)]:
        run('baksmali-' + label, [SDK['java'], '-cp', cp, 'com.android.tools.smali.baksmali.Main', 'disassemble', '-l', '-j', '4', '-o', dest, src])
    before = {p.relative_to(beforedir).as_posix(): m.file_pin(p)['sha256'] for p in beforedir.rglob('*.smali')}
    after = {p.relative_to(afterdir).as_posix(): m.file_pin(p)['sha256'] for p in afterdir.rglob('*.smali')}
    if set(before) != set(after) or len(before) != 122:
        raise ValueError('Inherited classes changed')
    changed = [n for n in before if before[n] != after[n]]
    if changed != ['com/russiarp/unified/CacheGate.smali']:
        raise ValueError('Unrelated DEX class semantics changed: ' + str(changed))
    relative = 'com/russiarp/unified/CacheGate.smali'
    (OUT / 'CacheGate.smali.diff').write_text(''.join(difflib.unified_diff((beforedir / relative).read_text('utf8').splitlines(True),
                (afterdir / relative).read_text('utf8').splitlines(True), fromfile='actual2.3.0/CacheGate.smali', tofile='candidate2.4.0/CacheGate.smali')), encoding='utf8', newline='\n')
    # All runtime validation/journal/rollback implementations are inherited. Only
    # targets/prepare literals and recoverLegacy route are intentionally changed.
    result = {'schema': 'rrp-cachegate-narrow-patch-v1', 'passed': True, 'APKModified': False,
              'baselineClasses15': m.file_pin(OUT / 'classes15-baseline.dex'), 'baselineD8ReproducedByteExact': True,
              'baselineSnapshot': SNAP.relative_to(m.WS).as_posix(), 'baselineCompiledSources': sourcepins,
              'baselineClassfilePins': originals, 'modifiedClassfiles': modified, 'classDefinitions': len(before),
              'all121OtherSmaliClassesByteExact': True, 'modifiedSmaliClasses': changed,
              'oldCachePIN': OLD, 'newCachePIN': plan['cachePIN'], 'legacyCatalog': m.file_pin(OUT / 'src/main/assets/unified/legacy-resource-target-manifest.json'),
              'candidateDEX': m.file_pin(candidate), 'source': m.file_pin(source), 'portableDiff': m.file_pin(OUT / 'CacheGate.portable.diff'),
              'generator': m.file_pin(pathlib.Path(__file__)), 'ARTMigrationTested': False,
              'scope': 'Only CacheGate current PIN literals and generation22 recovery catalog route; all other class smali byte exact.'}
    m.write_json(OUT / 'cachegate-patch-report.json', result)
    plan['requiredNarrowDEXChange'].update(candidatePending=False, candidate=m.file_pin(candidate), proof=m.file_pin(OUT / 'cachegate-patch-report.json'),
                                          allOther121ClassesByteExact=True, baselineReproduced=True)
    m.write_json(planpath, plan)
    print(json.dumps({k: result[k] for k in ('passed', 'baselineD8ReproducedByteExact', 'all121OtherSmaliClassesByteExact', 'candidateDEX', 'source', 'ARTMigrationTested')}))


if __name__ == '__main__':
    main()
