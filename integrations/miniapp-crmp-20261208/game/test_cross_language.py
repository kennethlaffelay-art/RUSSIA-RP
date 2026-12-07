from pathlib import Path
import hashlib,importlib.util,json,queue,re,shutil,socket,subprocess,tempfile,threading,time
R=Path(__file__).resolve().parent;W=R.parents[2]
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def main():
 locked=[R/'telegram_bridge.inc',R/'tgl_sha256.inc']+[R.parent/'backend'/n for n in('queue-protocol.mjs','store.mjs','auth.mjs')]
 source_locks={str(p):sha(p)for p in locked}
 spec=importlib.util.spec_from_file_location('tgl_state_fixture',R/'test_game_state.py');mod=importlib.util.module_from_spec(spec);spec.loader.exec_module(mod)
 source=mod.SOURCE.split('forward Quit();public Quit()')[0]
 old='qaInserts++;format(qaRequest,65,'
 new='printf("TGL_CROSS_REQ|%s|moscow|cccccccccccccccccccccccccccccccccccccccccccccccccccccccccccccccc|%d|%d|%s|%s|%d|%s",request,epoch,uid,action,argument,issued,mac);qaInserts++;format(qaRequest,65,'
 assert source.count(old)==1;source=source.replace(old,new)
 source+=r'''
new qaFields[13][131],qaBadBoot,qaReplayPrompt,qaDone;
forward Quit();public Quit(){SendRconCommand("exit");return 1;}
stock Split(const line[]){new field,index;for(new i=0;line[i]&&line[i]!='\r'&&line[i]!='\n';i++){
 if(line[i]=='|'){qaFields[field][index]=0;field++;index=0;if(field>=13)return 0;}
 else {if(index>=130)return 0;qaFields[field][index++]=line[i];}}
 qaFields[field][index]=0;return field==12;}
stock bool:Apply(s,bool:tamper=false){new epoch,uid,expires,issued;
 if(!TGLUnsigned(qaFields[3],epoch)||!TGLUnsigned(qaFields[4],uid)||!TGLUnsigned(qaFields[10],expires)||!TGLUnsigned(qaFields[11],issued))return false;
 new mac[65];format(mac,65,"%s",qaFields[12]);if(tamper)mac[0]=mac[0]=='0'?'1':'0';
 return TGLHandleReply(s,TGLJob[s][TGL_SEQUENCE],qaFields[0],qaFields[1],qaFields[2],epoch,uid,qaFields[5],qaFields[6],qaFields[7],qaFields[8],qaFields[9],expires,issued,mac);}
forward CrossTick();public CrossTick(){
 for(new s=0;s<TGL_SLOTS;s++)if(TGLJob[s][TGL_ACTIVE]&&TGLJob[s][TGL_PENDING]){
  new path[100];format(path,sizeof path,"qa/%s.reply",TGLJob[s][TGL_REQUEST]);if(!fexist(path))continue;
  new File:f=fopen(path,io_read),line[1024];if(!f)continue;fread(f,line);fclose(f);if(!Split(line))continue;
  if(s==0&&!qaBadBoot){QA(!Apply(s,true)&&!TGLReady,"real-Node-boot-tamper-rejected");qaBadBoot=1;}
  new wasPrompt=qaPrompts;
  QA(Apply(s),"real-Node-response-accepted");
  if(qaPrompts>wasPrompt&&!qaReplayPrompt){QA(!Apply(s)&&qaPrompts==wasPrompt+1,"real-Node-PROMPT-replay-rejected");qaReplayPrompt=1;}
 }
 if(TGLReady&&!qaDone){
  qaDone=1;new File:cf=fopen("qa_code.txt",io_read),code[8];fread(cf,code);fclose(cf);cmd_telegram(0,code);
 }
 new s=TGLFindPlayer(0);
 if(s>0&&!TGLJob[s][TGL_PENDING]){
  if(TGLJob[s][TGL_PHASE]==TGL_PROMPT){TGLDialog(0,qaDialog[0],1);QA(qaLinked==0,"game-approve-not-link");}
  else if(TGLJob[s][TGL_PHASE]==TGL_APPROVED)TGLSubmit(s,"status",TGLJob[s][TGL_CLAIM]);
 }
 if(qaLinked==1){QA(TGLReady&&qaBadBoot&&qaReplayPrompt,"cross-flow-guards-and-ready");printf("TGL_CROSS_QA total=%d failed=%d",qaTotal,qaFailed);SetTimer("Quit",50,false);return 1;}
 return 1;
}
public OnGameModeInit(){Reset();TGLReady=false;TGLBeginBoot();SetTimer("CrossTick",100,true);return 1;}
'''
 stage=Path(tempfile.mkdtemp(prefix='cross-',dir=R));official=W/'work/crmp-mobile-rebase-20261206/runtime/official/open.mp-win-x86/Server';binary=official/'omp-server.exe'
 assert sha(binary)=='26b2c8a76fd1a7cf0177c0446fd425cebaa3322543e1d0c724a47f8d9a944097'
 for folder in('components','gamemodes','scriptfiles/qa','plugins'):(stage/folder).mkdir(parents=True,exist_ok=True)
 shutil.copy2(binary,stage/'omp-server.exe')
 for p in (official/'components').glob('*.dll'):shutil.copy2(p,stage/'components'/p.name)
 cfg=json.loads((official/'config.json').read_text('utf8'));cfg.update(announce=False,enable_query=False,max_players=1,max_bots=0,name='RRP actual Pawn Node signed bridge flow')
 cfg['network'].update(bind='127.0.0.1',port=58410,use_lan_mode=True,allow_037_clients=True,use_omp_encryption=False)
 cfg['pawn'].update(main_scripts=['cross 1'],side_scripts=[],legacy_plugins=[]);cfg['rcon'].update(enable=False,password='fixture-local-only-no-access')
 cfg['artwork'].update(enable=False,web_server_bind='127.0.0.1');cfg['logging'].update(log_chat=False,log_queries=False,log_cookies=False,file='runtime.log');(stage/'config.json').write_text(json.dumps(cfg,indent=2))
 (stage/'gamemodes/cross.pwn').write_bytes(source.encode('cp1251'))
 (stage/'gamemodes/telegram_bridge.inc').write_bytes((R/'telegram_bridge.inc').read_text('utf8').encode('cp1251'));shutil.copy2(R/'tgl_sha256.inc',stage/'gamemodes/tgl_sha256.inc')
 compiler=W/'work/compiler/pawnc-3.10.10-windows/bin/pawncc.exe';node=Path.home()/'.cache/codex-runtimes/codex-primary-runtime/dependencies/node/bin/node.exe'
 run=subprocess.run([str(compiler),str(stage/'gamemodes/cross.pwn'),'-i'+str(W/'work/server-new/pawno/include'),'-i'+str(stage/'gamemodes'),'-O1','-d2','-S4096','-o'+str(stage/'gamemodes/cross.amx')],capture_output=True,creationflags=subprocess.CREATE_NO_WINDOW)
 (stage/'compile.log').write_bytes(run.stdout+run.stderr);assert run.returncode==0,'cross compile.log'
 backend=subprocess.Popen([str(node),str(R/'cross_backend_driver.mjs'),str(stage)],stdin=subprocess.PIPE,stdout=subprocess.PIPE,stderr=subprocess.PIPE,creationflags=subprocess.CREATE_NO_WINDOW,text=True,encoding='utf8')
 assert json.loads(backend.stdout.readline())['ready']
 with socket.socket(socket.AF_INET,socket.SOCK_DGRAM)as sock:sock.bind(('127.0.0.1',58410))
 proc=subprocess.Popen([str(stage/'omp-server.exe')],cwd=stage,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,creationflags=subprocess.CREATE_NO_WINDOW)
 events=queue.Queue();lines=[]
 def reader():
  for line in iter(proc.stdout.readline,b''):lines.append(line);events.put(line)
 thread=threading.Thread(target=reader,daemon=True);thread.start();transcript=[];result=None;deadline=time.monotonic()+25
 try:
  while time.monotonic()<deadline:
   try:line=events.get(timeout=.25)
   except queue.Empty:
    if proc.poll()is not None:break
    continue
   if b'TGL_CROSS_REQ|'in line:
    fields=line.split(b'TGL_CROSS_REQ|',1)[1].strip().decode('ascii').split('|');assert len(fields)==9
    request=dict(zip(('request_id','server_id','boot_id','session_epoch','account_id','action','argument','issued_at','mac'),fields))
    backend.stdin.write(json.dumps(request)+'\n');backend.stdin.flush();answer=json.loads(backend.stdout.readline());response=answer['response']
    record='|'.join(str(response[k])for k in('request_id','server_id','boot_id','session_epoch','account_id','action','status','claim_id','telegram_id','confirmation_nonce','expires_at','issued_at','mac'))
    (stage/'scriptfiles/qa'/(request['request_id']+'.reply')).write_text(record,encoding='ascii')
    transcript.append({'action':request['action'],'status':response['status'],'linkCount':answer['linkCount']})
   m=re.search(rb'TGL_CROSS_QA total=(\d+) failed=(\d+)',line)
   if m:result=(int(m[1]),int(m[2]));break
  if result is None:raise RuntimeError('No joint flow result')
  proc.wait(timeout=5);assert proc.returncode==0 and result[1]==0
 finally:
  if proc.poll()is None:proc.kill();proc.wait()
  backend.stdin.close()
  try:backend.wait(timeout=5)
  except subprocess.TimeoutExpired:backend.kill();backend.wait()
  thread.join(timeout=1);(stage/'process.log').write_bytes(b''.join(lines));(stage/'backend.log').write_text(backend.stderr.read(),encoding='utf8')
 assert [x['action']for x in transcript]==['boot','claim','approve','status','validate'],transcript
 assert [x['status']for x in transcript]==['OK','PROMPT','WAIT','CHECK','LINKED'],transcript
 assert transcript[-1]['linkCount']==1 and all(x['linkCount']==0 for x in transcript[:-1])
 assert all(sha(p)==source_locks[str(p)]for p in locked),'Source raced joint fixture'
 report={'schema':'rrp-telegram-actual-pawn-node-joint-flow-v1','passed':True,'checks':result[0]+3,'transcript':transcript,'actualProductionPawnAdapterExecuted':True,'actualNodeQueueVerifierExecuted':True,'actualIntegrationStoreSQLiteExecuted':True,'MySQLQueueTransportTested':False,'gameIdentityLookupStubbedOnly':True,'syntheticTelegramUserAndCodeOnly':True,'productionNetworkTouched':False,'runtimeStopped':True,'backendStopped':True,'sourceLocksVerifiedBeforeAndAfter':True,'sourceSHA256':sha(R/'telegram_bridge.inc'),'cryptoSHA256':sha(R/'tgl_sha256.inc'),'backendSourceSHA256':{n:sha(R.parent/'backend'/n)for n in('queue-protocol.mjs','store.mjs','auth.mjs')},'fixtureSHA256':sha(stage/'gamemodes/cross.pwn'),'AMX_SHA256':sha(stage/'gamemodes/cross.amx'),'stage':str(stage)}
 (R/'backend-cross-language-verification.json').write_text(json.dumps(report,indent=2)+'\n');print(json.dumps(report))
if __name__=='__main__':main()
