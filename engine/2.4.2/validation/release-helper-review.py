"""Independent read-only release helper review with actual signed-compat checks."""
import argparse,builtins,copy,hashlib,importlib.util,io,json,pathlib,re,subprocess,sys,textwrap,types,urllib.request,urllib.error,zipfile
sys.dont_write_bytecode=True
OUT=pathlib.Path(__file__).resolve().parent;ROOT=OUT.parent;WS=ROOT.parents[1]
sys.path.insert(0,str(WS/'work/unified-launch-20261206/toolchain/python'))
sys.path.insert(0,str(WS/'work/unified-launch-20261206/client/backend'))
from axml import Manifest
def sha(path):return hashlib.sha256(path.read_bytes()).hexdigest()
def load(name,path):
    spec=importlib.util.spec_from_file_location(name,path);m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m);return m
def main():
    ap=argparse.ArgumentParser();ap.add_argument('--full-sha256');args=ap.parse_args()
    base=WS/'outputs/RUSSIA-RP-2.4.1.apk';target=WS/'outputs/RUSSIA-RP-2.4.2-compat.apk'
    v=load('independent_evening_validator',ROOT/'release-tools/reconstruct_release.py')
    compat=json.loads((ROOT/'build/game/242-compat-build-report.json').read_text('utf8'))
    assert sha(base)==v.BASE_SHA256=='471fbe86c84b62900803c6c08592abeecb887a3cee6c06c6222172b3764cec66' and base.stat().st_size==374549657
    assert sha(target)==compat['apkSHA256']=='d0d14738698147343513e7f7f7183db6df292034d0b0a0711bbe9abfe64fb3c3'
    checks=[]
    def good(name,ok):
        assert ok,name;checks.append({'check':name,'passed':True})
    def rejects(name,fn):
        try:fn()
        except (ValueError,KeyError,TypeError,AssertionError,RuntimeError,urllib.error.URLError):checks.append({'check':name,'passed':True,'rejected':True});return
        raise AssertionError('Expected rejection: '+name)
    result=v.validate_apk(base,target,{'profiles':{'compat':compat}},'compat');good('actualSignedCompatStrictPreservation',result['all15DEXPreserved'] and result['allCachePreserved'] and result['GameAndMultiplayerPreserved'] and not result['ownLibraries'])
    sdk=json.loads((WS/'work/unified-launch-20261206/toolchain/toolchain.json').read_text('utf8'))
    for label,apk in [('baseline241',base),('compat242',target)]:
        verified=subprocess.run([sdk['java'],'-jar',sdk['apksigner_jar'],'verify','--verbose','--print-certs',str(apk)],capture_output=True,text=True,creationflags=getattr(subprocess,'CREATE_NO_WINDOW',0))
        certs=re.findall(r'Signer #\d+ certificate SHA-256 digest: ([0-9a-f]{64})',verified.stdout.lower())
        # Match the case-folded tool output, allowing no second signing identity.
        if not certs:certs=re.findall(r'signer #\d+ certificate sha-256 digest: ([0-9a-f]{64})',verified.stdout.lower())
        good('independentOfficialV2SignatureAndSingleCertificate:'+label,verified.returncode==0 and certs==[v.CERT] and 'Verified using v2 scheme (APK Signature Scheme v2): true' in verified.stdout)
        aligned=subprocess.run([sdk['zipalign'],'-c','-P','16','4',str(apk)],capture_output=True,creationflags=getattr(subprocess,'CREATE_NO_WINDOW',0))
        good('independentOfficialZIPAlignment16KiB:'+label,aligned.returncode==0)
    with zipfile.ZipFile(base) as old,zipfile.ZipFile(target) as new:
        a=Manifest(old.read('AndroidManifest.xml'));b=Manifest(new.read('AndroidManifest.xml'))
        def attrs(m):return {x['name']:x['value'] for _,e in m.events() if e['tag']=='manifest' for x in e['attributes']}
        before,after=attrs(a),attrs(b)
        good('independentActualManifestIdentity',before['package']==after['package']=='com.russiarp.client' and before['versionName']=='2.4.1' and before['versionCode']==95 and after['versionName']=='2.4.2-compat' and after['versionCode']==96)
        def semantics(m):
            return [(e['tag'],sorted((x['namespace'] or '',x['name'],x['type'],('2.4.2-compat' if x['name']=='versionName' else 96 if x['name']=='versionCode' else x['value'])) for x in e['attributes'])) for _,e in m.events()]
        good('independentManifestComponentsPermissionsUnchanged',semantics(a)==semantics(b))
        for abi in ('armeabi-v7a','arm64-v8a'):
            for lib in ('libGame.so','libmultiplayer.so','librrprender.so','librrpshadows.so'):
                name=f'lib/{abi}/{lib}';good('compatByteExact241:'+name,old.read(name)==new.read(name))
        feature=json.loads(new.read('assets/render-upgrade-242/feature.json'))
        good('compatFeatureFallbackNoGameBridge',feature['profile']=='compat' and feature['nativeFallbackTo241'] is True and feature['skinnedMultiDirectionalEnabled'] is False and feature['gameBridgeInstalled'] is False and feature['physicalARMGameVerified'] is False)
    for member in ('classes15.dex','lib/arm64-v8a/libGame.so','lib/armeabi-v7a/librrprender.so'):
        r=copy.deepcopy(compat);r['modifiedEntries'][member]={'bytes':1,'sha256':'0'*64}
        rejects('unapprovedReplacement:'+member,lambda r=r:v.validate_apk(base,target,{'profiles':{'compat':r}},'compat'))
    r=copy.deepcopy(compat);r['modifiedEntries']={};rejects('missingManifestReplacement',lambda:v.validate_apk(base,target,{'profiles':{'compat':r}},'compat'))
    r=copy.deepcopy(compat);r['addedEntries']['assets/unified/target-manifest.json']={'bytes':1,'sha256':'0'*64};rejects('cacheManifestAdditionRejected',lambda:v.validate_apk(base,target,{'profiles':{'compat':r}},'compat'))
    r=copy.deepcopy(compat);r['modifiedEntries']['AndroidManifest.xml']['sha256']='0'*64;rejects('wrongReviewedManifestDigest',lambda:v.validate_apk(base,target,{'profiles':{'compat':r}},'compat'))
    row={'bytes':1,'sha256':'a'*64,'parts':[{'name':'source.part-000','bytes':1,'sha256':'b'*64}]};m={'payloads':{'source.part-000':{'bytes':1,'sha256':'b'*64}}}
    good('validBoundedMultipartDescriptor',len(v.parts(m,row,'source',v.MAX_SOURCE_BYTES))==1)
    for name,value in [('pathTraversal','../source.part-000'),('wrongSequence','source.part-001'),('absolutePath','C:/source.part-000')]:
        r=copy.deepcopy(row);r['parts'][0]['name']=value;rejects(name,lambda r=r:v.parts(m,r,'source',v.MAX_SOURCE_BYTES))
    r=copy.deepcopy(row);r['parts'][0]['bytes']=384001;r['bytes']=384001;rejects('oversizeTransportPart',lambda:v.parts(m,r,'source',v.MAX_SOURCE_BYTES))
    r=copy.deepcopy(row);r['parts'][0]['sha256']='c'*64;rejects('partNotBoundToPayloadInventory',lambda:v.parts(m,r,'source',v.MAX_SOURCE_BYTES))
    good('reservedWindowsAndTraversalLeavesRejected',not v.leaf('CON.txt') and not v.leaf('../metadata.json') and not v.leaf('/root/x') and not v.leaf('two/parts'))
    good('inactiveUnfrozenTemplateFailsClosed',not v.digest(v.EXPECTED_FULL_SHA256) and not v.digest(v.EXPECTED_SOURCE_SHA256) and v.EXPECTED_EVIDENCE=={})
    required={'prototype-independent-qualification.json','integration-independent-qualification.json','shadow-batch-independent-qualification.json','gradient-independent-qualification.json','apk242-update-independent-qualification.json','scene242-abi-independent-qualification.json'}
    prep=load('independent_evening_prepare',ROOT/'release-tools/prepare_publication.py')
    good('sixRequiredCurrentSeals',prep.REQUIRED_EVIDENCE==required)
    derive=load('independent_evening_derivation',ROOT/'prepare_release_tools.py')
    def assert_generated(name,text):good('readOnlyGeneratorIdempotence:'+name,(ROOT/'release-tools'/name).read_text('utf8')==text)
    derive.write=assert_generated
    derive.main() # Actual derivation; replacement writer only compares bytes.
    workflow=(ROOT/'release-tools/publish.template.yml').read_text('utf8')
    good('workflowPinnedBaselineAndActions',v.BASE_SHA256 in workflow and 'gh release download russia-rp-v2.4.1' in workflow and 'checkout@11bd71901bbe5b1630ceea73d27597364c9af683' in workflow and 'setup-python@a26af69be951a213d495a4c3e4e4022e16d87065' in workflow)
    good('draftVerifyAllAssetDigestsThenPublish',workflow.index('--draft --prerelease')<workflow.index("a.get('digest')")<workflow.index('--draft=false') and 'Release already exists; refusing to overwrite artifacts.' in workflow and '--force' not in workflow and '--clobber' not in workflow and 'cancel-in-progress: false' in workflow)
    # Execute exact workflow Python tag checks with fully mocked HTTP and fake
    # credentials. This process neither reads real GH tokens nor makes calls.
    preflight=textwrap.dedent(workflow[workflow.index('          import os,urllib.request,urllib.error'):workflow.index("          PY",workflow.index('          import os,urllib.request,urllib.error'))])
    resolution=textwrap.dedent(workflow[workflow.index('          import re,urllib.request'):workflow.index("          assets=release['assets'];",workflow.index('          import re,urllib.request'))])
    fakeos=types.SimpleNamespace(environ={'GITHUB_REPOSITORY':'fixture/repo','GITHUB_SHA':'a'*40,'GH_TOKEN':'PUBLIC_FIXTURE_ONLY'})
    realimport=builtins.__import__
    def fakeimport(name,*args,**kwargs):return fakeos if name=='os' else realimport(name,*args,**kwargs)
    def execute_http(code,resolver):
        realurlopen=urllib.request.urlopen
        def fakeurlopen(request,timeout=0):
            assert timeout==30 and request.full_url.startswith('https://api.github.com/repos/fixture/repo/')
            value=resolver(request.full_url.split('/fixture/repo/',1)[1])
            if isinstance(value,BaseException):raise value
            return io.StringIO(json.dumps(value))
        urllib.request.urlopen=fakeurlopen
        try:exec(compile(code,'<exact-workflow-tag-check>','exec'),{'os':fakeos,'json':json,'__builtins__':dict(vars(builtins),__import__=fakeimport)})
        finally:urllib.request.urlopen=realurlopen
    execute_http(preflight,lambda _:urllib.error.HTTPError('fixture',404,'missing',{},None));good('tagPreflightOnly404AllowsNewTag',True)
    for code in (200,403,500):
        resultvalue={} if code==200 else urllib.error.HTTPError('fixture',code,'fixture',{},None)
        rejects('tagPreflightRejectsHTTP'+str(code),lambda value=resultvalue:execute_http(preflight,lambda _:value))
    rejects('tagPreflightRejectsNetworkFailure',lambda:execute_http(preflight,lambda _:urllib.error.URLError('fixture offline')))
    execute_http(resolution,lambda _:{'object':{'type':'commit','sha':'a'*40}});good('tagResolveAcceptsExactLightweightCommit',True)
    execute_http(resolution,lambda path:{'object':{'type':'tag','sha':'b'*40}} if path.startswith('git/ref/') else {'object':{'type':'commit','sha':'a'*40}});good('tagResolveAcceptsBoundedAnnotation',True)
    rejects('tagResolveRejectsWrongCommit',lambda:execute_http(resolution,lambda _:{'object':{'type':'commit','sha':'c'*40}}))
    rejects('tagResolveRejectsCycle',lambda:execute_http(resolution,lambda _:{'object':{'type':'tag','sha':'b'*40}}))
    rejects('tagResolveRejectsUnsupportedType',lambda:execute_http(resolution,lambda _:{'object':{'type':'blob','sha':'b'*40}}))
    good('tagPOSTNeverOverwritesAndVerifyTagRequired','gh api --method POST "repos/$GITHUB_REPOSITORY/git/refs" -f ref=refs/tags/russia-rp-v2.4.2 -f "sha=$GITHUB_SHA"' in workflow and 'gh release create --verify-tag russia-rp-v2.4.2' in workflow and workflow.index('--method POST')<workflow.index('gh release create --verify-tag')<workflow.index("obj=api('git/ref/tags/")<workflow.index('--draft=false'))
    good('noResourceRepublish',"'resourcePack'not in m" in (ROOT/'release-tools/reconstruct_release.py').read_text('utf8') and "'resourceReference':validator.RESOURCE_REFERENCE" in (ROOT/'release-tools/prepare_publication.py').read_text('utf8'))
    full_result=None
    if args.full_sha256:
        good('reviewedFullHashIsExplicitDigest',bool(re.fullmatch('[0-9a-f]{64}',args.full_sha256)))
        fr=ROOT/'build/game/242-full-build-report.json';f=json.loads(fr.read_text('utf8'));apk=WS/'outputs/RUSSIA-RP-2.4.2.apk'
        good('actualFullMatchesExplicitReviewedHash',sha(apk)==f['apkSHA256']==args.full_sha256 and apk.stat().st_size==f['apkBytes'])
        full_result=v.validate_apk(base,apk,{'profiles':{'full':f}},'full')
        good('actualFullStrictPreservationAndOnlyTwoSceneLibraries',full_result['all15DEXPreserved'] and full_result['allCachePreserved'] and full_result['GameAndMultiplayerPreserved'] and len(full_result['ownLibraries'])==2)
        for extra in ('classes15.dex','lib/arm64-v8a/librrprender.so'):
            bad=copy.deepcopy(f);bad['modifiedEntries'][extra]={'bytes':1,'sha256':'0'*64}
            rejects('fullRejectsUnapprovedReplacement:'+extra,lambda bad=bad:v.validate_apk(base,apk,{'profiles':{'full':bad}},'full'))
        bad=copy.deepcopy(f);bad['modifiedEntries'].pop('lib/armeabi-v7a/librrpshadows.so')
        rejects('fullRejectsMissingSceneABI',lambda:v.validate_apk(base,apk,{'profiles':{'full':bad}},'full'))
        verified=subprocess.run([sdk['java'],'-jar',sdk['apksigner_jar'],'verify','--verbose','--print-certs',str(apk)],capture_output=True,text=True,creationflags=getattr(subprocess,'CREATE_NO_WINDOW',0))
        certs=re.findall(r'signer #\d+ certificate sha-256 digest: ([0-9a-f]{64})',verified.stdout.lower())
        good('independentOfficialFullV2SignatureAndSingleCertificate',verified.returncode==0 and certs==[v.CERT] and 'Verified using v2 scheme (APK Signature Scheme v2): true' in verified.stdout)
        aligned=subprocess.run([sdk['zipalign'],'-c','-P','16','4',str(apk)],capture_output=True,creationflags=getattr(subprocess,'CREATE_NO_WINDOW',0))
        good('independentOfficialFullZIPAlignment16KiB',aligned.returncode==0)
        with zipfile.ZipFile(apk)as z:
            full_manifest=Manifest(z.read('AndroidManifest.xml'));ma={x['name']:x['value'] for _,e in full_manifest.events() if e['tag']=='manifest' for x in e['attributes']}
            good('actualFullManifestVersionCode96',ma['package']=='com.russiarp.client' and ma['versionName']=='2.4.2' and ma['versionCode']==96)
            good('independentFullManifestComponentsPermissionsUnchanged',semantics(a)==semantics(full_manifest))
            arm32=z.read('lib/armeabi-v7a/librrpshadows.so')
            rejects('wrongSceneABIRejectedWithoutAPKMutation',lambda:v.own_elf(arm32,'arm64-v8a','scene'))
            rejects('sceneCannotReplaceSixExportRendererContract',lambda:v.own_elf(arm32,'armeabi-v7a','renderer'))
        full_result={'sha256':sha(apk),'bytes':apk.stat().st_size,'strictResult':full_result}
    files=[ROOT/'release-tools'/p for p in ('reconstruct_release.py','prepare_publication.py','create_capsules.py','publish.template.yml')]+[ROOT/'prepare_release_tools.py',ROOT/'build_apk.py',ROOT/'build/game/242-compat-build-report.json',ROOT/'backup-tools/decrypt_source_backup.cjs',ROOT/'backup-tools/encrypt_source_backup.cjs',pathlib.Path(__file__)]
    if full_result:files.extend([ROOT/'build/game/242-full-build-report.json',ROOT/'build/scene-build-report.json'])
    findings=[]
    if 'refs/tags/russia-rp-v2.4.2' not in workflow and 'git/ref/tags/russia-rp-v2.4.2' not in workflow:
        findings.append({'severity':'medium','id':'tag-source-binding','status':'open','detail':'Workflow rejects an existing release but does not reject a preexisting bare tag or resolve the final tag commit. --target controls automatic tag creation; release.target_commitish does not independently prove tag→GITHUB_SHA. Add a fail-closed tag preflight and final tag dereference, without force/update. No actual preexisting tag was asserted or read by this review.','source':'https://cli.github.com/manual/gh_release_create'})
    review={'schema':'rrp-evening-release-helper-independent-review-v1','status':'pending-full-artifact-and-final-staging','reviewHistory':[{'sha256':'349fc1d4f5661c5517460e47d2ed923466b967822189e42a6981319efaecbbc4','stage':'Initial real compatibility APK/template review:29 checks; before tag binding finding.'},{'sha256':'6bd90184473c41c08915d4c62afd2403a04d302025542039fb216e7f54d6d111','stage':'Same compatibility checks; tag-source-binding finding open.'}],'resolvedFindings':[{'id':'tag-source-binding','resolution':'Owner added fail-closed authenticated preflight, POST-only new lightweight tag, --verify-tag and bounded post-draft commit resolution. Exact workflow code passes mocked HTTP failure/identity/cycle tests.','workflowSHA256':sha(ROOT/'release-tools/publish.template.yml')}],'reviewChecksPassed':len(checks),'checks':checks,'sources':{p.relative_to(WS).as_posix():sha(p) for p in files},'actualCompat':{'sha256':sha(target),'bytes':target.stat().st_size,'strictResult':result},'baseline':{'sha256':sha(base),'bytes':base.stat().st_size,'versionCode':95},'targetVersionCode':96,'requiredSeals':sorted(required),'findings':findings,'nonblockingNotes':[{'severity':'low','detail':'Build receipt field all14OtherDEXPreserved is inherited wording; actual validator and byte comparison prove all15 DEX preserved. No DEX changed.'}],'scope':'Read-only source/workflow/capsule contracts and actual signed compatibility APK validation with synthetic descriptor rejection cases. No helper/runtime/APK edits, publication, signing, production calls, or secret reads.','remaining':['Actual final full APK and exact signed hash/signature review.','Exact zstd full/compat capsule roundtrip and actual staged reconstruction after source/QA freeze.','All five final current source/artifact-bound seals, APK update and ABI tests.'],'limits':['No live Game or physical phone verification.','Template source/QA/full pins intentionally remain PENDING until owner freezes final evidence.','Cipher authentication requires the separately bound independent-decryption receipt; reconstruction does not contain a key.']}
    review['actualFull']=full_result
    review['remaining'][-1]='All six final current source/artifact-bound seals, APK update and ABI tests.'
    if full_result:review['status']='pending-final-capsules-and-staging';review['remaining'].pop(0)
    (OUT/'release-helper-review.json').write_text(json.dumps(review,indent=2)+'\n','utf8')
    print(json.dumps({'status':review['status'],'checks':len(checks),'compatSHA256':sha(target),'reviewSHA256':sha(OUT/'release-helper-review.json')}))
if __name__=='__main__':main()
