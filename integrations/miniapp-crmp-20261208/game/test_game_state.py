from pathlib import Path
import hashlib,hmac,json,re,shutil,socket,subprocess
R=Path(__file__).resolve().parent;W=R.parents[2]
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
SOURCE=r'''
#include <a_samp>
#undef MAX_PLAYERS
#define MAX_PLAYERS 4
#define TGL_FIXTURE
#define CMD:%0(%1) stock cmd_%0(%1)
#define P_LOGGED 1
#define P_LAST_DIALOG 2
#define INVALID_DIALOG_ID 0
new bool:qaLogged[4],bool:qaConnected[4],qaUID[4],qaDialog[4];
new qaTotal,qaFailed,qaInserts,qaPrompts,qaLinked,qaTick=100000,qaNow=1700000000;
new qaAction[17],qaArgument[131],qaRequest[65],qaMAC[65],qaEpoch,qaAccount,qaIssued;
#define IsPlayerLogged(%0) (qaLogged[%0])
#define GetPlayerAccountID(%0) (qaUID[%0])
#define IsPlayerConnected QAConnected
#define SetPlayerData QASetData
#define GetPlayerData QAGetData
#define SendClientMessage QAMessage
#define GetTickCount QATick
#define gettime QATime
stock bool:QAConnected(p){return qaConnected[p];}
stock QASetData(p,field,value){if(field==P_LOGGED)qaLogged[p]=bool:value;else qaDialog[p]=value;return 1;}
stock QAGetData(p,field){return field==P_LOGGED?qaLogged[p]:qaDialog[p];}
stock QAMessage(p,color,const text[]){
 #pragma unused p,color
 if(strfind(text,"Аккаунт привязан")>=0)qaLinked++;return 1;}
stock QATick(){return qaTick;}
stock QATime(){return qaNow;}
stock RRP_Dialog(p,id,style,const caption[],const body[],const yes[],const no[]){
 #pragma unused style,caption,body,yes,no
 qaPrompts++;qaDialog[p]=id;return 1;}
stock mysql_connect(const host[],const user[],const database[],const password[],port,bool:reconnect,pool){
 #pragma unused host,user,database,password,port,reconnect,pool
 return 0;}
stock mysql_close(handle){
 #pragma unused handle
 return 1;}
stock mysql_errno(handle){
 #pragma unused handle
 return 0;}
stock mysql_format(handle,output[],len,const fmt[],{Float,_}:...){
 #pragma unused handle,fmt
 format(output,len,"fixture");return 1;}
stock mysql_tquery(handle,const query[],const callback[]="",const fmt[]="",{Float,_}:...){
 #pragma unused handle,query,callback,fmt
 return 1;}
stock cache_get_row_count(handle){
 #pragma unused handle
 return 0;}
stock cache_get_field_content(row,const field[],output[],handle,len){
 #pragma unused row,field,handle,len
 output[0]=0;return 1;}
stock bool:TGLQAInsert(const request[],epoch,uid,const action[],const argument[],issued,const mac[]){
 qaInserts++;format(qaRequest,65,"%s",request);format(qaAction,17,"%s",action);format(qaArgument,131,"%s",argument);format(qaMAC,65,"%s",mac);qaEpoch=epoch;qaAccount=uid;qaIssued=issued;return true;}
#include "telegram_bridge.inc"
main(){}
stock QA(bool:ok,const label[]){qaTotal++;if(!ok){qaFailed++;printf("TGL_STATE_FAIL %s",label);}return 1;}
stock Reset(){
 for(new s=0;s<TGL_SLOTS;s++)for(new i=0;i<E_TGL_JOB;i++)TGLJob[s][i]=0;
 for(new p=0;p<4;p++){qaConnected[p]=true;qaLogged[p]=true;qaUID[p]=42+p;qaDialog[p]=INVALID_DIALOG_ID;TGLSession[p]=7;TGLCooldownArmed[p]=false;TGLDialogSerial[p]=0;}
 qaInserts=0;qaPrompts=0;qaLinked=0;qaAction[0]=0;qaArgument[0]=0;qaTick=100000;
 TGLCounter=0;TGLConfigured=true;TGLReady=true;
 format(TGLServiceKey,65,"aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa");
 format(TGLLookupKey,65,"bbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbb");
 format(TGLBoot,65,"cccccccccccccccccccccccccccccccccccccccccccccccccccccccccccccccc");format(TGLServer,33,"moscow");return 1;}
stock Begin(){cmd_telegram(0,"000012");return TGLFindPlayer(0);}
stock bool:Reply(s,const status[],deltaIssued=0,deltaExpiry=60,bool:bad=false,const telegram[]="4503599627370490"){
 new canonical[512],mac[65],claim[65]="dddddddddddddddddddddddddddddddddddddddddddddddddddddddddddddddd",nonce[65]="eeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeee";
 new issued=qaNow+deltaIssued,expires=qaNow+deltaExpiry;
 format(canonical,sizeof canonical,"RRP-QUEUE-RESP-1|%s|%s|%s|%d|%d|%s|%s|%s|%s|%s|%d|%d",TGLJob[s][TGL_REQUEST],TGLServer,TGLBoot,TGLJob[s][TGL_EPOCH],TGLJob[s][TGL_UID],TGLJob[s][TGL_ACTION],status,claim,telegram,nonce,expires,issued);
 TGL_HMACASCII(TGLServiceKey,canonical,mac);if(bad)mac[0]=mac[0]=='0'?'1':'0';
 return TGLHandleReply(s,TGLJob[s][TGL_SEQUENCE],TGLJob[s][TGL_REQUEST],TGLServer,TGLBoot,TGLJob[s][TGL_EPOCH],TGLJob[s][TGL_UID],TGLJob[s][TGL_ACTION],status,claim,telegram,nonce,expires,issued,mac);
}
forward Quit();public Quit(){SendRconCommand("exit");return 1;}
public OnGameModeInit(){
 TGLInit();QA(!TGLConfigured,"missing-config-disables-bridge");
 new cfgKey[65];TGLConfigInvalid=false;QA(TGLReadConfigValue("service_key=aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaab","service_key",cfgKey,sizeof cfgKey)==-1&&TGLConfigInvalid&&!cfgKey[0],"overlength-key-is-rejected-not-truncated");
 Reset();qaLogged[0]=false;Begin();QA(qaInserts==0,"UID-loaded-before-login-rejected");
 Reset();qaUID[0]=0;Begin();QA(qaInserts==0,"zero-UID-rejected");
 Reset();qaConnected[0]=false;Begin();QA(qaInserts==0,"disconnected-command-rejected");
 Reset();TGLReady=false;Begin();QA(qaInserts==0,"unready-backend-rejected");
 Reset();cmd_telegram(0,"12345");cmd_telegram(0,"12345a");cmd_telegram(0,"1234567");QA(qaInserts==0,"strict-six-digit-code");
 Reset();new s=Begin();QA(s>0&&qaInserts==1&&!strcmp(qaAction,"claim"),"leading-zero-code-queued");
 QA(strlen(qaArgument)==64&&strcmp(qaArgument,"000012")!=0,"no-raw-code-in-queue");
 printf("TGL_QUEUE_SAMPLE %s %d %d %s %s %d %s",qaRequest,qaEpoch,qaAccount,qaAction,qaArgument,qaIssued,qaMAC);
 QA(!Reply(s,"PROMPT",0,60,true)&&TGLJob[s][TGL_PENDING]&&qaPrompts==0,"bad-MAC-does-not-consume-or-show");
 QA(!Reply(s,"PROMPT",31)&&qaPrompts==0,"future-signed-response-rejected");
 QA(!Reply(s,"PROMPT",-61)&&qaPrompts==0,"stale-signed-response-rejected");
 QA(!Reply(s,"PROMPT",0,-1)&&qaPrompts==0,"expired-signed-response-rejected");
 QA(Reply(s,"PROMPT")&&qaPrompts==1&&TGLJob[s][TGL_PHASE]==TGL_PROMPT,"valid-large-Telegram-ID-prompt");
 QA(!Reply(s,"PROMPT")&&qaPrompts==1,"response-replay-rejected");
 new dialog=qaDialog[0],before=qaInserts;
 TGLDialog(0,dialog+1,1);QA(qaInserts==before&&TGLJob[s][TGL_PHASE]==TGL_PROMPT,"old-dialog-ID-ignored");
 TGLDialog(0,dialog,1);QA(!strcmp(qaAction,"approve")&&qaDialog[0]==INVALID_DIALOG_ID&&TGLJob[s][TGL_PHASE]==TGL_APPROVED,"own-current-dialog-single-approve");
 before=qaInserts;TGLDialog(0,dialog,1);QA(qaInserts==before&&TGLJob[s][TGL_ACTIVE],"duplicate-dialog-does-not-cancel");
 QA(Reply(s,"WAIT")&&!TGLJob[s][TGL_PENDING]&&qaLinked==0,"approve-not-final-link");
 TGLSubmit(s,"status",TGLJob[s][TGL_CLAIM]);QA(Reply(s,"CHECK")&&!strcmp(qaAction,"validate")&&qaLinked==0,"two-sided-ready-needs-fresh-game-validate");
 QA(Reply(s,"LINKED")&&qaLinked==1&&!TGLJob[s][TGL_ACTIVE],"validated-link-reported-once");
 Reset();s=Begin();Reply(s,"LINKED");QA(qaLinked==0,"LINKED-out-of-phase-not-accepted");
 Reset();s=Begin();Reply(s,"ALREADY_LINKED");QA(qaLinked==0&&!TGLJob[s][TGL_ACTIVE]&&qaPrompts==0,"existing-owned-pair-is-idempotent-not-new-link");
 Reset();s=Begin();Reply(s,"PROMPT",0,60,false,"0");QA(qaPrompts==0&&qaLinked==0,"invalid-Telegram-ID-not-displayed");
 Reset();s=Begin();new oldSequence=TGLJob[s][TGL_SEQUENCE];TGLSessionChanged(0);QA(!TGLJob[s][TGL_ACTIVE]&&!strcmp(qaAction,"cancel")&&!strcmp(qaArgument,"-")&&qaEpoch==7,"pending-claim-disconnect-context-cancel");
 qaTick+=10001;qaUID[0]=99;s=Begin();QA(s>0&&TGLJob[s][TGL_SEQUENCE]!=oldSequence,"reused-player-slot-new-request");
 new fake[65]="ffffffffffffffffffffffffffffffffffffffffffffffffffffffffffffffff";
 QA(!TGLHandleReply(s,oldSequence,TGLJob[s][TGL_REQUEST],TGLServer,TGLBoot,7,42,"claim","PROMPT",fake,"12345",fake,qaNow+60,qaNow,fake)&&qaPrompts==0,"stale-callback-reused-slot-rejected");
 Reset();s=Begin();qaUID[0]=777;QA(!Reply(s,"PROMPT")&&qaPrompts==0&&!TGLJob[s][TGL_ACTIVE],"UID-switch-invalidates-callback");
 Reset();s=Begin();Reply(s,"PROMPT");dialog=qaDialog[0];TGLDialog(0,dialog,0);QA(!TGLJob[s][TGL_ACTIVE]&&!strcmp(qaAction,"cancel"),"dialog-decline-cancels");
 Reset();s=Begin();Reply(s,"PROMPT");qaNow+=61;TGLDialog(0,qaDialog[0],1);QA(!TGLJob[s][TGL_ACTIVE]&&qaLinked==0,"expired-dialog-cannot-approve");qaNow-=61;
 Reset();qaTick=-2147483000;s=Begin();QA(s>0,"first-command-after-negative-tick-is-allowed");before=qaInserts;cmd_telegram(0,"000012");QA(qaInserts==before,"command-cooldown-enforced");
 Reset();TGLReady=false;TGLBeginBoot();QA(!strcmp(qaAction,"boot")&&qaEpoch==0&&qaAccount==0,"boot-has-no-player-identity");QA(Reply(0,"OK")&&TGLReady,"signed-boot-enables-module");TGLBeginBoot();QA(!strcmp(qaAction,"heartbeat"),"heartbeat-is-server-only");
 printf("TGL_STATE_QA total=%d failed=%d",qaTotal,qaFailed);SetTimer("Quit",50,false);return 1;}
'''
def main():
 stage=R/'state-qa';stage.mkdir(exist_ok=True);official=W/'work/crmp-mobile-rebase-20261206/runtime/official/open.mp-win-x86/Server';binary=official/'omp-server.exe'
 assert sha(binary)=='26b2c8a76fd1a7cf0177c0446fd425cebaa3322543e1d0c724a47f8d9a944097'
 for folder in('components','gamemodes','scriptfiles','plugins'):(stage/folder).mkdir(exist_ok=True)
 shutil.copy2(binary,stage/'omp-server.exe')
 for p in (official/'components').glob('*.dll'):shutil.copy2(p,stage/'components'/p.name)
 cfg=json.loads((official/'config.json').read_text('utf8'));cfg.update(announce=False,enable_query=False,max_players=1,max_bots=0,name='RRP isolated Telegram game fixtures')
 cfg['network'].update(bind='127.0.0.1',port=58409,use_lan_mode=True,allow_037_clients=True,use_omp_encryption=False)
 cfg['pawn'].update(main_scripts=['state 1'],side_scripts=[],legacy_plugins=[]);cfg['rcon'].update(enable=False,password='fixture-local-only-no-access')
 cfg['artwork'].update(enable=False,web_server_bind='127.0.0.1');cfg['logging'].update(log_chat=False,log_queries=False,log_cookies=False,file='runtime.log');(stage/'config.json').write_text(json.dumps(cfg,indent=2))
 (stage/'gamemodes/state.pwn').write_bytes(SOURCE.encode('cp1251'))
 (stage/'gamemodes/telegram_bridge.inc').write_bytes((R/'telegram_bridge.inc').read_text('utf8').encode('cp1251'));shutil.copy2(R/'tgl_sha256.inc',stage/'gamemodes/tgl_sha256.inc')
 compiler=W/'work/compiler/pawnc-3.10.10-windows/bin/pawncc.exe'
 run=subprocess.run([str(compiler),str(stage/'gamemodes/state.pwn'),'-i'+str(W/'work/server-new/pawno/include'),'-i'+str(stage/'gamemodes'),'-O1','-d2','-S4096','-o'+str(stage/'gamemodes/state.amx')],capture_output=True,creationflags=subprocess.CREATE_NO_WINDOW)
 (stage/'compile.log').write_bytes(run.stdout+run.stderr);assert run.returncode==0,'state-qa/compile.log'
 with socket.socket(socket.AF_INET,socket.SOCK_DGRAM)as sock:sock.bind(('127.0.0.1',58409))
 proc=subprocess.Popen([str(stage/'omp-server.exe')],cwd=stage,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,creationflags=subprocess.CREATE_NO_WINDOW)
 try:out=proc.communicate(timeout=20)[0]
 except subprocess.TimeoutExpired:proc.kill();out=proc.communicate()[0];raise RuntimeError('Owned Game fixture timeout')
 (stage/'process.log').write_bytes(out);found=re.search(rb'TGL_STATE_QA total=(\d+) failed=(\d+)',out);assert found,'state-qa/process.log';assert int(found[2])==0 and proc.returncode==0
 sample=re.search(rb'TGL_QUEUE_SAMPLE ([0-9a-f]{64}) (\d+) (\d+) (\w+) ([0-9a-f]{64}) (\d+) ([0-9a-f]{64})',out);assert sample
 request,epoch,uid,action,argument,issued,mac=[x.decode('ascii')for x in sample.groups()]
 expected_lookup=hmac.new(b'b'*64,b'000012',hashlib.sha256).hexdigest();assert argument==expected_lookup
 canonical='|'.join(('RRP-QUEUE-REQ-1',request,'moscow','c'*64,epoch,uid,action,argument,issued));assert hmac.new(b'a'*64,canonical.encode('ascii'),hashlib.sha256).hexdigest()==mac
 report={'schema':'rrp-telegram-actual-pawn-game-state-v1','passed':True,'checks':int(found[1])+2,'failed':int(found[2]),'actualProductionAdapterExecuted':True,'databaseBoundaryStubsOnly':True,'requestEnvelopeComparedToPythonHMAC':True,'distinctCodeLookupMACComparedToPython':True,'sourceSHA256':sha(R/'telegram_bridge.inc'),'cryptoSourceSHA256':sha(R/'tgl_sha256.inc'),'fixtureSHA256':sha(stage/'gamemodes/state.pwn'),'AMX_SHA256':sha(stage/'gamemodes/state.amx'),'runtimeSHA256':sha(binary),'runtimeBind':'127.0.0.1','runtimePort':58409,'runtimeStopped':True,'databaseUsed':False,'liveServerTouched':False,'productionLinkingVerified':False}
 (R/'game-state-verification.json').write_text(json.dumps(report,indent=2)+'\n');print(json.dumps(report))
if __name__=='__main__':main()
