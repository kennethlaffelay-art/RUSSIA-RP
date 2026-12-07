import { readFileSync } from 'node:fs';
import { cleanText, decimalID } from './auth.mjs';
import { ApiError, need } from './errors.mjs';

const catalog = JSON.parse(readFileSync(new URL('./catalog.json',import.meta.url),'utf8'));
const models = new Map(catalog.vehicles.map(row=>[row.model_id,row]));
const houses = new Map(catalog.houseTypes.map(row=>[row.type,row]));
const businesses = new Map(catalog.businessTypes.map(row=>[row.type,row.label]));
const rankNames = new Map(catalog.supremeRanks.map(row=>[row.rank,row.nameRU]));
const careerNames = new Map(catalog.careerRanks.map(row=>[row.tier,row.nameRU]));
export const SQL = Object.freeze({
 identity:'SELECT `id`,`name` FROM `accounts` WHERE `id`=? LIMIT 1',
 account:'SELECT `id`,`name`,`level`,`exp`,`money`,`bank`,`rub`,`donate_current`,`donate_total`,`premium`,`premium_date`,`dx_vip_floor`,`car_slots`,`vip_slots`,`x2_exp_until`,`rp_admin_rank`,`rp_admin_bits`,`rp_core`,`rp_grade`,`admin_warn`,`dx_admin_style`,`dx_admin_color`,`dx_admin_tag`,`rp_duty_sec` FROM `accounts` WHERE `id`=? LIMIT 1',
 bank:'SELECT `id`,`uid`,`name`,`balance`,`reg_time` FROM `bank_accounts` WHERE `uid`=? ORDER BY `id` LIMIT 9',
 cars:'SELECT `id`,`owner_id`,`model_id`,`number`,`platetype`,`status`,`mileage`,`health`,`fuel_litres`,`create_time`,`expire_time` FROM `ownable_cars` WHERE `owner_id`=? ORDER BY `id` LIMIT 101',
 houses:'SELECT h.`id`,h.`owner_id`,h.`name`,h.`type`,h.`price`,h.`rent_price`,h.`rp_buy`,h.`rp_buy_p`,h.`rp_rent`,h.`rp_rent_p`,h.`improvements`,h.`rp_entry`,h.`rp_slot`,h.`lock`,h.`rent_time`,h.`eviction`,h.`dxp_receipt`,e.`id` AS entrance_id,e.`floors` AS entrance_floors FROM `houses` h LEFT JOIN `entrances` e ON e.`id`=h.`rp_entry` WHERE h.`owner_id`=? ORDER BY h.`id` LIMIT 101',
 businesses:'SELECT `id`,`owner_id`,`name`,`type`,`price`,`rent_price`,`lock`,`rent_time`,`eviction`,`dxp_receipt` FROM `business` WHERE `owner_id`=? ORDER BY `id` LIMIT 101',
 fuel:'SELECT `id`,`owner_id`,`name`,`price`,`rent_price`,`lock`,`rent_time`,`eviction` FROM `fuel_stations` WHERE `owner_id`=? ORDER BY `id` LIMIT 101',
 renters:'SELECT `id`,`owner_id`,`house_id`,`room_id`,`rent_time`,`time` FROM `houses_renters` WHERE `owner_id`=? ORDER BY `id` LIMIT 101',
 hotels:'SELECT `id`,`owner_id`,`hotel_id`,`rent_time`,`status` FROM `hotels` WHERE `owner_id`=? ORDER BY `id` LIMIT 101',
 pass:'SELECT `account_id`,`season`,`level`,`exp`,`premium`,`claimed_std`,`claimed_prem`,`marathon_day`,`marathon_claimed`,`marathon_time`,`tasks_time` FROM `blackpass` WHERE `account_id`=? AND `season`=? LIMIT 1',
 tasks:'SELECT `id`,`account_id`,`season`,`task_id`,`weekly`,`progress`,`done`,`claimed`,`issued_at`,`slot` FROM `blackpass_tasks` WHERE `account_id`=? AND `season`=? ORDER BY `id` LIMIT 101',
 owner:'SELECT `slot`,`account_id` FROM `mirage_owner_binding` WHERE `slot`=1 LIMIT 1',
});

export function integer(value) {
  if(typeof value==='bigint')return value;
  if(typeof value==='number'){need(Number.isSafeInteger(value),'INVALID_GAME_DATA',503);return BigInt(value);}
  need(typeof value==='string' && /^-?(0|[1-9][0-9]{0,20})$/.test(value),'INVALID_GAME_DATA',503);return BigInt(value);
}
const decimal = value=>String(integer(value));
const num = value=>{const n=Number(integer(value));need(Number.isSafeInteger(n),'INVALID_GAME_DATA',503);return n;};
const clamp = (value,min,max)=>Math.min(max,Math.max(min,num(value)));
const bool = value=>integer(value)!==0n;
const id = value=>{const s=decimal(value);decimalID(s);return s;};
const finite = value=>{const n=Number(value);need((typeof value==='number'||typeof value==='string') && Number.isFinite(n) && Math.abs(n)<1e15,'INVALID_GAME_DATA',503);return n;};
const timestamp = value=>integer(value)>0n?num(value):null;
const money = (value,unit='game_rub')=>({amount:decimal(value),unit});

export function projectAdmin(account, ownerRows) {
  const isOwner=ownerRows.length===1 && decimal(ownerRows[0].account_id)===decimal(account.id) && account.name===catalog.ownerCanonicalNickname;
  const core=[16,17].includes(num(account.rp_core))?num(account.rp_core):0;
  const careerTier=isOwner?18:core||clamp(account.rp_grade,0,15);
  const supremeRank=isOwner?13:core===17?12:core===16?6:clamp(account.rp_admin_rank,0,12);
  const packages=Number(integer(account.rp_admin_bits)&15n);
  const commands=catalog.commands.filter(command=>supremeRank>=command.minimumSupremeRank && (command.packageIndex===null || careerTier>=17 || (packages&(1<<command.packageIndex))!==0));
  return {
    supreme:{rank:supremeRank,name:rankNames.get(supremeRank),purchasedRank:clamp(account.rp_admin_rank,0,12),packageBits:packages},
    career:{tier:careerTier,name:careerNames.get(careerTier)??null,appointedCore:core,purchasedClubRank:clamp(account.rp_grade,0,15)},
    legacyDerivedRank:isOwner?catalog.ownerLegacyRank:core===17?6:core===16?2:0,
    ownerBindingMatched:isOwner,warningCount:decimal(account.admin_warn),dutySeconds:decimal(account.rp_duty_sec),
    style:{owned:bool(account.dx_admin_style),colorIndex:clamp(account.dx_admin_color,0,5),tag:cleanText(account.dx_admin_tag,14),appliedNow:null},
    availableCommands:commands.map(({command,descriptionRU,minimumSupremeRank,packageIndex,usesStandardTargetGuard})=>({command,description:descriptionRU,minimumRank:minimumSupremeRank,packageIndex,targetChecksRequired:usesStandardTargetGuard,availableWhenGameAuthenticated:true,availableNow:null})),
    gamePINAuthorized:null, source:'saved-entitlements-not-live-command-permission',
  };
}
export function projectAccount(account,ownerRows,now) {
  const level=integer(account.level),exp=integer(account.exp);need(level>=0n && exp>=0n,'INVALID_GAME_DATA',503);
  const threshold=(level+1n)*4n;
  const premium=clamp(account.premium,0,3),until=num(account.premium_date),floor=clamp(account.dx_vip_floor,0,3);
  const permanent=Math.max(floor,premium>0 && until===0?premium:0);
  const activeTemporary=premium>0 && until>now?premium:0;
  const effective=Math.max(permanent,activeTemporary);
  return {
    account:{id:id(account.id),nickname:cleanText(account.name,24),online:null,sessionAuthorized:null},
    progress:{level:String(level),exp:String(exp),displayThreshold:String(threshold),requiredForNextLevel:String(threshold+1n),remainingEXP:String(threshold+1n>exp?threshold+1n-exp:0n),excessResetsOnLevelUp:true,x2Until:timestamp(account.x2_exp_until)},
    wallet:{cash:money(account.money),bank:money(account.bank),rc:money(account.donate_current,'black_coins'),donateRub:money(account.rub,'donate_rub'),totalCredits:money(account.donate_total,'black_coins'),totalCreditsIsPaymentTotal:false},
    vip:{tier:effective,name:['Нет','Silver','Gold','Platinum'][effective],permanentTier:permanent,temporaryTier:activeTemporary,temporaryUntil:activeTemporary?until:null,miniAppSubscription:false},
    slots:{vehicles:decimal(account.car_slots),vipVehicles:decimal(account.vip_slots)},
    admin:projectAdmin(account,ownerRows),
  };
}
function projectHouse(row) {
  const type=num(row.type),meta=houses.get(type),slot=row.rp_slot===null?null:num(row.rp_slot),entry=row.rp_entry===null?null:num(row.rp_entry);
  let apartmentAddress=null;
  if(entry!==null && entry>0 && slot!==null && slot>=0 && row.entrance_id!==null && num(row.entrance_id)===entry) {
    const floor=Math.floor(slot/4)+1;
    if(row.entrance_floors!==null && floor<=num(row.entrance_floors))apartmentAddress={entranceId:String(entry),apartment:slot+1,floor,street:null};
  }
  let upkeep=integer(bool(row.rp_rent)?row.rp_rent_p:row.rent_price);if(integer(row.improvements)>=4n)upkeep/=2n;
  return {id:id(row.id),name:cleanText(row.name,64),kind:apartmentAddress?'apartment':'house',type,typeName:meta?.name??null,rooms:meta?.rooms??null,classLabel:null,address:apartmentAddress,
    governmentPrice:money(bool(row.rp_buy)?row.rp_buy_p:row.price,bool(row.rp_buy)?'donate_rub':'game_rub'),dailyUpkeep:money(upkeep,bool(row.rp_rent)?'donate_rub':'game_rub'),
    locked:bool(row.lock),paidUntil:timestamp(row.rent_time),evictionFlag:decimal(row.eviction),pendingReceipt:integer(row.dxp_receipt)>0n,availableToBuy:null};
}

/** Queries are static allowlisted SELECTs and receive account IDs only after API ownership checks. */
export class ReadOnlyGameRepository {
  constructor(pool){need(pool && typeof pool.execute==='function','GAME_DB_NOT_CONFIGURED',503);this.pool=pool;}
  async health(){try{const [rows]=await this.pool.execute('SELECT 1 AS ok');need(rows?.[0]?.ok===1,'GAME_DB_UNAVAILABLE',503);return true;}catch{throw new ApiError('GAME_DB_UNAVAILABLE',503);}}
  async select(key,params=[]) {
    need(Object.hasOwn(SQL,key),'INVALID_QUERY',500);
    try {const [rows]=await this.pool.execute(SQL[key],params);need(Array.isArray(rows),'GAME_DB_UNAVAILABLE',503);return rows;}
    catch(error){if(error instanceof ApiError)throw error;throw new ApiError('GAME_DB_UNAVAILABLE',503);}
  }
  async identity(accountId) {
    decimalID(accountId);const rows=await this.select('identity',[accountId]);
    if(rows.length===0)return null;need(rows.length===1 && id(rows[0].id)===accountId,'INVALID_GAME_DATA',503);
    return {id:accountId,nickname:cleanText(rows[0].name,24)};
  }
  async snapshot(accountId,now=Math.floor(Date.now()/1000)) {
    decimalID(accountId);const accounts=await this.select('account',[accountId]);need(accounts.length===1 && id(accounts[0].id)===accountId,'ACCOUNT_NOT_FOUND',404);
    const season=Math.floor(Math.max(0,now-1704067200)/(90*86400))+1;
    const keys=['bank','cars','houses','businesses','fuel','renters','hotels','pass','tasks','owner'];
    const values=await Promise.all(keys.map(key=>this.select(key,key==='owner'?[]:['pass','tasks'].includes(key)?[accountId,season]:[accountId])));
    const data=Object.fromEntries(keys.map((key,i)=>[key,values[i]]));
    for(const key of ['cars','houses','businesses','fuel','renters','hotels'])for(const row of data[key])need(decimal(row.owner_id)===accountId,'INVALID_GAME_DATA',503);
    for(const row of data.bank)need(decimal(row.uid)===accountId,'INVALID_GAME_DATA',503);
    for(const key of ['pass','tasks'])for(const row of data[key])need(decimal(row.account_id)===accountId && num(row.season)===season,'INVALID_GAME_DATA',503);
    const result=projectAccount(accounts[0],data.owner,now);
    result.bankAccounts=data.bank.slice(0,8).map(row=>({id:id(row.id),name:cleanText(row.name,64),balance:money(row.balance),createdAt:timestamp(row.reg_time)}));
    result.vehicles=data.cars.slice(0,100).map(row=>{const modelId=num(row.model_id),meta=models.get(modelId);return {id:id(row.id),modelId,modelName:meta?.name??null,classLabel:null,typeRaw:meta?.vi_type_raw??null,
      plate:{number:cleanText(row.number,7),type:num(row.platetype),region:'52',regionSource:'game-loader-default'},locked:bool(row.status),mileage:finite(row.mileage),health:finite(row.health),fuelLitres:finite(row.fuel_litres),createdAt:timestamp(row.create_time),expiresAt:timestamp(row.expire_time),liveLoaded:null,
      configuredDealerPrice:meta?money(meta.catalog_price_game_rub):null,configuredDonatePrice:meta?money(meta.configured_donate_rub,'donate_rub'):null,purchasePrice:null};});
    result.property={houses:data.houses.slice(0,100).map(projectHouse),businesses:data.businesses.slice(0,100).map(row=>({id:id(row.id),name:cleanText(row.name,64),type:num(row.type),typeName:businesses.get(num(row.type))??null,classLabel:null,address:null,governmentPrice:money(row.price),dailyUpkeep:money(row.rent_price),locked:bool(row.lock),paidUntil:timestamp(row.rent_time),evictionFlag:decimal(row.eviction),pendingReceipt:integer(row.dxp_receipt)>0n})),
      fuelStations:data.fuel.slice(0,100).map(row=>({id:id(row.id),name:cleanText(row.name,64),typeName:'АЗС',governmentPrice:money(row.price),dailyUpkeep:money(row.rent_price),locked:bool(row.lock),paidUntil:timestamp(row.rent_time),evictionFlag:decimal(row.eviction),address:null})),
      rentedRooms:data.renters.slice(0,100).map(row=>({id:id(row.id),houseId:id(row.house_id),roomId:decimal(row.room_id),paidUntil:timestamp(row.rent_time),ownership:'rental'})),
      hotelRooms:data.hotels.slice(0,100).map(row=>({id:id(row.id),hotelGroup:num(row.hotel_id),paidUntil:timestamp(row.rent_time),locked:bool(row.status),ownership:'rental'}))};
    const pass=data.pass[0];
    result.battlePass=pass?{started:true,season,level:decimal(pass.level),exp:decimal(pass.exp),expPerLevel:1500,maximumLevel:75,premium:bool(pass.premium),deluxeTier:null,claimedStandard:/^[01]{75}$/.test(pass.claimed_std)?pass.claimed_std:null,claimedPremium:/^[01]{75}$/.test(pass.claimed_prem)?pass.claimed_prem:null,marathonDay:decimal(pass.marathon_day),marathonClaimed:/^[01]{14}$/.test(pass.marathon_claimed)?pass.marathon_claimed:null,
      tasks:data.tasks.slice(0,100).map(row=>({id:id(row.id),taskId:decimal(row.task_id),weekly:bool(row.weekly),progress:decimal(row.progress),done:bool(row.done),claimed:bool(row.claimed),issuedAt:timestamp(row.issued_at),slot:num(row.slot)}))}:{started:false,season};
    result.snapshot={source:'game-mysql-saved-values',fetchedAt:new Date(now*1000).toISOString(),allWalletsTransactionallyConsistent:false,liveOnlineProvided:false,truncated:Object.fromEntries(keys.filter(k=>!['pass','owner'].includes(k)).map(k=>[k,data[k].length>(k==='bank'?8:100)]))};
    return result;
  }
}
