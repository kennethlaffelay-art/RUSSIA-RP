"""Read-only server study: hashes, narrow source excerpts and AMX name tables.
Never opens private config, source credentials or a database/network connection.
"""
from pathlib import Path
from datetime import datetime, timezone
import hashlib,json,re,struct
R=Path(__file__).resolve().parent;W=R.parents[3]
BASE=W/'work/resource-import-20261207/shop-restore/purchase-review/final-services-server'
MAIN='70009a2b7bc99c2e0e25faaca3577f43cf5ddbc14f7e9206f0f2a7ed0e7824ba'
AMX='07d9974528dd02aefed5482340b5df504631f38c975dd5affd2ff11f69a98dc4'
def sha(p):
 h=hashlib.sha256()
 with p.open('rb') as f:
  for b in iter(lambda:f.read(1048576),b''):h.update(b)
 return h.hexdigest()
def pin(p):return {'path':p.relative_to(W).as_posix(),'bytes':p.stat().st_size,'sha256':sha(p)}
def excerpts(p,patterns,encoding='cp1251',limit=24):
 rows=[]
 with p.open('r',encoding=encoding,newline='') as f:
  for line_no,line in enumerate(f,1):
   if any(re.search(q,line)for q in patterns):
    # Definitions and code only; never collect config/connection values.
    if re.search(r'(?:SQL_(?:PASS|HOST|USER)|RCON_PASSWORD|mysql_connect\s*\()',line,re.I):continue
    rows.append({'line':line_no,'text':line.strip()[:500]})
    if len(rows)>=limit:break
 return {**pin(p),'encoding':encoding,'excerpts':rows}
def amx_tables(p):
 with p.open('rb') as f:
  h=f.read(56);size,magic,ver,amxver,flags,defs=struct.unpack_from('<IHBBHH',h)
  assert magic==0xf1e0 and defs==8 and 56<=size<=p.stat().st_size
  offsets=struct.unpack_from('<6I',h,32)
  def table(start,end):
   assert 0<=start<=end<=size and (end-start)%defs==0
   result=[]
   for off in range(start,end,defs):
    f.seek(off);address,name=struct.unpack('<II',f.read(8));assert 0<name<size
    f.seek(name);raw=f.read(min(256,size-name));stop=raw.find(b'\0');assert stop>=0
    value=raw[:stop].decode('ascii');assert re.fullmatch(r'[A-Za-z0-9_@.$:]+',value)
    result.append(value)
   return result
  hea,stp=struct.unpack_from('<II',h,20);assert stp>=hea
  return {'fileVersion':ver,'AMXVersion':amxver,'flags':flags,'definitionBytes':defs,'declaredImageBytes':size,'trailingDebugBytes':p.stat().st_size-size,'stackHeapReservationBytes':stp-hea,
          'publics':table(offsets[0],offsets[1]),'natives':table(offsets[1],offsets[2]),
          'libraries':table(offsets[2],offsets[3]),'pubvars':table(offsets[3],offsets[4])}
def callback_context(p):
 wanted={'OnPlayerConnect','OnPlayerDisconnect','OnDialogResponse'};rows=[];left=0
 with p.open('r',encoding='cp1251',newline='') as f:
  for line_no,line in enumerate(f,1):
   m=re.match(r'^public (\w+)\(',line)
   if m and m[1]in wanted:left=14
   if left:
    assert not re.search(r'(?:SQL_(?:PASS|HOST|USER)|RCON_PASSWORD|mysql_connect\s*\()',line,re.I)
    rows.append({'line':line_no,'text':line.rstrip()});left-=1
 return rows
def main():
 assert sha(BASE/'gamemodes/reBR.pwn')==MAIN
 ap=BASE/'gamemodes/rrp-purchase-services-final.amx';assert sha(ap)==AMX
 lock_path=BASE.parent/'final-service-handoff-lock.json';lock=json.loads(lock_path.read_text('utf8'))
 checks=[]
 for row in lock['sourcePins']:
  p=BASE/row['path'];assert p.is_file()and sha(p)==row['sha256'];checks.append(pin(p))
 tables=amx_tables(ap)
 own=[
 ('gamemodes/dx_interior_stream.inc',[r'^#define IS_',r'^stock IS',r'^public IS',r'Streamer_UpdateEx',r'SetTimerEx',r'isStreamSerial\[p\]!=serial']),
 ('gamemodes/dx_camper_interior.inc',[r'^#define',r'^stock CI',r'world|World',r'CreateDynamicObject']),
 ('gamemodes/dx_luxury_interiors.inc',[r'^stock LI',r'world=h\+2000',r'CreateDynamicObject',r'ISPlacePlayer']),
 ('gamemodes/dx_lifestyle_data.inc',[r'^#define LX_WORLD_BASE']),
 ('gamemodes/dx_lifestyle.inc',[r'^stock LXCamperWorld']),
 ('gamemodes/supreme_admin.inc',[r'^stock SA',r'IsPlayerLogged',r'Quote|Balance|SQL',r'saAuth']),
 ('pawno/include/brgui.inc',[r'^#define PACKET_',r'^#define UI_ID',r'^#define MAX_UI',r'^stock BR_SendGui',r'^stock RRP_GuiReadPacket',r'104|PR_UINT32|incoming_action']),
 ('pawno/include/rrp_gui_codec.inc',[r'^#define',r'^stock RRP_GuiJson',r'depth >|214748364']),
 ('include/a_mysql.inc',[r'MySQL plugin',r'^native (mysql_tquery|cache_|mysql_close)',r'^#define mysql_included']),
 ('include/streamer.inc',[r'IncludeFileVersion',r'^native Streamer_UpdateEx',r'^#define INVALID_STREAMER_ID',r'^native STREAMER_TAG_OBJECT:CreateDynamicObject']),
 ('pawno/include/Pawn.RakNet.inc',[r'PAWNRAKNET_INCLUDE_VERSION',r'^\s*native PR_SendPacket',r'^\s*PR_UINT32']),
 ]
 ev=[excerpts(BASE/p,patterns)for p,patterns in own]
 observation=W/'work/engine-morning-20261209/study/integration/server-observation-64mb.json'
 report={'schema':'rrp-morning-server-study-local-evidence-v1','createdUTC':datetime.now(timezone.utc).isoformat(),
 'configuredSource':pin(BASE/'gamemodes/reBR.pwn'),'configuredAMX':pin(ap),'sourceLock':pin(lock_path),
 'all195SourcePinsVerified':len(checks)==195,'sourcePinCount':len(checks),'sourcePins':checks,
 'freshFTPObservation':pin(observation),'runningProcessMemoryVerified':False,
 'AMXNames':tables,'sourceExcerpts':ev,'callbackContexts':callback_context(BASE/'gamemodes/reBR.pwn'),
 'privateConfigFilesOpened':False,'sourceCredentialsParsed':False,'sourceBytesHashed':True,'DBQueries':0,'networkWrites':0,
 'scope':'Local hashes and approved source definitions/name tables only. No AMX/Game/server execution or player data.'}
 target=R/'local-evidence.json';target.write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
 print(json.dumps({'status':'passed','sourcePins':len(checks),'publics':len(tables['publics']),'natives':len(tables['natives']),'outputSHA256':sha(target)}))
if __name__=='__main__':main()
