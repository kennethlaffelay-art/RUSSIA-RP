"""Seal the already completed checks against immutable delivery inputs."""
from pathlib import Path
import datetime,hashlib,json
R=Path(__file__).resolve().parent
def digest(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def load(n):return json.loads((R/n).read_text('utf8'))
def main():
 backend=load('backend/backend-verification.json')
 assert backend['status']=='passed' and backend['nodeTestFailures']==0
 for n,h in backend['sourceSHA256'].items():assert digest(R/'backend'/n)==h,n
 assert digest(R/'backend'/backend['testLog'])==backend['testLogSHA256']
 game=load('game/game-build-verification.json')
 assert game['status']=='compiled_not_deployed' and game['nativeImportSetUnchanged'] and not game['newNativeImports']
 for n,h in game['authoringSources'].items():assert digest(R/'game'/n)==h,n
 for n,h in game['compiledSources'].items():assert digest(R/'game/stage'/n)==h,n
 assert digest(R/'game/stage/gamemodes/rrp-telegram-bridge.amx')==game['candidateAMX_SHA256']
 sql=load('local-sql-verification.json');assert sql['status']=='passed' and sql['ownedSQLProcessStopped'] and sql['sourceHeldUnchangedDuringTest']
 for n,h in sql['sourceSHA256'].items():assert digest(R/n)==h,n
 cross=load('game/backend-cross-language-verification.json')
 assert cross['passed'] and cross['runtimeStopped'] and cross['backendStopped']
 assert digest(R/'game/telegram_bridge.inc')==cross['sourceSHA256']
 for n,h in cross['backendSourceSHA256'].items():assert digest(R/'backend'/n)==h,n
 native=load('game/native-transport-qa/verification.json')
 assert native['status']=='passed' and native['failed']==0 and native['ownedPawnRuntimeStopped']
 crypto=load('game/crypto-vector-verification.json');state=load('game/game-state-verification.json')
 assert crypto['passed'] and state['passed'] and crypto['runtimeStopped'] and state['runtimeStopped']
 assert digest(R/'game/tgl_sha256.inc')==crypto['sourceSHA256']==state['cryptoSourceSHA256']
 assert digest(R/'game/telegram_bridge.inc')==state['sourceSHA256']
 reviews={p.name:{'sha256':digest(p),'report':json.loads(p.read_text('utf8'))}for p in (R/'review').glob('*.json')}
 assert 'role-policy-independent-review.json'in reviews
 report={'schema':'rrp-miniapp-delivery-seal-v1','createdUTC':datetime.datetime.now(datetime.timezone.utc).isoformat(),'status':'verified_locally_not_deployed','currentBackendAggregateSHA256':backend['sourceAggregateSHA256'],'currentCandidateAMX_SHA256':game['candidateAMX_SHA256'],'baselineAMX_SHA256':game['baselineAMX_SHA256'],'backendChecks':backend['nodeTestChecks'],'realLocalSQLChecks':sql['nodeResult']['checks'],'actualR39NativeChecks':native['checks'],'actualPawnNodeCrossChecks':cross['checks'],'gameCryptoReport':crypto,'gameStateReport':state,'sourceAndEvidencePinsCurrent':True,'independentReviewSHA256':{n:v['sha256']for n,v in reviews.items()},'productionVpsDeployed':False,'productionRolesCreated':False,'productionGrantsApplied':False,'productionFirewallChanged':False,'productionVpsSelectTested':False,'productionTelegramInitDataVerified':False,'actualMiniAppUIIntegrated':False,'publicLinkingEnabled':False,'productionGameplayChanged':False,'productionServerRestarted':False,'productionTLSIdentityVerified':False,'gameSQLLoopbackRouteVerified':False,'completeEffectiveDatabaseACLProven':False,'blockers':['existing game MySQL user lacks CREATE USER and GRANT OPTION / cannot create separate database','VPS SSH authentication, active bot source and BOT_TOKEN unavailable','production MySQL verified TLS identity and Game loopback route not established'],'privateProvisioningPrepared':True,'syntheticQAOnly':True}
 (R/'delivery/VERIFICATION.json').write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
 print(json.dumps({k:v for k,v in report.items()if k not in ('gameCryptoReport','gameStateReport')}))
if __name__=='__main__':main()
