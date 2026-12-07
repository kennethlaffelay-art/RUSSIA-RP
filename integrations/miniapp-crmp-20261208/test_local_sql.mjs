import assert from 'node:assert/strict';
import {readFileSync,writeFileSync} from 'node:fs';
import {createRequire} from 'node:module';
import {randomBytes} from 'node:crypto';
import {poolOptions} from './backend/config.mjs';
import {verifyGameDatabaseRole,GAME_COLUMN_ALLOWLIST} from './backend/db-role-policy.mjs';
import {ReadOnlyGameRepository,SQL} from './backend/game-repository.mjs';
import {IntegrationStore} from './backend/store.mjs';
import {QueueWorker} from './backend/queue-worker.mjs';
import {REQUEST_FIELDS,canonicalRequest,canonicalResponse,serviceCodeMAC} from './backend/queue-protocol.mjs';
import {mac,constantHex} from './backend/auth.mjs';
const require=createRequire(new URL('./backend/package.json',import.meta.url));
const mysql=require('mysql2/promise');
const fixture=JSON.parse(readFileSync(process.argv[2],'utf8'));
assert.equal(fixture.ownedLocalFixture,true);
const env={DB_HOST:'127.0.0.1',DB_SSL_SERVER_NAME:'localhost',DB_PORT:String(fixture.port),DB_USER:'rrp_miniapp_ro',DB_PASSWORD:'Fixture_readonly_only',DB_NAME:'fixture_game',DB_SSL_CA_FILE:fixture.ca,
 BRIDGE_DB_HOST:'127.0.0.1',BRIDGE_DB_SSL_SERVER_NAME:'localhost',BRIDGE_DB_PORT:String(fixture.port),BRIDGE_DB_USER:'rrp_api_linker',BRIDGE_DB_PASSWORD:'Fixture_api_only',BRIDGE_DB_NAME:'fixture_bridge',BRIDGE_DB_SSL_CA_FILE:fixture.ca};
const ro=mysql.createPool(poolOptions(env));const queue=mysql.createPool(poolOptions(env,'BRIDGE_DB_'));
const game=mysql.createPool({host:'127.0.0.1',port:fixture.port,user:'rrp_game_linker',password:'Fixture_game_only',database:'fixture_bridge',connectionLimit:1});
const admin=mysql.createPool({...poolOptions({...env,DB_USER:'root',DB_PASSWORD:'Fixture_root_only'}),connectionLimit:1});
const store=new IntegrationStore(':memory:');const key='a'.repeat(64),lookup='b'.repeat(64),pepper='c'.repeat(64);
let now=1796680000;const checks=[];
const repo=new ReadOnlyGameRepository(ro);
const worker=new QueueWorker({pool:queue,store,gameRepository:repo,serverId:'moscow',serviceKey:key,pepper,clock:()=>now});
async function check(name,fn){console.log(JSON.stringify({checking:name}));await fn();checks.push(name);}
async function denied(pool,sql){await assert.rejects(pool.execute(sql),e=>[1142,1143,1044,1227,1370].includes(e.errno));}
const bootId='d'.repeat(64);let replay;
async function request(action,argument='-',account=0,epoch=0){
 const r={request_id:randomBytes(32).toString('hex'),server_id:'moscow',boot_id:bootId,session_epoch:epoch,account_id:account,action,argument,issued_at:now};r.mac=mac(key,canonicalRequest(r));
 const columns=[...REQUEST_FIELDS,'mac'];await game.execute(`INSERT INTO miniapp_game_requests(${columns.map(k=>'`'+k+'`').join(',')}) VALUES(${columns.map(()=>'?').join(',')})`,columns.map(k=>r[k]));
 await worker.drain();const[rows]=await game.execute('SELECT * FROM miniapp_game_responses WHERE request_id=?',[r.request_id]);assert.equal(rows.length,1);const response=rows[0];assert(constantHex(response.mac,mac(key,canonicalResponse(response))));replay=r;return response;
}
try{
 const [owned]=await admin.execute('SELECT @@datadir AS datadir,@@port AS port');
 assert.equal(owned[0].datadir.replaceAll('\\','/').replace(/\/$/,''),fixture.datadir.replaceAll('\\','/').replace(/\/$/,''));
 assert.equal(Number(owned[0].port),fixture.port);
 await check('startup accepts exact production column SELECT role on real MariaDB',async()=>assert.equal(await verifyGameDatabaseRole(ro,'fixture_game'),true));
 await check('startup rejects existing root and queue credentials before readiness',async()=>{for(const pool of [admin,queue,game])await assert.rejects(verifyGameDatabaseRole(pool,'fixture_game'),{code:'GAME_DB_ROLE_REJECTED'});});
 async function rejectAddedGrant(name,grant,revoke){await check(name,async()=>{await admin.execute(grant);try{await assert.rejects(verifyGameDatabaseRole(ro,'fixture_game'),{code:'GAME_DB_ROLE_REJECTED'});}finally{await admin.execute(revoke);for(const [table,columns]of Object.entries(GAME_COLUMN_ALLOWLIST))await admin.execute(`GRANT SELECT (${columns.map(c=>'`'+c+'`').join(',')}) ON fixture_game.${table} TO 'rrp_miniapp_ro'@'127.0.0.1'`);}assert.equal(await verifyGameDatabaseRole(ro,'fixture_game'),true);});}
 await rejectAddedGrant('startup rejects table-wide SELECT even without write privilege',"GRANT SELECT ON fixture_game.accounts TO 'rrp_miniapp_ro'@'127.0.0.1'","REVOKE SELECT ON fixture_game.accounts FROM 'rrp_miniapp_ro'@'127.0.0.1'");
 await rejectAddedGrant('startup rejects schema-wide mutation privilege',"GRANT UPDATE ON fixture_game.* TO 'rrp_miniapp_ro'@'127.0.0.1'","REVOKE UPDATE ON fixture_game.* FROM 'rrp_miniapp_ro'@'127.0.0.1'");
 await rejectAddedGrant('startup rejects extra private password column SELECT',"GRANT SELECT(password) ON fixture_game.accounts TO 'rrp_miniapp_ro'@'127.0.0.1'","REVOKE SELECT(password) ON fixture_game.accounts FROM 'rrp_miniapp_ro'@'127.0.0.1'");
 await rejectAddedGrant('startup rejects global administrative privilege',"GRANT PROCESS ON *.* TO 'rrp_miniapp_ro'@'127.0.0.1'","REVOKE PROCESS ON *.* FROM 'rrp_miniapp_ro'@'127.0.0.1'");
 await admin.execute('CREATE ROLE fixture_dormant_role');
 await rejectAddedGrant('startup rejects applicable dormant role',"GRANT fixture_dormant_role TO 'rrp_miniapp_ro'@'127.0.0.1'","REVOKE fixture_dormant_role FROM 'rrp_miniapp_ro'@'127.0.0.1'");
 await rejectAddedGrant('startup detects implicit broad PUBLIC privilege on MariaDB',"GRANT SELECT ON fixture_game.accounts TO PUBLIC","REVOKE SELECT ON fixture_game.accounts FROM PUBLIC");
 await check('strict TLS1.2+ production pool establishes verified local fixture identity',async()=>{const[rows]=await ro.execute("SHOW SESSION STATUS LIKE 'Ssl_version'");assert.match(rows[0].Value,/^TLSv1\.[23]$/);});
 await check('all allowlisted repository SELECTs fit restricted live-shaped schema',async()=>{for(const[name,sql]of Object.entries(SQL)){const params=(sql.match(/\?/g)||[]).map(()=>101);await ro.execute(sql,params);}});
 await check('only named diagnostic identity is selected',async()=>assert.deepEqual(await repo.identity('101'),{id:'101',nickname:'Fixture_User'}));
 await check('real saved-value projection reads fake fixture account correctly',async()=>{const s=await repo.snapshot('101',now);assert.equal(s.account.id,'101');assert.equal(s.account.nickname,'Fixture_User');assert.equal(s.snapshot.liveOnlineProvided,false);});
 await check('RO cannot SELECT password or all account columns',async()=>{await denied(ro,'SELECT password FROM accounts LIMIT 0');await denied(ro,'SELECT * FROM accounts LIMIT 0');});
 await check('RO cannot mutate gameplay or create table',async()=>{await denied(ro,'UPDATE accounts SET money=money WHERE 1=0');await denied(ro,'CREATE TABLE forbidden_fixture_write(id INT)');});
 await check('RO cannot read bridge queue',async()=>await denied(ro,'SELECT * FROM fixture_bridge.miniapp_game_requests LIMIT 0'));
 await check('Game role cannot write replies or touch game account',async()=>{await denied(game,"DELETE FROM miniapp_game_responses WHERE 1=0");await denied(game,'SELECT id FROM fixture_game.accounts LIMIT 0');});
 await check('backend queue role cannot touch game accounts',async()=>await denied(queue,'SELECT id FROM fixture_game.accounts LIMIT 0'));
 await check('real SQL queue boot response accepted',async()=>assert.equal((await request('boot')).status,'OK'));
 const tg='2147483999';store.createSession({telegramId:tg,firstName:'Fixture',username:null,replayDigest:'e'.repeat(64),replayExpiresAt:now+331},now);
 const challenge=store.createChallenge(tg,'moscow',now,lookup,pepper);let prompt;
 await check('HMAC-only claim traverses real SQL and private SQLite',async()=>{prompt=await request('claim',serviceCodeMAC(lookup,'moscow',challenge.code),101,1);assert.equal(prompt.status,'PROMPT');assert.equal(prompt.telegram_id,tg);assert.equal(store.get('SELECT COUNT(*) AS n FROM links').n,0);});
 await check('Game approval alone does not bind',async()=>{assert.equal((await request('approve',`${prompt.claim_id}:${prompt.confirmation_nonce}`,101,1)).status,'WAIT');assert.equal(store.get('SELECT COUNT(*) AS n FROM links').n,0);});
 store.confirmChallenge(challenge.id,tg,now);let ready;
 await check('two approvals still wait for fresh Game validation',async()=>{ready=await request('status',prompt.claim_id,101,1);assert.equal(ready.status,'CHECK');assert.equal(store.get('SELECT COUNT(*) AS n FROM links').n,0);});
 await check('fresh validated context commits exactly one real binding',async()=>{assert.equal((await request('validate',`${prompt.claim_id}:${ready.confirmation_nonce}`,101,1)).status,'LINKED');assert.equal(store.get('SELECT COUNT(*) AS n FROM links').n,1);});
 await check('same request replay remains idempotent across real queue delivery',async()=>{const columns=[...REQUEST_FIELDS,'mac'];await game.execute(`INSERT INTO miniapp_game_requests(${columns.map(k=>'`'+k+'`').join(',')}) VALUES(${columns.map(()=>'?').join(',')})`,columns.map(k=>replay[k]));await worker.drain();assert.equal(store.get('SELECT COUNT(*) AS n FROM links').n,1);});
 writeFileSync(fixture.result,JSON.stringify({status:'passed',checks:checks.length,names:checks,actualSQLServer:true,actualProductionPoolFactory:true,TLSCertificateIdentityVerified:true,actualRolePrivilegesVerified:true,actualSQLiteStore:true,actualGameSQLProjection:true,actualSignedQueueWorker:true,productionNetworkOrDatabaseTouched:false,allPlayerRowsSynthetic:true,physicalGameConnectionVerified:false},null,2)+'\n');
 console.log(JSON.stringify({status:'passed',checks:checks.length}));
}finally{await worker.stop();store.close();await Promise.all([ro.end(),queue.end(),game.end(),admin.end()]);}
