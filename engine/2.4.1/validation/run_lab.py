"""Install/run only own package on verified AVD5610/ADB5062."""
import argparse,hashlib,json,pathlib,re,subprocess,time,uuid
import setup_owned as owned
ROOT=pathlib.Path(__file__).resolve().parent
PACKAGE='com.russiarp.engineupgradelab'
def sha(p):return hashlib.sha256(pathlib.Path(p).read_bytes()).hexdigest()
def command(*args,timeout=25,check=True):
    r=owned.adb(*map(str,args),timeout=timeout)
    if check and r.returncode:raise RuntimeError('Owned ADB command failed: '+r.stderr.decode('utf8','replace')[:500])
    return r
def collect(remote,dest):
    r=command('exec-out','run-as',PACKAGE,'cat','files/'+remote,check=False)
    if r.returncode:return False
    dest.write_bytes(r.stdout);return True
def main():
    a=argparse.ArgumentParser();a.add_argument('--label',required=True);a.add_argument('--gles',type=int,choices=[2,3],required=True);a.add_argument('--suite',choices=['scene','strict'],default='scene');a.add_argument('--control',action='store_true');a.add_argument('--install',action='store_true');v=a.parse_args();assert re.fullmatch(r'[A-Za-z0-9_-]{1,48}',v.label)
    owned.verify_owned();build=ROOT/'build'/v.label;meta=json.loads((build/'build-report.json').read_text('utf8'));apk=pathlib.Path(meta['APK']);assert sha(apk)==meta['APK_SHA256']
    runLabel=v.label+('-control' if v.control else '')+'-'+uuid.uuid4().hex[:8];out=ROOT/'results'/(runLabel+'-gles'+str(v.gles)+'-'+v.suite);out.mkdir(parents=True,exist_ok=False)
    if v.install:
        r=command('install','-r',apk,timeout=100);(out/'install.log').write_bytes(r.stdout+r.stderr)
        command('shell','settings','put','global','airplane_mode_on','1')
        # Shell cannot send this protected broadcast on every Android image.
        # The lab itself has no INTERNET permission; this optional VM setting
        # is not an assertion about renderer behavior.
        policy=command('shell','am','broadcast','-a','android.intent.action.AIRPLANE_MODE','--ez','state','true',check=False)
        (out/'optional-airplane-policy.log').write_bytes(policy.stdout+policy.stderr)
    command('shell','am','force-stop',PACKAGE);command('logcat','-c')
    if v.suite=='scene':
        remote=runLabel+'-gles'+str(v.gles)+'-scene-report.json';activity='.SceneLabActivity';extras=['--ei','gles',str(v.gles),'--es','label',runLabel,'--ez','no_native',str(v.control).lower()]
    else:remote='report-gles'+str(v.gles)+'.json';activity='.RenderLabActivity';extras=['--ei','gles',str(v.gles)]
    command('shell','run-as',PACKAGE,'rm','-f','files/'+remote)
    r=command('shell','am','start','-W','-n',PACKAGE+'/'+activity,*extras,timeout=35);(out/'launch.log').write_bytes(r.stdout+r.stderr);print(json.dumps({'started':True,'label':runLabel,'suite':v.suite,'serial':owned.SERIAL}),flush=True)
    report=None
    for _ in range(60):
        r=command('exec-out','run-as',PACKAGE,'cat','files/'+remote,check=False)
        if r.returncode==0:
            try:report=json.loads(r.stdout);break
            except json.JSONDecodeError:pass
        time.sleep(2)
    (out/'logcat.txt').write_bytes(command('logcat','-d','-v','threadtime',check=False).stdout)
    if report is None:raise RuntimeError('No report from owned lab; see '+str(out/'logcat.txt'))
    (out/'report.json').write_text(json.dumps(report,indent=2)+'\n')
    if v.suite=='scene':
        for case in ['day','night']:
            for kind in ['before','after','scene-before','scene-after']:
                collect(runLabel+'-gles'+str(v.gles)+'-'+case+'-'+kind+'.png',out/(case+'-'+kind+'.png'))
    else:
        for kind in ['before','after']:collect(kind+'-gles'+str(v.gles)+'.png',out/(kind+'.png'))
    screen=command('exec-out','screencap','-p',check=False);(out/'screen.png').write_bytes(screen.stdout)
    assert report.get('passed') is True and report.get('failures')==0,'Lab reported failures'
    assert isinstance(report.get('checks'),list) and report['checks'] and all(x.get('passed',x.get('pass')) is True for x in report['checks']),'Missing/failed assertion evidence'
    major=re.match(r'^OpenGL ES(?:-CM)?\s+(\d+)',str(report.get('actualGLVersion','')))
    summary={'schema':'rrp-render-upgrade-host-result-v1','label':v.label,'suite':v.suite,'noNativeControl':v.control,'passed':bool(report.get('passed')),'actualGLVersion':report.get('actualGLVersion'),'actualMajor':int(major[1]) if major else None,'requestedGLES':v.gles,'actualBranchMatched':bool(major and int(major[1])==v.gles),'assertions':report.get('assertions'),'failures':report.get('failures'),'renderer':report.get('renderer'),'nativeSO_SHA256':meta['nativeSO_SHA256'],'APK_SHA256':meta['APK_SHA256'],'sourceLock':meta['sourceLock'],'reportSHA256':sha(out/'report.json'),'device':'owned Android30 x86_64 AVD5610/ADB5062 host GPU translator','physicalPhoneOrGameFrameTested':False,'userDevicesTouched':False,'files':{p.name:sha(p) for p in out.glob('*.png')}}
    (out/'summary.json').write_text(json.dumps(summary,indent=2)+'\n');print(json.dumps({k:x for k,x in summary.items() if k not in ['sourceLock','files']}),flush=True)
    if not summary['passed'] or not summary['actualBranchMatched']:raise SystemExit(2)
if __name__=='__main__':main()
