"""Read-only FTP witness: safe config fields and active AMX/PWN hashes only.
Never writes remote files or records config/credentials/player data.
"""
from pathlib import Path
from datetime import datetime,timezone
import argparse,ftplib,hashlib,json,re
OUT=Path(__file__).resolve().parent;ROOT=OUT.parents[1];WS=ROOT.parents[1]
CFG=WS/'work/unified-launch-20261206/server/private/maze-ftp.json'
SAFE_KEYS={'plugins','gamemode0','filterscripts','maxplayers','stream_distance','stream_rate','onfoot_rate','incar_rate','weapon_rate','lagcompmode','language'}
def now():return datetime.now(timezone.utc).isoformat()
def main():
 ap=argparse.ArgumentParser();ap.add_argument('--output',default='server-observation.json');args=ap.parse_args()
 assert re.fullmatch(r'[A-Za-z0-9_-]+\.json',args.output)
 target=OUT/args.output;assert not target.exists(),'Keep prior observations immutable'
 cfg=json.loads(CFG.read_text('utf-8-sig'));ftp=None
 report={'schema':'rrp-morning-readonly-server-observation-v1','startedUTC':now(),'remoteWrites':0,'databaseQueries':0,'sourceOrConfigBodySaved':False,'credentialsPrinted':False,'runningProcessMemoryVerified':False,'files':{}}
 try:
  ftp=ftplib.FTP(timeout=35,encoding='utf8');ftp.connect(cfg['host'],int(cfg.get('port',21)));ftp.login(cfg['user'],cfg['password']);ftp.voidcmd('TYPE I')
  chunks=[];count=0
  def collect(b):
   nonlocal count
   count+=len(b);assert count<=65536,'Server config size bound';chunks.append(b)
  ftp.retrbinary('RETR server.cfg',collect,blocksize=8192);raw=b''.join(chunks)
  report['configSHA256']=hashlib.sha256(raw).hexdigest();report['configBytes']=len(raw)
  text=raw.decode('utf-8-sig','replace')
  if '\ufffd'in text:text=raw.decode('cp1251')
  fields={}
  for line in text.splitlines():
   line=line.strip()
   if not line or line.startswith(('#','//',';')):continue
   parts=line.split(None,1)
   if len(parts)==2 and parts[0].lower()in SAFE_KEYS:
    value=parts[1].split('//',1)[0].strip();assert len(value)<=512
    fields[parts[0].lower()]=value
  mode=fields.get('gamemode0','').split()[0]
  assert re.fullmatch(r'[A-Za-z0-9_-]{1,80}',mode),'Unsupported gamemode token; no arbitrary remote path'
  report['safeConfigFields']=fields;report['activeMode']=mode
  for suffix in('.amx','.pwn'):
   name='gamemodes/'+mode+suffix;h=hashlib.sha256();received=0
   def digest(b):
    nonlocal received
    received+=len(b);assert received<=64*1024**2,'Gamemode byte bound';h.update(b)
   try:
    declared=ftp.size(name)
    report['files'][name]={'declaredBytes':declared}
    if declared is not None:assert 0<declared<=64*1024**2
    ftp.retrbinary('RETR '+name,digest,blocksize=262144)
    assert declared is None or received==declared
    report['files'][name]={'bytes':received,'sha256':h.hexdigest()}
   except ftplib.error_perm as e:
    if not str(e).startswith('550'):raise
    report['files'][name]={'available':False,'FTPCode':'550'}
  report['status']='passed'
 except Exception as e:
  report.update(status='failed',errorType=type(e).__name__)
 finally:
  if ftp:
   try:ftp.quit()
   except Exception:ftp.close()
 report['completedUTC']=now();report['scriptSHA256']=hashlib.sha256(Path(__file__).read_bytes()).hexdigest()
 target.write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
 print(json.dumps(report,ensure_ascii=False),flush=True)
 return 0 if report['status']=='passed'else 1
if __name__=='__main__':raise SystemExit(main())
