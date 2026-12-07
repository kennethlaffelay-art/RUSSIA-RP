from pathlib import Path
import datetime,hashlib,json,re,subprocess
R=Path(__file__).resolve().parent
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
files=[p for p in R.iterdir()if p.is_file()and(p.suffix in('.mjs','.js','.json','.sql','.txt','.py','.example'))and p.name not in('backend-verification.json',)]
files+=list((R/'test').glob('*.test.mjs'))
pins={p.relative_to(R).as_posix():sha(p)for p in sorted(files)}
node=Path.home()/'.cache/codex-runtimes/codex-primary-runtime/dependencies/node/bin/node.exe'
p=subprocess.run([str(node),'--test','--test-reporter=tap','test/*.test.mjs'],cwd=R,capture_output=True,creationflags=subprocess.CREATE_NO_WINDOW)
output=(p.stdout+p.stderr).decode('utf8','replace')
v=R/'verification';v.mkdir(exist_ok=True)
source=hashlib.sha256(json.dumps(pins,sort_keys=True).encode()).hexdigest()
log=v/('node-tests-'+source[:12]+'.tap');log.write_text(output,encoding='utf8')
assert p.returncode==0 and re.search(r'^# tests 52$',output,re.M)and re.search(r'^# pass 52$',output,re.M)and re.search(r'^# fail 0$',output,re.M)
assert all(sha(R/name)==pin for name,pin in pins.items()),'Source raced test execution'
audit=json.loads((R/'dependency-audit.json').read_text('utf8'));assert audit['metadata']['vulnerabilities']['total']==0
report={'schema':'rrp-miniapp-backend-qualification-v1','status':'passed','createdUTC':datetime.datetime.now(datetime.timezone.utc).isoformat(),'sourceAggregateSHA256':source,'sourceSHA256':pins,'nodeTestChecks':52,'nodeTestFailures':0,'actualHTTPAndClientAdapterTested':True,'actualSQLiteStateTransitionsTested':True,'startupDatabaseRoleGuardUnitTested':True,'completeEffectiveDatabaseACLProven':False,'administratorPublicProxyRoutineAuditRequired':True,'syntheticInputsOnly':True,'rawGameplayRowsRead':False,'productionTelegramInitDataVerified':False,'productionVPSOrGameChanged':False,'productionDatabaseRoleProvisioned':False,'productionDeploymentPerformed':False,'publicLinkingEnabledByDefault':False,'dependencyAuditVulnerabilities':0,'dependencyVersion':'mysql2@3.26.1','testLog':str(log.relative_to(R)),'testLogSHA256':sha(log)}
(R/'backend-verification.json').write_text(json.dumps(report,indent=2)+'\n')
print(json.dumps({k:v for k,v in report.items()if k!='sourceSHA256'}))
