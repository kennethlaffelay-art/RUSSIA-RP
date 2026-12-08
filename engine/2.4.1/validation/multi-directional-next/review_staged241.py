"""Read-only aggregate/frozen transport/recovered241 identity review."""
import ast,datetime,hashlib,json,pathlib,re,struct,zipfile
H=pathlib.Path(__file__).resolve().parent;V=H.parent;E=V.parent;WS=E.parents[1];R=E/'release241-tools';S=R/'publication/release/2.4.1';D=R/'recovery-check-20261208T033003Z';checks=[]
def sha(p):
 with p.open('rb')as f:return hashlib.file_digest(f,'sha256').hexdigest()
def read(p):return json.loads(p.read_text('utf8'))
def check(b,n):
 if not b:raise AssertionError(n)
 checks.append(n)
def pin(p):return {'file':str(p.relative_to(E)),'sha256':sha(p),'bytes':p.stat().st_size}
names={'prototype-independent-qualification.json':'2b05ff2234ad3ade325f9c0931b9fcb7663a9f45cb8f61e031492b9ec5ae8deb','integration-independent-qualification.json':'2b53c72612d0caf50a4f06c17c34d95367371ea68a713d159f443abbdeea3741','apk241-update-independent-qualification.json':'faeadf8c3c1bddc15e67ec297fa9af3674857e5ff6cdee072008327cf7528721','scene241-abi-independent-qualification.json':'a724062a05e069be246f89a6ce95bbd03ddea680317605d246ec0b18b121413b'}
expected={'full':'471fbe86c84b62900803c6c08592abeecb887a3cee6c06c6222172b3764cec66','compat':'769e394e627b5228071bca1f509084e3e3801906ded6312697ac7c8b399d3c76'};cert='464b211cf1e45291464d5cc8454a0e322e615b62744c47bf2a6cf533aa362939'
m=read(S/'metadata.json');q=read(S/'qa.json');actual=read(D/'verification.json');receipt=read(R/'local-recovery-receipt.json');backup=read(S/'source-backup.json')
check(m['schema']=='rrp-render241-release-v1'and m['versionCode']==95 and m['version']=='2.4.1'and m['certificateSHA256']==cert,'241 release identity/code95/certificate')
check(q['schema']=='rrp-render241-qa-v1'and q['status']=='passed'and q['profileAPKSHA256']==expected,'241 aggregate identity/profile pins')
check((S/'qa.json').read_bytes()==(E/'qa241.json').read_bytes()and sha(S/'qa.json')=='eab49b165d533fd2214f54ff60d2ab60b3776925e2eb3f168c335360d3305e2c','Frozen staged aggregate exact root QA')
check(q['baseAPK_SHA256']==m['base']['sha256']=='58f3e090c686e0fd5fd80a790dd8bb697be34209b4d1e9e94c898d1e6e3cfbe6'and q['baseline240QA_SHA256']=='96624d93886ee1f21b284c01803694785f4d294b2bee175f534a9b1d2fb06d43','Exact frozen2.4 base and inherited bounded QA')
check(len(q['validations'])==4 and{r['name']for r in q['validations']}==set(names),'Four distinct current241 qualification seals')
for row in q['validations']:
 n=row['name'];d=read(H/n);check(row['passed']and d['status']=='passed'and row['reportSHA256']==sha(H/n)==sha(S/n)==names[n],'Exact qualification '+n);check(row['scope']==d['scope']and row['limits']==d['limits'],'Exact declared scope/limits '+n)
 for kind in('sourceBinding','artifactBinding'):
  if d.get(kind):check(row[kind]==d[kind],'Direct declared '+kind+' '+n)
  else:check(row[kind]['qualification']=={'name':n,'sha256':names[n]},'Immutable '+kind+' fallback '+n)
check(q['appUpdate']==read(H/'apk241-update-independent-qualification.json')['appUpdate'],'Bounded sameUID/preferences flags copied exactly')
check(not q['gameBridgeInstalled']and not q['physicalARMGameVerified']and not actual['gameBridgeInstalled']and not actual['physicalARMGameVerified']and not actual['resigned'],'No Game/physical/deployment proof escalation')
check({p.name for p in S.iterdir()if p.is_file()}==set(m['payloads'])|{'metadata.json'}and len(m['payloads'])==38,'Exact39 staged files,38 hashed payloads')
for n,row in m['payloads'].items():
 check(re.fullmatch(r'[A-Za-z0-9][A-Za-z0-9_.-]{0,127}',n)is not None and not(S/n).is_symlink(),'Safe literal payload '+n);check((S/n).stat().st_size==row['bytes']and sha(S/n)==row['sha256'],'Exact payload bytes '+n)
constants={}
for node in ast.parse((S/'reconstruct.py').read_text('utf8')).body:
 if isinstance(node,ast.Assign)and len(node.targets)==1 and isinstance(node.targets[0],ast.Name):
  try:constants[node.targets[0].id]=ast.literal_eval(node.value)
  except(ValueError,TypeError):pass
check(constants['EXPECTED_EVIDENCE']==names and constants['EXPECTED_QA_SHA256']==sha(S/'qa.json'),'Generated helper exact4seals/QA freeze')
for kind in('full','compat'):check(constants['EXPECTED_'+kind.upper()+'_SHA256']==expected[kind]and constants['EXPECTED_'+kind.upper()+'_BYTES']==m['profiles'][kind]['bytes'],'Generated '+kind+' APK freeze')
check(constants['EXPECTED_SOURCE_SHA256']==m['sourceBackup']['sha256']=='12141551c42342c9dafebebb10339fb26d445d724525c142851557e4a66f761e'and constants['EXPECTED_SOURCE_BYTES']==8407280,'Generated encrypted source freeze')
text=(R/'reconstruct_release.py').read_text('utf8')
replacements=[("EXPECTED_FULL_SHA256='PENDING_FROZEN_FULL_APK'","EXPECTED_FULL_SHA256="+repr(expected['full'])),('EXPECTED_FULL_BYTES=0','EXPECTED_FULL_BYTES='+str(m['profiles']['full']['bytes'])),("EXPECTED_COMPAT_SHA256='PENDING_FROZEN_COMPAT_APK'","EXPECTED_COMPAT_SHA256="+repr(expected['compat'])),('EXPECTED_COMPAT_BYTES=0','EXPECTED_COMPAT_BYTES='+str(m['profiles']['compat']['bytes'])),("EXPECTED_SOURCE_SHA256='PENDING_FROZEN_ENCRYPTED_SOURCE'","EXPECTED_SOURCE_SHA256="+repr(m['sourceBackup']['sha256'])),('EXPECTED_SOURCE_BYTES=0','EXPECTED_SOURCE_BYTES=8407280'),("EXPECTED_QA_SHA256='PENDING_FROZEN_QA'","EXPECTED_QA_SHA256="+repr(sha(S/'qa.json'))),('EXPECTED_EVIDENCE={}','EXPECTED_EVIDENCE='+repr(dict(sorted(names.items()))))]
for a,b in replacements:check(text.count(a)==1,'Single freeze marker '+a.split('=')[0]);text=text.replace(a,b)
check(text==(S/'reconstruct.py').read_text('utf8'),'Generated validator differs only by8expected freeze bindings')
transport={}
for prefix,row in [('full',m['profiles']['full']['compressed']),('compat',m['profiles']['compat']['compressed']),('source',m['sourceBackup'])]:
 h=hashlib.sha256();size=0
 for i,p in enumerate(row['parts']):
  check(p['name']==prefix+f'.part-{i:03d}'and p['bytes']<=384000 and m['payloads'][p['name']]=={'bytes':p['bytes'],'sha256':p['sha256']},'Ordered bounded transport '+p['name']);raw=(S/p['name']).read_bytes();h.update(raw);size+=len(raw)
 check(h.hexdigest()==row['sha256']and size==row['bytes'],'Exact aggregate transport '+prefix);transport[prefix]={'parts':len(row['parts']),'sha256':h.hexdigest(),'bytes':size}
native={};profiles={}
for kind in('full','compat'):
 row=m['profiles'][kind];p=D/row['name'];prod=WS/'outputs'/row['name'];check(p.stat().st_size==row['bytes']and sha(p)==sha(prod)==expected[kind]==actual['profiles'][kind]['apkSHA256']==receipt['profiles'][kind]['apkSHA256'],'Actual recovered '+kind+' exact production signed bytes')
 check(actual['profiles'][kind]['signatureV2Verified']and actual['profiles'][kind]['certificateSHA256']==cert,'Recovered '+kind+' signature identity');log=D/(kind+'-signature-verification.txt');body=log.read_text('utf8');check('Verified using v2 scheme (APK Signature Scheme v2): true'in body and cert in body,'Actual '+kind+' signature log')
 with zipfile.ZipFile(p)as z:
  check(len(z.namelist())==len(set(z.namelist()))and z.testzip()is None,'Recovered '+kind+' ZIP duplicate/CRC')
  for n,d in{**row['modifiedEntries'],**row['addedEntries']}.items():raw=z.read(n);check(len(raw)==d['bytes']and hashlib.sha256(raw).hexdigest()==d['sha256'],'Recovered '+kind+' reviewed member '+n)
  if kind=='full':native={n:hashlib.sha256(z.read(n)).hexdigest()for n in row['modifiedEntries']if n.endswith('.so')}
 check(actual['profiles'][kind]['all15DEXPreserved']and actual['profiles'][kind]['allCachePreserved']and actual['profiles'][kind]['rendererByteExact24'],'Recorded '+kind+' inheritance scope')
 profiles[kind]={'recovered':pin(p),'productionSHA256':sha(prod),'signatureLog':pin(log)}
check(native==q['nativeLibrarySHA256'],'Actual fullscene natives match current QA')
source=D/'source.zip.enc';check(sha(source)==m['sourceBackup']['sha256']==backup['sha256']==actual['sourceBackup']['sha256']and source.stat().st_size==backup['bytes']==8407280,'Recovered encrypted source exact')
with source.open('rb')as f:header=f.read(60)
check(header[:8]==b'RRPBK01\0','Cipher format magic')
check(struct.unpack_from('<Q',header,20)[0]+76==source.stat().st_size and header[28:60].hex()==backup['plaintextSHA256'],'Cipher authenticated-header declared dimensions/hash')
check(backup['privateKeyIncluded']is False and backup['keyUploaded']is False and backup['profileAPKSHA256']==expected,'Public backup excludes key, binds both APKs')
resource={'release':'russia-rp-v2.4.0','url':'https://github.com/kennethlaffelay-art/RUSSIA-RP/releases/download/russia-rp-v2.4.0/resources-bcdd5d09c4e4916665bb486023d5605b775815df85197e007df11b5461215854.zip','bytes':33933648,'sha256':'bcdd5d09c4e4916665bb486023d5605b775815df85197e007df11b5461215854'}
check(m['resourceReference']==actual['resourceReference']==receipt['resourceReference']==resource and not any(n.startswith('resource.part-')for n in m['payloads']),'Exact inherited2.4 resources reference, no replacement payload')
manifest=read(R/'publication-manifest.json');check(len(manifest['files'])==40 and len({r['path']for r in manifest['files']})==40,'Exact40-file publication manifest')
for row in manifest['files']:
 p=(R/'publication'/row['path']).resolve();check(p.is_relative_to((R/'publication').resolve())and sha(p)==row['sha256']and p.stat().st_size==row['bytes'],'Publication file '+row['path'])
result={'schema':'rrp-staged241-reconstruction-independent-review-v1','status':'passed','createdUTC':datetime.datetime.now(datetime.timezone.utc).isoformat(),'scope':'Read-only exact aggregate4seals, generated frozen helper, all40publication files and actual recovered signed241APK/cipher identity. No new reconstruction artifact copies created.','checkCount':len(checks),'completedChecks':checks,'inputPins':{n:pin(p)for n,p in{'metadata':S/'metadata.json','helper':S/'reconstruct.py','template':R/'reconstruct_release.py','QA':S/'qa.json','assembler':E/'assemble_qa241.py','publicationManifest':R/'publication-manifest.json','localReceipt':R/'local-recovery-receipt.json','actualVerification':D/'verification.json'}.items()},'profiles':profiles,'transportSummary':transport,'cipher':pin(source),'resourceReference':resource,'allFourSealsExact':True,'public240ResourcePreviouslyVerified':pin(V/'public-release-independent-review.json'),'GameStarted':False,'physicalARMGameVerified':False,'findings':[],'scopeClarification':'20new profiles means20deduplicated captured sourcepairs from8flag combinations; standaloneprototype andactualNEXTwrapper qualifiers remain separate.','limits':['Private key was not read and cipher decryption was not repeated; publisher independentDecryptionVerified remains an attestation.','Signature log and exact byteidentity to previously independently checked production APKs reviewed; no APK install or Game execution repeated.','Public241download availability/content not yet verified by this local staged review.','Unchanged2.4resource reference is checked and previous public resource hash proof retained; resource was not downloaded again here.']}
target=H/'staged241-reconstruction-independent-review.json';assert not target.exists();target.write_text(json.dumps(result,indent=2)+'\n',encoding='utf8');print(json.dumps({'status':'passed','checks':len(checks),'receipt':str(target),'sha256':sha(target)}))
