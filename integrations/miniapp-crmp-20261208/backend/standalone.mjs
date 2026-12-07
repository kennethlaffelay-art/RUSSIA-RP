import { createServer } from 'node:http';
import { configuration } from './config.mjs';
import { createIntegration } from './integration.mjs';
import { ApiError,need } from './errors.mjs';

let service,server,stopping=false;
async function stop() {
  if(stopping)return;stopping=true;
  const cutoff=setTimeout(()=>process.exit(1),6000);cutoff.unref();
  try {
    if(server){server.closeIdleConnections();await new Promise(r=>server.close(r));}
    if(service)await service.stop();
    clearTimeout(cutoff);
  }catch{process.exitCode=1;}
}
async function main() {
  const args=process.argv.slice(2);need(args.length===0 || args.length===1 && args[0]==='--check-config','UNKNOWN_ARGUMENT',500);
  if(args[0]==='--check-config'){const config=configuration(process.env);console.log(JSON.stringify({configurationLoaded:true,linkingEnabled:config.linkingEnabled}));return;}
  const port=Number(process.env.MINIAPP_API_PORT??3101);need(Number.isInteger(port)&&port>=1024&&port<=65535,'INVALID_API_PORT',500);
  service=createIntegration(process.env,{onError:code=>console.error('CRMP API status: '+code)});
  await service.start();
  server=createServer(async(req,res)=>{
    if(!await service.handle(req,res)){res.writeHead(404,{'Content-Type':'application/json','Cache-Control':'no-store'});res.end('{"error":{"code":"NOT_FOUND"}}');}
  });
  server.requestTimeout=10000;server.headersTimeout=5000;server.keepAliveTimeout=5000;server.maxHeadersCount=50;server.maxRequestsPerSocket=100;
  server.on('error',()=>{console.error('CRMP API listener unavailable');process.exitCode=1;stop();});
  server.listen(port,'127.0.0.1',()=>console.log('CRMP API listening on loopback; no public socket opened'));
  process.once('SIGTERM',stop);process.once('SIGINT',stop);
}
main().catch(async error=>{console.error(error instanceof ApiError?error.code:'CRMP_API_START_FAILED');process.exitCode=1;await stop();});
