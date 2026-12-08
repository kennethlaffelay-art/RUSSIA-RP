"""Install exact signed artifacts only on verified owned offline emulator.
No target Activity/Application/Game code is started; framework prefs use flags0.
"""
import pathlib,sys,json,hashlib,subprocess,re,uuid,time,shutil,datetime,argparse
HERE=pathlib.Path(__file__).resolve().parent;V=HERE.parents[1];WS=V.parents[2];sys.path.insert(0,str(V));import setup_owned as owned
P='com.russiarp.client';nonce=uuid.uuid4().hex;OUT=HERE/('run-'+nonce[:8]);OUT.mkdir(exist_ok=False)

def sha(p):
 with p.open('rb')as f:return hashlib.file_digest(f,'sha256').hexdigest()
def command(*args,check=True,timeout=60):
 r=owned.adb(*map(str,args),timeout=timeout)
 if check and r.returncode:raise RuntimeError('Owned guest command failed: '+str(args[:3])+' '+(r.stdout+r.stderr).decode('utf8','replace')[:1000])
 return r
def stamp():return datetime.datetime.now(datetime.timezone.utc).isoformat()
def no_client_process():
 r=command('shell','pidof',P,check=False);return not r.stdout.strip()
def package():
 text=command('shell','dumpsys','package',P).stdout.decode('utf8','replace');uid=int(re.search(r'\buserId=(\d+)',text)[1]);code=int(re.search(r'\bversionCode=(\d+)',text)[1]);name=re.search(r'\bversionName=([^\r\n]+)',text)[1].strip();return {'uid':uid,'versionCode':code,'versionName':name,'stopped':bool(re.search(r'User0:.*stopped=true',text.replace('User 0:','User0:'))),'packageABI':[s.strip()for s in text.splitlines()if'primaryCpuAbi='in s or'secondaryCpuAbi='in s]}
def pref(mode,uid,remoteJar):
 r=command('shell','su',uid,'env','CLASSPATH='+remoteJar,'/system/bin/app_process','/system/bin','--nice-name=rrp-prefs-qa','com.russiarp.engineqa.PrefsProbe',P,mode,nonce,uid,timeout=45)
 obj=None
 for line in r.stdout.decode('utf8','replace').splitlines():
  if line.startswith('{'):obj=json.loads(line)
 if not obj:raise RuntimeError('No framework preference probe JSON '+(r.stdout+r.stderr).decode('utf8','replace')[:1200])
 assert obj['passed']and obj['myUid']==uid and obj['actualFrameworkSharedPreferences']and not obj['clientClassVisibleInProbeLoader']and not obj['gameLibraryMapped']
 return obj
owned.verify_owned();assert b'uid=0(root)'in command('shell','id').stdout
for args in [('svc','wifi','disable'),('svc','data','disable'),('cmd','connectivity','airplane-mode','enable')]:command('shell',*args)
conn=command('shell','dumpsys','connectivity').stdout;assert b'Active default network: none'in conn;(OUT/'connectivity-before.txt').write_bytes(conn)
for route_args in [('shell','ip','route'),('shell','ip','-6','route')]:
 assert not any(line.strip().startswith(b'default ') for line in command(*route_args).stdout.splitlines()),'Guest has a default route'
assert not command('shell','pm','list','packages','-U',P).stdout.strip(),'No preexisting target in this new lab'
static=json.loads((HERE/'static-review.json').read_text());files={pathlib.Path(x['file']).name:x for x in static['artifacts']}
probe=V/'apk-chain/probe-build-v2/prefs-probe.jar';pb=json.loads((V/'apk-chain/probe-build-v2/build-report.json').read_text());assert sha(probe)==pb['jarSHA256'];remote='/data/local/tmp/rrp-update-qa-'+nonce;command('shell','mkdir',remote);command('shell','chmod','755',remote);command('push',probe,remote+'/prefs-probe.jar');command('shell','chmod','644',remote+'/prefs-probe.jar')
stages=[];rules=[];uid=None;prefHash=None
def save():
 (OUT/'progress.json').write_text(json.dumps({'createdUTC':stamp(),'nonce':nonce,'stages':stages,'UIDRules':rules,'forcedGameStart':False,'targetActivityStarted':False},indent=2)+'\n')
try:
 for number,name in enumerate(['RUSSIA-RP-2.4.0.apk','RUSSIA-RP-2.4.1.apk','RUSSIA-RP-2.4.1-compat.apk','RUSSIA-RP-2.4.1.apk']):
  item=files[name];apk=pathlib.Path(item['file']);assert sha(apk)==item['sha256'];free=shutil.disk_usage(V).free
  if free<200*1024**2+apk.stat().st_size:raise RuntimeError('Host free below reserve+one APK write budget; stop without touching old files')
  assert no_client_process();print(json.dumps({'stage':number,'install':name,'hostFreeBytes':free}),flush=True)
  for cachepkg in('com.google.android.apps.nexuslauncher','com.google.android.gms'):command('shell','am','force-stop',cachepkg)
  r=command('install','--no-incremental','--abi','armeabi-v7a','-r',apk,timeout=160);(OUT/('install-'+str(number)+'.log')).write_bytes(r.stdout+r.stderr);assert b'Success'in r.stdout
  command('shell','am','force-stop',P);assert no_client_process();info=package();assert info['versionCode']==item['versionCode']and info['versionName']==item['versionName']
  if uid is None:
   uid=info['uid'];assert 10000<=uid<20000
   for table in('iptables','ip6tables'):
    rule=['OUTPUT','-m','owner','--uid-owner',str(uid),'-j','REJECT'];old=command('shell',table,'-w','2','-C',*rule,check=False);assert old.returncode!=0,'Unexpected preexisting exact UID rule'
    command('shell',table,'-w','2','-I','OUTPUT','1',*rule[1:]);command('shell',table,'-w','2','-C',*rule);rules.append({'table':table,'uid':uid,'rule':rule,'addedByThisQA':True})
   prefs=pref('seed',uid,remote+'/prefs-probe.jar')
  else:
   assert info['uid']==uid;prefs=pref('check',uid,remote+'/prefs-probe.jar')
  assert no_client_process();path='/data/user/0/'+P+'/shared_prefs/engine_qa_update.xml';raw=command('exec-out','cat',path).stdout;digest=hashlib.sha256(raw).hexdigest();assert nonce.encode()in raw
  if prefHash is None:prefHash=digest
  else:assert digest==prefHash
  owner=command('shell','stat','-c','%u',path).stdout.decode().strip();assert owner==str(uid)
  tcp=[]
  for net in('tcp','tcp6','udp','udp6'):
   q=command('shell','cat','/proc/net/'+net).stdout.decode().splitlines();tcp.extend(net+':'+x for x in q[1:]if len(x.split())>7 and x.split()[7]==str(uid))
  assert not tcp,'Unexpected target UID network socket'
  for cachepkg in('com.google.android.apps.nexuslauncher','com.google.android.gms'):command('shell','am','force-stop',cachepkg)
  tr=command('shell','sm','fstrim',check=False);(OUT/('trim-'+str(number)+'.txt')).write_bytes(tr.stdout+tr.stderr)
  conn=command('shell','dumpsys','connectivity').stdout;assert b'Active default network: none'in conn
  row={'stage':number,'APK':item,'installed':info,'preferences':prefs,'preferencesFileSHA256':digest,'preferencesFileOwnerUID':int(owner),'noTargetProcessAfterInstallOrProbe':True,'targetUIDNetworkSockets':tcp,'noActiveDefaultNetwork':True,'hostFreeAfterBytes':shutil.disk_usage(V).free,'fstrimExit':tr.returncode};stages.append(row);save()
  print(json.dumps({'stage':number,'version':info['versionName'],'uid':uid,'preferencesSHA256':digest,'hostFreeAfterBytes':row['hostFreeAfterBytes'],'passed':True}),flush=True)
 result={'schema':'rrp-owned-apk241-update-chain-v1','passed':True,'createdUTC':stamp(),'appUpdate':{'passed':True,'sameAppUID':True,'preferencesPreserved':True,'forcedGameStart':False,'clientActivityStarted':False,'productionConnectionsAttempted':False},'package':P,'UID':uid,'chain':['2.4.0','2.4.1','2.4.1-compat','2.4.1'],'stages':stages,'frameworkProbeBuildSHA256':sha(V/'apk-chain/probe-build-v2/build-report.json'),'noHostAPKCopiesCreated':True,'APKWorldOrApplicationCodeLoadedByProbe':False,'serial':owned.SERIAL,'adbPort':5062,'UIDRules':rules,'limits':['Framework preferences sentinel read/write under target UID with resources-only Context flags0; target Application.onCreate and its startup preference migration are not executed.','Install/update test is on owned emulator with ARMv7 native bridge selection; no Game world, server connection or physical phone test.']};(OUT/'report.json').write_text(json.dumps(result,indent=2)+'\n');print(json.dumps({'report':str(OUT/'report.json'),'appUpdate':result['appUpdate'],'UID':uid}),flush=True)
except BaseException as e:
 save();(OUT/'failure.txt').write_text(type(e).__name__+': '+str(e)+'\n');raise
finally:
 # Remove only exact rules inserted above in the OWNED guest; radios remain off.
 for rule in reversed(rules):command('shell',rule['table'],'-w','2','-D',*rule['rule'],check=False)
