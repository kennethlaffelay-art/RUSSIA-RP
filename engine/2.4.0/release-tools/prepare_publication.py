"""Prepare reviewable local release files. Never contacts GitHub or signs APKs.
Final source encryption and independent decryption must already be complete.
"""
from pathlib import Path
import argparse,hashlib,importlib.util,json,re,sys
sys.dont_write_bytecode=True
R=Path(__file__).resolve().parent;ROOT=R.parent;WS=ROOT.parents[1]
sys.path.insert(0,str(WS/'work/unified-launch-20261206/toolchain/python'))
BASE_SHA='bdced6181d8dcc1b052ee2ce37a22cadf20acf56fd283f31891edfa6fe5fd7f5'
BASE_BYTES=374172468
CERT='464b211cf1e45291464d5cc8454a0e322e615b62744c47bf2a6cf533aa362939'
REQUIRED_EVIDENCE={'asset-independent-qualification.json','lighting-material-independent-qualification.json','normal-independent-qualification.json','postprocess-independent-qualification.json','private-world-api-independent-qualification.json','vehicle-preview-independent-qualification.json','world-resolve-independent-qualification.json','arm-translation-independent-qualification.json','colorspace-independent-qualification.json','apk-update-independent-qualification.json','scene-abi-independent-qualification.json'}
def sha(b):return hashlib.sha256(b).hexdigest()
def read(p):return json.loads(Path(p).read_text('utf8'))
def need(ok,message):
 if not ok:raise ValueError(message)
def main():
 ap=argparse.ArgumentParser(description=__doc__)
 ap.add_argument('--backup-receipt',type=Path,required=True)
 ap.add_argument('--qa',type=Path,required=True)
 ap.add_argument('--render-report',type=Path,default=ROOT/'RELEASE-NOTES.ru.md')
 ap.add_argument('--recovery',type=Path,required=True)
 ap.add_argument('--evidence-directory',type=Path,default=ROOT/'validation')
 ap.add_argument('--additional-required-evidence',action='append',default=[])
 ap.add_argument('--publication-directory',type=Path,default=R/'publication')
 args=ap.parse_args()
 destroot=args.publication_directory.resolve()
 need(destroot.is_relative_to(R.resolve()) and not destroot.is_symlink(),'Publication must stay in owned release-tools folder')
 need(not destroot.exists() or not any(destroot.iterdir()),'Public staging must start empty')
 backup=read(args.backup_receipt)
 need(backup['roundTripVerified'] is True and backup['independentDecryptionVerified'] is True and backup['keyUploaded'] is False and backup['privateKeyIncluded'] is False and backup['allMemberHashesVerified'] is True,'Final encrypted source is not independently verified')
 cipher=Path(backup['file']).resolve()
 need(cipher.is_relative_to((ROOT/'backup').resolve())and not cipher.is_symlink()and cipher.suffix=='.enc','Unexpected encrypted-source location')
 cipherbytes=cipher.read_bytes();need(len(cipherbytes)==backup['bytes']and sha(cipherbytes)==backup['sha256']and 76<len(cipherbytes)<=512*1024**2 and cipherbytes[:8]==b'RRPBK01\0','Encrypted source receipt differs')
 reports={k:read(ROOT/'build/game'/('merged-'+k+'-build-report.json'))for k in('full','compat')}
 expected={k:v['apkSHA256']for k,v in reports.items()}
 need(backup['profileAPKSHA256']==expected,'Backup does not bind both final APKs')
 qa=read(args.qa);qbytes=args.qa.read_bytes()
 need(qa['schema']=='rrp-render240-qa-v1'and qa['status']=='passed'and qa['profileAPKSHA256']==expected and qa['physicalARMGameVerified']is False and qa['gameBridgeInstalled']is False,'QA identity differs')
 a=qa['appUpdate'];need(all(a[k]is True for k in('passed','sameAppUID','preferencesPreserved'))and all(a[k]is False for k in('forcedGameStart','clientActivityStarted','productionConnectionsAttempted')),'APK update scope differs')
 native_expected={n:r['sha256']for n,r in reports['full']['modifiedEntries'].items()if n.endswith('.so')}
 need(qa['nativeLibrarySHA256']==native_expected,'QA does not bind final native libraries')
 evidence={};required=REQUIRED_EVIDENCE|set(args.additional_required_evidence)
 need(len(required)>=11,'All eleven independent qualification seals are required')
 names=[r['name']for r in qa['validations']]
 need(len(names)==len(set(names))and set(names)==required,'QA required seal set differs')
 for row in qa['validations']:
  name=row['name'];need(re.fullmatch(r'[A-Za-z0-9][A-Za-z0-9_.-]{0,127}',name)is not None,'Unsafe evidence filename')
  path=args.evidence_directory/name
  need(not path.is_symlink()and path.is_file(),'Evidence file missing')
  raw=path.read_bytes();need(len(raw)<=4*1024**2 and sha(raw)==row['reportSHA256']and row['passed']is True and row['scope']and row['limits'],'Evidence scope/digest differs')
  need(isinstance(row.get('sourceBinding'),dict)and row['sourceBinding']and isinstance(row.get('artifactBinding'),dict)and row['artifactBinding'],'Evidence source/artifact bindings absent')
  evidence[name]=raw
 transport=read(R/'capsules/transport-report.json')
 spec=importlib.util.spec_from_file_location('rrp_release240_validator',R/'reconstruct_release.py');validator=importlib.util.module_from_spec(spec);spec.loader.exec_module(validator)
 profiles={}
 for profile,report in reports.items():
  need(report['profile']==profile and report['versionCode']==94 and report['baseAPK_SHA256']==BASE_SHA and report['certificateSHA256']==CERT and report['signatureV2Verified']is True and report['zipAlignment16KiBVerified']is True,'Reviewed build report differs')
  apk=Path(report['candidate']).resolve();data=apk.read_bytes()
  pinned=(validator.EXPECTED_FULL_SHA256,validator.EXPECTED_FULL_BYTES)if profile=='full'else(validator.EXPECTED_COMPAT_SHA256,validator.EXPECTED_COMPAT_BYTES)
  need((sha(data),len(data))==pinned,'Frozen candidate APK differs')
  t=transport[profile];need(t['apkSHA256']==report['apkSHA256']and t['roundTripByteIdentical']is True and t['resignedDuringRecovery']is False,'Transport receipt differs')
  frame=Path(t['frameFile']).resolve();need(frame.is_relative_to((R/'capsules').resolve())and not frame.is_symlink(),'Unsafe capsule path')
  fb=frame.read_bytes();need(sha(fb)==t['frameSHA256']and len(fb)==t['frameBytes'],'Transport frame differs')
  profiles[profile]={'name':apk.name,'version':report['version'],'sha256':report['apkSHA256'],'bytes':report['apkBytes'],'modifiedEntries':report['modifiedEntries'],'addedEntries':report['addedEntries']}
 # All validation above is read-only. Only now materialize the new staging tree.
 dest=destroot/'release/2.4.0';dest.mkdir(parents=True,exist_ok=False)
 def write(name,b):
  need(re.fullmatch(r'[A-Za-z0-9][A-Za-z0-9_.-]{0,127}',name)is not None,'Unsafe public name')
  with(dest/name).open('xb')as f:f.write(b)
 def text(name,s):write(name,s.replace('\r\n','\n').encode('utf8'))
 def split(raw,prefix,partbytes=384000):
  parts=[]
  for i,start in enumerate(range(0,len(raw),partbytes)):
   b=raw[start:start+partbytes];name=f'{prefix}.part-{i:03d}';write(name,b);parts.append({'name':name,'bytes':len(b),'sha256':sha(b)})
  return {'bytes':len(raw),'sha256':sha(raw),'parts':parts}
 for profile in profiles:profiles[profile]['compressed']=split(Path(transport[profile]['frameFile']).read_bytes(),profile)
 source={'name':'source.zip.enc',**split(cipherbytes,'source')}
 resource=read(ROOT/'resource-public-manifest.json');rparts=[]
 for i,row in enumerate(resource['files']):
  name=f'resource.part-{i:03d}';path=Path(row['localFile']).resolve()
  need(row['path']=='release/2.4.0/'+name and path.is_relative_to((ROOT/'resource-parts').resolve())and not path.is_symlink(),'Unsafe resource part')
  b=path.read_bytes();need(sha(b)==row['sha256']and len(b)==row['bytes']and 0<len(b)<=384000,'Resource part differs')
  write(name,b);rparts.append({'name':name,'bytes':len(b),'sha256':sha(b)})
 pack={'name':resource['releaseName'],'bytes':resource['bytes'],'sha256':resource['sha256'],'parts':rparts}
 need(pack['sha256']==validator.RESOURCE_SHA256 and pack['bytes']==validator.RESOURCE_BYTES and sum(r['bytes']for r in rparts)==pack['bytes'],'Resource pack identity differs')
 publicbackup={k:backup[k]for k in('sha256','bytes','plaintextBytes','plaintextSHA256','memberCount','roundTripVerified','independentDecryptionVerified','allMemberHashesVerified','profileAPKSHA256','keyUploaded')}
 publicbackup.update(privateKeyIncluded=False)
 text('source-backup.json',json.dumps(publicbackup,ensure_ascii=False,indent=2)+'\n')
 write('qa.json',qbytes)
 for name,raw in evidence.items():write(name,raw)
 text('RENDER-REPORT.txt',args.render_report.read_text('utf8'))
 text('RECOVERY.txt',args.recovery.read_text('utf8'))
 helper=(R/'reconstruct_release.py').read_text('utf8')
 for a,b in [("EXPECTED_SOURCE_SHA256='PENDING_FROZEN_ENCRYPTED_SOURCE'","EXPECTED_SOURCE_SHA256="+repr(backup['sha256'])),('EXPECTED_SOURCE_BYTES=0','EXPECTED_SOURCE_BYTES='+str(backup['bytes'])),("EXPECTED_QA_SHA256='PENDING_FROZEN_QA'","EXPECTED_QA_SHA256="+repr(sha(qbytes))),('EXPECTED_EVIDENCE={}','EXPECTED_EVIDENCE='+repr({n:sha(b)for n,b in sorted(evidence.items())}))]:
  need(helper.count(a)==1,'Validator freeze marker differs');helper=helper.replace(a,b)
 need('PENDING_FROZEN'not in helper,'Unfrozen reconstruction helper')
 text('reconstruct.py',helper)
 decrypt=WS/'work/scene-upgrade-20261206/decrypt_source_backup.cjs'
 need(sha(decrypt.read_bytes())=='033cc292d067cf159668aed94be6919f115c905108e898742cac69bd13c09fdd','Pinned decrypt helper differs')
 text('decrypt_source_backup.cjs',decrypt.read_text('utf8'))
 text('notes.txt',(ROOT/'RELEASE-NOTES.ru.md').read_text('utf8'))
 payloads={p.name:{'bytes':p.stat().st_size,'sha256':sha(p.read_bytes())}for p in sorted(dest.iterdir())}
 metadata={'schema':'rrp-render240-release-v1','version':'2.4.0','versionCode':94,'certificateSHA256':CERT,'base':{'name':'RUSSIA-RP-2.3.0.apk','sha256':BASE_SHA,'bytes':BASE_BYTES},'profiles':profiles,'payloads':payloads,'sourceBackup':source,'resourcePack':pack,'gameBridgeInstalled':False,'physicalARMGameVerified':False}
 text('metadata.json',json.dumps(metadata,ensure_ascii=False,indent=2)+'\n')
 wf=destroot/'.github/workflows/publish-render-240.yml';wf.parent.mkdir(parents=True,exist_ok=True)
 with wf.open('x',encoding='utf8',newline='\n')as f:f.write((R/'publish.template.yml').read_text('utf8'))
 files=[]
 for p in sorted(destroot.rglob('*')):
  if p.is_file():
   b=p.read_bytes();files.append({'path':p.relative_to(destroot).as_posix(),'localFile':str(p.resolve()),'bytes':len(b),'sha256':sha(b),'gitBlobSHA1':hashlib.sha1(b'blob '+str(len(b)).encode()+b'\0'+b).hexdigest()})
 out=R/'publication-manifest.json';need(not out.exists(),'Publication manifest exists')
 out.write_text(json.dumps({'schema':'rrp-render240-publication-v1','files':files},indent=2)+'\n',encoding='utf8')
 print(json.dumps({'files':len(files),'sourceBytes':source['bytes'],'resourceBytes':pack['bytes'],'publicationPerformed':False,'manifest':str(out)}))
if __name__=='__main__':main()
