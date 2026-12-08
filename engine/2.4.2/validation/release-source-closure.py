"""Exact release-commit/source/AEAD archive closure, no plaintext extraction."""
import hashlib,io,json,os,pathlib,re,struct,sys,zipfile
sys.dont_write_bytecode=True
from cryptography.hazmat.primitives.ciphers.aead import AESGCM
OUT=pathlib.Path(__file__).resolve().parent;ROOT=OUT.parent;WS=ROOT.parents[1]
COMMIT='39805899e135743141d53a7f87a3a80d71cfdeb3'
CIPHER='33c10c9060eee317bddeaa888260ab29f34ca892d397d6aa1832e18b215ed76d'
APKS={'full':'bfa73b587658a8cba06c7b3a04941eb5733e013d3c426555ac14fe9a4ff7770f','compat':'d0d14738698147343513e7f7f7183db6df292034d0b0a0711bbe9abfe64fb3c3'}
def bh(b):return hashlib.sha256(b).hexdigest()
def stream_sha(f):
    h=hashlib.sha256()
    for b in iter(lambda:f.read(1048576),b''):h.update(b)
    return h.hexdigest()
def sha(p):
    with p.open('rb') as f:return stream_sha(f)
def read(p):return json.loads(p.read_text('utf8'))
def binding(p):return {'path':p.relative_to(WS).as_posix(),'bytes':p.stat().st_size,'sha256':sha(p)}
def main():
    if os.name=='nt' and sys.stdin.isatty():
        import ctypes,msvcrt
        kernel=ctypes.WinDLL('kernel32',use_last_error=True);handle=msvcrt.get_osfhandle(sys.stdin.fileno());mode=ctypes.c_uint()
        if not kernel.GetConsoleMode(ctypes.c_void_p(handle),ctypes.byref(mode)):raise RuntimeError('Cannot establish non-echo console input')
        if not kernel.SetConsoleMode(ctypes.c_void_p(handle),mode.value&~4):raise RuntimeError('Cannot disable input echo')
    print('READY_FOR_PUBLIC_GITHUB_INPUT',flush=True)
    pieces=[]
    for line in sys.stdin:
        record=json.loads(line)
        if record['type']=='end':break
        if record['type']!='chunk' or len(record['text'])>1024:raise ValueError('Bounded input protocol')
        pieces.append(record['text'])
    data=json.loads(''.join(pieces));del pieces;checks=[]
    def good(name,ok):
        if not ok:raise AssertionError(name)
        checks.append(name)
    meta=data['metadata'];run=meta['run'];release=meta['release'];tag=meta['tag'];jobs=meta['jobs']['jobs']
    good('actualGHAExactCommitSuccess',run['id']==48101849828 and run['head_sha']==COMMIT and run['status']=='completed' and run['conclusion']=='success')
    good('actualPublicReleaseAndExactTag',release['id']==473988575 and release['draft']is False and release['prerelease']is True and release['tag_name']=='russia-rp-v2.4.2' and tag['object']=={'sha':COMMIT,'type':'commit','url':'https://api.github.com/repos/kennethlaffelay-art/RUSSIA-RP/git/commits/'+COMMIT})
    good('actual18UploadedAssetMetadata',len(release['assets'])==18 and len({r['name']for r in release['assets']})==18 and all(r['state']=='uploaded' and re.fullmatch('sha256:[0-9a-f]{64}',r['digest']) for r in release['assets']))
    job=next(j for j in jobs if j['id']==147602987147);good('actualPublishJobSuccess',job['run_id']==run['id'] and job['conclusion']=='success')
    completed={s['number']:s for s in job['steps']}
    for n,name in [(6,'Reconstruct and verify both exact reviewed signed APKs'),(7,'Stage reviewed draft without overwriting existing releases'),(8,'Verify every uploaded draft asset against local reconstructed bytes'),(9,'Publish the completely verified prerelease')]:good('actualSuccessfulWorkflowStep:'+str(n),completed[n]['name']==name and completed[n]['conclusion']=='success')
    logs=data['decodedJobLogs'];rows=[]
    for line in logs.splitlines():
        at=line.find('{"version": "2.4.2"')
        if at>=0:
            try:rows.append(json.loads(line[at:]))
            except json.JSONDecodeError:pass
    good('oneActualReconstructionResultInLogs',len(rows)==1);result=rows[0]
    for profile,pin in APKS.items():
        r=result['profiles'][profile]
        good('actualGHAReconstructedSignedArtifact:'+profile,r['apkSHA256']==pin and r['signatureV2Verified']is True and r['certificateSHA256']=='464b211cf1e45291464d5cc8454a0e322e615b62744c47bf2a6cf533aa362939' and r['all15DEXPreserved']is True and r['allCachePreserved']is True and r['GameAndMultiplayerPreserved']is True)
    good('actualGHAEncryptedSourceReassembled',result['sourceBackup']['sha256']==CIPHER and result['sourceBackup']['privateKeyIncluded']is False and result['resigned']is False and result['gameBridgeInstalled']is False)
    good('actualDraftDigestVerificationLog',any(re.match(r'^\S+Z Verified every draft asset name, byte count and GitHub SHA256 digest\.$',l)for l in logs.splitlines()))
    build=read(ROOT/'build/scene-build-report.json');active=build['sourceSHA256'];good('all34ActiveBuildInputs',len(active)==34)
    git={row['path']:row for row in data['blobs']}
    for row in data['blobs']:
        raw=row['content'].encode('utf8');entry=row['entry'];gitsha=hashlib.sha1(b'blob '+str(len(raw)).encode()+b'\0'+raw).hexdigest()
        good('exactGitBlobBytes:'+row['path'],len(raw)==entry['size'] and gitsha==entry['sha']);row['bytes']=raw
    extra={'engine/2.4.2/build/scene-build-report.json':ROOT/'build/scene-build-report.json','.github/workflows/publish-render-242.yml':ROOT/'release-tools/publish.template.yml','release/2.4.2/reconstruct.py':ROOT/'release-tools/publication/release/2.4.2/reconstruct.py','release/2.4.2/metadata.json':ROOT/'release-tools/publication/release/2.4.2/metadata.json'}
    for name,p in extra.items():good('exactGitPublishedBuildWorkflowHelper:'+name,bh(git[name]['bytes'])==sha(p))
    good('executedWorkflowContainsExactTagAndDraftGates',b'--verify-tag' in git['.github/workflows/publish-render-242.yml']['bytes'] and b'git/ref/tags/russia-rp-v2.4.2' in git['.github/workflows/publish-render-242.yml']['bytes'] and b"a.get('digest')" in git['.github/workflows/publish-render-242.yml']['bytes'])
    cipher=ROOT/'backup/engine-242-candidate-20261208T155725Z.zip.enc';receipt=read(pathlib.Path(str(cipher)+'.json'))
    good('exactLocalEncryptedSnapshot',sha(cipher)==CIPHER==receipt['sha256'] and cipher.stat().st_size==receipt['bytes']==2545296)
    good('boundedEncryptedInput',cipher.stat().st_size<8*1024**2)
    encrypted=cipher.read_bytes();header=encrypted[:60]
    keypath=pathlib.Path.home()/'.codex/private/russia-rp-unified/renderer-source-aes256.key'
    good('privateKeyReadHasExact32ByteShape',keypath.stat().st_size==32)
    key=keypath.read_bytes()
    plain=AESGCM(key).decrypt(header[8:20],encrypted[60:],header)
    del key
    good('AEADAuthenticatedPlaintextHashAndSize',header[:8]==b'RRPBK01\0' and len(plain)==struct.unpack_from('<Q',header,20)[0]==receipt['plaintextBytes'] and bh(plain)==header[28:60].hex()==receipt['plaintextSHA256'])
    archive=zipfile.ZipFile(io.BytesIO(plain));names=archive.namelist();good('exact812MemberZIPNoDuplicatesCRC',len(names)==len(set(names))==receipt['memberCount']==812 and archive.testzip()is None)
    recovery=json.loads(archive.read('RECOVERY-MANIFEST.json'));members={'work/engine-evening-20261208/'+r['path']:r for r in recovery['members']}
    good('archiveManifestInventoryAndNoKeyClaim',set(members)==set(names)-{'RECOVERY-MANIFEST.json'} and recovery['noSigningKeyOrMasterAESKeyIncluded']is True and recovery['secretCanaryPassed']is True)
    for name,row in members.items():
        p=pathlib.PurePosixPath(name)
        good('boundedArchiveMember:'+name,not p.is_absolute() and '..'not in p.parts and archive.getinfo(name).file_size==row['bytes'] and row['bytes']<32*1024**2)
        with archive.open(name)as f:good('archiveManifestSHA256:'+name,stream_sha(f)==row['sha256'])
    matrix=[]
    for rel,pin in active.items():
        name='engine/2.4.2/'+rel;arch='work/engine-evening-20261208/'+rel
        good('activeInputLocalGitArchiveReport:'+rel,bh(git[name]['bytes'])==sha(ROOT/rel)==members[arch]['sha256']==pin)
        with archive.open(arch)as f:good('activeInputArchiveBytes:'+rel,stream_sha(f)==pin)
        matrix.append({'path':rel,'sha256':pin,'gitPath':name,'gitBlobSHA1':git[name]['entry']['sha'],'archiveMember':arch,'allFourMatch':True})
    runtime=[]
    with zipfile.ZipFile(WS/'outputs/RUSSIA-RP-2.4.2.apk')as apk:
        for abi in ('armeabi-v7a','arm64-v8a'):
            row=build['artifacts'][abi];arch='work/engine-evening-20261208/'+row['file'];entry=f'lib/{abi}/librrpshadows.so'
            with apk.open(entry)as f:apksha=stream_sha(f)
            with archive.open(arch)as f:archivesha=stream_sha(f)
            good('runtimeNativeArchiveAPKBuildReport:'+abi,apksha==archivesha==sha(ROOT/row['file'])==row['sha256'] and archive.getinfo(arch).file_size==row['bytes']==apk.getinfo(entry).file_size)
            runtime.append({'ABI':abi,'sha256':apksha,'bytes':row['bytes'],'archiveMember':arch,'APKEntry':entry,'archiveAPKLocalAndBuildReportMatch':True})
    publicpath=OUT/'public242/public242-independent-review.json';public=read(publicpath)
    good('separate18AssetPublicStreamingReceipt',public['status']=='passed' and public['releaseID']==release['id'] and public['actualTagResolveCommit']==COMMIT and public['passedAssets']==18 and public['workflow']['conclusion']=='success')
    report={'schema':'rrp-evening-release-source-closure-v1','status':'passed','checks':len(checks),'releaseCommit':COMMIT,'repository':'kennethlaffelay-art/RUSSIA-RP','release':{'id':release['id'],'url':release['html_url'],'draft':False,'assets':18,'actualTagCommit':tag['object']['sha']},'actualGHA':{'runID':run['id'],'jobID':job['id'],'headCommit':run['head_sha'],'conclusion':'success','URL':run['html_url'],'reconstructionStepPassed':True,'draftDigestAndTagVerificationPassed':True,'publishStepPassed':True,'decodedJobLogSHA256':bh(logs.encode('utf8')),'reconstructionResult':result},'activeInputs':matrix,'activeInputCount':len(matrix),'activeCppHCount':sum(r['path'].endswith(('.cpp','.h'))for r in matrix),'nativeRuntime':runtime,'encryptedSnapshot':{'sha256':CIPHER,'bytes':len(encrypted),'plaintextSHA256':bh(plain),'plaintextBytes':len(plain),'members':812,'allMemberHashesAndCRCVerified':True,'AESGCMAuthenticationVerified':True,'privateKeyPrinted':False,'plaintextFileCreated':False,'extractedFiles':0},'evidence':{'sourceBuildReport':binding(ROOT/'build/scene-build-report.json'),'executedWorkflowGitBlobSHA1':git['.github/workflows/publish-render-242.yml']['entry']['sha'],'frozenReconstructGitBlobSHA1':git['release/2.4.2/reconstruct.py']['entry']['sha'],'separatePublicStreamingReceipt':binding(publicpath),'closureScript':binding(pathlib.Path(__file__))},'scope':'Actual successful GitHub Actions reconstruction/draft-digest/tag/publication closure, exact34 active build input bytes compared across release-commit Git blobs, current local sources, build digest map and authenticated812-member encrypted snapshot; two runtime ARM libraries compared across archive, current build report and signed APK entries. Source blobs arrived in memory through the GitHub connector, and local ZIP stayed in RAM; no extraction or new plaintext/archive/APK output.','limits':['This verifies immutable source/artifact/publication identity at the observed release commit, not a physical phone, live Game frame, mobile GPU performance or temperature.','Compatibility installation remains unverified; actual update preservation coverage is2.4.1→2.4.2full only.','No duplicate large APK downloads were performed; separate peer report covers streaming all18 public asset bodies.','No private AES key was printed, uploaded or included in this report; only its authorized32-byte local read was used for AEAD verification.']}
    out=OUT/'release-source-closure.json';out.write_text(json.dumps(report,indent=2)+'\n','utf8')
    previous=read(OUT/'release-helper-review.json');history=previous.setdefault('reviewHistory',[]);history.append({'sha256':sha(OUT/'release-helper-review.json'),'stage':'Passed bounded staged review with actual GHA reconstruction still pending.'})
    previous['status']='passed-published-release-closed';previous['actualEndToEndReconstructionOnGHAPending']=False;previous['remaining']=[];previous['releaseSourceClosure']=binding(out);previous['actualGHA']=report['actualGHA'];previous['publishedRelease']=report['release'];previous['limits'].append('Actual Game/physical phone/mobile FPS remain unverified; actual app update coverage is241→242full only.');(OUT/'release-helper-review.json').write_text(json.dumps(previous,indent=2)+'\n','utf8')
    print(json.dumps({'status':'passed','checks':len(checks),'activeInputs':len(matrix),'cppH':report['activeCppHCount'],'ARMRuntimeLibraries':2,'archiveMembers':812,'closureSHA256':sha(out),'finalReviewSHA256':sha(OUT/'release-helper-review.json'),'plaintextFilesCreated':0,'largeAPKDownloadsRepeated':False}))
if __name__=='__main__':main()
