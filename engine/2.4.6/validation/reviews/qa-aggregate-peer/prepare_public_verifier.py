"""Derive a246 public read-only verifier; preparation itself performs no network I/O."""
from pathlib import Path
import ast, hashlib, json
R = Path(__file__).resolve().parent
G = R.parents[2]
W = G.parents[1]
PARENT = W / 'work/engine-perf-20261209/validation/public245/verify_public.py'
H = R / 'public246'


def sha(b):
    return hashlib.sha256(b).hexdigest()


def main():
    raw = PARENT.read_bytes()
    assert sha(raw) == '2c02c6a6409927c2439fed00a72fd5582cb035f4e06d4c7b23ab7547fda85d01'
    s = raw.decode()
    changes = []

    def replace(old, new, count=1):
        nonlocal s
        assert s.count(old) == count, (old, s.count(old), count)
        s = s.replace(old, new)
        changes.append({'old': old, 'new': new, 'count': count})

    replace("H=pathlib.Path(__file__).resolve().parent;V=H.parent;E=V.parent;W=V.parents[2];S=E/'release-tools/publication/release/2.4.5'",
            "H=pathlib.Path(__file__).resolve().parent;E=H.parents[3];V=E/'validation';W=E.parents[1];S=E/'release-tools/publication/release/2.4.6'")
    replace('245', '246', s.count('245'))
    replace('2.4.5', '2.4.6', s.count('2.4.5'))
    replace('2.4.4', '2.4.5', s.count('2.4.4'))
    replace('==99', '==100', s.count('==99'))
    replace("'versionCode':99", "'versionCode':100")
    replace("QA_SHA='87bb261b313443cb11283b86d07a03c19be55590af42a6dd1deb6b6db3b4615b'",
            "QA_SHA='6fec5c85b7b9005e66a3151fa15a0e57aa0a4bd1c1bcfc807ccb4ba5c5d2acbd'")
    replace("[('full','f08bf434f1c454166a2da72baa3d41f581ca3bb86c5555541f943ed2d88a2b31',375270889),('compat','2e849236a6847a33ff3afba368ee5878062f232850404954781e0e41702e3b55',375250409)]",
            "[('full','0c3285bace6df8aaea4c70332acbb220e7942658b0aa5cabb59bbc39c31919c7',375287357),('compat','526b7302ca1c04dd372e76e66f3435990ebb94ef62786055df3d644b64193948',375270973)]")
    replace("V/'apk246-static'", "V/'apk246-static-v2'")
    replace("'SELECTOR_EQUIVALENCE_ANDROID_LAB_AND_SIGNED_STATIC'",
            "'SKIN_NORMAL_EXACT_SOURCE_HOST_GPU_ANDROID_GLES2_ABI_SIGNED_STATIC'")
    replace("publicwrap['actualES2Driver']is True", "publicwrap['actualES2Driver']is False")
    replace("publicqa['selectorCPUOptimizationFullOnly']is True", "publicqa['selectorCPUOptimizationBothProfiles']is True and publicqa['skinCombinedNormalCorrectionFullOnly']is True")
    replace("'selectorCPUOptimizationFullOnly':True", "'selectorCPUOptimizationBothProfiles':True,'skinCombinedNormalCorrectionFullOnly':True")
    replace("'historical244PixelOraclesTransferredNotRerun':True", "'hostAndAndroidSkinMathQualified':True,'combinedEnvSecondaryFogHostOnly':True")
    replace('Separate frozen LAB evidence does qualify three-ABI native/JNI loading and a software GLES2 wrapper fixture; ARM loading uses translation, not a physical ARM GPU.',
            'Separate frozen LAB evidence qualifies three-ABI native/JNI loading and exact28skin software GLES2 programs with constant-weight matrices. Active combined EnvMap/secondary/fog evidence is host-only. ARM loading uses translation, not a physical ARM GPU.')
    anchor = "publicqa=json.loads(small['qa.json']);"
    replace(anchor, "publicskin=json.loads(small['skin-normal-android-independent-qualification.json']);assert publicskin['actualES2Driver']is True and publicskin['actualAndroidDriver']is True and publicskin['actualGame']is False and publicskin['physicalARMGPUVerified']is False and publicskin['appInstallationVerified']is False\n " + anchor)
    peer = json.loads((R / 'peer-review.json').read_bytes())
    assert sha((R / 'peer-review.json').read_bytes()) == '4a826c8f29eb8b78de435aeff2b8bfac283901f82a69398ac908327431049e62'
    pins = {k: v['sha256'] for k, v in peer['artifactBinding'].items() if k.endswith('-qualification.json')}
    assert len(pins) == 5
    anchor = "expected={};fixed=STANDARD+[r['name']for r in qa['validations']]"
    replace(anchor, "assert {r['name']:r['reportSHA256']for r in qa['validations']}==" + repr(pins) + "\n " + anchor)
    ast.parse(s)
    H.mkdir(exist_ok=True)
    target = H / 'verify_public.py'
    assert not target.exists()
    target.write_bytes(s.encode())
    report = {
        'schema': 'rrp-public246-verifier-preparation-v1',
        'state': 'script-ready-awaiting-frozen-publication-source-pin-and-publish-signal',
        'networkVerificationPerformed': False,
        'templateOrigin': {'path': PARENT.relative_to(W).as_posix(), 'sha256': sha(raw)},
        'verifier': {'path': target.relative_to(W).as_posix(), 'sha256': sha(target.read_bytes()), 'bytes': target.stat().st_size},
        'preparer': {'path': Path(__file__).relative_to(W).as_posix(), 'sha256': sha(Path(__file__).read_bytes())},
        'changes': changes,
        'expectedBase': 'published-full2.4.5', 'target': '2.4.6/code100',
        'expectedQA_SHA256': '6fec5c85b7b9005e66a3151fa15a0e57aa0a4bd1c1bcfc807ccb4ba5c5d2acbd',
        'expectedAssets': 17, 'expectedFixedAssets': 14, 'CIAssets': 3,
        'exactCanonicalSealPins': pins, 'reviewedPublicPinsRequired': True,
        'noDownloadsPerformed': True, 'APKSourceCipherFilesCreated': False,
        'limits': ['No prepare or verify mode has run yet. Source backup pin and frozen local publication metadata remain required.',
                   'Future verification requires an explicit root publish signal with actual public commit/release/workflow identifiers. The verifier performs unauthenticated HTTPS GETs only, streams bodies and saves no APK/cipher files.',
                   'Public artifact integrity inherits precise static/LAB evidence. Main-client installation, physical-phone Game frames, thermal/FPS and AndroidES3 remain unqualified.']}
    p = H / 'verifier-preparation.json'
    p.write_text(json.dumps(report, indent=2) + '\n')
    print(json.dumps({'status': 'script-prepared-offline', 'verifier': report['verifier'],
                      'receiptSHA256': sha(p.read_bytes()), 'changes': len(changes)}))


if __name__ == '__main__':
    main()
