import test from 'node:test';
import assert from 'node:assert/strict';
import { createHmac } from 'node:crypto';
import { validateTelegramInitData,randomHex,mac,sha256 } from '../auth.mjs';
import { canonicalRequest,canonicalResponse,serviceCodeMAC,verifyQueueRequest } from '../queue-protocol.mjs';
import { IntegrationStore } from '../store.mjs';

const BOT='123456789:synthetic_test_token_not_a_real_bot_0000000000';
const GAME='b'.repeat(64),LOOKUP='a'.repeat(64),PEPPER='c'.repeat(64),START=1796679000;
function initData(fields={}) {
  const entries={auth_date:String(START),user:JSON.stringify({id:4503599627370495,first_name:'Тест',username:'test_user'}),...fields};
  const check=Object.keys(entries).sort().map(k=>`${k}=${entries[k]}`).join('\n');
  const secret=createHmac('sha256','WebAppData').update(BOT).digest();
  return new URLSearchParams({...entries,hash:mac(secret,check)}).toString();
}
function setup(t,{limit=1}={}) {
  const store=new IntegrationStore(':memory:',{defaultAccountLimit:limit});t.after(()=>store.close());
  const identity=validateTelegramInitData(initData(),BOT,START);store.createSession(identity,START);
  const actor={server_id:'moscow',boot_id:'1'.repeat(64),session_epoch:1,account_id:42};let now=START;
  const send=(action,argument='-',extra={})=>{
    const request={request_id:randomHex(),...actor,action,argument,issued_at:now,...extra};request.mac=mac(GAME,canonicalRequest(request));
    const verified=verifyQueueRequest(request,GAME,request.server_id,now);
    const response=store.gameRequest(verified,now,GAME,PEPPER,true);
    assert.equal(response.mac,mac(GAME,canonicalResponse(response)));
    return {request,verified,response};
  };
  const boot=()=>send('boot','-',{account_id:0,session_epoch:0}).response;
  const create=(tg=identity.telegramId,server='moscow')=>store.createChallenge(tg,server,now,LOOKUP,PEPPER);
  const claim=challenge=>send('claim',serviceCodeMAC(LOOKUP,'moscow',challenge.code)).response;
  return {store,identity,actor,send,boot,create,claim,get now(){return now;},set now(n){now=n;}};
}

test('Telegram signature accepts 52-bit IDs without int32 truncation',()=>{
  const user=validateTelegramInitData(initData(),BOT,START);assert.equal(user.telegramId,'4503599627370495');assert.equal(user.firstName,'Тест');
});
test('HMAC retains Telegram signature field and decoded raw JSON exactly',()=>{
  const raw=initData({signature:'third_party_signature_example'});assert.equal(validateTelegramInitData(raw,BOT,START).telegramId,'4503599627370495');
  const parsed=new URLSearchParams(raw);parsed.delete('signature');assert.throws(()=>validateTelegramInitData(parsed.toString(),BOT,START),/INVALID_TELEGRAM_AUTH/);
});
test('signed Telegram input rejects tampering, duplicate keys, stale/future time and invalid escapes',()=>{
  const raw=initData();assert.throws(()=>validateTelegramInitData(raw.replace('auth_date=', 'auth_date=0'),BOT,START));
  assert.throws(()=>validateTelegramInitData(raw+'&user=%7B%7D',BOT,START));
  assert.throws(()=>validateTelegramInitData(raw+'&%75ser=%7B%7D',BOT,START));
  assert.throws(()=>validateTelegramInitData(initData({auth_date:String(START-301)}),BOT,START),/EXPIRED/);
  assert.throws(()=>validateTelegramInitData(initData({auth_date:String(START+31)}),BOT,START),/EXPIRED/);
  assert.throws(()=>validateTelegramInitData(raw+'%',BOT,START));
  assert.throws(()=>validateTelegramInitData(initData({user:JSON.stringify({id:2**53,first_name:'x'})}),BOT,START));
});
test('initData replay digest is canonical under parameter reorder and encoding aliases',()=>{
  const raw=initData(),reordered=new URLSearchParams([...new URLSearchParams(raw)].reverse()).toString();
  assert.equal(validateTelegramInitData(raw,BOT,START).replayDigest,validateTelegramInitData(reordered,BOT,START).replayDigest);
});
test('sessions are durable state, expire, enforce CSRF and reject reused initData',t=>{
  const s=new IntegrationStore(':memory:');t.after(()=>s.close());const i=validateTelegramInitData(initData(),BOT,START),session=s.createSession(i,START);
  assert.equal(s.session(session.token,START,session.csrf,true).telegram_id,i.telegramId);
  assert.throws(()=>s.session(session.token,START,'wrong',true),/CSRF/);assert.throws(()=>s.session(session.token,START+900),/AUTH_REQUIRED/);
  assert.throws(()=>s.createSession(i,START+1),/REPLAY/);
});
test('distinct ASCII lookup key hashes exact six digits including leading zero',()=>{
  assert.equal(serviceCodeMAC(LOOKUP,'moscow','000123'),createHmac('sha256',LOOKUP).update('000123').digest('hex'));
  assert.notEqual(serviceCodeMAC(LOOKUP,'moscow','000123'),mac(GAME,'000123'));
});
test('queue rejects changed payload/MAC, noncanonical numbers, stale requests and wrong server',()=>{
  const row={request_id:'2'.repeat(64),server_id:'moscow',boot_id:'1'.repeat(64),session_epoch:0,account_id:0,action:'boot',argument:'-',issued_at:START};row.mac=mac(GAME,canonicalRequest(row));
  assert.equal(verifyQueueRequest(row,GAME,'moscow',START).action,'boot');
  for(const changed of [{...row,argument:'123456'},{...row,issued_at:START-61},{...row,mac:'0'.repeat(64)},{...row,session_epoch:'00'}])assert.throws(()=>verifyQueueRequest(changed,GAME,'moscow',START));
  assert.throws(()=>verifyQueueRequest(row,GAME,'other',START));
});
test('real SQLite two-sided flow cannot create a link before final logged-game proof',t=>{
  const f=setup(t);assert.equal(f.boot().status,'OK');const challenge=f.create(),claim=f.claim(challenge);assert.equal(claim.status,'PROMPT');
  assert.equal(f.store.listLinks(f.identity.telegramId).length,0);
  assert.equal(f.send('approve',`${claim.claim_id}:${claim.confirmation_nonce}`).response.status,'WAIT');
  assert.equal(f.send('status',claim.claim_id).response.status,'WAIT');
  f.store.confirmChallenge(challenge.id,f.identity.telegramId,f.now);
  const check=f.send('status',claim.claim_id).response;assert.equal(check.status,'CHECK');assert.equal(f.store.listLinks(f.identity.telegramId).length,0);
  assert.equal(f.send('validate',`${claim.claim_id}:${'0'.repeat(64)}`).response.status,'DENIED');assert.equal(f.store.listLinks(f.identity.telegramId).length,0);
  const validated=f.send('validate',`${claim.claim_id}:${check.confirmation_nonce}`);assert.equal(validated.response.status,'LINKED');
  assert.deepEqual(f.store.gameRequest(validated.verified,f.now,GAME,PEPPER,true),validated.response);
  assert.equal(f.store.listLinks(f.identity.telegramId).length,1);assert.equal(f.store.owns(f.identity.telegramId,'moscow','42'),true);
});
test('Telegram-first confirmation also waits for game consent and current-session validation',t=>{
  const f=setup(t);f.boot();const c=f.create(),claim=f.claim(c);f.store.confirmChallenge(c.id,f.identity.telegramId,f.now);
  assert.equal(f.send('status',c.id).response.status,'WAIT');f.send('approve',`${c.id}:${claim.confirmation_nonce}`);
  const check=f.send('status',c.id).response;assert.equal(check.status,'CHECK');
  assert.equal(f.send('validate',`${c.id}:${check.confirmation_nonce}`,{session_epoch:2}).response.status,'DENIED');
  assert.equal(f.store.listLinks(f.identity.telegramId).length,0);
});
test('wrong actor, forged nonce and missing Telegram consent never link',t=>{
  const f=setup(t);f.boot();const c=f.create(),claim=f.claim(c);
  assert.equal(f.send('approve',`${c.id}:${claim.confirmation_nonce}`,{account_id:43}).response.status,'DENIED');
  assert.equal(f.send('approve',`${c.id}:${'0'.repeat(64)}`).response.status,'DENIED');
  f.send('approve',`${c.id}:${claim.confirmation_nonce}`);
  assert.equal(f.send('validate',`${c.id}:${'0'.repeat(64)}`).response.status,'DENIED');
  assert.equal(f.store.listLinks(f.identity.telegramId).length,0);
});
test('disconnect context cancellation and GMX cancel pending claims without deleting links',t=>{
  const f=setup(t);f.boot();const c=f.create();f.claim(c);
  assert.equal(f.send('cancel','-').response.status,'CANCELLED');assert.equal(f.store.challengeForOwner(c.id,f.identity.telegramId,f.now).status,'CANCELLED');
  f.now+=31;const next=f.create();f.claim(next);f.actor.boot_id='3'.repeat(64);assert.equal(f.boot().status,'OK');
  assert.equal(f.store.challengeForOwner(next.id,f.identity.telegramId,f.now).status,'CANCELLED');
  assert.equal(f.store.listLinks(f.identity.telegramId).length,0);
});
test('global heartbeat only proves service liveness, not any player online',t=>{
  const f=setup(t);assert.equal(f.store.gameHealth('moscow',f.now).serviceHeartbeatFresh,false);f.boot();
  assert.equal(f.send('heartbeat','-',{account_id:0,session_epoch:0}).response.status,'OK');
  const health=f.store.gameHealth('moscow',f.now);assert.equal(health.serviceHeartbeatFresh,true);assert.equal(health.playerOnlineVerified,false);
  f.now+=46;assert.equal(f.store.gameHealth('moscow',f.now).serviceHeartbeatFresh,false);
});
test('expired challenges and expired game confirmations fail closed',t=>{
  const f=setup(t);f.boot();const c=f.create(),claim=f.claim(c);f.send('approve',`${c.id}:${claim.confirmation_nonce}`);f.now+=61;
  assert.throws(()=>f.store.confirmChallenge(c.id,f.identity.telegramId,f.now),/EXPIRED/);assert.equal(f.send('status',c.id).response.status,'EXPIRED');
  f.now=START+301;assert.equal(f.store.challengeForOwner(c.id,f.identity.telegramId,f.now).status,'EXPIRED');
});
test('rate limit caps unknown-code attempts per authenticated game account',t=>{
  const f=setup(t);f.boot();for(let i=0;i<5;i++)assert.equal(f.send('claim',randomHex()).response.status,'DENIED');
  assert.equal(f.send('claim',randomHex()).response.status,'RATE_LIMITED');
});
test('one-use challenge and initData never persist raw short code or raw auth string',t=>{
  const f=setup(t);f.boot();const c=f.create();
  const row=f.store.get('SELECT * FROM challenges WHERE id=?',c.id);for(const value of Object.values(row))assert.notEqual(value,c.code);
  const claimed=f.claim(c);assert.equal(f.claim(c).status,'DENIED');assert.equal(claimed.status,'PROMPT');
  assert.equal(f.store.get('SELECT code_lookup FROM challenges WHERE id=?',c.id).code_lookup,null);
});
test('a different Telegram principal cannot read or approve another challenge',t=>{
  const f=setup(t);f.boot();const c=f.create();f.claim(c);
  assert.throws(()=>f.store.challengeForOwner(c.id,'12345',f.now),/NOT_FOUND/);assert.throws(()=>f.store.confirmChallenge(c.id,'12345',f.now),/NOT_FOUND/);
});
test('overlapping ready challenges cannot bypass one-account quota across servers',t=>{
  const f=setup(t);f.boot();const firstActor={...f.actor},first=f.create();const firstClaim=f.claim(first);
  f.now+=31;Object.assign(f.actor,{server_id:'spb',boot_id:'4'.repeat(64),account_id:84});f.boot();const second=f.create(f.identity.telegramId,'spb');
  const secondClaim=f.send('claim',serviceCodeMAC(LOOKUP,'spb',second.code)).response;
  Object.assign(f.actor,firstActor);f.send('approve',`${first.id}:${firstClaim.confirmation_nonce}`);f.store.confirmChallenge(first.id,f.identity.telegramId,f.now);
  const a=f.send('status',first.id).response;assert.equal(f.send('validate',`${first.id}:${a.confirmation_nonce}`).response.status,'LINKED');
  Object.assign(f.actor,{server_id:'spb',boot_id:'4'.repeat(64),account_id:84});f.send('approve',`${second.id}:${secondClaim.confirmation_nonce}`);f.store.confirmChallenge(second.id,f.identity.telegramId,f.now);
  const b=f.send('status',second.id).response;assert.equal(f.send('validate',`${second.id}:${b.confirmation_nonce}`).response.status,'QUOTA_EXCEEDED');assert.equal(f.store.listLinks(f.identity.telegramId).length,1);
});
test('existing owned pair is ALREADY_LINKED, another Telegram cannot overwrite it',t=>{
  const f=setup(t,{limit:2});f.boot();const c=f.create(),claim=f.claim(c);f.send('approve',`${c.id}:${claim.confirmation_nonce}`);f.store.confirmChallenge(c.id,f.identity.telegramId,f.now);const proof=f.send('status',c.id).response;f.send('validate',`${c.id}:${proof.confirmation_nonce}`);
  f.now+=31;const same=f.create();assert.equal(f.claim(same).status,'ALREADY_LINKED');assert.equal(f.store.listLinks(f.identity.telegramId).length,1);
  const other=validateTelegramInitData(initData({user:JSON.stringify({id:123456789,first_name:'Other'})}),BOT,f.now);f.store.createSession(other,f.now);const foreign=f.create(other.telegramId);
  assert.equal(f.claim(foreign).status,'DENIED');assert.equal(f.store.listLinks(other.telegramId).length,0);assert.equal(f.store.listLinks(f.identity.telegramId).length,1);
});
test('same authenticated request ID with another payload is rejected without replaying state',t=>{
  const f=setup(t);f.boot();const r=f.send('heartbeat','-',{account_id:0,session_epoch:0});
  assert.throws(()=>f.store.gameRequest({...r.verified,issued_at:f.now+1},f.now,GAME,PEPPER,true),/BRIDGE_NONCE_CONFLICT/);
});
