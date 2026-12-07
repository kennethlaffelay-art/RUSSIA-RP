"""Prepare private, inactive credentials and admin SQL. Never connects or applies it."""
from pathlib import Path
import json,re,secrets
R=Path(__file__).resolve().parent;W=R.parents[1]
P=Path.home()/'.codex/private/russia-rp-unified/miniapp-connect-20261208'
def main():
 inventory=json.loads((R/'access-inventory.json').read_text('utf8'));db=inventory['mysql']['identity'][0]['db'];assert re.fullmatch('[A-Za-z0-9_]{1,48}',db)
 bridge='rrp_bridge_'+db;P.mkdir(parents=True,exist_ok=True)
 targets=[P/n for n in ('miniapp.env.pending','telegram_bridge.ini.pending','provision-admin.private.sql','pending-credentials.private.json')]
 assert not any(p.exists()or p.is_symlink()for p in targets),'Private pending provisioning already exists'
 passwords={name:secrets.token_urlsafe(48)for name in ('readonly','game_queue','api_queue')}
 keys={name:secrets.token_hex(32)for name in ('service','lookup','pepper')};assert len(set(keys.values()))==3
 grants=(W/'work/miniapp-crmp-20261207/READ-ONLY-GRANTS.sql.example').read_text('utf8').replace('__GAME_DATABASE__',db)
 schema=(R/'backend/bridge-schema.sql').read_text('utf8');assert 'INSERT INTO'not in schema and 'DROP TABLE'not in schema
 # Deliberately no IF NOT EXISTS: existing role/database means STOP for review.
 sql=f"-- ADMIN ONLY. Prepared, not applied. Does not modify existing gameplay tables.\nCREATE USER 'rrp_miniapp_ro'@'72.56.109.163' IDENTIFIED BY '{passwords['readonly']}' REQUIRE SSL WITH MAX_USER_CONNECTIONS 5;\n"+grants+f"\nCREATE DATABASE `{bridge}` CHARACTER SET utf8mb4 COLLATE utf8mb4_bin;\nUSE `{bridge}`;\n"+schema+f"\nCREATE USER 'rrp_game_linker'@'127.0.0.1' IDENTIFIED BY '{passwords['game_queue']}' WITH MAX_USER_CONNECTIONS 3;\nCREATE USER 'rrp_api_linker'@'72.56.109.163' IDENTIFIED BY '{passwords['api_queue']}' REQUIRE SSL WITH MAX_USER_CONNECTIONS 5;\nGRANT INSERT ON `{bridge}`.miniapp_game_requests TO 'rrp_game_linker'@'127.0.0.1';\nGRANT SELECT ON `{bridge}`.miniapp_game_responses TO 'rrp_game_linker'@'127.0.0.1';\nGRANT SELECT,DELETE ON `{bridge}`.miniapp_game_requests TO 'rrp_api_linker'@'72.56.109.163';\nGRANT SELECT,INSERT,DELETE ON `{bridge}`.miniapp_game_responses TO 'rrp_api_linker'@'72.56.109.163';\n"
 env=f"# INACTIVE: users/roles not provisioned. Merge BOT_TOKEN from existing VPS env without publishing it.\nBOT_TOKEN=\nMINIAPP_ORIGIN=\nMINIAPP_STATE_FILE=/var/lib/russia-rp-miniapp/state.sqlite\nMINIAPP_ACCOUNT_LIMIT=1\nMINIAPP_LINKING_ENABLED=false\nGAME_SERVER_ID=moscow\nGAME_BRIDGE_KEY={keys['service']}\nCHALLENGE_LOOKUP_KEY={keys['lookup']}\nLINKING_PEPPER={keys['pepper']}\nDB_HOST=5.182.4.101\nDB_PORT=3306\nDB_NAME={db}\nDB_USER=rrp_miniapp_ro\nDB_PASSWORD={passwords['readonly']}\nDB_CHARSET=utf8mb4\nDB_SSL_SERVER_NAME=\nDB_SSL_CA_FILE=\nBRIDGE_DB_HOST=5.182.4.101\nBRIDGE_DB_PORT=3306\nBRIDGE_DB_NAME={bridge}\nBRIDGE_DB_USER=rrp_api_linker\nBRIDGE_DB_PASSWORD={passwords['api_queue']}\nBRIDGE_DB_SSL_SERVER_NAME=\nBRIDGE_DB_SSL_CA_FILE=\n"
 ini=f"; INACTIVE. Loopback reachability and new bridge roles must be verified before enabled=1.\nenabled=0\nhost=127.0.0.1\nport=3306\ndatabase={bridge}\nuser=rrp_game_linker\npassword={passwords['game_queue']}\nserver_id=moscow\nservice_key={keys['service']}\nlookup_key={keys['lookup']}\n"
 values=[env,ini,sql,json.dumps({'status':'prepared-not-applied','database':db,'bridgeDatabase':bridge,'passwords':passwords,'keys':keys,'existingGameplayCredentialsCopied':False,'gameLoopbackRouteVerified':False},indent=2)+'\n']
 for p,body in zip(targets,values):
  with p.open('x',encoding='utf8',newline='\n')as f:f.write(body)
 report={'status':'prepared-not-applied','database':db,'databaseHost':'5.182.4.101','databasePort':3306,'readonlyUser':'rrp_miniapp_ro','readonlyClientHost':'72.56.109.163','readonlyGrantTables':12,'columnLevelSELECTOnly':True,'requireTLSForVpsRoles':True,'bridgeDatabase':bridge,'existingGameTablesAltered':False,'newPasswordGeneratedPrivately':True,'threeIndependentServiceKeysGenerated':True,'botTokenMissing':True,'verifiedProductionTLSIdentityMissing':True,'gameLoopbackRouteVerified':False,'credentialsPrintedOrUploaded':False,'privateDirectory':str(P),'liveSQLApplied':False}
 (R/'private-provisioning-report.json').write_text(json.dumps(report,indent=2)+'\n');print(json.dumps(report))
if __name__=='__main__':main()
