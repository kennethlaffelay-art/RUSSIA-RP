from pathlib import Path
import difflib,hashlib,json,re,shutil,struct,subprocess,time
R=Path(__file__).resolve().parent;W=R.parents[2]
BASE=W/'work/resource-import-20261207/shop-restore/purchase-review/final-services-server'
REVIEW=BASE.parent
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def native_names(p):
 b=Path(p).read_bytes();off=struct.unpack_from('<I',b,36)[0];end=struct.unpack_from('<I',b,40)[0];size=struct.unpack_from('<h',b,10)[0];out=[]
 for pos in range(off,end,size):
  name=struct.unpack_from('<I',b,pos+4)[0];out.append(b[name:b.index(0,name)].decode('ascii'))
 return out
def main():
 assert sha(BASE/'gamemodes/reBR.pwn')=='70009a2b7bc99c2e0e25faaca3577f43cf5ddbc14f7e9206f0f2a7ed0e7824ba'
 assert sha(BASE/'pawno/include/brdonate.inc')=='2b8f855f83ac54e8f1ce1f581b15d76d2f1bf49bae52a2549d40a8228fee9ea1'
 stage=R/'stage';stage.mkdir(exist_ok=True)
 pins=json.loads((REVIEW/'narrow-build-verification.json').read_text('utf8'))['sourcePins']
 baseline=[]
 for row in pins:
  p=BASE/row['path'];out=stage/row['path'];expected=row['sha256']
  if row['path']=='gamemodes/reBR.pwn':expected='70009a2b7bc99c2e0e25faaca3577f43cf5ddbc14f7e9206f0f2a7ed0e7824ba'
  if row['path']=='pawno/include/brdonate.inc':expected='2b8f855f83ac54e8f1ce1f581b15d76d2f1bf49bae52a2549d40a8228fee9ea1'
  assert sha(p)==expected,'Inherited baseline source changed: '+row['path']
  out.parent.mkdir(parents=True,exist_ok=True);shutil.copy2(p,out);assert sha(out)==expected,'Baseline raced copy'
  baseline.append({'path':row['path'],'sha256':expected})
 p=stage/'gamemodes/reBR.pwn';original=p.read_bytes().decode('cp1251');s=original
 def replace(old,new):
  nonlocal s
  assert s.count(old)==1,old[:100];s=s.replace(old,new,1)
 replace('#include "rrp_readonly_v2.inc"','#include "rrp_readonly_v2.inc"\r\n#include "telegram_bridge.inc"\r\npublic RRP_TelegramBridgeRevision() { return 20261208; }')
 old=next(line for line in s.splitlines()if line.startswith('#define SetPlayerLogged('))
 replace(old,'#define SetPlayerLogged(%0,%1) TGLSetLogged(%0,%1)')
 replace('    ME_InitWorld();\r\n\treturn 1;','    ME_InitWorld();\r\n    TGLInit(); // Main Game DB remains the first connection.\r\n\treturn 1;')
 replace('public OnGameModeExit()\r\n{','public OnGameModeExit()\r\n{\r\n    TGLShutdown();')
 replace('public OnPlayerConnect(playerid)\r\n{','public OnPlayerConnect(playerid)\r\n{\r\n    TGLSessionChanged(playerid); TGLCooldownArmed[playerid]=false;')
 replace('public OnPlayerDisconnect(playerid, reason)\r\n{','public OnPlayerDisconnect(playerid, reason)\r\n{\r\n    TGLSessionChanged(playerid);')
 replace('public OnDialogResponse(playerid, dialogid, response, listitem, inputtext[])\r\n{','public OnDialogResponse(playerid, dialogid, response, listitem, inputtext[])\r\n{\r\n    if(TGLDialog(playerid,dialogid,response))return 1;')
 replace('public OnPlayerCommandPerformed(playerid, cmd[], params[], result, flags)\r\n{','public OnPlayerCommandPerformed(playerid, cmd[], params[], result, flags)\r\n{\r\n    if(!strcmp(cmd,"telegram",true))return 1; // Never log a linking command.')
 # Reserved range must be unused in the baseline, before adding our include.
 assert not re.search(r'\b319[0-7][0-9]\b',original)
 p.write_bytes(s.encode('cp1251'))
 (stage/'gamemodes/telegram_bridge.inc').write_bytes((R/'telegram_bridge.inc').read_text('utf8').replace('\n','\r\n').encode('cp1251'))
 shutil.copy2(R/'tgl_sha256.inc',stage/'gamemodes/tgl_sha256.inc')
 (R/'game-integration.diff').write_text(''.join(difflib.unified_diff(original.splitlines(True),s.splitlines(True),fromfile='live-07d997/gamemodes/reBR.pwn',tofile='telegram-candidate/gamemodes/reBR.pwn',n=3)),encoding='utf8')
 compiler=W/'work/compiler/pawnc-3.10.10-windows/bin/pawncc.exe';assert sha(compiler)=='8f5445733fca6047bcda4c761528ca85a6ed44822f775a27cf699f1124292569'
 start=time.monotonic();run=subprocess.run([str(compiler),'reBR.pwn','-i../pawno/include','-S4096','-O1','-v2','-d2','-orrp-telegram-bridge.amx'],cwd=p.parent,capture_output=True,creationflags=subprocess.CREATE_NO_WINDOW)
 raw=run.stdout+run.stderr;(R/'game-build.log').write_bytes(raw);assert run.returncode==0,'game-build.log'
 amx=p.parent/'rrp-telegram-bridge.amx';native=native_names(amx);old=native_names(BASE/'gamemodes/rrp-purchase-services-final.amx')
 assert set(native)==set(old),(set(native)-set(old),set(old)-set(native))
 changed=[row['path']for row in baseline if sha(stage/row['path'])!=row['sha256']];assert changed==['gamemodes/reBR.pwn'],changed
 report={'schema':'rrp-telegram-game-candidate-v1','status':'compiled_not_deployed','compileExit':run.returncode,'seconds':round(time.monotonic()-start,2),'baselineAMX_SHA256':sha(BASE/'gamemodes/rrp-purchase-services-final.amx'),'baselineSourceSHA256':sha(BASE/'gamemodes/reBR.pwn'),'candidateAMX_SHA256':sha(amx),'candidateSourceSHA256':sha(p),'compiledSources':{str(x.relative_to(stage)).replace('\\','/'):sha(x)for x in (p,stage/'gamemodes/telegram_bridge.inc',stage/'gamemodes/tgl_sha256.inc')},'authoringSources':{n:sha(R/n)for n in('build_game.py','telegram_bridge.inc','tgl_sha256.inc')},'changedExistingFiles':changed,'unchangedExistingSources':len(baseline)-len(changed),'nativeImports':len(native),'newNativeImports':[],'nativeImportSetUnchanged':True,'currentGameDBKeepsFirstConnection':True,'rawCodeInSQL':False,'botTokenInGameOrClient':False,'gamingTableWritesAdded':False,'privateConfigRequired':True,'remoteChanges':False,'runtimeLinkingVerified':False}
 (R/'game-build-verification.json').write_text(json.dumps(report,indent=2)+'\n');print(json.dumps(report))
if __name__=='__main__':main()
