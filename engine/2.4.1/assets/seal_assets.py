"""Bind final immutable asset/CacheGate outputs to independent CPU/VM/GLES/ART QA."""
import json
import pathlib

import texture_mips as m

QA = m.WS / 'work/engine-upgrade-20261208/validation/results'
ART = QA / 'art-cache-migration-eb7c858ba6b74c12953a2eda80b3e5f5/report.json'
DECODED = {
    2: QA / 'rrp-engine-texture-final-v2-decoded-3ccf8579f670433984e80b0ebeda8c8f-gles2/report.json',
    3: QA / 'rrp-engine-texture-final-v2-decoded-a98369956bcd40e6ba16d0a1271dfe7a-gles3/report.json',
}
NATIVE = {
    2: QA / 'rrp-engine-texture-417a4d44f5e347f3b62c9032bf4be6b9-gles2/report.json',
    3: QA / 'rrp-engine-texture-d42c00033977470289680636b9132a2b-gles3/report.json',
}


def read(path):
    return json.loads(path.read_text('utf8'))


def require(ok, text):
    if not ok:
        raise ValueError(text)


def main():
    planpath = m.HERE / 'apk-overlay-plan.json'
    plan = read(planpath)
    candidate = read(m.HERE / 'candidate-report.json')
    core = m.file_pin(pathlib.Path(m.__file__))
    require(candidate['generatorCore'] == core, 'Candidate core generator pin differs')
    require((candidate['uniqueOpaqueTextures'], candidate['modifiedRecordsIncludingVariants'], candidate['alphaQAOnlyTextures']) == (243, 317, 47), 'Texture scope differs')
    require(m.file_pin(m.WS / plan['resourcePack']['path'])['sha256'] == plan['resourcePack']['sha256'], 'New immutable pack changed')
    require(len(plan['resourceRecipeReconstruction']) == 13 and all(r['streamReconstruction']['passed'] for r in plan['resourceRecipeReconstruction']), 'HDR2 stream proofs incomplete')
    for bank in candidate['banks']:
        for key in ('outputDAT', 'outputTOC', 'sourceDAT', 'sourceTOC'):
            require(m.file_pin(m.WS / bank[key]['path']) == bank[key], 'Texture bank pin changed')
    for record in candidate['opaqueRecords']:
        require(m.file_pin(m.WS / record['file']['path']) == record['file'], 'Individual opaque record changed')
    native = read(m.HERE / 'native-mip-consumer-report.json')
    require(native['candidateReport'] == m.file_pin(m.HERE / 'candidate-report.json') and native['passed'], 'Native consumer proof does not bind candidate')
    require(len(native['ABIs']) == 2, 'Need both actual native instruction ABIs')
    for abi in native['ABIs']:
        require(abi['allPassed'] and abi['actualGetMipCountAndSizes'] == 243 and len(abi['actualCreateRasterCaptures']) == 243, 'Native capture coverage differs')
        require(all(r['allDeclaredMipBytesMatchNativeUploads'] for r in abi['actualCreateRasterCaptures']), 'Native read payload mismatch')
    unit, host = read(m.HERE / 'unit-test-report.json'), read(m.HERE / 'client-patch/host-fixtures/report.json')
    require(unit['passed'] and unit['tests'] == 20 and host['passed'] and len(host['checks']) == 12 and host['resourceRecipesPassed'] == 13, 'CPU/Java fault tests differ')
    artifact = read(m.HERE / 'gpu-fixture/final-v2/manifest.json')
    fixtures = {f['name'] + '.rrmip': f['file']['sha256'] for f in artifact['allFixtures']}
    gpu = []
    for version, path in DECODED.items():
        report = read(path)
        fixture = report['fixture']
        require(report['requestedGLES'] == version and report['actualBranchMatched'] and report['exitCode'] == 0, 'Actual GLES requested branch failed')
        require(report['manifestSHA256'] == m.file_pin(m.HERE / 'gpu-fixture/final-v2/manifest.json')['sha256'], 'GPU manifest does not bind final-v2')
        require(all(report['inputSHA256'].get(n) == h for n, h in fixtures.items()), 'GPU fixture inputs do not bind final bytes')
        require(fixture['passed'] and fixture['decodedContentSampling'] and fixture['nativeCompressedDriverProof'] is False, 'Decoded/native proof boundary changed')
        require(report['executedFixtureCount'] == 6 and report['sampledMipCount'] == 49, 'Decoded GLES coverage differs')
        gpu.append({'api': version, 'decodedContent': m.file_pin(path), 'executedFixtures': 6, 'sampledMips': 49,
                    'GLVersion': fixture['actualGLVersion'], 'GLRenderer': fixture['GLRenderer'], 'nativeCompressedDriverProof': False})
    for version, path in NATIVE.items():
        report = read(path)
        require(report['exitCode'] == 0 and report['actualBranchMatched'] and report['fixture']['passed'], 'Native RGB565 GPU proof failed')
        require(report['executedFixtureCount'] == 2 and report['sampledMipCount'] == 17, 'Native RGB565 coverage differs')
        for name in ('actual-RGB565.rrmip', 'stripe-RGB565.rrmip'):
            require(report['inputSHA256'].get(name) == fixtures[name], 'Historical RGB565 bytes differ from final inputs')
        gpu[version - 2]['nativeRGB565Report'] = m.file_pin(path)
        gpu[version - 2]['nativeRGB565SampledMips'] = 17
    art = read(ART)
    require(art['probe']['passed'] and art['probe']['actualART'] and len(art['probe']['checks']) == 12 and all(c['passed'] for c in art['probe']['checks']), 'Actual ART migration tests failed')
    require(art['probe']['newPIN'] == plan['cachePIN'] and art['probe']['targetCount'] == 313, 'ART used wrong cache generation')
    tested = {pathlib.Path(n).name: h for n, h in art['sourceInputPins'].items()}
    require(tested['classes.dex'] == plan['requiredNarrowDEXChange']['candidate']['sha256'], 'ART used wrong candidate DEX')
    patchpath = m.HERE / 'client-patch/cachegate-patch-report.json'
    patch = read(patchpath)
    require(patch['baselineD8ReproducedByteExact'] and patch['all121OtherSmaliClassesByteExact'], 'Narrow DEX lineage proof differs')
    patch.update(ARTMigrationTested=True, actualARTProof=m.file_pin(ART))
    m.write_json(patchpath, patch)
    plan['requiredNarrowDEXChange']['proof'] = m.file_pin(patchpath)
    plan['requiredNarrowDEXChange']['actualARTMigrationVerified'] = True
    plan['qualification'] = {'unitChecks': 20, 'actualJavaHDR2Recipes': 13, 'actualARTMigrationChecks': 12,
        'nativeARMConsumerABIs': 2, 'texturesPerNativeABI': 243, 'uploadsPerNativeABI': 2094,
        'actualGLESDecodedMipsPerAPI': 49, 'actualGLESNativeRGB565MipsPerAPI': 17,
        'nativeBCDriverSupportedOnQATranslator': False, 'physicalARMGameTested': False}
    m.write_json(planpath, plan)
    bindings = read(m.HERE / 'material-bindings-report.json')
    require(bindings['passed'] and bindings['uniqueOpaqueTextures'] == 243 and bindings['textureReferences'] == 1748 and bindings['models'] == 94, 'Material sampler bindings differ')
    files = ['texture_mips.py', 'build_candidate.py', 'prepare_overlay_plan.py', 'build_cachegate_patch.py',
             'capture_native_mips.py', 'audit_material_bindings.py', 'test_texture_mips.py', 'test_cachegate_host.py',
             'candidate-report.json', 'audit.json', 'unit-test-report.json', 'native-mip-consumer-report.json',
             'material-bindings-report.json', 'apk-overlay-plan.json', 'client-patch/cachegate-patch-report.json',
             'client-patch/host-fixtures/report.json', 'client-patch/CacheGateMigrationProbe.java',
             'gpu-fixture/final-v2/manifest.json', 'client-patch/src/main/assets/unified/source-plan.json',
             'client-patch/src/main/assets/unified/target-manifest.json', 'client-patch/src/main/assets/unified/legacy-resource-target-manifest.json',
             'client-patch/candidate-dex/classes.dex', 'immutable-pack/resource-pack-generation23.zip']
    result = {'schema': 'rrp-engine-assets-final-handoff-v2', 'status': 'frozen-candidate-qualified-for-root-integration',
        'publishedOrInstalled': False, 'physicalARMGameTested': False, 'baselineVersion': '2.3.0/code93 with generation22 resources',
        'proposedVersion': '2.4.0/code94 generation23', 'cachePIN': plan['cachePIN'], 'sourcePlanSHA256': plan['sourcePlanSHA256'],
        'scope': plan['definitiveTextureScope'], 'resourcePack': plan['resourcePack'],
        'changes': ['243 opaque color textures gain full lower mip chains; encoded original top preserved.',
                    'OpaqueBC1 minimum block is shared constant linear average, matching actual packaged ARM32/64 pointer reuse.',
                    'Six DAT/TOC outputs updated atomically; metadata/thumbnails/models/collision/skeleton/47alpha+2headlight textures unchanged.',
                    'Only classes15 CacheGate currentPIN and generation22 recovery branch changed;121 unrelated smali classes unchanged.'],
        'memory': {'activeDXTExtraBytesIfAllModifiedTexturesResident': candidate['additionalGPUBytesActiveDXTOnly'],
                   'allDXTandETCExtraBytes': candidate['additionalGPUBytesAcrossAllBanks'], 'diskExtraBytes': candidate['additionalDiskBytes']},
        'validation': {'CPUUnitChecks': 20, 'productionJavaHDR2Recipes': 13, 'hostMigrationChecks': 12,
                       'actualART': m.file_pin(ART), 'actualARTMigrationChecks': 12,
                       'nativeInstructionConsumer': {'ABIs': 2, 'texturesPerABI': 243, 'uploadsPerABI': 2094,
                                                    'allocationAndVirtualAPIsStubbed': True, 'report': m.file_pin(m.HERE / 'native-mip-consumer-report.json')},
                       'serializedMaterialBindings': {'models': 94, 'opaqueTextures': 243, 'LINEARMIPLINEARRefs': 1748}, 'actualGLES': gpu},
        'remainingRuntimeLimits': ['QAGLES translator does not expose native BC1/BC3 upload; native compressed-driver results stay unsupported.',
             'Decoded-content GPU sampling is distinct from native compressed format support.',
             'Actual phone Game/MP runtime force-no-mips flag, format fallback and real scene remain unverified.',
             'Full app313-file cache migration on physical phone is not represented by12 bounded journal/ART checks.'],
        'rootIntegration': {'plan': m.file_pin(planpath), 'singleResourceLayer': True, 'mustUseNewContentAddressedGitHubAsset': True,
                            'preserveOther14DEX_GameMP_UI': True, 'compatibilityAPKUsesSameGeneration23CacheAndCacheGate': True},
        'historicalFinding': 'history/r1-before-native-tail-adaptation retains generic chain, original VM min-block reuse finding and old hashes; these are not final inputs.',
        'sourceAndArtifactPins': [m.file_pin(m.HERE / n) for n in files], 'sealer': m.file_pin(pathlib.Path(__file__))}
    m.write_json(m.HERE / 'asset-handoff.json', result)
    print(json.dumps({'status': result['status'], 'handoff': m.file_pin(m.HERE / 'asset-handoff.json'), 'plan': m.file_pin(planpath),
                      'cachePIN': plan['cachePIN'], 'pack': plan['resourcePack']['sha256'], 'DEX': patch['candidateDEX']['sha256']}))


if __name__ == '__main__':
    main()
