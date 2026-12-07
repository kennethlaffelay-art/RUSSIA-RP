import assert from 'node:assert/strict';
import { createInterface } from 'node:readline';
import { writeFileSync } from 'node:fs';
import { join } from 'node:path';
import { IntegrationStore } from '../backend/store.mjs';
import { verifyQueueRequest } from '../backend/queue-protocol.mjs';

const root=process.argv[2];
const serviceKey='a'.repeat(64),lookupKey='b'.repeat(64),pepper='f'.repeat(64);
const now=1700000000,tg='4503599627370490';
const store=new IntegrationStore(':memory:');
store.createSession({telegramId:tg,firstName:'Fixture',username:'fixture',replayDigest:'1'.repeat(64),replayExpiresAt:now+300},now);
const challenge=store.createChallenge(tg,'moscow',now,lookupKey,pepper);
writeFileSync(join(root,'scriptfiles','qa_code.txt'),challenge.code,{flag:'wx'});
console.log(JSON.stringify({ready:true}));
let requests=0,linked=false;
for await(const line of createInterface({input:process.stdin,crlfDelay:Infinity})){
  if(!line)continue;
  const raw=JSON.parse(line),request=verifyQueueRequest(raw,serviceKey,'moscow',now);
  assert.equal(request.account_id,request.action==='boot'||request.action==='heartbeat'?0:42);
  const before=store.listLinks(tg).length;
  const response=store.gameRequest(request,now,serviceKey,pepper,true);
  requests++;
  if(request.action==='approve'){
    assert.equal(before,0);assert.equal(store.listLinks(tg).length,0);
    store.confirmChallenge(challenge.id,tg,now);
  }
  if(request.action==='validate'){
    assert.equal(response.status,'LINKED');assert(store.owns(tg,'moscow','42'));
    assert.equal(store.listLinks(tg).length,1);linked=true;
  }else if(!linked)assert.equal(store.listLinks(tg).length,0);
  console.log(JSON.stringify({response,requestCount:requests,linkCount:store.listLinks(tg).length,telegramConfirmed:request.action==='approve',linked}));
}
store.close();
