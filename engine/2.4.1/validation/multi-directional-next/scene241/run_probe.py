import pathlib,sys,json,uuid,time,hashlib,datetime
H=pathlib.Path(__file__).resolve().parent;V=H.parents[1];sys.path.insert(0,str(V));import setup_owned as o
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def cmd(*a,timeout=60):
 r=o.adb(*map(str,a),timeout=timeout);assert r.returncode==0,(a,(r.stdout+r.stderr).decode('utf8','replace'));return r
o.verify_owned();assert b'Active default network: none'in cmd('shell','dumpsys','connectivity').stdout
rows=[]
for abi in('armeabi-v7a','arm64-v8a'):
 B=H/('build-'+abi);build=json.loads((B/'build-report.json').read_text());apk=pathlib.Path(build['APK']);assert sha(apk)==build['APK_SHA256'];pkg=build['package'];run=uuid.uuid4().hex;out=H/('result-'+abi+'-'+run[:8]);out.mkdir(exist_ok=False)
 r=cmd('install','--no-incremental','--abi',abi,'-r',apk,timeout=80);(out/'install.log').write_bytes(r.stdout+r.stderr);assert b'Success'in r.stdout
 details=cmd('shell','dumpsys','package',pkg).stdout.decode();assert 'primaryCpuAbi='+abi in details;(out/'package.txt').write_text(details)
 cmd('shell','am','force-stop',pkg)
 r=cmd('shell','am','start','-W','-n',pkg+'/com.russiarp.sceneabiqa.SceneABIActivity','--es','run',run);(out/'activity-start.log').write_bytes(r.stdout+r.stderr)
 deadline=time.monotonic()+25;result=None
 while time.monotonic()<deadline:
  r=o.adb('exec-out','run-as',pkg,'cat','files/report-'+run+'.json')
  if r.returncode==0 and r.stdout.strip():
   try:result=json.loads(r.stdout)
   except json.JSONDecodeError:time.sleep(.1);continue
   (out/'report.json').write_bytes(r.stdout);break
  time.sleep(.5)
 assert result is not None,'No scene smoke receipt';assert result['passed']and result['checks']>30 and result['process64Bit']==(abi=='arm64-v8a')and result['installedHooks']==0 and not result['GameStarted']
 cmd('shell','am','force-stop',pkg)
 row={'ABI':abi,'package':pkg,'reportFile':str((out/'report.json').relative_to(V.parent)),'reportSHA256':sha(out/'report.json'),'checks':result['checks'],'buildReportFile':str((B/'build-report.json').relative_to(V.parent)),'buildReportSHA256':sha(B/'build-report.json'),'APK_SHA256':build['APK_SHA256'],'nativeSHA256':build['nativeSHA256'],'primaryABIInfo':[s.strip()for s in details.splitlines()if'primaryCpuAbi='in s or'secondaryCpuAbi='in s],'process64Bit':result['process64Bit'],'forcedABI':abi};rows.append(row);print(json.dumps(row),flush=True)
report={'createdUTC':datetime.datetime.now(datetime.timezone.utc).isoformat(),'passed':True,'matrix':rows,'AndroidNativeBridge':'libndk_translation.so','productionConnectionsAttempted':False,'GameStarted':False,'physicalARMGameVerified':False}
(H/'matrix-report.json').write_text(json.dumps(report,indent=2)+'\n');print(json.dumps({'passed':True,'matrixReport':str(H/'matrix-report.json')}))
