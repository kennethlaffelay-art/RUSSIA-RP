"""Actual R39-6 native boundary against an already-running ROOT-owned fixture.
Only fake fixture credentials, forced127.0.0.1 and datadir/port lease are accepted.
"""
from pathlib import Path
import hashlib,hmac,json,queue,re,secrets,shutil,socket,subprocess,sys,threading,time,xml.etree.ElementTree as ET
R=Path(__file__).resolve().parent;G=R.parent;W=G.parents[2]
B=W/'work/crmp-mobile-rebase-20261206/runtime/official/mariadb-10.11.14-winx64/mariadb-10.11.14-winx64'
OFFICIAL=W/'work/crmp-mobile-rebase-20261206/runtime/official'
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def req(v,why):
 if not v:raise ValueError(why)
PWN=r'''
#include <a_samp>
#include <a_mysql>
#include "tgl_sha256.inc"
new primary,bridge,total,failed;
main(){}
stock QA(bool:ok,const label[]){total++;if(!ok){failed++;printf("TGL_NATIVE_FAIL %s",label);}return 1;}
forward Quit();public Quit(){if(bridge>0)mysql_close(bridge);if(primary>0)mysql_close(primary);SendRconCommand("exit");return 1;}
forward SelectReply();public SelectReply(){
 QA(cache_get_row_count(bridge)==1,"R39-cache-row-count");
 new request[65],server[33],boot[65],action[17],status[17],claim[65],telegram[21],nonce[65],mac[65];
 cache_get_field_content(0,"request_id",request,bridge,sizeof request);cache_get_field_content(0,"server_id",server,bridge,sizeof server);
 cache_get_field_content(0,"boot_id",boot,bridge,sizeof boot);cache_get_field_content(0,"action",action,bridge,sizeof action);cache_get_field_content(0,"status",status,bridge,sizeof status);
 cache_get_field_content(0,"claim_id",claim,bridge,sizeof claim);cache_get_field_content(0,"telegram_id",telegram,bridge,sizeof telegram);
 cache_get_field_content(0,"confirmation_nonce",nonce,bridge,sizeof nonce);cache_get_field_content(0,"mac",mac,bridge,sizeof mac);
 new epoch=cache_get_field_content_int(0,"session_epoch",bridge),uid=cache_get_field_content_int(0,"account_id",bridge);
 new issued=cache_get_field_content_int(0,"issued_at",bridge),expires=cache_get_field_content_int(0,"expires_at",bridge);
 QA(!strcmp(request,"@REQUEST@")&&!strcmp(server,"moscow")&&!strcmp(boot,"@BOOT@"),"response-identity-byte-exact");
 QA(epoch==7&&uid==101&&issued==@ISSUED@&&expires==@EXPIRES@,"R39-integer-cache-types");
 QA(!strcmp(telegram,"4503599627370490"),"large-Telegram-ID-kept-as-string");
 QA(!strcmp(action,"claim")&&!strcmp(status,"PROMPT")&&!strcmp(claim,"@CLAIM@")&&!strcmp(nonce,"@NONCE@"),"response-protocol-fields");
 new canonical[512],expected[65];
 format(canonical,sizeof canonical,"RRP-QUEUE-RESP-1|%s|%s|%s|%d|%d|%s|%s|%s|%s|%s|%d|%d",request,server,boot,epoch,uid,action,status,claim,telegram,nonce,expires,issued);
 QA(TGL_HMACASCII("aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa",canonical,expected)&&TGL_EqualMAC(expected,mac),"R39-roundtrip-response-HMAC");
 printf("TGL_NATIVE_QA total=%d failed=%d primary=%d bridge=%d",total,failed,primary,bridge);SetTimer("Quit",50,false);return 1;
}
forward Inserted();public Inserted(){
 QA(mysql_errno(bridge)==0&&cache_affected_rows(bridge)==1,"R39-async-INSERT-accepted");
 new query[420];
 mysql_format(bridge,query,sizeof query,"SELECT request_id,server_id,boot_id,session_epoch,account_id,action,status,claim_id,telegram_id,confirmation_nonce,expires_at,issued_at,mac FROM miniapp_game_responses WHERE request_id='%e' AND server_id='%e' AND boot_id='%e' LIMIT 1","@REQUEST@","moscow","@BOOT@");
 QA(mysql_tquery(bridge,query,"SelectReply")!=0,"R39-response-query-enqueued");return 1;
}
forward WaitObserved();public WaitObserved(){
 if(!fexist("connections-counted"))return 1;
 new File:f=fopen("request-started",io_write);if(f)fclose(f);
 new argument[65],canonical[512],mac[65],query[1150];
 QA(TGL_HMACASCII("bbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbb","000012",argument),"lookup-MAC-computed");
 format(canonical,sizeof canonical,"RRP-QUEUE-REQ-1|@REQUEST@|moscow|@BOOT@|7|101|claim|%s|@ISSUED@",argument);
 QA(TGL_HMACASCII("aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa",canonical,mac),"request-MAC-computed");
 mysql_format(bridge,query,sizeof query,"INSERT INTO miniapp_game_requests(request_id,server_id,boot_id,session_epoch,account_id,action,argument,issued_at,mac) VALUES('%e','%e','%e',%d,%d,'%e','%e',%d,'%e')","@REQUEST@","moscow","@BOOT@",7,101,"claim",argument,@ISSUED@,mac);
 QA(mysql_tquery(bridge,query,"Inserted")!=0,"R39-signed-request-enqueued");KillTimer(waiter);return 1;
}
new waiter;
public OnGameModeInit(){
 mysql_log(LOG_ERROR|LOG_WARNING);
 primary=mysql_connect("127.0.0.1","rrp_primary_native","fixture_game","Fixture_primary_only",@PORT@,false,1);
 QA(primary==1&&mysql_errno(primary)==0,"main-database-keeps-handle1");
 bridge=mysql_connect("127.0.0.1","rrp_game_linker","fixture_bridge","Fixture_game_only",@PORT@,false,1);
 QA(bridge>1&&mysql_errno(bridge)==0,"queue-database-distinct-handle");
 printf("TGL_NATIVE_CONNECTED primary=%d bridge=%d",primary,bridge);
 waiter=SetTimer("WaitObserved",100,true);return 1;
}
'''
def main():
 req(len(sys.argv)==2,'Usage: run.py ROOT-owned-fixture.json')
 fp=Path(sys.argv[1]).resolve();project=G.parent.resolve()
 req(fp.name=='fixture.json'and fp.parent.name.startswith('local-sql-qa-')and fp.is_relative_to(project),'Only owned local SQL fixture accepted')
 fixture=json.loads(fp.read_text('utf8'));req(fixture.get('ownedLocalFixture')is True,'Owned fixture marker missing')
 port=fixture['port'];req(type(port)is int and 1024<port<65536 and port!=3306,'Unsafe fixture port')
 data=(fp.parent/'data').resolve();rootcnf=fp.parent/'root.cnf';ca=Path(fixture['ca']).resolve()
 req(ca.parent==fp.parent and ca.name=='ca.pem','Unexpected CA path')
 req(rootcnf.read_text('utf8')=='[client]\nuser=root\npassword=Fixture_root_only\n','Refusing real credentials')
 stage=R/('run-'+secrets.token_hex(4));stage.mkdir()
 client=[str(B/'bin/mariadb.exe'),'--defaults-extra-file='+str(rootcnf),'--protocol=tcp','--host=127.0.0.1','--port='+str(port),'--ssl','--ssl-ca='+str(ca),'--ssl-verify-server-cert','--default-character-set=utf8mb4']
 def sql(query,label,xml=False):
  args=client+(['--xml']if xml else[])+['--execute',query]
  p=subprocess.run(args,capture_output=True,timeout=12,creationflags=subprocess.CREATE_NO_WINDOW);(stage/(label+'.log')).write_bytes(p.stdout+p.stderr);req(p.returncode==0,'Owned SQL query failed: '+label);return p.stdout
 identity=ET.fromstring(sql('SELECT @@datadir AS datadir,@@port AS port','identity',True)).find('row');values={f.attrib['name']:f.text for f in identity.findall('field')}
 req(Path(values['datadir']).resolve()==data and int(values['port'])==port,'Refusing SQL changes against unowned server')
 request=secrets.token_hex(32);boot=secrets.token_hex(32);claim=secrets.token_hex(32);nonce=secrets.token_hex(32);issued=int(time.time());expires=issued+60
 response={'request_id':request,'server_id':'moscow','boot_id':boot,'session_epoch':7,'account_id':101,'action':'claim','status':'PROMPT','claim_id':claim,'telegram_id':'4503599627370490','confirmation_nonce':nonce,'expires_at':expires,'issued_at':issued}
 canonical='RRP-QUEUE-RESP-1|'+'|'.join(map(str,response.values()));mac=hmac.new(b'a'*64,canonical.encode('ascii'),hashlib.sha256).hexdigest()
 setup="ALTER USER 'rrp_game_linker'@'127.0.0.1' WITH MAX_USER_CONNECTIONS 3; CREATE USER 'rrp_primary_native'@'127.0.0.1' IDENTIFIED BY 'Fixture_primary_only' WITH MAX_USER_CONNECTIONS 3; GRANT SELECT(id) ON fixture_game.accounts TO 'rrp_primary_native'@'127.0.0.1';"
 setup+='INSERT INTO fixture_bridge.miniapp_game_responses('+','.join(response)+',mac) VALUES('+','.join("'"+str(v)+"'"for v in response.values())+",'"+mac+"');"
 sql(setup,'owned-only-role-and-response')
 mysql=OFFICIAL/'mysql-R39-6-win32';runtime=OFFICIAL/'open.mp-win-x86/Server'
 pins={mysql/'plugins/mysql.dll':'42a7b7a41a82b101e8ffb754d1021778efe00fcacf926db4b243dcaa8c609a8c',mysql/'libmysql.dll':'b69732131db1ad326556d65559ac3fd37f52a5f833a776d69c01bdf4574f5107',runtime/'omp-server.exe':'26b2c8a76fd1a7cf0177c0446fd425cebaa3322543e1d0c724a47f8d9a944097'}
 req(all(sha(p)==digest for p,digest in pins.items()),'Official runtime/plugin bytes changed')
 for folder in('components','gamemodes','scriptfiles','plugins'):(stage/folder).mkdir()
 shutil.copy2(mysql/'plugins/mysql.dll',stage/'plugins/mysql.dll');shutil.copy2(mysql/'libmysql.dll',stage/'libmysql.dll');shutil.copy2(runtime/'omp-server.exe',stage/'omp-server.exe')
 for p in (runtime/'components').glob('*.dll'):shutil.copy2(p,stage/'components'/p.name)
 cfg=json.loads((runtime/'config.json').read_text('utf8'));cfg.update(announce=False,enable_query=False,max_players=1,max_bots=0,name='RRP owned native MySQL transport fixture')
 cfg['network'].update(bind='127.0.0.1',port=58411,use_lan_mode=True,allow_037_clients=True,use_omp_encryption=False)
 cfg['pawn'].update(main_scripts=['native 1'],side_scripts=[],legacy_plugins=['mysql']);cfg['rcon'].update(enable=False,password='fixture-local-only-no-access')
 cfg['artwork'].update(enable=False,web_server_bind='127.0.0.1');cfg['logging'].update(log_chat=False,log_queries=False,log_cookies=False,file='runtime.log');(stage/'config.json').write_text(json.dumps(cfg))
 source=PWN
 for key,value in{'PORT':port,'REQUEST':request,'BOOT':boot,'CLAIM':claim,'NONCE':nonce,'ISSUED':issued,'EXPIRES':expires}.items():source=source.replace('@'+key+'@',str(value))
 # Pawn requires the timer identifier to be declared before the stock body.
 source=source.replace('new primary,bridge,total,failed;','new primary,bridge,total,failed,waiter;').replace('\nnew waiter;','')
 (stage/'gamemodes/native.pwn').write_text(source,encoding='ascii');shutil.copy2(G/'tgl_sha256.inc',stage/'gamemodes/tgl_sha256.inc')
 compiler=W/'work/compiler/pawnc-3.10.10-windows/bin/pawncc.exe'
 p=subprocess.run([str(compiler),str(stage/'gamemodes/native.pwn'),'-i'+str(mysql/'pawno/include'),'-i'+str(W/'work/server-new/pawno/include'),'-i'+str(stage/'gamemodes'),'-O1','-d2','-S4096','-o'+str(stage/'gamemodes/native.amx')],capture_output=True,creationflags=subprocess.CREATE_NO_WINDOW)
 (stage/'compile.log').write_bytes(p.stdout+p.stderr);req(p.returncode==0,'Native fixture compile failed')
 with socket.socket(socket.AF_INET,socket.SOCK_DGRAM)as sock:sock.bind(('127.0.0.1',58411))
 proc=subprocess.Popen([str(stage/'omp-server.exe')],cwd=stage,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,creationflags=subprocess.CREATE_NO_WINDOW)
 events=queue.Queue();lines=[]
 def reader():
  for line in iter(proc.stdout.readline,b''):lines.append(line);events.put(line)
 thread=threading.Thread(target=reader,daemon=True);thread.start();result=None;observed=None;deadline=time.monotonic()+25
 try:
  while time.monotonic()<deadline:
   try:line=events.get(timeout=.25)
   except queue.Empty:
    if proc.poll()is not None:break
    continue
   if b'TGL_NATIVE_CONNECTED'in line:
    raw=sql("SELECT USER,COUNT(*) AS n FROM information_schema.PROCESSLIST WHERE USER IN('rrp_primary_native','rrp_game_linker') GROUP BY USER",'physical-connections',True)
    observed={}
    for row in ET.fromstring(raw).findall('row'):
     row={f.attrib['name']:f.text for f in row.findall('field')};observed[row['USER']]=int(row['n'])
    req(0<observed.get('rrp_game_linker',0)<=3 and 0<observed.get('rrp_primary_native',0)<=3,'R39 exceeds role connection cap or failed')
    (stage/'scriptfiles/connections-counted').write_text('owned-observation-complete')
   found=re.search(rb'TGL_NATIVE_QA total=(\d+) failed=(\d+) primary=(\d+) bridge=(\d+)',line)
   if found:result=[int(v)for v in found.groups()];break
  req(result is not None,'No native fixture result (check process.log)');proc.wait(timeout=5);req(proc.returncode==0 and result[1]==0,'Native fixture checks failed')
 finally:
  if proc.poll()is None:proc.kill();proc.wait()
  thread.join(timeout=1);(stage/'process.log').write_bytes(b''.join(lines))
 record=ET.fromstring(sql("SELECT request_id,server_id,boot_id,session_epoch,account_id,action,argument,issued_at,mac FROM fixture_bridge.miniapp_game_requests WHERE request_id='"+request+"'",'stored-request',True)).find('row');req(record is not None,'R39 request not stored')
 stored={f.attrib['name']:f.text for f in record.findall('field')};expected_lookup=hmac.new(b'b'*64,b'000012',hashlib.sha256).hexdigest();req(stored['argument']==expected_lookup,'Stored lookup MAC differs')
 req(hmac.new(b'a'*64,('RRP-QUEUE-REQ-1|'+'|'.join(stored[k]for k in('request_id','server_id','boot_id','session_epoch','account_id','action','argument','issued_at'))).encode('ascii'),hashlib.sha256).hexdigest()==stored['mac'],'Stored request signature differs')
 report={'schema':'rrp-actual-R39-native-local-transport-v1','status':'passed','checks':result[0]+4,'failed':0,'actualR39NativePluginExecuted':True,'actualMySQLInsertAndCacheSelect':True,'maxUserConnections':3,'physicalConnectionsObserved':observed,'primaryHandle':result[2],'bridgeHandle':result[3],'sameHostLoopbackOnly':True,'ownedDatadirIdentityVerifiedBeforeDDL':True,'productionDatabaseTouched':False,'originalCredentialsRead':False,'fakeFixtureCredentialsOnly':True,'wholeProductionGameModeStarted':False,'ownedPawnRuntimeStopped':True,'pluginSHA256':pins[mysql/'plugins/mysql.dll'],'libmysqlSHA256':pins[mysql/'libmysql.dll'],'fixtureAMX_SHA256':sha(stage/'gamemodes/native.amx'),'stage':str(stage)}
 (R/'verification.json').write_text(json.dumps(report,indent=2)+'\n');print(json.dumps(report))
if __name__=='__main__':main()
