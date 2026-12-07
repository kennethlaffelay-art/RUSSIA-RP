import test from 'node:test';
import assert from 'node:assert/strict';
import { configuration,poolOptions } from '../config.mjs';

const sample={BOT_TOKEN:'123456789:synthetic_test_token_not_a_real_bot_0000000000',MINIAPP_ORIGIN:'https://miniapp.test',MINIAPP_STATE_FILE:'/var/lib/russia-rp-miniapp/state.sqlite',GAME_BRIDGE_KEY:'b'.repeat(64),CHALLENGE_LOOKUP_KEY:'a'.repeat(64),LINKING_PEPPER:'c'.repeat(64),DB_HOST:'192.0.2.1',DB_SSL_SERVER_NAME:'mysql.example.test',DB_USER:'rrp_miniapp_ro',DB_PASSWORD:'synthetic-not-an-actual-db-password',DB_NAME:'synthetic_game'};
test('DB connection binds TCP address separately from verified TLS DNS identity',()=>{
  const c=poolOptions(sample);assert.equal(c.host,'mysql.example.test');assert.equal(typeof c.stream,'function');assert.equal(c.ssl.rejectUnauthorized,true);assert.equal(c.ssl.verifyIdentity,true);assert.equal(c.multipleStatements,false);assert.equal(c.supportBigNumbers,true);assert.equal(c.bigNumberStrings,true);assert.equal(c.charset,'utf8mb4');
});
test('missing or IP-only TLS identity fails closed with no insecure fallback',()=>{
  assert.throws(()=>poolOptions({...sample,DB_SSL_SERVER_NAME:'192.0.2.1'}),/TLS_DNS/);assert.throws(()=>poolOptions({...sample,DB_SSL_SERVER_NAME:undefined}),/MISSING/);
});
test('default configuration does not enable public linking or require unprovisioned bridge role',()=>{
  const c=configuration(sample);assert.equal(c.linkingEnabled,false);assert.equal(c.bridgePoolOptions,null);assert.equal(c.accountLimit,1);
});
test('service, code lookup and backend pepper must be distinct exact ASCIIhex64 keys',()=>{
  assert.throws(()=>configuration({...sample,CHALLENGE_LOOKUP_KEY:sample.GAME_BRIDGE_KEY}),/DISTINCT/);
  assert.throws(()=>configuration({...sample,CHALLENGE_LOOKUP_KEY:'a'.repeat(63)}),/INVALID_BRIDGE_KEY/);
});
test('wrong Origin, unexpected charset and ambiguous deployment flag are rejected',()=>{
  assert.throws(()=>configuration({...sample,MINIAPP_ORIGIN:'http://miniapp.test'}),/APP_ORIGIN/);
  assert.throws(()=>configuration({...sample,MINIAPP_ORIGIN:'https://miniapp.test/path'}),/APP_ORIGIN/);
  assert.throws(()=>configuration({...sample,DB_CHARSET:'cp1251'}),/CHARSET/);
  assert.throws(()=>configuration({...sample,MINIAPP_LINKING_ENABLED:'yes'}),/LINKING_FLAG/);
});
