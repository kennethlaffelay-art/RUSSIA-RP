"""Derive a separate narrow 2.4.1 packer; never edit the released 2.4.0 builder."""
from pathlib import Path
import hashlib,json
R=Path(__file__).resolve().parent
def main():
 parent=R/'build_apk.py';raw=parent.read_bytes();report=json.loads((R/'build/game/merged-full-build-report.json').read_text('utf8'));assert hashlib.sha256(raw).hexdigest()==report['builderSHA256']
 s=raw.decode('utf8');s=s[:s.index('def asset_inputs(')]+s[s.index('def main():'):]
 def replace(a,b):
  nonlocal s
  assert s.count(a)==1,'Builder derivation anchor differs: '+a[:70];s=s.replace(a,b)
 replace("BASE=WS/'outputs/RUSSIA-RP-2.3.0.apk'","BASE=WS/'outputs/RUSSIA-RP-2.4.0.apk'")
 replace("BASE_SHA='bdced6181d8dcc1b052ee2ce37a22cadf20acf56fd283f31891edfa6fe5fd7f5'","BASE_SHA='58f3e090c686e0fd5fd80a790dd8bb697be34209b4d1e9e94c898d1e6e3cfbe6'")
 replace("attrs.get('versionName')=='2.3.0' and attrs.get('versionCode')==93","attrs.get('versionName')=='2.4.0' and attrs.get('versionCode')==94")
 replace("('versionCode',94,16)","('versionCode',95,16)")
 replace("report['productionABIs']==['armeabi-v7a','arm64-v8a'] and report['x86_64LabOnly'] is True","report['schema']=='rrp-isolated-scene-next-build-v1' and set(report['artifacts'])=={'armeabi-v7a','arm64-v8a','x86_64'}")
 start="for name,rel,lib,jni in [(\'renderer\'"
 line=next(x for x in s.splitlines() if start in x)
 replace(line," for name,rel,lib,jni in [('scene','next-integration/scene-next-build-report.json','librrpshadows.so',{'Java_com_russiarp_scene_ShadowBridge_'+n for n in ('install','disable','getStatsJSON')})]:")
 replace("args=ap.parse_args()","args=ap.parse_args();require(args.overlay_plan is None,'2.4.1 preserves the entire generation23 cache byte-exact')")
 replace("overlay,overlay_additions,overlay_sources,overlay_before,plan=asset_inputs(args.overlay_plan) if args.overlay_plan else ({},{},{},{},None)","overlay,overlay_additions,overlay_sources,overlay_before,plan={},{},{},{},None")
 replace("version='2.4.0' if args.profile=='full' else '2.4.0-compat'","version='2.4.1' if args.profile=='full' else '2.4.1-compat'")
 old=next(x for x in s.splitlines() if x.startswith(' feature='))
 replace(old," feature={'schema':'rrp-render-upgrade241-v1','profile':args.profile,'version':version,'versionCode':95,'baseAPK_SHA256':BASE_SHA,'experimental':True,'nativeModuleReports':reports,'sourceSHA256':sources,'gameAndMultiplayerBinariesChanged':False,'allDEXPreserved':True,'allCachePreserved':True,'cacheGeneration':23,'allWinterUIPreserved':True,'multiDirectionalProfiles':20 if args.profile=='full' else 0,'nativeFallbackTo240':args.profile=='compat','gameBridgeInstalled':False,'newPointSpotLights':False,'existingDirectionalUniformTransport':True,'physicalARMGameVerified':False}")
 replace("addition='assets/render-upgrade-240/feature.json'","addition='assets/render-upgrade-241/feature.json'")
 line=next(x for x in s.splitlines() if x.startswith(' license_path='));replace(line,' # Existing AMD notice and every base asset are preserved byte-exact.')
 replace('additions={addition:payload,license_entry:license_bytes,**overlay_additions}','additions={addition:payload}')
 replace("else 94 if n=='versionCode'","else 95 if n=='versionCode'")
 replace("'schema':'rrp-render240-apk-candidate-v1'","'schema':'rrp-render241-apk-candidate-v1'")
 replace("'versionCode':94,'candidate'","'versionCode':95,'candidate'")
 s=s.replace("'cacheGeneration':plan['cacheGeneration'] if plan else 22","'cacheGeneration':23")
 replace("('merged-'+args.profile+'-build-report.json')","('241-'+args.profile+'-build-report.json')")
 replace("prefix='merged-'+args.profile+'-'","prefix='merged-241-'+args.profile+'-'")
 s=s.replace('Build verified 2.4 candidates over released 2.3.0, with explicit sealed overlays.','Build narrow 2.4.1 candidates over released 2.4.0 with no cache or DEX changes.')
 dest=R/'build_apk_241.py';assert not dest.exists();dest.write_text(s,encoding='utf8');print(json.dumps({'builder':str(dest),'sha256':hashlib.sha256(dest.read_bytes()).hexdigest(),'parentUnchanged':hashlib.sha256(parent.read_bytes()).hexdigest()==report['builderSHA256']}))
if __name__=='__main__':main()
