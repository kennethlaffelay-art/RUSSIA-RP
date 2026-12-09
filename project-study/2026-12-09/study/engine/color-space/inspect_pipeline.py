"""Bind current renderer member bytes to source and describe its color recipe.

No renderer is loaded, no GL calls occur and no old GPU suite is repeated.
Capture, working precision, transfer functions and actual activation stay distinct.
"""
from pathlib import Path
from datetime import datetime, timezone
import hashlib, json, re, zipfile
R = Path(__file__).resolve().parent
W = R.parents[4]
STAGE = W / 'work/engine-upgrade-20261208'

def sha(b): return hashlib.sha256(b).hexdigest()
def pin(p):
    b = p.read_bytes()
    return {'path': p.relative_to(W).as_posix(), 'bytes': len(b), 'sha256': sha(b)}

def main():
    dest = R / 'pipeline-source-v1.json'
    assert not dest.exists()
    native_path = STAGE / 'build/native-build-report.json'
    apk_path = W / 'work/engine-late-20261208/build/game/243-full-build-report.json'
    native, apk = json.loads(native_path.read_text('utf8')), json.loads(apk_path.read_text('utf8'))
    assert apk['apkSHA256'] == 'b5c6f4ab04ee4e341cadcdb9c397a53315a3acdc10baf9f705470b56af1086ae'
    sources = []
    for name, expected in native['sourceSHA256'].items():
        p = STAGE / 'native' / name
        row = pin(p)
        assert row['sha256'] == expected
        sources.append({**row, 'matchesNativeBuildReceipt': True})
    core = (STAGE / 'native/render_core.cpp').read_text('utf8')
    shaders = (STAGE / 'native/shaders.h').read_text('utf8')
    bodies = re.findall(r'static constexpr const char\* (k\w+) = R"GLSL\((.*?)\)GLSL";', shaders, re.S)
    assert len(bodies) == 6
    libs = {}
    with zipfile.ZipFile(W / 'outputs/RUSSIA-RP-2.4.3.apk') as z:
        for abi in ('armeabi-v7a', 'arm64-v8a'):
            name = 'lib/' + abi + '/librrprender.so'
            data = z.read(name)
            built = native['artifacts'][abi]
            kept = apk['preservedEntries'][name]
            assert len(data) == built['bytes'] == kept['bytes']
            assert sha(data) == built['sha256'] == kept['sha256']
            matches = [{'name': n, 'bytes': len(text.encode()), 'sha256': sha(text.encode()),
                        'literalFoundInCurrentMember': text.encode() in data} for n,text in bodies]
            assert all(row['literalFoundInCurrentMember'] for row in matches)
            libs[abi] = {'APKMember': name, 'bytes': len(data), 'sha256': sha(data),
                         'matchesNativeBuildAndFullAPKPreservationReceipts': True,
                         'shaderBodies': matches}
    assert 'capture=texture(api,w,h)' in core and 'texture(Api& api,int width,int height,bool floating=false)' in core
    assert 'captureFormat' in core and 'RGBA8-LDR' in core
    assert 'if(error!=GL_NO_ERROR)throw Fault("half-float precision probe GL error",error);' in core
    assert 'floatIntermediates=status==GL_FRAMEBUFFER_COMPLETE' in core
    assert 's->context' in core and 'wrong-render-thread' in core
    assert 'if(u_outputLinear>0.5) c=displayToLinear(c);' in shaders
    report = {'schema': 'rrp-color-pipeline-source-contract-v1',
        'createdUTC': datetime.now(timezone.utc).isoformat(),
        'scriptSHA256': sha(Path(__file__).read_bytes()),
        'nativeBuildReceipt': pin(native_path), 'fullAPKBuildReceipt': pin(apk_path),
        'APKFullHashRecomputedInThisScope': False, 'sourcePins': sources, 'libraries': libs,
        'scope': {'sourceAndCurrentMemberBytesOnly': True,
                  'newNativeGLShaderCompilerOrGPUExecution': False,
                  'actualPostprocessActivationAndPhoneSurfaceKnown': False,
                  'runtimeOrSharedSourceModified': False},
        'pipeline': {
            'capture': 'default surface copied/resolved into RGBA8 LDR texture; floating=false',
            'working': 'bloom/processing intermediates RGBA8 or qualified RGBA16F',
            'halfFloatGate': 'capability recipe, logical memory estimate, real1x1 framebuffer completeness probe in source',
            'probeIncompleteWithoutGLError': 'continue with RGBA8 intermediates',
            'probeGLError': 'throw Fault; not unconditional RGBA8 retry',
            'sourceShaderBodiesInPublishedMembers': 6,
            'bloom': 'sRGB-like display transfer decode before bright extraction and reduction; linear working pyramid',
            'AA': 'display-coded sample/luma edge stage before composite displayToLinear',
            'detail': 'bounded delta from linearized neighbors',
            'tone': '8 percent blend of white-normalized filmic shoulder, not scene HDR recovery',
            'output': 'manual linearToDisplay; if qualified sRGB surface encoding active, convert back to linear for output',
            'alpha': 'composite preserves captured center.a; does not establish per-material blending correctness',
            'newNormalPBRMaterialsOrSceneDynamicRangeCreated': False},
        'outputEncodingGate': {'requiresEGL_KHR_gl_colorspace': True,
            'surfaceAttribute': 'EGL_GL_COLORSPACE_KHR == EGL_GL_COLORSPACE_SRGB_KHR',
            'ifGL_EXT_sRGB_write_control': 'also requires FRAMEBUFFER_SRGB_EXT currently enabled',
            'textureOrSurfaceEncodingActuallyObserved': False,
            'actualCopyResolveEncodingSemanticsQualifiedOnDevice': False},
        'sessionOwnership': {
            'captures': ['token', 'EGLContext', 'EGLDisplay', 'std::thread::id'],
            'frameChecks': ['not invalidated', 'same context', 'same display', 'same owner thread'],
            'oldGenerationResources': 'abandon old IDs instead of deleting against a new/foreign context',
            'shutdown': 'request flag; deletion only through qualified matching-owner processFrame path',
            'boundedMetadata': 'up to16 sessions, retired-token history128 in selected source',
            'sourcePolicyIsNotARealContextLossRecoveryTest': True},
        'limits': ['Half-float intermediates improve arithmetic precision; RGBA8 capture does not retain extra source scene range.',
            'Manual transfer expressions are source recipe; actual surface encoding/copy semantics and driver behavior require their own qualification.',
            'Current member bytes and matching source receipts are not proof that NativeRenderer processes Game frames.',
            'World boundary mechanism and separate material/shadow module states are not interchangeable.']}
    dest.write_text(json.dumps(report, indent=2) + '\n', encoding='utf8')
    print(json.dumps({'sourcePins': len(sources), 'publishedRendererMembers': len(libs),
                      'shaderBodiesPerMember': len(bodies), 'newGPUExecution': False}))

if __name__ == '__main__': main()
