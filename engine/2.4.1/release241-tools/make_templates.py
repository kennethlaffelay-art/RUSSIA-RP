"""Derive isolated fail-closed 2.4.1 helpers; never edit the frozen 2.4.0 tools."""
from pathlib import Path
R=Path(__file__).resolve().parent;ROOT=R.parent;OLD=ROOT/'release-tools'
BASE='58f3e090c686e0fd5fd80a790dd8bb697be34209b4d1e9e94c898d1e6e3cfbe6'
def block(s,start,end,new):
 assert s.count(start)==1 and s.count(end)==1
 return s.split(start)[0]+new+'\n'+end+s.split(end)[1]
def write(name,s):
 p=R/name
 if p.exists():assert p.read_text('utf8')==s,'Refusing changed template overwrite: '+name
 else:p.write_text(s,encoding='utf8',newline='\n')
def main():
 s=(OLD/'reconstruct_release.py').read_text('utf8').replace('rrp-render240','rrp-render241').replace("'2.4.0'","'2.4.1'").replace("'2.4.0-compat'","'2.4.1-compat'").replace('RUSSIA-RP-2.4.0','RUSSIA-RP-2.4.1').replace('RUSSIA-RP-2.3.0.apk','RUSSIA-RP-2.4.0.apk')
 for old,new in [("BASE_SHA256='bdced6181d8dcc1b052ee2ce37a22cadf20acf56fd283f31891edfa6fe5fd7f5'","BASE_SHA256='"+BASE+"'"),('BASE_BYTES=374172468','BASE_BYTES=374443077'),("EXPECTED_FULL_SHA256='"+BASE+"'","EXPECTED_FULL_SHA256='PENDING_FROZEN_FULL_APK'"),('EXPECTED_FULL_BYTES=374443077','EXPECTED_FULL_BYTES=0'),("EXPECTED_COMPAT_SHA256='5270c6dd9a578e4b5060b51117d93aedf3edd0fd7a8b72bcfe91d35baf5c666c'","EXPECTED_COMPAT_SHA256='PENDING_FROZEN_COMPAT_APK'"),('EXPECTED_COMPAT_BYTES=374225989','EXPECTED_COMPAT_BYTES=0'),("m['versionCode']==94","m['versionCode']==95"),("'versionCode':94","'versionCode':95"),('len(EXPECTED_EVIDENCE)>=11','len(EXPECTED_EVIDENCE)>=3')]:
  assert old in s,old;s=s.replace(old,new)
 s=block(s,'def validate_apk(base,target,m,profile):','def validate_qa(m,native):',APKC)
 s=block(s,'def validate_qa(m,native):','def source_backup(m,outdir):',QAC)
 s=block(s,'def resource_pack(m,outdir):','def main():','')
 s=s.replace(";resource=resource_pack(m,outdir)",";require(m['resourceReference']==RESOURCE_REFERENCE,'Immutable base resource reference differs')")
 s=s.replace("'resourcePack':resource","'resourceReference':RESOURCE_REFERENCE")
 s=s.replace('len(EXPECTED_EVIDENCE)>=3','len(EXPECTED_EVIDENCE)==4')
 s=s.replace("RESOURCE_BYTES=33933648","RESOURCE_BYTES=33933648\nRESOURCE_REFERENCE={'release':'russia-rp-v2.4.0','url':'https://github.com/kennethlaffelay-art/RUSSIA-RP/releases/download/russia-rp-v2.4.0/resources-'+RESOURCE_SHA256+'.zip','bytes':RESOURCE_BYTES,'sha256':RESOURCE_SHA256}")
 s=s.replace("digest(EXPECTED_FULL_SHA256)and size(EXPECTED_FULL_BYTES,512*1024**2)","digest(EXPECTED_FULL_SHA256)and size(EXPECTED_FULL_BYTES,512*1024**2)and digest(EXPECTED_COMPAT_SHA256)and size(EXPECTED_COMPAT_BYTES,512*1024**2)")
 write('reconstruct_release.py',s)
 s=(OLD/'prepare_publication.py').read_text('utf8').replace('rrp-render240','rrp-render241').replace('release240','release241').replace('2.4.0','2.4.1').replace('publish-render-240','publish-render-241')
 s=s.replace("BASE_SHA='bdced6181d8dcc1b052ee2ce37a22cadf20acf56fd283f31891edfa6fe5fd7f5'","BASE_SHA='"+BASE+"'").replace('BASE_BYTES=374172468','BASE_BYTES=374443077').replace('RUSSIA-RP-2.3.0.apk','RUSSIA-RP-2.4.0.apk').replace("report['versionCode']==94","report['versionCode']==95").replace("'versionCode':94","'versionCode':95")
 s=block(s,'REQUIRED_EVIDENCE=','def sha(b):',"REQUIRED_EVIDENCE={'prototype-independent-qualification.json','integration-independent-qualification.json','apk241-update-independent-qualification.json','scene241-abi-independent-qualification.json'}")
 s=s.replace("ap.add_argument('--evidence-directory',type=Path,default=ROOT/'validation')","ap.add_argument('--evidence-directory',type=Path,required=True)")
 s=s.replace("ap.add_argument('--additional-required-evidence',action='append',default=[])","ap.add_argument('--required-evidence',action='append',required=True)\n ap.add_argument('--full-report',type=Path,default=ROOT/'build/game/241-full-build-report.json')\n ap.add_argument('--compat-report',type=Path,default=ROOT/'build/game/241-compat-build-report.json')")
 s=s.replace("reports={k:read(ROOT/'build/game'/('merged-'+k+'-build-report.json'))for k in('full','compat')}","reports={'full':read(args.full_report),'compat':read(args.compat_report)}")
 s=s.replace("required=REQUIRED_EVIDENCE|set(args.additional_required_evidence)","required=set(args.required_evidence)").replace("need(len(required)>=11,'All eleven independent qualification seals are required')","need(required==REQUIRED_EVIDENCE,'Exactly the four current241 GPU/integration/ABI/update seals are required')")
 s=s.replace("pinned=(validator.EXPECTED_FULL_SHA256,validator.EXPECTED_FULL_BYTES)if profile=='full'else(validator.EXPECTED_COMPAT_SHA256,validator.EXPECTED_COMPAT_BYTES)","pinned=(transport[profile]['apkSHA256'],transport[profile]['apkBytes'])")
 s=s.replace("need((sha(data),len(data))==pinned,'Frozen candidate APK differs')","need((sha(data),len(data))==pinned and report['apkSHA256']==pinned[0] and report['apkBytes']==pinned[1],'Frozen candidate APK differs')\n  validator.validate_apk(WS/'outputs/RUSSIA-RP-2.4.0.apk',apk,{'profiles':{profile:report}},profile)")
 s=s.replace("qa['status']=='passed'and qa['profileAPKSHA256']", "qa['status']=='passed'and qa['baseAPK_SHA256']==BASE_SHA and qa['profileAPKSHA256']")
 s=s.replace("t['apkSHA256']==report['apkSHA256']and t['roundTripByteIdentical']", "t['baseSHA256']==BASE_SHA and t['apkSHA256']==report['apkSHA256']and t['roundTripByteIdentical']")
 s=block(s," resource=read(ROOT/'resource-public-manifest.json')"," publicbackup=",'')
 s=s.replace("for a,b in [(\"EXPECTED_SOURCE_SHA256", "for a,b in [(\"EXPECTED_FULL_SHA256='PENDING_FROZEN_FULL_APK'\",\"EXPECTED_FULL_SHA256=\"+repr(reports['full']['apkSHA256'])),('EXPECTED_FULL_BYTES=0','EXPECTED_FULL_BYTES='+str(reports['full']['apkBytes'])),(\"EXPECTED_COMPAT_SHA256='PENDING_FROZEN_COMPAT_APK'\",\"EXPECTED_COMPAT_SHA256=\"+repr(reports['compat']['apkSHA256'])),('EXPECTED_COMPAT_BYTES=0','EXPECTED_COMPAT_BYTES='+str(reports['compat']['apkBytes'])),(\"EXPECTED_SOURCE_SHA256")
 s=s.replace("'resourcePack':pack","'resourceReference':validator.RESOURCE_REFERENCE").replace("'resourceBytes':pack['bytes']","'resourcePackUploaded':False")
 s=s.replace("default=ROOT/'RELEASE-NOTES.ru.md'","default=ROOT/'RELEASE-241.txt'").replace("(ROOT/'RELEASE-NOTES.ru.md').read_text", "args.render_report.read_text")
 write('prepare_publication.py',s)
 # Workflow keeps its already pinned actions/verifier but has no new resource asset.
 s=(OLD/'publish.template.yml').read_text('utf8').replace('2.4.0','2.4.1').replace('render-240','render-241').replace('render240','render241')
 s=s.replace("gh release download russia-rp-v2.3.0", "gh release download russia-rp-v2.4.0").replace("--pattern 'RUSSIA-RP-2.3.0.apk'","--pattern 'RUSSIA-RP-2.4.0.apk'").replace('bdced6181d8dcc1b052ee2ce37a22cadf20acf56fd283f31891edfa6fe5fd7f5',BASE).replace('374172468','374443077')
 s=s.replace("          names += [out/m['resourcePack']['name']]\n",'').replace(' and immutable resource pack','')
 s=s.replace('timeout-minutes: 30','timeout-minutes: 15').replace('материалы, свет и текстуры','направленное освещение')
 write('publish.template.yml',s)
 print('Created isolated fail-closed 241 templates')

APKC='''def validate_apk(base,target,m,profile):
 row=m['profiles'][profile];signature=lambda n:bool(re.fullmatch(r'META-INF/(MANIFEST\\.MF|[^/]+\\.(RSA|DSA|EC|SF))',n,re.I))
 replaced={'AndroidManifest.xml'}
 if profile=='full':replaced|={f'lib/{abi}/librrpshadows.so'for abi in('armeabi-v7a','arm64-v8a')}
 added={'assets/render-upgrade-241/feature.json'};native={}
 require(set(row['modifiedEntries'])==replaced and set(row['addedEntries'])==added,'241 profile entry allowlist differs')
 with zipfile.ZipFile(base)as old,zipfile.ZipFile(target)as new:
  require(len(new.namelist())==len(set(new.namelist()))and new.testzip()is None,'APK ZIP duplicate/CRC')
  before={n for n in old.namelist()if not signature(n)};after={n for n in new.namelist()if not signature(n)}
  require(bool(before)and after==before|added,'APK inventory differs')
  for n in sorted(before-replaced):require(old.read(n)==new.read(n),'Preserved241 member differs: '+n)
  for n,p in {**row['modifiedEntries'],**row['addedEntries']}.items():
   b=new.read(n);require(set(p)=={'bytes','sha256'}and len(b)==p['bytes']and bh(b)==p['sha256'],'Reviewed member differs')
  dex={n for n in before if re.fullmatch(r'classes\\d*\\.dex',n)}
  require(len(dex)==15 and not dex&replaced,'All15DEX boundary differs')
  ui=[n for n in before if n.startswith('assets/unified/ui/')];require(bool(ui)and not(set(ui)&replaced),'Base UI boundary differs')
  require(bh(new.read('assets/unified/target-manifest.json'))==CACHE_PIN and bh(new.read('assets/unified/source-plan.json'))==SOURCE_PLAN_SHA256,'Inherited cache23 pins differ')
  pack=json.loads(new.read('assets/unified/source-plan.json'))['sources']['resourcePack']
  require(pack['sha256']==RESOURCE_SHA256 and pack['size']==RESOURCE_BYTES and pack['url']==RESOURCE_REFERENCE['url'],'Existing2.4 immutable resource URL differs')
  feature=json.loads(new.read('assets/render-upgrade-241/feature.json'))
  require(feature['schema']=='rrp-render-upgrade241-v1'and feature['profile']==profile and feature['versionCode']==95 and feature['baseAPK_SHA256']==BASE_SHA256 and feature['physicalARMGameVerified']is False and feature['gameBridgeInstalled']is False,'241 feature identity/scope differs')
  for abi in('armeabi-v7a','arm64-v8a'):
   own_elf(new.read(f'lib/{abi}/librrprender.so'),abi,'renderer')
   if profile=='full':n=f'lib/{abi}/librrpshadows.so';native[n]=own_elf(new.read(n),abi,'scene')
 return {'strictPreservedEntries':len(before-replaced),'all15DEXPreserved':True,'allCachePreserved':True,'cacheGeneration':23,'allBaseUIPreserved':True,'baseUIEntries':len(ui),'baseDEXEntries':15,'GameAndMultiplayerPreserved':True,'rendererByteExact24':True,'gameBridgeInstalled':False,'ownLibraries':native}
'''
QAC='''def validate_qa(m,native):
 require(bh((HERE/'qa.json').read_bytes())==EXPECTED_QA_SHA256,'Frozen241QA differs')
 q=read(HERE/'qa.json');expected={k:m['profiles'][k]['sha256']for k in('full','compat')}
 require(q['schema']=='rrp-render241-qa-v1'and q['status']=='passed'and q['baseAPK_SHA256']==BASE_SHA256 and q['profileAPKSHA256']==expected and q['physicalARMGameVerified']is False and q['gameBridgeInstalled']is False,'241QA identity/scope differs')
 require(q['nativeLibrarySHA256']=={n:r['sha256']for n,r in native.items()},'QA/scene artifact binding differs')
 rows=q['validations'];require(isinstance(rows,list)and len(rows)==len(EXPECTED_EVIDENCE)==4,'QA evidence count differs')
 require({r['name']for r in rows}==set(EXPECTED_EVIDENCE),'Required current241 seals absent/duplicated')
 for r in rows:
  name=r['name'];require(leaf(name)and r['passed']is True and r['reportSHA256']==EXPECTED_EVIDENCE[name]and name in m['payloads']and sha(HERE/name)==r['reportSHA256'],'Frozen241 evidence differs')
  require(bool(r['scope'])and bool(r['limits'])and isinstance(r.get('sourceBinding'),dict)and bool(r['sourceBinding'])and isinstance(r.get('artifactBinding'),dict)and bool(r['artifactBinding']),'QA scope/limits/bindings absent')
 a=q['appUpdate'];require(all(a[k]is True for k in('passed','sameAppUID','preferencesPreserved'))and all(a[k]is False for k in('forcedGameStart','clientActivityStarted','productionConnectionsAttempted')),'APK update scope differs')
 require(not any(n.startswith('resource.part-')for n in m['payloads'])and 'resourcePack'not in m,'241 must reference inherited resources, not copy them')
'''
if __name__=='__main__':main()
