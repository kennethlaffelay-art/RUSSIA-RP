import { ApiError, need } from './errors.mjs';
import { RESPONSE_FIELDS, signQueueResponse, verifyQueueRequest } from './queue-protocol.mjs';

const INBOX_COLUMNS='`queue_seq`,`request_id`,`server_id`,`boot_id`,`session_epoch`,`account_id`,`action`,`argument`,`issued_at`,`mac`';
const OUTBOX_COLUMNS=[...RESPONSE_FIELDS,'mac'];
const INSERT_OUTBOX=`INSERT IGNORE INTO miniapp_game_responses(${OUTBOX_COLUMNS.map(k=>'`'+k+'`').join(',')}) VALUES(${OUTBOX_COLUMNS.map(()=>'?').join(',')})`;

/** Durable inbox -> idempotent private SQLite -> durable outbox. No gameplay writes. */
export class QueueWorker {
  constructor({pool,store,gameRepository,serverId,serviceKey,pepper,clock=()=>Math.floor(Date.now()/1000),onError=()=>{}}) {
    need(pool && typeof pool.getConnection==='function','BRIDGE_DB_NOT_CONFIGURED',503);
    this.pool=pool;this.store=store;this.gameRepository=gameRepository;this.serverId=serverId;
    this.serviceKey=serviceKey;this.pepper=pepper;this.clock=clock;this.onError=onError;
    this.running=false;this.stopping=false;this.timer=null;this.lastSuccessAt=null;this.lastError=null;
  }
  start(interval=500) {
    need(!this.timer && Number.isInteger(interval) && interval>=250,'QUEUE_ALREADY_STARTED',500);
    this.stopping=false;this.timer=setInterval(()=>{this.drain().catch(()=>{});},interval);this.timer.unref();
    return this.drain();
  }
  async stop() {this.stopping=true;if(this.timer)clearInterval(this.timer);this.timer=null;while(this.running)await new Promise(r=>setTimeout(r,10));}
  async drain() {
    if(this.running || this.stopping)return;this.running=true;let connection;
    try {
      connection=await this.pool.getConnection();
      await connection.beginTransaction();
      const [rows]=await connection.execute(`SELECT ${INBOX_COLUMNS} FROM miniapp_game_requests WHERE server_id=? ORDER BY queue_seq LIMIT 25 FOR UPDATE`,[this.serverId]);
      for(const row of rows) {
        const now=this.clock();let request;
        try {request=verifyQueueRequest(row,this.serviceKey,this.serverId,now);}
        catch(error) {
          if(!(error instanceof ApiError))throw error;
          // Invalid or stale input is removed without reflecting untrusted fields.
          await connection.execute('DELETE FROM miniapp_game_requests WHERE queue_seq=?',[row.queue_seq]);
          continue;
        }
        let response,exists=true;
        if(request.action==='claim') {
          try {exists=!!(await this.gameRepository.identity(String(request.account_id)));}
          catch(error) {if(!(error instanceof ApiError))throw error;response=signQueueResponse(request,{status:'UNAVAILABLE'},this.serviceKey,now);}
        }
        if(!response)response=this.store.gameRequest(request,now,this.serviceKey,this.pepper,exists);
        await connection.execute(INSERT_OUTBOX,OUTBOX_COLUMNS.map(k=>response[k]));
        const [saved]=await connection.execute('SELECT `mac` FROM miniapp_game_responses WHERE request_id=?',[request.request_id]);
        need(saved.length===1 && saved[0].mac===response.mac,'QUEUE_OUTBOX_CONFLICT',503);
        await connection.execute('DELETE FROM miniapp_game_requests WHERE queue_seq=?',[row.queue_seq]);
      }
      await connection.execute('DELETE FROM miniapp_game_responses WHERE expires_at<?',[this.clock()-86400]);
      await connection.commit();this.lastSuccessAt=this.clock();this.lastError=null;
    } catch(error) {
      if(connection)try{await connection.rollback();}catch{}
      this.lastError=error instanceof ApiError?error.code:'QUEUE_UNAVAILABLE';
      // Callback gets a fixed status, never SQL, arguments, credentials or OTP.
      this.onError(this.lastError);throw new ApiError(this.lastError,503);
    } finally {if(connection)connection.release();this.running=false;}
  }
  health(){return {running:!!this.timer,lastSuccessAt:this.lastSuccessAt,status:this.lastError?'unavailable':this.lastSuccessAt?'ready':'not_checked',lastError:this.lastError};}
}
