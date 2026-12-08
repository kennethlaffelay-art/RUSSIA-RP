"""Pin a new source workspace over released 2.3.0, without editing old work."""
from pathlib import Path
import datetime,hashlib,json,shutil
R=Path(__file__).resolve().parent;W=R.parents[1];B=W/'work/render-upgrade-20261207'
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def main():
 apk=W/'outputs/RUSSIA-RP-2.3.0.apk';assert sha(apk)=='bdced6181d8dcc1b052ee2ce37a22cadf20acf56fd283f31891edfa6fe5fd7f5'
 paths=[]
 for folder in ('native','materials','shadows','integration'):
  for p in (B/folder).rglob('*'):
   rel=p.relative_to(B)
   if p.is_file()and p.suffix in('.cpp','.h','.glsl','.map')and not any(x in rel.parts for x in('build','toolchain','fixtures','im2d')):paths.append(p)
 paths += [B/'build_native.py',B/'build_scene.py',B/'toolchain/ndk.json']
 pins={}
 for p in paths:
  rel=p.relative_to(B);dest=R/rel;assert not dest.exists(),str(dest)
  dest.parent.mkdir(parents=True,exist_ok=True);shutil.copy2(p,dest);assert sha(dest)==sha(p)
  pins[rel.as_posix()]={'sha256':sha(p),'source':str(p.relative_to(W))}
 status={'schema':'rrp-engine-upgrade-20261208-v1','startedUTC':datetime.datetime.now(datetime.timezone.utc).isoformat(),'deadlineUTC':'2026-12-08T04:00:00Z','deadlineMoscow':'2026-12-08T07:00:00+03:00','phase':'audit_and_implementation','baseAPK':str(apk.relative_to(W)),'baseAPK_SHA256':sha(apk),'plannedVersion':'2.4.0','plannedVersionCode':94,'baselineSourcePins':pins,'heartbeatAutomationId':'7543b919-2524-45d3-8e20-52ae546dc53a','productionChanged':False,'physicalARMGameFrameVerified':False}
  
 (R/'status.json').write_text(json.dumps(status,indent=2)+'\n')
 print(json.dumps({'status':'isolated_source_snapshot_created','files':len(pins),'baseAPK_SHA256':status['baseAPK_SHA256'],'deadlineMoscow':status['deadlineMoscow']}))
if __name__=='__main__':main()
