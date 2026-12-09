"""Store a new encrypted backup on Maze; never modify a running mode/config/data."""
import datetime,ftplib,hashlib,json,pathlib,re,sys,uuid

import os
def fs(p):
 text=str(p.absolute())
 if os.name!='nt'or text.startswith('\\\\?\\'):return p
 return type(p)('\\\\?\\UNC\\'+text[2:]if text.startswith('\\\\')else'\\\\?\\'+text)
ROOT=fs(pathlib.Path(__file__).resolve().parent)
WS=ROOT.parents[1]
CFG=WS/'work/unified-launch-20261206/server/private/maze-ftp.json'
def sha(p):
 h=hashlib.sha256()
 with p.open('rb') as f:
  for b in iter(lambda:f.read(1048576),b''):h.update(b)
 return h.hexdigest()
def main():
 p=fs(pathlib.Path(sys.argv[1]).resolve());backup=(ROOT/'backup').resolve()
 if not p.is_relative_to(backup) or p.is_symlink() or not p.name.endswith('.zip.enc'):raise ValueError('Only owned encrypted backup may be uploaded')
 if p.stat().st_size>512*1024**2:raise ValueError('Backup exceeds upload bound')
 with p.open('rb') as f:
  if f.read(8)!=b'RRPBK01\0':raise ValueError('Authenticated encrypted backup required')
 digest=sha(p);name=p.stem[:70]+'-'+digest[:12]+'.zip.enc'
 if not re.fullmatch(r'[A-Za-z0-9][A-Za-z0-9_.-]+',name):raise ValueError('Unsafe backup name')
 cfg=json.loads(CFG.read_text('utf-8-sig'));ftp=None
 report={'schema':'rrp-maze-encrypted-backup-upload-v1','startedUTC':datetime.datetime.now(datetime.timezone.utc).isoformat(),'bytes':p.stat().st_size,'sha256':digest,'relativePath':'scriptfiles/rrp_backups/'+name,'serverConfigChanged':False,'gamemodeChanged':False,'databaseChanged':False,'serverRestarted':False,'keyUploaded':False,'plaintextUploaded':False}
 pending=name+'.pending-'+uuid.uuid4().hex[:12]
 def connect():
  f=ftplib.FTP(timeout=45,encoding='utf-8')
  f.connect(cfg['host'],int(cfg.get('port',21)));f.login(cfg['user'],cfg['password']);f.voidcmd('TYPE I');f.cwd('scriptfiles')
  try:f.mkd('rrp_backups')
  except ftplib.error_perm as e:
   if not str(e).startswith('550'):raise
  f.cwd('rrp_backups')
  return f
 def reconnect():
  nonlocal ftp
  try:ftp.close()
  except Exception:pass
  ftp=connect()
 try:
  ftp=connect()
  try:existing=ftp.size(name)
  except ftplib.error_perm as e:
   if not str(e).startswith('550'):raise
   existing=None
  if existing is None:
   # A provider may close its control socket during a long successful STOR.
   # Reuse a complete owned pending object instead of uploading it again.
   resumed=False
   for candidate in ftp.nlst():
    if re.fullmatch(re.escape(name)+r'\.pending-[a-f0-9]{12}',candidate) and ftp.size(candidate)==report['bytes']:
     pending=candidate;resumed=True;break
   sent=0;last=0
   def progress(b):
    nonlocal sent,last
    sent+=len(b)
    if sent-last>=16*1024**2:
     last=sent;print(json.dumps({'phase':'upload-encrypted','bytes':sent,'total':report['bytes']}),flush=True)
   if not resumed:
    report['pendingName']=pending
    (backup/(digest[:12]+'-maze-upload.partial.json')).write_text(json.dumps(report,indent=2)+'\n')
    try:
     with p.open('rb') as f:ftp.storbinary('STOR '+pending,f,blocksize=262144,callback=progress)
    except (EOFError,ConnectionError,ftplib.error_temp,OSError):
     reconnect()
     if ftp.size(pending)!=report['bytes']:raise
   reconnect()
   if ftp.size(pending)!=report['bytes']:raise ValueError('Remote upload length differs')
   verify_name=pending
  elif existing==report['bytes']:verify_name=name
  else:raise ValueError('Existing backup differs; no overwrite')
  h=hashlib.sha256();received=0;last=0
  def check(b):
   nonlocal received,last
   received+=len(b)
   if received>report['bytes']:raise ValueError('Remote backup read exceeds bound')
   h.update(b)
   if received-last>=32*1024**2:
    last=received;print(json.dumps({'phase':'verify-remote-encrypted','bytes':received,'total':report['bytes']}),flush=True)
  try:ftp.retrbinary('RETR '+verify_name,check,blocksize=262144)
  except (EOFError,ConnectionError,ftplib.error_temp,OSError):
   if received!=report['bytes'] or h.hexdigest()!=digest:raise
   reconnect()
  if received!=report['bytes'] or h.hexdigest()!=digest:raise ValueError('Remote backup SHA differs')
  if verify_name==pending:
   reconnect()
   if ftp.size(pending)!=report['bytes']:raise ValueError('Pending backup changed before rename')
   ftp.rename(pending,name)
  report.update(uploaded=True,remoteSHA256Verified=True,completedUTC=datetime.datetime.now(datetime.timezone.utc).isoformat())
 except Exception as e:
  report.update(uploaded=False,errorType=type(e).__name__,ftpCode=str(e)[:3] if str(e)[:3].isdigit() else None)
 finally:
  try:ftp.quit()
  except Exception:ftp.close()
 (backup/(digest[:12]+'-maze-upload.json')).write_text(json.dumps(report,indent=2)+'\n')
 print(json.dumps(report),flush=True)
 if not report.get('uploaded'):raise SystemExit(1)
if __name__=='__main__':main()
