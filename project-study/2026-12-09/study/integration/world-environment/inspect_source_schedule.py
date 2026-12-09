"""Sanitized current Pawn scheduling/range/state summaries, no raw source copy."""
from pathlib import Path
from datetime import datetime,timezone
import hashlib,json,re,sys
sys.dont_write_bytecode=True
from inspect_pawn_state import sanitize
OUT=Path(__file__).resolve().parent
WS=OUT.parents[4]
def sha(b):return hashlib.sha256(b).hexdigest()
def main():
 evidence=json.loads((OUT/'pawn-state-evidence.json').read_text('utf8'))
 root=next(r for r in evidence['inputs']if r['path'].endswith('/gamemodes/reBR.pwn'))
 p=WS/root['path'];data=p.read_bytes();assert sha(data)==root['sha256']
 raw=data.decode('cp1251');clean=sanitize(raw);lines=clean.splitlines()
 def expect(line,pattern):assert re.search(pattern,lines[line-1]),line
 expect(39249,r'if\s*\(minute\s*&&\s*!newsecond\)')
 expect(39381,r'SetWorldTime\(hour\)');expect(39382,r'OnPlayersWorldTimeInit\(hour,\s*minute\)')
 expect(63920,r'new\s+pogoda\s*;');expect(63924,r'SetPlayerWeather\(playerid,\s*pogoda\)')
 assert re.search(r'SetTimer\("OnSecondTimer",\s*1000,\s*true\)',raw)
 assert re.search(r'SetTimerEx\("DrugEffectGone",\s*40000,\s*false',raw)
 aliases=[]
 for node in evidence['inputs']:
  b=(WS/node['path']).read_bytes();assert sha(b)==node['sha256']
  for i,line in enumerate(sanitize(b.decode('cp1251')).splitlines(),1):
   if re.match(r'^\s*#\s*(define|undef)\s+gettime\b',line):aliases.append({'path':node['path'],'line':i})
 result={'schema':'rrp-world-environment-Pawn-schedule-v1','createdUTC':datetime.now(timezone.utc).isoformat(),
  'compileUnit':root,'sourceFacts':[
   {'fact':'OnGameModeInit obtains OS hour using gettime, then requests world hour; weather default requested1.','lines':[8666,8667,8673,8969]},
   {'fact':'OnPlayerConnect requests individual OS hour/minute; official API reference notes connection-stage limitation. Invocation/result not observed.','lines':[9667,9668,9671]},
   {'fact':'Nominal repeating second timer1000ms is registered in source; actual callbacks and host timing unobserved.','lines':[8975,39231]},
   {'fact':'Minute synchronization gate is minute !=0 AND second ==0; excludes minute00 and depends on exact-second callback sampling.','lines':[39245,39246,39249,39252]},
   {'fact':'Minute callback reads OS hour/minute/second, requests world hour before per-player hour/minute iteration.','lines':[39288,39290,39291,39381,39382,39387,39391]},
   {'fact':'Weather randomness flag is defined, but random-selection body is commented; active helper requests weather1.','lines':[1699,41811,41814,41822,41823]},
   {'fact':'Administrative time input is guarded0..23; weather input uses -1..20, with sentinel delegated to constant helper.','lines':[56695,56697,56722,56730,56731,56733]},
   {'fact':'A player-specific legacy effect uses a noncanonical weather literal. No such input is executed or replayed by this study.','lines':[63901]},
   {'fact':'Delayed player effect restore declares a fresh local weather variable, does not restore a saved world/player weather snapshot; default Pawn local initialization yields0.','lines':[63917,63920,63922,63923,63924]},
   {'fact':'Delayed restore receives only player ID in its scheduling arguments; source lifetime/session qualification not established by this report.','lines':[63903,63916]}],
  'gettimeLexicalAliasesIn132CandidateFiles':aliases,
  'rangeSeparation':{'documentedHour':[0,23],'documentedMinute':[0,59],'documentedNaturalWeather':[0,22],
    'sourceAdminWeatherSentinel':-1,'sourceAdminOrdinaryWeather':[0,20],
    'wireReadStorage':'u8 fields','nativeGameWeatherTypeStorage':'16-bit fields in observed setter recipes',
    'serverOSTimezone':'UNKNOWN; user Moscow timezone and Android locale do not establish server OS timezone',
    'gettimeReturn':'Unix timestamp; distinct from output hour/minute/second server-time fields'},
  'clockNativeImportAbsent': 'TogglePlayerClock' not in evidence['targetAMXNativeImports'],
  'limits':['Static source recipe only; configured AMX/process/phone timing not executed or observed.',
    'Include candidate graph and source build-provenance limits remain as documented in server studies.',
    'No economics/command execution, SQL/FTP, player traffic, Game/native/VM or source edit.']}
 (OUT/'source-schedule.json').write_text(json.dumps(result,indent=2)+'\n','utf8')
 print(json.dumps({'facts':len(result['sourceFacts']),'gettimeAliases':len(aliases),'clockNativeImported':not result['clockNativeImportAbsent']}))
if __name__=='__main__':main()
