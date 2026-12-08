"""Independent read-only release helper review with actual signed-compat checks."""
import copy,hashlib,importlib.util,json,pathlib,sys,zipfile
sys.dont_write_bytecode=True
OUT=pathlib.Path(__file__).resolve().parent;ROOT=OUT.parent;WS=ROOT.parents[1]
sys.path.insert(0,str(WS/'work/unified-launch-20261206/toolchain/python'))
sys.path.insert(0,str(WS/'work/unified-launch-20261206/client/backend'))
from axml import Manifest
def sha(path):return hashlib.sha256(path.read_bytes()).hexdigest()
def load(name,path):
    spec=importlib.util.spec_from_file_location(name,path);m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m);return m
def main():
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
        except (ValueError,KeyError,TypeError):checks.append({'check':name,'passed':True,'rejected':True});return
        raise AssertionError('Expected rejection: '+name)
    result=v.validate_apk(base,target,{'profiles':{'compat':compat}},'compat');good('actualSignedCompatStrictPreservation',result['all15DEXPreserved'] and result['allCachePreserved'] and result['GameAndMultiplayerPreserved'] and not result['ownLibraries'])
    with zipfile.ZipFile(base) as old,zipfile.ZipFile(target) as new:
        a=Manifest(old.read('AndroidManifest.xml'));b=Manifest(new.read('AndroidManifest.xml'))
        def attrs(m):return {x['name']:x['value'] for _,e in m.events() if e['tag']=='manifest' for x in e['attributes']}
        before,after=attrs(a),attrs(b)
        good('independentActualManifestIdentity',before['package']==after['package']=='com.russiarp.client' and before['versionName']=='2.4.1' and before['versionCode']==95 and after['versionName']=='2.4.2-compat' and after['versionCode']==96)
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
    required={'prototype-independent-qualification.json','integration-independent-qualification.json','shadow-batch-independent-qualification.json','apk242-update-independent-qualification.json','scene242-abi-independent-qualification.json'}
    prep=load('independent_evening_prepare',ROOT/'release-tools/prepare_publication.py')
    good('fiveRequiredCurrentSeals',prep.REQUIRED_EVIDENCE==required)
    workflow=(ROOT/'release-tools/publish.template.yml').read_text('utf8')
    good('workflowPinnedBaselineAndActions',v.BASE_SHA256 in workflow and 'gh release download russia-rp-v2.4.1' in workflow and 'checkout@11bd71901bbe5b1630ceea73d27597364c9af683' in workflow and 'setup-python@a26af69be951a213d495a4c3e4e4022e16d87065' in workflow)
    good('draftVerifyAllAssetDigestsThenPublish',workflow.index('--draft --prerelease')<workflow.index("a.get('digest')")<workflow.index('--draft=false') and 'Release already exists; refusing to overwrite artifacts.' in workflow and '--force' not in workflow and '--clobber' not in workflow and 'cancel-in-progress: false' in workflow)
    good('noResourceRepublish',"'resourcePack'not in m" in (ROOT/'release-tools/reconstruct_release.py').read_text('utf8') and "'resourceReference':validator.RESOURCE_REFERENCE" in (ROOT/'release-tools/prepare_publication.py').read_text('utf8'))
    files=[ROOT/'release-tools'/p for p in ('reconstruct_release.py','prepare_publication.py','create_capsules.py','publish.template.yml')]+[ROOT/'prepare_release_tools.py',ROOT/'build_apk.py',ROOT/'build/game/242-compat-build-report.json',pathlib.Path(__file__)]
    review={'schema':'rrp-evening-release-helper-independent-review-v1','status':'pending-full-artifact-and-final-staging','reviewChecksPassed':len(checks),'checks':checks,'sources':{p.relative_to(WS).as_posix():sha(p) for p in files},'actualCompat':{'sha256':sha(target),'bytes':target.stat().st_size,'strictResult':result},'baseline':{'sha256':sha(base),'bytes':base.stat().st_size,'versionCode':95},'targetVersionCode':96,'requiredSeals':sorted(required),'findings':[],'nonblockingNotes':[{'severity':'low','detail':'Build receipt field all14OtherDEXPreserved is inherited wording; actual validator and byte comparison prove all15 DEX preserved. No DEX changed.'}],'scope':'Read-only source/workflow/capsule contracts and actual signed compatibility APK validation with synthetic descriptor rejection cases. No helper/runtime/APK edits, publication, signing, production calls, or secret reads.','remaining':['Actual final full APK and exact signed hash/signature review.','Exact zstd full/compat capsule roundtrip and actual staged reconstruction after source/QA freeze.','All five final current source/artifact-bound seals, APK update and ABI tests.'],'limits':['No live Game or physical phone verification.','Template source/QA/full pins intentionally remain PENDING until owner freezes final evidence.','Cipher authentication requires the separately bound independent-decryption receipt; reconstruction does not contain a key.']}
    (OUT/'release-helper-review.json').write_text(json.dumps(review,indent=2)+'\n','utf8')
    print(json.dumps({'status':review['status'],'checks':len(checks),'compatSHA256':sha(target),'reviewSHA256':sha(OUT/'release-helper-review.json')}))
if __name__=='__main__':main()
