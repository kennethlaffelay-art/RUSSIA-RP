"""Read-only connection/privilege inventory; credentials never enter argv or reports."""
from pathlib import Path
import concurrent.futures,datetime,ftplib,hashlib,json,re,socket,subprocess,xml.etree.ElementTree as ET
R=Path(__file__).resolve().parent;W=R.parents[1]
P=Path.home()/'.codex/private/russia-rp-unified/miniapp-connect-20261208'
P.mkdir(parents=True,exist_ok=True);R.mkdir(parents=True,exist_ok=True)
def db():
 client=W/'work/crmp-mobile-rebase-20261206/runtime/official/mariadb-10.11.14-winx64/mariadb-10.11.14-winx64/bin/mariadb.exe'
 cfg=W/'work/unified-launch-20261206/server/private/maze-db.cfg'
 sql="SELECT DATABASE() AS db,CURRENT_USER() AS authenticatedUser,@@port AS port,@@version AS version; SELECT PRIVILEGE_TYPE,IS_GRANTABLE FROM information_schema.USER_PRIVILEGES; SELECT TABLE_SCHEMA,PRIVILEGE_TYPE,IS_GRANTABLE FROM information_schema.SCHEMA_PRIVILEGES WHERE TABLE_SCHEMA=DATABASE(); SHOW VARIABLES WHERE Variable_name IN ('have_ssl','require_secure_transport','bind_address')"
 p=subprocess.run([str(client),'--defaults-extra-file='+str(cfg),'--host=5.182.4.101','--connect-timeout=12','--default-character-set=utf8mb4','--xml','--execute',sql],capture_output=True,timeout=45,creationflags=subprocess.CREATE_NO_WINDOW)
 (P/'db-probe.stderr').write_bytes(p.stderr)
 if p.returncode:return {'connected':False,'exitCode':p.returncode}
 (P/'db-probe.xml').write_bytes(p.stdout);sets=[]
 for b in re.split(br'<\?xml[^>]+\?>',p.stdout):
  if b.strip():sets.append([{f.attrib['name']:f.text or '' for f in row.findall('field')}for row in ET.fromstring(b).findall('row')])
 return {'connected':True,'identity':sets[0],'globalPrivileges':sets[1],'schemaPrivileges':sets[2],'transport':sets[3]}
def ftp():
 cfg=json.loads((W/'work/unified-launch-20261206/server/private/maze-ftp.json').read_text('utf-8-sig'))
 f=ftplib.FTP(timeout=35,encoding='utf8');f.connect(cfg['host'],int(cfg.get('port',21)));f.login(cfg['user'],cfg['password']);f.voidcmd('TYPE I')
 dest=P/'live-baseline';dest.mkdir(exist_ok=True);rows=[]
 try:
  for name in ('gamemodes/reBR.amx','gamemodes/reBR.pwn','server.cfg','pawno/include/brdonate.inc'):
   chunks=[];total=0
   def collect(b):
    nonlocal total
    total+=len(b)
    if total>32*1024**2:raise ValueError('Live source exceeds bound')
    chunks.append(b)
   f.retrbinary('RETR '+name,collect,blocksize=262144);raw=b''.join(chunks);target=dest/name;target.parent.mkdir(parents=True,exist_ok=True);target.write_bytes(raw)
   rows.append({'path':name,'bytes':len(raw),'sha256':hashlib.sha256(raw).hexdigest()})
 finally:
  try:f.quit()
  except Exception:f.close()
 return {'connected':True,'files':rows,'remoteWrites':False}
def vps():
 rows=[]
 for port in (22,80,443):
  try:
   with socket.create_connection(('72.56.109.163',port),timeout=7)as s:
    r={'port':port,'reachable':True}
    if port==22:
     s.settimeout(4);banner=s.recv(256).decode('ascii','replace').strip();r['banner']=banner if banner.startswith('SSH-')else'not-SSH'
    rows.append(r)
  except (OSError,TimeoutError):rows.append({'port':port,'reachable':False})
 return {'host':'72.56.109.163','ports':rows,'authenticationAttempted':False}
def main():
 result={'startedUTC':datetime.datetime.now(datetime.timezone.utc).isoformat(),'databaseWrites':False,'remoteWrites':False}
 with concurrent.futures.ThreadPoolExecutor(max_workers=3)as pool:
  jobs={name:pool.submit(fn)for name,fn in [('mysql',db),('ftp',ftp),('vps',vps)]}
  for name,f in jobs.items():
   try:result[name]=f.result()
   except Exception as e:result[name]={'connected':False,'errorType':type(e).__name__}
 result['finishedUTC']=datetime.datetime.now(datetime.timezone.utc).isoformat();(R/'access-inventory.json').write_text(json.dumps(result,indent=2)+'\n');print(json.dumps(result))
if __name__=='__main__':main()
