import mysql from 'mysql2/promise';
import { configuration } from './config.mjs';
import { createCrmpApi } from './http-api.mjs';
import { ReadOnlyGameRepository } from './game-repository.mjs';
import { IntegrationStore } from './store.mjs';
import { QueueWorker } from './queue-worker.mjs';
import { verifyGameDatabaseRole } from './db-role-policy.mjs';

export function createIntegration(env=process.env,{clock=()=>Math.floor(Date.now()/1000),onError=()=>{}}={}) {
  const config=configuration(env),gamePool=mysql.createPool(config.gamePoolOptions);
  const store=new IntegrationStore(config.stateFile,{defaultAccountLimit:config.accountLimit});
  const gameRepository=new ReadOnlyGameRepository(gamePool);
  const bridgePool=config.bridgePoolOptions?mysql.createPool(config.bridgePoolOptions):null;
  const queueWorker=bridgePool?new QueueWorker({pool:bridgePool,store,gameRepository,serverId:config.serverId,serviceKey:config.gameBridgeKey,pepper:config.pepper,clock,onError}):null;
  const handle=createCrmpApi({...config,store,gameRepository,queueWorker,clock,onError});
  return {
    handle,store,gameRepository,queueWorker,
    async start(){await verifyGameDatabaseRole(gamePool,config.gamePoolOptions.database);await gameRepository.health();if(queueWorker)await queueWorker.start();},
    async stop(){if(queueWorker)await queueWorker.stop();if(bridgePool)await bridgePool.end();await gamePool.end();store.close();},
  };
}
