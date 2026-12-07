import test from 'node:test';
import assert from 'node:assert/strict';
import { ReadOnlyGameRepository,SQL,projectAccount } from '../game-repository.mjs';

const NOW=1796679000;
const account={id:42,name:'Synthetic_Player',level:1,exp:8,money:12,bank:34,rub:5,donate_current:6,donate_total:70,premium:3,premium_date:NOW-10,dx_vip_floor:1,car_slots:3,vip_slots:2,x2_exp_until:0,rp_admin_rank:0,rp_admin_bits:0,rp_core:0,rp_grade:0,admin_warn:0,dx_admin_style:0,dx_admin_color:0,dx_admin_tag:'[TEST]',rp_duty_sec:10,password:'SECRET_NOT_FOR_API',salt:'SALT_NOT_FOR_API',AdminPass:999,online:1,admin:13};
function pool(overrides={}) {
  const values={identity:[account],account:[account],bank:[],cars:[],houses:[],businesses:[],fuel:[],renters:[],hotels:[],pass:[],tasks:[],owner:[],...overrides};const calls=[];
  return {calls,async execute(query,params){calls.push({query,params});const key=Object.keys(SQL).find(k=>SQL[k]===query);assert.ok(key,'only fixed query allowlist');return [structuredClone(values[key]),[]];}};
}
test('ordinary EXP threshold is strict and expired VIP returns permanent floor',()=>{
  const result=projectAccount(account,[],NOW);assert.equal(result.progress.remainingEXP,'1');assert.equal(result.vip.tier,1);assert.equal(result.vip.name,'Silver');assert.equal(result.account.online,null);assert.equal(result.account.sessionAuthorized,null);
});
test('nickname or stale accounts.admin alone does not grant owner/admin authority',()=>{
  const fake={...account,name:'Russia_Boss'};const a=projectAccount(fake,[],NOW);assert.equal(a.admin.supreme.rank,0);assert.equal(a.admin.ownerBindingMatched,false);
  const owner=projectAccount(fake,[{slot:1,account_id:42}],NOW);assert.equal(owner.admin.supreme.rank,13);assert.equal(owner.admin.legacyDerivedRank,13);assert.equal(owner.admin.gamePINAuthorized,null);
});
test('paid administration packages and appointed staff retain separate gates',()=>{
  const paid=projectAccount({...account,rp_admin_rank:12,rp_admin_bits:0},[],NOW).admin;
  assert.equal(paid.availableCommands.some(c=>c.command==='/ban'),false);
  const enabled=projectAccount({...account,rp_admin_rank:12,rp_admin_bits:1},[],NOW).admin;
  assert.equal(enabled.availableCommands.some(c=>c.command==='/ban'),true);assert.ok(enabled.availableCommands.every(c=>c.availableNow===null));
  const staff=projectAccount({...account,rp_core:17},[],NOW).admin;assert.equal(staff.supreme.rank,12);assert.equal(staff.availableCommands.some(c=>c.command==='/ban'),true);
});
test('snapshot uses real source-specific car names, null unknown classes and never returns secrets',async()=>{
  const p=pool({cars:[{id:7,owner_id:42,model_id:411,number:'TEST01',platetype:0,status:1,mileage:1,health:999,fuel_litres:20,create_time:0,expire_time:0,password:'CAR_SECRET'}]});
  const out=await new ReadOnlyGameRepository(p).snapshot('42',NOW);assert.equal(out.vehicles[0].modelName,'Aston Martin DB11');assert.equal(out.vehicles[0].classLabel,null);assert.equal(out.vehicles[0].liveLoaded,null);
  assert.equal(out.battlePass.started,false);assert.equal(out.wallet.rc.amount,'6');assert.equal(out.wallet.rc.unit,'black_coins');
  assert.ok(!JSON.stringify(out).includes('SECRET'));assert.ok(!JSON.stringify(out).includes('SALT'));assert.equal(out.snapshot.allWalletsTransactionallyConsistent,false);
  assert.ok(p.calls.every(c=>/^SELECT /.test(c.query)&&!c.query.includes('*')));
});
test('account input injection and mismatched returned ownership fail closed',async()=>{
  const p=pool();await assert.rejects(new ReadOnlyGameRepository(p).snapshot('42 OR 1=1'),/INVALID_ID/);assert.equal(p.calls.length,0);
  const wrong=pool({cars:[{owner_id:43}]});await assert.rejects(new ReadOnlyGameRepository(wrong).snapshot('42',NOW),/INVALID_GAME_DATA/);
});
test('database exceptions are sanitized and never replaced with a demo response',async()=>{
  const p={async execute(){throw new Error('password=DO_NOT_ECHO');}};
  await assert.rejects(new ReadOnlyGameRepository(p).snapshot('42',NOW),error=>error.code==='GAME_DB_UNAVAILABLE'&&!error.message.includes('DO_NOT_ECHO'));
});
test('SQL projects only SELECT-role columns, never contact/PIN/password or legacy raw command flags',()=>{
  for(const sql of Object.values(SQL))assert.ok(!/\b(password|salt|email|phone|AdminPass|pin|a_secret|setting_pin_code|cmdaccess)\b/i.test(sql));
});
