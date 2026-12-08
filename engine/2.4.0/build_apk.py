"""Build verified 2.4 candidates over released 2.3.0, with explicit sealed overlays."""
import argparse,copy,hashlib,importlib.util,json,pathlib,re,shutil,struct,subprocess,sys,tempfile,zipfile,zlib
ROOT=pathlib.Path(__file__).resolve().parent;WS=ROOT.parents[1]
BASE=WS/'outputs/RUSSIA-RP-2.3.0.apk'
BASE_SHA='bdced6181d8dcc1b052ee2ce37a22cadf20acf56fd283f31891edfa6fe5fd7f5'
CERT='464b211cf1e45291464d5cc8454a0e322e615b62744c47bf2a6cf533aa362939'
SDK=json.loads((WS/'work/unified-launch-20261206/toolchain/toolchain.json').read_text('utf8'))
sys.path.insert(0,str(WS/'work/unified-launch-20261206/client/backend'))
from axml import Manifest,NO
def bh(b):return hashlib.sha256(b).hexdigest()
def sha(p):return bh(pathlib.Path(p).read_bytes())
def require(value,why):
 if not value:raise ValueError(why)
def run(folder,name,*args):
 p=subprocess.run(list(map(str,args)),capture_output=True,creationflags=subprocess.CREATE_NO_WINDOW);(folder/name).write_bytes(p.stdout+p.stderr)
 require(p.returncode==0,name+' failed; inspect build diagnostics');return (p.stdout+p.stderr).decode('utf8','replace')
def load(name,p):
 s=importlib.util.spec_from_file_location(name,p);m=importlib.util.module_from_spec(s);s.loader.exec_module(m);return m
def manifest(raw,version):
 xml=Manifest(raw);i,e=next((i,e) for i,e in xml.events() if e['tag']=='manifest');attrs={a['name']:a['value'] for a in e['attributes']}
 require(attrs.get('package')=='com.russiarp.client' and attrs.get('versionName')=='2.3.0' and attrs.get('versionCode')==93,'Signed baseline identity differs')
 part=xml.parts[i];chunk=bytearray(part[3])
 for name,value,typ in (('versionName',version,3),('versionCode',94,16)):
  a=[a for a in e['attributes'] if a['name']==name];require(len(a)==1,'Ambiguous version attribute');offset=a[0]['offset'];v=xml.add_string(value) if typ==3 else value
  struct.pack_into('<I',chunk,offset+8,v if typ==3 else NO);struct.pack_into('<HBBI',chunk,offset+12,8,0,typ,v)
 xml.parts[i]=(part[0],part[1],part[2],bytes(chunk));return xml.serialize()
def native_inputs():
 reports={};replacements={};all_sources={}
 for name,rel,lib,jni in [('renderer','build/native-build-report.json','librrprender.so',{'Java_com_russiarp_render_NativeRenderer_'+n for n in ('onContextCreated','processFrame','requestShutdown','getStatsJSON')}),('scene','build/scene-build-report.json','librrpshadows.so',{'Java_com_russiarp_scene_ShadowBridge_'+n for n in ('install','disable','getStatsJSON')})]:
  p=ROOT/rel;report=json.loads(p.read_text('utf8'));require(report['productionABIs']==['armeabi-v7a','arm64-v8a'] and report['x86_64LabOnly'] is True,'Native ABI scope differs')
  for path,digest in report['sourceSHA256'].items():
   source=ROOT/('native/'+path if name=='renderer' else path);require(sha(source)==digest,'Native source changed after compile: '+path);all_sources[source.relative_to(ROOT).as_posix()]=digest
  for abi,machine in [('armeabi-v7a',40),('arm64-v8a',183)]:
   a=report['artifacts'][abi];f=ROOT/pathlib.Path(a['file'].replace('\\','/'));b=f.read_bytes();require(len(b)==a['bytes'] and bh(b)==a['sha256'],'Native binary changed')
   require(b[:4]==b'\x7fELF' and struct.unpack_from('<H',b,18)[0]==machine and set(a['jniExports'])==jni and min(int(x,16) for x in a['loadAlignment'])>=16384,'Native binary/JNI contract differs')
   replacements['lib/'+abi+'/'+lib]=b
  reports[name]={'report':rel,'reportSHA256':sha(p),'sourceSHA256':report['sourceSHA256'],'artifacts':report['artifacts']}
 return replacements,reports,all_sources

def asset_inputs(plan_path):
 plan=json.loads(plan_path.read_text('utf8'));require(plan['baselineAPK']['sha256']==BASE_SHA,'Overlay baseline differs')
 require(plan['proposedVersionCode']==94 and plan['cacheGeneration']==23,'Unreviewed cache generation')
 replacements={};additions={};pins={};before={}
 def content(item):
  p=(WS/item['path']).resolve();require(p.is_relative_to(ROOT.resolve()) and not p.is_symlink(),'Overlay source outside new workspace')
  b=p.read_bytes();require(len(b)==item['size'] and bh(b)==item['sha256'],'Overlay input differs: '+item['path']);pins[p.relative_to(ROOT).as_posix()]=bh(b);return b
 for item in plan['apkAssetReplacements']:
  replacements[item['entry']]=content(item['candidate']);before[item['entry']]=item['original']
 for item in plan['newAPKAssets']:additions[item['entry']]=content(item['candidate'])
 dex=plan['requiredNarrowDEXChange'];require(dex['entry']=='classes15.dex' and dex['allOther121ClassesByteExact'] and dex['baselineReproduced'],'DEX change scope not verified')
 raw=content(dex['candidate']);require(raw[:4]==b'dex\n' and hashlib.sha1(raw[32:]).digest()==raw[12:32] and zlib.adler32(raw[12:])&0xffffffff==struct.unpack_from('<I',raw,8)[0],'DEX header integrity differs')
 replacements[dex['entry']]=raw;before[dex['entry']]={'sha256':dex['baselineSHA256']}
 proof=json.loads(content(dex['proof']));require(proof['passed'] and proof['baselineD8ReproducedByteExact'] and proof['all121OtherSmaliClassesByteExact'] and proof['modifiedSmaliClasses']==['com/russiarp/unified/CacheGate.smali'],'CacheGate proof does not match narrow scope')
 require(bh(replacements['assets/unified/target-manifest.json'])==plan['cachePIN'] and plan['cachePIN'].encode() in raw,'Compiled cache PIN differs')
 require(bh(replacements['assets/unified/source-plan.json'])==plan['sourcePlanSHA256'],'Source plan differs')
 pack=plan['resourcePack'];p=WS/pack['path'];require(p.stat().st_size==pack['size'] and sha(p)==pack['sha256'],'Immutable resource pack differs')
 for row in plan['resourceRecipeReconstruction']:require(row['streamReconstruction']['passed'] and row['targetSHA256']==row['streamReconstruction']['sha256'],'Unverified cache recipe')
 return replacements,additions,pins,before,plan
def main():
 ap=argparse.ArgumentParser();ap.add_argument('--profile',choices=['full','compat'],default='full');ap.add_argument('--overlay-plan',type=pathlib.Path);args=ap.parse_args()
 require(sha(BASE)==BASE_SHA,'Released2.3.0 baseline changed')
 helper=load('rrp240_scene_helpers',WS/'work/scene-upgrade-20261206/build_game.py')
 if args.profile=='full':native,reports,sources=native_inputs()
 else:native,reports,sources={},{},{}
 overlay,overlay_additions,overlay_sources,overlay_before,plan=asset_inputs(args.overlay_plan) if args.overlay_plan else ({},{},{},{},None)
 sources={**sources,**overlay_sources}
 version='2.4.0' if args.profile=='full' else '2.4.0-compat';name='RUSSIA-RP-'+version+'.apk'
 build=ROOT/'build/game';build.mkdir(parents=True,exist_ok=True);stage=pathlib.Path(tempfile.mkdtemp(prefix='merged-'+args.profile+'-',dir=build))
 feature={'schema':'rrp-render-upgrade240-v1','profile':args.profile,'version':version,'versionCode':94,'baseAPK_SHA256':BASE_SHA,'experimental':True,'nativeModuleReports':reports,'sourceSHA256':sources,'gameAndMultiplayerBinariesChanged':False,'allDEXPreserved':not bool(overlay),'all14OtherDEXPreserved':True,'cacheGeneration':plan['cacheGeneration'] if plan else 22,'mipTextureCount':plan['definitiveTextureScope']['uniqueOpaque'] if plan else 0,'cacheGateOnlyDEXChange':bool(overlay),'allWinterUIPreserved':True,'classic43DialogIntegrationPreserved':True,'nativeFallbackTo23':args.profile=='compat','physicalARMGameVerified':False}
 addition='assets/render-upgrade-240/feature.json';payload=(json.dumps(feature,ensure_ascii=False,indent=2)+'\n').encode('utf8')
 license_path=ROOT/'third_party/amd-cas/NOTICE.txt';license_bytes=license_path.read_bytes();license_entry='assets/render-upgrade-240/licenses/AMD-CAS.txt'
 additions={addition:payload,license_entry:license_bytes,**overlay_additions}
 require(shutil.disk_usage(ROOT).free>1400*1024**2,'Insufficient free disk for bounded APK staging')
 with zipfile.ZipFile(BASE) as old:
  require(all(n not in old.namelist() for n in additions),'Added metadata collision')
  for n,item in overlay_before.items():
   b=old.read(n);require(bh(b)==item['sha256'] and ('size' not in item or len(b)==item['size']),'APK overlay baseline differs: '+n)
  replacements={'AndroidManifest.xml':manifest(old.read('AndroidManifest.xml'),version),**native,**overlay}
  unsigned=stage/'unsigned.apk'
  with zipfile.ZipFile(unsigned,'w',allowZip64=True) as out:
   for entry in old.infolist():
    if helper.signature_file(entry.filename):continue
    if entry.filename in replacements:
     info=copy.copy(entry);info.compress_type=zipfile.ZIP_STORED;info.extra=b'';out.writestr(info,replacements[entry.filename])
    else:helper.raw_copy(old,out,entry)
   for n,b in additions.items():out.writestr(helper.fixed_info(n),b)
 aligned=stage/'aligned.apk';signed=stage/name
 run(stage,'align.log',SDK['zipalign'],'-f','-P','16','4',unsigned,aligned)
 private=pathlib.Path.home()/'.codex/private/russia-rp-unified'
 run(stage,'sign.log',SDK['java'],'-jar',SDK['apksigner_jar'],'sign','--ks',private/'russia-rp-unified.p12','--ks-pass','file:'+str(private/'keystore.pass'),'--min-sdk-version','26','--out',signed,aligned)
 signature=run(stage,'signature-verification.txt',SDK['java'],'-jar',SDK['apksigner_jar'],'verify','--verbose','--print-certs',signed)
 require(CERT in signature.lower() and 'Verified using v2 scheme (APK Signature Scheme v2): true' in signature,'Signature/certificate mismatch')
 run(stage,'alignment-verification.txt',SDK['zipalign'],'-c','-P','16','4',signed)
 preserved={};changed={}
 with zipfile.ZipFile(BASE) as old,zipfile.ZipFile(signed) as new:
  before={n for n in old.namelist() if not helper.signature_file(n)};after={n for n in new.namelist() if not helper.signature_file(n)}
  require(after==before|set(additions) and len(new.namelist())==len(set(new.namelist())) and new.testzip() is None,'APK entry boundary/CRC differs')
  for n,b in additions.items():require(new.read(n)==b,'Added content differs: '+n)
  for n in sorted(before):
   b=new.read(n)
   if n in replacements:require(b==replacements[n],'Replacement differs');changed[n]={'bytes':len(b),'sha256':bh(b)}
   else:require(old.read(n)==b,'Preserved component changed: '+n);preserved[n]={'bytes':len(b),'sha256':bh(b)}
  a=helper.manifest_semantics(old.read('AndroidManifest.xml'));b=helper.manifest_semantics(new.read('AndroidManifest.xml'))
  for e in a:
   if e['tag']=='manifest':e['attributes']=[(ns,n,t,version if n=='versionName' else 94 if n=='versionCode' else v) for ns,n,t,v in e['attributes']]
  require(a==b,'Manifest component/permission changed')
  require(len([n for n in preserved if n.startswith('assets/unified/ui/')])==len([n for n in old.namelist() if n.startswith('assets/unified/ui/')]),'Winter UI assets changed')
  require(all(n in preserved for n in old.namelist() if re.fullmatch(r'classes\d*\.dex',n) and n not in overlay),'Unapproved DEX/43dialog integration changed')
 for path,digest in sources.items():require(sha(ROOT/path)==digest,'Native input raced APK packaging')
 final=WS/'outputs'/name;require(not final.exists(),'Never replace an existing release artifact');signed.replace(final);signed=final
 report={'schema':'rrp-render240-apk-candidate-v1','profile':args.profile,'version':version,'versionCode':94,'candidate':str(signed),'apkSHA256':sha(signed),'apkBytes':signed.stat().st_size,'baseAPK_SHA256':BASE_SHA,'certificateSHA256':CERT,'signatureV2Verified':True,'zipAlignment16KiBVerified':True,'modifiedEntries':changed,'addedEntries':{n:{'bytes':len(b),'sha256':bh(b)}for n,b in additions.items()},'preservedEntries':preserved,'nativeReports':reports,'sourceSHA256':sources,'allGameAndMPPreserved':True,'all14OtherDEXPreserved':True,'cacheGateOnlyDEXChange':bool(overlay),'cacheGeneration':plan['cacheGeneration'] if plan else 22,'allWinterUIPreserved':True,'physicalARMGameVerified':False,'publicationApproved':False,'builderSHA256':sha(__file__)}
 (build/('merged-'+args.profile+'-build-report.json')).write_text(json.dumps(report,indent=2)+'\n');print(json.dumps({k:v for k,v in report.items() if k not in ('preservedEntries','nativeReports','sourceSHA256')}))
 # Only discard these two new, reproducible staging files after signed output
 # and all byte/CRC/signature checks above succeeded. No recursive deletion.
 cleanup=[]
 for p in (unsigned,aligned):
  require(p.resolve().is_relative_to((ROOT/'build/game').resolve()) and p.parent==stage and p.name in('unsigned.apk','aligned.apk') and not p.is_symlink(),'Unsafe generated staging path')
  cleanup.append({'path':str(p.relative_to(ROOT)),'bytes':p.stat().st_size,'sha256':sha(p)});p.unlink()
 (stage/'generated-staging-cleanup.json').write_text(json.dumps({'verifiedSignedOutput':str(signed),'deletedReproducibleFilesOnly':cleanup,'recursiveDelete':False},indent=2)+'\n')
if __name__=='__main__':main()
