import pathlib,json,hashlib,uuid,time
import setup_owned as owned
V=pathlib.Path(__file__).resolve().parent;B=V/'art-migration-v3';PACKAGE='com.russiarp.engineassetqa'
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def command(*args,check=True,timeout=45):
 r=owned.adb(*map(str,args),timeout=timeout)
 if check:assert r.returncode==0,(r.stdout+r.stderr).decode('utf8','replace')[:500]
 return r
owned.verify_owned();meta=json.loads((B/'build-report.json').read_text());apk=B/'MigrationProbe.apk';assert sha(apk)==meta['APK_SHA256']
run=uuid.uuid4().hex;out=V/'results'/('art-cache-migration-'+run);out.mkdir(parents=True,exist_ok=False)
r=command('install','-r',apk);(out/'install.log').write_bytes(r.stdout+r.stderr)
command('shell','am','force-stop',PACKAGE);r=command('shell','am','start','-W','-n',PACKAGE+'/.MigrationProbeActivity','--es','run',run);(out/'launch.log').write_bytes(r.stdout+r.stderr)
result=None
for _ in range(25):
 r=command('exec-out','run-as',PACKAGE,'cat','files/report-'+run+'.json',check=False)
 if r.returncode==0:
  try:result=json.loads(r.stdout);break
  except json.JSONDecodeError:pass
 time.sleep(1)
if result is None:
 pid=command('shell','pidof',PACKAGE,check=False).stdout.decode().strip()
 if pid.isdigit():(out/'own-logcat.log').write_bytes(command('logcat','-d','--pid='+pid,check=False).stdout)
 raise RuntimeError('No report from owned ART migration probe')
assert sha(apk)==meta['APK_SHA256']
report={'schema':'rrp-art-cache-migration-independent-host-v1','APK_SHA256':sha(apk),'buildReportSHA256':sha(B/'build-report.json'),'sourceInputPins':meta['sourceInputPins'],'serial':owned.SERIAL,'adbPort':5062,'probe':result,'GameStarted':False,'userDevicesTouched':False,'externalRMLTOrPhoneWakeTouched':False}
(out/'report.json').write_text(json.dumps(report,indent=2)+'\n');print(json.dumps({'report':str(out/'report.json'),'probe':result}))
assert result.get('passed')is True and result.get('actualART')is True and result.get('AndroidSDK')==30
assert result['targetCount']==313 and result['GameStarted']is False and result['networkUsed']is False and result['externalRMLTOrPhoneWakeTouched']is False
assert len(result['checks'])==12 and all(row.get('passed')is True for row in result['checks'])
assert result['workspace'].startswith('/data/data/'+PACKAGE+'/files/engine-cache-migration-')
