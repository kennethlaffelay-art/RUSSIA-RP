import test from 'node:test';
import assert from 'node:assert/strict';
import { GAME_COLUMN_ALLOWLIST,ROLE_AUDIT_SQL,PRIVATE_COLUMN_DENIAL_SQL,verifyGameDatabaseRole } from '../db-role-policy.mjs';

function fixture(change=()=>{},{privateProbeErrno=1143}={}) {
  const grantee="'rrp_miniapp_ro'@'127.0.0.1'";
  const rows={identity:[{authenticated_user:'rrp_miniapp_ro@127.0.0.1',selected_database:'fixture_game',active_role:null}],global:[{GRANTEE:grantee,PRIVILEGE_TYPE:'USAGE',IS_GRANTABLE:'NO'}],schema:[],table:[],roles:[],
    column:Object.entries(GAME_COLUMN_ALLOWLIST).flatMap(([TABLE_NAME,columns])=>columns.map(COLUMN_NAME=>({GRANTEE:grantee,TABLE_SCHEMA:'fixture_game',TABLE_NAME,COLUMN_NAME,PRIVILEGE_TYPE:'SELECT',IS_GRANTABLE:'NO'})))};
  change(rows);const calls=[];let released=0;
  return {calls,get released(){return released;},async getConnection(){return {async execute(sql,params){if(sql===PRIVATE_COLUMN_DENIAL_SQL){calls.push({key:'privateDenial'});if(privateProbeErrno)throw Object.assign(new Error('synthetic denial'),{errno:privateProbeErrno});return [[],[]];}const key=Object.keys(ROLE_AUDIT_SQL).find(k=>ROLE_AUDIT_SQL[k]===sql);assert.ok(key);calls.push({key,params});return [structuredClone(rows[key])];},release(){released++;}};}};
}
async function denied(change){const p=fixture(change);await assert.rejects(verifyGameDatabaseRole(p,'fixture_game'),e=>e.code==='GAME_DB_ROLE_REJECTED' && !e.message.includes('password='));assert.equal(p.released,1);}

test('startup role accepts exact 12-table column grants with authenticated host and one leased connection',async()=>{
  const p=fixture();assert.equal(Object.keys(GAME_COLUMN_ALLOWLIST).length,12);assert.equal(await verifyGameDatabaseRole(p,'fixture_game'),true);assert.equal(p.released,1);
  assert.deepEqual(p.calls.map(c=>c.key),['identity','global','schema','table','roles','column','privateDenial']);
  assert.ok(p.calls.slice(1,-1).every(c=>c.params.includes("'rrp_miniapp_ro'@'127.0.0.1'")));
  const production=fixture(r=>{r.identity[0].authenticated_user='rrp_miniapp_ro@72.56.109.163';});assert.equal(await verifyGameDatabaseRole(production,'fixture_game'),true);
});
test('startup rejects existing game/root identity, wrong selected schema and active or available roles',async()=>{
  for(const principal of ['root@localhost','gs367177@%','@localhost'])await denied(r=>r.identity[0].authenticated_user=principal);
  await denied(r=>r.identity[0].selected_database='wrong_database');await denied(r=>r.identity[0].active_role='writer');await denied(r=>r.roles.push({ROLE_NAME:'inactive_writer'}));
});
test('global privileges and every schema/table grant fail even for broad SELECT-only credentials',async()=>{
  for(const privilege of ['SELECT','INSERT','UPDATE','CREATE','FILE','SUPER','EXECUTE'])await denied(r=>r.global.push({PRIVILEGE_TYPE:privilege,IS_GRANTABLE:'NO'}));
  await denied(r=>r.schema.push({TABLE_SCHEMA:'fixture_game',PRIVILEGE_TYPE:'SELECT',IS_GRANTABLE:'NO'}));
  await denied(r=>r.table.push({TABLE_SCHEMA:'fixture_game',TABLE_NAME:'accounts',PRIVILEGE_TYPE:'SELECT',IS_GRANTABLE:'NO'}));
  await denied(r=>r.schema.push({TABLE_SCHEMA:'other_database',PRIVILEGE_TYPE:'UPDATE',IS_GRANTABLE:'NO'}));
});
test('grant option, missing grant, secret column and cross-schema column are rejected',async()=>{
  await denied(r=>r.global[0].IS_GRANTABLE='YES');await denied(r=>r.column[0].IS_GRANTABLE='YES');await denied(r=>r.column.pop());
  await denied(r=>r.column.push({...r.column[0],COLUMN_NAME:'password'}));await denied(r=>r.column[0].TABLE_SCHEMA='other_database');
  await denied(r=>r.column.push({...r.column[0]}));
});
test('column write/reference privileges and malformed metadata fail closed',async()=>{
  for(const privilege of ['INSERT','UPDATE','REFERENCES','SELECT,UPDATE'])await denied(r=>r.column[0].PRIVILEGE_TYPE=privilege);
  await denied(r=>r.identity=[]);await denied(r=>r.column=null);await denied(r=>r.column[0].IS_GRANTABLE=undefined);
});
test('metadata errors are sanitized, release connection, and never reach gameplay queries',async()=>{
  let released=false;const p={async getConnection(){return {async execute(){throw new Error('password=DO_NOT_ECHO');},release(){released=true;}};}};
  await assert.rejects(verifyGameDatabaseRole(p,'fixture_game'),e=>e.code==='GAME_DB_ROLE_REJECTED' && !e.message.includes('DO_NOT_ECHO'));assert.equal(released,true);
});
test('role audit contains only explicit metadata columns and includes implicit PUBLIC privileges',()=>{
  for(const sql of Object.values(ROLE_AUDIT_SQL))assert.ok(/^SELECT /.test(sql) && !/SHOW GRANTS|mysql\.|\*|authentication|password/i.test(sql));
  for(const key of ['global','schema','table','column'])assert.match(ROLE_AUDIT_SQL[key],/WHERE GRANTEE IN \(\?, 'PUBLIC'/);
});
test('hidden PUBLIC/private-column read access and missing-schema probe errors cannot pass startup',async()=>{
  assert.equal(PRIVATE_COLUMN_DENIAL_SQL,'SELECT `password` FROM `accounts` LIMIT 0');
  for(const privateProbeErrno of [null,1054,1146,2006]){const p=fixture(()=>{},{privateProbeErrno});await assert.rejects(verifyGameDatabaseRole(p,'fixture_game'),e=>e.code==='GAME_DB_ROLE_REJECTED');assert.equal(p.released,1);}
  assert.equal(await verifyGameDatabaseRole(fixture(()=>{},{privateProbeErrno:1142}),'fixture_game'),true);
});
