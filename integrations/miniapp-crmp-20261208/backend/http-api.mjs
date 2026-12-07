import { ApiError, need } from './errors.mjs';
import { cleanText, decimalID, validateTelegramInitData } from './auth.mjs';
import { HEX64, SERVER_ID } from './queue-protocol.mjs';

const PREFIX='/api/crmp/v1';
const COOKIE='__Host-rrp_session';
const MAX_BODY=16384;
function cookieToken(req) {
  const raw=req.headers.cookie??'';need(Buffer.byteLength(raw)<=4096,'INVALID_COOKIE',401);
  const values=raw.split(';').map(s=>s.trim()).filter(s=>s.startsWith(COOKIE+'=')).map(s=>s.slice(COOKIE.length+1));
  need(values.length<=1,'INVALID_COOKIE',401);return values[0]??null;
}
function send(res,status,body) {
  res.writeHead(status,{'Content-Type':'application/json; charset=utf-8','Cache-Control':'no-store','Pragma':'no-cache','X-Content-Type-Options':'nosniff','Referrer-Policy':'no-referrer'});
  res.end(JSON.stringify(body));
}
async function body(req) {
  need(/^application\/json(?:\s*;\s*charset=utf-8)?$/i.test(req.headers['content-type']??''),'JSON_REQUIRED',415);
  if(req.headers['content-length']!==undefined)need(/^(0|[1-9][0-9]*)$/.test(req.headers['content-length']) && Number(req.headers['content-length'])<=MAX_BODY,'BODY_TOO_LARGE',413);
  const chunks=[];let size=0;
  for await(const chunk of req){size+=chunk.length;need(size<=MAX_BODY,'BODY_TOO_LARGE',413);chunks.push(chunk);}
  let value;try{value=JSON.parse(Buffer.concat(chunks).toString('utf8'));}catch{throw new ApiError('INVALID_JSON',400);}
  need(value && typeof value==='object' && !Array.isArray(value),'INVALID_JSON',400);return value;
}
function exactKeys(obj,keys) {need(Object.keys(obj).length===keys.length && keys.every(k=>Object.hasOwn(obj,k)),'INVALID_REQUEST');}

/** Mount before the existing static/bot handler; false means URL belongs elsewhere. */
export function createCrmpApi({botToken,appOrigin,store,gameRepository,serverId='moscow',gameBridgeKey,challengeLookupKey,pepper,linkingEnabled=false,queueWorker=null,clock=()=>Math.floor(Date.now()/1000),onError=()=>{}}) {
  const origin=new URL(appOrigin);need(origin.protocol==='https:' && origin.origin===appOrigin,'INVALID_APP_ORIGIN',500);
  need(SERVER_ID.test(serverId),'INVALID_SERVER_ID',500);
  for(const key of [gameBridgeKey,challengeLookupKey,pepper])need(typeof key==='string' && HEX64.test(key),'BRIDGE_KEYS_NOT_CONFIGURED',503);
  need(new Set([gameBridgeKey,challengeLookupKey,pepper]).size===3,'KEYS_MUST_BE_DISTINCT',500);
  const features=now=>({statistics:true,accountLinking:linkingEnabled===true && !!queueWorker && queueWorker.health().status==='ready' && store.gameHealth(serverId,now).serviceHeartbeatFresh,livePlayerOnline:false,payments:false});
  return async function handleCrmpAPI(req,res) {
    let url;try{url=new URL(req.url,appOrigin);}catch{return false;}
    if(url.pathname!==PREFIX && !url.pathname.startsWith(PREFIX+'/'))return false;
    req.setTimeout?.(10000,()=>req.destroy());
    try {
      need(url.origin===appOrigin,'ORIGIN_REJECTED',403);
      need(!url.search,'QUERY_PARAMETERS_NOT_ALLOWED');
      if(req.headers.origin!==undefined)need(req.headers.origin===appOrigin,'ORIGIN_REJECTED',403);
      const mutating=!['GET','HEAD'].includes(req.method);
      if(mutating)need(req.headers.origin===appOrigin,'ORIGIN_REQUIRED',403);
      const route=url.pathname.slice(PREFIX.length),now=clock();
      if(route==='/health' && req.method==='GET') {
        await gameRepository.health();send(res,200,{status:'ready',features:features(now)});return true;
      }
      if(route==='/session' && req.method==='POST') {
        const input=await body(req);exactKeys(input,['initData']);
        const identity=validateTelegramInitData(input.initData,botToken,now);
        let session;
        const existing=cookieToken(req);
        if(existing)try{session=store.resumeSession(identity,existing,now);}catch(error){if(!(error instanceof ApiError))throw error;}
        session??=store.createSession(identity,now);
        res.setHeader('Set-Cookie',`${COOKIE}=${session.token}; Path=/; Max-Age=${Math.max(0,session.expiresAt-now)}; HttpOnly; Secure; SameSite=Strict`);
        const {token,...safe}=session;send(res,200,{...safe,features:features(now)});return true;
      }
      // Bind reads to the current validated client identity as well. If an old
      // delayed Set-Cookie races a new account, its different CSRF value cannot
      // cause the new client's GET to return the old account's data.
      const token=cookieToken(req),session=store.session(token,now,req.headers['x-rrp-csrf'],true);
      if(route==='/session' && req.method==='GET') {
        send(res,200,{user:{id:session.telegram_id,firstName:session.first_name,username:session.username},csrf:session.csrf_token,expiresAt:session.expires_at,accountLimit:session.plan_limit,features:features(now)});return true;
      }
      if(route==='/session/logout' && req.method==='POST') {
        const input=await body(req);exactKeys(input,[]);store.revokeSession(token);
        res.setHeader('Set-Cookie',`${COOKIE}=; Path=/; Max-Age=0; HttpOnly; Secure; SameSite=Strict`);send(res,200,{loggedOut:true});return true;
      }
      if(route==='/accounts' && req.method==='GET') {
        const links=store.listLinks(session.telegram_id).filter(link=>link.server_id===serverId);
        const accounts=await Promise.all(links.map(async link=>{const account=await gameRepository.identity(link.account_id);return account?{...account,serverId,linkedAt:link.created_at}:{id:link.account_id,nickname:null,serverId,unavailable:true};}));
        send(res,200,{accounts,accountLimit:session.plan_limit});return true;
      }
      const account=/^\/accounts\/([1-9][0-9]{0,9})$/.exec(route);
      if(account && req.method==='GET') {
        decimalID(account[1]);need(store.owns(session.telegram_id,serverId,account[1]),'NOT_FOUND',404);
        send(res,200,await gameRepository.snapshot(account[1],now));return true;
      }
      if(route==='/link-challenges' && req.method==='POST') {
        const input=await body(req);exactKeys(input,[]);need(features(now).accountLinking,'LINKING_NOT_DEPLOYED',503);
        send(res,201,store.createChallenge(session.telegram_id,serverId,now,challengeLookupKey,pepper));return true;
      }
      const challenge=/^\/link-challenges\/([a-f0-9]{64})(\/confirm)?$/.exec(route);
      if(challenge) {
        const challengeId=challenge[1];
        if(!challenge[2] && req.method==='GET') {
          const current=store.challengeForOwner(challengeId,session.telegram_id,now);
          const identity=current.accountId?await gameRepository.identity(current.accountId):null;
          send(res,200,{...current,account:identity,serverName:'Москва'});return true;
        }
        if(challenge[2] && req.method==='POST') {
          const input=await body(req);exactKeys(input,[]);need(features(now).accountLinking,'LINKING_UNAVAILABLE',503);
          send(res,200,store.confirmChallenge(challengeId,session.telegram_id,now));return true;
        }
        if(!challenge[2] && req.method==='DELETE') {
          const input=await body(req);exactKeys(input,[]);send(res,200,store.cancelChallenge(challengeId,session.telegram_id,now));return true;
        }
      }
      throw new ApiError('NOT_FOUND',404);
    }catch(error) {
      // Failed verification of the currently presented Telegram identity must
      // not leave an older account authenticated in a shared WebView cookie jar.
      if(url.pathname===PREFIX+'/session' && req.method==='POST' && req.headers.origin===appOrigin && !res.headersSent) {
        try{store.revokeSession(cookieToken(req));}catch{}
        res.setHeader('Set-Cookie',`${COOKIE}=; Path=/; Max-Age=0; HttpOnly; Secure; SameSite=Strict`);
      }
      if(!res.headersSent)send(res,error instanceof ApiError?error.status:500,{error:{code:error instanceof ApiError?error.code:'INTERNAL_ERROR'}});
      if(!(error instanceof ApiError))onError('INTERNAL_ERROR');
      return true;
    }
  };
}
