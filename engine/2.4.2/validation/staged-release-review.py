"""Read-only staged242 review: streaming digests, no reconstructed APK output."""
import copy,hashlib,importlib.util,json,pathlib,re,struct,sys
sys.dont_write_bytecode=True
OUT=pathlib.Path(__file__).resolve().parent;ROOT=OUT.parent;WS=ROOT.parents[1]
TOOLS=ROOT/'release-tools';PUB=TOOLS/'publication';STAGE=PUB/'release/2.4.2'
sys.path.insert(0,str(WS/'work/unified-launch-20261206/toolchain/python'))
import zstandard
EXPECTED={'full':'bfa73b587658a8cba06c7b3a04941eb5733e013d3c426555ac14fe9a4ff7770f','compat':'d0d14738698147343513e7f7f7183db6df292034d0b0a0711bbe9abfe64fb3c3'}
EVIDENCE={'prototype-independent-qualification.json','integration-independent-qualification.json','shadow-batch-independent-qualification.json','gradient-independent-qualification.json','apk242-update-independent-qualification.json','scene242-abi-independent-qualification.json'}
def sha(path):
    h=hashlib.sha256()
    with path.open('rb') as f:
        for b in iter(lambda:f.read(1048576),b''):h.update(b)
    return h.hexdigest()
def read(path):return json.loads(path.read_text('utf8'))
def binding(path):return {'path':path.relative_to(WS).as_posix(),'bytes':path.stat().st_size,'sha256':sha(path)}
def load(name,path):
    s=importlib.util.spec_from_file_location(name,path);m=importlib.util.module_from_spec(s);s.loader.exec_module(m);return m
def main():
    checks=[]
    def good(name,ok):
        if not ok:raise AssertionError(name)
        checks.append(name)
    def rejects(name,fn):
        try:fn()
        except (ValueError,TypeError,KeyError):checks.append(name);return
        raise AssertionError('Expected rejection: '+name)
    manifest=read(TOOLS/'publication-manifest.json');m=read(STAGE/'metadata.json');q=read(STAGE/'qa.json');backup=read(STAGE/'source-backup.json')
    good('exact27PublicationFiles',len(manifest['files'])==27 and len({r['path'] for r in manifest['files']})==27)
    for row in manifest['files']:
        rel=pathlib.PurePosixPath(row['path']);p=PUB/pathlib.Path(row['path'])
        good('safePublicationPath:'+row['path'],not rel.is_absolute() and '..' not in rel.parts and p.resolve()==pathlib.Path(row['localFile']).resolve() and p.resolve().is_relative_to(PUB.resolve()) and not p.is_symlink())
        good('publicationSizeSHA256:'+row['path'],p.stat().st_size==row['bytes'] and sha(p)==row['sha256'])
        h=hashlib.sha1(b'blob '+str(p.stat().st_size).encode()+b'\0')
        with p.open('rb')as f:
            for block in iter(lambda:f.read(1048576),b''):h.update(block)
        good('publicationGitBlobSHA1:'+row['path'],h.hexdigest()==row['gitBlobSHA1'])
        if '.part-' in p.name:good('bounded384000Part:'+p.name,0<row['bytes']<=384000)
    files={p.relative_to(PUB).as_posix() for p in PUB.rglob('*') if p.is_file()}
    good('noUnlistedStagedFiles',files=={r['path']for r in manifest['files']})
    good('metadataIdentity',m['schema']=='rrp-render242-release-v1' and m['version']=='2.4.2' and m['versionCode']==96 and m['base']=={'name':'RUSSIA-RP-2.4.1.apk','sha256':'471fbe86c84b62900803c6c08592abeecb887a3cee6c06c6222172b3764cec66','bytes':374549657})
    good('actualBaseStillPinned',sha(WS/'outputs/RUSSIA-RP-2.4.1.apk')==m['base']['sha256'])
    template=(TOOLS/'reconstruct_release.py').read_text('utf8');frozen=(STAGE/'reconstruct.py').read_text('utf8')
    changes=[("EXPECTED_FULL_SHA256='PENDING_FROZEN_FULL_APK'",'EXPECTED_FULL_SHA256='+repr(EXPECTED['full'])),('EXPECTED_FULL_BYTES=0','EXPECTED_FULL_BYTES='+str(m['profiles']['full']['bytes'])),("EXPECTED_COMPAT_SHA256='PENDING_FROZEN_COMPAT_APK'",'EXPECTED_COMPAT_SHA256='+repr(EXPECTED['compat'])),('EXPECTED_COMPAT_BYTES=0','EXPECTED_COMPAT_BYTES='+str(m['profiles']['compat']['bytes'])),("EXPECTED_SOURCE_SHA256='PENDING_FROZEN_ENCRYPTED_SOURCE'",'EXPECTED_SOURCE_SHA256='+repr(backup['sha256'])),('EXPECTED_SOURCE_BYTES=0','EXPECTED_SOURCE_BYTES='+str(backup['bytes'])),("EXPECTED_QA_SHA256='PENDING_FROZEN_QA'",'EXPECTED_QA_SHA256='+repr(sha(STAGE/'qa.json'))),('EXPECTED_EVIDENCE={}','EXPECTED_EVIDENCE='+repr(dict(sorted((r['name'],r['reportSHA256'])for r in q['validations']))))]
    for old,new in changes:good('uniqueFreezeMarker:'+old.split('=')[0],template.count(old)==1);template=template.replace(old,new)
    good('exactlyEightFreezeSubstitutionsOnly',template==frozen and 'PENDING_FROZEN'not in frozen)
    v=load('independent_staged242_validator',STAGE/'reconstruct.py')
    v.payloads(m);good('actualFrozenPayloadInventoryValidation',True)
    native={n:{'sha256':r['sha256']} for n,r in m['profiles']['full']['modifiedEntries'].items() if n.endswith('.so')}
    v.validate_qa(m,native);good('actualFrozenSixSealQACheck',True)
    bad=copy.deepcopy(m);bad['profiles']['compat']['sha256']='0'*64;rejects('wrongProfileQABindingRejected',lambda:v.validate_qa(bad,native))
    badnative=copy.deepcopy(native);badnative[next(iter(badnative))]['sha256']='0'*64;rejects('wrongNativeQABindingRejected',lambda:v.validate_qa(m,badnative))
    good('sixCurrentEvidenceNames',set(v.EXPECTED_EVIDENCE)==EVIDENCE and {r['name']for r in q['validations']}==EVIDENCE)
    source_files={}
    def check_sources(value):
        if isinstance(value,dict):
            if isinstance(value.get('path'),str) and isinstance(value.get('sha256'),str) and value['path'].startswith('work/'):
                source_files[value['path']]=value['sha256']
            for key,child in value.items():
                if key.startswith('work/') and isinstance(child,str) and re.fullmatch('[0-9a-f]{64}',child):source_files[key]=child
                else:check_sources(child)
        elif isinstance(value,list):
            for child in value:check_sources(child)
    for row in q['validations']:
        name=row['name'];leaf=read(STAGE/name)
        good('exactCurrentSeal:'+name,sha(STAGE/name)==row['reportSHA256']==v.EXPECTED_EVIDENCE[name] and leaf['status']=='passed' and leaf['scope']==row['scope'] and leaf['limits']==row['limits'] and leaf['sourceBinding']==row['sourceBinding'] and leaf['artifactBinding']==row['artifactBinding'])
        good('sealMatchesOwnerQualification:'+name,sha(ROOT/'validation/qualification'/name)==row['reportSHA256'])
        check_sources(row['sourceBinding'])
    for path,pin in source_files.items():good('currentSealedSource:'+path,(WS/path).is_file() and sha(WS/path)==pin)
    app=read(STAGE/'apk242-update-independent-qualification.json')
    good('actualTwoStageAppGateOnly',app['verifiedChain']==['2.4.1','2.4.2 full'] and app['compatInstallationVerified']is False and app['measurements']['completedInstallStages']==2 and app['uncompletedAdditionalStages']==['2.4.2-compat','2.4.2 full repeat'])
    good('appNoGameNoProductionScope',q['appUpdate']==app['appUpdate'] and q['appUpdate']=={'passed':True,'sameAppUID':True,'preferencesPreserved':True,'forcedGameStart':False,'clientActivityStarted':False,'productionConnectionsAttempted':False})
    transport=read(TOOLS/'capsules/transport-report.json')
    concatenated={}
    for profile in ('full','compat'):
        row=m['profiles'][profile];build=read(ROOT/f'build/game/242-{profile}-build-report.json')
        good('explicitProfileArtifact:'+profile,row['sha256']==EXPECTED[profile]==build['apkSHA256'] and row['bytes']==build['apkBytes'] and row['modifiedEntries']==build['modifiedEntries'] and row['addedEntries']==build['addedEntries'])
        good('actualSignedArtifactStillPinned:'+profile,sha(WS/'outputs'/row['name'])==row['sha256'])
        ps=v.parts(m,row['compressed'],profile,v.MAX_FRAME_BYTES);h=hashlib.sha256();count=0
        for part in ps:
            with(STAGE/part['name']).open('rb')as f:
                for block in iter(lambda:f.read(1048576),b''):h.update(block);count+=len(block)
        t=transport[profile]
        good('exactStagedCapsuleAndPublisherRoundtrip:'+profile,(count,h.hexdigest())==(row['compressed']['bytes'],row['compressed']['sha256'])==(t['frameBytes'],t['frameSHA256']) and t['apkSHA256']==row['sha256'] and t['roundTripByteIdentical']is True and t['resignedDuringRecovery']is False and t['compressorArguments']==['-19','-T1','--long=29'])
        with(STAGE/ps[0]['name']).open('rb')as f:params=zstandard.get_frame_parameters(f.read(64))
        good('boundedZstdFrameHeader:'+profile,params.content_size==row['bytes'] and params.window_size<=512*1024**2)
        concatenated[profile]={'bytes':count,'sha256':h.hexdigest(),'parts':len(ps)}
    source=m['sourceBackup'];ps=v.parts(m,source,'source',v.MAX_SOURCE_BYTES);h=hashlib.sha256();count=0
    for part in ps:
        with(STAGE/part['name']).open('rb')as f:
            for block in iter(lambda:f.read(1048576),b''):h.update(block);count+=len(block)
    good('encryptedSourcePartsExact',(count,h.hexdigest())==(source['bytes'],source['sha256'])==(backup['bytes'],backup['sha256']))
    with(STAGE/ps[0]['name']).open('rb')as f:header=f.read(60)
    good('sourceAuthenticatedHeaderMetadata',header[:8]==b'RRPBK01\0' and struct.unpack_from('<Q',header,20)[0]==backup['plaintextBytes']==source['bytes']-76 and header[28:60].hex()==backup['plaintextSHA256'])
    good('sourceIndependentReceiptAndKeyExcluded',backup['roundTripVerified']is True and backup['independentDecryptionVerified']is True and backup['allMemberHashesVerified']is True and backup['privateKeyIncluded']is False and backup['keyUploaded']is False and backup['memberCount']==812 and backup['profileAPKSHA256']==EXPECTED)
    good('immutableCache23ReferenceOnly',m['resourceReference']==v.RESOURCE_REFERENCE and m['resourceReference']['release']=='russia-rp-v2.4.0' and m['resourceReference']['sha256']=='bcdd5d09c4e4916665bb486023d5605b775815df85197e007df11b5461215854' and 'resourcePack'not in m and not any(n.startswith('resource.part-') for n in m['payloads']))
    good('stagedWorkflowExactReviewedTemplate',sha(PUB/'.github/workflows/publish-render-242.yml')==sha(TOOLS/'publish.template.yml'))
    good('stagedDecryptHelperExactPinned',sha(STAGE/'decrypt_source_backup.cjs')=='033cc292d067cf159668aed94be6919f115c905108e898742cac69bd13c09fdd')
    derive=load('independent_final_derivation',ROOT/'prepare_release_tools.py')
    derive.write=lambda n,s:good('readonlyFinalGeneratorIdempotence:'+n,(TOOLS/n).read_text('utf8')==s)
    derive.main()
    report={'schema':'rrp-evening-staged-release-independent-review-v1','status':'passed','checks':len(checks),'checkNames':checks,'publicationFiles':27,'verifiedSeals':6,'verifiedCurrentSourceFiles':len(source_files),'sourceAPKSHA256':EXPECTED,'capsules':concatenated,'encryptedSource':{'bytes':count,'sha256':h.hexdigest(),'memberCount':812,'privateKeyIncluded':False},'sourceBinding':{p.relative_to(WS).as_posix():sha(p) for p in [pathlib.Path(__file__),TOOLS/'publication-manifest.json',TOOLS/'prepare_publication.py',TOOLS/'create_capsules.py',TOOLS/'reconstruct_release.py',TOOLS/'publish.template.yml',ROOT/'prepare_release_tools.py']},'artifactBinding':{'metadata':binding(STAGE/'metadata.json'),'frozenReconstruct':binding(STAGE/'reconstruct.py'),'qa':binding(STAGE/'qa.json'),'sourceReceipt':binding(STAGE/'source-backup.json')},'appUpdateScope':{'verifiedChain':app['verifiedChain'],'sameAppUID':True,'preferencesPreserved':True,'compatInstallationVerified':False,'forcedGameStart':False,'productionConnectionsAttempted':False},'scope':'Read-only staged transport/source/evidence/manifest review using bounded/streaming reads and the exact frozen validator. Both signed APKs were previously independently checked against baseline, official signatures and16KiB ZIP/ELF alignment; their current streamed hashes still match. No APK reconstruction/output, large dictionary buffer, signing, production calls, or frozen-stage mutation.','limits':['Actual end-to-end reconstruction is still pending on the GitHub Actions runner before draft release creation and publication; no local reconstructed APK was created.','Capsule bytes/headers and producer byte-identical RAM roundtrip receipt are verified here; this review does not itself decompress against the374MB raw-content dictionary.','Source GCM authentication/member hashes are bound to the publisher independent-decryption receipt; no private key was read by this reviewer.','Actual install gate covers2.4.1→2.4.2full only; additional compatibility/repeat installs were not run after the storage guard.','No live Game, physical ARM GPU, phone FPS or temperature verification.','Final remote Git source-head/tag binding and remote uploaded asset digests remain enforced by the reviewed workflow before publication.']}
    path=OUT/'staged-release-independent-review.json';path.write_text(json.dumps(report,indent=2)+'\n','utf8')
    prior=read(OUT/'release-helper-review.json');prior.setdefault('reviewHistory',[]).append({'sha256':'7072d13ebb36b5a8e68f95a7b7f317b142b82f768d3b61c2e9b9f7f7ca0935cb','stage':'Final full+compat actual APK/signature/alignment review61checks before staged transport preparation.'})
    prior['status']='passed-bounded-staged-review';prior['stagedReview']={**binding(path),'checks':len(checks),'actualEndToEndReconstructionOnGHAPending':True};prior['remaining']=['Actual end-to-end reconstruction and final Git source-head/tag/uploaded asset checks on GitHub Actions before publication.']
    prior['currentReleaseHelperSHA256']=report['sourceBinding'];(OUT/'release-helper-review.json').write_text(json.dumps(prior,indent=2)+'\n','utf8')
    print(json.dumps({'status':'passed','stagedChecks':len(checks),'sourceFiles':len(source_files),'reviewSHA256':sha(path),'combinedReviewSHA256':sha(OUT/'release-helper-review.json'),'actualEndToEndReconstructionOnGHAPending':True}))
if __name__=='__main__':main()
