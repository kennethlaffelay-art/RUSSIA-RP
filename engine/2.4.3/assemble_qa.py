"""Freeze 2.4.3 COMPONENT/STATIC qualification; never infer installation or Game runtime."""
from pathlib import Path
from datetime import datetime,timezone
import hashlib,json,re

R=Path(__file__).resolve().parent
W=R.parents[1].resolve()
BASE='bfa73b587658a8cba06c7b3a04941eb5733e013d3c426555ac14fe9a4ff7770f'
EXPECTED={
 'full':('b5c6f4ab04ee4e341cadcdb9c397a53315a3acdc10baf9f705470b56af1086ae',374865217),
 'compat':('34b1b59168d76be4f69ec1e708392e5935757f7452abbe5c6d58e0861401d066',374799681)}
SEALS={
 'sampler-component-independent-qualification.json':'76b414d14ab9298341711c2a17d7860ebd1faf061dcbd07de328202c22a43ad1',
 'sampler-bridge-independent-qualification.json':'38b39d35f82b36de12b2f27497331eb214803629dae434ec25239de3af07e01c',
 'gradient-version-independent-qualification.json':'e39223b2b4d9cefae56d1ca5770d7f2e759101c10c356d30945db4b983d806b3',
 'apk243-static-independent-qualification.json':'df177693fdcc724d4943effc7ac5cf9873abb8263f05e8016e9a4ff7fae0c691'}
CERT='464b211cf1e45291464d5cc8454a0e322e615b62744c47bf2a6cf533aa362939'
CACHE={}

def location(value):
    raw=Path(value);raw=raw if raw.is_absolute() else W/raw
    assert not raw.is_symlink(),'Symlink binding refused: '+str(raw)
    path=raw.resolve()
    assert path.is_relative_to(W) and path.is_file(),'Absent/outside workspace binding: '+str(path)
    return path

def stamp(path):
    s=path.stat();return s.st_size,s.st_mtime_ns,s.st_ctime_ns

def sha_file(value):
    path=location(value);state=stamp(path)
    if path in CACHE:
        assert CACHE[path][0]==state,'Previously verified file changed: '+str(path)
        return CACHE[path][1]
    h=hashlib.sha256()
    with path.open('rb') as f:
        for chunk in iter(lambda:f.read(1024*1024),b''):h.update(chunk)
    assert stamp(path)==state,'File changed while hashing: '+str(path)
    CACHE[path]=(state,h.hexdigest())
    return h.hexdigest()

def binding(path):
    path=location(path)
    return {'path':path.relative_to(W).as_posix(),'sha256':sha_file(path),'bytes':path.stat().st_size}

def verify_binding(value):
    count=0
    if isinstance(value,dict):
        if isinstance(value.get('path'),str) and isinstance(value.get('sha256'),str):
            path=location(value['path'])
            assert re.fullmatch('[0-9a-f]{64}',value['sha256']) and sha_file(path)==value['sha256'],'Artifact binding changed: '+str(path)
            if 'bytes' in value:assert path.stat().st_size==value['bytes'],'Artifact size changed: '+str(path)
            count+=1
        for key,item in value.items():
            if isinstance(key,str) and key.replace('\\','/').startswith(('work/','outputs/')) and isinstance(item,str) and re.fullmatch('[0-9a-f]{64}',item):
                assert sha_file(key)==item,'Source binding changed: '+key
                count+=1
            elif isinstance(item,(dict,list)):count+=verify_binding(item)
    elif isinstance(value,list):
        for item in value:count+=verify_binding(item)
    return count

def main():
    target=R/'qa.json';assert not target.exists(),'Never replace a frozen QA aggregate'
    baseline=W/'outputs/RUSSIA-RP-2.4.2.apk';assert sha_file(baseline)==BASE
    reports={};inputs={'baselineAPK':binding(baseline)}
    for profile,(expected,size) in EXPECTED.items():
        report_path=R/('build/game/243-'+profile+'-build-report.json')
        report=json.loads(report_path.read_text('utf8'));reports[profile]=report
        apk=location(report['candidate'])
        assert report['profile']==profile and report['versionCode']==97 and report['baseAPK_SHA256']==BASE
        assert report['apkSHA256']==expected and report['apkBytes']==size and apk.stat().st_size==size and sha_file(apk)==expected
        assert report['signatureV2Verified'] and report['zipAlignment16KiBVerified'] and report['certificateSHA256']==CERT
        assert report['allGameAndMPPreserved'] and report['all15DEXPreserved'] and report['allWinterUIPreserved'] and report['cacheGeneration']==23
        expected_modified={'AndroidManifest.xml'}|({f'lib/{abi}/librrpshadows.so' for abi in ('armeabi-v7a','arm64-v8a')} if profile=='full' else set())
        assert set(report['modifiedEntries'])==expected_modified
        assert set(report['addedEntries'])=={'assets/render-upgrade-243/feature.json'}
        for relative,pin in report['sourceSHA256'].items():assert sha_file(R/relative)==pin,relative
        inputs[profile+'APK']=binding(apk);inputs[profile+'BuildReceipt']=binding(report_path)
    validations=[];seals={};bound_files=0
    for leaf,expected in SEALS.items():
        path=R/'validation/qualification'/leaf
        assert sha_file(path)==expected,'Canonical seal changed: '+leaf
        seal=json.loads(path.read_text('utf8'));seals[leaf]=seal
        assert seal['status']=='passed' and all(seal.get(k) for k in ('scope','limits','sourceBinding','artifactBinding'))
        assert seal['actualGame'] is False and seal['actualES2Driver'] is False
        assert seal['appInstallationVerified'] is False and seal['androidNativeLoadVerified'] is False
        bound_files+=verify_binding(seal['sourceBinding'])+verify_binding(seal['artifactBinding'])
        validations.append({'name':leaf,'passed':True,'reportSHA256':expected,
            **{k:seal[k] for k in ('scope','limits','sourceBinding','artifactBinding')},
            'actualGame':False,'actualES2Driver':False,'appInstallationVerified':False,
            'androidNativeLoadVerified':False})
        inputs['canonical-'+leaf]=binding(path)
    static=seals['apk243-static-independent-qualification.json']
    for profile,(expected,size) in EXPECTED.items():
        assert static['profiles'][profile]['artifact']==inputs[profile+'APK']
        assert static['profiles'][profile]['identity']['versionCode']==97
        assert static['profiles'][profile]['appInstallationVerified'] is False
    assert static['harnessActions']['AVDStarted'] is False and static['harnessActions']['APKInstalled'] is False
    assert not static.get('appUpdate'), 'Static-only scope must not inherit a passed update-chain object'
    native={name:value['sha256'] for name,value in reports['full']['modifiedEntries'].items() if name.endswith('.so')}
    assert len(native)==2
    scene_path=R/'build/scene-build-report.json';scene=json.loads(scene_path.read_text('utf8'))
    assert sha_file(scene_path)=='704cdb997ec940ece2498737b41caf15ae46d0f7cad2105a09f56478a4684b1e'
    for abi in ('armeabi-v7a','arm64-v8a'):
        assert native['lib/'+abi+'/librrpshadows.so']==scene['artifacts'][abi]['sha256']
        assert sha_file(R/scene['artifacts'][abi]['file'])==scene['artifacts'][abi]['sha256']
    inputs['finalLinkedSceneBuild']=binding(scene_path)
    own_source=Path(__file__).resolve()
    result={'schema':'rrp-render243-qa-v1','status':'passed',
        'createdUTC':datetime.now(timezone.utc).isoformat(),'version':'2.4.3','versionCode':97,
        'qualificationType':'COMPONENT_AND_STATIC_ONLY','baseAPK_SHA256':BASE,
        'profileAPKSHA256':{k:v['apkSHA256'] for k,v in reports.items()},
        'nativeLibrarySHA256':native,'certificateSHA256':CERT,
        'newSamplerPresent':True,'profileSamplerAdapterPresent':{'full':True,'compat':False},
        'samplerPolicy':'Eligible pinned native MIN mip-trigger; persistent per-texture state, own request capped at4, existing higher values retained. General mip textures; no UI/HUD role exclusion.',
        'gradientNumericPatchVersionsAccepted':{'full':True,'compat':False},
        'appInstallationVerified':False,'compatInstallationVerified':False,'androidNativeLoadVerified':False,
        'physicalARMGameVerified':False,'actualGameFrameVerified':False,'actualES2DriverQualified':False,
        'gameBridgeInstalled':False,'gameBridgeInstalledScope':'The previously disabled world/before-HUD Game bridge remains OFF; the full APK contains the separately qualified native sampler adapter.',
        'all15DEXPreserved':True,'allCachePreserved':True,'allWinterUIPreserved':True,'cacheGeneration':23,
        'validations':validations,'verifiedSourceAndArtifactBindings':bound_files,
        'uniqueVerifiedFiles':len(CACHE),'hashChunkBytes':1024*1024,
        'sourceBinding':{own_source.relative_to(W).as_posix():sha_file(own_source)},'artifactBinding':inputs,
        'qualificationScope':'Source-bound sampler core and real Intel ANGLE anisotropic filtering/state/error/liveness checks; exact ARM32/ARM64 native finite-VM forwarding/publication review; bounded gradient version-parser compatibility proof; official signed APK static preservation and exact final ARM ELF metadata. Installation and live Game activation are outside this scope.',
        'limits':[
            'No 2.4.3 APK installation/update-chain, same-UID/preferences, Android native-loader execution, physical ARM phone, Game frame, sampler-hook activation or live production connection is verified.',
            'Actual GPU witnesses use Intel ANGLE GLES3; requested ES2 did not yield an actual ES2 driver. Synthetic ES2 control flow is not actual ES2 runtime proof.',
            'Native CPU VM uses explicit GL/EGL/OS/TLS stubs. Real dynamic-linker hook installation, mprotect behavior and arbitrary concurrent foreign-module mutation remain unproved.',
            'Sampler trigger is opportunistic and its per-texture value persists across nonmip filters and disable; later native commands may overwrite it. No UI exclusion or native anisotropy-cache coherence is promised.',
            'Three finite perspective views of one production BC1 texture improve against supersampled references; this is not universal image-quality, FPS, temperature or performance proof.',
            'Compatibility APK retains the published 2.4.2 native libraries; only the full APK contains the new sampler and version-parser compatibility change.',
            'The world/before-HUD bridge remains disabled. No new positional light, spotlight source, cache, Game/MP/renderer or DEX behavior is introduced by this stage.'
        ]}
    # Every cached hash belongs to a stable file through final serialization.
    for path,(state,_) in CACHE.items():assert stamp(path)==state,'Verified input changed before freeze: '+str(path)
    raw=(json.dumps(result,ensure_ascii=False,indent=2)+'\n').encode('utf8')
    with target.open('xb') as f:f.write(raw)
    print(json.dumps({'status':'passed','qa':binding(target),'validations':len(validations),
        'verifiedBindings':bound_files,'uniqueVerifiedFiles':result['uniqueVerifiedFiles'],
        'profileAPKSHA256':result['profileAPKSHA256'],'appInstallationVerified':False}),flush=True)

if __name__=='__main__':main()
