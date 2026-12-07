import { readFileSync } from 'node:fs';
import { isIP, createConnection } from 'node:net';
import { need } from './errors.mjs';
import { HEX64, SERVER_ID } from './queue-protocol.mjs';

const required=(env,key)=>{need(typeof env[key]==='string' && env[key].trim().length>0,'MISSING_'+key,503);return env[key];};
const integer=(env,key,fallback,min,max)=>{const s=env[key]??String(fallback);need(/^(0|[1-9][0-9]*)$/.test(s),'INVALID_'+key,500);const n=Number(s);need(Number.isSafeInteger(n)&&n>=min&&n<=max,'INVALID_'+key,500);return n;};

export function poolOptions(env,prefix='DB_') {
  const connectHost=required(env,prefix+'HOST'),tlsName=required(env,prefix+'SSL_SERVER_NAME');
  need(!isIP(tlsName) && /^(?=.{1,253}$)[a-zA-Z0-9](?:[a-zA-Z0-9.-]*[a-zA-Z0-9])?$/.test(tlsName),'VERIFIED_TLS_DNS_NAME_REQUIRED',503);
  const port=integer(env,prefix+'PORT',3306,1,65535);
  const ssl={rejectUnauthorized:true,verifyIdentity:true,minVersion:'TLSv1.2'};
  if(env[prefix+'SSL_CA_FILE'])ssl.ca=readFileSync(env[prefix+'SSL_CA_FILE']);
  // mysql2 derives TLS identity from config.host. Keep it a verified DNS name,
  // while a separate stream may connect to an explicitly configured IP/tunnel.
  return {
    host:tlsName,port,user:required(env,prefix+'USER'),password:required(env,prefix+'PASSWORD'),database:required(env,prefix+'NAME'),
    stream:()=>createConnection({host:connectHost,port}),ssl,
    charset:'utf8mb4',supportBigNumbers:true,bigNumberStrings:true,decimalNumbers:false,dateStrings:true,
    multipleStatements:false,rowsAsArray:false,namedPlaceholders:false,enableKeepAlive:true,
    connectionLimit:4,waitForConnections:true,queueLimit:32,connectTimeout:5000,maxPreparedStatements:64,
    debug:false,trace:false,
  };
}
export function configuration(env=process.env) {
  const config={botToken:required(env,'BOT_TOKEN'),appOrigin:required(env,'MINIAPP_ORIGIN'),stateFile:required(env,'MINIAPP_STATE_FILE'),
    accountLimit:integer(env,'MINIAPP_ACCOUNT_LIMIT',1,1,20),serverId:env.GAME_SERVER_ID??'moscow',
    linkingEnabled:env.MINIAPP_LINKING_ENABLED==='true',gameBridgeKey:required(env,'GAME_BRIDGE_KEY'),challengeLookupKey:required(env,'CHALLENGE_LOOKUP_KEY'),pepper:required(env,'LINKING_PEPPER')};
  need(['true','false'].includes(env.MINIAPP_LINKING_ENABLED??'false'),'INVALID_LINKING_FLAG',500);
  let origin;try{origin=new URL(config.appOrigin);}catch{need(false,'INVALID_APP_ORIGIN',500);}
  need(origin.protocol==='https:' && origin.origin===config.appOrigin,'INVALID_APP_ORIGIN',500);
  need((env.DB_CHARSET??'utf8mb4')==='utf8mb4','INVALID_DB_CHARSET',500);
  need(SERVER_ID.test(config.serverId),'INVALID_SERVER_ID',500);
  for(const key of [config.gameBridgeKey,config.challengeLookupKey,config.pepper])need(HEX64.test(key),'INVALID_BRIDGE_KEY',500);
  need(new Set([config.gameBridgeKey,config.challengeLookupKey,config.pepper]).size===3,'KEYS_MUST_BE_DISTINCT',500);
  config.gamePoolOptions=poolOptions(env,'DB_');
  config.bridgePoolOptions=config.linkingEnabled?poolOptions(env,'BRIDGE_DB_'):null;
  return config;
}
