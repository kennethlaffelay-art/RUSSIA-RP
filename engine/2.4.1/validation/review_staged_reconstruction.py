"""Read-only staged/recovered identity audit; writes only own new review JSON."""
import ast,datetime,hashlib,json,pathlib,re,struct,zipfile
V=pathlib.Path(__file__).resolve().parent;E=V.parent;R=E/'release-tools';S=R/'publication/release/2.4.0';D=R/'recovery-check-20261208T023248Z';WS=E.parents[1]
checks=[]
def sha(p):
 with p.open('rb')as f:return hashlib.file_digest(f,'sha256').hexdigest()
def read(p):return json.loads(p.read_text('utf8'))
def check(b,n):
 if not b:raise AssertionError(n)
 checks.append(n)
def pin(p):return {'file':str(p.relative_to(E)),'sha256':sha(p),'bytes':p.stat().st_size}
meta=read(S/'metadata.json');q=read(S/'qa.json');actual=read(D/'verification.json');receipt=read(R/'local-recovery-receipt.json');publicbackup=read(S/'source-backup.json')
check(meta['schema']=='rrp-render240-release-v1'and meta['version']=='2.4.0'and meta['versionCode']==94,'Release identity2.4.0/code94')
check(meta['certificateSHA256']=='464b211cf1e45291464d5cc8454a0e322e615b62744c47bf2a6cf533aa362939','Retained production certificate identity')
check(not meta['physicalARMGameVerified']and not meta['gameBridgeInstalled']and not actual['physicalARMGameVerified']and not actual['gameBridgeInstalled']and not actual['resigned'],'No Game/physical proof or resign escalation')
check(pathlib.Path(receipt['outputDirectory']).resolve()==D.resolve()and pathlib.Path(receipt['verificationFile']).resolve()==(D/'verification.json').resolve(),'Recovery receipt exact owned output location')
inventory={p.name for p in S.iterdir()if p.is_file()};check(inventory==set(meta['payloads'])|{'metadata.json'},'Exact staged file inventory, no extra private-key files')
for name,row in meta['payloads'].items():
 check(re.fullmatch(r'[A-Za-z0-9][A-Za-z0-9_.-]{0,127}',name)is not None and not(S/name).is_symlink(),'Safe literal payload '+name)
 p=S/name;check(p.stat().st_size==row['bytes']and sha(p)==row['sha256'],'Payload exact bytes '+name)
check((S/'qa.json').read_bytes()==(E/'qa.json').read_bytes()and sha(S/'qa.json')=='96624d93886ee1f21b284c01803694785f4d294b2bee175f534a9b1d2fb06d43','Exact frozen aggregate QA copy')
names={pathlib.Path(x['file']).name:x['sha256']for x in read(V/'independent-validation-index.json')['qualifications']};check(len(names)==11 and{r['name']for r in q['validations']}==set(names),'All eleven exact independent seals required')
for row in q['validations']:
 n=row['name'];check(row['passed']and row['reportSHA256']==names[n]==sha(S/n)==sha(V/n)and read(S/n)['status']=='passed','Staged seal exact independent original '+n)
 for kind in('sourceBinding','artifactBinding'):check(row[kind]['immutableQualification']=={'path':'validation/'+n,'sha256':names[n]},'Immutable '+kind+' '+n)
 check(bool(row['scope'])and bool(row['limits']),'Seal explicit scope/limits '+n)
check(q['appUpdate']==read(V/'apk-update-independent-qualification.json')['appUpdate'],'Bounded update flags copied without broadening')
# Parse constants without importing or executing a reconstruction helper.
constants={}
for node in ast.parse((S/'reconstruct.py').read_text('utf8')).body:
 if isinstance(node,ast.Assign)and len(node.targets)==1 and isinstance(node.targets[0],ast.Name):
  try:constants[node.targets[0].id]=ast.literal_eval(node.value)
  except(ValueError,TypeError):pass
check(constants['EXPECTED_QA_SHA256']==sha(S/'qa.json')and constants['EXPECTED_EVIDENCE']==names,'Generated helper pins exact QA and eleven seals')
check(constants['EXPECTED_SOURCE_SHA256']==meta['sourceBackup']['sha256']and constants['EXPECTED_SOURCE_BYTES']==meta['sourceBackup']['bytes'],'Generated helper pins exact cipher identity')
template=(R/'reconstruct_release.py').read_text('utf8');expected=template
for a,b in[("EXPECTED_SOURCE_SHA256='PENDING_FROZEN_ENCRYPTED_SOURCE'","EXPECTED_SOURCE_SHA256="+repr(meta['sourceBackup']['sha256'])),('EXPECTED_SOURCE_BYTES=0','EXPECTED_SOURCE_BYTES='+str(meta['sourceBackup']['bytes'])),("EXPECTED_QA_SHA256='PENDING_FROZEN_QA'","EXPECTED_QA_SHA256="+repr(sha(S/'qa.json'))),('EXPECTED_EVIDENCE={}','EXPECTED_EVIDENCE='+repr(dict(sorted(names.items()))))]:
 check(expected.count(a)==1,'Freeze marker unique '+a.split('=')[0]);expected=expected.replace(a,b)
check(expected==(S/'reconstruct.py').read_text('utf8'),'Generated helper differs from reviewed template only by four freeze bindings')
parts_summary={}
def parts(row,prefix):
 h=hashlib.sha256();count=0
 for i,p in enumerate(row['parts']):
  check(p['name']==prefix+f'.part-{i:03d}'and p['bytes']<=384000,'Transport ordered/bounded '+p['name']);check(meta['payloads'][p['name']]=={'bytes':p['bytes'],'sha256':p['sha256']},'Transport inventory binding '+p['name'])
  with(S/p['name']).open('rb')as f:
   for b in iter(lambda:f.read(1024**2),b''):h.update(b);count+=len(b)
 check(count==row['bytes']and h.hexdigest()==row['sha256'],'Aggregate ordered transport '+prefix);parts_summary[prefix]={'parts':len(row['parts']),'bytes':count,'sha256':h.hexdigest()}
for k in('full','compat'):parts(meta['profiles'][k]['compressed'],k)
parts(meta['sourceBackup'],'source');parts(meta['resourcePack'],'resource')
profiles={};expected_APK={'full':'58f3e090c686e0fd5fd80a790dd8bb697be34209b4d1e9e94c898d1e6e3cfbe6','compat':'5270c6dd9a578e4b5060b51117d93aedf3edd0fd7a8b72bcfe91d35baf5c666c'}
for kind in('full','compat'):
 row=meta['profiles'][kind];p=D/row['name'];production=WS/'outputs'/row['name'];check(p.is_file()and not p.is_symlink()and p.stat().st_size==row['bytes'],'Recovered '+kind+' size/path')
 check(sha(p)==row['sha256']==expected_APK[kind]==sha(production)==q['profileAPKSHA256'][kind]==actual['profiles'][kind]['apkSHA256']==receipt['profiles'][kind]['apkSHA256'],'Recovered '+kind+' whole byte hash equals exact production candidate')
 check(actual['profiles'][kind]['signatureV2Verified']and actual['profiles'][kind]['certificateSHA256']==meta['certificateSHA256'],'Recovered '+kind+' signature receipt identity')
 log=D/(kind+'-signature-verification.txt');text=log.read_text('utf8');check('Verified using v2 scheme (APK Signature Scheme v2): true'in text and meta['certificateSHA256']in text.lower(),'Actual recovered '+kind+' signature log')
 with zipfile.ZipFile(p)as z:
  check(len(z.namelist())==len(set(z.namelist()))and z.testzip()is None,'Recovered '+kind+' ZIP inventory/CRC')
  for name,pin_row in{**row['modifiedEntries'],**row['addedEntries']}.items():b=z.read(name);check(len(b)==pin_row['bytes']and hashlib.sha256(b).hexdigest()==pin_row['sha256'],'Recovered '+kind+' reviewed member '+name)
 profiles[kind]={'recovered':pin(p),'productionSHA256':sha(production),'signatureLog':pin(log)}
for kind,key in(('resourcePack','resourcePack'),('sourceBackup','sourceBackup')):
 row=meta[kind];p=D/row['name'];check(p.stat().st_size==row['bytes']and sha(p)==row['sha256']==actual[key]['sha256']==receipt[key]['sha256'],'Recovered '+kind+' exact staged transport hash')
source=D/'source.zip.enc'
with source.open('rb')as f:header=f.read(60)
check(header[:8]==b'RRPBK01\0'and struct.unpack_from('<Q',header,20)[0]+76==source.stat().st_size and header[28:60].hex()==publicbackup['plaintextSHA256'],'Cipher authenticated-header dimensions/declared plaintext digest')
check(publicbackup['sha256']==meta['sourceBackup']['sha256']and publicbackup['profileAPKSHA256']==expected_APK and publicbackup['privateKeyIncluded']is False and publicbackup['keyUploaded']is False,'Public backup receipt binds profiles without key disclosure')
with zipfile.ZipFile(D/meta['resourcePack']['name'])as z:check(len(z.namelist())==len(set(z.namelist()))and z.testzip()is None,'Actual recovered resource ZIP duplicate/CRC')
manifest=read(R/'publication-manifest.json');rows=manifest['files'];check(len(rows)==219 and len({r['path']for r in rows})==219,'Exact219-file frozen publication manifest inventory')
for row in rows:
 p=(R/'publication'/row['path']).resolve();check(p.is_relative_to((R/'publication').resolve())and p.stat().st_size==row['bytes']and sha(p)==row['sha256'],'Frozen publication file '+row['path'])
result={'schema':'rrp-staged-reconstruction-independent-review-v1','status':'passed','createdUTC':datetime.datetime.now(datetime.timezone.utc).isoformat(),'scope':'Read-only exact staged payload, frozen reconstruction bindings, recovered production APK/resource/cipher identity and existing signature-log review. No new reconstruction files created.','checkCount':len(checks),'completedChecks':checks,'inputPins':{n:pin(p)for n,p in{'stagedMetadata':S/'metadata.json','stagedHelper':S/'reconstruct.py','reviewedTemplate':R/'reconstruct_release.py','stagedQA':S/'qa.json','publicationManifest':R/'publication-manifest.json','localRecoveryReceipt':R/'local-recovery-receipt.json','actualVerification':D/'verification.json','publicBackupReceipt':S/'source-backup.json'}.items()},'profiles':profiles,'transportSummary':parts_summary,'recoverableFileIdentity':{'sourceCipher':pin(source),'resources':pin(D/meta['resourcePack']['name'])},'allElevenSealsExact':True,'allRecoveredAPKBytesEqualProduction':True,'readOnlyReviewNoAPKCopiesCreated':True,'physicalARMGameVerified':False,'gameBridgeInstalled':False,'findings':[],'limits':['Source cipher transport identity and authenticated-format header verified; no private key was read and this reviewer did not repeat decryption. Publisher independentDecryptionVerified is an attestation retained as such.','APK signature logs reviewed and whole signed APK bytes equal previously independently verified production candidates; no re-signing or separate APK install occurred here.','Only local staged/recovered files examined; public release availability/content has not been verified by this review.','No additional GPU/Game/world/phone tests; earlier eleven bounded qualifications retain their exact historical/current scopes.']}
target=V/'staged-reconstruction-independent-review.json';assert not target.exists();target.write_text(json.dumps(result,indent=2)+'\n',encoding='utf8');print(json.dumps({'status':'passed','checks':len(checks),'review':str(target),'reviewSHA256':sha(target),'stagedHelperSHA256':sha(S/'reconstruct.py')}))
