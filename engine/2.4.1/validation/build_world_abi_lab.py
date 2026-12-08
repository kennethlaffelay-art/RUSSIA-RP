"""Package x86_64 synthetic/safety lab. Never produces a production Game APK."""
import argparse,copy,hashlib,json,os,pathlib,re,secrets,struct,subprocess,tempfile,zipfile
ROOT=pathlib.Path(__file__).resolve().parent;WS=ROOT.parents[2]
SDK=json.loads((WS/'work/unified-launch-20261206/toolchain/toolchain.json').read_text('utf8'))
PRIVATE=pathlib.Path(os.environ['USERPROFILE'])/'.codex/private/russia-rp-unified/engine-upgrade-20261208-validation'
def sha(p):return hashlib.sha256(pathlib.Path(p).read_bytes()).hexdigest()
def run(args,log):
    r=subprocess.run(list(map(str,args)),capture_output=True,encoding='utf8',errors='replace',creationflags=subprocess.CREATE_NO_WINDOW)
    log.parent.mkdir(parents=True,exist_ok=True);log.write_text(r.stdout+r.stderr,encoding='utf8')
    if r.returncode:raise RuntimeError('Tool failed: '+str(log))
    return r.stdout+r.stderr
def main():
    a=argparse.ArgumentParser();a.add_argument('--label',required=True);a.add_argument('--abi',choices=['arm64-v8a','armeabi-v7a'],required=True);a.add_argument('--native-root',required=True,type=pathlib.Path);a.add_argument('--native-report',default='build/native-build-report.json');v=a.parse_args()
    assert re.fullmatch(r'[A-Za-z0-9_-]{1,48}',v.label)
    native_root=v.native_root.resolve();receipt=native_root/v.native_report;n=json.loads(receipt.read_text('utf8'));row=n['artifacts'][v.abi];lib=native_root/row['file'];assert sha(lib)==row['sha256'];d=lib.read_bytes();assert d[:4]==b'\x7fELF' and d[4]==(2 if v.abi=='arm64-v8a' else 1) and struct.unpack_from('<H',d,18)[0]==(183 if v.abi=='arm64-v8a' else 40)
    b=ROOT/'build'/v.label;b.mkdir(parents=True,exist_ok=True);fresh=pathlib.Path(tempfile.mkdtemp(prefix='compile-',dir=b));classes=fresh/'classes';dex=fresh/'dex';classes.mkdir();dex.mkdir()
    src=sorted((ROOT/'world/abi-java').rglob('*.java'))+[ROOT/'java/com/russiarp/render/NativeRenderer.java'];manifest=ROOT/'world/abi-manifests'/(v.abi+'.xml');lock={str(p.relative_to(ROOT)):sha(p) for p in [*src,manifest]}
    args=['-encoding','UTF-8','-source','8','-target','8','-bootclasspath',SDK['android_jar']+os.pathsep+SDK['core_lambda_stubs'],'-d',str(classes),*map(str,src)]
    argfile=fresh/'javac.args';argfile.write_text('\n'.join('"'+s.replace('\\','/')+'"' for s in args),encoding='utf8');run([SDK['javac'],'@'+str(argfile)],fresh/'javac.log')
    run([SDK['java'],'-cp',SDK['d8_jar'],'com.android.tools.r8.D8','--release','--min-api','26','--lib',SDK['android_jar'],'--output',dex,*sorted(classes.rglob('*.class'))],fresh/'d8.log')
    base=fresh/'base.apk';run([SDK['aapt2'],'link','-I',SDK['android_jar'],'--manifest',manifest,'--min-sdk-version','26','--target-sdk-version','30','-o',base],fresh/'aapt.log')
    unsigned=fresh/'unsigned.apk';aligned=fresh/'aligned.apk';notice=WS/'work/native-renderer-20261206/NOTICE.runtime.txt'
    with zipfile.ZipFile(base) as original,zipfile.ZipFile(unsigned,'w') as z:
        for info in original.infolist():z.writestr(copy.copy(info),original.read(info))
        for name,data in {'classes.dex':(dex/'classes.dex').read_bytes(),'lib/'+v.abi+'/librrprender.so':d,'lib/'+v.abi+'/librrpworldqa.so':(ROOT/'world/shim'/v.abi/'librrpworldqa.so').read_bytes(),'assets/NOTICE.txt':notice.read_bytes()}.items():
            i=zipfile.ZipInfo(name,(2026,12,8,0,0,0));i.create_system=0;i.external_attr=0o600<<16;i.compress_type=zipfile.ZIP_STORED;z.writestr(i,data)
    run([SDK['zipalign'],'-f','-P','16','4',unsigned,aligned],fresh/'align.log')
    PRIVATE.mkdir(parents=True,exist_ok=True);password=PRIVATE/'lab-sign.pass';key=PRIVATE/'lab-sign.p12'
    if not key.exists():
        assert not password.exists(),'Partial owned signing setup'
        password.write_text(secrets.token_urlsafe(24)+'\n',encoding='ascii')
        run([SDK['keytool'],'-genkeypair','-storetype','PKCS12','-keystore',key,'-storepass:file',password,'-alias','lab','-keyalg','RSA','-keysize','2048','-validity','3650','-dname','CN=RUSSIA Isolated Render QA'],fresh/'key-generation.log')
    output=b/'RenderUpgradeLab.apk';run([SDK['java'],'-jar',SDK['apksigner_jar'],'sign','--ks',key,'--ks-pass','file:'+str(password),'--out',output,aligned],fresh/'sign.log')
    verified=run([SDK['java'],'-jar',SDK['apksigner_jar'],'verify','--verbose','--print-certs',output],fresh/'verify.log');assert 'Verified using v2 scheme (APK Signature Scheme v2): true' in verified
    run([SDK['zipalign'],'-c','-P','16','4',output],fresh/'alignment-verification.log')
    assert lock=={str(p.relative_to(ROOT)):sha(p) for p in [*src,manifest]};assert sha(lib)==row['sha256']
    with zipfile.ZipFile(output) as z:assert z.testzip() is None and hashlib.sha256(z.read('lib/'+v.abi+'/librrprender.so')).hexdigest()==row['sha256']
    report={'schema':'rrp-render-upgrade-lab-build-v1','label':v.label,'package':'com.russiarp.engineworldqa'+('64'if v.abi=='arm64-v8a'else'32'),'APK':str(output.resolve()),'APK_SHA256':sha(output),'bytes':output.stat().st_size,'sourceLock':lock,'nativeReport':str(receipt),'nativeReportSHA256':sha(receipt),'nativeSO_SHA256':row['sha256'],'nativeSourceSHA256':n['sourceSHA256'],'nativeABI':v.abi,'labOnly':True,'signatureVerified':True,'zipLoadAlignment16K':True,'productionAPKCreated':False,'GLRuntimeTested':False}
    report['QAOnlyShim']={'sha256':sha(ROOT/'world/shim'/v.abi/'librrpworldqa.so'),'buildReportSHA256':sha(ROOT/'world/shim'/v.abi/'build-report.json'),'privateExportsResolvedVia':'RTLD_NOLOAD+dlsym; real Java JNI calls'}
    (b/'build-report.json').write_text(json.dumps(report,indent=2)+'\n');print(json.dumps({k:x for k,x in report.items() if k not in ['sourceLock','nativeSourceSHA256']}))
if __name__=='__main__':main()
