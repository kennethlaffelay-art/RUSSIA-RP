"""Recover the exact signed native-renderer preview and independent GL lab."""
import hashlib,json,pathlib,re,struct,subprocess,sys,zipfile
import zstandard
HERE=pathlib.Path(__file__).resolve().parent
def sha(path):return hashlib.sha256(path.read_bytes()).hexdigest()
def stream_decode(frame,out,expected,dictionary=None):
    decoder=zstandard.ZstdDecompressor(dict_data=dictionary,max_window_size=2**29)
    size=0
    with frame.open('rb') as raw,decoder.stream_reader(raw) as stream,out.open('wb') as dest:
        while block:=stream.read(1024*1024):
            size+=len(block)
            if size>expected['bytes']:raise ValueError('Oversized reconstructed artifact')
            dest.write(block)
    if size!=expected['bytes'] or sha(out)!=expected['sha256']:raise ValueError('Signed artifact reconstruction mismatch')
def main():
    if zstandard.__version__!='0.25.0':raise ValueError('Pinned decoder required')
    m=json.loads((HERE/'metadata.json').read_text('utf8'))
    if m['version']!='2.1.0' or m['versionCode']!=88 or m['package']!='com.russiarp.client':raise ValueError('Unexpected renderer release identity')
    work=pathlib.Path(sys.argv[1]).resolve();work.mkdir(parents=True,exist_ok=True)
    sys.path.insert(0,str(pathlib.Path.cwd()/'android/russia-rp/unified-2.0.1/cache'))
    from download_pinned import download
    base=download(m['base']['url'],m['base']['bytes'],m['base']['sha256'],'base-2.0.6.apk',work)
    for name,row in m['payloads'].items():
        path=HERE/name
        if path.stat().st_size!=row['bytes'] or sha(path)!=row['sha256']:raise ValueError('Release payload differs: '+name)
    v=json.loads((HERE/'verification.json').read_text('utf8'));qa=v['gpu'];smoke=v['gameInstallSmoke']
    ui=v['launcher206']
    if ui['gameAPK_SHA256']!=m['game']['sha256'] or ui['baseAPK_SHA256']!=m['base']['sha256'] or ui['versionCode']!=88 or ui['all206AssetsBytePreserved'] is not True:raise ValueError('Latest launcher preservation proof missing')
    if v['gameAPK_SHA256']!=m['game']['sha256'] or v['labAPK_SHA256']!=m['lab']['sha256'] or v['signatureV2Verified'] is not True:raise ValueError('Verification artifact identity mismatch')
    if qa['status']!='passed' or qa['gameAPK_SHA256']!=m['game']['sha256'] or qa['labAPK_SHA256']!=m['lab']['sha256'] or qa['nativeSourceSHA256']!=m['nativeSourceSHA256']:raise ValueError('Final GPU QA does not identify this build')
    if smoke['status']!='passed' or smoke['gameAPK_SHA256']!=m['game']['sha256']:raise ValueError('Game install smoke mismatch')
    if len(qa['runs'])!=2 or {r['glesRequested'] for r in qa['runs']}!={2,3}:raise ValueError('Both GLES profiles required')
    for r in qa['runs']:
        name='qa-gles'+str(r['glesRequested'])+'.json'
        if r['publicReportFile']!=name or sha(HERE/name)!=r['reportSHA256']:raise ValueError('Strict report hash differs')
        raw=json.loads((HERE/name).read_text('utf8'));major=re.match(r'^OpenGL ES(?:-CM)?\s+(\d+)',raw['actualGLVersion'])
        if r['passed'] is not True or r['failed'] or raw['passed'] is not True or raw['failures'] or raw.get('strictVerification') is not True or raw.get('observerProbeEnabled',True) or raw.get('presentationProbeEnabled',False):raise ValueError('Failed or diagnostic evidence cannot be published as passed')
        if not major or int(major[1])!=r['glesRequested'] or raw['requestedGLES']!=r['glesRequested'] or raw['actualGLVersion']!=r['actualGLVersion']:raise ValueError('Strict actual GLES identity differs')
        if raw['assertions']!=r['assertions'] or len(raw['checks'])!=raw['assertions'] or not all(c['pass'] is True for c in raw['checks']):raise ValueError('Strict assertion count mismatch')
        if raw['contextsCreated']<2 or not raw['resizeObserved'] or len(raw['distinctContextChurn'])<18:raise ValueError('Required lifecycle scenarios missing')
    game=work/m['game']['name'];lab=work/m['lab']['name']
    dictionary=zstandard.ZstdCompressionDict(base.read_bytes(),dict_type=zstandard.DICT_TYPE_RAWCONTENT)
    stream_decode(HERE/'game.zst',game,m['game'],dictionary)
    stream_decode(HERE/'lab.zst',lab,m['lab'])
    ignored=lambda n:n in ('AndroidManifest.xml','classes15.dex') or bool(re.fullmatch(r'META-INF/(MANIFEST\.MF|[^/]+\.(RSA|DSA|EC|SF))',n,re.I))
    with zipfile.ZipFile(base) as old,zipfile.ZipFile(game) as new:
        if new.testzip() or len(set(new.namelist()))!=len(new.namelist()):raise ValueError('Preview ZIP integrity failed')
        old_names={n for n in old.namelist() if not ignored(n)}
        new_names={n for n in new.namelist() if not ignored(n)}
        if new_names-old_names!=set(m['addedEntries']) or old_names-new_names:raise ValueError('Unreviewed preview entry change')
        for name in old_names:
            if old.read(name)!=new.read(name):raise ValueError('Preserved game component changed: '+name)
        for name,row in m['addedEntries'].items():
            raw=new.read(name)
            if len(raw)!=row['bytes'] or hashlib.sha256(raw).hexdigest()!=row['sha256']:raise ValueError('Added component mismatch')
            if name.startswith('lib/'):
                abi=name.split('/')[1];machine=struct.unpack_from('<H',raw,18)[0]
                if (abi,machine) not in (('armeabi-v7a',40),('arm64-v8a',183)):raise ValueError('Invalid production renderer ABI')
                if row['sha256']!=m['nativeLibraries'][abi]['sha256'] or row['bytes']!=m['nativeLibraries'][abi]['bytes']:raise ValueError('Game native library differs from tested Lab build')
        if any(n.startswith('lib/x86') for n in new.namelist()):raise ValueError('Lab architecture leaked into game')
    with zipfile.ZipFile(lab) as z:
        if z.testzip():raise ValueError('Lab ZIP integrity failed')
        for abi,row in m['nativeLibraries'].items():
            raw=z.read('lib/'+abi+'/librrprender.so')
            if hashlib.sha256(raw).hexdigest()!=row['sha256']:raise ValueError('Lab native library mismatch')
    sdk=download(m['tools']['url'],m['tools']['bytes'],m['tools']['sha1'],'build-tools.zip',work,algorithm='sha1')
    with zipfile.ZipFile(sdk) as z:
        names=[n for n in z.namelist() if n.endswith('/lib/apksigner.jar')]
        if len(names)!=1:raise ValueError('Ambiguous official signature verifier')
        jar=work/'apksigner.jar';jar.write_bytes(z.read(names[0]))
    checks=[]
    for apk in (game,lab):
        result=subprocess.run(['java','-jar',str(jar),'verify','--verbose','--print-certs',str(apk)],capture_output=True,text=True,check=True).stdout
        if 'Verified using v2 scheme (APK Signature Scheme v2): true' not in result or m['certificateSHA256'] not in result:raise ValueError('APK signer mismatch')
        checks.append(apk.name+'\n'+result)
    (work/'signature-verification.txt').write_text('\n'.join(checks),encoding='utf8')
    proof={'gameSHA256':sha(game),'labSHA256':sha(lab),'signaturesVerified':True,'preservedCoreEntries':len(old_names),'privateSourceKeyUploaded':False}
    (work/'transport-verification.json').write_text(json.dumps(proof,indent=2));print(json.dumps(proof))
if __name__=='__main__':main()
