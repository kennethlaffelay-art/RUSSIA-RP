import { DatabaseSync } from 'node:sqlite';
import { randomInt } from 'node:crypto';
import { closeSync, existsSync, lstatSync, openSync, statSync } from 'node:fs';
import { dirname } from 'node:path';
import { constantHex, decimalID, mac, randomHex, randomToken, sha256 } from './auth.mjs';
import { ApiError, need } from './errors.mjs';
import { canonicalRequest, serviceCodeMAC, signQueueResponse } from './queue-protocol.mjs';

const ACTIVE = new Set(['CREATED','CLAIMED','AWAITING_TG','READY']);
const SCHEMA = `
 PRAGMA foreign_keys=ON; PRAGMA busy_timeout=5000; PRAGMA synchronous=FULL;
 CREATE TABLE IF NOT EXISTS principals(telegram_id TEXT PRIMARY KEY, first_name TEXT NOT NULL, username TEXT, plan_limit INTEGER NOT NULL CHECK(plan_limit BETWEEN 1 AND 20));
 CREATE TABLE IF NOT EXISTS auth_sessions(token_hash TEXT PRIMARY KEY,telegram_id TEXT NOT NULL REFERENCES principals(telegram_id),csrf_token TEXT NOT NULL,created_at INTEGER NOT NULL,expires_at INTEGER NOT NULL);
 CREATE INDEX IF NOT EXISTS session_expiration ON auth_sessions(expires_at);
 CREATE TABLE IF NOT EXISTS init_replays(digest TEXT PRIMARY KEY,expires_at INTEGER NOT NULL);
 CREATE TABLE IF NOT EXISTS limits(bucket TEXT NOT NULL,stamp INTEGER NOT NULL,nonce TEXT NOT NULL PRIMARY KEY);
 CREATE INDEX IF NOT EXISTS limit_window ON limits(bucket,stamp);
 CREATE TABLE IF NOT EXISTS challenges(id TEXT PRIMARY KEY,telegram_id TEXT NOT NULL REFERENCES principals(telegram_id),server_id TEXT NOT NULL,code_lookup TEXT UNIQUE,created_at INTEGER NOT NULL,expires_at INTEGER NOT NULL,status TEXT NOT NULL,account_id TEXT,boot_id TEXT,session_epoch INTEGER,game_approved_at INTEGER,telegram_approved_at INTEGER,approval_nonce_hash TEXT,final_nonce TEXT);
 CREATE UNIQUE INDEX IF NOT EXISTS one_active_challenge ON challenges(telegram_id,server_id) WHERE status IN('CREATED','CLAIMED','AWAITING_TG','READY');
 CREATE TABLE IF NOT EXISTS links(server_id TEXT NOT NULL,account_id TEXT NOT NULL,telegram_id TEXT NOT NULL REFERENCES principals(telegram_id),created_at INTEGER NOT NULL,PRIMARY KEY(server_id,account_id));
 CREATE INDEX IF NOT EXISTS links_principal ON links(telegram_id,server_id);
 CREATE TABLE IF NOT EXISTS game_boots(server_id TEXT PRIMARY KEY,boot_id TEXT NOT NULL,issued_at INTEGER NOT NULL,last_seen_at INTEGER NOT NULL DEFAULT 0);
 CREATE TABLE IF NOT EXISTS game_requests(request_id TEXT PRIMARY KEY,request_digest TEXT NOT NULL,response_json TEXT NOT NULL,expires_at INTEGER NOT NULL);
 CREATE TABLE IF NOT EXISTS audit(id INTEGER PRIMARY KEY,kind TEXT NOT NULL,telegram_id TEXT,server_id TEXT,account_id TEXT,challenge_id TEXT,created_at INTEGER NOT NULL);
`;

/** State belongs to the backend alone; this class never connects to game MySQL. */
export class IntegrationStore {
  constructor(filename, { defaultAccountLimit = 1 } = {}) {
    need(Number.isInteger(defaultAccountLimit) && defaultAccountLimit >= 1 && defaultAccountLimit <= 20, 'INVALID_PLAN_LIMIT', 500);
    if (filename !== ':memory:') {
      const parent = lstatSync(dirname(filename));
      need(parent.isDirectory() && !parent.isSymbolicLink(), 'UNSAFE_STATE_DIRECTORY', 500);
      if (!existsSync(filename)) closeSync(openSync(filename, 'wx', 0o600));
      const file = lstatSync(filename); need(file.isFile() && !file.isSymbolicLink(), 'UNSAFE_STATE_FILE', 500);
      if (process.platform !== 'win32') need((statSync(filename).mode & 0o077) === 0, 'STATE_FILE_NOT_PRIVATE', 500);
    }
    this.db = new DatabaseSync(filename, { allowExtension: false, enableForeignKeyConstraints: true });
    this.db.exec(SCHEMA); this.db.exec('PRAGMA journal_mode=WAL'); this.defaultAccountLimit = defaultAccountLimit;
  }
  close() { this.db.close(); }
  get(sql, ...params) { return this.db.prepare(sql).get(...params); }
  all(sql, ...params) { return this.db.prepare(sql).all(...params); }
  run(sql, ...params) { return this.db.prepare(sql).run(...params); }
  transaction(fn) {
    this.db.exec('BEGIN IMMEDIATE');
    try { const result = fn(); need(!(result instanceof Promise), 'ASYNC_STATE_TRANSACTION', 500); this.db.exec('COMMIT'); return result; }
    catch (error) { this.db.exec('ROLLBACK'); throw error; }
  }
  prune(now) {
    this.run('DELETE FROM auth_sessions WHERE expires_at<=?',now);
    this.run('DELETE FROM init_replays WHERE expires_at<=?',now);
    this.run('DELETE FROM limits WHERE stamp<=?',now-3600);
    this.run('DELETE FROM game_requests WHERE expires_at<=?',now);
    this.run("UPDATE challenges SET status='EXPIRED',code_lookup=NULL,final_nonce=NULL WHERE expires_at<=? AND status IN('CREATED','CLAIMED','AWAITING_TG','READY')",now);
  }
  audit(kind, now, row = {}) {
    this.run('INSERT INTO audit(kind,telegram_id,server_id,account_id,challenge_id,created_at) VALUES(?,?,?,?,?,?)',kind,row.telegram_id??null,row.server_id??null,row.account_id??null,row.id??null,now);
  }
  consumeLimit(bucket, now, shortWindow, shortMaximum, longMaximum) {
    const short = this.get('SELECT COUNT(*) AS n FROM limits WHERE bucket=? AND stamp>?',bucket,now-shortWindow).n;
    const long = this.get('SELECT COUNT(*) AS n FROM limits WHERE bucket=? AND stamp>?',bucket,now-3600).n;
    if (short >= shortMaximum || long >= longMaximum) return false;
    this.run('INSERT INTO limits(bucket,stamp,nonce) VALUES(?,?,?)',bucket,now,randomHex()); return true;
  }
  createSession(identity, now) {
    return this.transaction(() => {
      this.prune(now);
      need(!this.get('SELECT digest FROM init_replays WHERE digest=?',identity.replayDigest),'TELEGRAM_AUTH_REPLAY',401);
      this.run('INSERT INTO principals(telegram_id,first_name,username,plan_limit) VALUES(?,?,?,?) ON CONFLICT(telegram_id) DO UPDATE SET first_name=excluded.first_name,username=excluded.username',identity.telegramId,identity.firstName,identity.username,this.defaultAccountLimit);
      this.run('INSERT INTO init_replays(digest,expires_at) VALUES(?,?)',identity.replayDigest,identity.replayExpiresAt);
      const token = randomToken(), csrf = randomToken();
      this.run('INSERT INTO auth_sessions(token_hash,telegram_id,csrf_token,created_at,expires_at) VALUES(?,?,?,?,?)',sha256(token),identity.telegramId,csrf,now,now+900);
      this.run('DELETE FROM auth_sessions WHERE telegram_id=? AND token_hash NOT IN(SELECT token_hash FROM auth_sessions WHERE telegram_id=? ORDER BY created_at DESC,rowid DESC LIMIT 5)',identity.telegramId,identity.telegramId);
      return { token, csrf, expiresAt:now+900, user:{id:identity.telegramId,firstName:identity.firstName,username:identity.username} };
    });
  }
  session(token, now, csrf = null, requireCSRF = false) {
    need(typeof token === 'string' && /^[A-Za-z0-9_-]{43}$/.test(token),'AUTH_REQUIRED',401);
    const session = this.get('SELECT s.telegram_id,s.csrf_token,s.expires_at,p.first_name,p.username,p.plan_limit FROM auth_sessions s JOIN principals p ON p.telegram_id=s.telegram_id WHERE token_hash=? AND expires_at>?',sha256(token),now);
    need(session,'AUTH_REQUIRED',401);
    if (requireCSRF) need(typeof csrf==='string' && constantHex(sha256(csrf),sha256(session.csrf_token)),'CSRF_REJECTED',403);
    return session;
  }
  resumeSession(identity,token,now) {
    return this.transaction(()=>{
      const current=this.session(token,now);need(current.telegram_id===identity.telegramId,'AUTH_REQUIRED',401);
      this.run('INSERT INTO init_replays(digest,expires_at) VALUES(?,?) ON CONFLICT(digest) DO NOTHING',identity.replayDigest,identity.replayExpiresAt);
      return {token,csrf:current.csrf_token,expiresAt:current.expires_at,user:{id:current.telegram_id,firstName:current.first_name,username:current.username}};
    });
  }
  revokeSession(token) { if(typeof token==='string')this.run('DELETE FROM auth_sessions WHERE token_hash=?',sha256(token)); }
  listLinks(telegramId) { return this.all('SELECT server_id,account_id,created_at FROM links WHERE telegram_id=? ORDER BY server_id,account_id',telegramId); }
  owns(telegramId,serverId,accountId) { decimalID(accountId); return !!this.get('SELECT 1 FROM links WHERE telegram_id=? AND server_id=? AND account_id=?',telegramId,serverId,accountId); }
  gameHealth(serverId,now) {const row=this.get('SELECT last_seen_at FROM game_boots WHERE server_id=?',serverId);return {serviceHeartbeatFresh:!!row && now-row.last_seen_at<=45 && now>=row.last_seen_at,lastHeartbeatAt:row?.last_seen_at??null,playerOnlineVerified:false};}
  createChallenge(telegramId, serverId, now, codeLookupKey, pepper) {
    return this.transaction(() => {
      this.prune(now);
      need(this.consumeLimit(`create:${telegramId}`,now,30,1,5),'RATE_LIMITED',429);
      const principal = this.get('SELECT plan_limit FROM principals WHERE telegram_id=?',telegramId); need(principal,'AUTH_REQUIRED',401);
      need(this.get('SELECT COUNT(*) AS n FROM links WHERE telegram_id=?',telegramId).n < principal.plan_limit,'ACCOUNT_LIMIT_REACHED',409);
      this.run("UPDATE challenges SET status='CANCELLED',code_lookup=NULL,final_nonce=NULL WHERE telegram_id=? AND server_id=? AND status IN('CREATED','CLAIMED','AWAITING_TG','READY')",telegramId,serverId);
      for (let attempt=0;attempt<20;attempt++) {
        const code = String(randomInt(1000000)).padStart(6,'0');
        const lookup = mac(pepper,`RRP-LINK-LOOKUP-1|${serverId}|${serviceCodeMAC(codeLookupKey,serverId,code)}`);
        if(this.get('SELECT 1 FROM challenges WHERE code_lookup=?',lookup))continue;
        const id=randomHex();this.run("INSERT INTO challenges(id,telegram_id,server_id,code_lookup,created_at,expires_at,status) VALUES(?,?,?,?,?,?,'CREATED')",id,telegramId,serverId,lookup,now,now+300);
        this.audit('challenge_created',now,{id,telegram_id:telegramId,server_id:serverId});
        return {id,code,serverId,expiresAt:now+300,status:'CREATED',gameCommand:`/telegram ${code}`};
      }
      throw new ApiError('CODE_CAPACITY_UNAVAILABLE',503);
    });
  }
  challengeForOwner(id, telegramId, now) {
    this.prune(now); const row=this.get('SELECT * FROM challenges WHERE id=? AND telegram_id=?',id,telegramId); need(row,'NOT_FOUND',404);
    return {id:row.id,status:row.status,serverId:row.server_id,accountId:row.account_id,expiresAt:row.expires_at,gameConfirmed:row.game_approved_at!==null,telegramConfirmed:row.telegram_approved_at!==null};
  }
  confirmChallenge(id, telegramId, now) {
    return this.transaction(() => {
      this.prune(now);const row=this.get('SELECT * FROM challenges WHERE id=? AND telegram_id=?',id,telegramId);need(row,'NOT_FOUND',404);
      need(ACTIVE.has(row.status) && row.account_id,'CHALLENGE_NOT_READY',409);
      need(!row.game_approved_at || now-row.game_approved_at<=60,'GAME_CONFIRMATION_EXPIRED',409);
      this.run('UPDATE challenges SET telegram_approved_at=? WHERE id=?',now,id);
      if(row.game_approved_at)this.makeReady(id);
      this.audit('telegram_confirmed',now,row);return this.challengeForOwner(id,telegramId,now);
    });
  }
  cancelChallenge(id, telegramId, now) {
    return this.transaction(() => {
      const row=this.get('SELECT * FROM challenges WHERE id=? AND telegram_id=?',id,telegramId);need(row,'NOT_FOUND',404);
      if(ACTIVE.has(row.status)){this.terminal(id,'CANCELLED');this.audit('challenge_cancelled',now,row);}
      return {id,status:ACTIVE.has(row.status)?'CANCELLED':row.status};
    });
  }
  makeReady(id) {
    this.run("UPDATE challenges SET status='READY',final_nonce=COALESCE(final_nonce,?) WHERE id=?",randomHex(),id);
  }
  terminal(id,status) { this.run('UPDATE challenges SET status=?,code_lookup=NULL,final_nonce=NULL,approval_nonce_hash=NULL WHERE id=?',status,id); }
  actorMatches(row, request) { return row && row.server_id===request.server_id && row.boot_id===request.boot_id && row.account_id===String(request.account_id) && row.session_epoch===request.session_epoch; }

  /** Request is signature/freshness checked by queue-protocol before entry. */
  gameRequest(request, now, serviceKey, pepper, accountExists=true) {
    return this.transaction(() => {
      this.prune(now);
      const requestDigest=sha256(canonicalRequest(request)), previous=this.get('SELECT * FROM game_requests WHERE request_id=?',request.request_id);
      if(previous){need(constantHex(previous.request_digest,requestDigest),'BRIDGE_NONCE_CONFLICT',409);return JSON.parse(previous.response_json);}
      let values;
      if(request.action==='boot') {
        const old=this.get('SELECT * FROM game_boots WHERE server_id=?',request.server_id);
        if(old && old.boot_id!==request.boot_id && request.issued_at<=old.issued_at)values={status:'STALE'};
        else {
          if(!old || old.boot_id!==request.boot_id)this.run("UPDATE challenges SET status='CANCELLED',code_lookup=NULL,final_nonce=NULL WHERE server_id=? AND boot_id IS NOT NULL AND boot_id<>? AND status IN('CREATED','CLAIMED','AWAITING_TG','READY')",request.server_id,request.boot_id);
          this.run('INSERT INTO game_boots(server_id,boot_id,issued_at,last_seen_at) VALUES(?,?,?,?) ON CONFLICT(server_id) DO UPDATE SET boot_id=excluded.boot_id,issued_at=MAX(game_boots.issued_at,excluded.issued_at),last_seen_at=excluded.last_seen_at',request.server_id,request.boot_id,request.issued_at,now);values={status:'OK'};
        }
      } else {
        const boot=this.get('SELECT boot_id FROM game_boots WHERE server_id=?',request.server_id);
        if(!boot || boot.boot_id!==request.boot_id)values={status:'STALE'};
        else {
          this.run('UPDATE game_boots SET last_seen_at=? WHERE server_id=? AND boot_id=?',now,request.server_id,request.boot_id);
          if(request.action==='heartbeat')values={status:'OK'};
          else if(request.action==='claim')values=this.claim(request,now,pepper,accountExists);
          else values=this.gameTransition(request,now);
        }
      }
      const response=signQueueResponse(request,values,serviceKey,now);
      this.run('INSERT INTO game_requests(request_id,request_digest,response_json,expires_at) VALUES(?,?,?,?)',request.request_id,requestDigest,JSON.stringify(response),now+3600);
      return response;
    });
  }
  claim(request,now,pepper,accountExists) {
    const allowed=this.consumeLimit(`claim:${request.server_id}:${request.account_id}`,now,300,5,20);
    const global=this.consumeLimit(`server:${request.server_id}`,now,60,200,6000);
    if(!allowed || !global)return {status:'RATE_LIMITED'};
    if(!accountExists)return {status:'DENIED'};
    const lookup=mac(pepper,`RRP-LINK-LOOKUP-1|${request.server_id}|${request.argument}`);
    const row=this.get("SELECT * FROM challenges WHERE server_id=? AND code_lookup=? AND status='CREATED' AND expires_at>?",request.server_id,lookup,now);
    if(!row)return {status:'DENIED'};
    const linked=this.get('SELECT telegram_id FROM links WHERE server_id=? AND account_id=?',request.server_id,String(request.account_id));
    if(linked) {
      if(linked.telegram_id!==row.telegram_id)return {status:'DENIED'};
      this.run('UPDATE challenges SET account_id=?,boot_id=?,session_epoch=? WHERE id=?',String(request.account_id),request.boot_id,request.session_epoch,row.id);
      this.terminal(row.id,'LINKED');return {status:'ALREADY_LINKED',claim_id:row.id,telegram_id:row.telegram_id,expires_at:row.expires_at};
    }
    const nonce=randomHex();
    this.run("UPDATE challenges SET status='CLAIMED',code_lookup=NULL,account_id=?,boot_id=?,session_epoch=?,approval_nonce_hash=? WHERE id=?",String(request.account_id),request.boot_id,request.session_epoch,sha256(nonce),row.id);
    this.audit('game_claimed',now,{...row,account_id:String(request.account_id)});
    return {status:'PROMPT',claim_id:row.id,telegram_id:row.telegram_id,confirmation_nonce:nonce,expires_at:row.expires_at};
  }
  gameTransition(request,now) {
    if(request.action==='cancel' && request.argument==='-') {
      this.run("UPDATE challenges SET status='CANCELLED',code_lookup=NULL,final_nonce=NULL,approval_nonce_hash=NULL WHERE server_id=? AND boot_id=? AND account_id=? AND session_epoch=? AND status IN('CLAIMED','AWAITING_TG','READY')",request.server_id,request.boot_id,String(request.account_id),request.session_epoch);
      this.audit('game_context_cancelled',now,{server_id:request.server_id,account_id:String(request.account_id)});
      return {status:'CANCELLED'};
    }
    const [id,nonce]=request.argument.split(':');const row=this.get('SELECT * FROM challenges WHERE id=?',id);
    if(!this.actorMatches(row,request))return {status:'DENIED'};
    const base={claim_id:id,telegram_id:row.telegram_id,expires_at:row.expires_at};
    if(row.status==='LINKED')return {...base,status:request.action==='validate'?'LINKED':'ALREADY_LINKED'};
    if(!ACTIVE.has(row.status))return {...base,status:row.status==='CANCELLED'?'CANCELLED':'EXPIRED'};
    if(request.action==='cancel'){this.terminal(id,'CANCELLED');this.audit('game_cancelled',now,row);return {...base,status:'CANCELLED'};}
    if(row.game_approved_at && now-row.game_approved_at>60){this.terminal(id,'EXPIRED');return {...base,status:'EXPIRED'};}
    if(request.action==='approve') {
      if(!row.approval_nonce_hash || !constantHex(sha256(nonce),row.approval_nonce_hash))return {...base,status:'DENIED'};
      this.run("UPDATE challenges SET game_approved_at=?,approval_nonce_hash=NULL,status='AWAITING_TG' WHERE id=?",now,id);
      if(row.telegram_approved_at)this.makeReady(id);this.audit('game_confirmed',now,row);return {...base,status:'WAIT'};
    }
    if(request.action==='status')return row.status==='READY'?{...base,status:'CHECK',confirmation_nonce:row.final_nonce,expires_at:Math.min(row.expires_at,row.game_approved_at+60)}:{...base,status:'WAIT'};
    if(request.action==='validate') {
      if(row.status!=='READY' || !row.game_approved_at || !row.telegram_approved_at || !constantHex(nonce,row.final_nonce))return {...base,status:'DENIED'};
      const linked=this.get('SELECT telegram_id FROM links WHERE server_id=? AND account_id=?',row.server_id,row.account_id);
      if(linked && linked.telegram_id!==row.telegram_id){this.terminal(id,'CANCELLED');return {...base,status:'DENIED'};}
      const principal=this.get('SELECT plan_limit FROM principals WHERE telegram_id=?',row.telegram_id);
      if(!linked && this.get('SELECT COUNT(*) AS n FROM links WHERE telegram_id=?',row.telegram_id).n>=principal.plan_limit){this.terminal(id,'CANCELLED');return {...base,status:'QUOTA_EXCEEDED'};}
      this.run('INSERT INTO links(server_id,account_id,telegram_id,created_at) VALUES(?,?,?,?) ON CONFLICT(server_id,account_id) DO NOTHING',row.server_id,row.account_id,row.telegram_id,now);
      this.terminal(id,'LINKED');this.audit('link_committed',now,row);return {...base,status:'LINKED'};
    }
    return {...base,status:'DENIED'};
  }
}
