import test from 'node:test';
import assert from 'node:assert/strict';
import { createServer } from 'node:http';
import { createHmac } from 'node:crypto';
import { createCrmpApi } from '../http-api.mjs';
import { IntegrationStore } from '../store.mjs';
import { canonicalRequest,serviceCodeMAC,verifyQueueRequest } from '../queue-protocol.mjs';
import { mac,randomHex } from '../auth.mjs';
import { ApiError } from '../errors.mjs';
import { RussiaCrmpClient } from '../client-api.js';

const BOT='123456789:synthetic_test_token_not_a_real_bot_0000000000',GAME='b'.repeat(64),LOOKUP='a'.repeat(64),PEPPER='c'.repeat(64),NOW=1796679000,ORIGIN='https://miniapp.test';
function signed(id=2147483648,query='query-one') {
  const entries={auth_date:String(NOW),user:JSON.stringify({id,first_name:'Тест'}),query_id:query};
  const check=Object.keys(entries).sort().map(k=>`${k}=${entries[k]}`).join('\n'),key=createHmac('sha256','WebAppData').update(BOT).digest();
  return new URLSearchParams({...entries,hash:mac(key,check)}).toString();
}
async function setup(t,{enabled=true,dbFailure=false}={}) {
  const store=new IntegrationStore(':memory:');let snapshots=0;
  const repo={async health(){if(dbFailure)throw new ApiError('GAME_DB_UNAVAILABLE',503);},async identity(id){if(dbFailure)throw new ApiError('GAME_DB_UNAVAILABLE',503);return {id,nickname:'Synthetic_Player'};},async snapshot(id){snapshots++;if(dbFailure)throw new ApiError('GAME_DB_UNAVAILABLE',503);return {account:{id,nickname:'Synthetic_Player'},wallet:{cash:{amount:'12',unit:'game_rub'}}};}};
  const handle=createCrmpApi({botToken:BOT,appOrigin:ORIGIN,store,gameRepository:repo,serverId:'moscow',gameBridgeKey:GAME,challengeLookupKey:LOOKUP,pepper:PEPPER,linkingEnabled:enabled,queueWorker:{health:()=>({status:'ready'})},clock:()=>NOW});
  const server=createServer(async(req,res)=>{if(!await handle(req,res)){res.writeHead(404);res.end();}});server.listen(0,'127.0.0.1');await new Promise(r=>server.once('listening',r));
  t.after(async()=>{server.closeAllConnections();await new Promise(r=>server.close(r));store.close();});
  const address='http://127.0.0.1:'+server.address().port;
  const csrfByCookie=new Map();
  const request=async(path,{method='GET',data,cookie,csrf,origin=ORIGIN,raw,headers={}}={})=>{
    if(method==='GET' && csrf===undefined && cookie)csrf=csrfByCookie.get(cookie);
    const r=await fetch(address+'/api/crmp/v1'+path,{method,headers:{...(origin?{Origin:origin}:{}),...(cookie?{Cookie:cookie}:{}),...(csrf?{'X-Rrp-Csrf':csrf}:{}),...(data!==undefined||raw!==undefined?{'Content-Type':'application/json'}:{}),...headers},...(data===undefined&&raw===undefined?{}:{body:raw??JSON.stringify(data)})});
    return {status:r.status,headers:r.headers,data:await r.json()};
  };
  const login=async(id=2147483648,query='query-one',cookie)=>{
    const r=await request('/session',{method:'POST',data:{initData:signed(id,query)},cookie});assert.equal(r.status,200);const newCookie=r.headers.get('set-cookie').split(';')[0];csrfByCookie.set(newCookie,r.data.csrf);return {...r,cookie:newCookie,csrf:r.data.csrf};
  };
  const actor={server_id:'moscow',boot_id:'1'.repeat(64),session_epoch:1,account_id:42};
  const game=(action,argument='-',extra={})=>{const r={request_id:randomHex(),...actor,action,argument,issued_at:NOW,...extra};r.mac=mac(GAME,canonicalRequest(r));return store.gameRequest(verifyQueueRequest(r,GAME,'moscow',NOW),NOW,GAME,PEPPER,true);};
  game('boot','-',{account_id:0,session_epoch:0});
  return {store,repo,request,login,game,actor,address,get snapshots(){return snapshots;}};
}

test('HTTP session validates Telegram, sets secure cookie, never returns session token in JSON',async t=>{
  const f=await setup(t),session=await f.login();assert.equal(session.data.user.id,'2147483648');assert.equal(session.data.token,undefined);
  const cookie=session.headers.get('set-cookie');for(const flag of ['__Host-rrp_session=','HttpOnly','Secure','SameSite=Strict','Path=/'])assert.ok(cookie.includes(flag));
  assert.equal(session.headers.get('cache-control'),'no-store');
  const r=await f.request('/session',{cookie:session.cookie});assert.equal(r.data.user.id,'2147483648');
});
test('HTTP rejects forged initData, replay without original session, missing CSRF and bad origin',async t=>{
  const f=await setup(t),s=await f.login();
  assert.equal((await f.request('/link-challenges',{method:'POST',data:{},cookie:s.cookie})).status,403);
  assert.equal((await f.request('/link-challenges',{method:'POST',data:{},cookie:s.cookie,csrf:s.csrf,origin:'https://other.example'})).status,403);
  assert.equal((await f.request('/accounts',{cookie:s.cookie,origin:'https://other.example'})).status,403);
  assert.equal((await f.request('/session',{method:'POST',data:{initData:signed()+'x'}})).status,401);
  assert.equal((await f.request('/session',{method:'POST',data:{initData:signed()}})).status,401);
});
test('current Telegram account switch replaces cookie identity, never reuses prior user state',async t=>{
  const f=await setup(t),a=await f.login(),b=await f.login(2147483649,'query-two',a.cookie);
  assert.equal(b.data.user.id,'2147483649');assert.notEqual(a.cookie,b.cookie);
});
test('failed current Telegram verification clears old HTTP cookie session and actual browser adapter identity',async t=>{
  const f=await setup(t);let cookie='';
  const client=new RussiaCrmpClient({fetchImpl:async(path,options)=>{
    const r=await fetch(f.address+path,{...options,headers:{...options.headers,Origin:ORIGIN,...(cookie?{Cookie:cookie}:{})}});
    const changed=r.headers.get('set-cookie');if(changed)cookie=changed.includes('Max-Age=0')?'':changed.split(';')[0];return r;
  }});
  await client.connect({initData:signed()});assert.equal(client.user.id,'2147483648');const oldCookie=cookie;
  await assert.rejects(client.connect({initData:'forged-current-B'}));assert.equal(client.user,null);assert.equal(client.csrf,null);assert.equal(client.connected,false);
  await assert.rejects(client.accounts(),/AUTH_REQUIRED/);assert.equal(cookie,'');assert.equal((await f.request('/accounts',{cookie:oldCookie})).status,401);
});
test('client drops stale data responses racing a newer Telegram identity verification',async()=>{
  let release;
  const client=new RussiaCrmpClient({fetchImpl:async()=>new Promise(r=>{release=()=>r({ok:true,status:200,json:async()=>({accounts:[{id:'42'}]})});})});
  client.connected=true;client.user={id:'old'};
  const pending=client.accounts();client.reset();release();await assert.rejects(pending,/AUTH_CHANGED/);
});
test('a late old-login cookie cannot expose A accounts to a newly validated B client',async t=>{
  const f=await setup(t);let cookie='',releaseOld,oldSeen;
  const waitForOld=new Promise(r=>{oldSeen=r;});const gate=new Promise(r=>{releaseOld=r;});
  const client=new RussiaCrmpClient({fetchImpl:async(path,options)=>{
    // Intentionally ignore abort to model the stronger adverse header race.
    const {signal,...rest}=options;
    const r=await fetch(f.address+path,{...rest,headers:{...rest.headers,Origin:ORIGIN,...(cookie?{Cookie:cookie}:{})}});
    const payload=options.body?JSON.parse(options.body):null;
    if(payload?.initData===signed(2147483648,'old-delayed')){oldSeen();await gate;}
    const changed=r.headers.get('set-cookie');if(changed)cookie=changed.includes('Max-Age=0')?'':changed.split(';')[0];return r;
  }});
  const old=client.connect({initData:signed(2147483648,'old-delayed')});const oldRejected=assert.rejects(old,/AUTH_CHANGED/);await waitForOld;
  await client.connect({initData:signed(2147483649,'new-current')});assert.equal(client.user.id,'2147483649');
  releaseOld();await oldRejected;assert.equal(client.user.id,'2147483649');
  await assert.rejects(client.accounts(),error=>error.code==='CSRF_REJECTED');
});
test('a stale logout finally cannot erase a newer successful client identity',async()=>{
  let release;
  const client=new RussiaCrmpClient({fetchImpl:async()=>new Promise(r=>{release=()=>r({ok:true,status:200,json:async()=>({loggedOut:true})});})});
  client.connected=true;client.user={id:'old'};const logout=client.logout();const rejected=assert.rejects(logout,/AUTH_CHANGED/);
  client.reset();client.connected=true;client.user={id:'new'};client.csrf='new-csrf';release();await rejected;assert.equal(client.user.id,'new');assert.equal(client.csrf,'new-csrf');
});
test('idempotent authenticated session resume still consumes newly supplied initData replay digest',async t=>{
  const f=await setup(t),a=await f.login(),again=await f.login(2147483648,'query-fresh',a.cookie);assert.equal(a.cookie,again.cookie);
  const stolen=await f.request('/session',{method:'POST',data:{initData:signed(2147483648,'query-fresh')}});assert.equal(stolen.status,401);assert.equal(stolen.data.error.code,'TELEGRAM_AUTH_REPLAY');
});
test('arbitrary or unlinked account IDs return NOT_FOUND before any game snapshot query',async t=>{
  const f=await setup(t),s=await f.login();assert.equal((await f.request('/accounts/42',{cookie:s.cookie})).status,404);assert.equal(f.snapshots,0);
  assert.equal((await f.request('/accounts/42?account_id=43',{cookie:s.cookie})).status,400);assert.equal(f.snapshots,0);
});
test('actual HTTP TG confirmation and signed Game proof jointly enable only owned account stats',async t=>{
  const f=await setup(t),s=await f.login();
  const c=await f.request('/link-challenges',{method:'POST',data:{},cookie:s.cookie,csrf:s.csrf});assert.equal(c.status,201);assert.match(c.data.code,/^[0-9]{6}$/);
  const claim=f.game('claim',serviceCodeMAC(LOOKUP,'moscow',c.data.code));assert.equal(claim.status,'PROMPT');f.game('approve',c.data.id+':'+claim.confirmation_nonce);
  const r=await f.request('/link-challenges/'+c.data.id+'/confirm',{method:'POST',data:{},cookie:s.cookie,csrf:s.csrf});assert.equal(r.status,200);
  assert.equal((await f.request('/accounts/42',{cookie:s.cookie})).status,404);
  const check=f.game('status',c.data.id);assert.equal(check.status,'CHECK');assert.equal(f.game('validate',c.data.id+':'+check.confirmation_nonce).status,'LINKED');
  const account=await f.request('/accounts/42',{cookie:s.cookie});assert.equal(account.status,200);assert.equal(account.data.account.id,'42');
  const other=await f.login(2147483649,'other-user');assert.equal((await f.request('/accounts/42',{cookie:other.cookie})).status,404);
});
test('linking remains disabled until explicitly deployed; never hand out unserviceable codes',async t=>{
  const f=await setup(t,{enabled:false}),s=await f.login();
  const r=await f.request('/link-challenges',{method:'POST',data:{},cookie:s.cookie,csrf:s.csrf});assert.equal(r.status,503);assert.equal(r.data.error.code,'LINKING_NOT_DEPLOYED');
});
test('DB failure is unavailable, not demo statistics or fabricated zero balances',async t=>{
  const f=await setup(t,{dbFailure:true});const r=await f.request('/health');assert.equal(r.status,503);assert.deepEqual(r.data,{error:{code:'GAME_DB_UNAVAILABLE'}});
});
test('invalid request fields and oversized JSON are rejected without reflecting input',async t=>{
  const f=await setup(t),s=await f.login();
  const r=await f.request('/link-challenges',{method:'POST',data:{account_id:'42'},cookie:s.cookie,csrf:s.csrf});assert.equal(r.status,400);
  const big=await f.request('/session',{method:'POST',data:{initData:'SENSITIVE_MARKER'.repeat(2000)}});assert.equal(big.status,413);assert.ok(!JSON.stringify(big.data).includes('SENSITIVE_MARKER'));
});
